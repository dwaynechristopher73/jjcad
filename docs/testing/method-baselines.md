# The method's baselines (Phase 2.5 item M-R16)

The figures the method changes of decisions 549 and 553 are judged against, measured once and kept here, each with the
command or the file it was read from (decision 553 (b) and (g); `method-plan-2026-12-02.md` revision 2, H10;
`hamilton-log-2026-12-02.md` section 2, H3, H4, H5, H10, N1; `franklin-2026-12-03-autocompact-400k.md` section 9, M1,
M3, M4; `franklin-2026-12-02-method-a-gating.md` U1 and `-c-audit.md`, all on branch `docs/team-records`). Measured by
build session PP52 on 2026-12-04, at `phase-2-5` `df54820` with M-R16's own changes in the working tree. A figure that
could not be read is written "not readable" with the reason; none is guessed.

## (a) Quick's reach notes, in `runs.jsonl` from now on

`tools/gate.py` writes each quick gate's reach notes into its `.gate/runs.jsonl` entry, `reach`: the lines as
`tools/gate_reach.py`'s `narrowed` prints them (`notes`), the cut line's figures as numbers (`cut`: `from`, the import
map's N test files for the change; `to`, the M the cut keeps; `minutes` and `of_minutes`, their minutes by the reach
record), and `whole_suite` where the change reached the whole suite and the full level ran instead. A fallback line
(no reach record yet; the record's commit not behind HEAD; a change the record cannot place) is kept as it reads, with
`cut` null. Held by `tests/unit/test_gate.py::test_a_quicks_runs_jsonl_entry_holds_its_reach_notes`.

Before M-R16 the line was printed and not kept (Franklin C section 7): earlier quick gates' cut lines are **not readable
from `runs.jsonl`**; a session's own gate logs hold them. This session's two quick gates before M-R16:

| Gate | Its cut line | Source |
|---|---|---|
| quick on `3a9d5a9`'s tree, 506 passed | the reach record of `155fc30` cuts the import map's 21 test file(s) to 21 (about 3.8 of 3.8 min) | `.gate/pp52-mr20-quick-1.log` |
| quick on `df54820`'s tree, 509 passed | the reach record of `3a9d5a9` cuts the import map's 21 test file(s) to 21 (about 4.1 of 4.1 min) | `.gate/pp52-mr20-quick-2.log` |

## (b) The red runs' failing tests, PP37 to PP49

From `.gate/runs.jsonl` lines 1359 (2026-11-26 16:04, PP37's setup) to 1508 (12-02 14:34, PP49's closing full gate): 12
red runs (10 quick, 2 full), every one a test failure, each run's failure count matching its note and its
`.gate/trace/<start>.log`. The failing tests' ids are from each run's printed log (`.gate/` unless named). Classes:
**i**, the test's file was changed when the run happened (in the diff from the base the log prints after "changed
file(s) since" to the working tree); **ii**, the same test was red in this PC's earlier gate run within 3 days; **iii**,
neither. A full run prints no changed-file list: its diff is the commits around it (`1b8eae9a..0dc9ef8b` for 1395,
`e0b46b05..4cbf66cf` for 1414). Hosted Actions runs are not read.

| `runs.jsonl` line | End | Level | Session | Failing tests | Class | Ids from |
|---|---|---|---|---|---|---|
| 1361 | 11-26 17:17 | quick | PP37 | flip_guard::arc_swept_past_half_turn; model_parameter_units::sweep_angle_expression | iii, iii | `pp37-quick-1.log`:120-121 |
| 1366 | 11-26 20:39 | quick | PP37 | flip_guard::signature_on_8000_import | ii (red in 1361) | `pp37-quick-6.log`:159 |
| 1374 | 11-27 08:21 | quick | PP38 | mirror::mirrored_line_circle_arc; offset::tangent_chain; errors::raise_sites_counted | iii x3 | `pp38-e14-c1-gate.log`:167-169 |
| 1386 | 11-27 20:03 | quick (the 1024x728 rerun) | PP39 | ui/sketch/count_freedoms::refusals_fix_and_tools_prompt | i | `trace/20261127-200309.log`:1 (the session's log was rewritten by run 1387) |
| 1395 | 11-28 08:11 | full | PP40 | test_ui_durations::nine_tenths | iii | `pp40-e14-full.log`:422 |
| 1402 | 11-28 12:59 | quick | PP41 | dimension_tool x2; command_records x2 | iii x4 | `pp41-quick-1.log`:235-238 |
| 1414 | 11-28 18:56 | full | PP42 | state_writer, dimension_display, api_1_11 x2, sample (each '1.40.0' == '1.39.0'); command_records x2 | iii x5; ii x2 (red in 1402) | `gate-full-final.log`:526-532 in session `6e6c0178`'s scratchpad |
| 1432 | 11-29 11:53 | quick | PP44 | save_holds_everything::every_field | iii | `gate-quick-e14b-1.log`:158 in session `20e37242`'s scratchpad |
| 1434 | 11-29 12:51 | quick | PP44 | offset::collapses[C1-C2-3.0], [A1-A2-5.0]; errors::raise_sites_counted | ii x3 (red in 1374) | `gate-quick-e14b-2.log`:211-213, the same scratchpad |
| 1481 | 12-01 06:47 | quick | PP47 | ui chunk2_commands::missing_selection; chunk3_parameters x2; chunk3_value_box::keyboard; chunk4_text::height | iii x5 | `pp47-e14d-quick-5.log`:384-388 |
| 1498 | 12-02 05:37 | quick | PP49 | flip_guard::stepped_edit_beside_8000 (a timing test) | iii | `pp49-e14c-quick-4.log`:144 |
| 1499 | 12-02 06:12 | quick | PP49 | the same test | i and ii (red in 1498) | `pp49-e14c-quick-5.log`:150 |

**30 failing tests in 12 runs; 8 of 30 (27 percent) failed in a changed or recently red test** (class i 2, class ii 7,
one test both); 22 in neither. In 4 of the 12 runs every failure was i or ii (1366, 1386, 1434, 1499), and 2 of 7 in
1414. Read the looser way, a test file the commits just after the run changed counting as changed (so the fix of the
failure counts), 15 of 30 (50 percent) and 7 of 12 runs: rows 1414 (the commits change only the "1.39.0" asserts),
1432 (the fix taught the test a new kind) and 1498 (the trace's wording is the base's) move to i. "Recently" is 3 days
here: Franklin A's U1 says "red in the last runs" and gives no span (`method-a-gating.md` section 11). Note: run 1481's
five failures are each traced "the test's window NOT active; ... foreground window 'Claude'"
(`.gate/trace/20261201-062431.log`:42-544), a focus failure rather than a code one; the same four files failed together
in screen run 1290 (11-23 21:05).

## (c) `python tools/gate_reach.py 30`, P4's before

Run once on 2026-12-04 at `df54820` (`python tools/gate_reach.py 30`, its whole output in `.gate/pp52-mr16-reach-30.txt`;
a first run under `tools/time_limit.py` ended with exit 3221225477, the access violation of the limit's stack sampler
in its child, S245 (7) and decision 543 (c), so the replay was run as it stands, 11.6 s). Each commit's own diff, so it
understates the live quick gate's width (Franklin C section 9).

| Commit | Changed in jjcad | Import map | The cut |
|---|---|---|---|
| 3110b55b | 4 | 273 files, 26.4 min | 183 files, 23.0 min |
| cc6b71a8 | 5 | 273 files, 26.4 min | 204 files, 23.5 min |
| e3c827c6 | 1 | 273 files, 26.4 min | 201 files, 23.4 min |
| d28923c3 | 6 | 273 files, 26.4 min | 204 files, 23.5 min |
| 33928707 | 2 | 273 files, 26.4 min | 189 files, 23.1 min |
| 8dfef2b9 | 4 | 273 files, 26.4 min | 273 files, 26.4 min |
| fbc12044 | 1 | 273 files, 26.4 min | 164 files, 22.3 min |
| c00e0302 | 1 | 273 files, 26.4 min | 189 files, 23.1 min |
| f35588b0 | 2 | 273 files, 26.4 min | 273 files, 26.4 min |
| 56b09bca | 2 | 273 files, 26.4 min | 273 files, 26.4 min |
| 19c28614 | 3 | 273 files, 26.4 min | 273 files, 26.4 min |
| 7b7296c5 | 9 | 273 files, 26.4 min | 262 files, 26.2 min |
| bd5d4620 | 1 | 231 files, 25.4 min | 36 files, 7.4 min |
| 24e50a81 | 3 | 231 files, 25.4 min | 45 files, 7.9 min |
| a2a1a80c | 1 | 231 files, 25.4 min | 36 files, 7.4 min |
| 7cdc3f2d | 5 | 231 files, 25.4 min | 231 files, 25.4 min |
| 81a3feb5 | 1 | 230 files, 25.4 min | 28 files, 4.9 min |
| d439601b | 7 | 231 files, 25.4 min | 231 files, 25.4 min |
| d4e5b0a0 | 1 | 200 files, 21.5 min | 304 files, 33.2 min |
| ab1f7a15 | 2 | 273 files, 26.4 min | 57 files, 10.8 min |
| 05b990eb | 1 | 273 files, 26.4 min | 273 files, 26.4 min |
| 85e0c86b | 8 | 273 files, 26.4 min | 321 files, 33.4 min |
| 38d28598 | 1 | 273 files, 26.4 min | 201 files, 23.4 min |
| 76098500 | 4 | 273 files, 26.4 min | 154 files, 22.8 min |
| 579a73bb | 4 | 273 files, 26.4 min | 273 files, 26.4 min |
| 31079a82 | 4 | 273 files, 26.4 min | 274 files, 26.6 min |
| 4cbf66cf | 1 | 246 files, 25.7 min | 247 files, 26.0 min |
| d9c63ac4 | 3 | 248 files, 25.7 min | 239 files, 25.5 min |
| 9ac3f94f | 2 | 230 files, 25.4 min | 169 files, 22.6 min |
| 534638d5 | 1 | 200 files, 21.5 min | 19 files, 3.3 min |

Mean of 30: **25.8 min by the import map, 21.7 min by the cut.**

## (d) The three long gaps' causes

Read from the session transcripts under `~/.claude/projects/C--Users-dwayn-Documents-jjcad/` (the line numbers are the
transcripts' own), `.gate/runs.jsonl` and the gate logs; ET is UTC-5.

| Gap | From, to | Length | Last before, first after | Cause |
|---|---|---|---|---|
| PP45 | 2026-11-29 22:56:43Z (17:56 ET) to 11-30 08:43:20Z (03:43 ET) | 9 h 46 min 37 s | transcript `fa78fbb7`, line 1185 (22:53:32Z) started `sketch_costs.py relocate` in the background with no time limit; the turn ended at line 1280 ("Only the relocate figure is still running"); Dwayne at line 1285: "are you stuck"; the log then read "one timing 17852334.7 ms", the spike still alive | **a session fault:** a turn ended on a background timing run of unknown length that was still running, so no notification came; decision 539 and `tools/time_limit.py` cure it. No gate ran in the gap (`runs.jsonl` goes from 11-29 17:28 to 11-30 04:17 ET) |
| PP47 | 2026-12-01 01:05:21Z (11-30 20:05 ET) to 08:21:48Z (12-01 03:21 ET) | 7 h 16 min 26 s | transcript `475c1d9e`, line 2200 Dwayne's "pause" during a background quick gate (started at line 2175); line 2207 wrote `.gate/dwayne-here`; line 2225 "ok start back up"; line 2232 removed it | **Dwayne's pause**, the quick gate's per-test hold (`tools.idle_input`'s `pytest_runtest_setup`) holding one test while `.gate/dwayne-here` stood: `.gate/pp47-e14d-quick.log` "26493.10s setup ...test_an_offset_distances_new_value_reaches_its_solve_as_a_changing_value[within the bound]"; `runs.jsonl` run `20261201-033052078085-31820`: 465.4 minutes, `waited` 0.0 (the hold is not counted as waiting: item M-R17's subject) |
| PP49 | 2026-12-02 00:24:42Z (12-01 19:24 ET) to 08:41:59Z (12-02 03:41 ET) | 8 h 17 min 17 s | transcript `cffd95fd`, line 1060 Dwayne's "pause" (19:17 ET) during a quick gate; its result came at line 1073 (3975 passed in 1649.76 s); line 1089 "Still paused"; line 1099 Dwayne's "start again"; commit `7b7296c` at 08:42:19Z | **Dwayne's pause**, the session idle as told, nothing running; `runs.jsonl` run `20261201-192437333400-35680` ends 19:24 ET, the next 12-02 04:24 ET |

Not readable: decision 539's "about five minutes" expected of PP45's run is not in the transcript's lines near the
launch. After each gap the first entry is Dwayne's message, with no summary of the context between.

## (e) Per-agent tokens and wall time, item-check

`python tools/usage_report.py --workflow <run id>`: each agent of a workflow run by the label the run gave it, its
model and effort, requests, tokens in (input, cached re-reads and cache writes of each request), cached re-reads,
output and wall time (its first request to its last). Held by
`tests/unit/test_usage_report.py::test_a_workflow_runs_agents_each_give_their_tokens_and_wall_time`. Recorded per item
from M-R20 on (P7's data; N1's wall time beside the tokens):

| Item | Run | Agent | Requests | Tokens in | Cached re-reads | Output | Wall |
|---|---|---|---|---|---|---|---|
| M-R20 | `wf_b6e21dd3-8b6` | hamilton, Opus 5.5 at xhigh | 85 | 13,691,463 | 13,453,047 | 92,876 | 964 s |
| M-R20 | `wf_b6e21dd3-8b6` | reviewer, Opus 5.5 at xhigh | 60 | 9,348,813 | 9,108,755 | 69,571 | 657 s |
| M-R20 | `wf_b6e21dd3-8b6` | verify hamilton 0 | 11 | 385,258 | 351,560 | 4,060 | 50 s |
| M-R20 | `wf_b6e21dd3-8b6` | verify reviewer 0 | 14 | 467,361 | 427,156 | 4,029 | 40 s |
| M-R20 | `wf_b6e21dd3-8b6` | verify reviewer 1 | 15 | 614,936 | 565,457 | 5,150 | 62 s |

The workflow's own run took 1,032 s for its five agents (the harness's notification, `duration_ms` 1032208).

## (f) Tokens and allowance per item (M3), and the spans of PP30 to PP50 (M4)

**M3.** `get_usage` at each item's start and pass (`tokensUsed`, the weekly allowances), and the session's requests
split by each item's window, `python tools/usage_report.py --session <id> --by-item [--name <the log's name>]`
(the window from the item's `start` line to its `pass` line in `docs/progress/log.md`; held by
`tests/unit/test_usage_report.py::test_a_sessions_usage_is_split_by_its_items_windows`). A workflow's agents
(item-check) are under `subagents/workflows/` and are counted by `--workflow`, not in the split.

| Item | At its start | At its pass | Its window's requests (`--by-item`) | Its item-check's agents (`--workflow`) |
|---|---|---|---|---|
| M-R20 | 142,132 tokens, 14 percent (the setup reading); weekly 2 percent, Fable 0 | 539,707 tokens, 54 percent; weekly 4 percent, Fable 2 | 126 requests (the session's alone; no subagent in the window but the workflow's), tokens in 51,904,628, cached re-reads 51,577,802, output 186,447; 2026-12-04 12:43Z to 15:24Z | 185 requests over five agents, tokens in 24,507,831, output 175,686 (section (e)) |
| M-R16 | 539,707 tokens, 54 percent; weekly 4 percent, Fable 2 | read at its pass, in session PP52's hand-off report | from 15:25Z, read at the hand-off | its item-check's run, read at the hand-off |

The session's own requests outside every item's window (setup and the first docs commit) were 25, tokens in 5,270,817,
output 12,585, read during M-R16 (`python tools/usage_report.py --session fb8d97a5 --by-item --name PP52`); the
session's whole line: Opus 5.5 at xhigh 171 requests, peak context 604,220 tokens, cached re-reads 68,619,493, output
230,101, its four subagents 104 requests at that reading.

**M4.** From the PP30 to PP50 reports (`docs/progress/reports/session-ppNN-report.md`, line given as `rNN:line`): none of
them reads `get_usage` at an item's own start, so "start" is the setup reading (decision 340), and a span includes any
decision or method commit between setup and the item.

| Session | Item | Start | Pass | Span | Source |
|---|---|---|---|---|---|
| PP30 (begun in PP29) | E25 | 14 | 72 | 58 (PP30's part; PP29's from 45 to "about 79") | r30:7, STATUS.md:532, r29:7 |
| PP31 | M-R12 | 14 | 41 | 27 | r31:7 |
| PP32 | E13 | 15 | 85 | 70 | r32:9 |
| PP33 | E19 | 13 | not given ("57 percent at its last gate") | the report: "taken 45 points" | r33:9, STATUS.md:577 |
| PP34 | E22 | 13 | 54 | 41 | r34:9, STATUS.md:590 |
| PP35 | E26 | 13 | 44 | 31 | r35:9 |
| PP36 | E27 | 13 | not given ("59 percent at E27's last commit") | the report: "about 45 points" | r36:9, STATUS.md:618 |
| PP37 to PP43 | E14 | 13 (PP37) | not given | not readable: seven sessions, no pass reading | r37:9, r43:9 |
| PP44 to PP46 | E14b | 13 (PP44) | 31 (PP46) | 18 (PP46's part) | r44:11, r46:7, r46:21-22 |
| PP46 | M-R13 | no reading (after E14b's pass at 31) | 51 | not readable; 20 at most | r46:7, r46:22-23 |
| PP46 | M-R14 | no reading (after M-R13's pass at 51) | 59 | not readable; 8 at most | r46:7, r46:23-24 |
| PP46 to PP48 | E14d | no reading | not given | not readable | r46:7, r46:25, r48:7 |
| PP49 | E14c | 13 | not given (56 after item-check round 1, 68 at the hand-off) | not readable | r49:7 |
| PP50 | E14e | 13 | 72 | 59 | r50:7 |

**Spans under 23 points: none of an item built whole in one session with both readings.** Under 23: E14b's PP46 part
(18), M-R13 (20 at most) and M-R14 (8 at most), the last two upper bounds with no start reading. Five whole items in one
session have both readings: M-R12 27, E13 70, E22 41, E26 31, E14e 59.

## (g) M1's own half: `get_usage` as returned, at setup and at each item's start

`mcp__ccd_session_mgmt__get_usage`'s `context` fields as returned in session PP52 (Opus 5.5 at xhigh, the window pinned
by `/autocompact 1M` at the session's start, decision 554 (g); `autoCompactEnabled` unset):

| When (2026-12-04) | `contextWindow` | `autoCompactsAtPercent` | `percentUsed` | `tokensUsed` | Weekly, all models | Weekly, Fable |
|---|---|---|---|---|---|---|
| setup, after the read-first list (decision 340); M-R20 started at 07:43 with no reading between | 1000000 | 97 | 14 | 142132 | 2 % | 0 % |
| before M-R20's full gate | 1000000 | 97 | 46 | 460051 | 2 % | 0 % |
| before M-R20's round 1 fixes | 1000000 | 97 | 49 | 490874 | 3 % | 1 % |
| after M-R20's second full gate | 1000000 | 97 | 53 | 534641 | 3 % | 2 % |
| M-R20 passed; M-R16's start | 1000000 | 97 | 54 | 539707 | 4 % | 2 % |
