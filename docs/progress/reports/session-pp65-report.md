# Build session PP65 report (Phase 2.5: method session two, M-R28 passed), 2026-12-10

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start; route B, as the prompt named (decision 318).

Usage: session claude-opus-5-5 at xhigh: 114 requests, peak context 675995 tokens, cached re-reads 55373577 tokens, new input 631885 tokens, output 201807 tokens; subagents claude-opus-5-5 at xhigh (4 agents): 62 requests, peak context 381912 tokens, cached re-reads 10398746 tokens, new input 829700 tokens, output 106124 tokens (python tools/usage_report.py --session 2eb746a6; transcript <the user's folder>\.claude\projects\<this project>\2eb746a6-6307-4813-b334-304be310b1e8.jsonl)

**One run was red, and not by a test:** run 1304 on the setup's docs commit was cut at the hosted headless step's 30-minute limit. Its fix, `95f67a0`, raised the limit to 45 minutes; runs 1305 to 1307 are green.

## Usage by stage (decision 579 (a))

`python tools/usage_report.py --session 2eb746a6 --stages --name PP65`, read as the report was written, up to the request of 2026-12-10 21:34Z (the report, the closing gate, commit and run come after it):

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 22 (22, 0) | 4331441 | 301267 | 43530 | 34 % |
| M-R28: build | 71 (71, 0) | 37369797 | 269718 | 132501 | 61 % |
| M-R28: item-check round 1 (wf_de7382bb-408) | 62 (0, 62) | 10398746 | 829700 | 106124 | - |
| M-R28: after round 1 (fixes) | 16 (16, 0) | 10317460 | 52652 | 22849 | 67 % |
| the hand-off | 5 (5, 0) | 3354879 | 8248 | 2927 | 68 % |
| all stages | 176 (114, 62) | 65772323 | 1461585 | 307931 | |

`get_usage`'s weekly allowance (all models): 58 percent at setup, 60 before the first full gate, 61 at the pass; Fable 32, 33 and 34.

## Setup

- WHERE YOU RUN: the main checkout on Dwayne's PC, `Windows-11-10.0.26300-SP0`, origin the project's GitHub repository; `git worktree list`: the main folder at `c7d65430` and Dwayne's record at `b1910ec7` (detached, S204); `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash; the reviewer agent type offered; the prompt's last line reached the session.
- `python tools/public_guard.py hooks check`: "git's own hooks are set: core.hooksPath reads tools/githooks and its shims (pre-commit, commit-msg, pre-push) are HEAD's", exit 0.
- HEAD `c7d6543` level with origin, its subject PP64's closing commit, HEAD^ `995e32f`; run 1303 (48577950686), attempt 1, green, 5407 passed (headless 4544 in 1359.29 s, ui 863: shard 1 286 in 680.74 s, shard 2 289 in 783.85 s, shard 3 288 in 826.36 s).
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 57.9 fps, "3 passed in 19.60s"; `python tools/gate.py setup`: "the quick gate is enough (item M-R24)", 13 passed in 15.71 s.
- The planner chat's file numbers decisions 583 and 584; `3c2dd80` recorded both verbatim (sha256 `68f472a5...`, by the method that gives decisions 581 and 582's recorded `2ce1d641...`) and made the five edits it lists. The upstream digest's local run (decision 573 (b)) is due from 2026-12-14: not in this session.

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| M-R28 | **passed** (`items.py pass`, run from the base copy: "M-R28 passed: 539ff08, b834544; full 5460 passed in 2495.85 s") | `539ff08`, `b834544` | the full gate at the item's base on `b834544`'s tree `6ec167a`: "full: 5460 passed in 2495.85 s", "full: no trace written", the pointer at (-693, 741) before and after; run 1307 green; its usage row in `docs/progress/log.md` |
| M-R25, M-R26 | not started | none | M-R25 next: at 67 percent of the context after M-R28's pass it did not fit before decision 324's line |

`python tools/base_judge.py status M-R28`: "base 3c2dd80; 6 checker path(s) changed": `.claude/skills/item-done/SKILL.md` and `tools/hooks/push_gate.py` "item-check: held"; `tools/base_judge.py`, `tools/gate.py`, `tools/gate_reach.py` and `tools/gate_tier.py` "the gate: from the copy". Its ordinary-addition line, word for word (decision 560 (d)): "- tools/gate_tree_readers.txt: ordinary additions, run in the item's own version: - only tests/unit/test_base_judge.py tests/ui/conftest.py tests/ui/golden.py tests/ui/golden/conftest.py tests/ui/imagecompare.py tests/ui/sketch/conftest.py tests/unit/sketch/conftest.py  # edits their real text and judges the change; 136 s, so not at every change, + only tests/unit/test_base_judge.py tests/judged_at_once.py tests/replay_parity.py tests/ui/conftest.py tests/ui/golden.py tests/ui/golden/conftest.py tests/ui/imagecompare.py tests/ui/sketch/conftest.py tests/ui/watchdog.py tests/unit/sketch/conftest.py tests/unit/test_kb_gen.py tests/untyped_steps.py  # edits their real text and judges the change; 173 s, so not at every change, + not tests/unit/test_gate_tier.py  # gate.py on made repositories, + not tests/unit/test_item_check.py  # base_judge.py on made repositories, + not tests/unit/test_memory_ceiling.py  # gate.py's runs of made test files".

