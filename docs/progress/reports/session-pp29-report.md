# Build session PP29 report (Phase 2.5: E24 passed, E25 in progress), 2026-11-23

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start, route B under decision 318, as the prompt's header named; every request ran on it.

Usage: session claude-opus-5-5 at xhigh: 300 requests, peak context 741513 tokens, cached re-reads 136803013 tokens, output 314198 tokens; subagents claude-opus-5-5 at xhigh (2 agents): 135 requests, peak context 284202 tokens, cached re-reads 21420203 tokens, output 122040 tokens (python tools/usage_report.py --session b8be8851; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\b8be8851-1104-4793-aaee-8fe74543ef9e.jsonl)

Context: 13 percent after setup and the Read first list (`get_usage` once, decision 340), 45 percent at E24's pass, 58 percent with E25 built, 66 percent at E25's review round 1, about 79 percent after round 1's fixes; the hand-off was taken there, at E25's commit `f28e3cb`, under decision 324. No summary of the context.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also lists a detached worktree at `b1910ec` in another session's scratchpad (not a side stream; left as it is).
- HEAD `e52a252` ("P2.5: session PP28 hand-off: ..."), level with origin, `HEAD^` = `0d88757` as the prompt's header; its run 1037 (45066506449), attempt 1, green: 3981 passed (headless 3196 in 826.12 s, ui 785: shard 1 264 in 854.73 s, shard 2 264 in 674.04 s, shard 3 257 in 790.73 s).
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson,mcp]"`; renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 12.62s; quick gate (docs only): 13 passed in 13.17 s. No full gate at setup: HEAD's tree had its full record (3999 tests in 1586.78 s) and its green run.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: run 1037's counts; decisions 370 and 371; E24 started | `7890333` | quick (docs): 13 passed in 12.7 s | 1038 (45077689449) green, 3196 passed in 655.93 s | recorded |
| E24 | `f554d67`, `70a3371` | quick: 392 passed in 216.27 s; full: 4004 passed in 1575.97 s; quick: 50 passed in 43.31 s; full: 4004 passed in 1574.27 s | 1039 (45079015906) green, 3201 passed in 800.64 s; 1040 (45083092060) green, 3201 passed in 658.27 s | PASSED |
| E25 | `14409cb`, `5088291`, `193035f`, `f28e3cb` | quick: 3439 passed in 1378.85 s; full: 1 failed, 4066 passed in 1573.87 s; full: 1 failed, 4066 passed in 1577.84 s; quick: 3434 passed in 1373.05 s; full: 4067 passed in 1576.07 s; quick: 937 passed in 401.16 s; quick: 2205 passed in 1211.15 s | 1041 (45090000384) green, 3264 passed in 756.15 s; 1042 (45150480250) green, 3264 passed in 570.55 s; 1043 (45159097102) green, 3272 passed in 848.84 s; 1044 (45166221827) green, 3287 passed in 574.34 s | in progress |

