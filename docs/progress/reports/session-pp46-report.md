# Build session PP46 report (Phase 2.5: decisions 525 to 541; decision 539's limit; E14b, M-R13 and M-R14 passed; E14d in progress), 2026-11-30

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `high` at the start and again before M-R13. The prompt's route B names xhigh; asked, Dwayne chose xhigh, and `set_session_effort` refuses a session's own change, so the session asked him to type `/effort xhigh` and went on (S237 (2)). The usage report reads the transcript's requests at xhigh, the line below; the two readings differ, and `item-check`'s effort rule used `get_session`'s.

Usage: session claude-fable-5-2 at high: 1 request, peak context 96862 tokens, cached re-reads 59469 tokens, output 166 tokens; session claude-opus-5-5 at xhigh: 287 requests, peak context 628248 tokens, cached re-reads 112129042 tokens, output 253635 tokens; subagents claude-opus-5-5 at medium (1 agent): 2 requests, peak context 13812 tokens, cached re-reads 4609 tokens, output 4422 tokens; subagents claude-opus-5-5 at xhigh (5 agents): 179 requests, peak context 173033 tokens, cached re-reads 18471117 tokens, output 185516 tokens (python tools/usage_report.py --session 8ab32b4e; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\8ab32b4e-feb9-4965-b46f-e00a184bdce7.jsonl)

The usage line was printed before the hand-off's files and the closing gate; `--session PP46` finds no transcript by that name (the app's title lacks it), so it is read by the transcript's id. The workflow runs' agents are counted in their own run records, below. Context: 13 percent after setup, 31 percent at E14b's pass, 51 percent at M-R13's pass, 59 percent at M-R14's pass, about 64 percent at the hand-off. No summary of the context.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `f63b50a` and Dwayne's record at `b1910ec`; `tools/stream.py where`: main checkout on `phase-2-5`; the tree clean, no stash.
- HEAD `f63b50a` level with origin, HEAD^ `d4e5b0a`; run 1162 (46423965580), attempt 1, green, 4651 passed (headless 3807 in 643.61 s, ui 844: shard 1 280 in 806.19 s, shard 2 281 in 894.64 s, shard 3 283 in 790.74 s), read with `python tools/run_count.py 46423965580` into PP45's row.
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps, 3 passed in 12.16s; quick gate: 13 passed in 13.72 s (docs only). No full gate at setup: `f63b50a`'s tree had its full record (4669 passed in 1743.85 s) and its green run.
- The planner chat's file numbered decisions 525 to 541: recorded verbatim with the SPEC sections and `items.json` entries it lists (`7a4d5fb`).
- Dwayne typed his opt-in for the Workflow tool after the paste, so M-R13 and M-R14 were built.

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| Decision 539 (method step) | built, M34 | `057e17f` | 9 failed, 5 passed against the stubs; 14 passed on the code; quick 379 passed in 123.01 s |
| E14b | passed (decision 541 (a)) | `579a73b`, `7609850`, `ac9d6bb`, `22747eb`, `38d2859`, `85e0c86`, `083e97c`, `05b990e`, `ab1f7a1`, `d4e5b0a` | full on `82bcec3`'s tree 4683 passed in 1750.57 s; `p25c1` steps 7 and 16 by real input |
| M-R13 | passed (sequential trial) | `0008ec6`, `1479ac9`, `cf325bd`, `170668b`, `af1ac3d` | full on `af1ac3d`'s tree 4719 passed in 1753.38 s |
| M-R14 | passed (sequential trial) | `01fdf84`, `42fd540`, `0bb3f8c`, `cc2a11f` | full on `cc2a11f`'s tree 4732 passed in 1751.09 s |
| E14d | in progress: the root cause (S244) | `68ca950` | `.gate/pp46-e14d-relocate.log`: stopped at 600.1 s |

**E14b.** Its pass names E14c, E14d and E14e for the three routes decision 541 moved. `p25c1 --steps 7,16`: step 7 Enter to the solved state 260 ms (limit 1000 ms), step 16 Horizontal checked on 1,001 curves in a worker 15.0 s (limit 180 s), every functional check ok. Six views were read PASS at full size: step 7's two NEW-VIEW and step 16's open by the view-reader; step 16's checking, held and level in the session. Each of those three equals its approved golden in every pixel of the common area (0 pixels over 40); the lone run frames 54 px more at the bottom. None was promoted (decision 536 (b)).

**M-R13** (S237 to S240). It builds `.claude/workflows/item-check.js`, which runs the two lenses in parallel as typed agents and at most three typed `verifier` agents. `tools/item_check.py` merges their results by script from the run record. `items.py pass` refuses an item with no record and no `--sequential`, a lens not checked, or an open Hamilton FAIL. Decision 537's line is now the first line of every made prompt, with the header on line 2. Live proofs:

- Run `wf_930807eb-83f`: a stub verifier dropped a stub Hamilton FAIL. The FAIL stood, and `items.py pass` on a scratch copy refused (`.gate/pp46-mr13-live-proof.txt`).
- Run `wf_c9812183-f12`: the guard refused the verifier's `git -C`. The exact payloads gave exit 2 for its quick gate and its Write, and exit 0 for both controls.
- Run `wf_1a22a9aa-e1c`: four stub majors started three verifiers, with one finding left unverified.

`item_check.py record` refused at this session's effort, high, because no `meta.json` records an effort. So M-R13 and M-R14 were checked by the sequential trial.

The reviewer's round 1 found 1 blocker (a later record or `--sequential` could lose an open FAIL) and 5 majors, each fixed test first (S238). Round 2 on the fix was PASS (S239). Mr. Hamilton returned FLAG, no FAIL: four of his findings were fixed test first, two taken as evidence (S240).

