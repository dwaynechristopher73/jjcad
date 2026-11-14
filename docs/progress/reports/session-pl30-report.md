# Build session PL30 report (chunk 6b, 2026-11-13 to 2026-11-14)

Build session PL30, the thirtieth of chunk 6b, on `phase-2-chunk-6b` from PL29's closing commit `42de4c5`. Model: Fable 5.2 (`claude-fable-5-2`, the session's own model ID) at its default effort (decision 293). Step 0 recorded decision 293. The full gate's open fault is found, proved and fixed. F25, F26 and M-P passed. No build item is left; the next session is the chunk's close-out. No red run.

Context readings (`mcp__ccd_session_mgmt__get_usage`, `percentUsed`): 19 after the setup; 33 at F25's pass; 42 inside F26; 47 at F26's pass; 53 at M-P's pass; 55 when the hand-off note was written; 57 at the closing commit. Decision 285 (c): no wait of over an hour passed; the longest single wait was a full gate followed by a screen gate, about 35 minutes; no summary of the context.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, "Windows-11-10.0.26300-SP0", the origin on GitHub, the main checkout alone (`tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"), status clean, no stash. The `reviewer` agent type was offered. The prompt's last line was read.
- HEAD `42de4c5` level with origin, its subject "P2: chunk 6b session PL29 hand-off: ...", `git rev-parse HEAD^` the header's `3b98d5d`. HEAD's run 809 (43536950750), attempt 1, green: `python tools/run_count.py 43536950750`: "2779 passed (headless 2050 in 362.24 s, ui 729 in 1834.89 s)".
- Install by `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.8 fps".
- Quick gate at setup: "quick: 13 passed in 10.09 s". The setup's full gate ran after step 0's docs commit, beside a watcher process, not before it (M6; the planner chat's note for this session): the closing tree's gate was known red.

## Step 0

- Decision 293 recorded word for word in `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 293 stand."), from the planner chat's file. Its edits: backlog row P75 placed ("placed: Phase 3 chunk 1, beside P74"). STATUS.md: PL29's closing row with `42de4c5` and run 809's counts. Commit `aba41d6`.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decision 293, backlog P75 placed, run 809's counts | `aba41d6` | quick: 13 passed in 10.05 s; full (plain, beside the watcher): 1 failed, 2796 passed in 998.82 s, the open fault | 810 (43542581336), attempt 1, green, 2050 passed in 468.15 s, ui skipped |
| The open fault: `choose_in_list`, `key()`'s guard, the trace's record; F25's pass on it | `6dfed46` | full: 2800 passed in 1002.05 s; screen: 750 passed in 716.68 s | 811 (43547009627), attempt 1, green, 2050 passed in 489.05 s, ui skipped |
| F26: the Insert display fitted again when its size changes, 2 goldens | `8b4d3bb` | full: 2803 passed in 1007.52 s; screen: 752 passed in 724.3 s | 812 (43553105270), attempt 1, green, 2051 passed in 488.83 s, ui skipped |
| F26 review: the grips' releases, the fits judged on the screen, a Scale in force under a drag | `452c94b` | full: 2804 passed in 1009.83 s; screen: 753 passed in 727.26 s | 813 (43556836544), attempt 1, green, 2051 passed in 470.13 s, ui skipped |
| M-P: a view that reaches the taskbar leaves the whole strip out | `4513f97` | full: 2805 passed in 1010.43 s | 814 (43559427503), attempt 1, green, 2052 passed in 302.66 s, ui skipped |

A manual run on `4513f97` tried the changed test helpers on the hosted ui job before the closing commit: run 815 (43559509398), attempt 1, green, 2787 passed (headless 2052 in 455.22 s, ui 735 in 1842.8 s).

What each item is:

- **F25** (S180 to S183; `items.py pass`: "F25 passed: 6b674ea, 63eb491, 3b98d5d, 6dfed46; full 2800 passed in 1002.05 s"). Built and reviewed twice by session PL29; held there on the open fault. Passed here on the green full gate of the fault's fix, with `gate.py screen` green on the same tree. Its pass record still names session PL29, which started it (`items.py start F25 --session PL30`: "F25 is already in progress").
- **F26** (S184, S185; `items.py pass`: "F26 passed: 8b4d3bb, 452c94b; full 2804 passed in 1009.83 s"). `ViewFit.size_changed()` marks one more fit, made when the drawing next shows. Insert DXF: Units chosen marks it; the unit a file sets while it is read in does not. Insert SVG: a Scale typed that reads another value marks it; a grip let go fits when the Scale in force is not the one the view was last fitted for, so a dragged corner grip fits once at its release and never while held. A distance, a layer's tick, the angle and the flips fit nothing; Cancel still puts back the view from before the first fit. Confirm row U108 amended. Tests seen failing first with `size_changed` stubbed out: "the view was not fitted again when the drawing's size changed"; "Units set to in: the drawing runs off the canvas or under the navigation bar: the view was not fitted to it again"; "Scale typed: the drawing runs off the canvas or under the navigation bar: the view was not fitted to it again"; the Units part of the older preview test, rewritten: "assert (2014 < 782)".
- **M-P** (S186; `items.py pass`: "M-P passed: 4513f97; full 2805 passed in 1010.43 s"). Measured before anything changed: a whole-screen view already left the whole taskbar band out of its comparison (since `f87066f`, 2026-10-30). On the real golden of `p2c4.step_12_dialog_full_screen` with the whole strip repainted: "ok=True differing=0"; a 41 x 41 block above it: "ok=False differing=1681". PL27's finding was a reading of the two pictures, not of the comparison. Built: `views.off_work_area_masks`, `driver.work_area()`, the same mask for a region shot that reaches into the taskbar, and a unit test, seen failing with the mask stubbed out: "a whole-screen view failed on the taskbar's strip alone: 64010 pixels differ (6.101 % of the view, over P = 0.1 %)"; "a region view that reaches into the taskbar failed on the strip alone: 7624 pixels differ (63.533 % of the view, over P = 0.1 %)".

## The open fault: its cause, its proof, its fix (S183)

