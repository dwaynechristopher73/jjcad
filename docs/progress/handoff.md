# Hand-off note: build session PP35 (Phase 2.5: E26 passed), 2026-11-26
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 401 and S1 to S199 of `docs/status/phase-2-5-decisions.md` in force; M1 to M29. Decisions 399 to 401 recorded (item E27, backlog rows P92 to P94).
- The session ran on Fable 5.2 (`claude-fable-5-2`) at effort medium as `get_session` read it: route F as the header named it. No summary of the context.
- Decision 399 done: the mutation step reaches `jjcad/solver` (M29); its run on E22's solver lines, 50 mutants, 11 survivors, six killed by four tests, five named (S197).
- E26 passed (S195 to S199): Q22's root cause is the equations of a cut-down offset link (a crossing read as a smooth joint); fixed, seed 189094's second reading fixed, E22's offset exception lifted; full: 4323 passed in 1719.65 s; one review round; deep property and random steps pass whole.
- No red run. E27 not started: route B, not this session's (the planner chat's note).
## Items left
- 4 items, in `docs/progress/items.json`'s order: E27 (B); E14 (B); E15 (F); E16 (B) in the close-out.
## Open points for Dwayne
- For Dwayne: the canvas-grab stop rule's hover fault has its cause and fix (S182, `c266189`): yours to close.
- For the planner chat: E26's open points are in STATUS.md's Next step (U135 and P95, a cut-down link's joint read within 1e-6, a free source moving on a cut-down result's dimension edit).
- For E27's builder: `add_constraint`'s refusing paths are read whole first (S193 n2, n3; the SPEC's E27 section); no behaviour of E22 or E26 changes.
- For Dwayne: the scheduled task jjcad-nightly is still switched on; .gate/sessions and pin/pillow-12.3.0 are yours; p2c6b's six moved views wait for a whole run.
## Minors decided
- E26: round 1's 6 notes, three taken and three answered (S199).
## Method changes
- M29: the mutation step's scope is `jjcad/core` and `jjcad/solver` (decision 399, `4b944d1`).
