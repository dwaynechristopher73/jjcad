# Phase 2 chunk 6: the SPEC

What this is: chunk 6's approved build order as the SPEC the reviewer (`.claude/agents/reviewer.md`) reads for each item, compiled by harness session B (item B8, 2026-10-29) from [test-harness-plan.md](../research/test-harness-plan.md) (approved by Dwayne on 2026-10-29, decision 108) and [build-method.md](../research/build-method.md) (decision 109), with the decisions that amend them. Every item's text below is copied verbatim from its source by script, and so is each amending decision's text from [phase-2-chunk-6-decisions.md](../status/phase-2-chunk-6-decisions.md); nothing is added. Where a source changes later, the source and its decisions win, and the session-settled entries (decision 101) named under an item record how a build session settled what its source left open. Later SPECs come from the planner chat (decision 110); chunk 6's DXF and SVG items join this file when the planner chat writes them.

## Build order (decision 111)

| Session | Items, in the order decision 111 lists them | Then |
|---|---|---|
| Harness A | B1, B2, B5, B3, B6 | session B |
| Harness B | B7, B8, T1, T2, B9 | session C |
| Harness C | T3, T4, T5, B10, B11 | chunk 6's DXF and SVG items |

111. The test harness and the method tooling are built in three sessions, guards first: A (B1, B2, B5, B3, B6), B (B7, B8, T1, T2, B9), C (T3, T4, T5, B10, B11). Each closes with the `full` gate, its runs green and the verifier's pass. Then chunk 6's DXF and SVG items.

## 4. Gates by stage

