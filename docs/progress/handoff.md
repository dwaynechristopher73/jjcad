# Hand-off note: build session PP66 (Phase 2.5: method session two, M-R25 passed), 2026-12-11

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State
- Branch `phase-2-5`; decisions 1 to 590 and S1 to S334 of `docs/status/phase-2-5-decisions.md` in force; M1 to M58. `get_session` read `claude-opus-5-5` at xhigh at the start (route B). No summary of the context. Runs 1309 to 1311 green at attempt 1.
- M-R25 passed (`4b27bc5`, `1a9253f`): the local gates run the headless tests not marked timing across eight pytest-xdist workers, then the timing and the UI tests in one process; a full gate 1566.89 s against 2447.51 s with no worker, a commit's quick 176.3 s. The hosted runs stay in one process. M-R24's detector at M-R25: 0 faults found late; M-R25's own (H10) is due at the next two items: `gate.py full --serial` and `gate.py full` on one tree, compared by `python tools/gate_reach.py holds`.

## Items left
- M-R26 (decisions 549, 559 to 562, 565, 566, 574, 578, 580, 584), E8b once its SPEC passes Mr. Hamilton's gate (decisions 588, 589), McKinley's K1 to K7, E15 (F), the route F item for E14e's and E14c's returns, E16 and the close-out (decisions 552, 590 (e)).

## Open points for Dwayne
- For the planner chat (S333): the Claude window at times refuses Windows' front to the test run and four UI tests fail together; an item for the UI run to take the front itself.
- For the planner chat (S334 row 3): one timing figure at 73 % of its limit, a UI test run as before.
- For the planner chat (S332 (5), (12)): a UI test's leftover check; whether the hosted headless step gets `-n`.
- For Dwayne: the folder's own hooks act on his changes too, a shim change is his by hand (decisions 577, 578 (c)); the worktree record at `b1910ec` (S204); candidates pending (decision 536 (b)).

## Minors decided
- M-R25: item-check round 1's notes fixed or answered in S334 (the rollback comment fixed; the test that read the real tree changed).

## Method changes
- M58 (item M-R25): the headless tests across workers in the local gates, the timing and UI tests one at a time after them; the reach parts, the judged workers, the run's memory total.
