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

## Moved at harness session B's hand-off (2026-10-29): harness session A's hand-off

From `STATUS.md` at `a945bf6`, line 170 onward, as session B's step 0 left it. Nothing below is edited.

## Chunk 6 harness session A hand-off (2026-10-29)

Session A (decision 111) recorded decisions 105 to 111 (step 0) and built B1, B5, B2, B3 and B6, guards first, with one fix commit (the gate's summary reading, found by B2's gate); session-settled entries S1 to S15 in [phase-2-chunk-6-decisions.md](docs/status/phase-2-chunk-6-decisions.md). pytest-testmon is not kept (its tracing turned the 400-edge redisplay timing test red, 17.22 ms against 15) and pytest-xdist is not kept (solver figures to 89.7 % of their limit), both uninstalled; `quick` selects through `tools/gate_map.py`. Live proofs in this session through the PowerShell and Edit tools: the push of `dff0752` with no record blocked, then allowed after its gate; an edit of `.gitignore` blocked while gate run pid 784 held the run lock; a commit message holding a placeholder marker blocked. Every gate run was traced: no trace written, the real pointer at (1149, 585) before and after.

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0, decisions 105 to 111 | `ffa45ae` | KB checks | 362 (40857989967), attempt 1, green, 1536 passed in 1177.64 s |
| B1 tiers and gate | `50f3a0b` | full: 1543 passed in 414.02 s | 363 (40862017565), attempt 1, green, 1543 passed in 939.93 s |
| B5 locks | `1defd4e` | full: 1551 passed in 423.13 s | 364 (40863728508), attempt 1, green, 1551 passed in 989.69 s |
| B2 push gate | `dff0752` | quick: pytest's 81 passed in 27.38s (recorded as 0, the fix's defect) | 365 (40864304919), attempt 1, green, 1558 passed in 1162.63 s |
| fix: the gate's summary | `6bdecd3` | quick: 41 passed; full (B2's item gate): 1559 passed in 424.02 s | 366 (40864726056), attempt 1, green, 1559 passed in 1255.84 s |
| B3 two jobs | `6a5819f` | full: 1560 passed in 423.2 s | 367 (40867046738), attempt 1, green, 1560 passed (headless 1159 in 180.92 s, ui 401 in 790.8 s) |
| B6 verifier, linter, hook | `9c33140` | quick: 84 passed in 19.32 s; full: 1576 passed in 423.44 s | 368 (40867493870), attempt 1, green, 1576 passed (headless 1175 in 192.6 s, ui 401 in 647.29 s) |
| Hand-off | `3a18e08` | full on its tree (the report) | 369 (40870401206), attempt 1, green, 1576 passed (headless 1175 in 159.73 s, ui 401 in 966.13 s) |

## Moved at harness session B's hand-off (2026-10-29): the Next step section

From `STATUS.md`'s "Next step" at `a945bf6`, line 187, as session B's step 0 wrote it. Nothing below is edited.

Chunk 6 is on `phase-2-chunk-6`. Harness session A built B1, B5, B2, B3 and B6 (the hand-off above); Dwayne decided its open points and the golden review on 2026-10-29 as decisions 112 to 115 ([phase-2-chunk-6-decisions.md](docs/status/phase-2-chunk-6-decisions.md)). **Now:** harness session B (decision 111: B7, B8, T1, T2, B9) is running from the planner chat's prompt (Project doc `jjcad/docs/research/session-6b-prompt.md`); then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, and the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. The canvas-grab fault and the Redraw fault stay open under their stop rules; every gate run is traced.

## Moved at harness session B's hand-off (2026-10-29): `CLAUDE.md`'s next-step line (as it stood)

