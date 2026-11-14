# User manual, part A: Beginner

**Who this is for:** Dwayne at the keyboard, the first times he uses JJ CAD: starting it, moving the view, drawing a first sketch, saving and opening.
**Read this when:** you want to do something in the app and have not done it before; or you are writing a hands-on checklist and want the proven step sequences.

Back to [INDEX.md](INDEX.md). Related: [06-user-manual-b.md](06-user-manual-b.md) (Intermediate: constraints, dimensions, parameters, every sketch tool, the command line), [02-ui-map.md](02-ui-map.md) (every control, in screen order), [03-command-reference-a.md](03-command-reference-a.md) and [03-command-reference-b.md](03-command-reference-b.md) (what each command does), [10-glossary.md](10-glossary.md) (the words).

How this manual is written: every task is numbered steps that name the exact control and its key, say what the screen shows after each step, and end with the common mistake and the evidence. The evidence is a test that drives the real window (`tests/ui/...`) or a step of an automated hands-on check whose report lives on Dwayne's PC only (`handson_out/<chunk>/REPORT.md`, not in git, cited by its path and run date). Every task here is **BUILT**; the Fusion side carries **FUSION-REFERENCE §n** where `docs/research/fusion-sketcher-reference.md` documents it and **UNCONFIRMED** where it does not (the Phase 1 shell is outside that document). Code is cited by file and line, read at `phase-2-chunk-6b @ a6bc382` (2026-11-14). Features not built yet appear only in a "Coming in Phase N" box; nothing in such a box can be used today.

Words explained the first time they appear: *sketch*, *plane*, *constraint*, *degrees of freedom*, *badge*, *hollow dot*, *padlock*, *dock*. The glossary has them all.

## 1. What JJ CAD is today

JJ CAD is a Windows desktop CAD program laid out after Fusion 360, built in phases (`ROADMAP.md`). As of Phase 2 chunk 6 it has the Fusion-style shell (toolbar tabs, Browser, 3D canvas, dialogs panel, timeline) and a 2D **sketcher**: you draw lines, arcs, circles and the other shapes on a flat **plane**, hold them with **constraints** (rules such as "these two points are joined" or "this line is horizontal") and **dimensions** (sizes), change what you drew with the modify tools (fillet, trim, extend, break, offset, scale, move and copy, mirror, patterns; part B sections 7.11 to 7.18), bring drawings in from DXF and SVG files and write a sketch out as DXF or SVG (section 8.5; part B section 12), show the design's lengths in millimetres, centimetres, metres, inches or feet (part B section 12.1), and save the result in a `.jjcad` file. A sketch cannot be turned into a solid yet.

> **Coming in Phase N.** Turning a sketch into a solid (Extrude, Revolve and the other solid tools) is Phase 4; leather patterns are Phase 3; drawings Phase 8; CAM Phase 9; the rest of the Preferences dialog (backlog A1; its Default Units page is built, part B section 12.1) and an add-on manager Phase 14 (`ROADMAP.md`). The two solid features that exist today, Box and Fillet, build the sample part and have no button (**PLANNED: Phase 4**, [03-command-reference-a.md](03-command-reference-a.md) section 3).

## 2. Starting the app

### 2.1 Start with the sample part

The app runs from its source folder inside its own Python environment; nothing is installed in Windows (packaging is **PLANNED: Phase 14**, [01-architecture.md](01-architecture.md) section 14).

