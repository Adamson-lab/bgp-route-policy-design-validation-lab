# Unit Test Suite

Covers `validate_policy`, `parse_policy_yaml`, `compile_policies`, `BgpAuditChain`, and `run_doctor` in `tests/test_bgpctl.py`.

## Reference

- Policy manifests live in `route-policies/*.yaml` and follow `schema/bgp_route_policy.schema.json`.
- Defaults live in `config/bgp_policy_defaults.json`.
- Run `PYTHONPATH=src python3 -m bgpctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
