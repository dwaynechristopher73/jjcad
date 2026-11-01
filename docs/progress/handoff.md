# Hand-off note: fault session R1 (Fable 5.1, the Redraw fault, decision 164), 2026-11-01

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6`; decisions 164 and 165 recorded (`2c11ab1`); decisions 1 to 165, S1 to S128, M1 to M4 in force.
- The Redraw fault rooted and fixed in JJ CAD's code (S125; `1685c3a`, review round `b0690a3`, S128): a `Scene` held past its window's close carried its OCCT objects to a later garbage collection, where OCCT's context destructor deleted their GL objects by name in the next window's GL context; `Scene.release` now destroys them under the widget's own context on every path, the ViewCube drops its view in its teardown. The reproduction died 1 of 1 before, 0 of 3 after; `tests/ui/test_redraw_fault.py` (three tests, two scenarios in a child process), each seen failing first.
- Runs 265 to 267 on Mesa read against this cause: likely the same, not proven from their frames (S127).
- X4 is built and in progress (its full gate, its review round, `items.py pass` left for session M5); X5 to X10 todo. The Redraw stop rule stays as written until Dwayne closes it (decision 164); the canvas-grab stop rule stands.

## Items left

- X4 (in progress: its full gate, its review round, `items.py pass`), then X5 to X10 in `items.json`.

## Open points for Dwayne

- Close the Redraw fault's stop rule, or keep it: recommended, close it on the report's evidence (`.gate/session-r1-report.md`), keeping "Windows fatal exception: access violation" in `render_frame` a plain red-run fault under the ordinary rules (root cause first, a fix in its own commit naming the run).
- One large free piece still costs its diagnosis, which grows about cubically (2,000 free segments: 47 s): for the Phase 2.5 close-out planning; a sparse diagnosis needs the `planegcs` wheel changed (a dependency decision).
- In an inch document a bare number assigned to a user parameter through the API is read in inches; no UI path writes one (S119): for the next build session to settle.
- With a sketch active, One Sketch per Layer finishes it and puts the new sketches on its plane, and inserted sketches are not entered: no Autodesk page says (S123): hands-on confirm steps, as is S120's "40.0 mm" in an inch document's Parameters panel.

## Minors decided

- S128 (the fix's review: five notes taken or answered), in `docs/status/phase-2-chunk-6-decisions.md`.

## Method changes

- None this session.