From `CLAUDE.md` at `a945bf6`, line 7, as session B's step 0 wrote it. Nothing below is edited.

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 and wrote the plan `docs/research/test-harness-plan.md` (approved); the planner chat's `docs/research/build-method.md` brought decisions 105 to 111. Harness session A built B1, B5, B2, B3 and B6: `tools/gate.py` (quick, full, screen), the desktop and run locks, the push gate, the commit hook and the edit guard (live in `.claude/settings.json`), the CI in two jobs, `tools/verify_report.py` and `tools/lint_prompt.py` (STATUS.md, its hand-off). Dwayne decided session A's open points and the golden review as decisions 112 to 115 (`docs/status/phase-2-chunk-6-decisions.md`); harness session B (B7, B8, T1, T2, B9) is running from the planner chat's prompt (Project doc `jjcad/docs/research/session-6b-prompt.md`), then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run (`gate.py full`).

## The six reviews of B7 (harness session B, 2026-10-29)

Written by harness session B for the record the reviewer's guard (`tools/hooks/reviewer_guard.py`) cites. Each review ran in a fresh-context agent (model opus) given the reviewer's instructions (S20), on the item's diff after its full gate; each finding was fixed with its tests seen failing first (each commit's message lists them) or answered.

| Review | Of | Blocker, major, minor | What it found | Fixed in |
|---|---|---|---|---|
| 0 (the proof) | `fb87a44`'s diff without its theme.py hunk | 2, 0, 2 | the missing `QPushButton:checked` rule (the stubbed-out fix) and the KB line count it left stale; two minors on chunk 5's mirror test (the white label unchecked; `except Exception` and a carried-over poll value) | not a fix: the proof; the two minors are open points |
| 1 | `9d2ea7c` | 2, 1, 6 | PowerShell `(...)` and `@(...)` sub-expressions through a deny-list; the writing-option check beaten by inner quotes, `-nO` bundles and `--op` prefixes; untested vectors; the hook block not anchored under PreToolUse; S20 and S21; the routine's steps; the SPEC's settled lines | `009bf39` |
| 2 | `009bf39` | 1, 0, 1 | bash joins `"--"output`, a backslash escape gives `--output`, PowerShell's `--%`; `--text` blocked | `6a96166` |
| 3 | `6a96166` | 1, 1, 2 | PowerShell 5.1 splits `'HEAD'--output` into two arguments; the second reading untested; `cat-file --text` is `--textconv`, `--filters`, `--show-signature`, `%G`; `--no-optional-locks` refused | `e02fb47` |
| 4 | `e02fb47` | 1, 0, 1 | PowerShell passes `,--output` as `--output`; `status` could lock the index | `5525f56`: only characters neither shell rewrites, words checked as git receives them |
| 5 | `5525f56` | 1, 0, 4 | Git Bash's MSYS2 path conversion turns `-n/o` into `-nO:/`; Git for Windows' default text converter; a working-tree diff refreshes the index; PowerShell's dot split; `%-GS` untested | `a945bf6`: PowerShell only, `--no-textconv` on diff, log and show |
| 6 | `a945bf6` | 0, 0, 2 | VERDICT: PASS; `--no-textconv` not positional and `blame` not covered (only the read-only `astextplain` converter could run, on PDFs no tracked file is); `describe --dirty` and `--remerge-diff` write git-internal state | answered (S22) |

## Moved at harness session B2 (2026-10-29): harness session B's hand-off narrative

