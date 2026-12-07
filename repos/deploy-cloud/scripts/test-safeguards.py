#!/usr/bin/env python3
"""Offline regression tests through the same shell entry points as GitLab CI."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PipelineTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        shutil.copytree(ROOT / "scripts", self.repo / "scripts")
        (self.repo / "clients/demo").mkdir(parents=True)
        (self.repo / "clients/demo/instance.yml").write_text(
            "release: 1.0.0\nvm_ip: 192.0.2.10\nvm_cpu: 2\nvm_memory_mb: 2048\n"
            "vm_disk_gb: 20\nhost: demo.test\nbucket: demo-media\n")
        (self.repo / "releases").mkdir()
        (self.repo / "releases/1.0.0.yml").write_text("front: v1.0.0\nback: v1.0.0\n")
        (self.repo / "site.env").write_text(
            "NET_PREFIX=24\nNET_GATEWAY=192.0.2.1\nNET_DNS=192.0.2.2\n"
            "VSPHERE_DATACENTER=test\nVSPHERE_CLUSTER=test\nVSPHERE_RESOURCE_POOL=test\n"
            "VSPHERE_DATASTORE=test\nVSPHERE_NETWORK=test\nVSPHERE_TEMPLATE=test\n"
            "VSPHERE_SERVER=test\nPROD_DEMO_S3_ACCESS_KEY=test\n")
        (self.repo / "terraform/vm").mkdir(parents=True)
        self.applied = self.repo / "applied"
        self.plan = self.repo / "fixture.json"
        self.key = self.repo / "dummy-key"
        self.key.touch()
        binaries = self.repo / "bin"
        binaries.mkdir()
        self.env = dict(PATH=f'{binaries}:{os.environ["PATH"]}', FIXTURE=str(self.plan),
                        APPLIED=str(self.applied), VSPHERE_USER="test", VSPHERE_PASSWORD="test",
                        PROD_DEPLOY_SSH_KEY=str(self.key), CI_JOB_TOKEN="test",
                        CI_API_V4_URL="https://invalid.test", CI_PROJECT_ID="1")
        for command, body in {
            "ssh-keygen": "echo test-public-key",
            "terraform": 'case "$*" in *-detailed-exitcode*) echo "$TF_HTTP_ADDRESS" >> "$APPLIED.verify"; '
                         'exit "${VERIFY_RC:-0}";; esac\n'
                         'case "$1" in init|plan) ;; show) cat "$FIXTURE" ;; '
                         'apply) echo "$*" >> "$APPLIED" ;; *) exit 99 ;; esac',
        }.items():
            path = binaries / command
            path.write_text("#!/bin/sh\n" + body + "\n")
            path.chmod(0o755)
        self.fixture()

    def fixture(self, actions=("update",), **change):
        resource = {"address": "module.instance.vm", "type": "vsphere_virtual_machine",
                    "change": {"actions": list(actions), "before": {"num_cpus": 1},
                               "after": {"num_cpus": 2}, **change}}
        self.plan.write_text(json.dumps({"format_version": "1.2", "resource_changes": [resource]}))

    def run_job(self, args, success=True, **variables):
        result = subprocess.run(["sh", *args], cwd=self.repo, env={**self.env, **variables},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def launch(self, **variables):
        self.run_job(["scripts/lancer-mode.sh", "demo"], **variables)

    def infra(self, **variables):
        self.run_job(["scripts/prod-chaine.sh", "demo", "infra"], **variables)

    def test_resize_and_preview(self):
        self.launch(PLAN_SEULEMENT="1")
        self.infra()
        self.assertFalse(self.applied.exists())
        self.launch()
        self.infra()
        self.assertEqual(self.applied.read_text().split()[-1], "tfplan")

    def test_risky_changes_require_this_launch_to_approve(self):
        self.launch()
        for field in ("network_interface", "datastore_id", "resource_pool_id"):
            self.fixture(after={field: "different"})
            self.infra(success=False, PROD_REPLACE_VM="1")
        self.fixture(after_unknown={"network_interface": [{"network_id": True}]})
        self.infra(success=False)
        self.fixture(("delete", "create"))
        self.infra(success=False)
        self.assertFalse(self.applied.exists())
        self.launch(PROD_REPLACE_VM="1")
        self.infra()
        self.assertTrue(self.applied.exists())

    def test_noop_unknown_and_output_changes(self):
        self.launch()
        self.fixture(("no-op",))
        self.infra()
        self.fixture(("future-action",))
        self.infra(success=False)
        self.plan.write_text("invalid")
        self.infra(success=False)
        self.assertFalse(self.applied.exists())
        self.plan.write_text(json.dumps({"format_version": "1.2", "output_changes":
                                         {"vm_ip": {"actions": ["update"]}}}))
        self.infra()
        self.assertTrue(self.applied.exists())

    def test_automatic_staging_cannot_use_production_override(self):
        self.fixture(("delete",))
        result = self.run_job(["scripts/staging-infra.sh"], success=False, PROD_REPLACE_VM="1",
                              MYSQL_ROOT_PASSWORD="test", STAGING_DB_PASSWORD="test", STAGING_S3_SECRET="test",
                              STAGING_VM_IP="192.0.2.11", STAGING_VM_CPU="2",
                              STAGING_VM_MEMORY_MB="2048", STAGING_VM_DISK_GB="20")
        self.assertIn("Automatic apply blocked for app-staging", result.stderr)
        self.assertFalse(self.applied.exists())

    def test_invalid_flags_and_artifacts(self):
        artifact = self.repo / "lancer.env"
        for key in ("PLAN_SEULEMENT", "PROD_REPLACE_VM"):
            self.launch()
            self.launch(success=False, **{key: "yes"})
            self.assertFalse(artifact.exists())
        self.infra(success=False)
        self.launch()
        self.infra(success=False, PLAN_SEULEMENT="1")
        for content in ("APP_LAB=other\nAPP_MODE=appliquer\n", "APP_LAB=demo\n",
                        "APP_LAB=demo\nAPP_MODE=appliquer\nAPP_MODE=plan\n",
                        "APP_LAB=demo\nAPP_MODE=appliquer\nAPP_REMPLACER_VM=yes\n"):
            artifact.write_text(content)
            self.infra(success=False)
        self.assertFalse(self.applied.exists())

    def test_managed_storage_preview_convergence_and_drift(self):
        manifest = self.repo / "clients/demo/instance.yml"
        manifest.write_text(manifest.read_text() + "media: terraform\n")
        (self.repo / "terraform/media").mkdir()
        self.env.update(S3_REGION="gra", TF_VAR_ovh_service_name="test")
        checked = self.repo / "applied.verify"
        self.launch(PLAN_SEULEMENT="1")
        self.infra()
        self.assertFalse(self.applied.exists())
        self.assertFalse(checked.exists())
        self.launch()
        self.infra()
        self.assertEqual([url.rsplit("/", 1)[-1] for url in checked.read_text().splitlines()],
                         ["media.demo", "demo"])
        self.infra(success=False, VERIFY_RC="2")
        self.assertEqual(checked.read_text().splitlines()[-1].rsplit("/", 1)[-1], "media.demo")


if __name__ == "__main__":
    unittest.main()
