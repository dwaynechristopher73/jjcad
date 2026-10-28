# JJ CAD (working name)

A Windows desktop CAD/CAM application in the class of Fusion 360 and SolidWorks, built for one user (Dwayne, Jack James LLC). It covers metal parts, leather goods patterns, and 3D-printable designs. Personal use only, not for sale.

Read `ROADMAP.md` and `STATUS.md` before starting any work. `ROADMAP.md` defines the phases, their tests, and the pass criteria; `STATUS.md` holds the detailed state, decisions, known issues, standing test rules and the next step. Work on one phase at a time, one chunk at a time. Completed phases and chunks are archived verbatim under `docs/status/`, linked from `STATUS.md`; read an archive only when the task touches that phase or chunk.

Next step: Phase 2 chunks 1 to 4 are complete and merged to `main` (chunk 4 on 2026-10-23 at `55ad577`), and the knowledge base (`docs/kb`, built on the branch `kb-build`) is merged (2026-10-24 at `68d0eba`). `STATUS.md` was archived on 2026-10-24: the finished phases and chunks moved verbatim to `docs/status/`, and `STATUS.md` keeps the live state (the rules in force, the open known issues, the records and the runs). Chunk 5 (modify tools) was approved on 2026-10-24 and is being built on `phase-2-chunk-5`; session 1 finished items 0 and 1 and stopped at spike J's stop rule (`docs/status/phase-2-chunk-5.md`, "Session 1 hand-off"); Dwayne decided its five questions on 2026-10-24 and session 1b built item 2 (`docs/status/phase-2-chunk-5.md`, "Session 1b hand-off"); Dwayne decided its open points (a) to (d) on 2026-10-24 as decisions 6 to 9 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 6 to 9"), and session 2 recorded them, built them into the model and built item 3, then handed off early for context (`docs/status/phase-2-chunk-5.md`, "Session 2 hand-off"); Dwayne decided its open points (e) to (g) on 2026-10-24 as decisions 10 to 12 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 10 to 12"), and session 2b recorded them, built decisions 10 and 11 and item 4 (Fillet), then handed off early for context (`docs/status/phase-2-chunk-5.md`, "Session 2b hand-off"); Dwayne decided its open points (m) to (p) and the size of item 5 on 2026-10-24 as decisions 13 to 15 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 13 to 15"), and session 2c recorded them, built decision 14 (the Fillet fix) and item 5 (Offset, 5a the model and 5b the dialog and the tool; `docs/status/phase-2-chunk-5.md`, "Session 2c hand-off"); Dwayne decided its design points (t) to (z) on 2026-10-25 as decisions 16 and 17 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 16 and 17": no code change, Confirm rows U52 to U54), and session 3 recorded them and built item 6 (Mirror), then handed off early for context with item 7's open questions (gg) to (kk) (`docs/status/phase-2-chunk-5.md`, "Session 3 hand-off"); Dwayne decided its open questions (gg) to (kk) and design points (aa) to (ff) on 2026-10-25 as decisions 18 to 22 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 18 to 22"), and session 3b recorded them and built P20 (item 7's first commit, `ccacfc6`); its run 265 went red with an access violation in OCCT's `V3d_View::Redraw` on the runner's Mesa llvmpipe, cause not found, not rerun (`docs/status/phase-2-chunk-5.md`, "Session 3b hand-off", and "Open known issues"); Dwayne decided on 2026-10-25 (decisions 23 to 25) that the next session is a dedicated fault session, root cause first, before any pattern work; the fault session ran on 2026-10-25 (`docs/status/phase-2-chunk-5.md`, "Fault session hand-off": runs 265 to 267 read from run 267's dump, the fault inside Mesa's `libgallium_wgl` during OCCT's Redraw, the navigation test that P20 broke on the runner's canvas fixed in `2c113f1`, a crash capture in the Actions run, the Redraw fault left open under a stop rule with open points (uu) to (ww)); Dwayne decided the open points (oo) to (ww) on 2026-10-25 as decisions 26 to 34 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 26 to 34"), and session 3c ran the Windows Error Reporting diagnostic (run 273: the runner's shell inherits `SEM_NOGPFAULTERRORBOX`, so no dump was written in run 272; with it cleared a dump appears on the real pytest path; the fix goes into the workflow's pytest step in its own commit, step 0c), recorded the decisions and corrected the fault session's run numbers (`docs/status/phase-2-chunk-5.md`, "Step 0a of session 3c"), built item 7's patterns (schema 8, the model and the `pattern` constraint, the two dialogs: `docs/status/phase-2-chunk-5.md`, "Session 3c hand-off"), hid the step worker's deliberate test crash from the capture, and handed off at the item boundary after item 7 with item 8's draft in its scratchpad; Dwayne decided its open points (ww), (yy), (zz) and (aaa) on 2026-10-25 as decisions 35 to 38 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 35 to 38": `1952dca` stays, decision 34's adoption accepted, the two deliberate-crash dump artifacts of runs 275 and 276 deleted, the large-pattern cost to Phase 2.5), and session 4 recorded them, deleted the artifacts, built item 8 (Scale: `bdec707`, run 283 green) and handed off at the item boundary for context with design points (bbb) to (hhh) and open points (iii) and (jjj) (`docs/status/phase-2-chunk-5.md`, "Session 4 hand-off"); Dwayne decided its open point (iii) on 2026-10-25 as decision 39 (`docs/status/phase-2-chunk-5-decisions.md`, "Decision 39": a Fix among a scaled or moved selection goes with it, as built; Confirm row U64; no code change), and session 5 recorded it and built item 9 (Move/Copy: `5c8c957` the model, `c863863` the dialog, the tool and the manipulator, runs 286 and 287 green), then handed off at the item boundary for context with design points (kkk) to (ttt) and open points (uuu) to (www) (`docs/status/phase-2-chunk-5.md`, "Session 5 hand-off"); Dwayne decided its open points (uuu) to (www) on 2026-10-25 as decisions 40 to 42 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 40 to 42": a Free Move with a turn drops the blockers as Rotate does, its code change in session 6's step 0b; Point to Point and Point to Position as built; Confirm rows U65 to U70), and session 6 recorded them, built decision 40, item 10 (API 1.10) and item 11 (the `p2c5` hands-on run three times, the KB close-out), then stopped with the chunk's checklist (`docs/status/phase-2-chunk-5.md`, "Session 6 hand-off": the Rectangular Pattern dialog's height is the one real `p2c5` FAIL, open point (xxxx)); Dwayne checked the chunk by hand on 2026-10-26 at `8fbee08`, found a crash and a keyboard fault (findings F1 to F5), and decided session 6's open points and the testing method as decisions 43 to 49 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 43 to 49"); session 7 recorded them, wrote item B's random-order test (decision 48), fixed the first two faults it found (`85489a6` a half-typed expression in the Offset and Scale fields, `556f700` a pattern's nested settings shared with the committed sketch) and stopped at item B's stop rule with open points (aaaaa) to (ddddd) (`docs/status/phase-2-chunk-5.md`, "Session 7 hand-off": faults 3 and 4 open, the test parked as `tools/spikes/sketch_random_order.py`, items A, C, D and E not started); Dwayne decided them on 2026-10-26 as decisions 50 to 55 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 50 to 55": faults 3 and 4 fixed before the merge, root cause first; a commit safety net; the keyboard goes back to where the command started, Confirm row U72; five build items or fewer per session; a capped computer-use explore pass before the merge); session 7b recorded them, reproduced F1 to F5 by real input, fixed F1 (`b9303aa`, the modify dialogs follow undo, redo and Delete) and F2 (`65a1349`, decision 53), found F3 and F4 not defects and F5 reproduced in part, and stopped at Dwayne's word for the context before F5's fix (`docs/status/phase-2-chunk-5.md`, "Session 7b hand-off": open points (iiiii) and (jjjjj)); Dwayne decided them on 2026-10-26 as decisions 56 and 57 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 56 and 57": item E moves to session 8, done first there; a sketch status message stays until the next message replaces it or the next command starts, no timer); session 7c recorded them and built F5's fix (`10ff4e5`, decision 57), the commit safety net (`6393cd4`, decision 52), faults 3 (`f0e9af4`, crossings on a circle that land on one node are one) and 4 (`423c60d`, a pair mirrored onto itself solves at the line; U58 widened) and the random-order test's move into the suite (`2c6b524`, the census of seeds 1 to 60 all passing), and handed off with open points (kkkkk) to (nnnnn) (`docs/status/phase-2-chunk-5.md`, "Session 7c hand-off"); Dwayne decided them on 2026-10-27 as decisions 58 to 61 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 58 to 61": Symmetric on a V joined at its apex fixed in chunk 6b, backlog P27, Confirm row U73; the end-to-end test puts the real pointer back, built in session 8; decision 57's rule reaches the value box's and Change Parameters' messages in chunk 6b; the safety net's read-back stays quick); session 8 recorded them, built item E (`848b7f6`, decision 43; with the command line strip shown the Rectangular Pattern still shows 8 of 10 rows, open point (sssss)), decision 59 (`8789f1c`) and `p2c5` rebuilt (`d49517c`, decision 47), whose first run sent input into Windows Settings (nothing changed; an input guard, `2d16b55`, now stops a run before any input leaves the app), and stopped for the context with the second run's 256 screenshots unread and the archive not started (`docs/status/phase-2-chunk-5.md`, "Session 8 hand-off": open points (sssss) to (wwwww)); Dwayne decided its open points (sssss) to (vvvvv) on 2026-10-27 as decisions 62 to 65, and decision 66 splits the rest of session 8's work (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 62 to 66": the Command panel's header folds into the dock's title bar while a dialog is open, then a 24 px pitch only if needed; the modify dialogs' message line sits with OK and Cancel; Ctrl+Z and Ctrl+Y in an empty strip undo and redo the sketch, Confirm row U74; Offset explains a half-typed value at once); session 8b recorded them (`b6cfedc`), found step 19's escaped click (a new document keeps the camera of the one before it, so the script's fixed zoom notches put the click off the screen; the script now zooms to step 0's scale, `a8e083e`) and built decisions 62 (`850ad78`), 63 (`645065d`), 64 (`f154fcc`) and 65 (`c733d75`), then handed off with open points (ffffff) to (iiiiii) (`docs/status/phase-2-chunk-5.md`, "Session 8b hand-off"); Dwayne decided its open points (ffffff) to (hhhhhh) on 2026-10-27 as decisions 67 to 69 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 67 to 69": the older tests' real-pointer moves switch to `move_mouse`, built in session 8c; a new document's camera to backlog P28 in chunk 6b; `p2c4`'s reading of a dialog's name fixed in chunk 6's first session); session 8c recorded them (`4466c60`), built decision 67 (`5a4ccc4`: no test but the end-to-end test moves the real pointer), ran `p2c5` in full and read every screenshot (11 PASS, 9 FAIL: four new defects, Offset's grip taking a click meant for another curve, no pressed look on the dialogs' selectors, the pattern check boxes hiding small previews and no reason given for a pattern copy's driven dimension, and the script's out-of-date expectations) and archived `STATUS.md` (`a72d716`: chunk 5's detail moved verbatim to `docs/status/phase-2-chunk-5.md` and `docs/status/phase-2-chunk-5-decisions.md`), then handed off with open points (jjjjjj) to (oooooo) (`STATUS.md`, the chunk 5 summary, "Session 8c hand-off"); decision 55's explore pass ran read-only at `f15dffd` on 2026-10-27 (0 crash, 2 wrong result, 2 UI text, 4 questions; `STATUS.md`, the chunk 5 summary, "Decision 55's explore pass"); Dwayne decided session 8c's open points and the pass's findings on 2026-10-27 as decisions 70 to 81 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 70 to 81": two fix sessions before the merge, 8d building decisions 71 (a press on Offset's, Fillet's and Scale's grip let go without a drag picks), 72 (the active selector drawn with the accent, Confirm row U75), 73 (see-through copy check boxes; backlog P29), 77(a) (Fillet keeps a pending pair whose radius is refused) and 77(c) (a message stays when Enter ends a tool), 8e building 77(b), 77(d), 77(e), 78 (Confirm row U76), 79 (Confirm row U77) and 75 (the `p2c5` script's checks); backlog P30; this file trimmed under 40 KB at the merge); session 8d recorded them, fixed run 329 (`c1f88f9`: pytest 9.2.0, published between runs 328 and 329, refuses `pytest.approx` over nested data), built its five items (`433269d` decision 71 for Offset and Scale, `fb87a44` decision 72, `e4b82fc` decision 73, `72cb3e3` decision 77(a), `f1c3e3a` decision 77(c) with API 1.10's `within_command`) and handed off with open points (pppppp) to (uuuuuu) (`STATUS.md`, the chunk 5 summary, "Session 8d hand-off"); Dwayne decided them on 2026-10-28 as decisions 82 to 87 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 82 to 87": Fillet's radius grip as built; a grip's drag starts only past the click slop, every grip, built in session 8e, which makes three fix sessions; Scale's grip click at factor 1 as built; Esc and the marking menu's OK and Cancel keep the message, session 8f; pytest and pytest-qt pinned to exact versions, session 8e's step 0b; the KB catches up in session 8f); session 8e recorded them (`f3db507`), pinned the test tools (`7d38d6b`), built decisions 77(b) (`5888c48`, each sketch shape meshed at its own size, so small circles draw round), 77(d) with 77(e) (`e69931b`), 78 (`612e033`, Confirm row U76), 79 (`97b980b`, Confirm row U77) and 83 (`81e65d0`) and handed off with open points (vvvvvv) and (wwwwww) (`STATUS.md`, the chunk 5 summary, "Session 8e hand-off"); Dwayne decided them on 2026-10-28 as decisions 88 and 89, with decision 90 (`docs/status/phase-2-chunk-5-decisions.md`, "Decisions 88 to 90": Fillet also removes a point Symmetric on a single corner end, Confirm row U76 widened; Move/Copy refuses a lone pattern copy for every Move Type, Create Copy going ahead, Confirm row U77 widened; the `p2c5` re-run runs all 20 steps); session 8f (its prompt from the Project review chat) is recording them and building decisions 85, 88, 89, 75 with the full `p2c5` run, and 87; then the merge (decision 49) with decision 76's trim, from the Project review chat's prompt. Departures 1 to 38 are reviewed (24 withdrawn, 36 changed, 37 dropped, 38 accepted). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run. Phases 0 and 1 and Phase 2 chunks 1 to 4 are complete and merged to `main`.

