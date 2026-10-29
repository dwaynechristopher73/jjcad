# Phase 2 chunk 6: the harness and the DXF and SVG items (archive)

What this is: chunk 6's build archive, the lines `STATUS.md` (and `CLAUDE.md`) no longer carry, moved here verbatim to keep `STATUS.md` under 40 KB (decision 96), in the form of [phase-2-chunk-5.md](phase-2-chunk-5.md)'s "Moved at the merge" blocks; the decisions are in [phase-2-chunk-6-decisions.md](phase-2-chunk-6-decisions.md). The live summary is in [STATUS.md](../../STATUS.md). Nothing below a block's heading is edited.

## Moved at harness session A (2026-10-29): runs 353 to 357

From `STATUS.md`'s "Runs" at `fb9e3c5`, lines 168 and 169 (the merge session's run and the four runs after it, as they stood). Nothing below is edited.

- The merge session (2026-10-28): run 353 (40771957922, `2dae282`, decisions 91 to 95, docs only), attempt 1, green, 1536 passed in 1095.86 s, `screenshots-windows` only. The trim commit's run and the run on `main` after the fast-forward are in the merge session's report; the next session records them here.
- Runs 354 to 357, each attempt 1, green, 1536 passed, `screenshots-windows` only: 354 (40774906665, `phase-2-chunk-5` at `5e80495`, the merge session's trim, docs only) in 1174.49 s; 355 (40777803259, `main` at `5e80495`, chunk 5 fast-forwarded) in 783.69 s; 356 (40788003473, `main` at `93baa62`, the three research docs, docs only) in 910.58 s; 357 (40843733388, `main` at `e18e190`, the build optimization review, docs only) in 780.08 s.

## Moved at harness session A (2026-10-29): the Next step section

From `STATUS.md`'s "Next step" at `fb9e3c5`, line 174, rewritten by harness session A for decision 111. Nothing below is edited.

Chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 (98 onward in [phase-2-chunk-6-decisions.md](docs/status/phase-2-chunk-6-decisions.md), explained in `docs/research/build-optimization-review.md`) and wrote the plan `docs/research/test-harness-plan.md` (T1 to T5, B1 to B3), which Dwayne approved the same day with open points 1 to 8 as recommended. **Next:** harness build session A (B1, B2, B3, T1, T2), then session B (T3, T4, T5), chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b.

## Moved at harness session A (2026-10-29): `CLAUDE.md`'s next-step line (as it stood)

From `CLAUDE.md` at `fb9e3c5`, line 7, rewritten by harness session A for decision 111. Nothing below is edited.

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 (98 onward in `docs/status/phase-2-chunk-6-decisions.md`, explained in `docs/research/build-optimization-review.md`) and wrote the plan `docs/research/test-harness-plan.md` (T1 to T5, B1 to B3), which Dwayne approved the same day (open points 1 to 8 as recommended); next are harness build session A (B1, B2, B3, T1, T2) and session B (T3, T4, T5), chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run.