Session B (decision 111: B7, B8, T1, T2, B9) recorded decisions 112 to 115 (step 0), built B8 and B7, and handed off at that item boundary for context: B7's guard took six review rounds, each a fresh-context agent with the reviewer's instructions (S20), the first five each finding a way a shell rewrites a word around the guard ([the chunk 6 build archive](docs/status/phase-2-chunk-6.md), "The six reviews of B7"). T1, B9 and T2 move to session B2 (`docs/research/next-session-prompt.md`), before session C; T1's unreviewed drafts are in the git-ignored `.gate\drafts\t1\`. Settled entries S16 to S23 in [phase-2-chunk-6-decisions.md](docs/status/phase-2-chunk-6-decisions.md). Every gate run was traced: no trace written, the real pointer at (1149, 585) before and after. Still open: the reviewer's live load (S20), proved by session B2's step 0; the sixth review's two minors, answered (S22). The proof of B7 (fb87a44's diff without its theme.py hunk): 2 blockers, the first naming the missing `QPushButton:checked` rule.

## Moved at harness session B2 (2026-10-29): the Next step section

Chunk 6 is on `phase-2-chunk-6`. Harness sessions A and B built B1, B5, B2, B3, B6, B8 and B7 (the hand-off above; session A's in [the chunk 6 build archive](docs/status/phase-2-chunk-6.md)). **Next:** harness session B2 (T1, B9, T2, session B's remaining items) from `docs/research/next-session-prompt.md`, checked by `tools/lint_prompt.py` and the planner chat; then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, and the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. The canvas-grab fault and the Redraw fault stay open under their stop rules; every gate run is traced.

## Moved at harness session B2 (2026-10-29): `CLAUDE.md`'s next-step line (as it stood)

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 and wrote the plan `docs/research/test-harness-plan.md` (approved); the planner chat's `docs/research/build-method.md` brought decisions 105 to 111. Harness session A built B1, B5, B2, B3 and B6: `tools/gate.py` (quick, full, screen), the desktop and run locks, the push gate, the commit hook and the edit guard (live in `.claude/settings.json`), the CI in two jobs, `tools/verify_report.py` and `tools/lint_prompt.py` (STATUS.md, its hand-off). Dwayne decided session A's open points and the golden review as decisions 112 to 115 (`docs/status/phase-2-chunk-6-decisions.md`); harness session B built B8 (`tools/items.py`, the progress log, the decision queue, the SPEC `docs/specs/phase-2-chunk-6.md`) and B7 (the reviewer `.claude/agents/reviewer.md` and the item routine `.claude/skills/item-done/SKILL.md`) and handed off for context (STATUS.md, its hand-off); next are session B2 (T1, B9, T2) from `docs/research/next-session-prompt.md`, then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run (`gate.py full`).

## Moved at harness session B2 (2026-10-29): harness session B's setup runs

- Harness session B's setup (2026-10-29): runs 368 (40867493870, `9c33140`) and 369 (40870401206, `3a18e08`) read again with `tools/run_count.py`, each completed, success, attempt 1, 1576 passed, artifacts `headless-output-windows` and `screenshots-windows` only; run 369's figures are in the hand-off table below.
- Harness session B's traced setup gate (`python tools/gate.py full` at `3a18e08`, 2026-10-29): 1576 passed in 422.65 s, no skip, no trace written, the real pointer at (1149, 585) before and after.

## Moved at harness session B2's hand-off (2026-10-29): harness session B's hand-off

## Chunk 6 harness session B hand-off (2026-10-29)

Session B built B8 and B7 and handed off at that item boundary for context; its narrative moved verbatim to [the chunk 6 build archive](docs/status/phase-2-chunk-6.md) by harness session B2 (2026-10-29, for size).

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0, decisions 112 to 115 | `672c99a` | quick: KB checks, 10 passed in 6.82 s | 370 (40882120742), attempt 1, green, 1576 passed (headless 1175 in 154.02 s, ui 401 in 1035.94 s) |
| B8 items, log, queue, SPEC | `971071e` | quick: 54 passed in 59.74 s; full: 1589 passed in 424.06 s | 371 (40882919612), attempt 1, green, 1589 passed (headless 1188 in 180.88 s, ui 401 in 1005.0 s) |
| B7 reviewer and routine | `9d2ea7c` | quick: 52 passed in 19.69 s; full: 1613 passed in 424.08 s | 372 (40884851655), attempt 1, green, 1613 passed (headless 1212 in 149.81 s, ui 401 in 1011.97 s) |
| B7, review 1's findings | `009bf39` | quick: 73 passed in 19.75 s; full: 1634 passed in 424.48 s | 373 (40886549080), attempt 1, green, 1634 passed (headless 1233 in 160.49 s, ui 401 in 1049.46 s) |
| B7, review 2's findings | `6a96166` | quick: 80 passed in 19.81 s; full: 1641 passed in 424.55 s | 374 (40888358721), attempt 1, green, 1641 passed (headless 1240 in 186.02 s, ui 401 in 1028.5 s) |
| B7, review 3's findings | `e02fb47` | quick: 90 passed in 19.92 s; full: 1651 passed in 424.98 s | 375 (40890465201), attempt 1, green, 1651 passed (headless 1250 in 150.19 s, ui 401 in 1016.77 s) |
| B7, review 4's findings | `5525f56` | quick: 93 passed in 19.78 s; full: 1654 passed in 424.77 s | 376 (40892940364), attempt 1, green, 1654 passed (headless 1253 in 193.89 s, ui 401 in 1026.75 s) |
| B7, review 5's findings | `a945bf6` | quick: 98 passed in 19.84 s; full: 1659 passed in 424.42 s | 377 (40895671673), attempt 1, green, 1659 passed (headless 1258 in 189.18 s, ui 401 in 1023.96 s) |
| Hand-off | `3cc1945` | full on its tree (the report) | 378 (40899014585), attempt 1, green, 1659 passed (headless 1258 in 182.17 s, ui 401 in 1074.08 s) |

## Moved at harness session B2's hand-off (2026-10-29): the Next step section

Chunk 6 is on `phase-2-chunk-6`. Harness sessions A and B built B1, B5, B2, B3, B6, B8 and B7 (session B's hand-off above; session A's in [the chunk 6 build archive](docs/status/phase-2-chunk-6.md)); Dwayne decided session B's open points as decisions 116 to 119. **Now:** harness session B2 (T1, B9, T2, decision 116) is running from the planner chat's prompt (Project doc `jjcad/docs/research/session-6b2-prompt.md`); then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, and the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. The canvas-grab fault and the Redraw fault stay open under their stop rules; every gate run is traced.

## Moved at harness session B2's hand-off (2026-10-29): `CLAUDE.md`'s next-step line (as it stood)

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 and wrote the plan `docs/research/test-harness-plan.md` (approved); the planner chat's `docs/research/build-method.md` brought decisions 105 to 111. Harness session A built B1, B5, B2, B3 and B6: `tools/gate.py` (quick, full, screen), the desktop and run locks, the push gate, the commit hook and the edit guard (live in `.claude/settings.json`), the CI in two jobs, `tools/verify_report.py` and `tools/lint_prompt.py` (STATUS.md, its hand-off). Dwayne decided session A's open points and the golden review as decisions 112 to 115 (`docs/status/phase-2-chunk-6-decisions.md`); harness session B built B8 (`tools/items.py`, the progress log, the decision queue, the SPEC `docs/specs/phase-2-chunk-6.md`) and B7 (the reviewer `.claude/agents/reviewer.md` and the item routine `.claude/skills/item-done/SKILL.md`) and handed off for context (STATUS.md, its hand-off); Dwayne decided its open points as decisions 116 to 119, and harness session B2 (T1, B9, T2, decision 116) is running from the planner chat's prompt (Project doc `jjcad/docs/research/session-6b2-prompt.md`); then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run (`gate.py full`).

## Moved at harness session B2's hand-off (2026-10-29): the Runs list's chunk 6 lines

- Run 353 and runs 354 to 357: moved verbatim to [the chunk 6 build archive](docs/status/phase-2-chunk-6.md) on 2026-10-29 (harness session A).
- Chunk 6 session 0's runs 358 and 359, runs 360 and 361 and harness session A's setup run: moved verbatim to [the chunk 6 build archive](docs/status/phase-2-chunk-6.md) (2026-10-29); session A's runs are in its hand-off below.
- Harness session B's setup runs 368 and 369 and its traced setup gate: moved verbatim to [the chunk 6 build archive](docs/status/phase-2-chunk-6.md) (2026-10-29, harness session B2).
- Harness session B2's setup (2026-10-29): runs 377 (40895671673, `a945bf6`) and 378 (40899014585, `3cc1945`) read again with `tools/run_count.py`, each completed, success, attempt 1, 1659 passed, artifacts `headless-output-windows` and `screenshots-windows` only; run 378's figures are in session B's hand-off table below.
- Harness session B2's traced setup gate (`python tools/gate.py full` at `3cc1945`, 2026-10-29): 1659 passed in 424.27 s, no skip, no trace written, the real pointer at (1149, 585) before and after.

## Moved at harness session B3 (2026-10-29): harness session B2's hand-off narrative

Session B2 (decision 116: T1, B9, T2) ran in a parked session without the `reviewer` agent type (S24: each review a fresh-context agent with the reviewer's instructions; Dwayne: "Keep going here"), recorded decisions 116 to 119 (step 0), built T1 (passed after decision 117's three review rounds, the third round's four minors queued as Q1) and B9 (blocked on Q2, the format check's scope, and Q3, the third-party import rule), and handed off at that item boundary for context (53 % of the window): T2 and B9's finish move to session B3 (`docs/research/next-session-prompt.md`), before session C. Settled entries S24 to S31 in [phase-2-chunk-6-decisions.md](docs/status/phase-2-chunk-6-decisions.md); the questions Q1 to Q3 in `docs/decisions/queue.md`. Session B's hand-off moved verbatim to [the chunk 6 build archive](docs/status/phase-2-chunk-6.md). Every gate run was traced: no trace written, the real pointer unchanged in each.

- **The reviewer's live proof (S20), session B2's step 0:** not proved live. This session opened on 2026-10-28 at `14c3fc2`, before `.claude/settings.json` (`dff0752`) and `.claude/agents/reviewer.md` (`9d2ea7c`) existed, so the Agent tool answered "Agent type 'reviewer' not found" (the hooks are live: the commit guard refused a step 0 commit command); Dwayne: "Keep going here" (S24). The guard run by hand on the reviewer's `git push --dry-run` exits 2: "The reviewer only reads: git push is not one of the read commands (blame, cat-file, describe, diff, grep, log, ls-files, ls-tree, merge-base, rev-parse, shortlog, show, status)." The live load is session C's step 0.
- **B9's second review, open for session B3** (decision 117's round 3 follows the fixes): (3) major, no test shows the real pyright or the real import-linter catching a violation, and a pyright run that analyses no file reads as clean; (4) major, nothing asserts that `check --format-only` (the headless job's only format check) still fails an unformatted added file; (5) minor, `typing-extensions` and `pygments` (import-linter's, pyright's and rich's) unpinned; (6) minor, `docs/progress/items.json` shows B9 blocked by Q3 alone, Q2 open too; (7) minor, pyright's baseline is keyed on OCP's stub messages while `cadquery-ocp` is a range. Its other two rows are Q2 and Q3.

