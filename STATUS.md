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
| Phase 2 chunk 5: modify tools | 2026-10-24 to 2026-10-28 | `phase-2-chunk-5` | fast-forward at the trim commit, 2026-10-28 | run 353 (40771957922) on `2dae282`, 1536 passed in 1095.86 s; the trim's and `main`'s runs recorded by the next session | [archive](docs/status/phase-2-chunk-5.md) and its decisions file |

## Phase 2: Sketcher (in progress; chunk 1 merged to `main` 2026-10-17, chunk 2 on 2026-10-18, chunk 3 on 2026-10-19, chunk 4 on 2026-10-23, chunk 5 on 2026-10-28; plan `docs/PHASE2-PLAN.md`, target behaviour `docs/research/fusion-sketcher-reference.md`)

Chunks 1 to 5 are complete and merged to `main`; chunk 6 and chunk 6b (Phase 2 polish) are next. Each chunk's full record is archived verbatim; the summaries say where.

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

### Chunk 5: modify tools (summary; archives [phase-2-chunk-5.md](docs/status/phase-2-chunk-5.md) and [phase-2-chunk-5-decisions.md](docs/status/phase-2-chunk-5-decisions.md))

- Branch `phase-2-chunk-5` from `main` at `8dbc62a`; the build order approved on 2026-10-24 (`docs/PHASE2-PLAN.md`, chunk 5); twenty-one sessions from 2026-10-24 to 2026-10-28 (1 to 8f, the fault session among them), decision 55's explore pass and the merge session; merged to `main` on 2026-10-28 by fast-forward at this commit (decision 49).
- Built (sessions 1 to 6): spikes F to J, Trim, Extend, Break, Fillet, Offset, Mirror, the Rectangular and Circular Patterns, Scale and Move/Copy, P20 (the origin pickable), schemas 6 to 8, API 1.10, the `p2c5` script and the KB close-out.
- Then (sessions 7 to 8f), after Dwayne's check of 2026-10-26 at `8fbee08` (F1, F2 and F5 fixed, F3 and F4 not defects): the random-order test and its faults 1 to 4, the commit safety net, the dialogs' fit at 1366 x 768, `p2c5` rebuilt to decision 47, the fixes of decisions 71 to 89, runs 329 and 346 fixed, the test tools pinned, the KB pass.
- Decisions 1 to 95 (2026-10-24 to 2026-10-28): 1 to 5 and 23 to 25 in the build archive's session 1 and 3b hand-offs, the rest in the decisions archive; departures 39 to 44 and Confirm rows U35 to U77 in `docs/PHASE2-PLAN.md`, chunk 5, and the reference's section 15.
- Runs 228 to 352, each read from its log: red or failed 265 to 269 (the Redraw fault, then ProcDump timeouts), 272 (a planned deliberate crash), 275, 329 and 346 (each fixed by the next run); the others green on attempt 1. The last run on the code: run 352 (40746357688) on `f909013`, 1536 passed in 1174.08 s; the traced local run there, 1536 passed in 413.54 s, no skip, no trace.
- Hands-on (decision 47's method, every screenshot read): session 8c's `p2c5` run, 11 PASS and 9 FAIL steps (four defects, decisions 71 to 74); the explore pass at `f15dffd`, 0 crash, 2 wrong result, 2 UI text, 4 questions (decisions 77 to 81); session 8f's run on the final code, 14 PASS and 6 FAIL steps (14 to 19), each the script's OCR of the pressed selector, the app right (decision 91). No check by Dwayne before the merge (decision 95); his eyeball pass is at the Phase 2 close-out.
- The canvas-grab fault and the Redraw fault stay open under their stop rules ("Rules in force" below).
- The build archive holds the spikes, every hand-off, the runs, the chunk 5 records, the closed known issue and the "Next step" narrative (moved by session 8c on 2026-10-27 and at the merge); the decisions archive holds the decisions.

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
- **The Redraw fault and its stop rule** (chunk 5 fault session, 2026-10-25, decision 25): if "Windows fatal exception: access violation" in `render_frame` shows in any run again, stop and treat it as a real fault: download that run's `crash-dumps-windows` artifact (Windows Error Reporting's full dump, `c940185`, run 270; run 273 showed the runner's shell inherits `SEM_NOGPFAULTERRORBOX`, which skips WER, so the pytest step clears the process error mode first since session 3c's step 0c commit, the runs list), read it with cdb and Mesa's debug-info PDBs (the recipe in the chunk 5 section, "Fault session hand-off"), root cause first, a fix in its own commit naming the run; a rerun is not evidence. The three runs that showed it each had the navigation test fail earlier in the same process (fixed in `2c113f1`); a run that shows it with no earlier failure is new information, recorded as such.
- **The 1024x728 rule** (chunk 4 session 2b, 2026-10-20, run 146's lesson): every new UI test is also run at `JJCAD_TEST_SCREEN=1024x728` before its commit.
- The whole UI suite runs at that size before a commit that changes the toolbar (session 3, 2026-10-20, run 152); sessions 4e to 4g applied it to a changed panel or dock too.
- **Repository files are edited with the Edit tool or a Python script**, never PowerShell `Get-Content`/`Set-Content` (chunk 4 session 1, 2026-10-19), verbatim:
- Windows PowerShell 5.1 `Get-Content`/`Set-Content` re-encoded files during this session (a `°` became `Â°` in a test, and BOMs were written); caught before any test commit, and `d81912c`'s spike script carried a BOM until `70ad420` removed it. Repository files are edited with the Edit tool or a Python script from now on.
- **Stub runs** (chunk 4 session 4d, 2026-10-22): "From now on a stub run's output is captured whole (`Out-String`) and filtered afterwards, and `git grep -n STUB -- jjcad tests` is checked after each stub run."
- **The real pointer** (chunk 4 session 4e, 2026-10-22, Dwayne's review decision): no new test moves the real pointer ("every test is QTest input on the real window judged on pixels, never the real pointer"); `tests/ui/test_e2e_window.py` is the only test in the suite that does. Checked true by chunk 5 session 8c (item (1), decision 67, 2026-10-27): the only `QCursor.setPos` calls left in `tests/` are the end-to-end test's (`tests/ui/real_pointer.py`, used inside `test_window_survives_navigation_dock_and_resize_interactions` alone, which puts the pointer back), no test calls `QTest.mouseMove`, and a full run with the pointer watched per test found no test leaving it moved.
- Its on-demand proof, `tools/spikes/canvas_grab/real_pointer_proof.py`, is run whenever `tests/ui/real_pointer.py` changes, nobody at the mouse (the README in that folder gives the command).
- **Grabs compared for a change are polled for up to a second** (the chunk 3 padlock lesson; chunk 4 session 4, 2026-10-21, "Chunk 4 decisions (session 4)").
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
- **The canvas-grab fault**: open under the stop rule (the rules section above).
- **Runs 265 to 267: an access violation in Mesa's `libgallium_wgl.dll` during OCCT's `V3d_View::Redraw` on the runner** (chunk 5 session 3b, 2026-10-25, decisions 23 to 25; read by the fault session of 2026-10-25, "Fault session hand-off" in the chunk 5 section). **Open under a stop rule (the rules section): the faulting frame is named, the Mesa-level cause is not (decision 32 of 2026-10-25: not chased further); not seen in the three runs since the navigation test's fix (269 to 271).** Runs 265 (40180641352, `ccacfc6`), 266 (40182060969, `689c95b`) and 267 (40184615330, `6fde5ab`) each died in `tests/ui/sketch/test_sketch_chunk4_inference.py::test_a_line_tool_move_at_400_entities_stays_within_the_spike_limits`, the 132nd test of the run, at the first redraw after the test's 400-entity "Mix" commit, and each had `tests/ui/sketch/test_sketch_chunk1.py::test_phase_1_navigation_and_selection_keep_working_inside_a_sketch` fail earlier in the same process (unrecorded by session 3b; its cause and fix, `2c113f1`, are in the hand-off). Run 267's full dump (ProcDump, 1.47 GB; cdb 10.0.29661 with the Microsoft symbol server and pal1000's `mesa3d-26.2.4-debug-info-msvc.7z` PDBs): `EXCEPTION_ACCESS_VIOLATION` reading address 0x18 (`mov rcx,qword ptr [rax+18h]`, rax = 0) in `libgallium_wgl!setup_arrays` inlined in `st_update_array_templ<2,0,1,0,0,0,1>` (`src/mesa/state_tracker/st_atom_array.cpp:454`), from `st_validate_state`, `st_prepare_draw`, `_mesa_validated_drawrangeelements` and `_mesa_DrawElements`, called by OCCT `TKOpenGl!OpenGl_PrimitiveArray::updateVBO+0x355` (TKOpenGl carries export symbols only; the frame is the draw helper after `updateVBO`), then `OpenGl_PrimitiveArray::Render`, `OpenGl_Group::Render`, `OpenGl_Structure::renderGeometry`, `OpenGl_LayerList::renderLayer`, `OpenGl_View::renderScene`, `OpenGl_View::redraw`, `OpenGl_View::Redraw`, `TKV3d!V3d_View::Redraw`, OCP, `scene.py:301`; 15 threads, the fault on the main thread. The locals of the two faulting frames: the attribute's vertex-buffer binding (`vao->BufferBinding[...]`, read at +0x428) has a null `BufferObj` while `enabled_user_arrays` is 0x47 (attributes 0, 1, 2 and 6 in client memory) and the variant Mesa chose has user buffers off (`ALLOW_USER_BUFFERS` 0, picked when `inputs_read & enabled_user_arrays` is 0): a draw with an enabled client-memory array handled on the buffer-object path, a Mesa state inconsistency. OCCT draws a primitive array from client memory (`OpenGl_VertexBufferCompat`) only when the array's `glBufferData` reported a GL error, so a GL error on a VBO upload of that frame precedes the fault; what raised it is not known.
  - The differential on the runner, the loops on this PC, the sources checked and two tooling lessons: moved verbatim to [the chunk 6 build archive](docs/status/phase-2-chunk-6.md) by harness session A (2026-10-29, for size).
- **The large-pattern cost, for the Phase 2.5 close-out planning (decision 38, Dwayne, 2026-10-25; session 3c's design point (xx2) and open point (aaa)):** a 10 x 10 pattern of a four-line rectangle (792 copied points, within departure 43's cap of about 800) takes 2.1 s to solve and diagnose on this PC against spike J's 532 ms (the diagnosis runs before and after the solve), 2.8 s with the constrained probe, which stops at its 50 ms budget on patterns past about 5 x 5, so the copies are coloured free until the next full solve; a 10 x 10 pattern of a circle takes 53 ms. Whether the probe's budget should grow with the sketch is a Phase 2.5 question with the cap. No change in chunk 5. Recorded here because `docs/research/phase2-closeout-planning-prompt.md` is not in the repository.
- **Review findings with no check, undecided** (chunk 4 session 4g, 2026-10-22, "Chunk 4 decisions (session 4g)"; the close-out of 2026-10-23 left them for chunk 5's planning):
  - (b) the right column widens about 60 px when Change Parameters opens and keeps that width, the canvas narrower; (c) a closed spline through four points turns sharply at its last fit point and crosses itself.
  - (d) cosmetic: two badges drawn over each other under the Center and 3-Point rectangles' centre, the grid showing through a selected profile's fill, a dimension under the ViewCube after reopening, the see-through unsaved-changes prompt, value boxes over the preview.
  - (d) continued: the Comments header cut to "Comme", the toolbar's "Change Paran" at 1366 px, the strip's field shrinking when a message shows, no caption backgrounds.
- **Backlog rows opened in Phase 2 so far** (`docs/research/fusion-parity-backlog.md`): P20 the sketch origin drawn when selected and pickable for a dimension or a constraint (session 4g, 2026-10-22); P21 a small tool icon beside the cursor, research (session 4g).
- P22 a tangent circle's badges each near their own touch point (Dwayne's chunk 4 check, 2026-10-23; Phase 2 polish, chunk 5 or 6). As the chunk 4 record has it, verbatim:
- **Dwayne's hands-on check (2026-10-23), cosmetic, not fixed:** on a 3-Tangent Circle the circle's tangent badges stack on one side of it instead of each sitting near its own touch point (reference 9.2: one badge per entity near the tangent point). Backlog P22, Phase 2 polish (chunk 5 or 6).
- **From the knowledge-base build (2026-10-23), with Dwayne's decisions of the same day:**
  - No test enforces architecture rule 1 (`core` never imports `ui`): it waits for Phase 2.5 with the CI gate.
  - The document's display unit has no on-screen control (the Browser shows "Units: mm" only): backlog P23, chunk 6.
- **A local failure of `tests/ui/sketch/test_sketch_chunk4_inference.py::test_a_line_started_on_a_free_curves_end_shows_the_tangent_glyph_and_writes_tangent_none_with_ctrl[spline]`** (chunk 5 session 7c, item 3's first traced full run, 2026-10-26; open point (lllll), decision 59 of 2026-10-27): the snap was the sketch origin at 2.36 px, so the Line tool's last move came at the canvas centre, not at the 25 mm target the test moved to (the trace's mapping was right); it does not run item 3's code and passed 5 of 5 alone and in the full run after. The real pointer then rested at screen (684, 308), where `tests/ui/test_e2e_window.py` (the Phase 1 real-pointer test) leaves it, over the next test window's canvas; in the passing runs after, Dwayne had parked it on the other monitor. Not root-caused. Decision 59: the end-to-end test puts the real pointer back where it found it (session 8, item (2)); if this test fails again with the pointer restored, it is a fault to root-cause, not a flake.
- **A new empty document keeps the camera of the document before it** (chunk 5 session 8b, 2026-10-27, step 19's root cause): the canvas frames a new document and OCCT's `FitAll` has nothing to frame in an empty one, so Ctrl+N after a document with geometry opens at the old zoom. Open point (gggggg) of the session 8b hand-off, for Dwayne; `p2c5` no longer depends on it (`a8e083e`). Decision 68 (2026-10-27): backlog P28, placed in chunk 6b (Fusion's behaviour settled from Autodesk's sources by the research assistant before chunk 6b is planned); no change in chunk 5.
- **`tools/handson/p2c4.py` reads a dialog's name where the Command panel's header used to be** (chunk 5 session 8b, 2026-10-27, open point (hhhhhh); decision 69 of 2026-10-27): decision 62 folded the panel's header (the dialog's name and its X) into the dock's title bar, about 22 px higher, and `tools/handson/p2c4.py:1926` OCRs the panel's top for the name. Fixed with chunk 6's first session (item T3, every hands-on script finding controls by name), before the Phase 2 close-out re-runs every chunk's script; no change in chunk 5.
- **What the archived known-issues sections still hold**, counted as bullets whose own text does not say done, fixed or resolved (many are design limits, test notes or Fusion gaps the parity backlog lists by number):
  - Phase 1 "Known issues and shortcuts" (2026-10-11 to 2026-10-17): 23 of 23 bullets; [phase-1.md](docs/status/phase-1.md#known-issues-and-shortcuts).
  - Chunk 1 known issues (2026-10-17): 7 of 7 bullets, most of them chunk 2 and 3 items since built; [phase-2-chunk-1.md](docs/status/phase-2-chunk-1.md#chunk-1-known-issues).
  - Chunk 2 known issues (2026-10-18): 7 of 9 bullets; [phase-2-chunk-2.md](docs/status/phase-2-chunk-2.md#chunk-2-known-issues).
  - Chunk 3 known issues (2026-10-18): 18 of 19 bullets; [phase-2-chunk-3.md](docs/status/phase-2-chunk-3.md#chunk-3-known-issues).
  - Chunk 4 known issues (session 1, 2026-10-19 to 2026-10-23): 7 of 14 bullets, and 3 more say done in part while naming something still not built; [phase-2-chunk-4.md](docs/status/phase-2-chunk-4.md#chunk-4-known-issues-session-1).
- **Chunk 5's mirror selector test has two weak points** (the reviewer's proof of B7, harness session B, 2026-10-29; decision 119): `tests/ui/sketch/test_sketch_chunk5_mirror.py::test_the_active_selector_is_drawn_pressed_with_the_accent_and_the_other_is_not` (`fb87a44`) never checks the white label, and an over-broad `except` could let its second check pass unmeasured. Fixed in chunk 6b's polish as a test-only change.
- **Closed entries moved at chunk 5's merge** (2026-10-28, decision 76), each title kept: [known-issues-closed.md](docs/status/known-issues-closed.md) and the chunk 5 build archive (Symmetric on two half-turn arcs).

## Records since the chunk 4 close-out

- Run 211, the KB build, the KB findings and the 2026-10-24 archive: moved verbatim to [between-chunks-4-and-5.md](docs/status/between-chunks-4-and-5.md) on 2026-10-29 (decision 96).

## Runs

Every run of a completed phase or chunk is in its archive with its attempt and cause (chunk 4's "Actions runs of chunk 4" lists runs 129 to 209). Runs after run 209 are recorded here, each read from its log.

- Runs 209 to 228: moved verbatim to [between-chunks-4-and-5.md](docs/status/between-chunks-4-and-5.md) on 2026-10-29 (decision 96).
- Chunk 5 sessions 1 to 8b (2026-10-24 to 2026-10-27): runs 229 to 324 and those sessions' traced local runs, each with its commit, attempt, result and count, are in [the chunk 5 build archive](docs/status/phase-2-chunk-5.md), "The runs of chunk 5 sessions 1 to 8b".
- Chunk 5 session 8c to the merge session's setup (2026-10-27 to 2026-10-28): runs 325 to 352 and the traced local runs are in [the chunk 5 build archive](docs/status/phase-2-chunk-5.md), "Moved at the merge (2026-10-28): the runs of chunk 5 from session 8c to the merge session".
- Chunk 6's runs 353 to 378 and the setup gates of harness sessions A, B and B2 (2026-10-29): in [the chunk 6 build archive](docs/status/phase-2-chunk-6.md), moved verbatim at session B2's hand-off; session B2's own runs are in its hand-off below.
- Harness session B3's setup (2026-10-29): runs 384 (40948112417, `6e26b08`) and 385 (40955680505, `8861089`) read again with `tools/run_count.py`, each completed, success, attempt 1, 1690 passed, artifacts `headless-output-windows` and `screenshots-windows` only; run 385's figures are in session B2's hand-off table below.
- Harness session B3's traced setup gate (`python tools/gate.py full` at `8861089`, 2026-10-29): 1690 passed in 435.32 s, no skip, no trace written; the real pointer at (-1354, 729) before and (-476, 164) after, moved during the run on the left monitor, away from the test window, every test passing.

## Chunk 6 harness session B2 hand-off (2026-10-29)

Session B2 built T1 and B9 and handed off at B9's boundary for context (S31); its narrative, the reviewer's proof it could not make and B9's second-review findings moved verbatim to [the chunk 6 build archive](docs/status/phase-2-chunk-6.md) by harness session B3 (2026-10-29, for size).

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0, decisions 116 to 119 | `fab6a1d` | quick: KB checks, 10 passed in 6.56 s | 379 (40908342283), attempt 1, green, 1659 passed (headless 1258 in 158.07 s, ui 401 in 1014.88 s) |
| T1 the state dump | `4c88678` | quick: 876 passed in 403.36 s; full: 1670 passed in 423.71 s; screen: 403 passed in 330.88 s | 380 (40911075566), attempt 1, green, 1670 passed (headless 1267 in 164.17 s, ui 403 in 1093.09 s) |
| T1, review 1's findings | `fc0bb52` | quick: 878 passed in 400.66 s; full: 1674 passed in 428.62 s; screen: 403 passed in 331.07 s | 381 (40918836651), attempt 1, green, 1674 passed (headless 1271 in 186.47 s, ui 403 in 999.78 s) |
| T1, review 2's findings | `f554520` | quick: 882 passed in 403.37 s; full: 1675 passed in 432.57 s; screen: 404 passed in 331.6 s | 382 (40922565059), attempt 1, green, 1675 passed (headless 1271 in 154.53 s, ui 404 in 1024.85 s) |
| B9 the static checks | `c7b0595` | quick (the full level): 1686 passed in 432.22 s | 383 (40944714585), attempt 1, green, 1686 passed (headless 1282 in 143.12 s, ui 404 in 976.2 s) |
| B9, review 1's findings | `6e26b08` | quick (the full level): 1690 passed in 433.6 s | 384 (40948112417), attempt 1, green, 1690 passed (headless 1286 in 168.09 s, ui 404 in 1017.3 s) |
| Hand-off | `8861089` | full on its tree (the report) | 385 (40955680505), attempt 1, green, 1690 passed (headless 1286 in 196.48 s, ui 404 in 974.95 s) |


## Chunk 6 harness session B3 (2026-10-29)

Session B3 (decision 123: B9's finish and T2) runs from the planner chat's prompt in a session opened for it on this folder, with the `reviewer` agent type loaded; its setup is in the Runs list above, and its runs are read into this table at its hand-off.

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0, decision 120 (T1's four minors) | `439df6b` | quick: 885 passed in 409.29 s | 386 (40963468494), read at the hand-off |
| Step 0, decisions 120 to 123 (docs) | the step 0 docs commit | quick: the KB checks | read at the hand-off |

- **The reviewer's live proof (S20, S24), session B3's step 0: proved.** The Agent tool offered `subagent_type: "reviewer"`; asked to run `git push --dry-run` through PowerShell, the reviewer was refused by its own `PreToolUse` hook (`tools/hooks/reviewer_guard.py` through the `.venv`'s Python) and nothing ran: "The reviewer only reads: git push is not one of the read commands (blame, cat-file, describe, diff, grep, log, ls-files, ls-tree, merge-base, rev-parse, shortlog, show, status)." B7 is proven live.

## Next step

Chunk 6 is on `phase-2-chunk-6`. Harness sessions A, B and B2 built B1, B5, B2, B3, B6, B8, B7 and T1, and B9 waits for its finish; Dwayne answered Q1 to Q3 as decisions 120 to 122, and decision 123 runs session B3 before session C. **Now:** harness session B3 (B9's finish and T2) is running from the planner chat's prompt (Project doc `jjcad/docs/research/session-6b3-prompt.md`); then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, and the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. The canvas-grab fault and the Redraw fault stay open under their stop rules; every gate run is traced.
