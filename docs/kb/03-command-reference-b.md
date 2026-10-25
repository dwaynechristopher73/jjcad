# Command reference, part B: the sketch commands

**Who this is for:** anyone asking what a sketch tool draws, what it snaps to, which constraints and dimensions it writes, and what proves it.
**Read this when:** you use, test, change or document a sketch command.

Back to [INDEX.md](INDEX.md). Related: [03-command-reference-a.md](03-command-reference-a.md) (how to read an entry; the tables of snaps, constraints, dimension and entity types), [02-ui-map.md](02-ui-map.md) (where each control sits), [08-fusion-parity.md](08-fusion-parity.md).

The notes in sections 1 to 12 say what each group of commands does, with its Fusion section, its departures (numbered in `docs/PHASE2-PLAN.md`, chunk 4) and its evidence; the generated entries in section 13 give every command's registration. The hands-on reports (`handson_out/p2c1` to `p2c4/REPORT.md`) are on Dwayne's PC only, run on 2026-10-17, 2026-10-18, 2026-10-18 and 2026-10-22. Every command in this file is **BUILT** unless a line says otherwise; the Fusion labels are per group.

## 1. Entering and leaving a sketch

- **Create Sketch** (`sketch.create`; `jjcad/plugins/sketch/__init__.py:94-95`; `controller.py:510-519`): the status bar asks "Select a plane for the sketch: an origin plane or a flat face", three translucent squares appear at the origin, and a click on one or on a flat face of a body starts the sketch (a curved face says "That is not a flat face…"). The sketch feature is pushed at once (undoable), the camera is remembered and turned to the plane when Auto look at sketch is on (reference §1; U1 accepted). A tool key (L, R, C…) pressed with no sketch open starts Create Sketch with that tool pending (`__init__.py:120-129`; §1). Evidence: `tests/ui/sketch/test_sketch_chunk1.py`; p2c1 step 1. **FUSION-REFERENCE §1**.
- **Edit Sketch** (`sketch.edit`): from the Browser's or the timeline marker's right-click or double-click, or with one sketch selected in the Browser (`__init__.py:104-117, 353-356`). p2c1 step 10. **FUSION-REFERENCE §1**; double-click U2.
- **Finish Sketch** (`sketch.finish`): the accent button at the Sketch tab's right end and the S wedge; keeps the sketch (an empty one too, U5), restores the camera when Auto look at sketch is on, hides the palette, and the sketch is depth-tested again among the bodies (plan 1.2). p2c1 steps 8 and 10. **FUSION-REFERENCE §1**.
- **Look At** (`sketch.look_at`, the palette button): the camera faces the sketch plane. `tests/ui/sketch/test_sketch_chunk2_palette.py`. **FUSION-REFERENCE §2.1**.
- **Cancel, OK, Accept** (`sketch.cancel_tool`, `sketch.ok_tool`, `sketch.accept`): the W and E wedges while a tool runs (Cancel drops the entity in progress, OK ends the tool); Accept is Return, hidden from the search: Enter ends the running tool (`__init__.py:132-144`). p2c1 step 7. **FUSION-REFERENCE §12, §11**.

## 2. Line (L)

`LineTool` (`jjcad/plugins/sketch/tools.py:575`; module notes lines 1-52). Clicks place the chain's points; a press that travels past the click slop before release is a drag (a small wobble never leaves a stray segment, §14.3). The chain ends four ways: a click on its first point closes it; a click onto another existing point ends it there with the tool kept; the green check at the current end or a double-click ends it and keeps Line; Esc leaves the tool and discards the rubber-band segment. **Press-drag** from the last endpoint makes a tangent arc with a Tangent constraint to the previous curve (U12), and the chain goes on from the arc's end. Snaps and inference as in part A 4.2; a line started on the end of any curve with ends (an arc, a spline, an exploded letter) continues along it with the tangent glyph and a Tangent constraint (backlog P17 built, session 4c Fix A). Value boxes Length and Angle (the angle to the sketch X axis, `axis:x`); the tangent arc's Radius while it is dragged. A typed point from the command line is exact: it joins only a point it lands on within 1e-6 mm (a chain typed back to its start closes), snaps to nothing else and adds no dimension (departures 33 and 34 as changed). Evidence: `tests/ui/sketch/test_sketch_chunk1.py` (23 tests on the real window), `test_sketch_chunk4_inference.py`, `test_sketch_chunk4_command_line.py`, `tests/unit/sketch/test_typed_points.py`; p2c1 steps 2 to 4, p2c3 steps 7 and 8, p2c4 steps 2, 3 and 14. **FUSION-REFERENCE §5.1, §14.3**.

## 3. The rectangles

- **2-Point Rectangle** (R, `RectangleTool`, `tools.py:874`): two corners by clicks or by press-drag; four lines joined by badge-less coincidents, two Horizontal and two Vertical constraints and no Perpendicular (the solver reports one on top of those as redundant; U13 a Confirm row, accepted 2026-10-17). Boxes Width, Height. p2c1 step 5, p2c3 step 8. **FUSION-REFERENCE §5.2**.
- **3-Point Rectangle** (`ThreePointRectangleTool`, `shape_tools.py:152`): a corner, the second corner (the width and the turn), a point that sets the height; Perpendicular on the first two sides and Parallel on the opposite pairs, no Horizontal (spike C: dof 5). Boxes Distance 1, then Distance 2. p2c4 step 5. **FUSION-REFERENCE §5.2**, constraint set U13.
- **Center Rectangle** (`CenterRectangleTool`, `shape_tools.py:347`): the centre, a corner; four lines (Horizontal, Parallel, Perpendicular, Parallel), two dashed construction diagonals and a construction centre point on both with their point-on-line badges; no Symmetric constraint (U13). Boxes Width, Height. p2c4 step 5. **FUSION-REFERENCE §5.2**.

Shared rules (`shape_tools.py:1-36`): every corner takes its snap's constraint; a switch in the palette's Feature Options starts the other tool and drops the picks so far (departure 15). Evidence: `tests/ui/sketch/test_sketch_chunk4_shapes.py`, `tests/unit/sketch/test_shape_geometry.py`.

## 4. The circles

- **Center Diameter Circle** (C, `CircleTool`, `tools.py:1006`): the centre, then a point on the circumference; box Diameter. A centre placed on another circle's centre writes Concentric; a circle clicked through an existing point gets a point-on-circle coincident. p2c1 step 5, p2c3 step 8, p2c4 step 6 (the Ø20 reading). **FUSION-REFERENCE §5.3**.
- **2-Point Circle** (`shape_tools.py:582`): the two ends of a diameter; box Diameter. **3-Point Circle** (`shape_tools.py:619`): three points on it; no box. p2c4 step 6. **FUSION-REFERENCE §5.3**.
- **2-Tangent Circle** (`shape_tools.py:719`): pick two lines, then a point or a typed Radius: the circle touches both on the side the cursor is on, with two Tangent constraints (U12 second half). Lines only (departure 13; whether Fusion takes arcs and circles too is backlog P4, research). **3-Tangent Circle** (`shape_tools.py:766`): pick three lines; of the circles touching all three, the one whose touching points lie nearest the picks (departure 14). p2c4 step 6 (the 2-Tangent radius 8 with two tangent badges; the incircle of a triangle); Dwayne's own check found the 3-Tangent badges stacked on one side (backlog P22, cosmetic). **FUSION-REFERENCE §5.3**.

