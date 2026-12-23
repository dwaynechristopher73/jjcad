# Hand-off note: build session PP79 (Phase 2.5: E28 passed, decisions 641 and 642), 2026-12-23

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 642 and S1 to S358 of `docs/status/phase-2-5-decisions.md` in force; M1 to M61. `get_session` read `claude-opus-5-6` at xhigh (route B, decision 642). Runs 1404 to 1406 and 1408 green at attempt 1; run 1407, on the first closing commit, red by a new test's reading on the runner's small canvas, fixed by `14e160b`.
- E28 is passed at `ac54f8b`: item-check rounds wf_0955f563-91a and wf_e008033a-1d5 (the second: no reviewer blocker; Mr. Hamilton's two FAILs, three majors and three FLAGs fixed test first), the mutation step on every changed core line, step 19 by real input on the final code, the full gate 5941 passed.
- Its deep steps: property passed; random order seed 194772 and three fuzz files fail, each the same on the code before the item (`.gate/pp79-older.log`; S358 (1); Q30, Q31).
- The three fuzz files are in `.gate/pp79-fuzz/`, not in `tests/data/fuzz/`, where each would turn every gate red until its fix.

## Items left

- The items the planner chat places ahead of M-R36 (decisions 631 (c), 640 (c) and 641 (a) to (c); S358 (1) and (3)); M-R36 (B); E8b once its SPEC passes Mr. Hamilton's gate; McKinley's K1 to K7; the route F item for E14e's and E14c's returns; the close-out.

## Open points for Dwayne

- For Dwayne (S348 (1), (4); S204; decision 536 (b)): mutmut 3.x's leftovers in the venv; PyMsgBox's, PyScreeze's and pytweening's licence files against PyPI's field; the worktree record at `b1910ec`; the candidates pending.
- For the planner chat (S358 (1)): four faults older than E28 for an item of their own, first a changed design file whose damaged spline crashes the app inside PlaneGCS as it opens, unsaved work with it; then a design whose split never ends, a Scale the safety net refuses (seed 194772), a damaged STEP file OCCT sometimes never finishes in its worker.
- For the planner chat (S358 (2) (e), (3)): a design that holds a large drawing stands the window as it is let go (0.4 s at 55,929 curves); the STEP import's ended job keeps its bodies; a show box on a large sketch takes 0.3 s a click at 111,872 curves.
- For the planner chat (S355 (6), S339 (12), decision 641 (b), (c); S358 (5)): the mutation tool's method item; `p25c1` step 17's failing check; `items.py pass` takes an item that changed a UI test with no small-screen record.

## Minors decided

- Round 2's minor (a dialog closed as its read ends) and the reviewer's three notes taken in `ac54f8b`; round 1's note on a cancel sent straight after a start left as it is, the kill after 0.3 s ends such a job.

## Method changes

- None logged: the wrapper round the mutation tool is the session's own script, as PP78's (S355 (6)).
