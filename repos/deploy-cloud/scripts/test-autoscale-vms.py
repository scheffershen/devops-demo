#!/usr/bin/env python3
"""Offline tests of the autoscaler of VMs (guide AUTOSCALE-VMS). GitLab's state, Prometheus and the site are one small
HTTP server on 127.0.0.1; terraform and ansible-playbook are fakes that write down what they were asked."""
import contextlib
import http.server
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / f"scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scale = load("test-scale-vms")      # its Lab: a copy of the scripts in a temporary folder, with fake commands
autoscaler = load("autoscale-vms")
classify = load("tf-plan-guard").classify

ON = scale.edit(scale.SEVERAL, autoscale="on")
FOUR = scale.edit(ON, max_vms=4, vm_ips="10.10.0.30 10.10.0.32 10.10.0.33 10.10.0.34")
TOKEN = "job-token-never-printed"
VM = "module.instance[{}].vsphere_virtual_machine.vm"


class Answers(http.server.BaseHTTPRequestHandler):
    """GitLab's state, Prometheus's API and the site's /versions, from the attributes of the test that runs."""

    def do_GET(self):
        test, url = self.server.test, urlsplit(self.path)
        asked = {key: values[0] for key, values in parse_qs(url.query).items()}
        test.asked.append((url.path, asked, self.headers.get("Authorization")))
        if url.path in test.broken:
            status, body, headers = test.broken[url.path]
        elif url.path.endswith("/terraform/state/demo"):
            status, body, headers = 200, json.dumps(test.state), {}
        elif url.path == "/versions":
            status, body, headers = 200, json.dumps(test.versions), {}
        elif url.path == "/api/v1/query":
            series = [{"metric": {"lab": "demo", "settings": settings}, "value": [0, str(at)]}
                      for settings, at in test.launches]
            status, body, headers = 200, self.success("vector", series), {}
        else:
            points = test.busy if "node_cpu_seconds_total" in asked["query"] else test.ready
            start, step = int(asked["start"]), int(asked["step"])
            points = {host: values[-1 - (int(asked["end"]) - start) // step:] for host, values in points.items()}
            series = [{"metric": {"host": host}, "values": [[start + i * step, str(value)] for i, value in
                                                            enumerate(values) if value is not None]}
                      for host, values in points.items()]
            status, body, headers = 200, self.success("matrix", series), {}
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body.encode())

    @staticmethod
    def success(kind, series):
        return json.dumps({"status": "success", "data": {"resultType": kind, "result": series}})

    def log_message(self, *args):
        pass


class Autoscaler(scale.Lab):
    """Three VMs that serve, 45 % busy for half an hour, the release of instance.yml launched and served."""

    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answers)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.address = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        super().setUp()
        self.server.test = self
        self.asked, self.broken = [], {}
        self.env.update(CI_API_V4_URL=self.address, CI_JOB_TOKEN=TOKEN)
        # terraform and ansible-playbook again: this time they may fail.
        for command, old, new in (("terraform", "apply) echo \"apply\" >> \"$CALLS\"",
                                   "apply) echo \"apply\" >> \"$CALLS\"; exit \"${APPLY_RC:-0}\""),
                                  ("ansible-playbook", "echo \"ansible-playbook $*\" >> \"$CALLS\"",
                                   "echo \"ansible-playbook $*\" >> \"$CALLS\"; case \"$*\" in *door=closed*) "
                                   "exit \"${DRAIN_RC:-0}\" ;; esac")):
            path = self.repo / "bin" / command
            body = path.read_text()
            self.assertIn(old, body)
            path.write_text(body.replace(old, new))
        self.lab(ON)
        self.vms(3)
        self.load(45)
        self.versions = {"front": "v1.0.0", "back": "v1.0.0"}
        self.launches = [("an-older-launch", 1), (self.fingerprint(), 2)]

    def vms(self, count, again=(), attributes=True):
        """Terraform's state with that many VMs, all of them serving for half an hour."""
        names = ["app-demo", "app-demo-2", "app-demo-3", "app-demo-4"][:count]
        self.state = {"version": 4, "outputs": {}, "resources": [
            {"module": "module.instance[0]", "mode": "data", "type": "vsphere_network", "name": "net", "instances": [{}]}
        ] + [{"module": f"module.instance[{i}]", "mode": "managed", "type": "vsphere_virtual_machine", "name": "vm",
              "instances": [{"attributes": {"name": name}, **({"status": "tainted"} if i in again else {})}]}
             for i, name in enumerate(names)]}
        self.ready = {name: [2] * 31 for name in names}

    def load(self, busy):
        """The same load on every VM: one number, or the 31 points of the last half hour."""
        points = busy if isinstance(busy, list) else [busy] * 31
        self.busy = {name: list(points) for name in self.ready}

    @contextlib.contextmanager
    def inside(self, **variables):
        """In the lab's folder, with the job's variables, Prometheus and the site at the small server."""
        folder = os.getcwd()
        os.chdir(self.repo)
        try:
            with mock.patch.dict(os.environ, {**self.env, "no_proxy": "*", **variables}, clear=True), \
                    mock.patch.object(autoscaler, "PROMETHEUS", self.address), \
                    mock.patch.object(autoscaler, "SITE", self.address):
                yield
        finally:
            os.chdir(folder)

    def fingerprint(self):
        with self.inside():
            return autoscaler.fingerprint("demo", autoscaler.flat("clients/demo/instance.yml"))

    def run_autoscaler(self, *options, **variables):
        """(what it printed, lancer.env as a dictionary, or None when there is none)."""
        said = io.StringIO()
        with self.inside(**variables), contextlib.redirect_stdout(said):
            try:
                autoscaler.main(["demo", *options])
            except SystemExit as stop:
                self.assertIsInstance(stop.code, str, stop.code)    # a sentence: the job fails, and says why
                print(stop.code)
        self.assertNotIn(TOKEN, said.getvalue())
        path = self.repo / "lancer.env"
        lines = path.read_text().splitlines() if path.exists() else None
        return said.getvalue(), lines if lines is None else dict(line.split("=") for line in lines)

    def decides(self, decision, mode, vms, retire=False, *options, **variables):
        said, file = self.run_autoscaler(*options, **variables)
        self.assertIn(f"-> {decision}\n", said)
        self.assertLess(abs(int(file.pop("APP_DATE")) - time.time()), 30)
        self.assertEqual(file, {"APP_LAB": "demo", "APP_MODE": mode, "APP_VMS": str(vms),
                                **({"APP_RETIRER_VM": "1"} if retire else {})}, said)
        return said

    def decides_nothing(self, message):
        (self.repo / "lancer.env").write_text("APP_LAB=demo\nAPP_MODE=appliquer\n")     # an earlier one, left there
        said, file = self.run_autoscaler()
        self.assertIn("NOTHING IS DECIDED", said)
        self.assertIn(message, said)
        self.assertIsNone(file)