Evidence for all: `tests/ui/sketch/test_sketch_chunk4_shapes.py`, `tests/unit/sketch/test_shape_geometry.py`.

## 5. The arcs

`jjcad/plugins/sketch/arc_tools.py:1-24`:

- **3-Point Arc** (`sketch.arc`, `arc_tools.py:65`): an endpoint, the other endpoint, a point on the arc; the bulge follows the cursor on either side of the chord (U15); box Chord length (a distance dimension between the ends). p2c4 step 4. **FUSION-REFERENCE §5.4**.
- **Center Point Arc** (`arc_tools.py:217`): the centre, the first endpoint (the radius), then the second: the sweep follows the cursor's travel round the centre, clockwise or counter-clockwise, held just short of a full turn (U15); box Angle, which becomes a `sweep` dimension that the Parameters table shows in degrees and takes as `60 deg`. Arcs are stored counter-clockwise, so a clockwise one has its ends swapped. p2c4 step 4 (90 typed; 60 deg in the table; the 210-degree preview held through a 600 ms pause, the session 4e dwell fix). **FUSION-REFERENCE §5.4**.
- **Tangent Arc** (`arc_tools.py:379`): the first click must land on the end of a line or an arc ("Tangent Arc starts on the end of a line or an arc; click one" otherwise); the arc leaves that end along the curve, through the cursor or at a typed Radius, with a badge-less coincident at the joint and a Tangent constraint (U12). p2c4 step 1. **FUSION-REFERENCE §5.4**.

Evidence: `tests/ui/sketch/test_sketch_chunk4_arcs.py`, `tests/unit/sketch/test_arc_geometry.py`.

## 6. Polygon

`jjcad/plugins/sketch/polygon_tools.py:1-25`. **Circumscribed** (`sketch.polygon`): the centre, then a click that orients it; the cursor or the typed Radius is the midpoint of the first side (boxes Radius, Sides). **Inscribed**: the centre, then a vertex (Radius, Sides). **Edge**: the first side's two ends (Length, Angle), then a click on the side the polygon goes (Sides). Each makes n lines chained by badge-less coincidents, a construction centre point (departure 7) and one `polygon` composite constraint with one badge at the centre (U14; equal centre distances and equal sides); deleting the badge leaves free lines. The Sides box is a count (3 to 64), starting at 6 and then at the last count placed (departure 20). Evidence: `tests/ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py`, `tests/unit/sketch/test_polygon_slot_ellipse_geometry.py`; p2c4 step 8 (a hexagon with one badge; the badge deleted, the DOF rising from 4 to 14). **FUSION-REFERENCE §5.5**; the polygon's right-click Edit Polygon is backlog P15 (**PLANNED**, research).

## 7. Slot

`jjcad/plugins/sketch/slot_tools.py:1-33`. Five modes, each a tool: **Center to Center** (`sketch.slot`: arc centre A, arc centre B, a width point; boxes Distance, Angle, then Width), **Overall** (outer end A, outer end B, width; Overall length, Angle, Width), **Center Point** (the slot's centre, one arc centre, width; Half-length, Angle, Width), **3-Point Arc** (centre A, centre B, a point on the arc, width; Distance, then Width), **Center Point Arc** (the arc's centre, one end centre, the other, width; Radius, Angle, then Width). A straight slot is two lines and two end arcs chained by badge-less coincidents, the four joints Tangent, the end arcs Equal, and a construction centreline (dof 5); a curved slot is a construction path arc, the outer and inner arcs and the two caps held by one `slot_arc` composite with one badge on the path arc (departure 21; dof 6). The width point only sets the width; the other clicks take their snaps' constraints. Evidence: the same two test modules; p2c4 step 7 (a slot raising the DOF by 5; D on an end arc with 5 typed changing both arcs, Equal). **FUSION-REFERENCE §5.7**.

## 8. Ellipse

`jjcad/plugins/sketch/ellipse_tools.py:1-19` (`EllipseTool`, line 62): the centre, the first axis's end (boxes Major and Angle), then a point on the ellipse or a typed Minor; the tool repeats. The ellipse comes with two construction half-axis lines from its centre (departure 6) held on the ellipse by `ellipse_major` and `ellipse_minor` with a point-on-curve badge at each outer end (departure 22); the model keeps major >= minor, swapping the lines' roles when the second axis comes out longer. Evidence: the same two test modules; p2c4 step 9 (30, Tab, 30, click, 15, Enter). **FUSION-REFERENCE §5.6**; ellipse constraints beyond Concentric are undocumented in Fusion (reference §16).

## 9. Fit Point Spline, and its right-click entries

`jjcad/plugins/sketch/spline_tools.py:1-18` (`SplineTool`, line 33): each click places a fit point with its snap's constraint; a thin preview shows the curve through the points and the cursor; a click on the first point closes the spline (three points or more), the green check beside the last point finishes it open, Enter finishes and ends the tool, **Esc drops the spline in progress** and exits (U16, confirmed from an Autodesk staff answer; departure 24 withdrawn). A press-drag start on a line's or arc's end leaves along it with a Tangent constraint. A selected spline shows amber handles: the two end handles of an open spline, and the tangent handle of a clicked fit point (departures 25 and 31). The right-click entries on one selected spline: **Close Spline / Open Spline** (departure 27), **Insert Fit Point** then a click on the spline (departure 28), **Toggle Curvature Display** (a violet curvature comb, fixed density and scale: backlog P3; departure 29), **Activate / Deactivate Curvature Handle** on an end handle (departure 26). The Curvature (G2) constraint holds a spline's end to a line or an arc (spline to spline is backlog P2; departure 19). Evidence: `tests/ui/sketch/test_sketch_chunk4_spline.py`, `tests/unit/sketch/test_spline_editing.py`, `tests/unit/sketch/test_curve_types.py`; p2c4 step 10. **FUSION-REFERENCE §5.8**; Control Point spline **PLANNED** (backlog P7).

## 10. Point and Text

- **Point** (`PointTool`, `shape_tools.py:788`): each click places a construction point; Esc exits (U16). p2c4 step 11. **FUSION-REFERENCE §5.10**.
- **Text** (`TextTool`, `jjcad/plugins/sketch/text_tools.py:63`; module notes lines 1-23): two clicks place the frame's opposite corners, each taking its snap's constraint, then the Text dialog opens in the Command panel (its fields are in [02-ui-map.md](02-ui-map.md), section 10). The letters are built once, on OK, from the system's fonts through OCCT (`jjcad/kernel/text.py`), so a missing font or letter, an empty string or a height that does not read keeps the dialog open with a plain message; Cancel, the panel's X or Esc drops the text. The height becomes a `text_height` model parameter (departure 9, 32(c)); the frame is drawn dashed with its two corner points and can be dimensioned (32(d), (e)); the letters take part in profiles (U18). **Edit Text** (`sketch.text.edit`): by a double-click on the text or its right-click entry (departure 32(h) as changed, following Fusion). **Explode Text** (`sketch.text.explode`): the letters become green fixed lines and B-splines joined end to end (departures 10 and 32(i); backlog P18 built), and the text with its parameter is removed. Evidence: `tests/ui/sketch/test_sketch_chunk4_text.py`, `tests/unit/test_kernel_text.py`, `tests/unit/sketch/test_text_editing.py`; p2c4 step 12. **FUSION-REFERENCE §5.11**; Text On Path **PLANNED** (backlog P9).

