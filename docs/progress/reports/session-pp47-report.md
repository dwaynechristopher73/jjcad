# Build session PP47 report (Phase 2.5: E14d built, its mutation ledger and two item-check rounds; E14d in progress), 2026-12-01

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5` at effort `xhigh` at the start; Dwayne typed `/model claude-opus-5-5` (he had picked the wrong model) and `get_session` then read `claude-opus-5-5` at effort `xhigh`, before any item. The session's first five requests (the WHERE YOU RUN guard and the setup's checks) ran on `claude-opus-5`.

Usage: session claude-opus-5 at xhigh: 5 requests, peak context 107409 tokens, cached re-reads 463218 tokens, output 2626 tokens; session claude-opus-5-5 at xhigh: 325 requests, peak context 729271 tokens, cached re-reads 146145049 tokens, output 314286 tokens; no subagent (python tools/usage_report.py --session 475c1d9e; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\475c1d9e-1ae4-4490-89b4-00dea21eb65e.jsonl)

The usage line was printed before the hand-off's files and the closing gate; the two `item-check` runs' agents are counted in their own run records (below). Context: 14 percent after setup, 58 percent at the survivors' commit, 68 percent at round 1's commit, about 84 percent at the hand-off. No summary of the context.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `265c163` and Dwayne's record at `b1910ec`; `tools/stream.py where`: main checkout on `phase-2-5`; the tree clean, no stash.
- HEAD `265c163` level with origin, HEAD^ `68ca950`; run 1176 (46534104602), attempt 1, green, 4714 passed (headless 3870 in 714.55 s, ui 844: shard 1 280 in 838.75 s, shard 2 281 in 897.36 s, shard 3 283 in 749.0 s), read with `python tools/run_count.py 46534104602` into PP46's row.
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps, 3 passed in 9.45s; quick gate: 13 passed in 13.98 s (docs only). No full gate at setup: `265c163`'s tree had its full record (4732 passed in 1750.56 s) and its green run.
- The planner chat's file numbers nothing above 541: no decision recorded (`599056d`).

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| E14d | in progress (the routine continues next session, S248) | `d439601`, `81a3feb`, `7cdc3f2`, `a2a1a80` | full on `d439601`'s tree 4748 passed in 1724.72 s; quick gates below; runs 1178 to 1181 |

## Commits and runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `599056d` | run 1176's counts; E14d continued | quick (docs): 13 passed in 13.73 s | 1177 (46540918805), green, 3870 passed in 715.37 s |
| `d439601` | E14d's cure (S245) | quick: 3011 passed in 27893.71 s (held for hours while Dwayne used the PC); full: 4748 passed in 1724.72 s | 1178 (46607668832), green, 3884 passed in 896.07 s |
| `81a3feb` | the survivors (S246) | quick: 609 passed in 323.85 s | 1179 (46619055668), green, 3897 passed in 713.73 s |
| `7cdc3f2` | item-check round 1 (S247) | quick: 2852 passed in 1381.57 s | 1180 (46632674852), green, 3903 passed in 800.51 s |
| `a2a1a80` | item-check round 2 (S248) | quick: 2850 passed in 1374.01 s | 1181 (46643698848), green, 3905 passed in 868.17 s |

The quick gate run before `a2a1a80`'s passing one failed 5 UI tests on focus and dialogs (`.gate/pp47-e14d-quick-5.log`, no record written): the PC's last input was 821 s before the run's end, inside the run, so the run was disturbed; `a2a1a80` was committed locally by a chained command before its result was read, and pushed only after the second run passed.

## E14d: what was built (S245)

- `relocate.settle`, `fits()` and `seat_dragged` solve only the pieces holding the selection (`relocate.holding`); a relocation keeps one split of the sketch (`relocate.kept_pieces`); `move_entities` copies back only the held pieces' entities.
- S244 (4) (b): `relocate.stuck` drops a crossing item whose every reference is a constant, unmet as it stands, that a solve of it alone does not keep (`_kept_alone`), before any solve.
- A Move or a Scale whose held pieces include one past the bound: `judgement.relocation` makes the trial (the whole sketch, the held pieces named), `judgement.relocate` runs it in the `sketch.judge` worker, the editor takes the answer (`_take_relocation`); the bar "Checking the move (the rotation, the scale) against a piece of N curves" with Cancel; Move's and Scale's OK through `SketchTool.run_judged_typed`.
- `modify_ops._answer` makes its set once: 2,557.4 ms to 0.9 ms over 15,000 ids.
- `p25c1` step 17 written (the Move's bar, Cancel and answer), not yet run.

## Figures (each the faster of two)

| Figure | Before | After | Evidence |
|---|---|---|---|
| S244's held solve, 2,000 segments (`relocate.settle`) | more than 600 s (S244) | 16,347.1 ms | `.gate/pp47-e14d-relocate-3.log` |
| a Rotate past the bound, alone: the window's thread | more than 600 s (S244: the whole held solve on it) | 2,831.5 ms (the look 63.9 ms, the run with the answer 2,767.6 ms) | `.gate/pp47-e14d-relocate-3.log` |
| the same, beside an 8,000-segment import: the window's thread | more than 600 s | 28,919.3 ms (the look 311.1 ms, the run with the answer 28,608.2 ms) | `.gate/pp47-e14d-relocate-3.log` |
| the worker's own run, alone and beside the import | none | 16,310.2 ms and 16,788.3 ms | `.gate/pp47-e14d-relocate-3.log` |
| a held-short translate beside the import, at once | 8,961.0 ms | 6,752.7 ms | `.gate/pp47-e14d-figures2.log`, `.gate/pp47-e14d-row9-after.log` |

For the planner chat (decisions 533 and 534): the runs with the answer are the region split's `regions._prune` (9.4 s of 10.7 s alone and 89.3 s of 95.2 s beside the import under cProfile, `.gate/pp47-e14d-take-profile-alone.log`, `.gate/pp47-e14d-take-profile.log`); the held-short translate's rest is the commit's whole-sketch passes (`.gate/pp47-e14d-short-profile-after.log`); both E14c's whole-sketch passes.

## Deep steps

- Mutation on the item's changed core lines: 129 mutants, 100 killed, 29 survived, 0 not run, 995.7 s (`.gate/pp47-e14d-mutation-1.log`); 24 killed by tests seen failing on their mutants (`.gate/pp47-e14d-killcheck.md`), 2 lines removed, 3 changing nothing (S246); the re-run on `81a3feb`: 126 mutants, 123 killed, 3 survived, 935.3 s (`.gate/pp47-e14d-mutation-3.log`). Not yet run on `7cdc3f2` and `a2a1a80`'s lines.
- Property: 6 passed in 121.51s (`.gate/pp47-e14d-property.log`). Random-order and fuzz: not run (no shared fixture, no importer changed).

## item-check

| Round | Run | Reviewer | Mr. Hamilton | Verifiers | Ends |
|---|---|---|---|---|---|
| 1, on `81a3feb` | `wf_dc056004-ec0` | FAIL: 1 blocker, 1 major, 3 minors, notes | FAIL (row 1), 8 FLAGs, notes, 3 PASS | 3, each finding stands | S247: the FAIL and the blocker fixed root cause first in `7cdc3f2` (recorded with `item_check.py resolve E14d 1 --fixed 7cdc3f2`), the major and the FLAGs taken or answered |
| 2, on `7cdc3f2` | `wf_7d5ed79a-b46` | FAIL: 1 blocker, 1 major, notes | FLAG, no new FAIL | 3, each finding stands | S248: the blocker and the major fixed in `a2a1a80`; five FLAGs for the next session |

Tokens (the runs' records): round 1, 5 agents, in 79647648, out 468058; round 2, 5 agents, in 32627154, out 398549.

## S-entries and method changes

- S245 (the cure and its figures), S246 (the survivors), S247 (round 1), S248 (round 2).
- Method changes: none. For the planner chat: `tools/time_limit.py`'s sampler crashed its child twice (S245 (7)).

## Goldens

None promoted, none changed.

## Open points

- For the planner chat: the window's thread past 1 s with profiles (S245 (6), S247 (9)); a failed held solve past the bound that no constant decides (S247 (10)); the sampler's crash (S245 (7)); Create Copy's commit path past the bound (S247 (12)); ordinals past ten (S247 (23)).
- For Dwayne: the record at `b1910ec` (S204); candidates pending (decision 536 (b)).