class RuleTest(Autoscaler):
    """D5, D6, D13: up at once, down by one after a calm half hour, between the floor and the ceiling."""

    def test_keep(self):
        said = self.decides("keep 3", "plan", 3)
        self.assertTrue(said.startswith("lab demo: between 2 and 3 VMs, 60 % busy per VM, measure over 10 min, "
                                        "remove a VM after 30 min of low load\n"))
        self.assertRegex(said, r"\n\d\d:\d\d:\d\d    45\.0 % busy  3 VMs up  -> keep 3\n")
        self.assertIn(": 3 VMs up, 45.0 % busy over 10 min\n", said)
        self.assertRegex(said, r"  lancer.env: APP_LAB=demo · APP_MODE=plan · APP_VMS=3 · APP_DATE=\d+\n$")

    def test_what_is_asked_to_prometheus(self):
        self.run_autoscaler()
        busy = next(asked for _, asked, _ in self.asked if "node_cpu" in asked.get("query", ""))
        self.assertIn('host=~"app-demo|app-demo-2|app-demo-3"}[10m]', busy["query"])     # never a lab named demo2
        self.assertEqual(int(busy["end"]) - int(busy["start"]), 1800)
        self.assertEqual(busy["step"], "60")
        ready = next(asked for _, asked, _ in self.asked if "app_replica_ready" in asked.get("query", ""))
        self.assertIn('project="app-prod-demo"', ready["query"])
        # The job's token is for GitLab alone.
        self.assertEqual([bool(token) for path, _, token in self.asked], ["/terraform/" in path for path, _, _ in self.asked])

    def test_up_at_once(self):
        self.vms(2)
        # Low until a minute ago, and one VM has just come: neither matters on the way up.
        self.ready["app-demo-2"] = [None] * 25 + [2] * 6
        self.load([5] * 30 + [80])
        self.decides("scale up to 3", "appliquer", 3)

    def test_up_all_at_once(self):
        self.lab(FOUR)
        self.vms(2)
        self.load(100)
        self.launches = [(self.fingerprint(), 1)]
        self.decides("scale up to 4", "appliquer", 4)

    def test_ceiling(self):
        self.load(86)
        self.decides("keep 3 (5 wanted: the ceiling)", "plan", 3)
        self.vms(2)
        self.load(100)
        self.decides("scale up to 3 (4 wanted: the ceiling)", "appliquer", 3)

    def test_floor(self):
        self.vms(2)
        self.load(0)
        self.decides("keep 2", "plan", 2)
        self.lab(scale.edit(ON, min_vms=3))     # the floor was raised: no load is needed
        self.decides("scale up to 3", "appliquer", 3)

    def test_down_by_one_after_the_calm(self):
        self.load(26)
        said = self.decides("scale down to 2", "appliquer", 2, True)
        self.assertIn("  last 30 min: low load for 30 min · 3 VMs, unchanged for 30 min\n", said)
        self.lab(FOUR)
        self.vms(4)
        self.load(5)
        self.launches = [(self.fingerprint(), 1)]
        self.decides("scale down to 3", "appliquer", 3, True)

    def test_down_waits(self):
        for minutes in (0, 10, 29):
            self.load([50] * (30 - minutes) + [26] * (minutes + 1))
            self.decides(f"low load for {minutes} min of 30 min: keep 3", "plan", 3)
        self.load(26)
        for minutes in (0, 20, 29):
            self.ready["app-demo-3"] = [None] * (30 - minutes) + [2] * (minutes + 1)
            self.decides(f"3 VMs for {minutes} min of 30 min: keep 3", "plan", 3)

    def test_a_removal_starts_the_calm_again(self):
        self.lab(scale.edit(ON, min_vms=1))
        self.vms(2)
        self.load(10)
        self.launches = [(self.fingerprint(), 1)]
        self.ready["app-demo-3"] = [2] * 11 + [None] * 20      # gone 20 minutes ago, no longer in the state
        self.decides("2 VMs for 19 min of 30 min: keep 2", "plan", 2)

    def test_a_gap_is_not_a_low_load(self):
        self.load(26)
        self.busy["app-demo-2"][20] = None      # one VM, one minute
        self.decides("low load for 9 min of 30 min: keep 3", "plan", 3)
        self.load(26)
        for points in self.ready.values():
            points[5] = None
        self.decides("3 VMs for 24 min of 30 min: keep 3", "plan", 3)

    def test_edges(self):
        for vms, busy, decision, mode, new in ((2, 60, "keep 2", "plan", 2), (2, 60.1, "scale up to 3", "appliquer", 3),
                                               (3, 40.1, "keep 3", "plan", 3), (3, 60, "keep 3", "plan", 3),
                                               (3, 60.1, "keep 3 (4 wanted: the ceiling)", "plan", 3)):
            with self.subTest(vms=vms, busy=busy):
                self.vms(vms)
                self.load(busy)
                self.decides(decision, mode, new)
        self.load(40)
        self.decides("scale down to 2", "appliquer", 2, True)
        self.load(-0.4)     # rate() may pass 0 by a little
        self.decides("scale down to 2", "appliquer", 2, True)

    def test_options(self):
        self.vms(2)
        self.decides("scale up to 3", "appliquer", 3, False, "--target", "44")
        self.vms(3)
        self.load([50] * 20 + [26] * 11)
        self.decides("scale down to 2", "appliquer", 2, True, "--cooldown", "10")
        for wrong in (["--target", "0"], ["--target", "101"], ["--cooldown", "0"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit), self.inside():
                autoscaler.main(["demo", *wrong])

    def test_preview(self):
        self.load(26)
        self.decides("scale down to 2", "plan", 2, True, PLAN_SEULEMENT="1")
        said, file = self.run_autoscaler(PLAN_SEULEMENT="yes")
        self.assertIsNone(file)

    def test_off_or_absent_does_nothing(self):
        for manifest in (scale.SEVERAL, scale.edit(ON, autoscale="off"), scale.ONE_VM):
            self.lab(manifest)
            self.asked.clear()
            said, file = self.run_autoscaler()
            self.assertEqual(file, {"APP_LAB": "demo", "APP_MODE": "plan"})
            self.assertEqual(self.asked, [])


class AnswersTest(Autoscaler):
    """An empty, partial or failed answer decides nothing, and leaves no lancer.env."""

    STATE = "/projects/1/terraform/state/demo"
    RANGE = "/api/v1/query_range"

    def test_prometheus_fails(self):
        warned = json.dumps({"status": "success", "warnings": ["a part is missing"], "data": {"result": []}})
        for status, body in ((500, ""), (503, "{}"), (200, "<html>"), (200, ""), (200, "[]"), (200, '{"status":"error"}'),
                             (200, warned), (200, '{"status":"success"}'),
                             (200, '{"status":"success","data":{"result":[{"metric":{},"values":[[0,"1"]]}]}}'),
                             (200, '{"status":"success","data":{"result":[{"metric":{"host":"app-demo"},"values":[[%d,"2"]]}]}}'
                              % (time.time() - 1860)), (302, "")):
            with self.subTest(status=status, body=body):
                self.broken = {self.RANGE: (status, body, {"Location": "/versions"} if status == 302 else {})}
                self.decides_nothing("")

    def test_nobody_answers(self):
        self.broken = {}
        with mock.patch.object(self, "address", "http://127.0.0.1:9"):
            self.decides_nothing("")

    def test_empty_or_partial_measure(self):
        self.ready = {}
        self.decides_nothing("Prometheus knows no VM that serves")
        self.vms(3)
        for value in (None, "NaN", "+Inf", 250, -40):
            self.load(45)
            self.busy["app-demo-2"][-1] = value
            self.decides_nothing("Prometheus does not know how busy every VM is")
        del self.busy["app-demo-2"]
        self.decides_nothing("Prometheus does not know how busy every VM is")
        self.busy = {}
        self.decides_nothing("Prometheus does not know how busy every VM is")

    def test_the_state_fails(self):
        for status, body in ((401, ""), (500, "{}"), (200, "not JSON"), (200, "{}"), (200, '{"version":3}'),
                             (200, '{"version":4}'), (200, "")):
            with self.subTest(status=status, body=body):
                self.broken = {self.STATE: (status, body, {})}
                self.decides_nothing("")
        for status in (204, 404):
            self.broken = {self.STATE: (status, "", {})}
            self.decides_nothing("no VM in Terraform's state")

    def test_the_token_stays_in_gitlab(self):
        self.broken = {self.STATE: (302, "", {"Location": f"{self.address}/versions"})}
        self.decides_nothing("Terraform's state cannot be read (HTTP 302)")
        self.assertEqual([path for path, _, _ in self.asked], [self.STATE])

    def test_a_vm_to_make_again_waits_for_a_person(self):
        self.vms(3, again=[2])
        self.decides_nothing("Terraform will destroy app-demo-3 and make it again")
        self.vms(3)
        self.state["resources"][2]["instances"].append({"deposed": "0a1b2c3d", "attributes": {"name": "app-demo-2"}})
        self.decides_nothing("Terraform will destroy app-demo-2 and make it again")

    def test_an_odd_state(self):
        self.vms(3)
        del self.state["resources"][2]      # app-demo-2 is not in it any more
        self.decides_nothing("not numbered or named one after the other")
        self.vms(3)
        self.state["resources"][3]["instances"][0]["attributes"]["name"] = "app-other"
        self.decides_nothing("not numbered or named one after the other")
        self.vms(3)
        self.state["resources"][3]["module"] = "module.other"
        self.decides_nothing("a VM this lab does not know")
        self.vms(4)
        self.decides_nothing("4 VMs exist, more than max_vms (3)")

    def test_a_silent_agent_never_removes_a_vm(self):
        """The number comes from Terraform's state: a VM whose agent stopped still exists."""
        self.load(26)
        del self.ready["app-demo-3"], self.busy["app-demo-3"]
        self.decides("keep 3, again: app-demo-3 not ready", "appliquer", 3)


class PersonTest(Autoscaler):
    """D16, D17: the number changes, never the release; a chain that stopped half way starts again."""

    def setUp(self):
        super().setUp()
        self.vms(2)
        self.load(80)

    def test_a_release_not_launched(self):
        (self.repo / "releases/1.1.0.yml").write_text("front: v1.1.0\nback: v1.0.0\n")
        self.lab(scale.edit(ON, release="1.1.0"))
        self.decides("keep 2: a release waits for a person: 1.1.0 (not done: scale up to 3)", "plan", 2)

    def test_a_setting_not_launched(self):
        waits = "keep 2: a change of the lab's settings waits for a person (not done: scale up to 3)"
        self.lab(scale.edit(ON, replicas=1))
        self.decides(waits, "plan", 2)
        self.lab(ON)
        self.decides("scale up to 3", "appliquer", 3)
        (self.repo / "compose/prod").mkdir()
        (self.repo / "compose/prod/compose.yml").write_text("services: {}\n")
        self.decides(waits, "plan", 2)

    def test_the_numbers_are_not_a_setting(self):
        self.lab("# a comment\n" + scale.edit(ON, vms=2, min_vms=1))
        self.decides("scale up to 3", "appliquer", 3)

    def test_the_first_launch_is_a_person_s(self):
        self.launches = []
        self.decides("keep 2: no launch is known yet: a person clicks demo:lancer once (not done: scale up to 3)",
                     "plan", 2)

    def test_the_site_does_not_answer(self):
        for status, body in ((503, ""), (200, "<html>"), (200, "")):
            self.broken = {"/versions": (status, body, {})}
            self.decides_nothing("the site")

    def test_keep_asks_the_site_nothing(self):
        self.load(45)
        self.decides("keep 2", "plan", 2)
        self.assertNotIn("/versions", [path for path, _, _ in self.asked])

    def test_repair(self):
        self.vms(3)
        self.load(26)       # a low load, and a VM that does not serve: the VM first
        for points in (None, [None] * 31, [0] * 31):
            self.ready.pop("app-demo-3", None)
            if points:
                self.ready["app-demo-3"] = points
            said = self.decides("keep 3, again: app-demo-3 not ready", "appliquer", 3)
            self.assertIn("  2 of 3 VMs up  -> keep 3", said)
        self.versions = {"front": "v0.9.0", "back": "v1.0.0"}
        self.decides("keep 3: a release waits for a person: 1.0.0 (not done: keep 3, again: app-demo-3 not ready)",
                     "plan", 3)


class ChainTest(Autoscaler):
    """D7, D8, D15: what the three jobs do with lancer.env, and the number of VMs a person's launch keeps."""

    ENV = "APP_LAB=demo\nAPP_MODE=appliquer\n"

    def step(self, step, text=None, success=True, **variables):
        if text is not None:
            (self.repo / "lancer.env").write_text(text)
        self.calls.unlink(missing_ok=True)
        return self.run_job(["scripts/prod-chaine.sh", "demo", step], success, **variables)

    def decision(self, vms, retire=False, age=0, mode="appliquer"):
        return (f"APP_LAB=demo\nAPP_MODE={mode}\nAPP_VMS={vms}\n" + "APP_RETIRER_VM=1\n" * retire
                + f"APP_DATE={int(time.time()) - age}\n")

    def hosts(self):
        return [line.split()[0] for line in self.calls_text().splitlines() if "ansible_host=" in line]

    def test_infra_takes_the_autoscaler_s_number(self):
        result = self.step("infra", self.decision(2))
        self.assertIn("plan of the VMs of demo (2)", result.stdout)
        self.assertIn('vms=2 ips=["10.10.0.30","10.10.0.32","10.10.0.33"]', self.calls_text())
        self.assertNotIn("apply", self.calls_text())

    def test_socle_and_deployer_take_the_vms_that_exist(self):
        self.vms(2)
        for step, words in (("socle", "-e vms_expected=app-demo:1,app-demo-2:1,app-demo-3:0"),
                            ("deployer", f"-e launched_settings={self.fingerprint()} -e launched_at=")):
            # Its decision is old by then: a VM takes minutes, and only infra asks for the age.
            self.step(step, self.decision(3, age=4000))
            self.assertEqual(self.hosts(), ["app-demo", "app-demo-2"])
            self.assertIn(words, self.calls_text())

    def test_a_person_s_launch_keeps_the_number(self):
        for exist, number in ((2, 2), (3, 3), (1, 3), (0, 3)):      # fewer than the floor: `vms`, where it starts
            self.vms(exist)
            result = self.step("infra", self.ENV)
            self.assertIn(f"plan of the VMs of demo ({number})", result.stdout)
        self.vms(4)
        self.assertIn("4 VMs exist, more than max_vms (3)", self.step("infra", self.ENV, success=False).stderr)
        self.broken = {AnswersTest.STATE: (500, "", {})}
        for step in ("infra", "socle", "deployer"):
            self.step(step, self.ENV, success=False)
            self.assertEqual(self.calls_text(), "")

    def test_without_autoscale_nothing_changes(self):
        self.lab(scale.SEVERAL)
        self.asked.clear()
        self.assertIn("plan of the VMs of demo (3)", self.step("infra", self.ENV).stdout)
        for step in ("socle", "deployer"):
            self.step(step, self.ENV)
            self.assertNotRegex(self.calls_text(), "vms_expected|launched")
        self.assertEqual(self.asked, [])
        self.step("infra", self.decision(2), success=False)

    def test_age(self):
        for retire in (False, True):
            for age in (601, 50000, -3600):
                result = self.step("infra", self.decision(2, retire, age), success=False)
                self.assertIn("minutes old, 10 at most", result.stderr)
                self.assertEqual(self.calls_text(), "")
            self.step("infra", self.decision(2, retire, 580))
        self.step("infra", self.decision(3, age=5000, mode="plan"))

    def test_refused_files(self):
        now = int(time.time())
        good = self.decision(2, True)
        for text in (good + "APP_VMS=2\n", good + "APP_RETIRER_VM=1\n", good + f"APP_DATE={now}\n",
                     good + "APP_REMPLACER_VM=1\n", good + "APP_OTHER=1\n", good.replace("RETIRER_VM=1", "RETIRER_VM=2"),
                     self.ENV + "APP_VMS=2\n", self.ENV + f"APP_DATE={now}\n", self.ENV + "APP_RETIRER_VM=1\n",
                     self.ENV + f"APP_VMS=0\nAPP_DATE={now}\n", self.ENV + f"APP_VMS=two\nAPP_DATE={now}\n",
                     self.ENV + "APP_VMS=2\nAPP_DATE=\n", self.ENV + f"APP_VMS=\nAPP_DATE={now}\n",
                     self.decision(1), self.decision(4), self.decision(9)):
            with self.subTest(text=text):
                self.assertIn("RIEN N'EST APPLIQUÉ", self.step("infra", text, success=False).stderr)
        self.assertEqual(self.calls_text(), "")

    def test_the_whole_way(self):
        """The autoscaler's own file, read by the chain: down, drained, then applied."""
        self.load(26)
        self.run_autoscaler()
        self.fixture((VM.format(2), ["delete"], None))
        result = self.step("infra")
        self.assertIn(f"{VM.format(2)}: delete, the newest VM: allowed (APP_RETIRER_VM)", result.stdout)
        self.assertLess(result.stdout.index("===== Ansible: drain app-demo-3 ====="),
                        result.stdout.index("===== Terraform: apply ====="))
        calls = self.calls_text().splitlines()
        self.assertTrue(calls[-3].startswith("app-demo-3 ansible_host=10.10.0.33 "))
        self.assertTrue(calls[-2].startswith("ansible-playbook -i inventory.ini ansible/drain.yml -e door=closed "
                                             "-e db_host=10.10.0.30 -e ops_ip=10.10.0.10 -e gateway_ip=10.10.0.1"))
        self.assertEqual(calls[-1], "apply")

    def test_not_drained_not_removed(self):
        self.fixture((VM.format(2), ["delete"], None))
        result = self.step("infra", self.decision(2, True), success=False, DRAIN_RC="2")
        self.assertIn("app-demo-3 is not drained: nothing is removed.", result.stderr)
        self.assertNotIn("\napply", self.calls_text())

    def test_the_apply_fails_after_the_drain(self):
        self.fixture((VM.format(2), ["delete"], None))
        self.step("infra", self.decision(2, True), success=False, APPLY_RC="1")
        doors = re.findall(r"door=\w+|^apply", self.calls_text(), re.M)
        self.assertEqual(doors, ["door=closed", "apply", "door=open"])

    def test_no_drain_without_a_removal(self):
        for vms, changes in ((3, [(VM.format(2), ["create"], None)]), (2, [])):
            self.fixture(*changes)
            self.step("infra", self.decision(vms, retire=not changes))
            self.assertNotIn("drain.yml", self.calls_text())
        self.fixture((VM.format(2), ["delete"], None))
        result = self.step("infra", self.decision(2, True, mode="plan"))
        self.assertIn("Plan only: nothing is applied.", result.stdout)
        self.assertNotIn("drain.yml", self.calls_text())

    def test_media_is_only_looked_at(self):
        """A managed bucket is not the number of VMs: the autoscaler's launch plans it and applies nothing."""
        self.lab(ON + "media: terraform\n")
        (self.repo / "terraform/media").mkdir()
        self.fixture(("module.media.bucket", ["update"], None))
        media = self.repo / "scripts/client-media.sh"
        media.write_text('provision_media() { echo "media: $1 $2"; }\n')
        self.assertIn("media: demo plan", self.step("infra", self.decision(3), success=False).stdout)
        self.assertIn("media: demo appliquer", self.step("infra", self.ENV, success=False).stdout)


class GuardTest(Autoscaler):
    """D9: with the autoscaler's launch, one plain delete of the newest VM; everything else as before."""

    def verdict(self, changes, vms=None, retire=False, outputs=None):
        plan = {"format_version": "1.2", "output_changes": outputs or {}, "resource_changes": [
            {"address": address, "type": "vsphere_virtual_machine", **more,
             "change": {"actions": actions, "before": {"num_cpus": 2}, "after": {"num_cpus": 4}}}
            for address, actions, more in changes]}
        with contextlib.redirect_stdout(io.StringIO()):
            return classify(plan, vms, retire)

    def test_one_removal_passes(self):
        newest = (VM.format(2), ["delete"], {"action_reason": "delete_because_no_module"})
        same = [(VM.format(i), ["no-op"], {}) for i in (0, 1)]
        self.assertEqual(self.verdict(same + [newest], 2, True, {"names": {"actions": ["update"]}}), 4)
        # The same plan, without the flag or in a person's launch.
        self.assertEqual(self.verdict(same + [newest], 2), 3)
        self.assertEqual(self.verdict(same + [newest]), 3)

    def test_every_other_removal_is_refused(self):
        for changes, vms in (
            ([(VM.format(0), ["delete"], {})], 1), ([(VM.format(0), ["delete"], {})], 2),
            ([(VM.format(1), ["delete"], {})], 2), ([(VM.format(3), ["delete"], {})], 2),
            ([(VM.format(2), ["delete"], {}), (VM.format(3), ["delete"], {})], 2),
            ([(VM.format(2), ["delete"], {}), (VM.format(1), ["delete"], {})], 2),
            ([(VM.format(2), ["delete", "create"], {})], 2), ([(VM.format(2), ["create", "delete"], {})], 2),
            ([(VM.format(2), ["delete"], {"deposed": "0a1b2c3d"})], 2),
            ([(VM.format(2), ["delete"], {"previous_address": VM.format(0)})], 2),
            ([("module.other[2].vsphere_virtual_machine.vm", ["delete"], {})], 2),
            ([(VM.format(2), ["delete"], {}), (VM.format(1), ["create"], {})], 2),
            ([(VM.format(2), ["delete"], {}), (VM.format(0), ["update"], {})], 2),
            ([(VM.format(2), ["delete"], {}), (VM.format(0), ["delete", "create"], {})], 2),
        ):
            with self.subTest(changes=changes, vms=vms):
                self.assertEqual(self.verdict(changes, vms, True), 3)
                self.assertEqual(self.verdict(changes, vms), 3)

    def test_only_the_number_changes(self):
        create = [(VM.format(i), ["create"], {}) for i in (0, 1, 2, 3)]
        self.assertEqual(self.verdict(create[1:3], 3), 0)
        self.assertEqual(self.verdict(create[2:4], 3), 3)       # one more than decided
        self.assertEqual(self.verdict(create[:1], 3), 3)        # app-demo would be born empty
        resize = [(VM.format(1), ["update"], {})]
        self.assertEqual(self.verdict(resize), 0)               # a person's launch, as before
        self.assertEqual(self.verdict(resize, 3), 3)            # merged, not launched: not the autoscaler's
        self.assertEqual(self.verdict([], 3), 10)
        self.assertEqual(self.verdict([], 2, True), 10)
        self.assertEqual(self.verdict([], 3, outputs={"names": {"actions": ["update"]}}), 0)

    def test_the_command(self):
        self.fixture((VM.format(2), ["delete"], None))
        for options, code in (([], 3), (["2"], 3), (["2", "retire"], 4), (["1", "retire"], 3), (["0", "retire"], 1),
                              (["two"], 1), (["2", "yes"], 1)):
            result = subprocess.run(["python3", str(ROOT / "scripts/tf-plan-guard.py"), *options],
                                    input=self.plan.read_text(), capture_output=True, text=True)
            self.assertEqual(result.returncode, code, options)

    def test_blocked_in_the_job(self):
        (self.repo / "lancer.env").write_text(f"APP_LAB=demo\nAPP_MODE=appliquer\nAPP_VMS=2\nAPP_DATE={int(time.time())}\n")
        self.fixture((VM.format(2), ["delete"], None))
        result = self.run_job(["scripts/prod-chaine.sh", "demo", "infra"], success=False)
        self.assertIn(f"{VM.format(2)}: delete\nReview the destructive or placement changes above.\n", result.stdout)
        self.assertIn("Automatic apply blocked for app-demo.", result.stderr)
        self.assertNotIn("apply\n", self.calls_text())


class ValidateTest(Autoscaler):
    def test_autoscale(self):
        self.assertIn("demo ok (release 1.0.0, 3 VMs (2 to 3), autoscale on)",
                      self.run_job(["scripts/validate.sh"]).stdout)
        self.lab(scale.edit(ON, autoscale="off"))
        self.assertIn("demo ok (release 1.0.0, 3 VMs (2 to 3))", self.run_job(["scripts/validate.sh"]).stdout)
        self.lab(scale.edit(ON, autoscale="yes"))
        self.assertIn("autoscale 'yes' must be on or off", self.run_job(["scripts/validate.sh"], success=False).stderr)
        self.lab(scale.edit(scale.ONE_VM, autoscale="on"))
        self.assertIn("autoscale: on needs vms", self.run_job(["scripts/validate.sh"], success=False).stderr)


class PipelineTest(unittest.TestCase):
    """D2, D3: which jobs a pipeline has, read from the YAML files as they are."""

    @classmethod
    def setUpClass(cls):
        text = (ROOT / ".gitlab-ci.yml").read_text(encoding="utf-8")
        lab = (ROOT / "ci/labo.yml").read_text(encoding="utf-8").split("\n---\n")[1]
        cls.blocks = {}
        for part in [lab.replace("$[[ inputs.lab ]]", name) for name in ("demo", "scratch")] + [text]:
            for name, body in re.findall(r"^([\w.][\w.:-]*):[ ]*\n((?:(?:[ ].*|#.*)?\n)+)", part, re.M):
                # The main file completes a job of ci/labo.yml: its keys come first.
                cls.blocks[name] = body + cls.blocks.get(name, "")

    def rules(self, name):
        """The conditions of a job: its own, a !reference's or its parent's; [] when it has none."""
        body = self.blocks[name]
        reference = re.search(r"^  rules: !reference \[(\S+), rules\]$", body, re.M)
        if reference:
            return self.rules(reference[1])
        own = re.search(r"^  rules:\n((?:    .*\n)+)", body, re.M)
        if own:
            return re.findall(r"^    - if: '(.*)'$", own[1], re.M)
        parent = re.search(r"^  extends: (\S+)$", body, re.M)
        return self.rules(parent[1]) if parent else []

    @staticmethod
    def true(condition, variables):
        words = re.sub(r"\$(\w+)", lambda word: repr(variables.get(word[1], "")), condition)
        return bool(eval(words.replace("&&", " and ").replace("||", " or "), {"__builtins__": {}}))

    def jobs(self, source, branch="main", **variables):
        variables = {"CI_PIPELINE_SOURCE": source, "CI_COMMIT_BRANCH": branch, **variables}
        names = {name for name, body in self.blocks.items() if not name.startswith(".")
                 and re.search(r"^  (script|extends):", body, re.M) and name != "default"}
        present = {name for name in names if not self.rules(name)
                   or any(self.true(rule, variables) for rule in self.rules(name))}
        for name in present:        # GitLab refuses a pipeline where a job needs one that is not there
            needs = re.search(r"^  needs:((?: \[.*\]\n)|(?:\n(?:    .*\n)+))", self.blocks[name], re.M)
            for line in re.split(r"\n|, (?![^{]*\})", needs[1]) if needs else []:
                needed = re.search(r'(?:job: )?"?([a-z][\w:-]*:?[\w-]*)"?', line.replace("- {job:", "").strip("[] -"))
                if needed and "optional: true" not in line:
                    self.assertIn(needed[1], present, f"{name} needs it")
        return present

    CHECKS = {"validate", "safeguards", "replicas:validate", "media:validate"}
    STAGING = {"prepare", "infra:staging", "deploy:staging", "e2e:staging", "release:record", "ops:apply"}

    @staticmethod
    def chain(lab, first):
        return {f"{lab}:{step}" for step in (first, "infra", "socle", "deployer")}

    def test_a_push_on_main_as_before(self):
        everything = (self.CHECKS | self.STAGING | self.chain("demo", "lancer") | self.chain("scratch", "lancer")
                      | {"scratch:verify-media"})
        self.assertEqual(self.jobs("push"), everything)
        self.assertEqual(self.jobs("web"), everything)
        self.assertEqual(self.jobs("web", AUTOSCALE="demo"), everything)      # the variable alone starts nothing

    def test_a_merge_request_as_before(self):
        self.assertEqual(self.jobs("merge_request_event", branch=""), self.CHECKS)
        self.assertEqual(self.jobs("push", branch="a-branch"), self.CHECKS)

    def test_a_schedule_runs_one_lab_only(self):
        self.assertEqual(self.jobs("schedule", AUTOSCALE="demo"), self.chain("demo", "autoscale"))
        self.assertEqual(self.jobs("schedule", AUTOSCALE="scratch"),
                         self.chain("scratch", "autoscale") | {"scratch:verify-media"})

    def test_a_schedule_without_a_lab_runs_nothing(self):
        for variables in ({}, {"AUTOSCALE": "demo2"}, {"AUTOSCALE": ""}):
            self.assertEqual(self.jobs("schedule", **variables), set())
        self.assertEqual(self.jobs("schedule", branch="a-branch", AUTOSCALE="demo"), set())

    def test_the_autoscaler_s_job(self):
        job = self.blocks["demo:autoscale"]
        self.assertIn('    - python3 scripts/autoscale-vms.py "demo" --target 60 --cooldown 30\n', job)
        self.assertIn("    paths: [lancer.env]\n", job)
        self.assertNotIn("when: manual", job)
        self.assertIn("  resource_group: prod-demo\n", self.blocks[".labo-demo"])
        self.assertEqual((autoscaler.TARGET, autoscaler.COOLDOWN, autoscaler.WINDOW), (60, 30, 10))


class DrainTest(unittest.TestCase):
    """D11: the VM's firewall refuses new connections, the open ones finish. pfSense is not touched."""

    def wait(self, connections):
        with scale.tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "nf_conntrack"
            if connections is not None:
                path.write_text("".join(line + "\n" for line in connections))
            return subprocess.run(["sh", str(ROOT / "scripts/drain-wait.sh"), "10.10.0.1", str(path), "0"],
                                  capture_output=True, text=True, check=True).stdout

    def test_wait(self):
        line = "ipv4     2 tcp      6 431999 {} src={} dst=10.10.0.33 sport=40000 dport={} src=172.18.0.5 dst={} sport=3000 dport=40000 [ASSURED] mark=0 use=2"
        others = [line.format("TIME_WAIT", "10.10.0.1", 3000, "10.10.0.1"), line.format("ESTABLISHED", "10.10.0.10", 22, "10.10.0.10"),
                  line.format("ESTABLISHED", "10.10.0.10", 3000, "10.10.0.10"), line.format("ESTABLISHED", "10.10.0.1", 30001, "10.10.0.1")]
        self.assertEqual(self.wait([]), "0 open connections after 10 s\n")
        self.assertEqual(self.wait(others), "0 open connections after 10 s\n")
        still = [line.format("ESTABLISHED", "10.10.0.1", port, "10.10.0.1") for port in (3000, 3001)]
        self.assertEqual(self.wait(others + still), "2 open connections after 60 s\n")
        self.assertEqual(self.wait(None), "open connections not counted, after 60 s\n")

    def test_the_playbook(self):
        """Without Ansible: its order, and that it never writes the usual rules."""
        text = (ROOT / "ansible/drain.yml").read_text(encoding="utf-8")
        order = ["ansible_host != db_host", "dest: /run/app-lab-drain.nft", "--on-active=15min",
                 "nft -f /run/app-lab-drain.nft", "drain-wait.sh {{ gateway_ip }}", "rescue:", "door == 'open'"]
        self.assertEqual(sorted(order, key=text.index), order)
        tasks = text.split("  tasks:")[1]
        self.assertNotIn("/etc/app-lab-site.nft", tasks)
        self.assertEqual(tasks.count("systemctl reload app-lab-site-firewall.service"), 3)

    @unittest.skipUnless(scale.jinja2, "needs jinja2 (pip install jinja2), as Ansible renders the templates")
    def test_templates(self):
        render = scale.TemplateTest.render
        usual = render(self, "site-firewall.nft.j2", ansible_host="10.10.0.33", db_here="False")
        leaving = render(self, "site-firewall.nft.j2", ansible_host="10.10.0.33", db_here=False, draining=True)
        self.assertNotIn("ct state new", usual)
        self.assertEqual(usual, render(self, "site-firewall.nft.j2", ansible_host="10.10.0.33", db_here="False", draining=False))
        self.assertIn("        ct state new drop\n        ip saddr 10.10.0.1 return\n        drop\n", leaving)
        self.assertEqual(leaving.count("ct state new"), 1)      # SSH, for the runner, stays open
        self.assertEqual(render(self, "vms-expected.prom.j2", vms_expected="app-demo:1,app-demo-3:0"),
                         '# TYPE app_vm_expected gauge\napp_vm_expected{vm="app-demo"} 1\napp_vm_expected{vm="app-demo-3"} 0\n')


if __name__ == "__main__":
    unittest.main()