| Stage | What runs | About | Catches |
|---|---|---|---|
| Per edit | PostToolUse: ruff on the changed file, import-linter's layers contract (B9) | seconds | syntax, layer breaks |
| Per commit | `tools/gate.py quick` (B1): the reachable tests, the smoke set, a changed UI test at 1024x728, `kb_gen --check`; the commit hook's placeholder check (B6) | 1 to 3 min | regressions near the change |
| Per item | `gate.py full`; the reviewer subagent against the SPEC; `gate.py screen` for UI changes; a capped explore pass (about 10 minutes, T4's kit) for a UI item, inside the desktop lock | 15 to 20 min | spec gaps, UI defects, state bugs |
| Per session | `tools/verify_report.py` on the hand-off report; the next prompt through `tools/lint_prompt.py`; runs green | background | false reports, slips |
| Per chunk | the chunk's hands-on script (T3) and every earlier chunk's once goldens exist; nightly property, random-order and mutation runs (B10); the planner's drift check; Dwayne's hands-on | nightly plus his check | product judgment, weak tests |
| Per phase | every chunk's script, the 150-screenshot explore pass, a Fable 5.1 review of the next phase's plan, the parity audit | half a day | design drift |

The plan's preamble to its items, verbatim (test-harness-plan.md, section 2):

Each item gives: what it does, the files it touches, its tests with their fail-first evidence (the standing stub method: the fix stubbed or reverted with every stub line marked `STUB`, the output captured whole with `Out-String`, the file restored, `git grep -n STUB -- jjcad tests tools` empty afterwards), how it behaves at `JJCAD_TEST_SCREEN=1024x728`, on the hosted runner, the time it adds to or saves from the local full run, its risks and stop rules, and Fusion departures (none in any item). The order is the build order of section 3.

## The items

<a id="b1"></a>

### B1. Test tiers and the local gate (`tools/gate.py`)

**Tiers, by folder.** Headless is `tests/unit`, `tests/golden` and `tests/regen`; UI is `tests/ui`. By folder rather than a hand-placed marker because the folders already split cleanly (no Qt import outside `tests/ui`), because D12's figures are by folder, and because a test's tier is then where it lives, with nothing to forget. `tests/conftest.py` adds a `ui` marker to every item under `tests/ui` (declared in `pyproject.toml`), so `-m ui` and `-m "not ui"` work too. A headless unit test, `tests/unit/test_tiers.py`, reads every module under the three headless folders with `ast` and fails naming any that imports PySide6 or asks for `qtbot`, so the split cannot rot.

**`tools/gate.py`, three levels.** Each prints what it ran, the count and the seconds, and on a pass writes a record; a failing level writes none.

| Level | Runs | When it is the gate |
|---|---|---|
| `quick` | the tests the change can reach (below), every changed or new test file, a fixed smoke set (`tools/gate_smoke.txt`, about 20 named tests: the app launches with zero Qt warnings, save and open round trip, a sketch entered with a line, a dimension and a modify tool, undo and redo, the random-order test with one seed, the KB freshness test; target 60 s or less on this PC); a changed UI test also runs at `JJCAD_TEST_SCREEN=1024x728` (the 1024x728 rule); `python tools/kb_gen.py --check` always (KB B25) | every commit pushed mid-session |
| `full` | the whole suite the way every local full run is made since chunk 4 session 4d: the trace plugin on (`PYTHONPATH=tools\spikes\canvas_grab`, `TRACE_DIAG_LOG` under `.gate/`, set and cleared by the gate itself), a 30-second countdown with "hands off the mouse and keyboard", the real pointer's place read before and after (decision 67); it prints "N passed in X s", "no trace written" or the trace's path, and, once T2 exists, the golden summary; any failure, error or skip fails it, except golden tests deselected on another machine (D1) and NEW-VIEW goldens waiting for Dwayne's batch, which it lists by name (open point 6) | before the hand-off commit; before any merge |
| `screen` | `tests/ui` at `JJCAD_TEST_SCREEN=1024x728` | a commit that changes the toolbar, a menu, a dock or a panel (the rules in force) |

**Docs-only commits.** `quick` sees that every changed file is Markdown (or under `docs/`) and runs only `python tools/kb_gen.py --check`, `python tools/kb_gen.py --refs <base>` (it prints the listed citations; it fails on a citation into a file that is gone or past its end, and otherwise passes with the list shown for the session to read) and `python -m pytest tests/unit/test_kb_gen.py -q`: the gate this session ran by hand for step 0.

**Which tests a change can reach.** pytest-testmon 2.2.0 is measured first (decision 102); it is kept only if its selection is reliable beside the trace plugin, OCCT and Qt. The measurement, in session A: (1) the database built by one full run with `--testmon` and the trace plugin, its time against the plain full run (413.54 s on 2026-10-28); (2) five chunk 5 commits replayed, each with its fix reverted as its commit message describes (`433269d` decision 71, `fb87a44` decision 72, `e4b82fc` decision 73, `10073b8` run 346's fix, `aa8af0f` decision 88), in a scratch clone with the editable finder removed (the memory note on old-schema samples): testmon is reliable only if it selects every test that fails in all five. Otherwise, or if the full run grows by more than 20 %, a file-to-test map (`tools/gate_map.py`): each test module's imports followed through `jjcad` with `ast`, plus fixed rules for data files (`tests/golden/**` to its folder's tests, `jjcad/ui/assets/**` to `tests/ui`, `pyproject.toml` and `.github/**` to the full suite, `tools/kb_gen.py` to `test_kb_gen.py`, `tools/handson/**` to their unit tests). pytest-xdist 3.8.0 is measured for the headless tier only (D12: workers can only shorten the headless part): three runs each of the headless folders serial and with `-n 8`; adopted, in `full` and in B3's headless job, only if it saves at least a quarter of that tier's time with the same count and no timing test's figure (`test-output/sketch_solve.txt`) moving above 70 % of its limit.

**The pass record.** `.gate/records/<tree>.json` (`.gate/` git-ignored) holds the level, the HEAD sha, the tree id, the base, the count, the seconds, the Python, pytest and PySide6 versions and the date. The tree id is that of the working tree as tested (every tracked and untracked, not-ignored file added to a temporary index, then `git write-tree`), so a gate run just before a commit counts for the commit that holds exactly those files, and B2 compares it with the pushed commit's tree. The gate computes the tree again at the end and writes no record if it changed during the run, which enforces "no edits during a full local run" (KB B25).

**Files.** `tools/gate.py`, `tools/gate_smoke.txt`, `tools/gate_map.py` (if testmon is not kept), `tests/conftest.py` (the `ui` marker), `pyproject.toml` (the marker; the measured dependencies, if adopted), `.gitignore` (`.gate/`, `.testmondata`), `tests/unit/test_gate.py`, `tests/unit/test_tiers.py`.

**Tests and fail-first.** `test_gate.py` (headless, on a throwaway git repository under `tmp_path`): a docs-only change is classified docs-only and a `.py` change is not; a changed module selects the tests that import it and the smoke set; a passing level writes a record keyed by the tree and a failing one writes none; a tree changed during the run writes none. Seen failing against stubs: the classifier stubbed to call everything docs-only; the record writer stubbed to write on failure; the tree check stubbed out. `test_tiers.py` seen failing with a `STUB` module under `tests/unit` that imports PySide6.

**1024x728:** the `screen` level is that run. **Runner:** both unit tests run there; the gate itself is a local tool. **Time:** `full` adds a few seconds to the 413 s run (the countdown excepted); `quick` replaces today's "the change's own tests" at about the same cost; xdist, if adopted, might save some 30 to 40 s of the headless tier (measured, not assumed). **Risks and stop rules:** a `quick` that misses a test shows as a red Actions run within minutes once B3 lands, and is fixed by the next commit; testmon's coverage tracing slowing the full run (measured, 20 % ceiling); if the replay finds testmon missing a failing test once, testmon is dropped, not tuned. **Fusion departures:** none.

- Session: harness A. Source: test-harness-plan.md, section 2, B1.
- Amended by decision 112. pytest-testmon stays dropped: under its coverage tracing the 400-edge redisplay timing test took 17.22 ms against its 15 ms limit (S1), so no gate level could pass with it on this PC; the five-commit replay is not rerun.
- Amended by decision 113. `gate.py quick` keeps the file-to-test map (S1) although a product-code change reaches most of the suite. The progress log records every gate run's level and minutes; if `quick` averages over 5 minutes during chunk 6's DXF and SVG work, the planner chat reopens test selection (for example testmon with the timing tests run outside it).
- Settled in the build session (decision 101): S1 to S6 in phase-2-chunk-6-decisions.md.

<a id="b5"></a>

### B5. The desktop lock and the run lock.

**B5. The desktop lock and the run lock.**
- `tools/desktop_lock.py`: a Windows named mutex (`Local\JJCAD_DESKTOP`) held by anything that shows windows on the desktop: a pytest run that collects any `tests/ui` test (taken in `tests/conftest.py`), `gate.py full` and `screen`, every hands-on script, an explore pass. A second holder waits, printing who holds it (pid, purpose, start time, from a small JSON file beside it), up to a timeout, then fails with a plain message. The mutex dies with its process, so a crash leaves no stale lock. On a platform other than Windows it is a no-op, so the planner chat's checks and any Linux use are unaffected.
- The run lock: `.gate/run.lock` (pid, level, start) while a gate level or a local full run reads this worktree's files. A `PreToolUse` hook (`tools/hooks/edit_guard.py`, matcher `Edit|Write|MultiEdit|NotebookEdit`, exec form) blocks an edit to a tracked file in that worktree while the pid is alive, with one sentence naming the run: the rule "no tracked-file edits during a local full run" enforced by code.
- Tests (headless): a second process waits and then times out with the message; a dead pid's lock file is ignored; `edit_guard.decide()` with a live and a dead pid; each seen failing against a stub.

- Session: harness A. Source: build-method.md, section 5, B5.
- Amended by decision 114. The edit guard blocks a new file as well as an edit to a tracked file while a gate run holds the run lock (S9 kept): a new file changes the tested tree as an edit does.
- Settled in the build session (decision 101): S7 to S9 in phase-2-chunk-6-decisions.md.

<a id="b2"></a>

### B2. The push gate (`PreToolUse` hook)

**The hook.** A committed `.claude/settings.json`; `.claude/settings.local.json` joins `.gitignore` (Dwayne's own settings stay out of the repository):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash|PowerShell",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR/.venv/Scripts/python.exe\" \"$CLAUDE_PROJECT_DIR/tools/hooks/push_gate.py\"",
            "timeout": 60
          }
        ]
      }
    ]
  }
}
```

The matcher covers the PowerShell tool as well as Bash (section 1; open point 9, since the prompt's B2 text names `Bash`). The shell is the default, Git Bash, which is installed on this PC though not on its PATH; `$CLAUDE_PROJECT_DIR` is expanded by it and the paths use forward slashes. Should the live test show the hook running under PowerShell instead, the entry gains `"shell": "powershell"` and `& "$env:CLAUDE_PROJECT_DIR\.venv\Scripts\python.exe" ...` (decision 101). The script runs through `.venv`'s Python.

**`tools/hooks/push_gate.py`.** It reads the hook's JSON from stdin (`tool_name`, `tool_input.command`), splits the command at `;`, `&&`, `||`, `|` and new lines, and looks for `git` (with any `-C path` or `-c key=value`) followed by `push`. A command with no push exits 0 at once, so every other shell command costs only the Python start (about 0.1 s, measured in session A). For a push it exits 2 with one plain sentence on stderr, saying what to do, unless every check passes:

1. **A pass record for the pushed commit**: its tree (from the refspec `<sha>:refs/heads/<branch>`, or HEAD for a bare push) has a record at `quick` or above; a push to `main` needs `full` (B2's core).
2. **A clean tree**: `git status --porcelain` is empty (B2's core).
3. **One commit per push**: the pushed sha is exactly one commit ahead of the remote branch (decision 100; the memory note "a two-commit push gives the first no run").
4. **The red-run stop** (decision 100): if the branch's latest completed run (`gh run list --branch`) is red, the pushed commit's message must name that run ("run N"). If `gh` cannot be reached the hook warns on stderr and lets the push go, so a network fault never stops work.
5. **A merge waits for green**: a push to `main` needs the branch's run on that sha completed and green.
6. **No force push and no remote delete**: `--force`, `-f`, `--force-with-lease`, `--delete` and a `:branch` refspec are refused, with "ask Dwayne".

The script fails closed only for a push: any error after a push is detected exits 2 naming the error; any error before that exits 0, so the hook can never block ordinary work.

**Files.** `.claude/settings.json`, `.gitignore`, `tools/hooks/push_gate.py`, `tests/unit/test_push_gate.py`.

**Tests and fail-first.** `test_push_gate.py` (headless) calls the script's pure `decide(command, repo)` with a fake repository state: a non-push command passes; `git push origin <sha>:refs/heads/x` without a record is blocked; with a record on a clean tree it passes; a dirty tree, a two-commit push, a force push, an unaddressed red run and a push to `main` without `full` are each blocked, and a fix commit naming the red run passes; a push chained after a commit (`git commit -F m && git push ...` in Bash, `...; git push ...` in PowerShell) and `git -C path push` are found. Seen failing against `decide` stubbed to allow everything, and against the splitter stubbed to read only the first command of a chain. The live proof, outputs shown in the build session: a commit with no record, its push blocked with the sentence; then the gate run and the same push allowed.

**When the live proof runs.** The part of the hooks reference read here does not say whether a hook added during a session takes effect at once. The build session reads the rest of the page first; if a new hook loads only at session start, the live proof is session B's first step (decision 101). **1024x728, runner:** not applicable; the unit test runs on the runner. **Time:** none on the suite; about 0.1 s per shell command. **Risks and stop rules:** a hook that never fires for the PowerShell tool would gate only half the pushes, so the live proof is made with the PowerShell tool, and if it is not blocked the session stops and reports; a wrong block costs a gate run, and Dwayne can always push by hand. **Fusion departures:** none.

- Session: harness A. Source: test-harness-plan.md, section 2, B2.
- Amended by decision 108. `docs/research/test-harness-plan.md` is approved with its recommendations for open points 1 to 7: pywinauto 0.6.9 with comtypes, pywin32 and six pinned exactly in the `handson` extra; pytest-testmon (with coverage) and pytest-xdist (with execnet) measured in the build session and kept only on the plan's criteria; the text of Qt controls read through UI Automation, OCR only for text painted on the canvas, every step's screenshot checked against its golden; hands-on goldens in a git-ignored `handson_golden\` with a committed manifest; a golden test with no approved golden skipped as NEW-VIEW, listed by the gate, a chunk not closable while any remain; the state dump through the `JJCAD_STATE_DUMP` file only. Open points 9 to 17 are the build sessions' to settle under decision 101, with one correction to 16 and to B2's hook: every hook runs in exec form (`command` = the `.venv`'s `python.exe`, `args` = the script), so no shell (Git Bash or PowerShell) is involved, with `"onFailure": "block"`; how `command` names the interpreter (an absolute path, or `${CLAUDE_PROJECT_DIR}`) is proved by the live test. The plan's session split (open point 8) is replaced by decision 111.
- Settled in the build session (decision 101): S10 and S11 in phase-2-chunk-6-decisions.md.

<a id="b3"></a>

### B3. The CI workflow in two jobs

**`.github/workflows/tests.yml` after the split.** Triggers `push` and `workflow_dispatch`; `pull_request` dropped, so a sha gets exactly one run (open point 12); no `concurrency` group, so no run is ever cancelled. Two jobs run side by side on `windows-latest`:

| Job | Steps | Limit | Artifacts |
|---|---|---|---|
| `headless` | checkout, Python 3.12 with the pip cache, `pip install -e .[dev]`, Windows Error Reporting's LocalDumps, the error mode cleared, `python -m pytest tests/unit tests/golden tests/regen -v` | 15 minutes on the step | `headless-output-windows` (its `test-output/`, without dumps: `sketch_solve.txt` and anything else the headless tests write); `crash-dumps-headless-windows` only when a dump exists, kept 7 days |
| `ui` | today's steps unchanged: the Mesa archive cached, its checksum checked and its three DLLs installed, LocalDumps, the error mode cleared, `GALLIUM_DRIVER=llvmpipe`, `python -m pytest tests/ui -v` | 30 minutes on the step, as today | `screenshots-windows` (the name kept: `e2e_window.png`, `sketch_redisplay.txt`, every failure's images); `crash-dumps-windows` as today |

Every figure file the runs keep today stays kept: session A lists the files in the last `screenshots-windows` artifact (downloaded into the scratchpad) and names the job that writes each. If the first split run shows a headless test needing OpenGL, the headless job gains the Mesa steps too (decision 101). The Redraw fault's stop rule reads `crash-dumps-windows` as before.

**Reading a run.** `gh run view <id> --log | findstr /C:"passed in"` prints two lines, each starting with its job's name (`headless` and `ui`); the run's count is their sum. A small helper, `tools/run_count.py <run id>`, prints both lines, the sum and the artifacts list, so a session's run line reads "N passed (headless A in X s, ui B in Y s)". The review chat, which reads GitHub without the repository's tools, adds the two lines.

**Actions minutes (job-minutes, each job rounded up to a whole minute).** Before: run 357's one job, 14 min 21 s, so 15 job-minutes. After, estimated from run 357's 64 s of setup and run 356's split: `headless` about 1 min of setup and 2.2 min of tests, 4 job-minutes; `ui` about 1.1 min of setup and 12.7 min of tests, 14 to 15 job-minutes; about 19 in all, some 4 more a run (about a quarter more). The headless result arrives about 4 minutes after a push instead of 14. The billing rate of Windows minutes on a private repository is not checked here; session A reads the first split run's real figures.

**Files.** `.github/workflows/tests.yml`, `tools/run_count.py`, `docs/kb` (the scripts block counts the workflow's lines, so `python tools/kb_gen.py` runs in the same commit, KB B25; the KB's citations into the workflow, `tests.yml:84-95` in B23 and section 8 of the testing page, are re-pointed in the same commit).

**Tests and fail-first.** The workflow has no pytest test; its evidence is its first run: both jobs green, the two count lines summing to the suite's count, the artifacts listed, the headless job's finish time. `tools/run_count.py` gets a headless unit test on a saved log excerpt, seen failing against a stub that reads only the first count line. No deliberate red run (open point 12: it would cost about 19 job-minutes and a red line in the records). **1024x728:** not applicable. **Runner:** this is the runner. **Time:** none locally. **Risks and stop rules:** the Redraw fault's and the canvas-grab fault's stop rules apply to the `ui` job unchanged; a headless test that depended on running after the UI tests in one process would show as a new failure in the split run, a real fault to root-cause, never a rerun. **Fusion departures:** none.

- Session: harness A. Source: test-harness-plan.md, section 2, B3.
- Settled in the build session (decision 101): S12 in phase-2-chunk-6-decisions.md.

<a id="b6"></a>

### B6. The report verifier, the prompt linter and the commit hook.

**B6. The report verifier, the prompt linter and the commit hook.**
- `tools/verify_report.py <report.md> [--branch <b>]`, standard library plus `git` and `gh`, so it runs on this PC and in the planner chat: every sha claimed exists and is on `origin`; every "run N (id)" pair matches `gh run list --json number,databaseId`; a run called green is completed and successful at the attempt claimed; every "N passed in X s" appears in that run's log (both jobs after B3, through `tools/run_count.py`); the branch is not ahead of `origin`; no placeholder (`HANDOFF_`, `FULL_COUNT`, `[MAIN_SHA]`, `<sha>`, `TODO`, `XXX`) in the report or the session's commit messages; every crash line in the session's runs (`fatal exception`, `access violation`) is named in the report against a known issue. Output: a table, one row per claim, PASS or FAIL; exit 1 on any FAIL.
- `tools/lint_prompt.py <prompt.md>`: the header (`[From:`, `main @ <sha>`, a branch sha where one is named) checked against git and `gh`; the WHERE YOU RUN guard's commands present; the END line exact and last; a build prompt's `BUILD ITEMS` section holds five `ITEM` lines or fewer; "fresh" session, never "idle"; decisions 100 and 101 named in the standing rules; no placeholder. Exit 1 on any FAIL. From session A on, every prompt carries a `BUILD ITEMS` section with one `ITEM <id>:` line per build item.
- The commit hook: a `PreToolUse` hook (exec form, matcher `Bash|PowerShell`) on `git commit` that reads the message (`-F` file or `-m` text) and blocks a placeholder.
- At hand-off the session runs `verify_report.py` on its report and `lint_prompt.py` on the next prompt it drafts, both outputs in the report.
- Tests (headless): fixtures with recorded `git` and `gh` outputs through an injectable runner; a planted wrong run id, a placeholder, an unpushed sha and a missing count each fail; each seen failing against a stub.

- Session: harness A. Source: build-method.md, section 5, B6.
- Settled in the build session (decision 101): S13 to S15 in phase-2-chunk-6-decisions.md.

<a id="b7"></a>

### B7. The reviewer subagent and the item routine.

**B7. The reviewer subagent and the item routine.**
- `.claude/agents/reviewer.md`: a fresh-context reviewer (model Opus, read-only tools: Read, Grep, Glob and git read commands) that reviews one item's diff against the chunk SPEC (`docs/specs/<chunk>.md`) and the Fusion reference section the item names: correctness, the Fusion-first rule and labelled departures, missing or toothless tests (fail-first evidence), the standing rules. It skips style and returns a findings table (severity, file and line, why, the fix it suggests).
- `.claude/skills/item-done/SKILL.md`: the per-item routine of section 4 in order (`gate.py full`, the reviewer, `gate.py screen` for a UI change, the explore pass for a UI item once T4 exists), then `tools/items.py pass <id>` with the evidence, or the findings fixed first, root cause first, with a failing test.
- Proof in the build session: the reviewer given a chunk 5 fix commit's diff with the fix stubbed out (for example `fb87a44`, decision 72) flags the missing behaviour; its output in the report.

- Session: harness B. Source: build-method.md, section 5, B7.
- Settled in the build session (decision 101): S19 to S22 in phase-2-chunk-6-decisions.md.

<a id="b8"></a>

### B8. The item list, the progress log, the decision queue and the SPEC.

**B8. The item list, the progress log, the decision queue and the SPEC.**
- `docs/progress/items.json`: one entry per build item (id, chunk, title, SPEC reference, status `todo`, `in-progress`, `passed` or `blocked`, commits, gate record, reviewer verdict, explore verdict, dates), and `tools/items.py` (`list`, `start`, `pass`, `block`, `metrics`); `start` refuses a sixth item in one session (decision 54 by code).
- `docs/progress/log.md`: one line per event, appended by `items.py`.
- `docs/decisions/queue.md`: open questions for Dwayne (id, the question, the options with the recommendation first, the item it blocks, when asked). The builder moves on to the next unblocked item, with at most three items blocked at once; the planner chat clears the queue with Dwayne in his three daily windows; each answer becomes a numbered decision.
- `docs/specs/<chunk>.md`: the chunk's approved build order as the SPEC the reviewer reads; the first is `docs/specs/phase-2-chunk-6.md`, from `test-harness-plan.md` and this document.
- `items.py metrics`: items per day, rework rate (fix commits for an item already passed), red-run rate, escaped defects (chunk-end findings), Dwayne-minutes per item (from the queue's asked and answered times). Targets: rework under 20 %, red runs under 10 %, escaped defects under 5 a chunk, Dwayne under 10 minutes an item.

- Session: harness B. Source: build-method.md, section 5, B8.
- Amended by decision 113. `gate.py quick` keeps the file-to-test map (S1) although a product-code change reaches most of the suite. The progress log records every gate run's level and minutes; if `quick` averages over 5 minutes during chunk 6's DXF and SVG work, the planner chat reopens test selection (for example testmon with the timing tests run outside it).
- Settled in the build session (decision 101): S16 to S18 in phase-2-chunk-6-decisions.md.

<a id="t1"></a>

### T1. The state dump

**What it is.** `jjcad/core/state.py` (core, no Qt, architecture rule 1) with `STATE_SCHEMA = "jjcad.state/1"` and `state_dump(session) -> dict`, re-exported as `jjcad.api.state_dump` and `jjcad.api.STATE_SCHEMA` in API 1.11 (the same minor version chunk 6's importers and exporters take later; open point 15). It reuses what section 1 lists and adds only the assembly: no new model code.

| Key | Holds | From |
|---|---|---|
| `schema`, `app` | `"jjcad.state/1"`, the app and API versions | `jjcad/api/__init__.py:233` |
| `document` | path, modified flag, `display_unit`, file schema version, features (name, type), model parameters (name, expression, value, unit, driven, feature, comment) | `Document` |
| `mode`, `selection` | model or sketch; the 3D selection by stable name (`F:Box1:top`) | `Session` |
| `undo` | `depth`, `redo_depth` and both label lists | `UndoStack.labels()` |
| `sketch` (or `null`) | name, plane, running tool; `entities` by ID (`L1`, `C2`, ...) with type, linetype, every role's point in mm and the entity's `to_dict` parameters; `constraints` by ID (type, refs, params); `dimensions` by ID (type, refs, value, expression, driven, name, unit, parameter); `solve` (status, dof, `fully_constrained`, conflicting, redundant, partially redundant, degenerate, the per-entity constrained flags, `probe_complete`, the label text); the sketch selection (entity IDs, point refs such as `L1.end`, constraint IDs); the message; the profile count | `SketchEditor`, `Sketch.to_params()`, `Entity.points()`, `SolveReport` |

Lengths are always millimetres (the model's unit); `display_unit` says how the screen shows them. Floats are rounded to nine decimals and keys sorted, so two dumps of the same state are byte for byte the same. The schema is the docstring's table, and a test keeps them in step. This is the shape decision 103 asks for: a versioned JSON keyed by today's stable IDs, which Phase 2.5's state query and the MCP server can return unchanged; no MCP work now.

**How scripts reach it.** Tests call `state_dump(session)`. The hands-on scripts and the explore pass launch the app with `JJCAD_STATE_DUMP=<path>`; a small writer in `jjcad/ui/state_writer.py` (installed at startup as the probe is, `jjcad/ui/app.py:81`) checks a cheap revision key every 100 ms (undo depth and labels, mode, selection, the sketch's report) and rewrites the file atomically when it changed, as the probe writes its own. `tools/handson/driver.py` gains `App.state()` and `App.wait_state(predicate)`. There is no on-screen control: like the probe, it is test tooling (open point 7).

**Files.** `jjcad/core/state.py`, `jjcad/api/__init__.py` (1.11 and its docstring), `jjcad/ui/state_writer.py`, `jjcad/ui/app.py` (one install line), `tools/handson/driver.py`, `tests/unit/test_state_dump.py`, `tests/unit/test_api_1_11.py`, `tests/ui/sketch/test_state_writer.py`, `docs/PHASE2-PLAN.md` (section 2.5's API table row), `docs/kb` (regenerated).

**Tests and fail-first.** Headless, `test_state_dump.py`: a box document with parameters (schema, unit, parameters, features; undo depth 1, then 0 and redo depth 1 after an undo); a sketch with a line, a circle, a coincident and a distance dimension whose expression is `L/2` (the mm points, the refs, value, expression and driven flag, `dof` equal to the report's, not fully constrained; dimensioned until fully constrained, then `true` and the label "Fully constrained"); the display unit set to inches (`display_unit` "in", lengths still mm); the sketch selection; two dumps byte-identical; every key in the docstring's table present. Each seen failing against a stub of its section (`undo` returned empty, `dof` returned as `None`, the selection left out). `test_api_1_11.py`: the export and the version, seen failing with the version left at 1.10. UI, `test_state_writer.py`: the writer installed on a path, a line drawn by QTest clicks (`move_mouse`, never the real pointer), the file read until it shows one line entity whose ends are the clicked mm points within one pixel's millimetres; seen failing with the writer's change check stubbed to write only once. The dump's time on spike J's 10 x 10 pattern (792 points) is measured; a timing test is added only if it passes 5 ms on this PC (only what could stall gets a timing test).

**1024x728:** the UI test runs at that size before its commit. **Runner:** all three files run there; no real pointer. **Time:** about 3 s more on the local full run. **Risks and stop rules:** a dump reading UI state from core would break rule 1, so UI-only state (open dialog fields, focus) stays in the probe; a dump that slows a drag frame is measured before the writer is enabled for drags. **Fusion departures:** none.

- Session: harness B. Source: test-harness-plan.md, section 2, T1.

<a id="t2"></a>

### T2. The golden-image harness

**Spike first (T2a).** The capture method is chosen on the RTX PC from three: (1) `canvas.grab()` (Qt renders the canvas's OpenGL framebuffer with its child widgets: value boxes, check boxes, the manipulator's widgets); (2) `canvas.grabFramebuffer()`, already working in two tests (section 1), the OpenGL content alone; (3) the screen grab by window handle, `grab_canvas`, the canvas-grab fault's path (KB B8). Five views (the sample part at home; a sketch in mixed constraint colours; dimensions; a rectangular pattern with its copy check boxes; the Move/Copy manipulator) are each captured 20 times by every method in fresh windows, `settle` before each; the differing pixels between repeats and between methods are counted at thresholds 0, 8 and 16; then the three canvas-grab fault tests' views are captured 12 times each by the chosen method under `tools/spikes/canvas_grab/burn.py`'s load. Expected choice: (1), never (3).

**Stop rules of the spike.** (a) A capture of one of the three fault tests' views that shows no sketch blue where the geometry is (the fault's symptom) stops T2 at once: it is the fault's first reproduction, recorded with the trace plugin's output and reported to Dwayne, root cause first, and nothing is built on that capture. (b) Repeats of one view by the chosen method differing on more than 0.05 % of pixels at threshold 16 stop T2 and are reported (goldens would flap). (c) If neither (1) nor (2) with the child widgets composited shows both the OpenGL content and the widgets, T2 stops and reports the options.

**The harness.** A marker `golden` (declared in `pyproject.toml`) and a fixture `golden(name, region="canvas", masks=())` in `tests/ui/golden.py`; the golden tests live in `tests/ui/golden/` (UI tier). The window is built for the simulated 1024 x 728 screen (`tests/ui/conftest.py:58-66`) on Dwayne's 1366 x 768 display, so the canvas has one size every run; the view comes from the named cameras and a fit; preferences come from the isolated app data folder (`tests/conftest.py:90-92`).

**The comparison.** A pixel differs when any channel differs by more than **T** (starting value 16 of 255). An image fails when the differing pixels pass **P** % of the region (starting value 0.1 %) or any eight-connected cluster of differing pixels passes **A** pixels (starting value 40). The cluster rule catches a missing badge that the percentage would hide: 0.1 % of a 600 x 450 canvas is 270 pixels. The final values are set from the spike's measured noise, at four times the worst repeat difference or the starting value, whichever is larger, and are recorded in the fixture's docstring (decision 101). Each golden may mask rectangles (a timing figure, a text caret).

**The machine profile** is stored beside each golden as `<name>.json`: the OpenGL renderer and version strings (the NVIDIA driver's version is in the latter), the screen size, the device pixel ratio, the simulated screen, the Qt, PySide6 and OCP versions, the compare settings, the PNG's sha256 and the approval date. A golden test runs only where the renderer, the screen size and the device pixel ratio match; elsewhere (the runner's llvmpipe, the laptop's Intel UHD 630) the golden tests are deselected at collection, with one printed line naming the two renderers (D1). A changed Qt or driver version still compares, and a failure then names the version change: a library or driver update that moves pixels is a batch of goldens to re-approve, not a fault.

**Failure, pending and promotion (D3).** A failing golden writes `golden_pending/<name>/before.png` (the approved image), `after.png` (this run's), `diff.png` (the differing pixels in magenta over a dimmed copy) and `info.json` (the figures). `golden_pending/` is git-ignored. Nothing a test does writes under `tests/golden/screen/`; the only writer is `python tools/golden.py promote`. A golden test with no approved golden writes its candidate and reports NEW-VIEW (open point 6). `python tools/golden.py review` writes `golden_pending/REVIEW.md`, one row per pending golden (FAIL or NEW-VIEW, the figures, the three image links), for the review chat. Dwayne approves in a batch: `python tools/golden.py promote --all`, or by name. Either he runs it, or a session runs it quoting his words. It copies each candidate to `tests/golden/screen/<name>.png` with its profile and prints the list for the commit message ("golden files change only when the change is intended; say so in the commit message").

**Repository budget.** `tests/golden/screen/` at most 3 MB in all and 200 KB a file (a 600 x 450 canvas crop on the dark background is expected at 20 to 80 KB), held by a headless test. The Phase 1 renderer-tolerant golden (`tests/golden/viewer/reference_scene.png`, 8,352 bytes) and its test stay as they are.

**The first goldens (18).**

| # | Name | View | From |
|---|---|---|---|
| 1 | `part_home` | the sample part at the home view, shaded with edges, ViewCube and navigation bar in the region | Phase 1 |
| 2 | `part_face_selected` | the same with one face selected (selection blue) | Phase 1 |
| 3 | `part_box_selected` | the result of a crossing box selection | Phase 1 |
| 4 | `sketch_entered_xy` | Create Sketch on XY: the look-at view, the grid, the origin | chunk 1 |
| 5 | `sketch_feedback_colours` | a line, a rectangle and a circle in free, partly and fully constrained colours | chunk 2 |
| 6 | `sketch_constraint_badges` | a constrained rectangle's badges | chunk 2 |
| 7 | `sketch_profiles` | profile fills with a hole and a tangent contact | chunk 2 |
| 8 | `sketch_dimensions` | linear, aligned, angular, Ø and R dimensions | chunk 3 |
| 9 | `sketch_driven_dimension` | a driven dimension in brackets after the over-constraint answer | chunk 3 |
| 10 | `sketch_curves` | the three arcs, a polygon, a slot, an ellipse, a spline with its curvature comb | chunk 4 |
| 11 | `sketch_text` | a Text entity | chunk 4 |
| 12 | `trim_highlight` | Trim's hover highlight on a crossed line (a synthesized move) | chunk 5 |
| 13 | `fillet_result` | a filleted corner with its radius dimension | chunk 5 |
| 14 | `offset_preview` | Offset's preview with its grip and distance | chunk 5 |
| 15 | `mirror_result` | a mirrored chain with its Symmetry badges | chunk 5 |
| 16 | `pattern_rectangular` | a 3 x 2 rectangular pattern with its copy check boxes | chunk 5 |
| 17 | `pattern_circular` | a circular pattern of six | chunk 5 |
| 18 | `move_manipulator` | the Move/Copy manipulator's arrows and ring | chunk 5 |

**Files.** `tests/ui/golden.py`, `tests/ui/golden/test_goldens_*.py`, `tests/golden/screen/` (after approval), `tools/golden.py`, `tests/unit/test_golden_compare.py`, `tests/unit/test_golden_budget.py`, `pyproject.toml` (the marker), `.gitignore` (`golden_pending/`), `tools/spikes/golden_capture.py` (the spike, kept as every spike is).

**Tests and fail-first.** Headless, `test_golden_compare.py`: identical images pass; a pixel off by 17 at T = 16 counts and one off by 16 does not; 0.2 % scattered differences fail on P; a 50-pixel cluster at 0.02 % fails on A; a mask hides a difference; the diff marks exactly the differing pixels; the profile match and mismatch; `promote` copies only approved names and never runs without one. Each seen failing against the comparison stubbed to pass and the mask stubbed out. `test_golden_budget.py` seen failing with a `STUB` 250 KB file in the folder. Each golden test, once its golden is approved, is seen failing against a `STUB` that hides one entity or turns the camera by one degree, with its diff written (as Phase 1's companion test shows a wrong view fails).

**1024x728:** the goldens are made at the simulated 1024 x 728 screen by design. **Runner:** golden tests deselected (profile); the compare and budget tests run. **Time:** about 30 s more on the local full run on this PC (18 views at about 1.5 s); none on the runner. **Risks and stop rules:** the spike's three; a driver update failing every golden at once (the message names the version, one batch to re-approve); fonts after a Windows update (the Text golden masked or re-approved). **Fusion departures:** none.

**T2's spike (decision 109).** Beside choosing the golden capture method, T2's spike measures the offscreen route on a sample of about 20 window tests: the OCCT view rendered into a framebuffer (`QOpenGLWidget.grabFramebuffer`, already used by two tests, or OCCT's `V3d_View::ToPixMap`) with the window not shown on the desktop, the same pictures as on screen within the golden tolerance, and the sample run serially and with workers. Its figures go to the planner chat; migrating the window tests is a later decision.

- Session: harness B. Source: test-harness-plan.md, section 2, T2.
- Amended by decision 115. T2's golden candidates reach the planner chat as one labelled contact sheet (`golden_pending\contact_sheet.png`, every candidate with its name) with `golden_pending\REVIEW.md`, which carries the session's own reading of each candidate (decision 47's method); Dwayne attaches both in the planner chat, the planner chat checks them, and Dwayne approves the batch before session C. Nothing is promoted in session B.
- Session-settled entries: S33, S34 and S36 (session B3; S36 is decision 109's offscreen measurement) in [phase-2-chunk-6-decisions.md](../status/phase-2-chunk-6-decisions.md).

<a id="b9"></a>

### B9. Static checks.

**B9. Static checks.** ruff (lint, and a format check on added files), import-linter with a layers contract (`jjcad.core` and `jjcad.kernel` never import `jjcad.ui`; `jjcad.api` the only import of third-party plugins), and pyright on `jjcad/core` with a baseline so existing findings do not block and new ones do. Wired into `gate.py quick`, the headless CI job and a PostToolUse hook (exec form, reporting, not blocking). Each tool pinned exactly (a dependency change, decided by decision 109).

- Session: harness B. Source: build-method.md, section 5, B9.
- Amended by decision 108. `docs/research/test-harness-plan.md` is approved with its recommendations for open points 1 to 7: pywinauto 0.6.9 with comtypes, pywin32 and six pinned exactly in the `handson` extra; pytest-testmon (with coverage) and pytest-xdist (with execnet) measured in the build session and kept only on the plan's criteria; the text of Qt controls read through UI Automation, OCR only for text painted on the canvas, every step's screenshot checked against its golden; hands-on goldens in a git-ignored `handson_golden\` with a committed manifest; a golden test with no approved golden skipped as NEW-VIEW, listed by the gate, a chunk not closable while any remain; the state dump through the `JJCAD_STATE_DUMP` file only. Open points 9 to 17 are the build sessions' to settle under decision 101, with one correction to 16 and to B2's hook: every hook runs in exec form (`command` = the `.venv`'s `python.exe`, `args` = the script), so no shell (Git Bash or PowerShell) is involved, with `"onFailure": "block"`; how `command` names the interpreter (an absolute path, or `${CLAUDE_PROJECT_DIR}`) is proved by the live test. The plan's session split (open point 8) is replaced by decision 111.
- Amended by decision 121, which changed "changed files" to "added files" in the sentence above. (Q2) B9's format check takes only the Python files a change adds (S26 as built); ruff's lint, the layers contract and pyright still check every changed file. The SPEC's "a format check on changed files" is amended to "a format check on added files"; no tree-wide reformat.
- Deferred by decision 122: the half "`jjcad.api` the only import of third-party plugins" is not built in chunk 6. (Q3) The rule that third-party plugins import only `jjcad.api` is checked when a plugin loads, built with the Phase 2.5 plugin refactor and carried by the planner chat into the Phase 2 close-out planning's gap table; nothing is built for it in chunk 6, and B9's SPEC section records it as deferred by this decision.
- Session-settled entries: S26 to S29 (session B2) and S32 (session B3) in [phase-2-chunk-6-decisions.md](../status/phase-2-chunk-6-decisions.md).

<a id="t3"></a>

### T3. The hands-on scripts find controls by name

**Spike first (T3a).** With the app running from `--sample`, pywinauto's UI Automation backend lists, for one control of each kind (a toolbar button `cmd:<id>`, a dropdown `menu:<id>` and its `action:<id>`, the dock title `dock_title` in `dock:command_dialogs`, a selector `<dialog>_<key>` pressed and not, a modify dialog's value field, the Text dialog's fields, a message box's buttons, the native file dialog), its control type, Name, AutomationId and rectangle, and the time to find it (target under 0.2 s). What it should show, still to be measured for Qt 6.12: an AutomationId built from the widget's objectName chain, and a Name from its text. It also checks that a UI Automation client attaching changes nothing in the app: zero Qt warnings, and p2c5's step 0 results unchanged.

**Stop rules of the spike.** (a) If UI Automation does not show the dock title's text or the selectors' text, T3 stops and reports the options. (b) If attaching changes the app's behaviour (a warning, a focus change, a slower frame), T3 stops and reports. (c) If pywinauto 0.6.9 will not import or attach on Python 3.12.10 (its classifiers stop at 3.7; it was published 2025-01-06), T3 stops and reports; the options there are another dependency, which is Dwayne's call.

**The design.** A new `tools/handson/uia.py` finds controls and reads them (rectangle, Name, value, checked) and never sends input. Every click and key stays pyautogui through `driver.guard_input`, at the found control's rectangle, so the input guard still covers every input (KB B10). `Run.control(name)` in the driver; the probe stays for what is painted on the canvas (grips, badges, dimension labels) and pyautogui stays for clicks in the 3D canvas. These readings move from OCR to UI Automation: the status labels (`status:sketch`, the degrees-of-freedom text), the selectors' text, the dialog's name in the dock's title bar, the command-search rows and the dialog fields' values. OCR stays only for text painted on the canvas.

**Decision 69, `p2c4.py:1926`.** The dialog's name is read from `dock_title` inside `dock:command_dialogs` by name. This closes its "Open known issues" entry, moved verbatim to an archive at the close-out as decision 76 did.

**Decision 91 (D7).** `selector_reads` (`p2c5.py:775-785`) reads the selector's text through UI Automation; `selector_pressed` (pixels) stays.

**Names to add (product code, objectName only, no visible change).** The Text dialog's `text_bold`, `text_italic`, `text_flip_h`, `text_flip_v`, `text_align_h` and `text_align_v` (`jjcad/plugins/sketch/text_tools.py:187-217`); the workspace menu's actions as `action:workspace.<id>` (`jjcad/plugins/shell/workspace_selector.py:34`); the unsaved-changes and over-constrained boxes' buttons (`jjcad/plugins/shell/file_commands.py:57-59`, `jjcad/plugins/sketch/controller.py:470-471`); any form-row field the spike finds without a usable Name gets its label as buddy or an objectName. No `setAccessibleName` unless the spike shows a control whose Name cannot come from its text, since an accessible name would replace the very text the script reads. The full list is fixed by the spike's table (decision 101).

**Each step's screenshot through T2's comparison.** `Run.shot(name)` compares the shot with the hands-on golden for (chunk, view), with the same T, P and A and masks from the controls' rectangles (the solve-time figure, a field's caret). A view is PASS, FAIL (its before, after and diff written) or NEW-VIEW (no golden). The hands-on goldens' profile is the real screen (1366 x 768, ratio 1.0, the RTX renderer, the maximized window); where they live is open point 5. REPORT.md keeps the step table (`driver.py:617-631`) and gains a Views section that lists **only FAIL and NEW-VIEW images**, with the line "Views: N PASS, F FAIL, W NEW-VIEW" (D4). PASS images stay on disk unlisted. p2c5's `views.json` and `--finalize` flow takes its first pass from the comparison.

**Every chunk's script in one go (D6).** `python tools/handson_check.py --all` runs p2c1 to p2c5 in order, each with a fresh app, each writing its own report. `handson_out/all/REPORT.md` holds one table (chunk; steps PASS, FAIL and NEEDS-HUMAN; views PASS, FAIL and NEW-VIEW; links) and only the FAIL and NEW-VIEW images. `--from p2c3` resumes; `--with-phase1` adds Phase 1's `chunk5`. There is one countdown at the start, and the input guard stops the whole run. Its length is measured on the first run (p2c5 alone takes about 15 minutes, decision 90; the five together perhaps 40 to 60). p2c1's stale docstring (it still names plain `python tools/handson_check.py`, now p2c5's default) is corrected.

**Files.** `tools/handson/uia.py`, `tools/handson/driver.py`, `tools/handson/p2c1.py` to `p2c5.py` (the readings named above), `tools/handson_check.py` (`--all`), `tools/handson/report.py` (the combined report and the views section), `jjcad/plugins/sketch/text_tools.py`, `jjcad/plugins/shell/workspace_selector.py`, `jjcad/plugins/shell/file_commands.py`, `jjcad/plugins/sketch/controller.py` (names only), `pyproject.toml` (the `handson` extra), `tests/unit/test_handson_report.py`, `tools/spikes/uia_names.py` (the spike).

**Tests and fail-first.** Headless, `test_handson_report.py`: the views section lists only FAIL and NEW-VIEW and totals them; the combined report adds each chunk's totals; `uia.py` imports no pywinauto input module (`pywinauto.mouse`, `pywinauto.keyboard`); each seen failing against a stub (a report that lists every view, a `STUB` import of `pywinauto.mouse`). The UI Automation layer needs the running app, so its proof is the spike's table and two full runs on this PC with nobody at the PC. First, p2c4 and p2c5 in full after T3: p2c5's steps 14 to 19, which failed only on OCR in session 8f, read PASS with the app unchanged, and p2c4's dialog-name check reads the dock title. The selector check is seen failing against a `STUB` that leaves the selector unpressed. Then the first `--all` run writes every hands-on golden as a NEW-VIEW candidate for the review chat and Dwayne's batch, and the run after the approval shows PASS where nothing changed.

**1024x728:** the scripts run on the real 1366 x 768 screen (the window must fit the real display); not applicable. **Runner:** not run there; the unit test runs. **Time:** none on the suite; the scripts should get faster with fewer OCR passes (p2c5's time before and after is printed). **Risks and stop rules:** the spike's three; a slow walk of a big tree (the search is scoped to the dock or dialog); a pywinauto that sends input by mistake (the layer is read-only by construction, and the unit test above holds it). **Fusion departures:** none.

- Session: harness C. Source: test-harness-plan.md, section 2, T3.

<a id="t3d"></a>

### T3D. T3 follow-up: the scripts' drift (decision 132)

132. (Q12) Session C3 carries two items: first p2c1 to p2c4's drift (the 14 failing steps of the first `--all` run, each fixed against today's app with the cause named per step, a failing check first where one can be written; Change Parameters reached by a way that works at 1366 px) and a second `python tools/handson_check.py --all` with nobody at the PC, which writes a one-line reading of each candidate view into REVIEW.md (decision 47's method, as the p2c5 reports of sessions 8c and 8f did) for p2c1 to p2c4; then T4. T5, B10 and B11 move to session C4. Decision 111's items and order are otherwise unchanged.

The 14 failing steps, as queue row Q12 lists them (the first `--all` run, 2026-10-30 09:35, at `11415ec`; `handson_out/all/REPORT.md`), verbatim: p2c1 steps 5, 8, 10 (a rectangle side and the DOF count, the camera's return within 4 to 8 px, Look At on re-edit); p2c2 steps 4 to 9 (a cascade from step 4's Horizontal/Vertical constraint); p2c3 steps 4, 5, 9 and p2c4 steps 4 and 15 (Change Parameters clicked at its probe rectangle while chunk 5's tools have pushed it past the 1366 px window's scrolled Sketch row; p2c5 scrolls the row with show_button, the older scripts never learned to).

- Session: harness C3. Source: decision 132 and queue row Q12 (`docs/decisions/queue.md`).
- Moved by decision 135: session C4 carries T3D alone (T4 and T5 in session C5, then B10 and B11). Amended by decision 136: p2c1 step 8's camera check takes the canvas height into account, and a toolbar row shorter after the first sketch than at launch is a product defect logged as an open known issue for chunk 6b's polish, not changed in T3D.

<a id="t4"></a>

### T4. The explore-pass kit

**`docs/testing/explore-pass.md`** is the chunk 5 pass's prompt (`docs/research/test-automation-plan.md`, section 7) turned into a template with bracketed blanks for the review chat: chunk, HEAD sha, run number and id, cap (50 for a chunk, 150 for a phase close-out, D4) and the tools in priority order, each with its share of the cap. It keeps the sections WHERE YOU RUN, READ FIRST, SCOPE, WHAT TO TRY, HOW TO WORK EFFICIENTLY, STOP RULES and OUTPUT, and the FINDINGS.md table (# | tool | exact numbered steps | expected, with its source or "no source" | seen | evidence file | kind: Crash, Wrong result, Undo-redo, UI text, Question), with its header (sha, run, screenshots used, minutes, tools covered and not). The chunk 5 lessons go in as rules:
- The approval prompt names the app "Python 3.12 (64-bit)": approve only that, with Allow for this session.
- 50 screenshots went in 11 minutes, hence the priority order and the shares.
- Values and expressions are typed through the clipboard (write it, then Ctrl+V).
- Numbers are read from the state dump (`JJCAD_STATE_DUMP`, T1) rather than from screenshots.
- Evidence is saved by the helper and never opened again.

**`tools/explore/evidence.py NN-short-name [--chunk p2c6]`** saves a screenshot of the JJ CAD window only (found by its process, with the driver's code) to `handson_out/<chunk>/explore/NN-short-name.png`. Beside it, it copies the current state dump as `NN-short-name.state.json`. It prints the two paths and one summary line from the dump (mode, tool, entity count, the degrees-of-freedom label), so the pass gets the numbers without opening the image. No product code.

**Files.** `docs/testing/explore-pass.md`, `tools/explore/evidence.py`, `tests/unit/test_explore_evidence.py`. **Tests and fail-first:** a name without its `NN-` number is refused, and the summary line is built from a saved dump; both seen failing against a stub that skips the check. **1024x728, runner:** not applicable; the unit test runs on the runner. **Time:** none. **Risks:** the helper capturing another window (it finds the window by the app's process id, the input guard's rule). **Fusion departures:** none.

- Session: harness C. Source: test-harness-plan.md, section 2, T4.

<a id="t5"></a>

### T5. The close-out

- **KB** (`docs/kb/UPDATE.md`'s routine):
  - 09 testing: the tiers, `tools/gate.py`, the goldens and their approval, the hands-on views and `--all`, the two CI jobs, reading two count lines with `findstr /C:`. Section 8's red-run paragraph is rewritten for decision 100 (it still quotes the old push rule).
  - 05 scripts: `gate.py`, `golden.py`, `hooks/push_gate.py`, `run_count.py`, `explore/evidence.py`, `handson_check.py --all`.
  - 04 plugin API: `state_dump`, API 1.11.
  - 01 architecture: `jjcad/core/state.py`.
  - New 07 part B entries, each with its index line: the golden capture (the spike's result), Qt under UI Automation (the spike's result), the push hook on Windows (the shell, the PowerShell matcher, fail-closed for pushes only), and testmon or the map (whichever B1 kept).
  - INDEX's "Last verified".
- **`CLAUDE.md`, the testing rule:**
  - "Golden images: a test run never overwrites an approved golden; candidates go to `golden_pending/`, the review chat checks them, Dwayne approves in a batch, `python tools/golden.py promote` moves them, and the commit says so."
  - "The local gate is `python tools/gate.py quick`, `full` or `screen`; the push hook enforces it."
  - The Commands table gains the gate, golden and `--all` rows.
  - Decision 100's line loses its "Until `tools/gate.py` exists" clause.
- **`STATUS.md`:**
  - The rules in force, with the verdict rule as Dwayne decides open point 4.
  - The `p2c4` known issue closed and moved verbatim.
  - The runs and the next step.
- **`docs/PHASE2-PLAN.md`:** the chunk 6 sessions table gains each build session's row (dates, items, commits, runs).
- **D8, decision 94: `tools/kb_gen.py --refs` learns the citation forms session 8f fixed by hand (82):**
  - several spans in one citation (`` `path:12-20, 31-40` ``, `` `path:12, 40` ``);
  - a span after a path (`` `path`:a-b ``, and "lines a-b" after a path in the same sentence);
  - test counts (a KB line naming a changed test file with "N tests" or "N passed").
  - It also fixes the two gaps the reading found: two changed files with one base name (`by_name` keeps only the last, `tools/kb_gen.py:949`), and the comment's "folder named earlier" that the code does not do (`:888-891`).
  - New: beside today's text of a cited line it prints REV's (`git show REV:path`), and "moved: now line M" when that text is found elsewhere, which makes the hand fixes mechanical.
  - Each new form gets a case in `tests/unit/test_kb_gen.py`, seen failing against today's regex.
- **`let_go`'s docstring:**
  - `jjcad/plugins/sketch/tools.py:350` reads "A release ends a grip's drag: True when one was held (the tool's own release then does nothing else)."
  - It is brought up to date with decisions 71 and 83 after reading the method: a press on a grip let go before passing the 3 px click slop is a click that picks.
  - Docstring only, `kb_gen` run.
- **B4, the session-start reading:**
  - Measured again at T5 (section 1 has today's 88,778 bytes).
  - The cuts to propose, each with what moves where, for Dwayne's decision:
    - INDEX's one-line verification history (line 6, 1,955 bytes) to `UPDATE.md`, keeping one line.
    - `CLAUDE.md`'s Next step paragraph cut to one line pointing to `STATUS.md`.
    - `STATUS.md`'s Redraw-fault known issue (lines 130 to 134, 6,342 bytes, mostly dump detail) to the chunk 5 archive, its stop rule kept in full.
    - `STATUS.md`'s five chunk summaries (lines 28 to 81, 9,944 bytes) to their archives, the table at the top kept.
    - `ROADMAP.md` read for the current phase only.
  - Nothing is cut in T5 without his decision.

**Tests:** `test_kb_gen.py`'s new cases (above). **1024x728, runner:** not applicable; the KB tests run on the runner. **Time:** a second or two more for the KB tests. **Fusion departures:** none.

- Session: harness C. Source: test-harness-plan.md, section 2, T5.

<a id="b10"></a>

### B10. Property tests and nightly runs.

**B10. Property tests and nightly runs.** A Hypothesis stateful test of the sketch editor (add entities, constraints and dimensions, the modify tools, undo, redo, save and reload) with invariants: the solve report consistent, undo restoring the exact parameters, the file round trip identical. A short profile in the suite, a deep profile nightly. A Desktop scheduled task (local, while the PC is awake and the app is open) runs nightly: the deep profile, the random-order test over many seeds, mutmut on the `jjcad/core` modules changed that day, the importer fuzz once the DXF and SVG importers exist; it takes the desktop lock for any window test and writes a summary to `docs/progress/log.md` and any defect to the decision queue. Hypothesis and mutmut pinned exactly.

- Session: harness C. Source: build-method.md, section 5, B10.

<a id="b11"></a>

### B11. The side stream.

**B11. The side stream.** `docs/streams.md` (each stream's name, branch, worktree folder `..\jjcad-<name>`, owned paths), `tools/stream.py new <name>` (the worktree, its own `.venv` from the same `pyproject.toml`, its own `TMP` and `.pytest_tmp`), an ownership hook (`PreToolUse` on edits, exec form) that blocks an edit outside the stream's owned paths when run in a stream worktree, and the merge rule: the side branch rebased on the main stream's branch and merged by the main builder at its own item boundary, `gate.py full` after the merge. The WHERE YOU RUN guard accepts the main checkout and the worktrees `docs/streams.md` registers, nothing else. Window tests in any worktree only under the desktop lock. First use: the Phase 2 close-out planning (Block C, docs only) beside chunk 6's DXF and SVG build.

- Session: harness C. Source: build-method.md, section 5, B11.

## 7. Additions by decisions 108 to 111

Recorded by harness build session A on 2026-10-29 (`docs/status/phase-2-chunk-6-decisions.md`, "Decisions 105 to 111"); the sections above are unchanged.

- **The method items B5 to B11 and T2's offscreen measurement** are specified in `docs/research/build-method.md`, section 5 (decision 109): B5 the desktop lock and the run lock, B6 the report verifier, the prompt linter and the commit hook, B7 the reviewer subagent and the item routine, B8 the item list, the progress log, the decision queue and the SPEC, B9 the static checks, B10 the property tests and the nightly runs, B11 the side stream; T2's spike also measures the offscreen route on about 20 window tests.
- **Every hook runs in exec form with `"onFailure": "block"`** (decision 108's correction to B2 and to open point 16): `command` is the `.venv`'s `python.exe` and `args` the script, so no shell (Git Bash or PowerShell) is involved, and section 2's shell-form example under B2 and its `"shell": "powershell"` fallback no longer apply; how `command` names the interpreter (an absolute path, or `${CLAUDE_PROJECT_DIR}`) is proved by the live test.
- **The session split** of section 3 (open point 8) is replaced by decision 111: A (B1, B2, B5, B3, B6), B (B7, B8, T1, T2, B9), C (T3, T4, T5, B10, B11), each closing with the `full` gate, its runs green and the verifier's pass.

## 8. The method v2 items (session M1; decisions 137 to 144, 151, 154 and 155)

Added by the method v2 session M1 on 2026-10-31. Each item's text is copied verbatim from its `ITEM` line in session M1's prompt (`docs/research/session-m1-prompt.md` in the Project, built by the planner chat from `docs/research/build-method-autonomy.md` section 6 with decisions 151, 154 and 155), which is the approved order: M-A, M-B, M-C, M-D, M-E, then chunk 6's DXF and SVG items. The reviewer reads these sections as it reads the sections above.

<a id="m-a"></a>

### M-A. CLAUDE.md under 200 lines and a rules folder

**ITEM M-A:** CLAUDE.md under 200 lines and a rules folder, with decision 151's four cuts. Outcome: CLAUDE.md holds only what a session cannot read from the repository: the commands, a marked INVARIANTS block (the ten invariants of build-method-autonomy.md section 3 (invariant 4 as decision 147 words it; invariant 6 worded "one main session in the folder; a side stream only in a worktree docs/streams.md registers, B11"), between the lines `<!-- invariants: changed only by Dwayne's decision -->` and `<!-- /invariants -->`), the working rules that are not already enforced by a hook or the gate, the decision 101 and 137 to 143 rules in short form, the KB rule, Dwayne's machine, the licensing notes, and pointers (ROADMAP.md, STATUS.md, the charter, build-method.md, build-method-autonomy.md, docs/streams.md). The stack table and the layout move out (pyproject.toml and the tree carry them; the charter keeps the stack as an invariant); CLAUDE.md's next-step paragraph becomes one line pointing at STATUS.md (decision 151). The UI and test standing rules move to `.claude/rules/ui-and-tests.md` with `paths:` for `tests/ui/**`, `jjcad/ui/**` and `jjcad/plugins/**`; the sketch rules of STATUS.md's "Rules in force" that are still live move to `.claude/rules/sketch.md` with `paths:` for `jjcad/core/sketch/**`, `jjcad/plugins/sketch/**` and `tests/ui/sketch/**`, STATUS.md keeping a pointer and the archives their text. Decision 151's other cuts: docs/kb/INDEX.md's verification history to docs/kb/UPDATE.md with one line kept; STATUS.md's five chunk summaries to their archives, the table at the top kept; ROADMAP.md read for the current phase only (the reading list says so). Audit the result yourself the way `/doctor prompt-audit` would: read CLAUDE.md, the rules files, the skill and the reviewer together, list every pair of instructions that contradict each other and every reference to a file, command or decision that no longer exists, and fix them. Evidence: the line count of CLAUDE.md under 200, the audit's list, and a test that fails when the INVARIANTS block's text differs from `docs/research/jjcad-charter.md`'s invariants section (section 8, decision 148).

- Session: M1 (Fable 5.1, decision 143). Source: session M1's prompt, BUILD ITEMS.

<a id="m-b"></a>

### M-B. The M-entries and the invariants guard

**ITEM M-B:** the M-entries and the invariants guard. Outcome: `tools/verify_report.py` gains a check that no commit of the session changed the INVARIANTS block of CLAUDE.md, `docs/research/jjcad-charter.md`, or removed a hook from `.claude/settings.json`, unless the commit message names a decision number; and a check that the report's "Method changes" section names every M-entry the session's commits added to the decisions file (and that each M-entry has its five parts). `tools/items.py` gains `method <text>` to append an M-entry with the date, the session and the commit. Headless tests, each seen failing against a stub.

- Session: M1 (Fable 5.1, decision 143). Source: session M1's prompt, BUILD ITEMS.

<a id="m-c"></a>

### M-C. The prompt template and the short hand-off

**ITEM M-C:** the prompt template and the short hand-off. Outcome: `tools/make_prompt.py` writes the next session's prompt from `docs/prompt-template.md` (the WHERE YOU RUN guard with its five commands, `tools/stream.py where` among them; the setup of decision 140; the standing rules in short form naming decisions 100 and 101 and 137 to 143; the END line), the header from git and `gh` (the branch tip and its run, read, never counted), the BUILD ITEMS from `items.json` (the next items in SPEC order with status todo, five at most, each with its SPEC section's text), the DECISIONS line from the decisions file's last number, and the hand-off's open points from `docs/progress/handoff.md`. A session's hand-off writes `docs/progress/handoff.md` only: the state in ten lines or fewer, the items left, the open points for Dwayne, the minors it decided, the M-entries. `tools/lint_prompt.py` lints the generated prompt; its check for decisions 100 and 101 in the STANDING RULES stays; a check that the prompt is under 1,200 words is added. `docs/research/next-session-prompt.md` becomes the generated file. Tests: the generator against recorded git and gh output; a planted sixth item refused; a hand-off note with a placeholder refused.

