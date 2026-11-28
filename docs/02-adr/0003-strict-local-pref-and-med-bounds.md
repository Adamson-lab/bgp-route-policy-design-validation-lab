# ADR 0003: Strict LOCAL_PREF and MED Bounds

Rejects out-of-range `local_pref` or `med` integers in `validate_policy` before compilation.

## Reference

- Policy manifests live in `route-policies/*.yaml` and follow `schema/bgp_route_policy.schema.json`.
- Defaults live in `config/bgp_policy_defaults.json`.
- Run `PYTHONPATH=src python3 -m bgpctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
