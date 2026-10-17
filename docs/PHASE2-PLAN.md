# Phase 2 plan: the sketcher

Written 2026-10-17 on branch `phase-2-plan`, from `main` at `b658dd3` (Phases 0 and 1 complete, 307 tests). This is a plan only; no Phase 2 code exists yet. Dwayne approves or amends it, then chunk 1 starts in a new session.

Inputs read: `CLAUDE.md`, `STATUS.md`, the Phase 2 section of `ROADMAP.md`, the Phase 1 code (document model, undo stack, session, registry, viewer scene and widget, marking menu, command search, rubber band, shortcuts guard, hands-on probe and script). **`docs/research/fusion-sketcher-reference.md` does not exist in the repository**, so the Fusion behaviour this plan targets comes from my own knowledge of the Fusion 360 sketch environment; it is written out in section 1.1 so Dwayne can correct it (open question 1).

Solver candidates were installed and measured on this PC (section 2.2) before any choice was made, following the standing rule to measure a library before writing expectations.

---

## 1. Target behaviour

### 1.1 Fusion sketch environment as assumed here

| Area | Fusion 360 behaviour this plan copies |
|---|---|
| Entering | Create Sketch (Solid tab, Create panel) asks for a plane: one of the three origin planes (shown as translucent squares at the origin while picking) or a planar face of a body. The view turns to look at the plane square on. A contextual **Sketch** tab replaces the toolbar tabs with panels Create, Modify, Constraints, Inspect, Insert, Select, Finish Sketch. The Sketch Palette opens on the right. |
| Leaving | Finish Sketch (toolbar button, marking menu, or right-click). The camera stays where it is. The sketch stays visible in the 3D view and is listed under Sketches in the Browser; a lock icon marks a fully constrained sketch. |
| Drawing | Line (L) click-click chain, Enter or Esc ends the chain; 2-Point Rectangle (R); Center Diameter Circle (C); 3-Point Arc, Center Point Arc, Tangent Arc; Ellipse; Fit Point Spline; Polygon (circumscribed, inscribed, edge); Slot (center-to-center, overall, center point); Point; Text. Each tool stays active until Esc or another tool. |
| Inference while drawing | Horizontal and vertical lines are inferred when the cursor is near; endpoints snap to existing points (coincident), to curves (on-curve), to midpoints, centres and quadrants; tangent and perpendicular are inferred from the previous segment. Every inference adds the matching constraint. Holding Ctrl suppresses inference. |
| Colours | Under-constrained geometry blue, fully constrained black, construction geometry dashed, selected geometry highlighted, conflicting red (on Fusion's light canvas). Our dark theme needs its own set (open question 4). |
| Selection and drag | Left click selects an entity or point; a drag that starts on a point or entity moves it and the solver follows live; a drag that starts on empty canvas is a box selection (left-to-right inside, right-to-left crossing). |
| Constraints | Coincident, Collinear, Concentric, Midpoint, Fix/Unfix, Parallel, Perpendicular, Horizontal/Vertical, Tangent, Curvature, Equal, Symmetry. Applied by picking the tool then the entities. A constraint that would conflict is refused with a message; redundant ones are refused too ("this constraint is already satisfied"). |
| Dimensions | Sketch Dimension (D) is one smart tool: two points give aligned, horizontal or vertical distance by cursor position, a line gives its length, a circle or arc its diameter or radius, two lines their angle, a point and a line their distance. After placing, a text field opens on the dimension for the value or an expression (`20 mm`, `1/2 in`, `width/2`, `d1 + 3`). Double-click a dimension to edit it. A dimension that would over-constrain is offered as a driven (reference) dimension, shown in parentheses. |
| Parameters | Modify > Change Parameters: a table of user parameters (name, unit, expression, value) and model parameters (every dimension, `d1`, `d2`...). Dimensions can reference them by name. |
| Construction | X toggles construction on the selection or the active tool. Construction geometry is dashed and makes no profile. |
| Palette | Options: Look At, Sketch Grid, Snap, Slice, Show Profile, Show Points, Show Dimensions, Show Constraints, Show Projected Geometry, 3D Sketch. |
| Profiles | Closed loops are shaded faintly; those profiles are what Extrude picks in Phase 4. |
| Modify | Fillet (between two lines, adds an arc with tangent constraints), Trim (hover highlights the segment that would go, click removes it), Extend, Break, Offset (chain selection, distance, creates an editable offset dimension), Mirror (symmetry constraints about a line), Rectangular and Circular Pattern (count and spacing as dimensions), Scale, Move/Copy. |
| Undo | Every sketch action is one undo step while in the sketch; the timeline shows one Sketch marker. |
| Keys | L line, R rectangle, C circle, D dimension, X construction, P project (Phase 4), T trim, O offset, Esc cancel tool, Delete delete. |

### 1.2 ROADMAP Phase 2 scope versus that behaviour

Everything in the ROADMAP's Phase 2 feature list is in Fusion too, except these differences, none of which is a conflict I would resolve against the ROADMAP:

- **Degrees-of-freedom display.** Fusion shows only the lock icon and the colour change. The ROADMAP asks for a DOF display, so the plan adds a count ("3 degrees of freedom", "Fully constrained", "Over-constrained: 2 conflicting") in the status bar and in the Browser tooltip, on top of Fusion's colours and lock.
- **AutoCAD-style command line.** Not a Fusion feature. The ROADMAP marks it optional; the plan puts it in chunk 4 as a hidden-by-default strip toggled from the View menu (open question 7).
- **Fusion features not in the ROADMAP** and therefore not in Phase 2: Project/Include (needs bodies and construction geometry worth projecting; Phase 4), Slice, 3D Sketch, Conic Curve, Control Point Spline, Curvature constraint, Collinear (cheap, added anyway in chunk 2), Break, Scale, Move/Copy (chunk 5 has Mirror and Pattern; Move/Copy by drag is chunk 2).
- **DXF round trip within 0.000001 mm** holds because DXF stores binary doubles as decimal text with 16 significant digits. SVG stores whatever precision we write; the plan writes 6 decimals and tests the SVG round trip at 0.001 mm instead (open question 8).

---

## 2. Architecture

### 2.1 Sketch document model (`core`, no Qt)

A sketch is one feature in the history, `SketchFeature` (`type_name = "Sketch"`), whose params hold the whole sketch so the file format, undo and regeneration need nothing new:

```
params = {
  "plane":        {"kind": "origin", "name": "XY"}            # or {"kind": "face", "id": "F:Box1:top"}
  "entities":     [{"id": "L1", "type": "line", "start": [0,0], "end": [40,0], "construction": false}, ...]
  "constraints":  [{"id": "K1", "type": "coincident", "refs": ["L1.end", "L2.start"]}, ...]
  "dimensions":   [{"id": "d1", "type": "distance", "refs": ["L1.start", "L1.end"], "expr": "40", "value": 40.0,
                    "driven": false, "text_offset": [0, -6]}, ...]
}
```

- **Package layout** `jjcad/core/sketch/`: `model.py` (entity, constraint and dimension dataclasses, the `Sketch` container, ID allocation), `solve.py` (builds the solver system from a `Sketch`, runs it, writes coordinates back, returns a `SolveReport`: status, dof, conflicting IDs, redundant IDs), `expressions.py` (expression parser and evaluator), `profiles.py` (closed-loop detection and OCCT wire and face building on the plane), `geometry2d.py` (intersections, projections, tangent points, arc helpers used by snaps, trim, extend, fillet), `offset.py` (offset of chains: analytic for lines and arcs, Clipper2 for the general case), `dxf.py`, `svg.py`. The solver binding itself lives in `jjcad/solver/` behind a small protocol (`SketchSolverBackend`), so the backend can be swapped (section 2.2).
- **Entities** carry their own coordinates in sketch-plane millimetres (points, line ends, arc centre, radius and angles, circle centre and radius, ellipse centre, axes and rotation, spline fit points, text origin, height, string, font). Endpoints belong to their entity; a *coincident* constraint joins two of them, as in Fusion and the solver spike. IDs (`L1`, `A2`, `C3`, `P4`, `E5`, `S6`, `T7`, `K9`, `d1`) come from per-kind counters that never reuse a number, so a reference stays valid across deletes.
- **References** are `"<entity id>"` or `"<entity id>.<role>"` with roles `start`, `end`, `center`, `mid` (virtual), `focus1`, `focus2`, `p<n>` for spline fit points. The sketch validates every reference on load and refuses a dangling one with a plain message.
- **Stable 3D names.** The sketch's output edges are named `E:Sketch1:L1` (and vertices `V:Sketch1:L1.start`) through the Phase 0 `NameMap`, so Phase 4's Extrude can name its faces after the sketch edges (`F:Extrude1:Sketch1:L1`) and the fillet-after-dimension-change regen test of Phase 0 extends naturally. Edges split by trim get the new entity's ID. This is rule 4 applied to sketches and cannot be retrofitted either, so it lands in chunk 1 with a regen test.
- **Regeneration.** `SketchFeature.execute(ctx)` solves the sketch (the stored coordinates are the start point, so a saved, solved sketch converges in one iteration), rebuilds the OCCT wires and faces on the plane, and stores a `SketchResult` (plane, edges compound, closed profiles as faces with holes, open wires, solve report) in a new `ctx.sketches` dict on `RegenContext` (`Document.sketches` after regen). Sketches are not bodies; the Browser gets a **Sketches** folder beside Bodies. A sketch whose plane is a face of a body resolves the face ID at regen time; a missing face is a `RegenError` in plain English ("Sketch1 was drawn on face F:Box1:top, which no longer exists").
- **Units** stay millimetres internally; dimension text is parsed and formatted through `core.units` in the document's display unit (an expression may carry an explicit unit). The sketch grid and snap spacing follow the display unit.
- **Expressions and parameters.** `Document.parameters` becomes `{name: {"expr": str, "value": float, "unit": "mm" | "deg" | ""}}` with model parameters (`d1`...) owned by sketch dimensions and user parameters owned by the document. Evaluation builds a dependency graph, refuses cycles ("width depends on itself through height") and unknown names, and re-evaluates downstream dimensions when a parameter changes. **This changes the file schema**: `schema_version` 2 with `migrate_v1_to_v2` (a v1 float becomes `{"expr": "<value>", "value": value, "unit": "mm"}`) and a test that opens a committed v1 sample file (`tests/data/box_v1.jjcad`, written by the current code before the bump) and regenerates it identically. `SetParameter` and `RegenContext.resolve` keep working for Phase 0 features.

### 2.2 Constraint solver: options measured, recommendation

All four candidates named in the stack table or on PyPI were tried in a scratch virtual environment on this PC (Python 3.12.10, Windows 11), so that the choice rests on what actually installs and runs here.

| Candidate | Install (binary wheel, cp312, win_amd64) | Result |
|---|---|---|
| **planegcs 0.9.6** (FreeCAD's PlaneGCS, pybind11, LGPL-2.1, maintainer spookylukey) | Yes, 1 wheel plus a bundled `msvcp140` DLL, no other dependencies | Works. Measured below. |
| **slvs 3.2** (SolveSpace core, Cython, GPLv3) | Yes | Solved one sketch, then a C assertion (`IdList::FindById: Cannot find handle`) **aborted the Python process** on every later sketch, including in fresh processes once circles or a dragged point were involved. No Python exception is raised; the process dies. Unusable in-process without a worker subprocess. |
| **py-slvs 1.0.6** (SolveSpace core, SWIG, GPLv3, realthunder) | Yes | Raised `RuntimeError: slvs oops` from the C layer while building the first workplane in my probe. Raw `Slvs_*` API, little documentation. Not pursued further. |
| **python-solvespace 3.0.8** | No cp312 Windows wheel | Not available. |
| Own solver on SciPy least squares | n/a | Rejected: redundancy and conflict diagnosis (a ROADMAP pass criterion) is the hard part and PlaneGCS already has it. |

**PlaneGCS measurements** (scratch scripts `spike_planegcs*.py`, figures from this PC; medians of 20 re-solves):

| Case | Result |
|---|---|
| Bracket: 100 x 60 rectangle, two 8 mm holes, a 20 mm slot (6 lines, 2 arcs, 2 circles, 33 constraints, fully dimensioned) | Solve **0.70 ms** first time, **0.05 ms** re-solve; diagnose **0.36 ms** (0.20 ms re-run). ROADMAP asks for under 50 ms. |
| Width dimension 100 to 120 | Re-solve 0.08 ms; the corner and the right hole moved as expected. |
| Redundant constraint (second Horizontal on the same line) | `diagnose()` lists the new constraint's tag under `redundant`, dof unchanged, solve still succeeds. |
| Conflicting constraint (second, different width) | `diagnose()` lists **both** width tags under `conflicting` with their types; solve returns `Failed`. The sketch can name the two dimensions in the message. |
| Drag (set a free point's parameters, re-solve, 30 steps) | 0.05 ms per step. |
| Staircase polyline, n segments, each dimensioned (2n + 2 constraints) | n = 50: first solve 1.0 ms, diagnose 0.6 ms; n = 100: 5.6 ms and 3.2 ms; n = 200: 38 ms and 20 ms; n = 400: 322 ms and 150 ms (first solve from a poor initial guess; re-solves 0.1 to 1.7 ms). |

Two things the spike found that go straight into the design:

1. **Endpoint tangency must be the angle-via-point form.** With the slot's lines joined to the arcs by coincident endpoints, the plain line-arc tangent (`tangent_line_arc`, the perpendicular-distance form) is reported *redundant* by the diagnosis at the solution, because its gradient is degenerate exactly at tangency, and the DOF count then comes out wrong (4 instead of 0). FreeCAD's sketcher avoids this by using `angle_via_point` with the angle read from the current geometry (`calculate_angle_via_point`, snapped to 0 or pi). Done that way the slot reports dof 0, no redundancy, and a length change re-solves correctly. The tangent constraint therefore chooses its formulation by whether the two curves share a point.
2. **The angle must be computed, not assumed.** Hard-coding 0 or pi for the four tangencies (two were wrong for the directions in play) made the solver converge to a degenerate slot (zero-sweep arcs, both lines on top of each other) from an exact starting configuration. Every constraint that takes a value derived from the geometry (tangent angle, equal lengths of a pattern) reads it from the current coordinates before being added, and the solve result is checked against a degeneracy test (zero-length lines, zero-sweep arcs) before being written back; a degenerate result is reported, not committed.

**Recommendation: PlaneGCS through `planegcs`, pinned at `planegcs==0.9.6`**, behind our own `jjcad/solver/backend.py` protocol (add entities and constraints by our IDs, solve, diagnose, read back). Reasons: it installs and runs here with no build step; it is the solver FreeCAD's sketcher ships, so its pitfalls have known fixes (the two above); it has the diagnosis the ROADMAP needs (dof, conflicting and redundant lists with tags, driving versus reference constraints); it covers every Phase 2 entity (lines, arcs, circles, ellipses and arcs of ellipse, B-splines); it is two orders of magnitude inside the 50 ms budget. Risks: it is a 0.x package with one maintainer (mitigation: pin, keep the wheel in the project's pip cache, and if it ever breaks, PlaneGCS's C++ is in FreeCAD under LGPL and the pybind layer is small enough to build ourselves); the first solve of a very large unconstrained import is cubic in size (mitigation: imported geometry is not solved until it is constrained, only diagnosed, and the diagnose is timed with a test limit per the memory rule). SolveSpace stays named in the stack table for Phase 6 assembly joints, but on this evidence that phase will need a worker-process wrapper or a different binding; it is not a Phase 2 dependency.

### 2.3 Drawing sketches over the 3D canvas

The standing rule: anything drawn *over* the canvas is an ordinary Qt widget; anything drawn *inside* the OCCT view (the ViewCube) is a view decoration. Sketches use both, split by what each is good at:

- **Geometry in the OCCT view.** The solved sketch curves (and the faint profile shading) are shown as OCCT presentations per sketch: an `AIS_Shape` of a compound of edges per colour and line style (normal, construction dashed, selected, conflicting), points as `AIS_Point` markers. They are depth-correct from any angle, survive orbiting after Finish Sketch, pick through OCCT when the user is *not* in sketch mode (selecting a sketch edge in Phase 4 for Extrude), and reuse `Scene.show_document`'s pattern. Cost to rebuild a 50-edge compound and redisplay it on every drag frame is measured in chunk 2's spike with a test limit before the drag code is written.
- **Everything screen-space in one overlay widget**, `SketchOverlay`, a transparent child of the canvas host above the canvas, like `RubberBand` (`WA_TransparentForMouseEvents`, `WA_NoSystemBackground`), painted with QPainter: the rubber preview of the entity being drawn, inference and snap markers, constraint glyphs beside their entities, dimension lines, arrows and text, the selection highlight of glyphs and dimensions, the "n degrees of freedom" label and the conflict markers. It repaints whenever the canvas paints (a `frame_painted` signal added to `ViewerWidget.paintGL`) and on sketch changes, projecting sketch points with `Scene.project` (model to physical pixel, already used by the hands-on probe) divided by the device pixel ratio. Text stays readable at any zoom, as in Fusion.
- **Input** goes through the canvas, which gains a pluggable *interaction*: `ViewerWidget.set_interaction(handler)` routes press, move, release, wheel and key events to the active sketch tool before the Phase 1 selection and navigation code (middle-button pan and orbit, the wheel, F2 to F4 and the right-click marking menu keep working inside a sketch, as in Fusion). The handler receives logical pixels and the sketch-plane point under the cursor (`V3d_View.ConvertWithProj` gives the eye ray; intersect it with the plane). Picking of sketch entities, points, glyphs and dimensions is done in Python on the projected 2D geometry (pixel distance to segments, arcs, ellipses, spline polylines) so that hit testing, snapping and box selection share one code path and one tolerance; it is timed on a 400-entity sketch in chunk 2.
- **Text entry widgets** (the dimension value field, the command line) are real `QLineEdit`s parented to the canvas host, positioned over the canvas, deleted on close, exactly as `CommandSearch` does today. They are already covered by the Phase 1 text-entry guard (a `QLineEdit` keeps its typing, Esc, Ctrl+Z and Ctrl+Y); the Phase 2 tests re-run that check on them (section 2.6).
- **Sketch plane pick** draws the three origin planes as translucent `AIS_Shape` faces (a view decoration, like the ViewCube) only while Create Sketch waits for a plane; a planar face of a body is picked through the existing face picking and Look At logic.

### 2.4 Sketch mode, the session and undo

- `Session.mode: str` (`""` or `"sketch"`) and `Session.active_sketch: SketchEditor | None`, with a new `"mode"` event. The shell swaps the toolbar to the contextual Sketch tab when the mode is `"sketch"` (API: `register_toolbar_tab(..., context="sketch")`; context tabs hide the workspace tabs while active, as Fusion does), shows the Sketch Palette in the right dock, enables Finish Sketch everywhere (toolbar, marking menu N wedge replaces Repeat Last while in a sketch) and shows the DOF label.
- **`SketchEditor`** (core, no Qt) owns a working copy of the sketch, applies tool actions to it, runs the solver and reports. Every completed action (an entity drawn, a constraint or dimension added, a drag released, a delete, a parameter changed) becomes one `EditSketch(document, feature, old_params, new_params)` command pushed through `session.push`, so Ctrl+Z inside a sketch undoes one action, `dirty` is set (this is what makes the unsaved-changes prompt reachable by hand for the first time), the timeline marker refreshes and `Document.regenerate` runs. In Phase 2 a regenerate is the sketch solve plus wire building (about a millisecond); when Phase 4 adds downstream features the editor already solves only its working copy during a drag and pushes once on release, so regeneration never runs per frame.
- **Create Sketch** pushes `AddFeature(SketchFeature)` immediately (an empty sketch, as Fusion does), then enters the mode; Finish Sketch leaves the mode and, if the sketch is still empty, removes the feature again (Fusion keeps empty sketches; we drop them to keep the timeline clean, open question 11). Editing an existing sketch (double-click its timeline marker or Browser row, or right-click Edit Sketch) re-enters the mode on that feature.
- A mode change closes popups and tools; opening another document, New and Open leave the mode first (the unsaved-changes prompt still applies).

### 2.5 Plugin API additions

Every sketch tool is registered through the public API, so a third party could add one (rule 2). Minor version per chunk:

| API | Adds |
|---|---|
| 1.6 (chunk 1) | `Session.mode`, `Session.active_sketch`, `"mode"` event; `register_toolbar_tab(..., context=)`; `register_sketch_tool(tool_id, command_id, handler_factory)` (an interaction handler bound to a command; the host installs it on the canvas when the command runs in sketch mode); `register_canvas_overlay(id, painter_factory, order)` for screen-space painters; `Session.view.set_interaction`, `plane_point_under_cursor`, `project_to_screen`; `register_feature` reused for `SketchFeature`; `Session.ui.set_status(key, text)` for the DOF label. `RegenContext.sketches`. |
| 1.7 (chunk 2) | `register_sketch_constraint(type, spec)` and `register_sketch_entity(type, spec)` (solver mapping, glyph, validation), `Session.sketch_selection` (entities, points, constraints, dimensions, kept separate from the 3D element selection). |
| 1.8 (chunk 3) | `register_sketch_dimension(type, spec)`, `Document.parameters` v2 structure, `SetParameterExpression` command, expression functions table. |
| 1.9 (chunk 4) | `register_snap(id, finder)`, `register_command_alias(alias, command_id)` for the command line. |
| 1.10 (chunk 6) | `register_importer(suffixes, reader)` / `register_exporter` (DXF and SVG, reusable by Phase 3 for its outputs). |

### 2.6 Testing text entry and everything else on real input

- **Unit and solver tests** (`tests/unit/sketch/`): the ROADMAP's 100-plus solver cases are table-driven (`tests/unit/sketch/cases/*.json`: entities, constraints, expected dof, expected conflicting or redundant IDs, expected coordinates within 1e-9 mm), grown chunk by chunk (about 30 in chunk 1, 70 by chunk 2, 100-plus by chunk 3) and timed (every case under 50 ms, the bracket and card-holder cases reported in the pytest output as the pass-criterion evidence). The file round trip, schema migration, naming and profile detection are headless tests.
- **UI tests** (`tests/ui/sketch/`) drive the real window with `qtbot` and `QTest` press, move, release and key events (never the real pointer) and read the result from screen grabs: a line drawn from A to B shows non-background pixels along AB and nowhere else; a constraint glyph appears beside the entity; a dimension's text pixels appear near the midpoint; a crossing drag over half the geometry selects exactly the touched entities, judged by the selection colour along them. Renderer differences are tolerated the Phase 1 way (coarse colour regions, never exact pixels).
- **Text entry on real input** (the carried-over item from chunk 4 addition D), for every text field Phase 2 adds: the dimension value field, the Parameters table cells, the Text tool's string field, the command line. For each: a real click places the dimension (or opens the table), `QTest.keyClicks` types `20 mm`, a screen grab of the field's rectangle shows glyph pixels, Enter commits and the geometry's pixels move to the new size; typing `s`, `l`, `c`, `d`, `x` types letters and opens no tool or search; Ctrl+Z inside the field undoes the typing while the sketch's undo stack is untouched; Esc closes the field with the old value kept and does not leave the sketch; Tab moves between cells in the table. The same steps are in the hands-on script with pyautogui typing and OCR of the field and of the dimension text drawn on the canvas.
- **Hands-on script.** `tools/handson_check.py` is split into a package `tools/handson/` (the driver: app launch, probe reading, OCR, pixel helpers, report; one module of steps per chunk: `chunk5.py` keeps the Phase 1 list, `p2c1.py` and so on). `jjcad/ui/handson_probe.py` gains: the screen rectangle of each sketch entity's projected endpoints and midpoint, each constraint glyph, each dimension's text, the DOF label, the palette controls, the active text field and the Sketch tab buttons, so the script knows where to click; verdicts stay pixel and OCR only. Every chunk below lists its hands-on steps, each of which the script performs.

---

## 3. Chunks

Six chunks, each on its own branch (`phase-2-chunk-N`), each with its automated tests, its hands-on steps added to the script, its API bump and its `STATUS.md` update, each finished only when Dwayne's hands-on check passes. The order puts the risky pieces (solver bridge, display, input routing) first and the file-format work last.

### Chunk 1: sketch foundations

**Scope.** The sketch model, the PlaneGCS backend behind `jjcad/solver/backend.py`, `SketchFeature` with regeneration, profiles, stable edge names, serialization; sketch mode in the session; Create Sketch with plane pick (origin planes and planar faces); Line, 2-Point Rectangle and Center Diameter Circle tools with the inferences they need (horizontal and vertical, coincident snap to existing points, the rectangle's own constraints); sketch geometry displayed in the OCCT view with the rubber preview in the overlay; Finish Sketch; Edit Sketch; Delete of sketch entities (Delete comes alive); the DOF label; the Sketches folder in the Browser and the Sketch marker in the timeline; the hands-on script split into a package; the spike that measures redisplay cost (see 2.3) reported in `STATUS.md`.

**On-screen controls.** Solid tab > Create > Create Sketch; the contextual Sketch tab with Create (Line L, 2-Point Rectangle R, Center Diameter Circle C) and Finish Sketch (also the marking menu N wedge in sketch mode); Esc cancels the active tool; Del deletes selected entities; the DOF label at the right of the status bar ("Sketch1: 8 degrees of freedom"); origin planes shown while picking; Browser rows under Sketches with Edit Sketch on double-click.

**Automated tests.** Solver cases 1 to 30 (points, lines, rectangles, circles, coincident chains, horizontal and vertical, fix, the dof of each; one redundant and one conflicting case so the report plumbing is tested from day one); `SketchFeature` regen on each origin plane and on `F:Box1:top`; stable names `E:Sketch1:L1` kept when a coordinate changes (regen test); file round trip byte-identical for a saved sketch; `.jjcad` with a sketch reloads and regenerates to the same edge count and coordinates; sketch on a face that is later removed gives the plain-English `RegenError`. UI: Create Sketch, click the XY plane, the camera looks down Z (camera direction asserted), the Sketch tab is showing (pixels of its buttons); draw three lines by real clicks and a rectangle by press-move-release, the screen shows lines where expected and the DOF label text matches the solver; Esc ends the line chain; Ctrl+Z removes the last line (pixels gone, dof updated); Finish Sketch, orbit with Shift+middle drag, the sketch is still drawn (pixels at the projected positions); save, reopen, same pixels; the unsaved-changes prompt appears on Ctrl+N after a line is drawn, and each of its three buttons is clicked for real (the existing test gains a sketch-driven variant); redisplay timing test with the limit chosen from the spike; zero Qt warnings; the probe lists entity rectangles.

**Hands-on steps (added to the script as `p2c1`).**
1. `python -m jjcad --sample`. Click Create Sketch: three translucent squares appear at the origin and the status bar asks for a plane. Click the XY square: the view looks straight down, the toolbar shows the Sketch tab, the status bar reads "Sketch1: 0 degrees of freedom".
2. Press L, click four points making an open zigzag, press Esc: three lines are drawn, the label reads "Sketch1: 8 degrees of freedom" (OCR), the lines are the under-constrained colour.
3. Press R, press at one point, drag to another, release: a rectangle appears with horizontal and vertical sides (pixel rows and columns along each side are the sketch colour), dof rises by 4.
4. Press C, click a centre, click a radius point: a circle is drawn (pixels on the circumference at 0, 90, 180, 270 degrees).
5. Press Ctrl+Z twice: the circle and then the rectangle vanish; Ctrl+Y brings the rectangle back.
6. Right-click: the N wedge reads "Finish Sketch". Click it: the Sketch tab is gone, the Solid tab is back, the lines stay on screen. Hold Shift and middle-drag to orbit: the sketch is drawn in perspective (its silhouette changes, nothing disappears).
7. Press Ctrl+N: the unsaved-changes prompt appears. Click Cancel: nothing changes. Press Ctrl+S, save to a temporary file, press Ctrl+N: no prompt; Ctrl+O the saved file: the sketch is back with the same silhouette.
8. Double-click the Sketch1 row in the Browser: the Sketch tab returns and the camera looks at the plane. Click a line, press Del: it is gone and the label updates. Finish Sketch.

### Chunk 2: selection, drag, constraints and feedback

**Scope.** Sketch selection (entities, points, constraints) with hover highlight, click, Ctrl-click, box selection inside and crossing within the sketch, Esc clears; drag of points and entities with the live solver (the measured redisplay path from chunk 1; drag keeps its own temporary target constraints only if the plain set-and-solve from the spike moves the dragged point off the cursor, decided by a spike reported in `STATUS.md`); the Constraints panel: Coincident, Collinear, Concentric, Midpoint, Fix/Unfix, Parallel, Perpendicular, Horizontal/Vertical, Tangent (both formulations, 2.2), Equal, Symmetry; constraint glyphs in the overlay, selectable and deletable; refusal of conflicting and redundant constraints with plain messages naming the constraints involved; over-constrained display (red) if a sketch loads over-constrained from a file; construction toggle (X) with dashed display; the Sketch Palette (Look At, Show Points, Show Dimensions, Show Constraints, Show Profile, Snap on/off, Grid on/off) in the right dock; profile shading of closed loops; Move/Copy by drag with Ctrl.

**On-screen controls.** Constraints panel buttons on the Sketch tab; X; the palette check boxes; glyphs; the DOF label now also says "Fully constrained" (and the Browser row gets the lock icon) or "Over-constrained".

**Automated tests.** Solver cases to 70, including every constraint type on every applicable entity pair, redundant and conflicting pairs, the tangent formulation choice, symmetry about a line and about a point, a fully constrained bracket (dof 0). UI: hover changes a line's colour on screen; click selects (colour), Ctrl-click adds, Esc clears; a left-to-right box around half the geometry selects only the entities fully inside and a right-to-left crossing box over the same half selects every entity it touches (asserted from the screen colours along each entity); drag a free endpoint with press, moves and release: the line follows on every move (pixels sampled mid-drag) and one undo step results; dragging a fully constrained point moves nothing; applying Horizontal to a slanted line turns it horizontal on screen and adds a glyph whose pixels are found beside the line; applying a conflicting constraint shows the message and adds nothing (pixels and sketch unchanged); redundant likewise; constraint glyph click selects it, Del removes it and the dof goes back up; the drag timing test (solve plus redisplay per move under the limit set from the spike on the bracket and on a 400-entity sketch); the palette toggles hide and show glyphs, points and dimensions (pixels); zero Qt warnings.

**Hands-on steps (`p2c2`).**
1. Open the chunk 1 saved sketch (the script draws it first), Edit Sketch. Hover a line: it brightens. Click it: it turns the selection colour; Esc clears.
2. Drag right-to-left a crossing box covering the left half of the rectangle and the end of one zigzag line: the two rectangle sides and the one zigzag line it touches are selected (colours), nothing else. Esc. Drag left-to-right over the same area: only the fully covered rectangle side is selected.
3. Press on a free zigzag endpoint, drag it 80 px, release: the line followed the cursor (mid-drag screenshot shows the endpoint under the pointer), Ctrl+Z puts it back.
4. Select a slanted zigzag line, click Horizontal: it snaps horizontal, a glyph appears beside it, the label drops by one degree of freedom.
5. Select the same line and click Vertical: the status bar says the constraint conflicts with Horizontal on that line and nothing changes. Click Horizontal again: the status bar says it is already satisfied.
6. Select a rectangle corner and the circle centre, click Coincident: the circle jumps to the corner. Select the circle, press X: it turns dashed. X again: solid.
7. Select everything with a box, click Fix: the label reads "Fully constrained", the geometry takes the constrained colour, the Browser row shows the lock. Click Unfix on one line: colours and label revert.
8. Untick Show Constraints in the palette: glyphs vanish; tick it: they return. Finish Sketch.

### Chunk 3: dimensions, expressions and parameters

**Scope.** Sketch Dimension (D) with all cases in 1.1; the in-place value field with expressions, units and parameter names; dimension text, arrows and leaders in the overlay; dragging a dimension's text; double-click to edit; driven dimensions (offered when a dimension would over-constrain, shown in parentheses, excluded from the dof); angle dimensions in degrees; radius and diameter; the Parameters dialog (Modify > Change Parameters) with user parameters (add, rename with reference update, delete refused while referenced) and model parameters; `Document.parameters` v2 and `schema_version` 2 with migration and the v1 sample test; `SetParameterExpression` command; the 50 ms pass criterion measured and printed; the bracket of 1.1 and a card-holder outline as solver cases.

**On-screen controls.** Create > Sketch Dimension (D); the value field; Modify > Change Parameters (also in the Solid tab, since parameters belong to the document); dimension text on the canvas; the Parameters table with Name, Unit, Expression, Value columns and an Add row.

**Automated tests.** Expression parser (numbers, units `mm in deg`, operators, precedence, functions, names, errors in plain English, cycles); parameter rename updates every expression; migration v1 to v2 opens `tests/data/box_v1.jjcad` and regenerates the same box; solver cases to 100-plus with every dimension type, driven dimensions, dimension changes that flip geometry (negative values refused); timing test: the bracket and the card holder solve plus diagnose under 50 ms, the figure printed and appended to `test-output/sketch_solve.txt`. UI, on real input as in 2.6: place a length dimension by two clicks, the field opens with the current length selected (pixels show the field with text), type `50`, Enter: the line's on-screen length changes to match (projected endpoints); type `width` where `width` is undefined: a message in plain English and the field stays open; add a user parameter `width = 2 in` in the table by real typing (Tab between cells), set the dimension to `width / 2`, the line measures 25.4 mm (projected); change `width` in the table, the sketch updates on screen; the text-entry guard checks on the dimension field and the table cell; Esc in the field cancels without leaving the sketch; a dimension on an already fully defined length is offered as driven, shown in parentheses on screen; double-click a dimension reopens the field; the hands-on probe reports dimension text rectangles.

**Hands-on steps (`p2c3`, the second carried-over item).**
1. Edit the sketch, press D, click the two ends of the top rectangle side, click above it: a dimension appears with its text, and a text field opens over it with the value selected.
2. Type `60` and press Enter: the rectangle widens on screen, the text reads 60 (OCR of the dimension text).
3. Double-click the dimension text, type `s`, `l`, `d`, `x` then Backspace four times: the letters appear in the field and vanish, no tool or search opened (toolbar unchanged, no search box). Press Esc: the field closes and the text still reads 60.
4. Click Change Parameters, click Add, type `width`, Tab, type `2 in`, Enter: the row shows 50.8 mm. Double-click the 60 dimension, type `width / 2`, Enter: the side is 25.4 mm (dimension text reads 25.4) and the Parameters row for `d1` shows the expression.
5. Change `width` to `3 in` in the table: the rectangle grows on screen without touching the sketch.
6. Press D, click the circle: a diameter dimension; type `8`, Enter. Press D on a line that is already dimensioned: the status bar offers a driven dimension; accept it: the text is in parentheses.
7. Press Ctrl+S then Ctrl+N: no prompt (nothing changed since save). Edit a dimension, press Ctrl+N: the prompt appears; click Don't Save: a new document opens.

### Chunk 4: remaining geometry, snaps and the command line

**Scope.** 3-Point Arc, Center Point Arc, Tangent Arc; Ellipse (centre, major axis, minor); Fit Point Spline (through points, tangent handles later); Polygon (circumscribed, inscribed, edge, with its equal and construction constraints as Fusion builds it); Slot (center-to-center, overall, center point, with the tangent and equal constraints from the spike); Point; Text (string, height, font from the system list through OCCT's font manager; measured 40 ms to build "JJ CAD 42" in Arial, 7 faces, 121 edges, so text is built on commit, not per keystroke); object snaps (endpoint, midpoint, centre, quadrant, intersection, on-curve, perpendicular, tangent) with markers in the overlay and the inferred constraints; the sketch grid and grid snap; the optional AutoCAD-style command line (hidden by default, View menu toggle): typed aliases (`L`, `C`, `REC`, `A`, `D`...), absolute `x,y`, relative `@dx,dy` and polar `@r<angle` coordinates in the display unit, Enter repeats the last command.

**On-screen controls.** The Create panel's dropdowns for arcs, polygons, slots; Ellipse, Spline, Point, Text buttons; the Text field; the snap and grid toggles in the palette; the command line strip above the timeline when enabled; its toggle in the View menu.

**Automated tests.** Solver cases for arcs (3-point tangency chains), ellipses, splines (fit points as coincident constraints), polygons (dof of a 6-sided polygon with one dimension), slots (dof 0 after the spike's constraints); text produces valid faces (`BRepCheck_Analyzer`) and participates in profiles; snap finder unit tests on each snap kind with the tolerance; command line parser (aliases, coordinate forms, errors). UI: draw a tangent arc from a line end by real input, the arc's start pixel sits at the line end and the solver reports the tangent constraint; snap marker pixels appear when the cursor is near an endpoint; a spline through four clicks is drawn through them (pixels at the four points); the text tool's field keeps its letters (text-entry guard); the command line typing `L`, Enter, `0,0`, Enter, `@40,0`, Enter draws a 40 mm line (projected length) and its field keeps `s`; the command line hidden by default and toggled from the View menu with its tick (menu grab); zero Qt warnings.

**Hands-on steps (`p2c4`).**
1. New sketch on XY. Draw a line, then pick Tangent Arc and click the line's end and a second point: the arc leaves the line smoothly (the arc's first pixels continue the line's direction), a tangent glyph appears.
2. Hover near the arc's end: a snap marker (square) appears; click there with the Line tool: the line starts exactly at the arc end (coincident glyph).
3. Pick Slot (center to center), click two centres and a width point: a slot appears; the label shows its dof; press D on a slot arc, type 5, Enter: both arcs change (equal).
4. Pick Polygon, type 6 in its field, click centre and a vertex: a hexagon with equal glyphs.
5. Pick Text, click a point, type `JJ`, Enter: the letters appear as outlines on the canvas (OCR reads "JJ" from the canvas).
6. Open the View menu, tick Command line: a strip appears above the timeline. Type `L`, Enter, `0,0`, Enter, `@40,0`, Enter, Esc: a 40 mm line is drawn (dimension it with D to read 40). Type `s` into the strip: an s appears, no search box.
7. Finish Sketch.

### Chunk 5: modify tools

**Scope.** Fillet (two lines, radius field, arc with two tangent constraints, the lines trimmed); Trim (hover highlights the segment that would go, click removes it, constraints and dimensions on the removed part are dropped with a message if any); Extend (to the next curve); Offset (chain selection, distance field, side by cursor, creates parallel and distance constraints for lines and concentric and radius for arcs so the offset dimension is editable, Clipper2 through `pyclipr` for self-intersecting polyline cases with the result compared against golden files as the ROADMAP asks); Mirror (symmetry constraints about a selected line, construction line allowed); Rectangular Pattern and Circular Pattern (count and spacing or angle as dimensions, copies constrained equal to the originals); Delete of dimensions and constraints with the entity.

**On-screen controls.** Modify panel: Fillet, Trim, Extend, Offset (O), Mirror, Rectangular Pattern, Circular Pattern; their small option dialogs in the Command panel (radius, distance, count); T key trim.

**Automated tests.** Golden files `tests/golden/sketch/offset_*.json` for the offset of the bracket, the card holder and a self-intersecting chain (coordinates to 1e-6 mm; changing them is a deliberate commit); fillet produces an arc tangent to both lines with the right radius and dof; trim removes exactly the hovered segment and keeps the rest's constraints; pattern copies solve with the originals (dof unchanged by a pattern when the originals are fully constrained); mirror symmetry (dof). UI by real input: hover a crossing line's middle with Trim, that segment shows the trim highlight colour, click removes it (pixels gone there, kept elsewhere); Fillet two corner lines, the corner is rounded (pixels along the arc); Offset a rectangle outward by 5 mm, the new rectangle sits 5 mm out (projected); Mirror three lines about a vertical construction line, the copies appear mirrored; a 3 x 2 rectangular pattern of a circle shows six circles.

**Hands-on steps (`p2c5`).**
1. Edit the bracket sketch the script draws. Pick Trim, hover the part of a line that crosses another: it highlights; click: that part is gone and the rest stays.
2. Pick Fillet, click two lines at a corner, type 5, Enter: the corner is a 5 mm arc with tangent glyphs.
3. Select the outer loop, press O, move the cursor outside, type 3, Enter: an outer loop 3 mm out appears with an offset dimension reading 3; double-click it, type 4, Enter: it moves out.
4. Draw a vertical construction line, select the two holes, click Mirror, click the line: mirrored holes appear.
5. Select a hole, Rectangular Pattern, set 3 and 2, spacing 20 and 15, OK: six holes. Ctrl+Z: one undo removes the whole pattern; Ctrl+Y brings all six back.
6. Finish Sketch, Ctrl+S.

### Chunk 6: DXF and SVG, bracket and card holder, Phase 2 close-out

**Scope.** DXF export (R2010 and R12 options; lines, arcs, circles, ellipses, splines, lwpolylines for polyline chains, text; construction geometry on its own layer; millimetres) and import (the same entities, layers mapped to construction or normal, inserts exploded, unknown entities skipped with a count in the message) through `ezdxf`; SVG export (paths with arc commands, millimetre user units, viewBox) and import (path commands M L H V A C Q Z, polygons, rectangles, circles, ellipses, lines, groups with translate, scale and rotate transforms; text skipped with a message) with our own small parser; File > Export and File > Import sketch (import into the active sketch); the two hands-on sketches of the ROADMAP gate (bracket profile, card-holder outline) scripted end to end as the Phase 2 acceptance run; the open polish from chunks 1 to 5; `STATUS.md` and `CLAUDE.md` close-out with Phase 3 named as next.

**On-screen controls.** Sketch tab Insert panel: Insert DXF, Insert SVG; app bar File menu entries Export DXF, Export SVG (dropdown beside Save, like Save As); the Phase 1 Open dialog also accepts `.dxf` and `.svg` (opens a new document with a sketch on XY).

**Automated tests.** DXF export then import of the bracket, the card holder, a slot, a spline, a polygon and text matches every coordinate within 0.000001 mm (ROADMAP criterion); SVG round trip within 0.001 mm; files written by other programs (a committed AutoCAD-style R12 DXF and an Inkscape SVG under `tests/data/`, hand-written like `inch_box.step`) import with the expected entity counts; an inch DXF (`$INSUNITS`) is scaled; malformed files give plain-English messages. UI: Import a DXF through the stubbed dialog, the geometry appears on screen; the end-to-end acceptance test draws and fully dimensions the bracket by real input and asserts "Fully constrained" and the solve time.

**Hands-on steps (`p2c6`, the Phase 2 gate).**
1. New document, Create Sketch on XY. The script draws the bracket profile (outer loop, two holes, slot) with real clicks and dimensions every length until the label reads "Fully constrained" (OCR) and the geometry is the constrained colour. Timing printed from the status bar's solve figure.
2. Change the width dimension by double-click and typing: the whole profile updates.
3. Export DXF to a temporary file; New; Insert DXF: the same profile appears (silhouette compared to the screenshot from step 1 after Fit).
4. New sketch; draw the card-holder outline (rounded rectangle with a thumb cut-out, Fillet and Tangent Arc) and dimension it to "Fully constrained".
5. Export SVG; open it in the built-in browser (the script checks the file renders as the same outline) or Inkscape if present.
6. Finish Sketch, Ctrl+S, Ctrl+N: no prompt; Ctrl+O the file: the two sketches are there.

### Where the two carried-over hands-on items land

- **Unsaved-changes prompt:** chunk 1, step 7 (the first chunk with a real edit), and again as a side check in chunk 3 step 7 after a text edit.
- **Text entry on dimension and parameter fields:** chunk 3, steps 1 to 5 (dimension field, Parameters table), extended in chunk 4 to the Text tool's field and the command line.

---

## 4. Open questions

Each with my recommended answer and the reason.

1. **Missing reference document.** `docs/research/fusion-sketcher-reference.md` is not in the repository. Proceed from the behaviour table in 1.1, with you correcting it? *Recommend yes*: the table is specific enough to build and test against, and a correction is a one-line change to a step; waiting for a document would stall the phase. If the document exists on your PC outside the repository, commit it and I will reconcile the table before chunk 1.
2. **Solver.** Approve `planegcs==0.9.6` (LGPL-2.1) as a pinned dependency, with SolveSpace dropped as the Phase 2 fallback and revisited at Phase 6? *Recommend yes* for the reasons and measurements in 2.2; the backend protocol keeps the door open.
3. **Chunking.** Six chunks as above, or five with chunks 4 and 5 merged? *Recommend six*: chunk 4 (eight entity tools, snaps, command line) and chunk 5 (seven modify tools with golden files) are each a full session already.
4. **Sketch colours on the dark theme.** *Recommend*: under-constrained pale blue (120, 170, 230); fully constrained near-white (225, 225, 225); construction the same colours dashed; selected the Phase 1 accent (47, 143, 216) with 3 px width; hover the Phase 1 pale blue (110, 190, 255); conflicting red (230, 80, 80); profile shading white at 8 percent alpha; dimension text (216, 216, 216) with the accent when selected. Reason: it keeps Fusion's meaning (blue means free, dark-or-contrast means fixed) with colours the existing tests already read, and the hands-on script can tell them apart by hue.
5. **Drag versus box selection inside a sketch.** A left drag starting on a point or entity moves it; starting on empty canvas boxes; Ctrl+drag on an entity copies (Fusion's Move/Copy by drag). *Recommend this*: it is Fusion's behaviour and keeps the Phase 1 box semantics unchanged.
6. **Keys.** L line, R rectangle, C circle, D dimension, X construction, T trim, O offset, Esc, Del, Enter finishes a chain; Finish Sketch has no key (Fusion has none). Arc, ellipse, spline, polygon, slot, point, text, fillet, extend, mirror and pattern are buttons and in the S search. Any clash? None with Phase 1's keys (S, F2 to F6, Ctrl combinations, Del). *Recommend as listed.*
7. **Command line** hidden by default, toggled from the View menu, remembered in the layout file. *Recommend yes*: it is optional in the ROADMAP and not Fusion; off by default keeps the Fusion look.
8. **Export formats.** DXF R2010 default with R12 as an option, millimetres with `$INSUNITS` set; SVG in millimetre user units, 6 decimals, round trip tested at 0.001 mm (not the DXF's 0.000001 mm). *Recommend as stated*; R12 is what old laser and plotter software reads.
9. **Palette placement.** The Sketch Palette shares the right dock (Command panel region) and the small tool dialogs (radius, count) open there too. *Recommend yes*: it is Fusion's arrangement and the dock exists.
10. **Schema bump to 2** in chunk 3 for parameter expressions, with the v1 sample committed before the bump. *Recommend yes*; rule 6 requires it and the sample costs nothing now.
11. **Empty sketches.** Finish Sketch on a sketch with no entities removes the feature. *Recommend yes* (Fusion keeps them; they only clutter the timeline).
12. **Text fonts.** System fonts through OCCT's font manager, default Arial, with the font list limited to those OCCT can load. *Recommend yes*; bundling a font is a Phase 14 installer question.
13. **Sketch on a face in Phase 2.** Allowed on any planar face of a body (the sample part's faces), stored by stable face ID. *Recommend yes*: it is cheap now and tests rule 4 on a new consumer.

---

## 5. Risks and conflicts

- **`planegcs` maturity (0.9.6, one maintainer).** Mitigated by pinning and by the backend protocol; the fallback is building PlaneGCS's C++ (in FreeCAD, LGPL) with our own pybind layer, a day's work, not a redesign.
- **Degenerate tangency and computed angles** (found in the spike): the constraint layer chooses the formulation by shared point and reads angles from the geometry; a degeneracy check runs before a solve result is committed. Covered by solver cases.
- **Diagnose cost grows cubically**: 150 ms at 400 fully dimensioned segments. Fine for drawn sketches; a large DXF import is diagnosed once and not re-solved until constrained; the pattern tool caps copies at a few hundred with a message. Timed tests per the memory rule.
- **Redisplay per drag frame** (rebuilding OCCT presentations) is unmeasured until chunk 1's spike; if it is too slow the fallback is to draw the geometry being dragged in the overlay during the drag and refresh the OCCT presentation on release (Fusion-like feel either way).
- **Python hit testing on large sketches**: timed on 400 entities in chunk 2; numpy vectorisation is the fallback.
- **Text entry over the GL canvas** is proven by the command search; the risk is focus handling between the field, the tool and the window-wide shortcuts, which is exactly what the chunk 3 real-input tests cover.
- **ROADMAP versus Fusion**: the DOF display and the command line are ROADMAP additions over Fusion (1.2); the SVG tolerance is relaxed to 0.001 mm (open question 8). Nothing in the ROADMAP contradicts the behaviour table; the reference document could not be checked because it is absent.
- **Phase 4 dependency**: Extrude will need profiles and sketch edge names; both are built in chunk 1 and tested, so Phase 4 consumes rather than retrofits.
- **Hands-on script growth**: the single 1,150-line file becomes a package in chunk 1 so each chunk adds a module, not more lines to one file.

---

## 6. Evidence rules that apply to every chunk

The standing rules in `CLAUDE.md` apply in full: tests drive real input through the real window and judge rendered pixels; every control is reachable on screen; error text is plain English; the window launches with zero Qt warnings; nothing over the canvas is a native window; screenshot tests tolerate renderer differences; the Windows Actions run must be green; the automated hands-on check runs for each chunk and its report is reviewed screenshot by screenshot; library behaviour is measured with a spike and reported in `STATUS.md` before test expectations are written; anything that could stall gets a timed test with a limit; no new test moves the real pointer.