Development is local: Claude Code runs on Dwayne's Windows PC in this repository, so it runs the tests and launches the app itself. `docs/HANDOFF.md` records the move from the cloud sessions on 2026-10-11.

## Stack (decided, do not substitute without asking)

| Layer | Choice |
|---|---|
| Language | Python 3.12 |
| Geometry kernel | Open CASCADE (OCCT) through the `cadquery-ocp` (OCP) bindings |
| UI | PySide6 (Qt 6 Widgets), dark theme styled after Fusion 360 |
| 3D viewport | OCCT AIS/V3d OpenGL viewer embedded in the Qt window |
| Sketch constraint solver | PlaneGCS first choice; SolveSpace `libslvs` as fallback and for assembly joints |
| 2D offsets and booleans | Clipper2 |
| Nesting | Own no-fit-polygon + genetic algorithm nester (SVGnest method, MIT code only) |
| CAM | Clipper2 for 2D, OpenCAMLib for 3D, Python post-processors |
| Mesh and 3D print | Manifold, lib3mf, PrusaSlicer/OrcaSlicer command line |
| Stress analysis | Gmsh + CalculiX |
| Project file | `.jjcad` = ZIP containing `manifest.json` (with `schema_version`), `history.json`, per-body BREP cache, thumbnail |
| Tests | pytest, pytest-qt |
| Installer and updates | Velopack (confirm at Phase 14) |