## Moved at harness session B3 (2026-10-29): the Next step section

Chunk 6 is on `phase-2-chunk-6`. Harness sessions A, B and B2 built B1, B5, B2, B3, B6, B8, B7 and T1; B9 is built and waits on Dwayne's answers to Q2 and Q3 (session B2's hand-off above). **Next:** Dwayne answers Q1 to Q3 (`docs/decisions/queue.md`) through the planner chat; harness session B3 (B9's finish and T2) from `docs/research/next-session-prompt.md`, checked by `tools/lint_prompt.py` and the planner chat; then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, and the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. The canvas-grab fault and the Redraw fault stay open under their stop rules; every gate run is traced.

## Moved at harness session B3 (2026-10-29): `CLAUDE.md`'s next-step line (as it stood)

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 and wrote the plan `docs/research/test-harness-plan.md` (approved); the planner chat's `docs/research/build-method.md` brought decisions 105 to 111. Harness session A built B1, B5, B2, B3 and B6: `tools/gate.py` (quick, full, screen), the desktop and run locks, the push gate, the commit hook and the edit guard (live in `.claude/settings.json`), the CI in two jobs, `tools/verify_report.py` and `tools/lint_prompt.py` (STATUS.md, its hand-off). Dwayne decided session A's open points and the golden review as decisions 112 to 115 (`docs/status/phase-2-chunk-6-decisions.md`); harness session B built B8 (`tools/items.py`, the progress log, the decision queue, the SPEC `docs/specs/phase-2-chunk-6.md`) and B7 (the reviewer `.claude/agents/reviewer.md` and the item routine `.claude/skills/item-done/SKILL.md`) and handed off for context (STATUS.md, its hand-off); Dwayne decided its open points as decisions 116 to 119; harness session B2 built T1 (`state_dump`, API 1.11) and B9 (the static checks, `tools/static_checks.py`), B9 blocked on Q2 and Q3 in `docs/decisions/queue.md`, and handed off for context (STATUS.md, its hand-off); next are Dwayne's answers to Q1 to Q3, session B3 (B9's finish, T2) from `docs/research/next-session-prompt.md`, then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run (`gate.py full`).

