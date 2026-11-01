# Hand-off note: build session M6 (Opus 5.5, chunk 6 items X7 and X8), 2026-11-01

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6`; decisions 167 and 168 recorded (`a7bca55`); decisions 1 to 168, S1 to S141, M1 to M4 in force.
- Decision 168 applied: every timing test judges the faster of two timings (`9394475`, S136); X7 passed (Insert SVG: `0e6901b`, `e756b73`; S137, S138), X8 passed (Export SVG: `5fc7523`, `b44292c`; S139 to S141); X9 and X10 todo.
- Runs 490 to 495 green, no red run; no method change; the canvas-grab stop rule stands.

## Items left

- X9 (the Phase 2 gate: the acceptance test, `tools/handson/p2c6.py`, and decision 167's Construction layer read back with its DXF step), X10 (chunk 6's close-out) in `items.json`.

## Open points for Dwayne

- One large free piece still costs its diagnosis, which grows about cubically (2,000 free segments: 47 s): for the Phase 2.5 close-out planning; a sparse diagnosis needs the `planegcs` wheel changed (a dependency decision).
- In an inch document a bare number assigned to a user parameter through the API is read in inches; no UI path writes one (S119): for the next build session to settle.
- Hands-on confirm steps: One Sketch per Layer from an active sketch (S123); S120's "40.0 mm"; Insert SVG on a picked plane leaves its new sketch on OK and nothing on Cancel, the flips act in the geometry's own frame before Z Angle's turn, and the Y arrow up means less Y Distance (S137 (4), S138 note 2).
- For Phase 2.5's import hardening: an SVG `use` fan-out has no instance cap, expat's entity guard lets a crafted file grow about a hundredfold (S134, S135); a large SVG's preview costs about 71 ms a frame for 2,000 Beziers (S138 note 8); a tiny SVG arc of a large radius comes back with its centre moved up to about 0.008 mm, SVG's endpoint form (S141 note 2).

## Minors decided

- S138 (X7's review: eleven notes), S140 (X8's round 1: two), S141 (X8's round 2: three), each one line, in `docs/status/phase-2-chunk-6-decisions.md`.

## Method changes

- None this session.
