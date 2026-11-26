# Build session PP34 report (Phase 2.5: E22 passed), 2026-11-25

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-fable-5-2` at effort `medium` at the start: route F, as the prompt's header named it. The subagents ran as their agent files set them (the reviewer on Opus 5.5 at xhigh, three rounds).

Usage: session claude-fable-5-2 at medium: 196 requests, peak context 550717 tokens, cached re-reads 70033631 tokens, output 191560 tokens; subagents claude-opus-5-5 at xhigh (3 agents): 190 requests, peak context 245499 tokens, cached re-reads 23671136 tokens, output 185265 tokens (python tools/usage_report.py --session 9009d03d; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\9009d03d-1695-4d5d-8e41-097ac9980c75.jsonl)

The usage line was printed before the closing gate; what follows it is not in it.

Context: 13 percent after setup and the Read first list, 32 percent at E22's first full gate, 42 percent after the deep steps' findings, 49 percent at the review's second round, 54 percent at E22's pass. No summary of the context. E26 was not started: E22 had taken 41 points with its three review rounds, and E26, a root-cause item, begun at 54 percent would have passed the 90 percent line before its end (decisions 317 and 324; the planner chat's note for E26).

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also lists a detached worktree at `b1910ec` in another session's scratchpad (left as it is). The Agent tool offered `reviewer`.
- HEAD `b95b8ef`, level with origin, `HEAD^` = `130ba4c`; its run 1075 (45661066925), attempt 1, green: 4256 passed (headless 3455 in 685.89 s, ui 801: shard 1 267 in 689.76 s, shard 2 265 in 621.91 s, shard 3 269 in 552.22 s).
- Install; renderer check "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 15.00s; quick gate (docs only): 13 passed in 13.44 s. No full gate at setup: HEAD's tree had its record (4274 tests in 1708.43 s) and its green run.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: decision 398; backlog row P91; run 1075's counts | `5db3e24` | quick (docs): 13 passed in 13.12 s | 1076 (45687691605) green, 3455 passed in 749.58 s | recorded |
| E22 | `8cd5cad`, `3c035e8`, `76e572a`, `c1e8040`, `d54498a` | full: 4294 passed in 1698.95 s; full: 4298 passed in 1717.94 s; full: 4306 passed in 1704.86 s; full: 4309 passed in 1704.18 s; full: 4309 passed in 1701.63 s | 1077 (45700267817) green, 3475 passed in 797.65 s; 1078 (45711488234) green, 3479 passed in 946.99 s; 1079 (45721784151) green, 3487 passed in 776.94 s; 1080 (45727488369) green, 3490 passed in 956.74 s; 1081 (45732650843) green, 3490 passed in 981.12 s | passed |
| E26 | none | none | none | not started |
| Hand-off, closing commit | the closing commit | full on its tree before the commit | read after the push, in the session's reply | the hand-off |

Gates that failed: E22's first full gate, 1 failed, 4293 passed in 1702.91s (`tests/unit/test_api_1_10.py`'s held solve: `api.relocate.settle` answered 'failed' where it answers 'unmet', a word my stricter judgement of a solve had changed; fixed in the code, the test untouched, and the gate run again whole).

- **E22 (a): the cause was the diagnosis, not the solve.** S118 (a)'s case, a Tangent at ends that only touch with a dimension pulling the touching end straight out along the radius, is solved by PlaneGCS's DogLeg from the singular start (worst equation error 1.8e-13, the line 5.000000 mm from the arc's centre for pulls of 5.5, 7 and 12 mm); the refusal came from the diagnosis taken before the solve, which reads a conflict where two equations move with one parameter alone to first order. A conflict named at the start is now judged again at the solution: taken only on Success, every equation within `RESIDUAL_TOLERANCE` (1e-6, unchanged) and no conflict in the diagnosis there. No tolerance was loosened.
- **The second tries (decision 353).** A piece's failed solve is tried again with LevenbergMarquardt, then BFGS, each on a fresh backend from the same start, taken on the same terms and never on Converged. A census of the sketch unit tests before the change: 49,942 raw solves, 753 Failed, 31 Converged, and in none did another algorithm say Success where DogLeg had not. So they are built on the decision's word and change no outcome seen so far; no moved start was built. Cost of a failed solve, the faster of two: 3.1 ms before and 5.6 ms after at 50 lines, 75.0 ms before and 130.3 ms after at 400; a solve that succeeds is unchanged (52.5 ms and 145.9 ms).
- **Every solve judged by its equations.** PlaneGCS leaves out of a solve what its first diagnosis read as redundant and says Success without it; no solve is ok now with an equation over the tolerance.
- **Found on the way.** A Tangent between a spline's end and an arc's end, joined, was shown as solved with the curves meeting at 50 degrees: PlaneGCS tells a spline's end by comparing a point's two values with the end's exactly, and the arc's end stood a last bit off (9.999999999999998 for 10). The angle is held at the spline's own end.
- **E22 (b), Confirm row U132.** Reproduced worse than recorded: after a Delete Coincident, a dimension that moved the line's or the arc's end raised `SolverError` out of the commit's read-back. Built: a Tangent or a Curvature at ends that only touch, between kinds with no grazing form, holds the two points together itself, and Delete Coincident says so; an edit that rewrites one of the two curves before the solver reads them (Move, Rotate, Scale, a constraint's own move) is refused with its reason and its fix: "The Tangent constraint between the line and the spline needs the two curves' ends to meet, and they would not after this edit, so nothing changed. Delete the constraint first, or move the two curves together." A read-back that raises is a refusal in plain words.
- **Each new test seen failing first.** On the unchanged tree, 17 failed, 1 passed in 1.47s (`.gate/pp34-e22-failfirst.log`); the rest on stubs, one at a time, or on the unfixed tree of each review round (`.gate/pp34-e22-failfirst-stubs.log`, `-seed-`, `-seed2-`, `-seed3-`, `-round1-`, `-round2-`). One change was dropped because a stub showed no test needed it (the Curvature's point).
- **Deep steps.** Random order, because the SPEC asks it of E22: 1 failed, 2 passed in 78.49s on the first commit; three seeds, each now a fixed test: 189028 and 189071 older than E22 (the same failure on `5db3e24`, run on a plain clone), 189094 E22's own. With the three fixed: 6 passed in 685.24s. Property, because the solver changed: 1 failed, 3 passed in 312.19s, the one a sequence whose failing step is Q22's Offset with Q22's own words (item E26's, the planner chat's note). Mutation, because the item changes `jjcad/core`, below. The importer fuzz did not run: no importer changed.
- **What seed 189094 changed in E22.** A held solve whose start read a conflict was taken at a solution 57 mm away along an offset link, and the read-back could not solve it. An offset link's equations are read from the geometry at the load, so on a backend that holds one a start's conflict stays a refusal and no second try is made, as before E22. On E22's first commit Q22's example solved; with this it fails again as it did, and E26 owns it.
- **Mutation, every mutant of E22's changed core lines.** Four steps, 46 mutants: 19 (13 killed, 6 survived) in 752.1 s; 2 (2 killed) in 423.0 s; 13 (11 killed, 2 survived) in 295.4 s; 12 (8 killed, 4 survived) in 281.6 s; 29.2 min in all on 8 workers, the longest run alone 55.1 s of its 600 s, no verdict judged differently alone. Of the 12 survivors, 10 were each killed by a test (each mutant built again and the test file run against it) and 2 are lines that hold a closing bracket alone (S190, S192, S193). The step reaches `jjcad/core` only: the solver file's 132 changed lines got no mutant and the reviewer read them by hand.
- **Review.** Round 1 on 5db3e24..3c035e8: FINDINGS, 1 blocker (my S189 (5) said no edit parts the ends while the Tangent stands, and Move, Rotate or Scale of one curve alone did, as an internal error) and 1 major (no test held "no second try with an offset link"), both fixed test first in `76e572a` (S191). Round 2 on that fix: FINDINGS, 1 blocker (the same fault through `add_constraint`'s own move), fixed test first in `c1e8040` (S192). Round 3 on that fix: PASS (S193). Item's rounds: three.
- **Queue rows.** The deep steps wrote Q24, Q25 and Q26; each is answered by a decision that already covers it (333: fixed in the item; 393: Q22's Offset, item E26's), as session PP33 answered Q23.

## Decisions recorded

- Decision 398 verbatim (`5db3e24`): File > Open of a design on the Job class, one item among Phase 4's first; the parity backlog's row P91. Nothing of it built.

## Session-settled entries

- S189 (E22's root causes and what was built), S190 (the deep steps), S191, S192 and S193 (the review's three rounds), S194 (what was seen of E26's fault, for its builder).

## Minors decided

- Round 1's 7 notes: each answered (S191). Round 2's 7: five taken, two answered (S192). Round 3's 5: each answered (S193).

## Method changes

- None.

## Goldens

- None made, moved or promoted. `p2c6b` step 18's four views and step 29's two are still moved and not promoted (a whole run of p2c6b, at the next `--all`).

## Open points

- For Dwayne: the canvas-grab stop rule's hover fault has its cause and fix (S182, `c266189`): yours to close.
- For E26's builder: S194. The geometry an Offset's own solve writes is not where the next load of the same params starts (the worst equation 5.4 mm out, a conflict read there); the cause is not established.
- For the planner chat: the second tries changed no outcome in the census and cost a failed solve 1.8 times; whether they stay is yours (decision 353).
- For the planner chat: U132's fuller answer is the touch treated as a joint by Move and Scale (S192 n6); a Curvature that starts far off is refused (S189 (6)); a Tangent at a spline's inner or closed fit point gets no direction (S191 n4); a new Tangent between curves that never met leaves the working copy holding it and shows the solver's sentence with an id (S193 n2, n3).
- For the planner chat: the mutation step does not reach `jjcad/solver` (S191 n7); the wording of three sentences (Delete Coincident's, the refusal's, a closed arc called a collapse).
- For the planner chat: the hosted headless job took up to 981.12 s of its 1800 s limit; E22 took 41 points of context and five full gates.
- For Dwayne: the scheduled task `jjcad-nightly` is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours.

## Hand-off

- STATUS.md's PP34 section and Next step, `docs/progress/handoff.md`, the next prompt by `tools/make_prompt.py` (session PP35, route F: E26; 1099 words, 20 claims, 0 FAIL), the full gate on the closing tree, this report also at `docs/progress/reports/session-pp34-report.md`; the closing commit's run is read after the push, in the session's reply.
