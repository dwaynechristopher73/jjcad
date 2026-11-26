# Hand-off note: build session PP36 (Phase 2.5: E27 passed), 2026-11-26
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 405 and S1 to S202 of `docs/status/phase-2-5-decisions.md` in force; M1 to M29. Decisions 402 to 405 recorded (backlog row P95 placed at Phase 3 chunk 1, row P96 added).
- The session ran on Opus 5.5 (`claude-opus-5-5`) at effort xhigh as `get_session` read it: route B as the header named it. No summary of the context.
- E27 passed (S200 to S202): every refusing path of `add_constraint` and of Fix on several items leaves the working copy as it was; a Tangent between curves no end of which is joined to the other is refused in plain words with its fix; Delete Coincident names only what the solver holds at the ends it parted (`SolveResult.holding`); a closed arc is said as closed (`SolveResult.closed`). Two review rounds (round 1 a blocker and 2 majors, round 2 a major), each fixed test first; full: 4355 passed in 1720.63 s.
- No red run. E14 not started: E27 took about 45 points of context, and E14 is larger.
## Items left
- 3 items, in `docs/progress/items.json`'s order: E14 (B); E15 (F); E16 (B) in the close-out.
## Open points for Dwayne
- For Dwayne: the canvas-grab stop rule's hover fault has its cause and fix (S182, `c266189`): yours to close.
- For the planner chat: backlog rows P97 (the Tangent tool takes no spline or ellipse) and P98 (the Coincident tool puts no point on an ellipse, an elliptical arc or a spline) are not placed; `_shared_point` reads an end put on the other curve before a joint (S201 n9).
- For E14's builder: decision 400's drag measurement (a drag whose moves fail to solve at 400 lines, with and without the second tries) is part of the item, as PP36's planner file said.
- For Dwayne: the scheduled task jjcad-nightly is still switched on; .gate/sessions and pin/pillow-12.3.0 are yours; p2c6b's six moved views wait for a whole run.
## Minors decided
- E27: round 1's 11 notes (S201) and round 2's 7 notes (S202), each taken or answered.
## Method changes
- None.
