# Build session PP43 report (Phase 2.5: decision 515; E14's mutant ledger closed, the hamilton check of its final code, E14 passed), 2026-11-29

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start: route B, as the prompt's header named it. The subagents ran as their agent files set them: `hamilton` (Opus 5.5 at the session's effort, two checks: the ledger's equivalents, with a second reading of one row, and E14's final code), `view-reader` (Opus 5.5 at medium, one reading); no `reviewer` round (tests and docs only, decision 138).

Usage: session claude-opus-5-5 at xhigh: 204 requests, peak context 578799 tokens, cached re-reads 75524449 tokens, output 238964 tokens; subagents claude-opus-5-5 at xhigh (2 agents): 159 requests, peak context 283722 tokens, cached re-reads 24490864 tokens, output 155970 tokens; subagents claude-opus-5-5 at medium (1 agent): 12 requests, peak context 36318 tokens, cached re-reads 207152 tokens, output 8339 tokens (python tools/usage_report.py --session PP43; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\c153d4a5-1f04-43c4-bbae-1615a6badf5d.jsonl)

The usage line was printed before the closing gate; what follows it is not in it.

Context: 13 percent after setup and the Read first list, 49 percent at the p25c1 run, 54 percent at the `hamilton` check of the final code, about 60 percent at the hand-off. No summary of the context.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `219b165` and Dwayne's record at `b1910ec` (S204, left alone); `tools/stream.py where`: main checkout on `phase-2-5`; `git status -sb` clean, no stash.
- The prompt: session PP42's, made by `tools/make_prompt.py` on `fa68d76` (E14, route B), delivered unchanged, as the planner file says.
- HEAD `219b165` level with origin, HEAD^ `fa68d76`; HEAD's run 1142 (46229980919): green; `python tools/run_count.py 46229980919`: 4584 passed (headless 3748 in 722.96 s, ui 836: shard 1 277 in 816.19 s, shard 2 280 in 923.95 s, shard 3 279 in 883.48 s), into PP42's row.
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 57.9 fps, 3 passed in 12.23s; quick gate: 13 passed in 13.73 s (docs only). No full gate at setup: `219b165`'s tree had its full record (4602 passed in 1731.04 s).
- Decision 515 recorded verbatim (the sha256 of its text `ba9a2cfc9ad01f8d3bb1af7dcbe56728ae130ea5d181eeca93a50e09bc5763ef`, as the planner file states), record only; E14 continued (`cee4ff6`).

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| E14 | passed (`items.py pass E14`), holding until Mr. Hamilton's own chat has read the final code (decision 473) | this session `11868ae`, `af1db16`, `f4a0c2c` (the pass); the item's 30 in `items.json` | full gate on `af1db16`'s tree: 4627 passed in 1737.44 s, no trace, the pointer unchanged; the ledger: of 517 mutants 467 killed, 35 equivalent, 8 boundary, 7 cannot compile; p25c1 by real input, the whole script: step 7 260 ms (limit 1000 ms), step 16 14.8 s (limit 180 s), every functional check ok |

E14's work this session (S227, S228). The mutation run on `31079a8` left 101 not killed (92 survived, 2 timed out, 7 errors). Each was run as itself against a named test (`.gate/pp43_killcheck.py`, which rebuilds the mutant over the checkout's file and puts it back; tables `.gate/pp43-kc1.md` to `-kc6.md`): 51 killed (43 by new tests or new checks in `test_judged_past_the_bound.py`, `test_count_kept.py` and `test_sketch_costs.py`, 6 by tests already there that the step's map never named, 2 timed out), 35 equivalent (15 carried from the 56-row table, 20 argued and read by the `hamilton` subagent), 8 boundary, 7 cannot compile (`compile()` of each a SyntaxError, `.gate/pp43-compile.log`). Where a mutant changed only a cost (a probe, a solve before a commit, the names' search's checks), a test of the cost killed it rather than an argument. The 13 hands-on views (9 that failed on their size alone, the whole run's shared launch since step 7 was added, S207 (3); step 16's 4 new ones) were read PASS at full size and promoted from the whole run.

## Reviews and checks

| Check | Verdict | What was done |
|---|---|---|
| `hamilton` on the ledger's equivalents (469 (c)) | 27 of 30 held at the first reading; rows 49 and 73 did not (a probe a piece and a round; the probe's time in the report); row 85 did not (inferred) | rows 49 and 73 killed by tests (`.gate/pp43-kc6.md`), with rows 44, 47 and 53; row 85's case put in its test and run 30 ways (`.gate/pp43-order1719.log`, "0 differing"); at a second reading row 85 held: 28 hold |
| `hamilton` on E14's final code (decision 514) | FLAG, no FAIL: 9 PASS, 6 FLAG | E14 passed; the FLAGs: rows 1, 3, 6 for the planner chat, row 2 named to it, row 4 corrected (88.9 minutes), row 5 the scratch checks' output kept (S228 (2)) |
| `view-reader` on p25c1's 13 views | 13 PASS, 0 FAIL, 0 UNSURE | the 9 differ from their goldens only in the Command panel's height and the window's bottom edge; recorded, reviewed and promoted (`tools/handson/goldens.json`) |
| `reviewer` | no round | tests and docs only (decision 138) |

