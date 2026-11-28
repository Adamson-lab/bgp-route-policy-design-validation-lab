import argparse
import json
from pathlib import Path
import sys
from typing import Any

from ledger.bgp_chain import BgpAuditChain

ALLOWED_PEER_ROLES = {"edge-ingress", "transit-core", "customer-peering"}
ALLOWED_ACTIONS = {"permit-local-pref", "prepend-as-path", "deny-bogon"}
REQUIRED_KEYS = {
    "policy_id",
    "peer_asn",
    "peer_role",
    "policy_action",
    "local_pref",
    "med",
    "owner_team",
}


def parse_policy_yaml(text: str) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if val.lower() == "true":
            parsed[key] = True
        elif val.lower() == "false":
            parsed[key] = False
        else:
            try:
                parsed[key] = int(val)
            except ValueError:
                parsed[key] = val
    return parsed


def validate_policy(policy: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    missing = sorted(REQUIRED_KEYS - set(policy.keys()))
    if missing:
        errors.append(f"missing required keys: {', '.join(missing)}")
        return False, errors

    extra = sorted(set(policy.keys()) - REQUIRED_KEYS)
    if extra:
        errors.append(f"unexpected keys: {', '.join(extra)}")

    if len(str(policy["policy_id"])) < 3:
        errors.append("policy_id must be at least 3 characters")

    asn = policy["peer_asn"]
    if type(asn) is not int or asn < 1 or asn > 4294967294:
        errors.append("peer_asn must be an integer between 1 and 4294967294")

    role = str(policy["peer_role"])
    if role not in ALLOWED_PEER_ROLES:
        errors.append(f"unsupported peer_role: {role}")

    action = str(policy["policy_action"])
    if action not in ALLOWED_ACTIONS:
        errors.append(f"unsupported policy_action: {action}")

    # Keep LOCAL_PREF within policy bounds 10..500 to avoid accidental traffic blackholing or override.
    lp = policy["local_pref"]
    if type(lp) is not int or lp < 10 or lp > 500:
        errors.append("local_pref must be an integer between 10 and 500")

    med = policy["med"]
    if type(med) is not int or med < 0 or med > 4294967295:
        errors.append("med must be a 32-bit unsigned integer (0..4294967295)")

    return (len(errors) == 0), errors


def load_policies(policies_dir: Path) -> list[tuple[str, dict[str, Any]]]:
    loaded: list[tuple[str, dict[str, Any]]] = []
    for p in sorted(policies_dir.glob("*.yaml")):
        loaded.append((p.stem, parse_policy_yaml(p.read_text(encoding="utf-8"))))
    return loaded


def compile_policies(root: Path) -> dict[str, Any]:
    policies_dir = root / "route-policies"
    gen_dir = root / "generated"
    chain = BgpAuditChain()
    compiled: list[dict[str, Any]] = []

    for name, policy in load_policies(policies_dir):
        ok, errs = validate_policy(policy)
        if not ok:
            raise ValueError(f"policy {name} invalid: {'; '.join(errs)}")
        role = policy["peer_role"]
        target = gen_dir / role
        target.mkdir(parents=True, exist_ok=True)
        out_path = target / f"{name}.tfvars.json"
        payload = {
            "policy_id": policy["policy_id"],
            "peer_asn": policy["peer_asn"],
            "peer_role": policy["peer_role"],
            "policy_action": policy["policy_action"],
            "local_pref": policy["local_pref"],
            "med": policy["med"],
            "owner_team": policy["owner_team"],
        }
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        rec = chain.append("compiled_bgp_policy", payload)
        compiled.append({
            "name": name,
            "output": str(out_path.relative_to(root)),
            "hash": rec.record_hash,
        })

    chain_ok, _ = chain.verify()
    return {
        "compiled_count": len(compiled),
        "chain_valid": chain_ok,
        "policies": compiled,
    }


def run_validate(root: Path) -> int:
    items = load_policies(root / "route-policies")
    if not items:
        print("x no policy YAML files found in route-policies/")
        return 1
    failed = 0
    for name, policy in items:
        ok, errs = validate_policy(policy)
        if ok:
            print(f"ok {name}: asn={policy['peer_asn']} role={policy['peer_role']} local_pref={policy['local_pref']}")
        else:
            failed += 1
            print(f"x {name}: {'; '.join(errs)}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bgpctl")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("compile")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parents[2]
    if args.cmd == "validate":
        return run_validate(root)
    if args.cmd == "compile":
        try:
            summary = compile_policies(root)
        except ValueError as exc:
            print(f"x {exc}")
            return 1
        print(json.dumps(summary, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