Target platform is Windows 10/11 only. Do not spend effort on macOS or Linux support.

## Architecture rules

1. **Three layers, strict direction.** `core` (document model, kernel wrappers, solver, file format) never imports from `ui`. `ui` calls `core`. Modules call both through the public API.
2. **Everything is a plugin.** Every built-in command is registered through the same public plugin API a third party would use; built-in plugins may import core and ui directly, third-party plugins use the API only. If a built-in tool needs something the API lacks, extend the API. (The refactor is revisited in Phase 2.5.)
3. **The model is a replayable history.** A document is an ordered list of features with parameters. Regeneration replays the list. Each feature implements `execute(ctx)`, plus serialize and deserialize.
4. **Stable element names from day one.** Faces, edges, and vertices get persistent IDs derived from OCCT history maps (`BRepTools_History`, generated/modified lists). Downstream features reference those IDs, never raw indices. This cannot be retrofitted, so it lands in Phase 0 and is tested in every later phase.
5. **Validate every feature result.** Run `BRepCheck_Analyzer` after each feature. On failure, retry with adjusted tolerance, then report a clear error to the user. Never commit invalid geometry to the document.
6. **Versioned file format.** Any schema change bumps `schema_version` and adds a `migrate_vN_to_vN+1` function with a test that opens an older sample file.
7. **Versioned plugin and post-processor APIs.** Semantic versioning. Deprecate for one major version before removing.
8. **All commands are undoable** through the command pattern.
9. **Units.** Store lengths internally in millimetres. Display in inches or millimetres per document setting.
10. **Untrusted imports** (STEP, mesh files from outside) are validated and healed in a subprocess, because the OCCT checker can crash on malformed shapes.

