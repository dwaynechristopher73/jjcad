# Build session PP50 report (Phase 2.5: E14e passed), 2026-12-02 and 03

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start (the session was opened parked, "remote place holder"); Dwayne's prompt named route F, Fable 5.2 (`claude-fable-5-2`) at medium, and the work from setup to E14e's second commit (`aac23d3`) ran on Fable 5.2 at medium (the usage line). After the overnight pause ("pause for tonight", then "Resume") `get_session` read `claude-opus-5-5` at effort `xhigh`, Dwayne's switch with Fable 5.2's weekly use at 92 percent; told to Dwayne at the resume, and E14e's work from `e3c827c` on ran there, where route F names Fable 5.2 (S262 (8)).

Usage: session claude-opus-5-5 at xhigh: 128 requests, peak context 731114 tokens, cached re-reads 76539641 tokens, output 150193 tokens; session claude-fable-5-2 at medium: 176 requests, peak context 523122 tokens, cached re-reads 66028827 tokens, output 174902 tokens; subagents claude-opus-5-5 at medium (2 agents): 4 requests, peak context 15847 tokens, cached re-reads 8926 tokens, output 4695 tokens (python tools/usage_report.py --session f90436fb; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\f90436fb-b933-4ee6-82b6-ba5027d02d0d.jsonl)

The usage line was printed before the closing gate; `item-check`'s agents are counted in its run records (below). Context: 13 percent after setup, 29 percent after E14e's first tests, 44 percent at its first commit, 48 percent at the pause, 54 percent after item-check's round 1, 69 percent after round 2's fixes, 72 percent at the pass, so no second item (decisions 317 and 324). No summary of the context.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `26b1eb0` and Dwayne's record at `b1910ec` (detached, S204); `tools/stream.py where`: main checkout on `phase-2-5`, exit 0. `git status -sb` clean, no stash.
- HEAD `26b1eb0` level with origin, its subject PP49's hand-off, HEAD^ `b532b54`; run 1202 (46953465250), attempt 1, green, 4844 passed (headless 3996 in 743.59 s, ui 848: shard 1 281 in 722.4 s, shard 2 284 in 865.0 s, shard 3 283 in 687.4 s), read with `python tools/run_count.py 46953465250` into PP49's row (`2eb179f`).
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps, 3 passed in 12.64s; quick gate: 13 passed in 14.15 s (docs only). No full gate at setup: `26b1eb0`'s tree had its full record (4862 passed in 1907.57 s) and its green run.
- The planner chat's file numbers nothing above 541: no decision to record. "Decisions 1 to 542 stand."

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| E14e | **passed** | `d28923c`, `aac23d3`, `e3c827c`, `cc6b71a`, `3110b55`, `0013471`, `7f6b37b` | full gate on `7f6b37b`'s tree: 4908 passed in 1927.93 s, the pointer unmoved, no trace; `items.py pass E14e`: "E14e passed: d28923c, aac23d3, e3c827c, cc6b71a, 3110b55, 0013471, 7f6b37b; full 4908 passed in 1927.93 s" |

E15 was not started: context passed 70 percent at E14e's pass.

