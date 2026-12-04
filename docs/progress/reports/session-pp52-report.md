# Build session PP52 report (Phase 2.5: method session one continued, M-R20 and M-R16 passed), 2026-12-04

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start; route B, as the prompt named (decision 318).

Usage: session claude-fable-5-2 at medium: 1 request, peak context 95560 tokens, cached re-reads 44681 tokens, output 130 tokens; session claude-opus-5-5 at xhigh: 234 requests, peak context 720217 tokens, cached re-reads 110657511 tokens, output 297648 tokens; subagents claude-opus-5-5 at xhigh (4 agents): 106 requests, peak context 158526 tokens, cached re-reads 11020929 tokens, output 76086 tokens (python tools/usage_report.py --session fb8d97a5; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\fb8d97a5-aaa0-4d1d-a0e4-21e6cef65230.jsonl)

The Fable request is the parked opening ("hold placement for remote session"). The usage line was printed before the closing gate; `item-check`'s agents are counted by `python tools/usage_report.py --workflow <run>` (below and `docs/testing/method-baselines.md` (e)). Context (`get_usage`, a 1,000,000-token window read at setup, decision 554 (g)): 14 percent after setup, 46 at M-R20's first full gate, 54 at its pass, 64 at M-R16's first full gate, 71 at its pass. No summary of the context. The weekly allowance read 2 percent (all models) and 0 (Fable) at setup, 6 and 4 at the hand-off; usage credits spent 0.00.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `9f018f2` and Dwayne's record at `b1910ec` (detached, S204); `tools/stream.py where`: main checkout on `phase-2-5`; `git status -sb` clean, no stash.
- HEAD `9f018f2` level with origin, its subject PP51's hand-off, HEAD^ `155fc30`; run 1223 (47321819248), attempt 1, green, 4929 passed (headless 4066 in 1037.91 s, ui 863: shard 1 286 in 732.34 s, shard 2 289 in 989.03 s, shard 3 288 in 640.24 s), read with `python tools/run_count.py 47321819248`.
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps, 3 passed in 13.61s; quick gate: 13 passed in 14.4 s (docs only). No full gate at setup: `9f018f2`'s tree `9a64a19` had its full record (4947 passed in 1999.93 s) and run 1223 green.
- Decision 554 recorded verbatim from the planner chat's file (sha256 `52bbbde642337cb5aeef1e2b984b7afede357d7e4e7c4e506af09dd690e542d2`), "Decisions 1 to 554 stand."; M-R20's SPEC section and item; STATUS.md's Next step; M-R20 started (`e3abe77`). The planner file's prompt replaced PP51's (decision 554 (e)).

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| M-R20 | **passed** | `3a9d5a9`, `df54820` | full gate of `df54820`'s tree through `python tools/base_judge.py gate full M-R20`, from `9f018f2`'s exported `gate.py`: 4956 passed in 2020.83 s, the pointer unmoved, no trace, its record stamped; the whole suite under the new hook from a stand-in copy of `df54820`'s `tools/`: 4956 passed in 2024.68 s, eight modules loaded; the pass by `9f018f2`'s `items.py` (`python tools/base_judge.py run M-R20 items pass M-R20 ...`), its trace `judged.pass_by` `a2ea8e4`, the base's `tools/items.py`; `tests/rising_counts.txt` unit 4040 to 4049 |
| M-R16 | **passed** | `57ecff5`, `f6b9adb` | full gate of `f6b9adb`'s tree through `python tools/base_judge.py gate full M-R16`, from `df54820`'s copy, the first gate whose processes load the base's modules by M-R20's hook: 4961 passed in 2023.77 s, the pointer unmoved, no trace, its record stamped with `loaded` naming eight modules at `df54820`; the pass: "M-R16 passed: 57ecff5, f6b9adb; full 4961 passed in 2023.77 s"; `tests/rising_counts.txt` unit 4049 to 4054 |

M-R17 to M-R19 were not started: the context reached 71 percent at M-R16's pass (decision 317's 70 percent line). M-R20 and M-R16 changed no `jjcad/core` or `jjcad/solver` line, sketch model, shared fixture or importer: no mutation, property, random-order or fuzz step.

## Commits and runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `e3abe77` | run 1223's counts; decision 554; M-R20's SPEC and item; M-R20 started | quick (docs): 13 passed in 14.02 s | 1224 (47336985672), attempt 1, green, 4066 passed in 1242.64 s, ui skipped |
| `3a9d5a9` | M-R20: `tools/gate_judged.py`, `gate.py`, `base_judge.py`, `verify_report.py`; S270 | quick: 506 passed in 258.57 s; full through the runner: 4953 passed in 2022.04 s | 1225 (47341478293), attempt 1, green, 4072 passed in 1025.15 s, ui skipped |
| `df54820` | M-R20: item-check round 1's fixes (S271) | quick: 509 passed in 263.94 s; full under the hook from a stand-in copy: 4956 passed in 2024.68 s; full through the runner: 4956 passed in 2020.83 s | 1226 (47352057120), attempt 1, green, 4075 passed in 958.97 s, ui skipped |
| `57ecff5` | M-R16: the reach notes, `usage_report.py --by-item` and `--workflow`, the baselines (S272); M-R20's pass files; M43 | quick: 427 passed in 208.18 s; full through the runner: 4959 passed in 2024.36 s | 1227 (47366985228), attempt 1, green, 4078 passed in 1040.45 s, ui skipped |
| `f6b9adb` | M-R16: item-check round 1's fixes (S273) | quick: 58 passed in 39.09 s; full through the runner: 4961 passed in 2023.77 s | 1228 (47376744989), attempt 1, green, 4080 passed in 1113.89 s, ui skipped |

