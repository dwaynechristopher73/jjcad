# Session PP14's report: Phase 2.5, decisions 340 to 342, E5c, 2026-11-17

Model: Opus 5.5 (`claude-opus-5-5`) at effort xhigh as read from the session at its start (`mcp__ccd_session_mgmt__get_session` on `self`, 2026-11-17: model `claude-opus-5-5`, effort `xhigh`), route B under decision 318, the level the prompt's header names; the reviewer round ran on the item routine's own `reviewer` subagent, the two views it could not settle on the `view-reader`.

Usage: session claude-opus-5-5 at xhigh: 235 requests, peak context 543764 tokens, cached re-reads 83633873 tokens, output 180053 tokens; subagents claude-opus-5-5 at xhigh (1 agent): 72 requests, peak context 268522 tokens, cached re-reads 11216845 tokens, output 82829 tokens; subagents claude-opus-5-5 at medium (1 agent): 4 requests, peak context 10344 tokens, cached re-reads 19661 tokens, output 2039 tokens (python tools/usage_report.py --session 32ba91c0; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\32ba91c0-9e8d-4d72-985e-ef01a8c54ab7.jsonl)

first request: 93,880 tokens (9.39 percent)

after setup: 11 percent

Context: the session's first request (the parked one-line message, "remote for later") held 93,880 tokens (9.39 percent), the prompt's own request 98,355; `mcp__ccd_session_mgmt__get_usage` read 101,072 tokens (10 percent) after the guard's commands and 114,611 (11 percent) at the end of setup. That reading came after the planner file was read and before the SPEC sections, the queue and the KB index were, so it is not decision 340's measure taken in its order: the repository's share it gives is 114,611 less 93,880, 20,731 tokens (2.07 percent), the planner file in it and those reads not. 33 percent at E5c's code, 46 after its first full gate, 52 at its pass, about 60 at the hand-off; no summary of the context.

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; one worktree, the main checkout; `tools/stream.py where` exit 0, "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5" |
| The tree | `git status -sb` clean, no stash; the Agent tool offered `reviewer`; the prompt's last line was there |
| HEAD | level with origin at `ed241bb`, "P2.5: session PP13 hand-off: ..."; its parent `43025fc`, the header's branch sha |
| HEAD's run | 918 (44113320647), attempt 1, green, 3159 passed (headless 2408 in 678.01 s, ui 751: shard 1 252 in 692.83 s, shard 2 252 in 561.34 s, shard 3 247 in 638.56 s); written into STATUS.md's row for PP13's closing commit |
| Install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: no error (`pip show jjcad`: 0.0.1) |
| Renderer | `python -m pytest tests/ui/test_benchmark.py -s -q`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 6.92 s |
| Gate | `python tools/gate.py quick`: 13 passed in 11.02 s; no full gate at setup (PP13's closing commit has its full-gate record on the tree before the report's copy, `.gate/records/b245f107b08d7d022f2ec0c515c59d70d6d3230d.json`, 3177 passed in 1082.71 s, and its green run) |
| The planner chat's file | decisions 340 to 342 |

## The commits, their gates and their runs

Each commit was pushed alone by its full sha after its local gate; every run is attempt 1 and green; no run failed (919 to 921).

| What | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 340 to 342 and their edits; Q18 answered; M-R4 moved after E20 and open again (S83) | `9784e3b` | quick (docs): 13 passed in 10.93 s; the record tests 148 passed in 76.15 s | 919 (44118720626), attempt 1, green, 2408 passed in 570.30 s, ui skipped |
| E5c: the constraints and dimensions typed; S84 to S87 | `74c7381` | quick: 2542 passed in 917.45 s; the UI suite with the replay-parity update: 770 passed in 741.03 s; full: 3193 passed in 1086.59 s; screen: 770 passed in 735.27 s | 920 (44131219175), attempt 1, green, 2423 passed in 571.86 s, ui skipped |
| E5c: the review's round 1; S88 | `7e1ee7f` | quick: 196 passed in 209.5 s; full: 3196 passed in 1091.1 s | 921 (44140354848), attempt 1, green, 2424 passed in 540.98 s, ui skipped |
| The closing commit | the closing commit | full on its tree before the report's copy: 3196 passed in 1098.0 s, no trace, the real pointer at (683, 20) before and after (.gate/records/a4309ba835d34a02bed23033add63de25fe35d90.json); quick on the closing tree, its result in the session's reply | read after the push, in the session's reply |

The pointer lines: every full and screen gate read the real pointer where it was before and after and wrote no trace ((-781, 591) for E5c's, (683, 20) for the closing tree's). E5c's first quick gate failed on two tests (2 failed, 2532 passed): `test_origin`'s tool on a stand-in session and `test_kb_gen`'s Fusion table; both fixed before the commit, its trace naming only those two failures.

## The items and jobs

### Step 0: decisions 340 to 342

Recorded verbatim with the planner file's opening, edits and notes; beside S72, S73 and the method entry's 9.2 minutes for M-R9's step their answers. `items.py answer Q18` wrote the row and the log but leaves an item as it was, and `make_prompt.py` takes only todo and in-progress items, so M-R4 was set to todo with no `blocked_by` when moved after E20 (S83).

### E5c: constraints and dimensions (passed; one round)

