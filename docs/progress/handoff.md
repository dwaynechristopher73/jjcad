# Hand-off note: build session PP73 (Phase 2.5: E15b and E16 passed, decision 617), 2026-12-15
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 617 and S1 to S348 of `docs/status/phase-2-5-decisions.md` in force; M1 to M60. `get_session` read `claude-opus-5-5` at xhigh (route B). No summary of the context. Runs 1365 and 1367 red (the hosted runner's own tools; fixed by `bdd81d1` and `6764f1f`), every other run green at attempt 1.
- E15b is passed at `98a8c60` (S347): J1 to J5 fixed, the walk's other per-copy string work found and fixed, item-check's round (Mr. Hamilton's FAIL fixed), mutation (3 survivors ended), fuzz, `p25c1` step 8 by real input PASS.
- E16 is passed at `279eec5` (S348): the licensing test (loaded and named imports, Qt by module, fail closed), 23 pins, 33 rows; item-check's round (his FAIL, the reviewer's blocker fixed).
## Items left
- M-R35 (B), E28 (B), then E8b once its SPEC passes Mr. Hamilton's gate, McKinley's K1 to K7, the route F item for E14e's and E14c's returns, the close-out.
## Open points for Dwayne
- For the planner chat (S348 (1), (4)): E16 lists without a pin the 10 installed distributions no pin requires (mutmut 3.x's leftovers, pyflakes, pip), where the SPEC's outcome line says pinned; a pin would add them to every install.
- For Dwayne (S348 (1), (4); licences.md): removing mutmut 3.x's leftovers from the venv is his call; PyMsgBox, PyScreeze and pytweening's licence files disagree with PyPI's field.
- For the planner chat (S347 (7)): a refusal quoting a count past any real figure whole, and the ids `Spellings` keeps if a drawing is pickled across a worker, to E28.
- For Dwayne: the worktree record at `b1910ec` (S204); candidates pending (decision 536 (b)).
## Minors decided
- E15b: S347 (7); E16: S348 (4); none left for a later session.
## Method changes
- None.
