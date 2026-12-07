# Build session PP57 report (Phase 2.5: method session two, M-R23 passed), 2026-12-06

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start; route B, as the prompt named (decision 318).

Usage: session claude-opus-5-5 at xhigh: 250 requests, peak context 723734 tokens, cached re-reads 114210719 tokens, output 366073 tokens; no subagent (python tools/usage_report.py --session 4fece39e; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\4fece39e-b4c1-4141-95b6-ddeb497ee19a.jsonl)

The usage line was printed before the closing gate; `--session PP57` names no transcript, so the transcript id was passed. item-check's five agents ran in one workflow, counted by `record` below. `get_usage` read 13 percent at setup, 53 before M-R23's first quick gate, 63 after item-check, 71 at M-R23's pass. Dwayne paused the session once ("Pause", then "Resume"), after the plant run; nothing ran meanwhile.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `098f4202` and Dwayne's record at `b1910ec7` (detached, S204); `tools/stream.py where`: main checkout on `phase-2-5`; `git status` clean, no stash. The Agent tool offers `reviewer`; the prompt's last line reached the session.
- HEAD `098f420` level with origin, its subject PP56's hand-off, HEAD^ `b7cf186`; run 1262 (47657233660), attempt 1, green, 5043 passed (headless 4180 in 1447.2 s, ui 863: shard 1 286 in 919.2 s, shard 2 289 in 735.7 s, shard 3 288 in 725.57 s), read with `python tools/run_count.py 47657233660`.
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 57.9 fps, 3 passed in 18.75s; quick gate: 13 passed in 14.68 s (docs only). No full gate at setup: `098f420`'s tree `11638ce` had its full record (5061 passed in 2149.38 s).
- The planner chat's file numbers decision 561; `f0789ad` recorded it verbatim (sha256 `37b11768...`, the method checked on decision 560's recorded text, `ceb0dc99...`), made its edits (M-R28's ITEM line, Behaviour, Tests and Source; STATUS.md's Next step) and run 1262's counts into PP56's row; M-R23 started.

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| M-R23 | **passed** | `f99e1ae`, `fd15c04`, `2fcda40`, `b28ac02` | full gate at the base on `b28ac02`'s tree (`python tools/base_judge.py gate full M-R23`): "full: 5089 passed in 2264.75 s", the pointer unmoved, no trace, "the full gate of M-R23 ran at its base 098f420 on the judged tree cae87d65ca19; its record is stamped"; `python tools/items.py pass M-R23`: "M-R23 passed: f99e1ae, fd15c04, 2fcda40, b28ac02; full 5089 passed in 2264.75 s", "unit 4154 to 4182" |
| M-R24, M-R28, M-R25 to M-R27 | not started | none | the window read 71 percent at M-R23's pass (no new item past 70, decision 317); M-R24 goes to the next prompt |

`python tools/base_judge.py status M-R23`: "M-R23: base 098f420; 2 checker path(s) changed": `tools/gate.py` ("the gate: from the copy") and `tools/gate_reach.py` ("the gate: from the copy, loaded by the start-up hook in each process the gate starts"); both full gates ran at the base. Decision 560 (a): the diff touched none of `tools/golden.py`, `tests/ui/watchdog.py`, `tests/replay_parity.py`, `tests/untyped_steps.py`, `tests/judged_at_once.py` or a `compare_settings` value; 560 (d): no file of `base_judge.py`'s `JUDGING_FILES`.

Step 2a (decision 333): M-R23 changed `jjcad/core/jobs.py`, so the mutation step ran: "mutation on 12 changed line(s) of 1 file(s) under jjcad/core and jjcad/solver since f0789ad...: 4 mutant(s), one a line (8 line(s) give none): 3 killed, 1 survived, 0 timed out, 0 error(s), 0 not run", "831.2 s (13.9 min)" (`.gate/review/M-R23-mutants.md`). The survivor (`jobs.py:82`, `SENT_EVENT` renamed) is killed by `2fcda40`'s test, seen failing on that mutant (stub 7: "assert [] == [('jjcad.job.sent', 'MainThread')]"). No sketch model, solver, undo, transaction or file-format code, no shared fixture and no importer changed: no property, random or fuzz step.

