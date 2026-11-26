# Build session PP35 report (Phase 2.5: decision 399's method change; E26 passed), 2026-11-26

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-fable-5-2` at effort `medium` at the start: route F, as the prompt's header named it. The subagents ran as their agent files set them (the researcher on Opus 5.5 at high, once; the reviewer on Opus 5.5 at xhigh, one round).

Usage: session claude-fable-5-2 at medium: 118 requests, peak context 456432 tokens, cached re-reads 36860004 tokens, output 130922 tokens; subagents claude-opus-5-5 at high (1 agent): 19 requests, peak context 58631 tokens, cached re-reads 768566 tokens, output 8848 tokens; subagents claude-opus-5-5 at xhigh (1 agent): 48 requests, peak context 182213 tokens, cached re-reads 5284738 tokens, output 63343 tokens (python tools/usage_report.py --session PP35; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\ae4ae9ae-491b-45a6-a15a-297625c4f1a6.jsonl)

The usage line was printed before the closing gate; what follows it is not in it.

Context: 13 percent after setup and the Read first list, 35 percent when E26's fix and its tests were written, 44 percent at E26's pass. No summary of the context. E27 was not started: it is route B (Opus 5.5 at xhigh) and the planner chat's file says it is not this session's.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also lists a detached worktree at `b1910ec` in another session's scratchpad (left as it is). The Agent tool offered `reviewer`.
- HEAD `a2d55f9`, level with origin, `HEAD^` = `d54498a`; its run 1082 (45738242942), attempt 1, green: 4291 passed (headless 3490 in 934.63 s, ui 801: shard 1 267 in 798.27 s, shard 2 265 in 618.12 s, shard 3 269 in 857.55 s).
- Install; renderer check "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 14.76s; quick gate (docs only): 13 passed in 13.17 s. No full gate at setup: HEAD's tree had its record (4309 tests in 1706.04 s) and its green run.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: decisions 399 to 401; item E27; backlog rows P92 to P94; run 1082's counts | `dbc4b1f` | quick (docs): 13 passed in 13.19 s | 1083 (45786968211) green, 3490 passed in 867.01 s | recorded |
| Decision 399: the mutation step reaches `jjcad/solver` (M29) | `4b944d1` | quick: 364 passed in 263.75 s | 1084 (45788217135) green, 3491 passed in 807.77 s | done |
| Decision 399's run on E22's solver lines (S197) | `8452a74` | quick: 400 passed in 267.58 s | 1085 (45792041518) green, 3495 passed in 887.42 s | done |
| E26 | `ed11de4`, `8f6c4dc`, `513aaf2` | quick: 2878 passed in 1362.13 s; full: 4320 passed in 1716.69 s; full: 4323 passed in 1719.65 s | 1086 (45795718171) green, 3499 passed in 745.95 s; 1087 (45803755746) green, 3501 passed in 949.44 s; 1088 (45814787282) green, 3504 passed in 881.17 s | passed |
| E27 | none | none | none | not this session's (route B) |
| Hand-off, closing commit | the closing commit | full on its tree before the commit | read after the push, in the session's reply | the hand-off |

Gates that failed: none. No red run.

- **Decision 399, the method change (M29).** `tools/mutate_lines.py`'s scope is `jjcad/core` and `jjcad/solver`; one scope named alone still takes that scope's lines only. The new test was seen failing on the unchanged tool (the solver module's lines missing from the changed lines, `.gate/pp35-d399-failfirst.log`). The item routine's step 2a, the reviewer's brief and `nightly.py`'s help say so.
- **Decision 399, the run on E22's solver lines.** 136 changed lines, 50 mutants: 39 killed, 11 survived, none not run, 971.3 s on 8 workers (`.gate/pp35-e22-solver-mutation.log`). Six survivors are killed by four tests, each mutant rebuilt and run against the file (`.gate/pp35-e22-solver-survivors.log`); five change nothing, each with its reason (S197). One commit of tests.
- **E26, the root cause (S195, committed before the fix).** The fault is in the equations the solver builds for an offset link whose result was cut down, not in what Offset writes, not in the reload and not in where a solve starts. Q22's last step offsets a closed chain of five inward by 5 mm; two copies turn round and go, and three pieces of three sources that are not neighbours are left, meeting at three crossings. Each crossing was read as the chain's own joint from the sources' nearest ends; where those ran parallel it got a smooth joint's equations, which the geometry Offset wrote never met: 1.5605 mm out at the edit's own first solve, the link's equation alone. The solve met it by moving the sources and parting the copies, and each later load read the joints differently (5.4 mm out, Q22's sentence). Found in one pass, by a replay of the 16 steps with the solver's loads traced; no investigator was needed.
- **E26, the fix.** In a cut-down link a joint is the chain's own only where each copy end stands on the normal through its source's joint end; any other is a crossing, held as a corner. A link with one copy a source is read as before. No tolerance moved; no generator of the property test changed.
- **E26, seed 189094 and E22's exception.** With the exception lifted as a trial the seed still failed, on a second reading of the same kind: a held solve drops the sources' joint, one source and its copy stand far off, and both sources' ends were read from one copy's end. Each is now read beside its own copy's end. With both readings fixed the exception is lifted: a backend that holds an offset link judges a start's conflict at the solution and tries a failed solve again as any other. S191 (n5) is pinned by a test of `relocate.settle` on S118 (a)'s case (the review's major 2).
- **Autodesk's words (the researcher, read 2026-11-26).** The copy's "size and position ... is associated with the original geometry"; with Match Topology on, an offset that changes the topology fails. No page says what an inward offset does once pieces vanish with it off, nor whether a constrained source can move at the making: Confirm row U135, built to the least mechanism (what Offset already wrote is kept and solves the same after a reload), and parity backlog row P95 for the Match Topology option, which JJ CAD does not have. No Fusion departure was chosen.
- **Each new test seen failing first.** On the unchanged tree: Q22's 16 steps (Q22's own sentence) and the construction's two (`.gate/pp35-e26-failfirst.log`). On stubs, one at a time, the file restored and no STUB left (`.gate/pp35-e26-stubs.log`): A, every joint the chain's own; B, both ends from one copy's end; C, the exception back. The review's two on a rebuilt mutant and on stub D (`.gate/pp35-e26-round1.log`).
- **Deep steps.** Property, because the solver changed: 5 passed in 218.26s, the deep profile, no example left over. Random order, because the SPEC asks it of E26: seeds 189213 to 189412, 6 passed in 844.91s. Mutation, because the item changes `jjcad/solver`: 26 changed lines, 6 mutants, 3 killed, 3 survived, none not run, 469.6 s (7.8 min) on 6 workers, the longest run alone 2.4 s; two survivors killed by two tests, the third by the review's test (S198, S199); on the review's fix, 4 changed lines, no mutant. The importer fuzz did not run: no importer changed.
- **Review.** Round 1 on `8452a74`..`8f6c4dc`: FINDINGS, no blocker, 2 majors. Major 1: I had named a surviving mutant as changing nothing on a false reason (two arcs of one circle are tangent at both meetings); a test now kills it, the code stands. Major 2: S191 (n5) had no pin with teeth; the test above. Both fixed test first in `513aaf2` (S199). Item's rounds: one.

## Decisions recorded

- Decisions 399 to 401 verbatim (`dbc4b1f`), with their edits: item E27 in `docs/progress/items.json` and the SPEC, parity backlog rows P92 to P94. Queue rows Q24 to Q26 were answered already.

## Session-settled entries

- S195 (E26's root cause), S196 (the fix, the second reading, the exception lifted, Autodesk's words), S197 (decision 399's run on E22's solver lines), S198 (E26's deep steps and survivors), S199 (the review's round).

## Minors decided

- Round 1's 6 notes (S199): n2 (a comment that overstated), n4 (a test edits a cut-down result's dimension) and n6 (P95 names the API's default) taken; n1 (a cut-down link's joint read within 1e-6 at each load), n3 (no test moves a cut-down result) and n5 (Q22's steps pass on stub A; the construction's test guards the cause) answered.

## Method changes

- M29 (`4b944d1`): the mutation step's scope is `jjcad/core` and `jjcad/solver` (decision 399).

## Goldens

- None made, moved or promoted. `p2c6b` step 18's four views and step 29's two are still moved and not promoted (a whole run of p2c6b, at the next `--all`).

## Open points

- For Dwayne: the canvas-grab stop rule's hover fault has its cause and fix (S182, `c266189`): yours to close.
- For the planner chat: Confirm row U135 and backlog row P95 are new; P95 (Fusion's Match Topology option) is not placed.
- For the planner chat: whether a cut-down link's joint is the chain's own is read at each load from where the copy ends stand, within 1e-6 (S199 n1); not shown failing. Recording the joints in the link's params at the making would be a schema change.
- For the planner chat: a dimension edit on a cut-down result lets a free source move while the pieces settle (the fillet's radius 8 to 8.31 in the test's construction), where a whole link's source stays; older than E26 (S199 n4). No test drives a Move or a Scale of a cut-down result (S199 n3).
- For the planner chat: the weekly Fable limit read 91 percent used at E26's pass; the hosted headless job took up to 949.44 s of its 1800 s limit.
- For Dwayne: the scheduled task `jjcad-nightly` is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours.

## Hand-off

- STATUS.md's PP35 section and Next step, `docs/progress/handoff.md`, the next prompt by `tools/make_prompt.py` (session PP36, route B: E27, E14; 1172 words, 20 claims, 0 FAIL), the full gate on the closing tree, this report also at `docs/progress/reports/session-pp35-report.md`; the closing commit's run is read after the push, in the session's reply.