## Repository layout

```
jjcad/
  core/        document model, features, naming, units, file format, undo
  kernel/      thin wrappers over OCP (no UI imports)
  solver/      sketch and assembly constraint solving
  ui/          main window, viewer, browser, timeline, toolbar, dialogs
  api/         public plugin API (the only thing plugins import)
  plugins/     built-in modules, one folder each (sketch, leather, solid, ...)
  companions/  launchers and file handoff for PrusaSlicer, Blender, KiCad, CalculiX
tests/
  unit/        headless kernel and model tests
  golden/      approved reference outputs (JSON, DXF, G-code)
  regen/       upstream-edit tests for stable naming
  ui/          pytest-qt smoke tests and screenshot comparisons
  data/        benchmark parts and sample files
docs/
```

## Commands

Run everything from the repo root inside the project virtual environment (`.venv`). Activate it in a new PowerShell terminal with `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` then `.venv\Scripts\Activate.ps1`.

| Task | Command |
|---|---|
| Install | `pip install -e ".[dev]"` |
| Run all tests | `pytest` |
| Fast headless tests only | `pytest tests/unit tests/golden tests/regen` |
| Run the app | `python -m jjcad` |
| Run with the sample part | `python -m jjcad --sample` |
| Open a file at launch | `python -m jjcad <file.jjcad or .step>` |
| One-million-triangle benchmark | `python -m jjcad --benchmark` |

