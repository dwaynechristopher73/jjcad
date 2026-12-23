# Build session PP78 report (Phase 2.5: E28 through its first item check, not passed), 2026-12-22

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the session's start (2026-12-20), as the prompt's header names them (route B, decision 636). On 2026-12-22, after the app's restart, it read `claude-opus-5-6` at `xhigh`; Dwayne was told in the same turn and the session went on at his "carry on".

Usage: session claude-opus-5-5 at xhigh: 180 requests, peak context 738770 tokens, cached re-reads 93277945 tokens, new input 753165 tokens, output 177316 tokens; session claude-opus-5-6 at xhigh: 35 requests, peak context 849079 tokens, cached re-reads 27176865 tokens, new input 806135 tokens, output 57141 tokens; subagents claude-opus-5-6 at xhigh (2 agents): 72 requests, peak context 528005 tokens, cached re-reads 20424796 tokens, new input 1044764 tokens, output 120274 tokens (python tools/usage_report.py --session 0ce8e952; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\0ce8e952-4a9f-48c8-8e02-373e496f0b82.jsonl)

**E28 is in progress, not passed.** Its first item check found 2 blockers, 7 majors and 3 Hamilton FAILs; they are fixed test first in `25d0bb3`, and a further round on the fixes (decision 323), the points S356 (9) to (15) lists and the item's closing steps are the next session's. The session stopped there on its context (decision 317), 85 percent used at its last reading before the hand-off.

## What was done

- **Setup** (`a5c011a`): decisions 637 to 640 recorded with their edits; run 1395's counts. E28 alone (decision 640 (a)).
- **Before the check** (`8f86547`, S355 (1) to (3)): the status bar follows one large file at a time; a drawing goes in as its job read it; hands-on steps 8 and 19 by real input, step 19's four views read at full size and promoted.
- **The mutation step** (`b55fba1`, S355 (4) to (6)): a layer that holds one circle was read as having no size, and an Insert DXF by layers was refused whole; cured. 667 mutants, 660 judged, none left to run: 491 killed by the suite as it stood, 115 by tests written for them, 3 by never ending, 7 on dead code taken out, 44 that change nothing.
- **The item check** (run wf_0955f563-91a on `b55fba1`): the reviewer 2 blockers, 7 majors, 1 minor, 3 notes; Mr. Hamilton 3 FAILs, 10 FLAGs. S356 gives each one's end.
- **Its fixes** (`25d0bb3`, S356): both blockers, the three FAILs, the majors and FLAGs 4 and 10, with two faults the fixes' own tests found and neither lens did: the next edit that met a corner of a drawing a worker had inserted was refused, and a refused edit left the worker's build on the sketch.

## Hands-on

The whole of `p25c1` by real input on `8f86547`'s code: step 19 PASS (the ViewCube 67 ms after a click while the insert ran, Cancel 259 ms, 279,649 curves in 163 s as one undo step), step 8 PASS, 46 of 46 views with a golden the same. Goldens promoted: `p25c1.step_19_preview`, `step_19_inserting`, `step_19_inserted`, `step_19_letters`, all new, their cause the new step. Step 17 failed on its first pass the check of S339 (12), E14d's.

## Commits and gates

| Commit | Local gate |
|---|---|
| `a5c011a` setup | quick (docs): 13 passed in 15.12 s |
| `8f86547` E28: one file in the status bar, step 19 | quick: 3836 passed in 1589.28 s |
| `b55fba1` E28: a circle's own size, the mutation step | full: 5890 passed in 1957.5 s |
| `25d0bb3` E28: the item check's first round | quick: 4285 passed in 2081.18 s |

Three full gates before `b55fba1`'s did not count: one failed on a test with no row in the timing table, one was stopped for the same, one ended with the app's restart while it was paused for Dwayne. The deep steps on `b55fba1`'s product code (night 20261220-122831): property 6 passed, random order 6 passed, fuzz 202 passed, 0 defects.

## Actions runs

| Run | Commit | Result |
|---|---|---|
| 1395 (50557125601) | `d238f3e1f5` | attempt 1, green, 5826 passed (PP77's closing commit, read at setup) |
| 1396 (50626691914) | `a5c011a` | attempt 1, green, 4947 passed in 1689.34 s |
| 1397 (50632891371) | `8f86547` | attempt 1, green, 4950 passed in 2051.33 s |
| 1398 (51131843599) | `b55fba1` | attempt 1, green, 4988 passed in 1600.71 s |
| 1399 (51145843305) | `25d0bb3` | attempt 1, green, 4996 passed in 2005.44 s |
| 1400 (51201828945) | `25d0bb3` | attempt 1, green, 5891 passed (headless 4996 in 1791.84 s, ui 895: shard 1 297 in 928.77 s, shard 2 298 in 856.12 s, shard 3 300 in 776.7 s) |
| 1401 (51201858651) | `25d0bb3` | attempt 1, green, 5891 passed (headless 4996 in 1747.42 s, ui 895: shard 1 297 in 652.21 s, shard 2 298 in 946.75 s, shard 3 300 in 768.91 s) |

Runs 1400 and 1401, and a third still going at this writing, are manual runs Dwayne started to record the UI tests' durations: the first closing gate failed on `test_ui_durations.py` (817 of 913 UI tests named, under nine tenths). `tests/ui/.test_durations` is run 1400's now, 894 named.

## Settled entries and method changes

- S355 and S356. No method change logged. No use of Fable 5.2: the check's two lenses read Opus 5.6 at xhigh, as the session did by then.

## Minors decided

- The reviewer's minor was taken with FAIL 3. Its three notes and Mr. Hamilton's note on `Spans.SMALLEST` go to the next session with S356.

## For the planner chat

- E28 again, alone, from the closing commit: S356 (9) to (15), a round on the fixes, the item's closing steps.
- `tools/mutate_lines.py` (a checker's file, not changed): it judges no line that only a worker process runs, maps every test again for each part, and leaves no report when decision 539's 40 minutes stop it (S355 (6)): a method item.
- `p25c1` step 17 fails one check in every whole run since PP70 (S339 (12)).
