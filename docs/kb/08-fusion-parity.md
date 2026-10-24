# Fusion parity

**Who this is for:** anyone asking "does JJ CAD do what Fusion does here, and how do we know?".
**Read this when:** you plan a chunk, review a departure, or want the Fusion equivalent of a command before changing it.

Back to [INDEX.md](INDEX.md). Related: [03-command-reference-a.md](03-command-reference-a.md) and [03-command-reference-b.md](03-command-reference-b.md) (what each command does) and [02-ui-map.md](02-ui-map.md) (where it sits on screen).

## The canonical records (links, not copies)

JJ CAD is built Fusion-first: when something does not work, the fix restores Fusion's behaviour (`CLAUDE.md`, "Fusion-first"). Four files hold the record; this page only points into them.

| Record | What it holds | Where |
|---|---|---|
| The sketcher reference | What Fusion does in a sketch, section by section (entering a sketch §1, the palette §2, visual states §3, tool mechanics §4, create tools §5, modify tools §6, mirror and patterns §7, selection §8, constraints §9, dimensions and parameters §10, keys §11, the marking menu §12, preferences §13, easy-to-get-wrong behaviours §14) | `docs/research/fusion-sketcher-reference.md` |
| The UNCONFIRMED register | Rows U1 to U34: Fusion behaviours the research could not settle; each is built to its stated expectation and accepted by Dwayne at a hands-on check "as stated, not verified against Fusion" (he has no Fusion install) | `docs/research/fusion-sketcher-reference.md`, section 15 |
| JJ CAD additions with no Fusion equivalent | The degrees-of-freedom label, the command line, the plain-English over-constraint messages, DXF/SVG, ellipse constraints | `docs/research/fusion-sketcher-reference.md`, section 16 |
| The departures | Where JJ CAD deliberately differs from Fusion: section 1.2 (the Phase 2 list) and, per chunk, the numbered departures with Dwayne's review of each (chunk 4: departures 1 to 38) | `docs/PHASE2-PLAN.md`, sections 1.2 and 3 |
| The Confirm rows | The UNCONFIRMED rows each hands-on check puts to Dwayne, and his acceptance | `docs/PHASE2-PLAN.md` (each chunk's "Confirm" paragraph) and `STATUS.md` and its archives under `docs/status/` (each chunk's hands-on check) |
| The parity backlog | Every Fusion behaviour not built yet, with the phase it belongs to and its status (open, research, built, dropped): P1 to P22 for Phase 2, F1 to F7 for Phase 4, A1 and A2 for Phase 14 | `docs/research/fusion-parity-backlog.md` |

A *departure* is a JJ CAD behaviour that differs from Fusion on purpose, numbered and reviewed by Dwayne (withdrawn, changed or accepted). A *Confirm row* is a behaviour built to the reference's stated expectation that a hands-on check asks a human to confirm against Fusion if one is available. Both are allowed only for a JJ CAD addition Dwayne asked for, a feature scheduled for a later phase, or a Fusion behaviour research cannot settle; never as a workaround for a bug (`CLAUDE.md`).

## How to read the table

