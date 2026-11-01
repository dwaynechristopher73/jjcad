# Hand-off note: session M4 (Opus 5.5, chunk 6 items X3 and X4), 2026-11-01

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6`; `ezdxf==1.4.5` pinned with what it brings in its own dependency commit (`624c44d`, decision 159).
- X3 passed: `read_dxf` reads lines, arcs, circles, ellipses, splines, points and polylines with bulges into fixed geometry joined within 0.000001 mm; blocks exploded, `$INSUNITS` scaled, layers kept, skipped items counted, malformed files refused in one sentence (S121; review round 1, 4 majors fixed, S122).
- X4 built, not passed: Insert DXF on the Sketch and Solid tabs' Insert panels, Open of a `.dxf`, API 1.11's `register_file_opener` and `AddFeatures`, Fit no longer framing the sketch grid (S123); its tests pass (3 UI at both screen sizes, 4 headless), no full gate or review round yet.
- Stopped under the Redraw fault's stop rule (invariant 9): X4's stub run S1 died with an access violation in `render_frame` after two failed tests; reproduced on this PC's NVIDIA, deterministic, the reproduction committed as `tools/spikes/redraw_fault/repro_m4.py` (S124, STATUS.md's known issues).
- Decisions 1 to 163, S1 to S124 and M1 to M4 in force; both stop rules open.

## Items left

- X4 (in progress: its full gate, its review round, `items.py pass`), then X5 to X10 in `items.json`.

## Open points for Dwayne

- The Redraw fault, reproduced locally and deterministically (S124): recommended, a fault session (Fable 5.1, decision 143) that reads a dump of the reproduction with cdb before any build session goes on; or let build session M5 finish X4 with the stop rule standing; or close the stop rule if you judge the failed-tests-only trigger harmless.
- One large free piece still costs its diagnosis, which grows about cubically (2,000 free segments: 47 s): for the Phase 2.5 close-out planning; a sparse diagnosis needs the `planegcs` wheel changed (a dependency decision).
- In an inch document a bare number assigned to a user parameter through the API is read in inches; no UI path writes one (S119): not reached this session, for the next build session to settle.
- With a sketch active, One Sketch per Layer finishes it and puts the new sketches on its plane, and inserted sketches are not entered: no Autodesk page says (S123): hands-on confirm steps, as is S120's "40.0 mm" in an inch document's Parameters panel.

## Minors decided

- S122 (X3's review: nine notes taken or answered), in `docs/status/phase-2-chunk-6-decisions.md`.

## Method changes

- M4: `tools/make_prompt.py` takes an item left in progress first, then the todo items (`113386c`); the prompt made on `afe0079` had dropped X4.