**M-R14** (S241 to S243). It builds `fault-hunt` with three typed `investigator` agents on `claude-fable-5-2`, and `tools/fault_hunt.py`. **The trial on run 1152's fault (`wf_67731a7b-fb1`) did not name the cause on record.** Every investigator ran on Fable 5.2 (its `meta.json` and all 132 model fields of the transcripts) and answered in 15 lines. Cause 2 was disproved; causes 1 and 3 were not settled, because the log prints only the faster full solve. The fence is held by words alone, so the trial shows the mechanics and not the diagnosis. The investigators' effort is not recorded (`pickedEffortModel` only). The reviewer found 1 major (a run off Fable named a cause), fixed test first (S242). Mr. Hamilton returned FLAG, no FAIL: an investigator now runs no tests, each run keeps its own record, and the second halves of two tests were seen failing (S243).

**E14d** (S244). Root-cause run: `python tools/time_limit.py --limit 600 --sample 10 -- ... sketch_costs.py relocate`, stopped at 600.1 s, a "before" figure of more than 600 s. All 59 sampled stacks are in round 1's quick solve of the held 2,000-segment piece (`relocate.py:235`), inside PlaneGCS's own `solve`. The held line's end is joined to the fixed arc, so the system cannot be met, and `planegcs` 0.9.6 exposes no iteration cap. Options: (a) the worker; (b) a crossing constraint between two constant sides dropped before any solve; (c) an iteration cap, which is a dependency change.

## Runs

| Commit | Run | Result |
|---|---|---|
| `7a4d5fb` | 1163 (46472689349), attempt 1 | green, 3807 passed in 846.06 s, ui skipped |
| `057e17f` | 1164 (46476739073), attempt 1 | green, 3821 passed in 723.63 s, ui skipped |
| `82bcec3` | 1165 (46476914479), attempt 1 | green, 3821 passed in 847.53 s, ui skipped |
| `0008ec6` | 1166 (46485572614), attempt 1 | green, 3831 passed in 709.93 s, ui skipped |
| `1479ac9` | 1167 (46486056311), attempt 1 | green, 3831 passed in 769.89 s, ui skipped |
| `cf325bd` | 1168 (46494242501), attempt 1 | green, 3846 passed in 533.36 s, ui skipped |
| `170668b` | 1169 (46501557546), attempt 1 | green, 3849 passed in 895.87 s, ui skipped |
| `af1ac3d` | 1170 (46503995242), attempt 1 | green, 3857 passed in 928.28 s, ui skipped |
| `01fdf84` | 1171 (46510064131), attempt 1 | green, 3863 passed in 729.32 s, ui skipped |
| `42fd540` | 1172 (46510863126), attempt 1 | green, 3863 passed in 712.70 s, ui skipped |
| `0bb3f8c` | 1173 (46517878971), attempt 1 | green, 3867 passed in 906.02 s, ui skipped |
| `cc2a11f` | 1174 (46519547671), attempt 1 | green, 3870 passed in 556.08 s, ui skipped |
| `68ca950` | 1175 (46526948256), attempt 1 | green, 3870 passed in 697.37 s, ui skipped |

No red, cancelled or startup-failed run this session.

## Workflow usage (decision 428's guardrail 5)

| Run | Agents | Tokens |
|---|---|---|
| `wf_c9812183-f12` (M-R13 proof, two runs: the verifier type then missing) | 2 lenses, 1 verifier | 50,729 and 27,357 subagent tokens |
| `wf_930807eb-83f` (M-R13 proof, the FAIL kept) | 2 lenses, 1 verifier | 73,110 subagent tokens |
| `wf_1a22a9aa-e1c` (M-R13 cap proof) | 2 lenses, 3 verifiers | 118,501 subagent tokens |
| `wf_67731a7b-fb1` (M-R14 trial) | 3 investigators on Fable 5.2 | 243,597 subagent tokens; the record sums 4,769,581 in and 118,137 out |

All were stub or trial runs. No item's own check ran as `item-check`, so there is no sequential-against-swarm comparison yet.

## Decisions settled (S-entries)

- S237 to S240 (M-R13), S241 to S243 (M-R14), S244 (E14d's root cause), each in `docs/status/phase-2-5-decisions.md`.

## Minors decided (one line each)

- M-R13, round 2 notes 1 to 4 and 8: taken with tests (`170668b`).
- M-R13, round 2 notes 5 to 7: answered in S239.
- M-R13, Mr. Hamilton's rows 1 to 3 and 6: taken (`af1ac3d`).
- M-R13, Mr. Hamilton's rows 4 and 5: evidence, taken.
- M-R14, the reviewer's notes 1 to 6 and 9: taken (`0bb3f8c`).
- M-R14, the reviewer's notes 7 and 8: corrected in S242.
- M-R14, Mr. Hamilton's notes 5 and 6: taken (`cc2a11f`).
- M-R14, Mr. Hamilton's notes 4 and 7: answered in S243.

## Method changes

- M34: decision 539's time limit (`tools/time_limit.py`), its hook (`tools/hooks/time_limit_guard.py`) and CLAUDE.md's wait line (`057e17f`).
- M35: the verifier joins the checker guard; `item-check` and the pass refusal (`0008ec6`).
- M36: the opt-in line first in every made prompt, the header on line 2 (`0008ec6`).
- M37: the investigator joins the checker guard; `fault-hunt` (`01fdf84`).

## For the planner chat and Dwayne

- E14d continues next session from S244, test first.
- `item-check`'s three verifiers share `.pytest_tmp` when they run tests at once (S243 row 1).
- The two effort readings (high and xhigh) differ: say which the next session should trust.
- For Dwayne: the worktree record at `b1910ec` (S204); the hands-on candidates pending (decision 536 (b)).