- One row per command registered in the app (`tools/kb_gen.py` reads the registry; the count at the bottom of the table is the registry's). Every command in the table exists in the code today; what each one does, with its test or hands-on evidence, is in [03-command-reference-a.md](03-command-reference-a.md) and [03-command-reference-b.md](03-command-reference-b.md).
- *Reached from* is where the user finds the command: a toolbar button, a button's dropdown menu, a marking-menu wedge or context-list entry, a key, a command-line alias, a command dialog.
- *Fusion equivalent (source)* names Fusion's control and the reference section (§n) it comes from. A row that names no section is outside the sketcher reference and says so.
- *Label*: **FUSION-REFERENCE §n** when the reference documents the behaviour JJ CAD follows; **UNCONFIRMED** when it does not (the Phase 1 shell and view commands, which the sketcher reference never covered, and the U33 marking-menu placements); **BUILT (JJ CAD addition)** for a command Fusion has no equivalent of (section 16 or a departure); **PLANNED: Phase N** for a command that exists in the code with no on-screen control yet. A command whose Fusion side is partly unbuilt names the backlog row (P2, P4, P5, P12) in the Fusion column.
- The table is generated; edit `FUSION_EQUIVALENTS` in `tools/kb_gen.py` to change a row, then run `python tools/kb_gen.py`.

<!-- kb:generated start:parity-table -->
| Command | ID | Reached from | Fusion equivalent (source) | Label |
|---|---|---|---|---|
| Delete | `edit.delete` | key Del; marking menu S (bottom) wedge, outside a sketch; marking menu context list, a sketch open, no tool running; marking menu context list, a sketch tool running | Delete: the Del key and the context list; Fusion's S wedge outside a sketch is Sketch (§6.8, §11, §12; plan 1.2 keeps Delete on S) | FUSION-REFERENCE §11, §12 |
| Redo | `edit.redo` | App bar > Edit: a button; key Ctrl+Y; marking menu E (right) wedge, a sketch open, no tool running; marking menu E (right) wedge, outside a sketch | Redo, Ctrl+Y; the E wedge (§11, §12) | FUSION-REFERENCE §11, §12 |
| Repeat Last | `edit.repeat` | marking menu N (top) wedge, a sketch open, no tool running; marking menu N (top) wedge, a sketch tool running; marking menu N (top) wedge, outside a sketch | Repeat <last command> at the N wedge (§12) | FUSION-REFERENCE §12 |
| Undo | `edit.undo` | App bar > Edit: a button; key Ctrl+Z; marking menu W (left) wedge, a sketch open, no tool running; marking menu W (left) wedge, outside a sketch | Undo, Ctrl+Z; the W wedge of the marking menu (§11, §12) | FUSION-REFERENCE §11, §12 |
| New | `file.new` | App bar > File: a button; key Ctrl+N | File > New Design, Ctrl+N (outside the sketcher reference) | UNCONFIRMED |
| Open | `file.open` | App bar > File: a button; key Ctrl+O | File > Open, Ctrl+O (outside the sketcher reference) | UNCONFIRMED |
| Save | `file.save` | App bar > File: a button; App bar > File: the Save button's menu; key Ctrl+S | Save, Ctrl+S (outside the sketcher reference) | UNCONFIRMED |
| Save As | `file.save_as` | App bar > File: the Save button's menu; key Ctrl+Shift+S | Save As under the Save button's arrow, as in Fusion (`jjcad/plugins/shell/__init__.py`, the Save dropdown comment) | UNCONFIRMED |
| Command search | `help.search` | key S | S: the command search, Fusion's shortcuts toolbox (§11) | FUSION-REFERENCE §11 |
| Keyboard shortcuts | `help.shortcuts` | App bar (right) > Help: a button; a command dialog in the Command panel (right dock); key Ctrl+/ | Unknown: check docs/research/fusion-sketcher-reference.md (Fusion lists keys under Preferences; no list dialog in it) | UNCONFIRMED |
| Change Parameters | `parameters.change` | Sketch > Modify: a button; Solid > Modify: a button | Modify > Change Parameters (§10.5); Favorites, search, sort and CSV are backlog P12 | FUSION-REFERENCE §10.5 |
| Clear selection | `select.clear` | key Esc | Esc: exits the tool, clears the selection, never leaves the sketch (§11, §14.1) | FUSION-REFERENCE §11 |
| Accept | `sketch.accept` | key Return | Enter commits the value and finishes the tool (§11) | FUSION-REFERENCE §11 |
| 3-Point Arc | `sketch.arc` | Sketch > Create: a button; Sketch > Create: the 3-Point Arc button's menu; command line alias `A` | 3-Point Arc (§5.4; live bulge U15) | FUSION-REFERENCE §5.4 |
| Center Point Arc | `sketch.arc.center` | Sketch > Create: the 3-Point Arc button's menu | Center Point Arc (§5.4; the sweep follows the cursor U15) | FUSION-REFERENCE §5.4 |
| Tangent Arc | `sketch.arc.tangent` | Sketch > Create: the 3-Point Arc button's menu | Tangent Arc (§5.4) | FUSION-REFERENCE §5.4 |
| Break | `sketch.break` | Sketch > Modify: a button; command line alias `BR` | Modify > Break (§6.4): at the crossings with curves as drawn, Shift-click for several, broken by the next click or Enter (U47); a broken circle's arcs (U44) | FUSION-REFERENCE §6.4 |
| Cancel | `sketch.cancel_tool` | marking menu W (left) wedge, a sketch tool running | the W wedge reads Cancel while a command runs (§12) | FUSION-REFERENCE §12 |
| Center Diameter Circle | `sketch.circle` | Sketch > Create: a button; Sketch > Create: the Center Diameter Circle button's menu; command line alias `C`; key C | Center Diameter Circle, C (§5.3) | FUSION-REFERENCE §5.3 |
| 2-Point Circle | `sketch.circle.2point` | Sketch > Create: the Center Diameter Circle button's menu | 2-Point Circle (§5.3) | FUSION-REFERENCE §5.3 |
| 2-Tangent Circle | `sketch.circle.2tangent` | Sketch > Create: the Center Diameter Circle button's menu | 2-Tangent Circle (§5.3); JJ CAD takes lines only (plan departure 13; backlog P4) | FUSION-REFERENCE §5.3 (lines only: UNCONFIRMED) |
| 3-Point Circle | `sketch.circle.3point` | Sketch > Create: the Center Diameter Circle button's menu | 3-Point Circle (§5.3) | FUSION-REFERENCE §5.3 |
| 3-Tangent Circle | `sketch.circle.3tangent` | Sketch > Create: the Center Diameter Circle button's menu | 3-Tangent Circle (§5.3); JJ CAD takes the circle nearest the picks (plan departure 14) | FUSION-REFERENCE §5.3 |
| Coincident | `sketch.constraint.coincident` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Coincident (§9.2) | FUSION-REFERENCE §9.2 |
| Collinear | `sketch.constraint.collinear` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Collinear (§9.2) | FUSION-REFERENCE §9.2 |
| Concentric | `sketch.constraint.concentric` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Concentric (§9.2) | FUSION-REFERENCE §9.2 |
| Curvature | `sketch.constraint.curvature` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Curvature, G2 (§9.2): spline to line and spline to arc only, spline to spline is backlog P2 (plan departure 19) | FUSION-REFERENCE §9.2 (spline to spline: PLANNED, backlog P2) |
| Equal | `sketch.constraint.equal` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Equal, the first pick's size (§9.2, §14.11) | FUSION-REFERENCE §9.2 |
| Fix/UnFix | `sketch.constraint.fix` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Fix / UnFix (§9.2) | FUSION-REFERENCE §9.2 |
| Horizontal/Vertical | `sketch.constraint.horizontal_vertical` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Horizontal/Vertical, one tool, the nearer axis (§9.2, §14.10) | FUSION-REFERENCE §9.2 |
| Midpoint | `sketch.constraint.midpoint` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Midpoint (§9.2); lines only today, arcs are backlog P5 | FUSION-REFERENCE §9.2 (arcs: PLANNED, backlog P5) |
| Parallel | `sketch.constraint.parallel` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Parallel (§9.2) | FUSION-REFERENCE §9.2 |
| Perpendicular | `sketch.constraint.perpendicular` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Perpendicular (§9.2) | FUSION-REFERENCE §9.2 |
| Symmetry | `sketch.constraint.symmetric` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Symmetric (§9.2) | FUSION-REFERENCE §9.2 |
| Tangent | `sketch.constraint.tangent` | Sketch > Constraints: a button; marking menu context list, a sketch open, no tool running when `_valid_for_selection.<locals>.when`; marking menu context list, a sketch tool running when `_valid_for_selection.<locals>.when` | Tangent (§9.2) | FUSION-REFERENCE §9.2 |
| Create Sketch | `sketch.create` | Solid > Create: a button | Create Sketch: Solid tab, first Create button; Fusion also has it on the S wedge outside a sketch, where JJ CAD keeps Delete (§1, §12; plan 1.2) | FUSION-REFERENCE §1 |
| Delete Coincident | `sketch.delete_coincident` | marking menu context list, a sketch open, no tool running when `_has_joint_selected`; marking menu context list, a sketch tool running when `_has_joint_selected` | Delete Coincident on a point's right-click (§12; §6.8 and §14.9) | FUSION-REFERENCE §12 |
| Sketch Dimension | `sketch.dimension` | Sketch > Create: a button; command line alias `D`; key D | Sketch Dimension, D (§10.1) | FUSION-REFERENCE §10.1 |
| Pick Circle/Arc Center/Tangent | `sketch.dimension.center_tangent` | marking menu context list, a sketch tool running when `_offers.<locals>.when` | right-click Pick Circle/Arc Tangent or Center before the placement click (§10.1) | FUSION-REFERENCE §10.1 |
| Diameter to centreline | `sketch.dimension.diametral` | marking menu context list, a sketch tool running when `_offers.<locals>.when` | right-click Diameter to centreline before the placement click (§10.1) | FUSION-REFERENCE §10.1 |
| Driven/Driving | `sketch.dimension.driven` | marking menu context list, a sketch tool running when `_offers.<locals>.when` | right-click Driven / Driving before the placement click (§10.1, §10.3) | FUSION-REFERENCE §10.1 |
| Aligned | `sketch.dimension.lock_aligned` | marking menu context list, a sketch tool running when `_offers.<locals>.when` | right-click Aligned before the placement click (§10.1) | FUSION-REFERENCE §10.1 |
| Horizontal | `sketch.dimension.lock_horizontal` | marking menu context list, a sketch tool running when `_offers.<locals>.when` | right-click Horizontal before the placement click (§10.1) | FUSION-REFERENCE §10.1 |
| Vertical | `sketch.dimension.lock_vertical` | marking menu context list, a sketch tool running when `_offers.<locals>.when` | right-click Vertical before the placement click (§10.1) | FUSION-REFERENCE §10.1 |
| Radius/Diameter | `sketch.dimension.radius_diameter` | marking menu context list, a sketch tool running when `_offers.<locals>.when` | right-click Radius / Diameter before the placement click (§10.1, §14.12) | FUSION-REFERENCE §10.1 |
| Edit Sketch | `sketch.edit` | no on-screen control | Edit Sketch from the Browser's or the timeline's right-click (§1); double-click on the timeline icon is U2 | FUSION-REFERENCE §1 (double-click: UNCONFIRMED U2) |
| Ellipse | `sketch.ellipse` | Sketch > Create: a button; command line alias `EL` | Ellipse (§5.6); JJ CAD adds construction half-axis lines (plan departure 6) | FUSION-REFERENCE §5.6 |
| Extend | `sketch.extend` | Sketch > Modify: a button; command line alias `EX` | Modify > Extend (§6.3): to another curve as drawn or a line's extension (U43), chaining on a second click (U20), an end joined point-to-point or on a fixed curve refused, a point-on-curve hold replaced (U45, chunk 5 decision 11) | FUSION-REFERENCE §6.3 |
| Fillet | `sketch.fillet` | Sketch > Modify: a button; command line alias `F` | Modify > Fillet (§6.1, §14.2): two curves, the Radius box or the radius handle, Enter; the radius carries to the next pair (U35); parallel lines and a corner point refused (U19); a dimension on a filleted line kept (chunk 5 decision 4; plan departure 44) | FUSION-REFERENCE §6.1 |
| Finish Sketch | `sketch.finish` | marking menu S (bottom) wedge, a sketch open, no tool running; marking menu S (bottom) wedge, a sketch tool running; the Sketch tab's right end (the finish button, accent colour) | Finish Sketch at the right end of the Sketch tab in the accent colour; the S wedge while a sketch is open (§1, §12; plan 1.2) | FUSION-REFERENCE §1 |
| Line | `sketch.line` | Sketch > Create: a button; command line alias `L`; key L | Line, L (§5.1) | FUSION-REFERENCE §5.1 |
| Look At | `sketch.look_at` | no on-screen control | Look At in the Sketch Palette: the camera faces the sketch plane (§2.1) | FUSION-REFERENCE §2.1 |
| OK | `sketch.ok_tool` | marking menu E (right) wedge, a sketch tool running | the E wedge reads OK while a command runs (§12) | FUSION-REFERENCE §12 |
| Point | `sketch.point` | Sketch > Create: a button; command line alias `PO` | Point (§5.10; Esc exits U16) | FUSION-REFERENCE §5.10 |
| Circumscribed Polygon | `sketch.polygon` | Sketch > Create: a button; Sketch > Create: the Circumscribed Polygon button's menu; command line alias `POL` | Circumscribed Polygon (§5.5; one composite constraint U14; plan departures 7 and 20) | FUSION-REFERENCE §5.5 |
| Edge Polygon | `sketch.polygon.edge` | Sketch > Create: the Circumscribed Polygon button's menu | Edge Polygon (§5.5) | FUSION-REFERENCE §5.5 |
| Inscribed Polygon | `sketch.polygon.inscribed` | Sketch > Create: the Circumscribed Polygon button's menu | Inscribed Polygon (§5.5) | FUSION-REFERENCE §5.5 |
| 2-Point Rectangle | `sketch.rectangle` | Sketch > Create: a button; Sketch > Create: the 2-Point Rectangle button's menu; command line alias `REC`; key R | 2-Point Rectangle, R (§5.2; its constraint set U13) | FUSION-REFERENCE §5.2 |
| 3-Point Rectangle | `sketch.rectangle.3point` | Sketch > Create: the 2-Point Rectangle button's menu | 3-Point Rectangle (§5.2; constraint set U13) | FUSION-REFERENCE §5.2 |
| Center Rectangle | `sketch.rectangle.center` | Sketch > Create: the 2-Point Rectangle button's menu | Center Rectangle (§5.2; no symmetric constraint U13) | FUSION-REFERENCE §5.2 |
| Show Dimensions | `sketch.show_dimensions` | no on-screen control | the Browser's right-click Show Dimensions on a finished sketch (§1, the row added 2026-10-22) | FUSION-REFERENCE §1 |
| Center to Center Slot | `sketch.slot` | Sketch > Create: a button; Sketch > Create: the Center to Center Slot button's menu; command line alias `SLOT` | Center to Center Slot (§5.7) | FUSION-REFERENCE §5.7 |
| 3-Point Arc Slot | `sketch.slot.3point_arc` | Sketch > Create: the Center to Center Slot button's menu | 3-Point Arc Slot (§5.7; one badge on the path arc, plan departure 21) | FUSION-REFERENCE §5.7 |
| Center Point Slot | `sketch.slot.center_point` | Sketch > Create: the Center to Center Slot button's menu | Center Point Slot (§5.7) | FUSION-REFERENCE §5.7 |
| Center Point Arc Slot | `sketch.slot.center_point_arc` | Sketch > Create: the Center to Center Slot button's menu | Center Point Arc Slot (§5.7; plan departure 21) | FUSION-REFERENCE §5.7 |
| Overall Slot | `sketch.slot.overall` | Sketch > Create: the Center to Center Slot button's menu | Overall Slot (§5.7) | FUSION-REFERENCE §5.7 |
| Fit Point Spline | `sketch.spline` | Sketch > Create: a button; command line alias `SPL` | Fit Point Spline (§5.8; Esc drops it, U16 confirmed 2026-10-20) | FUSION-REFERENCE §5.8 |
| Toggle Curvature Display | `sketch.spline.comb` | marking menu context list, a sketch open, no tool running when `has_one_spline`; marking menu context list, a sketch tool running when `has_one_spline` | Toggle Curvature Display (§5.8); fixed comb density and scale (plan departure 29; backlog P3) | FUSION-REFERENCE §5.8 |
| Activate Curvature Handle | `sketch.spline.curvature_handle` | marking menu context list, a sketch open, no tool running when `on_handle`; marking menu context list, a sketch tool running when `on_handle` | Activate / Deactivate Curvature Handle (§5.8; plan departure 26) | FUSION-REFERENCE §5.8 |
| Insert Fit Point | `sketch.spline.insert_fit_point` | marking menu context list, a sketch open, no tool running when `has_one_spline`; marking menu context list, a sketch tool running when `has_one_spline` | Insert Fit Point on a spline's right-click (§5.8; plan departure 28) | FUSION-REFERENCE §5.8 |
| Close Spline | `sketch.spline.open_close` | marking menu context list, a sketch open, no tool running when `has_one_spline`; marking menu context list, a sketch tool running when `has_one_spline` | Close Spline / Open Spline on a spline's right-click (§5.8; plan departure 27) | FUSION-REFERENCE §5.8 |
| Text | `sketch.text` | Sketch > Create: a button; command line alias `T` | Text, T (§5.11; literal string and height parameter, plan departures 9 and 32) | FUSION-REFERENCE §5.11 |
| Text | `sketch.text.dialog` | a command dialog in the Command panel (right dock) | the Text dialog (§5.11, SKT-REF-TEXT-DIALOG); JJ CAD shows it in the Command panel (plan departure 32) | FUSION-REFERENCE §5.11 |
| Edit Text | `sketch.text.edit` | a command dialog in the Command panel (right dock); marking menu context list, a sketch open, no tool running when `has_one_text`; marking menu context list, a sketch tool running when `has_one_text` | Edit Text by double-click or right-click (§5.11 as changed 2026-10-21; plan departure 32(h)) | FUSION-REFERENCE §5.11 |
| Explode Text | `sketch.text.explode` | marking menu context list, a sketch open, no tool running when `has_one_text`; marking menu context list, a sketch tool running when `has_one_text` | Explode Text (§5.11); fixed lines and B-splines joined end to end (plan departure 10; backlog P18 built) | FUSION-REFERENCE §5.11 |
| Normal / Construction | `sketch.toggle_construction` | key X; marking menu context list, a sketch open, no tool running when `_has_entity_selected`; marking menu context list, a sketch tool running when `_has_entity_selected` | Normal / Construction, X (§2.4, §11) | FUSION-REFERENCE §2.4, §11 |
| Toggle Driven | `sketch.toggle_driven` | marking menu context list, a sketch open, no tool running when `_has_dimension_selected`; marking menu context list, a sketch tool running when `_has_dimension_selected` | Toggle Driven / Toggle Driving on a dimension's right-click (§10.3, §12) | FUSION-REFERENCE §10.3 |
| Trim | `sketch.trim` | Sketch > Modify: a button; command line alias `TR`; key T | Modify > Trim, T (§6.2, §14.15): the piece to the nearest curves as drawn (chunk 5 decision 7), the cut ends joined by a point-on-curve coincident with its badge (U42, U46), a press-drag stroke; the red highlight is plan departure 39 | FUSION-REFERENCE §6.2 |
| Box | `solid.box` | no on-screen control | Create > Box (Phase 4); today a registered command with no button, used by the sample document and the tests | PLANNED: Phase 4 |
| Fillet | `solid.fillet` | no on-screen control | Modify > Fillet (Phase 4); today a registered command with no button, used by the sample document and the tests | PLANNED: Phase 4 |
| Back | `view.back` | key Ctrl+2 | Back view; Ctrl+2 as above | UNCONFIRMED |
| Benchmark | `view.benchmark` | no on-screen control | none: a JJ CAD development aid (the one-million-triangle benchmark, ROADMAP Phase 1) | BUILT (JJ CAD addition) |
| Bottom | `view.bottom` | key Ctrl+6 | Bottom view; Ctrl+6 as above | UNCONFIRMED |
| Command line | `view.command_line` | App bar (right) > View: the View button's menu | none: a JJ CAD addition, Fusion has only the S search (§16; plan departure 1) | BUILT (JJ CAD addition) |
| Fit | `view.fit` | key F6; marking menu NE wedge, a sketch open, no tool running; marking menu NE wedge, a sketch tool running; marking menu NE wedge, outside a sketch | Fit on the navigation bar; the NE wedge is a JJ CAD placement (§12 lists no Fit wedge; U33) | UNCONFIRMED (U33) |
| Frame rate | `view.fps` | App bar (right) > View: the View button's menu | none: a JJ CAD development aid (the frame-rate readout) | BUILT (JJ CAD addition) |
| Front | `view.front` | key Ctrl+1 | Front view; Ctrl+1 is SolidWorks' key, Fusion's default preset has none (`jjcad/plugins/viewer/__init__.py`, STANDARD_VIEWS) | UNCONFIRMED |
| Home | `view.home` | marking menu NW wedge, a sketch open, no tool running; marking menu NW wedge, a sketch tool running; marking menu NW wedge, outside a sketch | the ViewCube's Home (outside the reference); the NW wedge is a JJ CAD placement (U33) | UNCONFIRMED (U33) |
| Isometric | `view.iso` | key Ctrl+7 | Isometric (Home) view; Ctrl+7 as above | UNCONFIRMED |
| Isolate | `view.isolate` | marking menu SW wedge, a sketch open, no tool running; marking menu SW wedge, a sketch tool running; marking menu SW wedge, outside a sketch | Isolate in the context list (§12); the SW wedge is a JJ CAD placement (U33) | UNCONFIRMED (U33) |
| View | `view.layout_menu` | App bar (right) > View: the menu button (opens its menu only) | Unknown: check docs/research/fusion-sketcher-reference.md (Fusion's panel show/hide is outside it) | UNCONFIRMED |
| Left | `view.left` | key Ctrl+3 | Left view; Ctrl+3 as above | UNCONFIRMED |
| Look At | `view.look_at` | marking menu SE wedge, a sketch open, no tool running; marking menu SE wedge, a sketch tool running; marking menu SE wedge, outside a sketch | Look At on a face (the Browser's right-click Look At, §1); as a ring item UNCONFIRMED (§12, U33) | UNCONFIRMED (U33) |
| Orbit | `view.orbit` | key F4 | Orbit; F4 is Fusion's Inventor key preset (`jjcad/plugins/viewer/__init__.py`, the navigation comment) | UNCONFIRMED |
| Pan | `view.pan` | key F2 | Pan; F2 is Fusion's Inventor key preset (same comment) | UNCONFIRMED |
| Reset layout | `view.reset_layout` | App bar (right) > View: the View button's menu | Reset to Default Layout, which also brings a minimized Sketch Palette back (the departure 36 note in docs/PHASE2-PLAN.md, from an Autodesk staff forum answer); the rest of Fusion's layout handling is outside the reference | UNCONFIRMED |
| Right | `view.right` | key Ctrl+4 | Right view; Ctrl+4 as above | UNCONFIRMED |
| Browser | `view.show_browser` | App bar (right) > View: the View button's menu | Unknown: check docs/research/fusion-sketcher-reference.md (Fusion's Browser show/hide is outside it) | UNCONFIRMED |
| Command panel | `view.show_command_panel` | App bar (right) > View: the View button's menu | Unknown: check docs/research/fusion-sketcher-reference.md (Fusion's dialog panel has no show/hide in it) | UNCONFIRMED |
| Sketch Palette | `view.sketch_palette` | App bar (right) > View: the View button's menu | none: Fusion's palette is minimized and expanded from its title bar, which JJ CAD has too; the View menu entry is a JJ CAD backup (plan departure 36 as changed) | BUILT (JJ CAD addition, departure 36) |
| Top | `view.top` | key Ctrl+5 | Top view; Ctrl+5 as above | UNCONFIRMED |
| Zoom | `view.zoom` | key F3 | Zoom; F3 is Fusion's Inventor key preset (same comment) | UNCONFIRMED |

102 commands: 4 BUILT, 73 FUSION-REFERENCE, 2 PLANNED, 23 UNCONFIRMED.
<!-- kb:generated end:parity-table -->

## What the table does not cover

- Behaviours that are not commands: snapping and inference (reference §2.3, §9.3), the palette options (§2.1), visual states (§3), the mechanics shared by every tool (§4), selection (§8), the value boxes (§4, §10.1). Their labels are in [03-command-reference-a.md](03-command-reference-a.md) (section 4) and [02-ui-map.md](02-ui-map.md).
- Fusion features with no JJ CAD command at all: the modify tools (fillet, trim, extend, break, offset, scale, move/copy; reference §6, Phase 2 chunk 5), mirror and patterns (§7, chunk 5), project and include (§7, Phase 4), DXF and SVG (chunk 6). They are **PLANNED** in `ROADMAP.md` (Phase 2) and `docs/PHASE2-PLAN.md` (chunks 5 and 6), and the Fusion details JJ CAD will follow are in the backlog.
- The Phase 1 shell (file commands, the View menu, the layout, the standard views) has no behaviour reference yet; the backlog's "Later phases" section says each later phase gets one before planning.