Decision 560 (a)'s files and the public-repo guard's (decision 566 (e)): none was changed by this item, which only lists them. Step 2a (decision 333): no `jjcad/` line, no shared fixture and no importer changed, so no mutation, property, random or fuzz step ran. Step 2c: the item routine's step 2 changed, none of the steps it names (2b, 3, 3a), and no agent or workflow file: the eval set is not asked for.

## Commits and runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `3c2dd80` | setup: decisions 583 and 584 and their edits, run 1303's counts | quick (docs): 13 passed in 14.62 s | 1304 (48608390314), attempt 1, red: the headless step cut at 30 minutes, 4309 passed in 1793.48 s, none failed |
| `95f67a0` | the fix of run 1304 (M56) | quick, which ran the whole suite: 5425 passed in 2447.76 s | 1305 (48626229445), attempt 1, green, 5407 passed (headless 4544 in 1603.67 s, ui 863: shard 1 286 in 805.32 s, shard 2 289 in 603.36 s, shard 3 288 in 827.06 s) |
| `539ff08` | M-R28: the golden and watchdog files judged at the base; S330, M56 | quick: 1629 passed in 601.59 s; full at the base (tree `9218238`): 5460 passed in 2485.69 s | 1306 (48630164586), attempt 1, green, 4579 passed in 1654.38 s, ui skipped |
| `b834544` | M-R28: item-check round 1's rows; S331, M57 | quick: 1594 passed in 588.3 s; full at the base (tree `6ec167a`): 5460 passed in 2495.85 s | 1307 (48644876402), attempt 1, green, 4579 passed in 1433.58 s, ui skipped |
| the closing commit | hand-off; carries M-R28's pass (its subject names `item pass M-R28`, decision 572) | full on its tree before the commit (`.gate/records`) | read after the push, in the session's reply |

**Run 1304.** `gh run view 48608390314 --log-failed`: "The action 'Run the headless tests' has timed out after 30 minutes", pytest interrupted at 4309 passed of 4544. Nothing hung: the 4307 tests both logs name took 1756 s against run 1302's 1559 s, 1.13 times, the middle ratio of the 43 files over 5 s being 1.15. The limit was set when the suite held 3455 tests (M28). The job step before and after, side by side: `timeout-minutes: 30`; `timeout-minutes: 45`; nothing else of it changed. The rule that a change of `tests.yml` is named in a planner file first is written for an item; this is a red run's own fix, as run 1072's was, and is put to the planner chat below.

## M-R28: what changed

- **The six files** (`tools/golden.py`, `tests/ui/watchdog.py`, `tests/replay_parity.py`, `tests/untyped_steps.py`, `tests/judged_at_once.py`, `tools/timing_reading.py`) are on `tools/base_judge.py`'s `JUDGING_FILES` under S290's rule with S291's encoding clause. An item that loosens one passes only on a gate run with the base's version.
- **A golden's `compare_settings`** changed by hand is held at the base's values; what `python tools/golden.py promote` writes with a new picture is the item's. A profile changed while its picture stands is held whole, its renderer with it.
- **The KB blocks of a held file** are held with it, in the gate's hold and item-check's. The SPEC names the pytest table's block; `kb_gen.py` also writes each tool's line count and each conftest's row, so holding `tools/golden.py` would have failed `test_kb_gen.py` the same way.
- **The judge's tree** is read from HEAD with no file times (S296), and the gate's record is stamped only where this run wrote it for that tree. A staged file mode is in every tree id and in the quick gate's change list (G2).
- **The public-repo guard's files** are on the list as `tools/verify_report.py` is, and `python tools/base_judge.py run <item> public_guard scan` reads the item's tree by the base's rules and baseline.
- **The messages:** the push gate's refusal of a closing commit names decision 584 (b)'s route; `NOT TRACED` says "a failure names no test file" (S329).

Every new test was seen failing first: 35 cases on the tools as they stood (`.gate/pp65/fail-first-1.txt`), six more for round 1's fixes (`fail-first-round1.txt`), and 34 clauses stubbed out alone, each failing its test (`stubs-a.txt`, `stubs-b.txt`, `stubs-c.txt`: 27, 2 and 5); `git grep -n --untracked STUB -- jjcad tests tools` empty after each run. The judge's test file takes 173 s now, 136 s before, its cases copying one prepared repository.