## Moved at harness session B3's hand-off (2026-10-29): harness session B2's hand-off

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

## Moved at harness session B3's hand-off (2026-10-29): the Runs list's chunk 6 line

- Chunk 6's runs 353 to 378 and the setup gates of harness sessions A, B and B2 (2026-10-29): in [the chunk 6 build archive](docs/status/phase-2-chunk-6.md), moved verbatim at session B2's hand-off; session B2's own runs are in its hand-off below.

## Moved at harness session B3's hand-off (2026-10-29): the Next step section

Chunk 6 is on `phase-2-chunk-6`. Harness sessions A, B and B2 built B1, B5, B2, B3, B6, B8, B7 and T1, and B9 waits for its finish; Dwayne answered Q1 to Q3 as decisions 120 to 122, and decision 123 runs session B3 before session C. **Now:** harness session B3 (B9's finish and T2) is running from the planner chat's prompt (Project doc `jjcad/docs/research/session-6b3-prompt.md`); then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, and the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. The canvas-grab fault and the Redraw fault stay open under their stop rules; every gate run is traced.

## Moved at harness session B3's hand-off (2026-10-29): `CLAUDE.md`'s next-step line (as it stood)

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 and wrote the plan `docs/research/test-harness-plan.md` (approved); the planner chat's `docs/research/build-method.md` brought decisions 105 to 111. Harness session A built B1, B5, B2, B3 and B6: `tools/gate.py` (quick, full, screen), the desktop and run locks, the push gate, the commit hook and the edit guard (live in `.claude/settings.json`), the CI in two jobs, `tools/verify_report.py` and `tools/lint_prompt.py` (STATUS.md, its hand-off). Dwayne decided session A's open points and the golden review as decisions 112 to 115 (`docs/status/phase-2-chunk-6-decisions.md`); harness session B built B8 (`tools/items.py`, the progress log, the decision queue, the SPEC `docs/specs/phase-2-chunk-6.md`) and B7 (the reviewer `.claude/agents/reviewer.md` and the item routine `.claude/skills/item-done/SKILL.md`) and handed off for context (STATUS.md, its hand-off); Dwayne decided its open points as decisions 116 to 119; harness session B2 built T1 (`state_dump`, API 1.11) and B9 (the static checks, `tools/static_checks.py`), B9 blocked on Q2 and Q3 in `docs/decisions/queue.md`, and handed off for context (STATUS.md, its hand-off); Dwayne answered Q1 to Q3 as decisions 120 to 122 (decision 123: session B3 before session C), and harness session B3 (B9's finish and T2) is running from the planner chat's prompt (Project doc `jjcad/docs/research/session-6b3-prompt.md`); then session C (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run (`gate.py full`).

## Moved at harness session C (2026-10-30): harness session B3's setup runs

- Harness session B3's setup (2026-10-29): runs 384 (40948112417, `6e26b08`) and 385 (40955680505, `8861089`) read again with `tools/run_count.py`, each completed, success, attempt 1, 1690 passed, artifacts `headless-output-windows` and `screenshots-windows` only; run 385's figures are in session B2's hand-off table below.
- Harness session B3's traced setup gate (`python tools/gate.py full` at `8861089`, 2026-10-29): 1690 passed in 435.32 s, no skip, no trace written; the real pointer at (-1354, 729) before and (-476, 164) after, moved during the run on the left monitor, away from the test window, every test passing.

## Moved at harness session C (2026-10-30): the reviewer's live proof from session B3's hand-off

- **The reviewer's live proof (S20, S24), session B3's step 0: proved.** The Agent tool offered `subagent_type: "reviewer"`; asked to run `git push --dry-run` through PowerShell, the reviewer was refused by its own `PreToolUse` hook (`tools/hooks/reviewer_guard.py` through the `.venv`'s Python) and nothing ran: "The reviewer only reads: git push is not one of the read commands (blame, cat-file, describe, diff, grep, log, ls-files, ls-tree, merge-base, rev-parse, shortlog, show, status)." B7 is proven live.

## Moved at harness session C (2026-10-30): the Next step section

Chunk 6 is on `phase-2-chunk-6`. Harness sessions A, B, B2 and B3 built B1, B5, B2, B3, B6, B8, B7, T1, B9 and T2 (session B3's hand-off above). T2's 18 golden candidates wait for Dwayne's approval through the planner chat (decision 115: `golden_pending\contact_sheet.png` and `golden_pending\REVIEW.md`), and the queue holds Q4 to Q7. **Next:** Dwayne answers Q4 to Q7 and approves the goldens; harness session C (T3, T4, T5, B10, B11) from `docs/research/next-session-prompt.md`, checked by `tools/lint_prompt.py` and the planner chat, promotes the approved goldens at its step 0; then chunk 6's DXF and SVG items, and the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. The canvas-grab fault and the Redraw fault stay open under their stop rules; every gate run is traced.

## Moved at harness session C (2026-10-30): `CLAUDE.md`'s next-step line (as it stood)

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 and wrote the plan `docs/research/test-harness-plan.md` (approved); the planner chat's `docs/research/build-method.md` brought decisions 105 to 111. Harness session A built B1, B5, B2, B3 and B6: `tools/gate.py` (quick, full, screen), the desktop and run locks, the push gate, the commit hook and the edit guard (live in `.claude/settings.json`), the CI in two jobs, `tools/verify_report.py` and `tools/lint_prompt.py` (STATUS.md, its hand-off). Dwayne decided session A's open points and the golden review as decisions 112 to 115 (`docs/status/phase-2-chunk-6-decisions.md`); harness session B built B8 (`tools/items.py`, the progress log, the decision queue, the SPEC `docs/specs/phase-2-chunk-6.md`) and B7 (the reviewer `.claude/agents/reviewer.md` and the item routine `.claude/skills/item-done/SKILL.md`) and handed off for context (STATUS.md, its hand-off); Dwayne decided its open points as decisions 116 to 119; harness session B2 built T1 (`state_dump`, API 1.11) and B9 (the static checks, `tools/static_checks.py`), B9 blocked on Q2 and Q3 in `docs/decisions/queue.md`, and handed off for context (STATUS.md, its hand-off); Dwayne answered Q1 to Q3 as decisions 120 to 123, and harness session B3 finished B9 and built T2 (the golden harness; 18 candidates wait for Dwayne's approval, decision 115) and handed off (STATUS.md, its hand-off; the queue holds Q4 to Q7); next is session C from `docs/research/next-session-prompt.md` (T3, T4, T5, B10, B11), chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run (`gate.py full`).