- **E24.** `tests/unit/test_save_holds_everything.py`: (a) every field of the model (the document, each feature type and a placeholder, the sketch, each of the 9 entity, 19 constraint and 8 dimension kinds: 247 fields of 42 kinds) read from a made object, changed alone, saved with `fileformat.save` and opened with `fileformat.load`; a field not written, not read back or failing the open fails by its name unless `NOT_SAVED` (13 entries) lists it with its reason; (b) every command's example from its own start and five recipes (101 designs, all 39 kinds) saved and reopened keep their state dump, the model's bodies, each sketch as its editor shows it and the design as a save holds it. One field found missing and fixed: a placeholder (`MissingFeature`) wrote its saved record back, so its own `name` and `body_ids` were never written; no schema bump (S170).
- **E25.** `Sketch.check()` (`jjcad/core/sketch/check.py`) and `Document.check(built)`: a reference that names nothing, an id past its counter or given twice, a number that is not finite, a constraint or a dimension with the wrong count of members, a sketch's count past the design's mark, a body the rebuild did not make, a place or a size past the sketch's reach (decision 365, `REACH_MM` 1e8 mm). The open refuses a design wrong inside (`file.check`); the solve refuses a sketch past the reach (`SolveReport.reach`, `sketch.reach`) and every command with it, before anything changes; `Session.push` takes back a step whose rebuild left a sketch past the reach (round 1); File > Open of a far DXF or SVG is refused; the switch `JJCAD_CHECKS` after each commit, undo and redo (`design.check`); the random-order, property, create-property and command-walk tests call the checks after every step; API 1.37.0 (S171 to S173). `tools/assert_count.py`, before E25: jjcad/core 12 assert, 420 raise, 21 re-raise, 8 finite; all 12, 479, 23, 9, 1843 functions. After `14409cb`: jjcad/core 12, 424, 21, 12; all 12, 483, 23, 13, 1863 functions.
- **Fail first.** Each new test seen failing against a stub, the output kept, the files restored from copies, `git grep -n --untracked STUB -- jjcad tests tools` empty after each (each commit message lists them): E24 three plus four (a field added to a line and not written; the placeholder fix taken out; a suppressed flag written as False, which first passed and changed the test's design; the helper tests, a driven flag read back as 1); E25 nine (`14409cb`), the stepped-edit regression (`5088291`, "it adds 138808 ms ... limit +808 ms") and nine for round 1 (`f28e3cb`). One stub run made the command walk keep 34 inputs under `tests/data/fuzz/commands/`; they were the stub's, not faults, and were removed before the commit.
- **The reviews.** E24 round 1: PASS, 0 blockers, 0 majors, 7 notes: taken in `70a3371` (one creation time for made designs, a typed comparison, part (b) judged by `state.diff`, a listed field held to its reason), answered (a non-text name is no record JJ CAD writes; a field set only later exists nowhere today; the helper tests' stub runs in `70a3371`). E25 round 1 on `70a3371..193035f`: FINDINGS, 2 blockers, 2 majors, 7 notes (S173): the blockers (a rebuild past the reach kept; File > Open of a far drawing) and the majors (the editor's own wording losing the code; the beacon not killing its mutant) fixed test first in `f28e3cb`; round 2 on the blockers' fixes alone is the next session's (decision 323).
- **Deep steps.** E24's mutation: "4 mutant(s) ... 4 killed, 0 survived ... 264.9 s (4.4 min)". E25's first pass: "178 mutant(s), one a line (218 line(s) give none): 34 killed, 12 survived, 0 timed out, 0 error(s), 132 not run ... 1228.1 s (20.5 min)"; the twelve answered in `193035f`. The pass over every mutant (`tools/mutate_lines.py --budget 9000`) was stopped for round 1's fixes, which add core lines of their own: the next session runs every mutant of `70a3371..HEAD`. The deep property and random runs: the suite's own profiles ran with the checks after every step (216 passed, then in each gate); E23's walk run again whole (`nightly.py --only fuzz`) is the next session's.
- **The timing test (S172).** E25's first two full gates failed `test_flip_guard.py`'s stepped edit beside 8,000 segments alone: "it adds 544 ms" and "it adds 532 ms" against "+500 ms". With and without the reach check (stubbed), alone, in the sketch folder's process, under the gate's `gate_reach` plugin and after the UI suite, every reading was +185 to +421 ms; a large live heap read +110 to +275 ms. The PC limit is now half the plain solve in the same run, never under 500 ms; the next full gate passed, its figure +325 ms. The full gate's lift is for the planner chat.
- **Hands-on and goldens.** Neither item is a UI item; no hands-on step; no golden promoted. The registry golden (`tests/golden/registry.json`) was remade for API 1.37.0 and the three new codes alone.

## Decisions recorded

- Decisions 370 (an add-on with no manifest loads until API 2; rows P83 in Phase 3 and P84 in Phase 5) and 371 (the mutation step on several workers, item M-R12), verbatim in `docs/status/phase-2-5-decisions.md` with their edits (`7890333`).

## Session-settled entries

- S170 (E24: how the fields are read and changed, the short list, the placeholder's name and bodies with no schema bump, part (b)'s designs).
- S171 (E25: an id past its counter, feature names left out; the body rule read from `body_ids` after a rebuild; the member counts; the reach in the solve and the places and sizes judged; the open; the switch and its cost; the deep steps; API 1.37.0; E24's makers).
- S172 (E25's full gate: E10's stepped-edit timing, its PC limit from its own run).
- S173 (E25's review round 1: the two blockers, the two majors and the notes).

## Minors decided

- E24 round 1: seven notes, four taken in `70a3371`, three answered (above).
- E25 round 1: seven notes; taken, the reach's whole sentence on a two-place refusal, the switch's redo half tested, the commit keeping `design.check`'s words; answered, a step the switch takes back at the 200-step limit (a test switch), the counter rules firing under the switch and the tests only, S172's A/B under the gate's plugin, not inside the full gate's process (S173).

## Method changes

- None.

## Open points

- For the planner chat: the switch's cost, `Document.check` 0.7 ms at 50 entities and 5.2 ms at 400 (decision 358).
- For the planner chat: the full gate alone lifted E10's stepped-edit timing past +500 ms twice, cause not found (S172).
- For Dwayne: the scheduled task `jjcad-nightly` is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours.

## Hand-off

- STATUS.md's PP29 section and Next step, `docs/progress/handoff.md`, the next prompt by `tools/make_prompt.py` (route B: E25 continued), the full gate on the closing tree, this report also at `docs/progress/reports/session-pp29-report.md`; the closing commit's run is read in the session's reply.
