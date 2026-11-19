# Session PP19's report: Phase 2.5, E5f and M-R4 passed, 2026-11-18 to 2026-11-19

Model: Opus 5.5 (`claude-opus-5-5`) at effort xhigh as read from the session at its start (`mcp__ccd_session_mgmt__get_session` on `self`, 2026-11-18: model `claude-opus-5-5`, effort `xhigh`), route B under decision 318, the level the prompt's header names; no other model or level.

Usage: session claude-opus-5-5 at xhigh: 394 requests, peak context 718523 tokens, cached re-reads 162364226 tokens, output 321549 tokens; subagents claude-opus-5-5 at xhigh (3 agents): 132 requests, peak context 185880 tokens, cached re-reads 13059567 tokens, output 151077 tokens (python tools/usage_report.py --session 4f793e79; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\4f793e79-cc48-4efa-8c36-a66ae20f9f05.jsonl)

M-R4's figures (decision 340): the first request held 97,694 tokens (9.77 percent; the transcript's first request, read by a scratch script); `get_usage` at setup's end, after the guard, the install, the renderer check and the quick gate and before the planner file, 109,038 tokens (10.9 percent), a share of 11,344 tokens (1.13 percent) taken before the Read first list. The Read first list read whole through `.gate/read-first.md` (M-R4's tool, E20 and M-R4 as the items) measured 23,914 tokens (2.39 percent; `get_usage` 635,348 before one Read, 659,262 after).

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; one worktree, the main checkout on `phase-2-5` at `dc5edc1`; `tools/stream.py where`: main checkout |
| The tree | `git status -sb` clean, no stash; the Agent tool offered `reviewer`; the prompt's last line was there |
| HEAD | level with origin at `dc5edc1`, "P2.5: session PP18 hand-off, the second closing commit: ..."; its parent `020adf5`, the header's branch sha |
| HEAD's run | 945 (44400247903), attempt 1, green, 3397 passed (headless 2634 in 461.17 s, ui 763: shard 1 256 in 692.04 s, shard 2 256 in 662.26 s, shard 3 251 in 545.72 s), read with `python tools/run_count.py 44400247903` |
| Install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: no error (pip's own notice of a newer pip) |
| Renderer | `python -m pytest tests/ui/test_benchmark.py -s -q`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 7.02 s |
| Gate | `python tools/gate.py quick`: 13 passed in 11.36 s; no full gate at setup (PP18's closing commit has its full-gate record, tree `cdf9ceb`, 3415 passed in 1137.63 s, and its green run) |
| The planner chat's file | decisions 347 to 349, recorded verbatim at step 0 with their edits |

## The commits, their gates and their runs

| What | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 347 to 349 and their edits; run 945's counts | `41829e9` | quick: 57 passed in 38.13 s | 946 (44422623462), attempt 1, green, 2634 passed in 468.71 s, ui skipped |
| E5f: the tests a replay cannot compare counted by group (decision 347) | `2b9bab2` | quick: 65 passed in 38.53 s; full: 3417 passed in 1147.88 s, no trace, the pointer moved on the second monitor (S114); screen: 781 passed in 783.4 s | 947 (44423307118), attempt 1, green, 2636 passed in 464.17 s, ui skipped |
| E5f: the random-order deep step's two sketcher faults fixed | `beacb84` | quick: 2597 passed in 960.21 s; full: 3422 passed in 1149.62 s, no trace, the pointer where it was | 948 (44435534097), attempt 1, green, 2641 passed in 588.74 s, ui skipped |
| E5f: the review's major; the deep property run's finding | `d0ebcb9` | headless suite 2644 passed in 353.40 s; quick: 2600 passed in 971.19 s; full: 3425 passed in 1154.86 s, no trace, the pointer where it was | 949 (44443667973), attempt 1, red: 1 failed, 2643 passed in 596.43 s (`test_region_split_timing[400-1.2]`, 1204.6 ms against 1200 ms) |
| Fix run 949: the region split's timing test's runner tier (S119) | `b507357` | quick: 68 passed in 38.26 s | 950 (44446369256), attempt 1, green, 3407 passed (headless 2644 in 477.19 s, ui 763: shard 1 256 in 738.97 s, shard 2 256 in 718.42 s, shard 3 251 in 691.93 s) |
| E5f: p25c1 step 1 reads the typed record (S120) | `60e6713` | quick: 164 passed in 65.06 s | 951 (44458477283), attempt 1, green, 2644 passed in 494.34 s, ui skipped |
| M16: items.py start records a continuing session | `0b049dd` | quick: 590 passed in 221.25 s | 952 (44459091371), attempt 1, green, 2645 passed in 565.94 s, ui skipped |
| S113 to S120 and M16 recorded; Q19 and Q20 answered; E5f continued in PP19 | `18f8e4d` | quick (docs): 13 passed in 13.42 s; full: 3426 passed in 1161.19 s, no trace, the pointer where it was | 953 (44459255407), attempt 1, green, 2645 passed in 436.3 s, ui skipped |
| M-R4: the Read first list at setup's size | `ffaac39` | quick: 59 passed in 44.11 s; full: 3427 passed in 1161.04 s, no trace, the pointer where it was | 954 (44462023266), attempt 1, green, 2646 passed in 538.77 s, ui skipped |
| M-R4: the review's round 1 | `dfdcbf0` | quick: 61 passed in 45.68 s; full: 3429 passed in 1163.38 s, no trace, the pointer where it was | 955 (44465927766), attempt 1, green, 2648 passed in 574.54 s, ui skipped |
| M-R4: the review's round 2 | `46e9cc3` | quick: 61 passed in 45.48 s; full: 3429 passed in 1161.28 s, no trace, the pointer where it was | 956 (44469305166), attempt 1, green, 2648 passed in 570.53 s, ui skipped |
| The closing commit | the closing commit | full on its tree before the report's copy: 3429 passed in 1165.7 s (`.gate/records`, tree `d254727`), no trace, the pointer where it was; quick on the closing tree | read after the push, in the session's reply |

## The items and jobs

### Step 0: decisions 347 to 349

Recorded verbatim in `docs/status/phase-2-5-decisions.md` ("Decisions 1 to 349 stand."), with the edits the planner file lists: beside S109, S107, S112 and decision 346 their notes; E5f's SPEC test line amended (decision 347), E14 gains its third cost (decision 349), the new item E21 in the SPEC and `items.json`; `tests/ui/untyped_steps.txt`'s header names decision 348's reason.

### E5f: Insert and Export, the view; every command with no window (passed)

- Decision 347's groups (S113, `2b9bab2`): `tests/replay_parity.py` counts what a replay cannot compare by group with its reason, each count only falling (no session 21, file 26, start 42, untyped 9, save 6); two tests seen failing first. Every full gate since: 677 compared, every group at its count.
- The deep steps (decision 333): the random-order run (shared fixtures changed) found two sketcher faults and the deep property run (undo and transactions changed) one, all three older than Phase 2.5 (each fails the same way on `main`): a pattern leg's angle a whole turn from its line's (seed 187655), a Tangent held at ends that only touch (seed 187728), a value change's stale freedoms (S115, S117). Each fixed test first. The property and random steps then passed (night 20261118-214652: property 2 passed in 198.71 s; seeds 187613 to 187812, 3 passed in 607.59 s). Mutation on `d0ebcb9`'s core lines: 3 mutants, 3 killed, 189.7 s. The value-only path's cost: the 400-segment chain's parameter change 1389.7 ms to 2590.1 ms (S117, for the planner chat).
- The reviewer, a round on `beacb84` (the random-order fixes): 0 blockers, 1 major (a Tangent between an arc and its mirror image refused), fixed test first in `d0ebcb9`; 7 notes (S116).
- Hands-on: p2c6 whole by real input, 20 of 20 steps PASS, 60 views PASS; `--all`, 8 of 8 chunks in 63.3 min, 709 views PASS, 0 FAIL, 0 NEW-VIEW, no stop; p25c1 step 1's checks failed on E3b's untyped record, brought to the typed record with a replay with no window (S120), then 3 of 3 steps and 9 views PASS. No golden promoted (none changed).
- `items.py pass E5f`: 14 commits from `32f29e6` to `60e6713`; full 3426 passed in 1161.19 s.

### M-R4: a lighter start (passed)

- `tools/session_brief.py --read-first <ids>` keeps CLAUDE.md's Read first list in `.gate/read-first.md`: the same files, the parts a session reads (the queue's open rows, ROADMAP's tests and pass criteria, the hand-off note past the brief's lines), the KB index and the tricky-code index whole; the prompt template's SETUP reads it, then `get_usage` once, then the planner chat's file (the planner chat's note); CLAUDE.md names the tool (M17).
- Measured: the list 23,914 tokens through the tool against about 41,500 for the same parts read whole (2.36 characters a token, from the same reading), a fall of about 1.76 percent of the window. With this session's setup commands (1.13 percent) a session following the template would read about 3.5 percent: over decision 340's 3 percent. For the planner chat (S121): the next two sessions' readings settle it (decision 325); the tricky-code index alone is about 12,000 tokens and its guard keeps it whole.
- The reviewer, round 1 (`ffaac39`): 1 blocker (the printed list would be cut at 30,000 characters, the tricky-code index with it), 1 major (the test checked labels), both fixed test first in `dfdcbf0`; 11 notes. Round 2 on the blocker's fix: 0 blockers, 1 major (the list with the two KB files, 56,516 characters, near the Read tool's cap of 25,000 tokens, about 60,000 characters), fixed test first in `46e9cc3`: the two KB files are read beside the list, which ends on its end line (20,453 characters under a 40,000 budget, each KB file held under 55,000); 3 notes taken.
- `items.py pass M-R4`: `ffaac39`, `dfdcbf0`, `46e9cc3`; full 3429 passed in 1161.28 s.

### Run 949 and its fix (S119)

Run 949 (44443667973), `d0ebcb9`'s, was red in the headless job alone: `test_region_split_timing[400-1.2]` read 1204.6 ms against its single 1200 ms limit (this PC: 169.4 ms); the test calls only the region split, which the commit does not touch. The fix, `b507357`, its own commit naming the run, gives the test the runner tier the timing rule asks for; run 950 (44446369256) green.

## Minors decided

- The review of `beacb84` (S116): notes 3 to 7 taken; 1 and 2 answered (S118).
- M-R4's round 1: notes taken: ROADMAP's inline Tests form, the closing heading's form, the budget test's measure, the test module's docstring, the SETUP sentence shorter; answered: `_phase_of` on names no branch uses, a "#" line ending a section, the budget on live files, stdout's encoding (no longer printed), the M-entry (M17), the evidence (measured).
- M-R4's round 2: notes taken: the closing heading's form pinned by the made repository; a list left by an earlier run removed first; the live test fails on any of the tool's fallbacks.

## Open points

- For the planner chat: S117 (the value-only path's diagnosis, its cost at 400 entities: keep, or a cheaper check in E14); S118 (two tangent limits: a radial pull at touching ends refused, a spline's touching end); S121 (M-R4's projected share about 3.5 percent).
- For Dwayne: the scheduled task `jjcad-nightly` is switched on though decision 333 retired it.
- For E21's builder: the six tests compared and not on `tests/ui/replay_parity.txt` (S113).

## Method changes

- M16 (`0b049dd`): `items.py start` on an item in progress records the continuing session; this session's prompt names PP20 without `--session`.
- M17 (`ffaac39`, `dfdcbf0`): the Read first list through `session_brief.py --read-first`, read whole from `.gate/read-first.md`; `get_usage` once at setup's end, before the planner chat's file.