Faults by finder (decision 478): the `hamilton` subagent 2 rows that did not hold (both killed by tests) and 6 FLAGs on the final code, among them the uncounted sentence's words for several pieces (row 3); the reviewer none (no round); the chat none. The session's own checks found the mutation step's mapping gap (S227 (3)) and 7 false survivors through it.

## Runs

| Run | Commit | Result |
|---|---|---|
| 1143 (46232897611) | `cee4ff6` | green, 3748 passed in 895.05 s |
| 1144 (46235194331) | `11868ae` | green, 3769 passed in 851.74 s |
| 1145 (46238727937) | `af1db16` | green, 3773 passed in 896.49 s |
| 1146 (46239082001) | `f4a0c2c` | green, 3773 passed in 738.25 s |

Local gates: `cee4ff6`'s quick, 13 passed in 13.66 s; `11868ae`'s quick, 141 passed in 51.29 s; `af1db16`'s full, 4627 passed in 1737.44 s; `f4a0c2c`'s quick, 347 passed in 131.87 s.

## Not done, and why

- Decisions 432 (b) and 433 (a)'s dry run: it needs the Workflow tool, which this harness runs only on Dwayne's own opt-in in his words; a planner file read from the repository is not one. The next session's first method step, its prompt carrying that opt-in or Dwayne starting it (S228 (3)).
- The uncounted sentence's words for several pieces (the `hamilton` subagent's row 3): a product-code change under a passed item, for the planner chat to place (E14b or an item of its own).
- The mutation step's mapping gap: left as it is (it adds false survivors, hides none), named for the planner chat (S227 (3)).

## Minors decided

- No reviewer notes this session. Noted for E14b (S227 (4)): a new dimension's add makes one whole-sketch solve before its commit and three or four in and after it; `judgement.py:167`'s mutant names the same with fewer checks where nothing is kept once every neighbour is dropped: a possible saving, not taken.
- Step 16's level, checking and held views show what their words do not name (the uncounted sentence and Count them after the answer; the step's own short level line): noted, the words unchanged (S227 (5)).

## Method changes

- None this session.

## Open points

- For the next session's first method step: decisions 432 (b) and 433 (a)'s dry run, with Dwayne's own opt-in for the Workflow tool (S228 (3)).
- For the planner chat: the `hamilton` subagent's FLAGs on E14's final code (S228 (2)): a failed quick solve past the bound still diagnosed on the window's thread (with P100; the figure not measured here); the uncounted sentence that adds several pieces' curves under "a piece" (two 1,001-curve imports would read "a piece of 2,002 curves"); a night's run that records no sha; ledger row 85 settled by a second reading on 30 runs, not by a kill.
- For the planner chat: the mutation step's map gives no test to the last line of a statement written over several lines (7 of E14's 101 were false survivors, S227 (3)); options: map each such line to its statement's first line's tests (a method item), or leave it to each item's ledger. The step took 88.9 minutes (5332.5 s) on E14's 1,209 lines, not 83 as PP42 wrote (decision 341).
- For the planner chat, decision 515's E14b: S227 (4)'s count of whole-sketch solves around one add, for its root cause.
- Carried for the planner chat: the sweep's `set_point` (S213 (6)); a hand-made file whose pattern's direction line or centre lies on one of its own copies (S213 (6)); `fits()` and `seat_dragged`'s whole-copy solves (P100). For Dwayne: the worktree record at `b1910ec` (S204); 7 p2c6b step 29 hands-on candidates pending in `golden_pending/handson` since 2026-11-24, not this session's.
