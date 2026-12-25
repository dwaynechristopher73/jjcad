# Build session PP81 report (Phase 2.5: E8d passed), 2026-12-25

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-6` at effort `xhigh` at the session's start. The prompt's header names route B's `claude-opus-5-5`; decision 642 settles the difference.

Usage: session claude-opus-5-6 at xhigh: 205 requests, peak context 848510 tokens, cached re-reads 125338215 tokens, new input 801743 tokens, output 231541 tokens; subagents claude-opus-5-6 at xhigh (2 agents): 55 requests, peak context 351452 tokens, cached re-reads 11601616 tokens, new input 673177 tokens, output 98360 tokens (python tools/usage_report.py --session 3c0ffd05; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\3c0ffd05-8d3c-432e-a119-b7e7178fc1fa.jsonl)

**E8d, the AI path opens and keeps a design whole, is passed at `65bc3d5`.** Through the MCP add-on a saved design opens with its bodies and sketches and is saved back as it was but for the edit; an export never takes the open design's place; what is unsaved when the client leaves is kept as a recovery copy. The fix decision 631 (c) asked for is built. It is not merged, so decision 631 (e) stands: no AI client on a real design through the MCP add-on yet.

## What was done

- **Setup** (`99462f9`): decision 645 recorded with its edit; run 1414's counts.
- **The item's seven parts** (`83275d9`, S362): one start for the window and the server; the refusal of an export to the design's own file, on every way in; the recovery copy by a schedule the window's timer and the server share, and once more at the server's end; the person's preferences read and never written; a path on a share or a drive no start folder is on refused from its text; a number no float holds refused in words; a log for each process.
- **The record of run 1416** (`394740e`): a hosted machine five times too slow.
- **The check's round** (`65bc3d5`, S363): the major, the FLAGs and the notes, each test first.

Found on the way: Windows takes `\??\UNC\server\share` as a share, and `\.\??\UNC\...` becomes it, so the first form of the path check still called the server (21 s waiting on an address that answers nothing). Two processes on one log lose 7 to 10 lines in a hundred when both write at once.

## Hands-on

`p25c1` step 6 by real input on the code of `65bc3d5`, in both directions: the window opens the server's design as before, then changes and saves it, and a second server opens that file with nothing to say and names Sketch1, Body1 and Body2. Every check ok, both views read at full size, PASS, in `handson_out/p25c1/REPORT.md`; no golden changed. Steps 17 and 19 read FAIL in the same report, from earlier runs: step 17 is S339 (12)'s, with its item placed by decision 641 (c); step 19's `step_19_inserting` is Cancel standing 6 px to the left when the step runs alone (PP79's report).

## The deep steps

| Step | Result | On |
|---|---|---|
| property | 6 passed in 158.43 s | the code of `83275d9` (night 20261225-074716) |
| mutation | 98 mutants, 89 killed, 9 that change nothing (a line each in `.gate/review/E8d-mutants.md`) | the code of `65bc3d5` |
| random order, fuzz | not run: no shared fixture and no importer changed; every command was asked with plus and minus 10**400 at each number it takes, 408 asks, no fault (`.gate/pp81-out/huge.txt`) | the code of `65bc3d5` |

A first mutation run was thrown away: 41 of its 88 kills were one recovery test that failed in an unmutated copy too, after a new test of this item that left a crash report open in the test process. That test was fixed before the first commit.

## The item check

| Round | Run | Reviewer | Mr. Hamilton | Tokens in, out |
|---|---|---|---|---|
| 1 on `83275d9` | wf_f37de584-e00 | no blocker, 1 major, 2 minors, 2 notes | no FAIL, 6 FLAGs, 3 notes | 12,274,793, 98,360 |

`tools/base_judge.py status E8d`: 0 checker paths changed. Every row is fixed or its record made good (S363); none is answered as not a defect. Mr. Hamilton could not compare the SPEC section with his private fix texts (Q1 to Q11, W1 to W5), and no more could this session. Tests changed with product code, named in the commits: `test_permission_classes.py`, `test_design_operations.py`, the four that name the API's version, `test_mcp_design.py`.

## Commits and gates

| Commit | Local gate |
|---|---|
| `99462f9` setup | quick (docs): 13 passed in 15.28 s |
| `83275d9` E8d | full: 6118 passed in 2143.43 s |
| `394740e` the record of run 1416 | quick (docs): 13 passed in 15.19 s |
| `65bc3d5` E8d, the check's round | full: 6124 passed in 2152.88 s; screen: 919 passed in 1506.13 s |
| the closing commit | full: its record is `.gate/records`' for its tree |

Gates that ended otherwise, each with its cause:

- A quick gate waited 32 minutes: a stuck Volume Down key sent input every 31 ms, read from Windows' own raw input. Dwayne was told by notification; the key was free again by about 08:15.
- That quick gate and a screen gate then failed one window test each (`test_export_dxf.py::test_esc_closes_...`): this session's own front holder had been started in the middle of it. Each trace names "foreground window 'front keep'" at the failure, and the times agree. With the holder started first the test passes in every gate.
- A full gate stopped on a real failure of this item, a `raise` with no code in the new log code (`test_errors.py`'s count); fixed before the first commit. The same failure had stood in the mutation copies and was wrongly put down to the copy.
- A full gate was stopped, its headless part green, to put the record of run 1416 out first.
- The first closing gate failed on one count, rightly: this item's window test of the two launches' session has no session a replay can compare, and such tests may only get fewer (22 against 21, decision 347). The two full gates before it had passed, since that file ran in their first phase and the count is made for each phase apart; the hosted shards split it the same way. The comparison is now a part of the launch's own test beside it (`tests/ui/test_relaunch.py`, seen failing on its stub again); it is a test-only change and rides in the closing commit. The counts that only rise: ui lowered from 919 to 918 there, with its line in `tests/rising_counts.txt` saying why; nothing the test checked is gone. A second closing gate stopped on that count before any test, until the line was written.
- `python tools/gate_tier.py E8d`'s three NOT TRACED lines are the gates this session stopped itself (06:55, in its wait before the first test; 08:25; 09:34), read by hand: the 08:25 one's failure is the one above, the others had none.

## Actions runs

| Run | On | Result |
|---|---|---|
| 1414 (51657028938) | `bac3dfb` | attempt 1, green, 6068 passed |
| 1415 (51778031638) | `99462f9` | attempt 1, green, 5170 passed in 1342.97 s, ui skipped |
| 1416 (51797532902) | `83275d9` | attempt 1, red: 14 timing tests failed, 1001 passed, cut at 45 minutes; the machine took 237 s to install the packages against 46 s, before a line of JJ CAD ran (STATUS.md's "Runs") |
| 1417 (51804276461) | `394740e` | attempt 1, green, 6100 passed, on the same code |
| 1418 (51808898935) | `65bc3d5` | attempt 1, green, 5205 passed in 1564.21 s, ui skipped |

## Usage by stage

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 4 (4, 0) | 397322 | 79770 | 2093 | 12 % |
| E8d: build | 138 (138, 0) | 75277725 | 593304 | 174750 | 72 % |
| E8d: item-check round 1 (wf_f37de584-e00) | 57 (2, 55) | 13041751 | 673972 | 98622 | 72 % |
| E8d: after round 1 (fixes) | 55 (55, 0) | 43189344 | 115276 | 47950 | 84 % |
| the hand-off | 6 (6, 0) | 5033689 | 12598 | 6486 | 85 % |
| all stages | 260 (205, 55) | 136939831 | 1474920 | 329901 | |

## Settled entries and method changes

S362 and S363. No method change logged. The mutation step ran by the session's own wrapper round the tool (`.gate/pp81_mutate_go.py`, `.gate/pp81_own.py`), as earlier sessions'.

## Minors decided

The round's two minors and five notes taken (S363).

## For the planner chat

- **The prompt made for PP82 holds a MERGE block**, since M-R36 is the last item listed; decision 645 asks for none before the items of decision 643 (e) are placed. It is not to be used as it stands.
- An export over another design's file, not the open one's, still goes through on a start that allows destructive commands (decision 307 (b); S362 (2)). The item's title says "an export never replaces a design".
- The SDK's client ends a server 2 s after it closes its input. The end copy takes 0.10 s for a sketch of 50,000 lines, but a call still running then is not waited for: what is kept is the loop's last copy, none in the first five minutes (S363 (8)).
- The replay rule's counts are made for each phase of a gate and each hosted shard apart, so a group can pass its most by one test and no gate sees it until a closing one.
- Nothing in the hosted job tells a machine too slow to judge from a fault: run 1416 used its whole 45 minutes.
- A second JJ CAD window writes `jjcad-2.log` now (S362 (7)).
- For Dwayne, standing: mutmut 3.x's leftovers in the venv; PyMsgBox's, PyScreeze's and pytweening's licence files; the worktree record at `b1910ec`; the hands-on candidates pending.
