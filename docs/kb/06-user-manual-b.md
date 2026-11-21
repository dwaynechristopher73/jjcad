# User manual, part B: Intermediate

**Who this is for:** Dwayne once the first sketch works (part A): holding geometry with constraints and dimensions, typing exact values, using expressions and parameters, every sketch tool that exists, the command line, the document's units, and DXF and SVG in and out (section 12).
**Read this when:** a sketch has to come out at exact sizes, something will not move or will not stop moving, or you want to use a tool for the first time.

Back to [INDEX.md](INDEX.md). Related: [06-user-manual-a.md](06-user-manual-a.md) (Beginner), [03-command-reference-b.md](03-command-reference-b.md) (every sketch command with its evidence and Fusion section), [03-command-reference-a.md](03-command-reference-a.md) sections 4.1 to 4.6 (the tables of value boxes, snaps, constraints, dimension types, expression functions and units), [02-ui-map.md](02-ui-map.md) (where each control sits), [10-glossary.md](10-glossary.md).

How this part is written: as part A, every task is numbered steps naming the control and its key, what the screen shows, the common mistake and the evidence (a test on the real window, or a step of a hands-on report on Dwayne's PC: `handson_out/p2c2/REPORT.md` of 2026-10-18, `p2c3` of 2026-10-18, `p2c4` of 2026-10-22, not in git; the chunk 5 report `p2c5` is made at the chunk 5 close-out, so sections 7.11 to 7.18 cite its step numbers and the chunk 5 tests; `p2c6b` step N is a step of chunk 6b's script, `tools/handson/p2c6b.py`, whose report is `handson_out/p2c6b/REPORT.md`). The three tables between `kb:generated` markers are written by `python tools/kb_gen.py` from the app itself. Every task is **BUILT**; the Fusion side is **FUSION-REFERENCE §n** or **UNCONFIRMED** as marked (a *Confirm row* is a behaviour built to the reference's stated expectation that research could not settle; Dwayne accepted every one as stated, having no Fusion install, so they stay UNCONFIRMED). Code is cited by file and line, read at `phase-2-chunk-6b @ a6bc382` (2026-11-14). Unbuilt features sit only in the "Coming in Phase N" boxes.

Words explained the first time they appear: *constraint*, *badge*, *degrees of freedom*, *hollow dot*, *padlock*, *driving* and *driven dimension*, *fx:*, *value box*, *snap*, *inference*, *construction geometry*, *profile*, *parameter*, *expression*, *alias*. The glossary has them all.

## 1. Reading the sketch screen

Inside a sketch the canvas tells you the state of every piece ([02-ui-map.md](02-ui-map.md) section 5.5; `jjcad/ui/viewer/scene.py`; `docs/status/phase-2-chunk-2.md`, "Dwayne's hands-on check of chunk 2", finding 1 for the colours):

| What you see | Meaning |
|---|---|
| a line, arc or circle in the sketch **blue** | it can still move: *under-constrained* |
| a brighter, thicker blue | hovered (whiter) or selected (saturated, 4 px) |
| a **white** curve | fully held by constraints and dimensions: it cannot move |
| a **green** curve or point | pinned where it is by a Fix constraint (inserted DXF and SVG geometry arrives so, section 12) |
| a **red** curve | in conflict: a rule cannot be satisfied (only when a saved file that cannot be solved is opened; a conflicting constraint you add is refused instead) |
| a **dashed** curve | construction geometry (section 8) |
| a small grey pictogram beside a curve, a **badge** | one constraint the curve carries (a tangent sign, an equals sign, a vertical bar...); click it to select the constraint |
| a small ring at a curve's end, a **hollow dot** | a *free end*: joined to nothing |
| a shaded area | a closed *profile* (the area a solid tool will use in Phase 4) |
| the status bar's right end: "Sketch1: 5 degrees of freedom" | the number of independent ways the geometry can still move; "Sketch1: Fully constrained" when it is 0; "Over-constrained: d2 (45 mm) conflicts with d1 (40 mm)" names a conflict |
| the Browser's icon on the sketch row | a **padlock** when fully constrained, a quarter circle otherwise |
| a small cross at the sketch origin | the origin is hovered (the hover colour) or selected (the selection colour); it is a point you can pick for a dimension, a constraint, a pattern's centre, Scale's point or Move/Copy's pivot (since chunk 5, backlog P20) |

The grid's spacing follows the zoom (`jjcad/core/sketch/grid.py:19-20`) unless Grid Settings fixes it (section 9); the palette's Show check boxes hide badges, points, dimensions, the fill and construction geometry (section 9).

Evidence: `tests/ui/sketch/test_sketch_chunk2_feedback.py::test_determined_curve_goes_neutral_and_the_browser_shows_the_padlock` (line 88), `::test_unsolvable_sketch_loads_red_with_the_over_constrained_label` (65); `tests/ui/sketch/test_sketch_chunk2_badges.py` (lines 54-100); `handson_out/p2c2/REPORT.md` steps 1, 5, 8, 10. **BUILT**; **FUSION-REFERENCE §3** for the roles of the colours (the values are JJ CAD's); the red on load is U8 (**UNCONFIRMED**, accepted).

## 2. Selecting and dragging inside a sketch

1. Move the cursor over a line: it brightens. **Click** it: it turns the selection blue and the status bar's right side counts it ("1 Sketch Line selected"; "2 Sketch Lines selected"; a line and a point, "2 objects selected"; `jjcad/core/sketch/editor.py:462-473`). **Ctrl + click** a second line: both; **Ctrl + click** the first again: only the second; **Shift + click** adds too. **Esc** clears; the sketch stays open.
2. **Drag a box** right-to-left (dashed) across part of the drawing: every curve it touches is selected; left-to-right (solid): only curves wholly inside.
3. **Press** on a free end (a hollow dot) and **drag**: the line stretches live under the cursor; the other end stays. Release, then **Ctrl+Z**: it goes back in one step. Press on a circle's edge and drag: its radius changes; on its centre: it moves.
4. A point is picked before the curve under it (so a drag at a corner takes the corner); a point that is fully held does not move when dragged, and nothing is recorded.
5. **Right-click** on a sketch item: it is selected and the ring opens with the list under it filtered to what applies (section 3.5); inside a sketch a right-click never picks a body.
6. **Drag a free end onto another curve's end** and keep the button down: the endpoint marker shows on that end and the coincident glyph beside the pointer, as a drawing tool's pick shows them (the pointer within 8 px of an end, a centre, a fit point, a sketch point or the sketch origin). **Release**: the two ends are one corner with no hollow dot and no badge, the end you let go on staying where it was. **Ctrl+Z** takes the join and the drag back in one step; **Ctrl** held through the release joins nothing; right-click the corner, **Delete Coincident**, parts the two again (section 3.7).

Common mistake: dragging a curve that carries a Horizontal or a Fix: the drag is limited by the rules (the line stays level, the fixed point stays put); that is the point of constraints, not a fault. A drop the sketch cannot take (a line's end let go on its own other end, or a join that conflicts with a dimension) puts the geometry back where it was before the drag, leaves no undo step, and the status bar says why ("... was not joined and went back: two points of the same curve cannot be joined to each other").

Evidence: `tests/ui/sketch/test_sketch_chunk2.py` (lines 80-330: hover, click, Ctrl, Shift, boxes, point before curve, the right-click, the live drag as one undo step, a held point, the circle's edge and centre); `handson_out/p2c2/REPORT.md` steps 1 to 3; `tests/ui/sketch/test_chunk6b_drop_join.py` (lines 86 to 219: a drop that joins in one undo step, Ctrl, a refused drop, a line's end on its own start, a drop on a held point), `tests/unit/sketch/test_drop_join.py` and `handson_out/p2c6b/REPORT.md` step 35. **BUILT**; **FUSION-REFERENCE §6.9, §8**; the pick priority is U23 and the circle drags U22 (**UNCONFIRMED**, accepted); a point let go on a point joins it, as Autodesk's API `SketchPoint.merge` says a drag does (backlog P70, built by chunk 6b item F24, decision 287), and which of the two keeps its place, the reach, a refused drop, the joint's look and a curve's own two ends are U111 to U115 (**UNCONFIRMED**).

## 3. Constraints

A **constraint** is a rule the sketch keeps true whatever else moves. Some you add with the twelve tools of the Sketch tab's **Constraints** panel; most are written for you as you draw (section 3.8). Each tool picks one or two things and applies the rule; the tool then stays active for the next pair until **Esc**. A tool started with a valid selection already made applies at once (`jjcad/plugins/sketch/constraint_tools.py:1-20`). The full table with the picks each accepts is in [03-command-reference-a.md](03-command-reference-a.md) section 4.3.

### 3.1 The twelve tools

| Tool | Pick | Result |
|---|---|---|
| Horizontal/Vertical | one line, or two points | the line (or the pair) snaps to whichever axis is nearer |
| Coincident | two points, or a point and a curve | the second moves onto the first (the point onto the curve) |
| Tangent | two curves (a line and an arc or circle, or two curved ones) | they touch smoothly |
| Equal | two lines, or two arcs or circles | the second takes the first's length or radius |
| Parallel, Perpendicular, Collinear | two lines | the rule says it |
| Fix/UnFix | points or curves (several at once from a selection) | pinned where they are, drawn green; on fixed geometry the same tool unpins |
| Midpoint | a point and a line or an arc | the point moves to the middle of the line, or half way round the arc |
| Concentric | two circles or arcs | one centre |
| Curvature | a spline's end and a line or arc that meets it end to end | a smooth (G2) join (spline to spline is backlog P2) |
| Symmetry | two entities, then the mirror line or point | mirrored about it |

**FUSION-REFERENCE §9.2** for all twelve (the Fusion set); the pick orders (which one moves) are §14.10 and §14.11.

### 3.2 Make a line horizontal, then another vertical

1. Draw a zigzag of three lines (part A, section 7.2) with one nearly flat line and one nearly upright.
2. Click the flat line, then click **Horizontal/Vertical** (Constraints panel): the line snaps level; a badge (a short horizontal bar) appears beside it; the degrees-of-freedom count drops by one; the button stays highlighted, the tool still running.
3. Click the nearly upright line: it snaps vertical with its badge.
4. **Ctrl + click** a badge: it takes the selection colour and the constraint stays. Press **Esc**.

Common mistake: expecting a slanted line to become horizontal when it is nearer vertical: the tool takes the nearer axis; to force the other, Fix one end and drag the other first, or dimension the angle.

Evidence: `tests/ui/sketch/test_sketch_chunk2_constraints.py::test_constraints_panel_horizontal_vertical_tool_stays_active_and_takes_the_nearer_axis` (line 59); `handson_out/p2c2/REPORT.md` step 4. **BUILT**; the tool staying active and Ctrl+click on a badge are U24 (**UNCONFIRMED**, accepted).

### 3.3 Pin geometry with Fix, and fully constrain a sketch

1. Click **Fix/UnFix**, then click both ends of a line: each end turns green, a green dot, and stays where it is; the line itself keeps its own colour, since only what is itself fixed is drawn green (chunk 6b item F11).
2. Click **Fix/UnFix** again and click a green point: the green goes (UnFix).
3. Drag a box round the whole drawing, then click **Fix/UnFix**: every curve turns green, the status bar reads **Sketch1: Fully constrained** and the Browser's icon turns into the padlock. Click Fix on one line: it loses the green, the count and the icon revert.

Common mistake: fixing everything to get the padlock: it works, but a fixed sketch cannot be driven by dimensions later; the usual way is dimensions and relations (sections 4 and 6).

Evidence: `tests/ui/sketch/test_sketch_chunk2_constraints.py::test_fix_turns_geometry_green_and_counts_as_constrained_and_unfix_reverts` (line 202); `handson_out/p2c2/REPORT.md` steps 5 and 8; `tests/ui/sketch/test_chunk6b_fixed_point.py::test_a_fix_on_a_lines_end_greens_that_point_and_not_the_line` (line 43). **BUILT**; **FUSION-REFERENCE §9.2, §3**; a line whose two ends are fixed one by one keeping its own colour is U93 (**UNCONFIRMED**).

### 3.4 Equal and Coincident: which one moves

1. Click **Equal**, click a horizontal line, then a vertical one: the *second* takes the first's length (reference §14.11).
2. Click **Coincident**, click a rectangle's corner, then a circle's centre: the circle jumps to the corner (the second pick moves onto the first). **Ctrl+Z** puts it back.

Common mistake: picking in the wrong order and getting the wrong one resized or moved: the first pick is the one that stays.

Evidence: `tests/ui/sketch/test_sketch_chunk2_constraints.py::test_equal_resizes_the_second_pick_and_a_conflict_is_refused_naming_both` (line 103); `handson_out/p2c2/REPORT.md` step 6. **BUILT**; **FUSION-REFERENCE §9.2, §14.11**.

### 3.5 The right-click list offers only what fits

1. Click a line, **Ctrl + click** a second line, then **right-click** one of them: under the ring, after Delete, the list shows only the constraints valid for two lines (Equal, Parallel, Perpendicular, Collinear, Symmetry...) and none that needs a point or a circle (`jjcad/plugins/sketch/__init__.py:391-405`).
2. Click **Parallel** there: the two lines turn parallel, with a badge beside each.

Evidence: `tests/ui/sketch/test_sketch_chunk2_constraints.py::test_preselect_then_right_click_lists_only_the_valid_constraints_and_delete_coincident_splits_a_chain` (line 152). **BUILT**; **FUSION-REFERENCE §8, §12**.

### 3.6 When a constraint is refused

A constraint that cannot hold with the others is refused and nothing is added; the status bar names the constraints in the way, in plain English ("Vertical cannot be added: it conflicts with the Fix constraints on this line's two ends"; the form is `jjcad/core/sketch/editor.py:960` onwards, the words `editor.py:150-159` and `jjcad/core/sketch/describe.py`, since chunk 3 item 5). One that the sketch already satisfies is refused and gets no badge; since Phase 2.5 item E9 the words name what already sets it, "Already satisfied by the existing constraints (the Horizontal constraint on this line), so nothing was added" (`SketchEditor.REDUNDANT_NAMED`; the approved words alone where none can be named in time).

1. Fix both ends of a line. Click **Horizontal/Vertical** and click the two fixed points: nothing moves and the status bar names the two Fix constraints.
2. Click **Horizontal/Vertical** on a line that is already horizontal: the "Already satisfied" message, no badge.

Evidence: `handson_out/p2c2/REPORT.md` step 5 (the texts before chunk 3 named the constraints by ID; the plain-English form came with `710e719`, `docs/status/phase-2-chunk-2.md`, "Chunk 2 known issues"); `tests/ui/sketch/test_sketch_chunk2_constraints.py` line 103. **BUILT**; **FUSION-REFERENCE §9.3** for the refusal; the wording is U26 and a Confirm row (**UNCONFIRMED**, accepted).

### 3.7 Remove a constraint

1. Click a badge: it takes the selection colour. Press **Del**: the constraint is gone, the geometry is free again (the badge with it).
2. The joints of a chain carry no badge. Click the joint of two lines (the corner): it is selected; **right-click**, click **Delete Coincident**: the two ends come apart, each with its hollow dot.
3. Deleting a curve (click it, **Del**) deletes its constraints and dimensions with it.

Evidence: `tests/ui/sketch/test_sketch_chunk2_badges.py::test_badge_appears_is_hoverable_selectable_and_deletable` (line 54); `handson_out/p2c2/REPORT.md` step 6; `handson_out/p2c4/REPORT.md` step 8 (a polygon's badge deleted). **BUILT**; **FUSION-REFERENCE §6.8, §12, §14.9**.

### 3.8 Constraints written for you: snaps and inference

While a create tool runs, the cursor **snaps** to exact places and a small marker shows which: an endpoint or centre, a midpoint, the crossing of two curves, a point on a curve, the sketch origin. A dashed **tracking line** shows an alignment with a point you rested on. Beside the cursor a glyph (the badge's pictogram) says which constraint the click will write (`jjcad/plugins/sketch/tools.py:9-23`; the table of snaps and their precedence is [03-command-reference-a.md](03-command-reference-a.md) section 4.2).

1. Press **L**, move the cursor onto an arc's end: the endpoint marker and the coincident glyph appear. Hold **Ctrl**: both vanish (Ctrl gives no snap for that pick). Click the end and move on along the arc's direction: the tangent glyph; click: the new line leaves the arc smoothly with a Tangent badge.
2. Hold **Shift** over a line or an arc: the midpoint marker sits at its middle wherever the cursor is along it; click: a Midpoint badge. (With Line's first point placed outside an arc's or a circle's round, Shift over it makes the line tangent to it instead.)
3. Move onto the crossing of two lines: the intersection marker; a click there joins the point to both lines.
4. **Rest the cursor** on a line's endpoint for about half a second (the 400 ms *dwell* adds it to the tool's *inference set*), start a line elsewhere and move level with that endpoint: a dashed tracking line runs from it and the horizontal glyph shows; click: a Horizontal badge between the two points. Rest on a line's body, start a line and move nearly parallel to it: the parallel glyph, and a Parallel badge on the click.
5. In the Sketch Palette tick **Snap to grid**, then click two points off the grid lines: both ends land on grid crossings. An object snap still wins over the grid.
6. Press **L** and click where the two axes cross (the **sketch origin**), then a second point, **Esc**: the start has no hollow dot, because it is joined to the origin, and the count reads 2 degrees of freedom, not 4. Drag that start: it stays put; right-click it, **Delete Coincident**: it is free (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4g)", fix 6).

What each click writes: a coincident on a point (no badge) or a curve, a midpoint, two coincidents at an intersection, Concentric for a centre placed on a circle's centre, Tangent for Shift over a circle or a line leaving an arc along it, Horizontal or Vertical for an alignment, Parallel or Perpendicular; the grid writes nothing. Common mistake: fighting a snap: hold **Ctrl** for that click.

Evidence: `tests/ui/sketch/test_sketch_chunk4_inference.py` (lines 111-413); `tests/ui/sketch/test_sketch_chunk4_command_line.py::test_a_click_on_the_origin_and_a_typed_0_0_join_the_sketch_origin` (line 266); `handson_out/p2c4/REPORT.md` steps 2, 3, 13, 14. **BUILT**; **FUSION-REFERENCE §2.3, §9.3, §14.7**; the glyphs are U25, and the dwell, the grid yielding, tracking writing H/V and the origin's precedence (departure 38) are Confirm rows (**UNCONFIRMED**, accepted 2026-10-23).

## 4. Dimensions

A **dimension** is a size the sketch keeps: a length, a distance, an angle, a radius or a diameter, named `d1`, `d2`... A **driving** dimension sets the geometry (change its value and the sketch moves); a **driven** one, drawn in parentheses such as `(60)`, only reports a measure the other rules already fix. One tool makes them all, **Sketch Dimension** (**D**, Create panel): what you pick and where the cursor is choose the type (`jjcad/plugins/sketch/dimension_tool.py:1-30`).

| Picks | Dimension |
|---|---|
| one line, or two points | its length; cursor roughly perpendicular to the line: the aligned length; cursor out to the side: the horizontal or vertical extent |
| a point and a line | the perpendicular distance |
| two parallel lines | the distance between them |
| two non-parallel lines | the angle; where you place the text picks which of the four angles |
| a circle or arc | the diameter (right-click Radius for the radius) |
| a line or point and a circle | to the centre (right-click Pick Circle/Arc Tangent for the edge) |
| two circles or arcs | centre to centre (Pick Tangent: edge to edge) |

### 4.1 Dimension a line and set its length

1. Draw a rectangle. Press **D**, click its top side, move the cursor **straight up** and click: the dimension appears with its arrows and text (the measured width, say 28.144), and a small text box, the **value box**, opens over the text with the value selected. The status bar prompts at each step ("Click where the dimension text goes").
2. Type `60` and press **Enter**: the rectangle widens to 60 mm and the text reads 60. The tool is still running: press **Esc** to end it (or Enter with nothing typed).

Common mistakes: moving the cursor up and to the *side* before clicking: that zone gives the horizontal extent, which for a horizontal side is the same length, but for a slanted line is not the length you meant. A value box left open keeps the keyboard: finish it with Enter or Esc before pressing a tool key (letters typed go into the box, by design).

Evidence: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py::test_one_line_by_cursor_zone_with_the_preview_and_the_tool_repeats_until_escape_or_enter` (line 69); `tests/ui/sketch/test_sketch_chunk3_value_box.py::test_box_opens_on_placement_with_the_value_selected_and_enter_sets_the_dimension` (line 114); `handson_out/p2c3/REPORT.md` steps 1 and 2. **BUILT**; **FUSION-REFERENCE §10.1, §10.2**; the box opening at once (Edit dimension when created on by default) is U31, the pre-selected value U27, no dialog U30 (**UNCONFIRMED**, accepted).

### 4.2 An over-constrained dimension: create it driven

1. Press **D**, click the same top side again, move the cursor up and to the right at a slant, and click. A box titled **Over-constrained sketch** says, in Fusion's words: "This dimension would over-constrain the sketch. Create a Driven dimension instead?" with **Create driven** and **Cancel** (`jjcad/plugins/sketch/controller.py:52-53, 544-566`).
2. Click **Create driven**: the new dimension appears in parentheses, `(60)`, with no value box (there is nothing to type: it follows the geometry). **Cancel** makes nothing and leaves the tool running.
3. Click the `(60)` text (selected), **right-click**, click **Toggle Driving**: it would now drive, and the earlier 60 is the one that is redundant. Right-click, **Toggle Driven** to put it back.

Common mistake: wanting a driven dimension from the start: right-click **before** the placement click and choose **Driven/Driving** in the list (section 4.4).

Evidence: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py::test_over_constraining_dimension_is_created_driven_with_the_warning_and_toggle_driving_from_the_list` (line 289); `handson_out/p2c3/REPORT.md` step 2. **BUILT**; **FUSION-REFERENCE §9.3, §10.3**; the wording is U26 (**UNCONFIRMED**, accepted).

### 4.3 Circles: diameter or radius

1. Press **D**, click a circle, click to place: a diameter dimension, `Ø20`; type `8`, Enter: the circle shrinks.
2. Press **D**, click the circle, **right-click** before placing: the list offers **Radius/Diameter** and the other overrides; click **Radius**, then click to place: a radius dimension, `R4`; on a circle already sized it comes through the over-constrained box as `(R4)`.

Evidence: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py::test_circle_diameter_right_click_radius_before_placing_only_and_driven` (line 210); `handson_out/p2c3/REPORT.md` step 6. **BUILT**; **FUSION-REFERENCE §10.1**.

### 4.4 The right-click overrides, and what cannot change after placing

Before the placement click, a right-click lists: **Radius/Diameter**, **Driven/Driving**, **Pick Circle/Arc Center/Tangent** (measure to a circle's centre or its edge), **Aligned**, **Horizontal**, **Vertical** (lock the zone), **Diameter to centreline** (twice the distance from a point to a centerline, for turned parts). After the placement click none of them is offered: to change a dimension's type, delete it and make it again (reference §14.12).

Evidence: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py::test_line_to_circle_centre_by_default_pick_tangent_to_the_edge_and_the_horizontal_lock` (line 348), `::test_two_lines_angle_by_text_position_parallel_lines_and_point_to_line` (151); `handson_out/p2c3/REPORT.md` step 10 (two circles centre to centre, a Confirm row). **BUILT**; **FUSION-REFERENCE §10.1, §14.12**.

### 4.5 Edit, move and delete a dimension

1. **Double-click** a dimension's text: its value box opens with the value selected. Type a new number and **Enter**: the geometry follows. **Esc** keeps the old value, and so does **Enter** with nothing typed: the box shows the value rounded to 3 decimals of a millimetre or 4 of an inch, which is never written back (chunk 6 item X16, S171).
2. Type `3/8 in` and Enter: the dimension reads `fx: 9.525` (three eighths of an inch in millimetres; a bare number is in the document's unit: mm, or the unit Change Active Units sets, section 12.1). Type `-5`: refused with "A distance must be greater than zero" and the box stays open.
3. **Drag** a dimension's text: it moves (one undo step). Click a text and press **Del**: the dimension is gone. If another dimension's or a parameter's expression named it, that expression becomes its value, the geometry unchanged, and the status bar says so ("d2 used d1 and now holds its value, 40 mm"); a tool that removes a dimension (Trim, Extend, Break, Scale...) does the same, and one Ctrl+Z brings every expression back (decision 176, X16; Confirm row U78).

Common mistake: pressing a tool letter while the box is open: it is typed into the box (no tool starts), by design, so that `d1 / 2` can be typed.

Evidence: `tests/ui/sketch/test_sketch_chunk3_value_box.py::test_escape_keeps_the_measured_value_a_unit_a_name_an_expression_and_name_equals_value`, `::test_enter_on_an_untouched_new_dimension_keeps_the_measured_value_in_an_inch_design`, `::test_tool_letters_typed_into_the_box_stay_letters_and_open_no_tool_or_search`; `tests/ui/sketch/test_sketch_chunk3_dimensions.py::test_dimension_text_is_hoverable_selectable_deletable_and_its_drag_is_one_undo_step`, `::test_del_on_a_dimension_another_names_gives_that_one_its_value_and_says_so`, `::test_ctrl_o_on_a_file_naming_a_missing_dimension_says_what_it_did_in_the_status_bar`; `tests/unit/sketch/test_removed_dimension.py` (a tool's removal across sketches and parameters, undo and redo; a file naming a missing dimension); `handson_out/p2c3/REPORT.md` steps 3 and 10. **BUILT**; **FUSION-REFERENCE §10.2, §10.4**; the drag is U28 and `3/8 in` U29 (**UNCONFIRMED**, accepted); the refusal of a negative value is a JJ CAD Confirm row.

### 4.6 Dimensions after Finish Sketch

1. Click **Finish Sketch**: the dimensions are hidden in the model view.
2. **Right-click** the sketch's row in the Browser and tick **Show Dimensions**: they appear, and the choice is saved with the file.
3. **Double-click** a shown dimension's text outside the sketch: its value box opens; Enter applies the change without entering the sketch.

Evidence: `tests/ui/sketch/test_sketch_chunk3_value_box.py::test_finish_hides_the_dimensions_until_the_browser_shows_them_and_a_double_click_reopens_one_outside_the_sketch` (line 286); `handson_out/p2c3/REPORT.md` step 9; `docs/status/phase-2-chunk-4.md`, session 4g checklist item 3. **BUILT**; **FUSION-REFERENCE §1, §10.2**.

## 5. Typing exact sizes while you draw: the value boxes

Once a create tool has its first point, small text boxes sit beside the cursor: **Length** and **Angle** for a line, **Width** and **Height** for a rectangle, **Diameter** for a circle, **Radius** for the tangent arc while it is dragged (the list per tool is [03-command-reference-a.md](03-command-reference-a.md) section 4.1). The keyboard is in the first box with its live value selected, so typed digits replace it with no click (`jjcad/ui/value_box.py:1-21`; `jjcad/plugins/sketch/tools.py:42-54`).

1. Press **L**, click a start point, type `30`: the digits appear in the Length box. Press **Tab**: a **padlock** is drawn beside the 30 (the value is locked) and the keyboard moves to Angle. Move the cursor around: the line stays 30 mm long and only its angle follows. Click: a 30 mm line with a driving dimension reading 30.
2. Press **L**, click, type `30`, **Tab**, `45`, **Tab**: both boxes locked; press **Enter** (or click): a 30 mm line at 45 degrees with two dimensions.
3. Press **L**, click two points without typing: a line with no dimension at all. Press **Esc**.
4. **Shift+Tab** goes back to the previous box (its lock stays); clearing a typed value drops the lock; **Esc** with something typed exits the tool and drops the rubber band; **Enter** commits what is typed and lets the rest follow the cursor until the click.
5. The same with **R** (`40`, Tab, `25`, click: a 40 x 25 rectangle with two dimensions), **C** (`12`, Enter: a Ø12 circle), and the press-drag tangent arc (type `10` during the drag: R10).

Common mistakes: Tab without typing only moves on and locks nothing. A typed value becomes a driving dimension; a value you merely watched in the box does not. Tool letters typed into a box stay letters.

Evidence: `tests/ui/sketch/test_sketch_chunk3_tool_boxes.py` (lines 91-404); `handson_out/p2c3/REPORT.md` steps 7 and 8. **BUILT**; **FUSION-REFERENCE §4, §14.4**; the first box focused and Shift+Tab are U9 and U10 (**UNCONFIRMED**, accepted).

## 6. Expressions and parameters

A dimension or a parameter can hold an **expression** instead of a number: `width / 2`, `2 in`, `3/8 in`, `60 deg`, `d1 * 2 + 3 mm`, `max(d1, 10)`. The dimension's text then starts with **fx:** (`fx: 25.4`) to say its value is computed. Units: `mm`, `cm`, `m`, `in` (or `"`), `ft`, `yd`, `mil`, `micron` for lengths, `deg`, `rad`, `grad` for angles; a bare number is in the document's display unit (mm, or the unit Change Active Units sets, section 12.1). The functions (`sin`, `cos`, `sqrt`, `round`, `max`, `min`, `if`...) and units are tabled in [03-command-reference-a.md](03-command-reference-a.md) section 4.6 (`jjcad/core/expressions.py`). While a value box is open, clicking another dimension's text inserts its name at the caret (`jjcad/ui/value_box.py:16-17`).

### 6.1 A user parameter that drives a dimension

A **parameter** is a named value: *user parameters* are the ones you add (the sample part has L, W, H and R); *model parameters* are every dimension, listed under its sketch as d1, d2... and renamable.

1. Click **Change Parameters** (the Solid tab's Modify panel; in a sketch, **MODIFY** > **Change Parameters**): the **Parameters** dialog opens over the canvas, a window of its own, with the columns Name, Unit, Expression, Value, Comments, an **Automatic Compute** check box (ticked), **Apply**, **Add**, **Delete** and **OK** (`jjcad/plugins/sketch/parameters_panel.py`; chunk 6b item F10, decision 230). The sketch stays open behind it and updates as you edit; the rest of the window waits until the dialog closes (OK, Esc or its close button), as Fusion's.
2. Click **Add**: a new row with the Name cell in edit. Type `width`, press **Tab**, type `2 in`, press **Enter**: the row reads width, mm, 2 in, 50.8 (the Value is the number alone, in the design's unit).
3. Click **OK**; **double-click** a dimension's text on the canvas, type `width / 2`, Enter: the side becomes 25.4 mm and its text reads `fx: 25.4`; the Model Parameters row for that dimension shows the expression.
4. Open Change Parameters again; double-click width's Expression cell, type `3 in`, Enter: the rectangle grows on screen without touching the sketch; the dimension reads `fx: 38.1`.
5. Rename: double-click a model parameter's Name cell (say d9), type `side`, Enter: the row reads side and every expression that used d9 now reads `side / 2`. A rename keeps the dimension itself.
6. Select a user parameter row and click **Delete** (or press Del): refused in plain English while any expression uses it; otherwise removed. (A dimension another expression names can be deleted in its sketch: section 4.5.)
   Each user parameter has its own **Unit**, picked from its Unit cell's list (mm, cm, m, in, ft, yd, mil, micron, deg, rad, grad, Text, No unit), a new one starting in the document's unit (chunk 6b item N7). The **Value** column is the number alone in the design's unit, an angle in degrees, whatever the row's own Unit: a `25 cm` row of an inch design reads `9.8425` (item F16, decision 278). A bare number typed in a row's Expression takes the row's own unit, the table writing it after the number: 25 in a cm row reads `25 cm` (item F2, decision 201); inside a longer expression such as `2 * 3` a bare number is read in the document's unit. Picking another Unit keeps the expression, so the value stays; a plain number picked to a Unit of another kind keeps its figure and takes that unit (`45 mm` picked to deg reads `45 deg`). A **Text** row keeps what you type as text in single quotes. A dimension's row keeps Unit mm or deg whatever the document's unit (chunk 6 item X17, S175); its Value reads in the design's unit like any other (item F16).
7. Untick **Automatic Compute**: edits are shown in italics and applied together on **Apply** or **OK**; Esc closes the dialog with them still waiting.

Common mistakes: a name already in use, or one that is not a plain word, is refused in the status bar and the cell goes back. Clicking the canvas or a tool with the dialog open: nothing happens until it closes, as in Fusion (decision 230). A cell being edited keeps tool letters, and a row merely clicked starts no tool either while the dialog is open (before chunk 6b item F10 the table was a dock and **L** started Line).

Evidence: `tests/ui/sketch/test_sketch_chunk3_parameters.py` (lines 135-305: the table from the Sketch tab, add by typing, expressions, rename, delete, Automatic Compute, tool letters in a cell, the Solid tab's button, the unsaved-changes prompt after an edit); `tests/ui/sketch/test_sketch_chunk4_parameters.py` (a rename followed on screen, a row clicked then a tool letter); `tests/ui/sketch/test_chunk6b_parameters_dialog.py` (the dialog over the canvas, modal, OK and Esc); `handson_out/p2c3/REPORT.md` steps 4 and 5; `handson_out/p2c4/REPORT.md` step 15. **BUILT**; **FUSION-REFERENCE §10.4, §10.5**; Favorites, search, sort and CSV are **PLANNED** (backlog P12).

## 7. Every sketch tool

The Create panel's drawing tools, in the order of its drop-down (the Create panel's Mirror and the two patterns, and the Modify panel's tools, are sections 7.11 to 7.18). Since chunk 6b item N22 the Sketch tab's panels are Fusion's: the row shows icons alone (Create's Line, 2-Point Rectangle, Center Diameter Circle, Fit Point Spline, Mirror and Sketch Dimension; Modify's Fillet, Trim and Offset; the twelve constraints; Select), and under them each panel's name with a down arrow (**CREATE**, **MODIFY**, **CONSTRAINTS**, **INSERT**, **SELECT**). A click on a name opens the drop-down of every tool of that panel, those with no icon on the row among them, and a family (Rectangle, Circle, Arc, Polygon, Slot) is a submenu of it: this manual writes such a tool as **CREATE** > **Rectangle** > **3-Point Rectangle**. The row never scrolls: in a window too narrow for it, icons hide from the right end of the longest panel first and their tools stay in the drop-down. While a tool of a family runs, the Sketch Palette's **Feature Options** drop-down lists the family and switching there starts the other type in place of the running one, dropping the picks so far (`jjcad/plugins/sketch/palette.py:188-218`). A tool with an icon on the row lights it while it runs; a tool run from a drop-down lights none (U34). The **Select** icon is lit while no tool runs, and a click on it ends the running tool as Esc does (decision 268). Every create tool repeats until **Esc** or **Enter**; every click takes its snap's constraint (section 3.8); every typed value becomes a dimension (section 5). The evidence for each tool is the `p2c4` report (2026-10-22) and the chunk 4 UI tests, and for the panels and their drop-downs `tests/ui/sketch/test_toolbar_panels.py` (lines 131 to 267) and `handson_out/p2c6b/REPORT.md` step 26 (backlog P26, built; the drop-downs' order, Select and the narrow window are U102, **UNCONFIRMED**); the full entries with Fusion sections and departures are [03-command-reference-b.md](03-command-reference-b.md) sections 2 to 10 and, for the modify tools, section 13.

<!-- kb:generated start:feature-options -->
Group `arc`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 8 | 3-Point Arc | `arc.3point` | `sketch.arc` |
| 9 | Center Point Arc | `arc.center` | `sketch.arc.center` |
| 10 | Tangent Arc | `arc.tangent` | `sketch.arc.tangent` |

Group `circle`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 3 | Center Diameter Circle | `circle` | `sketch.circle` |
| 4 | 2-Point Circle | `circle.2point` | `sketch.circle.2point` |
| 5 | 3-Point Circle | `circle.3point` | `sketch.circle.3point` |
| 6 | 2-Tangent Circle | `circle.2tangent` | `sketch.circle.2tangent` |
| 7 | 3-Tangent Circle | `circle.3tangent` | `sketch.circle.3tangent` |

Group `polygon`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 11 | Circumscribed Polygon | `polygon.circumscribed` | `sketch.polygon` |
| 12 | Inscribed Polygon | `polygon.inscribed` | `sketch.polygon.inscribed` |
| 13 | Edge Polygon | `polygon.edge` | `sketch.polygon.edge` |

Group `rectangle`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 0 | 2-Point Rectangle | `rectangle` | `sketch.rectangle` |
| 1 | 3-Point Rectangle | `rectangle.3point` | `sketch.rectangle.3point` |
| 2 | Center Rectangle | `rectangle.center` | `sketch.rectangle.center` |

Group `slot`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 14 | Center to Center Slot | `slot.center_to_center` | `sketch.slot` |
| 15 | Overall Slot | `slot.overall` | `sketch.slot.overall` |
| 16 | Center Point Slot | `slot.center_point` | `sketch.slot.center_point` |
| 17 | 3-Point Arc Slot | `slot.3point_arc` | `sketch.slot.3point_arc` |
| 18 | Center Point Arc Slot | `slot.center_point_arc` | `sketch.slot.center_point_arc` |
<!-- kb:generated end:feature-options -->

### 7.1 Line: three things part A did not cover

1. **Tangent to a circle**: press **L**, click a start, hold **Shift** and click on a circle: the line ends at the tangent point and gets a Tangent badge.
2. **Continuing a curve**: start a line on the end of an arc (or a spline, or an exploded letter's curve) and move on along it: the tangent glyph, then a Tangent badge (backlog P17, built).
3. **Typed points**: see section 10.

Evidence: `tests/ui/sketch/test_sketch_chunk4_inference.py::test_a_line_started_on_a_free_curves_end_shows_the_tangent_glyph_and_writes_tangent_none_with_ctrl` (line 344); `handson_out/p2c4/REPORT.md` step 2. **BUILT**; **FUSION-REFERENCE §5.1, §2.3**.

### 7.2 The rectangles: 3-Point and Center

1. Click **CREATE** > **Rectangle** > **3-Point Rectangle**: click a corner, click the second corner (this sets the width *and* the turn of the rectangle), then click a point that sets the height: a turned rectangle with Perpendicular and Parallel badges only (no Horizontal). Value boxes Distance 1, then Distance 2.
2. From the same submenu, **Center Rectangle**: click the centre, then a corner; while you move, dashed diagonals show in the rubber band; placed, the rectangle has two dashed construction diagonals and a construction centre point held on both (two point-on-line badges). Boxes Width, Height.

Common mistake: picking Center Rectangle and clicking a corner first: the first click is the centre.

Evidence: `tests/ui/sketch/test_sketch_chunk4_shapes.py` (lines 125-243); `handson_out/p2c4/REPORT.md` step 5. **BUILT**; **FUSION-REFERENCE §5.2**; the constraint sets are U13 (**UNCONFIRMED**, accepted).

### 7.3 The circles: 2-Point, 3-Point, 2-Tangent, 3-Tangent

1. **CREATE** > **Circle** > **2-Point Circle**: click the two ends of a diameter (type `20` for Ø20).
2. **3-Point Circle**: three clicks on the circle; no value box.
3. **2-Tangent Circle**: click two lines, then click a point (or type a Radius, say `8`): the circle touches both lines on the side the cursor is, with two Tangent badges. Lines only, as in Fusion: an arc or circle clicked is refused on the status bar, which names it (`2-Tangent Circle takes lines only, not a Sketch Arc: pick a line`), and nothing is picked.
4. **3-Tangent Circle**: click three lines of a triangle: the circle touching all three nearest the picks (inside the triangle: its incircle). Lines only, refused the same way.

Common mistake: with a 2-Tangent Circle, clicking the point on the wrong side of the corner: the circle is drawn on the cursor's side; Ctrl+Z and click on the other side. A tangent circle's badges stand in pairs where the circle touches each line (chunk 6b item N21; before it the 3-Tangent Circle's three stacked on one side of the circle, backlog P22).

Evidence: `tests/ui/sketch/test_sketch_chunk4_shapes.py` (lines 278-373); `tests/ui/sketch/test_chunk6b_tangent_circles.py` (the refusals, chunk 6b item N18); `handson_out/p2c4/REPORT.md` step 6; `handson_out/p2c6b/REPORT.md` step 22. **BUILT**; **FUSION-REFERENCE §5.3**; lines only for both tangent circles is Fusion's (decision 211), 3-Tangent nearest the picks departure 14.

### 7.4 The arcs: 3-Point, Center Point, Tangent

1. Click **CREATE** > **Arc** > **3-Point Arc** (the arcs have no icon on the row): click one end, the other end, then move the cursor: the arc bulges to whichever side of the chord the cursor is; click to place. Value box Chord length.
2. **CREATE** > **Arc** > **Center Point Arc**: click the centre, click the first end (the radius), then move round: the sweep follows the cursor's travel, either way round; click, or type an **Angle** (`90`) and Enter: a 90-degree arc with an angle dimension (shown in degrees in Change Parameters, where `60 deg` typed changes it).
3. **CREATE** > **Arc** > **Tangent Arc**: the first click must be on the end of a line or an arc; a click on empty canvas says "Tangent Arc starts on the end of a line or an arc; click one". Then move and click, or type a Radius: the arc leaves that end smoothly with a Tangent badge.

Evidence: `tests/ui/sketch/test_sketch_chunk4_arcs.py` (lines 61-295); `handson_out/p2c4/REPORT.md` steps 1 and 4. **BUILT**; **FUSION-REFERENCE §5.4**; the live bulge and sweep are U15 (**UNCONFIRMED**, accepted).

### 7.5 Polygons

1. Click **CREATE** > **Polygon** > **Circumscribed Polygon**: click the centre, type `6` into the **Sides** box (Tab reaches it; it starts at 6 and then at the last count used), move and click: a hexagon whose sides touch the circle of the cursor's radius; one badge at the centre (one *polygon* constraint: equal sides, equal centre distances) and a construction centre point.
2. From the same submenu, **Inscribed Polygon**: the centre, then a vertex. **Edge Polygon**: the two ends of the first side, then a click on the side the polygon goes.
3. Click the polygon badge, press **Del**: the six lines stay, now free (the degrees of freedom jump from 4 to 14).

Evidence: `tests/ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py` (lines 83-166); `handson_out/p2c4/REPORT.md` step 8. **BUILT**; **FUSION-REFERENCE §5.5**; one composite badge is U14 and the centre point departure 7 (**UNCONFIRMED**, accepted); Edit Polygon on the badge is not Fusion's (backlog P15, dropped by decision 279).

### 7.6 Ellipse

1. Click **CREATE** > **Ellipse**: click the centre; type `30` (Major), **Tab**, `30` (Angle), click; type `15` (Minor), Enter: an ellipse with semi-axes 30 and 15 turned 30 degrees, its two dashed half-axis lines from the centre (construction, each with a point-on-curve badge at its outer end) and three dimensions.

Evidence: `tests/ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py::test_ellipse_30_tab_30_click_15_enter_has_those_axes_dashed_half_axis_lines_and_their_badges` (line 356); `handson_out/p2c4/REPORT.md` step 9. **BUILT**; **FUSION-REFERENCE §5.6**; the half-axis lines are departure 6 (**UNCONFIRMED**, accepted).

### 7.7 Slots

1. Click **CREATE** > **Slot** > **Center to Center Slot**: click one arc centre, the other, then a point that sets the width (or type Distance, Angle, then Width): a slot of two lines and two end arcs, tangent at the joints, the arcs Equal, a construction centreline; the count rises by 5.
2. Press **D**, click an end arc, type `5`, Enter: both arcs take radius 5 (they are Equal).
3. The same submenu holds **Overall Slot** (the two outer ends, then the width), **Center Point Slot** (the slot's centre, one arc centre, the width), **3-Point Arc Slot** (centre A, centre B, a point on the curved path, the width) and **Center Point Arc Slot** (the path arc's centre, one end centre, the other, the width): a curved slot is held by one *slot_arc* badge on its path arc.

Evidence: `tests/ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py` (lines 200-310); `handson_out/p2c4/REPORT.md` step 7. **BUILT**; **FUSION-REFERENCE §5.7**; the curved slot's one badge is departure 21.

### 7.8 Fit Point Spline, and its right-click entries

1. Click **Fit Point Spline**: click four points; a thin preview curve runs through them and the cursor. Click the **green check** beside the last point: the spline is finished, open, and the tool still runs for another. Press **Enter** to end the tool (**Esc** instead drops the spline in progress).
2. Click the spline: amber handles appear at its two ends; drag one: the end's direction turns. Click a fit point: its own tangent handle appears.
3. **Right-click** the selected spline: **Close Spline** (later **Open Spline**), **Insert Fit Point** (then click on the spline where the point goes), **Toggle Curvature Display** (a violet comb showing how sharply it bends), **Activate Curvature Handle** on an end handle.
4. A spline started by a **press-drag** from a line's end leaves it tangent. The **Curvature** constraint (Constraints panel) joins a spline's end smoothly to a line or an arc that meets it.
5. A click on the first fit point while drawing closes the spline (three points or more): the closed curve is smooth at every fit point, the one it closes on among them (chunk 6b item N12).
6. **Join an open spline's own two ends**: click **Coincident** (Constraints panel), the spline's first point, then its last: the two ends come together, the curve stays an open spline with a corner at the joint, and its inside shades as a closed profile; a drag of the joint moves both ends together. An end dragged and let go on the other end joins them the same way (section 2). **Right-click** the joined spline, **Close Spline**: the joint goes, and with it the last fit point, which repeats the first, and the curve runs smooth through its first fit point, in one undo step.

Common mistake: Esc to finish: Esc discards the spline being drawn (Fusion's rule, U16); use the green check or Enter. Coincident on the two ends of a spline of two clicks, or of three with no tangent given at its start, is refused: joined, such a curve runs out and back and bounds nothing. Close Spline on a joined spline that would keep fewer than three fit points is refused with the count ("... Insert a fit point first"), and so is one with a dimension between its two ends ("... Delete it first").

Evidence: `tests/ui/sketch/test_sketch_chunk4_spline.py` (lines 125-525); `handson_out/p2c4/REPORT.md` step 10; `tests/unit/sketch/test_closed_spline.py` and `handson_out/p2c6b/REPORT.md` step 13 (the smooth closed spline); `tests/ui/sketch/test_chunk6b_spline_joined_ends.py` (lines 50 and 102), `tests/unit/sketch/test_spline_joined_ends.py`, `tests/unit/sketch/test_close_joined_spline.py` and `handson_out/p2c6b/REPORT.md` step 34 (the joined ends, Close Spline on them). **BUILT**; **FUSION-REFERENCE §5.8**; the handles and right-click entries are departures 25 to 31; a closed spline's curve between its fit points is U91, and a spline's own two ends joined, with Close Spline on them (chunk 6b items F17 and F25, decision 287; the Close Spline half of backlog P71), is U109 (both **UNCONFIRMED**); Close Spline on a spline with a Mirror copy, a pattern copy or a Curvature at an end is refused in plain words (backlog P75); Control Point spline is **PLANNED** (backlog P7).

### 7.9 Point

1. Click **CREATE** > **Point**: each click places a construction point (a point on a line takes a point-on-line badge); **Esc** ends the tool and a later click places nothing.

Evidence: `tests/ui/sketch/test_sketch_chunk4_shapes.py::test_point_places_construction_points_one_on_a_line_with_a_badge_and_esc_ends_it` (line 435); `handson_out/p2c4/REPORT.md` step 11. **BUILT**; **FUSION-REFERENCE §5.10**.

### 7.10 Text, Edit Text, Explode Text

1. Click **CREATE** > **Text**: click two opposite corners of the text's frame. The **Text** dialog opens in the Command panel: String, Font, Bold and Italic, Height, Spacing %, Flip H and Flip V, Horizontal and Vertical alignment, Angle, then **OK** and **Cancel** always in view. Type `JJ` in String (an `s` typed here is an s), set Height `12`, click **OK**: the letters are built from the font on the canvas, the frame drawn dashed with its two corner points.
2. The letters take part in profiles: click the area round them inside a rectangle: the fill has holes where the letters are.
3. **Double-click** a letter (or right-click the text, **Edit Text**): the dialog returns filled in; change the string, OK.
4. Right-click the text, **Explode Text**: the letters become green fixed lines and curves joined end to end, the text and its height parameter are gone, and a double-click on them opens nothing.

The height is a model parameter (`text_height`) in Change Parameters; the frame can be dimensioned. Common mistake: a font with no glyph for a letter, an empty string or an unreadable height keeps the dialog open with a plain message; Cancel, the panel's x or Esc drops the text.

Evidence: `tests/ui/sketch/test_sketch_chunk4_text.py` (lines 101-362); `tests/ui/sketch/test_sketch_window_fits_screen.py::test_the_text_dialog_shows_ok_cancel_and_its_first_fields_in_the_command_panel_and_the_window_stays_on_screen` (line 77); `handson_out/p2c4/REPORT.md` step 12. **BUILT**; **FUSION-REFERENCE §5.11**; the literal string, the height parameter, rotation by the Angle field and Explode's fixed curves are departures 9, 10 and 32 (**UNCONFIRMED**, accepted); letters in profiles U18; Text On Path **PLANNED** (backlog P9).

### 7.11 Trim, Extend and Break

The three tools that shorten, lengthen or cut curves at their crossings. Each shows what it will do while you hover, does it on a click, and stays active until **Esc** or **Enter** (`jjcad/plugins/sketch/modify_tools.py:81-90`).

1. Draw two lines that cross (L). Press **T** (Trim). Hover the part of one line beyond the crossing: it turns red. Click: that part is gone, the rest stays, and the tool still runs (the prompt stays in the status bar). Draw two more crossing lines and press-drag a stroke across both: both pieces go. **Esc** ends Trim.
2. Look at the cut end: a coincident badge (an L with a dot) marks that the end is now held on the line it stopped at, and the hollow dot stays, since the end is not joined to another *point*. Drag the other line: the cut end follows it.
3. **Extend**: draw a line that stops short of another. Click **MODIFY** > **Extend**, hover the short line near its free end: the extension previews in red up to the other line; click: the line reaches it and is held there by the same kind of coincident. Click the same end again: it goes on to the next line beyond, if there is one. A line with nothing ahead says "Nothing to extend to". An end that reaches a line on the same straight line, or an arc of the same circle, before any crossing makes one curve of the two: the red preview runs along that curve to its far end, and after the click the status bar reads, for example, "Extended this line to join the second line: one line now". An arc whose way round comes to a curve at its own other end becomes a circle ("Extended this arc all the way round: a circle now"). The constraints and dimensions the one curve cannot keep are named in the same message (chunk 6b item N28).
4. **Break**: draw a circle and a line across it. Click **MODIFY** > **Break**, hover the circle: the split points show; click: the circle is now two arcs (the status bar's entity count rises by one). The arcs stay concentric and equal and the diameter dimension, if there was one, sits on the first. **Shift**-click several curves, then click: all of them are broken. Break a dimensioned line where a curve crosses it: the status bar names the dimension the split removed, as Trim does ("Broke this line into 3 pieces; removed d1 (100 mm)"; decision 77(e)).

Common mistakes: Trim and Break cut only where another curve is *drawn* across the hovered one (a crossing on a line's extension does not count), and a curve nothing crosses is deleted whole by Trim and refused by Break. Break does not cut where another curve only touches and runs on (a tangent line or arc), and does cut where one ends on it, tangent or not, as at any junction (X14). Extend refuses an end that meets another curve's end (a corner) or any end of a fixed curve: "That end of the line meets the end of another curve; Extend moves a free end". Where a crossing lies before the collinear line, or at the very place it begins, Extend stops there first and the next Extend joins the two. Extend merges nothing into a fixed curve ("The line it would join is fixed, so the two cannot be made one line"), joins no elliptical arcs (backlog P65) and no construction line with a normal one. A Trim or Extend removes the line's length dimension and says so in the status bar ("Trimmed this line; removed d1 (100 mm)").

Evidence: `tests/unit/sketch/test_modify.py`, `tests/unit/sketch/test_modify_tools.py` (lines 35 to 116, Break's message at line 116); `tests/ui/sketch/test_sketch_chunk5_trim.py` (lines 54 to 177: the highlight, the click, an arc drawn either way round (X12), the stroke, the join's badge, Extend's preview and result, Break on a crossed circle); `p2c5` steps 1 to 3 (the report of 2026-10-25 18:15: steps 1 to 3 PASS). **BUILT**; **FUSION-REFERENCE §6.2, §6.3, §6.4, §14.15**; the join at the cut end (U42, U46), a line's virtual intersection (U43), Extend's refusals (U45), a broken circle's arcs (U44) and Break's Shift-click set (U47) are **UNCONFIRMED**, decided by Dwayne (decisions 6 to 12). An extension that joins a collinear line or an arc of the same circle makes one curve of the two, and an arc extended until it closes becomes a circle, as the Fusion API's `SketchCurve.extend` has it (backlog P24, built by chunk 6b item N28: `tests/unit/sketch/test_extend_merge.py`, `tests/ui/sketch/test_chunk6b_extend_merge.py` (lines 26 and 54), `p2c6b` step 31); which curves count as joined and what the one curve keeps are U106 (**UNCONFIRMED**).

### 7.12 Fillet

1. Draw a 2-Point Rectangle (R). Click **Fillet** on the Modify panel. Click two sides at one corner: a preview arc appears at the corner with a Radius value box. Type `5`, **Enter**: a 5 mm arc with two tangent badges and a radius dimension reading 5; the two sides are cut back to it. The tool still runs: click the next corner's two sides and that corner rounds at 5 mm at once. **Enter** with nothing typed, or **Esc**, ends it.
2. Instead of typing, drag the amber grip on the preview arc: the radius follows the cursor once it has moved 3 px with the button held (decision 83); **Enter** makes it. A click while the pair is pending does nothing, on the grip too (decision 82); **Esc** drops the pair.
3. Dimension a side first (D, Enter) and then fillet its corner: the dimension survives, the shortened side obeys it, and the status bar names it.
4. Pick two sides and type a radius the corner cannot take (`1000`), **Enter**: refused in the status bar, and the pair stays picked with its Radius box open; type `5`, **Enter**: the fillet is made (decision 77(a)).
5. Mirror a rectangle about a line (7.14) and fillet a corner of the copy: the fillet is made and the status bar names the Symmetries it removed ("...; removed the Symmetry constraints mirroring them about the fifth line"; decision 78). A point Symmetric you put on a corner end goes the same way and is named, so the cut line keeps its direction (decision 88).

Common mistakes: clicking the corner *point* instead of the two curves ("Fillet rounds the corner between two curves: click each of the two curves, not the corner point"); picking two parallel lines ("Two parallel lines cannot be filleted"); a line through a full circle ("trim it first"); a fixed curve ("The line is fixed, so it cannot be filleted"). A radius too large for the corner is refused (the pair stays picked: type another), and the first radius offered is a fifth of the smaller curve. The corner end is cut back wherever you clicked each curve (X13). Two lines that do not meet are refused, never lengthened ("The lines do not meet: the fillet would touch the second line beyond its near end, and Fillet does not lengthen a line"; decision 177, U79); a line short of a circle or an arc is lengthened to it.

Evidence: `tests/unit/sketch/test_fillet.py` (lines 40 to 350); `tests/ui/sketch/test_sketch_chunk5_fillet.py::test_fillet_rounds_a_corner_at_the_typed_radius_then_the_next_pair_at_once_and_enter_ends_it` (line 61), `::test_the_radius_grip_drags_the_pending_fillet_enter_makes_it_and_esc_drops_a_pending_pair` (line 88), `::test_a_refused_radius_keeps_the_pending_pair_and_its_radius_box_and_the_next_radius_makes_the_fillet` (line 128), `::test_a_press_on_the_radius_grip_moved_2_px_leaves_the_radius_and_6_px_drags_it` (line 162); `p2c5` step 4. **BUILT**; **FUSION-REFERENCE §6.1, §14.2**; the repeat with the carried radius (U35), the refusals of parallel lines and a corner pick (U19), the first radius, a pending click and the radius text (U48 to U50), the fixed curve (U51) and the Symmetries a fillet removes (U76) are **UNCONFIRMED**; the dimension kept on a filleted line is Dwayne's decision 4 and departure 44.

### 7.13 Offset

1. Draw a rectangle. Press **O**: the **Offset** dialog opens in the Command panel (Sketch curves, Offset position, Direction, Flip, then OK and Cancel always in view). Click one side: the whole loop is selected and a faint copy previews on the cursor's side at the cursor's distance. Move the cursor outside the rectangle, type `3` in Offset position, click **OK**: a loop 3 mm out, one **offset badge** (two parallel strokes with a tie) midway between the two loops, and an **offset dimension** reading 3.
2. Double-click the dimension, type `4`, **Enter**: the copy moves out; the source stays where it is.
3. Click the badge, **Del**: the dimension goes with it and the copy stays as free geometry. **Ctrl+Z**. Click the dimension, **Del**: the badge stays and the distance is free (drag the copy). Right-click the badge, **Add Offset Dimension**: the dimension is back.
4. Set Direction to **Two Sides**: a copy on each side, two badges; **Symmetric**: one each side at half the distance. **Flip**, or a negative distance, changes side. Drag the amber grip on the preview: the distance follows once the cursor has moved 3 px with the button held; a press on the grip let go without moving is a click and picks the curve under it, the distance unchanged (decisions 71 and 83).

Common mistakes: an inward offset larger than half the shape's width is refused ("Nothing is left of the chain offset by 7 mm on that side: the offset is larger than half its width"); the outward offset of a corner where a spline (or an elliptical arc) meets a line or an arc is made since chunk 6b item N29: the two copies are carried on to one sharp corner, the line continued, an arc completed, the spline's copy straight on along its end tangent, still one copy per source curve; it is refused only where the two cannot meet ("The chain cannot be offset that way: the corner at the spline and the arc does not meet (offset the curve on its own)"); a construction chain offsets to a dashed copy; an ellipse's or a spline's copy follows its source and cannot be dragged on its own. A distance typed that does not read yet ("d", the first letter of a parameter's name) is explained at once on the dialog's message line (decision 65).

Evidence: `tests/unit/sketch/test_offset.py` (lines 54 to 320), `tests/golden/sketch/test_offset_goldens.py`; `tests/ui/sketch/test_sketch_chunk5_offset.py` (lines 71, 125, 164, 193 and 231); `p2c5` step 5. **BUILT**; **FUSION-REFERENCE §6.5, §14.13**; a construction chain (U21), the ellipse's and spline's copy (U41, U52), where a chain stops (U53), where the dimension and badge sit (U54) and deleting a member (U36) are **UNCONFIRMED**; the outward corner beside a spline is backlog P25, built by chunk 6b item N29 (`tests/unit/sketch/test_offset_spline_corner.py`, `tests/ui/sketch/test_chunk6b_offset_spline_corner.py` (line 28), `p2c6b` step 32), its corner rule U107 (**UNCONFIRMED**).

### 7.14 Mirror

1. Draw a vertical line and make it construction (select it, **X**). Draw two circles on one side of it. Select both (click, **Ctrl**+click) and click **Mirror** on the Create panel: the **Mirror** dialog (Objects, Mirror Line, OK, Cancel) has the two circles as its Objects and the Mirror Line selector active, drawn pressed in the accent blue (decision 72). Click the construction line, **OK**: two mirrored circles, each circle and each copy with a Symmetry badge beside it and the mirror line's badges in one column on the line, inside its length (chunk 6b item N21).
2. Drag an original: its mirror follows. Select one copy's Symmetry badge, **Del**: that copy is free; the other pair stays mirrored.

Common mistakes: picking a curve as the mirror line is refused ("The mirror line must be a straight line, normal or construction; a curve cannot be a mirror line"). The copies carry only the joints among the objects, not their dimensions or other constraints: the Symmetry holds each copy whole. An original's end lying on the mirror line gets no joint to its copy's end there.

Evidence: `tests/unit/sketch/test_mirror.py` (lines 42 to 165); `tests/ui/sketch/test_sketch_chunk5_mirror.py` (lines 21 and 95); `p2c5` step 6. **BUILT**; **FUSION-REFERENCE §7, §14.13**; a mirrored spline and text (U37), an end on the mirror line or its extension (U58), what is copied (U59) and the active selector's look (U75) are **UNCONFIRMED**; where the Symmetry badges stand is backlog P30, built by chunk 6b item N21 and accepted as built (decisions 212 and 265; no Autodesk page settles it, **UNCONFIRMED**): `tests/ui/sketch/test_chunk6b_badge_placement.py::test_a_mirror_of_eight_lines_keeps_the_mirror_lines_badges_inside_its_length` (line 26), `p2c6b` step 25.

### 7.15 Rectangular Pattern and Circular Pattern

From Dwayne's item 7 checklist (`docs/status/phase-2-chunk-5.md`, "Dwayne's hands-on checklist for item 7").

1. Draw a circle (C) of about 5 mm. Click **CREATE** > **Rectangular Pattern**: the dialog opens with Objects pressed, Direction 1 (X axis), Distance Type Extent, Quantity 1 = 3, Distance 1 = 10 mm, Direction Type 1 One Direction, then Direction 2 (Y axis) with the same three fields, and last **Suppress**, ticked. Click the circle: two faint copies preview along X, a check box at each, see-through so a copy under it still shows (decision 73).
2. Set Distance Type to **Spacing**, Distance 1 to `20`, Quantity 2 to `2`, Distance 2 to `15`: five previewed copies in a 3 x 2 grid, five check boxes ticked. Untick the far top-right one: that copy's preview goes. Untick **Suppress**: the check boxes leave the canvas and all five copies are previewed (OK now would make every copy); tick it again: the boxes are back as they were, the far one still empty. **OK**: four copies as solid geometry, one **pattern badge** (a grid of dots) beside the seed circle, the status bar "Made 4 copies of this circle in a rectangular pattern", the DOF label unchanged (a pattern adds no freedom).
3. Drag the seed's centre: every copy moves with it. **Ctrl+Z**. Drag a copy: it stays where it is and the status bar says to drag the seed (decision 93). **D** on the seed's radius, type `6`, Enter: every copy follows. **D** on a copy's radius, Enter: the over-constraint warning asks first, as Fusion's does (decision 74); **Create driven**: the dimension is created driven (in parentheses), since the pattern drives the copy.
4. **Double-click the badge**: the dialog reopens with the values and the Objects selector disabled; set Quantity 1 to `2`, **OK**: the far copies go, the others stay where they are. Click the badge, **Del**: the badge goes and the copies stay as free geometry. **Ctrl+Z**.
5. Draw a circle of about 4 mm. Click **CREATE** > **Circular Pattern**: Objects, Center Point "Select", Angular Spacing Full, Quantity 3, no Total Angle row, Suppress ticked as its last row. Click the circle, then **OK**: refused, "Pick the centre point of the pattern". Click the **Center Point** selector, then the sketch origin (a small cross shows as you hover it): "The sketch origin"; two faint copies at 120 degrees. Set Quantity to `6`, **OK**: five copies round the origin at 60 degrees and the badge (dots on a ring) at the origin.
6. Double-click the badge, set Angular Spacing to **Angle**: the Total Angle row appears reading 90; **OK**: the copies spread over 90 degrees one way from the original. Double-click again, **Symmetric**, Total Angle `-90`, **OK**: spread both ways about the original, turned the other way.
7. **Finish Sketch**, **Ctrl+S**, reopen: both patterns are there with their badges (the file is schema 8).

Common mistakes: expecting a dimension on a copy to drive it (the pattern drives the copies from the seed, so it is created driven); expecting the copies to carry the seed's constraints (they carry none); Symmetric's Quantity counts the original. Suppress is not saved with the pattern: an edit opens it ticked again, each copy's tick as it was saved. A pattern of more than about 800 copied points is refused with a message naming the picked geometry and the copies and points asked for and allowed ("A pattern of 811 copies of this circle would add 811 copied points; JJ CAD allows about 800, so at most 800 copies of this circle"; departure 43, decision 77(d)). Scale or Move a copy without its seed: refused, pointing to the seed (7.16, 7.17).

Evidence: `tests/unit/sketch/test_pattern.py` (lines 65 to 348), `tests/golden/sketch/test_pattern_goldens.py`; `tests/ui/sketch/test_sketch_chunk5_pattern.py` (lines 59, 117, 167 and 214); `p2c5` steps 7 and 8; `tests/ui/sketch/test_chunk6b_pattern_suppress.py` (lines 63 and 155) and `p2c6b` step 28 (the Suppress row). **BUILT**; **FUSION-REFERENCE §7, §14.13**; the check boxes and the badge's double-click (U38), a dimension or constraint on a copy (U55), dragging a copy (U56), Symmetric's count (U57), the opening values (U60), a seed point on the centre (U61), a negative Distance (U62), the badges' places (U63) and deleting a member (U36) are **UNCONFIRMED**. The Suppress setting is Autodesk's (backlog P29, built by chunk 6b item N25); that it opens ticked, and what ticking it again brings back, are U103 (**UNCONFIRMED**).

### 7.16 Scale

From Dwayne's item 8 checklist (`docs/status/phase-2-chunk-5.md`, "Dwayne's hands-on checklist for item 8").

1. Draw a 2-Point Rectangle of about 20 x 20 mm. Click **MODIFY** > **Scale**: the Scale dialog with Entities ("Select", drawn pressed in the accent: the active selector, decision 72), Point ("Select") and Scale Factor ("1"). Click the four sides ("4 selected"). Click the **Point** selector, then the bottom-left corner: the selector names it and an amber grip appears on the far corner.
2. Type `2` in Scale Factor: a faint preview twice the size about the corner, the grip on the preview's far corner. Drag the grip along the diagonal, out and back: the preview and the Scale Factor field follow (the drag starts once the cursor has moved 3 px; a press on the grip let go without moving is a click that picks what lies under it: decisions 71, 83 and 84). Type `2` again, **OK**: the rectangle twice the size, the corner in place, the dialog closed, the status bar "Scaled 4 objects by 2 about this line's start" (or "end"), the DOF label unchanged. **Ctrl+Z** puts it back in one step.
3. **D** on the bottom side, Enter (a 20 mm dimension). Scale the four sides about the same corner by `0.5`: the rectangle half the size and the dimension reading 10; the status bar ends "; rescaled d1 (10 mm)".
4. In Change Parameters add a user parameter `w` = 15; double-click the dimension, type `w`, Enter. Scale the four sides by 2: refused, "d1 is driven by the expression 'w'; make it a number or delete it before scaling", nothing changed.
5. Draw a circle. Scale it, click the **Point** selector, click the sketch origin (the cross shows on hover), type `3`, **OK**: the circle three times the size and three times as far from the origin.

Common mistakes: a factor with a unit ("A scale factor is a plain number, without a unit") or zero or less ("The scale factor must be more than zero"). A joint from a selected corner to a *fixed* outside line is dropped and named; to a free outside line it is kept and that line's end follows, an Offset source included: the offset copies follow their sources (X15). A fixed entity among the selection moves with it and stays fixed. A pattern copy selected without its seed is refused ("This circle is a pattern copy, driven by its seed: scale the seed to change every copy"; decision 79): select the seed, alone or with its copies.

Evidence: `tests/unit/sketch/test_scale.py` (lines 33 to 200); `tests/ui/sketch/test_sketch_chunk5_scale.py` (lines 34, 80 and 123); `p2c5` step 9. **BUILT**; **FUSION-REFERENCE §6.6**; the labels (U21), the dimensions among the selection (U39), a Fix among it (U64) and a lone pattern copy (U77) are **UNCONFIRMED**.

### 7.17 Move/Copy

From Dwayne's item 9 checklist (`docs/status/phase-2-chunk-5.md`, "Dwayne's hands-on checklist for item 9").

1. Draw a 2-Point Rectangle of about 20 x 15 mm. Press **M**: the Move/Copy dialog with Move Object ("Select", pressed), Move Type "Free Move", Set Pivot "The centre of the selection", X Distance 0, Y Distance 0, Angle 0, Create Copy unticked. Click the four sides: at the rectangle's centre an amber **manipulator**, two arrows along X and Y with a grip at each tip and a ring with a grip.
2. **Translate**: drag the X arrow's tip to the right: a faint preview follows, the manipulator moves with it, X Distance reads the distance. Click in Y Distance, type `10`, **Enter**: the rectangle moved, the dialog closed, the status bar "Moved 4 objects ... along X and 10 mm along Y", the DOF label unchanged (every constraint kept). **Ctrl+Z** puts it back in one step.
3. **Rotate**: M, the four sides, Move Type **Rotate**: only Set Pivot and Angle remain of the value rows and only the ring shows. Press anywhere on the ring and drag round: the preview turns, Angle follows. **OK**: the rectangle turned; the status bar "Rotated 4 objects ... degrees about the centre of the selection; removed the Horizontal constraints on ... and the Vertical constraints on ...". **Ctrl+Z**.
4. **A move held short**: draw a line from the rectangle's bottom-right corner outwards (its start joined to the corner) and Fix it. M, the four sides, Translate, X Distance `10`, OK: the corner cannot move, so nothing moves: "4 objects cannot move that way: their constraints hold them where they are"; the preview goes, the manipulator stands back on the selection and the dialog keeps what you typed, until you change the move (N4). A move the constraints allow only part of moves the selection whole that far ("Moved 4 objects as far as their constraints allow: ...; asked for ..."), never stretching it, nothing removed (X15).
5. **A Free Move with a turn**: M, the four sides, Free Move, Angle `30`, OK: the rectangle turns and the status bar names the removed Horizontal and Vertical constraints, as Rotate does; with Angle 0 and a distance only, it slides as Translate does. **Ctrl+Z**.
6. **Create Copy**: M, the four sides, Translate, tick **Create Copy**, X Distance `40`, OK: a copy 40 mm to the right, the original in place; "Copied 4 objects 40 mm along X and 0 mm along Y; the copy keeps 8 constraints"; drag a corner of the copy: it stays a rectangle. **Ctrl+Z**.
7. **Point to Point**: draw a circle. M, click the circle, Move Type **Point to Point**: the rows Origin Point and Target Point. Click the circle's centre, then the sketch origin: a faint circle previews at the origin; **OK**: the circle is centred on the origin. **Point to Position**: M, the circle, Point to Position, click its centre, X Position `30`, Y Position `10`, OK: its centre at (30, 10).

Common mistakes: OK with nothing set is refused ("Nothing to move: type a distance or an angle, or drag the manipulator"); a press on the ring or an arrow's tip let go without a drag is a click and selects what is under it, so the manipulator never blocks picking; a drag starts once the cursor has moved 3 px (decision 83). A pattern copy selected without its seed is refused for every Move Type ("This circle is a pattern copy, driven by its seed: move the seed to move every copy"; decision 89); with **Create Copy** ticked it is copied, the copy free geometry outside the pattern. A fixed entity among the selection moves with it and stays fixed (the Fix is kept); a Fix on something outside the selection holds it and the move slides or drops as above.

Evidence: `tests/unit/sketch/test_move.py` (lines 47 to 493); `tests/ui/sketch/test_sketch_chunk5_move.py` (lines 68, 119 and 306); `p2c5` step 10. **BUILT**; **FUSION-REFERENCE §6.7, §14.14**; what Rotate drops and Translate keeps (U40), a Fix among the selection (U64), a Free Move with a turn (U65), Point to Point and Point to Position (U66), the dialog's rows (U67), the default pivot (U68), a move that moves nothing (U69), what Create Copy copies (U70) and a lone pattern copy (U77) are **UNCONFIRMED**.

### 7.18 Deleting a member of a pattern or an offset

1. Make a rectangular pattern of a circle (7.15). Click one copy, **Del**: the pattern badge goes and the other copies stay as free geometry (drag one: it moves alone). **Ctrl+Z**. Click the seed, **Del**: the same. To hide one copy and keep the pattern, untick its check box in the pattern's dialog instead (double-click the badge).
2. Offset a rectangle (7.13). Click one copy side, **Del**: the offset badge and the offset dimension go and the other three copy sides stay as free geometry.
3. Dimension a line, select the line, **Del**: the line, its dimension and its constraints are gone.

Evidence: `tests/unit/sketch/test_modify_tools.py::test_deleting_a_member_of_an_offset_or_pattern_group_removes_the_group_and_a_mirror_copy_only_its_own_symmetry` (line 282); `tests/unit/sketch/test_pattern.py` (line 165); `p2c5` step 11. **BUILT**; **FUSION-REFERENCE §6.8**; deleting a member (U36) and an entity's constraints and dimensions going with it (U22) are **UNCONFIRMED**.

## 8. Construction geometry and the centerline

**Construction geometry** is drawn dashed, helps place other geometry, never bounds a profile and never becomes part of a solid. A **centerline** is dashed too but does split profiles, and a dimension from a point to it can be made twice the distance (Diameter to centreline).

1. Select a circle and press **X** (Normal / Construction): it turns dashed and the shaded area inside it goes. **X** again: solid and shaded.
2. With nothing selected press **X**: the palette's **Linetype** flips from Normal to Construction (and back), so what you draw next is construction; the status bar says so. (A JJ CAD reading of X with nothing selected, a Confirm row.)
3. In the Sketch Palette set **Linetype** to **Centerline** and draw a line down through a rectangle: dashed, and the two halves shade as separate profiles; a click in one half selects it ("1 Sketch Profile selected"). Set Linetype back to **Normal**.
4. Untick **Show Profile** in the palette: the fill goes and clicks no longer pick profiles.

Evidence: `tests/ui/sketch/test_sketch_chunk2_profiles.py` (lines 101-208); `tests/ui/sketch/test_sketch_chunk2_commands.py::test_x_with_nothing_selected_flips_the_linetype_and_shows_no_dialog` (line 19); `tests/ui/sketch/test_sketch_chunk2_palette.py::test_linetype_selector_sets_new_geometry_and_converts_the_selection` (line 317); `handson_out/p2c2/REPORT.md` step 7. **BUILT**; **FUSION-REFERENCE §2.4**; the fill's look is U7 (**UNCONFIRMED**, accepted).

## 9. The Sketch Palette's options

The palette appears when a sketch opens and hides on Finish (`jjcad/plugins/sketch/palette.py:62-101, 146-162`): **Linetype** (Normal, Construction, Centerline: the type of new geometry, and it converts the selection), **Look At** (turn the camera square on to the plane again, after you orbited), then the check boxes below, then **Feature Options** (section 7). Two of the boxes are preferences kept across documents in `preferences.json`; the rest are saved with the sketch.

<!-- kb:generated start:palette-options -->
| Order | Check box | ID | Owner | Tooltip |
|---|---|---|---|---|
| 0 | Auto look at sketch | `auto_look_at_sketch` | sketch | Face the plane on entering a sketch and restore the camera on Finish (a preference) |
| 0 | Edit dimension when created | `edit_dimension_when_created` | sketch | Open the value box as soon as a dimension is placed (a preference, reference 10.1) |
| 1 | Sketch Grid | `grid` | sketch | Show the grid on the sketch plane (spacing follows the zoom) |
| 2 | Snap to grid | `snap_grid` | sketch | Snap picks to the grid's step (also with the grid hidden); object snaps come first |
| 3 | Show Profile | `show_profile` | sketch | Shade closed profiles; off also skips profile picking |
| 4 | Show Points | `show_points` | sketch | Show the hollow dots at free endpoints |
| 5 | Show Dimensions | `show_dimensions` | sketch | Show sketch dimensions |
| 6 | Show Constraints | `show_constraints` | sketch | Show the constraint badges |
| 7 | Show Construction Geometries | `show_construction` | sketch | Show construction geometry |
<!-- kb:generated end:palette-options -->

1. Untick **Show Constraints**: the badges vanish; tick: back. Untick **Show Points**: the hollow dots vanish. Untick **Sketch Grid**: the grid goes; **Snap to grid** still works without it.
2. Click the small chevron on the palette's title bar: the palette collapses to its title bar (minimized, as Fusion's does); click the title bar: it expands. **View > Reset layout** expands it too, and **View > Sketch Palette** is the backup (it opens a minimized palette and minimizes an open one). A minimized palette stays minimized across a restart.
3. **Grid Settings**: click **Grids and Snaps** (the grid button at the right end of the navigation bar), then **Grid Settings**: the dialog opens in the Command panel with **Adaptive** chosen (the spacing follows the zoom) and **Major Grid Spacing** and **Minor Subdivisions** greyed. Choose **Fixed**, type `20` and `4`, click **OK**: major lines 20 mm apart at any zoom, three fainter minor lines between each pair, and **Snap to grid** now lands on the 5 mm minor step. The setting is the app's, kept in `preferences.json`, not the document's; **Cancel** and **Esc** change nothing.

Common mistake: untick **Auto look at sketch** and then wonder why Create Sketch no longer turns the view: use **Look At**. In Grid Settings a Major Grid Spacing that is not a length is refused on the dialog's message line and the status bar ("Major Grid Spacing must be a length, such as ...") and the dialog stays open; a Fixed grid's minor lines that would stand closer than 4 px on screen are not drawn, though Snap to grid still takes their step. The **Show Dimensions** box's tooltip reads "Show sketch dimensions" (the stale "nothing to show until chunk 3" text was fixed in chunk 5 item 0; `tests/unit/test_api_1_7.py` checks that no palette tooltip names a chunk).

Evidence: `tests/ui/sketch/test_sketch_chunk2_palette.py` (lines 67-371); `handson_out/p2c2/REPORT.md` step 9; `handson_out/p2c4/REPORT.md` step 16 (the minimized palette, a Confirm row for departure 36 as changed). **BUILT**; **FUSION-REFERENCE §2.1**; the defaults are U6 (**UNCONFIRMED**, accepted); the two preferences sit here and not in the Preferences dialog, which holds the Default Units page alone so far (section 12.1; its other pages are **PLANNED**, backlog A1, Phase 14); Grid Settings is backlog P14, built in part by chunk 6b item N20 (`tests/ui/sketch/test_chunk6b_grid_settings.py` (lines 75 and 105), `tests/unit/sketch/test_grid_settings.py`, `handson_out/p2c6b/REPORT.md` step 24), its labels, defaults and app-wide keeping U101 (**UNCONFIRMED**); the rest of Fusion's Grids and Snaps menu is backlog P62 (**PLANNED: Phase 4**).

## 10. The command line

A JJ CAD addition after AutoCAD's: a strip above the Timeline where you run tools by typing an **alias** (a short name) and place points by typing coordinates (`jjcad/plugins/shell/command_line.py:1-23`; `jjcad/core/command_line.py:1-20`). Fusion has no equivalent (reference §16; plan departures 1 to 3 and 33 to 35).

1. Click **View > Command line**: a strip titled Command line appears above the Timeline (ticked in the menu; the choice is kept across restarts). Its left part reads `Command:`; its right part is a text field whose placeholder reads "Type a command (L, C, REC, A, D...) or a point (x,y  @dx,dy  @r<angle)".
2. Inside a sketch, click in the field, type `L` and press **Enter**: Line starts and the left part reads "Line: click, or type a point as x,y  @dx,dy  @r<angle; Enter ends, Esc cancels".
3. Type `0,0` Enter, `@40,0` Enter, `@30<90` Enter, then **Esc**: a 40 mm line from the sketch origin along X and a 30 mm vertical line from its end. The start has no hollow dot (it is joined to the origin); the lines carry no dimensions (typed points never add any; add them with D).
4. Type `30<90` Enter inside Line: a point at (0, 30), measured from the origin; `@30<90` would be from the last point. `@` alone is the last point. Each part may be an expression (`width/2,0`).
5. Press **Enter** on the empty field: inside a tool it is Enter (ends the chain); with no tool it runs the last command again. **Esc** clears the field and ends the running tool. **Up** and **Down** step through what was typed.
6. Type `s` in the field: an s (no search opens). Type `XYZ` Enter: "There is no command 'XYZ'. Commands: A (3-Point Arc), C (Center Diameter Circle)..." in the strip and the status bar. A point typed with no tool running: "No tool is waiting for a point: start one first, for example L for Line".

The aliases (any case; the modify tools' F, TR, EX, BR, O, SC, M, MI, AR and ARP are departure 40, AutoCAD's names where it has them):

<!-- kb:generated start:aliases -->
| Alias (any case) | Runs | Command |
|---|---|---|
| `A` | 3-Point Arc | `sketch.arc` |
| `C` | Center Diameter Circle | `sketch.circle` |
| `D` | Sketch Dimension | `sketch.dimension` |
| `F` | Fillet | `sketch.fillet` |
| `L` | Line | `sketch.line` |
| `M` | Move/Copy | `sketch.move` |
| `O` | Offset | `sketch.offset` |
| `T` | Text | `sketch.text` |
| `AR` | Rectangular Pattern | `sketch.pattern.rectangular` |
| `BR` | Break | `sketch.break` |
| `EL` | Ellipse | `sketch.ellipse` |
| `EX` | Extend | `sketch.extend` |
| `MI` | Mirror | `sketch.mirror` |
| `PO` | Point | `sketch.point` |
| `SC` | Scale | `sketch.scale` |
| `TR` | Trim | `sketch.trim` |
| `ARP` | Circular Pattern | `sketch.pattern.circular` |
| `POL` | Circumscribed Polygon | `sketch.polygon` |
| `REC` | 2-Point Rectangle | `sketch.rectangle` |
| `SPL` | Fit Point Spline | `sketch.spline` |
| `SLOT` | Center to Center Slot | `sketch.slot` |
<!-- kb:generated end:aliases -->

Common mistakes: typing while the canvas has the keyboard: click in the field first (after a tool starts from the strip the keyboard stays in the field; a click on the canvas gives it back to the canvas, where the tool keys work as before). Expecting a typed point to snap: it is exact and joins only a point it lands on exactly (a chain typed back to `0,0` closes). A bare number is in the document's unit.

Evidence: `tests/ui/sketch/test_sketch_chunk4_command_line.py` (lines 120-315); `tests/unit/sketch/test_typed_points.py`; `handson_out/p2c4/REPORT.md` step 14. **BUILT** (a JJ CAD addition, reference §16); typed points' exactness and the polar forms are Confirm rows (**UNCONFIRMED**, accepted 2026-10-23).

## 11. Keys inside a sketch

| Key | Does |
|---|---|
| L, R, C | Line, 2-Point Rectangle, Center Diameter Circle (outside a sketch: Create Sketch first, the tool pending) |
| D | Sketch Dimension |
| T, O, M | Trim, Offset, Move/Copy (sections 7.11, 7.13, 7.17) |
| X | Normal / Construction on the selection; with nothing selected, flips the Linetype for new geometry |
| Esc | ends the tool (dropping the entity in progress), then clears the selection; never leaves the sketch |
| Enter | ends the running tool (the chain so far stays); in a value box, commits |
| Tab, Shift+Tab | next value box (locking a typed value), previous box |
| Del | deletes the selection: curves with their constraints and dimensions, a badge (the constraint), a dimension |
| Ctrl+Z, Ctrl+Y | undo, redo: one step per placed entity, drag, constraint or dimension |
| Shift (held) | the midpoint of the line or arc under the cursor; with Line's first point placed, tangent to a clicked circle or arc |
| Ctrl (held) | no snap and no inference for that pick |
| S | the command search; Ctrl+/ the shortcut list |

`jjcad/ui/shortcuts.py` (every key is window-wide except inside a text field); [02-ui-map.md](02-ui-map.md) section 9. **FUSION-REFERENCE §11** for L, R, C, D, T, O, M, X, S, Esc, Enter, Tab, Del, Ctrl+Z/Y.

## 12. The document's units, DXF and SVG

Phase 2 chunk 6 added the design's display unit and the two drawing-exchange formats. **DXF** (`.dxf`) is AutoCAD's drawing format, the usual way 2D outlines travel between CAD programs, laser cutters and CNC software; **SVG** (`.svg`) is the web's vector format, the one Inkscape and Illustrator write. A drawing inserted from either arrives **fixed**: every curve carries a Fix (drawn green, section 1) and ends that meet within 0.000001 mm are joined without badges, so the sketch reads Fully constrained until you free a piece with **Fix/UnFix** (section 3.3). Opening a `.dxf` or `.svg` as a new document is part A, section 8.5. The Fusion side of the DXF and SVG tools comes from Autodesk's help pages, [A1] to [A11] in `docs/research/chunk-6-dxf-svg-spec.md` section 1; the sketcher reference leaves them out (its section 16), so they are **UNCONFIRMED**, and what no Autodesk page settles is a Confirm row, DX1 to DX25 in that file's section 4 (decisions 163 and 169), **UNCONFIRMED** until the phase-close pass checks it against Fusion. The commands' entries: [03-command-reference-a.md](03-command-reference-a.md) section 1 (Change Active Units) and [03-command-reference-b.md](03-command-reference-b.md) (Insert DXF, Insert SVG, Export DXF, Export SVG).

### 12.1 Change the document's units, and the unit new designs start in

1. In the Browser, under **Document Settings**, move the pointer over the row **Units: mm**: a small ruler button appears at the row's right end (tooltip "Change Active Units") and hides again when the pointer leaves (`UnitsRow`, `jjcad/plugins/shell/browser.py:31-63`). Click it. (Or press **S**, type `units` and press **Enter**: the command search finds **Change Active Units**.)
2. The **Change Active Units** dialog opens in the Command panel: **Unit Type** (Centimeter, Millimeter, Meter, Inch or Foot, the current one shown), **Set as Default** (tick it to make the chosen unit the one new designs start in; chunk 6b item N26), **OK** and **Cancel** (`jjcad/plugins/shell/document_settings.py:39-115`). Pick **Inch** and click **OK**.
3. The dialog closes and the row reads **Units: in**. Nothing on the canvas moves: every length is still stored in millimetres (`CLAUDE.md`, rule 9) and only its display changes. A 25.4 mm dimension now reads `1`; the value boxes and the Insert dialogs' X and Y Distance show inches (Change Parameters keeps each row's Unit and expression, and its Value column reads in inches too, item F16), and Export DXF's Unit and Insert DXF's Units (for a file with none) start at in; a plain number typed from now on is read in inches (`2` is 50.8 mm), while a number with its unit (`25 mm`) keeps it.
4. Press **Ctrl+Z**: back to **Units: mm** and `25.4` (the Edit panel's Undo read "Undo Change Active Units to in"). The unit is saved with the document and comes back when it is opened.
5. **The unit new designs start in**: in step 2 tick **Set as Default** before OK, and the next **Ctrl+N** opens in that unit. Or click the profile button, the last button at the application bar's right end (a person in a circle), then **Preferences**, its menu's one entry: the **Preferences** dialog opens in the Command panel on **Default Units: Design**, with the list **Default units for a new design** (the same five unit types), **Apply**, **OK** and **Cancel**. Pick a unit: **Apply** writes it and keeps the dialog open, **OK** writes it and closes, **Cancel** or **Esc** closes and keeps what was last applied. The open design keeps its own unit; the next new design starts in the one chosen.

What happens to what was typed before: at the switch a plain number that an expression read in the old unit gets that unit written after it, so `25` typed in millimetres becomes `25 mm` and `w + 5` becomes `w + 5 mm`, every size kept; an expression with no plain length (`w * 2`, `10 in`) keeps its text; Ctrl+Z puts the texts back (`SetDocumentUnit`, `jjcad/core/commands.py:539`; `pin_units`, `jjcad/core/expressions.py:644`; `docs/status/phase-2-chunk-6-decisions.md`, S118). A length the app writes for you in an inch design (a dimension's measured value, a fillet's radius with nothing typed) keeps its millimetres written out: Change Parameters shows the expression of a dimension placed on a 40 mm line as `40.0 mm` (S119, S120).

Common mistakes: expecting the part to change size: Change Active Units changes how lengths are shown and how a bare number is read, never a size. Typing a bare number after the switch and getting inches: type `25 mm`, or switch back. Finding **Set as Default** greyed: the chosen Unit Type is already the unit new designs start in; choose another and the box comes alive. Expecting Preferences to change the open design: it sets the unit of new designs only, and a design made by opening a DXF, SVG or STEP file starts in millimetres whatever the default (backlog P63). Cancel, Esc or the panel's x close the dialog and change nothing, wherever the keyboard is: on the dialog, the canvas or the command line (the window's Esc cancels a command's dialog first, chunk 6 item X17, S173; `tests/ui/sketch/test_document_units.py::test_esc_closes_change_active_units_wherever_the_keyboard_is_and_changes_nothing`; Export DXF and Export SVG the same, `tests/ui/sketch/test_export_dxf.py::test_esc_closes_export_dxf_and_export_svg_wherever_the_keyboard_is_writing_nothing`).

Evidence: `tests/ui/sketch/test_document_units.py::test_change_active_units_from_the_browser_shows_lengths_in_inches_and_ctrl_z_puts_millimetres_back` (line 93: the button drawn only while the pointer is over the row, Inch picked, "Units: in" and the dimension's `1` on screen, Ctrl+Z); `tests/unit/sketch/test_document_unit.py` (lines 54 to 227: the units written after plain numbers, the app's own lengths kept in millimetres in an inch design, undo and redo, the unit saved with the document). The five unit types and the unit of new designs: `tests/ui/sketch/test_document_units.py::test_centimetres_with_set_as_default_show_lengths_in_cm_and_a_new_design_starts_in_cm` (line 196), `tests/ui/sketch/test_preferences.py` (lines 37 to 108: the profile button and its menu, Apply, Cancel and OK, a write the file refuses), `tests/unit/test_unit_types.py`; `p2c6b` step 29 (the five unit types, Set as Default, Preferences from the profile button). **BUILT** (backlog P23, built by chunk 6 item X2); **FUSION-REFERENCE §10.4** (display units come from Document Settings; a bare number read in the document unit is U29, **UNCONFIRMED**, accepted); the button shown on hover and the dialog follow Autodesk's support article "How to change units in Fusion", outside the reference (**UNCONFIRMED**, S118); the millimetres written into a dimension placed in an inch design are **UNCONFIRMED** (a hands-on confirm step, S120); the five unit types, Set as Default and Preferences' Default Units page are backlog P33, built by chunk 6b item N26 (decision 270: Preferences from the profile button, whose menu holds none of Fusion's account entries, a labelled difference); when Set as Default is greyed, which units the Preferences page lists, what Cancel does after Apply, the decimals each unit shows and Preferences opening in the Command panel are U104 (**UNCONFIRMED**).

### 12.2 Insert a DXF into a sketch

The example is `tests\data\r12_bracket.dxf` from the repo: a 60 x 40 mm L-bracket on the layers OUTLINE, HOLES and DETAIL, with no units in the file.

1. Inside a sketch, click **INSERT** on the Sketch tab (the panel shows its name alone, after Constraints) and then **Insert DXF**. The **Insert DXF** dialog opens in the Command panel: **Plane/Sketch** showing the sketch's name, greyed (the open sketch is chosen for you), **DXF File** ("Select DXF File..."), **Insert Mode** (Single Sketch), **Units**, **X Distance** and **Y Distance** (0), then OK and Cancel. With no sketch open, click **Insert DXF** on the Solid tab's **Insert** panel instead: the three origin-plane squares appear and Plane/Sketch reads "Select"; click the **XY** square (or a flat face of a body) and it reads "XY plane": the drawing goes into a new sketch there.
2. Click **Select DXF File...**: Windows' **Select DXF File** dialog, filtered to `DXF (*.dxf)`; pick the file. The button shows its name; **Units** shows the file's unit or, for a file with none (as here), the design's, with the warning under it "The selected DXF file does not contain units information. The design's units will be used."; a **Layers** row appears with each layer and its curve count, all ticked: OUTLINE (7), HOLES (2), DETAIL (2). The drawing now shows on the canvas in light blue, its origin on the sketch origin: this is what OK will insert, and nothing is in the sketch yet. With no sketch open, a new sketch on the plane you clicked opens to hold it (the Sketch tab shows, and Plane/Sketch is greyed: the plane is settled); if the drawing is larger than the view, zoom out with the wheel to see all of it.
3. Untick **HOLES** (click its row, then **Space**, or click its box): its circles leave the canvas. Type `10` in X Distance and `5` in Y Distance: the shown drawing moves as you type, and the file's origin will land 10 mm right of and 5 mm *above* the sketch origin (values or expressions in the design's unit). For a file with no units, set **Units** (mm, cm, m, in, ft) to the unit it was drawn in.
4. **Insert Mode**: **Single Sketch** puts the ticked layers into one sketch (the open one, or one new sketch on the plane clicked); **One Sketch per Layer** makes a sketch for each ticked layer, named after it (OUTLINE, DETAIL; " (2)" added when the name is taken).
5. Click **OK** (or press **Enter** with the pointer on the canvas): the dialog closes, the curves appear in the Fix green, the view fits them, and the status bar reads "Inserted 9 entities from r12_bracket.dxf. Skipped 1 text in r12_bracket.dxf: only sketch geometry is inserted. The selected DXF file does not contain units information. The design's units will be used." (shortened; the whole text is in its tooltip). Into the open sketch the insert is one undo step, "Insert DXF (Sketch1)"; new sketches are made together as one step, "Insert DXF", and are left closed: double-click one in the Browser to edit it. **Ctrl+Z** takes the whole insert back.

What comes in: lines, arcs, circles, ellipses, splines, points (as construction points, as the Point tool makes them) and polylines, their bulges as arcs; blocks are exploded with their position, scale and turn; a curve on a layer named **Construction** (any case) comes back as construction geometry, dashed, which is where Export DXF writes it (decision 167). Skipped and counted: text and MTEXT, dimensions, hatches and 3D objects. A damaged file is read in a recover mode when it can be, with a note ("damaged.dxf is damaged; it was read in recover mode, which repairs what it can."), and refused on the dialog's message line when it cannot ("malformed.dxf could not be read: it is not a DXF file, or it is damaged.").

Common mistakes: trying to drag an inserted curve: it is fixed; select it and click **Fix/UnFix** (section 3.3). Freeing a large import whole: one free outline of 2,000 segments takes about 47 s to solve on Dwayne's PC, so free only the curves you will change (`STATUS.md`, "Open known issues", "One large free piece still costs its diagnosis"; for the Phase 2 close-out planning). OK with no file says "Select a DXF file to insert", with every layer unticked "Tick at least one layer", with no plane clicked "Click an origin plane or a planar face for the new sketch", each on the dialog's message line. Y Distance's sign is the opposite of Insert SVG's: positive is above here and below there, each as Autodesk's help gives it. There is no rotation field (Confirm row DX8): turn the curves afterwards with Move/Copy, which keeps their Fix (section 7.17). DXF text is skipped (decision 160; importing it as sketch text is backlog P32). One Sketch per Layer from inside a sketch finishes that sketch and puts the new ones on its plane, not entered (Plane/Sketch reads "Sketch1's plane").

Evidence: `tests/ui/sketch/test_insert_dxf.py` (lines 103 to 239: into the open sketch with HOLES left out, X 10 and Y 5, the warning drawn, every row whole on the screen, one undo step; an inch DXF at its size; One Sketch per Layer from a sketch on XZ in an inch design; the plane clicked with no sketch open; Open); `tests/unit/sketch/test_insert_dxf_core.py` (lines 24 to 144; the Construction layer at line 103); `tests/unit/sketch/test_dxf_import.py` (the reader: counts, units, blocks, recover mode, splines); `handson_out/p2c6/REPORT.md` step 3 (2026-11-02: Insert DXF on the Solid tab, XY, the file, OK; the new sketch left closed; the 13 curves back where they were exported, the slot's centreline as construction; PASS). **BUILT**; the dialog and its words follow Autodesk's help [A2] [A3] [A5], outside the sketcher reference (**UNCONFIRMED**); Single Sketch first (DX1), the curves fixed (DX2), their ends joined (DX3), blocks exploded (DX4), no rotation (DX8), and the new sketches left closed, nothing left by Cancel or Esc and One Sketch per Layer's handling of an open sketch (DX23, decision 169) are Confirm rows (**UNCONFIRMED**); the layer counts, the status bar's count of what was skipped and the Construction layer read back are JJ CAD additions; DXF text as sketch text is backlog P32 (**PLANNED**, placed by the Phase 2 close-out planning).

### 12.3 Insert an SVG into a sketch

The example is `tests\data\insert_flag.svg`: a 40 x 20 mm flag with a 10 mm diagonal from its top left corner, and one text.

1. Inside a sketch, click **INSERT** on the Sketch tab, then **Insert SVG**, the entry after Insert DXF. Windows' **Select SVG File** dialog opens at once, filtered to `SVG (*.svg)`: the file comes first, as Fusion's help has it. Pick the file.
2. The **Insert SVG** dialog shows **Plane/Sketch** (the sketch's name, greyed), **SVG File** (the file's name), **X Distance** 0, **Y Distance** 0, **Z Angle** 0, **Horizontal Flip** and **Vertical Flip** unticked, **Scale** 1, then OK and Cancel. On the canvas a preview in the sketch blue sits centred on the sketch origin, with an amber **manipulator** at its centre: an arrow along X, an arrow along Y, a ring, and a grip on the drawing's top right corner. Nothing is inserted yet.
3. Type `10` in X Distance: the preview moves 10 mm right. Type `5` in Y Distance: it moves 5 mm **down** (positive is below the origin). Type `90` in Z Angle: it turns 90 degrees **clockwise** about its centre. Tick **Horizontal Flip**: mirrored left to right about its centre; **Vertical Flip**: top to bottom. **Scale** `2`: twice the size about its centre (a plain number above zero).
4. Or drag the manipulator: the X arrow's tip dragged right raises X Distance; the Y arrow's tip dragged *up* the screen lowers Y Distance; the ring dragged round sets Z Angle; the corner grip dragged outwards sets Scale. Each drag writes its field, and the same values typed give the same result.
5. Click **OK** (or press **Enter**): the curves arrive in the Fix green, fixed and joined as a DXF's do, the view fits them, the insert is one undo step, "Insert SVG (Sketch1)", and the status bar reads "Inserted 5 entities from insert_flag.svg. Skipped 1 text in insert_flag.svg: only sketch geometry is inserted."
6. **With no sketch open**: click **Insert SVG** on the Solid tab's **Insert** panel, pick the file, then click the **XY** square (or a flat face): a new sketch is made there and opened for the preview and the manipulator. **OK** keeps it with the drawing as one step, "Insert SVG", and leaves it closed; **Cancel**, **Esc** or the panel's **x** take the new sketch back with no undo step left, and so does **Ctrl+Z** while the preview is up: the dialog closes and **Ctrl+Y** has nothing to bring back (chunk 6 item X17, S174).

The drawing's size comes from the file, by the W3C's rules: its `width` and `height` in their units and its viewBox, so a file drawn in millimetres comes in at its size and a size with no unit is pixels at 96 to the inch (there is no Units field). Paths, rectangles, circles, ellipses, lines, polylines and polygons are read, inside groups and `use` references and through every transform; arcs stay arcs and Bezier curves become splines. Stroke, fill and style are ignored; text, images and other elements are skipped and counted.

Common mistakes: Y Distance's sign: positive moves the drawing down (Autodesk's help), the opposite of Insert DXF's. **Esc** on the canvas cancels the whole insert, not one field. Cancelling the file selection leaves the dialog open with **Select SVG File...** to choose again. A file that cannot be read ("malformed.svg could not be read: it is not an SVG file, or it is damaged.") or holds only text ("text_only.svg has no geometry a sketch can hold. ...") is named on the dialog's message line and nothing is loaded.

Evidence: `tests/ui/sketch/test_insert_svg.py` (lines 68 to 427: the file first and Autodesk's signs, the flips, the manipulator's drags against the same values typed, no sketch open, Cancel, Esc, the panel's close or another dialog leaving no sketch and no step, a step taken while the dialog is open, the fit, the refusals, Open); `tests/unit/sketch/test_svg_insert.py` (lines 46 to 165: the centring, the signs, the turn, the flips, the scale); `tests/unit/sketch/test_svg_read.py` (the reader). No hands-on step inserts an SVG yet. **BUILT**; the dialog follows Autodesk's help [A6] [A7], outside the sketcher reference (**UNCONFIRMED**); the file's sizes honoured (DX14, decision 162), the signs and the manipulator matching typed values (DX15), stroke and fill ignored (DX18), Scale applied once (DX19), the flips' axes and centre (DX21), the no-sketch path (DX23), the flips before the turn and the Y arrow (DX24) and the file chosen first (DX25) are Confirm rows (**UNCONFIRMED**, decisions 163 and 169); text skipped is a labelled departure (decision 161; backlog P31); Fusion's Control Point Frame waits for Control Point splines (backlog P7).

### 12.4 Export a sketch as DXF

1. **From the Browser** (Fusion's route): right-click a sketch's row, say **Sketch1**: the menu reads **Edit Sketch**, **Show Dimensions**, **Export DXF** (`jjcad/plugins/shell/browser.py:229-233`); click **Export DXF**. **From the File buttons**: click **Export DXF** on the application bar, after Save (it shares its icon with Export SVG: the tooltip tells them apart); its dialog adds a **Sketch** row first, set to the sketch being edited, else the one selected in the Browser, else the first.
2. The **Export DXF** dialog: **Unit** (the design's to start with; mm, cm, m, in, ft), **Visible Geometry** with **Points**, **Projected Geometry** (greyed: nothing is projected until Phase 4) and **Construction Geometry**, all ticked, then **Version**: **R2010** (keeps the unit, ellipses and splines) or **R12** (for older programs; a note under it reads "R12 carries no units: the numbers are in millimetres. Ellipses, splines and text curves become polylines within 0.1 mm."). OK and Cancel.
3. Click **OK**: Windows' **Export DXF** save dialog opens on the sketch's name (`Sketch1.dxf`) in the document's folder (your home folder for an unsaved document). Click **Save**: the dialog closes and the status bar reads "Exported Sketch1 to Sketch1.dxf: 5 entities (R2010, mm)." (an outline of joined lines and arcs counts as one).
4. What the file holds: lines, arcs, circles, ellipses and splines, each run of joined lines and arcs as one polyline, construction geometry on its own layer named **Construction** (Insert DXF reads it back as construction), points and centerlines on layer 0, text as its letters' outlines. Inserted again, every curve comes back within 0.000001 mm (R12's polylines within 0.1 mm).

Common mistakes: **Cancel** in the save dialog ends the command and writes nothing. A sketch with nothing to write under the ticked boxes is refused before a file is asked for ("Sketch3 has nothing to export with these settings"). A place that cannot be written keeps the dialog open with the reason on its message line ("x.dxf could not be written: ..."): choose another. In a document with no sketch the button opens nothing and the status bar says "There is no sketch to export: draw or insert one first". A name typed with another extension is kept as typed.

Evidence: `tests/ui/sketch/test_export_dxf.py` (lines 89 to 238: the Browser's route on the right-clicked sketch with no Sketch row and the boxes' starting ticks; File > Export DXF in an inch design writing R12 in inches with its note; no sketch and a cancelled save; nothing to write and an unwritable folder); `tests/unit/sketch/test_dxf_export.py` (lines 133 to 239: the bracket, card holder, slot, spline, polygon, ellipse and text back within a millionth in R2010; R12; the unit; the polylines; points and construction); `handson_out/p2c6/REPORT.md` step 3 (2026-11-02: the Browser's Export DXF on the bracket, "Exported Sketch1 to p2c6_bracket.dxf: 5 entities (R2010, mm)."; PASS). **BUILT**; the Browser's route and the dialog follow Autodesk's help [A8] [A9], outside the sketcher reference (**UNCONFIRMED**); the boxes ticked at the start (DX10) and the polylines (DX13) are Confirm rows (**UNCONFIRMED**); File > Export DXF, the version choice, the Construction layer and the status bar's words are JJ CAD additions (`docs/research/chunk-6-dxf-svg-spec.md` section 5); Projected Geometry is **PLANNED: Phase 4**.

### 12.5 Export a sketch as SVG

1. Click **Export SVG** on the application bar, after Export DXF (the same icon; its tooltip reads "Export a sketch's curves as an SVG file in millimetres, at its true size"). There is no Browser route: Fusion has no SVG export to follow. The **Export SVG** dialog shows **Sketch** (the sketch being edited, else the one selected in the Browser, else the first) and **Construction Geometry**, unticked, then OK and Cancel.
2. Click **OK**, then **Save** in Windows' **Export SVG** dialog (`Sketch1.svg`): the status bar reads "Exported Sketch1 to Sketch1.svg: 1 shape (SVG, mm)." (a closed outline is one shape).
3. Open the file in a web browser: it draws at its true size, the drawing with a 1 mm margin all round (the 90 x 55 mm card holder of `p2c6` is a 92 x 57 mm page), in black 0.25 mm lines with no fill.

What the file holds: millimetres with 6 decimals; lines and arcs joined into paths, each arc written in quarter turns at most (so Insert SVG gives a long arc back in pieces); circles and ellipses as themselves; splines and text letters as Bezier curves; construction geometry only when ticked, dashed in a layer named Construction; points never (an SVG has no point). Read back by Insert SVG or Open, every curve lies within 0.001 mm of where it was.

Common mistakes: opening the exported file with File > Open puts its page's top left corner on the sketch origin, not where the sketch was drawn (part A, section 8.5); Insert SVG centres it instead. The refusals are Export DXF's: nothing to write, a cancelled save, a place that cannot be written.

Evidence: `tests/ui/sketch/test_export_svg.py` (lines 73 to 132: the file written and drawn as its outline with construction left out, a cancelled save and nothing to write, an unwritable folder); `tests/unit/sketch/test_svg_export.py` (lines 79 to 250: every curve back within a thousandth, half turns, clockwise arcs, the page round each kind of curve, a degree-5 spline, millimetre units and 6 decimals, construction and points, text); `handson_out/p2c6/REPORT.md` step 5 (2026-11-02: the card holder exported, its page 92 x 57 mm in millimetres and its outline drawn by Qt's SVG renderer in place of a browser; PASS); the true size measured in a Chromium browser (`docs/status/phase-2-chunk-6-decisions.md`, S139 (8)). **BUILT** (a JJ CAD addition: Fusion has no SVG export, Autodesk's file-format table [A10]; the file follows the W3C's SVG 1.1 and CSS units, S139).

## 13. Coming in Phase N

> **Phase 2's close-out**: chunk 6b (the Phase 2 polish) built the backlog rows placed in it, each now a step or a sentence of its task above, and the close-out planning (Block C) places the open ones: SVG text on Insert SVG (P31) and DXF text as sketch text (P32) are placed in Phase 3 chunk 1; the cost of freeing a large import whole waits for the same planning (`STATUS.md`, "Open known issues", "One large free piece still costs its diagnosis").
>
> **Phase 4**: Extrude (and the E key that finishes the sketch, backlog F4), the other solid tools, picking a body's edges and faces inside a sketch (F1, F2), Measure (I), the Timeline's play buttons.
>
> **Phase 14**: the rest of the Preferences dialog (backlog A1; its Default Units page is built, section 12.1), toolbar customization (A2), the add-on manager.
>
> **Sketch features Fusion has and JJ CAD does not yet**, each a row of `docs/research/fusion-parity-backlog.md` (the list there is canonical; these are the ones a user is likely to look for): Control Point spline (P7), Conic curve (P8), Text On Path (P9), the Freeform and Paint selections and the selection filters (P10, P11), Change Parameters' Favorites, search, sort and CSV (P12), the rest of the Grids and Snaps menu (P62), Extend joining two elliptical arcs (P65), a right-click on an origin plane's Browser row for Create Sketch (P64), Close Spline on a spline with a Mirror or pattern copy (P75), SVG text inserted as a text object (P31), Insert SVG's Control Point Frame (with P7). The sketch origin pickable for a dimension or a constraint (P20) was built in chunk 5; chunk 6b built Grid Settings (P14, section 9), Extend's merge (P24, section 7.11), the outward offset of a corner beside a spline (P25, section 7.13), the toolbar's panels and drop-downs (P26, section 7), the pattern dialogs' Suppress (P29, section 7.15), the rest of Change Active Units with Preferences' default unit (P33, section 12.1) and a point dragged onto a point (P70, section 2). Edit Polygon on the badge (P15) and an arc's sweep dimensioned with D (P6) left this list as not Fusion's (decision 279).
