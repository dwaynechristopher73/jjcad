# Build session PP25 report (Phase 2.5: E17 and E9 passed), 2026-11-21

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start, route B under decision 318, as the prompt's header named; every request ran on it.

Usage: session claude-opus-5-5 at xhigh: 381 requests, peak context 700627 tokens, cached re-reads 159926129 tokens, output 318726 tokens; subagents claude-opus-5-5 at xhigh (4 agents): 117 requests, peak context 186560 tokens, cached re-reads 10554666 tokens, output 181783 tokens (python tools/usage_report.py --session PP25; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\e9475bc4-23e2-47b6-8fc2-dbbaf8ed162a.jsonl)

Context: 13 percent after setup and the Read first list (`get_usage` once, decision 340), 40 percent at E17's pass and E9's start, 50 percent at E9's first commit, 68 percent at E9's pass, about 72 percent at the hand-off; no summary of the context. E10 was not started: an engine item (about 20 points in past sessions) and the hand-off's 5 would have passed 90 percent inside it.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also shows another session's scratch worktree under its own scratchpad (detached at `b1910ec`), not a stream.
- HEAD `7c74f59` ("P2.5: session PP24 hand-off: ..."), level with origin, `HEAD^` = `feb1bc7` as the prompt's header; its run 1005 (44868368380), attempt 1, green: 3720 passed (headless 2948 in 680.48 s, ui 772: shard 1 259 in 866.99 s, shard 2 259 in 576.49 s, shard 3 254 in 817.84 s), written into PP24's last row in the first docs commit.
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson,mcp]"`: "Successfully installed jjcad-0.0.1"; renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 12.01s; quick gate (docs only): 13 passed in 11.95 s. No full gate at setup (the hand-off's tree had its full record, 3738 passed in 1513.92 s, and its green run). The planner chat's file was PP24's (decision 367, already recorded): nothing above 367.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: run 1005's counts | `e02a588` | quick (docs): 13 passed in 11.81 s | 1006 (44892823899) green, 2948 passed in 451.45 s | recorded |
| E17 | `1f7f62e`, `a0bf093`, `f4af303`, `c8c5360`, `758d4b6` (and PP24's five) | quick: 1555 passed in 1289.86 s; quick: 2580 passed in 1398.67 s; full: 3745 passed in 1506.14 s; screen: 795 passed in 1043.46 s; quick: 73 passed in 143.15 s; full: 3749 passed in 1509.39 s | 1007 (44895120257) green, 2948 passed in 476.26 s; 1008 (44899585688) green, 2950 passed in 577.91 s; 1009 (44899655027) green, 2950 passed in 769.48 s; 1010 (44903505548) green, 2950 passed in 523.72 s; 1011 (44911647541) green, 2952 passed in 715.31 s | **passed** (`items.py pass E17` named the ten commits and the full gate of `758d4b6`'s tree) |
| E9 | `8a9e6b0`, `5bc79cf`, `949e441`, `fb64918` | quick: 2197 passed in 1118.39 s; full: 3751 passed in 1521.22 s; full: 3752 passed in 1516.85 s; full: 3757 passed in 1514.89 s; screen: 797 passed in 1051.87 s; full: 3760 passed in 1520.26 s | 1012 (44914450841) green, 2954 passed in 444.62 s; 1013 (44919350031) green, 2955 passed in 743.34 s; 1014 (44922577033) green, 2960 passed in 759.04 s; 1015 (44932710752) green, 2963 passed in 786.54 s | **passed** (`items.py pass E9` named the four commits and the full gate of `fb64918`'s tree) |

- **E17.** S150's blocker fixed test first (`1f7f62e`): a move off the control stops both pending stages and starts the grace once; its test failed first on its stage line ("assert {0, 1, 2} == {0}") and each pixel line on its own with the old move stubbed back (0.0474 of the region; 615 light pixels). The five majors in `a0bf093` (the first quick gate failed on the registry export's golden alone, remade on purpose); a switched-off label was found drawn at full brightness (151 light pixels on and off), so the theme gains `QLabel:disabled`. Round 2 on the blocker's fix alone: FINDINGS, 0 blockers, 2 majors, both the fix's return paths, tested in `c8c5360` (7 stub runs). The mutation step on every E17 core line since `35f86cc`: "63 mutant(s), one a line ... 52 killed, 11 survived, 0 timed out, 0 error(s), 0 not run ... 4451.2 s (74.2 min)"; 8 survivors killed by new cases, 3 change nothing (S153).
- **E9.** The redundant refusal names a minimal set that already sets the new constraint; a constraint the commit refuses answers False in its own words; the over-constraint question in Fusion's words; an over-constraining dimension's headless and typed words name what sets its measure. The spike: the plain solve named only the new constraint redundant (Horizontal twice: K3), so the names come from a deletion filter judged by the degrees of freedom on the new constraint's piece. Round 1: FINDINGS, 1 blocker (an offset link dropped without its dimension: "d1 refers to K2, which is not in the sketch"), 4 majors; round 2 on the blocker's fix: 1 blocker (the kept set tried with the dropped still in named "the Fix constraint on this line's end"); round 3 on that fix: PASS. Mutation: "37 mutant(s) ... 26 killed, 8 survived, 0 timed out, 3 error(s), 0 not run ... 703.2 s" and "39 mutant(s) ... 26 killed, 10 survived, 1 timed out, 2 error(s), 0 not run ... 1219.2 s"; every survivor killed by a new case or answered (S155, S158).
- **Hands-on.** `--all` for E17: "Views: 715 PASS, 3 FAIL, 0 NEW-VIEW", every functional check ok; `p25c1` rerun whole: "Views: 18 PASS, 0 FAIL, 0 NEW-VIEW". `--all` for E9: "Views: 714 PASS, 4 FAIL, 2 NEW-VIEW", every functional check ok, `p25c1` step 11 PASS.
- **Goldens promoted** (hands-on, each read at full size, PASS, the replaced ones kept in `handson_golden/.replaced`): `p25c1.step_10_preferences` (the switched-off captions greyed, `QLabel:disabled`), `p2c6b.step_29_preferences` and `p2c6b.step_29_applied` (E17's General section above Default Units), `p2c2.step_05_redundant` (the refusal's names), `p2c3.step_02_dialog`, `p2c3.step_06_dialog` and `p2c5.step_07_warning` (the box "Over-constrained sketch" in Fusion's words), `p25c1.step_11_redundant` and `p25c1.step_11_refused` (E9's new step). The registry's golden `tests/golden/registry.json` was remade on purpose twice (Fix/UnFix's and Perpendicular's when-to-use; Perpendicular's again in E9).

## Decisions recorded

- None: the planner chat's file numbered nothing above 367.

## Session-settled entries

- S151 (S150's findings fixed, its notes decided), S152 (E17's round 2), S153 (E17's mutation step), S154 (E9's choices, B12's record), S155 (E9's mutation step), S156 (E9's round 1), S157 (E9's round 2), S158 (E9's round 3 and the second mutation step).

## Minors decided

- E17: S150's twelve notes, six taken and the rest answered (S151); round 2's three notes, one taken, two answered (S152).
- E9: round 1's eleven notes, eight taken, three answered (S156); round 3's four notes, three taken, one answered (S158).

## Method changes

- None.

## Open points

- For the planner chat: E17's mutation step took 74.2 min for 63 mutants (over decision 341's 40 minutes; the figure and count, as decision 363 asks).
- For the planner chat: E17's Learn-more page opens from the source tree; a frozen build needs its place (Phase 14).
- For Dwayne: the scheduled task jjcad-nightly is switched on though decision 333 retired it; the session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` are his.
