# Scripts and tools

**Who this is for:** anyone who runs or changes a script outside the app: the hands-on check, a spike, a sample-file maker, the KB generator or the CI workflow.
**Read this when:** you need to run one of them, read what it wrote, or know its quirks before trusting its output.

Back to [INDEX.md](INDEX.md). Related: [09-testing-and-verification.md](09-testing-and-verification.md) (how the tests, the Actions run and the hands-on reports are used as evidence), [01-architecture.md](01-architecture.md) (the code the scripts drive), [10-glossary.md](10-glossary.md).

Every script below exists in the repo at `main @ 55ad577` (2026-10-23); each claim names its file and line. The table between the `kb:generated` markers is written by `python tools/kb_gen.py`. All commands run from the repo root inside `.venv` (in a new PowerShell terminal: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then `.venv\Scripts\Activate.ps1`). The app imports nothing under `tools/`; the test suite imports only `tools/kb_gen.py` (in `tests/unit/test_kb_gen.py`), and everything else there is run by hand (`tools/spikes/canvas_grab/README.md:3` says so for its folder).

## 1. Every script

<!-- kb:generated start:scripts -->
| Script | Lines | What it is (first docstring line) |
|---|---|---|
| `tools/handson/__init__.py` | 1 | Automated hands-on checks: the driver and one module of steps per chunk. |
| `tools/handson/chunk5.py` | 669 | The Phase 1 chunk 5 hands-on steps (marking menu, S-key command search, box selection), unchanged in behaviour from the original single-file script; run with ``python tools/handson_check.py --chunk chunk5``. The twelve steps are the chunk 5 checklist in docs/status/phase-1.md. |
| `tools/handson/diag_c2.py` | 90 | Diagnosis with real OS input for Dwayne's chunk 2 findings 2 and 4: a drag then Ctrl+Z (the undo stack's labels before and after, from the probe), and a right-click near the canvas's right edge with the palette open (is the E wedge drawn?). Screenshots go to handson_out/diag_c2/. |
| `tools/handson/driver.py` | 555 | Driver for the automated hands-on checks: launching the real app with the rectangle probe on, OS-level input through pyautogui, Windows OCR, pixel helpers, the step results and the report. One module of steps per chunk (``chunk5.py`` for Phase 1, ``p2c1.py`` for Phase 2 chunk 1, ...) uses these; ``tools/handson_check.py`` is the launcher. |
| `tools/handson/p2c1.py` | 710 | Phase 2 chunk 1 hands-on steps (docs/PHASE2-PLAN.md, "Hands-on steps (p2c1)"), performed with real mouse and keyboard input and judged from screenshot pixels and OCR; the Confirm (section 15) rows are reported as NEEDS-HUMAN with "confirm against Fusion if available, else accept the stated expectation". |
| `tools/handson/p2c2.py` | 921 | Phase 2 chunk 2 hands-on steps (docs/PHASE2-PLAN.md, "Hands-on steps (p2c2)"), performed with real mouse and keyboard input and judged from screenshot pixels and OCR; the Confirm (section 15) rows are reported as NEEDS-HUMAN with "confirm against Fusion if available, else accept the stated expectation". The probe (``JJCAD_HANDSON_RECTS``) only says where things are; every verdict comes from the screenshots. |
| `tools/handson/p2c3.py` | 1204 | Phase 2 chunk 3 hands-on steps (docs/PHASE2-PLAN.md, "Hands-on steps (p2c3)", as amended by the chunk's decisions: step 2's duplicate dimension is created driven after the dialog's Create driven and opens no box; step 6's Radius is chosen by right-click after the circle is picked), performed with real mouse and keyboard input and judged from screenshot pixels and OCR; the Confirm (section 15) rows are reported as NEEDS-HUMAN with "confirm against Fusion if available, else accept the stated expectation". The probe (``JJCAD_HANDSON_RECTS``) only says where things are; every verdict comes from the screenshots. |
| `tools/handson/p2c4.py` | 2612 | Phase 2 chunk 4 hands-on steps (docs/PHASE2-PLAN.md, chunk 4, "Hands-on steps (p2c4, replacing the list above)", with the session's approved changes folded in), performed with real mouse and keyboard input and judged from screenshot pixels and Windows OCR; the Confirm rows are reported as NEEDS-HUMAN with "confirm against Fusion if available, else accept the stated expectation". The probe (``JJCAD_HANDSON_RECTS``) only says where things are; every verdict comes from the screenshots. |
| `tools/handson_check.py` | 28 | Automated hands-on check: launches the real app and performs the chunk's hands-on checklist with OS-level input (pyautogui), judging every step from screenshot pixels and Windows OCR. The code lives in ``tools/handson/``: ``driver.py`` (launch, input, OCR, pixels, report) and one module of steps per chunk (``chunk5.py``, ``p2c1.py``, ``p2c2.py``, ``p2c3.py``, ``p2c4.py``). |
| `tools/kb_gen.py` | 1018 | Knowledge-base generator: writes the generated blocks of docs/kb from the app itself. |
| `tools/spikes/canvas_grab/burn.py` | 20 | CPU load for the diagnosis: one spinning process per core but one, for the given seconds. |
| `tools/spikes/canvas_grab/grab_diag.py` | 59 | pytest plugin (session 4c diagnosis, not committed): wrap each test module's ``grab_canvas`` so every grab is compared with a second grab taken after 500 ms more of painting. A grab whose sketch-blue pixel count differs from the later one is logged with the frame counts, so a failing pixel check can be told apart: the geometry there later (a grab taken too early) or never there (the app did not redisplay). |
| `tools/spikes/canvas_grab/interfere.py` | 27 | Interference for the real-cursor proof (session 4c): ``pointer`` keeps moving the OS pointer to the screen's top-left corner area; ``window`` shows a topmost window titled "Interfering window" over the screen centre and brings it to the front. Both run for the given seconds after a delay. |
| `tools/spikes/canvas_grab/real_pointer_draft.py` | 72 | The real OS pointer for the end-to-end tests (Phase 1: the hover travels through the window system). The pointer and the foreground are shared with whoever sits at the PC, so a wait for the canvas to see the pointer that runs out says why in plain English: the pointer was moved outside the test, another window took the foreground, another window lies over the canvas, or (none of those) the canvas did not see a real hover. |
| `tools/spikes/canvas_grab/real_pointer_proof.py` | 85 | The real-pointer helper names what took the pointer (session 4d, the real-cursor fault: ``test_window_survives_navigation_dock_and_resize_interactions`` twice timed out silently while waiting for the canvas to see the real pointer). A small window over the canvas centre takes the real pointer in three ways, each with the real OS pointer and window system: it keeps moving the pointer off itself, it takes the foreground, or it only lies there. The wait fails with the plain sentence for each, never a bare timeout. |
| `tools/spikes/canvas_grab/rep_canvas_grab.py` | 18 | Throwaway (session 4c diagnosis, not committed): the three canvas-grab tests, repeated. |
| `tools/spikes/canvas_grab/stale_diag.py` | 80 | pytest plugin (session 4c diagnosis, not committed): log every moment the canvas widget's size and the OCCT view's size disagree (the view takes the new size only at the next paint): an ``at()`` call, a mouse event reaching the canvas, a canvas grab; and each canvas resize with the frame count. |
| `tools/spikes/canvas_grab/trace_diag.py` | 131 | pytest plugin (session 4c diagnosis, not committed): a per-test trace of the canvas: resizes, painted frames, the projection (where the origin and a 100 mm X point land) at every ``at()`` call, mouse event and grab, and the view-size staleness. The trace is written only for a test that fails. |
| `tools/spikes/sketch_curvature.py` | 190 | Chunk 4 spike E: Curvature (G2) feasibility in PlaneGCS (plan question 17). |
| `tools/spikes/sketch_dimension_paint.py` | 192 | Chunk 3 spike: what does it cost to paint dimension labels (text, two arrow heads, two extension lines and a dimension line each) in the canvas overlay on every frame? |
| `tools/spikes/sketch_dimensions.py` | 433 | Chunk 3 spike: PlaneGCS forms for every dimension type, and how the diagnosis tells an over-constraining dimension (to be created driven after a warning) from a conflicting geometric constraint (refused). |
| `tools/spikes/sketch_drag.py` | 266 | Chunk 2 spike (docs/PHASE2-PLAN.md, chunk 2 scope): how should direct drag drive PlaneGCS so that the dragged point stays under the cursor? |
| `tools/spikes/sketch_fillet.py` | 379 | Chunk 5 spike H: the sketch Fillet's geometry and what the solver makes of it, measured before any test expectation is written (docs/PHASE2-PLAN.md, chunk 5, (b) H). |
| `tools/spikes/sketch_fixed_constants.py` | 273 | Chunk 4 session 3d spike: fixed geometry held as solver constants. |
| `tools/spikes/sketch_hittest.py` | 104 | Chunk 2 spike (docs/PHASE2-PLAN.md 2.3, risk "Python hit testing on large sketches"): how long do the pure-Python hit test, point snap and a box test take on a 400-entity sketch? |
| `tools/spikes/sketch_move_rotate.py` | 265 | Chunk 5 spike I: Move/Copy's Rotate, which drops the constraints that would forbid the turn and keeps those among the selection (reference 6.7, 14.14), measured before any test expectation is written (docs/PHASE2-PLAN.md, chunk 5, (b) I). |
| `tools/spikes/sketch_offset.py` | 723 | Chunk 5 spike F: the sketch Offset's geometry, measured before any test expectation is written (docs/PHASE2-PLAN.md, chunk 5, (b) F). |
| `tools/spikes/sketch_parameters.py` | 236 | Chunk 3 spike: the ROADMAP's 50 ms pass criterion on the two hands-on sketches, and the cost of a parameter change at size. |
| `tools/spikes/sketch_pattern_mirror.py` | 401 | Chunk 5 spike J: the pattern and mirror composites in PlaneGCS, measured before any test expectation is written (docs/PHASE2-PLAN.md, chunk 5, (b) J). |
| `tools/spikes/sketch_redisplay.py` | 220 | Chunk 1 spike (docs/PHASE2-PLAN.md 2.3): what does it cost to rebuild and redisplay a sketch's OCCT presentation on every frame, and how exact is the pick ray meeting the sketch plane at 100, 125 and 150 percent display scale? |
| `tools/spikes/sketch_shapes.py` | 550 | Chunk 4 spike C: the constraint sets of the new shapes, measured in PlaneGCS before any solver case or test expectation is written. |
| `tools/spikes/sketch_snaps.py` | 346 | Chunk 4 spike D: snap and intersection finding at 50 and 400 entities. |
| `tools/spikes/sketch_spline.py` | 273 | Chunk 4 spike B: fit-point spline solving in PlaneGCS. |
| `tools/spikes/sketch_symmetry.py` | 168 | Chunk 2 spike: which PlaneGCS formulations give Collinear and Symmetry the right degrees of freedom with no false redundancy? |
| `tools/spikes/sketch_text.py` | 192 | Chunk 4 spike A: text building time and validity through OCCT. |
| `tools/spikes/sketch_trim.py` | 447 | Chunk 5 spike G: the geometry of Trim, Extend and Break, measured before any test expectation is written (docs/PHASE2-PLAN.md, chunk 5, (b) G). |
| `tests/data/make_box_v1.py` | 32 | Writes ``box_v1.jjcad``: the Phase 0 sample part (a box with one filleted edge driven by the parameters L, W, H and R) saved by the schema version 1 code, before chunk 3 bumped the schema to 2 for expressions and parameters. The migration test opens it and regenerates the same box. Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 1 (``python tests/data/make_box_v1.py``); it refuses to run at any other. |
| `tests/data/make_params_v2.py` | 36 | Writes ``params_v2.jjcad``: the Phase 0 sample part with a fifth user parameter ``width`` added after L, W, H and R, saved by the schema version 2 code, which wrote ``history.json`` with sorted keys and so lost the parameters' creation order (Dwayne's chunk 3 finding 5). The migration test opens it through ``migrate_v2_to_v3`` (the order of a v2 file is the sorted one, the best it has) and the round-trip test checks that schema 3 keeps the order. Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 2 (``python tests/data/make_params_v2.py``); it refuses to run at any other. |
| `tests/data/make_sketch_v3.py` | 69 | Writes ``sketch_v3.jjcad``: the Phase 0 sample part with a user parameter ``width`` and a sketch on XY holding a rectangle (chained, horizontal and vertical sides), a tangent arc off its top-right corner, a circle and a point, dimensioned by a value, an expression of ``width``, an angle with its quadrant and a diameter, saved by the schema version 3 code. The migration test opens it through ``migrate_v3_to_v4`` and checks that it regenerates the same sketch (schema 4, Phase 2 chunk 4 item 3, adds entity types, composite constraints, the sweep dimension and dimension names; nothing in a schema 3 file changes). Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 3 (``python tests/data/make_sketch_v3.py``); it refuses to run at any other. |
| `tests/data/make_sketch_v4.py` | 57 | Writes ``sketch_v4.jjcad``: the schema 3 sample's sketch (``make_sketch_v3.build_sketch``: a rectangle whose first corner sits on the sketch origin, held there by a Fix, a tangent arc, a circle, a point and four dimensions) with an ellipse and a line drawn from the origin to (-20, 15), saved by the schema version 4 code. Schema 5 (Phase 2 chunk 4 session 4g, fix 6) adds the sketch origin as a point reference; a schema 4 file has none, so the migration test opens it through ``migrate_v4_to_v5`` and checks that nothing changes: the points at the origin stay as they were, joined to nothing new. Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 4 (``python tests/data/make_sketch_v4.py``); it refuses to run at any other. |
| `tests/data/make_sketch_v5.py` | 67 | Writes ``sketch_v5.jjcad``: the schema 4 sample's sketch (``make_sketch_v4.build_sketch``: a rectangle with a corner on the origin held by a Fix, a tangent arc, a circle, a point, four dimensions, an ellipse and a line from the origin) with that line's start joined to the sketch origin (schema 5), two arcs mirrored about a fixed vertical construction line by a Symmetric constraint, and a fit-point spline, saved by the schema version 5 code. Schema 6 (Phase 2 chunk 5 item 2) adds ``Constraint.params``, empty for every constraint type that exists; a schema 5 file has none, so the migration test opens it through ``migrate_v5_to_v6`` and checks that it regenerates the same sketch with every constraint's ``params`` empty. Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 5 (``python tests/data/make_sketch_v5.py``); it refuses to run at any other. |
| `tests/data/make_sketch_v6.py` | 60 | Writes ``sketch_v6.jjcad``: the schema 5 sample's sketch (``make_sketch_v5.build_sketch``) plus an ellipse broken into two elliptical arcs (``ellipse_arc``, the entity type schema 6 added in Phase 2 chunk 5 item 2), saved by the schema version 6 code. Schema 7 (chunk 5 item 5) lets a dimension refer to an offset link (a constraint ID) as the offset distance does; a schema 6 file has no such reference, so the migration test opens it through ``migrate_v6_to_v7`` and checks that it regenerates the same sketch. Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 6 (``python tests/data/make_sketch_v6.py``); it refuses to run at any other. |
| `tests/data/make_sketch_v7.py` | 67 | Writes ``sketch_v7.jjcad``: the schema 6 sample's sketch (``make_sketch_v6.build_sketch``) plus a rectangle offset outward by 3 mm with its offset dimension, the dimension that refers to the offset link by its constraint ID (what schema 7, Phase 2 chunk 5 item 5, added), saved by the schema version 7 code. Schema 8 (chunk 5 item 7, decision 30 of 2026-10-25) adds the ``pattern`` constraint type; a schema 7 file has none, so the migration test opens it through ``migrate_v7_to_v8`` and checks that it regenerates the same sketch. Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 7 (``python tests/data/make_sketch_v7.py``); it refuses to run at any other. |
| `tests/data/make_step_fixture.py` | 114 | Writes ``inch_box.step``: a 1 x 2 x 0.5 inch box as an AP214 STEP file with INCH length units, produced by this script and not by OCCT, so the reader is tested on a file from a foreign writer. Run it to regenerate the fixture (``python tests/data/make_step_fixture.py``). |
| `tests/data/make_two_boxes_step.py` | 41 | Writes ``two_boxes.step``: two separate solids in one millimetre STEP file, for the Isolate tests and the hands-on check of chunk 5 (one body can be hidden while the other stays). A 40 x 20 x 10 box at the origin and a 15 x 15 x 15 cube 20 mm beyond it along X. Run it to regenerate the fixture (``python tests/data/make_two_boxes_step.py``). |
| `tests/data/make_unsolvable_sketch.py` | 46 | Writes ``unsolvable_sketch.jjcad``: a document whose one sketch cannot be solved, for the chunk 2 feedback tests and the hands-on check (U8: red geometry and the "Over-constrained" label are JJ CAD's, on an unsolvable load only). Sketch1 on XY holds a 40 mm line with its start fixed and two distance dimensions on it, 40 and 45, which conflict (solver case 29). Run it to regenerate the fixture (``python tests/data/make_unsolvable_sketch.py`` from the repo root inside .venv). |
| `tests/ui/_pick_at_scale.py` | 112 | Helper run by ``test_picking_scale.py`` in a subprocess with ``QT_SCALE_FACTOR`` set. It builds the real host window with the built-in plugins, hovers and clicks known positions in logical coordinates, and prints the picked and selected element IDs as JSON on the last line. |
| `tests/ui/_relaunch_app.py` | 88 | Helper run by ``test_relaunch.py`` in a subprocess: the real launch path (``jjcad.ui.app.build``) with the layout file in ``JJCAD_DATA_DIR``. |
| `.github/workflows/tests.yml` | 116 | GitHub Actions: the Windows test run (see 09-testing-and-verification.md) |
<!-- kb:generated end:scripts -->

## 2. The hands-on check

### 2.1 Running it

`tools/handson_check.py` is a launcher (`tools/handson_check.py:1-28`); the work is in `tools/handson/`: `driver.py` (launching the app, real input, OCR, pixel helpers, the report) and one module of steps per chunk. Install its extra once: `pip install -e ".[handson]"` (pyautogui and the Windows OCR packages, `pyproject.toml:22-32`).

| Command | Runs |
|---|---|
| `python tools/handson_check.py` | the Phase 2 chunk 4 list (`--chunk p2c4`, the default; steps 0 to 16, step 0 always first, `tools/handson/p2c4.py:2550-2553`) |
| `python tools/handson_check.py --chunk p2c3` | Phase 2 chunk 3 (steps 0 to 10) |
| `python tools/handson_check.py --chunk p2c2` | Phase 2 chunk 2 (steps 0 to 10) |
| `python tools/handson_check.py --chunk p2c1` | Phase 2 chunk 1 (steps 1 to 10) |
| `python tools/handson_check.py --chunk chunk5` | the Phase 1 chunk 5 list (steps 1 to 11, plus a two-box STEP run and a timing run on a big part unless `--skip-extra`; `--big <file>` names the big part, `tools/handson/chunk5.py:599-604`) |
| `... --steps 1,2,3` | some steps only |
| `... --no-countdown` | no five-second countdown before the first input |

(`tools/handson/driver.py:529-553` picks the chunk module; each module's own `main` takes `--steps` and `--no-countdown`.)

**What it writes**: `handson_out/<chunk>/REPORT.md` and every screenshot beside it (`driver.py:35`, `488-502`; each module's `OUT_DIR`, for example `p2c4.py:41`). `handson_out/` is not in git: the reports stay on Dwayne's PC, and the KB cites them by path and date ([09-testing-and-verification.md](09-testing-and-verification.md) §9.1 lists them and explains the six columns).

**How it works**: the app is started with `JJCAD_HANDSON_RECTS` naming a file (the probe writes the screen rectangles of its widgets there every 100 ms, `jjcad/ui/handson_probe.py:1-26`) and `JJCAD_DATA_DIR` pointing at a fresh folder (`driver.py:198`); the script reads the rectangles to know where to click, moves the real mouse and presses real keys with pyautogui, takes screenshots and judges every step from their pixels and Windows OCR, never from the probe.

### 2.2 Its quirks (read before trusting a run)

- **Nobody at the mouse, the window unobscured.** It moves the real pointer; a person at the mouse or a window in front (a full-screen video once did, `docs/status/phase-2-chunk-1.md`, chunk 1 build state, "Tests on this PC") spoils the run.
- **The fail-safe stays on**: moving the mouse into the top-left corner of the screen aborts the run with pyautogui's `FailSafeException` (`driver.py:40`). Each pyautogui call pauses 50 ms (`driver.py:41`).
- **A double-click needs two clicks about 120 ms apart**: pyautogui's zero-interval double-click is not seen as a double-click by Windows (`docs/status/phase-2-chunk-1.md`, chunk 1, the automated hands-on check).
- **Windows OCR cannot read a 12 px dimension label of one or two digits** ("60", "8", "(4)"); such a step checks that glyphs are drawn there and is NEEDS-HUMAN (`docs/status/phase-2-chunk-3.md`, chunk 3 hands-on notes).
- **A step's shot can come before the app catches up**: session 4e's review found a false PASS that way, and `p2c4` step 4 now waits for the probe's value box to read the expected angle (at most 1.5 s, a timing aid, never a verdict) before its shot (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4g)", fix 8).
- **Native dialogs are typed into**: `p2c1` step 9 drives the Save As and Open dialogs by typing a path and Enter and reads them by OCR (`docs/status/phase-2-chunk-1.md`, "Chunk 1 known issues").
- **One path is Dwayne's**: the Phase 1 timing run reads `C:\Users\dwayn\Downloads\M100.step` unless `--big` names another file (`driver.py:37`).
- **Two packages it imports are not declared** (found while writing this page, reported, not changed: `pyproject.toml` is outside this pass's allowed writes): `tools/handson/driver.py:30-32` imports `numpy` and `PIL` (Pillow), and the chunk modules do too, but the `handson` extra (`pyproject.toml:23-32`) does not list them. On this PC `pip show` reports both are required only by `matplotlib`, which the project does not declare either. A clean `pip install -e ".[handson]"` would therefore probably fail at `import numpy`; not tried in a clean environment.
- **Confirm rows are NEEDS-HUMAN by design**, so a perfect run is never all PASS.

### 2.3 The other script in `tools/handson/`

`tools/handson/diag_c2.py` is a one-off diagnostic from Dwayne's chunk 2 check: it drove the real app to test two of his findings (a drag undone in one Ctrl+Z step; the marking menu's E wedge at the canvas's right edge) and wrote screenshots to `handson_out/diag_c2/` (`diag_c2.py:19`); neither finding reproduced (`docs/status/phase-2-chunk-2.md`, "Dwayne's hands-on check of chunk 2"). `python tools/handson/diag_c2.py`.

## 3. The spikes

A *spike* is a throwaway measurement run before a test limit is written or a design chosen; its figures go into `STATUS.md`, and a test's limit is set from them, never guessed ([09-testing-and-verification.md](09-testing-and-verification.md) §7). Each runs as `python tools/spikes/<name>.py` (the chunk 1 to 3 spikes give that usage line in their docstrings; the chunk 4 ones have a `__main__` block), prints its figures, and changes nothing in the repo.

| Spike | Measured | Figures recorded in |
|---|---|---|
| `sketch_redisplay.py` | the cost of rebuilding and redisplaying a sketch's OCCT presentation on every frame; with `--scales`, how exact the pick ray is at 100, 125 and 150 % display scale | `docs/status/phase-2-chunk-1.md`, "Chunk 1 spike" |
| `sketch_drag.py`, `sketch_symmetry.py`, `sketch_hittest.py` | how a drag should drive PlaneGCS so the dragged point stays under the cursor; which forms give Collinear and Symmetry the right DOF with no false redundancy; the pure-Python hit test, point snap and box test on a 400-entity sketch | `docs/status/phase-2-chunk-2.md`, "Chunk 2 spikes" |
| `sketch_dimensions.py`, `sketch_parameters.py`, `sketch_dimension_paint.py` | PlaneGCS forms for every dimension type and how the diagnosis tells an over-constraining dimension from a conflict; the 50 ms criterion and a parameter change at size; the cost of painting dimension labels every frame (writes `test-output/spike_dimension_paint.png` when that folder exists, `sketch_dimension_paint.py:186`) | `docs/status/phase-2-chunk-3.md`, "Chunk 3 spikes" |
| `sketch_text.py`, `sketch_spline.py`, `sketch_shapes.py`, `sketch_snaps.py`, `sketch_curvature.py` | spikes A to E: text building time and validity through OCCT; fit-point spline solving; the new shapes' constraint sets; snap and intersection finding at 50 and 400 entities; curvature (G2) in PlaneGCS | `docs/status/phase-2-chunk-4.md`, "Chunk 4 spikes" |
| `sketch_fixed_constants.py` | fixed geometry held as solver constants (exploded "JJ CAD 42": 351 ms before the change); `--dump FILE` writes every solver case's outcome as JSON and `--diff A B` compares two dumps (`sketch_fixed_constants.py:1-25`, line 246) | `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 3d)" |

Some spikes served a **stop rule**: a result that would stop the session with a report to Dwayne instead of being worked round. Chunk 4's: "invalid faces on common fonts (spike A), or no spline form that takes a point-on-curve coincident under 50 ms at 20 points (spike B), stops the session with a report" (`docs/status/phase-2-chunk-4.md`, the chunk 4 section's opening build-order paragraph). Neither stopped the session: Text (item 4) and Fit Point Spline (item 11) were built after their spikes ("Chunk 4 spikes", A and B).

## 4. The canvas-grab kit

`tools/spikes/canvas_grab/` holds the tools for the two test faults investigated in sessions 4c and 4d; its `README.md` lists each file. In everyday use only two matter:

- **`trace_diag.py`**, the pytest plugin on for every local full run (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4d)"): `$env:PYTHONPATH = "tools\spikes\canvas_grab"; $env:TRACE_DIAG_LOG = "<a log path>"; .venv\Scripts\python.exe -m pytest -p trace_diag`, then remove `PYTHONPATH` (`README.md:18`). It writes the log and two PNGs only for a failing test; a clean run writes nothing.
- **`real_pointer_proof.py`**, the on-demand proof for `tests/ui/real_pointer.py`, run whenever that helper changes, nobody at the mouse: `.venv\Scripts\python.exe -m pytest -p tests.conftest -p tests.ui.conftest tools/spikes/canvas_grab/real_pointer_proof.py` (`README.md:14`). It was moved out of the suite because it moves the real pointer (Dwayne's decision, `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4e)").

The rest (`grab_diag.py`, `stale_diag.py`, `rep_canvas_grab.py`, `burn.py`, `interfere.py`, `real_pointer_draft.py`) were for the investigation: what each does is in `README.md:5-14`.

## 5. The sample-file makers

`tests/data/make_*.py` write the fixtures the tests open. Each runs as `python tests/data/<name>.py` from the repo root (their docstrings).

| Script | Writes | Notes |
|---|---|---|
| `make_box_v1.py` | `box_v1.jjcad`, schema 1 | refuses to run unless `SCHEMA_VERSION` is 1 (lines 21-22) |
| `make_params_v2.py` | `params_v2.jjcad`, schema 2 | refuses unless it is 2 (lines 24-25) |
| `make_sketch_v3.py` | `sketch_v3.jjcad`, schema 3 | refuses unless it is 3 (lines 53-54) |
| `make_sketch_v4.py` | `sketch_v4.jjcad`, schema 4 | refuses unless it is 4 (lines 41-42) |
| `make_unsolvable_sketch.py` | `unsolvable_sketch.jjcad`: a sketch whose two dimensions conflict (solver case 29) | for the chunk 2 feedback tests and the hands-on check; current schema |
| `make_step_fixture.py` | `inch_box.step`, a 1 x 2 x 0.5 inch box in inch units, written as text by the script, not by OCCT, so the reader is tested on a foreign writer's file (lines 1-4) | `tests/unit/test_step.py`, `tests/ui/test_step_open.py` |
| `make_two_boxes_step.py` | `two_boxes.step`, two solids in one millimetre file | `tests/ui/test_marking_menu.py`; the chunk 5 hands-on run (`tools/handson/driver.py:36`) |

Because the old-schema makers refuse to run at today's schema, an older sample can only be rewritten at the commit whose code had that schema, in a clean checkout of it. **Quirk:** the editable install's import hook maps `jjcad` to the main repo whatever `PYTHONPATH` says, so such a run must remove that hook and print `jjcad.__file__` to prove which code it used; the first schema 3 attempt silently used the working tree and was discarded (`docs/status/phase-2-chunk-4-decisions.md`, chunk 4, the schema 4 sample note). Each migration test opens these samples ([01-architecture.md](01-architecture.md) §9).

## 6. The KB generator

`tools/kb_gen.py` writes the generated blocks of `docs/kb/*.md` from the app loaded headless (the four built-in plugins in a fresh registry, no window) plus `pyproject.toml`, `jjcad.api`, the expression evaluator, the file format and the test and tool folders (`tools/kb_gen.py:1-32`). Its usage, copied from lines 23-31:

```text
python tools/kb_gen.py              rewrite every block of docs/kb/*.md
python tools/kb_gen.py --check      exit 1 naming the stale blocks (fix: run without --check)
python tools/kb_gen.py --list       the block names
python tools/kb_gen.py --print NAME print one block
python tools/kb_gen.py --versions   installed versions on this machine (never written to the KB)
python tools/kb_gen.py --refs REV   the hand-written ``path:line`` references into files changed
                                    since REV, each with what the line reads now (UPDATE.md step 5)
```

A file path after the command limits it to that file (`main`, lines 966-999). `--refs REV` is the re-check aid for the hand-written `path:line` citations (added in pass 4): it asks git which files differ between `REV` and the working tree and lists every citation in the hand-written text (outside the generated blocks) that points into one of them, with the KB line it sits on and what the cited source line reads now, so each can be confirmed or corrected; a bare file name such as `app.py:42-53` matches a changed file of that name, and a line past the end of the file is flagged (`line_references`, `references_into`, `refs_report`, `changed_files`, lines 869-951). It lists citations in the `` `path:line` `` form only; a bare path with "lines a-b" in the prose is found by searching the KB for the file's name. A block is placed in a KB file as an empty pair of markers, `<!-- kb:generated start:NAME -->` straight above `<!-- kb:generated end:NAME -->`; the script fills the space between them and leaves everything outside untouched. Nothing machine-specific goes in (no installed versions, paths or dates), so the blocks read the same on every machine (lines 16-21). The Fusion equivalents of the commands are the one hand-kept table inside it (`FUSION_EQUIVALENTS`, lines 67-178): a new command needs a row there, or `tests/unit/test_kb_gen.py` fails. **Quirk:** it writes LF line endings; git's `autocrlf` then warns "LF will be replaced by CRLF" at commit, which is harmless, and the staleness check reads either ending (`read_text`, line 851, opens the file with universal newlines; [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md), entry B12). When to run it: any commit that changes commands, menus, toolbars, shortcuts or command-line aliases (the block in `CLAUDE.md` under "Working rules for Claude Code"), and at every chunk close-out ([UPDATE.md](UPDATE.md)).

## 7. The CI workflow

`.github/workflows/tests.yml` runs the whole suite on a Windows machine with software OpenGL (Mesa llvmpipe, checksum-pinned) on every push; what each step does and how to read a run is in [09-testing-and-verification.md](09-testing-and-verification.md) §8.

## 8. The test helpers run as programs

Two files in `tests/ui/` are not test modules (their names start with an underscore) but programs a test starts in a separate process:

- `tests/ui/_relaunch_app.py`: run by `test_relaunch.py` through the real launch path (`jjcad.ui.app.build`) with the layout file in `JJCAD_DATA_DIR`; `change` alters the layout with real input and quits, `report` launches and prints what came back, and the test compares the two (lines 1-9).
- `tests/ui/_pick_at_scale.py`: run by `test_picking_scale.py` once per `QT_SCALE_FACTOR` (1, 1.25, 1.5); it builds the real window, hovers and clicks known positions and prints the picked IDs as JSON on its last line (lines 1-6).
