# Build session PL18 report (chunk 6b, 2026-11-10)

Build session PL18, the eighteenth of chunk 6b, on `phase-2-chunk-6b` from PL17's closing commit `482f99c`. Model: Claude Fable 5.2 (`claude-fable-5-2`) at its default effort, as decision 264 sets for chunk 6b's build sessions (the session cannot read `/model` itself; the id is the one its own system prompt names). N22 built and handed off in progress, mid-item, at 69 percent of the session's context (decision 155); N23, N25, N26 and N27 not started.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `482f99c` level with origin, `HEAD^` = `a798870`; the reviewer agent offered; the prompt's last line received.
- PL17's closing run 725 (42766474709), attempt 1, green: `python tools/run_count.py 42766474709`: "2530 passed (headless 1897 in 316.41 s, ui 633 in 1264.54 s)".
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`, "Successfully installed jjcad-0.0.1". Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2".
- Quick gate at setup: "quick: 13 passed in 9.43 s". No full gate at setup: PL17's closing tree's full record `f76fa0a25e67` (2548 passed in 812.39 s) and its green run.

## Step 0

- `docs/research/planner-decisions.md` numbered decision 265: recorded verbatim in `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 265 stand.") with its edits: the SPEC's N21 section, the backlog's P30 status (`b0c578b`). STATUS.md's PL17 closing row filled.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decision 265, run 725's counts | `b0c578b` | quick: 13 passed in 9.32 s | 726 (42783848275), attempt 1, green, 1897 passed in 317.91 s, ui skipped |
| N22 (in progress): the toolbar panels, the overlay, the scripts, the 18 screen goldens | `515de4d` | quick: 2396 passed in 1188.58 s, no trace written | 727 (42802301348), attempt 1, green, 1897 passed in 378.78 s, ui skipped |
| Hand-off | this closing commit | full and screen on its tree (below) | read by the next session |

N22, what is built (`515de4d`; S117 to S120):

- The toolbar, plugin API 1.14 (`add_to_panel`'s `on_row`, `group_label`, `separator_before`): icons alone on a toolbar tab's row, each tooltip headed by the command's name; each panel's name with a down arrow opens a drop-down of all its tools; a family's variants are a submenu. Measured in the app's window at 1366 x 768: "sketch row 1257 inner PySide6.QtCore.QSize(883, 57) bar max 0", the panels' room 1155 px; the canvas "782 450" (782 x 423 before); the app bar "1338 39" (49 before).
- Autodesk's own words for the submenus, fetched on 2026-11-10: "Create > Rectangle > 2-Point Rectangle" (help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/SKT-CREATE-RECTANGLES.htm) and "Create > Arc > 3-Point Arc" (SKT-CREATE-ARCS.htm); "Create > Mirror" (SKT-CREATE-MIRROR.htm) is flat. No page fetched gives the drop-downs' order, the Select or Inspect panel's entries, or the narrow-window behaviour: Confirm row U102.
- The narrow window, measured: at a 1008 px window "shown [('create', 6), ('modify', 3), ('constraints', 10), ('insert', 0)]"; at 760 px (5, 3, 4); at 600 px (3, 2, 2); back at 1350 px (6, 3, 12).
- The overlay (decision 209, S118), the library measured first: "(0.0, 0.0) Convert (391, 224) camera (391.0, 225.0)", "axis rows drawn at column 241 : [224, 225]"; a line at "camera 156.995" drawn on rows 156 and 157 with `Convert` giving 155. `Scene.project`, `Scene.eye_ray`, `plane_to_screen` on the pixel corner.
- `p2c6.frame` (S119) and the hands-on scripts' way to a tool, p2c6b's step 26 (S120): written, not run by real input.

N22's new tests, each seen failing against a STUB (the stub runner's lines; `git grep -n --untracked STUB -- jjcad tests tools` empty after):