**M-R24's detector at M-R28** (`python tools/gate_tier.py M-R28`): two quick gates of the tier (601.59 and 588.3 s), 1 reached UI test file left at each, "item-end failures in a reached UI test the tier left: 0 traced". No `FOUND LATE` line and no `NOT TRACED` line in either full gate. This item changed tools alone; M-R25 is the next measure (decision 549's guard).

## item-check

| Round | Run | Agents, tokens | Reviewer | Mr. Hamilton | Outcome |
|---|---|---|---|---|---|
| 1, held at the base, on `539ff08` | `wf_de7382bb-408` | 4; in 11,228,446, out 106,124 | PASS: minor row 3, notes 4 to 10, not checked 15 | FLAG: FLAGs rows 1 and 2, notes 11 to 14, not checked 16, PASS 17 to 20 | rows 1, 2, 3, 5, 9, 11 and 12 fixed in `b834544`, the rest answered (S331) |

No FAIL, no blocker and no major, so one round (decision 323) and no gate of Mr. Hamilton's due (invariant 11). Two verifiers ran, each "stands". Mr. Hamilton's verdict per item: M-R28 FLAG. His findings the reviewer did not raise: rows 1, 2, 11 and 14; the first three fixed test first, 14 answered. No agent ran below its file's effort. The fixes of `b834544` were not reviewed again, as the rule has it.

Minors and notes, one line each:
- 3 (a golden taken out while its test stays is a skip the gate passes): `status` names it; the count of goldens holds it.
- 4 (`public_guard prune` from the copy prunes the copy): answered; `status` names `scan` alone.
- 5, 12 (the stamp's `held`): fixed, each file as the hold wrote it.
- 6 (a git failure in the reach module's reading ends in a traceback): answered; it fails closed.
- 7 (a package folder beside a listed module): answered; no wider than a test that patches at import.
- 8 (step 2b's words): answered; step 2 carries the goldens' lines, and 2b's words need the eval set.
- 9 (a docstring, the tree with no commit): fixed, tested. 10 (no M-entry yet): M57. 11 (a crash read as a hit): fixed.
- 13 (the `FUSION_EQUIVALENTS` wall): for the planner chat. 14 (file modes off Windows): answered, Windows only.
- 15, 16 (not checked: the runs, the stub logs): the runs are above.

## Session-settled entries

- S330: the builder's calls on M-R28, nine of them; (8) and (9) for the planner chat.
- S331: item-check round 1's rows, each fixed or answered.

## Method changes

- **M56** (session PP65, run 1304's fix). Before: the hosted headless step's limit was 30 minutes. After: 45. Evidence: run 1304 cut at 94 per cent with no test failed. Risk: a hung headless test holds a runner 15 minutes longer; the limit and the tests' own limits still cover it.
- **M57** (session PP65, item M-R28). Before: what the UI tests take their verdict from was judged by the item's own version, and a held file left its KB blocks stale. After: judged at the base, the blocks held with the file, the judge's tree read as the gate's, staged modes in every tree id. Evidence: 35 cases seen failing and 34 stubs. Risk: an item that edits one of these files splits the change. Guard: `status`'s lines in item-check's prompts, the count of goldens, a gate that fails closed on a block the hold misses.

Goldens: none promoted; the full gates' 18 goldens compared, 0 NEW-VIEW. No hands-on step (the item changes nothing the user sees).

## Open points

- For the planner chat (S330 (9)): an item that adds a command cannot pass its judged gate. `test_kb_gen.py` asks a row of `tools/kb_gen.py`'s `FUSION_EQUIVALENTS` for each command, a new row judges, and the base's file is held without it. Older than M-R28, and met by no item since M-R21. Recommendation: let that table grow as `BLOCKS` does, new text keys to pairs of text, in a method item before the next item that adds a command.
- For the planner chat (M56): confirm the 45-minute limit, set with no planner file before it, and say whether the hosted headless job is split. Recommendation: keep 45 and split later; its slowest file, `tests/unit/sketch/test_edits_beside_an_import.py`, takes 274 to 325 s there.
- For the planner chat (S330 (8)): the goldens' rule does not hold `tests/ui/untyped_steps.txt` and `tests/ui/replay_parity.txt` (the parity groups' counts catch a change of them but for one free place in `start`) nor a golden test's own masks.
- For the planner chat (decisions 578 (e), 580 (a), 582 (d)): S313 to S316's, S319's and S320's points stay open for a later item.
- For Dwayne: git's own hooks run on every commit and push in the jjcad folder, his own included, and a real shim change is his to commit by hand (decisions 577 and 578 (c)); the worktree record at `b1910ec` (S204); candidates pending (decision 536 (b)).
