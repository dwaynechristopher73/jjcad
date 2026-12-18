# Build session PP75 report (Phase 2.5: E28 in progress, its first part pushed; decision 630), 2026-12-18

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-fable-5-2` at effort `high` at the session's start, where the prompt's header names `xhigh` (route F, decision 630); the session told Dwayne, set `xhigh` (`set_session_effort`) before the first item, and `get_session` then read `xhigh`.

Usage: session claude-fable-5-2 at high: 20 requests, peak context 202211 tokens, cached re-reads 3043440 tokens, new input 159218 tokens, output 12518 tokens; session claude-fable-5-2 at xhigh: 86 requests, peak context 749622 tokens, cached re-reads 50047565 tokens, new input 1785799 tokens, output 206992 tokens; no subagent (python tools/usage_report.py --session 4a3db253; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\4a3db253-4837-4741-8808-cd30b6f3e877.jsonl)

**E28 is in progress, not passed.** `python tools/items.py list` prints "E28  in-progress route F at xhigh session PP75 -                        Insert at speed". The session stopped on Dwayne's word ("Stop after commit", 2026-12-16): his weekly allowance read 80 percent at setup and 100 when the session next read it, half way through the item.

## What was built

- **Setup** (`c05c03f`): decision 630 recorded verbatim with its edits (E28's route F at xhigh with its reason and the new item M-R36 in `docs/progress/items.json`; E28's heading and M-R36's section in the SPEC; STATUS.md's Next step) and run 1378's counts in PP74's closing row.
- **E28, its first part** (`04a4742`, S352 (1) to (4)): the region split's time follows the drawing's size. Five steps compared each piece with every other and now ask by place: `regions.Spans` serves the curves whose boxes touch, the region round a hole, the holes a region has already and a long outline's sides; `_prune` follows each dead end inward once; the walk reads a half-edge's place; `profile_keys` counts; `profiles._node_groups` uses cells. Measured on this PC (`.gate/pp75-spikes/stages.py`, `shapes.py`): assemble at 1,400 regions 9.65 s before and 0.20 s after; a text of 10,000 characters drawn glyph by glyph (279,649 curves, 20,000 regions) built headless in 74.80 s, the solve 15.12 s before it, where S344 (7) put the Insert at some twenty minutes by its curve, not run. The same regions, pieces, holes, ids and joined ends as before on 12,000 random drawings (`.gate/pp75-spikes/same.py`), 41 of them in the suite against the old forms.
- **The night's two findings, cured** (`56fb92a`, S352 (10), queue row Q29): the scheduled nightly of 2026-12-18 ran its deep fuzz step on `04a4742`'s tree (`.gate/nightly/20261218-024705-fuzz.txt`: "3 failed, 198 passed") and kept two inputs. One is a fault of `04a4742`: `sketch.circle.3point` with a place 1e308 mm out left a circle of nan in the design, which the old split had refused only by an accident (its `_prune` raised on the circle and the commit safety net refused the edit; `.gate/pp75-spikes/nan_circle.py` shows both answers in one process). The circle tools now refuse a circle whose centre or radius is not finite, in their own sentence; at the deep profile the command's walk reads "sketch.circle.3point (deep): 541 asks: {'refused': 421, 'done': 120}". The other is older and no part of E28: a design file whose Box height is an integer of 400 digits crashed the open's check (`math.isfinite` raises on it); `check.not_finite` names it and the open refuses the file with `file.check`.
- **Not built:** the Insert in a worker with its progress and Cancel; a large drawing's display; the readers' ceiling by decision 615 (e)'s rule; the pickled drawing's `Spellings` (decision 629 (d)); the MCP-path test; the hands-on step. What the session measured for them and the design it settled on are S352 (5) to (7).

## Commits and gates

| Commit | Local gate |
|---|---|
| `c05c03f` setup: decision 630 and its edits | quick (docs): 13 passed in 14.67 s |
| `04a4742` E28: the region split | quick: 3449 passed in 340.99 s |
| `56fb92a` the night's two findings cured | quick: 1905 passed in 170.2 s |

`python tools/gate.py setup` chose the quick gate at the session's start: "quick: 13 passed in 15.32 s". No full gate was run on E28's commits: the item has not reached its end. The closing commit's tree has its own full gate, before the commit.

## Actions runs

Read with `gh run list --workflow tests.yml --commit` and each commit's full sha, `--json number,databaseId,status,conclusion,attempt`, and `python tools/run_count.py <id>` for each:

| Run | Commit | Result |
|---|---|---|
| 1379 (49768784709) | `c05c03f` | attempt 1, green, 4845 passed in 1506.56 s |
| 1380 (50251311416) | `04a4742` | attempt 1, green, 4899 passed in 2011.12 s |
| 1381 (50258439276) | `56fb92a` | attempt 1, green, 4902 passed in 2067.43 s |

No red, cancelled or startup-failed run. The hosted runs are at the fuzz tests' standard profile, which does not ask the three-point circle for a place 1e308 mm out: run 1380 was green on the commit the night then found the fault in.

## The item's checks

- **Fail first.** Each test of `tests/unit/sketch/test_split_follows_the_drawing.py` was seen failing on a `STUB` that put the old form back on its line, the file restored from a copy kept first (`.gate/pp75-failfirst-1.log`; `git grep -n --untracked STUB -- jjcad tests tools` empty afterwards). Two passed on their stub at the first try (every region tried; the later of two places taken) and were made to fail on it before the commit. The night's two cures were seen failing on `04a4742`'s code itself, with no stub (`.gate/pp75-failfirst-2.log`: "4 failed, 21 passed": the two new tests and the two that ask the kept inputs again).
- **What the split's own tests missed.** The comparison of the old and new forms on 12,000 random drawings holds only drawings of finite numbers; on a circle of nan the two forms differ (the old one raised), and that difference was the design's only guard against such a circle. No test of the session asked the split for geometry that is no number.
- **Not done, E28 not having reached its end:** no reviewer round, no check by Mr. Hamilton, no item-check (the Workflow tool was not used), no mutation, property or random step, no hands-on step, no full gate on the item's tree. The mutation step on `04a4742`'s lines of `jjcad/core` is owed at the item's end.

## Settled entries and method changes

- S352 (E28): where the Insert's time goes, what was built and its figures, how the unchanged answer is held and the one call made (the old rule for a hole that starts inside another is kept), what is not cured, the measurements and the design for the parts not built, the ceiling's rule as proposed, the records, the night's two findings and their cure (the call: at the source, not the accident put back), why the session stopped.
- No method change.

## Minors decided

- None: E28 has had no review round.

## For the planner chat

- E28 goes on from `56fb92a` (route F at xhigh, decision 630): the worker, the display, the ceiling, `Spellings`, the MCP-path test and the hands-on step, with the item routine's checks on the whole of it.
- Queue row Q29 (the nightly fuzz of 2026-12-18) is open for Dwayne: both findings are cured test first in `56fb92a`; the row is his to answer. The session cured them before its hand-off, past Dwayne's "Stop after commit", because the kept inputs left the suite red and the folder not clean, and one of the two was its own commit's fault.
- The split no longer raises on geometry that is no number (S352 (10)): any other maker whose result is not finite has lost the accident that refused it. The night's walk, one hostile value an ask, found the three-point circle alone; a search for the class is the next session's, and Mr. Hamilton's to weigh at E28's check.
- The measuring scripts and their outputs are on the PC only (`.gate/pp75-spikes/`, `.gate/pp75-e28-design.md`); the next session commits those it keeps under `tools/spikes/e28/` or strikes their figures (S352 (8); decision 617 (d)'s rule).
- Outside E28's line, read in the code and not timed (S352 (9)): editing inside a sketch that holds a large insert stays slow, and a saved design that holds one is rebuilt on the window's thread when it opens.
- Not cured (S352 (4)): one face of 2,000 holes costs 22.9 s in rule 5's check; curves whose boxes all touch are compared pair by pair as before.
- The split's time at 10,000 characters is one run with the collector on; assemble and the ids grew faster there than the drawing did, which this session reads as the collector and did not measure apart (S352 (2)).
- The session read the weekly allowance at setup and not again until it stood at 100 percent; it now reads the plan's part of `get_usage` before each item and each long stretch inside one (a note in the session memory).
- The app interrupted the session twice ("Something went wrong"); it went on from its own context, with no summary.
- For Dwayne, as before: mutmut 3.x's leftovers in the venv; PyMsgBox's, PyScreeze's and pytweening's licence files; the worktree record at `b1910ec` (S204); the candidates pending (decision 536 (b)).

## Usage by stage

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 17 (17, 0) | 2441762 | 156640 | 11266 | 20 % |
| E28: build | 50 (50, 0) | 23450841 | 1657201 | 123541 | 62 % |
| the hand-off | 39 (39, 0) | 27198402 | 131176 | 84703 | 75 % |
| all stages | 106 (106, 0) | 53091005 | 1945017 | 219510 | |
Read up to the request of 2026-12-18 09:14Z; the stages add up to the session's usage line (python tools/usage_report.py --session 4a3db253 --stages --name PP75).

## Hand-off

The closing commit carries STATUS.md's hand-off section and Next step, `docs/progress/handoff.md`, S352, the next prompt (`python tools/make_prompt.py` on the pushed, green HEAD `56fb92a`) and this report as `docs/progress/reports/session-pp75-report.md`; `python tools/gate.py full` is run on its tree before the commit, its figures and the commit's run read at the next session's setup.
