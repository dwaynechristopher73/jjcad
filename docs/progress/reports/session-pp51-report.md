# Build session PP51 report (Phase 2.5: method session one, M-R15 passed), 2026-12-03 and 04

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start, and again after the session's process restarted on 2026-12-04; route B, as the prompt named (decision 318).

Usage: session claude-fable-5-2 at medium: 1 request, peak context 95579 tokens, cached re-reads 72871 tokens, output 150 tokens; session claude-opus-5-5 at xhigh: 262 requests, peak context 717296 tokens, cached re-reads 115488709 tokens, output 366053 tokens; no subagent (python tools/usage_report.py --session aa59cee8; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\aa59cee8-dda7-4b7f-bf28-45a803934f06.jsonl)

The Fable request is the parked opening ("hold placement for remote session"). The usage line was printed before the closing gate; `item-check`'s agents are counted in their run records (below). Context: 32 percent of a 400,000-token window after setup (Dwayne's `/autocompact auto` at the start), then, on his `/autocompact 1M`, 16 percent of 1,000,000 at the first docs commit, 39 at M-R15's first full gate, 52 after round 2, 59 after round 3, 65 at the restart, 69 at round 4's fix, 71 at the pass. No summary of the context. The plan's weekly allowance read 93 to 96 percent through 2026-12-03 and reset to 0 on 2026-12-04; usage credits spent 0.00.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `4cdfabb` and Dwayne's record at `b1910ec` (detached, S204); `tools/stream.py where`: main checkout on `phase-2-5`, exit 0; `git status -sb` clean, no stash.
- HEAD `4cdfabb` level with origin, its subject PP50's hand-off, HEAD^ `7f6b37b`; run 1212 (47155399519), attempt 1, green, 4890 passed (headless 4027 in 813.9 s, ui 863: shard 1 286 in 739.84 s, shard 2 289 in 892.6 s, shard 3 288 in 917.93 s), read with `python tools/run_count.py 47155399519`.
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps, 3 passed in 14.17s; quick gate: 13 passed in 13.87 s (docs only). No full gate at setup: `4cdfabb`'s tree `8d0258a` had its full record (4908 passed in 1933.47 s) and run 1212 green.
- Decisions 543 to 553 recorded verbatim from the planner chat's file (sha256 `d59ef1ffcc9cbb5abf188f90e6b8b1009746a7a77c3101fd226caccbbe456def`), "Decisions 1 to 553 stand."; the SPEC's M-R15 to M-R19 and their five items; STATUS.md's Next step; M-R15 started (`7ab58f1`). Decision 545 (b) placed in CLAUDE.md's Runs line (`9704778`, M40).

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| M-R15 | **passed** | `a953c29`, `b652011`, `387a801`, `ec17360`, `928b0a9`, `488a328`, `5f67cb6`, `155fc30` | full gate of `155fc30`'s tree through `python tools/base_judge.py gate full M-R15`, from `4cdfabb`'s exported `gate.py`: 4947 passed in 2001.06 s, the pointer unmoved, no trace, its record stamped; the pass by `4cdfabb`'s `items.py` (`python tools/base_judge.py run M-R15 items pass M-R15 ...`): "M-R15 passed: a953c29, b652011, 387a801, ec17360, 928b0a9, 488a328, 5f67cb6, 155fc30; full 4947 passed in 2001.06 s", its run logged in `.gate/judge/runs.jsonl`; `tests/rising_counts.txt` unit 4001 to 4040 |

M-R16 to M-R19 were not started: the context reached 71 percent at M-R15's pass (decision 317's 70 percent line).

## Commits and runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `7ab58f1` | run 1212's counts; decisions 543 to 553; the SPEC and items of M-R15 to M-R19; M-R15 started | quick (docs): 13 passed in 13.79 s | 1213 (47194903873), attempt 1, green, 4027 passed in 1213.78 s, ui skipped |
| `9704778` | CLAUDE.md's Runs line (decision 545 (b)) | quick (docs): 13 passed in 13.85 s | 1214 (47195051728), attempt 1, green, 4027 passed in 1220.05 s, ui skipped |
| `a953c29` | M-R15: `tools/base_judge.py`, `items.py`'s base and refusal, S265 | quick: 856 passed in 416.18 s | 1215 (47200434009), attempt 1, green, 4037 passed in 1234.17 s, ui skipped |
| `b652011` | M-R15: the background-run guard's own tools gain the base runner | quick: 871 passed in 418.65 s | 1216 (47202032489), attempt 1, green, 4038 passed in 1221.83 s, ui skipped |
| `387a801` | M-R15: M41 | quick (docs): 13 passed in 16.46 s; full through the runner: 4919 passed in 1952.64 s | 1217 (47202148632), attempt 1, green, 4038 passed in 1245.96 s, ui skipped |
| `ec17360` | M-R15: item-check round 1's fixes (S266) | quick: 885 passed in 437.55 s | 1218 (47213866770), attempt 1, green, 4052 passed in 1212.44 s, ui skipped |
| `928b0a9` | M-R15: M42 | quick (docs): 13 passed in 16.71 s; full through the runner: 4933 passed in 1978.02 s | 1219 (47214005832), attempt 1, green, 4052 passed in 1261.53 s, ui skipped |
| `488a328` | M-R15: item-check round 2's fixes (S267) | quick: 892 passed in 445.37 s; full through the runner: 4940 passed in 1980.48 s | 1220 (47225103666), attempt 1, green, 4059 passed in 1055.09 s, ui skipped |
| `5f67cb6` | M-R15: item-check round 3's fixes (S268) | quick: 895 passed in 452.63 s; full through the runner: 4943 passed in 2007.75 s, not counted: the pointer moved during it (Dwayne's message) | 1221 (47234688829), attempt 1, green, 4062 passed in 859.76 s, ui skipped |
| `155fc30` | M-R15: item-check round 4's majors (S269); the pass | quick: 899 passed in 456.71 s; full through the runner: 4947 passed in 2001.06 s, the pointer unmoved | 1222 (47305464457), attempt 1, green, 4066 passed in 1133.36 s, ui skipped |

