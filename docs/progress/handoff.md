# Hand-off note: session M3 (Opus 5.5, chunk 6 items X1 and X2), 2026-10-31

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6`; step 0 recorded decisions 157 to 163, session M2's closing row, run 460's repair and the crash dumps kept 14 days (`d981d04`).
- X1 passed: each connected piece solved and diagnosed on its own backend, the probes sharing 50 ms of their own time, the probe skipped on a piece nothing anchors, the constants' refs indexed (500 free slots 52.7 s before, 0.15 s after; S115, S116).
- X2 passed: Change Active Units from the Browser's Units row (hover icon, Unit Type Millimeter or Inch, OK), undoable; no length moves (`pin_units`; a number the app writes keeps "mm" in an inch document); backlog P33 opened for Fusion's other unit types and Set as Default (S118 to S120).
- Run 464 red: the runner drew a machine about 2.2 times slower and solver case 174's probe met its 250 ms budget; repaired by `39f0616` (the runner's probe tier 500 ms, S117), run 465 green.
- Decisions 1 to 163, S1 to S120 and M1 to M3 in force; the canvas-grab and Redraw stop rules open.

## Items left

- X3 to X10 in `items.json`; the generated prompt `docs/research/next-session-prompt.md` carries X3 to X7 (decision 158 put X3 to X5 in session M3, which took X1 and X2: X1's spike and two review rounds on X2).

## Open points for Dwayne

- One large free piece still costs its diagnosis, which grows about cubically (a closed outline of 2,000 free segments: 47 s; STATUS.md's open known issues): for the Phase 2.5 close-out planning with the large-pattern cost; a sparse diagnosis would need the `planegcs` wheel changed, a dependency decision.
- In an inch document a bare number assigned to a user parameter through the API (`doc.parameters["L"] = 40`, documented as millimetres) is read in inches; no UI path writes one (S119): for the next session to settle.
- A measured dimension's expression reads "40.0 mm" in the Parameters panel in an inch document (exact); whether Fusion writes it in inches is unsourced: a hands-on confirm step (S120).

## Minors decided

- S116 (X1's six notes), S119 (X2's round 1, seven notes), S120 (X2's round 2, five notes), in `docs/status/phase-2-chunk-6-decisions.md`.

## Method changes

- M3: the quick gate's smoke set runs `test_fusion_table_matches_the_registered_commands` (`5fec805`); X2's first commit passed quick and failed the full gate on it.
