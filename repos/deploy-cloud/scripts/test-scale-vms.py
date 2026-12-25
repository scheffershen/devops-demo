#!/usr/bin/env python3
"""Offline tests of a lab with several VMs (guide SCALE-VMS), through the same shell entry points as GitLab CI."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
classify = runpy.run_path(str(ROOT / "scripts/tf-plan-guard.py"))["classify"]

SITE = """NET_PREFIX=24
NET_GATEWAY=10.10.0.1
NET_DNS=10.10.0.1
OPS_IP=10.10.0.10
STAGING_VM_IP=10.10.0.20
STAGING_VM_CPU=2
STAGING_VM_MEMORY_MB=4096
STAGING_VM_DISK_GB=40
STAGING_HOST=staging.lab.test
GRAFANA_HOST=grafana.lab.test
STAGING_S3_BUCKET=app-staging-media
REGISTRY=registry.lab.test:5050
S3_ENDPOINT=https://s3.lab.test
S3_REGION=test
VSPHERE_SERVER=vcenter.lab.test
VSPHERE_DATACENTER=test
VSPHERE_CLUSTER=test
VSPHERE_RESOURCE_POOL=test
VSPHERE_DATASTORE=test
VSPHERE_NETWORK=test
VSPHERE_TEMPLATE=test
PROD_DEMO_S3_ACCESS_KEY=test
"""
COMMON = ("name: Demo Lab\nrelease: 1.0.0\nvm_cpu: 2\nvm_memory_mb: 4096\nvm_disk_gb: 40\n"
          "host: demo.lab.test\nbucket: app-demo-media\nreplicas: 2\n")
ONE_VM = COMMON + "vm_ip: 10.10.0.30\nmax_replicas: 4\n"
SEVERAL = COMMON + ("vms: 3\nmin_vms: 2\nmax_vms: 3\nvm_ips: 10.10.0.30 10.10.0.32 10.10.0.33\n"
                    "max_replicas: 2\n")
SCRATCH = ("name: Scratch Lab\nrelease: 1.0.0\nvm_ip: 10.10.0.31\nvm_cpu: 2\nvm_memory_mb: 2048\nvm_disk_gb: 40\n"
           "host: scratch.lab.test\nbucket: app-scratch-media\n")


def edit(manifest, **keys):
    """The manifest with each key's line replaced (None removes it); a new key is added at the end."""
    lines = [line for line in manifest.splitlines() if line.split(":")[0] not in keys]
    return "\n".join(lines + [f"{key}: {value}" for key, value in keys.items() if value is not None]) + "\n"


