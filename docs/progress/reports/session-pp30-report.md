# Build session PP30 report (Phase 2.5: E25 passed), 2026-11-23

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start, route B under decision 318, as the prompt's header named; every request ran on it.

Usage: session claude-opus-5-5 at xhigh: 244 requests, peak context 732727 tokens, cached re-reads 112375088 tokens, output 284882 tokens; subagents claude-opus-5-5 at xhigh (3 agents): 44 requests, peak context 283809 tokens, cached re-reads 6795719 tokens, output 124115 tokens; subagents claude-haiku-5-5 at low (2 agents): 10 requests, peak context 28074 tokens, cached re-reads 139078 tokens, output 8947 tokens (python tools/usage_report.py --session 96218b8a; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\96218b8a-04de-4081-bdb3-9276db177e11.jsonl)

Context: 14 percent after setup and the Read first list (`get_usage` once, decision 340), 45 percent after review round 2's fixes, 58 percent before the mutation step, 69 percent at the full gate of E25's final tree, 72 percent at E25's pass; M-R12, a new item, is not started past 70 (decision 317). No summary of the context.

Before the prompt: this session was one of the two opened in the folder at 06:01 ET on 2026-11-23 (the planner chat's note), parked for Dwayne's "session position hold for later". It had run, before this prompt, only `git status -sb` and `git log -1` and read one memory file: no gate, no commit, no edit.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also lists a detached worktree at `b1910ec` in another session's scratchpad (not a side stream; left as it is). Session "Phase 2.5 E25 blockers and majors" in the folder had its last turn interrupted by the user just before this prompt reached here.
- HEAD `e887ba0` ("P2.5: session PP29 hand-off: ..."), level with origin, `HEAD^` = `f28e3cb` as the prompt's header; its run 1045 (45172210213), attempt 1, green: 4072 passed (headless 3287 in 615.42 s, ui 785: shard 1 264 in 805.81 s, shard 2 264 in 847.38 s, shard 3 257 in 548.86 s).
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson,mcp]"`; renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 11.84s; quick gate (docs only): 13 passed in 13.08 s. No full gate at setup: HEAD's tree had its full record (4090 tests in 1574.84 s) and its green run.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: run 1045's counts; decision 372; E25 continued | `a74ca13` | quick (docs): 13 passed in 12.75 s | 1046 (45207298580) green, 3287 passed in 799.98 s | recorded |
| E25 | `15fd386`, `86870e6`, `3e9f6b9`, `6f86a8c`, `498e2de` (and in PP29 `14409cb`, `5088291`, `193035f`, `f28e3cb`) | quick: 131 passed in 41.36 s; quick: 2105 passed in 1278.79 s; quick: 2113 passed in 1280.5 s; quick: 3254 passed in 1329.03 s; quick: 3277 passed in 1320.73 s; full: 4138 passed in 1570.28 s; screen: 803 passed in 1048.18 s | 1047 (45207810662) green, 3288 passed in 814.48 s; 1048 (45219369345) green, 3299 passed in 836.91 s; 1049 (45225356106) green, 3307 passed in 670.9 s; 1050 (45264218134) green, 3312 passed in 758.89 s; 1054 (45304005013) green, 3335 passed in 807.75 s | PASSED |
| Decision 373 recorded; the hover failure written into STATUS.md | `a308c6e` | quick (docs): 13 passed in 14.61 s | 1051 (45264411029) green, 3312 passed in 752.19 s | recorded |
| The trace plugin's moves, hover and picks (M25) | `f15deb5` | quick: 3257 passed in 1344.82 s | 1052 (45276434573) green, 3312 passed in 787.66 s | recorded |
| Hand-off, closing commit | the closing commit | full on its tree before the commit | read after the push, in the session's reply | the hand-off |

