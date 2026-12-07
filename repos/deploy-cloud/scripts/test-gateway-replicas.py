#!/usr/bin/env python3
"""Regression cases for Docker port discovery and fresh per-slot evidence."""
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


check = runpy.run_path(str(Path(__file__).with_name("check-gateway-replicas.py")))
verify = check["verify"]
front_ports = check["front_ports"]
vm = "192.0.2.30"


class GatewayTest(unittest.TestCase):
    def test_discovers_actual_nonconsecutive_host_ports(self):
        def binding(port):
            return json.dumps({"3000/tcp": [{"HostIp": "0.0.0.0", "HostPort": port},
                                            {"HostIp": "::", "HostPort": port}]})

        with patch.dict(front_ports.__globals__, output=lambda *args: {
            "docker ps": "abc\ndef", "abc": binding("3003"), "def": binding("3001")
        }["docker ps" if args[1] == "ps" else args[-1]]):
            self.assertEqual(front_ports("app-prod-demo", 2, vm), {3003: "abc", 3001: "def"})
            with self.assertRaisesRegex(ValueError, "expected 3"):
                front_ports("app-prod-demo", 3, vm)

    def test_requires_fresh_evidence_from_every_occupied_slot(self):
        ports = {3003: "abc", 3001: "def"}
        baseline = {"gateway_3003": 70, "gateway_3001": 20}
        for last_count, succeeds in ((70, False), (71, True)):
            samples = iter([baseline, {"gateway_3003": last_count, "gateway_3001": 23}])
            with patch.dict(verify.__globals__, front_ports=lambda *args: ports,
                            reply_counts=lambda: next(samples)):
                if succeeds:
                    verify("app-prod-demo", 2, vm, timeout=0)
                else:
                    with self.assertRaisesRegex(ValueError, r"ports \[3003\]"):
                        verify("app-prod-demo", 2, vm, timeout=0)

    def test_replacement_during_check_cannot_inherit_success(self):
        mappings = iter([{3000: "old"}, {3000: "new"}])
        samples = iter([{"gateway_3000": 0}, {"gateway_3000": 1}])
        with patch.dict(verify.__globals__, front_ports=lambda *args: next(mappings),
                        reply_counts=lambda: next(samples)):
            with self.assertRaisesRegex(ValueError, "replicas changed"):
                verify("app-staging", 1, vm, timeout=0)


if __name__ == "__main__":
    unittest.main()
