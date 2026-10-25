# Testing and verification

**Who this is for:** anyone who runs the tests, reads a run's result or a hands-on report, or writes a test for a fix.
**Read this when:** a run is red, you add a feature or a fix, or you need to know what counts as evidence in JJ CAD.

Back to [INDEX.md](INDEX.md). Related: [05-scripts-and-tools.md](05-scripts-and-tools.md) (the hands-on scripts, the spikes, the CI workflow file), [01-architecture.md](01-architecture.md) (what the tests exercise), [10-glossary.md](10-glossary.md), [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md) (the problems several of these rules came from: entries B5 to B12).

Facts here come from `CLAUDE.md` (working rules and standing rules), `STATUS.md`, `pyproject.toml`, `.github/workflows/tests.yml`, `tests/` and `tools/`, read at `main @ 55ad577` (2026-10-23); each names its file and line. The tables between `kb:generated` markers are written by `python tools/kb_gen.py`. Everything described is **BUILT** and in use.

## 1. What counts as evidence

From `CLAUDE.md`, "Standing rules (evidence and UI)" and "Working rules":

- Passing tests and a green Windows Actions run are the **minimum** evidence, not proof that a chunk works. A chunk is finished only when every test `ROADMAP.md` lists for it passes, the output of `pytest` is shown, and Dwayne's hands-on check passes.
- UI tests drive real mouse and keyboard input on the real window (press, move, release, key presses), not API calls; anything the user can see is judged on rendered pixels (a dump or a screen grab), not widget state.
- Tests never assume a screen larger than the real one: Dwayne's is 1366 x 768, the Actions runner's smaller (the 1024 x 728 rule, section 6).
- The app launches with zero Qt warnings; any Qt warning fails the test that produced it (section 4).
- A run that needs a rerun to pass is a failing test to fix, not evidence.
- Right-sized tests: one test per behaviour, at the level the user meets it (real input and pixels for what is seen, headless for logic); timing tests only for what could stall.

## 2. How the suite is laid out

| Folder | Holds | Runs |
|---|---|---|
| `tests/unit/` | headless tests of the kernel, the document, the file format, the registry, the API versions, the sketch model and solver (`tests/unit/sketch/`, with its table-driven solver cases in `tests/unit/sketch/cases/*.json`) | no window |
| `tests/regen/` | stable-naming tests: an upstream edit, the names still resolve | no window |
| `tests/golden/` | approved reference outputs: today the viewer's reference scene, `tests/golden/viewer/reference_scene.png` (made on Mesa llvmpipe, compared by `tests/ui/imagecompare.py`); JSON, DXF and G-code goldens come with later phases (`CLAUDE.md`, repository layout) | read by the UI screenshot test |
| `tests/ui/` | pytest-qt tests on the real main window, the canvas and the docks; `tests/ui/sketch/` for the sketcher | the real window |
| `tests/data/` | sample files (STEP parts, older `.jjcad` files) and the scripts that write them ([05-scripts-and-tools.md](05-scripts-and-tools.md)) | — |

