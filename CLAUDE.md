# JJ CAD (working name)

A Windows desktop CAD/CAM application in the class of Fusion 360 and SolidWorks, built for one user (Dwayne, Jack James LLC): metal parts, leather goods patterns and 3D-printable designs. Personal use only, not for sale. Development is local: Claude Code runs on Dwayne's Windows PC in this repository, so it runs the tests and launches the app itself. Target platform Windows 10/11 only; no effort on macOS or Linux.

## Read first (decision 140)

- `STATUS.md`: its "Next step" and its last hand-off section; `docs/progress/handoff.md` (the last session's state in ten lines, once a session has written it). The SPEC sections of your items (`docs/specs/<chunk>.md`); `docs/decisions/queue.md`; `ROADMAP.md` for the current phase only (its tests and pass criteria, decision 151). Anything else only when the item needs it.
- Before writing code: `docs/kb/INDEX.md`, then only the KB file for the task, and always `docs/kb/07-tricky-code-solutions.md`.

Pointers, read when the task needs them: the charter `docs/research/jjcad-charter.md` (the goal, the stack table in section 4, the invariants in section 8); the build method `docs/research/build-method.md` as `docs/research/build-method-autonomy.md` amends it (decisions 137 to 144); `docs/streams.md` (the side streams); `docs/research/fusion-parity-backlog.md`; the rest of STATUS.md and the archives under `docs/status/`. The stack's versions are `pyproject.toml`'s pins (every dependency pinned exactly); the layout is the tree (`jjcad/core`, `kernel`, `solver`, `ui`, `api`, `plugins`, `companions`; `tests/`, `tools/`, `docs/`), described in `docs/kb/01-architecture.md`.

## Commands

Run everything from the repo root inside the project virtual environment (`.venv`): `.venv\Scripts\python.exe`, or in a new PowerShell terminal `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` then `.venv\Scripts\Activate.ps1`.

| Task | Command |
|---|---|
| Install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"` (never a bare `pip`) |
| Run all tests | `pytest` (temporary files in `.pytest_tmp/`, screenshots in `test-output/`) |
| Fast headless tests only | `pytest tests/unit tests/golden tests/regen` |
| The local gate (before a commit; at an item's end and the hand-off; the UI at the runner's screen) | `python tools/gate.py quick`, `python tools/gate.py full`, `python tools/gate.py screen` |
| The items, the progress log and the decision queue | `python tools/items.py list`, `start <id> --session <S>`, `pass <id> ...`, `block`, `answer`, `metrics` |
| The golden images (review the candidates; approve a batch) | `python tools/golden.py review`, `python tools/golden.py promote <name> ...` (`--handson` for the hands-on views) |
| Every chunk's hands-on script in one go | `python tools/handson_check.py --all` |
| The side streams | `python tools/stream.py where`, `list`, `new <name>`, `merge <name>`, `rejoin <name>` |
| The nightly runs | `python tools/nightly.py` (a Desktop scheduled task; `docs/testing/nightly-task.md`) |
| The report and the prompt checks | `python tools/verify_report.py <report.md> --branch <b>`, `python tools/lint_prompt.py <prompt.md>` |
| Run the app | `python -m jjcad`; `--sample`; `<file.jjcad or .step>`; `--benchmark` (the one-million-triangle benchmark) |

## Invariants

A build session may not change these; only Dwayne changes them, by a numbered decision (`docs/research/jjcad-charter.md` section 8, decision 148; `docs/research/build-method-autonomy.md` section 3; a test holds this block equal to the charter's).

<!-- invariants: changed only by Dwayne's decision -->
1. The end goal: JJ CAD, a Windows desktop CAD/CAM program as good as or better than Fusion 360 with all its extensions, for every product family in the charter, 3D core (charter sections 1 to 3; decisions 105 to 107).
2. Fusion-first, with departures labelled and never as a workaround for a bug or a library limit (charter section 2).
3. The stack (charter section 4); a stack or dependency change is Dwayne's decision.
4. Tests: every new test seen failing first; what the user sees is tested on rendered pixels with real input on the real window; no test moves the real pointer, except the end-to-end test, which puts it back (decisions 59, 67); plain-English messages.
5. Evidence: a claim in a report carries its line (a command and its output, a run id, a sha); "passed" alone is not evidence; a rerun is not evidence.
6. Git: one main session in the folder, in a fresh Local session with Worktree off; a side stream only in a worktree `docs/streams.md` registers (B11); each commit pushed alone by sha with the gate's pass record; no force push; a merge only on a green run on the final commit; a red run stops new pushes until its fix.
7. No risk to Dwayne's files or data; the input guard stays on for every real-input run.
8. Decision 101's stop list: a scope change, a Fusion departure, a risk to his files or data, a stack or dependency change, or Fusion behaviour no Autodesk source settles stops the session and goes to Dwayne.
9. The two stop rules (the canvas-grab fault and the Redraw fault) until Dwayne closes them.
10. The committed hooks and the gate are fixed, never removed or bypassed; a hook that blocks wrongly is fixed (root cause, a failing test, an M-entry), not disabled.
<!-- /invariants -->

## Architecture rules

1. **Three layers, strict direction.** `core` (document model, kernel wrappers, solver, file format) never imports from `ui`; `ui` calls `core`; modules call both through the public API (import-linter holds the contract, B9).
2. **Everything is a plugin.** Every built-in command is registered through the same public plugin API a third party would use; built-in plugins may import core and ui directly, third-party plugins use the API only. If a built-in tool needs something the API lacks, extend the API (the refactor is revisited in Phase 2.5). Phase 2.5 (item E12): a third-party add-on's imports are checked at load (decision 122); a built-in plugin's direct imports are measured and moved to the API where the move is cheap, the rest listed in docs/kb/04-plugin-api.md; binds once that item passes.
3. **The model is a replayable history.** A document is an ordered list of features with parameters; regeneration replays the list; each feature implements `execute(ctx)`, serialize and deserialize.
4. **Stable element names.** Faces, edges and vertices get persistent IDs from OCCT history maps; downstream features reference those IDs, never raw indices; tested in every phase.
5. **Validate every feature result** with `BRepCheck_Analyzer`; on failure retry with adjusted tolerance, then report a clear error. Never commit invalid geometry to the document.
6. **Versioned file format.** Any schema change bumps `schema_version` and adds `migrate_vN_to_vN+1` with a test that opens an older sample file.
7. **Versioned plugin and post-processor APIs.** Semantic versioning; deprecate for one major version before removing.
8. **All commands are undoable** through the command pattern.
9. **Units.** Lengths stored in millimetres; displayed in inches or millimetres per document setting.
10. **Untrusted imports** (STEP, outside mesh files) are validated and healed in a subprocess.
11. **Python on OCCT.** JJ CAD stays Python on OCCT; Rust only through PyO3 where the best library is Rust (nesting); SolidCraft and solidcore are design references, never dependencies; revisited where Phase 4's benchmark set shows JJ CAD failing where a world-class engine's published result succeeds (decision 229).
12. **Heavy work in workers.** Slicing, 3D CAM, stock simulation, nesting, scan reconstruction and large imports run in worker processes with progress and cancel on the Job class; the UI thread never runs heavy geometry (rule 10's subprocess is its first case). From Phase 2.5 item E11; binds once that item passes.

## Working rules

- Edit files with the Edit tool or a Python script, never PowerShell `Get-Content`, `Set-Content` or `Add-Content` (they re-encode UTF-8). Commit with `-F` and the message file's path written out; push each commit alone by its full sha written out (`git push origin <sha>:refs/heads/<branch>`), never through a shell variable (the push gate and the commit guard hold these two).
- **Models (decision 143).** Opus 5.5 at xhigh builds the chunk items; Fable 5.1 runs the method v2 session, the Phase 2 close-out planning (Block C) and a fault's root-cause session; a Fable prompt describes the outcome and leaves the steps to it.
- **A chunk.** Before writing code for a chunk or phase, state the plan and wait for approval; the approved build order needs no re-approval across sessions. One branch per chunk (`phase-2-chunk-6`); its hands-on checklist is written as hands-on script steps, run and read by the chunk's close-out session, and Dwayne does no hand check, phase closes included (decision 181); that session fast-forwards the branch into `main` once every step reads PASS and its runs are green (decision 182); a new session per chunk; print `git branch --show-current` before the first commit.
- **Items.** `python tools/items.py start <id> --session <S>` at an item's start; at its end the item routine `.claude/skills/item-done/SKILL.md` (the full gate, the reviewer, `items.py pass` with the evidence). One item at a time, five a session at most; the progress files ride with the next commit. A UI item writes its hands-on script steps into the chunk's script as it is built and runs them by real input at its end with --steps, every view read, the verdict in items.py pass --explore (decision 186).
- **Open points (decisions 101 and 139).** Decision 101's stop list (invariant 8) stops the session: the question to Dwayne with options and your recommendation first. A product-facing question (what the user sees or does) goes to the decision queue (`items.py block`), and you move to the next item. Everything else is your call, a reviewer leftover included: settle it and log an S-entry (S1, S2, ...) with its reason and source in the chunk's decisions file (`docs/status/<chunk>-decisions.md`), listed in your report.
- **Change-and-log (decision 137).** When a working rule, a method tool, a hook's behaviour or the prompt's shape costs more than it protects, change it and log an M-entry (`python tools/items.py method`, M-B): the rule before and after, the evidence, the risk and the guard that still covers it, the commit; every M-entry under "Method changes" in your report. The invariants are out of reach; a hook that blocks wrongly is a fault: stop, root cause, a failing test, an M-entry.
- **The reviewer (decision 138).** One round per item, after its full gate: blockers and majors are fixed (a failing test first, a new commit); a second round only after a blocker, on the fix alone; minors are notes you read and decide, one line each in the report, never queued. No round for a docs-only or test-only change or a message's wording. A change to the hands-on input guard, start or close is reviewed before any real-input run.
- **Setup (decision 140).** The WHERE YOU RUN guard (`pwd`, the platform, `git remote -v`, `git worktree list`, `python tools/stream.py where`), `git status -sb` clean, the HEAD check, the install, the renderer check (`python -m pytest tests/ui/test_benchmark.py -s -q` prints NVIDIA), `python tools/gate.py quick`. The full gate runs at each item's end and at the hand-off, at setup only when the last hand-off commit lacks its full-gate record or its green run.
- **The hand-off (decisions 141 and 155).** Read your context with `mcp__ccd_session_mgmt__get_usage` before each item; hand off at an item boundary once it passes about 70 percent, or when your items are done; never let compaction happen: if it would come mid-item, stop at that item's last commit and hand off there. The hand-off: STATUS.md's hand-off table and Next step; `docs/progress/handoff.md` (the state in ten lines or fewer, the items left, the open points for Dwayne, the minors decided, the M-entries); the next prompt by `python tools/make_prompt.py` on the pushed, green HEAD (the prompt rides in the closing commit); `python tools/gate.py full` green on the tree the closing commit will hold; your report through `python tools/verify_report.py`; the closing commit's subject in the form `P2: chunk N session <name> hand-off: ...` (its run keeps the ui job, decision 153), pushed, its run green. Then stop: never continue past a hand-off. A close-out session's hand-off makes no prompt and its merge comes after it (decision 182, S14 of chunk 6b; after a FAIL it makes the prompt for the defect's item).
- **Subagents (decision 142).** Parallel read-only subagents for screenshot and view readings, document reading and research, each returning a short result; edits, commits and pushes stay with you; the reviewer is the item's own tool.
- **Runs (decisions 100, 149, 153).** Read run numbers and ids from `gh run list --json number,databaseId`, never counted; a run's count from `python tools/run_count.py`. A red run stops new pushes until its fix commit, which is its own commit naming the run (never folded into feature work); STATUS.md records every red, cancelled or startup-failed run with its cause from `gh run view <id> --log-failed`. A merge only on a green run on the final commit; a rerun is not evidence. The hosted ui job runs only when the whole commit message names a hand-off or "fix run N" (S79, S98): keep those words out of other commits' messages, body included. Work continues while a run goes.
- **Tests.** In the same commit as the feature. A new test counts once seen failing with the feature stubbed out (every stub line marked `STUB`, the output captured whole with `Out-String`, the file restored from a copy kept before the stub, `git grep -n --untracked STUB -- jjcad tests tools` empty afterwards, M1), the commit message saying what each failed on. Right-sized: one test per behaviour, at the level the user meets it (pixels for what is seen, headless for logic); timing tests only for what could stall, each judging the faster of two timings of the same work (each query or case timed twice, the slowest single sample printed), never one wall-clock sample (decision 168), their limits the two renderer tiers (loose on a software renderer, tight on a GPU) or a baseline measured in the same run, a headless tier keyed on `GITHUB_ACTIONS` or `CI`, the figure printed every run. Report failures plainly; never call work done with failing or skipped tests; a chunk is finished when every test ROADMAP.md lists for it passes with `pytest`'s output shown.
- **Goldens** change only on purpose and the commit says so. A run never overwrites a golden image: candidates go to `golden_pending/`, and `python tools/golden.py promote` moves the approved ones. A session promotes, on decision 183's terms, the test goldens its own change makes (`python tools/golden.py promote`), a checklist script's new and changed views its reading passes (`python tools/golden.py promote --handson`) and the earlier chunks' hands-on views a change of its moves (an `--all` run's), the cause of each changed one named and each listed in its report; the planner chat checks each afterwards and puts a doubtful one to Dwayne (decisions 183 and 185). Any other batch Dwayne approves (decision 130).
- **Commits.** Small, one logical change, the message naming the phase (`P2: ...`); `python tools/kb_gen.py` before a commit that changes a `.py` file, `pyproject.toml`, a command, menu, toolbar, shortcut or alias (the gate checks the tables); `docs/kb/UPDATE.md` at a chunk close-out.
- **Fusion-first.** A fix restores Fusion's behaviour (or the proven leader's for a tool Fusion lacks); a departure only for a JJ CAD addition Dwayne asked for, a feature scheduled later (`docs/research/fusion-parity-backlog.md`) or a Confirm row, never as a workaround for a bug or a library limit (that stops the session). Every Fusion behaviour not built is on the backlog; none is dropped without Dwayne's decision. Research inputs rank below Autodesk's own words for Fusion behaviour; SolidCraft ranks below Autodesk and above our own guess: it can shape a Confirm row's expectation but never settles Fusion behaviour (the charter's section 2 Confirm-row rule and invariant 8 stand).
- A library in the stack that does not work on Windows with Python 3.12: stop and report the options, never swap it. Passing tests and a green run are the minimum evidence, not proof. Find the root cause before a large rewrite, and state it.
- When a chunk is finished, its hands-on checklist is written as numbered steps of the chunk's hands-on script (`tools/handson/`), each with its expected views and state checks; the close-out session runs it by real input, reads every view and merges on every step PASS (decisions 181, 182). Keep explanations short: what changed, what passed, what was checked.

The UI and test rules load with `tests/ui/**`, `jjcad/ui/**` and `jjcad/plugins/**` (`.claude/rules/ui-and-tests.md`); the sketch rules with the sketch code and tests (`.claude/rules/sketch.md`).

## Dwayne's machine

- Repo at `C:\Users\dwayn\Documents\jjcad`, Windows 11, Python 3.12.10, `.venv`; VS Code with a PowerShell terminal; Claude Code in the desktop app, Worktree off.
- Display about 1366 x 768 at 100 percent scale, two monitors on Extend. Never assume a larger screen.
- NVIDIA GeForce RTX 3060 Ti (8 GB) plus AMD Radeon integrated graphics; the app reports NVIDIA as its renderer (`docs/status/phase-1.md`, "Two GPUs on Dwayne's PC"). A full gate run needs the mouse and keyboard left alone.

## Licensing notes

- Personal use, so LGPL and GPL libraries are acceptable; PySide6 is LGPLv3, kept dynamically linked. Superseded 2026-11-04: see the licensing firewall below (decision 196).
- For nesting, reuse only MIT-licensed SVGnest or legacy Deepnest code; the newer deepnest-next repository is AGPL. Superseded 2026-11-04: see the licensing firewall below (decision 196).
- The licensing firewall (decision 196, Dwayne, 2026-11-04): the core and the public API are own code plus permissive or LGPL libraries (PySide6 is LGPLv3, kept dynamically linked); GPL and AGPL tools (slicers, SolveSpace libslvs, FEA solvers such as CalculiX, Gmsh, OpenMVS, CAMotics, deepnest-next, KiCad, Blender) run only as separate processes with a file or socket contract, never imported into the process; MPL-2.0 libraries are allowed in-process as is (jagua-rs); a Blender add-on carries its own GPL licence file; held by Phase 2.5 item E16's test.
