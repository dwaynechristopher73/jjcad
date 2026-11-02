# Hand-off note: build session M7 (Opus 5.5, chunk 6 item X9), 2026-11-02

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6`; decision 169 recorded (`eb8379a`, Confirm rows DX23 to DX25); decisions 1 to 169, S1 to S146, M1 to M4 in force.
- X9 passed (the Phase 2 gate: decision 167 `650de4d`, the acceptance test `67e504a`, the caption fix `c5d138f`, `tools/handson/p2c6.py` `1c171c5`; S142 to S146); p2c6 by real input: 6 PASS, 0 FAIL, 3 NEEDS-HUMAN, 11 NEW-VIEW candidates in `golden_pending/handson/p2c6.*`.
- Runs 497 to 501 green, no red run; no method change; the canvas-grab stop rule stands.

## Items left

- X10 (chunk 6's close-out: `handson_check.py --all` with p2c6, the explore pass, the open NEEDS-HUMAN rows of chunks 1 to 6, the KB's UPDATE.md pass, STATUS.md's close-out, Dwayne's checklist) in `items.json`.

## Open points for Dwayne

- One large free piece still costs its diagnosis, which grows about cubically (2,000 free segments: 47 s): for the Phase 2.5 close-out planning; a sparse diagnosis needs the `planegcs` wheel changed (a dependency decision).
- In an inch document a bare number assigned to a user parameter through the API is read in inches; no UI path writes one (S119): for the next build session to settle.
- Hands-on confirm steps for X10's checklist: S120's "40.0 mm" and DX23 to DX25 (decision 169); p2c6's 11 views for his golden batch.
- For Phase 2.5's import hardening: an SVG `use` fan-out has no instance cap, expat's entity guard lets a crafted file grow about a hundredfold (S134, S135); a large SVG's preview costs about 71 ms a frame for 2,000 Beziers (S138 note 8); a tiny SVG arc of a large radius comes back with its centre moved up to about 0.008 mm, SVG's endpoint form (S141 note 2).

## Minors decided

- S146 (X9's review: six notes, each answered in one line), in `docs/status/phase-2-chunk-6-decisions.md`.

## Method changes

- None this session.