## Commits and runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `f0789ad` | setup: decision 561 and its edits, run 1262's counts, M-R23 started | quick (docs): 13 passed in 14.49 s | 1263 (47704316729), attempt 1, green, 4180 passed in 1157.59 s |
| `f99e1ae` | M-R23: the five parts, the tree id, the job events | quick: 3626 passed in 1901.73 s | 1264 (47712869164), attempt 1, red: 4196 passed in 1396.55 s; 1 failed |
| `fd15c04` | M-R23: fix run 1264 | quick: 58 passed in 52.03 s; full at the base: 5078 passed in 2204.36 s | 1265 (47724670615), attempt 1, green, 5060 passed (headless 4197 in 928.3 s, ui 863: shard 1 286 in 918.14 s, shard 2 289 in 901.99 s, shard 3 288 in 944.04 s) |
| `2fcda40` | M-R23: the mutation survivor | quick: 93 passed in 65.22 s | 1266 (47730578188), attempt 1, green, 4197 passed in 1230.75 s |
| `b28ac02` | M-R23: item-check round 1's rows | quick: 548 passed in 393.59 s; full at the base: 5089 passed in 2264.75 s | 1267 (47735315000), attempt 1, green, 4208 passed in 1592.04 s |
| the closing commit | hand-off | full on its tree before the commit (`.gate/records`) | read after the push, in the session's reply |

Run 1264's failure (`python tools/run_count.py 47712869164`: "4196 passed in 1396.55 s; 1 failed"; `gh run view 47712869164 --log-failed`): `tests/unit/test_timing_marker.py::test_the_reading_names_every_file_that_reads_a_clock_and_says_yes_exactly_where_a_test_carries_the_marker`, "1 wrong: tests/unit/test_gate.py::test_a_same_size_edit_with_the_file_s_old_time_is_still_a_new_tree: reads a clock and has no row". Its fix `fd15c04` was its own commit naming the run; nothing else was pushed between (S298).

## M-R23: what changed

