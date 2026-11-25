# Build session PP32 report (Phase 2.5: E13 passed), 2026-11-24

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start and again before E13; the prompt's header named route F, Fable 5.2 at medium. Another model than the header's: Dwayne was told in the chat at setup and by a push note before the first item; no answer came, and every request ran on Opus 5.5 at xhigh (the weekly Fable window read 47 percent at the start, so its usage was not out).

Usage: session claude-opus-5-5 at xhigh: 196 requests, peak context 852335 tokens, cached re-reads 116946361 tokens, output 293513 tokens; subagents claude-opus-5-5 at high (1 agent): 7 requests, peak context 61622 tokens, cached re-reads 249955 tokens, output 9261 tokens; subagents claude-opus-5-5 at xhigh (2 agents): 25 requests, peak context 307964 tokens, cached re-reads 3604454 tokens, output 67291 tokens (python tools/usage_report.py --session 78f8b77f; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\78f8b77f-54d8-487b-a035-80a6e5e1eefd.jsonl)

The usage line was printed before the closing gate; what follows it is not in it.

Context: 15 percent after setup and the Read first list, 65 percent at E13's first gate, 71 percent at its push, 85 percent at its pass. No summary of the context. E19 was not started: the context passed 70 percent inside E13 (decision 317).

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also lists a detached worktree at `b1910ec` in another session's scratchpad (left as it is).
- HEAD `7faa81c`, level with origin, `HEAD^` = `e702800`; its run 1060 (45446288684), attempt 1, green: 4134 passed (headless 3349 in 516.01 s, ui 785: shard 1 264 in 853.3 s, shard 2 264 in 836.32 s, shard 3 257 in 811.22 s). The session's window had been parked since 04:18 ET ("hold for later") and started nothing before the prompt.
- Install; renderer check "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 12.41s; quick gate (docs only): 13 passed in 13.05 s. No full gate at setup: HEAD's tree had its record (4152 tests in 1634.78 s) and its green run.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: decisions 381 to 385; run 1060's counts | `2ce8883` | quick (docs): 13 passed in 12.84 s | 1061 (45453464841) RED, 1 failed, 3348 passed in 871.68 s | recorded; the red run's fix is `a3af59b` |
| Decision 385 (M27) | `906655f` | quick: 132 passed in 166.75 s | 1062 (45454677131) green, 3350 passed in 862.27 s | built |
| Fix of run 1061 | `a3af59b` | quick: 56 passed in 42.59 s | 1063 (45474555794) green, 4135 passed (headless 3350 in 853.69 s, ui 785: shard 1 264 in 839.11 s, shard 2 264 in 566.36 s, shard 3 257 in 793.21 s) | fixed |
| The end-to-end test's hover (the stop rule) | `c266189` | quick: 474 passed in 582.43 s | 1064 (45481949559) green, 3355 passed in 717.45 s | root cause and fix (S182) |
| E13 | `25cba7d`, `2722798`, `113faec`, `9bb1fe1` | full: 4228 passed in 1663.23 s; full: 4251 passed in 1677.25 s; quick: 2872 passed in 1365.32 s; screen: 817 passed in 1064.19 s; full: 4252 passed in 1674.91 s | 1065 (45486824058) green, 3415 passed in 742.04 s; 1066 (45505138787) green, 3434 passed in 549.82 s; 1067 (45505147641) green, 3435 passed in 584.76 s; 1068 (45519939833) green, 3435 passed in 883.41 s | PASSED |
| E19 | none | none | none | not started |
| Hand-off, closing commit | the closing commit | full on its tree before the commit | read after the push, in the session's reply | the hand-off |

Gates that failed: the quick gate widened to the whole suite on E13's first tree, 2 failed, 4221 passed in 1659.14 s (the registry's golden, stale after one help sentence; remade); E13's second full gate, 1 failed, 4222 passed in 1659.54 s (the end-to-end test's hover, below). One quick gate (`113faec`) was stopped by hand because the KB tables were stale, its four processes ended by their ids, and run again whole.

