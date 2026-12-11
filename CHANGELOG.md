# Changelog

What changed in JJ CAD that a user or a later session would want to know about without reading `git log`. Nothing is released yet, so everything is under "Unreleased". Decision 236 (step 8) gives every pin move one line here and a note in the KB (`docs/kb/licences.md`, the moved pin's row; S103 of chunk 6b chose this file).

## Unreleased

### Dependencies

- 2026-12-11: pytest-xdist 3.8.0 and execnet 2.1.2 added to the `dev` extra (Phase 2.5 item M-R25, decision 549 (b)). The local gates run the headless tests across eight workers with them, the timing and the UI tests one at a time after the rest; JJ CAD itself never imports either and the hosted runs stay in one process. Both MIT. Rollback: remove both pins; `tools/gate.py` then makes the same two runs with no worker by itself (`python tools/gate.py full --serial` does so with them installed).
- 2026-11-14: pytest-split 0.11.0 added to the `dev` extra (Phase 2.5 item M-Q, decisions 288 and 289). It splits the hosted UI tests into three parallel jobs by each test's recorded duration (`tests/ui/.test_durations`); JJ CAD itself never imports it and the local gates do not use it. Licence MIT. Rollback: remove the pin and the three `--splits` flags of `.github/workflows/tests.yml`.
- 2026-11-09: Pillow 12.3.0 to 13.0.0 (chunk 6b item UP1, decision 259). Pillow reads and compares the screenshots of the hands-on scripts and the tests; it is pinned in the `dev` and `handson` extras, and JJ CAD itself never imports it (a plain install still brings an unpinned Pillow through cadquery-ocp's vtk and matplotlib). OSV listed 59 advisories against 12.3.0 and none against 13.0.0. No API JJ CAD calls changed in 13.0.0's release notes. Licence unchanged (MIT-CMU). Rollback: the local tag `pin/pillow-12.3.0` on `c25e0c7`.