## 11. Sketch Dimension (D), its overrides and Toggle Driven

`DimensionTool` (`jjcad/plugins/sketch/dimension_tool.py:89`; module notes lines 1-30): one smart tool whose picks and cursor zone choose the type: one line or two points give a linear dimension (aligned, or the horizontal or vertical extent by the cursor's zone; a nearly axis-aligned line has a very small aligned zone); a point and a line the perpendicular distance; two parallel lines their distance; two non-parallel lines the angle, the text position picking the quadrant; a circle or arc its diameter or radius; a line or point and a circle to the centre by default; two circles centre to centre by default. The first click picks, a second click on a pairing entity adds it, a click on empty canvas places the text; a text's two frame corners count as two picks (departure 32(e)). **Before the placement click** the right-click list offers the overrides, registered as hidden commands: Radius/Diameter, Driven/Driving, Pick Circle/Arc Center or Tangent, the Aligned/Horizontal/Vertical lock, Diameter to centreline; after placement none (§14.12: delete and recreate). A new dimension is created at the measured value, and the value box opens over its text with the value selected when Edit dimension when created is on (U31); a dimension that would over-constrain the sketch is created driven after the dialog's Create driven. A negative or zero distance is refused ("A distance must be greater than zero", a JJ CAD Confirm row). The tool stays active until Esc, or Enter with nothing typed. **Toggle Driven / Toggle Driving** (`sketch.toggle_driven`): on one selected dimension's right-click (§10.3). Dragging a dimension's text moves it (U28); double-clicking it opens its value box; a dimension renamed in the Parameters table keeps its ID (`RenameParameter`, chunk 4 item 14). Evidence: `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py`, `test_sketch_chunk3_dimensions.py`, `test_sketch_chunk3_value_box.py`, `tests/unit/sketch/test_dimension_tool.py`, `test_dimensions.py`; p2c3 steps 1 to 3, 6 and 10; p2c4 steps 7 and 15. **FUSION-REFERENCE §10.1, §10.2, §10.3**; U26, U27, U28, U30 accepted at the chunk 3 check; dimensioning an arc's sweep with D is backlog P6 (**PLANNED**, research).

## 12. The constraint tools, Delete Coincident, Normal/Construction, Change Parameters, the palette entries

- **The twelve constraint tools** (`sketch.constraint.<type>`; the Constraints panel; part A 4.3 has the rules and the table): Horizontal/Vertical, Coincident, Tangent, Equal, Parallel, Perpendicular, Fix/UnFix, Midpoint, Concentric, Collinear, Curvature, Symmetry. No key (§11). The marking menu's context list offers, after Delete, only the constraints valid for the selection (§8; `__init__.py:373-386, 513-514`). Midpoint on arcs is backlog P5. p2c2 steps 4 to 6 and 8; p2c4 steps 2 and 3 (the inferred ones). **FUSION-REFERENCE §9.2**.
- **Delete Coincident** (`sketch.delete_coincident`, `__init__.py:146-150`): on a selected chain joint (a point joined to another), from the context list; the ends come apart as hollow dots. p2c2 step 6. **FUSION-REFERENCE §12, §14.9**.
- **Normal / Construction** (X, `sketch.toggle_construction`, lines 153-157): makes the selected geometry construction (dashed, bounds no profile) or normal again; with nothing selected flips the Linetype for new geometry (a Confirm row, p2c2 step 7). `tests/ui/sketch/test_sketch_chunk2_profiles.py`, `test_sketch_chunk2_commands.py`. **FUSION-REFERENCE §2.4**.
- **Change Parameters** (`parameters.change`, lines 321-328; the table is in [02-ui-map.md](02-ui-map.md), section 6.3): user parameters added by name and expression, model parameters (every dimension) edited and renamed from the table with every expression following, deletion refused while an expression uses the name. `tests/ui/sketch/test_sketch_chunk3_parameters.py`, `test_sketch_chunk4_parameters.py`, `tests/unit/sketch/test_parameter_rename.py`; p2c3 steps 4 and 5, p2c4 step 15. **FUSION-REFERENCE §10.5**.
- **Sketch Palette** (`view.sketch_palette`, lines 160-180): the View menu's backup for a minimized palette (departure 36 as changed). p2c4 step 16 (Confirm). **BUILT** (JJ CAD addition).
- **Show Dimensions** (`sketch.show_dimensions`, lines 331-333): the Browser's right-click entry on a finished sketch (reference §1, the row added 2026-10-22; session 4f fix 3). `tests/ui/sketch/test_sketch_chunk3_dimensions.py`. **FUSION-REFERENCE §1**.
- The eight **palette check boxes** and the two preferences are options, not commands: `register_palette_option` (part A, and [02-ui-map.md](02-ui-map.md) section 6.2). `tests/ui/sketch/test_sketch_chunk2_palette.py`; p2c2 step 9.

## 13. Every sketch command (generated)

<!-- kb:generated start:commands/sketch -->
#### Change Parameters (`parameters.change`)

- Category Modify; owner `sketch`; callback `change_parameters` (`jjcad/plugins/sketch/__init__.py:327`).
- Reached from: Sketch > Modify: a button; Solid > Modify: a button.
- Not repeated by Repeat Last.
- Tooltip: User and model parameters in a table: add, rename, edit expressions and comments
- Fusion equivalent: Modify > Change Parameters (§10.5); Favorites, search, sort and CSV are backlog P12
- Label: **FUSION-REFERENCE §10.5**

#### Accept (`sketch.accept`)

- Category Sketch; owner `sketch`; callback `accept` (`jjcad/plugins/sketch/__init__.py:146`).
- Reached from: key Return.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `in_sketch` says so.
- Fusion equivalent: Enter commits the value and finishes the tool (§11)
- Label: **FUSION-REFERENCE §11**

#### 3-Point Arc (`sketch.arc`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; Sketch > Create: the 3-Point Arc button's menu; command line alias `A`.
- Tooltip: Draw an arc from its two ends and a point on it
- Sketch tool `arc.3point`: handler `ThreePointArcTool` (`jjcad/plugins/sketch/arc_tools.py:65`), repeats until Esc or Enter; value boxes: Chord length (mm, distance).
- Feature Options group `arc`.
- Fusion equivalent: 3-Point Arc (§5.4; live bulge U15)
- Label: **FUSION-REFERENCE §5.4**

#### Center Point Arc (`sketch.arc.center`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the 3-Point Arc button's menu.
- Tooltip: Draw an arc from its centre and first end; the sweep follows the cursor
- Sketch tool `arc.center`: handler `CenterPointArcTool` (`jjcad/plugins/sketch/arc_tools.py:217`), repeats until Esc or Enter; value boxes: Angle (deg, sweep).
- Feature Options group `arc`.
- Fusion equivalent: Center Point Arc (§5.4; the sweep follows the cursor U15)
- Label: **FUSION-REFERENCE §5.4**

#### Tangent Arc (`sketch.arc.tangent`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the 3-Point Arc button's menu.
- Tooltip: Draw an arc leaving the end of a line or an arc along it
- Sketch tool `arc.tangent`: handler `TangentArcTool` (`jjcad/plugins/sketch/arc_tools.py:379`), repeats until Esc or Enter; value boxes: Radius (mm, radius).
- Feature Options group `arc`.
- Fusion equivalent: Tangent Arc (§5.4)
- Label: **FUSION-REFERENCE §5.4**

#### Break (`sketch.break`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Modify: a button; command line alias `BR`.
- Tooltip: Split a curve where other curves cross it; Shift-click to add more curves
- Sketch tool `break`: handler `BreakTool` (`jjcad/plugins/sketch/modify_tools.py:385`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Break (§6.4): at the crossings with curves as drawn, Shift-click for several, broken by the next click or Enter (U47); a broken circle's arcs (U44)
- Label: **FUSION-REFERENCE §6.4**

#### Cancel (`sketch.cancel_tool`)

- Category Sketch; owner `sketch`; callback `cancel_tool` (`jjcad/plugins/sketch/__init__.py:138`).
- Reached from: marking menu W (left) wedge, a sketch tool running.
- Not repeated by Repeat Last; available when `tool_running` says so.
- Tooltip: Stop the running tool and drop the entity in progress
- Fusion equivalent: the W wedge reads Cancel while a command runs (§12)
- Label: **FUSION-REFERENCE §12**

#### Center Diameter Circle (`sketch.circle`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; Sketch > Create: the Center Diameter Circle button's menu; command line alias `C`; key C.
- Tooltip: Draw a circle from its centre and a point on it
- Sketch tool `circle`: handler `CircleTool` (`jjcad/plugins/sketch/tools.py:1038`), repeats until Esc or Enter; value boxes: Diameter (mm, diameter).
- Feature Options group `circle`.
- Fusion equivalent: Center Diameter Circle, C (§5.3)
- Label: **FUSION-REFERENCE §5.3**

#### 2-Point Circle (`sketch.circle.2point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Center Diameter Circle button's menu.
- Tooltip: Draw a circle from the two ends of a diameter
- Sketch tool `circle.2point`: handler `TwoPointCircleTool` (`jjcad/plugins/sketch/shape_tools.py:582`), repeats until Esc or Enter; value boxes: Diameter (mm, diameter).
- Feature Options group `circle`.
- Fusion equivalent: 2-Point Circle (§5.3)
- Label: **FUSION-REFERENCE §5.3**

#### 2-Tangent Circle (`sketch.circle.2tangent`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Center Diameter Circle button's menu.
- Tooltip: Pick two lines, then a point or a radius: a circle touching both
- Sketch tool `circle.2tangent`: handler `TwoTangentCircleTool` (`jjcad/plugins/sketch/shape_tools.py:719`), repeats until Esc or Enter; value boxes: Radius (mm, radius).
- Feature Options group `circle`.
- Fusion equivalent: 2-Tangent Circle (§5.3); JJ CAD takes lines only (plan departure 13; backlog P4)
- Label: **FUSION-REFERENCE §5.3 (lines only: UNCONFIRMED)**

#### 3-Point Circle (`sketch.circle.3point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Center Diameter Circle button's menu.
- Tooltip: Draw a circle through three points
- Sketch tool `circle.3point`: handler `ThreePointCircleTool` (`jjcad/plugins/sketch/shape_tools.py:619`), repeats until Esc or Enter; value boxes: none.
- Feature Options group `circle`.
- Fusion equivalent: 3-Point Circle (§5.3)
- Label: **FUSION-REFERENCE §5.3**

#### 3-Tangent Circle (`sketch.circle.3tangent`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Center Diameter Circle button's menu.
- Tooltip: Pick three lines: the circle touching all three nearest the picks
- Sketch tool `circle.3tangent`: handler `ThreeTangentCircleTool` (`jjcad/plugins/sketch/shape_tools.py:766`), repeats until Esc or Enter; value boxes: none.
- Feature Options group `circle`.
- Fusion equivalent: 3-Tangent Circle (§5.3); JJ CAD takes the circle nearest the picks (plan departure 14)
- Label: **FUSION-REFERENCE §5.3**

#### Coincident (`sketch.constraint.coincident`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Join two points, or put a point on a curve
- Sketch tool `constraint.coincident`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Coincident (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Collinear (`sketch.constraint.collinear`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Put two lines in one line
- Sketch tool `constraint.collinear`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Collinear (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Concentric (`sketch.constraint.concentric`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Give two circles or arcs one centre
- Sketch tool `constraint.concentric`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Concentric (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Curvature (`sketch.constraint.curvature`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make a spline's end continue a line or an arc smoothly (curvature, G2); they must meet end to end
- Sketch tool `constraint.curvature`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Curvature, G2 (§9.2): spline to line and spline to arc only, spline to spline is backlog P2 (plan departure 19)
- Label: **FUSION-REFERENCE §9.2 (spline to spline: PLANNED, backlog P2)**

#### Equal (`sketch.constraint.equal`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Give the second entity the first one's length or radius
- Sketch tool `constraint.equal`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Equal, the first pick's size (§9.2, §14.11)
- Label: **FUSION-REFERENCE §9.2**

#### Fix/UnFix (`sketch.constraint.fix`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Pin a point or a curve where it is; the same tool on fixed geometry unpins it
- Sketch tool `constraint.fix`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Fix / UnFix (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Horizontal/Vertical (`sketch.constraint.horizontal_vertical`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make a line, or two points, horizontal or vertical, whichever is nearer
- Sketch tool `constraint.horizontal_vertical`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Horizontal/Vertical, one tool, the nearer axis (§9.2, §14.10)
- Label: **FUSION-REFERENCE §9.2**

#### Midpoint (`sketch.constraint.midpoint`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Put a point at the middle of a line
- Sketch tool `constraint.midpoint`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Midpoint (§9.2); lines only today, arcs are backlog P5
- Label: **FUSION-REFERENCE §9.2 (arcs: PLANNED, backlog P5)**

#### Parallel (`sketch.constraint.parallel`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make two lines parallel
- Sketch tool `constraint.parallel`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Parallel (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Perpendicular (`sketch.constraint.perpendicular`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make two lines perpendicular
- Sketch tool `constraint.perpendicular`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Perpendicular (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Symmetry (`sketch.constraint.symmetric`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Mirror two entities about a line or a point: pick both, then the axis
- Sketch tool `constraint.symmetric`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Symmetric (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Tangent (`sketch.constraint.tangent`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when`.
- Available when `in_sketch` says so.
- Tooltip: Make a curve tangent to a line or another curve
- Sketch tool `constraint.tangent`: handler `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:123`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Tangent (§9.2)
- Label: **FUSION-REFERENCE §9.2**

#### Create Sketch (`sketch.create`)

- Category Sketch; owner `sketch`; callback `create_sketch` (`jjcad/plugins/sketch/__init__.py:100`).
- Reached from: Solid > Create: a button.
- Tooltip: Start a sketch on an origin plane or a flat face
- Fusion equivalent: Create Sketch: Solid tab, first Create button; Fusion also has it on the S wedge outside a sketch, where JJ CAD keeps Delete (§1, §12; plan 1.2)
- Label: **FUSION-REFERENCE §1**

#### Delete Coincident (`sketch.delete_coincident`)

- Category Sketch; owner `sketch`; callback `delete_coincident` (`jjcad/plugins/sketch/__init__.py:152`).
- Reached from: marking menu context list, a sketch open, no tool running when `_has_joint_selected`; marking menu context list, a sketch tool running when `_has_joint_selected`.
- Not repeated by Repeat Last; available when `can_delete_coincident` says so.
- Tooltip: Take a chain joint apart
- Fusion equivalent: Delete Coincident on a point's right-click (§12; §6.8 and §14.9)
- Label: **FUSION-REFERENCE §12**

#### Sketch Dimension (`sketch.dimension`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; command line alias `D`; key D.
- Tooltip: Dimension a line, two points, two lines, a circle or an arc; the cursor zone picks the type
- Sketch tool `dimension`: handler `DimensionTool` (`jjcad/plugins/sketch/dimension_tool.py:89`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Sketch Dimension, D (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Pick Circle/Arc Center/Tangent (`sketch.dimension.center_tangent`)

- Category Sketch; owner `sketch`; callback `dimension_center_tangent` (`jjcad/plugins/sketch/__init__.py:239`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`_center_tangent_label`).
- Fusion equivalent: right-click Pick Circle/Arc Tangent or Center before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Diameter to centreline (`sketch.dimension.diametral`)

- Category Sketch; owner `sketch`; callback `dimension_diametral` (`jjcad/plugins/sketch/__init__.py:257`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`_diametral_label`).
- Fusion equivalent: right-click Diameter to centreline before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Driven/Driving (`sketch.dimension.driven`)

- Category Sketch; owner `sketch`; callback `dimension_driven` (`jjcad/plugins/sketch/__init__.py:229`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`_driven_label`).
- Fusion equivalent: right-click Driven / Driving before the placement click (§10.1, §10.3)
- Label: **FUSION-REFERENCE §10.1**

#### Aligned (`sketch.dimension.lock_aligned`)

- Category Sketch; owner `sketch`; callback `_lock.<locals>.run` (`jjcad/plugins/sketch/__init__.py:250`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: right-click Aligned before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Horizontal (`sketch.dimension.lock_horizontal`)

- Category Sketch; owner `sketch`; callback `_lock.<locals>.run` (`jjcad/plugins/sketch/__init__.py:250`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: right-click Horizontal before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Vertical (`sketch.dimension.lock_vertical`)

- Category Sketch; owner `sketch`; callback `_lock.<locals>.run` (`jjcad/plugins/sketch/__init__.py:250`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: right-click Vertical before the placement click (§10.1)
- Label: **FUSION-REFERENCE §10.1**

#### Radius/Diameter (`sketch.dimension.radius_diameter`)

- Category Sketch; owner `sketch`; callback `dimension_radius_diameter` (`jjcad/plugins/sketch/__init__.py:220`).
- Reached from: marking menu context list, a sketch tool running when `_offers.<locals>.when`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`_radius_diameter_label`).
- Fusion equivalent: right-click Radius / Diameter before the placement click (§10.1, §14.12)
- Label: **FUSION-REFERENCE §10.1**

#### Edit Sketch (`sketch.edit`)

- Category Sketch; owner `sketch`; callback `edit_sketch` (`jjcad/plugins/sketch/__init__.py:110`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Not repeated by Repeat Last; available when `can_edit_sketch` says so.
- Tooltip: Edit the selected sketch
- Fusion equivalent: Edit Sketch from the Browser's or the timeline's right-click (§1); double-click on the timeline icon is U2
- Label: **FUSION-REFERENCE §1 (double-click: UNCONFIRMED U2)**

#### Ellipse (`sketch.ellipse`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; command line alias `EL`.
- Tooltip: Draw an ellipse from its centre, an axis end and a point on it
- Sketch tool `ellipse`: handler `EllipseTool` (`jjcad/plugins/sketch/ellipse_tools.py:62`), repeats until Esc or Enter; value boxes: stage 1: Major (mm, distance), Angle (deg, angle); stage 2: Minor (mm, distance).
- Fusion equivalent: Ellipse (§5.6); JJ CAD adds construction half-axis lines (plan departure 6)
- Label: **FUSION-REFERENCE §5.6**

#### Extend (`sketch.extend`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Modify: a button; command line alias `EX`.
- Tooltip: Lengthen a line or an arc from the end nearest the cursor to the next curve; click again to go on
- Sketch tool `extend`: handler `ExtendTool` (`jjcad/plugins/sketch/modify_tools.py:337`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Extend (§6.3): to another curve as drawn or a line's extension (U43), chaining on a second click (U20), an end joined point-to-point or on a fixed curve refused, a point-on-curve hold replaced (U45, chunk 5 decision 11)
- Label: **FUSION-REFERENCE §6.3**

#### Fillet (`sketch.fillet`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Modify: a button; command line alias `F`.
- Tooltip: Round the corner between two curves: click both, type the radius or drag its handle, Enter; the radius carries to the next pair
- Sketch tool `fillet`: handler `FilletTool` (`jjcad/plugins/sketch/modify_tools.py:92`), repeats until Esc or Enter; value boxes: Radius (mm, radius).
- Fusion equivalent: Modify > Fillet (§6.1, §14.2): two curves, the Radius box or the radius handle, Enter; the radius carries to the next pair (U35); parallel lines and a corner point refused (U19); a dimension on a filleted line kept (chunk 5 decision 4; plan departure 44)
- Label: **FUSION-REFERENCE §6.1**

#### Finish Sketch (`sketch.finish`)

- Category Sketch; owner `sketch`; callback `finish_sketch` (`jjcad/plugins/sketch/__init__.py:104`).
- Reached from: marking menu S (bottom) wedge, a sketch open, no tool running; marking menu S (bottom) wedge, a sketch tool running; the Sketch tab's right end (the finish button, accent colour).
- Not repeated by Repeat Last; available when `in_sketch` says so.
- Tooltip: Leave the sketch and keep it
- Fusion equivalent: Finish Sketch at the right end of the Sketch tab in the accent colour; the S wedge while a sketch is open (§1, §12; plan 1.2)
- Label: **FUSION-REFERENCE §1**

#### Line (`sketch.line`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; command line alias `L`; key L.
- Tooltip: Draw lines; click points, press-drag for a tangent arc
- Sketch tool `line`: handler `LineTool` (`jjcad/plugins/sketch/tools.py:607`), repeats until Esc or Enter; value boxes: Length (mm, distance), Angle (deg, angle).
- Fusion equivalent: Line, L (§5.1)
- Label: **FUSION-REFERENCE §5.1**

#### Look At (`sketch.look_at`)

- Category Sketch; owner `sketch`; callback `look_at` (`jjcad/plugins/sketch/__init__.py:189`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Not repeated by Repeat Last; available when `in_sketch` says so.
- Tooltip: Turn the camera to face the sketch plane
- Fusion equivalent: Look At in the Sketch Palette: the camera faces the sketch plane (§2.1)
- Label: **FUSION-REFERENCE §2.1**

#### Mirror (`sketch.mirror`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; command line alias `MI`.
- Tooltip: Copy curves mirrored about a straight line, each copy tied to its original by a Symmetry constraint
- Sketch tool `mirror`: handler `MirrorTool` (`jjcad/plugins/sketch/mirror_tools.py:39`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Create > Mirror (§7, §14.13): Objects, a straight Mirror Line (normal or construction; a curve refused), OK; each copy tied to its original by a Symmetry constraint with its badges, a spline by its points and handles, a text with Flip H (U37); deleting a copy removes its own Symmetry (U36); the dialog's layout is plan departure 42
- Label: **FUSION-REFERENCE §7**

#### Mirror (`sketch.mirror.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/mirror_tools.py:271`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Mirror dialog in the Command panel (§7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §7**

#### Move/Copy (`sketch.move`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Modify: a button; command line alias `M`; key M.
- Tooltip: Move or copy the selected entities: translate, rotate about a pivot, point to point or to a position; drag the arrows or the ring, or type the values
- Sketch tool `move`: handler `MoveTool` (`jjcad/plugins/sketch/move_tools.py:54`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Move/Copy (§6.7, §14.14): Move Object, Move Type (Free Move, Translate, Rotate, Point to Point, Point to Position), Set Pivot (any point, the sketch origin included), X Distance, Y Distance and Angle typed or dragged by the manipulator's arrows and ring, Create Copy, OK; Translate honours the constraints and slides when they hold it short, Rotate and a Free Move with a turn drop the links to the rest that forbid it and name them (U40, U65), a Fix among the selection goes with it (U64); the dialog's layout is plan departure 42
- Label: **FUSION-REFERENCE §6.7**

#### Move/Copy (`sketch.move.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/move_tools.py:439`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Move/Copy dialog in the Command panel (§6.7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §6.7**

#### Offset (`sketch.offset`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Modify: a button; command line alias `O`; key O.
- Tooltip: Copy a chain of curves a distance to one side: click a curve, type the distance or drag its handle, OK
- Sketch tool `offset`: handler `OffsetTool` (`jjcad/plugins/sketch/offset_tools.py:36`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Offset, O (§6.5, §14.13): the chain selected whole, One Side / Two Sides / Symmetric, the distance typed or dragged, the cursor's side and Flip, OK; the copies, the offset link's badge and the offset dimension; delete the badge to detach, the dimension to free the distance (U21, U36, U41); the dialog's layout is plan departure 42
- Label: **FUSION-REFERENCE §6.5**

#### Add Offset Dimension (`sketch.offset.add_dimension`)

- Category Sketch; owner `sketch`; callback `add_offset_dimension` (`jjcad/plugins/sketch/offset_tools.py:427`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_offset_badge`; marking menu context list, a sketch tool running when `has_offset_badge`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `has_offset_badge` says so.
- Tooltip: Put a deleted offset dimension back on the selected offset badge
- Fusion equivalent: Right-click an offset badge > Add Offset Dimension (§6.5): the deleted offset dimension put back
- Label: **FUSION-REFERENCE §6.5**

#### Offset (`sketch.offset.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/offset_tools.py:408`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Offset dialog in the Command panel (§6.5; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §6.5**

#### OK (`sketch.ok_tool`)

- Category Sketch; owner `sketch`; callback `ok_tool` (`jjcad/plugins/sketch/__init__.py:142`).
- Reached from: marking menu E (right) wedge, a sketch tool running.
- Not repeated by Repeat Last; available when `tool_running` says so.
- Tooltip: End the running tool
- Fusion equivalent: the E wedge reads OK while a command runs (§12)
- Label: **FUSION-REFERENCE §12**

#### Circular Pattern (`sketch.pattern.circular`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; command line alias `ARP`.
- Tooltip: Copy objects round a centre point, each copy tied to the original by a pattern constraint
- Sketch tool `pattern.circular`: handler `CircularPatternTool` (`jjcad/plugins/sketch/pattern_tools.py:300`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Create > Circular Pattern (§7, §14.13): Objects, Center Point (any point, the sketch origin included), Angular Spacing Full / Angle / Symmetric, Quantity, Total Angle, a check box at each copy (U38), OK; the copies tied to the seed by one pattern constraint with its badge at the centre (U55 to U57, U60, U61, U63); double-click the badge to edit; the dialog's layout is plan departure 42, the cap plan departure 43
- Label: **FUSION-REFERENCE §7**

#### Circular Pattern (`sketch.pattern.circular.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/pattern_tools.py:516`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Circular Pattern dialog in the Command panel (§7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §7**

#### Rectangular Pattern (`sketch.pattern.rectangular`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; command line alias `AR`.
- Tooltip: Copy objects along one or two directions, each copy tied to the original by a pattern constraint
- Sketch tool `pattern.rectangular`: handler `RectangularPatternTool` (`jjcad/plugins/sketch/pattern_tools.py:293`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Create > Rectangular Pattern (§7, §14.13): Objects, Direction 1 and 2 (the sketch axes or a picked line, Direction 2 perpendicular to a picked Direction 1), Distance Type Extent or Spacing, per direction Quantity, Distance and One Direction or Symmetric, a check box at each copy (U38), OK; the copies tied to the seed by one pattern constraint with its badge beside the seed (U55 to U57, U60, U62, U63); double-click the badge to edit; the dialog's layout is plan departure 42, the cap plan departure 43
- Label: **FUSION-REFERENCE §7**

#### Rectangular Pattern (`sketch.pattern.rectangular.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/pattern_tools.py:516`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Rectangular Pattern dialog in the Command panel (§7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §7**

#### Point (`sketch.point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; command line alias `PO`.
- Tooltip: Place sketch points; each click places one, Esc ends
- Sketch tool `point`: handler `PointTool` (`jjcad/plugins/sketch/shape_tools.py:788`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Point (§5.10; Esc exits U16)
- Label: **FUSION-REFERENCE §5.10**

#### Circumscribed Polygon (`sketch.polygon`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; Sketch > Create: the Circumscribed Polygon button's menu; command line alias `POL`.
- Tooltip: Draw a regular polygon from its centre; the radius reaches the middle of a side
- Sketch tool `polygon.circumscribed`: handler `CircumscribedPolygonTool` (`jjcad/plugins/sketch/polygon_tools.py:158`), repeats until Esc or Enter; value boxes: stage 1: Radius (mm, distance), Sides (count, no dimension).
- Feature Options group `polygon`.
- Fusion equivalent: Circumscribed Polygon (§5.5; one composite constraint U14; plan departures 7 and 20)
- Label: **FUSION-REFERENCE §5.5**

#### Edge Polygon (`sketch.polygon.edge`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Circumscribed Polygon button's menu.
- Tooltip: Draw a regular polygon from one side's two ends, then the side it goes
- Sketch tool `polygon.edge`: handler `EdgePolygonTool` (`jjcad/plugins/sketch/polygon_tools.py:169`), repeats until Esc or Enter; value boxes: stage 1: Length (mm, distance), Angle (deg, angle); stage 2: Sides (count, no dimension).
- Feature Options group `polygon`.
- Fusion equivalent: Edge Polygon (§5.5)
- Label: **FUSION-REFERENCE §5.5**

#### Inscribed Polygon (`sketch.polygon.inscribed`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Circumscribed Polygon button's menu.
- Tooltip: Draw a regular polygon from its centre; the radius reaches a corner
- Sketch tool `polygon.inscribed`: handler `InscribedPolygonTool` (`jjcad/plugins/sketch/polygon_tools.py:163`), repeats until Esc or Enter; value boxes: stage 1: Radius (mm, distance), Sides (count, no dimension).
- Feature Options group `polygon`.
- Fusion equivalent: Inscribed Polygon (§5.5)
- Label: **FUSION-REFERENCE §5.5**

#### 2-Point Rectangle (`sketch.rectangle`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; Sketch > Create: the 2-Point Rectangle button's menu; command line alias `REC`; key R.
- Tooltip: Draw a rectangle from two corners
- Sketch tool `rectangle`: handler `RectangleTool` (`jjcad/plugins/sketch/tools.py:906`), repeats until Esc or Enter; value boxes: Width (mm, distance), Height (mm, distance).
- Feature Options group `rectangle`.
- Fusion equivalent: 2-Point Rectangle, R (§5.2; its constraint set U13)
- Label: **FUSION-REFERENCE §5.2**

#### 3-Point Rectangle (`sketch.rectangle.3point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the 2-Point Rectangle button's menu.
- Tooltip: Draw a rectangle from a corner, the next corner (its turn) and its height
- Sketch tool `rectangle.3point`: handler `ThreePointRectangleTool` (`jjcad/plugins/sketch/shape_tools.py:152`), repeats until Esc or Enter; value boxes: Distance 1 (mm, distance); then Distance 2 (mm, distance).
- Feature Options group `rectangle`.
- Fusion equivalent: 3-Point Rectangle (§5.2; constraint set U13)
- Label: **FUSION-REFERENCE §5.2**

#### Center Rectangle (`sketch.rectangle.center`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the 2-Point Rectangle button's menu.
- Tooltip: Draw a rectangle from its centre and a corner, with construction diagonals and a centre point
- Sketch tool `rectangle.center`: handler `CenterRectangleTool` (`jjcad/plugins/sketch/shape_tools.py:347`), repeats until Esc or Enter; value boxes: Width (mm, distance), Height (mm, distance).
- Feature Options group `rectangle`.
- Fusion equivalent: Center Rectangle (§5.2; no symmetric constraint U13)
- Label: **FUSION-REFERENCE §5.2**

#### Scale (`sketch.scale`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Modify: a button; command line alias `SC`.
- Tooltip: Scale the selected entities about a point by a factor; plain-number dimensions among them follow
- Sketch tool `scale`: handler `ScaleTool` (`jjcad/plugins/sketch/scale_tools.py:34`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Scale (§6.6): Entities, Point (any point, the sketch origin included), Scale Factor typed or dragged by the grip, OK; the constraints among the selection kept, plain-number dimensions among them rescaled, an expression-driven one refused by name, the links to the rest the solve cannot keep dropped and named (U21, U39); the dialog's layout is plan departure 42
- Label: **FUSION-REFERENCE §6.6**

#### Scale (`sketch.scale.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/scale_tools.py:265`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: The Scale dialog in the Command panel (§6.6; plan departure 42: the Text dialog's layout, OK and Cancel always in view)
- Label: **FUSION-REFERENCE §6.6**

#### Show Dimensions (`sketch.show_dimensions`)

- Category Sketch; owner `sketch`; callback `show_dimensions` (`jjcad/plugins/sketch/__init__.py:337`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Show a sketch's dimensions outside the sketch (the Browser's right-click entry)
- Fusion equivalent: the Browser's right-click Show Dimensions on a finished sketch (§1, the row added 2026-10-22)
- Label: **FUSION-REFERENCE §1**

#### Center to Center Slot (`sketch.slot`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; Sketch > Create: the Center to Center Slot button's menu; command line alias `SLOT`.
- Tooltip: Draw a slot from its two arc centres, then its width
- Sketch tool `slot.center_to_center`: handler `CenterToCenterSlotTool` (`jjcad/plugins/sketch/slot_tools.py:216`), repeats until Esc or Enter; value boxes: set in `__init__` (`jjcad/plugins/sketch/slot_tools.py:124`): stage 1 Distance (mm, distance) and Angle, stage 2 Width.
- Feature Options group `slot`.
- Fusion equivalent: Center to Center Slot (§5.7)
- Label: **FUSION-REFERENCE §5.7**

#### 3-Point Arc Slot (`sketch.slot.3point_arc`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Center to Center Slot button's menu.
- Tooltip: Draw a curved slot from its two end centres and a point on its arc, then its width
- Sketch tool `slot.3point_arc`: handler `ThreePointArcSlotTool` (`jjcad/plugins/sketch/slot_tools.py:348`), repeats until Esc or Enter; value boxes: stage 1: Distance (mm, distance); stage 3: Width (mm, distance).
- Feature Options group `slot`.
- Fusion equivalent: 3-Point Arc Slot (§5.7; one badge on the path arc, plan departure 21)
- Label: **FUSION-REFERENCE §5.7**

#### Center Point Slot (`sketch.slot.center_point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Center to Center Slot button's menu.
- Tooltip: Draw a slot from its centre and one arc centre, then its width
- Sketch tool `slot.center_point`: handler `CenterPointSlotTool` (`jjcad/plugins/sketch/slot_tools.py:251`), repeats until Esc or Enter; value boxes: set in `__init__` (`jjcad/plugins/sketch/slot_tools.py:124`): stage 1 Half-length (mm, distance) and Angle, stage 2 Width.
- Feature Options group `slot`.
- Fusion equivalent: Center Point Slot (§5.7)
- Label: **FUSION-REFERENCE §5.7**

#### Center Point Arc Slot (`sketch.slot.center_point_arc`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Center to Center Slot button's menu.
- Tooltip: Draw a curved slot from its arc centre and two end centres, then its width
- Sketch tool `slot.center_point_arc`: handler `CenterPointArcSlotTool` (`jjcad/plugins/sketch/slot_tools.py:404`), repeats until Esc or Enter; value boxes: stage 1: Radius (mm, radius); stage 2: Angle (deg, sweep); stage 3: Width (mm, distance).
- Feature Options group `slot`.
- Fusion equivalent: Center Point Arc Slot (§5.7; plan departure 21)
- Label: **FUSION-REFERENCE §5.7**

#### Overall Slot (`sketch.slot.overall`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: the Center to Center Slot button's menu.
- Tooltip: Draw a slot from its two outer ends, then its width
- Sketch tool `slot.overall`: handler `OverallSlotTool` (`jjcad/plugins/sketch/slot_tools.py:224`), repeats until Esc or Enter; value boxes: set in `__init__` (`jjcad/plugins/sketch/slot_tools.py:124`): stage 1 Overall length (mm, distance) and Angle, stage 2 Width.
- Feature Options group `slot`.
- Fusion equivalent: Overall Slot (§5.7)
- Label: **FUSION-REFERENCE §5.7**

#### Fit Point Spline (`sketch.spline`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; command line alias `SPL`.
- Tooltip: Draw a spline through points; click its start to close it or the green check to finish, Enter ends
- Sketch tool `spline`: handler `SplineTool` (`jjcad/plugins/sketch/spline_tools.py:33`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Fit Point Spline (§5.8; Esc drops it, U16 confirmed 2026-10-20)
- Label: **FUSION-REFERENCE §5.8**

#### Toggle Curvature Display (`sketch.spline.comb`)

- Category Sketch; owner `sketch`; callback `toggle_comb` (`jjcad/plugins/sketch/spline_tools.py:280`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_one_spline`; marking menu context list, a sketch tool running when `has_one_spline`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: Toggle Curvature Display (§5.8); fixed comb density and scale (plan departure 29; backlog P3)
- Label: **FUSION-REFERENCE §5.8**

#### Activate Curvature Handle (`sketch.spline.curvature_handle`)

- Category Sketch; owner `sketch`; callback `curvature_handle` (`jjcad/plugins/sketch/spline_tools.py:302`).
- Reached from: marking menu context list, a sketch open, no tool running when `on_handle`; marking menu context list, a sketch tool running when `on_handle`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`curvature_handle_label`).
- Fusion equivalent: Activate / Deactivate Curvature Handle (§5.8; plan departure 26)
- Label: **FUSION-REFERENCE §5.8**

#### Insert Fit Point (`sketch.spline.insert_fit_point`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_one_spline`; marking menu context list, a sketch tool running when `has_one_spline`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `has_one_spline` says so.
- Sketch tool `spline_insert`: handler `InsertFitPointTool` (`jjcad/plugins/sketch/spline_tools.py:214`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Insert Fit Point on a spline's right-click (§5.8; plan departure 28)
- Label: **FUSION-REFERENCE §5.8**

#### Close Spline (`sketch.spline.open_close`)

- Category Sketch; owner `sketch`; callback `open_close_spline` (`jjcad/plugins/sketch/spline_tools.py:267`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_one_spline`; marking menu context list, a sketch tool running when `has_one_spline`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; label changes with the state (`open_close_label`).
- Fusion equivalent: Close Spline / Open Spline on a spline's right-click (§5.8; plan departure 27)
- Label: **FUSION-REFERENCE §5.8**

#### Text (`sketch.text`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Create: a button; command line alias `T`.
- Tooltip: Place text: click two opposite corners of its frame, then type it in the dialog
- Sketch tool `text`: handler `TextTool` (`jjcad/plugins/sketch/text_tools.py:63`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Text, T (§5.11; literal string and height parameter, plan departures 9 and 32)
- Label: **FUSION-REFERENCE §5.11**

#### Text (`sketch.text.dialog`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/text_tools.py:352`).
- Reached from: a command dialog in the Command panel (right dock).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: the Text dialog (§5.11, SKT-REF-TEXT-DIALOG); JJ CAD shows it in the Command panel (plan departure 32)
- Label: **FUSION-REFERENCE §5.11**

#### Edit Text (`sketch.text.edit`)

- Category Sketch; owner `sketch`; callback `open_dialog` (`jjcad/plugins/sketch/text_tools.py:352`).
- Reached from: a command dialog in the Command panel (right dock); marking menu context list, a sketch open, no tool running when `has_one_text`; marking menu context list, a sketch tool running when `has_one_text`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `has_one_text` says so.
- Fusion equivalent: Edit Text by double-click or right-click (§5.11 as changed 2026-10-21; plan departure 32(h))
- Label: **FUSION-REFERENCE §5.11**

#### Explode Text (`sketch.text.explode`)

- Category Sketch; owner `sketch`; callback `explode` (`jjcad/plugins/sketch/text_tools.py:356`).
- Reached from: marking menu context list, a sketch open, no tool running when `has_one_text`; marking menu context list, a sketch tool running when `has_one_text`.
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last; available when `has_one_text` says so.
- Fusion equivalent: Explode Text (§5.11); fixed lines and B-splines joined end to end (plan departure 10; backlog P18 built)
- Label: **FUSION-REFERENCE §5.11**

#### Normal / Construction (`sketch.toggle_construction`)

- Category Sketch; owner `sketch`; callback `toggle_construction` (`jjcad/plugins/sketch/__init__.py:159`).
- Reached from: key X; marking menu context list, a sketch open, no tool running when `_has_entity_selected`; marking menu context list, a sketch tool running when `_has_entity_selected`.
- Not repeated by Repeat Last; available when `in_sketch` says so.
- Tooltip: Make the selected geometry construction (dashed, bounds no profile) or normal again; with nothing selected, flip the linetype for new geometry
- Fusion equivalent: Normal / Construction, X (§2.4, §11)
- Label: **FUSION-REFERENCE §2.4, §11**

#### Toggle Driven (`sketch.toggle_driven`)

- Category Sketch; owner `sketch`; callback `toggle_driven` (`jjcad/plugins/sketch/__init__.py:275`).
- Reached from: marking menu context list, a sketch open, no tool running when `_has_dimension_selected`; marking menu context list, a sketch tool running when `_has_dimension_selected`.
- Not repeated by Repeat Last; available when `in_sketch` says so; label changes with the state (`_toggle_driven_label`).
- Tooltip: Make the selected dimension driven (reference only, in parentheses) or driving again
- Fusion equivalent: Toggle Driven / Toggle Driving on a dimension's right-click (§10.3, §12)
- Label: **FUSION-REFERENCE §10.3**

#### Trim (`sketch.trim`)

- Category Sketch; owner `sketch`; callback `_tool_command.<locals>.run` (`jjcad/plugins/sketch/__init__.py:127`).
- Reached from: Sketch > Modify: a button; command line alias `TR`; key T.
- Tooltip: Remove the piece of a curve up to the nearest curves crossing it; press-drag across several pieces
- Sketch tool `trim`: handler `TrimTool` (`jjcad/plugins/sketch/modify_tools.py:246`), repeats until Esc or Enter; value boxes: none.
- Fusion equivalent: Modify > Trim, T (§6.2, §14.15): the piece to the nearest curves as drawn (chunk 5 decision 7), the cut ends joined by a point-on-curve coincident with its badge (U42, U46), a press-drag stroke; the red highlight is plan departure 39
- Label: **FUSION-REFERENCE §6.2**

#### Sketch Palette (`view.sketch_palette`)

- Category View; owner `sketch`; callback `toggle_palette` (`jjcad/plugins/sketch/__init__.py:169`).
- Reached from: App bar (right) > View: the View button's menu.
- Not repeated by Repeat Last; available when `SketchPlugin.activate.<locals>.<lambda>` says so; a toggle; its tick reads `palette_open`.
- Tooltip: Open or minimize the Sketch Palette while a sketch is open
- Fusion equivalent: none: Fusion's palette is minimized and expanded from its title bar, which JJ CAD has too; the View menu entry is a JJ CAD backup (plan departure 36 as changed)
- Label: **BUILT (JJ CAD addition, departure 36)**
<!-- kb:generated end:commands/sketch -->