- "STUB 1: every panel item on the row": `test_the_sketch_row_is_fusions_default_icons_under_named_panels_and_fits_a_1366_screen` failed where it compares the row's icons with decision 263's lists, and `test_a_panels_name_opens_the_drop_down_of_all_its_tools_and_a_tool_run_from_it_lights_no_icon` where it asserts Ellipse has no icon on the row.
- "STUB 2: the row never hides an icon": the narrow-window test failed ("{'sketch.create': 6, 'sketch.modify': 3, 'sketch.constraints': 12, 'sketch.insert': 0}").
- "STUB 3: a panel's name keeps its hover": "the button is not left drawn hovered once its menu closed (0.82 of it in the hover grey)".
- "STUB 4: the overlay's places from V3d_View.Convert again": "the highlight is centred at 155.66 and the line it lies on at 157.00 (rows)".
- "STUB 5: pick_dropdown clicks for a variant the probe places in another family's group": "AssertionError: ['moveTo', 'click']".

Local runs that were not green, each traced before the commit (S118, S120):

- Whole UI suite, first run: "45 failed, 609 passed": 18 screen goldens (the canvas's size), 21 picks of a family's variant whose submenu never showed after a QTest click (they passed alone minutes later; cause not found; the tests use the arrow keys now), six tests on an edge the taller canvas moved.
- Quick gate, first run: "quick: FAILED (4 failed, 2066 passed in 790.86s (0:13:10); 1 failed, 303 passed in 359.87s (0:05:59)): no record written." The five: the panels' order in a unit test, three pixel reads after the tests' `at` was rounded, the edge polygon's first side under its own 0 degree dimension at 1024 x 728.
- The notch test's blank grab at 1024 x 728: "failed runs: 3 of 6" on N22's tree, "HEAD's code: failed runs 0 of 6" on `b0c578b` (the work stashed and restored); the grab held the frame before the adaptive grid took its spacing; with a third frame after the helper's zoom "failed runs: 0 of 10".

## Real-input runs

- None. No hands-on script has run since N22's change; the next session's `--all` run is the first.

## Goldens promoted

- The 18 of `tests/golden/screen` (`python tools/golden.py promote`), each read before and after on a side-by-side sheet, cause: the canvas 27 px taller (440 x 450 for 440 x 423 in the golden window), the scale that follows, the overlay on its curves (S118). `sketch_curves` promoted a second time after the tests' `at` changed its clicks by a pixel: the same shapes, the slot's badges in other free places.
- No hands-on golden.

## Reviewer rounds (decision 138)

- None: N22's one round is the next session's, on the diff `b0c578b..515de4d`.

## Session-settled entries

- S117: N22's toolbar panels as built, with three calls for the planner chat: icons alone on every toolbar tab; a family's variants a submenu (Autodesk's words) where decision 263 has a flat list; no Inspect or Select panel while neither has a tool.
- S118: the overlay's 2 px rooted in `V3d_View.Convert` and fixed in both directions; the tests corrected for it.
- S119: `p2c6.frame` reaches its aim.
- S120: the tests' and the scripts' way to a tool; the checks rewritten; the local failures traced; what is left of N22.

## Method changes

- None.

## Open points

- For the planner chat: S117's three calls above; Confirm row U102; the 18 screen goldens promoted.
- For the planner chat: its note on `step_18`'s 26 px status box is not checked (no real-input run this session).
- Open, cause not found: a QTest click on a family's entry opened no submenu for 21 picks in one whole UI run (S120).
- For Dwayne: Google Drive's "Folder location changed" window needs answering, or Drive quiet, before the next session's real-input runs (S112).
- Carried: the digest after the merge; Pillow's rollback tag on this PC only (S103); S66; S68; S116.

## Hand-off gate

`python tools/gate.py screen` on the closing commit's tree but its report copy: "screen: 655 passed in 627.02 s", goldens 18 compared, "screen: no trace written", "screen: the real pointer at (485, 270) before and (485, 270) after".

`python tools/gate.py full` on the same tree (record `52deb788318e`, S78): "full: 2552 passed in 858.0 s", goldens 18 compared, "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (485, 270) before and (485, 270) after". The report copy is then added under a quick gate (S78). The closing commit's own run is read by the next session.

The next prompt: `python tools/make_prompt.py` on `515de4d`, run 727 green: "18 claims checked, 0 FAIL."; it lists N22 first, in progress, then N23, N25, N26, N27.