Failed gates, each with its cause (not evidence): quick, 1 failed, 2104 passed in 1276.23 s (a headless test of mine imported Qt; replaced by an attribute stand-in); quick, 1 failed, 3253 passed in 1340.55 s (the end-to-end test's hover, below); quick, 2 failed, 3253 passed in 1326.58 s (the trace plugin noted on a closed canvas; guarded); quick, 1 failed, 3254 passed in 1325.85 s (the new UI test with no session passed the group's recorded count; merged into an existing test); screen, 5 failed, 798 passed in 1050.48 s (Google Drive's "Folder location changed" window took the front at the first failure, then the Claude window; trace `.gate/trace/20261123-204726.log`).

- **E25.** Rounds 2 to 4 of the review and what each changed are in S174 to S176. The design's reach is judged at one door, `Session.push`, over every sketch of the design (a built one by its last solve's report, an unbuilt one by `past_reach` of its stored values), keyed by the feature; a refused step is taken back with each feature's values and the parameter table as they stood before it (`_take_back`, `_restore`, `_write_values`), by `UndoStack.rollback` so the redo list and what an earlier push cleared come back, with the undo list held while the step is judged; the open refuses any design that is wrong inside, its sentences naming each wrong sketch. `tools/assert_count.py` at `498e2de`: jjcad/core 12 assert, 427 raise, 23 re-raise, 12 finite; all 12, 486, 25, 13, 1871 functions (before E25, from PP29's report: jjcad/core 12, 420, 21, 8; all 12, 479, 23, 9, 1843 functions).
- **Fail first.** Each new test was seen failing before its fix or against its stub (the commits' messages list them), the files restored from copies, `git grep -n --untracked STUB -- jjcad tests tools` empty after each: round 2, 11 stubs; round 3, 5; round 4, 5; the mutation's tests on 37 mutants, each as the stub; the trace plugin's test on the plugin as it was. Not every named stub was run twice; the counts here are the stub runs made.
- **The reviews.** Round 2 on `193035f..15fd386`: FINDINGS, 1 blocker, 4 majors (S174), fixed in `86870e6`. Round 3 on `15fd386..86870e6`: FINDINGS, 1 blocker, 2 majors (S175), fixed in `3e9f6b9`. Round 4 on `86870e6..3e9f6b9`: FINDINGS, 0 blockers, 3 majors (S176), fixed in `6f86a8c`. No blocker found in the last fix, so no further round (decision 323).
- **Mutation (S178).** "229 mutant(s), one a line (320 line(s) give none): 180 killed, 47 survived, 1 timed out, 1 error(s), 0 not run; 138 headless test file(s), 9 test(s) left out as failing in the copy with no mutant; 9560.8 s (159.3 min)", over `70a3371..f15deb5`, one at a time; the figure goes to the planner chat (over decision 341's 40). 37 survivors killed by `498e2de`'s tests, each checked on the mutant itself; 10 answered. An earlier pass over the same lines (from before round 2) was stopped when round 2's fixes added lines.
- **Deep steps.** E23's walk run whole by event (decision 365): `tools/nightly.py --only fuzz`, "importer fuzz, 3 test file(s): 169 passed in 118.81s"; the command walk is in those files.
- **E25's open check (the planner chat's note).** The 16 design files at the repository root open with nothing wrong, read-only, their bytes the same before and after (`fileformat.load`, a scratch script).
- **Hands-on and goldens.** E25 is not a UI item; no hands-on step; no golden promoted.

## The canvas-grab stop rule (decision 373)

- The failure: `tests/ui/test_e2e_window.py::test_window_survives_navigation_dock_and_resize_interactions` in the quick gate of `6f86a8c`'s fixes, 12:25 to 12:48 ET, the failing step at about 12:40:05: "The canvas saw the real pointer at (684, 348) but never showed the top face hovered, though nothing else took the pointer or the window". The trace (`.gate/trace/20261123-122533.log`) held no mouse move or hover.
- Not reproduced: the gate's first 99 test files four times with the moves, hover and picks logged (58 min, all passed), and the end-to-end file 25 times under 23 spinning CPU processes and a disk writer and reader, a Defender signature update forced at each run (no rights needed; the definitions moved 1.463.433.0 to 1.463.436.0), all passed. Two read-only investigators (haiku, `reader`) found no filter that eats an idle move.
- Cause unknown; the stop rule stays open. The gate was run again on the same code and passed (3254 passed in 1329.03 s), which is not evidence that the fault is fixed. The planner chat's fact that the quick gate does not load the trace plugin was mistaken (`tools/gate.py:484` loads it); the plugin was extended so the next failure leaves the hover (`f15deb5`, M25, S177).

## Decisions recorded

- Decision 372 verbatim in `docs/status/phase-2-5-decisions.md` with its edit (`a74ca13`: item E14's fifth cost); decision 373 verbatim (`a308c6e`).

## Session-settled entries

- S174 (round 2: the unbuilt sketches, the values put back, the constraint's code, the openers' test, the rebuild's tests).
- S175 (round 3: a command's own refusal restored, a malformed sketch, a failing undo's step recorded).
- S176 (round 4: the undo that cannot rebuild, a vanished step, the open and a malformed sketch).
- S177 (the trace plugin's change under decision 373).
- S178 (the mutation step's survivors killed or answered).

## Minors decided

- Round 2 to 4 notes: taken or answered in S174 to S176; none left to a later session but E14's list: two `from_params` per push of each unbuilt sketch, not measured on a suppressed 8,000-segment import.

## Method changes

- M25 (`f15deb5`): the trace plugin notes each move over the canvas, the hover before it, the pointer's Enter and Leave and each pick's answer.

## Open points

- For the planner chat: E25's mutation step took 159.3 min for 229 mutants (decision 341's 40 minutes), one at a time; M-R12 is next (its draft is in `.gate/drafts/M-R12/`, 17 tests passed in a scratch copy, the shared-copies stub seen failing).
- For the planner chat: the end-to-end test's hover failure, cause unknown; the canvas-grab stop rule stays open (decision 373).
- For the planner chat: E14's list, two `from_params` per push of each unbuilt sketch (S175); `Document.check`'s 5.2 ms at 400 entities (decision 358, decision 372).
- For Dwayne: Google Drive's window ("Folder location changed") disturbs the screen gate; the scheduled task `jjcad-nightly` is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours; the branch `docs/benchmark-reference-2026-11` (commit `340382f`) was pushed by another party while this session worked, and is not this session's.

## Hand-off

- STATUS.md's PP30 section and Next step, `docs/progress/handoff.md`, the next prompt by `tools/make_prompt.py` (route B: M-R12), the full gate on the closing tree, this report also at `docs/progress/reports/session-pp30-report.md`; the closing commit's run is read in the session's reply.
