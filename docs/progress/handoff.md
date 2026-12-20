# Hand-off note: build session PP77 (Phase 2.5: E28 built, its checks left, decision 636), 2026-12-19
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 636 and S1 to S354 of `docs/status/phase-2-5-decisions.md` in force; M1 to M61. `get_session` read `claude-opus-5-5` at xhigh (route B, decision 636). Run 1390 red on `1fc4acf` (two raises with no code, counted by a test the quick gate leaves out), fixed by `0c41345`; run 1392 red on `e0f5f6b` (a kept measuring script with no data folder of its own, the same), fixed by `5b8f0a0`; run 1393 red on `5b8f0a0` (ui shard 3's process died: the timer following a large drawing's job outlived its window), fixed by `33c9432`; every other run green at attempt 1.
- E28 is in progress, not passed: the crash of S353 (6) rooted and cured (`1fc4acf`), and its fifth part (`e0f5f6b`): the preview and the display as arrays, File > Open and an insert into the open sketch by the job, the rule in force, the 10,000-character window test, decision 635 (b)'s search, the spikes in `tools/spikes/e28/` (S354); quick gates only.
- Not done: the hands-on step 19 (`python tools/handson_check.py --chunk p25c1 --steps 19`, some six minutes of real input; new views to read and promote), the item's full gate, item-check, the mutation step on E28's lines since its base, the property, random and fuzz steps.
## Items left
- E28's item routine (B at xhigh, decision 636) from `33c9432`, alone in its session; then M-R36 (B); then E8b once its SPEC passes Mr. Hamilton's gate, the MCP fix item of decision 631 (c) as a planner file places it, McKinley's K1 to K7, the route F item for E14e's and E14c's returns, the close-out.
## Open points for Dwayne
- For Dwayne (S348 (1), (4); S204; decision 536 (b)): mutmut 3.x's leftovers in the venv; PyMsgBox's, PyScreeze's and pytweening's licence files against PyPI's field; the worktree record at `b1910ec`; the candidates pending.
- For the next session (S354 (11)): E28's code is whole; run its hands-on step 19 and read its views, then the item routine on everything since its base `c05c03f`; step 8's refusal now comes from a worker, so its script's six-second check is read again.
- For the planner chat: two sessions running, a red run came from a test file the quick gate did not run (`tests/unit/test_gate_reach.py`, run 1386; `tests/unit/test_errors.py`, run 1390; `tests/unit/test_app_data_guard.py`, run 1392), each a test that reads the whole tree in some seconds; whether the quick gate should always run the three is a method item's question.
- For the planner chat (S354 (4), (5); S352 (4), (9)): a change made in a sketch that holds a large insert, and a saved design that holds one opening, still solve and build on the window's thread; the app holds some 20 KB a curve (6.5 GB with 279,649 curves), and a PC of 16 GB gives the insert's worker 8 GB at most.
## Minors decided
- None: E28 has had no review round; S354 holds the session's calls (a file of 250 KB or 5,000 entities and more is read by a worker; the hosted runner's window test at 2,000 characters).
## Method changes
- None.
