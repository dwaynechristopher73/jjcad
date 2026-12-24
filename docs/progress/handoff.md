# Hand-off note: build session PP80 (Phase 2.5: E29 passed, decisions 643 and 644), 2026-12-24

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 644 and S1 to S361 of `docs/status/phase-2-5-decisions.md` in force; M1 to M61. `get_session` read `claude-opus-5-6` at xhigh (route B, decision 642). Runs 1410 to 1413 green at attempt 1.
- E29 is passed at `6bb26d3`: item-check rounds wf_4f474e1f-649 (a blocker, which was Mr. Hamilton's FAIL too, fixed in `2a29a8d`) and wf_29868394-678 (no blocker, no FAIL; its rows fixed in `6bb26d3`), the deep steps, the mutation step on every changed core and solver line, step 20 by real input, the full gate 6086 passed.
- Q30, Q31 and Q32 are answered. S358 (1)'s two design files are in `tests/data/fuzz/jjcad/`, its STEP file is `tests/data/unsteady.step`.
- E8d is not begun: the context line (86 percent at E29's last gate). Decision 631 (e) stands until it is merged: no AI client on a real design through the MCP add-on.

## Items left

- E8d (B, its SPEC in place); then as decision 643 (e) orders: the method item, the SPECs of decision 632, 640 (c)'s item with S358 (3), `p25c1` step 17's root cause, M-R36, the close-out.

## Open points for Dwayne

- For Dwayne (S348 (1), (4); S204; decision 536 (b)): mutmut 3.x's leftovers in the venv; PyMsgBox's, PyScreeze's and pytweening's licence files against PyPI's field; the worktree record at `b1910ec`; the candidates pending.
- For the planner chat (S361 (3), (5)): the Break tool counts no crossing that falls on a closed spline's seam itself; a slot with no width dimension changes its width as it is dragged past its other end, by up to 2.121 mm of 5 in one long move. Both older than E29.
- For the planner chat (S360 (5), (7)): a point held on a curve lags the cursor, 12.5 mm at most on an 80 mm spline; one held on an open spline can run on past its end. Both older.
- For the planner chat (S361 (7)): the snap tables' crossing search takes 2.1 s at 3,000 long parallel lines; older.

## Minors decided

- Round 1's minor and notes and round 2's minors and notes taken (S360 (7), S361); the code on a number that is not whole stays, for the raise sites' count.

## Method changes

- None logged: the wrapper round the mutation tool is the session's own script (`.gate/pp80_mutate_go.py`), as PP78's and PP79's.
