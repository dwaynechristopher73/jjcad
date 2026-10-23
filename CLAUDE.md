# JJ CAD (working name)

A Windows desktop CAD/CAM application in the class of Fusion 360 and SolidWorks, built for one user (Dwayne, Jack James LLC). It covers metal parts, leather goods patterns, and 3D-printable designs. Personal use only, not for sale.

Read `ROADMAP.md` and `STATUS.md` before starting any work. `ROADMAP.md` defines the phases, their tests, and the pass criteria; `STATUS.md` holds the detailed state, decisions, known issues, standing test rules and the next step. Work on one phase at a time, one chunk at a time.

Next step: Phase 2 chunk 4 (remaining geometry, snaps and the command line) is in progress on `phase-2-chunk-4`; its build order was approved on 2026-10-19 (`docs/PHASE2-PLAN.md`, chunk 4, "Approved build order"). Sessions 1 (items 0, 6, 1, 2, 3), 2 (items 4 and 5, stopped early at an item boundary), 2b (items 7, 8, 9), 3 (a review fix and item 10, stopped early), 3b (item 11, stopped early at an item boundary), 3c (two review fixes, a test fix and item 12, stopped early at an item boundary), 3d (two review fixes and item 13, the command line), 4 (two review fixes, two defect fixes and item 14, stopped early at an item boundary) and 4b (the working rules and parity backlog, a snap defect fix, items 15 and 16) are done: all sixteen items are built. Dwayne decided on 2026-10-22 to fix the four `p2c4` FAILs and three suspected defects before his hands-on check. Session 4c delivered Fix A and Fix B root 1; session 4d tested the canvas-grab lead (not the cause; the fault stays open under the stop rule, the trace plugin on for every local full run), fixed the real-cursor fault (the hover helper says what took the pointer), red runs 183, 185 and 192 (test faults), Fix B roots 2 and 3, Fix C (exploded text joined, backlog P18 built; the selection label) and Fix D (the Sketch Palette's View menu entry, departure 36), and stopped at the item boundary before the `p2c4` rerun. Session 4e made Dwayne's three review fixes (the real-pointer test out of the suite; the dwell re-runs the last move; the Sketch Palette minimizes like Fusion's, departure 36 as changed), brought `tools/handson/p2c4.py` up to them and reran it: 16 PASS, 1 FAIL, 20 NEEDS-HUMAN. Dwayne then decided (2026-10-22) to fix eight review findings before his check, in sessions 4f and 4g, and dropped departure 37. Session 4f built fixes 1 to 5 (the Text dialog's OK and Cancel always in view, backlog P19 built; tangent circles shade as profiles; Finish Sketch hides the dimensions until the Browser's Show Dimensions, a finished sketch's points follow its Show Points; the marking menu's Repeat never repeats Esc's Clear selection; a minimized palette survives a restart). Session 4g made fixes 6 to 8: the `p2c4` step 4 false pass; the sketch origin (a click on it joined nothing either, so Dwayne chose to build Fusion's origin point: a click or a typed point on it joins it; departure 38, schema 5); and the dropdown highlight research (JJ CAD already follows Fusion; U34 a Confirm row). It then reran `p2c4`: 17 PASS, 0 FAIL, 22 NEEDS-HUMAN, every verdict checked against its screenshots. Next is Dwayne's hands-on check with the session 4g checklist in `STATUS.md` (chunk 4 section), and his decisions on the review's findings with no check. No session is planned before it. The branch is merged only after Dwayne's check passes. Departures 1 to 36 are reviewed (24 withdrawn, 36 changed); 37 is dropped; 38 awaits his review. `STATUS.md` holds the build state and the hand-off. Phases 0 and 1 and Phase 2 chunks 1, 2 and 3 are complete and merged to `main` (chunk 3, dimensions, expressions and parameters, on 2026-10-19).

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
2. **Everything is a plugin.** Every built-in command (Extrude, Fillet, Stitch Line, and so on) is registered through the same public plugin API a third party would use. If a built-in tool needs something the API lacks, extend the API.
3. **The model is a replayable history.** A document is an ordered list of features with parameters. Regeneration replays the list. Each feature implements `execute(params, context) -> shape`, plus serialize and deserialize.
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
- NVIDIA GeForce RTX 3060 Ti (8 GB) plus AMD Radeon integrated graphics. The app should report NVIDIA as its renderer; `STATUS.md` explains how to force it.

## Licensing notes

- Personal use, so LGPL and GPL libraries are acceptable.
- For nesting, reuse only MIT-licensed SVGnest or legacy Deepnest code. The newer deepnest-next repository is AGPL.
- PySide6 is LGPLv3; keep it dynamically linked.
