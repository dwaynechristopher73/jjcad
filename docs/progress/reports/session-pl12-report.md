# Build session PL12 report (chunk 6b, 2026-11-08)

Opus 5.5, on `phase-2-chunk-6b` from PL11's closing commit `7b97f76` (run 668 (42520432136) green, 2402 passed). Items: F12 and N24 passed (decision 249); F13 and F14 found by F12's whole run and placed after N24 (decision 217 rule 1); M-H begun and set aside, nothing of it committed. Hand-off at the item boundary at about 60 percent of the context: F13 would not fit before 70. No red run; no stop-list point, no queue row.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: main checkout on phase-2-chunk-6b; status clean, no stash; HEAD `7b97f76` level with origin, `HEAD^` = `a9ca7e1`; the reviewer agent offered.
- Run 668 (42520432136): `python tools/run_count.py 42520432136`: "2402 passed (ui 604 in 1515.86 s, headless 1798 in 380.59 s)".
- Renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps; 3 passed in 7.08 s.
- Quick gate at setup: 13 passed in 9.02 s. No full gate at setup: the closing tree's full record `3b9e8079d607` (2420 passed in 764.48 s) and run 668 green.
- Planner note: no decision above 250. It asked for PL11's three kept goldens to be marked checked; `golden.py checked --handson` deletes the kept copies and the session's permission check refused it: left for Dwayne.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: run 668's counts, F12 started | `567d88d` | quick: 13 passed in 8.98 s | 669 (42526319190), attempt 1, green, 1798 passed in 370.64 s, ui skipped |
| F12 and N24: the launch view, S95 | `33c6972` | quick: 741 passed in 598.7 s; full: 2424 passed in 766.57 s; screen: 626 passed in 550.08 s | 670 (42528575540), attempt 1, green, 1798 passed in 420.61 s, ui skipped |
| F12 review notes taken: a lone point from a moved view, step 19's Ctrl+N, U95 | `2615d65` | quick: 121 passed in 53.02 s; full: 2424 passed in 765.79 s; screen: 626 passed in 550.49 s | 671 (42530990441), attempt 1, green, 1798 passed in 421.83 s, ui skipped |
| F12: p2c3 step 10 picks each circle clear of other points | `7f7dd60` | quick: 113 passed in 47.38 s | 672 (42537462593), attempt 1, green, 1798 passed in 241.06 s, ui skipped |
| F12: p2c5's zoom, p2c6 step 8's tolerance, p2c6b step 19's rest | `64e8cfd` | quick: 139 passed in 59.05 s | 673 (42542792624), attempt 1, green, 1798 passed in 382.89 s, ui skipped |
| F12: 487 views promoted, F13 and F14 found, S96 | `8a836e1` | quick: 139 passed in 56.86 s; full: 2424 passed in 770.17 s | 674 (42543226924), attempt 1, green, 1798 passed in 365.06 s, ui skipped |

`python tools/items.py pass`: "F12 passed: 33c6972, 2615d65, 7f7dd60, 64e8cfd, 8a836e1; full 2424 passed in 770.17 s" and "N24 passed: 33c6972, 2615d65, 8a836e1; full 2424 passed in 770.17 s".

F12 and N24's root cause: `Scene.fit` ran OCCT's `FitAll`, which leaves the camera when nothing has extent, then zoomed out by the navigation bar's reserve and panned all the same; Home is `SetProj` plus that fit, and `V3d_View::SetProj` keeps the origin's place on the screen and the scale; a new design kept the last design's camera. The fix keeps the camera the view starts with and shows it, turned to the iso corner and kept clear of the navigation bar as at launch, for Home and a new design with nothing to frame; Fit with nothing to frame leaves the view (S95). Measured on the test canvas (782 x 423): the launch view at 0.29 px a millimetre, the origin at (391, 181).

Each new test was seen failing first against a STUB, the file restored from its copy and `git grep -n --untracked STUB -- jjcad tests tools` empty after each run (exit 1). F12 and N24, one STUB line `framed = True` (the old fit): Home after a zoom and a pan "455 px round (527.5, 204.8)" against the launch's "224 round (390.5, 181.5)"; Fit "269 px against 596"; Ctrl+N after a framed box "176155 px"; a lone point's Home "179 px round y 156.7 against 70 round y 181.7". The review's strengthened lone-point test, a STUB keeping the view after the launch's own Home: "641 px round (550.7, 240.4)" against "224 round (390.5, 181.5)"; and on the old fit "500 px round (528.9, 207.9)".

## Real-input runs

