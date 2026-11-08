# Build session PL11 report (chunk 6b, 2026-11-08)

Opus 5.5, on `phase-2-chunk-6b` from PL10's closing commit `162bb2d` (run 660 (42485168528) green, 2399 passed). Items: F10 and F11 passed; F12 with N24 and M-H left to the next session (the context passed 60 percent after F11, and F12's whole `--all` run with its readings does not fit). Step 0 recorded decisions 249 and 250. One red run, 666 on the first closing commit (a test helper, S94), fixed by `a9ca7e1` (run 667 green); no stop-list point, no queue row.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: main checkout on phase-2-chunk-6b; status clean, no stash; HEAD `162bb2d` level with origin, `HEAD^` = `d877127`; the reviewer agent offered.
- Run 660 (42485168528): `python tools/run_count.py 42485168528`: "2399 passed (headless 1798 in 376.82 s, ui 601 in 1420.89 s)".
- Renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.7 fps; 3 passed in 6.99 s.
- Quick gate at setup: 13 passed in 8.94 s. No full gate at setup: the closing tree's full record `e18739131d9e` (2417 passed in 762.69 s) and run 660 green.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 249 and 250, Q15 answered, S87 | `d0b0ca0` | quick: 13 passed in 8.94 s | 661 (42491702131), attempt 1, green, 1798 passed in 385.26 s, ui skipped |
| F10: Change Parameters as Fusion's Parameters dialog, S88 | `a1426dc` | quick: 2069 passed in 797.36 s; full: 2416 passed in 755.89 s; screen: 618 passed in 541.97 s | 662 (42496272929), attempt 1, green, 1798 passed in 300.37 s, ui skipped |
| F10 review: OK on a refused cell, the update on pixels, S89 | `d402791` | quick: 733 passed in 590.44 s; full: 2418 passed in 763.46 s; screen: 620 passed in 548.4 s | 663 (42503072794), attempt 1, green, 1798 passed in 318.85 s, ui skipped |
| F11: a fixed point green, not its curve, S91; F10's views read, S90 | `1b4bead` | quick: 1305 passed in 663.88 s; full: 2419 passed in 765.61 s; screen: 621 passed in 553.76 s | 664 (42507660797), attempt 1, green, 1798 passed in 333.8 s, ui skipped |
| F11 review: a finished sketch's fixed points, S92 | `0e5fca4` | quick: 585 passed in 533.07 s; full: 2420 passed in 767.59 s; screen: 622 passed in 551.16 s | 665 (42510997526), attempt 1, green, 1798 passed in 382.4 s, ui skipped |
| First closing commit | `4b178fc` | full: 2420 passed in 766.39 s (record `907692170d32`, its tree but the report copy); quick: 127 passed in 45.51 s | 666 (42514760652), attempt 1, red: ui 1 failed, 603 passed in 1240.41 s; headless 1798 passed in 414.44 s |
| Fix run 666: the unit list's helper, S94 | `a9ca7e1` | quick: 145 passed in 80.1 s | 667 (42517104405), attempt 1, green, 2402 passed (headless 1798 in 364.75 s, ui 604 in 1249.63 s) |

`python tools/items.py pass`: "F10 passed: a1426dc, d402791; full 2418 passed in 763.46 s" and "F11 passed: 1b4bead, 0e5fca4; full 2420 passed in 767.59 s". `python tools/items.py answer Q15 --decision 249 --at "2026-11-08 09:34"`: "Q15 answered by decision 249".

Each new test was seen failing first against a STUB, the file restored from its copy and `git grep -n --untracked STUB -- jjcad tests tools` empty after each run (exit 1). F10: the region back in the right dock, "waitUntil timed out in 2000 milliseconds" (the window test and the Comments header test), "line" (a tool letter started Line) and "assert False" (the closing test); the dialog NonModal, "a toolbar click went past the open dialog"; the edits held, "40.0 == 25"; OK not applying, the length stayed 40. F10's review: "OK closed the dialog on a refused value"; "OK closed the dialog on a refused waiting edit"; the pixel update test with the edits held, "40.0 == 25". F11: the old `fixed_entities`, "the line is not drawn in its own colour"; no green point group, "the fixed end is not green". F11's review: none passed in a finished sketch, "the finished sketch shows no green fixed point"; Show Points ignored, "a fixed point's dot is drawn though the sketch's Show Points is off".

Three quick gates on F10's review fix failed before the fourth passed, each on the new window test's band of screen pixels beside the dialog (the Windows 11 shadow at 20 px; then at 1024 x 728 the gate's window laid out otherwise than a lone run's, the trace showing the camera still): the band check was replaced by the canvas's width and the Command panel's geometry (S89). The trace files those gates wrote were the plugin's record of that test's failure; the three canvas-grab tests of the stop rule passed in each.

## The red run

Run 666 (42514760652) on the first closing commit `4b178fc`: `python tools/run_count.py 42514760652`: "2401 passed (headless 1798 in 414.44 s, ui 603 in 1240.41 s); 1 failed". `gh run view 42514760652 --log-failed`: `tests/ui/sketch/test_parameter_units.py::test_the_unit_list_holds_fusions_units_and_the_value_follows_the_rows_unit`, "AssertionError: <PySide6.QtWidgets.QListView ...>" at `test_parameter_units.py:64`: the helper took `QApplication.focusWidget()` for the row's Unit drop-down and, at its second opening, found the drop-down's open list; with the table in the Parameters dialog (F10), a window of its own, which of the two holds the keyboard is the runner's timing. A test fault: the helper finds the open editor among the table's children, the test's second Esc goes only to an editor still open (an Esc with no editor open closes the dialog), S94. Fix `a9ca7e1` (`P2: chunk 6b PL11 fix run 666: ...`), its run 667 (42517104405) green: "2402 passed (headless 1798 in 364.75 s, ui 604 in 1249.63 s)". The prompt was remade on it and this second closing commit made (decision 100).

