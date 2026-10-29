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

## Moved at harness session A's hand-off (2026-10-29): the runs of chunk 6 session 0 and the setup

From `STATUS.md`'s "Runs" at `9c33140`, lines 169 and 170 (as they stood). Nothing below is edited.

- Chunk 6 session 0 (2026-10-29), each attempt 1, green, 1536 passed, `screenshots-windows` only: run 358 (40845870017, `a542af5`, step 0, docs only) in 1185.10 s; run 359 (40847786876, `e608403`, the plan, docs only) in 1183.24 s. The approval commit's run is in session 0's report; the next session records it here.
- Runs 360 and 361 (2026-10-29), each attempt 1, green, `screenshots-windows` only: run 360 (40851192301, `49a7d3f`, the plan's approval, docs only), 1536 passed in 1205.33 s; run 361 (40854638576, `fb9e3c5`, the build method, docs only), 1536 passed in 1243.96 s. Harness session A's traced setup run at `fb9e3c5`: 1536 passed in 411.81 s, no skip, no trace, the pointer at (1149, 585) before and after.

## Moved at harness session A's hand-off (2026-10-29): the Redraw fault's sub-bullets

From `STATUS.md`'s "Open known issues" at `9c33140`, lines 131 to 134, the sub-bullets of the Redraw fault's entry (runs 265 to 267), moved for size; the entry itself and its stop rule stay in `STATUS.md`. Nothing below is edited.

  - **The differential, on the runner itself.** Runs 264 (green) and 265 (the first crash) ran on the same runner image (windows-2025) with the same packages (PySide6 6.12.0, cadquery-ocp 7.8.1.1.post1, Mesa 26.2.4, Python 3.12.10), so P20's code is the only software difference. The code before P20 (`54dc2c5`) plus the capture commit, pushed as the temporary branch `fault-265-differential` (`79420fc`, run 268, 40187319092): 162 passed, the crash test among them, no dump (the step then hit its 30-minute timeout under ProcDump, below). P20 touches no GL path; its one effect before the crash test is the navigation test's failure. With that test fixed (`2c113f1`), run 269 (40188100854) passed the crash point (161 passed in 1797.07 s, under ProcDump, no dump). Run 270 (40190348121, `c940185`, the same code with Windows Error Reporting in place of ProcDump and the plain pytest step), attempt 1: green, 1378 passed in 882.90 s, no dump, the branch's first green run since run 264; run 271 (40191564715, `51e98b0`, the hand-off, docs only), attempt 1: green, 1378 passed in 970.77 s.
  - **On this PC** (Mesa 26.2.4 llvmpipe from CI's archive, checksum checked, the three DLLs beside `.venv\Scripts\python.exe` and loaded by full path, `GALLIUM_DRIVER=llvmpipe`, `JJCAD_TEST_SCREEN=1024x728`, `PYTHONFAULTHANDLER=1`, nobody at the mouse, 24 CPUs): the test alone 30 times at `689c95b`, 30 passed, 0 access violations; the file 30 times, 15 passed each, 0; the sketch files in run order up to it 10 times, 112 passed and 1 failed each (the navigation test), 0. Hypotheses 1 to 3 measured with a logging plugin (one run): no `set_hover` call at all in the crash test (the origin is neither hovered nor selected), two sketch rebuilds after the commit (400 edges in one style, 552 free points, 886 region faces; 152 ms and 8 ms), the first frame after them 33.8 ms with the view size unchanged (no `SetSize`), no re-entrant `render_frame`, no `processEvents` inside a frame. Hypothesis 4 (`LP_NUM_THREADS`) not run: nothing reproduced to compare against.
  - **Sources checked (hypothesis 5), none a match:** Mesa bug 107295 (https://bugs.freedesktop.org/show_bug.cgi?id=107295: an access violation in Windows opengl32 at `glDrawArrays` with 2048 or more vertices, Mesa 18, resolved); Mesa bug 102148 (https://bugs.freedesktop.org/show_bug.cgi?id=102148: the qopenglwidget example crashing on llvmpipe win32 in `lp_fence_wait`, fixed 2017); Mesa bug 94522 (https://bugs.freedesktop.org/show_bug.cgi?id=94522: an llvmpipe crash gone with `LP_NUM_THREADS=1`, a use-after-free theory, 2016); OCCT 32508 (https://tracker.dev.opencascade.org/view.php?id=32508: `OpenGl_FrameBuffer::InitWrapper` reads the viewport, fixed in 7.6.0); OCCT 33644 (https://dev.opencascade.org/doc/mantis-archive/33644/index.html: a 7.8.0 QOpenGLWidget segfault on Linux, fine on Windows).
  - **Two lessons for the tooling:** `.venv\Scripts\python.exe` is a launcher that runs the base interpreter, so DLLs copied beside it are not in the process's DLL search path (the test stayed on the hardware tier); the fault session loaded the three Mesa DLLs by full path from a pytest plugin before Qt asked for opengl32.dll, and the test then ran on the software tier. ProcDump attached as a debugger slows the suite about twenty-fold (runs 268 and 269 reached the 30-minute timeout at about 160 tests), so the capture is Windows Error Reporting's LocalDumps (`c940185`, run 270); it wrote nothing in run 272 because the runner's shell inherits `SEM_NOGPFAULTERRORBOX`, found by run 273 and cleared in the pytest step by session 3c's step 0c (the chunk 5 section, "Fault session hand-off", "Step 0a of session 3c").

## Moved at harness session A's hand-off (2026-10-29): the Next step section

From `STATUS.md`'s "Next step" at `9c33140`, line 174, as session A's step 0 wrote it. Nothing below is edited.

Chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 and wrote `docs/research/test-harness-plan.md`, approved by Dwayne the same day; the planner chat's `docs/research/build-method.md` (`fb9e3c5`) brought decisions 105 to 111 ([phase-2-chunk-6-decisions.md](docs/status/phase-2-chunk-6-decisions.md); the earlier text in [the chunk 6 archive](docs/status/phase-2-chunk-6.md)). **Now:** harness session A (decision 111: B1, B2, B5, B3, B6); then B (B7, B8, T1, T2, B9) and C (T3, T4, T5, B10, B11); then chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run.

## Moved at harness session A's hand-off (2026-10-29): `CLAUDE.md`'s next-step line (as it stood)

From `CLAUDE.md` at `9c33140`, line 7, as session A's step 0 wrote it. Nothing below is edited.

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 (98 onward in `docs/status/phase-2-chunk-6-decisions.md`, explained in `docs/research/build-optimization-review.md`) and wrote the plan `docs/research/test-harness-plan.md` (T1 to T5, B1 to B3), which Dwayne approved the same day; the planner chat's `docs/research/build-method.md` (`fb9e3c5`) brought decisions 105 to 111, recorded by harness session A. Harness session A (B1, B2, B5, B3, B6) is running (decision 111); sessions B (B7, B8, T1, T2, B9) and C (T3, T4, T5, B10, B11) follow, then chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run.

## Moved at harness session B (2026-10-29): the Next step section

From `STATUS.md`'s "Next step" at `3a18e08`, line 185, as session A's hand-off wrote it; rewritten by harness session B's step 0 for decisions 112 to 115. Nothing below is edited.

Chunk 6 is on `phase-2-chunk-6`. Harness session A built B1, B5, B2, B3 and B6 (the hand-off above). **Next:** harness session B (decision 111: B7, B8, T1, T2, B9) from `docs/research/next-session-prompt.md`, checked by `tools/lint_prompt.py` and the planner chat; then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, and the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. The canvas-grab fault and the Redraw fault stay open under their stop rules; every gate run is traced.

## Moved at harness session B (2026-10-29): `CLAUDE.md`'s next-step line (as it stood)

From `CLAUDE.md` at `3a18e08`, line 7, as session A's hand-off wrote it; rewritten by harness session B's step 0. Nothing below is edited.

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 and wrote the plan `docs/research/test-harness-plan.md` (approved); the planner chat's `docs/research/build-method.md` brought decisions 105 to 111. Harness session A built B1, B5, B2, B3 and B6: `tools/gate.py` (quick, full, screen), the desktop and run locks, the push gate, the commit hook and the edit guard (live in `.claude/settings.json`), the CI in two jobs, `tools/verify_report.py` and `tools/lint_prompt.py` (STATUS.md, its hand-off). Next are harness session B (B7, B8, T1, T2, B9) and session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run (`gate.py full`).
