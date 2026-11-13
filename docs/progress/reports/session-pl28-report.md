# Build session PL28 report (chunk 6b, 2026-11-13)

Build session PL28, the twenty-eighth of chunk 6b, on `phase-2-chunk-6b` from PL27's closing commit `f764559`. Model: Fable 5.2 (`claude-fable-5-2`, the session's own model ID; decision 264, Dwayne's word in the planner chat's file). Step 0 placed item M-P. F21, F22 and M-O passed. F24, F25 and M-P are left: after M-O the context stood at 56 percent, and F24, a research-first product item, would not have fitted before decision 285's 77 percent line with its review and hands-on rounds. No merge. No compaction and no summary of the context.

Context readings (`mcp__ccd_session_mgmt__get_usage`, `percentUsed`): 22 at F21's first full gate; 30 at F22's start; 43 before F22's second hands-on runs; 52 before F22's review fix's full gate; 56 after M-O's commit; 59 at the hand-off. Decision 285 (c): no wait of over an hour passed in this session; the longest single wait was a full gate (about 22 minutes with its idle wait).

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, "Windows-11-10.0.26300-SP0", the origin on GitHub, the main checkout alone (`tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"), status clean, no stash. The `reviewer` subagent was offered. The prompt's last line reached the session.
- HEAD `f764559` level with origin, its subject "P2: chunk 6b session PL27 hand-off: ...", `git rev-parse HEAD^` the header's `64d7bf7`. HEAD's run 795 (43398930603), attempt 1, green: `python tools/run_count.py 43398930603`: "2722 passed (ui 710 in 1802.76 s, headless 2012 in 458.72 s)", written into STATUS.md's PL27 table.
- Install by `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.9 fps".
- Quick gate at setup: "quick: 13 passed in 9.92 s". No full gate at setup: `f764559` has its full gate on its tree but the report copy (PL27's report: "full: 2740 passed in 996.56 s") and its green run 795 with the ui job.

## Step 0

- The planner chat's file numbered no decision above 287, so none was recorded. Its one edit made: item M-P ("A whole-screen hands-on view masks the taskbar") placed after F25 in `docs/progress/items.json`, its SPEC section word for word. Commit `928e0f7`.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: item M-P placed, run 795's counts | `928e0f7` | quick: 13 passed in 9.72 s | 796 (43409867453), attempt 1, green, 2012 passed in 475.32 s, ui skipped |
| F21: an offset's badge clear of its dimension's text | `38a161f` | full: 2743 passed in 988.70 s; screen: 729 passed in 693.43 s | 797 (43413140199), attempt 1, green, 2014 passed in 396.24 s, ui skipped |
| F21 review: the curve's reach, Show Dimensions off, step 32, its golden | `a3c2cdf` | full: 2744 passed in 980.11 s | 798 (43422127559), attempt 1, green, 2015 passed in 455.37 s, ui skipped |
| F22: the Insert display fitted and drawn smooth, 14 goldens | `a3ece64` | full: 2753 passed in 984.48 s; screen: 735 passed in 704.65 s | 799 (43438912435), attempt 1, green, 2018 passed in 345.26 s, ui skipped |
| F22 review: the put-back tied to its design and a fit, every closing path | `ee031db` | full: 2760 passed in 990.62 s | 800 (43444926512), attempt 1, green, 2019 passed in 386.5 s, ui skipped |
| M-O: dimension texts by the app's own text | `d5562a9` | quick: 300 passed in 162.12 s; full: 2761 passed in 991.6 s | 801 (43465118069), attempt 1, green, 2020 passed in 462.08 s, ui skipped |

What each item is:

- **F21** (S172, S173; `items.py pass`: "F21 passed: 38a161f, a3c2cdf; full 2744 passed in 980.11 s"). Research first: a fetch reader read Autodesk's help SKT-OFFSET ("The offset geometry, offset distance dimensions, and offset constraints display in the canvas."; its only images two toolbar icons), the API's `OffsetConstraint` and `OffsetConstraint.dimension` pages and help SKT-CONSTRAINTS: none says or shows where the glyph stands beside the dimension, so the SPEC's fallback was built and Confirm row U54 amended. `badges.badge_rects` takes the dimensions' text rectangles; an offset's badge takes the nearest place along its curve clear of its own dimension's text, a quarter of a box at a time, no further than its curve's length reaches; the painter lays the offset texts out before the badges are drawn and the picker takes the same rectangles. Tests seen failing against a STUB: "the offset badge (572.0, 422.0, 588.0, 438.0) still lies under its dimension's text (565.0, 408.0, 595.0, 424.0)" (unit), "the offset badge at QRectF(326, 310, 16, 16) lies under its dimension's text at QRectF(328, 295, 12, 18)" (the window), "the badge left its line to clear the text", "the badge left its arc to clear the text", "with no text drawn the badge ... is not back on the dimension's line (x 334.0)".
- **F22** (S174, S175; "F22 passed: a3ece64, ee031db; full 2760 passed in 990.62 s"). The view is fitted to the shown drawing's box once, when it first shows, and again only when another file is chosen (`Scene.fit_box`); Cancel, Esc, the panel's close, another dialog and another tool put the view back; OK fits the design as before; Finish Sketch keeps the view it gives back. A shared `insert_display.Display` keeps each curve's own polyline for a far view and draws a curve large on the canvas in as many pieces as keep within a quarter pixel of it; curves are a `smooth` preview item drawn off the pixel grid. Found and fixed on the way: a second DXF was fitted on a half-changed display; a shown circle 50 px across looked sixteen-sided from the overlay's rounding ("stands 0.65 px off the true circle somewhere: a flat side" against the stub, 0.37 px built). Tests seen failing against a STUB: "the drawing takes 0.03 of the canvas (on it: True): the view was not fitted to it", "Cancel did not put the view back where it was", "the view moved when X Distance was typed", "its side stands 15 px inside (a many-sided circle)", "the old design's view was put back over the new design", "Finish Sketch's own view was overwritten when the dialog closed", "a view was put back though no fit was made", "the scale was read along the foreshortened axis alone". Confirm row U108 amended. A correction to `a3ece64`'s message, recorded in S175: the no-sketch fit test failed on the fit stub only; the other two fit tests failed on all three stubs.
- **M-O** (S176; "M-O passed: d5562a9; full 2761 passed in 991.6 s"). p2c4's run class no longer has its own `reads`; it inherits p2c3's (`views.label_verdict`), and p2c5's, p2c6's and p2c6b's classes inherit it in turn. Two readings outside `reads` take the same check (p2c4 step 9's ellipse dimensions, p2c5 step 7's driven dimension). Expectations the exact check proved wrong, corrected and named in the scripts: p2c4 step 4 "the app draws '90°' there, not '90'" and '60°'; p2c5 step 7 "the app draws 'Ø12' there, not '12'"; p2c6 step 8 "the app draws '3.5474' there, not '3.54'" (a side drawn by a click: now checked against its dimension box's own value). The unit test, seen failing before the change: "p2c4's run class has its own reads again".

`git grep -n --untracked STUB -- jjcad tests tools` was empty after each stub run.

## Real-input runs

- F21: p2c6b `--steps 32` (06:17), its nine checks ok ("the offset badge at [649, 434, 16, 16] stands clear of its dimension's text at [635, 419, 12, 18]"); p2c6b whole (06:23): 33 steps PASS, step 32 FAIL on its golden alone (118 px at the badge).
- F22: p2c6 whole (07:29 and, after the smooth-curve fix, 08:14) and p2c6b whole (08:40): every script check ok; 11 p2c6 views and 3 p2c6b views FAIL on their goldens alone; p2c6b step 33's new check: "its 60 x 40 mm box is 559 x 372 px on a canvas of 782 x 450 px, wholly on it: True".
- M-O: p2c4 whole (first run: step 4 FAIL on the two corrected expectations; 10:17: "Totals: 17 PASS, 0 FAIL, 22 NEEDS-HUMAN.", its Confirm rows by design, "Views: 106 PASS, 0 FAIL, 0 NEW-VIEW"); p2c5 whole (first run: step 7 FAIL on the corrected expectation; 10:35: 20 PASS, 0 FAIL, 0 NEEDS-HUMAN, 270 views PASS).
- The confirming runs for F21 and F22, after their goldens were promoted and their review fixes made: p2c6 whole (10:51: every view PASS, step 8 FAIL on M-O's exact check alone; 11:32 after its correction: 20 steps PASS) and p2c6b whole (11:17: 34 steps PASS, every view PASS).
- p2c1, p2c2 and p2c3 were not run: no change of this session reaches their steps (no offset with a dimension, no Insert, and their scripts untouched).
- No run was stopped by the input guard; no canvas-grab fault; every full gate "no trace written". F21's first full gate reported the real pointer moved during the run (another monitor); every test passed.

## Goldens promoted

- F21, `a3c2cdf`: 1 hands-on view, p2c6b.step_32_offset, read at full size and at 6 times beside the old golden. Cause: the offset badge now beside the 8, clear of the text.
- F22, `a3ece64`: 14 hands-on views, each read at full size. The display fitted and its curves smooth: p2c6 step_03_insert_dialog, step_10_dialog, step_19_units_in, step_20_svg_preview; p2c6b step_33_shown, step_33_moved, step_33_layer_out. Step 11's frame starting from the fitted view (6.99 px a millimetre): p2c6 step_11_preview, step_11_flipped, step_11_turned, step_11_y_dragged. The Y arrow's drag at that scale (Y Distance -5.719, the model's edges a pixel off, 3684 px): p2c6 step_11_inserted, step_12_export_dxf, step_12_export_svg.
- The 18 screen goldens pass unchanged. The replaced hands-on goldens are kept in `handson_golden/.replaced/` for the planner chat's check.

## Reviewer rounds (decision 138)

- F21: one round (S173): 0 blockers, 2 majors (step 32's words and checks; Show Dimensions off tested at the painter), both fixed in `a3c2cdf`; 5 notes: two taken, three answered.
- F22: one round (S175): 0 blockers, 2 majors (the view put back over another design; the other closing paths untested), both fixed in `ee031db`; 7 notes: five taken, two answered.
- M-O: no round (a test-only change).

## Session-settled entries

- S172 (F21: Autodesk's pages silent, the rule in pixels), S173 (F21's review), S174 (F22: the six calls), S175 (F22's review), S176 (M-O).

## Method changes

- None.

## Open points

- F24, F25 and M-P are left, in that order.
- A finding for Dwayne (`items.py finding`, F22): the view is fitted when the file is chosen and, by decision 283's words, not again; choosing Units in afterwards makes the drawing 25.4 times as large and it runs off the canvas (p2c6 step 19). Should a Units change fit the view again?
- A reading slip, corrected in session and recorded in S174: p2c6's first changed views were first read as the drawing hanging over the canvas's edge; a trace showed the fit right, and the refit written for it was taken out unbuilt.
- For the planner chat: 15 hands-on goldens promoted on purpose (1 and 14); S172 to S176; U54 and U108 amended.
- Decision 285 (c): no wait of over an hour passed in this session.
- Carried: session marks make `tools/session_start.py` print STOP (Dwayne's to delete); the digest's first run after the merge; S66, S68, S153 open by timing, none seen in this session's runs.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy and the hand-off note's last context reading (record `144afa0a6b0e`, S78): "full: 2761 passed in 992.08 s", "full: goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared", "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (683, 20) before and (683, 20) after". The next prompt was made by `python tools/make_prompt.py` on `d5562a9`, pushed, its run 801 (43465118069) green: "18 claims checked, 0 FAIL.", "written to C:/Users/dwayn/Documents/jjcad/docs/research/next-session-prompt.md (1063 words)". The closing commit's own run is read by the next session.