<!-- kb:generated start:test-inventory -->
| Module | Tests (def test_) | What it is (first docstring line) |
|---|---|---|
| `tests/conftest.py` | 0 | Shared fixtures and the Qt test platform. |
| `tests/golden/sketch/test_offset_goldens.py` | 3 | The offset golden files (Phase 2 chunk 5 item 5; the ROADMAP's Phase 2 golden test): the bracket and the card holder at four distances, and three self-crossing results Clipper2's union cleans, each remade here and compared with ``offset_*.json`` coordinate by coordinate to 1e-6 mm. The goldens are anchored to spike F's hand answers, not only to themselves: the bracket's and the card holder's copies are checked against the formulas in ``offset_shapes.py``, the dumbbell's two 7 x 7 squares against their 56 mm, the card holder inward by 8 against its 233.719693 mm. A golden changes only by running ``_make_offset_goldens.py`` in a commit that says so. |
| `tests/golden/sketch/test_pattern_goldens.py` | 2 | The pattern golden file (Phase 2 chunk 5 item 7): four patterns remade and compared with ``pattern_copies.json`` coordinate by coordinate to 1e-6 mm, and each anchored to its layout rule by hand: Spacing 20 and 15 along the axes, six over a full turn, Symmetric Extent along a picked line with an even and an odd Quantity (decisions 20 and 26), Symmetric over a negative Total Angle (decision 27). A golden changes only by running ``_make_pattern_goldens.py`` in a commit that says so. |
| `tests/regen/test_box_fillet_naming.py` | 3 | Phase 0 naming test: a box with one edge filleted keeps the same face IDs after the box size changes, and each ID still points at the right face. |
| `tests/regen/test_sketch_naming.py` | 2 | Phase 2 naming test (rule 4 for sketches): the sketch's edges and vertices keep their stable names ``E:Sketch1:L1`` / ``V:Sketch1:L1.start`` when the sketch's own coordinates change and when the face it sits on moves. |
| `tests/ui/conftest.py` | 0 | UI fixtures: a registry with the built-in solid, shell and viewer plugins, a session, the host window, and the canvas with a live OpenGL scene. |
| `tests/ui/sketch/conftest.py` | 0 | Fixtures and pixel helpers for the sketch UI tests (Phase 2). |
| `tests/ui/sketch/test_dialog_hook.py` | 2 | The over-constraint dialog's test hook (Phase 2 chunk 4 item 6). |
| `tests/ui/sketch/test_marking_menu_narrow_canvas.py` | 1 | The marking menu stays whole inside the canvas when the canvas is narrow (Phase 1 rule: the whole ring inside the canvas). With the Sketch Palette open the canvas is narrower; on the Actions runner's 440 px canvas a right click near the right edge must still show every wedge, E included, drawn on screen. Real right click; verdicts from a screen grab. |
| `tests/ui/sketch/test_probe.py` | 2 | The hands-on probe (``jjcad.ui.handson_probe``) lists the sketch rectangles the check script clicks on: entity points, the green check mark, the Sketch tab buttons, Finish Sketch, the Browser's sketch rows, the timeline markers and the origin-plane squares. |
| `tests/ui/sketch/test_sketch_chunk1.py` | 23 | Phase 2 chunk 1: the sketch foundations on real input, judged on screen. |
| `tests/ui/sketch/test_sketch_chunk2.py` | 10 | Phase 2 chunk 2: sketch selection on real input, judged on screen. |
| `tests/ui/sketch/test_sketch_chunk2_badges.py` | 2 | Phase 2 chunk 2: constraint badges on screen (reference 9.2, 6.8, 14.9). |
| `tests/ui/sketch/test_sketch_chunk2_commands.py` | 2 | No sketch command shows a dialog for a missing selection (Dwayne's chunk 2 check, finding 3): the refusal goes the Phase 1 way, a 4 s status bar message from the command's ``enabled`` check. X with nothing selected flips the Linetype for new geometry instead of refusing (a Confirm row). Real key presses; the palette and the drawn line are judged on screen. |
| `tests/ui/sketch/test_sketch_chunk2_constraints.py` | 4 | Phase 2 chunk 2: the constraint tools on real input, judged on screen (reference 9.1 to 9.3, 14.10, 14.11): the Constraints panel, Horizontal/ Vertical taking the nearer axis and staying active, Equal copying the first pick, a conflicting constraint refused with the culprits named and nothing drawn differently, a redundant one refused with the approved wording, pre-select then right-click listing only the valid constraints, Delete Coincident splitting a chain, Fix turning the geometry green and UnFix reverting it. ``qtbot``/``QTest`` input only; the real pointer never moves. |
| `tests/ui/sketch/test_sketch_chunk2_feedback.py` | 2 | Phase 2 chunk 2: feedback on screen (reference section 3, plan departure 1.2 and U8): a saved unsolvable sketch loads with red geometry and the "Over-constrained" label; a curve goes to the neutral colour once it is determined without being fixed itself; a fully constrained sketch shows the padlock on its Browser row. ``qtbot``/``QTest`` input only; verdicts from screen grabs. |
| `tests/ui/sketch/test_sketch_chunk2_palette.py` | 8 | Phase 2 chunk 2: the Sketch Palette (reference 2.1, plan 1.1 palette row, U6 defaults, answer 9) on real input: the dock shows in a sketch with the U6 defaults and hides on Finish; each check box is clicked for real and judged on pixels (badges, hollow dots, the fill, construction geometry and the grid vanish and return); the Linetype selector sets the linetype of new geometry and converts the selection; Look At turns the camera back to the plane; Auto look at sketch writes the preference; the grid spacing follows the zoom. ``qtbot``/``QTest`` input only; verdicts from screen grabs. |
| `tests/ui/sketch/test_sketch_chunk2_profiles.py` | 3 | Phase 2 chunk 2: profile shading, X and profile picking on screen (reference 2.1, 2.4, 8; theme answer 4: white at 8 percent). |
| `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py` | 6 | Phase 2 chunk 3 item 7: the Sketch Dimension tool (D), reference 10.1, 14.12, section 4. |
| `tests/ui/sketch/test_sketch_chunk3_dimensions.py` | 2 | Phase 2 chunk 3 item 6: dimensions on screen (reference 3, 10.2). |
| `tests/ui/sketch/test_sketch_chunk3_parameters.py` | 4 | Phase 2 chunk 3 item 10: Change Parameters (reference 10.4, 10.5). |
| `tests/ui/sketch/test_sketch_chunk3_tool_boxes.py` | 6 | Phase 2 chunk 3 item 9: the create tools' value boxes (reference section 4, 5.1 to 5.4, 14.4, 14.18; U9, U10), on the item 8 ``ValueBox``. |
| `tests/ui/sketch/test_sketch_chunk3_value_box.py` | 7 | Phase 2 chunk 3 item 8: the one ``ValueBox`` as the dimension value box (reference 10.1, 10.2, 10.4, 14.4, 14.18; U9, U10, U27). |
| `tests/ui/sketch/test_sketch_chunk4_arcs.py` | 9 | Phase 2 chunk 4 item 9: the arcs (reference 5.4; U12, U15; spike C). |
| `tests/ui/sketch/test_sketch_chunk4_command_line.py` | 5 | Phase 2 chunk 4 item 13: the command line on the real window (plan departures 1 to 3 and 33 to 35; reference section 16). |
| `tests/ui/sketch/test_sketch_chunk4_inference.py` | 14 | Phase 2 chunk 4 item 7: inference on screen (reference 2.3, 3, 9.1, 9.3, 14.7; U25; departure 5) and the new entity types drawn. |
| `tests/ui/sketch/test_sketch_chunk4_parameters.py` | 3 | Phase 2 chunk 4 item 14: the Parameters table's carry-overs (reference 10.5; plan departure 16). |
| `tests/ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py` | 9 | Phase 2 chunk 4 item 10: Polygon (three modes, the Sides count box, one composite badge), Slot (five modes) and Ellipse (half-axis lines) (reference 5.5 to 5.7; U14; spike C; departures 6, 7, 8, 20 to 22). |
| `tests/ui/sketch/test_sketch_chunk4_shapes.py` | 11 | Phase 2 chunk 4 item 8: the Create panel's dropdowns, the palette's Feature Options (API 1.9 sub-types), 3-Point and Center Rectangle, 2-Point, 3-Point, 2-Tangent and 3-Tangent Circle, and Point (reference 2.1, 5.2, 5.3, 5.10; U12, U13, U16; departures 13, 14, 15). |
| `tests/ui/sketch/test_sketch_chunk4_spline.py` | 10 | Phase 2 chunk 4 item 11: Fit Point Spline on the real window (reference 5.8, 9.2; U16; spike B and E; departures 19 and 25 to 30; 24 withdrawn). |
| `tests/ui/sketch/test_sketch_chunk4_text.py` | 7 | Phase 2 chunk 4 item 12: Text on the real window (reference 5.11, U18; departures 9, 10 and 32). |
| `tests/ui/sketch/test_sketch_chunk5_fillet.py` | 2 | Phase 2 chunk 5 item 4 on the real window: Fillet (reference 6.1, 14.2; correction A of 2026-10-24, U35; API 1.10 grips). QTest presses, moves, releases and key clicks on the canvas, the Modify panel's button (scrolled into view by real clicks on the row's scroll bar on a small screen) and the focused Radius box, never the real pointer; the verdicts from screen grabs. The geometry in detail is ``tests/unit/sketch/test_fillet.py``'s. |
| `tests/ui/sketch/test_sketch_chunk5_mirror.py` | 1 | Phase 2 chunk 5 item 6 on the real window: Mirror (reference 7, 9.2, 14.2, 14.13; departures 40 and 42). QTest clicks on the Create panel's button, the canvas and the dialog's selectors and OK, never the real pointer; the verdicts from screen grabs. The geometry in detail is ``tests/unit/sketch/test_mirror.py``'s. |
| `tests/ui/sketch/test_sketch_chunk5_move.py` | 2 | Phase 2 chunk 5 item 9 on the real window: Move/Copy (reference 6.7, 14.2, 14.14; U40, U64; P20; decision 39; departures 40 to 42). QTest key presses, clicks and press-drags on the canvas (a window box for the selection, the manipulator's X arrow and ring dragged), clicks on the dialog's check box, list and OK, never the real pointer; the verdicts from screen grabs and the status bar's full text. The model in detail is ``tests/unit/sketch/test_move.py``'s. |
| `tests/ui/sketch/test_sketch_chunk5_offset.py` | 2 | Phase 2 chunk 5 item 5b on the real window: Offset (reference 6.5, 11, 14.13; departures 40 and 42; U21, U41). QTest key presses, clicks and moves on the canvas, typing into the dialog's focused field, clicks on the dialog's buttons and a press-drag of the grip, never the real pointer; the verdicts from screen grabs. The geometry in detail is ``tests/unit/sketch/test_offset.py``'s and the goldens'. |
| `tests/ui/sketch/test_sketch_chunk5_origin.py` | 1 | Phase 2 chunk 5, backlog P20 on the real window (decision 22 of 2026-10-25; reference 2.3: the sketch origin is a point of every sketch, drawn only when selected): hovered with Select the origin shows a small cross in the hover colour, clicked it is selected and the cross turns the selection colour, and the Dimension tool measures from it to a point. QTest input on the real window, never the real pointer; the verdicts from screen grabs. The rules in detail are ``tests/unit/sketch/test_origin.py``'s. |
| `tests/ui/sketch/test_sketch_chunk5_pattern.py` | 3 | Phase 2 chunk 5 item 7 on the real window: Rectangular Pattern and Circular Pattern (reference 7, 14.2, 14.13; departures 40, 42 and 43; U38, U60, U63). QTest clicks on the Create panel's buttons, the canvas, the dialogs' selectors, fields, check boxes and OK, and key presses, never the real pointer; the verdicts from screen grabs. The geometry in detail is ``tests/unit/sketch/test_pattern.py``'s and the goldens'. |
| `tests/ui/sketch/test_sketch_chunk5_scale.py` | 1 | Phase 2 chunk 5 item 8 on the real window: Scale (reference 6.6, 14.2; U21, U39; P20; departures 40 and 42). QTest clicks on the Modify panel's button, the canvas, the dialog's selectors and OK, typing into the Scale Factor field, never the real pointer; the verdicts from screen grabs. The model in detail is ``tests/unit/sketch/test_scale.py``'s. |
| `tests/ui/sketch/test_sketch_chunk5_trim.py` | 5 | Phase 2 chunk 5 item 3 on the real window: Trim (T), Extend and Break (reference 6.2 to 6.4, 14.15; decisions 6 to 10 of 2026-10-24; departure 39, the trim highlight in the theme's conflict red). QTest presses, moves, releases and key clicks on the canvas and the Modify panel's buttons (scrolled into view by real clicks on the row's scroll bar on a small screen), never the real pointer; the verdicts from screen grabs. The outcomes in detail are ``tests/unit/sketch/test_modify_tools.py``'s. |
| `tests/ui/sketch/test_sketch_chunk5_wording.py` | 2 | Phase 2 chunk 5 item 0: two wording fixes on the real window (question 3, answered with Dwayne's approval of 2026-10-24). |
| `tests/ui/sketch/test_sketch_new_document_view.py` | 2 | Session 4 (2026-10-21), a defect found while writing step 0(a)'s test: in a new document (no body yet) every sketch commit re-fitted the view, so the first line drawn zoomed the camera out (7.7 to 0.5 px/mm here) and moved the origin. Fusion never moves the camera while you draw; the viewer's fit is for a new document and for the first body only (Phase 1). |
| `tests/ui/sketch/test_sketch_timing.py` | 2 | Redisplay cost of the active sketch, limits set from the chunk 1 spike (docs/status/phase-2-chunk-1.md): rebuilding and redisplaying a 400-edge sketch under 15 ms of CPU on a hardware renderer (measured 3 ms on the RTX 3060 Ti) and under 60 ms on a software one (the display call runs on the shared runner's CPU through llvmpipe: measured 19.6, 20.3 and 21.7 ms in three Actions runs that a fixed 15 ms limit turned red), and a painted frame with it under 60 ms on a hardware renderer, 400 ms on a software one. Every limit here has the benchmark's two tiers: a fixed wall-clock limit on a shared runner is not a valid test. The figure is printed every run and appended to ``test-output/sketch_redisplay.txt``. |
| `tests/ui/sketch/test_sketch_window_fits_screen.py` | 3 | Session 4c Fix B (the `p2c4` steps 12, 14 and 15 FAILs): nothing a panel shows makes the main window grow past the screen. Fusion's panels never resize the main window; in session 4b the Text dialog grew it to 830 px tall on a 768 px screen. Session 4f fix 1 (backlog P19): the Text dialog's OK and Cancel stay in view and the Command panel takes the room the dialog needs from its column. |
| `tests/ui/sketch/test_toolbar_overflow.py` | 1 | The Sketch tab's row is wider than a 1024 px screen (Create plus eleven Constraints buttons plus Finish Sketch): found by the Windows Actions runner, whose display is smaller than Dwayne's. The panels scroll inside the row and Finish Sketch stays outside the scroll area, so the window never grows past the screen edge and Finish Sketch is always on screen (standing rule: tests must not assume a screen larger than the real display). Real clicks on the scroll bar; verdicts from the screen. |
| `tests/ui/sketch/test_unsaved_sketch.py` | 1 | The unsaved-changes prompt driven by a real sketch edit (chunk 1): a line drawn by clicks dirties the document, so Ctrl+N asks "Save changes to ...?" and each of the three buttons is clicked for real inside the modal box (the sketch-driven variant of the Phase 1 test; carried over from the chunk 4 hands-on list). |
| `tests/ui/test_benchmark.py` | 3 | Smooth navigation on a one-million-triangle model (ROADMAP Phase 1). |
| `tests/ui/test_box_selection.py` | 10 | Box selection by left drag (chunk 5), with real press, move and release events on the canvas. |
| `tests/ui/test_command_search.py` | 10 | The S-key command search (chunk 5), driven by real key presses and clicks. |
| `tests/ui/test_e2e_window.py` | 4 | End-to-end check of the real main window after the interactions that broke the chunk 2 hands-on check on Windows: every navigation button is clicked, faces are hovered with the real cursor, the docks are resized, the timeline's title bar is dragged (it must stay put), the window is maximized and restored. Then the on-screen pixels are inspected: |
| `tests/ui/test_launch.py` | 3 | The app starts with zero Qt warnings. |
| `tests/ui/test_layout.py` | 8 | Saved window and dock layout (chunk 4). |
| `tests/ui/test_marking_menu.py` | 11 | The right-click marking menu (chunk 5), driven by real input on the canvas. |
| `tests/ui/test_menu_ticks.py` | 2 | Check marks in menus are visible on screen (chunk 4 hands-on fix). |
| `tests/ui/test_modal_watchdog.py` | 3 | The modal-dialog watchdog (Phase 2 chunk 4 item 6; chunk 3 carry-over). |
| `tests/ui/test_picking.py` | 4 | Phase 1 picking test: hovering a known screen position reports the expected face through the stable element ID (``F:Box1:top`` and friends). |
| `tests/ui/test_picking_scale.py` | 1 | Picking, selection and box selection at 100, 125 and 150 percent display scale. |
| `tests/ui/test_regions.py` | 19 | pytest-qt smoke test for each UI region (Phase 1 roadmap test). |
| `tests/ui/test_relaunch.py` | 1 | Quit and relaunch for real: two processes, the real launch path. |
| `tests/ui/test_save.py` | 9 | Saving from the interface: the Save button with its dropdown (Save, Save As), the status bar feedback, failure messages, and a thumbnail that has no selection highlight while the screen keeps it. |
| `tests/ui/test_screenshot.py` | 3 | Phase 1 screenshot test: the reference scene (the sample part, isometric, fitted, shaded, no ViewCube) rendered offscreen at a fixed size matches ``tests/golden/viewer/reference_scene.png``. |
| `tests/ui/test_selection.py` | 14 | Phase 1 selection: a left click selects the face, edge or vertex under the cursor, Ctrl + click adds or removes, a click on empty space or Esc clears, and the selection is highlighted in Fusion blue. The view and ``Session.selection`` stay in step both ways (browser, commands). A left drag is a box selection since chunk 5 (``test_box_selection.py``). |
| `tests/ui/test_shortcuts.py` | 7 | Keyboard shortcuts, driven by real key presses on the window. |
| `tests/ui/test_status_bar.py` | 1 | The status bar at 1366 x 768 (Dwayne's display) with everything filled in at once: the hovered element ID (then the "Saved ..." message) on the left, the selection count, the frame-rate readout and the renderer name on the right. Nothing may overlap, clip or leave the window. |
| `tests/ui/test_step_open.py` | 7 | Opening a STEP file from the app: the bodies show in the canvas with pickable faces, the browser lists them, the title says view only, Save is disabled, and the window keeps responding while the worker reads the file. |
| `tests/ui/test_thumbnail.py` | 3 | Saving from the app writes a real thumbnail: the model as seen in the view, 256 x 256, no ViewCube. Saving must not disturb the view: the camera and the pixels on the canvas are the same before and after, and no frame with a different picture is painted in between. |
| `tests/ui/test_unsaved.py` | 5 | The unsaved-changes prompt (chunk 4, addition A). |
| `tests/ui/test_viewer.py` | 18 | The OCCT viewer: canvas region, navigation, ViewCube, navigation bar, renderer readout. Every test here needs an OpenGL window; see the guard in ``tests/conftest.py``. |
| `tests/unit/sketch/conftest.py` | 0 | Fixtures for the headless sketch tests: a registry with the solid and sketch plugins, and a few ready-made sketches. |
| `tests/unit/sketch/test_arc_geometry.py` | 3 | Chunk 4 item 9 (headless): the 3-Point Arc through its bulge point on either side, stored counter-clockwise; the Center Point Arc's sweep following the cursor's travel past 180 degrees and stopping short of a full turn (U15); the ``sweep`` dimension's drawing going round the side the arc sweeps, also past 180 degrees. |
| `tests/unit/sketch/test_badges.py` | 2 | Chunk 2: where constraint badges sit (headless, reference 9.2, 14.9): one per member for the pair constraints, none for a chain joint or Fix, stacked when several share an entity, generous hit boxes, and the picker finding the badge under a point. |
| `tests/unit/sketch/test_badges_registry.py` | 4 | Chunk 4 item 7: badges on the entity registry, and the glyph names the snaps and the constraint tools show at the cursor (headless). |
| `tests/unit/sketch/test_constraints.py` | 12 | Chunk 2: the constraint tools' rules and refusals (headless, reference 9.1 to 9.3, 14.10, 14.11): what each tool accepts, the nearer axis, Equal copying the first pick's size, Coincident moving the second pick onto the first, Fix toggling to UnFix, Delete Coincident on a joint, a conflicting constraint refused with the culprits named, a redundant one refused with the approved wording, and the marking menu's list showing only the constraints valid for the selection. |
| `tests/unit/sketch/test_curve_types.py` | 16 | The chunk 4 entity types in the sketch model (Phase 2 chunk 4 item 3): ellipse, fit-point spline, control-point B-spline and text, through the model, the solver, picking, messages and the OCCT edges; the composites and the sweep dimension through ``solve_sketch``; a dimension's name. The solver forms themselves are pinned by cases 101 to 140 (``test_solver_cases.py``). |
| `tests/unit/sketch/test_describe.py` | 5 | Chunk 3 item 5: constraints named in plain English (chunk 2 finding 5). ``core.sketch.describe`` turns constraint IDs into words relative to the picked entities; every refusal, status message and loaded-sketch report goes through it, and no message names a constraint by its ID (``K`` and digits). Dimensions keep their d-names with the value ("d1 (40 mm)"). |
| `tests/unit/sketch/test_dimension_display.py` | 6 | Chunk 3 item 6, headless: how a dimension is drawn (``core.sketch.dimension_display``). The anchor and text position of every type, the pixel layout (dimension line through the text, extension lines, arrow heads, the angle arc opening towards the text, the radius leader), the label text (value only, ``fx:`` for an expression, parentheses when driven, the document unit), the text box pick, and API 1.8 ``register_sketch_dimension``: the six built-in types are registered by the sketch plugin and an add-on type is found. |
| `tests/unit/sketch/test_dimension_tool.py` | 3 | Chunk 3 item 7, headless: the Dimension tool's rules (reference 10.1). The cursor zone for one line (aligned off the line, the horizontal or vertical extent along an axis, a tiny aligned zone for a nearly axis-aligned line), the type chosen from the picks (angle, parallel distance, point to line, circle diameter and arc radius, centre by default and tangent on request), the overrides and their reset after placing, and a diametral dimension to a centreline reading double. |
| `tests/unit/sketch/test_dimensions.py` | 21 | Dimensions in the sketch model and the editor (Phase 2 chunk 3 item 4): measured values for every type, the angle quadrants, driven dimensions measured in core (never loaded into the solver), the editor's ``add_dimension`` with the driven downgrade, ``set_dimension_expression`` with values, units, names and expressions and its refusals, ``toggle_driven`` both ways, deletion, and the timed parameter change on the dimensioned chains with the spike's limits. |
| `tests/unit/sketch/test_drag.py` | 7 | Chunk 2: direct drag with the live solver (headless, reference 6.9). |
| `tests/unit/sketch/test_entity_types.py` | 9 | Sketch entity types through API 1.9 ``register_sketch_entity`` (Phase 2 chunk 4 item 2). |
| `tests/unit/sketch/test_feature.py` | 6 | ``SketchFeature`` in the history: regeneration on each origin plane and on a body face, stable names, the plain-English error for a missing face, the ``.jjcad`` round trip (byte-identical) and an empty sketch. |
| `tests/unit/sketch/test_fillet.py` | 9 | Chunk 5 item 4: Fillet through ``SketchEditor.fillet`` and ``core.sketch.modify``'s fillet section, headless (reference 6.1, 14.2; spike H; decision 4 of 2026-10-24; departure 44; U19). The arc is tangent to both curves with the typed radius, the curves end at the touch points, the dof falls by what the two tangents and the radius take, the refusals change nothing, a dimension on a filleted line survives and is obeyed, one to a moved end stays attached, and the whole fillet is one undo step. The tool on the real window (the repeat with the radius carried, U35) is ``tests/ui/sketch/test_sketch_chunk5_fillet.py``. |
| `tests/unit/sketch/test_fixed_constants.py` | 6 | Fixed geometry held as solver constants (Phase 2 chunk 4, session 3d step 0(b); the session 3c known issue: exploded text was slow to solve). |
| `tests/unit/sketch/test_geometry2d.py` | 6 | Chunk 5 item 2: the modify tools' curve geometry (``core.sketch.geometry2d``, headless): the crossings of the curves as extended for every type, the end rule, the nearest crossings either side and the extension past an end, the exact pieces of every type, the fillet with its refusals, and the timed first hover of a curve at 400 entities (spike G's 9.4 ms, two tiers, the figure printed and appended to ``test-output/sketch_crossings.txt``). |
| `tests/unit/sketch/test_mirror.py` | 5 | Chunk 5 item 6: Mirror through ``SketchEditor.mirror`` and ``core.sketch.mirror``, headless (reference 7, 9.2, 14.13; U36, U37; decision 1). The copies at the mirrored places with a Symmetry per pair and no freedom of their own, a curve refused as the mirror line, an original dragged and its mirror following, the copy's joints keeping a mirrored chain joined and a deleted copy taking only its own Symmetry, a text with Flip H and a spline with its handles, one undo step. The solver's forms are solver cases 157 to 166 (``cases/_make_chunk5_mirror_cases.py``); the dialog and the tool on the real window are ``tests/ui/sketch/test_sketch_chunk5_mirror.py``'s. |
| `tests/unit/sketch/test_model.py` | 10 | The sketch model: IDs that never reuse a number, references, removal with dependants, serialisation, validation and the solve report. |
| `tests/unit/sketch/test_model_parameter_units.py` | 3 | Session 4, a defect found in item 14's code: the sketch feature handed a ``sweep`` dimension (Center Point Arc's angle, chunk 4 item 9) to the Parameters table as a length, so it read "90 mm" and an angle expression was refused. Every dimension's model parameter takes the dimension's own unit (``Dimension.unit``): angles and sweeps in degrees, the rest in millimetres. Headless. |
| `tests/unit/sketch/test_modify.py` | 14 | Chunk 5 item 2: the sketch operations under Break, Trim and Extend (``Sketch.split_entity``, ``trim_entity``, ``extend_entity``; ``core.sketch.modify``), headless: what each re-attaches, what it removes and returns for the message (reference 6.2 to 6.4, 14.15). The solved shapes are pinned by solver cases 141 to 150 (``test_solver_cases.py``). |
| `tests/unit/sketch/test_modify_tools.py` | 7 | Chunk 5 item 3: Trim, Extend, Break and Delete through ``SketchEditor`` (``trim``, ``extend``, ``break_at``; ``core.sketch.modify``'s plans), headless: each outcome, its one commit and its plain message (reference 6.2 to 6.4, 6.8, 14.15; decisions 6 to 11 of 2026-10-24; departure 41; U20, U36, U45). The real window's hover, click and stroke are ``tests/ui/sketch/test_sketch_chunk5_trim.py``. |
| `tests/unit/sketch/test_move.py` | 11 | Chunk 5 item 9: Move/Copy through ``SketchEditor.move`` and ``core.sketch.move``, headless (reference 6.7, 14.14; U40, U64; P20; departure 41; decision 39; spike I's method in ``core.sketch.relocate``). Translate keeps every constraint and lands exactly, slides as far as the constraints allow when a link to fixed geometry holds it and drops nothing; Rotate removes exactly the links to the rest that forbid the turn and names them, keeps the joints and the dimensions among the selection, and turns a whole slot dropping only its Horizontal (the held solve reads "ok" there and the residuals judge it); a fixed entity among the selection moves with it and stays fixed, and a copy of it keeps the Fix; Create Copy leaves the originals and copies the constraints and plain-number dimensions among the selection, not the links to the rest nor an expression-driven dimension, which is named; Point to Point and Point to Position land exactly, the sketch origin accepted as a pick; Free Move shifts and turns a free line exactly, and with a turn drops the constraints that forbid it as Rotate does while with no turn it keeps them (decision 40, U65); the refusals change nothing; undo in one step. The solver's view of the turned shapes is solver cases 178 and 179 (``cases/_make_chunk5_move_cases.py``); the dialog, the tool and the manipulator on the real window are ``tests/ui/sketch/test_sketch_chunk5_move.py``'s. |
| `tests/unit/sketch/test_offset.py` | 13 | Chunk 5 item 5a: Offset through ``SketchEditor.offset`` and ``core.sketch.offset``, headless (reference 6.5, 14.13; spike F; U21, U36, U41). The copies, the link with its badge, the offset dimension driving the shared distance, the delete rules, the side, Two Sides and Symmetric, a construction chain, a self-crossing result cleaned by Clipper2, nothing left refused, an open chain's ends, a circle, an ellipse's fit-point copy following its source, a tangent chain with nothing redundant, and the 200-segment timing. The golden files are ``tests/golden/sketch/test_offset_goldens.py``; the dialog and the tool on the real window are item 5b's. |
| `tests/unit/sketch/test_origin.py` | 6 | Session 4g fix 6: the sketch origin, a point of every sketch (reference 2.3, 6.9; an Autodesk engineering director's forum answer: the origin is a point in every sketch that cannot be deleted, drawn only when selected, and a line started there is a separate end joined to it by a coincident; a line drawn from it turns black at once, and its end cannot be dragged away until that coincident is deleted). Headless: the model, the solver, the drag, the snap table and the plain-English message; the click and the typed 0,0 on the real window are in ``tests/ui/sketch/test_sketch_chunk4_command_line.py``. |
| `tests/unit/sketch/test_parameter_rename.py` | 4 | Chunk 4 item 14, headless: model parameters renamed (reference 10.5, "Click a Name cell to rename; every referencing expression updates"). ``RenameParameter`` on a dimension sets its name (``Dimension.name``) and keeps its ID; every expression that used the old name follows, in user parameters and in dimensions of any sketch; undo puts it all back. A name already used by a parameter or a dimension, one that belongs to another dimension's ID, or one that cannot be used in an expression is refused in plain English before anything changes. The open sketch editor reads the new name, and the d-number counter stays ahead of a dimension renamed to a d-number. |
| `tests/unit/sketch/test_pattern.py` | 15 | Chunk 5 item 7: Rectangular Pattern and Circular Pattern through ``SketchEditor.pattern`` and ``core.sketch.pattern``, headless (reference 7, 14.13; U36, U38, U55 to U57, U60 to U63; decisions 2, 3, 18 to 21 and 26 to 31; departure 43). The copies at their places with the seed's dof alone, a dragged copy moving the seed and every copy, a dimension on the seed changing every copy and one on a copy created driven always, a constraint on a copy judged as any other, Symmetric with an odd and an even Quantity, Extent and Spacing, an edit through the badge keeping the IDs that stay, the badge or a member deleted freeing the rest, suppression, Full / Angle / Symmetric over the Total Angle, a perpendicular Direction 2, a negative Distance, a seed point on the centre, the opening values, the origin as the centre, the cap, undo in one step, the badges' places and the 10 x 10 timing. The solver's forms are solver cases 167 to 176 (``cases/_make_chunk5_pattern_cases.py``); the dialogs and the tools on the real window are ``tests/ui/sketch/test_sketch_chunk5_pattern.py``'s. |
| `tests/unit/sketch/test_planegcs_import.py` | 2 | The sketch solver dependency: ``planegcs`` at the pinned version imports and solves a trivial system (Phase 2 chunk 1, build item 1). |
| `tests/unit/sketch/test_polygon_slot_ellipse_geometry.py` | 4 | Chunk 4 item 10, headless: the count field of ``ToolValueBoxes`` (the polygon's Sides) and the geometry the Polygon, Slot and Ellipse tools build before the solve. |
| `tests/unit/sketch/test_profiles.py` | 10 | Closed-profile detection and face building on the sketch plane. |
| `tests/unit/sketch/test_regions.py` | 10 | The planar region split of a sketch (``core.sketch.regions``, reference 2.1 and 8): every closed region the profile curves bound, a click picking the smallest one, holes and islands, and the timing limits set from the figures measured before these tests were written: the hand-off's smoke measured 1.7 ms for 50 random entities and 237 ms for 400 (719 regions); this file's denser ``random_sketch`` (4214 regions at 400 entities) took 11 s until the node lookup became a hash grid, then 2.4 ms at 50 and 118 ms at 400 on Dwayne's PC. The split therefore runs on commits only (drag release, tool end, undo, redo), never per drag frame or hover. |
| `tests/unit/sketch/test_regions_curves.py` | 7 | The region split with general curves (Phase 2 chunk 4 item 4): ellipses, fit-point splines and text letters cut and are cut like lines and arcs, and their regions become valid faces. |
| `tests/unit/sketch/test_scale.py` | 7 | Chunk 5 item 8: Scale through ``SketchEditor.scale`` and ``core.sketch.scale``, headless (reference 6.6; U21, U39; P20; departure 41; spike I's method in ``core.sketch.relocate``). A scaled rectangle's lengths multiply by the factor about the point with its H and V constraints kept, a plain dimension rescaled, an expression dimension refused with its name, a link to the rest dropped and named only when the rest cannot follow (a joint to a fixed outside line) and kept when it can (a free outside line follows) or when it still holds (a Parallel), the origin accepted as the point, a factor of zero or less refused, an inch expression keeping its unit, a text's height scaled, an offset group and a pattern scaled whole keeping their links, undo in one step. The dialog and the tool on the real window are ``tests/ui/sketch/test_sketch_chunk5_scale.py``'s. |
| `tests/unit/sketch/test_selection.py` | 8 | Chunk 2: the sketch selection model and the pixel-space pick and box (headless): points before curves, enclosing and crossing boxes, Ctrl and Shift semantics, the status text, deletion of entities and badges. |
| `tests/unit/sketch/test_shape_geometry.py` | 4 | Chunk 4 item 8: the circle geometry behind 3-Point, 2-Tangent and 3-Tangent Circle (headless; reference 5.3, departures 13 and 14), and the constraint sets the rectangle and circle tools write, solved. |
| `tests/unit/sketch/test_snaps.py` | 15 | Snap finders (``core.sketch.snaps``, Phase 2 chunk 4 item 5; reference 2.3, 9.3, 14.7; API 1.9 ``register_snap``). |
| `tests/unit/sketch/test_solver_cases.py` | 16 | Table-driven solver cases (Phase 2 chunk 1: cases 1 to 32; chunk 2: 33 to 70; chunk 3: 71 to 100, dimensions; chunk 4: 101 to 140, the ellipse, the fit-point spline, the B-spline, text, the composites and the sweep; chunk 5: 141 to 150, the shapes Break, Trim and Extend leave; 151 to 156, the offset link). |
| `tests/unit/sketch/test_spline_editing.py` | 12 | Phase 2 chunk 4 item 11, headless: the Fit Point Spline's model edits and Curvature (G2) (reference 5.8, 9.2; spike B and E; departures 19 and 24 to 30). |
| `tests/unit/sketch/test_text_editing.py` | 3 | Phase 2 chunk 4 item 12, headless: text's height parameter, spacing and Explode Text (reference 5.11; departures 9, 10 and 32). |
| `tests/unit/sketch/test_typed_points.py` | 6 | Session 4 step 0(a), headless: typed points (the command line, API 1.9 ``SketchTool.typed_point``) join an existing point only when they land on it exactly, within 1e-6 mm (plan departure 33 as changed by Dwayne on 2026-10-21). Such a point is taken as a click on that point's snap would take it: a Line chain typed back to its own start closes and ends with Line still running (reference 5.1), a point-to-point coincident has no badge, and a circle's centre on another circle's centre is Concentric. A point 0.01 mm off joins nothing, nothing but an exactly hit point is snapped to (no on-curve, midpoint, Horizontal or Vertical), and nothing typed makes a dimension or a Fix. The view is absent here, so the tools project sketch millimetres as pixels one to one. |
| `tests/unit/test_api_1_10.py` | 10 | Plugin API 1.10 (Phase 2 chunk 5, the modify tools): ``Constraint.params`` and the composite types ``offset`` and ``pattern`` (schemas 6 to 8); the modify operations' modules through ``jjcad.api.sketch`` (``geometry2d``, ``modify``, ``offset``, ``mirror``, ``pattern``, ``scale``, ``relocate``, ``move`` with ``MoveSpec``, ``MoveResult`` and ``MOVE_TYPES``); the ``Sketch`` operations ``split_entity``, ``trim_entity`` and ``extend_entity``; every ``SketchEditor`` modify operation one ``EditSketch`` commit undone in one step, with the refusals, previews and helpers of pattern, scale and move; ``relocate.settle`` (the held solve, its ``"unmet"`` status with ``drop`` False) and the backend's ``hold_entity`` and ``residuals``; a sketch tool's grips (``handles``, ``drag_handle``, ``handle_at``, ``HANDLE_PIXELS``) drawn by the host and dragged, and the Move/Copy ring's ``handle_at`` override; the rubber-band kinds ``highlight`` and ``manipulator`` the built-in Trim and Move/Copy tools emit; the ten modify commands with their tools, dialogs, keys and aliases on the Modify and Create panels. Headless, as a plugin uses them: through ``PluginContext`` and ``jjcad.api.sketch``, with the built-in sketch plugin loaded where the app has it. |
| `tests/unit/test_api_1_5.py` | 7 | Plugin API 1.5 (chunk 5): ``enabled``, ``hidden``, ``repeatable`` and ``dynamic_label`` on commands, marking menu wedges, ``Session.last_command`` and ``CommandDisabled``. Headless. |
| `tests/unit/test_api_1_6.py` | 6 | Plugin API 1.6 (Phase 2 chunk 1): sketch mode on the session, contextual toolbar tabs, marking-menu contexts and the context list, sketch tools, canvas overlays, preferences. Headless. |
| `tests/unit/test_api_1_7.py` | 8 | Plugin API 1.7 (Phase 2 chunk 2): ``register_sketch_constraint``, ``register_marking_menu_item(..., when=)``, ``Session.sketch_selection`` and ``register_palette_option``. Headless. |
| `tests/unit/test_api_1_8.py` | 10 | Plugin API 1.8 (Phase 2 chunk 3): ``ToolValueBoxes`` and ``ValueField`` (item 9); ``register_sketch_dimension``, ``Document.parameters`` v2, ``SetParameterExpression``, ``RenameParameter``, ``DeleteParameter`` and the viewer's ``double_clicked`` signal (item 10). Headless. |
| `tests/unit/test_api_1_9.py` | 10 | Plugin API 1.9 (Phase 2 chunk 4): ``register_sketch_entity`` and ``EntitySpec.pieces``, ``register_snap``, ``register_tool_subtype`` and the count field, ``register_command_alias``, ``SketchTool.typed_point`` and ``prompt``, ``ConstraintSpec.explain``, the text and B-spline sketch API, and session 4's model parameter renames (``Feature.set_model_parameter(..., new_name=)``, ``ModelParameter.id`` and ``dimension_id``, ``Document.dimension_ids()``, ``RenameParameter`` on a sketch dimension). Headless, as a plugin uses them: registered through ``PluginContext``, with the built-in sketch plugin loaded where the app has it. |
| `tests/unit/test_command_line.py` | 12 | The command line's parser (Phase 2 chunk 4 item 13; departures 1 to 3, 33 and 34): aliases in any case, an unknown one refused in plain English; absolute ``x,y``, relative ``@dx,dy`` and polar ``@r<angle`` points in the display unit with an expression per part; the errors. |
| `tests/unit/test_document.py` | 8 | (no docstring) |
| `tests/unit/test_expressions.py` | 26 | The expression parser and evaluator (Phase 2 chunk 3 item 2, reference section 10.4): numbers, units, operators and precedence, ``;`` arguments, the function table, PI and E, names, ``Name=value`` and plain-English errors. Lengths come out in millimetres, angles in degrees. |
| `tests/unit/test_fileformat.py` | 7 | (no docstring) |
| `tests/unit/test_kb_gen.py` | 10 | ``tools/kb_gen.py``: the generated blocks of ``docs/kb`` stay fresh and read the same on every machine. |
| `tests/unit/test_kernel.py` | 8 | (no docstring) |
| `tests/unit/test_kernel_text.py` | 8 | Text outlines through OCCT (``jjcad.kernel.text``, Phase 2 chunk 4 item 4). |
| `tests/unit/test_layout_store.py` | 6 | The layout file: atomic writes, validation, screen choice, fitting. |
| `tests/unit/test_logging.py` | 4 | (no docstring) |
| `tests/unit/test_meshes.py` | 2 | The benchmark mesh: at least one million triangles, built quickly, deterministic. |
| `tests/unit/test_migrations.py` | 17 | The migration chain (rule 6). Version 1 had no predecessors, so the first test exercises the machinery with a stand-in version 0; chunk 3's bump to version 2 (expressions and parameters) opens the committed schema 1 samples ``tests/data/box_v1.jjcad`` and ``tests/data/unsolvable_sketch.jjcad``; chunk 4's bump to version 4 (the new sketch types) opens ``tests/data/sketch_v3.jjcad``. |
| `tests/unit/test_naming.py` | 6 | (no docstring) |
| `tests/unit/test_parameters.py` | 11 | ``Document.parameters`` v2 (Phase 2 chunk 3 item 3): expression records with a dependency graph, the commands that set, rename and delete parameters, model parameters owned by sketch dimensions, document-wide d-numbers, and the Phase 0 numeric path still working. |
| `tests/unit/test_plugins.py` | 8 | Plugin load, register a command, unload (Phase 0 roadmap test). |
| `tests/unit/test_registry_ui.py` | 7 | UI contributions in the registry: owner tracking, slots, listeners. |
| `tests/unit/test_sample.py` | 3 | The sample part behind ``python -m jjcad --sample``. |
| `tests/unit/test_selection.py` | 3 | Selection helpers (no Qt): kinds, descriptions, filters. |
| `tests/unit/test_session.py` | 7 | Session: UI-invoked commands, undo events, document lifecycle. |
| `tests/unit/test_step.py` | 17 | STEP import through the worker process (headless). |
| `tests/unit/test_thumbnail.py` | 3 | Thumbnail plumbing without a viewer: the placeholder is written, a given PNG is stored as is, and ``read_thumbnail`` gets it back. |
| `tests/unit/test_tool_subtypes.py` | 1 | API 1.9 ``register_tool_subtype`` (Phase 2 chunk 4 item 8): the sketch plugin puts its rectangles and circles in groups through the public API, an add-on's tool joins a group in its order and leaves with its plugin, and a call without a group is refused. |
| `tests/unit/test_undo.py` | 7 | (no docstring) |
| `tests/unit/test_units.py` | 7 | (no docstring) |

882 test functions in 135 modules (parametrised cases multiply them; the run's count is the one `pytest` prints).

Modules that need a real OpenGL view and must never skip on Windows (`tests/conftest.py`, `GL_TEST_MODULES`): `test_viewer`, `test_shortcuts`, `test_unsaved`, `test_layout`, `test_relaunch`, `test_menu_ticks`, `test_picking`, `test_picking_scale`, `test_screenshot`, `test_e2e_window`, `test_selection`, `test_thumbnail`, `test_step_open`, `test_benchmark`, `test_status_bar`, `test_save`, `test_marking_menu`, `test_command_search`, `test_box_selection`, `test_sketch_chunk1`, `test_sketch_timing`, `test_unsaved_sketch`.
<!-- kb:generated end:test-inventory -->

## 3. Running the tests

From the repo root inside `.venv` (`CLAUDE.md`, "Commands"):

| What | Command |
|---|---|
| Everything, as CI runs it | `pytest` (the Actions step runs `python -m pytest -v`, `.github/workflows/tests.yml:55`) |
| Everything, locally, the way every local full run is made since session 4d | `$env:PYTHONPATH = "tools\spikes\canvas_grab"; $env:TRACE_DIAG_LOG = "<a log path>"; .venv\Scripts\python.exe -m pytest -p trace_diag`, then remove `PYTHONPATH` (`tools/spikes/canvas_grab/README.md:18`; `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4d)") |
| The fast headless part | `pytest tests/unit tests/golden tests/regen` |
| The sketch UI tests on the runner's small screen | `$env:JJCAD_TEST_SCREEN = "1024x728"; pytest tests/ui` (section 6) |
| The KB's staleness test | `pytest tests/unit/test_kb_gen.py` (section 11) |

<!-- kb:generated start:pytest-options -->
| Option | Value |
|---|---|
| `testpaths` | `tests` |
| `addopts` | `--basetemp=.pytest_tmp` |
| `qt_api` | `pyside6` |
| `qt_log_level_fail` | `WARNING` |
| `markers` | `real_dialog: the test answers the over-constraint dialog itself (tests/ui/sketch/conftest.py clears the auto-answer before the body)` |
<!-- kb:generated end:pytest-options -->

`--basetemp=.pytest_tmp` puts every temporary folder in the repo, wiped each run, because a folder an elevated process made under `%TEMP%\pytest-of-<user>` is unusable afterwards (`pyproject.toml:45-48`); screenshots go to `test-output/`. Both are ignored by git (`CLAUDE.md`, "Commands").

**The trace plugin** (`tools/spikes/canvas_grab/trace_diag.py`): an intermittent failure of three canvas-grab tests (the *canvas-grab fault*) is still open under the stop rule; the plugin records, per test, the canvas resizes, painted frames, projections, presses and grabs, and writes its log and two PNGs **only for a failing test** (`tools/spikes/canvas_grab/README.md:7`). A clean run writes nothing: "no trace written" is part of a local run's result. Its first full use this session: `1225 passed in 284.19s`, no skip, no trace (2026-10-23, `kb-build @ dbafa88`).

## 4. The platform, the OpenGL guard and Qt warnings

`tests/conftest.py`:

- **Platform** (lines 27-34): the native `windows` Qt platform on Windows, so tests use the real window system and style; `xcb` on Linux with a display; `offscreen` otherwise; `QT_QPA_PLATFORM` overrides.
- **Viewer tests never skip on Windows** (lines 36-38, 77-87): the modules in `GL_TEST_MODULES` need a real OpenGL view and may skip only where there is none; on Windows a skip of one of them is turned into a failure, "Viewer tests must not skip on Windows", so a broken viewer cannot pass quietly.
- **The surface format** is set before pytest-qt makes the `QApplication` (lines 41-48), as the app does ([01-architecture.md](01-architecture.md) section 3).
- **Qt warnings fail tests** (`pyproject.toml:50-52`, `qt_log_level_fail = "WARNING"`). Only the offscreen platform's own messages are ignored, and only when that platform is in use (lines 50-74); nothing is ignored on Windows.
- **App data is isolated per test** (lines 90-92): `JJCAD_DATA_DIR` points at a fresh temporary folder, so no test reads or writes the real `%LOCALAPPDATA%\JJCAD`.

## 5. The UI fixtures and helpers

| Piece | Where | What it does |
|---|---|---|
| `window`, `canvas`, `session`, `manager` | `tests/ui/conftest.py:41-112` | the built-in solid, shell and viewer plugins in the global registry; the real `MainWindow` sized from the real screen, shown, exposed and activated; the canvas with a live OpenGL scene |
| the sketch fixtures and pixel helpers | `tests/ui/sketch/conftest.py:1-9, 38-54, 90-260` | the four plugins and the sample document; `click`, `drag`, `key`, `move_to` (QTest input, never the real pointer); `at` (a sketch millimetre point to a canvas pixel); `grab_canvas`, `pixel`, `is_sketch_blue`, `coverage` (judging the screen grab in colour bands, so Mesa and NVIDIA both pass) |
| the over-constraint dialog's answer | `tests/ui/sketch/conftest.py:68-87` | the dialog is answered "Create driven" without showing (`DIALOG_ANSWER`), and each answer recorded, so a surprise over-constraint never blocks the run; a test that wants the real box is marked `@pytest.mark.real_dialog` (declared in `pyproject.toml:53-55`) |
| the modal watchdog | `tests/ui/watchdog.py:1-10`; autouse in `tests/ui/conftest.py:26-38` | a modal box left open 10 s (`JJCAD_MODAL_TIMEOUT`, line 20) is closed and the test fails naming it, instead of the run hanging (run 117 hung 33 minutes) |
| the real pointer | `tests/ui/real_pointer.py:1-8` | for the one Phase 1 test that must move the real OS pointer (`tests/ui/test_e2e_window.py`): a wait that runs out says what took the pointer (moved, another window in front, a window over the canvas); its own proof is out of the suite, `tools/spikes/canvas_grab/real_pointer_proof.py` |
| image comparison | `tests/ui/imagecompare.py:1-17` | renderer-tolerant: the silhouette's overlap with the golden at least 0.97 (`MIN_IOU`, line 25) plus a coarse grid of mean colours; `JJCAD_UPDATE_GOLDEN=1` rewrites the golden, said in the commit (`docs/status/phase-1.md`, Phase 1 decisions, "Screenshot comparison") |
| a simulated screen | `tests/ui/conftest.py:58-66` | a smaller display for layout tests, clamped to the real one: smaller is allowed, larger never (Windows clamps a too-large window and Qt warns) |

No new test moves the real pointer (the chunk 4 approved build order; `docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4e)", item 1): anyone at the mouse during a run would disturb it.

## 6. The 1024 x 728 rule

The Actions runner's screen is smaller than Dwayne's (about 1044 px wide, `docs/status/phase-1.md`, Phase 1 decisions, "Layout tests never depend on the real display size"), so its canvas is smaller and geometry clicked in whole pixels lands differently. `JJCAD_TEST_SCREEN=1024x728` makes the sketch UI tests build their window for that screen on a bigger display (`tests/ui/sketch/conftest.py:57-65`, used at line 93; also `test_sketch_window_fits_screen.py` and `test_sketch_chunk3_value_box.py`). A change to a menu, dock, panel or toolbar is run that way before it is pushed, and the session's record says so (for example `docs/status/phase-2-chunk-4-decisions.md`, session 4f fix 1: "the whole UI suite at 1024x728 (a panel changed) 333 passed"). The toolbar's overflow at a narrow width is one problem this rule caught ([07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md), B6).

## 7. Timing limits

`CLAUDE.md`, working rules: a timing limit takes the benchmark's two tiers, a loose limit on a software renderer and the tight one on a GPU, or is measured against a baseline taken in the same run, and the figure is printed every run.

- **Two tiers by renderer**, copied from `tests/ui/test_benchmark.py:31-47`: 30 fps on a GPU, 2 fps and a 1 s worst frame on a software renderer (half the runner's slowest measured figure), the renderer read from the canvas and matched against `SOFTWARE_RENDERERS` (`"llvmpipe"`, `"softpipe"`, `"swrast"`, ...). The box-selection test reuses `is_software_renderer` (`tests/ui/test_box_selection.py:38, 46-51, 242-267`).
- **Two tiers by machine**: the dimension-chain test uses the loose limit when `GITHUB_ACTIONS` or `CI` is set (`tests/unit/sketch/test_dimensions.py:32, 440-441`).
- Every limit was set after a spike measured the real figure on this PC, never guessed (the archives under `docs/status/`, each chunk's "spikes" section; [05-scripts-and-tools.md](05-scripts-and-tools.md)).

## 8. The Windows Actions run

`.github/workflows/tests.yml`, on every push and pull request:

1. `windows-latest`, Python 3.12, `pip install -e .[dev]` (lines 15-24).
2. Mesa (llvmpipe) 26.2.4 from pal1000/mesa-dist-win gives the GPU-less runner real OpenGL 4.5: the archive is cached, its SHA-256 checked against the pinned value (computed on 2026-10-11; the project publishes none) and its three DLLs copied next to `python.exe` (lines 7-12, 26-48).
3. `python -m pytest -v` with `GALLIUM_DRIVER=llvmpipe` and a 30-minute limit, so a hang is stopped by the runner (lines 50-58). The workflow's comment says a whole run takes about 11 minutes; run 216's tests took 887.97 s and the whole run 16 min 15 s.
4. `test-output/` is always uploaded as the artifact `screenshots-windows` (lines 60-68).

**Reading a run**: `gh run list --branch <branch> --limit 3` gives the run ID and result; `gh run view <id> --log | findstr "passed"` gives the count line, which is the evidence quoted in `STATUS.md` (for example `1225 passed in 887.97s` for run 216 on `dbafa88`). A red run's cause is read from `gh run view <id> --log-failed`, or the whole log for a cancelled run.

**The red-run rules** (`CLAUDE.md`, working rules): push after every commit and wait for that commit's run to finish green before pushing the next (work continues locally meanwhile); when a run goes red the next commit fixes it, its message names the run, and it is never folded into a feature commit; `STATUS.md` and its archives under `docs/status/` record every red or cancelled run with its cause (each chunk's archive has the list, for example the chunk 3 fix session's runs 117 to 123); a branch merges only on a green final run.

## 9. The hands-on check

The last test of each chunk, before Dwayne's own: `tools/handson_check.py` launches the real app and performs the chunk's checklist with real OS input, judging every step from screenshot pixels and Windows OCR (`tools/handson_check.py:1-16`; how to run it and its quirks are in [05-scripts-and-tools.md](05-scripts-and-tools.md)).

- **The probe**: the app, started with `JJCAD_HANDSON_RECTS` naming a file, writes the screen rectangles of its widgets to it every 100 ms (`jjcad/ui/handson_probe.py:1-26`). The script reads it only to know *where* to click and what to crop; every verdict comes from the screenshots, never from the probe.
- **Verdicts** (`tools/handson/driver.py:297-316`): a step starts PASS; any failed check makes it FAIL; a check that needs a person makes it NEEDS-HUMAN (and a FAIL does not override a NEEDS-HUMAN). **Confirm rows** (behaviours built to the reference's stated expectation that research could not settle) are NEEDS-HUMAN by design.
- **The report**: `handson_out/<chunk>/REPORT.md` with every screenshot beside it (`driver.py:488-502`). `handson_out/` is not tracked by git; the reports live on Dwayne's PC only.
- Before a chunk is called done, every verdict is reviewed screenshot by screenshot (`CLAUDE.md`, standing rules). Session 4e's review found a false PASS that way (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4e)", item 2: step 4's before-pause shot).

### 9.1 How to read a REPORT.md

The head says when it ran and with what (screen size, fail-safe, notes such as "Confirm rows are NEEDS-HUMAN by design"). Then one table row per step with six columns (`driver.py:492-496`):

| Column | Holds |
|---|---|
| Step | the checklist step number |
| Action | what the script did, in keys and clicks |
| Expected | what should be on screen, with the reference section or fix it comes from |
| Observed | one line per check: `ok: ...` or `FAIL: ...` with the measured figure (pixel counts, OCR text), `needs a human: ...` for a Confirm row, and plain notes |
| Verdict | **PASS**, **FAIL** or **NEEDS-HUMAN** |
| Screenshots | links to the PNGs beside the report; open each one against its row |

The last line totals the verdicts. The reports on this PC (local, not in git; path, run date, totals):

| Report | Run | Totals |
|---|---|---|
| `handson_out/chunk5/REPORT.md` | 2026-10-17 07:14 | 12 PASS, 0 FAIL, 1 NEEDS-HUMAN |
| `handson_out/p2c1/REPORT.md` | 2026-10-17 17:35 | 10 PASS, 0 FAIL, 8 NEEDS-HUMAN |
| `handson_out/p2c2_run3_full/REPORT.md` | 2026-10-17 21:08 | 10 PASS, 1 FAIL, 10 NEEDS-HUMAN (an earlier run kept beside the final one) |
| `handson_out/p2c2/REPORT.md` | 2026-10-18 07:21 | 11 PASS, 0 FAIL, 10 NEEDS-HUMAN |
| `handson_out/p2c3/REPORT.md` | 2026-10-18 20:42 | 7 PASS, 0 FAIL, 14 NEEDS-HUMAN |
| `handson_out/p2c4/REPORT.md` | 2026-10-22 20:36 | 17 PASS, 0 FAIL, 22 NEEDS-HUMAN |

`handson_out/colours/` and `handson_out/diag_c2/` hold screenshots from diagnostic runs and no report. The local `p2c3` report's totals differ from `STATUS.md`'s chunk 3 record ("8 PASS, 0 FAIL, 13 NEEDS-HUMAN"); the report on disk may be from a later partial rerun. Unknown: check `handson_out/p2c3/REPORT.md` against `docs/status/phase-2-chunk-4.md`, "Next step", chunk 3 session 3.

## 10. How to add a failing test for a fix

`CLAUDE.md`, working rules: a new test counts only once it has been seen failing, with the fix reverted or the feature stubbed out, and the commit message says so. The cautionary case: the chunk 2 undo test checked an attribute that did not exist and passed for a week without testing anything.

1. **Find the root cause first** and say it (`CLAUDE.md`, standing rules). A throwaway probe or spike measures the behaviour before any limit is written (`STATUS.md` records each, for example session 4f fix 2's headless spike).
2. **Write the test at the level the user meets the behaviour**: real QTest input on the real window judged on the screen grab for anything seen; headless for logic.
3. **See it fail**: stub the fix out (or keep the old code) and run the test. Mark every stub line with the word `STUB`, capture the run's output whole (PowerShell `Out-String`, never `Select-Object -First`, which kills the runner before its `finally` restores the files), restore the file, and check `git grep -n STUB -- jjcad tests` is empty (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4d)", Fix D).
4. **Apply the fix and see it pass**, at 1366 x 768 and, for a menu, dock, panel or toolbar change, at `JJCAD_TEST_SCREEN=1024x728`.
5. **Say so in the commit message**: which stub, what the test printed when it failed, what passes now. An example, from `git log` (`07482a0`):

```text
Seen failing first: test_empty_block_keeps_the_text_after_it against the
previous rewrite_text failed at `assert text.endswith(end marker + tail)`
(the file ended at the end marker, the tail gone). With the fix: 8
passed; the generator run twice on docs/kb changes nothing and --check
reads every block fresh.
```

6. The test goes in the same commit as the fix or feature it covers; a fix for a red run is its own commit naming the run (`CLAUDE.md`, working rules).

## 11. The KB's own test

`tests/unit/test_kb_gen.py` checks the knowledge base itself (10 tests): it fails when a committed generated block is stale (`test_every_committed_block_is_fresh`; the fix is `python tools/kb_gen.py` and a commit), checks that rendering twice gives the same text, that every registered command has a Fusion row in the generator's table (`test_fusion_table_matches_the_registered_commands`), that no block holds a machine-specific path (`test_blocks_carry_nothing_machine_specific`), and that the `--refs` re-check lists the hand-written `path:line` citations into changed files and nothing else (`test_refs_lists_the_hand_written_references_into_changed_files`, `test_cli_refs_prints_the_report_for_the_files_git_names`). It runs with the rest of the suite, so a commit that changes a command, menu or shortcut without regenerating the KB turns the run red.

The KB build's own Actions runs (branch `kb-build`, 2026-10-23, each green on its first attempt; the count is the `N passed` line read from its log; `main @ 55ad577` has 1217 tests):

| Run | Commit | What | Passed |
|---|---|---|---|
| 212 (39949380798) | `9431b9a` | the generator and its first 7 tests | 1224 |
| 213 (39951431368) | `07482a0` | the empty-block fix and its test | 1225 |
| 214 (39953453944) | `c2bdcf6` | pass 1: INDEX and 08 | 1225 |
| 215 (39963349075) | `b45f793` | pass 2: 02, 03-a, 03-b | 1225 |
| 216 (39965836015) | `dbafa88` | the pass 2 hand-off | 1225 |
| 217 (39990416654) | `cd47c78` | pass 3: 01, 04, 05, 09, 10 | 1225 |
| 218 (40014983503) | `398d1e3` | `kb_gen --refs` and its two tests | 1227 |
| 219 (40017031165) | `ec814c3` | pass 4: 06-a, 06-b, UPDATE | 1227 |
| 220 (40023721659) | `9f10bc0` | pass 5: the 07 library, the `CLAUDE.md` block, backlog P23 | 1227 |
| 221 (40029601358) | `5b7e93d` | pass 6: verification, the hand-off file deleted | 1227 |
