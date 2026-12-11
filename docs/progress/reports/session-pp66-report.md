# Build session PP66 report (Phase 2.5: method session two, M-R25 passed), 2026-12-11

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start; route B, as the prompt named (decision 318).

Usage: session claude-opus-5-5 at xhigh: 192 requests, peak context 775363 tokens, cached re-reads 105930121 tokens, new input 1384910 tokens, output 283228 tokens; subagents claude-opus-5-5 at xhigh (5 agents): 196 requests, peak context 297781 tokens, cached re-reads 30180270 tokens, new input 756883 tokens, output 206883 tokens (python tools/usage_report.py --session a1d0243f; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\a1d0243f-5969-4911-9f56-b178ac75df76.jsonl)

**The local gates now run the headless tests across eight workers.** A full gate took 1566.89 s against 2447.51 s for the same tree with no worker; a commit's quick gate 176.3 s (1285 tests). The hosted runs are unchanged, in one process.

**An older fault, rooted and not fixed (S333):** at times the program in front, here the Claude window, refuses Windows' front to the test run, and four UI tests that go on to a key after a modal dialog closes fail together. It hit five of this session's runs of every kind and a quick gate on 2026-12-01; made on purpose with `LockSetForegroundWindow` it fails exactly those four. The session's gates from 10:30 ran beside a scratch window of ours that holds the front (`.gate/pp66/fronts.py keep`); no test or tool was changed for it. For the planner chat: a small item, since until then any gate can fail on these four.

## Usage by stage (decision 579 (a))

`python tools/usage_report.py --session a1d0243f --stages --name PP66`, read as the report was written, up to the request of 2026-12-11 19:59Z (the report, the closing gate, commit and run come after it):

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 13 (13, 0) | 1710590 | 112970 | 8141 | 17 % |
| M-R25: build | 142 (142, 0) | 76497445 | 1211887 | 242455 | 71 % |
| M-R25: item-check round 1 (wf_000bc22d-6ea) | 197 (1, 196) | 30895141 | 761428 | 207088 | 72 % |
| M-R25: after round 1 (fixes) | 18 (18, 0) | 13269622 | 32080 | 16764 | 75 % |
| the hand-off | 13 (13, 0) | 9874769 | 17983 | 12687 | 77 % |
| all stages | 383 (187, 196) | 132247567 | 2136348 | 487135 | |

`get_usage`'s weekly allowance (all models): 1 percent at setup, 4 before the first proof run, 25 at the pass; Fable 0, 6 and 45.

## Setup

- WHERE YOU RUN: the main checkout on Dwayne's PC, `Windows-11-10.0.26300-SP0`, origin the project's GitHub repository; `git worktree list`: the main folder at `d0af5e2a` and Dwayne's record at `b1910ec7` (detached, S204); `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5", exit 0; `git status -sb` clean, no stash.
- `python tools/public_guard.py hooks check`: "git's own hooks are set: core.hooksPath reads tools/githooks and its shims (pre-commit, commit-msg, pre-push) are HEAD's", exit 0.
- HEAD `d0af5e2` level with origin, its subject PP65's closing commit, HEAD^ `b834544` as the prompt's header names; run 1308 (48661023558), attempt 1, green, 5442 passed (headless 4579 in 1730.1 s, ui 863: shard 1 286 in 671.9 s, shard 2 289 in 823.87 s, shard 3 288 in 808.53 s).
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps, "3 passed in 19.34s"; `python tools/gate.py setup`: "the quick gate is enough (item M-R24)", 13 passed in 15.44 s.
- The planner chat's file numbers decisions 585 to 590; `1fc1a60` recorded them verbatim (sha256 by the method that gives 583 and 584's recorded `68f472a5...`) with its one edit (the Next step) and run 1308's counts in PP65's last row; its run 1309 (48749027646) green. The upstream digest's local run (decision 573 (b)) is due from 2026-12-14: not in this session.

