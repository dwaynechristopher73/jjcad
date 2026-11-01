# Hand-off note: build session M5 (Opus 5.5, chunk 6 items X4 to X6), 2026-11-01

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6`; decision 166 recorded (`ed21648`, the Redraw fault's stop rule closed); decisions 1 to 166, S1 to S135, M1 to M4 in force.
- X4 passed (`afe0079`, `2ec99e1`; S129), X5 passed (Export DXF: `cf9f91f`, `f630a12`; S130, S131), X6 passed (SVG reading: `6bfcf61`, `4348611`, `855e671`; S132, S134, S135); X7 to X10 todo.
- Run 485 red on a solver timing test X6 never touched (one runner pause in a single-sample probe timing), fixed in its own commit `9fe3249` (S133); runs 486 to 488 green.
- No method change this session; the canvas-grab stop rule stands.

## Items left

- X7 (Insert SVG, on X6's `read_svg`), X8 (Export SVG), X9, X10 in `items.json`.

## Open points for Dwayne

- One large free piece still costs its diagnosis, which grows about cubically (2,000 free segments: 47 s): for the Phase 2.5 close-out planning; a sparse diagnosis needs the `planegcs` wheel changed (a dependency decision).
- In an inch document a bare number assigned to a user parameter through the API is read in inches; no UI path writes one (S119): for the next build session to settle.
- Hands-on confirm steps: with a sketch active, One Sketch per Layer finishes it and puts the new sketches on its plane, inserted sketches not entered (S123); S120's "40.0 mm" in an inch document's Parameters panel; a JJ CAD DXF export read back brings construction geometry in on its Construction layer as normal geometry (S130 (8)).
- For Phase 2.5's import hardening: an SVG `use` fan-out has no instance cap, and expat's entity guard lets a crafted file grow about a hundredfold before refusing it (S134 note 5, S135 note 5).

## Minors decided

- S129 (X4's review: eight notes), S131 (X5's: seven), S134 and S135 (X6's: eight and five), each one line, in `docs/status/phase-2-chunk-6-decisions.md`.

## Method changes

- None this session.
