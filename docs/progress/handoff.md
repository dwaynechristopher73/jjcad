# Hand-off note: build session PP47 (Phase 2.5: E14d built and in item-check's rounds; no decision above 541), 2026-12-01
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 541 and S1 to S248 of `docs/status/phase-2-5-decisions.md` in force; M1 to M37. The session ran on Opus 5.5 (`claude-opus-5-5`) at effort xhigh as `get_session` read it (after Dwayne's `/model`). No summary of the context.
- E14d in progress: the cure built (S245: held pieces solved alone; S244 (4) (b) confirmed by a solve of the item alone; a relocation past the bound run whole in the `sketch.judge` worker with the bar and Cancel); its survivors killed (S246); `item-check` round 1 (S247: a FAIL and a blocker fixed root cause first) and round 2 (S248: the fix's blocker and major fixed) done.
## Items left
- E14d (B, in progress); E14c, E14e, E15 (F); E16 (B) in the close-out.
## Open points for Dwayne
- Next: E14d from S248: the round on its last fix (decision 323), S248's five FLAGs test first, the mutation step on the fixes' lines, `p25c1` step 17 by real input, `gate.py screen`, the full gate, the pass.
- For the planner chat: the window's thread past 1 s with profiles (S245 (6), S247 (9)): the region split, E14c's; a failed held solve past the bound no constant decides runs the solver's own time in the worker (S247 (10)).
- For the planner chat: `tools/time_limit.py`'s sampler crashed its child twice (S245 (7)); Create Copy's commit path past the bound (S247 (12)); ordinals past ten (S247 (23)).
- For Dwayne: the record at `b1910ec` (S204); candidates pending (decision 536 (b)).
## Minors decided
- E14d: item-check round 1's notes and minors (S247), round 2's notes (S248).
## Method changes
- None this session.