## Items

| Item | Commits | Local gate | Actions run | item-check |
|---|---|---|---|---|
| M-R25: the headless tests across workers | `4b27bc5`, `1a9253f` | `4b27bc5`: full with no worker, 5494 passed in 2447.51 s, and across eight, 5494 passed in 1566.89 s, on its tree `0fda30c` (`gate.py quick --serial` stood for quick); at the base (`base_judge.py gate full M-R25`, judged tree `fc876d9`): 5494 passed in 2485.26 s. `1a9253f`: quick, 1285 passed in 176.3 s; at the base (judged tree `28df803`): 5495 passed in 2500.08 s, no trace, the pointer unmoved, the record stamped | 1310 (48844311677), attempt 1, green, 4613 passed in 1460.05 s, ui skipped; 1311 (48856206151), attempt 1, green | one round (`wf_000bc22d-6ea`): the reviewer FLAG (1 major), Mr. Hamilton FLAG (4 FLAGs), no FAIL, no blocker; the three verifiers each "stands"; S334 |

Mr. Hamilton's verdict on M-R25: FLAG, four FLAGs: two fixed (rows 1 and 4, `1a9253f`), three answered in S334 (rows 2, 3, 5). Not a FAIL, so no gate of his is due (invariant 11).

`python tools/base_judge.py status M-R25`'s ordinary addition, word for word (decision 560 (d)): "- tools/gate_tree_readers.txt: ordinary additions, run in the item's own version: + not tests/unit/test_gate_workers.py  # gate.py on a made repository".