- Session: M1 (Fable 5.1, decision 143). Source: session M1's prompt, BUILD ITEMS.

<a id="m-d"></a>

### M-D. The reviewer at one round

**ITEM M-D:** the reviewer at one round. Outcome: `.claude/agents/reviewer.md` reports blockers and majors as findings and minors as a short "Notes" list the builder decides; it is called once per item, and once more only on a blocker's fix; `.claude/skills/item-done/SKILL.md` says so (decision 138) and drops the three-round loop, the step-0 minor fixes and the queue path for reviewer leftovers; `docs/decisions/queue.md`'s header states decision 139's threshold. Proof: the reviewer given `fb87a44` with its fix stubbed out still flags the missing behaviour as a blocker or major; given a docs-only diff it returns no findings and no notes beyond "docs only".

- Session: M1 (Fable 5.1, decision 143). Source: session M1's prompt, BUILD ITEMS.

<a id="m-e"></a>

### M-E. The session brief

**ITEM M-E:** the session brief. Outcome: a SessionStart hook (exec form, `.venv`'s python, `tools/session_brief.py`) that returns as `additionalContext` the state a session otherwise reads from STATUS.md: the branch and HEAD subject, ahead or behind origin, `tools/stream.py where`'s line, the latest gate record for HEAD (level, result, count), the items by status from `items.json`, the open queue rows, whether `.gate/run.lock` is held and by whom, the nights not yet folded from `.gate/nightly/nights.jsonl`, and the first lines of `docs/progress/handoff.md`; written as plain factual statements. It never blocks and exits 0 on any error with one line saying what it could not read. Headless tests with a temporary repository. Then `docs/research/build-method.md` gets a section 8 "Amended 30 Oct 2026 (decisions 137 to 144)" pointing at build-method-autonomy.md, and the KB describes the new tools (`python tools/kb_gen.py` as usual).

- Session: M1 (Fable 5.1, decision 143). Source: session M1's prompt, BUILD ITEMS.

## 9. The DXF and SVG items (decisions 157 to 163)

Added by the planner chat on 2026-10-31 (decision 157). Each item's text is copied verbatim from section 3 of [chunk-6-dxf-svg-spec.md](../research/chunk-6-dxf-svg-spec.md), the build order Dwayne approved as decision 158: X1 to X5 in session M3, X6 to X10 in session M4. That document's section 1 holds the Autodesk sources checked on 2026-10-31, section 4 the Confirm rows (decision 163), section 5 the labelled departures and additions, and section 6 decisions 158 to 163, which the next session's step 0 records in [phase-2-chunk-6-decisions.md](../status/phase-2-chunk-6-decisions.md). The reviewer reads these sections as it reads the sections above, with that document and [fusion-dxf-svg-reference.md](../research/fusion-dxf-svg-reference.md) as the Fusion reference.

<a id="x1"></a>

### X1. Imported geometry diagnosed per connected piece (decision 104)

**ITEM X1:** imported geometry diagnosed per connected piece (decision 104), spike first. Outcome: a spike measures solve and diagnose time on sketches of 400, 2,000 and 8,000 imported segments (fixed and free, one piece and many); then each independent connected piece is solved and diagnosed on its own, its limits set from the spike's figures, timed on both renderer tiers.

- Today the diagnose cost grows about cubically (150 ms at 400 dimensioned segments, decision 104). A large DXF is many pieces (outline, holes, text), so a piece-by-piece diagnosis keeps an import responsive.
- The spike's figures and the limits chosen go into the item's S-entry; whether the split also lifts departure 43's pattern cap stays a Phase 2.5 item (decision 104, with decision 38).
- Fixed geometry (X3) has no freedom, so the spike also measures the cost once the user unfixes a piece.

- Session: M3 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x2"></a>

### X2. The document unit (backlog P23)

**ITEM X2:** the document unit (backlog P23, Dwayne's decision of 2026-10-23). Outcome: the Browser's Document Settings › Units sets the document's display unit (mm or in) as Fusion's does; undoable, saved with the document, every value box and dimension shown in it; the default for Export DXF's units and for a unitless import.

- The model already carries it (`Document.display_unit`, saved in the settings); today the Browser shows "Units: mm" only.
- Fusion: the design's units are the default for Export DXF ("The design's active unit type is the default for the exported DXF." [A8]) and for a DXF without units [A5].

- Session: M3 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x3"></a>

### X3. DXF reading

**ITEM X3:** DXF reading (headless). Outcome: `ezdxf`, pinned exactly (decision 159), reads lines, arcs, circles, ellipses, splines, points and polylines with bulges into sketch geometry as Fusion's Insert DXF does: 3D ignored, blocks exploded, `$INSUNITS` scaled, layers kept, unknown entities counted, a malformed file a plain message.

- Geometry arrives fixed, as Autodesk's overview says ("a fixed sketch objects" [A1]); ends that meet within 0.000001 mm are joined by badge-less coincidents, the rule P18 used for exploded text; others stay free (Confirm rows DX2, DX3; decision 163).
- Text and MTEXT, dimensions and hatches: skipped and counted (decision 160). The count in a plain-English message is a JJ CAD addition (Fusion documents no message).
- Blocks (INSERT) exploded with their insertion point, scale and rotation: the proven leader's (AutoCAD's explode), DX4.
- Splines arrive as fit or control splines fixed; Control Point Frame editing waits for backlog P7 (G7).
- Committed test files under `tests/data/`, hand-written like `inch_box.step`: an AutoCAD-style R12 DXF, an inch DXF, a DXF with no units, one with a block, one malformed. Each imports with the expected entity counts.
- Parsing is pure Python in-process (architecture rule 10's subprocess is for OCCT's checker); a malformed file is caught and named in one sentence.

- Session: M3 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x4"></a>

### X4. Insert DXF

**ITEM X4:** Insert DXF. Outcome: Insert › Insert DXF on the Sketch tab opens Fusion's dialog (file, plane or active sketch, Insert Mode, Units with the missing-units warning, X and Y Distance, the layer list), places the DXF origin at the sketch origin and fits the view; Open accepts `.dxf`.

- Fusion's fields and words [A2] [A3] [A5]: Single Sketch puts the ticked layers into one sketch (the active one when a sketch is active); One Sketch per Layer makes a sketch per layer named after it; with no sketch active the user picks a plane or planar face (G3, G4).
- Insert Mode's default: Single Sketch (Confirm row DX1). No rotation field (DX8). Zoom to fit after OK (G6).
- Open of a `.dxf` makes a new document with one sketch on XY (DX1's second half).
- The dialog fits 1366 x 768 (decisions 43, 62); the controls are found by name (T3).

- Session: M3 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x5"></a>

### X5. Export DXF

**ITEM X5:** Export DXF. Outcome: the Browser's right-click Export DXF on a sketch (Fusion's route) and File › Export DXF open Fusion's dialog (Unit, Points, Projected, Construction) plus a version choice, R2010 or R12 (a JJ CAD addition); the export re-imports within 0.000001 mm.

- Fusion [A8] [A9]: the Unit defaults to the document's (X2); the three check boxes start ticked (API defaults; DX10). Projected geometry is Phase 4, so its box is shown and inert until then.
- JJ CAD additions, labelled: File › Export DXF on the app bar (Fusion's File › Export is the 3D model); the version choice (Inventor offers versions); construction geometry on its own layer; polyline chains as LWPOLYLINE (DX13).
- R2010 writes `$INSUNITS`. R12 cannot hold `$INSUNITS`, ELLIPSE, SPLINE or LWPOLYLINE: it writes ellipses and splines as polylines at 0.1 mm, Fusion's own flat-pattern tolerance ("Defaults to 0.01 cm." [A11]), and the dialog says R12 carries no units.
- Sketch text written as letter outlines (D3, 2026-10-27).
- Tests: the round trip of the bracket, the card holder, a slot, a spline, a polygon and text within 0.000001 mm (ROADMAP's criterion), both versions.

- Session: M3 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x6"></a>

### X6. SVG reading

**ITEM X6:** SVG reading (headless, our own parser). Outcome: paths (M L H V C S Q T A Z, absolute and relative), rect, circle, ellipse, line, polyline, polygon, groups and `use` with every transform, the `width`/`height` units and the viewBox (decision 162), Y flipped; text and unknown elements skipped and counted; a malformed file a plain message.

- The W3C rules (SVG 1.1 coordinates and paths; CSS's 96 px to the inch) are the proven leader's; Inkscape writes `matrix(...)` transforms and S and T path commands, which PHASE2-PLAN's list missed.
- Stroke, fill and style ignored: geometry only (DX18). Text skipped with its count (decision 161, a labelled departure: one 2024 user report has Fusion importing it as text).
- Arcs (A) become sketch arcs or elliptical arcs, cubic and quadratic Béziers become splines, fixed as in X3.
- Committed test files: an Inkscape SVG in mm, a pixel SVG, one with nested transforms and `use`, one malformed.

- Session: M4 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x7"></a>

### X7. Insert SVG

**ITEM X7:** Insert SVG. Outcome: Insert › Insert SVG opens Fusion's dialog (X and Y Distance, Z Angle, Horizontal and Vertical Flip, Scale) with the on-canvas manipulator, centres the geometry on the sketch origin, signs as Autodesk's help gives them, and fits the view; Open accepts `.svg`.

- Fusion [A6] [A7]: "the image geometry is centered on the sketch origin"; Y Distance positive below; Z Angle positive clockwise; flips about the geometry's bounding-box centre (DX15, DX21); Scale applies once, default 1 (DX19).
- The manipulator moves, rotates and scales before OK, giving the same result as typed values (G5, D2 of 2026-10-27).
- Open of an `.svg` (a new document, sketch on XY) is a JJ CAD addition (DX22).

- Session: M4 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x8"></a>

### X8. Export SVG

**ITEM X8:** Export SVG (a JJ CAD addition; Fusion has none). Outcome: File › Export SVG writes a sketch as paths with arc commands, millimetre user units, a viewBox and 6 decimals; it re-imports within 0.001 mm and opens at its true size in a browser.

- The proven leader's rules (W3C, Inkscape): `width` and `height` in mm with a viewBox in mm user units; Y flipped back.
- Construction geometry left out unless asked; text as letter outlines, as in X5.

- Session: M4 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x9"></a>

### X9. The Phase 2 gate

**ITEM X9:** the Phase 2 gate. Outcome: the acceptance test draws and fully dimensions the bracket in the window and asserts "Fully constrained", the padlock and the solve time; `tools/handson/p2c6.py` runs PHASE2-PLAN's six hands-on steps (bracket, DXF round trip, card holder, SVG, save and reopen) with its goldens for Dwayne's batch.

- The acceptance test drives the window as the UI tests do (no real pointer: invariant 4); the script drives real input under the input guard (invariant 7), its views read by eye (decision 47) through T3's harness.
- The solve time: a fully constrained sketch in under 50 ms (ROADMAP's pass criterion), on both renderer tiers.

- Session: M4 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x11"></a>

### X11. A half-turn arc's profile

**ITEM X11:** a half-turn arc's profile (decision 170). Outcome: a closed loop holding an arc of a half turn (the card holder's tangent-arc notch, a slot's ends), drawn either way round, gives a profile face that follows the drawn arc, never the other half of its circle; the root cause stated, a test seen failing first on the card holder's outline, slots and both arc directions covered; p2c6's three notch views retaken.

170. (The notch's profile, the planner chat's reading of p2c6's views) The card holder's thumb notch is drawn right, but its profile fills a full circle where the notch is cut out, as if the face took the other half of the half-turn arc (`step_04_drawn`, `step_04_constrained`, `step_06_reopened`: profile grey inside the circle above the arc's ends, background beside it). A defect, fixed before the close-out as item X11. p2c6's other eight views are approved: `step_01_drawn`, `step_01_constrained`, `step_02_wider`, `step_03_export_dialog`, `step_03_insert_dialog`, `step_03_inserted`, `step_03_round_trip`, `step_06_new`; the three notch views are retaken after the fix for the planner chat's reading.

- Session: M8 (Opus 5.5 at xhigh, decision 143). Source: build session M8's prompt (2026-11-02) and decision 170.

<a id="x10"></a>

### X10. Chunk 6's close-out

**ITEM X10:** chunk 6's close-out. Outcome: every chunk's hands-on script re-run (`handson_check.py --all`), the chunk 6 explore pass, the open NEEDS-HUMAN rows of chunks 1 to 6 listed, the KB's UPDATE.md pass, STATUS.md's close-out, and Dwayne's short hands-on checklist; the merge waits for his word.

- The explore pass (T4's kit) on the new tools within its 50-screenshot cap; findings to the planner chat.
- Chunk 6b's list (backlog P1 to P30 rows placed there) and Block C (the `closeout` side stream) are not this item's.

- Session: M4 (Opus 5.5 at xhigh, decision 143). Source: `docs/research/chunk-6-dxf-svg-spec.md` section 3.

<a id="x12"></a>

### X12. Every reader of an arc reads it as drawn

**ITEM X12:** every reader of an arc reads it as drawn (decision 174, S148). Outcome: Trim, Break, Extend and Fillet, and every other module that reads an arc's start and end angles (a grep lists about twenty: hit-testing, dimensions, badges, Offset, Mirror, the patterns, Scale, Move/Copy, the solver backend, the exports), give the same result on an arc turning right (a negative sweep, as the tangent-arc tools keep it) as on its counter-clockwise twin; moving an arc's end never flips it the long way round; the root cause stated, tests seen failing first on arcs drawn both ways, `Arc.span` the one reading, no change to saved files; one step added to Dwayne's checklist (`docs/status/phase-2-chunk-6-checklist.md`), its step 8 marked answered by decision 173.

174. (The modify tools on an arc of negative sweep, S148) Fixed before the phase-close explore pass, as item X12 in session M9.

- Session: M9 (Opus 5.5 at xhigh, decision 143). Source: build session M9's prompt (2026-11-02) and decision 174.

<a id="x13"></a>

### X13. Fillet

**ITEM X13:** Fillet (findings 1, 10). Outcome: a radius too large for the picked corner is refused with the pair kept (decision 77(a)), never built on a neighbouring wedge, on an arc either way round; the refusal for two lines that do not meet names the end it means.

175. (The phase-close explore pass E1's findings) Its defects are fixed before chunk 6 merges, as items X13 to X17 (findings 1 to 9, 13, 14 and 10's wording in `handson_out\p2c6\explore\FINDINGS.md`), in session M10 and, if needed, M11.
177. (Findings 10, 11, 12, 15) Kept as built and recorded as Confirm rows: Fillet refuses two lines that do not meet rather than lengthening them; a cancelled insert's sketch name stays used; an offset copy keeps its length when its source is extended. Picking an origin plane in the Browser for Create Sketch is backlog row P34, research first, chunk 6b. The planner chat asks the research assistant; the merge does not wait.

The explore pass's rows this item answers, verbatim from `handson_out\p2c6\explore\FINDINGS.md` (git-ignored):

| # | Area | Steps | Expected | Seen | Evidence | Kind |
|---|---|---|---|---|---|---|
| 1 | Arcs turning right: Fillet (arc and line) | 1. New document, Create Sketch, XY. 2. L: (-29.7, 9.9) to (10.1, 9.9), then press-drag from the end a tangent arc turning right to (24.9, -5.0) (A1: centre (10.1, -5.0), R 14.86, 90 to 0 deg clockwise). 3. L: a vertical line at x = 20.04 from y 14.9 to -20.0. 4. T on A1 beyond the crossing (A1 to 48 deg); EX on A1's end (A1 on to -48 deg, ending on the line at (20.04, -16.01)). 5. F: click A1 at -40 deg, click the line at y = -12 (between the corner and the upper crossing), type 3, Enter. | Refused as a radius too large for the corner, the pair kept (KB 06-user-manual-b 7.12 step 4 and Common mistakes; decision 77(a)): no R3 arc fits the picked wedge (its centre would have to lie 11.86 from A1's centre and 3 from the line, which is 12.95 away). With R 0.5, which fits, the fillet is right (centre (20.536, -14.825), smooth). | "Filleted this arc and this line with a 3 mm radius": A3 centre (23.036, -17.275) R3 touches A1 from outside and the line below the corner, while the line keeps its upper part, now ending at y -17.275, past the corner at -16.01: the line runs down into the fillet's end and the fillet turns back up, a cusp. The mirror image with an arc turning left (Center Point Arc, centre (-29.679, 4.947), R 14.67, -90 to 47.8 deg, vertical line x = -19.829, F at 30 deg and y = 5, 3 mm) does the same: A4 centre (-16.829, 17.074), the line kept up to 17.074 past the corner at 15.8. Not the arc's direction. | `01-fillet-arc-right-cusp`, `11-fillet-arc-left-same-cusp` | Wrong result |
| 10 | Decision 81: Fillet on two lines that do not meet | 1. Inch document: a vertical line at x = -46.16 (y 26.65 to -44.76) and a line at y = -30 from x 23.156 to 73.956. 2. F: the vertical line at y -35, the other at x 27.8; type 5 (5 in), Enter; then 5 mm, Enter. | No source in the repository on whether Fusion's Fillet lengthens a line to reach the fillet (reference 6.1 silent). The refusal, if kept, should name the end involved. | Both radii refused: "The fillet does not fit on the line: it would reach past its far end". The tangent point on the second line would lie before its near end (x -41.16 against its start at 23.156), not past its far end. | `06-fillet-lines-not-meeting-far-end` | Question |

- Session: M10 (Opus 5.5 at xhigh, decision 143). Source: build session M10's prompt (2026-11-02), decision 175 and the explore pass's findings 1 and 10.

<a id="x14"></a>

### X14. Break

**ITEM X14:** Break (findings 2, 3). Outcome: curves that only touch (tangent within the crossings' tolerance) are not cut there, either arc direction; the message names every constraint the split removes, a Symmetric included (decision 77(e)).

175. (The phase-close explore pass E1's findings) Its defects are fixed before chunk 6 merges, as items X13 to X17 (findings 1 to 9, 13, 14 and 10's wording in `handson_out\p2c6\explore\FINDINGS.md`), in session M10 and, if needed, M11.

The explore pass's rows this item answers, verbatim from `handson_out\p2c6\explore\FINDINGS.md` (git-ignored):

| # | Area | Steps | Expected | Seen | Evidence | Kind |
|---|---|---|---|---|---|---|
| 2 | Arcs turning right: Break at a tangent touch | 1. Finding 1's sketch undone to L1 and A1. 2. Drag A1's end clockwise past a half turn (A1 to -204 deg); D on A1, 12 (A1 R12, centre (10.146, -4.914), start (10.146, 7.086) on L1's end). 3. Select A1, MI, pick L1, Enter (A3 = A1 mirrored about L1; the two circles touch at A1's start). 4. Select A1, ARP, Center Point the origin, Quantity 3, OK. 5. BR, click A1 at its bottom. 6. BR, click A3 at its left. | Break cuts only where another curve is drawn across (KB 7.11 Common mistakes; decision 7). A3 only touches A1, at A1's own start, so nothing is cut there. | Step 5: "Broke this arc into 3 pieces": the first piece A1 runs from (10.146, 7.086) to (10.438, 7.082), a 1.4 deg sliver 0.29 mm long, cut at a point 0.0076 mm off A3's circle; the cut at -140.3 deg (the crossing with A5) is right. Step 6 cuts A3 the same way, dump line: `A9 arc normal {'center': [10.146, 19.086], 'end': [10.146, 7.086], 'start': [10.441, 7.09]}`. A near-tangent touch is taken for a crossing, on both arc directions. | `02-break-tangent-sliver` (step 5); the A9 dump line above (step 6) | Wrong result |
| 3 | Arcs turning right: Break's message | Finding 2, step 5. | The status bar names what the split removed (decision 77(e) names the dimension; Fillet names the Symmetries it removes, decision 78). | "Broke this arc into 3 pieces; removed the Offset constraint between the first line and its offset copy, d3 (2 mm) and the Pattern constraint (circular) tying 2 copies to the first arc". The Symmetric constraint mirroring A1 to A3 was removed too (constraints after: horizontal, 4 coincident, tangent) and is not named. | `02-break-tangent-sliver` | UI text |

- Session: M10 (Opus 5.5 at xhigh, decision 143). Source: build session M10's prompt (2026-11-02), decision 175 and the explore pass's findings 2 and 3.

<a id="x15"></a>

### X15. Held geometry

**ITEM X15:** held geometry (findings 4, 7). Outcome: Scale keeps a free outside line's joint whatever else ties that line, an Offset source included (KB 7.16); Move/Copy held by a constraint moves the selection whole as far as allowed or not at all, never stretching it (KB 7.17), the message's figures the selection's.

175. (The phase-close explore pass E1's findings) Its defects are fixed before chunk 6 merges, as items X13 to X17 (findings 1 to 9, 13, 14 and 10's wording in `handson_out\p2c6\explore\FINDINGS.md`), in session M10 and, if needed, M11.

The explore pass's rows this item answers, verbatim from `handson_out\p2c6\explore\FINDINGS.md` (git-ignored):

| # | Area | Steps | Expected | Seen | Evidence | Kind |
|---|---|---|---|---|---|---|
| 4 | Arcs turning right: Scale of an Offset source | 1. A sketch with L1 and the tangent arc A1 (clockwise, R12) joined at L1's end, the chain offset 2 mm (O; copies L2, A2, d3), A1 mirrored about L1 and the seed of a circular pattern (finding 2 before its Break). 2. Select A1 alone, SC, Point the sketch origin, Scale Factor 0.5, OK. | KB 7.16 Common mistakes: a joint from a selected corner "to a free outside line it is kept and that line's end follows". L1 is free. | "Scaled this arc by 0.5 about the sketch origin; rescaled d4 (6 mm); removed the Coincident constraint joining the first line's end to this arc's start, the Offset constraint ... and d3 (2 mm)": L1, still tangent, now ends at (10.142, 3.543), 5 mm past A1's start (5.073, 3.543). With the offset copies deleted first, the same Scale keeps the joint, dump lines: message "Scaled this arc by 0.5 about the sketch origin; rescaled d4 (6 mm)", `L1 ... 'end': [5.073, 3.543]`, `K2 coincident ['L1.end', 'A1.start']`. The joint goes only when the line is also an Offset source. | `03-scale-drops-free-line-joint`; the comparison's dump lines above | Wrong result |
| 7 | Decision 81: Move/Copy on dimensioned geometry | 1. In an inch document, L by typed points -45mm,40mm and @20mm,0 (a line with no constraints of its own). 2. D: the sketch origin, the line's start, place, Esc (d4, a vertical 40.0 mm). 3. Select the line, M, Y Distance 10 mm, OK. | KB 7.17 step 4: a move held by a constraint slides the selection "as far as the joint ... allows", whole; here d4 fixes the start's height, so the line cannot move along Y at all (U40, U65 UNCONFIRMED). | "Moved this line as far as its constraints allow: 0 in along X and 0.1969 in along Y; asked for 0 in along X and 0.3937 in along Y": the start stayed at (-45, 40), the end went to (-25, 50); the line turned and grew from 20 to 22.36 mm; the figures given are its midpoint's. Also on a 50.8 mm line held by a dimension from the origin to its start (X Distance 10 mm): the end moved 10 mm, the start (1.04, 0.84), the line grew to 59.76 mm. | `07-move-held-short-stretches-line`, `08-move-held-short-clean-line` | Wrong result |

- Session: M10 (Opus 5.5 at xhigh, decision 143). Source: build session M10's prompt (2026-11-02), decision 175 and the explore pass's findings 4 and 7.

<a id="x16"></a>

### X16. Imports and dimensions

**ITEM X16:** imports and dimensions (findings 5, 6, 14). Outcome: a fixed ellipse arc leaves no freedom, so an inserted DXF or SVG holding one reads Fully constrained (DX2); decision 176 for Delete and every tool that removes a dimension, and on opening a file that names a missing one; Enter on an untouched new dimension keeps the measured value, as Esc does (S120).

175. (The phase-close explore pass E1's findings) Its defects are fixed before chunk 6 merges, as items X13 to X17 (findings 1 to 9, 13, 14 and 10's wording in `handson_out\p2c6\explore\FINDINGS.md`), in session M10 and, if needed, M11.
176. (Finding 6) When a dimension another expression names is removed, by Delete or by a tool, the dependent expression becomes its value (the geometry unchanged) and the message names it; a Confirm row (no Autodesk source).

The explore pass's rows this item answers, verbatim from `handson_out\p2c6\explore\FINDINGS.md` (git-ignored):

| # | Area | Steps | Expected | Seen | Evidence | Kind |
|---|---|---|---|---|---|---|
| 5 | Insert DXF and SVG: a fixed ellipse arc | 1. New document. Insert DXF (Solid tab), click XY, `tests\data\no_units.dxf`, Units in, X 5, Y -5, OK. 2. Right-click Sketch2, Edit Sketch. 3. Select the ellipse arc, Del. 4. File > Open `tests\data\nested.svg`, Edit Sketch1. | KB 06-user-manual-b section 12: an inserted drawing arrives fixed, "so the sketch reads Fully constrained" (DX2); p2c6 step 3's bracket does. | Step 2: six curves each with a Fix, all six marked constrained by the probe, yet "Sketch2: 1 degree of freedom" (dof 1, not fully constrained). Step 3: dof 0, Fully constrained. Step 4 (one ellipse, one ellipse arc, ten curves, all fixed): "Sketch1: 1 degree of freedom". A fixed ellipse arc keeps one freedom. | `04-dxf-fixed-insert-one-dof`, `12-svg-open-fixed-ellipse-arc-one-dof` | Wrong result |
| 6 | Decision 81: a referenced dimension removed | 1. A sketch; L by typed points (40, -30), @25.4,0; D on it, Enter (d1 = 25.4). 2. Change Active Units to Inch; double-click d1, 2, Enter (50.8 mm). 3. O on the line, Offset position `d1`, right-click, OK (copy L12, d2 = `d1`). 4. A line at x = 90 mm; EX on the first line's right end. 5. Ctrl+Z; select d1, Del. 6. Finish Sketch, save, Ctrl+N, open the file, Edit Sketch3. | No source on Fusion's handling. In JJ CAD's own terms an expression may only name an existing parameter or dimension (the boxes refuse "abc is not a parameter or dimension name"); Scale refuses to touch an expression-driven dimension (KB 7.16 step 4). Either the removal is refused, or the dependent expression is resolved and the message names it. | Step 4: "Extended this line to the 13th line; removed d1 (2 in)"; d2 keeps the expression `d1` and its old value 50.8 with no word. Step 5: the same, no message. Step 6: the file opens with d2 still `d1`, drawn "fx: 2". | `05-extend-removes-referenced-dimension` | Wrong result |
| 14 | Units: Enter on a new dimension in an inch design | 1. Inch document, a line from (23.156, -30). 2. D: the sketch origin, the line's start, place, Enter. | S119, S120: a length the app writes in an inch design keeps its millimetres (`40.0 mm`, which Esc gives: d4 `40.0 mm` in finding 7); U27. | Enter writes the box's rounded inch text: d3 expression `1.492`, value 37.8968 against the measured 37.897 (the geometry moves; at 3 decimals of an inch, up to 0.0127 mm). | `07-move-held-short-stretches-line` (d3 in its dump), `08-move-held-short-clean-line` (d4) | Question |

- Session: M10 (Opus 5.5 at xhigh, decision 143). Source: build session M10's prompt (2026-11-02), decision 175 and the explore pass's findings 5, 6 and 14.

<a id="x17"></a>

### X17. Dialogs and Parameters

**ITEM X17:** dialogs and Parameters (findings 8, 9, 13). Outcome: Esc closes Change Active Units, Export DXF and Export SVG, changing nothing; Ctrl+Z during Insert SVG's preview leaves no redo step that brings back an empty sketch (DX23); Change Parameters shows each Value in its row's Unit (Autodesk: Unit "Displays the unit type", Value "Displays the calculated value based on the expression").

175. (The phase-close explore pass E1's findings) Its defects are fixed before chunk 6 merges, as items X13 to X17 (findings 1 to 9, 13, 14 and 10's wording in `handson_out\p2c6\explore\FINDINGS.md`), in session M10 and, if needed, M11.

The explore pass's rows this item answers, verbatim from `handson_out\p2c6\explore\FINDINGS.md` (git-ignored):

| # | Area | Steps | Expected | Seen | Evidence | Kind |
|---|---|---|---|---|---|---|
| 8 | Across the phase: Esc on three dialogs | 1. S, `units`, Enter; Unit Type Inch; Esc; click the canvas, Esc (in a sketch, then with no sketch open). 2. Export DXF on the application bar; Esc; click inside the dialog, Esc. 3. Export SVG; Esc. | KB 06-user-manual-b 12.1 Common mistakes: "Cancel, Esc or the panel's x close the dialog and change nothing" (`document_settings.py:89-93` handles Esc); FUSION-REFERENCE section 11 (Esc ends the command). Insert DXF and Insert SVG do close on Esc. | Each dialog stays open after every Esc (Change Active Units still showing Inch); nothing is changed (unit mm); Cancel and the panel's x close them. | `13-units-dialog-esc-in-sketch-stays-open`, `14-export-dxf-esc-stays-open` | Wrong result |
| 9 | Insert SVG: Ctrl+Z during the preview | 1. No sketch open: Insert SVG (Solid tab), `tests\data\insert_flag.svg`, click XY (preview sketch Sketch2; undo "Add Sketch2"). 2. Ctrl+Z ("Sketch2 was undone, so the sketch was closed"; the dialog closes). 3. Ctrl+Y. | KB 06-user-manual-b 12.3: Cancel, Esc, the panel's close, another dialog "or a step taken while the dialog is open" leave no sketch and no step (DX23, decision 169). | After step 2 the redo list holds "Add Sketch2"; Ctrl+Y brings back an empty Sketch2 nobody made (features Sketch1, Sketch2; undo "Add Sketch2"). | `15-svg-preview-undo-redo-empty-sketch` | Undo-redo |
| 13 | Units: Change Parameters in inches | 1. A millimetre document: Change Parameters, Add, `w`, Tab, `25`, Enter. 2. Change Active Units to Inch. | No source (reference 10.4 covers display units, not the table's columns). | The row reads Unit `mm`, Expression `25 mm`, Value `0.9843 in`: the Unit column and the Value disagree. | `16-parameters-unit-mm-value-in` | Question |

- Session: M10 (Opus 5.5 at xhigh, decision 143). Source: build session M10's prompt (2026-11-02), decision 175 and the explore pass's findings 8, 9 and 13.

<a id="x18"></a>

### X18. Chunk 6's checklist by script

**ITEM X18:** chunk 6's checklist by script (decision 180). Outcome: every checklist step but 8 runs as a step of `tools/handson/p2c6.py` (an existing step reused where it already does the same; the checklist names each step's script step), its "Expected" lines the step's expected views and state checks; `p2c6` run whole by real input (`--steps` for a re-run), every view read by eye into `seen.json` and finalized, REPORT.md reading PASS for every step; new and changed views promoted under decision 183. A FAIL that is the app's: root cause, a failing test and the fix as its own item (X19 on), and no merge until it passes. A FAIL that is the script's: fix the script and re-run that step.

180. (Chunk 6's hands-on checklist) Run by Claude Code, not Dwayne: every step of `docs/status/phase-2-chunk-6-checklist.md` but step 8 (the golden batch, approved by decision 173) becomes a step of `tools/handson/p2c6.py`, run by real input under the input guard and the desktop lock, every view read by eye (decision 47). Step 14's question on Fusion (U78) is the research assistant's, not a step.
182. (The merge) The session that runs the checklist merges: every step PASS and its hand-off commit's run green, then a fast-forward of the chunk branch into `main`, pushed by sha, `main`'s run green; any FAIL, no merge, and the defect becomes an item. The planner chat verifies afterwards. Amends decision 49 and the charter's section 6 (Dwayne's row: merges run under decision 182).
183. (New and changed views of a checklist script) The session promotes each view its reading passes (`python tools/golden.py promote --handson`), naming the cause of each changed one, and lists them in its report; the planner chat checks each afterwards and puts a doubtful one to Dwayne. CLAUDE.md's Goldens rule says so.

- Session: M12 (Opus 5.5 at xhigh, decision 143). Source: build session M12's prompt (the planner chat, 2026-11-03) and decisions 180, 182 and 183.

<a id="x19"></a>

### X19. Insert SVG's dialog keeps its rows in view

**ITEM X19:** Insert SVG's dialog keeps its rows in view when its plane pick opens the Sketch Palette (X18's FAIL that is the app's: p2c6 step 11, the checklist's step 5). Outcome: with no sketch active, Insert SVG's plane pick enters the sketch it makes and the Sketch Palette shows beside the open dialog; the dialog then keeps every row, OK and Cancel in view with no scroll bar at 1366 x 768 and 1024 x 728 (decision 43: the palette down to its title bar only when the column cannot hold both); the root cause stated, a test seen failing first, no merge until it passes.

The run's evidence, from X18's text: "A FAIL that is the app's: root cause, a failing test and the fix as its own item (X19 on), and no merge until it passes." In the first real run (2026-11-03) `step_11_preview` showed the Insert SVG dialog four rows tall with a scroll bar beside the expanded Sketch Palette, Horizontal Flip out of view; the ui-and-tests rule makes a dialog that must be scrolled in the Command panel a FAIL of its step. Step 20's `step_20_svg_preview` showed the same.

- Session: M12 (Opus 5.5 at xhigh, decision 143). Source: X18's text and its first real run (`handson_out/p2c6/step_11_preview.png`, git-ignored).

<a id="x20"></a>

### X20. Break cuts where a line ends on the circle it touches

**ITEM X20:** Break cuts where a curve ends on the broken curve within a touch (X18's FAIL that is the app's: p2c6 step 16, the checklist's step 11). Outcome: a line drawn from a point on a circle (its start held there by a Coincident) and tangent to it within a fraction of a micron, as real clicks draw it, is a junction: Break cuts the circle there, so the checklist's step 11 reads "Broke this circle into 3 pieces", as the exact tangent geometry does (X14's review rule: a curve that ends there, tangent or not, meets it as at any junction); a curve that only touches and runs on is still not cut; the root cause stated, a test seen failing first on the drawn geometry, no merge until it passes.

The run's evidence: p2c6 step 16 read "Broke this circle into 2 pieces" in both real runs of 2026-11-03; the second run's state dump: C1 a circle at the origin of radius 9.994202157, L2 from (0.000157834, -9.994202156) to (29.982606471, -9.994202156), constraints `coincident ['L2.start', 'C1']` and `horizontal ['L2']`. Broken headless, the exact geometry (radius 10, L2 from (0, -10)) gives 3 pieces and the drawn one 2. The root cause and the fix to build on are S185.

- Session: M13 (Opus 5.5 at xhigh, decision 143). Source: X18's text and its second real run (`handson_out/p2c6/REPORT.md`, step 16, git-ignored); S185.

<a id="x21"></a>

### X21. The sketch grid keeps its adaptive step zoomed far out

**ITEM X21:** the sketch grid keeps its adaptive step zoomed far out (X18's FAIL that is the app's: p2c6 steps 19 and 20). Outcome: in a sketch zoomed out until a millimetre is under half a pixel (an inch DXF of 1.3 m opened for editing, or a sketch opened at the camera the last document left, P28), the grid keeps the step of `GRID_STEPS` its zoom calls for (reference 2.2: the spacing adapts to the zoom), its lines at least `GRID_MIN_PIXELS` apart and nothing drawn between them, never the 10 mm default drawn as a dense patch round the origin; the root cause stated, a test seen failing first on the rendered pixels, no merge until it passes.

The run's evidence: X18's third real run (2026-11-03 14:52) read view by view: `step_19_inserted`, `step_20_units_sketch_esc`, `step_20_export_dxf_esc`, `step_20_export_svg_esc` and `step_20_svg_preview` each show the grid as a square patch about 210 to 280 px across round the origin, its lines 2 to 3 px apart. The root cause (S188): `SketchController.pixels_per_mm` projects one millimetre, and `Scene.project` gives whole pixels, so below half a pixel per millimetre it reads 0 and `adaptive_spacing` returns the 10 mm default, whose 60 lines a side span 1.2 m.

- Session: M13 (Opus 5.5 at xhigh, decision 143). Source: X18's text and its third real run (`handson_out/p2c6/`, git-ignored); S188.