Each commit was gated before it in a command of its own and pushed alone by its full sha; every push showed its run within minutes (decision 545 (b)). `928b0a9` was amended once before its push: its first message file, written with PowerShell's Set-Content, put a byte-order mark before the subject. A first full gate of `155fc30`'s tree, 4947 passed in 2000.39 s, logged the pointer moved, from (-561, 734) to (-513, 71); `GetLastInputInfo` read 1017.5 s idle at 04:53:36, an input at about 04:36, mid-run; it was not counted and was run again clean.

## M-R15: what changed

- `tools/base_judge.py` (new): the SPEC's list of checker files, the base's version of each, and the judges run at the base. A tool runs from a plain `git archive` export of the base commit's `tools/` and `.claude/` (no worktree, invariant 6) on the working tree, so the item's own tests run its own code while the base's tool judges them. The files a judge reads as plain files are held: put back to the base for the run and given back after (only on a clean tree, one hold at a time, refused over an edit or after HEAD moved). Gate records and item-check records are stamped with what the run read; record-check stamps a digest of the record; runs from the copy are logged.
- `tools/items.py`: `start` records HEAD as the item's base (a reopened or unblocked item keeps it); `pass` refuses, first and by its own code, a pass that runs `items.py`, `item_check.py`, `base_judge.py` or `gate_counts.py` in a version other than the base's, then a commit not after the base, then any record that read a changed checker file at another version; `shown` records a start-only change's effect from a later fresh session.
- `tools/hooks/time_limit_guard.py`: `base_judge.py gate` is one of the guard's own run tools (M41, M42); `run` keeps its tool's limit.
- `.claude/skills/item-done/SKILL.md` step 6: the base runs for an item that changes a checker file.
- Fail closed, for the planner chat: the files the gate reads from the working tree (`gate_reach.py`, `gate_durations.py`, `gate_counts.py`, `static_checks.py`) and `idle_input.py` (not on the list); the per-path base for a reopened item; an outside reader of `judged.pass_by` (S265 (5), S267 (7) and (8), S269).

## item-check

| Round | Run | The reviewer | Mr. Hamilton | Tokens in, out | Ended |
|---|---|---|---|---|---|
| 1 | `wf_8afca7f2-0b8` | FAIL: 2 blockers, 4 majors | FAIL: 1 FAIL, 3 FLAGs | 21075077, 344812 | fixed in `ec17360` (S266) |
| 2 | `wf_c288b48e-15d` | FAIL: 1 blocker, 3 majors | FAIL: 1 FAIL, 4 FLAGs | 25476251, 323173 | fixed in `488a328` (S267) |
| 3 | `wf_c4f5ee73-f2a` | FAIL: 1 blocker, 4 majors | FLAG: 6 FLAGs | 22997808, 319847 | fixed in `5f67cb6` (S268) |
| 4 | `wf_1bd4abf9-815` | FLAG: 3 majors | FLAG: 6 FLAGs | 28077589, 289424 | taken or answered in `155fc30` (S269) |

Each round ran under the hold of the changed files item-check reads (`tools/hooks/time_limit_guard.py`; from round 4 also `SKILL.md`) and was recorded by `4cdfabb`'s `item_check.py` through `python tools/base_judge.py record-check`. Round 1's and round 2's Hamilton FAILs were recorded fixed (`item_check.py resolve M-R15 1 --fixed ec17360`, then `--fixed 488a328`) before the next round. Mr. Hamilton per round: FAIL, FAIL, FLAG, FLAG; no FAIL open at the pass.

## Decisions and S-entries

Decisions 543 to 553 recorded. S265 (the design), S266 to S269 (each round's rows).

## Method changes

- M40 (`9704778`): CLAUDE.md's Runs line: a session whose push shows no run for 30 minutes stops and tells Dwayne, with no side branch (decision 545 (b), placed by decision 553 (h)).
- M41 (`b652011`): the background-run guard's own tools gain `base_judge`, whose gate keeps the gate's own bounds.
- M42 (`ec17360`): for its `gate` subcommand alone; a tool it runs from the copy keeps that tool's limit.

## Minors decided

- Every note of the four rounds taken or answered in S266 to S269; none left open.

## Open points

- Next: M-R16 (route B), then M-R17 to M-R19; an item that changes a checker file runs as the item routine's step 6 says.
- For the planner chat: the fail-closed files above (an M-R16 or M-R17 that changes `gate_reach.py` or `idle_input.py` does not pass by this tool); the per-path base; a reader of `judged.pass_by`; the two moved-pointer gates.
- For Dwayne: the worktree record at `b1910ec` (S204); candidates pending, step 18's four new views among them (decision 536 (b)). The remote branch `ci-b532b54` is gone (decision 552).