`jjcad/plugins/sketch/constraint_ops.py` (API 1.28.0): `sketch.constraint.<type>` for the twelve, taking `refs` (the picks, read by `ConstraintSpec.refs_for`; Fix on several items in one commit; on fixed geometry UnFix); `sketch.dimension` taking `type`, `refs`, `text`, `quadrant`, `driven`, `diametral`, `value` and `over_constrained`; `sketch.dimension.set`, `sketch.dimension.move` and `sketch.toggle_driven` taking `dimension` (an id or a name; a finished sketch's shown dimension by naming its sketch); `sketch.constraints.apply` (one transaction, one undo step, `taken` and `refused` each with its error object, `all_or_nothing`). Four codes: `sketch.constraint.conflict` and `.redundant`, `sketch.dimension.driven` and `.over_constrained`. The collectors: the constraint tool, the Dimension tool, the value box, Toggle Driven's right-click, the controller's text drag. Name=value stays two undo steps (S84); the over-constraint question comes after a refusal and Create driven runs it again driven (S85: the record holds what was chosen; after Cancel the next dimension takes the cancelled one's d-number, where one was skipped before); the box and the drag start no command (S86); the commits sit in registered executes (S87). The counted list: 9 push, 33 commit, 1 mark-changed in 19 files to 8, 27 and 1 in 16. The replay-parity list: 261 to 290.

Fail first: the 15 tests of `tests/unit/test_constraint_operations.py` each refused with `command.not_executable` against the STUB (the six executes unregistered); the window test (a Line and its dimension set in the value box, replayed with no window) failed with "the value box is not open" (the tool's release raised a TypeError). The round's two tests failed with their branches stubbed (S88); the notes' two cases failed on the old code.

Round 1 on `74c7381`: FINDINGS, 0 blockers, 2 majors, 10 notes (S88). Majors fixed test first in `7e1ee7f`, no further round (decision 138): the box's refusal of Name=value naming a dimension, Toggle Driving's refused words. Notes: 3 taken (a value with a dimension that comes out driven refused, not dropped; references that do not fit the type `command.params.invalid`; the all-or-nothing words asserted), 7 answered one line each in S88.

Step 2a: `python tools/nightly.py --only mutation --lines-since 9784e3b --item E5c`: 4 changed lines of `jjcad/core/errors.py`, 4 mutants, 4 killed, 0 survived, 584.9 s (9.7 minutes; decision 341: under 20). Step 3's `commit_guard.py --range 9784e3b`: no commit changes an existing test's assertions with product code unsaid. Hands-on (decision 186): p2c2 whole, 11 PASS, 0 FAIL, 10 NEEDS-HUMAN (Confirm rows), 47 views PASS; p2c3 whole, 11 PASS, 0 FAIL, 10 NEEDS-HUMAN, 40 views PASS and 2 FAIL state-only; p2c3 again after the promotion, 42 views PASS. `items.py pass E5c`: "E5c passed: 74c7381, 7e1ee7f; full 3196 passed in 1091.1 s".

## The deep steps by event (decision 333)

Mutation on changed core lines: run for E5c (above). The deep property run, the random-order run and the importer fuzz: not run (E5c changed no sketch model, solver, undo, transaction or file format code, no shared fixture and no importer).

## Method changes

None made by this session. M13's line gained decision 341's answer beside its 9.2 minutes ("(Answered by decision 341.)", `9784e3b`), as the planner file's edit says; the method it records is unchanged.

## S-entries

S83 (M-R4 open again), S84 (Name=value two undo steps), S85 (the over-constraint question after a refusal), S86 (no command starts for the box and the drag), S87 (the commits in registered executes), S88 (E5c's round 1); each in `docs/status/phase-2-5-decisions.md`.

## Minors decided

E5c's round 1: 10 notes, 3 taken, 7 answered, one line each in S88.

## Goldens

- `tests/golden/registry.json` remade on purpose (an empty data folder, then `python -m jjcad --export-registry tests/golden/registry.json`): the new schemas, commands and codes of API 1.28.0 (`74c7381`).
- Hands-on: `p2c3.step_02_dialog` and `p2c3.step_06_dialog` promoted (`golden.py read --handson`, `review --handson`, `promote --handson`): the over-constraint dialog's region views, 0 pixels differ; the state changed (d2 and d4 not in the working copy while the question shows), the cause S85. The view-reader called both UNSURE (the region is the dialog alone); the session read both at full size: PASS. The replaced goldens are kept in `handson_golden/.replaced` for the planner chat's check.

## M-R10's after-commit report

The PostToolUse entry was live: no commit of this session changed an existing test's assertions with product code and no "Test changed:" line, so it printed no report (E5c's commit carries its "Test changed:" lines); `commit_guard.py --range 9784e3b` printed "no commit since 9784e3b116221c31cb9b13e4b68ecaddda1ba2cf changes an existing test's assertions with product code unsaid".

## Open points

- For Dwayne: the scheduled task `jjcad-nightly` is switched on (it ran 2026-11-17 02:32) though decision 333 retired it; switching it off is his.
- For the planner chat: the two p2c3 dialog goldens promoted (S85); E5c's step 2a took 9.7 minutes on 4 lines.
- For the planner chat: decision 340's after-setup measure was taken after the planner file was read and before the SPEC, the queue and the KB index (above).
- The builders' points carried in `docs/progress/handoff.md`.
