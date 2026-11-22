# Build session PP26 report (Phase 2.5: E10 passed), 2026-11-21

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start, route B under decision 318, as the prompt's header named; every request ran on it.

Usage: session claude-opus-5-5 at xhigh: 307 requests, peak context 745844 tokens, cached re-reads 142433940 tokens, output 347222 tokens; subagents claude-opus-5-5 at medium (1 agent): 2 requests, peak context 13601 tokens, cached re-reads 4739 tokens, output 3342 tokens; subagents claude-opus-5-5 at xhigh (1 agent): 41 requests, peak context 212915 tokens, cached re-reads 5306495 tokens, output 82467 tokens (python tools/usage_report.py --session PP26; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\d55ae20a-119b-4809-9258-98a8872d1d4b.jsonl)

Context: 13 percent after setup and the Read first list (`get_usage` once, decision 340), 49 percent at E10's first full gate, 61 percent at the review's round 1, 68 percent at round 1's fixes, about 80 percent at the hand-off; no summary of the context. E11 was not started: past 70 percent no new item starts (decision 317).

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also shows another session's scratch worktree under its own scratchpad (detached at `b1910ec`), not a stream.
- HEAD `3d5a812` ("P2.5: session PP25 hand-off: ..."), level with origin, `HEAD^` = `fb64918` as the prompt's header; its run 1016 (44936584278), attempt 1, green: 3742 passed (headless 2963 in 742.55 s, ui 779: shard 1 262 in 662.86 s, shard 2 262 in 723.55 s, shard 3 255 in 822.35 s), written into PP25's last row in the first docs commit.
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson,mcp]"` (only pip's own notice on stderr); renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 11.25s; quick gate (docs only): 13 passed in 12.01 s. No full gate at setup (the hand-off's tree had its full record, 3760 passed in 1530.63 s, and its green run). The planner chat's file was PP24's (decision 367, already recorded): nothing above 367.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: run 1016's counts; E10 started | `059227f` | quick (docs): 13 passed in 11.85 s | 1017 (44946107240) green, 2963 passed in 716.58 s | recorded |
| E10 | `7e8dbeb`, `5b649d6`, `7d52b94`, `7b67c30`, `5308472` | full: 3772 passed in 1519.52 s; quick: 3227 passed in 1386.78 s; full: 3783 passed in 1522.5 s; full: 3788 passed in 1528.93 s; full: 3796 passed in 1532.97 s; screen: 797 passed in 1040.32 s | 1018 (44951948886) green, 2975 passed in 719.31 s; 1019 (44954950175) green, 2975 passed in 564.91 s; 1020 (44957488354) green, 2986 passed in 737.95 s; 1021 (44962080632) green, 2991 passed in 758.88 s; 1022 (44971671304) green, 2999 passed in 725.15 s | **passed** (`items.py pass E10` named the five commits and the full gate of `5308472`'s tree) |

- **E10.** A dimension edit never turns a sketch into its mirror solution. `jjcad/core/sketch/orientation.py` reads the signature; `solve_sketch(keep_sides=True)` steps a direct solve that changed a side from the values the geometry holds, on the changed pieces alone, a side the steps take through nought being the edit's own (S159 (2)); where no stepped path keeps the sides: "d1 cannot be 340: the new value would flip the sketch over", `sketch.dimension.flips`, nothing changed; API 1.34.0, the registry golden remade on purpose. The audit's five recipes were not committed, so each family's was found again on today's solve; on 3,000 random triangle edits today's solve flipped 18 and failed 25 there-and-back returns, 0 and 0 with the guard, none refused. Fail first, the guard stubbed out: "9 failed, 3 passed" (the triangle "came back 17.247 mm from where it started"); the crossing allowance stubbed out: the angle and the sweep 170 to 190 each refused; a slow signature: "it adds 530 ms to a dimension edit ... limit +250 ms".
- **The review.** Round 1: FINDINGS, 0 blockers, 5 majors, 7 notes; each major fixed test first in `7b67c30` (S161): a dependent dimension now moves with the edit and another sketch's flip refuses it ("d5 cannot be 340: the new value would flip Sketch2 over"); the angle read across the 0/360 seam; two more sides (a point held by two distances, a curve's end on a circle); steps on the changed pieces alone ("it adds 139265 ms ... limit +500 ms" with the whole sketch stubbed back, 280 ms now); the line-to-line side tested. No second round: no blocker.
- **Deep steps.** Mutation, first run on `7e8dbeb`: "232 mutant(s) ... 6 killed, 29 survived, 0 timed out, 0 error(s), 197 not run ... 1413.8 s"; every mutant on `7b67c30`: "273 mutant(s), one a line (306 line(s) give none): 223 killed, 48 survived, 2 timed out, 0 error(s), 0 not run ... 4969.2 s (82.8 min)"; every survivor killed by a new case with its own mutant written back as a STUB, or answered (S160, S162). The deep property step: "property, the deep profile: 4 passed in 185.63s" and "4 passed in 157.27s". Random order and fuzz not run: no shared fixture or importer changed.
- **Hands-on.** `p25c1` step 13 written and run by real input: the first run FAIL (the triangle above the canvas, the double-click missed d1's text); with F6 (Fit) first: "step 13: PASS (the script's first pass; 5 views to read)", every state check ok.
- **Goldens promoted** (hands-on, each read at full size, PASS): `p25c1.step_13_triangle`, `step_13_triangle_far`, `step_13_triangle_back`, `step_13_tangent`, `step_13_tangent_radius_2` (E10's new step; three read by the view-reader, two UNSURE ones by the session). The registry's golden `tests/golden/registry.json` was remade on purpose (API 1.34.0 and the code `sketch.dimension.flips`).

## Decisions recorded

- None: the planner chat's file numbered nothing above 367.

## Session-settled entries

- S159 (E10's choices: the recipes, the reading of "keeps the signs", the old value, where the guard runs, the words, the cost, API 1.34.0), S160 (the first mutation run), S161 (the review's round 1), S162 (the mutation step on every mutant).

## Minors decided

- E10: round 1's seven notes, five taken and two answered (S161); 21 mutation survivors answered as changing nothing (S162).

## Method changes

- None.

## Open points

- For the planner chat: E10's mutation step took 82.8 min for 273 mutants (over decision 341's 40 minutes; the figure and count, as decision 363 asks); E17's took 74.2 min for 63.
- For the planner chat: E10 reads the SPEC's "if the stepped solve keeps the signs" as every side but those the steps take through nought (S159 (2): a refusal of an angle opened past 180 degrees would be below Fusion), and adds two sides to the SPEC's list (S161 (3)).
- For the planner chat: a dimension edit on a sketch beside an 8,000-segment import takes about 15 s today, all of it the value-only path's whole-sketch diagnosis (E14's costs).
- For the planner chat: E17's Learn-more page opens from the source tree; a frozen build needs its place (Phase 14).
- For Dwayne: the scheduled task jjcad-nightly is switched on though decision 333 retired it; the session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` are his.
