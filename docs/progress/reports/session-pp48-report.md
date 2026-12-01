# Build session PP48 report (Phase 2.5: E14d passed), 2026-12-01

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5` at effort `xhigh` at the start (the session was opened parked, "hold spot for remote work", on `claude-opus-5`); the harness's model line named Opus 5.5 (`claude-opus-5-5`) once Dwayne's prompt arrived, and every request of the work ran on it at xhigh, as the usage line shows. Told to Dwayne before the first item.

Usage: session claude-opus-5 at xhigh: 4 requests, peak context 101710 tokens, cached re-reads 358996 tokens, output 1656 tokens; session claude-opus-5-5 at xhigh: 214 requests, peak context 529431 tokens, cached re-reads 72495559 tokens, output 216651 tokens; no subagent (python tools/usage_report.py --session 5ee00e58; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\5ee00e58-410f-484d-946d-f558097b6f00.jsonl)

The usage line was printed before the closing gate; `item-check`'s agents are counted in its run record (below). Context: 14 percent after setup, 35 percent at round 3's commit, 50 percent at step 17's commit, about 56 percent at the hand-off. No summary of the context.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `fb29f6b` and Dwayne's record at `b1910ec` (detached, in another session's scratchpad, S204); `tools/stream.py where`: main checkout on `phase-2-5`, exit 0; the tree clean, no stash. The Agent tool offers `reviewer`; the prompt's last line arrived.
- HEAD `fb29f6b` level with origin, its subject PP47's hand-off, HEAD^ `a2a1a80`; run 1182 (46651470660), attempt 1, green, 4753 passed (headless 3905 in 867.72 s, ui 848: shard 1 281 in 703.08 s, shard 2 284 in 936.87 s, shard 3 283 in 714.03 s), read with `python tools/run_count.py 46651470660` into PP47's row.
- Install clean (`Successfully installed jjcad-0.0.1`); renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps, 3 passed in 12.21s; quick gate: 13 passed in 13.8 s (docs only). No full gate at setup: `fb29f6b`'s tree `7769bfa` had its full record (4771 passed in 1729.39 s) and its green run.
- The planner chat's file numbers nothing above 541: no decision recorded (`bd937ba`).

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| E14d | **passed** | `d439601`, `81a3feb`, `7cdc3f2`, `a2a1a80` (PP47); `24e50a8`, `bd5d462`, `85af0fc` (PP48) | full gate on `85af0fc`'s tree: 4783 passed in 1740.31 s; `items.py pass E14d`: "E14d passed: d439601, 81a3feb, 7cdc3f2, a2a1a80, 24e50a8, bd5d462, 85af0fc; full 4783 passed in 1740.31 s" |

## Commits and runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `bd937ba` | run 1182's counts; E14d continued | quick (docs): 13 passed in 13.56 s | 1183 (46659966794), attempt 1, green, 3905 passed in 702.96 s, ui skipped |
| `24e50a8` | item-check round 3 and S248's five FLAGs (S249) | quick: 2857 passed in 1372.26 s | 1184 (46675970459), attempt 1, green, 3912 passed in 789.18 s, ui skipped |
| `bd5d462` | the mutation step's survivors (S250) | quick: 2861 passed in 1374.91 s | 1185 (46685680591), attempt 1, green, 3916 passed in 528.64 s, ui skipped |
| `85af0fc` | `p25c1` step 17 (S251) | quick: 2963 passed in 1406.4 s; screen: 866 passed in 1134.79 s; full: 4783 passed in 1740.31 s | 1186 (46695283045), attempt 1, green, 3917 passed in 652.12 s, ui skipped |

Each commit was gated before it in a command of its own and pushed alone by its full sha.

## E14d: what changed this session

- `judgement.relocate`: each of the cut's tables made a set once (S248 (4)).
- `relocate.stuck` and `_kept_alone`: the sketch read once for every candidate (`_AloneIndex`); an owner a Fix holds whole held in the confirming solve, as the piece's own solve holds it; no constraint names an item, so only driving dimensions are read as naming one (S248 (5), S250).
- `move._relocated`: the held-short search stops before a share of at most `HELD_LEAST`, which is refused whatever it reads (the same answer, S249 (5) (c)).
- Words: `settle`'s comment and `judgement.relocate`'s docstring (round 3 row 2).
- Tests: eight new or strengthened for round 3 and S248 (S249), four for the survivors (S250), each seen failing on its stub or mutant.
- `p25c1` step 17: its own 2,000-segment design (`tests/data/free_outline_2000.jjcad`, `make_free_outline.py --long`) and an undo step first (S251).

## Figures

| Figure | Before | After | Evidence |
|---|---|---|---|
| S244's held solve, 2,000 segments (`relocate.settle`), the faster of two | more than 600 s (S244) | 16,236.0 ms (the slower 16,429.7 ms) | `.gate/pp48-e14d-relocate.log` |
| a Rotate past the bound, alone: the window's thread (the look plus the run with the answer) | more than 600 s | 2,814.7 ms (64.2 ms and 2,750.5 ms) | `.gate/pp48-e14d-relocate.log` |
| the same, beside an 8,000-segment import: the window's thread | more than 600 s | 29,245.9 ms (310.9 ms and 28,934.9 ms) | `.gate/pp48-e14d-relocate.log` |
| the worker's own run, alone and beside the import | none | 16,304.0 ms and 16,466.0 ms | `.gate/pp48-e14d-relocate.log` |
| a held-short translate beside the import, at once | 8,961.0 ms (PP47) | 6,978.4 ms (the slower 7,148.0 ms) | `.gate/pp48-e14d-row9.log` |
| the confirming solves of a held-short translate of a fixed outline's whole offset copy, 40 segments (one timing) | 30,688.3 ms | 454.1 ms | `.gate/pp48-e14d-confirm-b-phases.log`, `.gate/pp48-e14d-confirm-b-after.log` |
| that move, 80 segments, within the bound (one timing) | 155,100.3 ms | 1,263.7 ms | `.gate/pp48-e14d-confirm-b-phases.log`, `.gate/pp48-e14d-confirm-b-final.log` |
| that move, 500 segments, past the bound: the worker's operation (one timing) | more than 1,200 s (lower bound) | 60,490.5 ms (58,478.4 ms of it the confirming solves) | `.gate/pp48-e14d-confirm-cost.log`, `.gate/pp48-e14d-confirm-b-final.log` |
| the confirming solves of a Rotate of a 1,000-line chain held level or plumb, the faster of two | 156.3 ms | 46.9 ms | `.gate/pp48-e14d-confirm-cost.log` |

Round 1's fix's after figures (S248 (6)): S244's held solve 16,347.1 ms, the window's thread 2,831.5 ms alone and 28,919.3 ms beside the import, the worker 16,310.2 and 16,788.3 ms (`.gate/pp47-e14d-relocate-3.log`); the held-short translate beside the import 6,752.7 ms (`.gate/pp47-e14d-row9-after.log`).

For the planner chat (decisions 533 and 534, a figure past 1 s on the window's thread with its profile): the runs with the answer are the region split's `regions._prune` (PP47's cProfile, `.gate/pp47-e14d-take-profile-alone.log`, `.gate/pp47-e14d-take-profile.log`) and the held-short translate beside the import the commit's whole-sketch passes (`.gate/pp47-e14d-short-profile-after.log`), E14c's; the held-short translate of a fixed outline's copy is PlaneGCS's own time in its confirming solves (one at 160 segments 158.8 ms, 149 ms of it in PlaneGCS's `solve` with every parameter held; `.gate/pp48-e14d-confirm-b-profile.log` at 80 before the search's floor). No worker time passed decision 539's limit.

## Deep steps

- Mutation on the fixes' core lines since `81a3feb`: 68 mutants, 58 killed, 10 survived, 0 not run, 1,003.6 s on 8 workers (`.gate/pp48-e14d-mutation-1.log`); 6 killed by tests seen failing on their own mutants, 1 line removed, 3 changing nothing (`.gate/pp48-e14d-killcheck.md`, S250).
- Property: 6 passed in 164.91s, 0 defects (`.gate/pp48-e14d-property.log`). Random-order and fuzz: not run (no shared fixture, no importer changed).

## item-check

| Round | Run | Reviewer | Mr. Hamilton | Verifiers | Ends |
|---|---|---|---|---|---|
| 3, on `a2a1a80` | `wf_111837ed-333` | PASS: notes only | FLAG (4 FLAGs), no FAIL, 4 PASS | 3, each finding stands | S249: rows 2, 3 and 4 taken test first in `24e50a8`; row 1 answered (U132's refusal, decision 353, held by a test; for the planner chat) |

Round 3's tokens (its run record): 5 agents, in 19568267, out 308973. Mr. Hamilton's verdict on E14d: FLAG in round 3, no FAIL; his round-1 FAIL recorded fixed at `7cdc3f2`. Round 3's FLAGs the reviewer did not raise as findings: 4, each confirmed and taken or answered (S249). The reviewer's notes, decided: 17 and 18 stand as notes; 7 with row 1; 8, 9 and 10 with rows 2, 3 and 4; 11 and 13 answered; 12's guard not taken (S249).

## Hands-on

`p25c1` step 17 by real input (`python tools/handson_check.py --chunk p25c1 --steps 17`), three runs: FAIL (`.gate/pp48-e14d-step17.log`: the 1,000-segment check ended before the step's Ctrl+Z), FAIL (`-step17-2.log`: "Nothing to undo", no undo step), PASS (`-step17-3.log`: every check ok, the move made 18.3 s after OK); the third run's six views read at full size, each PASS (S251). None promoted (decision 536 (b)).

## S-entries and method changes

- S249 (round 3 and S248's FLAGs), S250 (the survivors), S251 (step 17).
- Method changes: none.

## Goldens

None promoted, none changed. Step 17's six candidates wait in `golden_pending/handson` for a whole `p25c1` run (decision 536 (b)).

## Open points

- For the planner chat: U132's question (S249 row 1); the window's thread past 1 s (S245 (6), S247 (9), S249 (5)); a failed held solve past the bound no constant decides (S247 (10)); the sampler's crash (S245 (7)); Create Copy's commit path past the bound (S247 (12)); ordinals past ten (S247 (23)).
- For Dwayne: the record at `b1910ec` (S204); candidates pending (decision 536 (b)).
