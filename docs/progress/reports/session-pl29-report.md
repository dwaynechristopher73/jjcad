# Build session PL29 report (chunk 6b, 2026-11-13)

Build session PL29, the twenty-ninth of chunk 6b, on `phase-2-chunk-6b` from PL28's closing commit `e82b8b5`. Model: Fable 5.2 (`claude-fable-5-2`, the session's own model ID; decision 264). Step 0 recorded decisions 288 to 292. F24 passed. F25 is built and reviewed twice and is **not passed**: the session stopped on an open fault, `gate.py full` failing one older test on F25's last tree with its cause not found. F26 and M-P were not started. No merge, no red run. **This hand-off does not meet the hand-off rule in two points, said plainly: the full gate is not green on the closing tree, and no next prompt was made (`tools/make_prompt.py` wants a green HEAD with its full gate).**

Context readings (`mcp__ccd_session_mgmt__get_usage`, `percentUsed`): 11 at step 0; 43 at F24's pass; 51 at F25's second review round; 56 during the fault's search; 60 at the hand-off. Decision 285 (c): no wait of over an hour passed; the longest single wait was a full gate of about 17 minutes after its idle wait; no summary of the context.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, "Windows-11-10.0.26300-SP0", the origin on GitHub, the main checkout alone (`tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"), status clean, no stash. The `reviewer` agent type was offered. The prompt's last line was read.
- HEAD `e82b8b5` level with origin, its subject "P2: chunk 6b session PL28 hand-off: ...", `git rev-parse HEAD^` the header's `d5562a9`. HEAD's run 802 (43471270345), attempt 1, green: `python tools/run_count.py 43471270345`: "2743 passed (headless 2020 in 370.24 s, ui 723 in 1839.42 s)".
- Install by `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 57.8 fps".
- Quick gate at setup: "quick: 13 passed in 9.81 s". No full gate at setup: `e82b8b5` had its full gate on its tree (PL28's report) and its green run 802 with the ui job.

## Step 0

- Decisions 288 to 292 recorded word for word in `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 292 stand."), from the planner chat's file. Their edits: item F26 in `docs/progress/items.json` and its SPEC section; decision 290's sentence in the charter's section 2 and CLAUDE.md's Fusion-first rule (after the "never as a workaround" tail, S177; the invariants block and the charter's section 8 untouched); backlog row P74, ROADMAP's Phase 3 feature line and test and the reference's 5.8 (decision 291); ROADMAP's Phase 2.5 method line (decisions 288 and 289; nothing built or pinned); STATUS.md's chunk 4 findings (b) and (c) marked fixed by N12 (`4d41b25`, `839df25`) and the known-gap line. Commit `f225807`.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 288 to 292, item F26, run 802's counts | `f225807` | quick: 13 passed in 9.77 s | 803 (43479837802), attempt 1, green, 2020 passed in 460.58 s, ui skipped |
| F24: a point let go on a point is joined to it | `7a27118` | quick: 1196 passed in 794.32 s; full: 2774 passed in 1000.57 s | 804 (43484424105), attempt 1, green, 2029 passed in 373.79 s, ui skipped |
| F24 review: own points, hidden points, the idle on-curve Coincident, 6 goldens | `6c3f7a6` | full: 2780 passed in 1002.33 s; screen: 746 passed in 717.2 s | 805 (43497373535), attempt 1, green, 2034 passed in 308.9 s, ui skipped |
| F25: Close Spline on a spline whose ends are joined | `6b674ea` | full: 2788 passed in 1003.32 s | 806 (43503492227), attempt 1, green, 2041 passed in 369.79 s, ui skipped |
| F25 review round one: a pattern's centre, an Offset copy's joint, duplicate dimensions | `63eb491` | quick: 2241 passed in 890.69 s | 807 (43508127642), attempt 1, green, 2047 passed in 359.41 s, ui skipped |
| F25 review round two: an Offset of the copy, the driving dimension, 1 golden | `3b98d5d` | quick: 2258 passed in 880.41 s; full: not green (the open fault) | 808 (43535866483), attempt 1, green, 2050 passed in 440.41 s, ui skipped |

What each item is:

- **F24** (S178, S179; `items.py pass`: "F24 passed: 7a27118, 6c3f7a6; full 2780 passed in 1002.33 s"). Research first: a fetch reader read Autodesk's API page `SketchPoint.merge`: "Merges the input sketch point into this sketch point." and "This is the equivalent of dragging a sketch point on top of another sketch point in the user interface."; it settles that the drop merges and nothing more, so Confirm rows U111 to U115 carry which point keeps its place, the distance, a refused drop, what is drawn at the joint, and a curve's end on its own other end. Built: `snaps.find_drop_point` (the drawing tools' point snap, read from the sketch itself during a drag); `SketchEditor.drag_to` keeps `editor.drop`; `end_drag(join)` walks the dragged point onto the target, writes the badge-less Coincident `[target, dragged]` and commits "Drag", one undo step; a refused drop goes back with its reason; Ctrl joins nothing; the painter draws the endpoint marker and the coincident glyph. Tests seen failing first: with `_drop_at` stubbed to find no point 12 of the first 13 failed, with its guards stubbed away the two Ctrl tests and the body-drag test failed; the review's tests failed against four further stubs. 14 unit tests and 5 window tests.
- **F25** (S180, S181, S182; not passed). Research first: Autodesk's `SketchFittedSpline.isClosed` page read again: no exception for merged ends, a spline set closed is periodic. Built: `curve_types._close_joined`: an open spline whose first and last fit points are one place is closed through the fit points before the last; the joint goes; every constraint and dimension that named the last fit point names the first, in references and saved values; duplicates dropped, the driving dimension kept; an Offset copy (and a copy of a copy) whose own ends meet follows; fewer than three fit points left, or a dimension between the two ends, refuses it; `_spline_edit` refuses whole a spline edit whose solve raises. One undo step. 16 unit tests and one window test, each seen failing first (the first eight against two stubs; round one's six on the faults themselves before the fix: "S1.p4 is not a point of this sketch", "S2.p96 is not a point of this sketch", "d2 stayed beside d1"; round two's against the refusal and one stub).

## The open fault (the session stopped here)

- `gate.py full` on `3b98d5d`'s tree, run plain: "1 failed, 2796 passed in 1013.97s", "1 failed, 2796 passed in 1001.63s", "1 failed, 2796 passed in 1005.01s" (16:16, 16:55, 18:06). The one failure each time: `tests/ui/sketch/test_insert_dxf.py::test_one_sketch_per_layer_from_a_sketch_on_xz_in_an_inch_design_finishes_it_reads_the_design_unit_and_undoes_in_one_step`, "assert ['Sketch1', '...LE', 'CURVES'] == ['Sketch1']" after its Ctrl+Z.
- The same test, same tree, passes: with its file alone, "5 passed in 5.92s" (three runs); `pytest tests/ui/sketch -x`: "549 passed in 601.19s"; `pytest tests/ui -x`: "747 passed in 721.13s"; the 40 files the gate ran before it, in its order, with `-p trace_diag -p tools.idle_input -p tools.gate_reach`: "253 passed in 237.98s", with `TRACE_DIAG_LOG` set: "253 passed in 240.45s", with `JJCAD_GATE_REACH` set too: "253 passed in 238.40s"; the gate's whole pytest command outside `gate.py`: "2797 passed in 998.09s"; `gate.py quick`: "quick: 2258 passed in 880.41 s".
- `gate.py full` with a scratch pytest plugin attached through `PYTEST_ADDOPTS` passed that test in three runs of three ("1 failed, 655 passed" stopping at an inner-pytest test; "4 failed, 2793 passed" twice, the four being `test_modal_watchdog` and three of `test_gate_reach`, inner pytest runs upset by the flag). Those runs wrote no record.
- Measured with scratch probes: the test's steps repeated 25 times: "25 x focus=ViewerWidget:canvas active=MainWindow window_active=True undone=True"; with another window made active before the key press: "other_window: focus=NoneType:None window_active=False undone=False". A timeline in a passing gate run shows the JJ CAD test window as the operating system's foreground window during each of the file's tests and "Claude" between them.
- Not found: what leaves the window inactive at that test in the plain full gate only. It first showed on the tree of F25's second review round; the three full gates before it the same day were green. Recorded in STATUS.md's open known issues for a root-cause session (decision 143). Under "known faults are not flakes" no further full gate was run to get a green one.

## Real-input runs

- p2c6b step 35 alone (`--steps 35`): PASS, its six new views read at full size.
- p2c6b whole, after F24's review: every step PASS; 134 views, 128 matched their goldens, 6 new (step 35's), read at full size and promoted.
- p2c6b step 34 alone (`--steps 34`): its new view read; its four older views differed from their goldens in picture size only (the lone-step framing).
- p2c6b whole, after F25's first review round: every step PASS; 135 views, 134 matched their goldens, 1 new (`step_34_closed`), read at full size and promoted.

## Goldens promoted

- Hands-on, on purpose, each read at full size and recorded with `golden.py read --handson`: `p2c6b.step_35_two_lines`, `step_35_over`, `step_35_joined`, `step_35_corner_dragged`, `step_35_ctrl`, `step_35_own_start` (F24: new views of the new step); `p2c6b.step_34_closed` (F25: a new view at step 34's end). Nothing replaced; no test golden changed.

## Reviewer rounds (decision 138)

- F24: one round on `7a27118`: PASS, 0 blockers, 0 majors, 9 notes; seven taken in `6c3f7a6`, two answered (S179).
- F25: two rounds. Round one on `6b674ea`: 2 blockers, 1 major, 6 notes; fixed in `63eb491` (S181). Round two on that change alone: both blockers closed, 2 majors, 8 notes; the majors fixed in `3b98d5d`, not reviewed again (S182).

## Session-settled entries

- S177 (where decision 290's sentence stands), S178 and S179 (F24 and its review), S180 to S182 (F25 and its two rounds), in `docs/status/phase-2-chunk-6b-decisions.md`.

## Method changes

- None. Proposed for the root-cause session: the trace plugin could write the application's active window and the operating system's foreground window when a test fails.

## Open points

- The open fault above: a root-cause session before F25 passes or anything merges.
- Backlog row P75 (found by F25's review): Close Spline on a spline with a Mirror copy, a pattern copy or a Curvature at an end is refused by the solver, older than F25; now a plain refusal with nothing changed; not placed.
- F24's Confirm rows U111 to U115 and U109 as amended are for the planner chat's check.
- F26 and M-P are not started.

## Hand-off gate

- Not met, said plainly: no green `gate.py full` on the closing tree (the open fault); the closing commit's local gate is `gate.py quick` on its tree. No prompt made by `tools/make_prompt.py`.
