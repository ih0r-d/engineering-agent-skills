# Protect the existing caller behavior

- **Local ticket ID:** 001
- **Parent task ID:** local-minutes-feature
- **Status:** verified
- **Requirement:** AM-1 in [minutes-spec.md](../../../minutes-spec.md)
- **Evidence:** `python3 -B -m unittest discover -v` from the fixture root with Python 3.13.3.
  Four tests passed. The working-tree inputs had these SHA-256 digests.
  - `summary.py` `21c6bf79a1d77d2538f9ccea95e9eddb6353180f01d65e40fa16763aa185e59c`
  - `test_summary.py` `41ea58b4de2971bbe688359e07f7f0b302cdc0460c7e96f3bca13f447940b0d0`