`pytest` writes its temporary files to `.pytest_tmp/` in the repo (wiped on every run) and screenshots to `test-output/`; both are ignored by git.

## Working rules for Claude Code

- Always work inside `.venv`, for every command.
- Before writing code for a chunk or phase, state the plan and wait for approval.
- Work on a branch per chunk (`phase-1-chunk-5`, and so on). Merge to `main` when the chunk passes Dwayne's hands-on check.
- Before the first commit of a session, print `git branch --show-current` and confirm it is the chunk's branch; push after every commit and check the branch is not ahead of origin before reporting it pushed.
- Push after every commit and wait for that commit's Actions run to finish green before pushing the next one.
- A fix for a red run is its own commit, and its message names the run. It is never folded into a feature commit.
- `STATUS.md` records every red or cancelled run with its cause, checked against `gh run view <id> --log-failed` (or the full log for a cancelled run).
- Run the tests on this machine first. Keep the Windows GitHub Actions run green as a second check on a clean machine.
- A branch is merged only after the Actions run on its final commit is green; a run that needs a rerun to pass is a failing test to fix, not evidence. Timing limits take the benchmark's two tiers (a loose limit on a software renderer, the tight one on a GPU) or are measured against a baseline taken in the same run, with the figure printed every run.
- When the Actions run on a branch goes red, the next commit fixes it; feature work does not continue on a red branch.
- A chunk or phase is finished only when every test listed for it in `ROADMAP.md` passes and the output of `pytest` is shown as evidence. Report failures plainly; never mark work done with failing or skipped tests.
- When a chunk is finished, give Dwayne a short numbered hands-on checklist with expected results, then stop. Do not start the next chunk until he confirms.
- Start a new Claude Code session for each chunk. Update `STATUS.md` before ending a session so the next one can pick up.
- A chunk may span more than one session: when a session has delivered about five build items, or its context has grown long enough to lose quality, stop at an item boundary, record the exact state and the remaining items in `STATUS.md` (a hand-off table with commits), commit, and continue in a new session on the same branch. The approved build order does not need re-approval.
- End the session yourself: at a planned hand-off, or when the session's context has grown past about half its limit, stop at the next item boundary, record the hand-off in `STATUS.md`, commit and push, wait for the run, then end your report with a complete copy-paste prompt for the next session (and a new-session card if the app offers one). Never continue past a hand-off in the same session and do not rely on compaction in the middle of an item.
- Add tests in the same commit as the feature they cover.
- A new test counts only once it has been seen failing, with the fix reverted or the feature stubbed out, and the commit message says so. (The chunk 2 undo test checked an attribute that did not exist and passed for a week without testing anything.)
- Golden files change only when the change is intended. Say so in the commit message.
- Commit small and often, one logical change per commit, with messages that name the phase (for example `P2: add tangent constraint`).
- Keep explanations to Dwayne short: what changed, what passed, what he needs to check.
- If a library in the stack table turns out not to work on Windows with Python 3.12, stop and report the options instead of swapping it silently.
- Fusion-first. When something does not work, the fix restores Fusion's behaviour (or the proven leader's for tools Fusion lacks). A departure is allowed only for a JJ CAD addition Dwayne asked for (the DOF label, the command line), a feature scheduled for a later phase (listed in docs/research/fusion-parity-backlog.md), or Fusion behaviour that research cannot settle (a Confirm row). Never as a workaround for a bug or a library limit: that stops the session and is reported to Dwayne.
- Parity backlog. Every Fusion behaviour not built yet is listed in docs/research/fusion-parity-backlog.md; a session that finds another one adds it there, and never drops one without Dwayne's decision.
- Work continues during a run. While a commit's Actions run goes, build the next item locally; push it only after that run is green. Never sit idle waiting.
- Right-sized tests. One test per behaviour, at the level the user meets it (real input and pixels for what is seen, headless for logic). Do not repeat the same check at both levels unless the UI path can break on its own. Timing tests only for what could stall. Fail-first and the 1024x728 rule stay.

