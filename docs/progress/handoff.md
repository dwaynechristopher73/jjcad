# Hand-off note: build session PP33 (Phase 2.5: E19 passed), 2026-11-25
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 397 and S1 to S188 of `docs/status/phase-2-5-decisions.md` in force; M1 to M28. Decisions 386 to 397 recorded; item E26 added after E22.
- The session ran on Fable 5.2 (`claude-fable-5-2`) at effort medium as `get_session` read it: route F as the header named it. No summary of the context.
- E19 passed (S186 to S188): an opened STEP model saves as a design (schema 13, base bodies), the opened file's unit, decision 394, API 1.39.0; full: 4274 passed in 1704.85 s; mutation 82 mutants in 29.0 min.
- Run 1072 red (the hosted headless step cut at its 15-minute limit, no test failed), fixed in `c436736` (30 minutes, M28).
- `p2c6b` step 18's four views and step 29's two are moved and not promoted: from a whole run of p2c6b, at the next `--all`.
## Items left
- 5 items, in `docs/progress/items.json`'s order: E22, E26 (F); E14 (B); E15 (F); E16 (B) in the close-out.
## Open points for Dwayne
- For Dwayne: the canvas-grab stop rule's hover fault has its cause and fix (S182, `c266189`): yours to close.
- For the planner chat: opening a design with a large base model names its bodies on the window's thread (1.68 s for 200); base members are parsed in-process unchecked (S187).
- For the planner chat: the hosted headless job takes 12 to 15 minutes, its limit now 30 (M28); E19 took 45 points of context, E22 not started.
- For Dwayne: the scheduled task jjcad-nightly is still switched on; .gate/sessions and pin/pillow-12.3.0 are yours; p2c6b's six moved views wait for a whole run.
## Minors decided
- E19: round 1's 12 notes and round 2's five, each taken or answered (S187, S188).
## Method changes
- M28: the hosted headless step's limit is 30 minutes, where 15 cut run 1072 off with no test failed.