- The cause. On this PC Windows slides a combo box's list open (`QApplication.isEffectEnabled(Qt.UIEffect.UI_AnimateCombo)` printed "UI_AnimateCombo=True"); Qt shows the list only when that 150 ms slide ends. The test helper `pick_mode` clicked Insert Mode and sent Down at once: the list was not open, Down changed the closed box's text, so the helper's Enter was never sent. The list opened about 170 ms after the click, on a dialog OK had already closed, and stayed open. An open pop-up takes the window's keys, so the test's Ctrl+Z undid nothing: "assert ['Sketch1', 'PROFILE', 'CURVES'] == ['Sketch1']".
- Seen failing first, in the plain full gate, on `aba41d6` (step 0's docs on top of PL29's closing tree) with nothing added to the run: "1 failed, 2796 passed in 998.82s (0:16:38)", the same test, 4 runs of 4 with PL29's three. Beside it ran a watcher process outside the test run (Win32 reads only: the foreground window and every visible Qt window, each time one changed). Its log around the failure: "20:51:56.119 FOREGROUND 360962 'Qt6120QWindowOwnDCIcon' 'Untitled - JJ CAD 0.0.1' pid 21296 python.exe" (the test's own window in front, and no other window in front until the test ended); "20:51:56.791 QT 2: 230940 Qt6120QWindowPopupDropShadowSaveBits 'python' pid 21296 (1161,270,189x64) ex 88 | 360962 Qt6120QWindowOwnDCIcon 'Untitled* - JJ CAD 0.0.1' pid 21296 (0,8,1366x712) ex 100" (a pop-up window opens at the Insert Mode box's place); "20:51:57.643 FOREGROUND 10808 'Chrome_WidgetWin_1' 'Claude' pid 5844 claude.exe" with that pop-up still listed (the test over; the trace was written at 20:51:57.611).
- Cause (a) of the planner chat's note, the window not active, is ruled out: the test's window was Windows' foreground window throughout, and in every scratch reading "window_active=True".
- Reproduced on demand, alone, outside the gate (a scratch test of the same steps; events run without a nested event loop before the Ctrl+Z): for 20, 40, 60, 100 and 300 ms, "popup=QFrame: focus=QListView: window_active=True" and "undone=False", 5 of 5; the list then hidden and the same key sent: "undone=True", 5 of 5. With no delay: "164.4 ms before Ctrl+Z: popup=None", "undone=True", then "229.6 ms after Ctrl+Z: ... popup=QFrame: focus=QListView:": the Ctrl+Z came under 20 ms before the list opened. That margin is why the plain full gate failed and every other way of running the test passed; which part of the plain gate's run costs those milliseconds was not measured.
- The fix (tests and one method tool; nothing under `jjcad/`): `choose_in_list` in `tests/ui/sketch/conftest.py` presses the box, waits until the list is open, sends the keys to the list and waits until it has closed; it replaces the click-then-key helper everywhere it stood (`pick_mode`, `pick_units`, `pick_next`, `test_preferences.py`'s `pick`, three places in `test_document_units.py`). `key()` raises, naming the pop-up, before it sends a key while one is open. The trace plugin writes who held the keyboard when a test fails (M6).
- Why the green gate is proof and not chance. The fixed helper under the same delays that failed the old one: "before Ctrl+Z popup=None; after: sketches ['Sketch1'] undone=True", 6 of 6 (0, 20, 40, 60, 100, 300 ms); the pick now takes "169 ms": it waits out the slide. A new test runs events for 400 ms after a pick and finds no pop-up; with the old helper stubbed back it fails: "a pop-up was left open behind the pick: QFrame". And `key()` would stop any test that still sent a key under an open pop-up; with its guard stubbed out its test fails: "Failed: DID NOT RAISE AssertionError". The full gate after the fix: "2800 passed in 1002.05 s", then three more green full gates on later trees (2803, 2804, 2805 passed), no trace written in any.
- Not a product defect: a person cannot press a key inside the slide's 150 ms, and a list they see open closes at their next click.

## Real-input runs

- p2c6 whole, on F26's first tree: 20 steps; step 19 FAIL on its golden alone ("31764 pixels differ (2.736 % of the view, over P = 0.1 %)", `step_19_units_in`, the change on purpose), its check "ok: the units list reads in (UI Automation 'in')"; no other view failed its golden and no check failed.
- p2c6 whole again, after the promote: 20 of 20 steps PASS; 60 golden comparisons, 60 PASS; no failed check.
- p2c4 whole, on M-P's tree: 17 steps PASS; "Views: 106 PASS, 0 FAIL, 0 NEW-VIEW". Its whole-screen view `step_12_dialog_full_screen` read at full size; its taskbar strip set beside its golden's: the golden's reads 54 F, 10:02 PM, 11/12/2026, this run's 43 F, 11:36 PM, 11/13/2026 ("differing in the strip y 720 to 767: 271 ; above it: 0"), and the view matched.
- Not run again by real input after F26's review fix: it changes Insert SVG's grip release and comments, which no step of p2c6 or p2c6b reaches differently; the close-out's `--all` run reads every view.

## Goldens promoted

- Hands-on, on purpose, each read at full size and recorded with `golden.py read --handson` ("readings recorded (2): p2c6.step_19_units_in PASS, p2c6b.step_34_list PASS"):
  - `p2c6.step_19_units_in` (replaced; sha256 4819c01c7490): the whole drawing in sight with Units set to in, above the navigation bar, where a stretch of one curve showed before F26; its words corrected in `tools/handson/p2c6.py`. The golden it replaced is kept in `handson_golden/.replaced` for the planner chat's check.
  - `p2c6b.step_34_list` (new; sha256 59ce6761d1b0): F25's shot of the right-click list with Close Spline, taken in PL29's whole run of 2026-11-13 16:31 and left without a golden there; promoted from that run's candidate. Nothing replaced.
- No test golden changed.

## Reviewer rounds (decision 138)

- The open fault's fix (`6dfed46`): no round; a test-only change and the trace tool's record.
- F26: one round on `8b4d3bb`: 0 blockers, 2 majors, 10 notes. Major 1 (only the fitting side of the corner grip's release was tested) and major 2 (the fits judged by the box's projection, not by the screen) fixed in `452c94b`, not reviewed again. Notes, one line each (S185): the four stale comments, taken; `above_the_bar` after the grip is let go, taken; the headless scene's two views, taken; the KB's line on Insert DXF's view, taken; the path with no fit (a Scale that comes into force under an arrow's drag), taken as a product change with its own test, seen failing on the fault: "the arrow let go with Scale 4 in force: the drawing takes 3.31 of the canvas (on it: False): the view was not fitted to it"; a layer ticked after Units changed with every layer unticked fits the view, answered (it shows then for the first time at that size); a corner grip let go at the centre zooms far in, answered (decision 292's words; one for U108's Confirm step); a Scale typed fits at each value that reads, answered (the same); no hands-on step for Insert SVG's Scale fit, answered (the SPEC asks for p2c6 step 19; one for the later script pass); the 1024 x 728 record, answered by `gate.py screen` on the final tree.
- M-P (`4513f97`): no round; a test tool's comparison and a unit test.

## Session-settled entries

- S183 (the open fault), S184 and S185 (F26 and its review), S186 (M-P), in `docs/status/phase-2-chunk-6b-decisions.md`.

## Method changes

- M6 (`items.py method`: "M6 appended to docs/status/phase-2-chunk-6b-decisions.md (session PL30, commit 6dfed46)"): the trace plugin writes the open pop-up, the focus, the active window and Windows' foreground window when a test fails; and this session's setup ran its full gate after step 0's docs commit, beside a watcher outside the test run. Risk and guard: in the entry.
- Chosen against the planner chat's first check (the record in the trace plugin, then a gate): the watcher outside the process, which changes nothing in the run that fails (S183). The record was added afterwards, with the fix.

## Open points

- No build item is left (`docs/progress/items.json`: 111 passed). The next session is the chunk's close-out; `tools/make_prompt.py` made its prompt (session PL31, the MERGE block) for the planner chat to release.
- U108 stays a Confirm row; no Autodesk page says what Fusion's view does when Units or a scale changes.
- For the planner chat: the two hands-on goldens above; S183 to S186; M6; M-P's finding that the strip was already masked.
- A correction to this session's own mid-session note to Dwayne: p2c6's first run was summarised there as "62 matched"; the figure this report stands on is the second run's, 60 golden comparisons, 60 PASS.
- Carried: session marks make `tools/session_start.py` print STOP (Dwayne's to delete); the digest's first run after the merge; S66, S68, S153 open by timing, none seen in this session's runs.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy and the hand-off note's last context reading (record `83da6894107a`, S78): "full: 2805 passed in 1013.29 s", "full: goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared", "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (683, 20) before and (683, 20) after". The next prompt was made by `python tools/make_prompt.py` on `4513f97`, pushed, its run 814 (43559427503) green: "18 claims checked, 0 FAIL.", "make_prompt: written to C:/Users/dwayn/Documents/jjcad/docs/research/next-session-prompt.md (1110 words)"; it is the close-out's prompt (session PL31, with the MERGE block), for the planner chat to release. The report's copy is added at `docs/progress/reports/session-pl30-report.md` under a quick gate (docs only). The closing commit's own run, with the hosted ui job, is read by the next session.
