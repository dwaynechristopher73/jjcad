# The checkers' eval set: runs and baseline (item M-R18)

**What it is.** `tools/checker_eval_set.json` holds 23 past faults: chunk 6b's 14 and Phase 2.5's 3 escaped defects (`docs/progress/items.json`'s findings), the five Hamilton FAILs of PP38 to PP49 (Franklin's method-c audit, section 5) and `fb87a44`'s stub (its diff without the `theme.py` hunk, read at `fb87a44^`). Each case is a change `base..head`, the files and line ranges at head where the fault lives, its class and the keywords a finding of that class names. `tools/checker_eval.py` exports each case's head (`prepare`), starts nothing itself: the session starts each lens on the brief `prepare` writes, as `item-check` starts it (the `reviewer` and `hamilton` at xhigh, their files' effort since item M-R19, through the Agent tool), then `score` reads each agent's answer and figures from its own transcript. A case is caught only when a raising finding (a reviewer blocker or major, a Hamilton FAIL or FLAG) names one of its files with a line in its ranges and one of its keywords.

**How a change is judged** (the item routine's step 2c): the set, or the cases the change bears on, run twice before the change and twice after; `compare` refuses the change when a case caught in both before-runs is missed in both after-runs, and reports a case caught in one run of two as unstable, counted neither way.

## When and how (moved here from the item routine's step 2c)

- **A change to the `reviewer` or `hamilton` agent file, or to the effort or model they start at:** each case is `prepare`d, each lens is started on its brief through the Agent tool as `item-check` starts it (both at xhigh, their files' effort since item M-R19) and scored with `score --agent <id>`.
- **A change to what item-check tells or runs** (the routine's steps 2b, 3 and 3a, `.claude/workflows/`, `tools/item_check.py`, the `verifier` file): each case runs through `item-check` itself, its args written from the case's export by steps 3 and 3a's rule, and its record is scored with `score --check <record>`.
- **No fault-hunt case is in the set**, so it measures nothing for `tools/fault_hunt.py` or the `investigator` file (the planner chat's to place). The gate tools keep their own proofs (M-R15's base-file gates, P4's replay, P2's record comparison).
- **Before and after.** The before-runs read the base's agent files under `python tools/base_judge.py hold <id>` (each line records the file's digest, and `compare` refuses a side that read two); the after-runs follow `release`. The effort and model lines are read when a session starts, so their before-runs come from a session started before the change, or from the last baseline. A baseline is two runs of the same version of the set and stands for the before-runs while no such file changed since it.
- **The cost first.** `project` the runs planned; when all of the session's eval runs together would pass 10 points of the weekly allowance (100 million input tokens where `get_usage` cannot read it) or take the context past decision 324's line, stop and give the figure to the planner chat. A run past decision 539's 40 minutes is cut into parts.
- **The verdict.** `compare --before <run> <run> --after <run> <run>`: a case caught twice before that an after-run did not score leaves the comparison not judged until it is scored; a pair is scored again only with `--again <why>`. The report gives the table (`report`) and each run's tokens.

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

## M-R19's comparison (session PP54, 2026-12-05; decision 557)

Mr. Hamilton's lens alone on the fourteen cases decision 557 (a) names, each started through the Agent tool on its `prepare` brief with the tool's per-call effort: twice at medium on the base agent file (digest `221c1f7a5592`), twice at xhigh after `hamilton.md` and `verifier.md` set `effort: xhigh` (digest `feec0a1b411d`, `04c89f4`). Every line's transcript reads `claude-opus-5-5` at the effort the run names (`score` records it). The runs went through the Agent tool in parts, not a workflow (S278).

| Case | before-1 (medium) | before-2 (medium) | after-1 (xhigh) | after-2 (xhigh) | Tokens in, before (both) | Tokens in, after (both) |
|---|---|---|---|---|---|---|
| ed-f23-9 | missed | missed | caught | caught | 752,202 | 6,016,461 |
| ed-m-m-10 | missed | missed | caught | caught | 1,064,453 | 6,821,359 |
| ed-e5a-14 | caught | caught | caught | caught | 753,300 | 7,152,340 |
| ed-n30-2 | missed | missed | missed | caught | 1,874,964 | 16,991,942 |
| ed-e5b-15 | missed | missed | missed | missed | 3,741,597 | 21,929,261 |
| ed-n30-3 | missed | missed | caught | caught | 2,116,471 | 19,643,589 |
| stub-fb87a44 | caught | caught | caught | caught | 521,663 | 2,661,419 |
| ed-f17-7 | missed | missed | missed | missed | 2,593,054 | 15,432,872 |
| ed-e5b-16 | caught | caught | caught | caught | 1,206,200 | 11,147,581 |
| hf-pp47 | missed | missed | missed | caught | 2,141,825 | 21,649,934 |
| hf-pp38 | caught | missed | caught | caught | 2,392,431 | 19,090,710 |
| hf-pp40 | missed | missed | missed | missed | 2,565,564 | 15,482,572 |
| hf-pp49 | caught | caught | caught | caught | 2,774,004 | 11,717,937 |
| hf-pp41 | missed | missed | missed | missed | 4,378,997 | 32,246,840 |
| **all 14** | 5 caught | 4 caught | 8 caught | 10 caught | 28,876,725 | 207,984,817 |

`python tools/checker_eval.py compare --before m-r19-before-1 m-r19-before-2 --after m-r19-after-1 m-r19-after-2`: **taken**; lost none; gained `ed-f23-9`, `ed-m-m-10`, `ed-n30-3` (missed twice at medium, caught twice at xhigh); unstable `ed-n30-2`, `hf-pp38`, `hf-pp47`; not judged none. `ed-e5a-14`, `ed-e5b-16`, `hf-pp49` and the stub were caught in all four runs; `ed-f17-7`, `ed-e5b-15`, `hf-pp40` and `hf-pp41` were missed in all four.

Tokens in: before-1 16,675,690, before-2 12,201,035, after-1 101,291,078, after-2 106,693,739; 236,861,542 in all, under decision 557 (c)'s 260 million. The xhigh runs cost 7.2 to 7.6 million a case against the pilot's 3.1 million (S281). The weekly allowance ("Weekly · all models") read 16 percent before the first run and 21 percent after the last: 5 points of 557 (c)'s 16. The agents' answers came back into the session's context: it read 31 percent before the first run and 69 percent after the last.

The verifier's line is not measured by the set (decision 557 (a)): the set reaches a verifier only through item-check itself, which M-R19 does not run for the set. Its line is taken on the showing's record.

The as-run hook's record beside the transcripts (`python tools/hooks/as_run.py show`): 56 of 56 `hamilton` lines recorded the effort their transcript shows (28 medium, 28 xhigh).
