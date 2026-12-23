# Build session PP79 report (Phase 2.5: E28 passed), 2026-12-23

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-6` at effort `xhigh` at the session's start. The prompt's header names route B's `claude-opus-5-5`; decision 642 settles the difference (every route B session on Opus 5.6 at xhigh from now), and Dwayne was told before the first item.

Usage: session claude-opus-5-6 at xhigh: 153 requests, peak context 824623 tokens, cached re-reads 93942544 tokens, new input 781465 tokens, output 213715 tokens; subagents claude-opus-5-6 at xhigh (2 agents): 52 requests, peak context 506551 tokens, cached re-reads 14229396 tokens, new input 921007 tokens, output 109529 tokens (python tools/usage_report.py --session 505ab876; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\505ab876-bc51-4ee3-ae26-9f364b3704ca.jsonl)

**E28, Insert at speed, is passed at `ac54f8b`.** A large SVG or DXF is read, shown, inserted and opened by jobs with progress and Cancel, the window answering; a 10,000-character text drawn glyph by glyph (279,649 curves) inserts whole; decision 615 (e)'s rule is in force for both readers.

## What was done

- **Setup** (`922a49f`): decisions 641 and 642 recorded with their edits; run 1403's counts. E28 alone.
- **What the first check left** (`eff6516`, S357): J6 weighed, no cap on a file's size; the region split compared with the old one over 18,000 drawings, splines, ellipses and text at three sizes among them, none differing; an insert into a sketch that is large already no longer stands the window at OK (2.5 s and 0.9 s before, 12 ms after) nor for long as it is taken in (898 ms before, 561 ms after, at 139,817 curves into as many); what a file draws once is one thing for both readers; the app's memory 6.43 GB with the text and 1.87 GB after File > New, the same the second time; the two show boxes judged on pixels.
- **The second round of the item check** (run wf_e008033a-1d5 on `eff6516`): the reviewer no blocker, 3 majors, a minor, three notes; Mr. Hamilton 2 FAILs, 3 FLAGs; both of round 1's blockers and his three FAILs closed. All of round 2's were real.
- **Its fixes** (`ac54f8b`, S358), each test first: the session's own cure for a fine hatch had made every ordinary hatch cost the square of its lines, and its test could not see it; a large drawing opened by File > Open was given to a full collector pass on the window's thread; the show boxes went wrong after an undo and a redo and had the next command build the sketch again; a dialog closed as its read ended kept its drawing.

## Hands-on

`p25c1` step 19 by real input on `ac54f8b`'s code, run alone: every check of the app PASS (the ViewCube 67 ms after a click while the insert ran, Cancel 411 ms, 279,649 curves in 169 s as one undo step). Three of its four views match their goldens; `step_19_inserting` reads FAIL against its golden by Cancel standing 6 px to the left, which is how a run of the step alone lays the status bar out: not a pixel differs from PP78's lone run. Read at full size: PASS. No golden changed; the candidate it left is of a lone run and is not to be promoted.

## The deep steps

On `eff6516`: property 6 passed; random order, seed 194772 fails and the 40 seeds after it pass; fuzz 200 passed, 2 failed on three files. Each of the four was tried on `c05c03f`, the code before the item, and fails there the same (`.gate/pp79-older.log`; the STEP file 11 times of 36 on both codes), so none is E28's. The first of them matters to a user: a changed design file whose damaged spline crashes the app as it opens. They are Q30 and Q31, and S358 (1) puts them to the planner chat; the three files are in `.gate/pp79-fuzz/`.

The mutation step on the core lines changed since the first check, in two parts: 119 mutants, 113 killed, 6 that change nothing; 55 mutants, 51 killed, 4 that change nothing (`.gate/review/E28-mutants.md`). The deep steps were not run again on `ac54f8b`; its split was compared again over the 18,000 drawings.

## Commits and gates

| Commit | Local gate |
|---|---|
| `922a49f` setup | quick (docs): 13 passed in 15.07 s |
| `eff6516` E28: what the first check left | full: 5930 passed in 2131.69 s |
| `ac54f8b` E28: the second round's findings | full: 5941 passed in 2203.93 s |
| `18eabc7` the first closing commit | full: 5941 passed in 2096.57 s |
| `14e160b` fix of run 1407 | quick: 1022 passed in 96.88 s; the UI suite at 1024x728: 916 passed in 1491.27 s |

The first full gate on `eff6516`'s change failed two tests of `test_timing_marker.py`, on a new test that compared a clock to a limit, and was stopped; the comparison was taken out.

## Actions runs

| Run | Commit | Result |
|---|---|---|
| 1403 (51213962203) | `9aab017` | attempt 1, green, 5891 passed (PP78's closing commit, read at setup) |
| 1404 (51316037678) | `922a49f` | attempt 1, green, 4996 passed in 2023.19 s |
| 1405 (51336370969) | `eff6516` | attempt 1, green, 5015 passed in 2177.22 s |
| 1406 (51369017917) | `ac54f8b` | attempt 1, green, 5025 passed in 2079.77 s |
| 1407 (51386048127) | `18eabc7` | attempt 1, red: ui shard 3, one test of this session |
| 1408 (51400351415) | `14e160b` | attempt 1, green, 5923 passed (headless 5025 in 1796.54 s, ui 898: shard 1 294 in 889.13 s, shard 2 308 in 938.75 s, shard 3 296 in 645.51 s) |

Run 1407's cause: `test_large_sketch_shown.py::test_show_points_and_show_profile_hide_and_show_a_large_sketchs_points_and_fill` was at fault and not the app: it read the profile's fill on a line of the sketch's grid, whose step on the runner's smaller canvas is 10 mm; the app was right. **The session's miss:** the item routine's step 4, the UI suite at 1024x728, was not run at E28's pass and would have found it; it was run on the fix.

## Usage by stage

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 7 (7, 0) | 799371 | 125541 | 4477 | 17 % |
| E28: build | 98 (98, 0) | 55729226 | 538608 | 139825 | 71 % |
| E28: item-check round 1 of this session (wf_e008033a-1d5) | 54 (2, 52) | 15646827 | 925249 | 110544 | 71 % |
| E28: after round 1 of this session (fixes) | 35 (35, 0) | 27034759 | 96520 | 56139 | 81 % |
| the hand-off | 11 (11, 0) | 8961757 | 16554 | 12259 | 82 % |
| all stages | 205 (153, 52) | 108171940 | 1702472 | 323244 | |

## Settled entries and method changes

- S357 and S358. No method change logged. No use of Fable 5.2.

## Minors decided

- Round 2's minor and the reviewer's three notes were taken in `ac54f8b`. Round 1's note on a cancel sent straight after a start: left, the kill after 0.3 s ends such a job.

## For the planner chat

- `items.py pass` takes an item that changed a file under `tests/ui` with no small-screen record: a check there would hold the routine's step 4 (S358 (5)).
- The next prompt (`docs/research/next-session-prompt.md`) holds M-R36 with its MERGE block, the only item left to do in `items.json`: decision 640 (a) places items ahead of it and decision 641 allows no close-out yet, so it is to be made again once they are in. Its header still names `claude-opus-5-5` (`tools/routes.py`, decision 642's method item).
- The four faults older than E28 (S358 (1)): an item of their own, the crash on opening a damaged design first.
- Outside E28's line (S358 (3)): letting go of a design that holds a large drawing stands the window, 0.4 s at 55,929 curves; the STEP import's ended job keeps its bodies.
- The 10,000-character text into a sketch that holds as many was not run: it would take about all of this PC's memory (S357 (3)).
- Mr. Hamilton's answer to decision 641 (d): S356's two faults do not raise decision 478's count.
