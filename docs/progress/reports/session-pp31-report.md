# Build session PP31 report (Phase 2.5: M-R12 passed), 2026-11-24

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start, route B under decision 318, as the prompt's header named; every request ran on it.

Usage: session claude-opus-5-5 at xhigh: 100 requests, peak context 424189 tokens, cached re-reads 30535636 tokens, output 148917 tokens; subagents claude-opus-5-5 at xhigh (1 agent): 9 requests, peak context 226643 tokens, cached re-reads 1240007 tokens, output 37279 tokens (python tools/usage_report.py --session 7da3b887; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\7da3b887-fe22-44a3-96f9-a29c6b23b025.jsonl)

Context: 14 percent after setup and the Read first list (`get_usage` once, decision 340), 31 percent beside the reference run, 41 percent at M-R12's pass. No summary of the context. M-R12 was this session's one item (the planner chat's file); the next is route F.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also lists a detached worktree at `b1910ec` in another session's scratchpad (not a side stream; left as it is).
- HEAD `b16a0d7` ("P2.5: session PP30 hand-off: ..."), level with origin, `HEAD^` = `498e2de` as the prompt's header; its run 1055 (45315727368), attempt 1, green: 4120 passed (headless 3335 in 794.76 s, ui 785: shard 1 264 in 571.59 s, shard 2 264 in 850.78 s, shard 3 257 in 804.79 s).
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson,mcp]"`; renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 13.95s; quick gate (docs only): 13 passed in 13.13 s. No full gate at setup: HEAD's tree had its full record (4138 tests in 1574.83 s) and its green run.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: run 1055's counts; decisions 374 to 379; M-R12 started | `8fb1893` | quick (docs): 13 passed in 12.89 s | 1056 (45364858472) green, 3335 passed in 486.62 s | recorded |
| Decision 380 recorded | `1298375` | quick (docs): 13 passed in 13.14 s | 1057 (45401580399) green, 3335 passed in 668.72 s | recorded |
| M-R12 | `ed84f8e`, `e702800` | quick: 127 passed in 148.57 s; full: 4148 passed in 1616.78 s; quick: 70 passed in 128.05 s; full: 4152 passed in 1630.45 s | 1058 (45410297638) green, 3345 passed in 833.90 s; 1059 (45424463586) green, 3349 passed in 652.13 s | PASSED |
| Hand-off, closing commit | the closing commit | full on its tree before the commit | read after the push, in the session's reply | the hand-off |

No gate failed in this session.

- **M-R12.** `tools/mutate_lines.py` takes `--workers` (default 8 on this PC, never all the cores, 1: one at a time). Each worker runs its mutants in a copy of its own; a file a run leaves there is taken away before the next mutant; every verdict but a survivor's is judged again with no other mutant running before it counts: a kill stands when the test that failed fails alone on the mutant and passes alone with no mutant, anything else is what all the mutant's tests give alone. A verdict changed alone is listed in the report. Which tests judge a mutant, the 300 s of a run and the words of a verdict are as they were. PP30's draft was read as a draft: it judged again only the kills of tests whose source reads a clock, and left a timed-out mutant and an error as the loaded machine gave them (S179).
- **The proof (decision 371), on E12's mutants (4d48f18 to 0764053) in a plain clone.** Each run's own summary line:
  - one at a time, the tool as it was before the item: "390 mutant(s), one a line (436 line(s) give none): 337 killed, 50 survived, 1 timed out, 2 error(s), 0 not run; 136 headless test file(s), 9 test(s) left out as failing in the copy with no mutant; 7175.8 s (119.6 min)";
  - 8 workers, the tool at `e702800`: "337 killed, 50 survived, 1 timed out, 2 error(s), 0 not run; ... 8 worker(s), 1 verdict(s) changed when judged again alone; the mutants' 779 run(s), 430 of them judging again alone, spent 2383 s starting pytest and importing and 6600 s in tests (2 not told apart); tests that ran on a mutant until one failed: 0 the least, 1 the middle, 2456 the most; 3302.4 s (55.0 min)";
  - compared mutant for mutant by script: "killed: 337 and 337, the same set: True", the same for survived (50), timed out (1) and error (2); "differences in outcome or words: 0"; "differences in the number of tests that judge a mutant: 0".
  - The one verdict changed alone: `jjcad/core/plugins.py:56`, killed beside other workers by `tests/unit/sketch/test_flip_guard.py::test_a_stepped_edit_beside_the_8000_segment_import_steps_only_its_own_piece` (a timing test), survived alone, as one at a time.
  - An earlier run of the same proof on the code of `ed84f8e` without its last refactoring gave 2749.6 s (45.8 min), 0 differences, 0 verdicts changed alone; the review's control runs and the changed verdict are the difference in minutes.