- **E13.** `jjcad/core/recovery.py`: one recovery copy for each design with unsaved changes, the design without its body cache, in `<data folder>\recovery`; a lock file per process, so a running JJ CAD's copy is not offered; a crash's copy stays until it is opened and saved, or deleted. Each save first keeps the file's previous version in `<data folder>\backup`, five of each. `jjcad/ui/recovery_timer.py`: 5 minutes, 5 to 120, waits for a dialog of the design, a box, a held button or a transaction, writes nothing while unchanged. Recover Documents under the arrow beside Save; the launch offers what is left. The crash report names the copy; a native crash leaves a report (`faulthandler`). API 1.38. S181 has the readings and Autodesk's words read on the way (the interval's 5 to 120, the startup dialog).
- **Found by the item's own tests while building:** a copy whose file date Windows' clock functions refuse was left out of the list; now listed.
- **Run 1061, red on a docs-only commit.** `test_a_redundant_refusal_on_a_long_chain_is_bounded_by_its_budget`, "the refusal took 3.711 s, past its budget", a fixed 3.0 s on a runner slow for its whole job (871.68 s; run 1060 516.01 s). It is judged against the same edit accepted, measured in the same run (decision 383's rule): on this PC 0.671 s against a limit of 1.848 s. Seen failing on the timing line with the search two seconds past its budget (2.682 s for 1.844 s).
- **The canvas-grab stop rule met (invariant 9).** The end-to-end test failed at its first hover, as in PP30 (decision 373). M25's trace (`.gate/trace/20261124-145129.log`) shows the pointer's Enter and no move after it. Reproduced on the real pointer, nobody at the mouse, put back after: one placement, or two with the thread busy between, gave an Enter and no hover four times of four; the helper's own two once of two; a placement made after the Enter gave the hover each time. Qt's Windows plugin keeps the first move into a window for its Enter, and two placements 50 ms apart can arrive as one. Fixed in `tests/ui/real_pointer.py`, the test failing first at 80 and 300 ms; `real_pointer_proof.py` 3 passed. JJ CAD's code is not at fault. The rule is Dwayne's to close.
- **Mutation, every mutant of E13's core lines.** First step: 207 mutants, 151 killed, 52 survived, 4 no Python, 34.2 min. On the review's fixes: "226 mutant(s), one a line (392 line(s) give none): 196 killed, 26 survived, 0 timed out, 4 error(s), 0 not run", 8 workers, the longest run alone 267.6 s of its 600 s, 2511.0 s (41.9 min: over the 40 of decision 341, for the planner chat). Five killed in `9bb1fe1`, 21 answered (S184). One verdict differed alone (`logging_setup.py:44`, S184).
- **Review.** Round 1 on c266189..25cba7d: FINDINGS, 1 blocker (the hands-on step's relaunch ran with the input guard off inside the try whose except presses Esc) and 4 majors (a recovered design's copy deleted while open left no copy; a full disk's version took the room the save needs; versions ordered by the clock; two status-bar sentences untested at the window), each fixed test first in `2722798` (S183). Round 2 on the blocker's fix alone: PASS.
- **Deep steps.** Mutation as above. Property, because the save's writer changed: 1 failed, 3 passed in 324.99 s; the failure is an older fault of the sketch's Offset, the same 16 steps failing with the same words on `7faa81c`, no sketch, solver or kernel file changed in this session (S185, queue row Q22). `items.py pass E13` ran in the same command as that result was first read, before the failure was looked into; the pass stands on the evidence read after it. Random and fuzz: not run, their subjects unchanged.
- **Hands-on.** `p25c1` step 9 by real input: PASS at its first run; its three views read at full size, `step_09_edit` and `step_09_recovered` promoted (new), `step_09_offered` not compared (the copy's time). `step_10_preferences` promoted, its cause E13's interval row; step 10 run again: PASS. `p2c6b` step 29's `step_29_preferences` and `step_29_applied` are moved by the same row and not promoted: a lone run frames that step's other views off their goldens, so they wait for a whole run.

## Decisions recorded

- Decisions 381 to 385 verbatim (`2ce8883`), the pointer beside decision 371's record; 385 built in `906655f`.

## Session-settled entries

- S181 (E13, what the SPEC leaves open), S182 (the hover's root cause; run 1061), S183 (the review's round 1), S184 (mutation, hands-on, round 2), S185 (the deep property step's older fault).

## Minors decided

- Round 1's 13 notes and round 2's five: each taken or answered (S183, S184).

## Method changes

- M27 (`906655f`): one run of a mutant has 600 s, and the mutation step names the longest run made alone (decision 385); SKILL.md's step 2a says so.

## Open points

- For Dwayne: the canvas-grab stop rule's hover fault has its cause and fix (S182, `c266189`): yours to close.
- For the planner chat: the session ran on Opus 5.5 at xhigh where route F names Fable 5.2 at medium.
- For the planner chat: E13's mutation step, 41.9 min for 226 mutants, 249 of its 475 runs the judging again alone.
- For the planner chat: the older Offset fault (Q22, S185); a STEP read that ends replaces a design edited since its question, unasked (E11's behaviour, its recovery copy with it, S183); rows U121 and U122's evidence and backlog row P90; `p2c6b` step 29's two views at the next `--all`.
- For Dwayne: the scheduled task `jjcad-nightly` is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours.

## Hand-off

- STATUS.md's PP32 section and Next step, `docs/progress/handoff.md`, the next prompt by `tools/make_prompt.py` (session PP33, route F: E19, E22; 1162 words, 20 claims, 0 FAIL), the full gate on the closing tree, this report also at `docs/progress/reports/session-pp32-report.md`; the closing commit's run is read after the push, in the session's reply.