## Real-input runs

- p2c3 `--steps 1,2,3,4,5` on `a1426dc`: steps 0 to 5 PASS (3 NEEDS-HUMAN by design), every view matching its golden.
- p2c6b on `a1426dc` (`--steps` given, the whole script ran): no check FAIL but steps 16 and 17's "no line was drawn" (S80); 50 views grown by 344 px, the region views' fallback finding the hidden dialog: fixed in `d402791` (S89).
- p2c6b whole on `d402791`: no check FAIL but steps 16 and 17 (S80); 32 views differing, read (S90).
- p2c2 whole on `1b4bead`: step 5 FAIL on "the fixed points unchanged: both still green, the line its own colour" (the pointer on c, S92); every other step PASS.
- p2c2 whole on `0e5fca4`: every step PASS; step 5: "the two fixed points are green (F11)", "the line between them keeps its own colour, not green (F11, U93)", "UnFix: the green is gone from both points".

## Readings (decisions 47, 183, 186)

- p2c6b's 32 changed views on `d402791`, read at full size by a reader against their words: 27 PASS, 5 FAIL on words only (step 5's two and step 8's three views naming the box or the line "on the canvas", now under the modal dialog): the three captions now say the state check holds them. Causes, both F10's: the table views show the Parameters dialog over the canvas (the right column 280 px, no longer opened out to 352); with the dock gone the right column's docks split anew (the Command panel 78 px in a sketch, the whole column in model mode; the Sketch Palette taller), the canvas parts pixel-identical. Not promoted: F12's whole run reads and promotes every chunk's views F10 moves (S90).
- p2c2 step 5 on `0e5fca4`, read at full size myself: `step_05_fixed` (before: the two lines meeting at the fixed points green; now B and C green rings, the steep line white, fully constrained, the horizontal line blue) PASS; `step_05_conflict` (B and C green, the line white, the status bar naming the conflict with the two Fix constraints) PASS; `step_05_redundant` (242 pixels, the same line no longer green) PASS. Recorded with `golden.py read --handson --verdicts` and promoted on purpose with `golden.py promote --handson p2c2.step_05_fixed p2c2.step_05_conflict p2c2.step_05_redundant`, cause F11; the replaced goldens kept for the planner chat.

## Reviewer rounds (decision 138)

- F10, one round: 0 blocker, 3 majors (OK closing on a refused open cell; the update test reading only the model; a refused waiting edit keeping OK untested), all fixed in `d402791` with tests seen failing. Notes: the watchdog and a shown dialog (taken); the comments on tool letters (taken); a dialog left on a screen that is gone (taken); p2c3 steps 4 and 5's texts (taken); p2c3's OK check reading only the close (answered: the UI test holds the update); p2c4's and p2c6's skip when OK is missing (answered: the next step fails its own checks); p2c6b's canvas words under the dialog (taken at the reading: reworded); the close button untested (answered: the same reject as Esc, native title bar); `edit_field_rects`' extra search (answered: milliseconds a view); `dock_hidden_hint` without a user (answered: kept for any dock region). S89.
- F11, one round: 0 blocker, 2 majors (p2c2 step 5's conflict shot on the hover; a finished sketch showing no point's Fix), both fixed in `0e5fca4`, the second with a test seen failing. Notes: U93 in the UI test (taken); Show Points and hidden construction (taken, tested); the draw order at a joint (taken); `show_sketch`'s docstring (taken); step 5's views (read and promoted). S92.

## Session-settled entries

S87 (step 0's edits), S88 (F10: the dialog slot, OK, Esc, Automatic Compute's name as Autodesk's pages read it today), S89 (F10's review round, the region views' fallback, the window test's band check), S90 (F10's views: what moves, promoted with F12's run), S91 (F11's root cause and fix), S92 (F11's review round), S93 (the prompt's session name and its items' paragraphs), S94 (run 666: the unit list's helper after F10). Confirm row U96 (the window and the canvas while the Parameters dialog is open; Esc and the close button with edits waiting), U95 (decision 249's).

## Method changes

- None this session.

## Open points

- F12's whole `--all` run also reads and promotes F10's moved views with S90's causes; F10's reordered table steps in p2c4 (4, 15) and p2c6 (9, 20) run there first by real input.
- For the planner chat: PL11's 3 kept hands-on goldens (p2c2 step 5's, F11).
- `tools/make_prompt.py` named the next session after the last session in file order (S93): the prompt was made with `--session PL12`.
- Until F12: p2c6b steps 16 and 17 (S80). S66, S68 carried.

## Hand-off gate

`python tools/gate.py full` on the second closing commit's tree but its report copy (record `3b9e8079d607`, S78): "full: 2420 passed in 764.48 s", goldens 18 compared, no trace written, "the real pointer at (683, 20) before and (683, 20) after". The report copy is then added under a quick gate (S78). The first closing commit's gate: record `907692170d32`, "full: 2420 passed in 766.39 s".
