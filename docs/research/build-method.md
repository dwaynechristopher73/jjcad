# JJ CAD build method (decided 29 Oct 2026)

The method is the repo's CLAUDE.md and the decisions file; this document is history (decision 219).

Written by the CAD/CAM BUILD Project planner chat (the review chat, merged with the plan mediator by decision 110) from a research report of 29 Oct 2026 ("JJ CAD build method: removing waiting and rework while keeping quality"), checked against this repository and primary sources, and from Dwayne's decisions 105 to 111 of the same day. It is the spec for the build-method tooling (items B5 to B11 below) and the rule set the build sessions follow once that tooling exists. Section 2's decision texts are the ones recorded verbatim in `docs/status/phase-2-chunk-6-decisions.md`.

**Bottom line.** Most of chunk 5's time went to late fix rounds and hand-offs, not to building. The method catches defects per item instead of per chunk (a fresh-context reviewer, the full local suite and a short explore pass on every item), turns every known slip into a hook or a script, checks reports and prompts by script, queues Dwayne's decisions instead of stopping on them, and runs a side stream in its own worktree once the gates exist. Quality stays first: a gate is never skipped to save time.

## 1. What the method rests on (checked 29 Oct 2026)

| Fact | Source |
|---|---|
| Giving the agent a check it can run that returns pass or fail is the main quality lever; a spec, then a fresh session to build from it | [Claude Code best practices](https://code.claude.com/docs/en/best-practices) |
| A reviewer in a fresh context that never saw the building conversation catches what the builder misses; a reviewer told to find problems always finds some, so it is told to skip style | [best practices](https://code.claude.com/docs/en/best-practices); [Solving code review at Anthropic](https://claude.dev/blog/solving-code-review-at-anthropic/) |
| What must happen every time belongs in a hook or a setting, not in prose; `command` hooks are deterministic, `prompt` and `agent` hooks are model-judged; exit code 2 blocks; exec form (`args` set) runs with no shell | [hooks reference](https://code.claude.com/docs/en/hooks) |
| Long-running agent work keeps its state in files: a machine-readable feature list with pass flags, a progress log, one feature at a time | [Effective harnesses for long-running agents](https://anthropic.com/engineering/effective-harnesses-for-long-running-agents) (26 Nov 2025) |
| Parallel agents pay off only behind a near-perfect verifier; without CI that stops regressions, new features broke old ones | [Building a C compiler with Claude](https://www.anthropic.com/engineering/building-c-compiler) (5 Feb 2026) |
| Subagents and worktree isolation are generally available; agent teams are experimental, off by default, and do not isolate teammates in worktrees | [subagents](https://code.claude.com/docs/en/agents), [worktrees](https://code.claude.com/docs/en/worktrees), [agent teams](https://code.claude.com/docs/en/agent-teams) |
| GitHub's larger and GPU runners need a GitHub Team or Enterprise Cloud organization; this repository is on a personal account | [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) |
| Fast mode: same Opus, up to 2.5 times faster, research preview, billed only from usage credits | [fast mode](https://code.claude.com/docs/en/fast-mode) |
| Run 356: `tests/ui` 764 s, `tests/unit` 128 s of 910.58 s; the RTX PC's traced full run 413.54 s; chunk 5: 95 decisions, about 122 commits, about 60 runs, about 14 sessions, 21 defects found at the chunk end (5 hands-on findings, 4 random-order faults, 4 script defects, 8 explore findings) | this repository's records |

## 2. Decisions 105 to 111 (Dwayne, 29 Oct 2026, through the Project planner chat)

105. 3D is core scope, equal to 2D: every product family (leather goods and accessories, buckles and hardware, holster gun forms, watch parts, leather in 3D) gets full 3D design; the build order below is an order of building, not of importance.
106. Build order after Phase 3 (leather patterns): full 3D solid modelling next, then 3D printing, then the laser, knife and plotter output lane and CAM. This amends decision 103's input (the 2D production lane no longer goes before solids). The 3D printer, CO2 laser, CNC knife or plotter and CNC mill or router are expected within about three months of 29 Oct 2026: the Phase 2 close-out planning (Block C) states each phase's size and proposes a thin laser and knife lane earlier if the machines would otherwise sit unused; Dwayne decides.
107. Phase 4's test parts (the golden geometry corpus and its benchmarks) come from four product families: buckles and hardware, holster gun forms, watch parts, and leather in 3D (fold preview with thickness, moulded leather, later boots on lasts).
108. `docs/research/test-harness-plan.md` is approved with its recommendations for open points 1 to 7: pywinauto 0.6.9 with comtypes, pywin32 and six pinned exactly in the `handson` extra; pytest-testmon (with coverage) and pytest-xdist (with execnet) measured in the build session and kept only on the plan's criteria; the text of Qt controls read through UI Automation, OCR only for text painted on the canvas, every step's screenshot checked against its golden; hands-on goldens in a git-ignored `handson_golden\` with a committed manifest; a golden test with no approved golden skipped as NEW-VIEW, listed by the gate, a chunk not closable while any remain; the state dump through the `JJCAD_STATE_DUMP` file only. Open points 9 to 17 are the build sessions' to settle under decision 101, with one correction to 16 and to B2's hook: every hook runs in exec form (`command` = the `.venv`'s `python.exe`, `args` = the script), so no shell (Git Bash or PowerShell) is involved, with `"onFailure": "block"`; how `command` names the interpreter (an absolute path, or `${CLAUDE_PROJECT_DIR}`) is proved by the live test. The plan's session split (open point 8) is replaced by decision 111.
109. The build method of this document is adopted: per-item gates (section 4), the hooks and scripts of items B5 to B11, the decision queue, the item list and progress log, a SPEC per chunk, the next session's prompt drafted by the session and checked by `tools/lint_prompt.py` and the planner chat, one side stream in its own worktree once B5 to B11 exist, no agent teams. Builder model: Opus 5.5 at xhigh, standard speed (fast mode not now). The offscreen window-test idea (OCCT rendering into a framebuffer, hidden windows, tests in parallel) is measured by T2's spike before any migration, which is a later decision. GitHub's larger and GPU runners are skipped for now (they need a Team organization; pushes no longer wait on CI).
110. The review chat and the plan mediator merge into one planner chat in the CAD/CAM BUILD Project. It writes each chunk's SPEC and prompts one chunk ahead, triages the decision queue with Dwayne, audits session-settled entries, and runs the drift check at every chunk and phase end against the charter. The per-prompt GO or HOLD is replaced by `tools/lint_prompt.py`; manual report checks by `tools/verify_report.py`. The research assistant stays and writes Fusion behaviour references one phase ahead.
111. The test harness and the method tooling are built in three sessions, guards first: A (B1, B2, B5, B3, B6), B (B7, B8, T1, T2, B9), C (T3, T4, T5, B10, B11). Each closes with the `full` gate, its runs green and the verifier's pass. Then chunk 6's DXF and SVG items.

## 3. Roles

| Role | Who | Does | Does not |
|---|---|---|---|
| Main builder | Claude Code, Opus 5.5 xhigh, Local session in the main checkout | Core, UI shell, file format, features; one item at a time through section 4's gates | Wait between items for a chat |
| Side builder (one, after B11) | Claude Code in its own worktree with its own `.venv` | Work that touches only its stream's owned paths (`docs/streams.md`) | Touch `jjcad/core/`, the file format or the UI shell |
| Reviewer | Fresh-context subagent `.claude/agents/reviewer.md` | Reviews each item's diff against the chunk SPEC and the Fusion reference: correctness, rules, missing tests; skips style | Edit anything |
| Report verifier, prompt linter | `tools/verify_report.py`, `tools/lint_prompt.py` | Check every sha, run, count, placeholder and guard by script | Judge product behaviour |
| Planner chat | The CAD/CAM BUILD Project chat | SPECs and prompts a chunk ahead, the decision queue with Dwayne, the drift check, Fusion-source checks | Per-prompt manual checks the scripts do |
| Research assistant | A Project chat | Fusion behaviour references one phase ahead | Prompts, the repo |
| Dwayne | Owner | Product judgment, the decision queue in three daily windows, hands-on checks, approvals. Superseded 2026-11-04: Dwayne does no hand check and approves no golden batch; the chunk's close-out session runs and reads its scripted checklist and merges (decisions 181 to 183, 186) | Process checks the scripts do |

## 4. Gates by stage

| Stage | What runs | About | Catches |
|---|---|---|---|
| Per edit | PostToolUse: ruff on the changed file, import-linter's layers contract (B9) | seconds | syntax, layer breaks |
| Per commit | `tools/gate.py quick` (B1): the reachable tests, the smoke set, a changed UI test at 1024x728, `kb_gen --check`; the commit hook's placeholder check (B6) | 1 to 3 min | regressions near the change |
| Per item | `gate.py full`; the reviewer subagent against the SPEC; `gate.py screen` for UI changes; for a UI item, its hands-on script steps (the chunk's `tools/handson/p2cN.py`, written as the item is built), run by real input at its end with `--steps` inside the desktop lock, every view read (decision 47), the verdict in `items.py pass --explore` (decision 186, 2026-11-03, in place of the capped explore pass of T4's kit) | 15 to 20 min | spec gaps, UI defects, state bugs |
| Per session | `tools/verify_report.py` on the hand-off report; the next prompt through `tools/lint_prompt.py`; runs green | background | false reports, slips |
| Per chunk | the chunk's hands-on script (T3) and every earlier chunk's once goldens exist; nightly property, random-order and mutation runs (B10); the planner's drift check; Dwayne's hands-on. Superseded 2026-11-04: Dwayne does no hand check and approves no golden batch; the chunk's close-out session runs and reads its scripted checklist and merges (decisions 181 to 183, 186) | nightly plus his check | product judgment, weak tests |
| Per phase | every chunk's script, the 150-screenshot explore pass, a Fable 5.1 review of the next phase's plan, the parity audit | half a day | design drift |

## 5. The method items (specs for the build sessions; numbering continues the plan's B1 to B3, B4 sitting inside T5)

**B5. The desktop lock and the run lock.**
- `tools/desktop_lock.py`: a Windows named mutex (`Local\JJCAD_DESKTOP`) held by anything that shows windows on the desktop: a pytest run that collects any `tests/ui` test (taken in `tests/conftest.py`), `gate.py full` and `screen`, every hands-on script, an explore pass. A second holder waits, printing who holds it (pid, purpose, start time, from a small JSON file beside it), up to a timeout, then fails with a plain message. The mutex dies with its process, so a crash leaves no stale lock. On a platform other than Windows it is a no-op, so the planner chat's checks and any Linux use are unaffected.
- The run lock: `.gate/run.lock` (pid, level, start) while a gate level or a local full run reads this worktree's files. A `PreToolUse` hook (`tools/hooks/edit_guard.py`, matcher `Edit|Write|MultiEdit|NotebookEdit`, exec form) blocks an edit to a tracked file in that worktree while the pid is alive, with one sentence naming the run: the rule "no tracked-file edits during a local full run" enforced by code.
- Tests (headless): a second process waits and then times out with the message; a dead pid's lock file is ignored; `edit_guard.decide()` with a live and a dead pid; each seen failing against a stub.

**B6. The report verifier, the prompt linter and the commit hook.**
- `tools/verify_report.py <report.md> [--branch <b>]`, standard library plus `git` and `gh`, so it runs on this PC and in the planner chat: every sha claimed exists and is on `origin`; every "run N (id)" pair matches `gh run list --json number,databaseId`; a run called green is completed and successful at the attempt claimed; every "N passed in X s" appears in that run's log (both jobs after B3, through `tools/run_count.py`); the branch is not ahead of `origin`; no placeholder (`HANDOFF_`, `FULL_COUNT`, `[MAIN_SHA]`, `<sha>`, `TODO`, `XXX`) in the report or the session's commit messages; every crash line in the session's runs (`fatal exception`, `access violation`) is named in the report against a known issue. Output: a table, one row per claim, PASS or FAIL; exit 1 on any FAIL.
- `tools/lint_prompt.py <prompt.md>`: the header (`[From:`, `main @ <sha>`, a branch sha where one is named) checked against git and `gh`; the WHERE YOU RUN guard's commands present; the END line exact and last; a build prompt's `BUILD ITEMS` section holds five `ITEM` lines or fewer; "fresh" session, never "idle"; decisions 100 and 101 named in the standing rules; no placeholder. Exit 1 on any FAIL. From session A on, every prompt carries a `BUILD ITEMS` section with one `ITEM <id>:` line per build item.
- The commit hook: a `PreToolUse` hook (exec form, matcher `Bash|PowerShell`) on `git commit` that reads the message (`-F` file or `-m` text) and blocks a placeholder.
- At hand-off the session runs `verify_report.py` on its report and `lint_prompt.py` on the next prompt it drafts, both outputs in the report.
- Tests (headless): fixtures with recorded `git` and `gh` outputs through an injectable runner; a planted wrong run id, a placeholder, an unpushed sha and a missing count each fail; each seen failing against a stub.

**B7. The reviewer subagent and the item routine.**
- `.claude/agents/reviewer.md`: a fresh-context reviewer (model Opus, read-only tools: Read, Grep, Glob and git read commands) that reviews one item's diff against the chunk SPEC (`docs/specs/<chunk>.md`) and the Fusion reference section the item names: correctness, the Fusion-first rule and labelled departures, missing or toothless tests (fail-first evidence), the standing rules. It skips style and returns a findings table (severity, file and line, why, the fix it suggests).
- `.claude/skills/item-done/SKILL.md`: the per-item routine of section 4 in order (`gate.py full`, the reviewer, `gate.py screen` for a UI change, the explore pass for a UI item once T4 exists), then `tools/items.py pass <id>` with the evidence, or the findings fixed first, root cause first, with a failing test.
- Proof in the build session: the reviewer given a chunk 5 fix commit's diff with the fix stubbed out (for example `fb87a44`, decision 72) flags the missing behaviour; its output in the report.

**B8. The item list, the progress log, the decision queue and the SPEC.**
- `docs/progress/items.json`: one entry per build item (id, chunk, title, SPEC reference, status `todo`, `in-progress`, `passed` or `blocked`, commits, gate record, reviewer verdict, explore verdict, dates), and `tools/items.py` (`list`, `start`, `pass`, `block`, `metrics`); `start` refuses a sixth item in one session (decision 54 by code).
- `docs/progress/log.md`: one line per event, appended by `items.py`.
- `docs/decisions/queue.md`: open questions for Dwayne (id, the question, the options with the recommendation first, the item it blocks, when asked). The builder moves on to the next unblocked item, with at most three items blocked at once; the planner chat clears the queue with Dwayne in his three daily windows; each answer becomes a numbered decision.
- `docs/specs/<chunk>.md`: the chunk's approved build order as the SPEC the reviewer reads; the first is `docs/specs/phase-2-chunk-6.md`, from `test-harness-plan.md` and this document.
- `items.py metrics`: items per day, rework rate (fix commits for an item already passed), red-run rate, escaped defects (chunk-end findings), Dwayne-minutes per item (from the queue's asked and answered times). Targets: rework under 20 %, red runs under 10 %, escaped defects under 5 a chunk, Dwayne under 10 minutes an item.

**B9. Static checks.** ruff (lint, and a format check on changed files), import-linter with a layers contract (`jjcad.core` and `jjcad.kernel` never import `jjcad.ui`; `jjcad.api` the only import of third-party plugins), and pyright on `jjcad/core` with a baseline so existing findings do not block and new ones do. Wired into `gate.py quick`, the headless CI job and a PostToolUse hook (exec form, reporting, not blocking). Each tool pinned exactly (a dependency change, decided by decision 109).

**B10. Property tests and nightly runs.** A Hypothesis stateful test of the sketch editor (add entities, constraints and dimensions, the modify tools, undo, redo, save and reload) with invariants: the solve report consistent, undo restoring the exact parameters, the file round trip identical. A short profile in the suite, a deep profile nightly. A Desktop scheduled task (local, while the PC is awake and the app is open) runs nightly: the deep profile, the random-order test over many seeds, mutmut on the `jjcad/core` modules changed that day, the importer fuzz once the DXF and SVG importers exist; it takes the desktop lock for any window test and writes a summary to `docs/progress/log.md` and any defect to the decision queue. Hypothesis and mutmut pinned exactly.

**B11. The side stream.** `docs/streams.md` (each stream's name, branch, worktree folder `..\jjcad-<name>`, owned paths), `tools/stream.py new <name>` (the worktree, its own `.venv` from the same `pyproject.toml`, its own `TMP` and `.pytest_tmp`), an ownership hook (`PreToolUse` on edits, exec form) that blocks an edit outside the stream's owned paths when run in a stream worktree, and the merge rule: the side branch rebased on the main stream's branch and merged by the main builder at its own item boundary, `gate.py full` after the merge. The WHERE YOU RUN guard accepts the main checkout and the worktrees `docs/streams.md` registers, nothing else. Window tests in any worktree only under the desktop lock. First use: the Phase 2 close-out planning (Block C, docs only) beside chunk 6's DXF and SVG build.

**T2's spike (decision 109).** Beside choosing the golden capture method, T2's spike measures the offscreen route on a sample of about 20 window tests: the OCCT view rendered into a framebuffer (`QOpenGLWidget.grabFramebuffer`, already used by two tests, or OCCT's `V3d_View::ToPixMap`) with the window not shown on the desktop, the same pictures as on screen within the golden tolerance, and the sample run serially and with workers. Its figures go to the planner chat; migrating the window tests is a later decision.

## 6. The daily rhythm (Dwayne about 4 hours)

| When | Agents | Dwayne |
|---|---|---|
| Morning window | The main builder continues from the last hand-off | Clears the decision queue (phone works), approves the next SPEC or prompt |
| Midday | Main build; side stream once B11 exists; reviewer per item | Queue only |
| Afternoon | Builder on non-window items while Dwayne holds the desktop lock | Hands-on checks of the items passed that day |
| Evening window | Builder hands off; nightly runs queued | Queue, findings, accepts or rejects items |
| Night | Nightly runs (B10) | none |

## 7. What stops

- The per-prompt GO or HOLD by a mediator chat (decision 110): `lint_prompt.py` instead.
- Manual sha, run and count checks by a chat: `verify_report.py` instead (the planner chat still reads the reports and judges their content).
- One large explore pass per chunk: a short pass per UI item instead; the phase-close pass stays. Superseded by decision 186 (a UI item writes its hands-on script steps and runs them by real input at its end; decision 219).
- A build session stopping on a question it can queue: the decision queue instead (decision 101's stop list still stops it).

## 8. Amended 30 Oct 2026 (decisions 137 to 144)

This document is amended by `docs/research/build-method-autonomy.md` (Dwayne, 30 Oct 2026, decisions 137 to 144; decisions 151, 154 and 155 after it), built by the method v2 sessions M1 and M2 as chunk 6's items M-A to M-E: change-and-log with M-entries (137), the reviewer at one round with blockers and majors as findings and minors as notes (138, in place of decision 117's three rounds in section 4 and item B7), the decision queue's threshold (139, item B8), the short session start (140), the hand-off at an item boundary and never a compaction (141, 155), read-only subagents (142), the models (143) and the timing (144). Its section 3 lists the invariants a build session may not change; CLAUDE.md carries them as the INVARIANTS block. Where this document and that one differ, that one holds. The tools it added: `tools/items.py method` (the M-entries) and `tools/verify_report.py`'s invariants guard (M-B), `docs/prompt-template.md` with `tools/make_prompt.py` and `docs/progress/handoff.md` (M-C), and the SessionStart hook `tools/session_brief.py` (M-E), each described in `docs/kb/05-scripts-and-tools.md`.