## Commits and runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `2eb179f` | run 1202's counts; E14e started | quick (docs): 13 passed in 13.89 s | 1204 (46976512913), attempt 1, green, 3996 passed in 1211.39 s, ui skipped |
| `d28923c` | E14e: the worker's answer given to the regeneration; the dialog's Cancel | quick: 4073 passed in 1663.17 s | 1205 (46990335765), attempt 1, green, 4001 passed in 894.34 s, ui skipped |
| `aac23d3` | E14e: `p25c1` step 18; S260 | quick: 4070 passed in 1674.04 s | 1206 (47004885692), attempt 1, green, 4001 passed in 1188.39 s, ui skipped |
| `e3c827c` | E14e: the mutation step's survivors | quick: 4087 passed in 1648.36 s | 1207 (47077361095), attempt 1, green, 4018 passed in 943.29 s, ui skipped |
| `cc6b71a` | E14e: item-check round 1's fixes (S261, S262) | quick: 2900 passed in 1439.79 s | 1208 (47103533029), attempt 1, green, 4022 passed in 1090.68 s, ui skipped |
| `3110b55` | E14e: item-check round 2's fixes (S263) | quick: 2541 passed in 1423.2 s | 1209 (47119616291), attempt 1, green, 4026 passed in 1149.21 s, ui skipped |
| `0013471` | E14e: the open sketch's report checked | full: 4907 passed in 1923.82 s | 1210 (47134289579), attempt 1, green, 4026 passed in 1153.55 s, ui skipped |
| `7f6b37b` | E14e: item-check round 3's FLAG (S264); the pass | full: 4908 passed in 1927.93 s | 1211 (47143989328), attempt 1, green, 4027 passed in 1235.79 s, ui skipped |

Each commit was gated before it in a command of its own and pushed alone by its full sha. Red local gates, each on a fault of my own change and fixed before its commit: the first quick gate on `d28923c`'s tree, 6 failed in 4070 (`.gate/pp50-e14e-quick-1.log`: a stand-in's signature, the error catalogue's rules on a new exception class and raise sites, the save test's list of unsaved fields); the first on `cc6b71a`'s tree, 2 failed (`.gate/pp50-e14e-quick-5.log`: a stand-in for `_seat_again`, the save test's list). One push was refused by the push gate before anything ran (it named a shell variable); the commit and the push were then made apart.

## E14e: what changed

The root cause (S260 (1)): a parameter command sets the value and regenerates, and `SketchFeature.execute`'s solve solved the changed piece past the bound on the calling thread (four solves and two diagnoses on a value it cannot meet, 249,702.0 ms at 2,000 segments). The cure, decision 541 (b)'s way (S260 (2)): the window runs the command with `GivenPieces` handed to the sketch features; the regeneration stops where it would solve such a piece (`solve.pieces_wanted`, coded `command.held`), so the command's own run is the look, and the piece's key is the regeneration's own; the `sketch.judge` worker solves the piece (`judgement.wanted_trial`); the command runs again with the answer given, read only under its content key. Each sketch's build as it stood when the check began is read in every put-back of the check (`GivenPieces.kept`, rounds 1 and 2); the open sketch takes the design's build (round 2); Change Parameters' own Cancel beside its line, since the dialog is modal; the value box's `Name=value` and the Add row go through the check (round 1). Confirm row U143 gains Change Parameters; the wait is a departure on it.

## Figures

At 2,000 segments, each the faster of two (`tools/spikes/sketch_costs.py parameters --profile`, `.gate/pp50-e14e-parameters-2.txt`, exit 0): a value the piece cannot meet, the window's thread 288.2 ms (the look 113.7, the cut 11.5, the run with the answer 163.0) against 249,702.0 ms before (PP45, S234 (2)), the worker 237,421.8 ms (one timing); a value it can meet 777.7 ms (161.3, 11.6, 604.8), the worker 16,966.1 ms. What comes back to the planner chat (S260 (5), S262 (5)): the next regeneration with nothing given after a met value, 17,050.5 ms (the slower 17,057.9 ms), PlaneGCS's one solve 16.85 s of 17.1 s; on the long-line design, past decision 539's 600 s cap (`.gate/pp50-e14e-stale-long.txt`, a lower bound), the worker's trace of the same path item E10's guard stepping the piece about 64 times at 16 s (`.gate/pp50-e14e-long-line-trace.txt`); the worker 1,045.3 s for a hundredth there (`.gate/pp50-e14e-repro-8545.txt`).

## Deep steps

