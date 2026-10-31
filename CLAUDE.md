# JJ CAD (working name)

A Windows desktop CAD/CAM application in the class of Fusion 360 and SolidWorks, built for one user (Dwayne, Jack James LLC). It covers metal parts, leather goods patterns, and 3D-printable designs. Personal use only, not for sale.

Read `ROADMAP.md` and `STATUS.md` before starting any work. `ROADMAP.md` defines the phases, their tests, and the pass criteria; `STATUS.md` holds the detailed state, decisions, known issues, standing test rules and the next step. Work on one phase at a time, one chunk at a time. Completed phases and chunks are archived verbatim under `docs/status/`, linked from `STATUS.md`; read an archive only when the task touches that phase or chunk.

Next step: Phase 2 chunks 1 to 5 are complete and merged to `main`, and chunk 6 is on `phase-2-chunk-6`. Session 0 (2026-10-29) recorded decisions 96 to 104 and wrote the plan `docs/research/test-harness-plan.md` (approved); the planner chat's `docs/research/build-method.md` brought decisions 105 to 111. Harness session A built B1, B5, B2, B3 and B6: `tools/gate.py` (quick, full, screen), the desktop and run locks, the push gate, the commit hook and the edit guard (live in `.claude/settings.json`), the CI in two jobs, `tools/verify_report.py` and `tools/lint_prompt.py` (STATUS.md, its hand-off). Dwayne decided session A's open points and the golden review as decisions 112 to 115 (`docs/status/phase-2-chunk-6-decisions.md`); harness session B built B8 (`tools/items.py`, the progress log, the decision queue, the SPEC `docs/specs/phase-2-chunk-6.md`) and B7 (the reviewer `.claude/agents/reviewer.md` and the item routine `.claude/skills/item-done/SKILL.md`) and handed off for context (STATUS.md, its hand-off); Dwayne decided its open points as decisions 116 to 119; harness session B2 built T1 (`state_dump`, API 1.11) and B9 (the static checks, `tools/static_checks.py`), B9 blocked on Q2 and Q3 in `docs/decisions/queue.md`, and handed off for context (STATUS.md, its hand-off); Dwayne answered Q1 to Q3 as decisions 120 to 123, and harness session B3 finished B9 and built T2 (the golden harness) and handed off (STATUS.md, its hand-off); Dwayne answered Q4 to Q7 and approved the 18 goldens as decisions 124 to 127; harness session C promoted them, pinned `cadquery-ocp`, built T3 to its first review and handed off for context (STATUS.md, its hand-off); Dwayne answered Q8 and Q9 and set the next sessions' load and the hands-on goldens' approval as decisions 128 to 130; harness session C2 finished T3 (its proof runs and the first `--all`, 474 hands-on candidates for Dwayne's batches per chunk) and handed off for context (STATUS.md, its hand-off; Q10 to Q12 in the queue); Dwayne answered Q10 to Q12, set session C3's load and approved p2c5's 270 hands-on goldens as decisions 131 to 133; harness session C3 did step 0 (the pins, Q11 in three reviews, p2c5's goldens, run 411's timing fix) and handed off for context before T3D (STATUS.md, its hand-off; Q13 in the queue); Dwayne answered Q13, set session C4's load and settled p2c1 step 8's toolbar row as decisions 134 to 136; harness session C4 fixed p2c1 to p2c4's drift and ran the second `--all` (p2c5's 270 views PASS, 223 candidates for p2c1 to p2c4) and handed off for context before the readings (STATUS.md, its hand-off); Dwayne set build method v2 as decisions 137 to 148 (`docs/research/build-method-autonomy.md`, the charter `docs/research/jjcad-charter.md`, the planner chat's `bb629f3`); harness session C5 closed T3D (the 223 readings, 15 views flagged), built T4 (the explore-pass kit) and T5 (the close-out: `kb_gen --refs`, the KB refresh, the gate and golden rules) and handed off (STATUS.md, its hand-off); Dwayne decided its open points and the Actions cost as decisions 149 to 153 (session C5's commits pushed at session C6's setup, 223 hands-on goldens of p2c1 to p2c4, the ui job on hand-offs only); harness session C6 cut the hosted ui job to hand-offs and red runs' repairs (decision 153), promoted 223 hands-on goldens, built B10 (blocked on Q14: mutmut on Windows) and B11 (the side stream, `docs/streams.md`) and handed off (STATUS.md, its hand-off); session M1 (method v2, Fable 5.1; its prompt `docs/research/session-m1-prompt.md` in the Project) is running: its step 0 finished B10 under decision 154 and recorded decisions 154 and 155, and items M-A to M-E follow; then chunk 6's DXF and SVG items, then the Phase 2 close-out planning (Block C, decision 98), which places chunk 6b. Departures 1 to 44 are reviewed (24 withdrawn, 36 changed, 37 dropped; 39 to 44 came with chunk 5). The canvas-grab fault and the Redraw fault stay open under their stop rules, the trace plugin on for every local full run (`gate.py full`).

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
| The local gate (before a commit; at an item's end and the hand-off; the UI at the runner's screen) | `python tools/gate.py quick`, `python tools/gate.py full`, `python tools/gate.py screen` |
| The golden images (review the candidates; approve a batch) | `python tools/golden.py review`, `python tools/golden.py promote <name> ...` (each with `--handson` for the hands-on views) |
| Every chunk's hands-on script in one go | `python tools/handson_check.py --all` |
| Run the app | `python -m jjcad` |
| Run with the sample part | `python -m jjcad --sample` |
| Open a file at launch | `python -m jjcad <file.jjcad or .step>` |
| One-million-triangle benchmark | `python -m jjcad --benchmark` |

`pytest` writes its temporary files to `.pytest_tmp/` in the repo (wiped on every run) and screenshots to `test-output/`; both are ignored by git.

## Working rules for Claude Code

- Always work inside `.venv`, for every command.
- Before writing code for a chunk or phase, state the plan and wait for approval.
- Open points (decision 101): settle a small open point yourself when Autodesk's own words settle it (record the link and the quoted words), when it is an implementation or test-design choice with no visible behaviour change, or when it is the wording of a plain-English message; log each as a session-settled entry (S1, S2 and so on) with its source in the chunk's decisions file and list it in your report. Stop and ask Dwayne for a scope change, a Fusion departure, a risk to his files or data, a stack or dependency change, or Fusion behaviour no Autodesk source settles.
- Work on a branch per chunk (`phase-1-chunk-5`, and so on). Merge to `main` when the chunk passes Dwayne's hands-on check.
- Before the first commit of a session, print `git branch --show-current` and confirm it is the chunk's branch; push after every commit and check the branch is not ahead of origin before reporting it pushed.
- Push each commit alone, by sha, once its local gate has passed, without waiting for the previous commit's Actions run (decision 100). Every commit gets its own run, read by number and id from `gh run list`. A red run stops new pushes until its fix commit, which names the run, is pushed. The hand-off commit and any merge wait for green on the final commit. The local gate is `python tools/gate.py quick`, `full` or `screen`; the push hook enforces it.
- A fix for a red run is its own commit, and its message names the run. It is never folded into a feature commit.
- `STATUS.md` records every red or cancelled run with its cause, checked against `gh run view <id> --log-failed` (or the full log for a cancelled run).
- Run the tests on this machine first. Keep the Windows GitHub Actions run green as a second check on a clean machine, the ui job at hand-offs (decision 153). The full local run on this PC is the main gate (decision 99).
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
- Golden images: a test run never overwrites an approved golden; candidates go to `golden_pending/`, the review chat checks them, Dwayne approves in a batch, `python tools/golden.py promote` moves them, and the commit says so.
- Commit small and often, one logical change per commit, with messages that name the phase (for example `P2: add tangent constraint`).
- Keep explanations to Dwayne short: what changed, what passed, what he needs to check.
- If a library in the stack table turns out not to work on Windows with Python 3.12, stop and report the options instead of swapping it silently.
- Fusion-first. When something does not work, the fix restores Fusion's behaviour (or the proven leader's for tools Fusion lacks). A departure is allowed only for a JJ CAD addition Dwayne asked for (the DOF label, the command line), a feature scheduled for a later phase (listed in docs/research/fusion-parity-backlog.md), or Fusion behaviour that research cannot settle (a Confirm row). Never as a workaround for a bug or a library limit: that stops the session and is reported to Dwayne.
- Parity backlog. Every Fusion behaviour not built yet is listed in docs/research/fusion-parity-backlog.md; a session that finds another one adds it there, and never drops one without Dwayne's decision.
- Work continues during a run. While a commit's Actions run goes, build the next item locally. Never sit idle waiting.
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
