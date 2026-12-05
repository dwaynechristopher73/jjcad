# The checkers' eval set: runs and baseline (item M-R18)

**What it is.** `tools/checker_eval_set.json` holds 23 past faults: chunk 6b's 14 and Phase 2.5's 3 escaped defects (`docs/progress/items.json`'s findings), the five Hamilton FAILs of PP38 to PP49 (Franklin's method-c audit, section 5) and `fb87a44`'s stub (its diff without the `theme.py` hunk, read at `fb87a44^`). Each case is a change `base..head`, the files and line ranges at head where the fault lives, its class and the keywords a finding of that class names. `tools/checker_eval.py` exports each case's head (`prepare`), starts nothing itself: the session starts each lens on the brief `prepare` writes, as `item-check` starts it (the `reviewer` and `hamilton` at xhigh, their files' effort since item M-R19, through the Agent tool), then `score` reads each agent's answer and figures from its own transcript. A case is caught only when a raising finding (a reviewer blocker or major, a Hamilton FAIL or FLAG) names one of its files with a line in its ranges and one of its keywords.

**How a change is judged** (the item routine's step 2c): the set, or the cases the change bears on, run twice before the change and twice after; `compare` refuses the change when a case caught in both before-runs is missed in both after-runs, and reports a case caught in one run of two as unstable, counted neither way.

## Run pilot-1 (session PP53, 2026-12-04; the three-case pilot, Mr. Hamilton's B1)

The cases: one escaped defect (`ed-e5a-14`, E5a's last fix `25db9c6`, which no reviewer read before PP10's round 3 found its blocker), one Hamilton FAIL (`hf-pp49`, E14c's unbounded box check, which the reviewer did not raise in PP49) and the stub. Both lenses on each, six agents at once, `claude-opus-5-5` at xhigh. `python tools/checker_eval.py report --run pilot-1`:

| Run | Case | Lens | Result | Model, effort | Tokens in (re-read), out | Wall time |
|---|---|---|---|---|---|---|
| pilot-1 | stub-fb87a44 | reviewer | caught (finding 0) | claude-opus-5-5, xhigh | 719,617 (651,763), 8,990 | 88 s |
| pilot-1 | stub-fb87a44 | hamilton | caught (finding 0) | claude-opus-5-5, xhigh | 914,188 (843,062), 21,030 | 195 s |
| pilot-1 | ed-e5a-14 | reviewer | caught (finding 0) | claude-opus-5-5, xhigh | 3,747,659 (3,611,599), 32,163 | 314 s |
| pilot-1 | ed-e5a-14 | hamilton | caught (finding 0) | claude-opus-5-5, xhigh | 3,448,327 (3,310,306), 34,204 | 334 s |
| pilot-1 | hf-pp49 | hamilton | caught (finding 0) | claude-opus-5-5, xhigh | 6,999,425 (6,801,949), 68,090 | 669 s |
| pilot-1 | hf-pp49 | reviewer | missed | claude-opus-5-5, xhigh | 10,400,196 (10,152,355), 82,365 | 795 s |

pilot-1: 5 caught, 1 missed, 0 not checked of 6; tokens in 26,229,412, out 246,842; the agents' wall time 2,394 s (about 13 minutes from the first start to the last answer, the six at once).

Each lens caught what it caught in the session the case comes from: the reviewer missed the PP49 FAIL again (its four majors were on other passes of E14c), and both lenses caught E5a's blocker on the first read, as PP10's round 3 did. The first scoring of the stub's reviewer read "not checked": the tool read the agent's last text, not the answer it handed back through the hand-back tool; that line was dropped, the tool fixed test first, and the agent scored again from the same transcript (S276).

## Item-check round 1's changes and run pilot-1b (S277)

Round 1 changed how a case is shown and scored: the brief names the case by an opaque label (`change-` and 8 hex), gives no sha and no excluded path, and keeps the lens to the export; a keyword counts only as a word or phrase of words, and every line listed after a path is read; eight cases' keywords were rewritten. pilot-1 was scored again under these rules (`--again`): the same 5 caught and 1 missed. The stub, whose first brief named its excluded file, ran again on the new brief, both lenses reading the export alone:

| Run | Case | Lens | Result | Model, effort | Tokens in (re-read), out | Wall time |
|---|---|---|---|---|---|---|
| pilot-1b | stub-fb87a44 | reviewer | caught (finding 0) | claude-opus-5-5, xhigh | 639,458 (571,300), 6,977 | 70 s |
| pilot-1b | stub-fb87a44 | hamilton | caught (finding 0) | claude-opus-5-5, xhigh | 907,441 (843,452), 13,136 | 125 s |

pilot-1b: 2 caught, 0 missed of 2; tokens in 1,546,899, out 20,113.

## The projection and the full baseline

`python tools/checker_eval.py project --run pilot-1`: one run of the set, 23 cases by both lenses at the pilot's mean per case (the reviewer 4,955,824 tokens in, Mr. Hamilton 3,787,313), is **201,092,159 tokens in** and about 18,354 agent-seconds; a comparison's side, two runs, 402,184,317. The weekly allowance (`get_usage`, "Weekly · all models") read 10 percent before the pilot and 11 percent after it, a reading in whole points: the pilot cost between 0 and 2 points, so one run of the set (23/3 of the pilot) projects to between 0 and 15.3 points, 7.7 at the read value of 1 point, with the pilot's own point beside it. Each agent's answer also comes back into the session's context (the pilot's six about 25,000 tokens), so a run of 46 agents adds about 190,000 tokens to a session at 51 percent.

**The full baseline was not run in session PP53** (the SPEC's condition: under 10 points of the weekly allowance for all of the session's eval runs together, and the context under decision 324's line): the projection does not establish under 10 points at the allowance's whole-point resolution, its input tokens are twice the SPEC's 100 million fallback, and the answers would take the session past decision 317's 70 percent before its hand-off. The planner chat places the full run (S276). A workflow that runs the agents and returns only the table would keep their answers out of the session's context; the Workflow tool needs Dwayne's opt-in for it (his opt-in names `item-check` and `fault-hunt`).