Each commit was gated before it in a command of its own and pushed alone by its full sha; every push showed its run within minutes (decision 545 (b)). Every full gate read the pointer unmoved, (-416, 288) before and after.

## M-R20: what changed

- `tools/gate_judged.py` (new): in a gate run from an item's base copy, each process the gate starts for its judging (its pytest runs, the count check's collection, the static checks) gets a start-up hook: a `sitecustomize` in the copy's own folder, first on that process's `PYTHONPATH`, its settings in `JJCAD_GATE_JUDGED`, which it takes out of the environment (a process a test starts loads the item's code). It loads the copy's `tools/gate*.py` (but `gate.py`), `idle_input.py`, `memory_ceiling.py`, `static_checks.py` and `trace_diag.py` under the names the gate, pytest and `tests/conftest.py` import them by, their paths read in the working tree, and writes a marker of what it loaded.
- `tools/gate.py`: a judged process with no marker, or an error in it, fails the level in words; a judged pytest run carries `-p no:xdist`; the record keeps `judged.loaded`. `tools/base_judge.py`: the three modules on the list and read by every level; the stamp keeps `loaded`; a changed module of the gate's processes passes only where `loaded` names it at the base. `tools/verify_report.py`: every passed item with a base was passed by its base's `items.py`.
- Left for the planner chat: the conftests below `tests/`, `golden.py`, `imagecompare.py` and `kb_gen.py`, read from the working tree; `desktop_lock.py` left off (S270 (4)); xdist's workers before P2.

## M-R16: what changed

- `tools/gate.py`: each quick's reach notes in its `runs.jsonl` entry (`reach`: the lines, the cut's N, M and minutes, `whole_suite`), kept by the full level's line where quick runs it instead.
- `tools/usage_report.py`: `--by-item` (a session's requests by each item's window, a window ending at its pass, its block or the session's next start), `--workflow` (each agent's tokens and wall time), `--name`.
- `docs/testing/method-baselines.md`: (a) the reach notes; (b) PP37 to PP49's 12 red runs, 30 failing tests, 5 (17 percent) in a changed or recently red test, read at the test level; (c) the replay, 25.8 min by the import map and 21.7 by the cut, beside the live gates' 18.4 and 17.6 (49 of 56 cut nothing); (d) the three long gaps: PP45 a session fault, PP47 and PP49 Dwayne's pauses; (e) both items' item-check agents; (f) M3 and M4; (g) `get_usage` as returned.

## item-check

| Item | Run | The reviewer | Mr. Hamilton | Tokens in, out (`record`) | Per request (`--workflow`) | Ended |
|---|---|---|---|---|---|---|
| M-R20 | `wf_b6e21dd3-8b6` | FLAG: 2 majors | FLAG: 4 FLAGs | 48682150, 380269 | 185 requests, 24507831 in, 175686 out | fixed in `df54820` or answered (S271) |
| M-R16 | `wf_b2b0e167-009` | FLAG: 3 majors | FAIL: 1 FAIL, 6 FLAGs | 43329103, 305038 | 204 requests, 22539803 in, 138534 out | fixed in `f6b9adb` or answered (S273) |

Mr. Hamilton per item: M-R20 FLAG (four FLAGs, three found real and fixed test first, one named for the planner chat); M-R16 FAIL, the red runs' "recently red" read by test file, fixed at its root in `f6b9adb` (the session read each cited log line itself; 5 of 30, not 8) and recorded with `python tools/item_check.py resolve M-R16 1 --fixed f6b9adb`; its six FLAGs taken or named. M-R20's record was written by `9f018f2`'s `item_check.py` through `python tools/base_judge.py record-check` (it changes `base_judge.py`); M-R16's by `tools/item_check.py record`. One round each (decision 323: no blocker). `record`'s token figure adds every transcript line and is about twice the per-request count (S273 row 4).

## Decisions and S-entries

Decision 554 recorded. S270 (M-R20's design), S271 (its round), S272 (M-R16's settled points), S273 (its round).

## Method changes

- M43 (`3a9d5a9`): the gate's own modules judged at the base: each process a gate at the base starts loads the base copy's modules through a start-up hook; the record names them; the pass judges a changed module by them; `verify_report.py` reads every pass trace.
- M44 (`57ecff5`): quick's reach notes kept in `runs.jsonl`; `usage_report.py` by item and by agent; the baselines file.

## Minors decided

- M-R20: every note of round 1 taken or answered in S271. M-R16: every note of round 1 taken or answered in S273.

## Open points

- Next: M-R17 (route B), then M-R18 and M-R19; a checker change runs through `tools/base_judge.py`, and `idle_input.py` and `gate_reach.py` are now judged at the base by M-R20's hook.
- For the planner chat: judged gates stay one process (`-p no:xdist`) until P2 judges xdist's workers; `item_check.py record`'s token count; who records per-item usage from now on; the cut wider than the import map (P4); M-R17's gain on the three gaps about 0 h; the files read from the working tree and not on the list; the time limit's sampler crashed `gate_reach.py 30`'s child (S245 (7), S272 (3)).
- For Dwayne: decision 554 (d), the input at about 04:36 on 2026-12-04 during `155fc30`'s first full gate (asked in the session; no answer yet); the worktree record at `b1910ec` (S204); candidates pending (decision 536 (b)).