- **A second proof, on E25's 229 mutants** (70a3371 to f15deb5, the tool at `ed84f8e`) against PP30's own one-at-a-time table: "180 killed, 47 survived, 1 timed out, 1 error(s)" both ways, "differences in outcome or words: 0"; 9560.8 s (159.3 min) one at a time, 2671.2 s (44.5 min) on 8 workers.
- **The default measured on the RTX PC** (Ryzen 9 9900X, 12 cores, 24 threads), each sixth of E12's mutants a test reaches (59), one mapping: 4 workers 383.5 s, 6 306.6 s, 8 254.2 s, 10 185.0 s, 12 184.0 s with the workers running, the same verdicts at each count; 8 leaves four cores to the PC's other work.
- **Decision 380's figure** is in the summary line and, for each mutant, in the table (seconds, of them in tests, the tests that ran). E12 on 8 workers: 2383 s starting against 6600 s in tests over 779 runs; a kill's own run is about 2 s of starting, a survivor's or a module-level line's is nearly all tests (for example 136 s, 1255 tests before the one that failed).
- **Fail first.** Each new test was seen failing before its fix or against its stub (the commits' messages list them): the workers' copies shared (3 of 3 runs, on the verdict table), nothing judged alone (its cases), a leftover file kept, a worker's failure lost, all the threads as workers, `--workers 0` taken, the junit file never read, a log's ERROR row read as a test's name (before its fix), the budget (two stubs), the named files' words, the mapping's leftover, and the review's cases against `ed84f8e`. `git grep -n --untracked STUB -- jjcad tests tools` empty after each.
- **The review.** One round on 1298375..ed84f8e: FINDINGS, 0 blockers, 3 majors, each fixed in `e702800` test first (S180). Its nine notes taken or answered (S180). No blocker, so no second round (decision 138).
- **Deep steps.** Mutation: the item changes no line of `jjcad/core`, so nothing ran. Property, random and fuzz: not run, their subjects unchanged.
- **Hands-on and goldens.** M-R12 is not a UI item; no hands-on step; no golden promoted.
- The reference run and the two proofs ran beside no gate and no real-input run; the tool's own test file ran beside the reference run and the second proof (single runs of `tests/unit/test_mutate_lines.py`).

## Decisions recorded

- Decisions 374 to 379 verbatim in `docs/status/phase-2-5-decisions.md` (`8fb1893`), with their edits: the four research files byte for byte from the side branch at `340382f` (its head, checked first; each blob's id the same), `docs/research/benchmark-files-planner-check-2026-11-23.md`, backlog rows P85 to P89.
- Decision 380 verbatim (`1298375`), given in the chat at 05:37 ET; a pointer beside decision 341's record.

## Session-settled entries

- S179 (the mutation step on several workers: what is judged again, the budget, the leftover files, the default, the log's rows, decision 380's reading).
- S180 (the review: the majors fixed, the notes taken or answered).

## Minors decided

- M-R12's nine notes (S180). Taken: the failed test asked once of the copy with no mutant; the words on survivors; a copy that cannot be cleared said in a sentence; the tests on the named files' words and the mapping's leftover; the comment on `WORKERS`; the docstring's long line. Answered: the runs tied to the step by a job object, a plain child of a timed-out run ended, a rewritten or deleted file put back (the old tool's own gaps or none found).

## Method changes

- M26 (`e702800`): the item routine's mutation step runs on several workers (item M-R12, decisions 371 and 380); SKILL.md's step 2a says so.

## Open points

- For the planner chat: E12's mutants took 55.0 min on 8 workers, over decision 341's 40 minutes; 430 of the 779 runs are the judging again alone (each kill twice, one after the other). Asking alone only the kills of tests that read a clock would save much of it, at the cost S179 (1) names.
- For the planner chat: the longest runs (a survivor judged by the whole mapped set) took 239.6 s alone and up to 297.0 s beside seven others in E25's proof, near the step's 300 s a run; past it each is judged again alone, about 240 s each, one after the other. A limit of 600 s is recommended (the SPEC kept the 300).
- For the planner chat: E10's stepped-edit timing test (S172) fails beside seven other pytest processes: a lead for E14's fifth cost, not its cause.
- For the planner chat: the canvas-grab stop rule stays open (decision 373); it was not met in this session.
- For Dwayne: the scheduled task `jjcad-nightly` is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours; the side branch `docs/benchmark-reference-2026-11` can be deleted at your yes (decision 379: its files are in the repository now).

## Hand-off

- STATUS.md's PP31 section and Next step, `docs/progress/handoff.md`, the next prompt by `tools/make_prompt.py` (session PP32, route F: E13, E19; 1156 words, 20 claims, 0 FAIL), the full gate on the closing tree, this report also at `docs/progress/reports/session-pp31-report.md`; the closing commit's run is read in the session's reply.
