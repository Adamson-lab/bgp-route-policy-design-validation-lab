# Contributing

1. Add or update policy manifests under `route-policies/*.yaml`.
2. Run `PYTHONPATH=src python3 -m bgpctl.cli validate` and `PYTHONPATH=src python3 -m bgpctl.cli compile`.
3. Run `python3 -m unittest discover -s tests -p "test_*.py" -v` before opening a pull request.