M-R24's detector at M-R25 (decision 549's guard, H10): `python tools/gate_tier.py M-R25`: "0 quick gate(s) of the tier, 13 full or screen gate(s)", "item-end failures in a reached UI test the tier left: 0 traced", and the quick of `1a9253f` "0 reached UI test file(s) left to M-R25's full gate". No `FOUND LATE` or `NOT TRACED` line: 0 faults found late. The tier left nothing in this item (its first commit's quick ran the whole suite, `pyproject.toml` changed).

## M-R25's proof (Mr. Hamilton's H2)

| Comparison | One tree, no worker against eight workers | Evidence |
|---|---|---|
| The count | 5494 = 5494 on tree `0fda30c` | `.gate/runs.jsonl` lines `20261211-110803597186-4576` (`--serial`, 5494, 2447.51 s) and `20261211-113957050927-24764` (5494, 1566.89 s) |
| Three planted faults (`.gate/pp66/plant.py`) | the same three tests fail both ways: `test_export_dxf.py`'s inch export, `test_addon_manifest.py`'s loaders, `test_parameter_units.py`'s picked unit; `test_addon_manifest.py`'s tests on two workers (77 on gw0, 68 on gw1) | lines `20261211-122156682290-2676` and `20261211-125332962022-32480`, tree `268c1cf`; `.gate/pp66/planted.txt`, `planted-v.log` |
| The reach records, file by file | `python tools/gate_reach.py holds` on the two recordings: "347 and 4375 across workers; 0 test file(s) short", one UI test file named apart (a leftover timer of another UI test, firing in one run alone) | `.gate/pp66/holds3b.txt` |
| The same against one run of everything in one process (the old full gate) | 143 headless files short of five functions a UI test leaves running, and `test_sketch_properties.py` of eight (Hypothesis's examples change with the modules loaded) | `.gate/pp66/holds.txt`; S332 (5) |
| The timing figures, the faster of two | every comparison under 70 % but one: `test_sketch_timing.py`'s redisplay 73 % (70.5 % in another run), a UI test run one at a time as before the item | `.gate/pp66/margins.txt` (`tools/spikes/timing_margins.py`) |
| The memory ceiling | eight workers took 10,651 MB together (twelve 15,416 MB); the run's total is capped at 15,946 MB here, its test seen stopping two workers past a 600 MB total | S332 (6); `test_memory_ceiling.py` |

Tests seen failing first, each with its feature stubbed alone: 26, `.gate/pp66/stubs/all.txt` (24) and the round's two (the part short of a file, the UI file named apart).

## Settled entries and method changes

- S332: M-R25's calls (two runs, eight workers, `--dist load`, the reach parts, the reading of "the serial record", the total ceiling, the desktop wiring, the plugins, the judged workers, the STEP test, the pins, the hosted run kept serial).
- S333: the four UI tests that fail together: the program in front refusing the front.
- S334: item-check round 1's rows.
- M58: **M58 (session PP66, 2026-12-11):** Item M-R25 (decisions 549 (b), 555 (b), 559 (c), 560 (f)). Before: every local gate ran its tests in one pytest process, the headless tier (4313 tests, about 1270 s) one at a time, and a judged pytest run carried -p no:xdist. After: tools/gate.py's full and a code change's quick make two runs: the headless tests not marked timing across eight pytest-xdist 3.8.0 workers (--dist load), then in one process the headless timing tests and the UI tests; one expression and its opposite select them and the level fails where the second did not leave out exactly what the first ran; --serial is the same two runs with no worker. The reach recorder writes a part a worker and joins them, a judged gate's workers load the base copy's modules with a marker each, the run's processes together have a memory ceiling (twice the measured 10,651 MB, never above half the machine), tests/desktop_run.py refuses UI tests across workers, and the durations, holds and trace work with workers. Evidence: on one tree 5494 passed in 2447.51 s with no worker and 5494 in 1566.89 s across eight; the same three planted faults failed both ways; gate_reach.py holds: 0 test file(s) short; a commit's quick 1285 passed in 176.3 s (S332, S334). Risk: a test that needs another's leftovers, or a file another writes, fails across workers (test_step's STEP unit was one, fixed); the program in front can refuse the front to the UI run, an older fault (S333). The guard that still covers it: the hosted headless run stays in one process on every push, and gate.py full --serial runs the old way on any tree. Commit: `4b27bc5`.

## Minors decided

One line each, from item-check round 1 (S334): the rollback comment in `pyproject.toml` fixed; the test no longer reads the real tree; `read_step`'s unit set before its first reader is OCCT's default, left; rows 7 to 10, 13 to 15, 17, 20 and 21 read and left as the code bears them out.

## For the planner chat

- S333: the gate's run of the UI tests should take Windows' front itself before its first window, or say in words who holds it.
- H2's timing condition is not met for one figure (S334 row 3): the redisplay test at 73 %.
- Decision 590 (a) names M-R25 as what shortens the hosted headless step; by its SPEC the hosted run stays in one process. Whether a later item gives it `-n` (a change to `tests.yml`, named in a planner file first, M-R15).
- A UI test leaves a judging check polling from `tests/ui/sketch/test_judged_in_a_worker.py` or the two files after it to the end of its process (S332 (5)): a test's own to stop.
- H10's detector at the two items after this one: `python tools/gate.py full --serial`, copy its recording, `python tools/gate.py full`, then `python tools/gate_reach.py holds` (`docs/testing/gate-time.md`).

## Hand-off

The closing commit carries STATUS.md's hand-off section and Next step, `docs/progress/handoff.md`, the progress files of M-R25's pass, the counts it raised (unit 4553 to 4588), S332 to S334 and M58, `pyproject.toml`'s rollback comment, the next prompt (`python tools/make_prompt.py` on the pushed, green `1a9253f`: PP67, M-R26, route B at xhigh, `python tools/lint_prompt.py`: 21 claims checked, 0 FAIL, 1160 words) and this report. `python tools/gate.py full` runs on the tree it will hold, beside the scratch window holding the front (S333); its figure and the closing commit's run are read after the push, in the session's reply. Its subject: `P2.5: session PP66 hand-off: item pass M-R25 (...)`, which runs the hosted ui job (decision 572).
