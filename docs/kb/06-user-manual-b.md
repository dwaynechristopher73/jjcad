# User manual, part B: Intermediate

**Who this is for:** Dwayne once the first sketch works (part A): holding geometry with constraints and dimensions, typing exact values, using expressions and parameters, every sketch tool that exists, and the command line.
**Read this when:** a sketch has to come out at exact sizes, something will not move or will not stop moving, or you want to use a tool for the first time.

Back to [INDEX.md](INDEX.md). Related: [06-user-manual-a.md](06-user-manual-a.md) (Beginner), [03-command-reference-b.md](03-command-reference-b.md) (every sketch command with its evidence and Fusion section), [03-command-reference-a.md](03-command-reference-a.md) sections 4.1 to 4.6 (the tables of value boxes, snaps, constraints, dimension types, expression functions and units), [02-ui-map.md](02-ui-map.md) (where each control sits), [10-glossary.md](10-glossary.md).

How this part is written: as part A, every task is numbered steps naming the control and its key, what the screen shows, the common mistake and the evidence (a test on the real window, or a step of a hands-on report on Dwayne's PC: `handson_out/p2c2/REPORT.md` of 2026-10-18, `p2c3` of 2026-10-18, `p2c4` of 2026-10-22, not in git). The three tables between `kb:generated` markers are written by `python tools/kb_gen.py` from the app itself. Every task is **BUILT**; the Fusion side is **FUSION-REFERENCE §n** or **UNCONFIRMED** as marked (a *Confirm row* is a behaviour built to the reference's stated expectation that research could not settle; Dwayne accepted every one as stated, having no Fusion install, so they stay UNCONFIRMED). Code is cited by file and line, read at `main @ 55ad577` (2026-10-23). Unbuilt features sit only in the "Coming in Phase N" boxes.

Words explained the first time they appear: *constraint*, *badge*, *degrees of freedom*, *hollow dot*, *padlock*, *driving* and *driven dimension*, *fx:*, *value box*, *snap*, *inference*, *construction geometry*, *profile*, *parameter*, *expression*, *alias*. The glossary has them all.

## 1. Reading the sketch screen

Inside a sketch the canvas tells you the state of every piece ([02-ui-map.md](02-ui-map.md) section 5.5; `jjcad/ui/viewer/scene.py`; `docs/status/phase-2-chunk-2.md`, "Dwayne's hands-on check of chunk 2", finding 1 for the colours):

| What you see | Meaning |
|---|---|
| a line, arc or circle in the sketch **blue** | it can still move: *under-constrained* |
| a brighter, thicker blue | hovered (whiter) or selected (saturated, 4 px) |
| a **white** curve | fully held by constraints and dimensions: it cannot move |
| a **green** curve or point | pinned where it is by a Fix constraint |
| a **red** curve | in conflict: a rule cannot be satisfied (only when a saved file that cannot be solved is opened; a conflicting constraint you add is refused instead) |
| a **dashed** curve | construction geometry (section 8) |
| a small grey pictogram beside a curve, a **badge** | one constraint the curve carries (a tangent sign, an equals sign, a vertical bar...); click it to select the constraint |
| a small ring at a curve's end, a **hollow dot** | a *free end*: joined to nothing |
| a shaded area | a closed *profile* (the area a solid tool will use in Phase 4) |
| the status bar's right end: "Sketch1: 5 degrees of freedom" | the number of independent ways the geometry can still move; "Sketch1: Fully constrained" when it is 0; "Over-constrained: d2 (45 mm) conflicts with d1 (40 mm)" names a conflict |
| the Browser's icon on the sketch row | a **padlock** when fully constrained, a quarter circle otherwise |

The grid's spacing follows the zoom (`jjcad/plugins/sketch/controller.py:54-58`); the palette's Show check boxes hide badges, points, dimensions, the fill and construction geometry (section 9).

