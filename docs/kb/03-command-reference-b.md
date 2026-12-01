# Command reference, part B: the sketch commands

**Who this is for:** anyone asking what a sketch tool draws, what it snaps to, which constraints and dimensions it writes, and what proves it.
**Read this when:** you use, test, change or document a sketch command.

Back to [INDEX.md](INDEX.md). Related: [03-command-reference-a.md](03-command-reference-a.md) (how to read an entry; the tables of snaps, constraints, dimension and entity types), [02-ui-map.md](02-ui-map.md) (where each control sits), [08-fusion-parity.md](08-fusion-parity.md).

The notes in sections 1 to 14 say what each group of commands does, with its Fusion section, its departures (numbered in `docs/PHASE2-PLAN.md`: chunk 4's are 1 to 38, chunk 5's 39 to 44; chunk 6's additions and departures and its Confirm rows DX1 to DX25 are in `docs/research/chunk-6-dxf-svg-spec.md` sections 4 and 5) and its evidence; the generated entries in section 15 give every command's registration. The hands-on reports (`handson_out/p2c1` to `p2c4/REPORT.md`) are on Dwayne's PC only, run on 2026-10-17, 2026-10-18, 2026-10-18 and 2026-10-22; the chunk 5 report (`p2c5`) is made at the chunk 5 close-out and listed in [09-testing-and-verification.md](09-testing-and-verification.md) section 9.1 once it exists. Every command in this file is **BUILT** unless a line says otherwise; the Fusion labels are per group.

## 1. Entering and leaving a sketch

- **Create Sketch** (`sketch.create`; `jjcad/plugins/sketch/__init__.py:112-113`; `controller.py:553-562`): the status bar asks "Select a plane for the sketch: an origin plane or a flat face", three translucent squares appear at the origin, and a click on one or on a flat face of a body starts the sketch (a curved face says "That is not a flat face…"). While the command waits for its plane, a click on XY plane, XZ plane or YZ plane under the Browser's Origin is taken as a click on that plane in the canvas, and so it is for a tool key's pending tool and for Insert DXF's and Insert SVG's plane selectors; with no command waiting the row is only highlighted (chunk 6b item N27; `PlanePick.take_plane`, `jjcad/plugins/sketch/controller.py`, API 1.16; backlog P34 **BUILT**, Confirm row U105 **UNCONFIRMED**; `tests/ui/sketch/test_chunk6b_browser_plane.py:47, 82, 91, 109, 126`; p2c6b step 30; a plane row's right-click > Create Sketch, and a sketch row clicked while the command waits being edited, are backlog P64, **PLANNED: Phase 3**). The sketch feature is pushed at once (undoable), the camera is remembered and turned to the plane when Auto look at sketch is on (reference §1; U1 accepted). A tool key (L, R, C…) pressed with no sketch open starts Create Sketch with that tool pending (`jjcad/plugins/sketch/__init__.py:138-147`; §1). Evidence: `tests/ui/sketch/test_sketch_chunk1.py`; p2c1 step 1. **FUSION-REFERENCE §1**.
- **Edit Sketch** (`sketch.edit`): from the Browser's or the timeline marker's right-click or double-click, or with one sketch selected in the Browser (`jjcad/plugins/sketch/__init__.py:122-135, 371-374`). p2c1 step 10. **FUSION-REFERENCE §1**; double-click U2.
- **Finish Sketch** (`sketch.finish`): the accent button at the Sketch tab's right end and the S wedge; keeps the sketch (an empty one too, U5), restores the camera when Auto look at sketch is on, hides the palette, and the sketch is depth-tested again among the bodies (plan 1.2). p2c1 steps 8 and 10. **FUSION-REFERENCE §1**.
- **Look At** (`sketch.look_at`, the palette button): the camera faces the sketch plane. `tests/ui/sketch/test_sketch_chunk2_palette.py`. **FUSION-REFERENCE §2.1**.
- **Cancel, OK, Accept** (`sketch.cancel_tool`, `sketch.ok_tool`, `sketch.accept`): the W and E wedges while a tool runs (Cancel drops the entity in progress, OK ends the tool); Accept is Return, hidden from the search: Enter ends the running tool (`jjcad/plugins/sketch/__init__.py:150-162`). The three, and Esc (`select.clear`), end the tool from inside it and start no command, so a sketch message stays on the status bar (`within_command=True`, API 1.10, `jjcad/plugins/sketch/__init__.py:425-431`; decisions 77(c) and 85; **BUILT**, `tests/ui/sketch/test_sketch_chunk5_status.py:102, 300`). p2c1 step 7. **FUSION-REFERENCE §12, §11**.

## 2. Line (L)

`LineTool` (`jjcad/plugins/sketch/tools.py:638`; module notes lines 1-55). Clicks place the chain's points; a press that travels past the click slop before release is a drag (a small wobble never leaves a stray segment, §14.3). The chain ends four ways: a click on its first point closes it; a click onto another existing point ends it there with the tool kept; the green check at the current end or a double-click ends it and keeps Line; Esc leaves the tool and discards the rubber-band segment. **Press-drag** from the last endpoint makes a tangent arc with a Tangent constraint to the previous curve (U12), and the chain goes on from the arc's end. A first press on the inside of an existing line (its midpoint too), dragged past the slop, draws a line perpendicular to it from the press (a point-on-curve coincident, or a Midpoint, at its start and a Perpendicular), and on an arc (its midpoint too, a Midpoint at the start, since N19) a line tangent to the arc there (a Tangent): the rubber band runs along the normal or the tangent on whichever side the cursor goes, its end snapping to nothing, with the constraint's glyph beside the cursor, and the chain goes on from the line's end; a click there, a drag under 2 px off the line, a press at a crossing, with Ctrl, or on a circle, an ellipse or a spline starts a line as before (chunk 6b item N16, decision 210; **UNCONFIRMED**, Confirm row U98). Snaps and inference as in part A 4.2; a line started on the end of any curve with ends (an arc, a spline, an exploded letter) continues along it with the tangent glyph and a Tangent constraint (backlog P17 built, session 4c Fix A). Value boxes Length and Angle (the angle to the sketch X axis, `axis:x`); the tangent arc's Radius while it is dragged. A typed point from the command line is exact: it joins only a point it lands on within 1e-6 mm (a chain typed back to its start closes), snaps to nothing else and adds no dimension (departures 33 and 34 as changed). Evidence: `tests/ui/sketch/test_sketch_chunk1.py` (23 tests on the real window), `test_sketch_chunk4_inference.py`, `test_sketch_chunk4_command_line.py`, `test_chunk6b_line_press_drag.py`, `tests/unit/sketch/test_typed_points.py`; p2c6b step 20; p2c1 steps 2 to 4, p2c3 steps 7 and 8, p2c4 steps 2, 3 and 14. **FUSION-REFERENCE §5.1, §14.3**.

## 3. The rectangles

- **2-Point Rectangle** (R, `RectangleTool`, `tools.py:986`): two corners by clicks or by press-drag; four lines joined by badge-less coincidents, two Horizontal and two Vertical constraints and no Perpendicular (the solver reports one on top of those as redundant; U13 a Confirm row, accepted 2026-10-17). Boxes Width, Height. p2c1 step 5, p2c3 step 8. **FUSION-REFERENCE §5.2**.
- **3-Point Rectangle** (`ThreePointRectangleTool`, `shape_tools.py:157`): a corner, the second corner (the width and the turn), a point that sets the height; Perpendicular on the first two sides and Parallel on the opposite pairs, no Horizontal (spike C: dof 5). Boxes Distance 1, then Distance 2. p2c4 step 5. **FUSION-REFERENCE §5.2**, constraint set U13.
- **Center Rectangle** (`CenterRectangleTool`, `shape_tools.py:352`): the centre, a corner; four lines (Horizontal, Parallel, Perpendicular, Parallel), two dashed construction diagonals and a construction centre point on both with their point-on-line badges; no Symmetric constraint (U13). Boxes Width, Height. p2c4 step 5. **FUSION-REFERENCE §5.2**.

Shared rules (`shape_tools.py:1-40`): every corner takes its snap's constraint; a switch in the palette's Feature Options starts the other tool and drops the picks so far (departure 15). Evidence: `tests/ui/sketch/test_sketch_chunk4_shapes.py`, `tests/unit/sketch/test_shape_geometry.py`.

## 4. The circles

- **Center Diameter Circle** (C, `CircleTool`, `tools.py:1118`): the centre, then a point on the circumference; box Diameter. A centre placed on another circle's centre writes Concentric; a circle clicked through an existing point gets a point-on-circle coincident. p2c1 step 5, p2c3 step 8, p2c4 step 6 (the Ø20 reading). **FUSION-REFERENCE §5.3**.
- **2-Point Circle** (`shape_tools.py:587`): the two ends of a diameter; box Diameter. **3-Point Circle** (`shape_tools.py:624`): three points on it; no box. p2c4 step 6. **FUSION-REFERENCE §5.3**.
- **2-Tangent Circle** (`shape_tools.py:731`): pick two lines, then a point or a typed Radius: the circle touches both on the side the cursor is on, with two Tangent constraints (U12 second half). Lines only, as Fusion's (decision 211; backlog P4 dropped as not Fusion): an arc, a circle or another curve clicked is refused in plain words naming it, `2-Tangent Circle takes lines only, not a Sketch Arc: pick a line` (`not_a_line`, `shape_tools.py:638`; chunk 6b item N18, `tests/ui/sketch/test_chunk6b_tangent_circles.py`), and nothing is picked; 3-Tangent likewise. **3-Tangent Circle** (`shape_tools.py:778`): pick three lines; of the circles touching all three, the one whose touching points lie nearest the picks (departure 14). p2c4 step 6 (the 2-Tangent radius 8 with two tangent badges; the incircle of a triangle); the circle's Tangent badges stand in pairs where it touches each line (chunk 6b item N21, backlog P22 **BUILT**; `tests/ui/sketch/test_chunk6b_badge_placement.py:64`; p2c6b step 25). **FUSION-REFERENCE §5.3**.

Evidence for all: `tests/ui/sketch/test_sketch_chunk4_shapes.py`, `tests/unit/sketch/test_shape_geometry.py`.

## 5. The arcs

`jjcad/plugins/sketch/arc_tools.py:1-24`:

- **3-Point Arc** (`sketch.arc`, `arc_tools.py:65`): an endpoint, the other endpoint, a point on the arc; the bulge follows the cursor on either side of the chord (U15); box Chord length (a distance dimension between the ends). p2c4 step 4. **FUSION-REFERENCE §5.4**.
- **Center Point Arc** (`arc_tools.py:217`): the centre, the first endpoint (the radius), then the second: the sweep follows the cursor's travel round the centre, clockwise or counter-clockwise, held just short of a full turn (U15); box Angle, which becomes a `sweep` dimension that the Parameters table shows in degrees and takes as `60 deg`. Arcs are stored counter-clockwise, so a clockwise one has its ends swapped. p2c4 step 4 (90 typed; 60 deg in the table; the 210-degree preview held through a 600 ms pause, the session 4e dwell fix). **FUSION-REFERENCE §5.4**.
- **Tangent Arc** (`arc_tools.py:379`): the first click must land on the end of a line or an arc ("Tangent Arc starts on the end of a line or an arc; click one" otherwise); the arc leaves that end along the curve, through the cursor or at a typed Radius, with a badge-less coincident at the joint and a Tangent constraint (U12). p2c4 step 1. **FUSION-REFERENCE §5.4**.

Evidence: `tests/ui/sketch/test_sketch_chunk4_arcs.py`, `tests/unit/sketch/test_arc_geometry.py`.

**An arc turning right** (chunk 6 item X11, decision 170). Tangent Arc and the Line tool's press-drag arc keep an arc drawn clockwise as it is drawn, with a negative sweep (the other arc tools store theirs counter-clockwise); the profile, the snaps and a click's pick read it as drawn (`Arc.span`, `jjcad/core/sketch/model.py:166-170`), so a closed loop holding such an arc, the card holder's half-turn thumb notch or a slot's end, shades the face it draws, never the other half of the circle (S147; before, the region split read every arc counter-clockwise from its start). Evidence: `tests/unit/sketch/test_regions.py::test_a_half_turn_arc_drawn_either_way_round_bounds_the_profile_it_draws`, `tests/unit/sketch/test_snaps.py::test_an_arc_of_negative_sweep_snaps_only_where_it_is_drawn`, on screen `tests/ui/sketch/test_sketch_chunk2_profiles.py::test_a_notch_s_half_turn_tangent_arc_leaves_its_circle_unshaded_drawn_either_way_round`; p2c6 step 4 (2026-11-02 05:28: PASS, its three notch views retaken for the planner chat's reading). **BUILT**. Not yet built: the modify tools still read such an arc counter-clockwise (section 13, S148).

## 6. Polygon

`jjcad/plugins/sketch/polygon_tools.py:1-25`. **Circumscribed** (`sketch.polygon`): the centre, then a click that orients it; the cursor or the typed Radius is the midpoint of the first side (boxes Radius, Sides). **Inscribed**: the centre, then a vertex (Radius, Sides). **Edge**: the first side's two ends (Length, Angle), then a click on the side the polygon goes (Sides). Each makes n lines chained by badge-less coincidents, a construction centre point (departure 7) and one `polygon` composite constraint with one badge at the centre (U14; equal centre distances and equal sides); deleting the badge leaves free lines. The Sides box is a count (3 to 64), starting at 6 and then at the last count placed (departure 20). Evidence: `tests/ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py`, `tests/unit/sketch/test_polygon_slot_ellipse_geometry.py`; p2c4 step 8 (a hexagon with one badge; the badge deleted, the DOF rising from 4 to 14). **FUSION-REFERENCE §5.5**; the polygon's right-click Edit Polygon is backlog P15 (**PLANNED**, research).

## 7. Slot

`jjcad/plugins/sketch/slot_tools.py:1-33`. Five modes, each a tool: **Center to Center** (`sketch.slot`: arc centre A, arc centre B, a width point; boxes Distance, Angle, then Width), **Overall** (outer end A, outer end B, width; Overall length, Angle, Width), **Center Point** (the slot's centre, one arc centre, width; Half-length, Angle, Width), **3-Point Arc** (centre A, centre B, a point on the arc, width; Distance, then Width), **Center Point Arc** (the arc's centre, one end centre, the other, width; Radius, Angle, then Width). A straight slot is two lines and two end arcs chained by badge-less coincidents, the four joints Tangent, the end arcs Equal, and a construction centreline (dof 5); a curved slot is a construction path arc, the outer and inner arcs and the two caps held by one `slot_arc` composite with one badge on the path arc (departure 21; dof 6). The width point only sets the width; the other clicks take their snaps' constraints. Evidence: the same two test modules; p2c4 step 7 (a slot raising the DOF by 5; D on an end arc with 5 typed changing both arcs, Equal). **FUSION-REFERENCE §5.7**.

## 8. Ellipse

`jjcad/plugins/sketch/ellipse_tools.py:1-19` (`EllipseTool`, line 62): the centre, the first axis's end (boxes Major and Angle), then a point on the ellipse or a typed Minor; the tool repeats. The ellipse comes with two construction half-axis lines from its centre (departure 6) held on the ellipse by `ellipse_major` and `ellipse_minor` with a point-on-curve badge at each outer end (departure 22); the model keeps major >= minor, swapping the lines' roles when the second axis comes out longer. Evidence: the same two test modules; p2c4 step 9 (30, Tab, 30, click, 15, Enter). **FUSION-REFERENCE §5.6**; ellipse constraints beyond Concentric are undocumented in Fusion (reference §16).

## 9. Fit Point Spline, and its right-click entries

`jjcad/plugins/sketch/spline_tools.py:1-18` (`SplineTool`, line 34): each click places a fit point with its snap's constraint; a thin preview shows the curve through the points and the cursor; a click on the first point closes the spline (three points or more; the closed curve is smooth at every fit point, the seam among them: chunk 6b item N12, **UNCONFIRMED**, Confirm row U91; `tests/unit/sketch/test_closed_spline.py:37`; p2c6b step 13), the green check beside the last point finishes it open, Enter finishes and ends the tool, **Esc drops the spline in progress** and exits (U16, confirmed from an Autodesk staff answer; departure 24 withdrawn). A press-drag start on a line's or arc's end leaves along it with a Tangent constraint. A selected spline shows amber handles: the two end handles of an open spline, and the tangent handle of a clicked fit point (departures 25 and 31). The right-click entries on one selected spline: **Close Spline / Open Spline** (departure 27), **Insert Fit Point** then a click on the spline (departure 28), **Toggle Curvature Display** (a violet curvature comb, departure 29; turning it on opens **Setup Curvature Display** in the Command panel, its Density, the teeth along the spline from 2 to 100, and Scale, times the longest tooth, each shown on the comb at once, OK keeping them, Cancel, Esc, the panel's x, another dialog, Finish Sketch or the spline's deletion taking the command back; each spline its own, never saved: chunk 6b item N17, backlog P3, **UNCONFIRMED** U99), **Activate / Deactivate Curvature Handle** on an end handle (departure 26). The Curvature (G2) constraint holds a spline's end to a line or an arc (spline to spline is backlog P2; departure 19). **A spline's own two ends joined** (chunk 6b item F17): Coincident on the first and the last point of one spline of four poles or more (a fit-point spline or a control-point curve), or a drag of one end onto the other (section 12), joins them; the spline stays open with a corner at the joint and bounds a closed profile of one curve, a drag of the joint moves both ends, and Trim, Offset on either side, Mirror and the patterns work on it; a shorter spline is refused, as a line's, an arc's or an elliptical arc's two ends are. Close Spline on such a spline closes it (item F25, decision 287; the Close Spline half of backlog P71 **BUILT**, its other half, a curve started on the joint, **PLANNED: Phase 3**): the joint and the last fit point, which repeats the first, go, what named that point names the first, and the curve runs smooth through the fit points left, in one undo step; it is refused in plain words, nothing changed, when fewer than three fit points would be left, when a dimension lies between the two ends (the dimension named) and when the solver cannot take the closed curve (a Mirror copy or a pattern copy of the spline, a Curvature at an end: backlog P75, **PLANNED: Phase 3**). Autodesk's API page `SketchFittedSpline.isClosed` settles that merged ends leave a spline open and that a spline set closed is periodic; the rest is Confirm row U109, **UNCONFIRMED** (`tests/unit/sketch/test_spline_joined_ends.py`, `tests/unit/sketch/test_close_joined_spline.py`, `tests/ui/sketch/test_chunk6b_spline_joined_ends.py:50, 102`; p2c6b step 34). Evidence: `tests/ui/sketch/test_sketch_chunk4_spline.py`, `tests/ui/sketch/test_chunk6b_comb_settings.py`, `tests/unit/sketch/test_spline_editing.py`, `tests/unit/sketch/test_curve_types.py`; p2c4 step 10, p2c6b step 21. **FUSION-REFERENCE §5.8**; Control Point spline **PLANNED** (backlog P7).

## 10. Point and Text

- **Point** (`PointTool`, `shape_tools.py:800`): each click places a construction point; Esc exits (U16). p2c4 step 11. **FUSION-REFERENCE §5.10**.
- **Text** (`TextTool`, `jjcad/plugins/sketch/text_tools.py:74`; module notes lines 1-23): two clicks place the frame's opposite corners, each taking its snap's constraint, then the Text dialog opens in the Command panel (its fields are in [02-ui-map.md](02-ui-map.md), section 10). The letters are built once, on OK, from the system's fonts through OCCT (`jjcad/kernel/text.py`), so a missing font or letter, an empty string or a height that does not read keeps the dialog open with a plain message; Cancel, the panel's X or Esc drops the text. The height becomes a `text_height` model parameter (departure 9, 32(c)); the frame is drawn dashed with its two corner points and can be dimensioned (32(d), (e)); the letters take part in profiles (U18). **Edit Text** (`sketch.text.edit`): by a double-click on the text or its right-click entry (departure 32(h) as changed, following Fusion). **Explode Text** (`sketch.text.explode`): the letters become green fixed lines and B-splines joined end to end (departures 10 and 32(i); backlog P18 built), and the text with its parameter is removed. Evidence: `tests/ui/sketch/test_sketch_chunk4_text.py`, `tests/unit/test_kernel_text.py`, `tests/unit/sketch/test_text_editing.py`; p2c4 step 12. **FUSION-REFERENCE §5.11**; Text On Path **PLANNED** (backlog P9).

## 11. Sketch Dimension (D), its overrides and Toggle Driven

`DimensionTool` (`jjcad/plugins/sketch/dimension_tool.py:89`; module notes lines 1-30): one smart tool whose picks and cursor zone choose the type: one line or two points give a linear dimension (aligned, or the horizontal or vertical extent by the cursor's zone; a nearly axis-aligned line has a very small aligned zone); a point and a line the perpendicular distance; two parallel lines their distance; two non-parallel lines the angle, the text position picking the quadrant; a circle or arc its diameter or radius; a line or point and a circle to the centre by default; two circles centre to centre by default. The first click picks, a second click on a pairing entity adds it, a click on empty canvas places the text; a text's two frame corners count as two picks (departure 32(e)). **Before the placement click** the right-click list offers the overrides, registered as hidden commands: Radius/Diameter, Driven/Driving, Pick Circle/Arc Center or Tangent, the Aligned/Horizontal/Vertical lock, Diameter to centreline; after placement none (§14.12: delete and recreate). A new dimension is created at the measured value, and the value box opens over its text with the value selected when Edit dimension when created is on (U31); a dimension that would over-constrain the sketch is created driven after the dialog's Create driven. A negative or zero distance is refused ("A distance must be greater than zero", a JJ CAD Confirm row). The tool stays active until Esc, or Enter with nothing typed. **Toggle Driven / Toggle Driving** (`sketch.toggle_driven`): on one selected dimension's right-click (§10.3). Dragging a dimension's text moves it (U28); double-clicking it opens its value box; a dimension renamed in the Parameters table keeps its ID (`RenameParameter`, chunk 4 item 14). Evidence: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py`, `test_sketch_chunk3_dimensions.py`, `test_sketch_chunk3_value_box.py`, `tests/unit/sketch/test_dimension_tool.py`, `test_dimensions.py`; p2c3 steps 1 to 3, 6 and 10; p2c4 steps 7 and 15. **FUSION-REFERENCE §10.1, §10.2, §10.3**; U26, U27, U28, U30 accepted at the chunk 3 check; dimensioning an arc's sweep with D is backlog P6 (**PLANNED**, research).

## 12. The constraint tools, Delete Coincident, Normal/Construction, Change Parameters, the palette entries

- **The twelve constraint tools** (`sketch.constraint.<type>`; the Constraints panel; part A 4.3 has the rules and the table): Horizontal/Vertical, Coincident, Tangent, Equal, Parallel, Perpendicular, Fix/UnFix, Midpoint, Concentric, Collinear, Curvature, Symmetry. No key (§11). The marking menu's context list offers, after Delete, only the constraints valid for the selection (§8; `jjcad/plugins/sketch/__init__.py:391-404, 651-652`). Midpoint takes a point and a line or an arc: on an arc the point goes half way round its sweep, whichever way the arc turns, and an arc's middle is a midpoint snap that Shift forces (chunk 6b item N19, backlog P5; `tests/ui/sketch/test_chunk6b_arc_midpoint.py`, solver cases 180 to 182); where Shift offers Line's tangent to the arc (the start placed outside its circle), the tangent wins instead (§2.3, 11; Confirm row U100). p2c2 steps 4 to 6 and 8; p2c4 steps 2 and 3 (the inferred ones). **FUSION-REFERENCE §9.2**.
- **Delete Coincident** (`sketch.delete_coincident`, `jjcad/plugins/sketch/__init__.py:164-168`): on a selected chain joint (a point joined to another), from the context list; the ends come apart as hollow dots. p2c2 step 6. **FUSION-REFERENCE §12, §14.9**.
- **A point dragged onto a point** (no command of its own: the Select tool's drag of a point; chunk 6b item F24, decision 287; `SketchEditor.end_drag`, `jjcad/core/sketch/editor.py`, the target found by `find_drop_point`, `jjcad/core/sketch/snaps.py`): a point dragged and let go with the pointer within 8 px of another point (an end, a centre, a fit point, a sketch point, the sketch origin) is joined to it by the badge-less point-to-point coincident a drawn chain's joint has, which Delete Coincident takes apart; the point let go on keeps its place wherever the dragged point can reach it. While the other point is in reach the endpoint marker is drawn on it and the coincident glyph beside the pointer. The drag and the join are one undo step. Ctrl held shows no marker and joins nothing, and only a point's drag joins, never a curve dragged by its body. A drop the sketch cannot take puts the geometry back where it was before the drag, with no undo step, and the status bar says why ("... was not joined and went back: ...", naming what the join conflicts with); a line's, an arc's or an elliptical arc's end let go on its own other end is refused the same way ("... two points of the same curve cannot be joined to each other"), while a spline's end on its own other end makes the joined spline of section 9. Evidence: `tests/unit/sketch/test_drop_join.py`, `tests/ui/sketch/test_chunk6b_drop_join.py:86, 155, 177, 200, 219`; p2c6b step 35. Backlog P70 **BUILT**; the Fusion side is Autodesk's API page `SketchPoint.merge`, which says a merge is what dragging one sketch point onto another does; what it leaves open (which point keeps its place, the reach, a refused drop, what is drawn, a curve's own ends) is Confirm rows U111 to U115, **UNCONFIRMED**.
- **Normal / Construction** (X, `sketch.toggle_construction`, lines 171-175): makes the selected geometry construction (dashed, bounds no profile) or normal again; with nothing selected flips the Linetype for new geometry (a Confirm row, p2c2 step 7). `tests/ui/sketch/test_sketch_chunk2_profiles.py`, `test_sketch_chunk2_commands.py`. **FUSION-REFERENCE §2.4**.
- **Change Parameters** (`parameters.change`, lines 339-346; the table is in [02-ui-map.md](02-ui-map.md), section 6.3): user parameters added by name and expression, model parameters (every dimension) edited and renamed from the table with every expression following, deletion refused while an expression uses the name. `tests/ui/sketch/test_sketch_chunk3_parameters.py`, `test_sketch_chunk4_parameters.py`, `tests/unit/sketch/test_parameter_rename.py`; p2c3 steps 4 and 5, p2c4 step 15. **FUSION-REFERENCE §10.5**.
- **Sketch Palette** (`view.sketch_palette`, lines 178-198): the View menu's backup for a minimized palette (departure 36 as changed). p2c4 step 16 (Confirm). **BUILT** (JJ CAD addition).
- **Show Dimensions** (`sketch.show_dimensions`, lines 349-351): the Browser's right-click entry on a finished sketch (reference §1, the row added 2026-10-22; session 4f fix 3). `tests/ui/sketch/test_sketch_chunk3_dimensions.py`. **FUSION-REFERENCE §1**.
- The eight **palette check boxes** and the two preferences are options, not commands: `register_palette_option` (part A, and [02-ui-map.md](02-ui-map.md) section 6.2). `tests/ui/sketch/test_sketch_chunk2_palette.py`; p2c2 step 9.

## 13. The modify tools (chunk 5)

The seven tools of the Modify panel and the three copying tools of the Create panel came with Phase 2 chunk 5 (`docs/PHASE2-PLAN.md`, "Chunk 5: modify tools"; built 2026-10-24 to 2026-10-28 on `phase-2-chunk-5`; `STATUS.md`, "Chunk 5: modify tools", and the session hand-offs in `docs/status/phase-2-chunk-5.md`). Every tool here is **BUILT**; its Fusion label is given per tool. The rules each follows came from Dwayne's decisions 1 to 89 (`docs/status/phase-2-chunk-5-decisions.md`, decisions 1 to 5 and 23 to 25 in the session hand-offs of `docs/status/phase-2-chunk-5.md`; each checked against Autodesk's own words where they exist); a rule no source settles is a Confirm row built to the stated expectation (U35 to U77, the reference's section 15), still **UNCONFIRMED**. The chunk's departures are 39 to 44 (`docs/PHASE2-PLAN.md`, chunk 5, paragraph (d)): 39 the red highlight, 40 the aliases, 41 the plain-English messages naming what a tool removed, 42 the dialogs' layout, 43 the cap of about 800 copied points, 44 dimensions kept on a filleted line's moved ends ([08-fusion-parity.md](08-fusion-parity.md), the chunk 5 paragraph). The hands-on script `p2c5` (item 11, `tools/handson/p2c5.py`) performs the steps numbered below, from the plan's paragraph "Hands-on steps (`p2c5`, replacing the list above)"; its first version's report (2026-10-25 18:15: 12 PASS, 1 FAIL, 48 NEEDS-HUMAN) is in [09-testing-and-verification.md](09-testing-and-verification.md) section 9.1, where the rebuilt script's report (decisions 47, 75 and 90: all 20 steps, screenshots read by the session) joins it. Dwayne's own checklists for the patterns, Scale and Move/Copy are in `docs/status/phase-2-chunk-5.md` ("Dwayne's hands-on checklist for item 7", "item 8", "item 9").

**Shared mechanics.** Trim, Extend and Break are hover-preview, click-commit tools that stay active until Enter or Esc (`_ModifyTool`, `jjcad/plugins/sketch/modify_tools.py:81-90`; reference §6); Fillet stays active too, the radius carried to the next pair (correction A, U35). Offset, Scale, Move/Copy, Mirror and the two patterns open a dialog in the Command panel in the Text dialog's layout (departure 42; [02-ui-map.md](02-ui-map.md) sections 6.1 and 10) and are one-shot: OK makes the result and closes the dialog; Cancel, the panel's X or Esc leave the sketch as it was. Enter on the canvas, the marking menu's OK and an empty line in the command line strip are the dialog's OK: a refusal, a field that does not read among them ("d" in Scale Factor), keeps the tool and its dialog with the reason on the dialog's message line and the status bar, and OK reads the fields as they stand, never the last value that read; Enter with nothing picked, and no field unread, ends the tool, Move/Copy too (chunk 6b items F4 and F8, decisions 205 and 208; `tests/ui/sketch/test_chunk6b_enter.py:68, 89, 103, 121, 315, 413`; p2c6b steps 10 and 17). Each operation is one `EditSketch` commit, so Ctrl+Z undoes it in one step (`tests/unit/test_api_1_10.py:210`). A refusal is a plain-English message in the status bar (and on a dialog's message line) and changes nothing. The on-canvas **grips** (amber dots) drag a tool's value: Fillet's radius, Offset's distance, Scale's factor, Move/Copy's arrow tips and ring (`SketchTool.handles`, `drag_handle`, `handle_at`, `let_go`, `jjcad/plugins/sketch/tools.py:343-371`, `HANDLE_PIXELS` 8 px at line 84; drawn by `jjcad/plugins/sketch/painter.py:463-468`; API 1.10). A grip's drag starts only past the 3 px click slop (decision 83), and a press let go within it is a click: Offset, Scale and Move/Copy pick what lies under the grip, the value unchanged (decisions 71 and 84), while Fillet's grip, there only while a pair is pending, does nothing on a click (U49, decision 82; [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md) B20). The active selector of a dialog is drawn pressed with the theme's accent (decision 72, Confirm row U75; `tests/ui/sketch/test_sketch_chunk5_mirror.py:95`). Ctrl+Z, Ctrl+Y or Del while a dialog is open change the sketch under it: the tool drops what the change took away and refreshes its preview, and a pattern being edited that the change removed closes its dialog with "The pattern this dialog was editing is gone (undone or deleted), so the dialog closed" (Dwayne's finding F1, session 7b; `sketch_changed` in each modify tool; `tests/ui/sketch/test_sketch_chunk5_dialog_changes.py:68`). When a dialog closes the keyboard goes back where the command was started, the command line strip or the canvas (decision 53, Confirm row U72, **UNCONFIRMED**; `tests/ui/sketch/test_sketch_chunk5_keyboard.py:101, 124`). The **sketch origin** is a pickable point everywhere since chunk 5 (backlog P20 built, decision 22): Select, the Dimension tool, the constraint tools, the patterns' Center Point, Scale's Point and Move/Copy's pivot and points take it, and it is drawn as a small cross while hovered or selected (`jjcad/core/sketch/hittest.py:128-139`, `nearest_point`, a point of the geometry lying on it taken first; `painter.py:534-546`); Coincident puts the other point onto it, Midpoint shifts the line onto it; Fix, Del and a drag refuse it ("The sketch origin is part of every sketch and cannot be deleted", `jjcad/core/sketch/editor.py:486`); a box never takes it. Evidence: `tests/unit/sketch/test_origin.py:78, 112`; `tests/ui/sketch/test_sketch_chunk5_origin.py:30`; p2c5 steps 8 and 9 use it as a centre and a point. **FUSION-REFERENCE §2.3**.

**Known gap (S148, an open finding).** Break, Trim and Fillet (and Extend's rewrite of an arc) read an arc's parameter counter-clockwise from its start (`jjcad/core/sketch/geometry2d.py`), so on an arc turning right (section 5: a Tangent Arc or a Line's press-drag arc drawn clockwise) Break finds no crossing, Trim says the arc meets other curves only at its ends, Fillet refuses with "The fillet does not fit on the arc" and Trim's hover highlights the wrong piece; `Arc.set_point` can also flip such an arc crossing 180 degrees to its long way round. Recorded by item X11 for the planner chat to place (`docs/progress/items.json`, the finding; S148 in `docs/status/phase-2-chunk-6-decisions.md`), `Arc.span` the reading to build on; not fixed.

### 13.1 Trim (T)

`TrimTool` (`modify_tools.py:249-338`), `SketchEditor.trim` (`editor.py:549-579`), `modify.plan_trim`, `apply_trim`, `trim_entity` (`jjcad/core/sketch/modify.py:325-371, 616-658`), the crossings from `geometry2d.CrossingCache` (`jjcad/core/sketch/geometry2d.py:526-577`: made on the first hover after a commit and kept until the next, spike G). Hover a curve: the piece from the cursor to the nearest crossings on each side with other curves **as drawn** (a crossing on another curve's extension does not count: decision 7, reference §6.2 as corrected) shows in the trim highlight colour, the theme's conflict red (departure 39). Click: the piece goes, and each cut end is joined to the curve it stopped at by a point-on-curve coincident drawn with its badge, as one the user makes (decisions 6 and 10; U42, U46; the hollow free-end dot stays, §14.9), so the end follows that curve when it moves. A press-drag stroke removes every piece it crosses in one commit (§14.15). A curve nothing crosses is deleted whole ("Deleted this circle: nothing crosses it"). The dimensions, offset links and patterns on the trimmed curve go, named in the status bar ("Trimmed this line; removed d1 (100 mm)", departure 41). Two lines meeting only at their ends cannot be trimmed (refused, §6.2). What survives a cut (`modify.py:268-320`): a split line's Horizontal goes on both halves, a tangent at an end goes with the half that keeps that end, a point-on-curve coincident goes with the piece its point lies on. Key T (§11), alias TR (departure 40). Evidence: `tests/unit/sketch/test_modify.py` (14 tests: the split, trim and extend operations and decisions 6 to 11), `tests/unit/sketch/test_modify_tools.py:35, 45, 57`; on screen `tests/ui/sketch/test_sketch_chunk5_trim.py:54` (the highlight, the click, the tool stays), `:113` (the stroke), `:150` (the join's badge); p2c5 step 1. **FUSION-REFERENCE §6.2, §14.15**; U20 (Esc exits), U42 and U46 **UNCONFIRMED**.

### 13.2 Extend

`ExtendTool` (`modify_tools.py:340-386`), `SketchEditor.extend` (`editor.py:581-615`), `modify.plan_extend`, `extend_refusal`, `extend_entity` (`modify.py:373-698`). Hover near an end: the extension to the nearest crossing of the extension with another curve as drawn, or with a line's infinite extension (a *virtual intersection*; the extensions of arcs, circles, ellipses and splines never count: decision 7, U43) previews in the same red; a click moves the end there and joins it by a point-on-curve coincident with its badge (decisions 6 and 10; U42); a second click on the same end goes on to the next crossing, the earlier join replaced by one to the new curve (U20). One rule decides which ends move (decision 11, U45): an end joined point-to-point to anything (another curve's end, a point, a centre, the origin) and any end of a fixed curve are refused ("That end of the line meets the end of another curve; Extend moves a free end"; "That end of the line is joined to other geometry; Extend moves a free end"; `modify.py:373-388`); an end whose holds are only point-on-curve coincidents, whoever made them, is extended and each is replaced by one to the new target, the status bar naming what was replaced (departure 41). A length dimension on the extended line goes, named. Nothing ahead: "Nothing to extend to". Only lines, arcs and elliptical arcs extend. No key (§11); alias EX. Since chunk 6b item N28 Extend merges as Fusion's does: an end that reaches a collinear line, or an arc of the same circle, is joined with it into one curve, and an arc whose way round meets no crossing before a curve at its own other end becomes a circle; a crossing before the other curve, or at the very place it begins, is reached first as before; elliptical arcs are not joined and do not close (backlog P65, **PLANNED: Phase 3**), a construction line is not joined with a normal one, a fixed curve ahead is not merged away (refused in plain words), and what a merge removes is named in the status bar (`modify.merge_extend` and `close_arc`, through `apply_extend`; backlog P24 **BUILT**, Confirm row U106 **UNCONFIRMED**; `tests/unit/sketch/test_extend_merge.py`, `tests/ui/sketch/test_chunk6b_extend_merge.py:26, 54`; p2c6b step 31). Evidence: `test_modify.py:147, 217, 227, 240, 275`; `test_modify_tools.py:70, 85`; `test_sketch_chunk5_trim.py:127`; p2c5 step 2. **FUSION-REFERENCE §6.3**; U20, U42, U43 and U45 **UNCONFIRMED**.

### 13.3 Break

`BreakTool` (`modify_tools.py:388-449`), `SketchEditor.break_at` (`editor.py:617-642`), `modify.break_points` (`modify.py:701-715`), `Sketch.split_entity` (`jjcad/core/sketch/model.py:625`; `modify.py:210-237`). Hover: the split points where the curve crosses other curves as drawn (decision 7); click: the curve is split there. A crossed circle becomes arcs joined end to end, each carrying the circle's own constraints (Concentric, Equal, Fix), its diameter on the first, nothing added between them (decision 8, U44; solver case 143). A curve crossing nothing is refused with a message (U20: no break at an arbitrary point). Shift-click adds curves to a set broken together, by the next plain click with the curve clicked or by Enter, which then ends the tool (decision 12, U47). Every entity type splits exactly (spike G, within 2e-14 mm): a cut ellipse becomes elliptical arcs (`ellipse_arc`, schema 6, PlaneGCS's arc of ellipse with a hidden carrier ellipse), a cut fit-point spline keeps its segment's own poles. Message "Broke this circle into 4 pieces"; the dimensions, offset links and patterns the split removed are named, as Trim's are ("Broke this line into 3 pieces; removed d1 (100 mm)"; a pattern copy broken takes its pattern, "Broke this circle into 2 pieces; removed the Pattern constraint (rectangular) tying 2 copies to the first circle"; departure 41, decision 77(e)). No key; alias BR. Evidence: `test_modify.py:22, 43, 64, 82, 104, 194`; `test_modify_tools.py:100`, `:116` (decision 77(e)); solver cases 141 to 150 (`tests/unit/sketch/cases/`); `test_sketch_chunk5_trim.py:177`; p2c5 step 3. **FUSION-REFERENCE §6.4**; U20, U44 and U47 **UNCONFIRMED**.

### 13.4 Fillet

`FilletTool` (`modify_tools.py:92-246`), `SketchEditor.fillet` (`editor.py:645-677`), the fillet section of `modify.py:718-997` (`plan_fillet`, `first_fillet`, `radius_toward`, `fillet_entities`, `fillet_pick_refusal`), the geometry `geometry2d.fillet` (`geometry2d.py:689-748`: the centre where the two curves offset by the radius cross, as extended, one Newton pass; spike H). Pick two curves: the preview appears over the second with the first radius a fifth of the smaller curve, halved while it does not fit (U48); drag the radius grip or type the Radius box, Enter. Result: the arc, two coincidents at the joints (badge-less between two cut-back ends; with its badge where an end is held on a closed curve kept whole, decision 10), two Tangent constraints and a radius dimension whose text sits just outside the arc on the line from the centre through the arc's middle (U50); the two curves cut back to the touch points **with their IDs kept**, so a dimension on a filleted line survives and the shortened line obeys it, the status bar naming it, and a dimension to a moved end stays attached (decision 4; departure 44; [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md) A20); a line short of its touch point on a curve that is not a line is lengthened to it (spike H); two lines that do not meet are refused, never lengthened ("The lines do not meet: the fillet would touch ... beyond its near end, and Fillet does not lengthen a line", decision 177). The tool repeats: the next two curves picked get the same radius at once; Enter with nothing typed, or Esc, ends it (correction A, U35); while a pair is pending a click does nothing, on the grip too (U49, decision 82), Enter makes the fillet, Esc drops it (U49); the grip's drag starts only past the 3 px click slop (decision 83, B20); a typed radius that is refused keeps the pair and its Radius box, so the next radius typed and Enter make the fillet (decision 77(a)). A Symmetry holding a cut curve (Mirror's, which holds both its ends: decision 78) and a point Symmetric on a moved corner end (decision 88) go with the corner's Coincident and are named, since a fillet trims a line back along itself and never turns it ("Filleted the first line and the second line with a 3 mm radius; removed the Symmetry constraints mirroring them about the fifth line"; "...; removed the Symmetry constraint mirroring the first line's end and the fourth line's start about the third line"; `modify.py:973-981`; U76). Refused, nothing changed: two parallel lines ("Two parallel lines cannot be filleted", U19), a corner point instead of two curves ("Fillet rounds the corner between two curves: click each of the two curves, not the corner point", U19), a line through a full circle ("trim it first", §6.1), a radius that does not fit or would reach past the curve's far end, a fixed curve ("The line is fixed, so it cannot be filleted", decision 14, U51), a point, a text. An exploded letter's B-spline fillets (decision 14 measured it: tangent within 4.4e-16 mm, clean). No key (§11); alias F. Evidence: `tests/unit/sketch/test_fillet.py` (15 tests, lines 40 to 350: the tangency and the radius, line-arc and line-circle, the dof, the refusals, the surviving dimension, one undo step, the first radius and the grip, the fixed curve, a mirror copy's corner at line 294 (decision 78), a point Symmetric at line 318 (decision 88), the B-spline); `tests/ui/sketch/test_sketch_chunk5_fillet.py:61` (a corner at 5, the next pair at once, Enter ends), `:88` (the grip, Enter, Esc), `:128` (a refused radius keeps the pair, decision 77(a)), `:162` (the grip moved 2 px leaves the radius, 6 px drags it, decision 83); p2c5 step 4. **FUSION-REFERENCE §6.1, §14.2**; U19, U35, U48 to U51 and U76 **UNCONFIRMED**.

### 13.5 Offset (O)

`OffsetTool`, `OffsetDialog` (`jjcad/plugins/sketch/offset_tools.py:39-291, 294-452`), `SketchEditor.offset`, `add_offset_dimension`, `offset_chain`, `offset_side`, `offset_preview` (`editor.py:680-738`), `jjcad/core/sketch/offset.py` (spike F's method: the analytic offset is the result, Clipper2's union through `pyclipr` decides what survives a self-crossing loop). Dialog: Sketch curves, Offset position, Direction (One Side, Two Sides, Symmetric), Flip, OK, Cancel. Click a curve: its whole **chain** is selected (every curve joined end to end; a chain stops at a branch and at a free end; a circle, an ellipse or a closed spline is a chain of one: U53); the preview sits on the cursor's side at the cursor's distance until one is typed; the grip drags the distance once the pointer has moved past the 3 px click slop, and a press on it let go within the slop is a click that picks the curve under it (decisions 71 and 83; `tests/ui/sketch/test_sketch_chunk5_offset.py:193, 231`); a negative value or Flip changes side. OK: the copies (lines parallel to their sources, arcs and circles concentric, corners met at the crossing of the offset neighbours as extended nearest the joint, ellipses and splines as 96-point fit-point splines, U41), one **offset link** (a composite `offset` constraint over the sources and the copies with the distance in its `params`, schema 6) drawn as one badge midway between the chains at the chain's middle source (U54), and the **offset dimension** `d<n>`, a `distance` dimension driving the link's distance (it refers to the link, schema 7), between the first measurable source's middle and its copy (U54). Two Sides makes two links, Symmetric one each side at half the distance. Delete the badge: the copies are free geometry and the dimension goes with it; delete the dimension: the link stays and the distance is free; right-click the badge > **Add Offset Dimension** puts it back (§6.5, §14.13; U36). Editing the dimension moves the copy, not the source (the copies are seated at the new distance before the solve). A construction chain offsets to a construction copy (U21). An ellipse's or a spline's copy follows its source exactly and cannot be dragged on its own (U52: held as solver constants and re-fitted after every solve, A19). Refused, nothing changed: a distance of zero or less ("The offset distance must be more than zero; the side chooses the direction"), an open chain whose offset would cross itself, nothing left ("Nothing is left of the chain offset by 7 mm on that side: the offset is larger than half its width"), and an outside corner next to a spline or an elliptical arc whose offset curves meet neither carried on nor as drawn ("The chain cannot be offset that way: the corner at the spline and the arc does not meet (offset the curve on its own)"); the outward offset of such a corner is otherwise made since chunk 6b item N29, the two offset curves carried on until they meet at one sharp corner (the spline's or the elliptical arc's copy straight on along its end tangent from its own end, a line continued, an arc completed), the copy staying one curve per source, within 0.001 mm of the ideal path (`_meet_outside`, `jjcad/core/sketch/offset.py:491`; decision 213; backlog P25 **BUILT**, Confirm row U107 **UNCONFIRMED**; `tests/unit/sketch/test_offset_spline_corner.py:90, 143, 182`, `tests/ui/sketch/test_chunk6b_offset_spline_corner.py:28`; p2c6b step 32); a closed chain's self-crossing result is cleaned instead. Key O, alias O (departure 40). Evidence: `tests/unit/sketch/test_offset.py` (15 tests, lines 54 to 320, the 200-segment timing among them), `tests/golden/sketch/test_offset_goldens.py` (the bracket, the card holder and a self-crossing chain to 1e-6 mm, the ROADMAP's Phase 2 golden test), solver cases 151 to 156; `tests/ui/sketch/test_sketch_chunk5_offset.py:71` (O, One Side, outside, 5, OK: the loop, the badge, the dimension, one undo), `:125` (the cursor's side, the grip, Two Sides, Cancel); p2c5 step 5. **FUSION-REFERENCE §6.5, §14.13**; U21, U36, U41, U52 to U54 and U107 **UNCONFIRMED**. A distance typed that does not read yet ("d", the first letter of a parameter's name) or reads as zero is explained in the dialog's message line as soon as it is typed, in the words OK gives, as the other five modify dialogs do (decision 65 of 2026-10-27; `set_distance_text` returns the reason; **BUILT**, `tests/ui/sketch/test_sketch_chunk5_offset.py`, `test_a_half_typed_offset_distance_is_explained_as_soon_as_it_is_typed_and_the_message_goes_when_it_reads`).

### 13.6 Mirror

`MirrorTool`, `MirrorDialog`, `SelectionDialog` (`jjcad/plugins/sketch/mirror_tools.py:154-278, 281-403`), `SketchEditor.mirror`, `mirror_preview` (`editor.py:740-763`), `jjcad/core/sketch/mirror.py` and `transform.py` (the similarity map and the exact image of every entity type, shared with the patterns and Scale). Dialog: Objects (the selection; more picked while it is open; objects selected before the tool starts are taken and the Mirror Line selector is active, so "select two circles, Mirror, click the line, OK" needs no selector click), Mirror Line (a straight line, normal or construction; a curve is refused: "The mirror line must be a straight line, normal or construction; a curve cannot be a mirror line"), OK. Result: a copy of every object, each pair tied by a Symmetry constraint with its badges, one beside each original and each copy and the mirror line's in one column on the line, centred on its middle and closed up to stay inside its length (chunk 6b item N21, backlog P30 **BUILT**; decisions 212 and 265, a Confirm row since no Autodesk page settles badge placement, **UNCONFIRMED**; `tests/ui/sketch/test_chunk6b_badge_placement.py:26`; p2c6b step 25); two arcs by decision 1's form (centres mirrored, one end pair, a shared sweep: clean at every sweep, a slot's half-turn caps included; A17); a spline or B-spline pole for pole, a text as a text with Flip H (U37); the objects' point-to-point joints copied badge-less so a mirrored chain shows no hollow ends, and only the joints: no other constraint or dimension, since the Symmetry holds each copy whole (U59); an original's end lying on the mirror line or on its extension gets no joint to its copy's end (U58, widened by decision 51). Dragging an original moves its mirror. Deleting a copy's Symmetry frees that copy alone (U36). One-shot; no key; alias MI. Message "Mirrored this circle about the mirror line", "Mirrored 3 objects about the mirror line". Evidence: `tests/unit/sketch/test_mirror.py` (6 tests, lines 42 to 165), solver cases 157 to 166; `tests/ui/sketch/test_sketch_chunk5_mirror.py:21` (three lines about a vertical construction line, the copies and their badges on the grab), `:95` (the active selector drawn pressed with the accent, decision 72); p2c5 step 6. **FUSION-REFERENCE §7, §14.13**; U36, U37, U58 and U59 **UNCONFIRMED**.

### 13.7 Rectangular Pattern and Circular Pattern

`PatternTool`, `RectangularPatternDialog`, `CircularPatternDialog`, `CopyCheckBoxes` (`jjcad/plugins/sketch/pattern_tools.py`), `SketchEditor.pattern`, `pattern_preview`, `pattern_refusal`, `pattern_params`, `edit_pattern`, `on_pattern_copy` (`editor.py:765-824, 1109-1114`), `jjcad/core/sketch/pattern.py`. **Rectangular:** Objects; Direction 1 and Direction 2 (the sketch's X and Y axes; a picked line sets a direction, and Direction 2 is then perpendicular to a picked Direction 1: decision 26; a second click on the picked line puts the axis back); Distance Type (Extent: the whole span; Spacing: the gap between neighbours; decision 20); per direction Quantity, Distance and Direction Type (One Direction, Symmetric). It opens with Quantity 3 and Distance 10 mm (0.5 in in an inch document) in each direction, Extent, One Direction (decision 28, U60); a negative Distance puts the copies the other way (decision 31, U62). **Circular:** Objects; Center Point (any point, the sketch origin included, P20; it opens empty and OK is refused with "Pick the centre point of the pattern" until a point is picked); Angular Spacing (Full, Angle, Symmetric); Quantity (3); Total Angle (90 degrees once Angle or Symmetric is chosen; the whole span: Angle spreads the copies one way from the original, Symmetric centred on it, Full is a full turn; a negative angle turns the other way: decision 27). Symmetric's Quantity counts every instance including the original, an even Quantity putting the extra copy on the positive side (decision 20, U57). While a dialog is open a **check box** is drawn at each copy and unticking it suppresses that copy (U38); the boxes are see-through, so a copy under a box still shows and only the tick covers it (decision 73; `SEE_THROUGH_PROPERTY`, `jjcad/ui/theme.py:30, 94`). Each dialog's last row is Suppress, a check box ticked when the dialog opens and in an edit: unticked, the copies' check boxes leave the canvas and the preview and OK make every copy; ticked again, the boxes come back as they were, a copy unticked before still unticked; the setting is not saved with the pattern (chunk 6b item N25; backlog P29 **BUILT**, Confirm row U103 **UNCONFIRMED**; `tests/ui/sketch/test_chunk6b_pattern_suppress.py:63, 135, 155`; p2c6b step 28). Since that item a copy's box is the app's own 16 px square (`CopyCheckBox`), its square and its tick each drawn light on a dark edge with nothing filled, so the tick reads over a copy's light part (decision 127; `tests/ui/sketch/test_chunk6b_pattern_suppress.py:110`). OK: the copies (new entities with new IDs), one `pattern` constraint over the seeds and the copies with the settings in its `params` (schema 8, decision 30), its badge beside the seed (rectangular) or at the centre point (circular) (U63). The copies **follow the seed**, every parameter tied (decision 2) and carry none of its constraints or dimensions (§7, §14.13); the pattern adds no freedom of its own, so the DOF label is the seed's (decision 19), dragging the seed takes the whole pattern with it (U56) and a drag on a copy leaves it where it is with a message pointing to the seed (decision 93, U77); a dimension whose references include a copy's geometry is created driven, always, after the over-constraint warning (the general one, as Fusion's: decision 74), while a constraint put on a copy goes through the usual conflict and redundancy refusal (decision 18, U55); a seed point lying on the circular pattern's centre is joined to its copies' points there by a badge-less coincident (decision 29, U61). **Double-click the badge**: the dialog reopens with the values, the Objects selector disabled; the copies that stay keep their IDs, copies removed take what referred to them, the status bar naming it (decision 21). Delete the badge, a copy or the seed: the pattern goes and the other copies stay as free geometry (U36, correction B). The cap: about 800 copied points (a circle counts one, a line two, an arc three, times the copies), refused with a message naming the picked geometry and the copies and points asked for and allowed ("A pattern of 811 copies of this circle would add 811 copied points; JJ CAD allows about 800, so at most 800 copies of this circle"; departure 43, decision 77(d); A22). Scale and Move/Copy refuse a copy selected without its seed (13.8, 13.9; U77). Aliases AR and ARP (departure 40); no keys. Message "Made 4 copies of this circle in a rectangular pattern". Evidence: `tests/unit/sketch/test_pattern.py` (18 tests, lines 65 to 348, the 10 x 10 timing among them), `tests/golden/sketch/test_pattern_goldens.py`, solver cases 167 to 177; `tests/ui/sketch/test_sketch_chunk5_pattern.py:59` (a 3 x 2 of a circle: six circles, one badge, undo and redo take all six), `:117` (a check box unticks one copy; the badge's double-click edits), `:167` (copies closer than a box show through it, every tick drawn, decision 73), `:214` (six about the origin, the badge at the origin); p2c5 steps 7 and 8; Dwayne's item 7 checklist (`docs/status/phase-2-chunk-5.md`). **FUSION-REFERENCE §7, §14.13**; U36, U38, U55 to U57, U60 to U63 **UNCONFIRMED**; departure 43.

### 13.8 Scale

`ScaleTool`, `ScaleDialog` (`jjcad/plugins/sketch/scale_tools.py:34-225, 228-275`), `SketchEditor.scale`, `scale_preview`, `scale_refusal`, `evaluate_number` (`editor.py:826-876`), `jjcad/core/sketch/scale.py`, `relocate.settle` (A21). Dialog: Entities, Point (any point, the sketch origin included: P20), Scale Factor (U21's labels). The factor is a plain number or an expression without a unit (a parameter or a dimension's name will do); a length or an angle is refused ("A scale factor is a plain number, without a unit"), zero or less too ("The scale factor must be more than zero"). The grip sits on the image of the selection's point farthest from the scale point and slides along the ray from it (B22); a press on it let go within the 3 px click slop is a click that picks what lies under it into the active selector, so with the Point selector active at factor 1 a click on the grip picks the selection's far point (decisions 71, 83 and 84; B20). A pattern copy selected without its seed is refused, pointing to the seed ("This circle is a pattern copy, driven by its seed: scale the seed to change every copy"; decision 79, U77; `jjcad/core/sketch/scale.py`, `refusal`); the seed with its copies scales as before. OK: the entities scaled about the point; the constraints among the selection kept; the plain-number length dimensions among them rescaled, their unit word kept ("1 in" reads "2 in"), named in the status bar ("Scaled 4 objects by 2 about this line's start; rescaled d1 (10 mm)"); an expression-driven dimension among them refuses the whole scale by name ("d1 is driven by the expression 'w'; make it a number or delete it before scaling", U39); the links to the rest that the held solve cannot keep are dropped and named, as Rotate's are (a Parallel to an outside line stays, a joint to a free outside line stays and the line's end follows, a joint to a fixed outside line is dropped, a driven dimension never: design point (bbb)); a Fix among the selection is kept and the fixed entity moves with it (decision 39, U64). An offset link's distance follows the held copies; a rectangular pattern's distances among the selection are scaled. One-shot; no key; alias SC. Evidence: `tests/unit/sketch/test_scale.py` (8 tests, lines 33 to 172); `tests/ui/sketch/test_sketch_chunk5_scale.py:34` (a square by 2 about its corner, the dialog closed), `:80` (a click on the grip adds the line under it, decision 71), `:123` (the grip moved 2 px is a click, 6 px drags the factor, decision 83); the lone copy `tests/unit/sketch/test_scale.py:200`; p2c5 step 9; Dwayne's item 8 checklist (`docs/status/phase-2-chunk-5.md`). **FUSION-REFERENCE §6.6**; U21, U39, U64 and U77 **UNCONFIRMED**.

### 13.9 Move/Copy (M)

`MoveTool`, `MoveDialog` (`jjcad/plugins/sketch/move_tools.py:55-353, 356-481`), `SketchEditor.move`, `move_refusal`, `move_preview`, `move_centre` (`editor.py:878-952`), `jjcad/core/sketch/move.py` (`MoveSpec`, the five move types, `move_entities`), `relocate.settle` (A21). The dialog's rows by move type (U67): Move Object, Move Type and Create Copy always; Free Move: Set Pivot, X Distance, Y Distance, Angle; Translate: X Distance, Y Distance; Rotate: Set Pivot, Angle; Point to Point: Origin Point, Target Point; Point to Position: Origin Point, X Position, Y Position. The pivot, until one is picked (any point, the origin included), is the centre of the box round the selection's points; the **manipulator**, two arrows 60 px along the sketch axes with a grip at each tip and a ring of 44 px radius with a grip (Free Move both, Translate the arrows, Rotate the ring, the point types none), sits at the pivot's image under the move and moves with the preview (U68); the ring is grabbed anywhere round it, and a press on a grip or the ring let go without a drag is a click that picks what is under it, and a drag starts only past the 3 px click slop (decisions 71 and 83; B20). **Translate** honours the constraints: the selection's points are held at their new place and the rest solved, and when a link holds it short the selection moves whole as far as they allow, the status bar saying how far it went and what was asked for ("Moved 4 objects as far as their constraints allow: ...; asked for ..."), or, when it cannot move at all, the move is refused and nothing changes ("4 objects cannot move that way: their constraints hold them where they are"; since chunk 6 item X15), nothing dropped (U40; §14.14). **Rotate**, and a **Free Move whose angle is not zero**, drop the constraints that forbid the turn and keep those among the selection, the status bar naming what was removed ("Rotated 4 objects 30 degrees about the centre of the selection; removed the Horizontal constraints on the first line and on the third line, ..."; U40, U65; decision 40; departure 41); a Free Move with no turn, **Point to Point** (the vector between two picked points) and **Point to Position** (typed coordinates) honour them as Translate does (U66). A move that moves nothing is refused ("Nothing to move: type a distance or an angle, or drag the manipulator"; "Nothing to rotate: type an angle or drag the ring"; "The two points are at the same place; nothing to move"; U69). **Create Copy**: the copies get new IDs at the moved places with every constraint and plain-number dimension whose references are all among the selection (a joint badge-less as the original, a Fix too), an offset link or a pattern only when everything it names, its direction lines or centre included, is among the selection, and never the links to the rest; an expression-driven dimension stays on the original and is named (U70; "Copied 4 objects 40 mm along X and 0 mm along Y; the copy keeps 8 constraints and d3 (20 mm)"). A Fix among the selection goes with it and the entity stays fixed at its new place (decision 39, U64). A pattern copy selected without its seed is refused for every Move Type, pointing to the seed ("This circle is a pattern copy, driven by its seed: move the seed to move every copy"; decision 89, U77; `jjcad/core/sketch/move.py`, `refusal`); with Create Copy ticked it is copied, the copy free geometry outside the pattern. One-shot; key M (§11), alias M. Enter with nothing picked ends the tool, as it ends every other tool; with something picked Enter is OK, and a refusal keeps the tool and its dialog (chunk 6b item F8, decision 208; `tests/ui/sketch/test_chunk6b_enter.py:413`; p2c6b step 17). Evidence: `tests/unit/sketch/test_move.py` (22 tests, lines 47 to 447), solver cases 178 and 179; `tests/ui/sketch/test_sketch_chunk5_move.py:68` (Create Copy by a drag of the X arrow: the original stays, the copy appears), `:119` (Rotate a slot 30 degrees by a drag of the ring; the status bar names the dropped Horizontal), `:306` (the X arrow moved 2 px leaves the move, 6 px drags it, decision 83); the lone copy `tests/unit/sketch/test_move.py:479, 493`; p2c5 step 10; Dwayne's item 9 checklist (`docs/status/phase-2-chunk-5.md`). **FUSION-REFERENCE §6.7, §14.14**; U40, U64 to U70 and U77 **UNCONFIRMED**.

### 13.10 Delete of a group's member

Del on any member of an offset or pattern group, copy or seed, removes that group's constraint (the offset link or the pattern) and leaves the other copies as free geometry; one copy is hidden only through the pattern dialog's check boxes; Del on a mirror copy removes its own Symmetry only (U36, Dwayne's correction B; today's `Sketch.remove_entity` rule, `model.py:597`, which drops every constraint and dimension that refers to the entity, so no new code path). Deleting an entity takes its constraints and dimensions with it (U22, first half; `SketchEditor.delete_selection`, `editor.py:475-502`). Evidence: `test_modify_tools.py:282`; `test_pattern.py:165`; `test_mirror.py:144`; p2c5 step 11. **FUSION-REFERENCE §6.8**; U22 and U36 **UNCONFIRMED**.

## 14. Insert and export: DXF and SVG (chunk 6)

The four commands came with Phase 2 chunk 6, items X4, X5, X7 and X8 (`docs/specs/phase-2-chunk-6.md` section 9, copied from `docs/research/chunk-6-dxf-svg-spec.md` section 3; built 2026-10-31 to 2026-11-02 on `phase-2-chunk-6`). Their Fusion side is Autodesk's help, [A1] to [A11] in that file's section 1, outside the sketcher reference, so each is **UNCONFIRMED** unless it is a JJ CAD addition; what no Autodesk page settles is a Confirm row built to its stated expectation (DX1 to DX25, its section 4), the additions and departures are its section 5, and the calls the session made are the S-entries S121 to S143 in `docs/status/phase-2-chunk-6-decisions.md`. The four dialogs open in the Command panel in the modify dialogs' layout ([02-ui-map.md](02-ui-map.md) sections 6.1 and 10, which list their fields). The hands-on script `p2c6` (item X9, `tools/handson/p2c6.py`) exports a sketch to DXF from the Browser, inserts it into a new document and exports another sketch to SVG with real input; its report (`handson_out/p2c6/REPORT.md`, local, 2026-11-02 05:28) has steps 1 to 6 PASS.

**Imported geometry.** Insert DXF, Insert SVG and Open of a `.dxf` or `.svg` place a file's curves through one routine (`place`, `jjcad/core/sketch/imported.py`): every curve gets a Fix, so it arrives green and the sketch reads fully constrained, and ends that meet within 0.000001 mm are joined by badge-less coincidents, P18's rule (Confirm rows DX2, DX3; Fix/UnFix frees a curve). The readers are JJ CAD's: DXF through `ezdxf` 1.4.5 (decision 159; `jjcad/core/sketch/dxf.py`), SVG by its own parser on Python's `xml.etree` (`jjcad/core/sketch/svg.py`). What a sketch cannot hold is skipped and counted in one plain sentence on the status bar, a JJ CAD addition ("Skipped 1 hatch, 1 text and 1 SOLID entity in inch_plate.dxf: only sketch geometry is inserted."): DXF TEXT and MTEXT (decision 160; their import is backlog P32), SVG `<text>` (decision 161, a labelled departure; backlog P31), dimensions, hatches and 3D geometry. A file that cannot be read is named in one sentence ("<name> could not be read: it is not a DXF file, or it is damaged."). Each connected piece of a sketch is solved and diagnosed on its own, so a large import stays responsive (item X1, decision 104, S115; `tests/unit/sketch/test_pieces.py`). After an insert the status bar reads "Inserted <n> entities from <file>." with the skipped items and the reader's notes after it. Evidence: `tests/unit/sketch/test_dxf_import.py:38` (each committed file under `tests/data/` with its counts, layers, unit and skipped items), `:189` (blocks), `:203` (a malformed file), `:254` (fixed, joined, fully constrained); `tests/unit/sketch/test_svg_read.py:38` (an Inkscape file in mm), `:57` (pixels at 96 to the inch), `:107` (every path command), `:150` (refused or counted), `:267` (placed fixed and joined).

### 14.1 Insert DXF

`InsertDxfDialog` (`jjcad/plugins/sketch/insert_tools.py:255-649`), `InsertDxfTool` (`:188-252`), `read_dxf`, `SketchEditor.insert_drawing` (`jjcad/core/sketch/editor.py:1449`). From the Insert panel on the Sketch tab or the Solid tab. The dialog is Fusion's ([A2] [A3] [A5]): Plane/Sketch, DXF File, Insert Mode, Units with the missing-units sentence, X and Y Distance, Layers; no rotation (DX8). With a sketch active and Single Sketch the active sketch is chosen; with none, the origin planes show and a click on one or on a planar face chooses the plane (Create Sketch's own pick, a plane's row under the Browser's Origin included: section 1). Before OK the chosen drawing is shown on the canvas in the preview colour (chunk 6b item N30, KG23; [A3] step 3: "The DXF displays in the canvas and the DXF origin is placed at the sketch origin."): it is what OK would insert, following Units, X and Y Distance and the ticked layers as each changes, with no manipulator; the view is fitted to it when its file is chosen and again when Units makes it another size, and put back on Cancel (items F22 and F26, Confirm row U108); with no sketch active the picked plane gets a sketch that holds it once the file is chosen (Insert SVG's pattern), the plane then settled, which OK replaces with the inserted sketches as one step and Cancel, Esc, the panel's close or Ctrl+Z take away with no step left; Enter on the canvas is OK, Esc Cancel. Insert Mode starts at Single Sketch (DX1), which puts the ticked layers into one sketch; One Sketch per Layer makes a sketch per ticked layer named after it (" (2)" added when a feature has the name) and, from an active sketch, finishes that sketch and puts the new ones on its plane, not entered (DX23). Units: the file's own (`$INSUNITS`), else the design's with Fusion's sentence; a unit chosen for a file that names none is said on the status bar ("<file> names no units; it was read in inches."; S129 note 1). The DXF origin lands on the sketch origin moved by X and Y Distance (expressions in the document unit; Y positive above, [A3]). Layers: each layer that holds geometry, ticked, with its count (a JJ CAD addition); "Tick at least one layer" otherwise. A layer named "Construction", in any case, comes back as construction geometry, so JJ CAD's own export round-trips (decision 167, a JJ CAD addition; S143). Blocks are exploded with their insertion point, scale and rotation, layer-0 geometry taking the reference's layer (DX4; S121 (4)); 3D is skipped and a flat curve at any Z projected onto XY (S121 (3)); a POINT becomes a construction point; a spline arrives as a fixed control-point spline on the file's curve (Control Point Frame waits for backlog P7). OK: one undo step ("Insert DXF (Sketch1)" into a sketch, "Insert DXF" for new sketches), the view fits the geometry ([A4]'s `isViewFit`), and new sketches are left closed (DX23). Refused on the message line: "Select a DXF file to insert", "Tick at least one layer", "Click an origin plane or a planar face for the new sketch". Evidence: `tests/unit/sketch/test_insert_dxf_core.py:24` (One Sketch per Layer named and undone in one step), `:103` (the Construction layer through Insert and Open); `tests/ui/sketch/test_insert_dxf.py:103` (into the active sketch, a layer left out, Ctrl+Z), `:152` (an inch DXF at its size, no warning), `:168` (One Sketch per Layer from a sketch on XZ in an inch design), `:200` (no sketch active: the clicked plane); `tests/ui/sketch/test_insert_dxf_preview.py:80` (the drawing shown before OK, following the layers, the distances and the units), `:130` (no sketch active: the preview's sketch, one step on OK), `:191` (Cancel, Esc, the panel's close, another dialog, Ctrl+Z, Finish Sketch and another tool leave nothing), `:289` (Enter on the canvas is OK), `:314` (a second file replaces the one shown), `:336` (2000 lines shown without a stall); p2c6b step 33; p2c6 step 3 (Insert DXF on the Solid tab, XY, Single Sketch, the new sketch closed, 13 curves back with the slot's centreline construction). **UNCONFIRMED** ([A2] [A3] [A5]); DX1 to DX4, DX8, DX23 and U108 **UNCONFIRMED**; the layer counts, the status-bar summary and the Construction layer are JJ CAD additions.

### 14.2 Insert SVG

`InsertSvgTool`, `InsertSvgDialog` (`jjcad/plugins/sketch/insert_svg_tools.py:116-258, 261-661`), `read_svg`, `centred_map` and `drawing_box` (`jjcad/core/sketch/imported.py`). From the Insert panel on the Sketch tab or the Solid tab. The native "Select SVG File" dialog opens first, as Autodesk's current help orders it (DX25); cancelled, the dialog stays with its SVG File row to choose again. The dialog is Fusion's ([A6] [A7]): Plane/Sketch (as Insert DXF's), SVG File, X Distance, Y Distance, Z Angle, Horizontal Flip, Vertical Flip and Scale. The geometry's exact bounding box is centred on the sketch origin ([A6]), then flipped about that centre, scaled, turned and moved, in the dialog's order (S137 (2)): X Distance positive to the right, Y Distance positive below the origin, Z Angle positive clockwise (Autodesk's signs, DX15), the flips left to right and top to bottom before the turn (DX21, DX24), Scale applied once, default 1 (DX19). The preview and the manipulator follow the fields, and a drag writes them ([02-ui-map.md](02-ui-map.md) section 5.5; DX15). The file's size follows the W3C's rules: its `width` and `height` units and its viewBox, a size with no unit being pixels at 96 to the inch (decision 162, DX14); stroke, fill and style are ignored (DX18); paths (M L H V C S Q T A Z, absolute and relative), rect, circle, ellipse, line, polyline, polygon, groups, `use` and `switch` are read, a Bezier becoming a control-point spline on its own control points and an arc a sketch arc or elliptical arc (S132, S134). With no sketch active the clicked plane gets its sketch at once, holding the preview: OK keeps it with the geometry as one step "Insert SVG" and leaves it closed; Cancel, Esc, the panel's X or another dialog taking the panel take it back with no step left (`Session.withdraw`, API 1.11; DX23). OK fits the view. The status bar names the count, the skipped texts and elements and the reader's notes; an SVG has no units sentence. Refused on the message line: "Select an SVG file to insert", "Click an origin plane or a planar face for the sketch", a file with nothing a sketch can hold ("<file> has no geometry a sketch can hold." with its skipped count). Control Point Frame waits for backlog P7. Evidence: `tests/unit/sketch/test_svg_insert.py:46` (centred), `:55` and `:60` (the signs), `:67` (the flips), `:80` (the scale); `tests/ui/sketch/test_insert_svg.py:68` (the file first, Autodesk's signs), `:127` (the flips), `:149` (the manipulator's drags against the typed values), `:198` (no sketch active: one step), `:279` (Cancel, Esc, the panel's X or another dialog leave no sketch and no step), `:340` (OK fits), `:368` (a file it cannot insert, named); no hands-on step yet (p2c6 exports SVG only). **UNCONFIRMED** ([A6] [A7]); DX14, DX15, DX18, DX19, DX21 and DX23 to DX25 **UNCONFIRMED**; SVG text skipped is a labelled departure (decision 161).

### 14.3 Export DXF

`ExportDxfDialog` (`jjcad/plugins/sketch/export_tools.py:79-232`), `dxf_drawing` and `save_dxf` (`jjcad/core/sketch/dxf_export.py`). Two routes: a sketch row's right-click in the Browser, Fusion's ([A8]), which exports that sketch and hides the Sketch row; and File > Export DXF on the app bar, a JJ CAD addition, whose Sketch row starts at the sketch being edited, else the one selected in the Browser, else the first (S130 (5)). The dialog: Unit (mm, cm, m, in, ft; the document's to start, [A8]); Visible Geometry: Points, Projected Geometry and Construction Geometry, all ticked (the API's defaults, DX10; Projected greyed until Phase 4); Version, R2010 or R12 (a JJ CAD addition; R12's note says it carries no units and that ellipses, splines and text become polylines within 0.1 mm, [A11]'s tolerance). OK first checks there is something to write ("Sketch3 has nothing to export with these settings"), then opens the native "Export DXF" save dialog named after the sketch; a cancelled save ends the command, writing nothing (Fusion's two steps are one command); a file that cannot be written keeps the dialog with the reason. Written: lines and arcs joined end to end as one LWPOLYLINE with bulges (R2010) or an old POLYLINE (R12) (DX13), a lone line or arc as a LINE or an ARC, circles as CIRCLE, ellipses and splines (on their clamped control points) as ELLIPSE and SPLINE in R2010; points on layer 0 under Points; construction geometry on its own layer, "Construction" (a JJ CAD addition), which Insert DXF and Open read back as construction (decision 167); a text as its letter outlines (D3 of 2026-10-27). The status bar: "Exported Sketch1 to p2c6_bracket.dxf: 5 entities (R2010, mm)." Evidence: `tests/unit/sketch/test_dxf_export.py:133` (R2010 gives back every curve of the bracket, the card holder, a slot, a spline, a polygon, an ellipse and a text within 0.000001 mm), `:148` (R12: lines, arcs and circles within 0.000001 mm, its polylines within 0.1 mm), `:226` (the Points and Construction boxes, the layer, nothing to write refused); `tests/ui/sketch/test_export_dxf.py:89` (the Browser's route: no Sketch row, the file reads back), `:131` (File > Export DXF in an inch design, R12, no construction, the note), `:160` (no sketch; a cancelled save writes nothing), `:214` (nothing to write said before the save dialog; a file that cannot be written keeps the dialog); p2c6 step 3. **UNCONFIRMED** ([A8] [A9]); DX10 and DX13 **UNCONFIRMED**; File > Export DXF, the version, the Construction layer and the status message are JJ CAD additions.

### 14.4 Export SVG

`ExportSvgDialog` (`export_tools.py:248-346`), `svg_text` and `save_svg` (`jjcad/core/sketch/svg_export.py`). A JJ CAD addition: Fusion has no SVG export ([A10]), so there is no Browser route, only File > Export SVG. The dialog: Sketch (chosen as Export DXF's), Construction Geometry (unticked: the SPEC leaves construction out unless asked; ticked, it is written dashed in an Inkscape layer named Construction, which Insert SVG reads back as normal geometry, decision 167's mapping being the DXF reader's alone, S143); points are never written, an SVG having no point. OK, then the native "Export SVG" save dialog, with Export DXF's refusals and cancel. The file: millimetre user units, `width` and `height` in mm equal to the viewBox, the geometry's exact box with a 1 mm margin, numbers to 6 decimals; lines and arcs joined end to end as paths of `L` and `A` commands, each arc split into quarter turns at most (S140), circles and ellipses as themselves, splines and a text's letters as Bezier `C` and `Q` commands; a black 0.25 mm stroke and no fill (S139). It opens at its true size in a browser (S139 (8), measured in Chromium) and reads back through Insert SVG within 0.001 mm, relative to its page (S137 (6)). The status bar: "Exported Sketch1 to plate.svg: 1 shape (SVG, mm)." Evidence: `tests/unit/sketch/test_svg_export.py:79` (every curve back within 0.001 mm), `:203` (millimetre user units, the exact box, 6 decimals), `:223` (construction left out unless asked, points never written, nothing to write refused); `tests/ui/sketch/test_export_svg.py:73` (the file draws as the sketch's outline), `:99` (a cancelled save; nothing to write), `:119` (a file that cannot be written keeps the dialog); p2c6 step 5 (92 x 57 mm with its 1 mm margin, the outline drawn by Qt's SVG renderer). **BUILT (JJ CAD addition)**.

### 14.5 Open of a `.dxf` or `.svg`

`open_dxf` (`insert_tools.py:153-170`) and `open_svg` (`insert_svg_tools.py:88-104`), registered with `register_file_opener` (API 1.11; `jjcad/plugins/sketch/__init__.py:610, 618`), so File > Open's dialog and a file named on the command line take them ([02-ui-map.md](02-ui-map.md) section 1.1): a new, untitled document with Sketch1 on XY holding the file's curves, fixed and joined as above. A DXF brings every layer, in the file's unit or else the new document's, its Construction layer as construction (DX1's second half; decision 167). An SVG lies as the reader gives it, the page's top left corner on the sketch origin, not centred (a JJ CAD addition, DX22; S137 (6)). A file that cannot be read, or holds nothing a sketch can hold, gives the warning "Cannot open DXF file" or "Cannot open SVG file" with the reason, and the open document stays. Evidence: `tests/ui/sketch/test_insert_dxf.py:226`, `tests/unit/sketch/test_insert_dxf_core.py:91` and `:103`; `tests/ui/sketch/test_insert_svg.py:384` (a file Open cannot take, named in its warning), `:415`. **UNCONFIRMED** for a DXF (DX1); **BUILT (JJ CAD addition)** for an SVG (DX22).

## 15. Every sketch command (generated)

<!-- kb:generated start:commands/sketch -->
#### Change Parameters (`parameters.change`)

- Category Modify; owner `sketch`; callback `change_parameters` (`jjcad/plugins/sketch/__init__.py:578`).
- Reached from: Sketch > Modify: the panel's drop-down; Solid > Modify: an icon on the row and the panel's drop-down.
- Not repeated by Repeat Last.
- Tooltip: User and model parameters in a table: add, rename, edit expressions and comments
- Fusion equivalent: Modify > Change Parameters (§10.5); Favorites, search, sort and CSV are backlog P12
- Label: **FUSION-REFERENCE §10.5**

#### Accept (`sketch.accept`)

- Category Sketch; owner `sketch`; callback `accept` (`jjcad/plugins/sketch/__init__.py:324`).
- Reached from: key Return.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `in_sketch` says so.
- Fusion equivalent: Enter commits the value and finishes the tool (§11)
- Label: **FUSION-REFERENCE §11**

#### 3-Point Arc (`sketch.arc`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Arc submenu; command line alias `A`.
- Tooltip: Draw an arc from its two ends and a point on it
- Sketch tool `arc.3point`: handler `ThreePointArcTool` (`jjcad/plugins/sketch/arc_tools.py:67`), repeats until Esc or Enter; value boxes: Chord length (mm, distance).
- Feature Options group `arc`.
- Fusion equivalent: 3-Point Arc (§5.4; live bulge U15)
- Label: **FUSION-REFERENCE §5.4**

#### Center Point Arc (`sketch.arc.center`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Arc submenu.
- Tooltip: Draw an arc from its centre and first end; the sweep follows the cursor
- Sketch tool `arc.center`: handler `CenterPointArcTool` (`jjcad/plugins/sketch/arc_tools.py:240`), repeats until Esc or Enter; value boxes: Angle (deg, sweep).
- Feature Options group `arc`.
- Fusion equivalent: Center Point Arc (§5.4; the sweep follows the cursor U15)
- Label: **FUSION-REFERENCE §5.4**

#### Tangent Arc (`sketch.arc.tangent`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Arc submenu.
- Tooltip: Draw an arc leaving the end of a line or an arc along it
- Sketch tool `arc.tangent`: handler `TangentArcTool` (`jjcad/plugins/sketch/arc_tools.py:424`), repeats until Esc or Enter; value boxes: Radius (mm, radius).
- Feature Options group `arc`.
- Fusion equivalent: Tangent Arc (§5.4)
- Label: **FUSION-REFERENCE §5.4**

#### Break (`sketch.break`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Modify: the panel's drop-down; command line alias `BR`.
- Tooltip: Split a curve where other curves cross it; Shift-click to add more curves
- Sketch tool `break`: handler `BreakTool` (`jjcad/plugins/sketch/modify_tools.py:392`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Break (§6.4): at the crossings with curves as drawn, Shift-click for several, broken by the next click or Enter (U47); a broken circle's arcs (U44)
- Label: **FUSION-REFERENCE §6.4**

#### Cancel (`sketch.cancel_tool`)

- Category Sketch; owner `sketch`; callback `cancel_tool` (`jjcad/plugins/sketch/__init__.py:316`).
- Reached from: marking menu W (left) wedge, a sketch tool running.
- Not repeated by Repeat Last; available when `tool_running` says so.
- Tooltip: Stop the running tool and drop the entity in progress
- Fusion equivalent: the W wedge reads Cancel while a command runs (§12)
- Label: **FUSION-REFERENCE §12**

#### Center Diameter Circle (`sketch.circle`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: an icon on the row; Sketch > Create: the panel's drop-down, Circle submenu; command line alias `C`; key C.
- Tooltip: Draw a circle from its centre and a point on it
- Sketch tool `circle`: handler `CircleTool` (`jjcad/plugins/sketch/tools.py:1341`), repeats until Esc or Enter; value boxes: Diameter (mm, diameter).
- Feature Options group `circle`.
- Fusion equivalent: Center Diameter Circle, C (§5.3)
- Label: **FUSION-REFERENCE §5.3**

#### 2-Point Circle (`sketch.circle.2point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Circle submenu.
- Tooltip: Draw a circle from the two ends of a diameter
- Sketch tool `circle.2point`: handler `TwoPointCircleTool` (`jjcad/plugins/sketch/shape_tools.py:651`), repeats until Esc or Enter; value boxes: Diameter (mm, diameter).
- Feature Options group `circle`.
- Fusion equivalent: 2-Point Circle (§5.3)
- Label: **FUSION-REFERENCE §5.3**

#### 2-Tangent Circle (`sketch.circle.2tangent`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Circle submenu.
- Tooltip: Pick two lines, then a point or a radius: a circle touching both
- Sketch tool `circle.2tangent`: handler `TwoTangentCircleTool` (`jjcad/plugins/sketch/shape_tools.py:823`), repeats until Esc or Enter; value boxes: Radius (mm, radius).
- Feature Options group `circle`.
- Fusion equivalent: 2-Tangent Circle (§5.3); lines only, as Fusion's (decision 211; an arc or a circle refused, chunk 6b item N18)
- Label: **FUSION-REFERENCE §5.3 (lines only: decision 211)**

#### 3-Point Circle (`sketch.circle.3point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Circle submenu.
- Tooltip: Draw a circle through three points
- Sketch tool `circle.3point`: handler `ThreePointCircleTool` (`jjcad/plugins/sketch/shape_tools.py:686`), repeats until Esc or Enter; value boxes: none.
- Feature Options group `circle`.
- Fusion equivalent: 3-Point Circle (§5.3)
- Label: **FUSION-REFERENCE §5.3**

#### 3-Tangent Circle (`sketch.circle.3tangent`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Circle submenu.
- Tooltip: Pick three lines: the circle touching all three nearest the picks
- Sketch tool `circle.3tangent`: handler `ThreeTangentCircleTool` (`jjcad/plugins/sketch/shape_tools.py:874`), repeats until Esc or Enter; value boxes: none.
- Feature Options group `circle`.
- Fusion equivalent: 3-Tangent Circle (§5.3); JJ CAD takes the circle nearest the picks (plan departure 14)
- Label: **FUSION-REFERENCE §5.3**

#### Coincident (`sketch.constraint.coincident`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Join two points, or put a point on a curve
- Sketch tool `constraint.coincident`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Coincident (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Collinear (`sketch.constraint.collinear`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Put two lines in one line
- Sketch tool `constraint.collinear`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Collinear (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Concentric (`sketch.constraint.concentric`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Give two circles or arcs one centre
- Sketch tool `constraint.concentric`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Concentric (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Curvature (`sketch.constraint.curvature`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make a spline's end continue a line or an arc smoothly (curvature, G2); they must meet end to end
- Sketch tool `constraint.curvature`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Curvature, G2 (§9.2): spline to line and spline to arc only, spline to spline is backlog P2 (plan departure 19)
- Label: **FUSION-REFERENCE §9.2 (spline to spline: PLANNED, backlog P2)**

#### Equal (`sketch.constraint.equal`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Give the second entity the first one's length or radius
- Sketch tool `constraint.equal`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Equal, the first pick's size (§9.2, §14.11)
- Label: **FUSION-REFERENCE §9.2**

#### Fix/UnFix (`sketch.constraint.fix`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Pin a point or a curve where it is; the same tool on fixed geometry unpins it
- Sketch tool `constraint.fix`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Fix / UnFix (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Horizontal/Vertical (`sketch.constraint.horizontal_vertical`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make a line, or two points, horizontal or vertical, whichever is nearer
- Sketch tool `constraint.horizontal_vertical`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Horizontal/Vertical, one tool, the nearer axis (§9.2, §14.10)
- Label: **FUSION-REFERENCE §9.2**

#### Midpoint (`sketch.constraint.midpoint`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Put a point at the middle of a line or an arc
- Sketch tool `constraint.midpoint`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Midpoint (§9.2): a point and a line or an arc (arcs since chunk 6b item N19, backlog P5)
- Label: **FUSION-REFERENCE §9.2**

#### Parallel (`sketch.constraint.parallel`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make two lines parallel
- Sketch tool `constraint.parallel`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Parallel (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Perpendicular (`sketch.constraint.perpendicular`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make two lines perpendicular
- Sketch tool `constraint.perpendicular`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Perpendicular (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Symmetry (`sketch.constraint.symmetric`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Mirror two entities about a line or a point: pick both, then the axis
- Sketch tool `constraint.symmetric`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Symmetric (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Tangent (`sketch.constraint.tangent`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Constraints: an icon on the row and the panel's drop-down; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make a curve tangent to a line or another curve
- Sketch tool `constraint.tangent`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:152`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Tangent (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Apply Constraints (`sketch.constraints.apply`)

- Category Sketch; owner `sketch`; callback `_typed.<locals>.callback` (`jjcad/plugins/sketch/__init__.py:528`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Apply a proposed set of constraints as one undo step, reporting each one refused
- Fusion equivalent: none on screen: a proposed set of constraints applied as one undo step, the seam for AutoConstrain (backlog P39; Phase 2.5 item E5c)
- Label: **BUILT (JJ CAD addition)**

#### Count Freedoms (`sketch.count_freedoms`)

- Category Sketch; owner `sketch`; callback `count_freedoms` (`jjcad/plugins/sketch/__init__.py:398`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Not repeated by Repeat Last; available when `in_sketch` says so.
- Tooltip: Count the degrees of freedom of a sketch too large to count at each change
- Fusion equivalent: none: a departure on Confirm row U143 (decision 469 (f)), Fusion counts a sketch's freedoms at each change; JJ CAD counts a piece too large to count then on the person's ask, in a worker (Phase 2.5 item E14, S203)
- Label: **BUILT (departure on Confirm row U143)**

#### Create Sketch (`sketch.create`)

- Category Sketch; owner `sketch`; callback `create_sketch` (`jjcad/plugins/sketch/__init__.py:135`).
- Reached from: Solid > Create: an icon on the row and the panel's drop-down.
- Tooltip: Start a sketch on an origin plane or a flat face
- Fusion equivalent: Create Sketch: Solid tab, first Create button; Fusion also has it on the S wedge outside a sketch, where JJ CAD keeps Delete (§1, §12; plan 1.2)
- Label: **FUSION-REFERENCE §1**

#### Delete Coincident (`sketch.delete_coincident`)

- Category Sketch; owner `sketch`; callback `delete_coincident` (`jjcad/plugins/sketch/__init__.py:330`).
- Reached from: marking menu context list, a sketch open, no tool running when `_has_joint_selected`; marking menu context list, a sketch tool running when `_has_joint_selected`.
- Not repeated by Repeat Last; available when `_given.<locals>.when` says so.
- Tooltip: Take a chain joint apart
- Fusion equivalent: Delete Coincident on a point's right-click (§12; §6.8 and §14.9)
- Label: **FUSION-REFERENCE §12**

#### Sketch Dimension (`sketch.dimension`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: an icon on the row and the panel's drop-down; command line alias `D`; key D.
- Tooltip: Dimension a line, two points, two lines, a circle or an arc; the cursor zone picks the type
- Sketch tool `dimension`: handler `DimensionTool` (`jjcad/plugins/sketch/dimension_tool.py:89`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Sketch Dimension, D (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Pick Circle/Arc Center/Tangent (`sketch.dimension.center_tangent`)

- Category Sketch; owner `sketch`; callback `dimension_center_tangent` (`jjcad/plugins/sketch/__init__.py:464`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`_center_tangent_label`).
- Fusion equivalent: right-click Pick Circle/Arc Tangent or Center before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Diameter to centreline (`sketch.dimension.diametral`)

- Category Sketch; owner `sketch`; callback `dimension_diametral` (`jjcad/plugins/sketch/__init__.py:482`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`_diametral_label`).
- Fusion equivalent: right-click Diameter to centreline before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Driven/Driving (`sketch.dimension.driven`)

- Category Sketch; owner `sketch`; callback `dimension_driven` (`jjcad/plugins/sketch/__init__.py:454`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`_driven_label`).
- Fusion equivalent: right-click Driven / Driving before the placement click (§10.1, §10.3)
- Label: **FUSION-REFERENCE §10.1**

#### Aligned (`sketch.dimension.lock_aligned`)

- Category Sketch; owner `sketch`; callback `_lock.<locals>.run` (`jjcad/plugins/sketch/__init__.py:475`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: right-click Aligned before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Horizontal (`sketch.dimension.lock_horizontal`)

- Category Sketch; owner `sketch`; callback `_lock.<locals>.run` (`jjcad/plugins/sketch/__init__.py:475`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: right-click Horizontal before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Vertical (`sketch.dimension.lock_vertical`)

- Category Sketch; owner `sketch`; callback `_lock.<locals>.run` (`jjcad/plugins/sketch/__init__.py:475`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: right-click Vertical before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Move Dimension Text (`sketch.dimension.move`)

- Category Sketch; owner `sketch`; callback `_typed.<locals>.callback` (`jjcad/plugins/sketch/__init__.py:528`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Put a dimension's text where it was dragged
- Fusion equivalent: a dimension's text dragged and let go (§10.2), as a typed command (Phase 2.5 item E5c)
- Label: **FUSION-REFERENCE §10.2**

#### Radius/Diameter (`sketch.dimension.radius_diameter`)

- Category Sketch; owner `sketch`; callback `dimension_radius_diameter` (`jjcad/plugins/sketch/__init__.py:445`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`_radius_diameter_label`).
- Fusion equivalent: right-click Radius / Diameter before the placement click (§10.1, §14.12)
- Label: **FUSION-REFERENCE §10.1**

#### Set Dimension (`sketch.dimension.set`)

- Category Sketch; owner `sketch`; callback `_typed.<locals>.callback` (`jjcad/plugins/sketch/__init__.py:528`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Give a dimension a value, an expression or another dimension's name (its value box)
- Fusion equivalent: a dimension's value box, Enter (§10.1, §10.4), as a typed command (Phase 2.5 item E5c)
- Label: **FUSION-REFERENCE §10.1**

#### Drag (`sketch.drag`)

- Category Sketch; owner `sketch`; callback `_typed.<locals>.callback` (`jjcad/plugins/sketch/__init__.py:528`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Move sketch geometry or a spline's handle along a path and let it go: one undo step
- Fusion equivalent: sketch geometry or a selected spline's handle dragged and let go (§6.9, §5.8), as a typed command (Phase 2.5 item E5e)
- Label: **FUSION-REFERENCE §6.9**

#### Edit Sketch (`sketch.edit`)

- Category Sketch; owner `sketch`; callback `edit_sketch` (`jjcad/plugins/sketch/__init__.py:149`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Not repeated by Repeat Last; available when `can_edit_sketch` says so.
- Tooltip: Edit the selected sketch
- Fusion equivalent: Edit Sketch from the Browser's or the timeline's right-click (§1); double-click on the timeline icon is U2
- Label: **FUSION-REFERENCE §1 (double-click: UNCONFIRMED U2)**

#### Ellipse (`sketch.ellipse`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down; command line alias `EL`.
- Tooltip: Draw an ellipse from its centre, an axis end and a point on it
- Sketch tool `ellipse`: handler `EllipseTool` (`jjcad/plugins/sketch/ellipse_tools.py:62`), repeats until Esc or Enter; value boxes: stage 1: Major (mm, distance), Angle (deg, angle); stage 2: Minor (mm, distance).
- Fusion equivalent: Ellipse (§5.6); JJ CAD adds construction half-axis lines (plan departure 6)
- Label: **FUSION-REFERENCE §5.6**

#### Export DXF (`sketch.export_dxf`)

- Category File; owner `sketch`; callback `export_dxf` (`jjcad/plugins/sketch/export_tools.py:45`).
- Reached from: App bar > File: a button; a command dialog in the Command panel (right dock).
- Not repeated by Repeat Last; available when `can_export` says so.
- Tooltip: Export a sketch's curves as a DXF file
- Fusion equivalent: the Browser's right-click on a sketch > Export DXF: the unit (the design's), Visible Geometry's Points, Projected Geometry and Construction Geometry, then the save dialog (Autodesk help [A8] [A9] in docs/research/chunk-6-dxf-svg-spec.md); File > Export DXF and the R2010 or R12 choice are JJ CAD additions (chunk 6 X5, S130; Confirm rows DX10, DX13)
- Label: **UNCONFIRMED**

#### Export SVG (`sketch.export_svg`)

- Category File; owner `sketch`; callback `export_svg` (`jjcad/plugins/sketch/export_tools.py:240`).
- Reached from: App bar > File: a button; a command dialog in the Command panel (right dock).
- Not repeated by Repeat Last; available when `can_export` says so.
- Tooltip: Export a sketch's curves as an SVG file in millimetres, at its true size
- Fusion equivalent: none: Fusion has no SVG export (Autodesk's file-format table [A10] in docs/research/chunk-6-dxf-svg-spec.md); File > Export SVG is a JJ CAD addition by the W3C's rules (chunk 6 X8, S139)
- Label: **BUILT (JJ CAD addition)**

#### Extend (`sketch.extend`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Modify: the panel's drop-down; command line alias `EX`.
- Tooltip: Lengthen a line or an arc from the end nearest the cursor to the next curve; click again to go on
- Sketch tool `extend`: handler `ExtendTool` (`jjcad/plugins/sketch/modify_tools.py:344`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Extend (§6.3): to another curve as drawn or a line's extension (U43), chaining on a second click (U20), an end joined point-to-point or on a fixed curve refused, a point-on-curve hold replaced (U45, chunk 5 decision 11)
- Label: **FUSION-REFERENCE §6.3**

#### Fillet (`sketch.fillet`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Modify: an icon on the row and the panel's drop-down; command line alias `F`.
- Tooltip: Round the corner between two curves: click both, type the radius or drag its handle, Enter; the radius carries to the next pair
- Sketch tool `fillet`: handler `FilletTool` (`jjcad/plugins/sketch/modify_tools.py:94`), repeats until Esc or Enter; value boxes: Radius (mm, radius).
- Fusion equivalent: Modify > Fillet (§6.1, §14.2): two curves, the Radius box or the radius handle, Enter; the radius carries to the next pair (U35); parallel lines and a corner point refused (U19); a dimension on a filleted line kept (chunk 5 decision 4; plan departure 44)
- Label: **FUSION-REFERENCE §6.1**

#### Finish Sketch (`sketch.finish`)

- Category Sketch; owner `sketch`; callback `finish_sketch` (`jjcad/plugins/sketch/__init__.py:144`).
- Reached from: marking menu S (bottom) wedge, a sketch open, no tool running; marking menu S (bottom) wedge, a sketch tool running; the Sketch tab's right end (the finish button, accent colour).
- Not repeated by Repeat Last; available when `in_sketch` says so.
- Tooltip: Leave the sketch and keep it
- Fusion equivalent: Finish Sketch at the right end of the Sketch tab in the accent colour; the S wedge while a sketch is open (§1, §12; plan 1.2)
- Label: **FUSION-REFERENCE §1**

#### Insert DXF (`sketch.insert_dxf`)

- Category Insert; owner `sketch`; callback `insert_dxf` (`jjcad/plugins/sketch/insert_tools.py:84`).
- Reached from: Sketch > Insert: the panel's drop-down; Solid > Insert: an icon on the row and the panel's drop-down; a command dialog in the Command panel (right dock).
- Tooltip: Insert the curves of a DXF file into the active sketch, or a new sketch on a plane, as fixed geometry
- Fusion equivalent: Insert > Insert DXF: Plane/Sketch, the file, Insert Mode, Units with the missing-units warning, X and Y Distance, the layers (Autodesk help [A2] [A3] [A5] in docs/research/chunk-6-dxf-svg-spec.md; outside the sketcher reference; chunk 6 X4, S123; Confirm rows DX1, DX8)
- Label: **UNCONFIRMED**

#### Insert SVG (`sketch.insert_svg`)

- Category Insert; owner `sketch`; callback `insert_svg` (`jjcad/plugins/sketch/insert_svg_tools.py:74`).
- Reached from: Sketch > Insert: the panel's drop-down; Solid > Insert: an icon on the row and the panel's drop-down; a command dialog in the Command panel (right dock).
- Tooltip: Insert the curves of an SVG file into the active sketch, or a new sketch on a plane, centred on the sketch origin as fixed geometry
- Fusion equivalent: Insert > Insert SVG: the file selection first, then the plane, face or active sketch, X Distance, Y Distance, Z Angle, Horizontal and Vertical Flip, Scale and the manipulator, the geometry centred on the sketch origin (Autodesk help [A6] [A7] in docs/research/chunk-6-dxf-svg-spec.md; outside the sketcher reference; chunk 6 X7, S137; Confirm rows DX15, DX19, DX21); Open of an .svg is a JJ CAD addition (DX22)
- Label: **UNCONFIRMED**

#### Line (`sketch.line`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: an icon on the row and the panel's drop-down; command line alias `L`; key L.
- Tooltip: Draw lines; click points, press-drag for a tangent arc
- Sketch tool `line`: handler `LineTool` (`jjcad/plugins/sketch/tools.py:833`), repeats until Esc or Enter; value boxes: Length (mm, distance), Angle (deg, angle).
- Fusion equivalent: Line, L (§5.1)
- Label: **FUSION-REFERENCE §5.1**

#### Linetype (`sketch.linetype`)

- Category Sketch; owner `sketch`; callback `_typed.<locals>.callback` (`jjcad/plugins/sketch/__init__.py:528`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Set the linetype new geometry takes and convert the entities given to it
- Fusion equivalent: the Sketch Palette's Linetype (§2.1), as a typed command (Phase 2.5 item E5e)
- Label: **FUSION-REFERENCE §2.1**

#### Look At (`sketch.look_at`)

- Category Sketch; owner `sketch`; callback `look_at` (`jjcad/plugins/sketch/__init__.py:385`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Not repeated by Repeat Last; available when `in_sketch` says so.
- Tooltip: Turn the camera to face the sketch plane
- Fusion equivalent: Look At in the Sketch Palette: the camera faces the sketch plane (§2.1)
- Label: **FUSION-REFERENCE §2.1**

#### Mirror (`sketch.mirror`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: an icon on the row and the panel's drop-down; command line alias `MI`.
- Tooltip: Copy curves mirrored about a straight line, each copy tied to its original by a Symmetry constraint
- Sketch tool `mirror`: handler `MirrorTool` (`jjcad/plugins/sketch/mirror_tools.py:155`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Create > Mirror (§7, §14.13): Objects, a straight Mirror Line (normal or construction; a curve refused), OK; each copy tied to its original by a Symmetry constraint with its badges, a spline by its points and handles, a text with Flip H (U37); deleting a copy removes its own Symmetry (U36); the dialog's layout is plan departure 42
- Label: **FUSION-REFERENCE §7**

#### Mirror (`sketch.mirror.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/mirror_tools.py:411`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Mirror dialog in the Command panel (§7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §7**

#### Move/Copy (`sketch.move`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Modify: the panel's drop-down; command line alias `M`; key M.
- Tooltip: Move or copy the selected entities: translate, rotate about a pivot, point to point or to a position; drag the arrows or the ring, or type the values
- Sketch tool `move`: handler `MoveTool` (`jjcad/plugins/sketch/move_tools.py:67`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Move/Copy (§6.7, §14.14): Move Object, Move Type (Free Move, Translate, Rotate, Point to Point, Point to Position), Set Pivot (any point, the sketch origin included), X Distance, Y Distance and Angle typed or dragged by the manipulator's arrows and ring, Create Copy, OK; Translate honours the constraints and slides when they hold it short, Rotate and a Free Move with a turn drop the links to the rest that forbid it and name them (U40, U65), a Fix among the selection goes with it (U64); the dialog's layout is plan departure 42
- Label: **FUSION-REFERENCE §6.7**

#### Move/Copy (`sketch.move.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/move_tools.py:504`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Move/Copy dialog in the Command panel (§6.7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §6.7**

#### Offset (`sketch.offset`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Modify: an icon on the row and the panel's drop-down; command line alias `O`; key O.
- Tooltip: Copy a chain of curves a distance to one side: click a curve, type the distance or drag its handle, OK
- Sketch tool `offset`: handler `OffsetTool` (`jjcad/plugins/sketch/offset_tools.py:40`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Offset, O (§6.5, §14.13): the chain selected whole, One Side / Two Sides / Symmetric, the distance typed or dragged, the cursor's side and Flip, OK; the copies, the offset link's badge and the offset dimension; delete the badge to detach, the dimension to free the distance (U21, U36, U41); the dialog's layout is plan departure 42
- Label: **FUSION-REFERENCE §6.5**

#### Add Offset Dimension (`sketch.offset.add_dimension`)

- Category Sketch; owner `sketch`; callback `add_offset_dimension` (`jjcad/plugins/sketch/offset_tools.py:480`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_offset_badge`; marking menu context list, a sketch tool running when `has_offset_badge`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `_given.<locals>.when` says so.
- Tooltip: Put a deleted offset dimension back on the selected offset badge
- Fusion equivalent: Right-click an offset badge > Add Offset Dimension (§6.5): the deleted offset dimension put back
- Label: **FUSION-REFERENCE §6.5**

#### Offset (`sketch.offset.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/offset_tools.py:461`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Offset dialog in the Command panel (§6.5; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §6.5**

#### OK (`sketch.ok_tool`)

- Category Sketch; owner `sketch`; callback `ok_tool` (`jjcad/plugins/sketch/__init__.py:320`).
- Reached from: marking menu E (right) wedge, a sketch tool running.
- Not repeated by Repeat Last; available when `tool_running` says so.
- Tooltip: End the running tool
- Fusion equivalent: the E wedge reads OK while a command runs (§12)
- Label: **FUSION-REFERENCE §12**

#### Sketch Palette Option (`sketch.option`)

- Category Sketch; owner `sketch`; callback `_typed.<locals>.callback` (`jjcad/plugins/sketch/__init__.py:528`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Tick or clear one of the Sketch Palette's check boxes, saved with the sketch
- Fusion equivalent: a Sketch Palette check box (§2.1), as a typed command (Phase 2.5 item E5e)
- Label: **FUSION-REFERENCE §2.1**

#### Circular Pattern (`sketch.pattern.circular`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down; command line alias `ARP`.
- Tooltip: Copy objects round a centre point, each copy tied to the original by a pattern constraint
- Sketch tool `pattern.circular`: handler `CircularPatternTool` (`jjcad/plugins/sketch/pattern_tools.py:397`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Create > Circular Pattern (§7, §14.13): Objects, Center Point (any point, the sketch origin included), Angular Spacing Full / Angle / Symmetric, Quantity, Total Angle, a check box at each copy (U38), OK; the copies tied to the seed by one pattern constraint with its badge at the centre (U55 to U57, U60, U61, U63); double-click the badge to edit; the dialog's layout is plan departure 42, the cap plan departure 43
- Label: **FUSION-REFERENCE §7**

#### Circular Pattern (`sketch.pattern.circular.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/pattern_tools.py:651`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Circular Pattern dialog in the Command panel (§7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §7**

#### Rectangular Pattern (`sketch.pattern.rectangular`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down; command line alias `AR`.
- Tooltip: Copy objects along one or two directions, each copy tied to the original by a pattern constraint
- Sketch tool `pattern.rectangular`: handler `RectangularPatternTool` (`jjcad/plugins/sketch/pattern_tools.py:390`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Create > Rectangular Pattern (§7, §14.13): Objects, Direction 1 and 2 (the sketch axes or a picked line, Direction 2 perpendicular to a picked Direction 1), Distance Type Extent or Spacing, per direction Quantity, Distance and One Direction or Symmetric, a check box at each copy (U38), OK; the copies tied to the seed by one pattern constraint with its badge beside the seed (U55 to U57, U60, U62, U63); double-click the badge to edit; the dialog's layout is plan departure 42, the cap plan departure 43
- Label: **FUSION-REFERENCE §7**

#### Rectangular Pattern (`sketch.pattern.rectangular.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/pattern_tools.py:651`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Rectangular Pattern dialog in the Command panel (§7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §7**

#### Point (`sketch.point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down; command line alias `PO`.
- Tooltip: Place sketch points; each click places one, Esc ends
- Sketch tool `point`: handler `PointTool` (`jjcad/plugins/sketch/shape_tools.py:903`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Point (§5.10; Esc exits U16)
- Label: **FUSION-REFERENCE §5.10**

#### Circumscribed Polygon (`sketch.polygon`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Polygon submenu; command line alias `POL`.
- Tooltip: Draw a regular polygon from its centre; the radius reaches the middle of a side
- Sketch tool `polygon.circumscribed`: handler `CircumscribedPolygonTool` (`jjcad/plugins/sketch/polygon_tools.py:171`), repeats until Esc or Enter; value boxes: stage 1: Radius (mm, distance), Sides (count, no dimension).
- Feature Options group `polygon`.
- Fusion equivalent: Circumscribed Polygon (§5.5; one composite constraint U14; plan departures 7 and 20)
- Label: **FUSION-REFERENCE §5.5**

#### Edge Polygon (`sketch.polygon.edge`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Polygon submenu.
- Tooltip: Draw a regular polygon from one side's two ends, then the side it goes
- Sketch tool `polygon.edge`: handler `EdgePolygonTool` (`jjcad/plugins/sketch/polygon_tools.py:182`), repeats until Esc or Enter; value boxes: stage 1: Length (mm, distance), Angle (deg, angle); stage 2: Sides (count, no dimension).
- Feature Options group `polygon`.
- Fusion equivalent: Edge Polygon (§5.5)
- Label: **FUSION-REFERENCE §5.5**

#### Inscribed Polygon (`sketch.polygon.inscribed`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Polygon submenu.
- Tooltip: Draw a regular polygon from its centre; the radius reaches a corner
- Sketch tool `polygon.inscribed`: handler `InscribedPolygonTool` (`jjcad/plugins/sketch/polygon_tools.py:176`), repeats until Esc or Enter; value boxes: stage 1: Radius (mm, distance), Sides (count, no dimension).
- Feature Options group `polygon`.
- Fusion equivalent: Inscribed Polygon (§5.5)
- Label: **FUSION-REFERENCE §5.5**

#### 2-Point Rectangle (`sketch.rectangle`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: an icon on the row; Sketch > Create: the panel's drop-down, Rectangle submenu; command line alias `REC`; key R.
- Tooltip: Draw a rectangle from two corners
- Sketch tool `rectangle`: handler `RectangleTool` (`jjcad/plugins/sketch/tools.py:1193`), repeats until Esc or Enter; value boxes: Width (mm, distance), Height (mm, distance).
- Feature Options group `rectangle`.
- Fusion equivalent: 2-Point Rectangle, R (§5.2; its constraint set U13)
- Label: **FUSION-REFERENCE §5.2**

#### 3-Point Rectangle (`sketch.rectangle.3point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Rectangle submenu.
- Tooltip: Draw a rectangle from a corner, the next corner (its turn) and its height
- Sketch tool `rectangle.3point`: handler `ThreePointRectangleTool` (`jjcad/plugins/sketch/shape_tools.py:160`), repeats until Esc or Enter; value boxes: Distance 1 (mm, distance); then Distance 2 (mm, distance).
- Feature Options group `rectangle`.
- Fusion equivalent: 3-Point Rectangle (§5.2; constraint set U13)
- Label: **FUSION-REFERENCE §5.2**

#### Center Rectangle (`sketch.rectangle.center`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Rectangle submenu.
- Tooltip: Draw a rectangle from its centre and a corner, with construction diagonals and a centre point
- Sketch tool `rectangle.center`: handler `CenterRectangleTool` (`jjcad/plugins/sketch/shape_tools.py:378`), repeats until Esc or Enter; value boxes: Width (mm, distance), Height (mm, distance).
- Feature Options group `rectangle`.
- Fusion equivalent: Center Rectangle (§5.2; no symmetric constraint U13)
- Label: **FUSION-REFERENCE §5.2**

#### Scale (`sketch.scale`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Modify: the panel's drop-down; command line alias `SC`.
- Tooltip: Scale the selected entities about a point by a factor; plain-number dimensions among them follow
- Sketch tool `scale`: handler `ScaleTool` (`jjcad/plugins/sketch/scale_tools.py:34`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Scale (§6.6): Entities, Point (any point, the sketch origin included), Scale Factor typed or dragged by the grip, OK; the constraints among the selection kept, plain-number dimensions among them rescaled, an expression-driven one refused by name, the links to the rest the solve cannot keep dropped and named (U21, U39); the dialog's layout is plan departure 42
- Label: **FUSION-REFERENCE §6.6**

#### Scale (`sketch.scale.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/scale_tools.py:284`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Scale dialog in the Command panel (§6.6; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §6.6**

#### Show Dimensions (`sketch.show_dimensions`)

- Category Sketch; owner `sketch`; callback `show_dimensions` (`jjcad/plugins/sketch/__init__.py:588`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Show a sketch's dimensions outside the sketch (the Browser's right-click entry)
- Fusion equivalent: the Browser's right-click Show Dimensions on a finished sketch (§1, the row added 2026-10-22)
- Label: **FUSION-REFERENCE §1**

#### Center to Center Slot (`sketch.slot`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Slot submenu; command line alias `SLOT`.
- Tooltip: Draw a slot from its two arc centres, then its width
- Sketch tool `slot.center_to_center`: handler `CenterToCenterSlotTool` (`jjcad/plugins/sketch/slot_tools.py:218`), repeats until Esc or Enter; value boxes: set in `__init__` (`jjcad/plugins/sketch/slot_tools.py:125`): stage 1 Distance (mm, distance) and Angle, stage 2 Width.
- Feature Options group `slot`.
- Fusion equivalent: Center to Center Slot (§5.7)
- Label: **FUSION-REFERENCE §5.7**

#### 3-Point Arc Slot (`sketch.slot.3point_arc`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Slot submenu.
- Tooltip: Draw a curved slot from its two end centres and a point on its arc, then its width
- Sketch tool `slot.3point_arc`: handler `ThreePointArcSlotTool` (`jjcad/plugins/sketch/slot_tools.py:354`), repeats until Esc or Enter; value boxes: stage 1: Distance (mm, distance); stage 3: Width (mm, distance).
- Feature Options group `slot`.
- Fusion equivalent: 3-Point Arc Slot (§5.7; one badge on the path arc, plan departure 21)
- Label: **FUSION-REFERENCE §5.7**

#### Center Point Slot (`sketch.slot.center_point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Slot submenu.
- Tooltip: Draw a slot from its centre and one arc centre, then its width
- Sketch tool `slot.center_point`: handler `CenterPointSlotTool` (`jjcad/plugins/sketch/slot_tools.py:253`), repeats until Esc or Enter; value boxes: set in `__init__` (`jjcad/plugins/sketch/slot_tools.py:125`): stage 1 Half-length (mm, distance) and Angle, stage 2 Width.
- Feature Options group `slot`.
- Fusion equivalent: Center Point Slot (§5.7)
- Label: **FUSION-REFERENCE §5.7**

#### Center Point Arc Slot (`sketch.slot.center_point_arc`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Slot submenu.
- Tooltip: Draw a curved slot from its arc centre and two end centres, then its width
- Sketch tool `slot.center_point_arc`: handler `CenterPointArcSlotTool` (`jjcad/plugins/sketch/slot_tools.py:410`), repeats until Esc or Enter; value boxes: stage 1: Radius (mm, radius); stage 2: Angle (deg, sweep); stage 3: Width (mm, distance).
- Feature Options group `slot`.
- Fusion equivalent: Center Point Arc Slot (§5.7; plan departure 21)
- Label: **FUSION-REFERENCE §5.7**

#### Overall Slot (`sketch.slot.overall`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down, Slot submenu.
- Tooltip: Draw a slot from its two outer ends, then its width
- Sketch tool `slot.overall`: handler `OverallSlotTool` (`jjcad/plugins/sketch/slot_tools.py:226`), repeats until Esc or Enter; value boxes: set in `__init__` (`jjcad/plugins/sketch/slot_tools.py:125`): stage 1 Overall length (mm, distance) and Angle, stage 2 Width.
- Feature Options group `slot`.
- Fusion equivalent: Overall Slot (§5.7)
- Label: **FUSION-REFERENCE §5.7**

#### Fit Point Spline (`sketch.spline`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: an icon on the row and the panel's drop-down; command line alias `SPL`.
- Tooltip: Draw a spline through points; click its start to close it or the green check to finish, Enter ends
- Sketch tool `spline`: handler `SplineTool` (`jjcad/plugins/sketch/spline_tools.py:35`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Fit Point Spline (§5.8; Esc drops it, U16 confirmed 2026-10-20)
- Label: **FUSION-REFERENCE §5.8**

#### Toggle Curvature Display (`sketch.spline.comb`)

- Category Sketch; owner `sketch`; callback `toggle_comb` (`jjcad/plugins/sketch/spline_tools.py:300`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_one_spline`; marking menu context list, a sketch tool running when `has_one_spline`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: Toggle Curvature Display (§5.8); turning a comb on opens Setup Curvature Display (chunk 6b item N17, backlog P3)
- Label: **FUSION-REFERENCE §5.8**

#### Setup Curvature Display (`sketch.spline.comb_setup`)

- Category Sketch; owner `sketch`; callback `comb_setup` (`jjcad/plugins/sketch/comb_dialog.py:26`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: Setup Curvature Display, its Density and Scale (§5.8; SKT-CREATE-SPLINES; Confirm row U99 for what Autodesk does not say)
- Label: **FUSION-REFERENCE §5.8; UNCONFIRMED U99**

#### Activate Curvature Handle (`sketch.spline.curvature_handle`)

- Category Sketch; owner `sketch`; callback `curvature_handle` (`jjcad/plugins/sketch/spline_tools.py:362`).
- Reached from: marking menu context list, a sketch open, no tool running when `on_handle`; marking menu context list, a sketch tool running when `on_handle`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`curvature_handle_label`).
- Fusion equivalent: Activate / Deactivate Curvature Handle (§5.8; plan departure 26)
- Label: **FUSION-REFERENCE §5.8**

#### Insert Fit Point (`sketch.spline.insert_fit_point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_one_spline`; marking menu context list, a sketch tool running when `has_one_spline`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `_given.<locals>.when` says so.
- Sketch tool `spline_insert`: handler `InsertFitPointTool` (`jjcad/plugins/sketch/spline_tools.py:235`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Insert Fit Point on a spline's right-click (§5.8; plan departure 28)
- Label: **FUSION-REFERENCE §5.8**

#### Close Spline (`sketch.spline.open_close`)

- Category Sketch; owner `sketch`; callback `open_close_spline` (`jjcad/plugins/sketch/spline_tools.py:287`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_one_spline`; marking menu context list, a sketch tool running when `has_one_spline`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`open_close_label`).
- Fusion equivalent: Close Spline / Open Spline on a spline's right-click (§5.8; plan departure 27)
- Label: **FUSION-REFERENCE §5.8**

#### Text (`sketch.text`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Create: the panel's drop-down; command line alias `T`.
- Tooltip: Place text: click two opposite corners of its frame, then type it in the dialog
- Sketch tool `text`: handler `TextTool` (`jjcad/plugins/sketch/text_tools.py:75`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Text, T (§5.11; literal string and height parameter, plan departures 9 and 32)
- Label: **FUSION-REFERENCE §5.11**

#### Text (`sketch.text.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/text_tools.py:379`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: the Text dialog (§5.11, SKT-REF-TEXT-DIALOG); JJ CAD shows it in the Command panel (plan departure 32)
- Label: **FUSION-REFERENCE §5.11**

#### Edit Text (`sketch.text.edit`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/text_tools.py:379`).
- Reached from: a command dialog in the Command panel (right dock); marking menu context list, a sketch open, no tool running when `has_one_text`; marking menu context list, a sketch tool running when `has_one_text`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `_given.<locals>.when` says so.
- Fusion equivalent: Edit Text by double-click or right-click (§5.11 as changed 2026-10-21; plan departure 32(h))
- Label: **FUSION-REFERENCE §5.11**

#### Explode Text (`sketch.text.explode`)

- Category Sketch; owner `sketch`; callback `explode` (`jjcad/plugins/sketch/text_tools.py:383`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_one_text`; marking menu context list, a sketch tool running when `has_one_text`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `_given.<locals>.when` says so.
- Fusion equivalent: Explode Text (§5.11); fixed lines and B-splines joined end to end (plan departure 10; backlog P18 built)
- Label: **FUSION-REFERENCE §5.11**

#### Normal / Construction (`sketch.toggle_construction`)

- Category Sketch; owner `sketch`; callback `toggle_construction` (`jjcad/plugins/sketch/__init__.py:341`).
- Reached from: key X; marking menu context list, a sketch open, no tool running when `_has_entity_selected`; marking menu context list, a sketch tool running when `_has_entity_selected`.
- Not repeated by Repeat Last; available when `in_sketch` says so.
- Tooltip: Make the selected geometry construction (dashed, bounds no profile) or normal again; with nothing selected, flip the linetype for new geometry
- Fusion equivalent: Normal / Construction, X (§2.4, §11)
- Label: **FUSION-REFERENCE §2.4, §11**

#### Toggle Driven (`sketch.toggle_driven`)

- Category Sketch; owner `sketch`; callback `toggle_driven` (`jjcad/plugins/sketch/__init__.py:500`).
- Reached from: marking menu context list, a sketch open, no tool running when `_has_dimension_selected`; marking menu context list, a sketch tool running when `_has_dimension_selected`.
- Not repeated by Repeat Last; available when `in_sketch` says so; label changes with the state (`_toggle_driven_label`).
- Tooltip: Make the selected dimension driven (reference only, in parentheses) or driving again
- Fusion equivalent: Toggle Driven / Toggle Driving on a dimension's right-click (§10.3, §12)
- Label: **FUSION-REFERENCE §10.3**

#### Trim (`sketch.trim`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:305`).
- Reached from: Sketch > Modify: an icon on the row and the panel's drop-down; command line alias `TR`; key T.
- Tooltip: Remove the piece of a curve up to the nearest curves crossing it; press-drag across several pieces
- Sketch tool `trim`: handler `TrimTool` (`jjcad/plugins/sketch/modify_tools.py:253`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Trim, T (§6.2, §14.15): the piece to the nearest curves as drawn (chunk 5 decision 7), the cut ends joined by a point-on-curve coincident with its badge (U42, U46), a press-drag stroke; the red highlight is plan departure 39
- Label: **FUSION-REFERENCE §6.2**

#### Sketch Palette (`view.sketch_palette`)

- Category View; owner `sketch`; callback `toggle_palette` (`jjcad/plugins/sketch/__init__.py:365`).
- Reached from: App bar (right) > View: the View button's menu.
- Not repeated by Repeat Last; available when `SketchPlugin.activate.<locals>.<lambda>` says so; a toggle; its tick reads `palette_open`.
- Tooltip: Open or minimize the Sketch Palette while a sketch is open
- Fusion equivalent: none: Fusion's palette is minimized and expanded from its title bar, which JJ CAD has too; the View menu entry is a JJ CAD backup (plan departure 36 as changed)
- Label: **BUILT (JJ CAD addition, departure 36)**
<!-- kb:generated end:commands/sketch -->
