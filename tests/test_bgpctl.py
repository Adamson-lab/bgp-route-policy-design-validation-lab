from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bgpctl.cli import compile_policies, parse_policy_yaml, run_validate, validate_policy
from ledger.bgp_chain import BgpAuditChain
from scripts.doctor import run_doctor


class TestBgpRoutePolicyLab(unittest.TestCase):
    def test_validate_and_reject_invalid_policies(self) -> None:
        ok, errs = validate_policy({
            "policy_id": "pol-los-edge-65101",
            "peer_asn": 65101,
            "peer_role": "edge-ingress",
            "policy_action": "permit-local-pref",
            "local_pref": 200,
            "med": 50,
            "owner_team": "edge-routing-lagos",
        })
        self.assertTrue(ok, errs)

        bad_ok, bad_errs = validate_policy({
            "policy_id": "p1",
            "peer_asn": 0,
            "peer_role": "unknown-role",
            "policy_action": "drop-all-traffic",
            "local_pref": 9000,
            "med": -5,
            "owner_team": "x",
        })
        self.assertFalse(bad_ok)
        self.assertGreaterEqual(len(bad_errs), 4)

    def test_compile_and_bgp_chain(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "route-policies").mkdir()
            (root / "route-policies" / "sample.yaml").write_text(
                "policy_id: pol-sample-65400\n"
                "peer_asn: 65400\n"
                "peer_role: transit-core\n"
                "policy_action: prepend-as-path\n"
                "local_pref: 120\n"
                "med: 25\n"
                "owner_team: core-net\n",
                encoding="utf-8",
            )
            summary = compile_policies(root)
            self.assertEqual(summary["compiled_count"], 1)
            self.assertTrue(summary["chain_valid"])
            out_path = root / summary["policies"][0]["output"]
            self.assertTrue(out_path.exists())

    def test_doctor_and_validate_on_repo(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(run_doctor(root), 0)
        self.assertEqual(run_validate(root), 0)

    def test_yaml_parser_and_chain_tamper_detection(self) -> None:
        parsed = parse_policy_yaml("active: true\nlocal_pref: 200\nrole: edge-ingress\n")
        self.assertEqual(parsed, {"active": True, "local_pref": 200, "role": "edge-ingress"})

        chain = BgpAuditChain()
        chain.append("init", {"pol": "p1"})
        chain.append("update", {"pol": "p2"})
        self.assertTrue(chain.verify()[0])

        # Mutate first record hash to verify tamper detection.
        chain._records[0] = chain._records[0].__class__(
            seq=1,
            prev_hash="0" * 64,
            event="init",
            payload_json='{"pol":"p1"}',
            record_hash="c" * 64,
        )
        ok, _ = chain.verify()
        self.assertFalse(ok)

    def test_bench_policy_validation(self) -> None:
        sample = {
            "policy_id": "pol-los-edge-65101",
            "peer_asn": 65101,
            "peer_role": "edge-ingress",
            "policy_action": "permit-local-pref",
            "local_pref": 200,
            "med": 50,
            "owner_team": "edge-routing-lagos",
        }
        iters = 2000
        t0 = time.perf_counter()
        for _ in range(iters):
            ok, _ = validate_policy(sample)
            self.assertTrue(ok)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(f"BENCH validate_policy ({iters} ops): {elapsed_ms:.2f} ms ({(elapsed_ms / iters) * 1000:.2f} us/op)")


if __name__ == "__main__":
    unittest.main()