1. Open a PowerShell terminal in `C:\Users\dwayn\Documents\jjcad` (in VS Code: Terminal > New Terminal). The prompt shows that folder.
2. Type `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and press Enter. Nothing is printed. (This allows the next script to run, in this terminal only.)
3. Type `.venv\Scripts\Activate.ps1` and press Enter. The prompt now starts with `(.venv)`.
4. Type `python -m jjcad --sample` and press Enter. After a few seconds the JJ CAD window opens, titled **Untitled - JJ CAD 0.0.1**, dark, with a grey box in the middle of the 3D view: the sample part, a 40 x 20 x 10 mm box with one 2 mm rounded edge (`jjcad/core/sample.py:20-22`). The terminal stays busy until the window closes.

What the window shows (section 3 names every part): the application bar across the top with the **File**, **Edit**, **View** and **Help** buttons and, last at the right end, the profile button (a person in a circle); the **DESIGN** workspace button and the toolbar tabs **Solid**, Surface, Mesh, Sheet Metal, Utilities, the Solid tab open with **Create Sketch** and **Change Parameters**; the **Browser** tree on the left (Untitled > Document Settings > Units: mm, whose button for changing the unit shows when the pointer is over it, part B section 12.1; Origin > XY, XZ, YZ plane; Bodies (1) > Body1; Sketches (0)); the box in the canvas with the **ViewCube** at the top right and the **navigation bar** at the bottom centre; the **Command** panel on the right reading "No active command"; the **Timeline** at the bottom with two markers (Box1, Fillet1); the status bar reading `JJ CAD 0.0.1` at the left and the graphics renderer's name at the right (it should read NVIDIA on this PC: `docs/status/phase-1.md` says how to force it).

Common mistakes: running `python -m jjcad` before step 3, so Windows' own Python is used and reports `No module named jjcad`: the prompt must show `(.venv)`. Skipping step 2, so step 3 is refused ("running scripts is disabled"): the policy line lasts for that terminal only, so it is needed in every new terminal. Starting from another folder: step 3's path is relative to the repo root.

Evidence: `tests/ui/test_viewer.py::test_sample_document_shows_one_body_with_the_fillet` (line 67) and `::test_canvas_shows_renderer_and_logs_it` (line 44); the launch path is `jjcad/ui/app.py:62-95`; every hands-on report starts the app this way (`handson_out/p2c1/REPORT.md`, 2026-10-17, head). The app launches with zero Qt warnings (`.claude/rules/ui-and-tests.md`; [09-testing-and-verification.md](09-testing-and-verification.md) section 4). **BUILT**; **UNCONFIRMED** (outside the sketcher reference).

### 2.2 Other ways to start

| Command (after steps 1 to 3) | Opens |
|---|---|
| `python -m jjcad` | an empty document, Untitled, with no body: the Timeline reads "Empty history" and the Browser's Bodies (0) |
| `python -m jjcad --sample` | the sample part, as above |
| `python -m jjcad C:\path\to\file.jjcad` | that project |
| `python -m jjcad C:\path\to\file.step` | that STEP file, for viewing only (section 8.4) |
| `python -m jjcad C:\path\to\file.dxf` (or a `.svg`) | that drawing, as a new untitled document with one sketch on XY (section 8.5) |

A file that cannot be opened shows a box titled "Cannot open file" with the path and the reason, and the app stays up with an empty document (`jjcad/ui/app.py:42-59`); a DXF or SVG that cannot be read shows "Cannot open DXF file" or "Cannot open SVG file" instead (section 8.5), the launch path handing it to the opener File > Open uses (`app.py:47-52`; `docs/status/phase-2-chunk-6-decisions.md`, S129 note 8). Evidence: `jjcad/ui/app.py:67-72, 91-92`; `tests/ui/test_relaunch.py` runs the real launch path. **BUILT**.

### 2.3 Close the app

1. Click the window's **X** (top right), or press Alt+F4.
2. If the document has unsaved changes a box asks "Save changes to Untitled?" with **Save**, **Don't Save** and **Cancel** (section 8.2). Otherwise the window closes and the terminal's prompt returns.

The window's size and place, and where every panel sits, are saved as you go and restored at the next start (`jjcad/ui/layout_store.py:1-23`; [02-ui-map.md](02-ui-map.md) section 0). Evidence: `tests/ui/test_unsaved.py::test_close_window_prompt_buttons` (line 85); `tests/ui/test_layout.py::test_layout_comes_back_after_close_and_relaunch_and_reset_returns_to_default` (line 110). **BUILT**.

## 3. Finding your way round the window

The window is one piece, with these parts from top to bottom ([02-ui-map.md](02-ui-map.md) sections 0 to 8 have every control with its code):

| Part | Where | What it is for |
|---|---|---|
| Application bar | the strip across the top | **File** (New, Open, Save with Save As under its arrow, then **Export DXF** and **Export SVG**, part B sections 12.4 and 12.5), **Edit** (Undo, Redo), the document's name in the middle (a `*` after it means unsaved changes), **View** (show or hide panels, reset the layout), **Help** (the keyboard-shortcut list) and the profile button (a person in a circle; its menu holds **Preferences**, part B section 12.1) at the right |
| Workspace button | **DESIGN**, left of the tabs | the kind of work; only Design is available today, the others are greyed "not available yet" |
| Toolbar | the row of tabs and their buttons | the tools, grouped in *panels*: the row shows icons alone, and under them each panel's name in capitals with a down arrow (CREATE, MODIFY, CONSTRAINTS); click a name for the drop-down of every tool of that panel, a family of related tools (Rectangle, Circle, Arc) a submenu in it (part B section 7) |
| Browser | the tree on the left | what the document holds: its units (the pointer over **Units** shows the Change Active Units button), the three origin planes, the bodies, the sketches (right-click one for Edit Sketch, Show Dimensions and Export DXF) |
| Canvas | the 3D view in the middle | the model and the sketches; you pick, draw and navigate here |
| ViewCube | top right of the canvas | click a face, edge or corner to turn the view there |
| Navigation bar | the rounded strip at the bottom centre of the canvas | Orbit, Pan, Zoom, Fit, Home, Standard views, Grids and Snaps (Grid Settings, part B section 9) |
| Command panel | the right column | a command's dialog while one is open (Text, the modify tools' dialogs, Insert DXF and Insert SVG, Export DXF and Export SVG, Change Active Units, the shortcut list); "No command dialog" while a sketch tool without a dialog runs, "No active command" otherwise |
| Sketch Palette | the right column, while a sketch is open | the sketch's options (Linetype, Look At, the Show check boxes) and the running tool's variants |
| Timeline | the strip at the bottom | one marker per feature in the order they were made; the play buttons are disabled until Phase 4 |
| Status bar | the bottom edge | messages at the left; at the right the selection ("1 Face selected"), the renderer and, while a sketch is open, the sketch's state at the far right |

The Browser, the Command panel, the Sketch Palette, the command line and the Timeline are **docks** (Change Parameters is a dialog of its own since chunk 6b item F10): panels with a title bar that can be dragged to the other side, floated or hidden with their **x**. A hidden dock comes back from the **View** menu; **View > Reset layout** puts everything back where it starts and says "Layout reset to the default" in the status bar (`jjcad/plugins/shell/layout_commands.py`; `jjcad/ui/main_window.py:1288`).

### 3.1 Hide a panel and bring it back

1. Click the **x** at the right end of the Browser's title bar: the Browser disappears and the canvas widens; the status bar reads "Browser hidden. Show it again from the View menu." for a few seconds.
2. Click **View** (application bar, right end): a menu lists Browser, Command panel, Sketch Palette, Command line, Frame rate and Reset layout; the shown panels carry a tick as their icon.
3. Click **Browser**: it is back, with its tick.
4. Drag any panel by its title bar to the other side of the window and drop it: it docks there. Click **View > Reset layout**: everything returns to the default.

Common mistake: closing **Change Parameters** with its x and looking for it in the View menu; it has no View entry and comes back from its own button, **Change Parameters** on the Solid tab's Modify panel or, in a sketch, in the **MODIFY** drop-down. Since chunk 6b item F10 it is a dialog of its own over the canvas (decision 230; `jjcad/plugins/sketch/parameters_panel.py:1-8`), closed by OK, Esc or its close button, and closing it shows no message about hiding (`tests/ui/sketch/test_sketch_chunk5_wording.py:23`; until F10 it was a dock whose status message read "Change Parameters hidden. Its toolbar button shows it again.").

Evidence: `tests/ui/test_menu_ticks.py::test_view_menu_shows_a_tick_for_shown_panels_and_none_for_hidden` (line 88); `tests/ui/test_layout.py` (lines 110-302); `handson_out/p2c4/REPORT.md` step 14 (the View menu's tick, 2026-10-22). **BUILT**; **UNCONFIRMED** (Fusion's panel handling is outside the reference; Reset layout matches Fusion's Reset to Default Layout, [03-command-reference-a.md](03-command-reference-a.md) section 1).

## 4. Navigating the view

### 4.1 Pan, orbit and zoom with the mouse

The mouse mapping is Fusion's (`jjcad/ui/viewer/widget.py:16-18`):

1. **Hold the middle button (press the wheel down) and drag**: the model slides with the cursor (*pan*).
2. **Hold Shift, hold the middle button and drag**: the model turns (*orbit*).
3. **Roll the wheel**: zoom in and out about the cursor, so put the cursor on what you want to look at first.

Common mistake: dragging with the **left** button to orbit: that draws a selection box instead (section 5). The left button navigates only with a mode armed (4.2).

Evidence: `tests/ui/test_viewer.py::test_middle_drag_pans` (line 128), `::test_shift_middle_drag_orbits` (146), `::test_wheel_zooms_about_the_cursor` (167); `handson_out/p2c1/REPORT.md` step 8 (Shift + middle drag, 2026-10-17); `handson_out/chunk5/REPORT.md` step 3 (the wheel, 2026-10-17). **BUILT**; **FUSION-REFERENCE §11** (the mouse mapping).

### 4.2 The navigation bar: modes, Fit, Home, the standard views

The strip at the bottom centre of the canvas holds, left to right, **Orbit**, **Pan**, **Zoom**, **Fit**, **Home**, a cube button **Standard views** and a grid button **Grids and Snaps** (`jjcad/plugins/viewer/navbar.py:19-22, 50-78`).

1. Click **Orbit** (or press **F4**): the button draws pressed; now a **left** drag on the canvas orbits. **Pan** (F2) and **Zoom** (F3) work the same way. Press **Esc** to leave the mode: the button is released (`jjcad/plugins/viewer/__init__.py:59-68, 181-186`).
2. Click **Fit** (or press **F6**): the model fills the view.
3. Click **Home**: the view returns to the isometric home view (the one the app starts with). In an empty design, and in every new design (**Ctrl+N**), that is the launch view: the isometric corner with the origin in the middle of the canvas above the navigation bar, at the launch scale, the same at every press whatever the zoom and pan before (chunk 6b items F12 and N24). **Fit** with nothing to frame leaves the view as it is.
4. Click the cube button **Standard views**: a menu lists Top, Bottom, Front, Back, Left, Right, Isometric. Click **Top**: the view looks straight down. The same views have keys: **Ctrl+1** Front, **Ctrl+2** Back, **Ctrl+3** Left, **Ctrl+4** Right, **Ctrl+5** Top, **Ctrl+6** Bottom, **Ctrl+7** Isometric (`jjcad/plugins/viewer/__init__.py:30-42`).
5. Click the grid button **Grids and Snaps**: its menu holds **Grid Settings**, which sets the sketch grid to Adaptive or Fixed spacing ([06-user-manual-b.md](06-user-manual-b.md) section 9).

Common mistake: forgetting an armed mode, so the next left click orbits instead of selecting: press Esc first (Esc disarms a mode before it does anything else).

Evidence: `tests/ui/test_viewer.py::test_navbar_arms_modes_and_escape_clears` (line 184), `::test_left_drag_performs_the_armed_mode` (202), `::test_fit_frames_the_model` (105), `::test_standard_view_commands_set_the_camera` (87), `::test_navbar_view_menu_lists_standard_views` (220); `tests/ui/test_shortcuts.py::test_view_keys_fit_arm_modes_and_set_standard_views` (line 87); `handson_out/chunk5/REPORT.md` steps 3 (Fit), 5 (Ctrl+7), 7 (Top and Front), 9 (Ctrl+5); `tests/ui/sketch/test_chunk6b_empty_home.py::test_home_in_an_empty_design_returns_to_the_launch_view_each_time` (line 115), `::test_a_new_design_opens_on_the_launch_view` (134) and `handson_out/p2c6b/REPORT.md` step 19 (an empty design's Home, a new design); `tests/ui/sketch/test_chunk6b_grid_settings.py` and `handson_out/p2c6b/REPORT.md` step 24 (Grids and Snaps). **BUILT**; an empty design's home view is U95 (**UNCONFIRMED**; backlog P28, built); **UNCONFIRMED** (F2/F3/F4 are Fusion's Inventor key preset, Ctrl+1 to 7 SolidWorks' keys; [08-fusion-parity.md](08-fusion-parity.md)).

### 4.3 The ViewCube

1. Click the **TOP** face of the ViewCube (top right of the canvas): the view turns to look straight down over about half a second. Click a corner of the cube: an isometric view from that corner.

Evidence: `tests/ui/test_viewer.py::test_viewcube_is_drawn_top_right_and_click_changes_the_view` (line 243); `jjcad/plugins/viewer/viewcube.py:15-42`. **BUILT**; **UNCONFIRMED** (outside the reference).

### 4.4 Look straight at a face

1. Click the top face of the box: it turns blue and the status bar's right side reads "1 Face selected".
2. **Right-click** on the canvas: a ring of eight commands opens round the cursor (the *marking menu*, section 6). **Look At** sits at the lower right.
3. Click **Look At**: the view turns square on to that face, centred, at the same zoom; the status bar reads "Looking at the selected face".

Common mistake: Look At with nothing, or a curved face, selected: the item is drawn grey and clicking it only puts "Look At needs one flat face selected" in the status bar.

Evidence: `tests/ui/test_marking_menu.py::test_look_at_faces_the_selected_flat_face_square_on_without_changing_the_zoom` (line 214); `handson_out/chunk5/REPORT.md` step 4 ("same zoom" confirmed by Dwayne by hand, `docs/status/phase-1.md`, Phase 1 chunk 5). **BUILT**; **UNCONFIRMED (U33)** as a ring item.

## 5. Selecting things in the model

Outside a sketch a click picks a face, an edge or a corner of a body (`jjcad/ui/viewer/widget.py:17-25`):

1. **Click** the top face of the box: it turns blue; the status bar reads "1 Face selected".
2. **Ctrl + click** an edge: it is added, "2 objects selected" (a face and an edge are two types). **Ctrl + click** the face again: it is removed.
3. **Click empty canvas**, or press **Esc**: everything is deselected and the label clears.
4. **Drag a box from left to right** round the whole part with the left button: a solid blue rectangle follows the cursor, and on release everything wholly inside it is selected: "32 objects selected" for the sample box (10 vertices, 15 edges and 7 faces). **Drag from right to left** across part of it: a dashed rectangle, and everything the box *touches* is selected. **Ctrl** while dragging adds to the selection.
5. Click **Body1** in the Browser: the whole body is selected in the view, and the other way round.

Common mistake: a tiny drag while clicking: a move of 3 px or less is still a click (`CLICK_SLOP`), a longer one is a box.

Evidence: `tests/ui/test_selection.py::test_click_selects_a_face_and_highlights_it` (line 78), `::test_ctrl_click_adds_and_removes` (172), `::test_click_on_empty_space_and_escape_clear` (189), `::test_browser_body_selection_highlights_the_body_in_the_view` (217); `tests/ui/test_box_selection.py::test_left_to_right_box_around_the_whole_part_selects_everything_inside` (line 104), `::test_right_to_left_drag_is_a_crossing_selection_with_a_dashed_frame` (148), `::test_ctrl_drag_adds_and_an_empty_box_clears` (160); `handson_out/chunk5/REPORT.md` steps 9 and 10. **BUILT**; **UNCONFIRMED** (Phase 1 selection rules).

## 6. Three ways to reach a command: the right-click ring, the S search, the shortcut list

### 6.1 The marking menu (right-click)

1. **Right-click** on empty canvas: eight commands appear in a ring round the cursor: **Repeat Last** at the top, **Fit** top right, **Redo** right, **Look At** bottom right, **Delete** bottom, **Isolate** bottom left, **Undo** left, **Home** top left. Items that cannot run now are grey; clicking one puts the reason in the status bar and keeps the ring open.
2. Click **Fit**: the part is framed and the ring closes. Right-click again: the top item now reads **Repeat Fit**.
3. Press **Esc**, or click outside the ring: it closes and nothing runs.
4. The quick way: **press the right button, drag towards an item and release** (a *gesture*): the item in that direction runs, with no second click. Try it towards the top right: Fit.

Inside a sketch the ring changes (section 7.2 and [06-user-manual-b.md](06-user-manual-b.md)).

Evidence: `tests/ui/test_marking_menu.py` (lines 98-331); `handson_out/chunk5/REPORT.md` steps 1 to 3, 5 and 6. **BUILT**; **FUSION-REFERENCE §12** for the ring with Repeat at the top, Undo left and Redo right; the other placements **UNCONFIRMED (U33)**.

### 6.2 The S search

1. With the cursor over the canvas press **S**: a search box opens beside the cursor with the keyboard in it.
2. Type `top`: the list filters to the matching commands, the top one highlighted. Press **Enter**: the Top view.
3. Press **S**, type `fr`, press the **Down** arrow, then **Enter**: the Front view. **Esc** closes the box.

Common mistake: pressing S while the keyboard is in a text field (the command line, a dialog's field): that types an s. Click the canvas first.

Evidence: `tests/ui/test_command_search.py` (lines 46-168); `handson_out/chunk5/REPORT.md` steps 7 and 8. **BUILT**; **FUSION-REFERENCE §11** (Fusion's S shortcuts toolbox).

### 6.3 The keyboard-shortcut list

1. Press **Ctrl+/**, or click the keyboard button **Help** at the right end of the application bar: the Command panel shows every command that has a key, grouped by category, with a filter field above the list.
2. Type `view` in the filter: only the view commands stay. Click the panel's **x** (Cancel) to close it.

Evidence: `tests/ui/test_shortcuts.py::test_shortcut_list_opens_from_key_and_help_button_and_matches_the_registry` (line 182); `jjcad/plugins/shell/shortcut_list.py:19-70`. **BUILT**; **UNCONFIRMED** (a JJ CAD list; [03-command-reference-a.md](03-command-reference-a.md) section 1).

## 7. Your first sketch

A **sketch** is a flat drawing on a **plane** (one of the three origin planes XY, XZ, YZ, or a flat face of a body). Everything you draw in it is held by **constraints**: rules the sketch keeps true when something moves ("these two ends are joined", "this line is horizontal"). What is not yet held can still move; the status bar counts those freedoms as **degrees of freedom**. This section follows the chunk 1 hands-on checklist, which the automated check performed with real mouse and keyboard input (`docs/status/phase-2-chunk-1.md`, "Phase 2 chunk 1 hands-on checklist"; `handson_out/p2c1/REPORT.md`, 2026-10-17); the tests are in `tests/ui/sketch/test_sketch_chunk1.py`.

### 7.1 Create the sketch and pick its plane

1. Start with the sample part (section 2.1). Click **Create Sketch** (Solid tab, Create panel, the first button). Three translucent squares appear at the origin (one per origin plane) and the status bar reads "Select a plane for the sketch: an origin plane or a flat face" (`jjcad/plugins/sketch/controller.py:49, 553-562`).
2. Click the **XY** square (the flat one, lying in the box's base); a click on the **XY plane** row under the Browser's **Origin** does the same while Create Sketch waits for its plane (chunk 6b item N27). The screen changes all at once: the view turns to look straight down at the plane (the option *Auto look at sketch* is on by default); the toolbar shows the **Sketch** tab alone, with **Finish Sketch** at its right end in the accent blue; a grid covers the plane with its two axes brighter, and the ViewCube shows its **TOP** face; the **Sketch Palette** appears in the right column; the Browser's Sketches folder reads **Sketches (1)** with **Sketch1** in it; the Timeline gets a Sketch1 marker; the status bar's right end reads **Sketch1: Fully constrained** (an empty sketch counts as fully constrained). While you edit it, the sketch is drawn on top of the body.

Common mistakes: clicking the rounded (fillet) face of the box instead of a square: the status bar says "That is not a flat face. Pick one of the origin planes or a flat face of a body" and keeps asking. Clicking the box's flat top face: that is allowed and makes the sketch on that face, which is fine too. Pressing a tool key (L, R or C) *before* Create Sketch: that starts Create Sketch for you, with the tool ready once the plane is picked (`jjcad/plugins/sketch/__init__.py:138-147`).

Evidence: `test_create_sketch_plane_pick_camera_and_sketch_tab` (line 72), `test_tool_key_outside_a_sketch_starts_create_sketch_then_the_tool` (114); `handson_out/p2c1/REPORT.md` step 1; `tests/ui/sketch/test_chunk6b_browser_plane.py::test_a_click_on_an_origin_planes_browser_row_while_create_sketch_waits_makes_the_sketch_on_it` (line 47) and `handson_out/p2c6b/REPORT.md` step 30 (the plane picked in the Browser: backlog P34, built; U105, **UNCONFIRMED**). **BUILT**; **FUSION-REFERENCE §1**; the camera turn and its restore on Finish are U1 (**UNCONFIRMED**, accepted 2026-10-17).

### 7.2 Draw lines

1. Press **L** (or click **Line**, Sketch tab, Create panel). The Line button draws highlighted while the tool runs.
2. Click four points making a zigzag, away from the axes. After the first click a thin rubber-band line follows the cursor, with two small text boxes beside it, **Length** and **Angle** (the *value boxes*; typing into them is in [06-user-manual-b.md](06-user-manual-b.md) section 5; for now ignore them). Each click places a corner; the lines are drawn in the sketch's blue.
3. Press **Esc**: the rubber band disappears, the three lines stay, the Line button is no longer highlighted. The status bar reads **Sketch1: 8 degrees of freedom**: each of the four corners can still move in two directions. The two ends of the chain carry a **hollow dot**, a small ring that marks a *free end*, an endpoint joined to nothing; the two inner corners show no dot, because each joins two lines (a *coincident* constraint, written for you, with no badge).
4. Press **L** again, click three points and then click the **first point** again: the chain closes into a triangle and the tool is still running (its button highlighted). Click two more points, then **double-click** on the second: a separate segment, the chain ended, the tool still running. Press **Esc**.
5. Press **L**, click one point, then **press** on a second point and **drag** away before releasing: the segment turns into an arc that leaves the line smoothly (a *tangent arc*), with a green check mark at its end. Press **Esc**.

The four ways a chain ends: a click on its first point closes it; a click on any existing point ends it there; the green check at the current end, or a double-click, ends it and keeps Line; Esc leaves the tool and drops the rubber-band segment (`jjcad/plugins/sketch/tools.py:25-35`).

Common mistakes: a small wobble while clicking never leaves a stray segment (a move of 3 px or less is a click), but a longer press-drag makes a tangent arc, as in step 5. Expecting Esc to leave the sketch: inside a sketch Esc only ends the tool, then clears the selection; the sketch stays open until Finish Sketch.

Evidence: `test_three_lines_then_escape_leaves_the_lines_and_ends_the_tool` (line 130), `test_chain_closed_on_its_start_ends_with_a_coincident_and_keeps_the_tool` (151), `test_double_click_ends_a_chain_and_the_next_click_starts_a_new_one` (165), `test_press_drag_from_the_last_endpoint_draws_a_tangent_arc` (182), `test_a_small_wobble_during_a_click_draws_no_segment` (208), `test_free_endpoints_are_hollow_dots_and_joints_are_not` (306); `handson_out/p2c1/REPORT.md` steps 2 to 4. **BUILT**; **FUSION-REFERENCE §5.1, §14.3**; the tangent constraint on the drag arc is U12 (**UNCONFIRMED**, accepted).

### 7.3 Draw a rectangle and circles

1. Press **R** (or click **2-Point Rectangle**). **Press** at one corner, **drag** to the opposite corner, **release**: a rectangle with horizontal and vertical sides. Beside its sides sit four small grey pictograms, the **badges**: each shows a constraint the side carries (two Horizontal, two Vertical); the corners show none. The degrees-of-freedom count rises by 4. (Two clicks instead of a press-drag work too.)
2. Press **C** (or click **Center Diameter Circle**). Click a centre, then click a point on the circle's edge: a circle. Click another centre and edge point: a second circle; the tool repeats until **Esc**.
3. Press **Esc**.

Common mistake: with the rectangle, clicking the first corner and *then* pressing and dragging elsewhere: the first click already set the corner, so the drag's start is ignored and its end is the second corner. Either two clicks or one press-drag.

Evidence: `test_rectangle_by_press_drag_has_horizontal_and_vertical_sides_and_the_dof_label_matches` (line 229), `test_circle_by_two_clicks_and_the_tool_repeats` (252); `handson_out/p2c1/REPORT.md` step 5. **BUILT**; **FUSION-REFERENCE §5.2, §5.3**; the rectangle's constraint set is U13 (**UNCONFIRMED**, accepted).

### 7.4 Undo, redo, delete

1. Press **Ctrl+Z** twice: the second circle, then the first, disappear. Press **Ctrl+Y**: one comes back. Each placed shape is one undo step; the Edit panel's Undo and Redo buttons do the same and their tooltips name the step ("Undo Add Line"). An undo that takes away something selected takes it out of the selection too: its label at the status bar's right goes, and a redo brings the thing back unselected (chunk 6b item F5).
2. Click a line: it turns a brighter, thicker blue (selected) and the status bar's right side names it. Press **Del**: it is gone and the degrees-of-freedom count drops.
3. Press **Esc** to clear a selection.

Common mistakes: Ctrl+Z with nothing left to undo only says "Nothing to undo" in the status bar. Del on an endpoint alone (a hollow dot clicked by itself) is refused: "A line's end or a circle's centre cannot be deleted on its own; delete the line or circle" (`jjcad/plugins/shell/file_commands.py:298`).

Evidence: `test_undo_removes_the_last_line_and_redo_brings_it_back` (line 326), `test_click_selects_an_entity_and_delete_removes_it` (344); `handson_out/p2c1/REPORT.md` steps 6 and 10; `tests/ui/sketch/test_chunk6b_selection.py::test_an_undo_that_takes_the_selected_sketch_away_takes_its_label` (line 69) and `handson_out/p2c6b/REPORT.md` step 11 (the selection after an undo). **BUILT**; **FUSION-REFERENCE §11** (Ctrl+Z, Ctrl+Y, Del); one step per action is U11 (**UNCONFIRMED**, accepted); the selection after a step takes its element away is U90 (**UNCONFIRMED**).

### 7.5 Cancel a tool from the right-click ring

1. Press **L**, click one point, then **right-click**: the ring's left item reads **Cancel** and its right item **OK** while a tool runs. Click **Cancel**: the rubber-band line is dropped; what was drawn before stays.
2. **Right-click** again with no tool running: the top item reads **Repeat Line**, the bottom one **Finish Sketch**, and **Delete** sits in the list under the ring. Press **Esc** to close it.

Evidence: `test_marking_menu_in_a_sketch_and_during_a_tool` (line 367); `handson_out/p2c1/REPORT.md` step 7. **BUILT**; **FUSION-REFERENCE §12** (Cancel and OK while a command runs); the ring's exact items are U33 (**UNCONFIRMED**, accepted).

### 7.6 Finish the sketch, and edit it again

1. Click **Finish Sketch** (the blue button at the right end of the Sketch tab), or right-click and click the bottom item **Finish Sketch**. The Sketch tab is replaced by the Solid tab, the camera returns to where it was before the sketch, the Sketch Palette hides, and the drawing stays visible on the box, now drawn among the bodies rather than on top of them.
2. Hold **Shift** and drag with the **middle** button: the sketch turns with the model, in perspective.
3. In the Browser, look at **Sketches (1) > Sketch1**: its icon is a quarter circle, meaning the sketch still has freedom; a **padlock** icon would mean it is fully constrained (nothing in it can move). The row's tooltip says how many degrees of freedom it has.
4. **Double-click** the Sketch1 marker in the Timeline (or double-click the Sketch1 row in the Browser, or right-click either and choose **Edit Sketch**): the Sketch tab returns and the camera looks at the plane again. Click a line, press **Del**, click **Finish Sketch**.
5. Click **Create Sketch**, click the **XY** square, and click **Finish Sketch** at once: an empty sketch, Sketch2, is kept in the Timeline and the Browser, with the padlock (an empty sketch counts as fully constrained).

Common mistake: pressing Esc to leave the sketch (it never does); Finish Sketch is the only way out, apart from undoing the sketch's creation, which closes it with a status message.

Evidence: `test_finish_restores_the_camera_when_auto_look_at_is_on_and_not_when_off` (line 397), `test_sketch_is_still_drawn_after_orbiting_with_shift_middle_drag` (433), `test_finish_on_an_empty_sketch_keeps_the_feature` (452), `test_edit_sketch_from_the_browser_and_the_timeline` (503), `test_undoing_the_sketch_itself_closes_the_sketch` (591); `handson_out/p2c1/REPORT.md` steps 8 and 10; the Browser's icons and menu `jjcad/plugins/shell/browser.py:125-131, 204-235`. **BUILT**; **FUSION-REFERENCE §1, §3** (the padlock); the double-click and the Sketches folder name are U2, the kept empty sketch U5 (**UNCONFIRMED**, accepted).

> **Coming in Phase N.** Nothing turns the sketch into a solid yet: Extrude and the other solid tools are Phase 4 (`ROADMAP.md`), and the E key Fusion uses for it is backlog F4 (`docs/research/fusion-parity-backlog.md`).

## 8. Save, open, new

### 8.1 Save, and Save As

1. Press **Ctrl+S** (or click **Save**, the third File button). For a document that has never been saved a Windows dialog titled **Save project as** opens, filtered to `JJ CAD project (*.jjcad)`. Type a name and click Save: the `.jjcad` ending is added if you left it out, the window title and the name in the application bar lose their `*`, and the status bar reads "Saved name.jjcad" for four seconds.
2. Make a change and press **Ctrl+S** again: it saves in place, with no dialog.
3. To save a copy under another name: click the small **arrow** beside the Save button and choose **Save As** (or press **Ctrl+Shift+S**): the dialog again, and the document switches to the new file.

Common mistake: looking for Save As as a button of its own: it lives under the Save button's arrow, as in Fusion. A save that fails (a read-only file, a folder that does not exist, a full disk) shows a plain-English box titled "Save failed" and keeps the document (`jjcad/plugins/shell/file_commands.py:191-219`).

Evidence: `tests/ui/test_save.py::test_save_on_a_never_saved_document_opens_save_as` (line 104), `::test_dropdown_save_as_switches_the_document_to_the_new_file` (67), `::test_dropdown_save_entry_saves_in_place` (95), `::test_save_shows_a_status_message_that_times_out` (119), `::test_failed_save_shows_a_plain_english_message` (127); `handson_out/p2c1/REPORT.md` step 9. **BUILT**; **UNCONFIRMED** (outside the sketcher reference).

### 8.2 New, and the unsaved-changes prompt

1. With unsaved changes (a `*` after the name), press **Ctrl+N** (or click **New**, the first File button): a box titled **Unsaved changes** asks "Save changes to name?" with "Your changes will be lost if you don't save them." and three buttons: **Save** (the default, Enter), **Don't Save**, **Cancel** (Esc) (`jjcad/plugins/shell/file_commands.py:42-67`).
2. Click **Cancel**: nothing changes. Press **Ctrl+S**, save, then **Ctrl+N**: no prompt, because nothing changed since the save, and an empty document named Untitled opens: no body, the Timeline reading "Empty history", the view the launch view (section 4.2) and the unit the one new designs start in (part B section 12.1).
3. The same box appears before **Open** and before the window closes.

Common mistake: expecting Ctrl+N to open the sample part again: a new document is empty; the sample comes only from `--sample` at launch.

Evidence: `tests/ui/test_unsaved.py` (lines 48-109: each button for New, Open and closing; a clean document never prompts), `tests/ui/sketch/test_unsaved_sketch.py` (a drawn line counts as a change); `handson_out/p2c1/REPORT.md` step 9, `handson_out/p2c4/REPORT.md` step 16 (2026-10-22). **BUILT**; **UNCONFIRMED** (outside the sketcher reference).

### 8.3 Open a project

1. Press **Ctrl+O** (or click **Open**, the second File button). The **Open** dialog's first filter is `All supported files (*.jjcad *.step *.stp *.STEP *.STP *.dxf *.svg)`, then one per type: JJ CAD project, STEP, DXF, SVG (`open_filter`, `jjcad/plugins/shell/file_commands.py:75-80`; a DXF or an SVG opens as a new document, section 8.5). Pick the `.jjcad` file you saved: the document opens with its sketch, bodies and parameters; the title shows its name.
2. Press **F6** if the geometry is off screen (Fit).

What a `.jjcad` file is: a ZIP holding `manifest.json` (with the schema version), `history.json` (the list of features and their parameters, which is what counts), a copy of each body's shape and a thumbnail ([01-architecture.md](01-architecture.md) section 9). A file written by an older version is upgraded on opening; one written by a newer version is refused with a message.

Evidence: `tests/ui/sketch/test_sketch_chunk1.py::test_save_reopen_gives_the_same_pixels` (line 475); `tests/unit/test_migrations.py`; `handson_out/p2c1/REPORT.md` step 9, `handson_out/p2c4/REPORT.md` step 16. **BUILT**.

### 8.4 Open a STEP file, for viewing only

A STEP file (`.step`, `.stp`) is the common exchange format between CAD programs. JJ CAD opens one to look at, and since chunk 6b item F9 a sketch can be made on the model (step 4); the model itself cannot be edited, nor the document saved, until Phase 4.

1. Press **Ctrl+O** and pick `tests\data\two_boxes.step` (in the repo). The status bar reads "Reading two_boxes.step..." with a **Cancel** button beside it while the file is read in a separate process; the window keeps responding. Then: "two_boxes.step: 2 bodies in 0.3 s (view only)" (the time varies), two bodies in the canvas, **Bodies (2)** in the Browser.
2. Look at the **Save** button: it is greyed, and its tooltip reads "A file opened for viewing cannot be saved" (`jjcad/plugins/shell/app_bar.py:55-62`). Pressing Ctrl+S shows a box titled "View only": "two_boxes.step was opened for viewing. Import it into a design (Phase 4) to save it." (`file_commands.py:181-188`).
3. Click **Body2** in the Browser, right-click the canvas and click **Isolate** (bottom left of the ring): the other body is hidden and the status bar says so; right-click, **Unisolate**: it is back.
4. Click **Create Sketch** and click a flat face of the model (or an origin plane's square): the sketch opens on it, seen square on, with the model drawn under the grid. Click **Finish Sketch**: the model is where it was and **Sketch1** is in the Browser. **Ctrl+Z** takes the sketch away and the model stays.

Common mistakes: a damaged STEP file shows "Cannot open STEP file" with the reason and keeps the document you had. Opening a second STEP while one is still being read is refused with "Another file is still being read." With a sketch made on the model the document counts as changed, so New, Open and closing ask to save; Save is still refused (step 2) and only **Don't Save** goes on (backlog P61).

Evidence: `tests/ui/test_step_open.py` (lines 33-161: view only, the window responds during the read, a bad file, a worker crash, the Cancel button, `.STEP` in capitals, the combined filter); `tests/ui/test_marking_menu.py::test_isolate_hides_the_other_bodies_and_unisolate_shows_them` (line 280); `handson_out/chunk5/REPORT.md` step 12; `tests/unit/sketch/test_sketch_on_an_import.py`, `tests/ui/sketch/test_chunk6b_step_model.py::test_a_sketch_on_the_models_top_face_keeps_the_model` (line 64) and `handson_out/p2c6b/REPORT.md` step 18 (a sketch on the model, Finish Sketch, Ctrl+Z). **BUILT**; **PLANNED: Phase 4** for importing a STEP into a design; an opened model saved as a design with what is made on it is backlog P61 (**PLANNED: Phase 2.5**).

### 8.5 Open a DXF or SVG drawing

A **DXF** file (`.dxf`) is AutoCAD's drawing format, the usual way 2D outlines travel between CAD programs, laser cutters and CNC software; an **SVG** file (`.svg`) is the vector format Inkscape and Illustrator write. **File > Open** turns either into a new document holding one sketch. To bring one into a sketch you already have, use **Insert DXF** or **Insert SVG** instead ([06-user-manual-b.md](06-user-manual-b.md) section 12).

1. Press **Ctrl+O** (answer the unsaved-changes box first if it appears, section 8.2) and pick `tests\data\r12_bracket.dxf` (in the repo: a 60 x 40 mm L-bracket on three layers, with no units in the file).
2. A new, untitled document opens with **Sketch1** on the XY plane holding the curves of every layer, drawn green, and the view fits them. Green means each curve arrived **fixed** (a Fix constraint) with its ends joined, so nothing can be dragged until it is freed with **Fix/UnFix** ([06-user-manual-b.md](06-user-manual-b.md) section 3.3). The status bar reads "Inserted 11 entities from r12_bracket.dxf. Skipped 1 text in r12_bracket.dxf: only sketch geometry is inserted. The selected DXF file does not contain units information. The design's units will be used." (shortened on screen; the whole text is in its tooltip). A file that names its unit is read in it, so an inch drawing comes in at its size in millimetres; one that names none is read in millimetres.
3. Unlike a STEP file (section 8.4) this is an ordinary design: double-click **Sketch1** in the Browser to draw in it, and **Ctrl+S** opens **Save project as** to save it as a `.jjcad` project. The `.dxf` itself is never changed.
4. Press **Ctrl+O** again (no prompt: an opened drawing counts as unchanged until you edit it) and pick `tests\data\insert_flag.svg` (a 40 x 20 mm flag with a diagonal and one text): Sketch1 on XY holds its five lines at the file's own size, with the page's top left corner on the sketch origin, so the flag lies to the right of and below the origin. The status bar ends "Skipped 1 text in insert_flag.svg: only sketch geometry is inserted." An SVG's size comes from the file: its width and height in their units, or pixels at 96 to the inch when they have none.

Common mistakes: expecting the text of a DXF or SVG to come in: it is skipped and counted in the status bar (decisions 160 and 161). A file that is not a DXF, or is damaged past repair, shows a box titled **Cannot open DXF file** ("malformed.dxf could not be read: it is not a DXF file, or it is damaged.") and keeps the document you had; for an SVG the box is **Cannot open SVG file**, and an SVG holding only text is refused the same way ("text_only.svg has no geometry a sketch can hold. ..."). Opening an SVG that JJ CAD exported puts its page's corner on the origin, not the sketch where it was drawn: an SVG has no origin of its own (`docs/status/phase-2-chunk-6-decisions.md`, S137 (6)); Insert SVG centres the drawing on the sketch origin instead.

Evidence: `tests/ui/sketch/test_insert_dxf.py::test_open_takes_a_dxf_as_a_new_document_with_one_sketch_on_xy` (line 226); `tests/ui/sketch/test_insert_svg.py::test_open_takes_an_svg_as_a_new_document_with_the_file_s_origin_on_the_sketch_origin` (line 415), `::test_a_file_open_cannot_take_is_named_in_its_warning` (line 384); `tests/unit/sketch/test_insert_dxf_core.py::test_open_reads_an_inch_dxf_in_inches_and_a_unit_chosen_for_a_file_with_none_is_named_in_the_message` (line 91); the openers `jjcad/plugins/sketch/insert_tools.py:153-170` and `jjcad/plugins/sketch/insert_svg_tools.py:88-104`, registered for Open by `jjcad/plugins/sketch/__init__.py:610, 618`. No hands-on step opens a DXF or SVG yet. **BUILT**; a DXF opened as a new document with one sketch on XY is Confirm row DX1 (**UNCONFIRMED**, `docs/research/chunk-6-dxf-svg-spec.md` section 4); opening an `.svg` is a JJ CAD addition (Confirm row DX22: no current Autodesk page has Fusion's Open take one).

### 8.6 Where the app keeps its own files

Besides your `.jjcad` files, the app writes a few files of its own in `%LOCALAPPDATA%` under its name (`jjcad/core/logging_setup.py:33-41`; the `JJCAD_DATA_DIR` variable moves the folder, which the tests use): `layout.json` (the window and panel layout), `preferences.json` (the preferences: Auto look at sketch, Edit dimension when created, the command line shown, Grid Settings' mode, spacing and subdivisions, and the unit new designs start in), a rotating log, and crash reports ([02-ui-map.md](02-ui-map.md) section 11). If the app ever crashes, a box titled "JJ CAD crashed" names the error and the report's path (`jjcad/ui/app.py:32-39`).

## 9. Getting unstuck

| What you see | What to do |
|---|---|
| A left click orbits or pans instead of selecting | a navigation mode is armed: press **Esc** |
| A rubber-band line or shape follows the cursor | a sketch tool is running: press **Esc** to end it (the drawn geometry stays) |
| Esc does not leave the sketch | it never does: click **Finish Sketch** |
| A grey item in the right-click ring, or a greyed button | it cannot run now; click it and the reason appears in the status bar (for example "Look At needs one flat face selected") |
| A short message flashed in the status bar and you missed it | messages stay a few seconds, a sketch message until the next message or the next command (Enter, Esc and the marking menu's OK and Cancel ending a tool keep what it did; its own prompt or refusal goes with it); a long one is shortened and the whole text is in its tooltip when you hover the status bar |
| A panel is gone | **View** menu, tick it; **View > Reset layout** restores everything |
| The window is off screen or oddly sized after a monitor change | the saved layout is checked against the screens at launch and brought back on screen (`tests/ui/test_layout.py`, lines 222-263); otherwise **View > Reset layout** |
| "Nothing to undo" | the undo list is empty; the sample document opens with nothing to undo |
| You want to know a key | **Ctrl+/** lists every shortcut; **S** searches commands by name |
| Curves from a DXF or SVG are green and will not drag | they arrive fixed: select them and click **Fix/UnFix** (part B section 3.3); free only the curves you will change |
| Lengths show in inches when you expected millimetres, or the other way round | the design's unit: put the pointer over **Units** under Document Settings in the Browser and click its button (part B section 12.1) |
| The app crashed | the box names the crash report's path (section 8.6); the terminal that launched the app shows the traceback too |

Next: [06-user-manual-b.md](06-user-manual-b.md) for constraints, dimensions, typed values, parameters, every sketch tool, the command line, the document's units, and inserting and exporting DXF and SVG.