Evidence: `tests/ui/sketch/test_sketch_chunk2_feedback.py::test_determined_curve_goes_neutral_and_the_browser_shows_the_padlock` (line 88), `::test_unsolvable_sketch_loads_red_with_the_over_constrained_label` (65); `tests/ui/sketch/test_sketch_chunk2_badges.py` (lines 54-100); `handson_out/p2c2/REPORT.md` steps 1, 5, 8, 10. **BUILT**; **FUSION-REFERENCE §3** for the roles of the colours (the values are JJ CAD's); the red on load is U8 (**UNCONFIRMED**, accepted).

## 2. Selecting and dragging inside a sketch

1. Move the cursor over a line: it brightens. **Click** it: it turns the selection blue and the status bar's right side counts it ("1 line selected"; "2 lines, 1 point selected"; `jjcad/core/sketch/editor.py:362-372`). **Ctrl + click** a second line: both; **Ctrl + click** the first again: only the second; **Shift + click** adds too. **Esc** clears; the sketch stays open.
2. **Drag a box** right-to-left (dashed) across part of the drawing: every curve it touches is selected; left-to-right (solid): only curves wholly inside.
3. **Press** on a free end (a hollow dot) and **drag**: the line stretches live under the cursor; the other end stays. Release, then **Ctrl+Z**: it goes back in one step. Press on a circle's edge and drag: its radius changes; on its centre: it moves.
4. A point is picked before the curve under it (so a drag at a corner takes the corner); a point that is fully held does not move when dragged, and nothing is recorded.
5. **Right-click** on a sketch item: it is selected and the ring opens with the list under it filtered to what applies (section 3.5); inside a sketch a right-click never picks a body.

Common mistake: dragging a curve that carries a Horizontal or a Fix: the drag is limited by the rules (the line stays level, the fixed point stays put); that is the point of constraints, not a fault.

Evidence: `tests/ui/sketch/test_sketch_chunk2.py` (lines 80-324: hover, click, Ctrl, Shift, boxes, point before curve, the right-click, the live drag as one undo step, a held point, the circle's edge and centre); `handson_out/p2c2/REPORT.md` steps 1 to 3. **BUILT**; **FUSION-REFERENCE §6.9, §8**; the pick priority is U23 and the circle drags U22 (**UNCONFIRMED**, accepted).

## 3. Constraints

A **constraint** is a rule the sketch keeps true whatever else moves. Some you add with the twelve tools of the Sketch tab's **Constraints** panel; most are written for you as you draw (section 3.8). Each tool picks one or two things and applies the rule; the tool then stays active for the next pair until **Esc**. A tool started with a valid selection already made applies at once (`jjcad/plugins/sketch/constraint_tools.py:1-19`). The full table with the picks each accepts is in [03-command-reference-a.md](03-command-reference-a.md) section 4.3.

### 3.1 The twelve tools

| Tool | Pick | Result |
|---|---|---|
| Horizontal/Vertical | one line, or two points | the line (or the pair) snaps to whichever axis is nearer |
| Coincident | two points, or a point and a curve | the second moves onto the first (the point onto the curve) |
| Tangent | two curves (a line and an arc or circle, or two curved ones) | they touch smoothly |
| Equal | two lines, or two arcs or circles | the second takes the first's length or radius |
| Parallel, Perpendicular, Collinear | two lines | the rule says it |
| Fix/UnFix | points or curves (several at once from a selection) | pinned where they are, drawn green; on fixed geometry the same tool unpins |
| Midpoint | a point and a line | the point moves to the middle of the line (lines only; arcs are backlog P5) |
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

Evidence: `tests/ui/sketch/test_sketch_chunk2_constraints.py::test_constraints_panel_horizontal_vertical_tool_stays_active_and_takes_the_nearer_axis` (line 75); `handson_out/p2c2/REPORT.md` step 4. **BUILT**; the tool staying active and Ctrl+click on a badge are U24 (**UNCONFIRMED**, accepted).

### 3.3 Pin geometry with Fix, and fully constrain a sketch

1. Click **Fix/UnFix**, then click both ends of a line: each turns green and stays where it is.
2. Click **Fix/UnFix** again and click a green point: the green goes (UnFix).
3. Drag a box round the whole drawing, then click **Fix/UnFix**: every curve turns green, the status bar reads **Sketch1: Fully constrained** and the Browser's icon turns into the padlock. Click Fix on one line: it loses the green, the count and the icon revert.

Common mistake: fixing everything to get the padlock: it works, but a fixed sketch cannot be driven by dimensions later; the usual way is dimensions and relations (sections 4 and 6).

Evidence: `tests/ui/sketch/test_sketch_chunk2_constraints.py::test_fix_turns_geometry_green_and_counts_as_constrained_and_unfix_reverts` (line 218); `handson_out/p2c2/REPORT.md` steps 5 and 8. **BUILT**; **FUSION-REFERENCE §9.2, §3**.

### 3.4 Equal and Coincident: which one moves

1. Click **Equal**, click a horizontal line, then a vertical one: the *second* takes the first's length (reference §14.11).
2. Click **Coincident**, click a rectangle's corner, then a circle's centre: the circle jumps to the corner (the second pick moves onto the first). **Ctrl+Z** puts it back.

Common mistake: picking in the wrong order and getting the wrong one resized or moved: the first pick is the one that stays.

Evidence: `tests/ui/sketch/test_sketch_chunk2_constraints.py::test_equal_resizes_the_second_pick_and_a_conflict_is_refused_naming_both` (line 119); `handson_out/p2c2/REPORT.md` step 6. **BUILT**; **FUSION-REFERENCE §9.2, §14.11**.

### 3.5 The right-click list offers only what fits

1. Click a line, **Ctrl + click** a second line, then **right-click** one of them: under the ring, after Delete, the list shows only the constraints valid for two lines (Equal, Parallel, Perpendicular, Collinear, Symmetry...) and none that needs a point or a circle (`jjcad/plugins/sketch/__init__.py:373-386`).
2. Click **Parallel** there: the two lines turn parallel, with a badge beside each.

Evidence: `tests/ui/sketch/test_sketch_chunk2_constraints.py::test_preselect_then_right_click_lists_only_the_valid_constraints_and_delete_coincident_splits_a_chain` (line 168). **BUILT**; **FUSION-REFERENCE §8, §12**.

### 3.6 When a constraint is refused

A constraint that cannot hold with the others is refused and nothing is added; the status bar names the constraints in the way, in plain English ("Vertical cannot be added: it conflicts with the Fix constraints on this line's two ends"; the form is `jjcad/core/sketch/editor.py:428`, the words `editor.py:116-118` and `jjcad/core/sketch/describe.py`, since chunk 3 item 5). One that the sketch already satisfies is refused with "Already satisfied by the existing constraints, so nothing was added" (`editor.py:402`) and gets no badge.

1. Fix both ends of a line. Click **Horizontal/Vertical** and click the two fixed points: nothing moves and the status bar names the two Fix constraints.
2. Click **Horizontal/Vertical** on a line that is already horizontal: the "Already satisfied" message, no badge.

Evidence: `handson_out/p2c2/REPORT.md` step 5 (the texts before chunk 3 named the constraints by ID; the plain-English form came with `710e719`, `docs/status/phase-2-chunk-2.md`, "Chunk 2 known issues"); `tests/ui/sketch/test_sketch_chunk2_constraints.py` line 119. **BUILT**; **FUSION-REFERENCE §9.3** for the refusal; the wording is U26 and a Confirm row (**UNCONFIRMED**, accepted).

### 3.7 Remove a constraint

1. Click a badge: it takes the selection colour. Press **Del**: the constraint is gone, the geometry is free again (the badge with it).
2. The joints of a chain carry no badge. Click the joint of two lines (the corner): it is selected; **right-click**, click **Delete Coincident**: the two ends come apart, each with its hollow dot.
3. Deleting a curve (click it, **Del**) deletes its constraints and dimensions with it.

Evidence: `tests/ui/sketch/test_sketch_chunk2_badges.py::test_badge_appears_is_hoverable_selectable_and_deletable` (line 54); `handson_out/p2c2/REPORT.md` step 6; `handson_out/p2c4/REPORT.md` step 8 (a polygon's badge deleted). **BUILT**; **FUSION-REFERENCE §6.8, §12, §14.9**.

### 3.8 Constraints written for you: snaps and inference

While a create tool runs, the cursor **snaps** to exact places and a small marker shows which: an endpoint or centre, a midpoint, the crossing of two curves, a point on a curve, the sketch origin. A dashed **tracking line** shows an alignment with a point you rested on. Beside the cursor a glyph (the badge's pictogram) says which constraint the click will write (`jjcad/plugins/sketch/tools.py:9-23`; the table of snaps and their precedence is [03-command-reference-a.md](03-command-reference-a.md) section 4.2).

1. Press **L**, move the cursor onto an arc's end: the endpoint marker and the coincident glyph appear. Hold **Ctrl**: both vanish (Ctrl gives no snap for that pick). Click the end and move on along the arc's direction: the tangent glyph; click: the new line leaves the arc smoothly with a Tangent badge.
2. Hold **Shift** over the middle of a line: the midpoint marker sits at its middle wherever the cursor is along it; click: a Midpoint badge.
3. Move onto the crossing of two lines: the intersection marker; a click there joins the point to both lines.
4. **Rest the cursor** on a line's endpoint for about half a second (the 400 ms *dwell* adds it to the tool's *inference set*), start a line elsewhere and move level with that endpoint: a dashed tracking line runs from it and the horizontal glyph shows; click: a Horizontal badge between the two points. Rest on a line's body, start a line and move nearly parallel to it: the parallel glyph, and a Parallel badge on the click.
5. In the Sketch Palette tick **Snap to grid**, then click two points off the grid lines: both ends land on grid crossings. An object snap still wins over the grid.
6. Press **L** and click where the two axes cross (the **sketch origin**), then a second point, **Esc**: the start has no hollow dot, because it is joined to the origin, and the count reads 2 degrees of freedom, not 4. Drag that start: it stays put; right-click it, **Delete Coincident**: it is free (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4g)", fix 6).

What each click writes: a coincident on a point (no badge) or a curve, a midpoint, two coincidents at an intersection, Concentric for a centre placed on a circle's centre, Tangent for Shift over a circle or a line leaving an arc along it, Horizontal or Vertical for an alignment, Parallel or Perpendicular; the grid writes nothing. Common mistake: fighting a snap: hold **Ctrl** for that click.

Evidence: `tests/ui/sketch/test_sketch_chunk4_inference.py` (lines 111-413); `tests/ui/sketch/test_sketch_chunk4_command_line.py::test_a_click_on_the_origin_and_a_typed_0_0_join_the_sketch_origin` (line 235); `handson_out/p2c4/REPORT.md` steps 2, 3, 13, 14. **BUILT**; **FUSION-REFERENCE §2.3, §9.3, §14.7**; the glyphs are U25, and the dwell, the grid yielding, tracking writing H/V and the origin's precedence (departure 38) are Confirm rows (**UNCONFIRMED**, accepted 2026-10-23).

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

1. Press **D**, click the same top side again, move the cursor up and to the right at a slant, and click. A box titled **Over-constrained dimension** says: "This dimension would over-constrain the sketch: that measure is already set by the other constraints and dimensions. Create it as a driven (reference) dimension instead?" with **Create driven** and **Cancel** (`jjcad/plugins/sketch/controller.py:48-52, 443-463`).
2. Click **Create driven**: the new dimension appears in parentheses, `(60)`, with no value box (there is nothing to type: it follows the geometry). **Cancel** makes nothing and leaves the tool running.
3. Click the `(60)` text (selected), **right-click**, click **Toggle Driving**: it would now drive, and the earlier 60 is the one that is redundant. Right-click, **Toggle Driven** to put it back.

Common mistake: wanting a driven dimension from the start: right-click **before** the placement click and choose **Driven/Driving** in the list (section 4.4).

Evidence: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py::test_over_constraining_dimension_is_created_driven_with_the_warning_and_toggle_driving_from_the_list` (line 288); `handson_out/p2c3/REPORT.md` step 2. **BUILT**; **FUSION-REFERENCE §9.3, §10.3**; the wording is U26 (**UNCONFIRMED**, accepted).

### 4.3 Circles: diameter or radius

1. Press **D**, click a circle, click to place: a diameter dimension, `Ø20`; type `8`, Enter: the circle shrinks.
2. Press **D**, click the circle, **right-click** before placing: the list offers **Radius/Diameter** and the other overrides; click **Radius**, then click to place: a radius dimension, `R4`; on a circle already sized it comes through the over-constrained box as `(R4)`.

Evidence: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py::test_circle_diameter_right_click_radius_before_placing_only_and_driven` (line 210); `handson_out/p2c3/REPORT.md` step 6. **BUILT**; **FUSION-REFERENCE §10.1**.

### 4.4 The right-click overrides, and what cannot change after placing

Before the placement click, a right-click lists: **Radius/Diameter**, **Driven/Driving**, **Pick Circle/Arc Center/Tangent** (measure to a circle's centre or its edge), **Aligned**, **Horizontal**, **Vertical** (lock the zone), **Diameter to centreline** (twice the distance from a point to a centerline, for turned parts). After the placement click none of them is offered: to change a dimension's type, delete it and make it again (reference §14.12).

Evidence: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py::test_line_to_circle_centre_by_default_pick_tangent_to_the_edge_and_the_horizontal_lock` (line 347), `::test_two_lines_angle_by_text_position_parallel_lines_and_point_to_line` (151); `handson_out/p2c3/REPORT.md` step 10 (two circles centre to centre, a Confirm row). **BUILT**; **FUSION-REFERENCE §10.1, §14.12**.

### 4.5 Edit, move and delete a dimension

1. **Double-click** a dimension's text: its value box opens with the value selected. Type a new number and **Enter**: the geometry follows. **Esc** keeps the old value.
2. Type `3/8 in` and Enter: the dimension reads `fx: 9.525` (three eighths of an inch in millimetres; a bare number is in the document's unit, mm). Type `-5`: refused with "A distance must be greater than zero" and the box stays open.
3. **Drag** a dimension's text: it moves (one undo step). Click a text and press **Del**: the dimension is gone.

Common mistake: pressing a tool letter while the box is open: it is typed into the box (no tool starts), by design, so that `d1 / 2` can be typed.

Evidence: `tests/ui/sketch/test_sketch_chunk3_value_box.py::test_escape_keeps_the_measured_value_a_unit_a_name_an_expression_and_name_equals_value` (line 144), `::test_tool_letters_typed_into_the_box_stay_letters_and_open_no_tool_or_search` (247); `tests/ui/sketch/test_sketch_chunk3_dimensions.py::test_dimension_text_is_hoverable_selectable_deletable_and_its_drag_is_one_undo_step` (line 127); `handson_out/p2c3/REPORT.md` steps 3 and 10. **BUILT**; **FUSION-REFERENCE §10.2, §10.4**; the drag is U28 and `3/8 in` U29 (**UNCONFIRMED**, accepted); the refusal of a negative value is a JJ CAD Confirm row.

### 4.6 Dimensions after Finish Sketch

1. Click **Finish Sketch**: the dimensions are hidden in the model view.
2. **Right-click** the sketch's row in the Browser and tick **Show Dimensions**: they appear, and the choice is saved with the file.
3. **Double-click** a shown dimension's text outside the sketch: its value box opens; Enter applies the change without entering the sketch.

Evidence: `tests/ui/sketch/test_sketch_chunk3_value_box.py::test_finish_hides_the_dimensions_until_the_browser_shows_them_and_a_double_click_reopens_one_outside_the_sketch` (line 263); `handson_out/p2c3/REPORT.md` step 9; `docs/status/phase-2-chunk-4.md`, session 4g checklist item 3. **BUILT**; **FUSION-REFERENCE §1, §10.2**.

## 5. Typing exact sizes while you draw: the value boxes

Once a create tool has its first point, small text boxes sit beside the cursor: **Length** and **Angle** for a line, **Width** and **Height** for a rectangle, **Diameter** for a circle, **Radius** for the tangent arc while it is dragged (the list per tool is [03-command-reference-a.md](03-command-reference-a.md) section 4.1). The keyboard is in the first box with its live value selected, so typed digits replace it with no click (`jjcad/ui/value_box.py:1-21`; `jjcad/plugins/sketch/tools.py:39-51`).

1. Press **L**, click a start point, type `30`: the digits appear in the Length box. Press **Tab**: a **padlock** is drawn beside the 30 (the value is locked) and the keyboard moves to Angle. Move the cursor around: the line stays 30 mm long and only its angle follows. Click: a 30 mm line with a driving dimension reading 30.
2. Press **L**, click, type `30`, **Tab**, `45`, **Tab**: both boxes locked; press **Enter** (or click): a 30 mm line at 45 degrees with two dimensions.
3. Press **L**, click two points without typing: a line with no dimension at all. Press **Esc**.
4. **Shift+Tab** goes back to the previous box (its lock stays); clearing a typed value drops the lock; **Esc** with something typed exits the tool and drops the rubber band; **Enter** commits what is typed and lets the rest follow the cursor until the click.
5. The same with **R** (`40`, Tab, `25`, click: a 40 x 25 rectangle with two dimensions), **C** (`12`, Enter: a Ø12 circle), and the press-drag tangent arc (type `10` during the drag: R10).

Common mistakes: Tab without typing only moves on and locks nothing. A typed value becomes a driving dimension; a value you merely watched in the box does not. Tool letters typed into a box stay letters.

Evidence: `tests/ui/sketch/test_sketch_chunk3_tool_boxes.py` (lines 76-303); `handson_out/p2c3/REPORT.md` steps 7 and 8. **BUILT**; **FUSION-REFERENCE §4, §14.4**; the first box focused and Shift+Tab are U9 and U10 (**UNCONFIRMED**, accepted).

## 6. Expressions and parameters

A dimension or a parameter can hold an **expression** instead of a number: `width / 2`, `2 in`, `3/8 in`, `60 deg`, `d1 * 2 + 3 mm`, `max(d1, 10)`. The dimension's text then starts with **fx:** (`fx: 25.4`) to say its value is computed. Units: `mm`, `cm`, `m`, `in` (or `"`), `ft`, `yd`, `mil`, `micron` for lengths, `deg`, `rad`, `grad` for angles; a bare number is in the document's display unit (mm). The functions (`sin`, `cos`, `sqrt`, `round`, `max`, `min`, `if`...) and units are tabled in [03-command-reference-a.md](03-command-reference-a.md) section 4.6 (`jjcad/core/expressions.py`). While a value box is open, clicking another dimension's text inserts its name at the caret (`jjcad/ui/value_box.py:16-17`).

### 6.1 A user parameter that drives a dimension

A **parameter** is a named value: *user parameters* are the ones you add (the sample part has L, W, H and R); *model parameters* are every dimension, listed under its sketch as d1, d2... and renamable.

1. Click **Change Parameters** (Modify panel, on the Solid tab and the Sketch tab): a table docks in the right column with the columns Name, Unit, Expression, Value, Comments, an **Automatic Compute** check box (ticked), **Apply**, **Add** and **Delete** (`jjcad/plugins/sketch/parameters_panel.py:1-23, 57-62`). The sketch stays open; the table is modeless.
2. Click **Add**: a new row with the Name cell in edit. Type `width`, press **Tab**, type `2 in`, press **Enter**: the row reads width, mm, 2 in, 50.8 mm.
3. **Double-click** a dimension's text on the canvas, type `width / 2`, Enter: the side becomes 25.4 mm and its text reads `fx: 25.4`; the Model Parameters row for that dimension shows the expression.
4. In the table, double-click width's Expression cell, type `3 in`, Enter: the rectangle grows on screen without touching the sketch; the dimension reads `fx: 38.1`.
5. Rename: double-click a model parameter's Name cell (say d9), type `side`, Enter: the row reads side and every expression that used d9 now reads `side / 2`. A rename keeps the dimension itself.
6. Select a user parameter row and click **Delete** (or press Del): refused in plain English while any expression uses it; otherwise removed.
7. Untick **Automatic Compute**: edits are shown in italics and applied together on **Apply**.

Common mistakes: a name already in use, or one that is not a plain word, is refused in the status bar and the cell goes back. Closing the table with its **x** and looking in the View menu as the status message says: it comes back from the **Change Parameters** button (the message is a known wrong text, part A section 3.1). A cell being edited keeps tool letters; a row merely clicked does not: pressing **L** then starts Line (`docs/status/phase-2-chunk-4-decisions.md`, departure 16).

Evidence: `tests/ui/sketch/test_sketch_chunk3_parameters.py` (lines 134-298: the table from the Sketch tab, add by typing, expressions, rename, delete, Automatic Compute, tool letters in a cell, the Solid tab's button, the unsaved-changes prompt after an edit); `tests/ui/sketch/test_sketch_chunk4_parameters.py` (lines 57-132: a rename followed on screen, a row clicked then a tool letter); `handson_out/p2c3/REPORT.md` steps 4 and 5; `handson_out/p2c4/REPORT.md` step 15. **BUILT**; **FUSION-REFERENCE §10.4, §10.5**; Favorites, search, sort and CSV are **PLANNED** (backlog P12).

## 7. Every sketch tool

The Create panel's buttons and their dropdowns, in order. A button with an arrow beside it holds a family; while one of them runs, the Sketch Palette's **Feature Options** drop-down lists the family and switching there starts the other type in place of the running one, dropping the picks so far (`jjcad/plugins/sketch/palette.py:188-218`). A tool started from a dropdown lights no toolbar button; a family's own button lights while its own tool runs (U34). Every create tool repeats until **Esc** or **Enter**; every click takes its snap's constraint (section 3.8); every typed value becomes a dimension (section 5). The evidence for each tool is the `p2c4` report (2026-10-22) and the chunk 4 UI tests; the full entries with Fusion sections and departures are [03-command-reference-b.md](03-command-reference-b.md) sections 2 to 10.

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

1. Open the **2-Point Rectangle** button's arrow and click **3-Point Rectangle**: click a corner, click the second corner (this sets the width *and* the turn of the rectangle), then click a point that sets the height: a turned rectangle with Perpendicular and Parallel badges only (no Horizontal). Value boxes Distance 1, then Distance 2.
2. From the same arrow, **Center Rectangle**: click the centre, then a corner; while you move, dashed diagonals show in the rubber band; placed, the rectangle has two dashed construction diagonals and a construction centre point held on both (two point-on-line badges). Boxes Width, Height.

Common mistake: picking Center Rectangle and clicking a corner first: the first click is the centre.

Evidence: `tests/ui/sketch/test_sketch_chunk4_shapes.py` (lines 125-246); `handson_out/p2c4/REPORT.md` step 5. **BUILT**; **FUSION-REFERENCE §5.2**; the constraint sets are U13 (**UNCONFIRMED**, accepted).

### 7.3 The circles: 2-Point, 3-Point, 2-Tangent, 3-Tangent

1. **Center Diameter Circle** button's arrow > **2-Point Circle**: click the two ends of a diameter (type `20` for Ø20).
2. **3-Point Circle**: three clicks on the circle; no value box.
3. **2-Tangent Circle**: click two lines, then click a point (or type a Radius, say `8`): the circle touches both lines on the side the cursor is, with two Tangent badges. Lines only: an arc or circle is refused with a message (backlog P4, research).
4. **3-Tangent Circle**: click three lines of a triangle: the circle touching all three nearest the picks (inside the triangle: its incircle).

Common mistake: with a 2-Tangent Circle, clicking the point on the wrong side of the corner: the circle is drawn on the cursor's side; Ctrl+Z and click on the other side. A known cosmetic fault: the 3-Tangent Circle's three tangent badges stack on one side of the circle (backlog P22).

Evidence: `tests/ui/sketch/test_sketch_chunk4_shapes.py` (lines 281-376); `handson_out/p2c4/REPORT.md` step 6. **BUILT**; **FUSION-REFERENCE §5.3**; 2-Tangent on lines only is departure 13 (**UNCONFIRMED**), 3-Tangent nearest the picks departure 14.

### 7.4 The arcs: 3-Point, Center Point, Tangent

1. Click **3-Point Arc** (its own button): click one end, the other end, then move the cursor: the arc bulges to whichever side of the chord the cursor is; click to place. Value box Chord length.
2. The button's arrow > **Center Point Arc**: click the centre, click the first end (the radius), then move round: the sweep follows the cursor's travel, either way round; click, or type an **Angle** (`90`) and Enter: a 90-degree arc with an angle dimension (shown in degrees in Change Parameters, where `60 deg` typed changes it).
3. The arrow > **Tangent Arc**: the first click must be on the end of a line or an arc; a click on empty canvas says "Tangent Arc starts on the end of a line or an arc; click one". Then move and click, or type a Radius: the arc leaves that end smoothly with a Tangent badge.

Evidence: `tests/ui/sketch/test_sketch_chunk4_arcs.py` (lines 59-294); `handson_out/p2c4/REPORT.md` steps 1 and 4. **BUILT**; **FUSION-REFERENCE §5.4**; the live bulge and sweep are U15 (**UNCONFIRMED**, accepted).

### 7.5 Polygons

1. Click **Circumscribed Polygon**: click the centre, type `6` into the **Sides** box (Tab reaches it; it starts at 6 and then at the last count used), move and click: a hexagon whose sides touch the circle of the cursor's radius; one badge at the centre (one *polygon* constraint: equal sides, equal centre distances) and a construction centre point.
2. The arrow > **Inscribed Polygon**: the centre, then a vertex. **Edge Polygon**: the two ends of the first side, then a click on the side the polygon goes.
3. Click the polygon badge, press **Del**: the six lines stay, now free (the degrees of freedom jump from 4 to 14).

Evidence: `tests/ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py` (lines 81-167); `handson_out/p2c4/REPORT.md` step 8. **BUILT**; **FUSION-REFERENCE §5.5**; one composite badge is U14 and the centre point departure 7 (**UNCONFIRMED**, accepted); Edit Polygon on the badge is backlog P15.

### 7.6 Ellipse

1. Click **Ellipse**: click the centre; type `30` (Major), **Tab**, `30` (Angle), click; type `15` (Minor), Enter: an ellipse with semi-axes 30 and 15 turned 30 degrees, its two dashed half-axis lines from the centre (construction, each with a point-on-curve badge at its outer end) and three dimensions.

Evidence: `tests/ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py::test_ellipse_30_tab_30_click_15_enter_has_those_axes_dashed_half_axis_lines_and_their_badges` (line 354); `handson_out/p2c4/REPORT.md` step 9. **BUILT**; **FUSION-REFERENCE §5.6**; the half-axis lines are departure 6 (**UNCONFIRMED**, accepted).

### 7.7 Slots

1. Click **Center to Center Slot**: click one arc centre, the other, then a point that sets the width (or type Distance, Angle, then Width): a slot of two lines and two end arcs, tangent at the joints, the arcs Equal, a construction centreline; the count rises by 5.
2. Press **D**, click an end arc, type `5`, Enter: both arcs take radius 5 (they are Equal).
3. The arrow holds **Overall Slot** (the two outer ends, then the width), **Center Point Slot** (the slot's centre, one arc centre, the width), **3-Point Arc Slot** (centre A, centre B, a point on the curved path, the width) and **Center Point Arc Slot** (the path arc's centre, one end centre, the other, the width): a curved slot is held by one *slot_arc* badge on its path arc.

Evidence: `tests/ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py` (lines 198-308); `handson_out/p2c4/REPORT.md` step 7. **BUILT**; **FUSION-REFERENCE §5.7**; the curved slot's one badge is departure 21.

### 7.8 Fit Point Spline, and its right-click entries

1. Click **Fit Point Spline**: click four points; a thin preview curve runs through them and the cursor. Click the **green check** beside the last point: the spline is finished, open, and the tool still runs for another. Press **Enter** to end the tool (**Esc** instead drops the spline in progress).
2. Click the spline: amber handles appear at its two ends; drag one: the end's direction turns. Click a fit point: its own tangent handle appears.
3. **Right-click** the selected spline: **Close Spline** (later **Open Spline**), **Insert Fit Point** (then click on the spline where the point goes), **Toggle Curvature Display** (a violet comb showing how sharply it bends), **Activate Curvature Handle** on an end handle.
4. A spline started by a **press-drag** from a line's end leaves it tangent. The **Curvature** constraint (Constraints panel) joins a spline's end smoothly to a line or an arc that meets it.
5. A click on the first fit point while drawing closes the spline (three points or more).

Common mistake: Esc to finish: Esc discards the spline being drawn (Fusion's rule, U16); use the green check or Enter.

Evidence: `tests/ui/sketch/test_sketch_chunk4_spline.py` (lines 124-497); `handson_out/p2c4/REPORT.md` step 10. **BUILT**; **FUSION-REFERENCE §5.8**; the handles and right-click entries are departures 25 to 31; Control Point spline is **PLANNED** (backlog P7).

### 7.9 Point

1. Click **Point**: each click places a construction point (a point on a line takes a point-on-line badge); **Esc** ends the tool and a later click places nothing.

Evidence: `tests/ui/sketch/test_sketch_chunk4_shapes.py::test_point_places_construction_points_one_on_a_line_with_a_badge_and_esc_ends_it` (line 438); `handson_out/p2c4/REPORT.md` step 11. **BUILT**; **FUSION-REFERENCE §5.10**.

### 7.10 Text, Edit Text, Explode Text

1. Click **Text**: click two opposite corners of the text's frame. The **Text** dialog opens in the Command panel: String, Font, Bold and Italic, Height, Spacing %, Flip H and Flip V, Horizontal and Vertical alignment, Angle, then **OK** and **Cancel** always in view. Type `JJ` in String (an `s` typed here is an s), set Height `12`, click **OK**: the letters are built from the font on the canvas, the frame drawn dashed with its two corner points.
2. The letters take part in profiles: click the area round them inside a rectangle: the fill has holes where the letters are.
3. **Double-click** a letter (or right-click the text, **Edit Text**): the dialog returns filled in; change the string, OK.
4. Right-click the text, **Explode Text**: the letters become green fixed lines and curves joined end to end, the text and its height parameter are gone, and a double-click on them opens nothing.

The height is a model parameter (`text_height`) in Change Parameters; the frame can be dimensioned. Common mistake: a font with no glyph for a letter, an empty string or an unreadable height keeps the dialog open with a plain message; Cancel, the panel's x or Esc drops the text.

Evidence: `tests/ui/sketch/test_sketch_chunk4_text.py` (lines 101-360); `tests/ui/sketch/test_sketch_window_fits_screen.py::test_the_text_dialog_shows_ok_cancel_and_its_first_fields_in_the_command_panel_and_the_window_stays_on_screen` (line 78); `handson_out/p2c4/REPORT.md` step 12. **BUILT**; **FUSION-REFERENCE §5.11**; the literal string, the height parameter, rotation by the Angle field and Explode's fixed curves are departures 9, 10 and 32 (**UNCONFIRMED**, accepted); letters in profiles U18; Text On Path **PLANNED** (backlog P9).

## 8. Construction geometry and the centerline

**Construction geometry** is drawn dashed, helps place other geometry, never bounds a profile and never becomes part of a solid. A **centerline** is dashed too but does split profiles, and a dimension from a point to it can be made twice the distance (Diameter to centreline).

1. Select a circle and press **X** (Normal / Construction): it turns dashed and the shaded area inside it goes. **X** again: solid and shaded.
2. With nothing selected press **X**: the palette's **Linetype** flips from Normal to Construction (and back), so what you draw next is construction; the status bar says so. (A JJ CAD reading of X with nothing selected, a Confirm row.)
3. In the Sketch Palette set **Linetype** to **Centerline** and draw a line down through a rectangle: dashed, and the two halves shade as separate profiles; a click in one half selects it ("1 profile selected"). Set Linetype back to **Normal**.
4. Untick **Show Profile** in the palette: the fill goes and clicks no longer pick profiles.

Evidence: `tests/ui/sketch/test_sketch_chunk2_profiles.py` (lines 96-194); `tests/ui/sketch/test_sketch_chunk2_commands.py::test_x_with_nothing_selected_flips_the_linetype_and_shows_no_dialog` (line 19); `tests/ui/sketch/test_sketch_chunk2_palette.py::test_linetype_selector_sets_new_geometry_and_converts_the_selection` (line 317); `handson_out/p2c2/REPORT.md` step 7. **BUILT**; **FUSION-REFERENCE §2.4**; the fill's look is U7 (**UNCONFIRMED**, accepted).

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

Common mistake: untick **Auto look at sketch** and then wonder why Create Sketch no longer turns the view: use **Look At**. The **Show Dimensions** box's tooltip still reads "nothing to show until chunk 3": a stale text, the box works.

Evidence: `tests/ui/sketch/test_sketch_chunk2_palette.py` (lines 67-371); `handson_out/p2c2/REPORT.md` step 9; `handson_out/p2c4/REPORT.md` step 16 (the minimized palette, a Confirm row for departure 36 as changed). **BUILT**; **FUSION-REFERENCE §2.1**; the defaults are U6 (**UNCONFIRMED**, accepted); the two preferences sit here because a Preferences dialog is **PLANNED** (backlog A1, Phase 14).

## 10. The command line

A JJ CAD addition after AutoCAD's: a strip above the Timeline where you run tools by typing an **alias** (a short name) and place points by typing coordinates (`jjcad/plugins/shell/command_line.py:1-23`; `jjcad/core/command_line.py:1-20`). Fusion has no equivalent (reference §16; plan departures 1 to 3 and 33 to 35).

1. Click **View > Command line**: a strip titled Command line appears above the Timeline (ticked in the menu; the choice is kept across restarts). Its left part reads `Command:`; its right part is a text field whose placeholder reads "Type a command (L, C, REC, A, D...) or a point (x,y  @dx,dy  @r<angle)".
2. Inside a sketch, click in the field, type `L` and press **Enter**: Line starts and the left part reads "Line: click, or type a point as x,y  @dx,dy  @r<angle; Enter ends, Esc cancels".
3. Type `0,0` Enter, `@40,0` Enter, `@30<90` Enter, then **Esc**: a 40 mm line from the sketch origin along X and a 30 mm vertical line from its end. The start has no hollow dot (it is joined to the origin); the lines carry no dimensions (typed points never add any; add them with D).
4. Type `30<90` Enter inside Line: a point at (0, 30), measured from the origin; `@30<90` would be from the last point. `@` alone is the last point. Each part may be an expression (`width/2,0`).
5. Press **Enter** on the empty field: inside a tool it is Enter (ends the chain); with no tool it runs the last command again. **Esc** clears the field and ends the running tool. **Up** and **Down** step through what was typed.
6. Type `s` in the field: an s (no search opens). Type `XYZ` Enter: "There is no command 'XYZ'. Commands: A (3-Point Arc), C (Center Diameter Circle)..." in the strip and the status bar. A point typed with no tool running: "No tool is waiting for a point: start one first, for example L for Line".

The aliases (any case):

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

Evidence: `tests/ui/sketch/test_sketch_chunk4_command_line.py` (lines 100-284); `tests/unit/sketch/test_typed_points.py`; `handson_out/p2c4/REPORT.md` step 14. **BUILT** (a JJ CAD addition, reference §16); typed points' exactness and the polar forms are Confirm rows (**UNCONFIRMED**, accepted 2026-10-23).

## 11. Keys inside a sketch

| Key | Does |
|---|---|
| L, R, C | Line, 2-Point Rectangle, Center Diameter Circle (outside a sketch: Create Sketch first, the tool pending) |
| D | Sketch Dimension |
| X | Normal / Construction on the selection; with nothing selected, flips the Linetype for new geometry |
| Esc | ends the tool (dropping the entity in progress), then clears the selection; never leaves the sketch |
| Enter | ends the running tool (the chain so far stays); in a value box, commits |
| Tab, Shift+Tab | next value box (locking a typed value), previous box |
| Del | deletes the selection: curves with their constraints and dimensions, a badge (the constraint), a dimension |
| Ctrl+Z, Ctrl+Y | undo, redo: one step per placed entity, drag, constraint or dimension |
| Shift (held) | the midpoint of the line under the cursor; with Line, tangent to a clicked circle |
| Ctrl (held) | no snap and no inference for that pick |
| S | the command search; Ctrl+/ the shortcut list |

`jjcad/ui/shortcuts.py` (every key is window-wide except inside a text field); [02-ui-map.md](02-ui-map.md) section 9. **FUSION-REFERENCE §11** for L, R, C, D, X, S, Esc, Enter, Tab, Del, Ctrl+Z/Y.

## 12. Coming in Phase N

> **Phase 2 chunk 5, the modify tools** (`docs/PHASE2-PLAN.md`, "Chunk 5: modify tools"): Fillet, Trim (T), Extend, Break, Offset (O), Scale, Move/Copy (M) on the Modify panel; Mirror, Rectangular Pattern and Circular Pattern on the Create panel. Until then a corner is rounded by drawing a Tangent Arc or a 2-Tangent Circle and deleting by hand, and a line is shortened by dragging its end.
>
> **Phase 2 chunk 6**: DXF and SVG import and export (Insert DXF, Insert SVG on the Sketch tab; Export under the File button), and the bracket and card-holder acceptance sketches.
>
> **Phase 4**: Extrude (and the E key that finishes the sketch, backlog F4), the other solid tools, picking a body's edges and faces inside a sketch (F1, F2), Measure (I), the Timeline's play buttons.
>
> **Phase 14**: a Preferences dialog (backlog A1), toolbar customization (A2), the add-on manager.
>
> **Sketch features Fusion has and JJ CAD does not yet**, each a row of `docs/research/fusion-parity-backlog.md` (the list there is canonical; these are the ones a user is likely to look for): Control Point spline (P7), Conic curve (P8), Text On Path (P9), the Freeform and Paint selections and the selection filters (P10, P11), Change Parameters' Favorites, search, sort and CSV (P12), Grid Settings (P14), Edit Polygon on the badge (P15), the sketch origin pickable for a dimension or a constraint (P20), 2-Tangent Circle on arcs (P4), Midpoint on arcs (P5), dimensioning an arc's sweep with D (P6).
>
> **Changing the document's unit on screen**: the Browser shows `Units: mm` (`jjcad/plugins/shell/browser.py:56`) and everything is stored in millimetres with display in mm or inches per document (`CLAUDE.md`, rule 9; `jjcad/core/document.py:135, 259-260`), but no control sets the display unit today; a file whose manifest says `in` shows inches. **PLANNED**: backlog row P23 in `docs/research/fusion-parity-backlog.md` (Phase 2 table, chunk 6; Dwayne's decision of 2026-10-23).
