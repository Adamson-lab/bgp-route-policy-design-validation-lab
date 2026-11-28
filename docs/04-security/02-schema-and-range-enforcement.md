# Schema and Range Enforcement

Explains strict required/extra key checks and integer range enforcement in `validate_policy`.

## Reference

- Policy manifests live in `route-policies/*.yaml` and follow `schema/bgp_route_policy.schema.json`.
- Defaults live in `config/bgp_policy_defaults.json`.
- Run `PYTHONPATH=src python3 -m bgpctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