Knowledge base. At session start read docs/kb/INDEX.md, then only the KB file for the task at hand, and always docs/kb/07-tricky-code-solutions.md before writing code. A commit that changes commands, menus, toolbars, shortcuts or command-line aliases runs `python tools/kb_gen.py` before committing. At every chunk close-out follow docs/kb/UPDATE.md.

## Standing rules (evidence and UI)

- Passing tests and a green Windows Actions run are the minimum evidence, not proof that a chunk works.
- UI tests drive real mouse and keyboard input (press, move, release, key presses on the real window), not API calls.
- Anything the user can see is tested on rendered pixels (a dump or a screen grab), not on widget state.
- Every feature has a reachable on-screen control (a button, a menu entry or a key that is listed in the shortcut list).
- Error messages are plain English.
- New UI work needs an end-to-end test that drives the real window and checks the result on screen.
- Tests must not assume a screen larger than the real display (Dwayne's is 1366 x 768; the Actions runner's is smaller).
- The app launches with zero Qt warnings.
- Anything drawn over the 3D canvas is an ordinary Qt widget, never a native child window.
- Screenshot tests tolerate renderer differences (Mesa in CI, NVIDIA on Dwayne's PC) rather than comparing pixels exactly.
- Find the root cause before a large rewrite, and state it.
- The hands-on check for each chunk is run with `tools/handson_check.py` (real OS input, verdicts from pixels) and its report in `handson_out/` is reviewed, screenshot by screenshot, before the chunk is called done.

## Dwayne's machine

- Repo at `C:\Users\dwayn\Documents\jjcad`, VS Code with a PowerShell terminal, Claude Code running locally.
- Windows 11, Python 3.12.10, virtual environment in `.venv`.
- Display about 1366 x 768 at 100% scale, two monitors. Never assume a larger screen.
- NVIDIA GeForce RTX 3060 Ti (8 GB) plus AMD Radeon integrated graphics. The app should report NVIDIA as its renderer; `docs/status/phase-1.md` ("Decisions made in Phase 1 so far", "Two GPUs on Dwayne's PC") explains how to force it.

## Licensing notes

- Personal use, so LGPL and GPL libraries are acceptable.
- For nesting, reuse only MIT-licensed SVGnest or legacy Deepnest code. The newer deepnest-next repository is AGPL.
- PySide6 is LGPLv3; keep it dynamically linked.