class Lab(unittest.TestCase):
    """A copy of the repo's scripts in a temporary folder, with fake docker, terraform, ssh-keygen, ansible-playbook."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        shutil.copytree(ROOT / "scripts", self.repo / "scripts")
        for folder in ("clients/demo", "clients/scratch", "releases", "compose", "terraform/vm", "home"):
            (self.repo / folder).mkdir(parents=True)
        (self.repo / "site.env").write_text(SITE)
        (self.repo / "staging.yml").write_text("front: v1.0.0\nback: v1.0.0\n")
        (self.repo / "releases/1.0.0.yml").write_text("front: v1.0.0\nback: v1.0.0\n")
        (self.repo / ".gitlab-ci.yml").write_text("      lab: demo\n      lab: scratch\n")
        (self.repo / "clients/scratch/instance.yml").write_text(SCRATCH)
        self.lab(SEVERAL)
        self.plan = self.repo / "fixture.json"
        self.calls = self.repo / "calls"
        key = self.repo / "dummy-key"
        key.touch()
        binaries = self.repo / "bin"
        binaries.mkdir()
        self.env = dict(PATH=f'{binaries}:{os.environ["PATH"]}', HOME=str(self.repo / "home"),
                        FIXTURE=str(self.plan), CALLS=str(self.calls), VSPHERE_USER="test",
                        VSPHERE_PASSWORD="test", PROD_DEPLOY_SSH_KEY=str(key), CI_JOB_TOKEN="test",
                        CI_API_V4_URL="https://invalid.test", CI_PROJECT_ID="1", MYSQL_ROOT_PASSWORD="test",
                        PROD_DEMO_DB_PASSWORD="test", PROD_DEMO_S3_SECRET="test", REGISTRY_PULL_USER="test",
                        REGISTRY_PULL_TOKEN="test")
        for command, body in {
            "docker": "exit 0",
            "ssh-keygen": "echo test-public-key",
            "terraform": 'case "$1" in init) ;; plan) echo "vms=$TF_VAR_vms ips=$TF_VAR_ips vm=$TF_VAR_vm" >> "$CALLS"; '
                         'echo "vsphere=$TF_VAR_vsphere" >> "$CALLS" ;; '
                         'show) cat "$FIXTURE" ;; apply) echo "apply" >> "$CALLS" ;; *) exit 99 ;; esac',
            "ansible-playbook": 'cat inventory.ini >> "$CALLS"; echo "ansible-playbook $*" >> "$CALLS"',
        }.items():
            path = binaries / command
            path.write_text("#!/bin/sh\n" + body + "\n")
            path.chmod(0o755)
        self.fixture()

    def lab(self, manifest):
        (self.repo / "clients/demo/instance.yml").write_text(manifest)

    def fixture(self, *resources, outputs=None):
        changes = [{"address": address, "type": "vsphere_virtual_machine", "change": {"actions": actions},
                    **({"previous_address": previous} if previous else {})}
                   for address, actions, previous in resources]
        self.plan.write_text(json.dumps({"format_version": "1.2", "resource_changes": changes,
                                         "output_changes": outputs or {}}))

    def run_job(self, args, success=True, **variables):
        result = subprocess.run(["sh", *args], cwd=self.repo, env={**self.env, **variables},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def chain(self, step, success=True, **variables):
        self.run_job(["scripts/lancer-mode.sh", "demo"], **{k: v for k, v in variables.items() if k == "PROD_REPLACE_VM"})
        return self.run_job(["scripts/prod-chaine.sh", "demo", step], success, **variables)

    def calls_text(self):
        return self.calls.read_text() if self.calls.exists() else ""


class ValidateTest(Lab):
    """D4: 1 <= min_vms <= vms <= max_vms <= 4, max_vms addresses used once, at most 2 copies a VM."""

    def test_one_vm_as_before(self):
        self.lab(ONE_VM)
        result = self.run_job(["scripts/validate.sh"])
        self.assertIn("demo ok (release 1.0.0)\n", result.stdout)
        self.assertIn("scratch ok (release 1.0.0)\n", result.stdout)

    def test_several_vms_accepted(self):
        result = self.run_job(["scripts/validate.sh"])
        self.assertIn("demo ok (release 1.0.0, 3 VMs (2 to 3))", result.stdout)
        # The lab's sizes, then the code's bound (MAX_VMS=4), which a lab with room for a fourth VM may reach.
        four = "10.10.0.30 10.10.0.32 10.10.0.33 10.10.0.34"
        for size in ({"min_vms": 1, "vms": 1}, {"vms": 2}, {"min_vms": 3}, {"max_vms": 4, "vms": 4, "vm_ips": four},
                     {"min_vms": 4, "vms": 4, "max_vms": 4, "vm_ips": four}):
            self.lab(edit(SEVERAL, **size))
            self.run_job(["scripts/validate.sh"])
        self.lab(edit(SEVERAL, max_vms=2, vms=2, vm_ips="10.10.0.30 10.10.0.32"))
        self.run_job(["scripts/validate.sh"])

    def test_several_vms_refused(self):
        rule = "1 <= min_vms <= vms <= max_vms <= 4"
        for keys, message in (
            ({"vms": 4}, rule),
            ({"vms": 5}, rule),
            ({"max_vms": 5, "vm_ips": "10.10.0.30 10.10.0.32 10.10.0.33 10.10.0.34 10.10.0.35"}, rule),
            ({"min_vms": 0}, rule),
            ({"min_vms": 3, "vms": 2}, rule),
            ({"vms": "three"}, rule),
            ({"vm_ips": "10.10.0.30 10.10.0.32"}, "vm_ips holds 2 address(es): it must hold max_vms (3)"),
            ({"vm_ips": "10.10.0.30 10.10.0.32 10.10.0.32"}, "'10.10.0.32' is already used"),
            ({"vm_ips": "10.10.0.30 10.10.0.31 10.10.0.33"}, "'10.10.0.31' is already used"),
            ({"vm_ips": "10.10.0.20 10.10.0.32 10.10.0.33"}, "'10.10.0.20' is already used"),
            ({"vm_ips": "10.10.0.30 10.10.0.32 10.10.0.330"}, "'10.10.0.330' is not an IPv4 address"),
            ({"max_replicas": 3}, "1 <= replicas <= max_replicas <= 2"),
            ({"vm_ip": "10.10.0.30"}, "vm_ip and vm_ips together"),
            ({"vm_ips": None}, "key 'vm_ips' missing"),
            ({"min_vms": None}, "key 'min_vms' missing"),
        ):
            with self.subTest(keys=keys):
                self.lab(edit(SEVERAL, **keys))
                result = self.run_job(["scripts/validate.sh"], success=False)
                self.assertIn(message, result.stderr)

    def test_one_vm_keeps_its_four_ports(self):
        self.lab(edit(ONE_VM, max_replicas=5))
        result = self.run_job(["scripts/validate.sh"], success=False)
        self.assertIn("1 <= replicas <= max_replicas <= 4", result.stderr)


class GuardTest(Lab):
    """D6: count's first plan moves the VM to number 0 and adds the new ones; a delete stays blocked in a person's
    launch. The one removal that passes, the autoscaler's, is in test-autoscale-vms.py."""

    MOVE = ("module.instance[0].vsphere_virtual_machine.vm", ["no-op"],
            "module.instance.vsphere_virtual_machine.vm")
    ADD = [(f"module.instance[{i}].vsphere_virtual_machine.vm", ["create"], None) for i in (1, 2)]

    def classify(self):
        return classify(json.loads(self.plan.read_text()))

    def test_move_and_two_creates_apply(self):
        self.fixture(self.MOVE, *self.ADD)
        self.assertEqual(self.classify(), 0)
        result = self.chain("infra")
        self.assertIn("moved from module.instance.vsphere_virtual_machine.vm", result.stdout)
        self.assertIn("===== Terraform: plan of the VMs of demo (3) =====", result.stdout)
        calls = self.calls_text().splitlines()
        self.assertIn('vms=3 ips=["10.10.0.30","10.10.0.32","10.10.0.33"]', calls[0])
        self.assertIn('"ip":"10.10.0.30"', calls[0])
        self.assertEqual(calls[-1], "apply")

    def test_a_move_alone_is_applied_once(self):
        self.fixture(self.MOVE)
        self.assertEqual(self.classify(), 0)
        self.fixture((self.MOVE[0], ["no-op"], None))
        self.assertEqual(self.classify(), 10)

    def test_delete_stays_blocked_in_a_person_s_launch(self):
        for resources in ([self.MOVE, ("module.instance[2].vsphere_virtual_machine.vm", ["delete"], None)],
                          [(self.MOVE[0], ["delete", "create"], self.MOVE[2])],
                          [("module.instance[1].vsphere_virtual_machine.vm", ["delete"], None)]):
            self.fixture(*resources)
            self.assertEqual(self.classify(), 3)
            self.chain("infra", success=False)
        self.assertNotIn("apply", self.calls_text())
        self.chain("infra", PROD_REPLACE_VM="1")
        self.assertIn("apply", self.calls_text())

    def test_one_vm_plan_as_before(self):
        self.lab(ONE_VM)
        self.fixture((self.MOVE[0], ["no-op"], None))
        result = self.chain("infra")
        self.assertIn("===== Terraform: plan of the VM app-demo =====", result.stdout)
        self.assertIn("No changes for app-demo.", result.stdout)
        self.assertIn('vms=1 ips=["10.10.0.30"]', self.calls_text())

    def test_folder_of_the_vms(self):
        """VSPHERE_FOLDER reaches Terraform; a site.env without it, or with it empty, gives an empty one: the root."""
        for line, folder in (("", ""), ("VSPHERE_FOLDER=\n", ""), ("VSPHERE_FOLDER=devops/apps\n", "devops/apps")):
            (self.repo / "site.env").write_text(SITE + line)
            self.calls.unlink(missing_ok=True)
            self.chain("infra")
            sent = next(row for row in self.calls_text().splitlines() if row.startswith("vsphere="))
            self.assertEqual(json.loads(sent.removeprefix("vsphere="))["folder"], folder)


