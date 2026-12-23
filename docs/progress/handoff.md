# Hand-off note: build session PP78 (Phase 2.5: E28 through its first item check, a second round left, decision 640), 2026-12-22

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 640 and S1 to S356 of `docs/status/phase-2-5-decisions.md` in force; M1 to M61. `get_session` read `claude-opus-5-5` at xhigh (route B) to 2026-12-20 and `claude-opus-5-6` at xhigh from 2026-12-22, after the app's restart; Dwayne was told. Runs 1396 to 1399 green at attempt 1.
- E28 is in progress, not passed: hands-on step 19 run, read and promoted (`8f86547`); its mutation, property, random and fuzz steps and a full gate on `b55fba1`; item-check run wf_0955f563-91a FAIL (2 blockers, 7 majors, 3 FAILs, 10 FLAGs), its blockers, FAILs and majors fixed test first in `25d0bb3` (S356), with two faults neither lens saw.
- Not done: a round on those fixes (decision 323), what S356 (9) to (15) lists, the mutation step on the fixes' lines, the deep steps, the full gate and step 19 on the final code.

## Items left

- E28 (B at xhigh, decision 636) from `25d0bb3`, alone in its session; then the items the planner chat places ahead of M-R36 (decisions 631 (c) and 640), M-R36 (B), E8b once its SPEC passes Mr. Hamilton's gate, McKinley's K1 to K7, the route F item for E14e's and E14c's returns, the close-out.

## Open points for Dwayne

- For Dwayne (S348 (1), (4); S204; decision 536 (b)): mutmut 3.x's leftovers in the venv; PyMsgBox's, PyScreeze's and pytweening's licence files against PyPI's field; the worktree record at `b1910ec`; the candidates pending.
- For the next session (S356): first `python tools/item_check.py` for E28's record: the rows fixed in `25d0bb3` are resolved with `resolve E28 <row> --fixed 25d0bb3`, then S356 (9) to (15), then a round on `b55fba1..HEAD`; the mutation step by `.gate/pp78_mutate.py` (S355 (6)), its mapping made again; `test_an_edit_that_would_be_judged_in_a_worker_waits_for_the_insert` asks a command that is not there (`sketch.constrain.horizontal`): give it the real one.
- For the planner chat (S355 (6)): `tools/mutate_lines.py` judges no line that only a worker process runs (the worker imports the checkout, not the mutated copy), maps every test again for each part and writes no report when decision 539's limit stops it: a method item.
- For the planner chat (S355 (3), S339 (12)): `p25c1` step 17 fails one check in every whole run (the probe reads no Cancel offer beside Ctrl+Z's refusal), E14d's; whole runs since PP70.

## Minors decided

- The reviewer's minor (a layer gone from the file) was taken with FAIL 3; its three notes and Mr. Hamilton's one are named in S356 for the next session.

## Method changes

- None logged: the wrapper round the mutation tool is the session's own script (S355 (6)).
