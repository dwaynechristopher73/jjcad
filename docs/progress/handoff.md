# Hand-off note: build session PP58 (Phase 2.5: method session two, M-R29 passed), 2026-12-07
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 562 and S1 to S307 of `docs/status/phase-2-5-decisions.md` in force; M1 to M52. `get_session` read `claude-opus-5-5` at xhigh at the start (route B). No summary of the context. Run 1272 red on a runner timing test, fixed in `f2313ca` (S306); run 1273's gate job not started for billing, then green (S307).
- M-R29 passed: the order of a module's and each class's statements (defs, classes, imports; a free def's move apart), `<import>` marks (the worker's too), `<session>` and `<import>` work sent to the import map, `global` and module-level stores as caches, re-exports in blocks (S300 to S302). item-check one round (S305): majors 1 to 3 and FLAG 6 fixed in `9c4bc99`, no FAIL, no blocker.
## Items left
- M-R24 (waits for the planner chat's answer below), M-R28, M-R25 to M-R27 (decisions 559 to 562), McKinley's K1 to K7, E15 (F), the route F item for E14e's and E14c's returns, E16 and the close-out (decision 552).
## Open points for Dwayne
- For the planner chat, before M-R24 (M-R29 (d); S303): the cut's gain fell from 3.6 to 1.3 min a commit (0 files dropped without proof); 1.8 of the 2.3 lost is the cache rule reading `relocate.py`'s `_KEPT`, restored in a `finally`, as a cache; option: such a store is no cache.
- Next, once it answers: M-R24 (route B), then M-R28, M-R25 to M-R27; H10's detector for M-R23 at the next build item (M51); decision 560 (a) and (d) bind every item until M-R28 and M-R27 pass.
- For the planner chat and Dwayne (S307): the repository is public since 2026-12-07; keep costs down (hosted runs, artifacts, item-check's tokens); a licence; the authors' address.
- For Dwayne: the worktree record at `b1910ec` (S204); candidates pending (decision 536 (b)).
- For the planner chat (S304, S302): the reach record names no recorder version; S297 (c)'s forms outside its text stay M52's residual risks.
## Minors decided
- M-R29: every note of item-check round 1 taken or decided in S305.
## Method changes
- M52 (M-R29: the reach cut's blind spots closed).