- **Part 1, names:** `units` keys a module-level statement that only binds names under each name; a changed one is followed (`follow`) to the functions reading it, under every name a module's top imports it as, to the test files that ran them and the import map's test files naming it. The statements' order is kept (a reorder is a module change), a removed name goes to the import map.
- **Part 2, fail-closed:** a read in a default, a decorator, a class body or any module-level statement, by string, in a tool or a test helper, through a star import or `globals()`, beside a memoised function; an alias, a dunder; no reader on the record, a reader run at import or by a session fixture, or called at import; a changed top-level function called at import. The recording starts at `pytest_load_initial_conftests` (before, the first conftest's imports were on no record).
- **Parts 3 and 4, the renewal:** quick records its first run; each passed level's recording waits in `.gate/reach-pending` and is adopted only at a commit of the tree it tested, a file run in part keeping its old functions; `tree_id`, `changed_files` and `edited_since` read every file again (S296).
- **Part 5, workers:** `Job.start` raises `jjcad.job.sent`, `worker_main` raises `jjcad.job.taken`, each with the start message; a start-up module on the tests' `PYTHONPATH` notes what a job's worker runs under the message's digest, for the test files that sent it. The live quick's recording credited `jjcad/kernel/step_worker.py::run_job` to 8 test files, `jjcad/core/sketch/judgement.py::judge` to 8, `jjcad/core/sketch/solve.py::count_job` to 3 (`.gate/reach-pending/quick-20261206-172131-815229-38996.json`, adopted at `f99e1ae`).
- **The replay** on one record (`.gate/pp57-reach-before.json`, head `b7cf186`), under `tools/time_limit.py`: before "mean of 30: 26.1 min by the import map, 22.1 min by the cut" (17.9 s); after "mean of 30: 26.1 min by the import map, 21.7 min by the cut" (35.5 s); `python tools/gate_reach.py compare .gate/pp57-gate_reach-base.py 30 --record .gate/pp57-reach-before.json`: `8dfef2b9` 273 to 210, `f35588b0` 273 to 131, `19c28614` 273 to 190, `7b7296c5` 262 to 223, none wider, "0 test file(s) dropped without the record's proof" (50.6 s, and 48.1 s again after round 1, `.gate/pp57-compare-2.txt`). The four rows wider than the import map are read in S295.
- **Path 1's plant through the real gate:** `MAX_USE_DEPTH = 32` to 1 in `jjcad/core/sketch/svg.py`, `python tools/gate.py quick`: "the reach record of f99e1ae cuts the import map's 207 test file(s) to 14 (about 1.8 of 21.8 min)", "1 failed, 423 passed in 166.27s", the failure `test_svg_read.py::test_nested_transforms_use_and_symbols_land_where_the_w3c_puts_them`; the file restored after (`.gate/pp57-mr23-plant-quick.log`). Of 108 numeric constants in `jjcad/core`, 39 fail closed, 59 reach UI tests, 10 headless files alone.
- **Tests:** 28 new; each seen failing with its part stubbed out (`.gate/pp57-stubs.txt`, `.gate/pp57-stubs-R1-run.txt`, `.gate/pp57-stubs-R1-17b-run.txt`, `.gate/pp57-stubs-7-run.txt`; every file restored, `git grep -n --untracked STUB -- jjcad tests tools` empty).

## item-check

Round 1 (`wf_66ca1e37-1cd`): "item-check of M-R23 (run wf_66ca1e37-1cd, 5 agents, tokens in 42739111, out 491808)"; the reviewer FLAG (two majors), Mr. Hamilton FAIL (FAILs 1 and 2, seven FLAGs), three verifiers "stands" on rows 1 to 3. Fixed in `b28ac02`, each test first; `python tools/item_check.py resolve M-R23 1 --fixed b28ac02` and `2`: "items.py pass: the record lets the item pass". The rows answered are in S299. Mr. Hamilton's verdict: FAIL, its two FAILs fixed and resolved; 7 FLAGs he raised that the reviewer did not: 3 fixed (rows 6, 10, 11), 4 answered (rows 5, 7, 8, 9). No blocker, so no second round (decision 323). Swarm usage: 42,739,111 tokens in, 491,808 out.

## Decisions and S-entries

- Decision 561 recorded verbatim (`f0789ad`).
- S295: M-R23's five paths and their plants, the replay, the rows wider than the import map.
- S296: the tree id trusted a file's time (fixed in `gate.py`; `base_judge.py`'s `tree_now` for the planner chat).
- S297: a changed function a session-wide fixture or an import ran (for the planner chat).
- S298: red run 1264, a test the quick gate did not reach.
- S299: item-check round 1's rows, each fixed or answered.

## Method changes

- M51: M-R23, the reach cut repaired (Before, After, Evidence, Risk, Guard; its detector, H10's: the record comparison and the replay at the next two build items, with each quick's dropped files in `runs.jsonl`). Commit `b28ac02`.

## Minors decided

- The reviewer's notes 12, 13, 16, 18, 20, 21 and 24, and Mr. Hamilton's notes 22 and 23: each decided in S299 (note 23 by dropping the worker's exemption from the starter's keep).

## Open points

- For the planner chat (S296): `tools/base_judge.py`'s `tree_now` copies the index and trusts a same-size edit's time.
- For the planner chat (S297): a changed function a session-wide fixture or an import ran reaches only the other test files that ran it.
- For the planner chat (S298): a test that reads the test tree's text is reached by no change; run 1264 went red after a green quick.
- For Dwayne: the worktree record at `b1910ec` (S204); candidates pending (decision 536 (b)).

## Hand-off

STATUS.md's PP57 section and Next step, `docs/progress/handoff.md`, the next prompt (`python tools/make_prompt.py`: "21 claims checked, 0 FAIL", "written to C:/Users/dwayn/Documents/jjcad/docs/research/next-session-prompt.md (1191 words)", session PP58, M-R24) and this report ride in the closing commit; the full gate on its tree is recorded in `.gate/records` before the commit, its run read after the push.
