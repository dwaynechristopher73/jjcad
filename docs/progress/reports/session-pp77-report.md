# Build session PP77 report (Phase 2.5: E28 built on every path, its checks left), 2026-12-19

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the session's start, as the prompt's header names them (route B, decision 636); no change since.

Usage: session claude-opus-5-5 at xhigh: 210 requests, peak context 909488 tokens, cached re-reads 133352092 tokens, new input 866177 tokens, output 314979 tokens; no subagent (python tools/usage_report.py --session b4e38f82; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\b4e38f82-a250-4b37-8d0a-f62fb34b1cd5.jsonl)

**E28 is in progress, not passed.** `python tools/items.py list` prints "E28  in-progress route B session PP75,PP76,PP77 -                        Insert at speed". Its code is whole: every way a large drawing comes into the window runs by a job with its progress and Cancel and is shown by arrays, and decision 615 (e)'s rule is in force. Its hands-on step, its full gate as an item, the reviewer's round, Mr. Hamilton's check and the deep steps are not done; the session stopped on its context (decision 317).

## What was built

- **Setup** (`9ecb520`): run 1388's counts in PP76's closing row, E28 continued. The planner chat's file numbers no decision above 636.
- **The crash S353 (6) left open, rooted and cured** (`1fc4acf`, S354 (1)): Python's collector runs on whichever thread trips its count; a drawing is read on a thread of its own since item E15, and a collection there destroyed the Qt objects an earlier window had left, so the window's next event read freed memory. One collection forced on the reading thread crashed the next window both times tried, the same one on the main thread never (`tools/spikes/e28/force_cases.py`). With a window open the collector now runs on the window's thread alone (`jjcad/ui/collector.py`, `jjcad/core/collecting.py`). The worker had no part in the fault.
- **E28, its fifth part** (`e0f5f6b`, S354 (2) to (9)): the Insert dialogs read a large file by a job and show it as vertex arrays; a sketch of 5,000 curves or more is shown by arrays, finished or open; File > Open and an insert into the sketch being edited go by the insert's job; a command reads a large sketch's members again only where they changed, and a pick asks the curves near the pointer; the solve lets each piece's solver go; the rule of decision 615 (e); decision 635 (b)'s search, with the one maker it found (`sketch.drag`) refused in its own sentence; the spikes of PP75, PP76 and this session kept in `tools/spikes/e28/`.

## Measured at the SPEC's 10,000 characters (279,649 curves, the real window, this PC, one run)

| What | Figure |
|---|---|
| Read by its worker and shown | 12.2 s |
| Inserted whole, one undo step | 176.2 s |
| The window's longest wait, any phase | 0.24 s |
| Memory at its peak: the insert's worker, the app | 5.8 GB, 6.5 GB |

Into an open sketch 177.1 s and by File > Open 159.7 s, each timed once on the code before its last change (2 ms rests between the blocks a job's thread reads). The preview at 600 characters (16,779 curves) stood 808 ms on the window's thread before (S353) and 23 ms after; a mouse move over an open sketch of 11,165 curves 1,217 ms before and 18 ms after.

## Commits and gates

| Commit | Local gate |
|---|---|
| `9ecb520` setup | quick (docs): 13 passed in 14.64 s |
| `1fc4acf` E28: the collector on the window's thread alone | quick: 3736 passed in 1499.1 s |
| `0c41345` fix run 1390 | quick: 3735 passed in 1512.1 s |
| `e0f5f6b` E28: every path by a job, the arrays, the rule in force | quick: 4637 passed in 1995.3 s |
| `5b8f0a0` fix run 1392 | quick: 102 passed in 45.57 s |
| `33c9432` fix run 1393 | quick: 3555 passed in 1484.43 s |

`python tools/gate.py setup` chose the quick gate at the session's start: "quick: 13 passed in 15.15 s". Quick gates that failed and were mended before their commit: one on the collector test's first form and on a timing test this session's own measuring scripts disturbed (run alone, the slowest read 1.02 times the fastest); one on a helper's name the trace plugin wraps and a push counted outside a typed command; one on the model's field list. One was stopped by the session when run 1390 was read.

## Actions runs

| Run | Commit | Result |
|---|---|---|
| 1388 (50483119079) | `7890a22` | attempt 1, green, 5784 passed (PP76's closing commit, read at setup) |
| 1389 (50517674079) | `9ecb520` | attempt 1, green, 4917 passed in 2129.14 s |
| 1390 (50522129484) | `1fc4acf` | attempt 1, red: 4921 passed, 1 failed |
| 1391 (50531737601) | `0c41345` | attempt 1, green, 5790 passed |
| 1392 (50539836944) | `e0f5f6b` | attempt 1, red: 4946 passed, 1 failed |
| 1393 (50543262572) | `5b8f0a0` | attempt 1, red: headless 4947 passed, one ui shard's process crashed (Windows fatal exception: code 0xc0000374; a known issue since, fixed by `33c9432`) |
| 1394 (50550126744) | `33c9432` | attempt 1, green, 5826 passed (headless 4947 in 2150.24 s, ui 879: shard 1 291 in 917.46 s, shard 2 293 in 778.26 s, shard 3 295 in 720.72 s) |

Run 1390 was red on `tests/unit/test_errors.py`'s count of raises with no code (the collector's two, assertions since `0c41345`). Run 1392 was red on `tests/unit/test_app_data_guard.py`: a kept measuring script made a session with no data folder of its own; it takes one since `5b8f0a0`. The quick gate ran neither test file. Run 1393 was red on ui shard 3, whose process died with the heap damaged ("Windows fatal exception: code 0xc0000374"): the timer that follows a large drawing's job, new in `e0f5f6b`, belonged to nothing and put the job's box up on a window that had gone. Reproduced here by running the shard's order; the timer is the window's since `33c9432`. Each was read from the failed job's log. No cancelled or startup-failed run.

## The item's checks

- **Fail first.** 43 stubs, each failing the test it must (`.gate/pp77-failfirst-2.log` to `-4.log`), the pixel judgements with their subject drawn blank; seven passed or broke at the first run: three stubs were mended, and four tests were weaker than their words and were made stronger. The collector's test crashed the process on the code before it; the drag's test failed on the code as it was.
- **Pixels.** A sketch holding one of each thing it can show, by arrays and by shapes: 0 of 351,900 pixels differ.
- **Decision 635 (b)'s search:** 23,177 asks of two far numbers at once over every sketch command; one maker found, in 4 asks.
- **Not done:** no reviewer round, no check by Mr. Hamilton, no item-check (the Workflow tool was not used), no mutation, property, random or fuzz step, no hands-on run. Step 19 of `tools/handson/p25c1.py` is written and has never run.

## Settled entries and method changes

- S354 (E28): the crash's root and cure, what was built and why, the figures above, what is left.
- No method change. No use of Fable 5.2.

## Minors decided

- None: E28 has had no review round.

## For the planner chat

- E28's item routine from the closing commit (route B, decision 636), alone in its session: the hands-on step 19 run and its views read, the full gate, item-check on everything since the item's base `c05c03f`, the mutation step on its lines, the property, random and fuzz steps.
- Three red runs in two sessions (1386, 1390, 1392) came from test files the quick gate did not run, each reading the whole tree in some seconds; whether it should always run them is a method item's question.
- A change made in a sketch that holds a large insert, and a saved design that holds one opening, still solve and build on the window's thread (outside E28's line, S352 (9)). The app holds some 20 KB a curve, and a PC of 16 GB gives the insert's worker 8 GB at most.
