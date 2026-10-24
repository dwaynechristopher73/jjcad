# JJ CAD status

This file is the live state of JJ CAD: what is complete, the rules and known issues in force, the recent runs and the next step. `CLAUDE.md` names it as the canonical record; the archives below are part of it.
Completed phases and chunks are archived verbatim under `docs/status/`, one file per phase or chunk, each linked from its summary here. Read an archive only when the task touches that phase or chunk.
Archived on 2026-10-24 (Dwayne's decision of 2026-10-23): this file had grown to 421 KB and 952 lines, 124 of them over 1,000 characters, and every session read it all before working.

## Phases completed

**Phase 0: Foundations** — merged to `main` 2026-10-11. 78 tests, green in GitHub Actions on `windows-latest`, Python 3.12. Hands-on check passed by Dwayne on Windows.

**Phase 1: Shell and viewer** — complete 2026-10-17, merged to `main` from `phase-1-chunk-5`. **307 tests**, green on Dwayne's PC and in Windows Actions (the run on `main` is named under Next step). Every step of the chunk 5 hands-on checklist PASS: 12 of 12 automated by `tools/handson_check.py` (verdicts from pixels) with step 4's "same zoom after Look At" confirmed by Dwayne by hand; his eyeball pass on Windows also confirmed selected faces blue from every angle, Ctrl + crossing box adding to the selection, no lag or flicker, and an instant box selection on the 410-face M100.step. Two Phase 1 polish items stay deferred under known issues.

| Phase or chunk | Dates | Branch | Into `main` | Final run and count | Archive |
|---|---|---|---|---|---|
| Phase 0: Foundations | 2026-10-11 | cloud sessions | 2026-10-11 | 78 tests, green on `windows-latest` (no run id recorded) | the paragraph above |
| Phase 1: Shell and viewer | 2026-10-11 to 2026-10-17 | five chunk branches, the last `phase-1-chunk-5` (deleted) | merge commit `b658dd3`, 2026-10-17 | run 39032569182 on `b658dd3`, green; 307 tests | [archive](docs/status/phase-1.md) |
| Phase 2 chunk 1: sketch foundations | 2026-10-17 | `phase-2-chunk-1` | fast-forward to `7a7578b`, 2026-10-17 | run 39075723685 on `7a7578b`, 408 passed in 373.86 s | [archive](docs/status/phase-2-chunk-1.md) |
| Phase 2 chunk 2: selection, drag, constraints and feedback | 2026-10-17 to 2026-10-18 | `phase-2-chunk-2` | fast-forward to `8be9434`, 2026-10-18 | run 39128032099 on `8be9434`, 603 passed (its rerun); `ci-fix` then at `e799f29`, run 99, 603 passed | [archive](docs/status/phase-2-chunk-2.md) |
| Phase 2 chunk 3: dimensions, expressions and parameters | 2026-10-18 to 2026-10-19 | `phase-2-chunk-3` | fast-forward to `209ed09`, 2026-10-19 | run 128 (39225491710) on `209ed09`, 878 passed | [archive](docs/status/phase-2-chunk-3.md) |
| Phase 2 chunk 4: remaining geometry, snaps and the command line | 2026-10-19 to 2026-10-23 | `phase-2-chunk-4` | fast-forward to `55ad577`, 2026-10-23 | run 211 (39936128006) on `55ad577`, 1217 passed in 886.62 s | [archive](docs/status/phase-2-chunk-4.md) and its decisions file |
| Knowledge base (`docs/kb`) | 2026-10-23 to 2026-10-24 | `kb-build` | fast-forward to `68d0eba`, 2026-10-24 | run 223 (40040177963) on `68d0eba`, 1227 passed in 897.35 s | none; its record is under Records below |

## Phase 2: Sketcher (in progress; chunk 1 merged to `main` 2026-10-17, chunk 2 on 2026-10-18, chunk 3 on 2026-10-19, chunk 4 on 2026-10-23; plan `docs/PHASE2-PLAN.md`, target behaviour `docs/research/fusion-sketcher-reference.md`)

Chunks 1 to 4 are complete and merged to `main`; chunk 5 (modify tools) is being built on `phase-2-chunk-5`, its build order approved on 2026-10-24. Each chunk's full record is archived verbatim; the summaries say where.

### Chunk 1: sketch foundations (summary; archive [phase-2-chunk-1.md](docs/status/phase-2-chunk-1.md))

- Branch `phase-2-chunk-1` from `main` at `6941612`; one session on 2026-10-17, commits `8993d96` to `80cc966`; fast-forwarded into `main` at `7a7578b` on 2026-10-17 (`cc11dd0` then named the run on `main`).
- Built: the PlaneGCS backend (`planegcs==0.9.6`) with probed constrained flags, the sketch model and feature with stable names, API 1.6 (modes, the contextual tab, sketch tools, overlays, preferences), the sketch scene and grid.
- Built: Create Sketch with the plane pick, the Line, 2-Point Rectangle and Center Diameter Circle tools with their snaps and inferences, and the `p2c1` hands-on package with the probe.
- Runs: Windows Actions run 39071673018 on `c352064`, 408 passed in 419.88 s; after the merge run 39075723685 on `7a7578b`, 408 passed in 373.86 s, zero skips. Local: 407 passed, 1 deselected (the real-pointer test, passed alone once the screen was free).
- Hands-on: `p2c1` 10 PASS, 0 FAIL, 8 NEEDS-HUMAN, every screenshot reviewed; Dwayne's own pass over the ten-step checklist passed on 2026-10-17.
- Confirm rows accepted as stated (no Fusion install): U1, U2, U3, U5, U11, U12, U13, U33.
- The archive holds the build state, the decisions, the known issues (7 bullets), the hands-on checklist and the redisplay spike.

### Chunk 2: selection, drag, constraints and feedback (summary; archive [phase-2-chunk-2.md](docs/status/phase-2-chunk-2.md))

- Branch `phase-2-chunk-2` from `main` at `7a7578b`; two sessions (2026-10-17 to item 7, 2026-10-18 for items 8 to 11), commits `0e4dfeb` to `f2bfbed` and the completion commit; fast-forwarded into `main` at `8be9434` on 2026-10-18.
- Built: the spikes, solver cases to 70 (collinear, symmetric), sketch selection with the Phase 1 carry-overs, direct drag, the constraint tools with plain refusals, badges, the feedback colours, the unsolvable load, linetype and profile regions, the Sketch Palette, API 1.7, hands-on `p2c2`.
- Runs: run 39122761613 on `d87cffa`, 603 passed in 507 s (rerun); after the merge run 39128032099 on `8be9434`, 603 passed in 543 s (rerun); the first attempts failed fixed timing limits on the runner's software renderer. Local: 603 passed in 130 s.
- The limits were fixed on `ci-fix` (two renderer tiers; runs 93 to 96 green, 603 passed; merged into `main` at `e799f29`, run 99 green). Two rules joined `CLAUDE.md`: a merge only after a green run on the final commit, a rerun is not evidence; a red run is fixed by the next commit.
- Hands-on: `p2c2` 11 of 11 PASS, 10 NEEDS-HUMAN. Dwayne's check found five things (1, 3 and 4 changed with tests; 2 and 4 not reproduced with real input; 5 logged for chunk 3); his re-run on `f2bfbed` passed on 2026-10-18.
- Confirm rows: the eleven rows of chunk 2 accepted as stated.
- The archive holds the build state, the decisions, his five findings, the known issues (9 bullets), the hands-on checklist and the spikes.

### Chunk 3: dimensions, expressions and parameters (summary; archive [phase-2-chunk-3.md](docs/status/phase-2-chunk-3.md))

- Branch `phase-2-chunk-3` from `main` at `e799f29` (run 99 green, 603 passed); sessions 1, 2 and 3 on 2026-10-18 (items 0 to 4, 5 to 8, 9 to 11) and the fix session of 2026-10-18 after Dwayne's check; fast-forwarded into `main` at `209ed09` on 2026-10-19.
- Built: the expression parser, parameters v2 and schema 2 with the v1 samples, solver dimensions with the two-tier timing test, plain-English constraint naming, dimension display and API 1.8, the Dimension tool, the `ValueBox` and `ToolValueBoxes`.
- Built: Change Parameters as a modeless dock with `SetModelParameterExpression`, schema 3 (`parameter_order`), the over-constraint dialog, the Ø and R labels, the shortened status messages, hands-on `p2c3`.
- Runs: hand-off runs 39138772815 (825 passed), 39145837657 (853) and 39155682264 (875); run 126 (39188705963) on `f6881d3`, 878 passed in 634.30 s; run 128 (39225491710) on `209ed09`, 878 passed. Local at the end: 878 passed in 173.85 s.
- The red and cancelled runs of the fix session (117 to 120 and 123) and the hang on `48f8920` are recorded with their causes in the archive, "Dwayne's hands-on check of chunk 3".
- Hands-on: `p2c3` 8 PASS, 0 FAIL, 13 NEEDS-HUMAN, every screenshot reviewed. Dwayne's check passed on `111a8ee` with five findings, all fixed with root causes stated and tests seen failing first; his re-check passed on 2026-10-19.
- Confirm rows accepted as stated: U9, U10, U26, U27, U28, U29, U30, U31, negative values refused, two circles centre to centre, `3/8 in`.
- The archive holds the build state, the three sessions' decisions, his five findings, the known issues (19 bullets) and the spikes.

### Chunk 4: remaining geometry, snaps and the command line (summary; archives [phase-2-chunk-4.md](docs/status/phase-2-chunk-4.md) and [phase-2-chunk-4-decisions.md](docs/status/phase-2-chunk-4-decisions.md))

- Branch `phase-2-chunk-4` from `main` at `209ed09` (run 128 green, 878 passed); the build order approved on 2026-10-19; fourteen sessions from 2026-10-19 to 2026-10-22 (1, 2, 2b, 3, 3b, 3c, 3d, 4, 4b, 4c, 4d, 4e, 4f, 4g); the close-out on 2026-10-23; fast-forwarded into `main` at `55ad577`.
- Built (sessions 1 to 4b, all sixteen items): the entity registry and API 1.9, the new entity types with composite constraints and schema 4, profiles from general curves and text, the snap finders, display and inference, Feature Options, the rectangles, circles and Point.
- Built: the arcs and the sweep dimension, Polygon, Slot and Ellipse, Fit Point Spline with Curvature (G2), Text with Edit Text and Explode Text, the command line, the Parameters carry-overs (model parameters renamed), `test_api_1_9.py` and hands-on `p2c4`.
- Then the `p2c4` fixes A to D (sessions 4c and 4d; the real-cursor fault fixed, the canvas-grab fault open), session 4e's three review fixes, and Dwayne's eight review fixes of 2026-10-22 (sessions 4f and 4g; the sketch origin built at his choice, departure 38, schema 5, backlog P20).
- Runs 129 to 209 are listed one by one with attempt and cause in the archive ("Actions runs of chunk 4"); the final run on the branch is run 209 (39881566420) on `f49613b`, 1217 passed in 748.17 s, first attempt. The traced local run at `f49613b`: 1217 passed in 278.69 s, no skip, no trace.
- After the fast-forward: run 211 (39936128006) on `main` at `55ad577`, attempt 1, green, 1217 passed in 886.62 s (read from its log in the Project review chat, 2026-10-23).
- Hands-on: `p2c4` 13 PASS, 4 FAIL, 19 NEEDS-HUMAN (session 4b); 16, 1 and 20 (4e); 17 PASS, 0 FAIL, 22 NEEDS-HUMAN (4g). Dwayne's check passed on `f49613b` on 2026-10-23, every step as listed; one cosmetic finding, backlog P22.
- Confirm rows: all 22 `p2c4` rows accepted as stated (U34 and departure 38 among them). Departures 1 to 38 reviewed: 24 withdrawn, 36 changed, 37 dropped, 38 accepted.
- Session 3b ran in a cloud container by mistake (draft PR #2, closed in session 3c); every other session ran on Dwayne's PC.
- The first archive holds the build state and hand-offs, the runs, the two hands-on lists, the review finding, the known issues (14 bullets), the spikes and the "Next step" narrative of chunks 1 to 4; the second holds the fourteen decisions sections.

### Chunk 5: modify tools (in progress; branch `phase-2-chunk-5` from `main` at `8dbc62a`; build order approved 2026-10-24, `docs/PHASE2-PLAN.md`, chunk 5)

#### Chunk 5 spikes (2026-10-24, this PC, RTX 3060 Ti; measured before any chunk 5 test expectation; each script's docstring has the figures)

- **F. Offset** (`tools/spikes/sketch_offset.py`). `pyclipr==0.1.8` installs from its cp312 Windows wheel (Clipper2 2.0.1; it needs numpy >= 1.21). The analytic offset (lines shifted, arcs concentric, tangent joints kept, a corner met at the crossing of the two offset curves as extended, nearest the joint) is within 7.1e-15 mm of the hand-computed answer for a bracket and a card holder at +3, -3, +0.5 and +4 mm.
- F, Clipper2 alone: its lines exact (0 to 7e-15 mm, scale 1e6 or 1e8), its arcs polylines off the true offset arc by about the sagitta: 1.45e-2 mm at 16 segments per arc, 9.0e-4 at 64, 5.7e-5 at 256, 4.8e-6 at 1024; 1e-6 mm needs about 4,500 segments per turn on an R7 arc. It cannot give the golden files' 1e-6 mm.
- F, self-crossing: a 20 x 10 rectangle inward by 5 or 7 leaves nothing (raw area 0 and -24 mm2, two sides reversed; Clipper2 returns no path). Cut at its crossings, a raw offset's piece is kept when exactly one of its side points (1e-3 mm off its midpoint) lies inside Clipper2's Positive-fill union of the raw offset: right in all four cases (a dumbbell's two 7 x 7 squares; a card holder at -8, the 74 x 39 rectangle less an R18 thumb, 233.719693 mm), once two kept pieces overlapping on one line are merged (58 mm before, 56 after). A hand-written winding count failed on reversed (negative-radius) arcs.
- F, ellipse and spline: the equidistant curve fitted as a fit-point spline through 48, 96 and 192 samples is within 2.1e-3, 2.2e-4 and 1.5e-5 mm of the true one (ellipse 20 x 10, outward by 3); 2.7e-4, 9.9e-5 and 9.1e-6 (inward by 3); 6.1e-4, 3.2e-5 and 1.9e-6 (an S spline by 2). The sample count is item 5's choice against the solver cost of the copy (U41).
- F, time: the analytic offset 0.01, 0.12 and 1.4 ms at 20, 200 and 2000 segments; the crossing check by a box sweep 0.02, 0.49 and 44 ms (all pairs: 9.2 ms at 200, quadratic); Clipper2's union of the raw offset (only for a self-crossing result) 0.8, 8.4 and 111 ms.
- **F, the method chosen:** the analytic offset is the result; a box-sweep crossing check plus the reversed-piece test finds a self-crossing result; then Clipper2's union decides which pieces survive, overlaps merged; nothing left is refused with a message. **Stop rule: not met** (the wheel installs and the offset is exact), so `pyclipr==0.1.8` joins `dependencies` in `pyproject.toml` (correction D).
- **G. Trim, Extend and Break geometry** (`tools/spikes/sketch_trim.py`). Every type splits exactly: a line, an arc and a circle within 4e-15 mm, an ellipse 1.8e-14 (OCCT's trimmed ellipse), an open fit-point spline 5.0e-15 and a closed one across its seam 1.2e-14 (`Segment`), a letter's quadratic B-spline 5.0e-16. PlaneGCS's arc of ellipse solves free without moving (7 degrees of freedom).
- G, finding: a cut ellipse is an elliptical arc, an entity type JJ CAD lacks; item 2 adds it (`ellipse_arc`, PlaneGCS's arc of ellipse, in schema 6), since Trim and Break of an ellipse need it (backlog P17 already expects one).
- G, a trimmed fit-point spline: interpolated again through its kept fit points and the cut point it moves 0.126 mm, so it keeps the segment's own poles and knots, its fit points inside the piece at their parameters and the cut point as its new end; solved free it stays put (6.0e-15 mm), 2 degrees of freedom per pole. It stays a fit-point spline.
- G, the search: a curve's crossings with every other curve as extended, made on its first hover after a commit and kept until the next: at 400 entities 1.4 ms (a line, an arc, a circle), 5.7 ms (an ellipse), 9.4 ms (a spline); 0.18 to 1.2 ms at 50; a later hover 0.1 us (a bisection of the sorted list). Every curve's list at once costs 1,078 ms at 400 entities, so it is never made per commit. The item 2 timing test takes the 9.4 ms figure (two tiers).
- G, the end tolerance: after a solve a joined end's crossing lies 0 to 7.8e-13 mm from the end, so a crossing within 1e-6 mm (`NODE_TOLERANCE`) of an end is at the end. **Stop rule: not met.**
- **H. Fillet geometry** (`tools/spikes/sketch_fillet.py`). The centre where the two curves offset by the radius cross (OCCT's `Geom2d_OffsetCurve`, the curves as extended), one Newton pass: the touch points within 2.0e-12 mm of both curves and the arc, tangent to 2.1e-12 rad, for line-line (90 and 60 degrees), line-arc, arc-arc, line-circle, line-ellipse and line-spline at R1, R5 and R50.
- H: a touch point off the curve as drawn means the fillet does not fit (R50 on the 60 degree corner and the arc-arc corner) or lengthens a line (towards a circle or an ellipse 1.5 mm clear of it). Two parallel lines (their directions, sin < 1e-12; the offsets cross nowhere) and a line through a full circle (two crossings, a closed curve) are found before anything changes.
- H, the solver: built as the tool leaves it (curves cut back, two badge-less coincidents or a point held on a closed curve, two Tangents by angle via point, a radius dimension) nothing is redundant, conflicting or partially redundant in any case, nothing moves on the solve, and the dof is unchanged for two curves meeting at a corner (it falls by one where a free line end becomes the touch point on a circle or an ellipse).
- H, finding for item 4: a fully constrained 120 x 90 rectangle filleted at a corner stays at dof 0, but its trimmed side's 90 mm length dimension pulls the geometry 5.0 mm on the solve; with that dimension removed nothing moves and the dof is 1. The reference (6.1) does not say what Fusion does with a length dimension on a filleted line: a question for Dwayne before item 4. **Stop rule: not met.**

## Rules in force recorded here (with their origin)

The standing and working rules live in `CLAUDE.md`. The rules below were set in a session's record and are still in force; each names its origin, and the archive holds the full text. A copied line is verbatim.

- **The canvas-grab fault and its stop rule** (chunk 4: session 4, 2026-10-21; sessions 4c and 4d, 2026-10-22). Three screen-grab tests each failed once with no cause found and Dwayne made them one open fault, not three flakes. The known-issue bullet and the build-state row, verbatim:
- **Screen-grab failures in the first baseline run on 2026-10-21; passed alone, in a full rerun and in a disturbed UI rerun; cause not found.** `test_one_line_by_cursor_zone_with_the_preview_and_the_tool_repeats_until_escape_or_enter` (chunk 3 Dimension tool) and `test_center_point_arc_sweep_follows_the_cursor_both_ways` (chunk 4 arcs) failed in session 4's first local run at `a454488` (the session 4 runs above have the messages). If either fails again, it is a real fault: root cause first, a fix in its own commit, test first; a rerun is not evidence. **A third test joins them (Dwayne, 2026-10-22):** `tests/ui/test_e2e_window.py::test_window_survives_navigation_dock_and_resize_interactions` (Phase 1; it moves the real OS pointer with `QCursor.setPos` by design) failed in session 4c's baseline run at `1374ec8`, timing out at `tests\ui\test_e2e_window.py:113` while waiting for the canvas to be under the pointer (the session 4c runs above), and passed alone; the real pointer is shared with whoever sits at the PC, which may be the cause, not proven. **The rule for all three:** if any of them fails again this session, stop and treat it as a real fault: root cause first, a fix in its own commit, test first; a rerun is not evidence. **Later on 2026-10-22 (session 4c):** a third canvas-grab test failed (`test_the_parameters_table_takes_a_sweep_as_an_angle`), and Dwayne made the three canvas-grab tests one open fault to root-cause (not three flakes); the real-cursor test failed a second time, so the stop rule made it a real fault too. Both are open, recorded in the session 4c decisions; neither is a known issue any more.

| Item | State | Commit |
|---|---|---|
| Canvas-grab fault (three tests, one fault; Dwayne, 2026-10-22) | **open: root cause not found**; session 4d tested the dwell lead on demand: not it (no dwell starts in the three tests); the trace plugin is on for every local full run, the stop rule stays (session 4d decisions) | none |

- The stop rule's wording (session 4, the runs list, 2026-10-21): "if either test fails again this session, stop and treat it as a real fault (root cause first, a fix in its own commit, test first); a rerun is not evidence."
- The trace plugin (session 4d, 2026-10-22, Dwayne's instruction): "the trace plugin (`tools/spikes/canvas_grab/trace_diag.py`, `-p trace_diag`, written only for a failing test, with its two PNGs) is on for every local full run from now on; the three tests stay under the stop rule."
- How to run it: `$env:PYTHONPATH = "tools\spikes\canvas_grab"; $env:TRACE_DIAG_LOG = "<a log path>"; .venv\Scripts\python.exe -m pytest -p trace_diag` (the README in that folder); no trace file written means the fault did not show.
- **The 1024x728 rule** (chunk 4 session 2b, 2026-10-20, run 146's lesson): every new UI test is also run at `JJCAD_TEST_SCREEN=1024x728` before its commit.
- The whole UI suite runs at that size before a commit that changes the toolbar (session 3, 2026-10-20, run 152); sessions 4e to 4g applied it to a changed panel or dock too.
- **Repository files are edited with the Edit tool or a Python script**, never PowerShell `Get-Content`/`Set-Content` (chunk 4 session 1, 2026-10-19), verbatim:
- Windows PowerShell 5.1 `Get-Content`/`Set-Content` re-encoded files during this session (a `°` became `Â°` in a test, and BOMs were written); caught before any test commit, and `d81912c`'s spike script carried a BOM until `70ad420` removed it. Repository files are edited with the Edit tool or a Python script from now on.
- **Stub runs** (chunk 4 session 4d, 2026-10-22): "From now on a stub run's output is captured whole (`Out-String`) and filtered afterwards, and `git grep -n STUB -- jjcad tests` is checked after each stub run."
- **The real pointer** (chunk 4 session 4e, 2026-10-22, Dwayne's review decision): no new test moves the real pointer ("every test is QTest input on the real window judged on pixels, never the real pointer"); `tests/ui/test_e2e_window.py` is the only test in the suite that does.
- Its on-demand proof, `tools/spikes/canvas_grab/real_pointer_proof.py`, is run whenever `tests/ui/real_pointer.py` changes, nobody at the mouse (the README in that folder gives the command).
- **Grabs compared for a change are polled for up to a second** (the chunk 3 padlock lesson; chunk 4 session 3d, 2026-10-21, "Chunk 4 decisions (session 3d)").
- **The modal-dialog guard** (chunk 4 session 1, item 6, 2026-10-19): a modal box still open 10 s after it was first seen is recorded and closed and the autouse fixture fails that test; `@pytest.mark.real_dialog` gets a test the real over-constraint box.
- Chunk 3's rule for the dialog hook (2026-10-18), verbatim:
- The over-constraint dialog's modal box must never be reached by a test without `controller.DIALOG_ANSWER` set (the sketch UI fixture sets it); the run that hung on `48f8920` is the reason.
- **Headless timing tiers** (chunk 3 session 1, 2026-10-18): a headless test keys its tier on `GITHUB_ACTIONS` or `CI`, not a renderer; every figure is printed and appended to `test-output/sketch_solve.txt`. Verbatim:
- The headless timing tiers key on the `GITHUB_ACTIONS` or `CI` environment variable, not on a renderer.
- **Never recompute profiles per drag frame** (Dwayne's design note, chunk 2, 2026-10-17): the region split runs inside `build_result`, once per commit (a drag's release, a tool's entity, undo, redo); "Chunk 2 decisions" in the chunk 2 archive.
- **The parity backlog is audited** at the Phase 2 close-out (chunk 6) and before every phase's planning (chunk 4 session 4b, 2026-10-21, the record of the four working rules that joined `CLAUDE.md`).
- **Runs that are not evidence** (chunk 4 runs list): a job that never started is not a test result and not a rerun of a failing test (run 145, attempt 1, an account billing stop); a local run disturbed from the mouse is not evidence of a fault (the close-out, 2026-10-23).
- **`p2c4` verdict rules** (chunk 4 session 4e, 2026-10-22): a dialog that must be scrolled in the Command panel is a FAIL of its step, and any use of the View > Reset layout fallback is a FAIL of that step.
- **Phase 1 decisions still in force and not in `CLAUDE.md`** (2026-10-11 to 2026-10-17; "Decisions made in Phase 1 so far" in the Phase 1 archive), verbatim:
- **`jjcad.api.ui`** is the Qt-facing half of the API (`Region`, `CommandButton`, `icon`, `theme`). Headless plugins never import Qt. UI plugins import only `jjcad.api` and `jjcad.api.ui`.
- **UI-invoked commands take the `Session`** as their only positional argument. `Session.invoke()` opens the command's registered dialog if it has one, otherwise calls the callback. Phase 0's `solid.box` and `solid.fillet` keep their programmatic signatures and are not placed on the toolbar until Phase 4 gives them dialogs.
- **End-to-end evidence:** `tests/ui/test_e2e_window.py` uses the real cursor (`QCursor.setPos`) for hover so events travel through the window system, compares the navigation bar's on-screen pixels (`QScreen.grabWindow`) with its own `grab()`, checks the timeline and status bar geometry and the hover message, and writes `test-output/e2e_window.png`. CI uploads `test-output/` on every run as `screenshots-windows`.
- **Screenshot comparison is renderer-tolerant** (`tests/ui/imagecompare.py`): silhouette IoU >= 0.97 against the flat background plus a 16 x 12 grid of mean colours within 40 per cell and 12 on average. Chosen over forcing software rendering because the test must also prove Dwayne's NVIDIA driver draws the scene correctly, and per-pixel equality would tie the golden to one driver's anti-aliasing and gamma. The golden was produced on Mesa llvmpipe; `JJCAD_UPDATE_GOLDEN=1` rewrites it (say so in the commit). A companion test proves a wrong view or zoom still fails.
- **The hands-on tooling** (Phase 1, "Automated hands-on check", 2026-10-17): `pip install -e .[handson]` (pyautogui and the `winrt` OCR packages); pyautogui's fail-safe stays on, the mouse in the top-left corner aborts; verdicts come from the screenshot pixels only.

## Open known issues (with their origin)

Every archived known-issues section keeps its bullets as written. Here are the open items named in the archive decision of 2026-10-23, then one line per archived section with the count of bullets not marked done, fixed or resolved in their own text.

- **Deferred Phase 1 polish** (Phase 1 chunk 5, 2026-10-17; "Known issues and shortcuts" in the Phase 1 archive), verbatim:
- **Deferred, Phase 1 polish:** a clicked Browser row keeps the hover grey until the pointer moves off it (the stylesheet's `item:hover` rule comes after `item:selected`); the selection blue shows once the pointer leaves.
- **Deferred, Phase 1 polish:** marking-menu items are slightly translucent (alpha 235), so the ViewCube shows faintly through an item drawn over it.
- **Model parameters cannot be renamed** (chunk 3, 2026-10-18, deferred; the archive decision of 2026-10-23 lists it as open). The chunk 3 bullet, verbatim:
- Model parameters (`d1`, `d2`...) cannot be renamed in chunk 3 (reference 10.5 allows it); deferred to chunk 4 or later. User parameters can be renamed.
- The chunk 4 record says item 14 built it (session 4, 2026-10-21, "Chunk 4 decisions (session 4)": "Model parameters renamed: `RenameParameter` takes a user parameter or a sketch dimension; for a dimension it sets the name"). Both records stand as written; reported to Dwayne by the archive session.
- **Closed** (chunk 5 item 0, 2026-10-24, on the code at `4502e2d`): `RenameParameter` (`jjcad/core/commands.py:302`) renames a sketch dimension, its docstring says so, and `tests/unit/sketch/test_parameter_rename.py` holds four tests of it (lines 56, 76, 97, 103: the ID kept and every expression following, a name in use refused, the counter kept ahead, an open sketch reading the new name). Chunk 4 item 14 built it; the chunk 3 bullet above is history.
- **The canvas-grab fault**: open under the stop rule (the rules section above).
- **Review findings with no check, undecided** (chunk 4 session 4g, 2026-10-22, "Chunk 4 decisions (session 4g)"; the close-out of 2026-10-23 left them for chunk 5's planning):
  - (a) after Change Parameters is hidden the status bar reads "Change Parameters hidden. Show it again from the View menu." but the View menu has no Change Parameters entry (it comes back from its toolbar button): a wrong message, the one new defect found. **Fixed** (chunk 5 item 0, 2026-10-24, question 3): it reads "Change Parameters hidden. Its toolbar button shows it again." (`tests/ui/sketch/test_sketch_chunk5_wording.py`).
  - (b) the right column widens about 60 px when Change Parameters opens and keeps that width, the canvas narrower; (c) a closed spline through four points turns sharply at its last fit point and crosses itself.
  - (d) cosmetic: two badges drawn over each other under the Center and 3-Point rectangles' centre, the grid showing through a selected profile's fill, a dimension under the ViewCube after reopening, the see-through unsaved-changes prompt, value boxes over the preview.
  - (d) continued: the Comments header cut to "Comme", the toolbar's "Change Paran" at 1366 px, the strip's field shrinking when a message shows, no caption backgrounds.
  - The Command panel's "No active command" header while a sketch tool runs (session 4g fix 7, research only): the wording is Dwayne's call (naming the running tool would be a departure, or "No command dialog"). **Fixed** (chunk 5 item 0, 2026-10-24, question 3): it reads "No command dialog" while a sketch tool runs and "No active command" otherwise (`tests/ui/sketch/test_sketch_chunk5_wording.py`).
- **Backlog rows opened in Phase 2 so far** (`docs/research/fusion-parity-backlog.md`): P20 the sketch origin drawn when selected and pickable for a dimension or a constraint (session 4g, 2026-10-22); P21 a small tool icon beside the cursor, research (session 4g).
- P22 a tangent circle's badges each near their own touch point (Dwayne's chunk 4 check, 2026-10-23; Phase 2 polish, chunk 5 or 6). As the chunk 4 record has it, verbatim:
- **Dwayne's hands-on check (2026-10-23), cosmetic, not fixed:** on a 3-Tangent Circle the circle's tangent badges stack on one side of it instead of each sitting near its own touch point (reference 9.2: one badge per entity near the tangent point). Backlog P22, Phase 2 polish (chunk 5 or 6).
- **From the knowledge-base build (2026-10-23), with Dwayne's decisions of the same day:**
  - The Show Dimensions palette option carries a stale tooltip (found in the KB's on-screen spot checks): fix in chunk 5. **Done** (chunk 5 item 0, 2026-10-24): it reads "Show sketch dimensions", `tests/unit/test_api_1_7.py` checks it and that no palette tooltip mentions a chunk.
  - The `handson` extra lacks numpy and Pillow, which the hands-on scripts import: added in chunk 5's first commit, with matplotlib if a spike needs it. **Done** (chunk 5 item 0, 2026-10-24): numpy and Pillow joined the extra; matplotlib did not (nothing imports it).
  - No test enforces architecture rule 1 (`core` never imports `ui`): it waits for Phase 2.5 with the CI gate.
  - Built-in plugins import `core` and `ui` directly in 88 places across 24 files, while `CLAUDE.md` rule 2 says modules use the public API: rule 2 is reworded in chunk 5.
  - The rewording: built-ins register through the API and may use `core` and `ui` directly; third-party plugins use the API only; the refactor is revisited in Phase 2.5 with the command registry. **Done** (chunk 5 item 0, 2026-10-24): `CLAUDE.md` rule 2 reads so.
  - Rule 3's signature text is to read `execute(ctx)` as the code has it, and the stale "schema version 1" docstring in `fileformat.py` is fixed, both in chunk 5. **Done** (chunk 5 item 0, 2026-10-24), with `CLAUDE.md`'s NVIDIA line pointing at `docs/status/phase-1.md`.
  - The document's display unit has no on-screen control (the Browser shows "Units: mm" only): backlog P23, chunk 6.
- **What the archived known-issues sections still hold**, counted as bullets whose own text does not say done, fixed or resolved (many are design limits, test notes or Fusion gaps the parity backlog lists by number):
  - Phase 1 "Known issues and shortcuts" (2026-10-11 to 2026-10-17): 23 of 23 bullets; [phase-1.md](docs/status/phase-1.md#known-issues-and-shortcuts).
  - Chunk 1 known issues (2026-10-17): 7 of 7 bullets, most of them chunk 2 and 3 items since built; [phase-2-chunk-1.md](docs/status/phase-2-chunk-1.md#chunk-1-known-issues).
  - Chunk 2 known issues (2026-10-18): 7 of 9 bullets; [phase-2-chunk-2.md](docs/status/phase-2-chunk-2.md#chunk-2-known-issues).
  - Chunk 3 known issues (2026-10-18): 18 of 19 bullets; [phase-2-chunk-3.md](docs/status/phase-2-chunk-3.md#chunk-3-known-issues).
  - Chunk 4 known issues (session 1, 2026-10-19 to 2026-10-23): 7 of 14 bullets, and 3 more say done in part while naming something still not built; [phase-2-chunk-4.md](docs/status/phase-2-chunk-4.md#chunk-4-known-issues-session-1).

## Records since the chunk 4 close-out

- **Run 211 after the chunk 4 fast-forward** (2026-10-23): run 211 (39936128006) on `main` at `55ad577`, attempt 1, green, 1217 passed in 886.62 s, read from its log in the Project review chat.
- **The knowledge base** (branch `kb-build` from `55ad577`, 2026-10-23, six passes; its prompt from the Project review chat): `docs/kb/*` (INDEX, UPDATE and files 01 to 10, the long ones in two parts), `tools/kb_gen.py` with `tests/unit/test_kb_gen.py`, the `CLAUDE.md` Knowledge base block, backlog row P23.
- Its runs, all green on attempt 1: 212 `9431b9a` 1224 passed; 213 `07482a0` 1225; 214 `c2bdcf6` 1225; 215 `b45f793` 1225; 216 `dbafa88` 1225; 217 `cd47c78` 1225; 218 `398d1e3` 1227; 219 `ec814c3` 1227; 220 `9f10bc0` 1227; 221 `5b7e93d` 1227; 222 `68d0eba` 1227.
- Fast-forwarded into `main` on 2026-10-24 at `68d0eba`; run 223 (40040177963) on `main`, attempt 1, green, 1227 passed in 897.35 s. The KB's ten on-screen spot checks passed with one KB correction; nothing new was found in the app.
- **KB findings on the records** (2026-10-23): the local `handson_out/p2c3/REPORT.md` totals (7 PASS, 14 NEEDS-HUMAN) differ from this file's record (8 and 13), probably a later partial rerun; this file is canonical, no rerun.
- The commit message of `db23ada` (chunk 4 session 4b) carries the placeholder "FULL_COUNT" where the figure was 1180 passed; recorded here, the history is not rewritten.
- **This archive** (branch `status-archive` from `main` at `68d0eba`, 2026-10-24; Dwayne's decision of 2026-10-23): STATUS.md went from 421,386 bytes and 952 lines (124 over 1,000 characters) to 24,512 bytes and 143 lines, with 422,722 bytes moved into six files under `docs/status/`.
- The survival check (a scratch script outside the repo, its output in the message of commit `c55eefb`): every one of the 759 non-blank lines of STATUS.md at `68d0eba` appears verbatim in the new STATUS.md or an archive; 71 headings against 55, 137 table rows against 126, 0 missing lines.
- Dwayne's decision of 2026-10-24: the archive session merges `status-archive` into `main` itself (fast-forward only) once the survival check has passed and the final run is green.
- **Chunk 5's build order approved** (Dwayne, 2026-10-24, with the Project review chat's review; the session 1 prompt). Recorded in `docs/PHASE2-PLAN.md`, chunk 5, "Approval", and applied in its text. A: Fillet repeats, the radius carried to the next pair, Enter or Esc ends it (U35; reference §4, §6, §6.1 and §14 item 2 corrected from Autodesk's help SKT-ADD-FILLETS and Jeff Strater's forum answer; the corner-vertex pick stays unsupported, U19).
- B: U36, deleting any member of a pattern or offset group, copy or seed, removes the group's constraint and leaves the other copies free (a copy is hidden only through the pattern dialog's check boxes, U38); deleting a mirror copy removes its own symmetry only. C: U39 as recommended. D: questions 1 to 6 otherwise as recommended.
- E: chunk 6b "Phase 2 polish" created (P1, P3, P4, P5, P14, P22 and session 4g's findings (b) to (d)), the backlog's status column placed (P20 chunk 5 item 7, P23 chunk 6, the rest open to the Phase 2 close-out audit). F: departure 43, a pattern capped at 400 copies, a JJ CAD limit. G: API 1.10 in chunk 5, 1.11 for chunk 6. The register in reference §15 gains U35 to U41.

## Runs

Every run of a completed phase or chunk is in its archive with its attempt and cause (chunk 4's "Actions runs of chunk 4" lists runs 129 to 209). Runs after run 209 are recorded here, each read from its log.

- Run 209 (39881566420, `f49613b`): the last run recorded before this archive.
- Run 211 (39936128006, `main` at `55ad577`, the chunk 4 close-out fast-forwarded), attempt 1, green, 1217 passed in 886.62 s.
- Runs 212 to 222 on `kb-build` (`9431b9a` to `68d0eba`), each attempt 1, green, 1224 to 1227 passed (the list under Records); run 223 (40040177963, `main` at `68d0eba`), attempt 1, green, 1227 passed in 897.35 s.
- Run 224 (40072260257, `status-archive` at `c55eefb`, the archive move, docs only), attempt 1, green, 1227 passed in 852.59 s.
- Run 225 (40073336391, `status-archive` at `7661c76`, the records, docs only), attempt 1, green, 1227 passed in 913.09 s. The runs on the pointers commit and on `main` after the merge are in the archive session's report; the next session records them here.
- Run 226 (40074479547, `status-archive` at `8dbc62a`, the pointers commit, docs only), attempt 1, green, 1227 passed in 709.14 s.
- Run 227 (40075390041, `main` at `8dbc62a`, the archive fast-forwarded), attempt 1, green, 1227 passed in 889.97 s.
- Run 228 (40078844738, `phase-2-chunk-5` at `91f8e5c`, the chunk 5 proposal, docs only), attempt 1, green, 1227 passed in 870.41 s. The traced local run at `91f8e5c` (session 1's setup, 2026-10-24): 1227 passed in 287.12 s, no skip, no trace written.

## Next step

**Phase 2 chunks 1 to 4 are complete and merged to `main`** (chunk 4 on 2026-10-23 at `55ad577`), the knowledge base `docs/kb` is merged (2026-10-24 at `68d0eba`, branch `kb-build`; its record is under Records above), and this file was archived on 2026-10-24 on the branch `status-archive`.
**Chunk 5 (modify tools) was planned** (2026-10-24, the planning session from the Project review chat, planning only, no app code): the proposal is `docs/PHASE2-PLAN.md`, chunk 5, "Proposed build order (2026-10-24, awaiting Dwayne's approval)", on the branch `phase-2-chunk-5` from `main` at `8dbc62a`, in the commit that adds this paragraph. Twelve items in four sessions (item 0 housekeeping, item 1 the spikes F to J with their stop rules, items 2 to 9 the tools, 10 the API 1.10 test, 11 the `p2c5` hands-on and the KB close-out), departures 39 to 42, Confirm rows U19 to U22 and U35 to U41, a backlog placement for every open Phase 2 row (not applied: Dwayne decides) and eight open questions with recommendations. The session's checks at `8dbc62a`: run 227 (40075390041) on `main` read as 1227 passed in 889.97 s; the traced local run on this PC 1227 passed in 285.79 s, no skip, no trace written (runs 226 and 227 are recorded under Runs by item 0, as the proposal says).
**Chunk 5 was approved on 2026-10-24** with corrections A to G (under Records above); **session 1 (items 0, 1 and 2) is in progress** on `phase-2-chunk-5`, its prompt from the Project review chat, hand-off after item 2. The canvas-grab fault stays open under the stop rule (above), the trace plugin on for every local full run.
