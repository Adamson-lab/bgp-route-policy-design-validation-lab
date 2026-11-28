import json
from pathlib import Path
import sys


def run_doctor(root: Path) -> int:
    failures: list[str] = []
    cfg_path = root / "config" / "bgp_policy_defaults.json"
    schema_path = root / "schema" / "bgp_route_policy.schema.json"
    pol_dir = root / "route-policies"

    if not cfg_path.exists():
        failures.append("x missing config/bgp_policy_defaults.json")
    else:
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if cfg.get("max_local_pref") != 500:
                failures.append("x max_local_pref must equal 500 in config/bgp_policy_defaults.json")
        except Exception as exc:
            failures.append(f"x invalid json in config/bgp_policy_defaults.json: {exc}")

    if not schema_path.exists():
        failures.append("x missing schema/bgp_route_policy.schema.json")
    else:
        try:
            json.loads(schema_path.read_text(encoding="utf-8"))
        except Exception as exc:
            failures.append(f"x invalid json in schema/bgp_route_policy.schema.json: {exc}")

    manifests = sorted(pol_dir.glob("*.yaml")) if pol_dir.exists() else []
    if not manifests:
        failures.append("x no YAML files found in route-policies/")

    if failures:
        for f in failures:
            print(f)
        return 1

    print(f"ok bgp policy config, schema, and {len(manifests)} policy manifests verified")
    return 0


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[1]
    sys.exit(run_doctor(repo_root))