class InventoryTest(Lab):
    """D7: one inventory of the lab's VMs, the first one first; D8: where the database is, who may reach it."""

    def test_three_hosts(self):
        result = self.chain("socle")
        self.assertIn("lab demo · mode appliquer · VMs app-demo, app-demo-2, app-demo-3 "
                      "(10.10.0.30, 10.10.0.32, 10.10.0.33) · release 1.0.0", result.stdout)
        self.assertIn("===== Ansible: socle of the VMs of demo (3) =====", result.stdout)
        lines = self.calls_text().splitlines()
        self.assertEqual([line.split()[:2] for line in lines[:3]],
                         [["app-demo", "ansible_host=10.10.0.30"], ["app-demo-2", "ansible_host=10.10.0.32"],
                          ["app-demo-3", "ansible_host=10.10.0.33"]])
        self.assertTrue(lines[3].endswith("-e db_host=10.10.0.30 -e db_clients=10.10.0.32,10.10.0.33"))
        self.calls.unlink()
        self.chain("deployer")
        lines = self.calls_text().splitlines()
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[3].endswith("-e db_host=10.10.0.30 -e front_ports=3000-3001"))

    def test_fewer_vms_than_places(self):
        self.lab(edit(SEVERAL, vms=2))
        self.chain("socle")
        hosts = [line.split()[0] for line in self.calls_text().splitlines()[:-1]]
        self.assertEqual(hosts, ["app-demo", "app-demo-2"])

    def test_one_vm_as_before(self):
        self.lab(ONE_VM)
        result = self.chain("socle")
        self.assertIn("lab demo · mode appliquer · VM app-demo (10.10.0.30) · release 1.0.0 (front:v1.0.0 "
                      "back:v1.0.0) · 2 copies of each\n", result.stdout)
        self.assertIn("===== Ansible: socle of the VM app-demo =====", result.stdout)
        lines = self.calls_text().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("app-demo ansible_host=10.10.0.30 ansible_user=deploy "))
        self.assertTrue(lines[1].endswith("-e replica_count=2"))


