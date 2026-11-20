# Session PP21's report: Phase 2.5, decision 361 built, E6b passed, 2026-11-19

Model: Opus 5.5 (`claude-opus-5-5`) at effort xhigh as read from the session at its start (`mcp__ccd_session_mgmt__get_session` on `self`, 2026-11-19: model `claude-opus-5-5`, effort `xhigh`), route B under decision 318, the level the prompt's header names; no other model or level.

Usage: session claude-opus-5-5 at xhigh: 388 requests, peak context 767023 tokens, cached re-reads 182794855 tokens, output 316926 tokens; subagents claude-opus-5-5 at xhigh (3 agents): 164 requests, peak context 248442 tokens, cached re-reads 19604603 tokens, output 141784 tokens; subagents claude-opus-5-5 at medium (2 agents): 5 requests, peak context 15111 tokens, cached re-reads 21208 tokens, output 5362 tokens (python tools/usage_report.py --session 00cf80b7; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\00cf80b7-2bc0-47cc-a1b9-16823e8b551f.jsonl)

M-R4's figures (decision 352): the session's first request (Dwayne's "remote later", which parked it) held 93,936 tokens (9.4 percent), and the pasted prompt's request 98,365 (9.8 percent), both read from the transcript by a scratch script; `get_usage` once, after setup and the Read first list (`.gate/read-first.md`, the KB index and the tricky-code index) and before the planner file, 137,751 tokens (13.8 percent): 43,815 tokens (4.4 percent) after the first request, 39,386 (3.9 percent) after the prompt's. Over 3 percent: this session's setup read HEAD's run, its counts and the gate records before the list, and looked into why the committed prompt named E8 where the pasted one named E23. Setup's end was not read apart (decision 340's one reading).

## For Dwayne first

| What | The line |
|---|---|
| Decision 361 built | every process a build session starts now has `JJCAD_DATA_DIR` = `C:\Users\dwayn\Documents\jjcad\.gate\appdata` (`.claude/settings.json`'s env; commit `eac8a2d`, M19). Read live: a new shell of this session has it and JJ CAD's `app_data_dir()` resolves there; a tab of the desktop app's Terminal panel reads none, so your own launches are unchanged. The session brief says at each start which folder the session's processes have |
| The first `--all` run did not hang, it crashed | at 13:34 the hands-on script's own process died (Windows' Application log, event 1000: access violation in winrt's own MSVCP140.dll); the app it had launched stayed open, holding its output pipe, so the run looked hung for hours. Root cause shown by script: the OCR's winrt and JJ CAD's core cannot share a process; p25c1 step 1's replay with no window now runs in a child process (`d8061c5`, S134). The run was stopped by ending the two app processes; no input was sent to the window; no key or button was held |
| What you see new | a refusal with a fix, such as Fillet on two lines that do not meet, now shows a small framed button after the sentence in the status bar, "Fix: extend both lines to their corner"; one click does it as one undo step |

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; the main checkout on `phase-2-5` at `3fd9c43`, and a second worktree, detached at `b1910ec`, in an earlier session's scratchpad folder (left as found); `tools/stream.py where`: main checkout |
| The tree | `git status -sb` clean, no stash; the Agent tool offered `reviewer`; the prompt's last line was there |
| HEAD | level with origin at `3fd9c43`, "P2.5: session PP20 hand-off: ..."; its parent `98dc813`, the header's branch sha |
| HEAD's run | 966 (44535044605), attempt 1, green, 3486 passed (headless 2723 in 606.97 s, ui 763: shard 1 256 in 744.02 s, shard 2 256 in 688.47 s, shard 3 251 in 662.96 s), read with `python tools/run_count.py 44535044605` |
| Renderer | `python -m pytest tests/ui/test_benchmark.py -s -q`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 7.17 s |
| Gate | `python tools/gate.py quick`: 13 passed in 11.41 s; no full gate at setup (PP20's closing commit has its full-gate record, tree `8d21b39`, 3504 passed in 1182.47 s, and its green run) |
| The prompt | the pasted prompt names E6b, E21 and E23 (body a0db0b280c70); the committed one named E8 in E23's place: the planner chat remade it after decisions 353 to 361; the pasted one was followed |

## The commits, their gates and their runs

| What | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 353 to 361 and their edits; run 966's counts | `6a83834` | quick (docs): 13 passed in 12.46 s | 967 (44577465412), attempt 1, green, 2723 passed in 527.46 s, ui skipped |
| Decision 361; M19 | `eac8a2d` | quick: 265 passed in 115.68 s | 968 (44578812020), attempt 1, green, 2725 passed in 628.08 s, ui skipped |
| S134: the replay with no window in a child | `d8061c5` | quick: 364 passed in 146.17 s | 969 (44620865688), attempt 1, green, 2728 passed in 629.08 s, ui skipped |
| E6b: codes, fixes, offer, decision 342 | `10d9177` | full: 3517 passed in 1191.56 s | 970 (44639664363), attempt 1, green, 2735 passed in 649.72 s, ui skipped |
| E6b: the straight slot; S135 to S137 | `bfbb83e` | quick: 2941 passed in 1039.8 s | 971 (44642216828), attempt 1, green, 2736 passed in 632.14 s, ui skipped |
| E6b: tests that kill the survivors | `3bdb065` | quick: 2943 passed in 1038.39 s | 972 (44648143644), attempt 1, green, 2738 passed in 531.27 s, ui skipped |
| E6b: the review's round 1; S138 | `145b8f5` | full: 3529 passed in 1190.39 s | 973 (44658662475), attempt 1, green, 2747 passed in 499.67 s, ui skipped |
| E6b: the review's round 2 (the Ellipse); S139 | `408c065` | quick: 760 passed in 365.65 s | 974 (44662134645), attempt 1, red: 1 failed, 2748 passed in 642.22 s (below) |
| The red run's fix (the fuzz harness's hang test) | `a76ddd9` | quick: 50 passed in 40.0 s | 975 (44670579844), attempt 1, green, 3513 passed (headless 2749 in 528.21 s, ui 764: shard 1 257 in 500.81 s, shard 2 257 in 558.45 s, shard 3 250 in 709.35 s) |
| E6b: the framed offer, four views promoted; S140; E6b passed | `42c2c72` | full: 3532 passed in 1193.55 s | 976 (44672852480), attempt 1, green, 2750 passed in 625.0 s, ui skipped |
| The closing commit | the closing commit | full on its tree before the report's copy (`.gate/records`, tree `9900181`): 3532 passed in 1194.72 s, no trace written, the pointer where it was; quick on the closing tree | read after the push, in the session's reply |

The red run: 974 (44662134645) on `408c065`, `tests/unit/test_fuzzing.py::test_a_reader_that_does_not_answer_in_time_is_a_hang_and_the_next_file_is_still_read`, "assert 'hang' in ('read', 'refused')" (`gh run view 44662134645 --log-failed`). Root cause: the harness's `Reader.read` counts the reader process's start within the first read's time limit, and the test kept its 1.5 s hang limit for the real reader; measured here, that first read takes 0.53 s, the next 0.001 s. Fixed in its own commit naming the run (`a76ddd9`), pushed before the unpushed E6b commit (set aside and brought back); the fix's own run is in the table above. Older than this session (item E20).

## E6b: every refusal coded, its fix offered

- The 18 refusal functions answer coded refusals (`errors.said`); eleven codes; the raise sites with only a general code 380 to 363 (`tests/unit/test_errors.py`); the editor's refusals and the window's keep their code and fixes (S135).
- The fixes: a Fillet on two lines that do not meet offers `sketch.extend` with the new `to` (both lines to their corner, one undo step); a conflict naming one item offers Delete, or Toggle Driven for a dimension; an over-constraining dimension offers itself driven (S136).
- The status bar shows the sentence unchanged with the first fix after it, a framed button one click runs (`StatusBar.offer`).
- Decision 342: `LINE_LIMIT`, the larger of the solver's and the profile graph's limits, for every create operation's lines: the Line, the three rectangles, the straight slot, the polygons, the Ellipse's half-axes (S137 to S139).
- Tests seen failing first: `.gate/pp21-e6b-stub-*.log`, `.gate/pp21-e6b-slot-failfirst.log`, `.gate/pp21-e6b-r1-failfirst.log`, `.gate/pp21-e6b-r2-failfirst.log`, `.gate/pp21-e6b-r3-stub.log`; the blanked proof (decision 330) for the offer's pixel check, "0 light pixels where the button stands".
- `python tools/items.py pass E6b`: "E6b passed: 10d9177, bfbb83e, 3bdb065, 145b8f5, 408c065, 42c2c72; full 3532 passed in 1193.55 s".

## The deep steps (decision 333)

- Mutation on E6b's changed core lines (`python tools/nightly.py --only mutation --lines-since d8061c5 --item E6b`): 143 mutants on 208 changed lines, 70 killed, 51 survived, 0 timed out, 22 not run, 1225.7 s (over 20 minutes: for the planner chat under decision 341). Nine survivors in new code killed by later tests, each applied as a STUB (`.gate/pp21-e6b-kill-*.log`); the rest answered in S138.
- The deep property run (`python tools/nightly.py --only property`): 4 passed in 168.22 s.
- Not run: the random-order step (no shared fixture changed) and the importer fuzz (no importer changed).

## The review (decisions 138 and 323)

- Round 1 on `d8061c5..3bdb065`: 1 blocker, 6 majors; fixed test first in `145b8f5`, major 7 answered (S138).
- Round 2 on the blocker's fix: 1 blocker (the Ellipse's half-axes), fixed test first in `408c065` (S139).
- Round 3 on that fix: PASS (S140).

## Hands-on (real input)

- `--all` at 12:35: the script's process crashed at p25c1 step 1 (S134).
- `--chunk p25c1` after the fix: 3 of 3 steps PASS, step 1's replay "they differ at: nothing".
- `--all` at 16:44: 8 of 8 chunks in 64.3 min; 127 steps PASS, 0 FAIL, 50 NEEDS-HUMAN; 709 views PASS, 0 FAIL, 0 NEW-VIEW; no stop. Decision 361's reviewed run of S129's hands-on change.
- `--all` at 19:44 on E6b: 8 of 8 chunks in 59.4 min; p2c6 step 15's view changed by the offer (major 6), p25c1 step 4 new.
- After the fixes: p2c6 whole and p25c1 whole, every check passing; p25c1 step 4 PASS. Promoted on purpose, each read at full size and zoomed: `p25c1.step_04_offer`, `p25c1.step_04_fixed`, `p25c1.step_04_undone` (new) and `p2c6.step_15_not_meeting` (the offer beside its refusal; the changed pixels x 515 to 743, y 546 to 563, the status bar strip alone).

## Minors decided

- Round 1 (S138): notes 2 (a stale comment), 3 (`offered()` read by the probe), 4 (a fix's fault to the window's box), 13 (a docstring) taken; 1, 5 to 12 answered.
- Round 2 (S139): notes 1 to 3 answered (a script's typed length to E23).
- Round 3 (S140): note 3 taken (the Ellipse just over the limit is made); notes 1 and 2 answered.
- The view reading's note (the offer read as plain text): taken, framed and fitted inside the bar.

## Method changes

- M19 (`eac8a2d`): a build session's processes keep JJ CAD's data in `.gate/appdata` (`.claude/settings.json`'s env), the brief's line showing it (decision 361).

## Session-settled entries

S134 (the hands-on crash), S135 (the codes and the figure 363), S136 (the fixes and Extend's `to`), S137 (decision 342), S138 to S140 (the three review rounds).

## Open points

- For the planner chat: S136 (a command's version when it gains an optional value); decision 341 (the mutation step's 1225.7 s); S134 (a dead hands-on script leaves its app open).
- For E23's builder: a script's typed length under `LINE_LIMIT`; the refusal functions' sentences held by no test.
- For Dwayne: the scheduled task jjcad-nightly is still switched on though decision 333 retired it.