- Mutation, every mutant run: on E14e's changed core lines since `2eb179f` at `e3c827c`, 71 mutants, 68 killed, 3 survived (each changing nothing), 0 not run, 20.4 minutes, the longest run 11.6 s; on round 1's fix since `e3c827c`, 7 mutants, 6 killed, 1 (an annotation); on round 2's fix since `cc6b71a`, 8 mutants, 6 killed, 2 (one killed by `0013471`, one an annotation) (S261, S264; `.gate/pp50-e14e-mutation-3.txt`, `-r1.txt`, `-r2.txt`).
- Property: 6 passed in 188.60 s, 0 defects. Random order not run: no shared fixture changed. Fuzz not run: no importer changed.

## item-check

| Round | Run | Reviewer | Mr. Hamilton | Verifiers | Ends |
|---|---|---|---|---|---|
| 1, on `2eb179f..e3c827c` | `wf_94dfe93c-e8a` | FAIL: 2 blockers, 1 major, notes | FAIL: 2 FAILs, 4 FLAGs, notes | 3, each finding stands | S262: every FAIL and blocker fixed root cause first in `cc6b71a`, test first |
| 2, on the fix `e3c827c..cc6b71a` | `wf_eee99487-702` | FAIL: 1 blocker, 1 major, notes | FAIL: 1 FAIL, 2 FLAGs, notes, 4 PASS | 3, each finding stands | S263: fixed in `3110b55` and `0013471` |
| 3, on the fix `cc6b71a..0013471` | `wf_f103f89b-46c` | PASS, notes | FLAG: 1 FLAG, notes, 6 PASS | 1, stands | S264: the FLAG taken in `7f6b37b`; no FAIL and no blocker, so the rounds end (decision 323) |

Tokens (the run records): round 1, 5 agents, in 41329035, out 360546; round 2, 5 agents, in 30739955, out 349193; round 3, 3 agents, in 25203498, out 297850. Mr. Hamilton's verdict on E14e: FAIL in rounds 1 and 2, each fixed and recorded (`item_check.py resolve E14e 1|2 --fixed`); FLAG in round 3. His findings the reviewer did not raise: in round 1 rows 6 to 9 (each taken or answered in S262); in round 2 row 5 (S263 (3)); in round 3 row 1 (S264 (2)).

## Hands-on

`p25c1` step 18 (Change Parameters on the 2,000-segment outline, d1 = 2.01): four real-input runs. The first two failed on the step's first design, d1 on the long line, whose worker check outran the step's 180 s (S260 (5) (b)); the words, Cancel and the unchanged design passed in both. The third passed on the plain outline (d1 set 19.1 s after Enter); the fourth, with the expected words naming only what the views show, PASS, 11 checks ok, its four views read PASS at full size and recorded (`.gate/pp50-step18-verdicts.json`).

## S-entries and method changes

- S260 (root cause, way, figures, what is left), S261 (the deep steps), S262 (item-check round 1), S263 (round 2), S264 (round 2's mutation step, round 3).
- Method changes: none.

## Minors decided

Every note of the three rounds is answered in S262, S263 and S264; none is left open. Not taken as changes: the held sentence over the dialog's line (S262 note 14); an Add row retyped during its own check, and a Unit typed during a check joining a taken Expression (S263 notes 10, 11); the solve cache after a refused check (S264 notes 5, 11).

## Goldens

None promoted. Step 18's four new views are candidates from a lone `--steps` run, read PASS and recorded, left for the whole script's run (decision 536 (b)).

## Open points

- For the planner chat: E14e's returns (S260 (5), S262 (5)): the stale geometry after a met value (17,050.5 ms; past 600 s on the long-line design); E10's guard stepping a piece about 64 times; each checked edit's two rebuilds before the worker; E14e on Opus 5.5 from `e3c827c` (S262 (8)).
- For the planner chat, carried: E14c's returns (S253, S256, S258); U132's question (S249 row 1); a failed held solve past the bound (S247 (10)); the sampler's crash, and this session no samples at all (its child is the venv's launcher) (S245 (7)); Create Copy's commit path (S247 (12)); ordinals past ten (S247 (23)).
- For Dwayne: delete the remote branch `ci-b532b54`; the record at `b1910ec` (S204); candidates pending, step 18's four among them (decision 536 (b)).