try:
    import jinja2
except ImportError:
    jinja2 = None


@unittest.skipUnless(jinja2, "needs jinja2 (pip install jinja2), as Ansible renders the templates")
class TemplateTest(unittest.TestCase):
    """D8: the first VM opens 3306 to the lab's other places only; the others reach it at DB_HOST."""

    def render(self, name, **variables):
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(ROOT / "ansible/templates"),
                                 trim_blocks=True, keep_trailing_newline=True, undefined=jinja2.StrictUndefined)
        # Ansible's own filter and lookup, as the templates use them.
        env.filters["bool"] = lambda value: str(value).lower() in ("true", "1", "yes", "on")
        env.globals["lookup"] = lambda kind, name: ""
        base = dict(ops_ip="10.10.0.10", gateway_ip="10.10.0.1", ansible_host="10.10.0.30",
                    inventory_hostname="app-demo", db_name="app_demo", installed_backup_config={"stat": {"exists": False}},
                    lab="demo", release="1.0.0", project="app-prod-demo", registry="r", front_tag="v1", back_tag="v1",
                    replicas=2, brand_name="Demo Lab", s3_endpoint="https://s3.lab.test", s3_region="test",
                    bucket="app-demo-media")
        return env.get_template(name).render(**{**base, **variables})

    def test_firewall_of_the_first_vm(self):
        rules = self.render("site-firewall.nft.j2", db_here="True", db_clients="10.10.0.32,10.10.0.33")
        self.assertIn("ip saddr { 10.10.0.32, 10.10.0.33 } return", rules)
        self.assertIn("        tcp dport 3306 jump db_sources\n", rules)
        self.assertIn("ct original proto-dst 3306 jump db_sources\n", rules)

    def test_firewall_without_database_port(self):
        alone = self.render("site-firewall.nft.j2", db_here="True")
        other = self.render("site-firewall.nft.j2", db_here="False", ansible_host="10.10.0.32",
                            db_clients="10.10.0.32,10.10.0.33")
        for rules in (alone, other, self.render("site-firewall.nft.j2")):
            self.assertNotIn("3306", rules)
            self.assertNotIn("db_sources", rules)
            self.assertIn("tcp dport 3000-3003 jump front_sources\n    }\n", rules)

    def test_database_settings(self):
        first = self.render("mysql.env.j2", db_clients="10.10.0.32,10.10.0.33")
        self.assertIn("COMPOSE_FILE=compose.yml:publish.yml\nDB_PUBLISH_IP=10.10.0.30\n", first)
        alone = self.render("mysql.env.j2")
        self.assertNotIn("COMPOSE_FILE", alone)
        self.assertTrue(alone.endswith("OFFSITE_BACKUP=0\n"))

    def test_site_settings(self):
        alone = self.render("env.j2")
        self.assertNotIn("DB_HOST", alone)
        self.assertNotIn("FRONT_PORTS", alone)
        self.assertTrue(alone.endswith("DB_PASSWORD=\n"))
        first = self.render("env.j2", db_host="10.10.0.30", front_ports="3000-3001")
        self.assertNotIn("DB_HOST", first)
        self.assertIn("FRONT_PORTS=3000-3001\n", first)
        other = self.render("env.j2", db_host="10.10.0.30", front_ports="3000-3001", ansible_host="10.10.0.32")
        self.assertIn("DB_HOST=10.10.0.30\n", other)


if __name__ == "__main__":
    unittest.main()