- `handson_check.py --all` on `2615d65` (2026-11-08 18:46, 46.7 min, no stop line): steps 55 PASS, 50 FAIL, 53 NEEDS-HUMAN; views 127 PASS, 486 FAIL, 9 NEW-VIEW. Failed checks, read one by one: p2c3 step 10 ("the value is the centre-to-centre distance (27.011 against 23.6 mm from the probe's centres)", the pick took `L10.end`); p2c5 step 0 (two drawing places at y 562) and step 1 ("the left-hand pieces stay ([True, False])", "Trimmed this line"); p2c6 step 8 ("the dimension's box read about 3.54 inches (UI Automation '3.5369')").
- p2c3 whole on `7f7dd60`'s script: step 10 PASS, "selection ['C1', 'C2']", "22.841 against 23.6 mm".
- `--all --from p2c5` on `64e8cfd`'s first two script fixes (2026-11-08 19:36, 34.5 min): p2c6 and p2c6b no failed check, 99 of their 100 views pixel-identical to the first run's; p2c5 step 0 as before (the prediction took 17 notches).
- p2c5 whole on `64e8cfd`'s scripts: "zoomed in at the canvas centre 16 notches ... 2.88 px per mm"; no failed check in any chunk.

## Readings (decisions 47, 183, 186, 216)

- 495 views of the first run read at full size by 11 readers of 45, each golden beside its candidate, against two causes (F12 and N24's framing; F10's dialog and column, S90): 480 PASS, 3 FAIL, 12 DOUBT. Settled: p2c3 step 10's four views PASS (the words ask for "a dimension"); `p2c3.step_05_width_row` FAIL (F13); p2c4's five marker DOUBTs and the two step 11 views a reader passed with the same broken marker, FAIL (F14); `p2c6b.step_19_presses` read again after the rerun, its canvas pixel-identical to `step_19_new_design`'s, PASS; p2c5's three FAILs were step 0's framing, fixed and rerun.
- p2c5's 263 views of its third run read by 6 readers: 262 PASS, 1 FAIL; `p2c5.step_06_dragged` settled PASS (the words let the free mirror line shift with the drag; the upper pair, symmetric about it, then moves too).
- Recorded with `golden.py read --handson --verdicts`: "readings recorded (487)" PASS and "readings recorded (8)" FAIL; promoted on purpose with `golden.py promote --handson` (487 names): "promoted into handson_golden (487)", p2c1 1, p2c3 31, p2c4 92, p2c5 263, p2c6 41, p2c6b 59, causes F12 and N24's framing and F10's (S96); the replaced goldens kept for the planner chat.
- Not promoted, read FAIL: `p2c3.step_05_width_row` (F13: the driven `d2` still (25.4 mm) under Automatic Compute after width = 3 in, F10's) and seven p2c4 views of steps 5, 8 and 11 (F14: a point's marker without its cross bar and bottom row at the framing's sub-pixel places).

## Reviewer rounds (decision 138)

- F12 and N24, one round on `33c6972`: 0 blocker, 0 major, VERDICT PASS. Notes: the lone-point test started from the launch view already (taken: the view moved first, seen failing on a STUB); its skip box hid most squares and could divide by zero (taken: the point at (100, -60) mm, a plain assertion); U95 named neither Fit with nothing to frame nor a lone point (taken: U95's expectation); step 19's first picture was Home's (taken: a bare Ctrl+N); the launch view by construction holds for the canvas's size at the first paint (answered: `default_home` keeps the reserve for the canvas as it is now, what a launch at that size shows; the test compares the launch picture with Home's and Ctrl+N's); the plane squares small at the launch scale (answered: every plane click of every chunk landed in the whole run); the whole run still to do (done, S96). S95.

## Session-settled entries

S95 (F12 and N24: root cause, fix, the settled cases, the tests), S96 (the whole run, its reading, the script fits, F13 and F14). Confirm row U95's expectation extended (Fit with nothing to frame, a lone point). Backlog P28 built.

## Method changes

- None this session.

## Open points

- PL11's 3 kept hands-on goldens stay kept: `golden.py checked --handson` deletes the kept copies and the permission check refused it; for Dwayne.
- For the planner chat: the 487 hands-on goldens F12's run replaced (`python tools/golden.py kept --handson`).
- F13's and F14's 8 views stay FAIL until their items.
- M-H's design for its builder is in `docs/progress/handoff.md`.
- S66, S68 carried.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `c8572bd1c23d`, S78): "full: 2424 passed in 763.36 s", goldens 18 compared, no trace written, "the real pointer at (-837, 370) before and (-837, 370) after". A first run on the same tree, "full: 2424 passed in 772.39 s", is not counted: "the real pointer at (683, 20) before and (-837, 370) after (moved during the run)". The report copy is then added under a quick gate (S78).
