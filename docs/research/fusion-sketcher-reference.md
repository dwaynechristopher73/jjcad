# Fusion sketch environment: behaviour reference for the JJ CAD Phase 2 sketcher

Written 2026-10-17 from Autodesk's public Fusion help, the Fusion blog, the official shortcut list, Autodesk University handouts, Autodesk forum answers (staff replies weighted highest) and third-party tutorials. Everything is paraphrased; no Autodesk text, screenshots or icons are reproduced. Icon glyphs are described in words.

**How to read this.** Each row is a behaviour the JJ CAD sketcher should reproduce. **UNCONFIRMED** marks a behaviour no public source settled, or where sources disagree; build the most likely reading but treat it as a question for Dwayne's hands-on check, not a fact. Section 15 collects every UNCONFIRMED item. Section 16 lists ROADMAP Phase 2 features that have no Fusion equivalent, so Fusion is not the reference for them.

Scope follows `ROADMAP.md` Phase 2: line, arc, circle, ellipse, spline, rectangle, polygon, slot, point, text; offset, trim, extend, fillet, mirror, pattern; the eleven constraints plus Fusion's collinear and curvature; dimensions with expressions and parameters; construction geometry and the sketch palette; snaps.

---

## 1. Entering and exiting a sketch

| Behaviour | Fusion |
|---|---|
| Start a sketch | Design workspace, Solid tab, first button of the Create group ("Create Sketch"). Also the bottom wedge of the marking menu. No default key. |
| Plane pick | After the command starts, the user picks one of the three origin planes, a construction plane, or a planar face of a body. The command waits for that pick. |
| Shortcut from the modelling environment | Pressing a sketch tool key (L, C, R, …) with no sketch open starts a new sketch, asks for a plane, then opens that tool. |
| Camera on entry | With the preference "Auto look at sketch" on, the camera turns to face the plane square-on and goes orthographic. Default state of that preference: UNCONFIRMED (user reports suggest on). The Look At button in the palette does the same on demand. |
| What appears | A contextual **Sketch** toolbar tab (Create, Modify, Constraints, Inspect, Insert, Select groups, **Finish Sketch** at the right end, drawn in the accent colour to signal the temporary mode); the **Sketch Palette** docked on the right; grid, origin and in-plane axes drawn on the plane; a new Sketch node in the Browser under the component's "Sketches" folder (folder name UNCONFIRMED) and a sketch feature in the timeline. Auto-named Sketch1, Sketch2… |
| Edit an existing sketch | Right-click the sketch in the Browser or the timeline, Edit Sketch. Selecting a sketch (or one of its curves) before Create Sketch edits that sketch instead of making a new one. Double-click on the timeline icon: UNCONFIRMED. |
| Finish | **Finish Sketch** on the Sketch tab (right end) and in the marking menu's Sketch wedge. No default key; users assign one. Also present in the palette in older builds: UNCONFIRMED for current builds. |
| Esc with no command | Clears the selection only. It never leaves the sketch. |
| Starting a 3D tool mid-sketch | Pressing E (Extrude) finishes the sketch and runs Extrude with the sketch's profiles available. Other Solid tools: UNCONFIRMED but likely the same. |
| Camera on finish | Returns to the pre-sketch view only when "Auto look at sketch" is on (Autodesk support, hedged): UNCONFIRMED. |
| Empty sketch on finish | Kept in the timeline and Browser (must be deleted by hand). Based on a 2015 report, current builds UNCONFIRMED. |
| Auto hide | Preference "Auto hide sketch on feature creation" (default on): the first feature that consumes a sketch hides it. A sketch the user re-shows stays shown. |
| Browser right-click on a sketch (outside edit) | Edit Sketch, Show/Hide Profile, Show Dimensions, Show/Hide Projected Geometry, Show/Hide Construction Geometry, Show/Hide Sketch, Redefine Sketch Plane, Look At. |
| A finished sketch in the design (added 2026-10-22, session 4f) | Its dimensions show only once the Browser's right-click Show Dimension turns them on (Autodesk's Fusion blog post on viewing sketch dimensions outside sketches, and its support article on displaying dimensions on a 3D model); the palette's Show Dimensions is for inside the sketch. Its unshared points (free ends) show in the design, and the sketch's own palette Show Points hides them there: a per-sketch setting turned off by editing the sketch (an Autodesk community manager's forum answer on the dots an inserted DXF leaves). Points shared by two or more curves show only when selected (a moderator's answer). |

---

## 2. Sketch palette, grid, snapping, construction geometry

### 2.1 Palette options

| Option | Effect | Default |
|---|---|---|
| Linetype: Normal / Construction / Centerline | Sets the linetype for new geometry, or converts the selection. Construction never bounds a profile. Centerline is dashed but still bounds profiles and serves Revolve and symmetry. | Normal |
| Look At | Turns the camera to face the sketch plane. | button |
| Sketch Grid | Show or hide the grid on the plane. | on (UNCONFIRMED) |
| Snap | Snap the cursor to the grid (grid snap only; object snapping is separate and always on). Snaps to the invisible grid even with the grid hidden. | UNCONFIRMED |
| Slice | Section away bodies in front of the sketch plane. | off (UNCONFIRMED) |
| Show Profile | Shade closed profiles; off also disables profile picking and skips the profile computation. | on |
| Show Points | Show sketch points (endpoints). | on (UNCONFIRMED) |
| Show Dimensions | Show sketch dimensions while editing. | on (UNCONFIRMED) |
| Show Constraints | Show constraint badges. Point-to-point coincident badges show only when the point is selected. | on (UNCONFIRMED) |
| Show Projected Geometries | Show projected geometry. | on (UNCONFIRMED) |
| Show Construction Geometries | Show construction geometry (newer option). | on (UNCONFIRMED) |
| 3D Sketch | Lets lines and splines leave the plane and snap to 3D geometry. Off forces every pick onto the plane. Turning it on disables "Auto project edges on reference". | off |
| Feature Options | Appears only while a create tool is active; switches the tool's sub-type without leaving the command (rectangle, circle, arc, polygon, slot, line types, spline degree). | per tool |

Older builds also carried a Constraints section with Fix/UnFix in the palette.

### 2.2 Grid

- Two independent grids: the **sketch grid** (palette toggle) and the **layout grid** of the navigation bar's Grid and Snaps menu (Layout Grid, Layout Grid Lock, Snap to Grid, Incremental Move, Grid Settings, Set Increments).
- Grid Settings: **Adaptive** (default: spacing and subdivisions change with zoom) or **Fixed** with a major spacing length and a minor subdivision count. Autodesk's "How to edit your grid spacing in Fusion" (read 2026-11-09): "On the navigation toolbar in Autodesk Fusion (across the bottom), select the Grids and Snaps menu." "Select Grid Settings." "Change from Adaptive or Fixed."; for Fixed, "set major grid spacing length, and the amount of subdivisions that are needed." The dialog's field labels, defaults and whether the settings are kept with the design are not on the page (U101).

### 2.3 Object snapping and inference

- There is no AutoCAD-style OSNAP mode set. Hovering near existing geometry shows small blue snap markers (endpoint, midpoint, centre, on-curve, intersection) and dashed blue tracking lines for alignment. Clicking while a marker shows creates the matching constraint (coincident, midpoint, horizontal/vertical, tangent…).
- Holding **Ctrl** while clicking or drawing suppresses all inference and snapping for that pick (confirmed by Autodesk blog, learn pages and a Strater handout).
- Holding **Shift** forces a coincident snap to a line or arc midpoint, and in the Line tool makes a line tangent to a clicked circle.
- Hovering over a curve for a moment adds it to the inference set so parallel and perpendicular hints appear for it.
- **The sketch origin** (added 2026-10-22, session 4g): a point of every sketch that cannot be deleted or unlinked, drawn only when selected (an Autodesk engineering director's answer in the forums.autodesk.com thread "Unfixed Origin? Is This Possible?", 2020). Sketch tools snap to it like any point; a line started there is a separate end joined to it by a Coincident, so that end is fixed at once (the line turns black at that end; a forum expert in the same thread) and cannot be dragged away until the Coincident is deleted (a 2015 thread on unlocking a sketch point from the origin). Autodesk's support article on not being able to select or snap to the origin (2025) treats it as an ordinary snap point. One 2021 forum report has the origin's snap winning over a circle's centre on the same spot; which wins over another point lying on the origin is not otherwise settled (JJ CAD's reading: departure 38).
- Body edges only snap once projected (manually with P or through the auto-project preferences, section 14).

### 2.4 Construction geometry

- Before drawing: palette Linetype → Construction; everything drawn afterwards is construction.
- After drawing: select, then palette Construction button, or **X** ("Normal / Construction" in the shortcut list), or marking menu Normal/Construction. Toggles both ways.
- Drawn dashed. Colour: help and one school say dashed orange, users describe the normal theme colour: UNCONFIRMED.
- Usable for constraints, dimensions, mirror lines, pattern directions; never a profile boundary.

---

## 3. Visual states

Describe colours by role; JJ CAD picks its own values in `theme.py`.

| State | Look |
|---|---|
| Under-constrained curve | Default sketch colour (blue family). Free endpoints are drawn as hollow/white dots; spline interior fit points grey. |
| Fully constrained curve | Darker/neutral (black in the default environment, white in the grey room). Goes dark per curve as soon as that curve's size and position are fixed, so a sketch is often mixed. |
| Fixed (Fix constraint) | Green. No separate badge. |
| Projected geometry | Purple/magenta, locked to its source; cannot be dragged or trimmed until Break Link. Edges auto-projected by "Auto project geometry on active sketch plane" are deliberately not drawn magenta though selectable. |
| Construction | Dashed (colour UNCONFIRMED, section 2.4). |
| Closed profile | Translucent light fill (blue family; one source says yellow, probably an old theme: UNCONFIRMED). |
| Inference glyphs at the cursor | Blue-cyan markers. |
| Constraint badges | Small light-grey outline pictograms beside the geometry. |
| Driven dimension | Value in parentheses. |
| Expression-driven dimension | Value prefixed "fx:". |
| Conflicting / over-constrained | No red recolouring documented: UNCONFIRMED. Fusion refuses the action instead (section 9.3). |
| Fully constrained sketch | A red padlock overlays the sketch icon in the Browser (not the timeline). Newer builds show a quarter-circle glyph for a not-fully-constrained sketch. An empty sketch counts as constrained. |
| Degrees of freedom | No numeric readout anywhere. Users drag geometry to find free DOF. A hidden text command lists under-constrained points and curves. |

---

## 4. Mechanics shared by every tool

| Mechanic | Behaviour |
|---|---|
| On-canvas input boxes | While placing geometry, value boxes appear at the cursor (length and angle for a line, width and height for a rectangle, diameter for a circle…). The first box takes typed digits immediately; whether it is visibly highlighted first: UNCONFIRMED. |
| Tab | Moves focus to the next box. Tab locks a value **only if the user typed it**; a cursor-derived value is deliberately not locked (Autodesk's Jeff Strater). A small padlock appears beside a locked value. |
| Enter | Commits the typed value; remaining free values follow the cursor until the click. |
| Typed value = dimension | Any typed value becomes a driving dimension on the new geometry. Clicking without typing leaves the geometry unconstrained. |
| Click to place | Help phrases every tool as "enter values, then click to place". |
| Esc mid-command | Exits the tool. Completed entities stay; the rubber-band entity in progress is discarded. One Esc, not two. Whether Esc first clears a typed-but-uncommitted entry: UNCONFIRMED. |
| Tool repeat | Create tools stay active for the next entity (another circle, another rectangle, another dimension) until Esc, Enter, or another tool. Sketch Fillet repeats too: after the first fillet the next two curves picked get the same radius, until Enter or Esc (corrected 2026-10-24; the sources are in 6.1). Dialog tools (Offset, Mirror, Scale, Move/Copy, patterns) are one-shot: OK closes them. |
| Enter with nothing typed | Ends the tool (help: "press Enter to finish"). |
| Repeat last | Top wedge of the marking menu ("Repeat <command>"). Spacebar as repeat: UNCONFIRMED. |
| Navigation mid-command | Wheel zoom, middle-drag pan and Shift+middle orbit all work without leaving the command. |
| Sub-type switch mid-command | Palette Feature Options (section 2.1). |
| Marking menu while a command runs | Left wedge Cancel, right wedge OK. |
| Toolbar while a tool runs (added 2026-10-22, session 4g) | The running tool's own toolbar icon, a default one or one the user pinned, is drawn highlighted while it runs (an Autodesk Fusion SQA engineer's answer, 2022, in the forums.autodesk.com thread "Drawing Workspace Cursor Feedback"; a user in the same thread, 2025). Whether a tool started from a panel's dropdown, with no toolbar icon of its own, lights any button: UNCONFIRMED (U34); Autodesk's suggestion in that thread, to pin the command to get the highlight, implies none. No source has a family's icon turn into its last-used variant: the toolbar is the panel's fixed icons plus the user's pins (Pin to Toolbar from the three dots beside a dropdown entry, drag to reorder, Reset All Toolbar Customization: Autodesk's support article "How to edit the toolbar" and the 2018 "fresh new look" blog post); Feature Options switches the sub-type while a tool runs (2.1). |
| The running tool named | Line, Rectangle, Circle, Arc, Polygon, Slot and Sketch Fillet show no titled dialog (their current help pages: the values are typed on the canvas, the type is switched in Feature Options); Text and Offset have dialogs with OK. Nothing else names the running tool but its highlighted icon (and, by one 2025 user report, a small tool icon beside the cursor). |
| Undo granularity | Ctrl+Z undoes the last sketch action; per-entity granularity UNCONFIRMED. |

---

## 5. Create tools

Keys from the official shortcut list: L Line, R 2-Point Rectangle, C Center Diameter Circle, P Project, D Sketch Dimension, X Normal/Construction, T Trim, O Offset, M Move/Copy, I Measure. No other create tool has a key.

### 5.1 Line (L)

| Click | Result |
|---|---|
| 1 | First endpoint. Boxes: length, angle. |
| 2…n | Each click in empty space ends a segment and starts the next from that point (chain). |
| Press-and-drag from the last endpoint | Tangent arc instead of a line; release places the arc end. Moving the cursor to the other side of the previous segment flips the arc. The chain continues with lines from the arc end. |
| Click the chain's start point | Closes the profile; the chain ends. |
| Click onto existing geometry or a point | Snaps (coincident), ends the chain; the tool stays active for a new first point (Strater). |
| Green check mark at the current endpoint, or double-click | Ends the chain, stays in Line. |
| Esc | Exits the tool. |

- Inferred: coincident on snaps, horizontal/vertical when near an axis, perpendicular when press-dragging away from an existing edge (built with a press-drag from an arc drawing a tangent line, decision 210: U98). The line-to-arc transition writes a tangent constraint: strongly implied, UNCONFIRMED by text.
- Hazard to reproduce faithfully (and the complaint to avoid): a tiny mouse move during a click reads as press-drag and spawns a stray short segment. Use a drag threshold.

### 5.2 Rectangle

| Mode | Click 1 | Click 2 | Click 3 | Boxes |
|---|---|---|---|---|
| 2-Point (R) | corner | opposite corner | — | width, height |
| 3-Point | corner | second corner (sets width and rotation) | height point | distance 1, distance 2 |
| Center | centre | corner | — | width, height |

- Center Rectangle result (Strater): 4 sides, 2 construction diagonals through a centre point, 5 points, parallel/perpendicular/horizontal constraints and coincidents, plus the two typed dimensions. No symmetric constraint (UNCONFIRMED as a rule).
- 2-Point and 3-Point constraint sets: UNCONFIRMED (expect H/V + perpendicular for 2-Point; perpendicular/parallel only for 3-Point).

### 5.3 Circle

| Mode | Sequence | Box |
|---|---|---|
| Center Diameter (C) | centre, then (type diameter or) click | diameter |
| 2-Point | two diameter points | diameter |
| 3-Point | three circumference points | none |
| 2-Tangent | pick two lines, then a point (or type radius) | radius |
| 3-Tangent | pick three lines; circle created | none |

- Tangent modes write tangent constraints: implied, UNCONFIRMED by text. Whether 2-Tangent accepts arcs as well as lines: settled, lines only (decision 211, 2026-11-06: SKT-CREATE-CIRCLES, "select 2 lines" and "select 3 lines"; the API's `SketchCircles.addByTwoTangents` takes two SketchLine); 3-Tangent likewise.

### 5.4 Arc

| Mode | Click 1 | Click 2 | Click 3 | Box |
|---|---|---|---|---|
| 3-Point | endpoint | other endpoint | point on the arc | chord length |
| Center Point | centre | first endpoint (sets radius) | second endpoint (or type angle) | angle |
| Tangent | endpoint on an existing curve | end point (or type radius) | — | radius |

- Tangent Arc requires its first point to sit on existing geometry; a tangent constraint results.
- Center Point sweep direction (CW/CCW) rule and whether 3-Point's bulge preview updates live: UNCONFIRMED (expected: follows cursor travel; yes).

### 5.5 Polygon

| Mode | Sequence |
|---|---|
| Circumscribed | centre → type radius (edge midpoints on this circle) → Tab → sides → move to orient → click |
| Inscribed | centre → type radius (vertices on this circle) → Tab → sides → orient → click |
| Edge | first edge point → length → Tab → angle → click second point → sides → move to choose the side → click |

- Result carries a single composite **polygon constraint** (an API object since 2016) rather than a construction circle plus equal constraints: likely, UNCONFIRMED from help text. Users report no way to re-add it to loose lines; one report of right-click the polygon badge → Edit Polygon to change the side count (not reproduced by others).

### 5.6 Ellipse

Centre → first-axis endpoint (length, Tab, angle) → a point on the ellipse or typed second axis length → repeat; Enter ends.

### 5.7 Slot

| Mode | Clicks | Boxes |
|---|---|---|
| Center to Center | arc centre A, arc centre B, width point | distance, angle, width |
| Overall | outer end A, outer end B, width point | overall length, angle, width |
| Center Point | slot centre, one arc centre, width point | half-length, angle, width |
| 3-Point Arc | centre A, centre B, point on the arc, width point | distance, width |
| Center Point Arc | arc centre, one end centre (radius), other end centre (angle), width | radius, angle, width |

### 5.8 Spline

| Mode | Sequence | Finish |
|---|---|---|
| Fit Point | click through-points one per click; a thin preview shows how the next point reshapes the curve | click the start point (closed), or the green check beside the last point; Enter ends the tool |
| Control Point | optionally set degree 5 (default) or 3 in the palette; click control polygon points | green check; Enter ends |

- Esc in the Spline tool cancels the spline in progress, the whole spline, and exits; Enter and the green check keep it. Source: an Autodesk staff answer in the forums.autodesk.com thread "Sketching bug: Escape and Return behave differently for Lines and Splines" (Esc "cancels the last creation", which for a spline is the whole spline); recorded 2026-10-20 from Dwayne's review (help itself names only the check and Enter).
- Fit-point splines get tangent and curvature handles on selection (drag the handle ends); control-point splines have none. The Fusion API exposes a tangent handle per fit point (`SketchFittedSpline.getTangentHandle`); JJ CAD shows a fit point's handle when that fit point is clicked (Dwayne's review, 2026-10-20; plan departures 25 and 31).
- Right-click on a spline: Open/Close Spline (fit point), Insert Spline Fit Point, Insert Spline Control Point, Toggle Curvature Display (comb) with density and scale settings (the Setup Curvature Display dialog, Autodesk's SKT-CREATE-SPLINES; built by chunk 6b item N17, U99); right-click a handle: Activate/Deactivate Curvature Handle.
- An open fit-point spline whose two end points are merged stays an open spline (added 2026-11-12, chunk 6b item F17). Autodesk's API, `SketchFittedSpline.isClosed` (help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_SketchFittedSpline_isClosed.htm, read on 2026-11-12 through a fetch tool's extraction of the page, the same words on two fetches): the property can be false while the spline is physically closed, which happens when "the start and end points of an open curve are merged"; the curve is then "physically closed but is not periodic" and can have a discontinuity at the joint. The smooth periodic curve comes only from closing it (Open/Close Spline Curve, or a click on the start point while drawing, SKT-CREATE-SPLINES step 5). JJ CAD: the Coincident tool takes a spline's own two ends, the spline keeps a corner at the joint and bounds a profile on its own (Confirm row U109). Close Spline on such a spline closes it (added 2026-11-13, chunk 6b item F25, decision 287; the same page gives no exception for merged ends, and says of setting the property that the spline becomes periodic and stays closed when fit points are deleted): the joint between the two ends goes, the last fit point, which repeats the first, goes with every constraint and dimension that named it now naming the first, and the curve is periodic through the fit points that remain, in one undo step; ends at one place with no joint take the same path; fewer than three fit points left, or a dimension between the two ends, refuses it with the reason said (U109).
- A fit point spline is always degree 5 (added 2026-11-13, decision 291). Sources: an Autodesk employee, jiang_peng, in the forums.autodesk.com thread "What curve monster is created by a 3-point control point spline ?", m-p/9273859: "Please note fit point spline is always degree 5."; Autodesk's help "Spline degree", SKT-REF-SPLINE-DEGREE-CONTROL: degree 5 splines ensure G4 continuity inside the curve, degree 3 splines only G2. JJ CAD's fit point spline is degree 3 (`splines.interpolate`, OCCT's cubic) until Phase 3 chunk 1's first item (backlog P74): a labelled departure, known to be below Fusion.
- Degree cannot exceed points − 1; a degree-5 spline finished after 4 points is degree 3. Changing degree adds or removes control points.
- Start a spline by press-dragging from a line/arc endpoint: tangent constraint forms when the spline completes.

### 5.9 Conic curve

Start, end, apex, then drag or type Rho (0 < Rho < 1). Low Rho is elliptical, 0.5 parabolic, high hyperbolic (thresholds as Fusion documentation: UNCONFIRMED).

### 5.10 Point

Click to place; snapping gives coincident; repeats until Enter (Esc UNCONFIRMED but assumed). Points are construction geometry (hole centres, plane and axis references).

### 5.11 Text

- Type: **Text** or **Text On Path**. Text: two clicks for opposite corners of a frame (not a drag), rotate by manipulator or angle box; clicking a snap point on the frame moves the rotation pivot. Dialog: text string (quoted; parameters can be concatenated with +), font, bold/italic, height, character spacing %, flip H/V, horizontal and vertical alignment. A text model parameter is created on OK.
- Text On Path: pick a sketch curve; above/below; Fit to Path spreads letters evenly; updates with the path. Also right-click a curve → Text On Path.
- The frame is sketch geometry: it can be dimensioned and constrained.
- Explode Text (right-click) converts to fixed ordinary geometry; the text is no longer editable.
- Edit Text opens by double-clicking the text or from its right-click list. Source: the forums.autodesk.com thread "Editing text causing crash" (forums.autodesk.com/t5/fusion-support-forum/editing-text-causing-crash/m-p/12880848), where users open Edit Text both ways; recorded 2026-10-21 from Dwayne's review (plan departure 32(h) changed).
- Un-exploded text is directly selectable as an Extrude profile. Whether letters take part in ordinary profile detection with surrounding geometry: UNCONFIRMED. Older single-click placement: UNCONFIRMED.

---

## 6. Modify tools

General pattern: Trim, Extend and Break are hover-preview, click-commit, stay active until Enter/Esc. Fillet has no titled dialog (its radius is typed on the canvas) and stays active until Enter/Esc, the radius carried to the next pair (6.1; corrected 2026-10-24). Offset, Scale, Move/Copy, Mirror and the patterns open a small dialog and are one-shot (OK closes). Mirror and the patterns sit in **Create**, not Modify.

### 6.1 Fillet

- Pick curve 1 → pick curve 2 (preview appears once the cursor is over the second valid curve, initial radius proportional to the smaller curve) → drag the radius handle or type the radius → Enter.
- Result: arc + two tangent constraints + two coincidents + a radius dimension; the lines are trimmed back to the arc.
- Fails when a line crosses a full circle (trim first). Parallel lines and picking a corner vertex instead of two curves: corrected 2026-11-05 (chunk 6b item N6): Autodesk's help lists both: "You can create fillets between:" "2 intersecting lines", "A point at 2 intersecting lines", "2 parallel lines", "A line and an arc that intersect", "2 circular arcs that intersect" (`SKT-SKETCH-MODIFY-TOOLS.htm`); JJ CAD takes neither yet (U19, backlog row P46). Control-point splines of degree 3 do not get the tangent constraints.
- The tool repeats (added 2026-10-24, correcting the one-shot reading of 4 and 14): it stays active after the first fillet, the next two curves picked are filleted at once with the same radius, and Enter with nothing typed, or Esc, ends it. Sources: Autodesk's help page SKT-ADD-FILLETS (drag the radius handle or type a radius; "To end the tool, press Enter."), and Jeff Strater of Autodesk in the forums.autodesk.com thread on a rectangle with round corners, who fillets "the other two lines for the second corner of the same size" in the same command. Strater picks two lines, so the corner-vertex pick stays unsupported (U19).
- Added 2026-10-24 (decisions 13 and 14 of chunk 5, Dwayne): three details of the built tool have no Autodesk source and are Confirm rows with the built behaviour as the expectation: the first radius offered is a fifth of the smaller curve, halved while it does not fit (U48); while a pair is pending a click that is not on the radius grip does nothing, Enter makes the fillet, Esc drops it (U49); the radius dimension's text sits just outside the arc on the line from the centre through the arc's middle (U50). A fixed curve is refused with a plain message, nothing changed, one rule with Extend's (6.3; Fusion's Fix "locks the geometry in place"; no source on Fillet itself): U51. Whether an exploded letter's B-spline fillets cleanly is measured by a test, not assumed (decision 14).

### 6.2 Trim (T)

- Hover: the portion that would be removed highlights red. Click: removed to the nearest intersections with other curves as drawn (corrected 2026-10-24, below). Press-and-drag across several segments trims each one in a stroke. Enter ends; Esc also ends (UNCONFIRMED in help, standard).
- No intersection: the whole curve is deleted (an isolated circle vanishes).
- Lines meeting only at endpoints cannot be trimmed. Geometry in other sketches must be projected first. Projected (linked) geometry cannot be trimmed until Break Link.
- Dimensions and offset constraints on the trimmed entity are removed (user report, unanswered by staff).
- Corrected 2026-10-24 (decisions 6 and 7 of chunk 5, Dwayne, each checked against Autodesk's own words), replacing "removed to the nearest **extended** intersections": Trim cuts only where another curve is drawn; a crossing on another curve's extension does not count. Sources: Autodesk's help page SKT-TRIM-EXTEND ("Click geometry to trim to the next intersection."; "If no intersection exists, the sketch geometry is deleted."), and Brian Ekins of Autodesk in the forums.autodesk.com thread "Possible bug in trim" ("The trim operation finds all entities that intersect the entity you want to trim"). The cut end is joined to the curve it stopped at: the Fusion API's `SketchCurve.trim`, parameter `createConstraints`: "Constraints are created by default." Which constraint is not named there: U42 (a point-on-curve coincident).
- Added 2026-10-24 (decision 10 of chunk 5, Dwayne, correcting decision 6's "badge-less"): that join is an ordinary point-on-curve coincident drawn with its badge, as one the user makes (9.2, the Coincident row: point-on-curve "L elbow with a dot", point-to-point no badge). The hollow free-end dot stays on the cut end, because 14.9 ties the dot to point-to-point joins and no source says what Fusion draws on an end that slides on a curve: U46.

### 6.3 Extend

- Hover near the end to extend: the extension previews red. Click accepts; extends to the nearest extended intersection; nothing happens with no boundary. Chaining to the next boundary on a second click: UNCONFIRMED.
- Added 2026-10-24 (decisions 6, 7 and 9 of chunk 5, Dwayne, each checked against Autodesk's own words): the extension reaches the nearest crossing with another curve as drawn, or with a line's infinite extension (a *virtual intersection*); the extensions of arcs, circles, ellipses and splines do not count. Sources: Autodesk's help page SKT-TRIM-EXTEND ("Click geometry to extend to the next intersection."; "If no intersection exists, you cannot extend the sketch geometry."); Jeff Strater of Autodesk in the forums.autodesk.com threads "extend tool in sketch" ("Fusion uses virtual intersections in Extend."; "the virtual intersections are not limited by proximity"; "I don't think we do virtual intersections to arcs/splines") and "Extend tedium" ("This is where we extend to the infinite extension of another curve in the sketch."). Strater's "I don't think" is not a flat statement: U43. The extended end is joined to the curve it reached (the Fusion API's `SketchCurve.extend`, `createConstraints`: "Constraints are created by default"; U42). An end joined to another curve's end (a corner) and any end of a fixed curve are refused; an end held only by an earlier Trim's or Extend's join is extended, that join replaced: no Autodesk source, U45 (reworded the same day, below). The API also says "If the extend joins a curve to another, the two original curves are deleted and a new curve is returned" (a collinear meeting merges the curves): backlog P24, not built in Phase 2 chunk 5.
- Corrected 2026-10-24 (decisions 10 and 11 of chunk 5, Dwayne): the join at the extended end carries its point-on-curve badge (6.2's note, U46), and one rule decides which ends move, with no "who made it": an end joined point-to-point to anything (another curve's end, a point, a centre, the origin) and any end of a fixed curve are refused with a plain message; an end whose holds are only point-on-curve coincidents, the user's or Trim's or Extend's, is extended and each of them replaced by one to the new target, the status bar naming what was replaced (JJ CAD's plain-English message, plan departure 41). No Autodesk source: U45 as reworded.
- Added 2026-11-11 (chunk 6b item N28, backlog P24): the API's Return Value words are built: "If the extend joins a curve to another, the two original curves are deleted and a new curve is returned" (a line reaching a collinear line, an arc reaching an arc of its own circle, before any crossing: one curve) and "If an arc is extended so as to become a circle, the original arc is deleted and a new circle is returned" (an arc that comes round to a curve at its own other end). What the words do not say is Confirm row U106.

### 6.4 Break

- Hover shows where the curve will split; click splits at its intersections with other curves (a crossed circle becomes arcs). Breaking at an arbitrary point without crossing geometry: UNCONFIRMED (one report suggests not). Shift-click selects several.
- Added 2026-10-24 (decisions 7 and 8 of chunk 5): Break, like Trim, splits only where another curve is drawn (6.2's sources); help SKT-BREAK says only "where it intersects other sketch geometry". What a broken circle's arcs carry is not in any Autodesk source: U44 (joined end to end, each with the circle's own constraints, its diameter on the first).
- Added 2026-10-24 (decision 12 of chunk 5, Dwayne): the Shift-click set is broken by the next plain click together with the curve clicked, or by Enter, which then ends the tool. Source: Autodesk's help page SKT-BREAK ("Click to break the geometry."; "To end the tool, press Enter."). Which click breaks the set is not said there: U47.

### 6.5 Offset (O)

- Dialog opens → click a curve, chain or profile (whole connected chain auto-selected; "Chain Selection" checkbox in the older dialog) → Direction: One Side / Two Sides / Symmetric (late-2024 dialog) → type distance or drag the handle → OK. A negative distance or the Flip button changes side; the side cannot be flipped by editing the dimension later.
- Result: offset curves + an offset distance dimension + an **offset constraint badge** linking copy to source. Delete the badge to detach completely; delete only the dimension to keep the link but free the distance; right-click the badge → Add Offset Dimension to restore it. Edit by double-clicking the dimension.
- One connected chain per command; separate loops need separate commands. Chain selection breaks across linked projected curves (untick Projection Link). Near an ellipse's axes the result is a true ellipse, elsewhere an equidistant oval. Offsetting construction geometry: UNCONFIRMED.
- Built 2026-10-24 (chunk 5 item 5, as the register's expectations say): a construction chain offsets to a construction copy (U21); an ellipse's or a spline's copy is a fit-point spline through equidistant points (U41). The one case JJ CAD refuses with a message where this section names no exception: an outward offset of a convex corner between a spline (or an elliptical arc) and a neighbour, since a spline has no extension for the corner to meet on (backlog P25, open to the Phase 2 close-out audit). Where this section is silent JJ CAD built: the dimension between the first source's middle and its copy, the badge midway between the chains, a chain stopped at a branch (docs/status/phase-2-chunk-5.md, "Session 2c hand-off", (t) to (z)).
- 2026-10-25 (chunk 5 decisions 16 and 17): the spline corner stays refused with its message until the Phase 2 close-out audit researches Fusion's corner rule, since this section names none (P25); the three built behaviours this section is silent on are register rows U52 (an ellipse's or a spline's copy follows its source exactly and cannot be dragged on its own), U53 (a chain stops at a branch and at a free end) and U54 (where the dimension and the badge sit).
- Added 2026-11-13 (chunk 6b item F21, decision 282): the offset badge stands clear of its dimension's text. Autodesk's help SKT-OFFSET says only that "The offset geometry, offset distance dimensions, and offset constraints display in the canvas." and that the glyph is deleted or right-clicked "in the canvas"; no page or picture places the glyph beside the dimension (read 2026-11-13, S172). Built: the badge keeps its curve and moves along it to the nearest place clear of its own dimension's text, inside its curve's length; what no page says stays Confirm row U54.
- Added 2026-11-11 (chunk 6b item N29, backlog P25, decision 213): the outside of a convex corner next to a spline (or an elliptical arc) is built. Autodesk's pages name no rule for a sketch offset's corner: help SKT-OFFSET says nothing of corners, gaps or splines, and the API's `OffsetConstraintInput`, `OffsetConstraint`, `GeometricConstraints.createOffsetInput` and `addOffset2` and the retired `Sketch.offset` have no corner setting (`files/fusion_*.htm`, read 2026-11-11 by session PL23's research reader). The API's `OffsetCornerTypes` belongs to the wire-body offset (a Circular, a Linear and an Extended fill for the gap an outward offset leaves at a corner; no page ties it to a sketch), and `OffsetConstraintInput.isTopologyMatched` ("Specifies if the offset curves must match the topology of the original curves.") is true by default. Built to decision 213: the two offset curves are carried on until they meet at a sharp corner, the spline's offset straight on along its end tangent, one copy per source. What no page says is Confirm row U107.

### 6.6 Sketch Scale

Pick entities → pick the scale centre point → type a factor or drag the handle → OK/Enter. Dialog field labels: UNCONFIRMED.

### 6.7 Move/Copy (M)

- Dialog: Move Object (Sketch Objects when in a sketch), Move Type (Free Move, Translate, Rotate, Point to Point, Point to Position), Set Pivot, Create Copy. A manipulator (arrows, rotate rings) appears on the selection.
- Constraints are honoured for Translate (same as drag). **Rotate removes constraints that would forbid the rotation** (by design, Autodesk engineering); constraints between members of the selection are kept.
- Moving part of an under-constrained sketch distorts it; window-select everything to move intact.

### 6.8 Delete

- Del key or marking menu on selected entities. Attached constraints and dimensions go with the entity: UNCONFIRMED by docs, consistent with trim behaviour.
- Delete a constraint: with Select active, click the badge, Del (or right-click → Delete). Badges may hide until the curve is hovered/selected; symmetry badges can sit far from the entities. A constraint cannot be suppressed, only deleted. Point-to-point coincident has no badge: select the point, right-click → Delete Coincident.
- Delete a dimension: select it, Del. Users often hit the dimension when aiming for a badge; keep badge hit-boxes generous.

### 6.9 Direct drag (no tool active)

- Left-drag an under-constrained curve or point: the solver moves it honouring constraints. Dragging a line or a point stretches that element (the rectangle deforms) rather than translating the shape; Move/Copy translates.
- Fully constrained geometry does not move. An endpoint coincident with the origin cannot be dragged away.
- Circle edge drag (radius) vs centre drag (translate): UNCONFIRMED for Fusion.
- A point dragged on top of another point is merged with it (added 2026-11-13, chunk 6b item F24, decision 287). Autodesk's API, `SketchPoint.merge` (fusion_SketchPoint_merge.htm, read 2026-11-13): "Merges the input sketch point into this sketch point."; "This is the equivalent of dragging a sketch point on top of another sketch point in the user interface." JJ CAD: the dragged point is joined to the point it is let go on by a badge-less point-to-point Coincident, the join a drawn chain's ends have (14.9), in one undo step with the drag; Ctrl held joins nothing; a drop the sketch refuses goes back with its reason said (Confirm rows U111 to U115).

---

## 7. Mirror, patterns, project/include

| Tool | Sequence | Result |
|---|---|---|
| Mirror (Create) | dialog → select objects → click Mirror Line selector → pick a straight line (normal or construction; curves rejected) → OK | copies linked by **symmetry constraints** to the originals (help overview states it; the mirror page does not). Fit-point splines mirror best as points + handles. |
| Rectangular Pattern | dialog → objects → optional Direction 1/2 geometry → Distance Type Extent or Spacing → per direction Quantity, Distance, One Direction or Symmetric → OK | copies tied to the seed by a **pattern constraint** (badge beside the original; double-click to edit). Per-copy checkboxes suppress instances. |
| Circular Pattern | dialog → objects → Center Point → Angular Spacing Full / Angle / Symmetric → Quantity → OK | same; badge at the centre. |
| Project (P) | project outside geometry onto the plane. Filter: Specified Entities (faces, edges, points) or Bodies (closed profiles). **Projection Link** on = associative, off = static copy. | purple, locked geometry (section 3). Right-click → Break Link makes it ordinary. |
| Intersect | geometry where it pierces the sketch plane; Specified Entities or Bodies (section profile) | as above |
| Include 3D Geometry | brings 3D faces/edges/points in as 3D sketch curves | — |
| Project To Surface | pick target faces, then curves/edges/points; needs a receiving sketch; associative | — |
| Intersection Curve | 3D curve from a sketch curve against other curves or faces; the two cannot share a sketch | — |

- Pattern copies deliberately do not inherit the seed's own constraints and dimensions (Autodesk support: avoids conflicts). To free them, select the pattern badge and delete the pattern constraint. Patterns do not fully carry spline handles.
- Whether the projection lock is an explicit Fix badge or an internal link: UNCONFIRMED (no badge in sources; treat as internal).
- 2026-10-25 (chunk 5 decisions 18 to 22): a dimension whose references include a pattern copy's geometry is created driven, always, and a constraint put on a copy goes through the usual conflict and redundancy refusal (Nathan Chandler, Autodesk Support, forum thread "Sketch Rectangular Pattern copies not copying all constraints": the instances are "automatically updated based upon the original sketch geometry"; "Constrains/dimensions can conflict with the pattern"; U55). The pattern's Distance, Quantity and angle are its own settings, held fixed and changed only through the glyph's dialog (Autodesk help SKT-CREATE-RECTANGULAR-PATTERN: "specify an exact distance value", "specify the exact number of copies to create", edit by "double-click the Rectangular Pattern glyph"; SKT-CREATE-CIRCULAR-PATTERN the same, Full "Distributes the specified number of copies evenly around a full circle"), so a pattern adds no freedom of its own, a dragged seed takes the whole pattern with it (U56) and a dragged copy stays where it is with a message pointing to the seed (decision 93, U77). Symmetric counts every instance including the original in the Quantity (the Fusion API's `RectangularPatternConstraintInput.quantityOne`: "the number of instances in the first direction"), centred on the original; Extent is "the distance value for the full extent of the pattern", Spacing the gap "between each pattern instance"; how an even Quantity splits is U57. Editing a pattern keeps the IDs of the copies that stay (JJ CAD's stable names). Mirror makes no joint between an original's end lying on the mirror line or on its extension and its copy's end (U58) and copies only the joints among the objects, no other constraint or dimension (U59).
- 2026-10-25 (chunk 5 decisions 26 to 31): with a picked Direction 1 line and no Direction 2 line, Direction 2 is perpendicular to Direction 1 (the Fusion API's `RectangularPatternConstraintInput.directionTwoEntity`: null "indicates to use the default which is perpendicular to direction one"; `directionOneEntity` null is "the X-axis of the sketch"). The circular pattern's angle is the Total Angle, the whole span (Autodesk help SKT-CREATE-CIRCULAR-PATTERN names the field "Total Angle"; the API's `CircularPatternConstraint.totalAngle`: "An angle of 360 degrees ... will create a full circular pattern", "a negative angle can be used to reverse the direction"): Angle spreads the copies over it in one direction from the original (a step of Total Angle / (Quantity - 1)), Symmetric centres them on the original, Full is a full turn (a step of 360 / Quantity), a negative angle turns the other way. The Rectangular Pattern glyph sits "next to the original instance" and the Circular Pattern glyph "at the center of the pattern" (the two help pages; U63). No Autodesk source gives the dialogs' opening values (U60), what happens to a seed point lying on the circular pattern's centre (U61) or what a negative Distance does to a rectangular pattern (U62): the register holds the expectations Dwayne chose.

---

## 8. Selection inside a sketch

- Click selects; **Ctrl** toggles add/remove; **Shift** adds only. (Fusion's convention; JJ CAD Phase 1 already uses Ctrl.)
- Window select (key 1): left-to-right = fully enclosed; right-to-left = crossing. Freeform (key 2): clockwise enclosed, counter-clockwise crossing. Paint (key 3): drag across items. Matches Phase 1's box-selection semantics.
- Selection filters include Sketch Curves, Sketch Points, Sketch Profiles; "Select Through" lets window/freeform take hidden objects. Clicking inside a shaded region selects the smallest bounded profile region; selecting a whole bounded contour is a filter option ("Select By Boundary").
- Valid picks highlight on hover. Pick priority point over curve: UNCONFIRMED (Phase 1 already uses vertex > edge > face; keep it).
- Pre-select then right-click shows only the constraints valid for the selection (line + circle offers Fix/UnFix and Tangent only).

---

## 9. Constraints

### 9.1 General

- Sketch tab → **Constraints** panel; present only while editing a sketch. **No constraint tool has a default key.** The only key is Shift (midpoint snap) while drawing.
- Click sequence: tool → cursor shows the tool's pictogram → pick entity 1 → pick entity 2 (→ pick the axis line for Symmetry). Geometry snaps into the relation and a grey badge appears.
- Tool persistence: the Drawing-workspace help says the tool stays live for more pairs, another constraint type can be chosen while it runs, and Esc exits. Same UI in Design sketches, so treat as the rule (UNCONFIRMED for Design specifically).
- Equal copies the size of the **first** picked entity onto the others.
- Removal: click badge → Del, or right-click badge → Delete. Ctrl+click removal: UNCONFIRMED (no source).

### 9.2 Table

| Constraint | Accepts | Picks | Toolbar glyph (words) | Canvas badge (words) |
|---|---|---|---|---|
| Horizontal/Vertical | one line, or two points | 1 (or 2) | short bar with tick marks (ruler stub) | small rounded box with a comb of ticks; horizontal on H lines, rotated on V lines |
| Coincident | point–point; point–curve | 2 | dot at the corner of an L | point-on-curve: L elbow with a dot; **point–point: no badge** (free endpoints show as white dots) |
| Tangent | curve + line or curve | 2 | circle grazed by a slanted line | small circle with a grazing stroke, one per entity near the tangent point |
| Curvature (G2) | spline + adjoining curve, end to end | 2 | two curves meeting at a dot with a slanted stroke | two short arcs leaving a dot |
| Equal | lines with lines; arcs/circles with arcs/circles | 2+ | equals sign | two stacked bars beside each member |
| Parallel | two lines | 2 | two slanted parallel bars | two short slanted strokes beside each line |
| Perpendicular | two lines | 2 | T shape | small T beside each line |
| Fix/UnFix | any point or curve | 1 | padlock | none; geometry turns green. Same tool on green geometry unfixes. |
| Midpoint | point + line/arc | 2 | outlined triangle | small outlined downward triangle at the midpoint |
| Concentric | 2+ arcs/circles/ellipses | 2+ | bullseye | small nested circles near the shared centre |
| Collinear | 2+ lines | 2+ | slanted line with a short parallel segment | slanted stroke with tiny end ticks beside each line |
| Symmetry | two entities + an axis line (normal or construction) | 3 | two facing square brackets with a dashed centre line | bracket pair beside each mirrored entity and one on the axis; can sit far from the entities |

Horizontal/Vertical picks whichever axis the line (or point pair) is nearer.

### 9.3 Auto-inferred constraints and over-constraint

- Inferred while drawing: horizontal, vertical, coincident (snaps and line-to-line chaining), perpendicular, parallel, concentric, midpoint (Shift forces), tangent when continuing from an arc (tangent by text source: UNCONFIRMED). Cursor glyphs are the same pictograms as the badges, blue-cyan: UNCONFIRMED in detail.
- Ctrl suppresses inference for that pick. There is **no preference to turn inference off** (two archived requests).
- The line-end-to-line-end coincident of a chain is the one constraint that never shows a badge.
- **Dimensions that would over-constrain are not refused**: Fusion warns and creates the dimension as **driven** (parenthesised). Exact dialog text and buttons: UNCONFIRMED.
- **Geometric constraints that conflict are refused** with a warning dialog ("sketch geometry over-constrained" in substance; users complain it names no culprit). When an edit makes existing constraints unsolvable the message is in substance "failed to solve; delete or modify one of the following constraints/dimensions". Exact texts: UNCONFIRMED.
- Fixing geometry that already carries driving dimensions does not convert them to driven; the next solve fails.
- Projected geometry cannot take driving constraints or dimensions; break the link first.

---

## 10. Dimensions and parameters

### 10.1 Sketch Dimension (D)

One smart tool; Sketch tab → Create → Sketch Dimension; also in the marking menu. No dialog: everything is on-canvas (explicit statement UNCONFIRMED, consistent with every source). Stays active until Esc or another tool.

| Pick | Dimension | Placement rule |
|---|---|---|
| one line | linear | cursor zone chooses: roughly perpendicular to the line → aligned (true length); into the horizontal or vertical zone → H or V extent. For a nearly axis-aligned line the aligned zone is very small (Autodesk engineering). |
| two points | linear | same zones |
| point + line | perpendicular distance | standard; by text UNCONFIRMED |
| two parallel lines | distance | — |
| two non-parallel lines | angle | text position picks which of the four quadrants (API doc for the same object) |
| circle | diameter (default) | right-click → Radius/Diameter toggles |
| arc | radius (default) | same |
| line/point + circle/arc | to the centre by default | right-click **before** picking the circle → Pick Circle/Arc Tangent measures to the edge (an X marks the tangent point); Pick Circle/Arc Center switches back |

- Right-click while placing (before the placement click only): Radius/Diameter; Driven/Driving; Pick Circle/Arc Center; Pick Circle/Arc Tangent; Aligned/Horizontal/Vertical lock; Diameter mode for dimensions to a centreline (shows double the measured value; Fusion stores half the typed value). After placement these cannot be changed; delete and recreate.
- Value entry: after the placement click an on-canvas text box opens; type a value, another dimension's name (click that dimension to insert it) or an expression; **Enter** accepts. Whether the current value is pre-selected and whether Esc keeps the measured value: UNCONFIRMED. Preference **Edit dimension when created** controls whether the box opens at once.
- Keyboard focus: the box takes typed digits immediately after placement. Whether a tool letter typed while the box is focused goes into the box rather than launching the tool: UNCONFIRMED by source. JJ CAD already has `TextEntryGuard` for this; STATUS.md requires the dimension and parameter fields to re-run that check.
- Preference **Scale entire sketch on first dimension**: the first dimension placed rescales the whole sketch proportionally and refits the view if it leaves the screen.

### 10.2 Editing

- Double-click the text to reopen the box; works inside the sketch and, when the sketch's dimensions are shown (Browser right-click → Show Dimensions, saved with the file), from the model workspace.
- Drag the text to reposition (universally assumed; text source UNCONFIRMED). Del removes.

### 10.3 Driven vs driving

- Driven = reference: parenthesised, recomputed, read-only (greyed in the parameters dialog), referenceable by other expressions and features but not inside Tangent or Offset dimensions.
- Made driven automatically on over-constraint, by right-click Driven during creation, or later by right-click → Toggle Driven. Right-click → Toggle Driving converts back once the conflict is gone. Toggling a driving dimension whose expression references others to driven flattens it to a static value that toggling back does not restore.

### 10.4 Expressions, parameters, units

- Operators `+ - * / ^ %`, parentheses, `;` between function arguments; sin, cos, tan and inverses, hyperbolics, sqrt, exp, pow, ln, log, floor, ceil, round, abs, sign, max, min, random, `if(test; a; b)`, and/or/not; constants PI, E, Gravity, SpeedOfLight.
- Unit suffixes accepted (mm, cm, m, in or `"`, ft, yd, mil, micron, deg, rad, grad, …); a typed unit converts to the document unit for display. `3/8 in` is ordinary division of a unit value (explicitly documented: UNCONFIRMED). Bare numbers are read in document units (the help pages are silent; Autodesk's API reference, `Parameter.expression`: "6.25" "will be interpreted based on whatever the default units are for the document", and "6.25 in" holds "regardless of the document units"; read 2026-11-04, chunk 6b item N7). In Change Parameters a bare number typed into a numeric user parameter's Expression cell takes the row's own unit, the table writing the unit after it (decision 201, Autodesk's `UserParameters.add`: "If the ValueInput was created with the string "5", any unit type can be used and the result will be 5 of that unit."; "When using a ValueInput created using a string, it's the same as creating a parameter in the user-interface."); an existing row edited to a bare number is U84.
- Model dimensions auto-name **d1, d2, …**; reference by typing the name or clicking the dimension. **`Name=value`** or **`Name=expression`** typed in the box creates a named parameter and adds it to Favorites.
- Label shows the **value only**; an expression-driven dimension is prefixed **fx:** and the expression shows on hover. No value/name/expression display preference exists (archived request).
- Display units come from Document Settings; Preferences → Unit and Value Display: distance and angle precision, hide trailing zeros with minimum digits, decimal separator, scientific-notation thresholds, unit symbols on/off, foot-inch and degree formats.

### 10.5 Change Parameters (Modify → Change Parameters)

- Sections: **Favorites** (filter icons, search), **User Parameters** (+ opens Name, Unit incl. Text and No unit, Expression, Comments; Value computed), **Model Parameters** grouped per component → feature/sketch, each dimension by d-name with Unit, Expression, Value, Comments.
- A Text parameter (added 2026-11-04, chunk 6b item N7): the help, "Create or edit parameters": "Expand the list of **Unit** types and select **Text**.", "In the **Expression** box, enter the text.", another text parameter or an expression referenced by wrapping it in curly braces. The API: `UserParameters.add` with the units "Text" makes one; its expression "must be a valid string literal enclosed in single quotes"; `Parameter.expression` joins text parameters with `+` and takes conditional logic; `textValue` reads the result. A string with no units in `UserParameters.add` "will use the current default units specified for the current document".
- Click a Name cell to rename; every referencing expression updates. Expression and Comments editable; driven dimensions greyed in parentheses.
- **Automatic Compute** (default on) recomputes as you edit; off batches until Apply/OK. Sort by column or in timeline order. CSV export/import of user parameters.
- The dialog (added 2026-11-08, chunk 6b item F10, decision 230): "The Parameters dialog displays."; "Automatic Compute is on by default and automatically updates the design in the background as you edit parameters."; "Uncheck Automatic Compute to pause updates and reduce compute time as you edit your parameters."; its steps end "Click OK." (Autodesk's "Create or edit parameters" and "Parameters in Fusion", read 2026-11-08; decision 230 quoted the box as "Automatic Update", the pages read that day name it Automatic Compute). Autodesk Support: "Since it's a dialog box and because you are essentially modifying the parametric timeline it cannot be up at the same time" as other design work. Whether the view can be orbited while it is open is U96.
- Name characters: letters, digits, `_`, `"`, `$`, `°`, `µ`.

---

## 11. Keyboard shortcuts inside a sketch

| Key | Action | Status |
|---|---|---|
| L / R / C / D / P / X / T / O / M / I | Line / 2-Point Rectangle / Center Diameter Circle / Sketch Dimension / Project / Normal-Construction / Trim / Offset / Move-Copy / Measure | confirmed (official list) |
| S | command search ("shortcuts toolbox") | confirmed |
| E | Extrude: finishes the sketch and starts Extrude | confirmed |
| 1 / 2 / 3 | Window / Freeform / Paint selection mode | confirmed |
| Shift (held) | midpoint coincident snap; tangent line to a clicked circle in Line | confirmed |
| Ctrl (held) | suppress inference and snapping | confirmed |
| Esc | exit the current tool (discard the rubber-band entity); clear selection; never leaves the sketch | confirmed |
| Enter | commit value / finish tool | confirmed |
| Tab | next input box; locks only typed values | confirmed |
| Shift+Tab | previous box | UNCONFIRMED |
| Del (Backspace on Mac) | delete selection | confirmed |
| Ctrl+Z / Ctrl+Y | undo / redo | confirmed |
| Middle-drag / wheel / Shift+middle | pan / zoom / orbit | confirmed |
| Spacebar | repeat last | UNCONFIRMED (one tutorial only) |
| Finish Sketch, Fillet, Extend, Break, Scale, Mirror, any constraint | no default key | confirmed |

JJ CAD Phase 1 already binds Ctrl+1…7 views, F2/F3/F4 navigation, Ctrl+/ shortcut list; none clash with the sketch letters.

---

## 12. Right-click marking menu inside a sketch

- Structure: first-level ring of 8 wedges; a second-level ring opens from the bottom wedge; a vertical context list sits below the ring. Dismiss by clicking the centre, clicking outside, or Esc. Gesture: right-press, flick toward a wedge, release.
- Design workspace, nothing selected, outside a sketch: Repeat <last> (N), Press Pull, Redo (E), Hole, Sketch (S), Move/Copy, Undo (W), Delete. Phase 1 already has Repeat Last at N, Redo at E, Undo at W, Delete at S.
- Second-level **Sketch** ring (from the bottom wedge): Finish Sketch, 2-Point Rectangle, Fit Point Spline, Project, Line, Offset, Sketch Dimension, Center Diameter Circle.
- While a command runs: left wedge Cancel, right wedge OK.
- Context list: Pan/Zoom/Orbit, Isolate, workspace switch, user shortcuts, plus selection-dependent entries.
- With a sketch entity selected the context items include Normal/Construction, Normal/Centerline, Fix/UnFix, Delete, Sketch Dimension, Break Link (projected geometry), Toggle Driven/Driving (dimensions), Move/Copy, Text On Path (curves), spline items (section 5.8), Add Offset Dimension (offset badge), Delete Coincident (points). Exact ring layout with an entity selected: UNCONFIRMED. Trim, Extend, Look At, Edit Sketch Dimension as ring items: UNCONFIRMED.

---

## 13. Preferences that change sketch behaviour (Preferences → General → Design)

| Preference | Effect | Default |
|---|---|---|
| Auto look at sketch | camera faces the plane on entry (and restores on finish, UNCONFIRMED) | UNCONFIRMED (likely on) |
| Auto hide sketch on feature creation | first consuming feature hides the sketch | on |
| Auto project edges on reference | referencing an unprojected model edge while drawing projects it (magenta); only when looking normal to the plane in orthographic; disabled by 3D Sketch | UNCONFIRMED (likely on) |
| Auto project geometry on active sketch plane | projects the boundary edges of the face the sketch sits on; not drawn magenta; no Break Link offered | UNCONFIRMED |
| Allow 3D sketching of lines and splines | same as the palette 3D Sketch toggle | off |
| Edit dimension when created | opens the value box right after placing a dimension | UNCONFIRMED (likely on) |
| Scale entire sketch on first dimension | first dimension rescales the sketch | UNCONFIRMED |

---

## 14. Behaviours that are easy to get wrong

Each of these makes a sketcher feel unlike Fusion if missed.

1. **Esc is one press.** It exits the tool and discards only the in-progress rubber-band entity. It does not finish the sketch and does not undo completed entities.
2. **Create tools and Fillet repeat; dialog tools do not.** Circle, rectangle, dimension, point, constraint tools and Sketch Fillet (the radius carried to the next pair; corrected 2026-10-24, 6.1) keep running until Esc/Enter. Offset, Mirror, Scale, Move/Copy, patterns close on OK.
3. **Line chains end four ways** (section 5.1): close onto the start, snap onto existing geometry, green check or double-click (stay in Line), Esc (leave Line). Press-drag from the last point is a tangent arc; protect against accidental drags with a slop threshold.
4. **Typing a value makes a dimension; clicking does not.** The input box takes keystrokes with no click. Tab locks only typed values.
5. **Dimension over-constraint degrades to driven; constraint over-constraint is refused.** Never silently accept either (ROADMAP pass criterion agrees).
6. **No DOF count, no red geometry.** Feedback is per-curve colour (free vs fixed), green for Fix, purple for projected, and a Browser padlock when the sketch is fully constrained.
7. **Ctrl suppresses inference; Shift forces midpoint.** Ctrl is also add/remove for selection; Shift is add-only.
8. **Crossing selection exists**: right-to-left window selects what the box touches (Phase 1 already does this).
9. **Point-to-point coincident has no badge.** Free endpoints are drawn as hollow dots; a joined chain shows nothing. Deleting that constraint is a right-click action on the point.
10. **Horizontal/Vertical is one tool** that picks the nearer axis; it also accepts two points.
11. **Equal takes the first pick's size.**
12. **Dimension type is chosen by the picks and the cursor zone**, with right-click overrides available only before the placement click.
13. **Offset, Mirror, patterns and projections leave live links** (offset badge, symmetry constraints, pattern constraint, projection link) that the user removes by deleting the badge or breaking the link; pattern copies do not inherit the seed's constraints.
14. **Rotate in Move/Copy drops constraints that block it; Translate honours them.**
15. **Trim deletes an isolated curve outright** and works by press-drag across many segments.
16. **The timeline shows no constrained-state indicator; the Browser does.**
17. **Finish Sketch and the constraint tools have no default keys**; starting a 3D tool (E) finishes the sketch implicitly.
18. **Dimension and parameter text fields must swallow tool letters** while focused (Phase 1's `TextEntryGuard` rule; UNCONFIRMED as Fusion behaviour but expected).

---

## 15. UNCONFIRMED register

Verify these against a live Fusion install during the Phase 2 hands-on checks; until then build the stated expectation.

| # | Item | Expectation to build |
|---|---|---|
| U1 | Default state of "Auto look at sketch"; whether Finish restores the pre-sketch camera | on; restore when on. Accepted 2026-10-17 by Dwayne as the stated expectation, not verified against Fusion (chunk 1 hands-on check); to be checked later by someone who has it. Finish returning to the pre-sketch view with the option on is sourced since 2026-10-28 (chunk 5's merge session, session 8f's open point (bbbbbbb), settled with no decision): Autodesk Support (Ryan Bales, the accepted answer in the forums.autodesk.com thread "Go home after finished sketch"): "IIRC this is only true if you have Auto look-at Sketch enabled. But in general if you do, yes it will return to the previous view." |
| U2 | Browser folder literally named "Sketches"; double-click on timeline icon edits | yes; yes. Accepted 2026-10-17 by Dwayne as the stated expectation, not verified against Fusion (chunk 1 hands-on check); to be checked later by someone who has it. |
| U3 | Finish Sketch present in the palette in current builds | tab only. Accepted 2026-10-17 by Dwayne as the stated expectation, not verified against Fusion (chunk 1 hands-on check); to be checked later by someone who has it. |
| U4 | Other Solid tools besides E auto-finish the sketch | yes |
| U5 | Empty sketch kept on finish (current builds) | kept. Accepted 2026-10-17 by Dwayne as the stated expectation, not verified against Fusion (chunk 1 hands-on check); to be checked later by someone who has it. |
| U6 | Palette defaults: Sketch Grid, Snap, Slice, Show Points/Dimensions/Constraints/Projected/Construction | grid on, snap off, slice off, shows on |
| U7 | Construction line colour (dashed orange vs theme colour); profile fill colour family | dashed in a distinct muted colour; light blue fill |
| U8 | Red/other recolouring of conflicting geometry | none; dialog only |
| U9 | First input box visibly highlighted; Esc clears a typed uncommitted value before exiting | highlighted; Esc exits |
| U10 | Spacebar repeats last command; Shift+Tab reverses box focus | no; yes |
| U11 | Undo granularity per entity | per committed action. Accepted 2026-10-17 by Dwayne as the stated expectation, not verified against Fusion (chunk 1 hands-on check); to be checked later by someone who has it. |
| U12 | Line→arc transition writes a tangent constraint; 2-/3-Tangent circles write tangent constraints | yes; yes. Accepted 2026-10-17 by Dwayne as the stated expectation, not verified against Fusion (chunk 1 hands-on check); to be checked later by someone who has it. |
| U13 | 2-Point and 3-Point rectangle constraint sets; Center Rectangle has no symmetric | H/V + perpendicular; perpendicular only; correct. Accepted 2026-10-17 by Dwayne as the stated expectation, not verified against Fusion (chunk 1 hands-on check); to be checked later by someone who has it. |
| U14 | Polygon = single composite constraint vs construction circle + equals | composite constraint |
| U15 | Center Point Arc sweep rule; 3-Point Arc live bulge preview | follows cursor; live |
| U16 | Esc in spline and point tools | exits tool. Spline confirmed 2026-10-20: Esc drops the spline in progress and exits, Enter and the check keep it (Autodesk staff answer, forums.autodesk.com thread "Sketching bug: Escape and Return behave differently for Lines and Splines"; section 5.8). Point still as stated, not verified. |
| U17 | Conic Rho thresholds as Fusion documentation | 0.5 parabola |
| U18 | Text letters in general profile detection; older single-click text placement | yes; drop |
| U19 | Fillet on parallel lines; fillet by picking a corner vertex (amended 2026-11-05, chunk 6b item N6: Autodesk's help lists both as accepted, so this is a gap, not a reading; backlog row P46) | as built until P46: reject; two curves only; decision 275 (2026-11-11): contradicted by Autodesk's fillet list (SKT-SKETCH-MODIFY-TOOLS: a point at two intersecting lines, two parallel lines); replaced when P46 is built |
| U20 | Esc exits Trim; Extend chains on repeated clicks; Break at an arbitrary point | yes; yes; no |
| U21 | Offsetting construction geometry; Scale dialog field labels | allowed; Entities/Point/Scale Factor |
| U22 | Deleting an entity removes its constraints and dimensions; drag circle edge = radius, centre = move | yes; yes |
| U23 | Pick priority point over curve in a sketch | point first |
| U24 | Constraint tools stay active in Design sketches; Ctrl+click removes a constraint | yes; no |
| U25 | Tangent inference by text source; cursor glyph set | yes; same pictograms |
| U26 | Exact over-constraint dialog texts and buttons | plain-English equivalents |
| U27 | Point+line dimension by text; dimension text pre-selected on open; Esc keeps measured value; letter keys type into the focused box | yes to all |
| U28 | Drag dimension text to reposition | yes |
| U29 | `3/8 in` and bare numbers in document units as documented | yes |
| U30 | Sketch Dimension has no dialog | no dialog |
| U31 | Defaults of Auto project edges on reference / on active sketch plane / Edit dimension when created / Scale on first dimension | on / on / on / off |
| U32 | Projection lock is an internal link, not a Fix badge | internal |
| U33 | Marking-menu ring layout with an entity selected; Trim/Extend/Look At as ring items | context list only. Accepted 2026-10-17 by Dwayne as the stated expectation, not verified against Fusion (chunk 1 hands-on check); to be checked later by someone who has it. |
| U34 | A tool started from a panel's dropdown, with no toolbar icon of its own, highlights no toolbar button (added 2026-10-22, session 4g; section 4) | no button highlighted: JJ CAD lights a family's button only while that button's own tool runs, none for its dropdown's other tools (Autodesk's advice to pin a command to get the highlight implies this). Accepted 2026-10-23 by Dwayne as the stated expectation, not verified against Fusion (chunk 4 hands-on check); to be checked later by someone who has it. |
| U35 | Fillet's end (added 2026-10-24, chunk 5; section 6.1 as corrected) | Fillet stays active; the radius carries to the next pair; Enter or Esc ends it. No titled dialog (the Radius box is on the canvas). |
| U36 | Deleting one member of an offset, mirror or pattern group (added 2026-10-24, chunk 5; Dwayne's answer) | deleting any member of a pattern or offset group, copy or seed, removes that group's constraint (the pattern or the offset link) and leaves the other copies as free geometry; one copy is hidden only through the pattern dialog's check boxes (U38); deleting a mirror copy removes its own symmetry constraint only. Source: Fusion's API offers whole-constraint deletion and per-instance suppression only. |
| U37 | What a mirrored fit-point spline and a mirrored text carry (added 2026-10-24, chunk 5; section 7) | a spline mirrored by its fit points and handles, as a spline; a text as a text with Flip H |
| U38 | How a pattern copy is suppressed; editing a pattern (added 2026-10-24, chunk 5; section 7) | a check box drawn at each copy while the dialog is open; the badge's double-click reopens the dialog with the values |
| U39 | Scale and the dimensions among the selection (added 2026-10-24, chunk 5; section 6.6 is silent; Dwayne's answer) | plain-number dimensions among the selection rescale with the geometry; an expression-driven one makes Scale refuse before anything changes, naming it; links to geometry outside the selection are dropped and named in the status bar, as Rotate's are |
| U40 | What Move/Copy's Rotate drops and Translate keeps (added 2026-10-24, chunk 5; section 6.7) | Rotate drops the constraints that would forbid it and keeps those among the selection, naming the dropped ones in the status bar (JJ CAD's message, plan departure 41); Translate drops none |
| U41 | The offset of an ellipse or a spline (added 2026-10-24, chunk 5; section 6.5 names the shape, not its representation) | a fit-point spline through equidistant points |
| U42 | The constraint at a trimmed or extended end (added 2026-10-24, chunk 5 decision 6; sections 6.2 and 6.3: the Fusion API creates constraints by default and does not name them) | a point-on-curve coincident joining the end to the curve it stopped at, drawn with its badge as any point-on-curve coincident is ("without a badge" removed 2026-10-24 by decision 10) |
| U43 | Which extensions Extend reaches (added 2026-10-24, chunk 5 decision 7; section 6.3) | a line's infinite extension (a virtual intersection), never an arc's, a circle's, an ellipse's or a spline's |
| U44 | What a broken circle's arcs carry (added 2026-10-24, chunk 5 decision 8; section 6.4) | joined end to end, each carrying the circle's own constraints (Concentric, Equal, Fix), its diameter on the first, nothing added between the arcs |
| U45 | Which ends Extend refuses (added 2026-10-24, chunk 5 decision 9; reworded the same day by decision 11; section 6.3) | an end joined point-to-point to anything (another curve's end, a point, a centre, the origin) and any end of a fixed curve, with a plain message; an end whose holds are only point-on-curve coincidents, the user's or Trim's or Extend's, is extended, each of them replaced by one to the new target and named in the status bar |
| U46 | What is drawn at an end held on a curve by a point-on-curve coincident (added 2026-10-24, chunk 5 decision 10; sections 6.2, 9.2, 14.9) | the coincident's badge shows and the hollow free-end dot stays (14.9 ties the dot to point-to-point joins; no source says what Fusion draws on an end that slides on a curve) |
| U47 | Which click breaks Break's Shift-click set (added 2026-10-24, chunk 5 decision 12; section 6.4) | the next plain click, together with the curve clicked; or Enter, which then ends the tool (help SKT-BREAK: "Click to break the geometry."; "To end the tool, press Enter.") |
| U48 | The first radius Fillet offers (added 2026-10-24, chunk 5 decision 13; section 6.1 says only "proportional to the smaller curve") | a fifth of the smaller curve, halved while it does not fit |
| U49 | A click while a fillet pair is pending (added 2026-10-24, chunk 5 decision 13; section 6.1) | a click that is not on the radius grip does nothing; Enter makes the fillet, Esc drops it |
| U50 | Where the fillet's radius dimension text sits (added 2026-10-24, chunk 5 decision 13; section 6.1) | just outside the arc, on the line from the centre through the arc's middle |
| U51 | Fillet on a fixed curve (added 2026-10-24, chunk 5 decision 14; section 6.1; Fusion's Fix "locks the geometry in place", no source on Fillet itself) | refused with a plain message, nothing changed (one rule with Extend's, U45) |
| U52 | An ellipse's or a spline's offset copy (added 2026-10-25, chunk 5 decision 17; section 6.5) | it follows its source exactly and cannot be dragged on its own |
| U53 | Where an offset chain stops (added 2026-10-25, chunk 5 decision 17; section 6.5 says only "whole connected chain auto-selected") | at a branch (three curve ends in one joint) and at a free end; a circle, an ellipse or a closed spline is a chain of one |
| U54 | Where the offset dimension and the offset badge sit (added 2026-10-25, chunk 5 decision 17; section 6.5 gives neither) | the dimension runs between the first measurable source's middle and its copy, its text on that line; the badge midway between the chains at the chain's middle source (a quarter along a lone curve); amended 2026-11-13 (chunk 6b item F21, decision 282): where the badge would lie under its own dimension's text (a chain with two or more curves and only one line gives both the same pair, S148) it keeps its curve and moves along it to the nearest place clear of the text, no further than its own curve's length reaches either way, and is picked there; Autodesk's pages show no place for either (help SKT-OFFSET: "The offset geometry, offset distance dimensions, and offset constraints display in the canvas.", its only images two toolbar icons; the API's `OffsetConstraint` and `OffsetConstraint.dimension` pages and help SKT-CONSTRAINTS say nothing of it; read 2026-11-13, S172) |
| U55 | A dimension or a constraint put on a pattern copy (added 2026-10-25, chunk 5 decision 18; section 7) | a dimension whose references include a copy's geometry is created driven, always, through the over-constraint warning; a constraint on a copy is allowed and goes through the conflict and redundancy refusal like any other (Nathan Chandler, Autodesk Support: the instances are "automatically updated based upon the original sketch geometry"; "Constrains/dimensions can conflict with the pattern") |
| U56 | Dragging a pattern's seed (added 2026-10-25, chunk 5 decision 19; section 7; a drag on a copy is U77's since decision 93) | the seed moves and the whole pattern follows; the pattern's Distance, Quantity and angle stay as set, so a pattern adds no degrees of freedom of its own |
| U57 | How Symmetric lays out a pattern (added 2026-10-25, chunk 5 decision 20; section 7; Autodesk help says only "symmetrically from the original") | Quantity counts every instance including the original, centred on it; an even Quantity puts the extra copy on the positive side; Extent is the whole span, Spacing the gap between neighbours |
| U58 | An original's end lying on the mirror line or on its extension (added 2026-10-25, chunk 5 decision 22; section 7; the extension added 2026-10-26, decision 51) | no joint is made to its copy's end there; both stay hollow free ends |
| U59 | What Mirror copies besides the geometry (added 2026-10-25, chunk 5 decision 22; section 7) | only the joints among the objects, without badges; no other constraint or dimension (the Symmetry holds each copy whole) |
| U60 | The values the pattern dialogs open with (added 2026-10-25, chunk 5 decision 28; section 7; no Autodesk source) | Rectangular Pattern: Quantity 3 and Distance 10 mm (0.5 in when the display unit is inches) in each direction, Distance Type Extent, Direction Type One Direction; Circular Pattern: Angular Spacing Full, Quantity 3, Total Angle 90 degrees once Angle or Symmetric is chosen |
| U61 | A seed point lying on the circular pattern's centre (added 2026-10-25, chunk 5 decision 29; section 7; Fusion documents no refusal) | each copy's point is joined to the seed's point there by a badge-less point-to-point coincident in place of the distance-and-angle tie; the pattern is made, not refused |
| U62 | A negative Distance in a rectangular pattern (added 2026-10-25, chunk 5 decision 31; section 7; the API's negative `totalAngle` reverses a circular pattern) | the copies go the other way along that direction |
| U63 | Where the pattern badges sit (added 2026-10-25, chunk 5 decision 31; section 7, from the two help pages) | the Rectangular Pattern badge beside the seed ("next to the original instance"), the Circular Pattern badge at the centre point ("at the center of the pattern") |
| U64 | A Fix among a scaled or moved selection (added 2026-10-25, chunk 5 decision 39; sections 6.6 and 6.7; Autodesk's help SKT-SCALE gives only the steps and says nothing on constraints or fixed geometry; no forum source) | kept: the fixed entity moves with the selection and holds its new place (Scale, and Move/Copy's Translate, Free Move, Rotate, Point to Point and Point to Position; a Create Copy's copy keeps the Fix); a Fix on an entity outside the selection belongs to the rest and follows the drop rules |
| U65 | A Free Move with a turn (added 2026-10-25, chunk 5 decision 40; section 6.7; Jeff Strater of Autodesk, forums.autodesk.com "Moving a line breaks constraints?": "It was definitely an implementation choice to prioritze the rotation over the constraints", "Rotate is the outlier"; he does not name Free Move) | a Free Move whose angle is not zero drops the constraints that forbid the turn and keeps those among the selection, as Rotate does, the status bar naming what was removed; a Free Move with no turn (X and Y only) honours the constraints as Translate does: held short, it moves the selection whole as far as they allow, or is refused, never stretching it (X15, decision 175; before, it slid as a drag does) |
| U66 | Point to Point and Point to Position (added 2026-10-25, chunk 5 decision 41; section 6.7 names Translate's rule only) | both honour the constraints as Translate does: held short, they move the selection whole as far as the constraints allow, or are refused, never stretching it (X15, decision 175; before, they slid as a drag does): pure moves with no turn |
| U67 | Which rows the Move/Copy dialog shows by move type (added 2026-10-25, chunk 5 decision 42; section 6.7 lists the fields, not which show for which type; no Autodesk source) | Free Move: Set Pivot, X Distance, Y Distance, Angle; Translate: X Distance, Y Distance; Rotate: Set Pivot, Angle; Point to Point: Origin Point, Target Point; Point to Position: Origin Point, X Position, Y Position; Move Object, Move Type and Create Copy always |
| U68 | The default pivot and where the manipulator sits (added 2026-10-25, chunk 5 decision 42; section 6.7 says only "a manipulator appears on the selection") | the pivot, until one is picked, is the centre of the box round the selection's points; the manipulator sits at the pivot's image under the move and moves with the preview |
| U69 | A move that moves nothing (added 2026-10-25, chunk 5 decision 42; not in the reference) | refused in plain English ("Nothing to move: type a distance or an angle, or drag the manipulator"; "Nothing to rotate: type an angle or drag the ring"; "The two points are at the same place; nothing to move"; "The point is already at that position; nothing to move"); OK commits no empty step |
| U70 | What Create Copy copies (added 2026-10-25, chunk 5 decision 42; section 6.7 says only "Create Copy") | the copies get new IDs at the moved places; every constraint whose references are all among the selection is copied (a joint badge-less as the original, a Fix too, U64); an offset link or a pattern only when everything it names, its direction lines or its centre included, is among the selection; a plain-number dimension among the selection is copied with a new d-number; an expression-driven one stays on the original only and is named; the links to the rest, the sketch origin and the axes included, are not copied |
| U71 | How a tall command dialog fits the screen (added 2026-10-26, chunk 5 decision 43; no Autodesk source says how Fusion fits a tall dialog on a 1366 x 768 screen, which is Fusion's minimum: "1366x768 @60hz (100% scale)", Autodesk's Fusion product details) | while a command dialog needs more room than the Command panel has, the Sketch Palette collapses to its title bar alone and comes back expanded when the dialog closes (a palette the user minimized stays minimized); the six modify dialogs take a tighter row pitch, so every row and OK and Cancel show at 1366 x 768 without scrolling |
| U72 | Which control holds the keyboard when a command dialog opens and after it closes (added 2026-10-26, chunk 5 decision 53, Dwayne's finding F2; no Autodesk source settles it: the Fusion API's SelectionCommandInput.hasFocus, "Gets and sets if this selection input has focus with respect to other selection inputs on the command dialog", concerns selection inputs only, not the keyboard) | a command that opens a dialog gives the dialog the keyboard while it is open, however it was started; when the dialog closes (OK, Cancel or Esc) the keyboard returns to where the command was started: the command line strip if it was typed there, the canvas if it was started from the toolbar, a menu, the S search, a key or the canvas; a draw command typed in the strip keeps the strip's keyboard (plan departures 1 and 35, answer 1); at launch the canvas holds the keyboard, the strip taking it only after a click in it or after the View menu turns it on |
| U73 | Symmetric on two lines joined at a point on the line of symmetry (added 2026-10-27, chunk 5 decision 58; Autodesk's help SKT-CONSTRAIN-SYMMETRY says only that the tool constrains "two or more objects so that they are symmetrical" and that "The sketch geometry snaps to mirror across the line of symmetry"; it does not cover two lines joined on the line of symmetry) | accepted: a V joined at its apex on its centreline takes the Symmetry and its open ends snap to mirror each other (JJ CAD refuses it today as "Already satisfied by the existing constraints, so nothing was added"; backlog P27, chunk 6b) |
| U74 | Ctrl+Z and Ctrl+Y in the command line strip (added 2026-10-27, chunk 5 decision 64; the strip is a JJ CAD addition copied from AutoCAD's command line, departure 1, so the leader is AutoCAD: its help, UNDO, says "The same applies to the U command", AutoCAD undoing from its command line with U; Ctrl+Z in AutoCAD's command line is not documented) | with the strip's field empty, Ctrl+Z and Ctrl+Y undo and redo the sketch; with text typed in the field, they undo and redo the text (the text-entry guard, KB B3) |
| U75 | How a command dialog shows its active selection input (added 2026-10-27, chunk 5 decision 72; Autodesk's API says "Only one selection input on a dialog can have focus at a time" (SelectionCommandInput.hasFocus), and no Autodesk page shows how the active one looks) | one selector of a modify dialog is active at a time and is drawn pressed with the theme's accent (the background a checked toolbar button takes); the others are drawn as plain buttons |
| U76 | Fillet on a corner whose moved end is held by a Symmetry, such as a mirror copy's corner (added 2026-10-27, chunk 5 decision 78; no Autodesk source: the closest models are the fillet's own corner rule and the split rule that removes a Symmetry; a point Symmetric on a single corner end added 2026-10-28, decision 88) | that Symmetry is removed with the corner's Coincident, the fillet is made, and the status bar names what was removed (departure 41); today the solve fails with "The sketch cannot be solved from its current position" (built in chunk 5 session 8e); a point Symmetric the user put on a single corner end goes the same way, since a fillet trims a line back along itself and never turns it; today the solve keeps it by tilting the cut line, its end at (35.19, 1.20) instead of (35, 0) (built in chunk 5 session 8f) |
| U77 | Scale, Move/Copy and a drag on the canvas, with a pattern copy selected without its seed (added 2026-10-27, chunk 5 decision 79; Move/Copy added 2026-10-28, decision 89; a drag on the canvas added 2026-10-28, decision 93; decision 18's model: the pattern drives the copies from the seed; Nathan Chandler, Autodesk Support: instanced geometry is "automatically updated based upon the original sketch geometry") | refused with a plain message that points to the seed; today the seed and every copy are resized and the message names only "this circle" (built in chunk 5 session 8e); Move/Copy is refused the same way for every Move Type, and with Create Copy on it goes ahead, the copy being free geometry outside the pattern; today Translate moves the seed and every copy and the message names one object (built in chunk 5 session 8f); a drag on a lone pattern copy on the canvas (its centre or its rim) leaves it where it is, with a plain message pointing to the seed, as fully constrained geometry does not move (chunk 2); before chunk 6b item N11 the drag moved the seed and every copy with no message, and a rim drag lagged the pointer (radius 4.69 for a rim dragged to 8 mm, chunk 5 session 8f) |
| U78 | A dimension another expression names, removed by Delete or by a tool (Trim, Extend, Break, Fillet, Scale and the rest) (added 2026-11-02, chunk 6 decision 176; the phase-close explore pass's finding 6; no Autodesk source) | the dependent expression becomes its value, the geometry unchanged, and the message names it; a file that names a missing one opens the same way; decision 276 (2026-11-11): the expectation becomes the dimension removed and its parameter kept as a model parameter while another expression names it, built as backlog P67 (Phase 3 chunk 1); as built until then |
| U79 | Fillet on two lines that do not meet (added 2026-11-02, chunk 6 decision 177; finding 10; read 2026-11-05, chunk 6b item N6: Autodesk's help says "The Fillet tool places an arc of a specified radius at the intersection of 2 lines or arcs." and lists "2 intersecting lines" and "2 parallel lines", no word on a gap or on lengthening; the help's Trim says "extended intersection", its Fillet does not; `SketchArcs.addFillet` names no accepted pairs) | refused, the lines never lengthened to reach the fillet; the refusal names the end it means (item X13); kept as a Confirm row (decisions 178, 191): if a source shows Fusion lengthens or trims them to the fillet, JJ CAD is fixed to match; decision 275 (2026-11-11): kept, decided again with P46 |
| U80 | The name of a sketch an Insert DXF or Insert SVG preview made, then cancelled (added 2026-11-02, chunk 6 decision 177; finding 11; no source on Fusion's sketch naming) | the name stays used: the next sketch takes the next number |
| U81 | An offset line copy's length when its source is extended (added 2026-11-02, chunk 6 decision 177; finding 15; section 6.5: offset geometry stays linked to its source, no source on a line copy's length) | the copy keeps its length; the Offset constraint stays; decision 277 (2026-11-11): the copy follows its source (Autodesk: "The size and position of the new geometry is associated with the original geometry."), built as backlog P68 (Phase 3 chunk 1); as built until then |
| U82 | Text typed with no quotes in a Text row's Expression (added 2026-11-04, chunk 6b item N7; the help says "enter the text", the API that "An unquoted value fails to parse"; neither says what the dialog keeps) | the cell keeps it as quoted text, a backslash before a quote in it (a forum post's escape, no Autodesk source); quoted text and Text parameters joined by `+` stay as typed; through the API an unquoted value is refused |
| U83 | A row's Unit changed with its expression kept (added 2026-11-04, chunk 6b item N7; no Autodesk source; forum posts report a change refused once the parameter is referenced, none from Autodesk) | the expression stays, so the value stays and the Value reads in the new unit; a plain number, its unit written or not, picked to a Unit of another kind keeps the number and takes the new unit (`45 mm` picked to deg reads `45 deg`, `3 mm` to No unit `3`; added 2026-11-05, item F2, S25); any other change whose expression gives the other kind is refused in plain English; text that reads as an expression leaves Text as that expression, a bare number taking the row's own unit by decision 201's rule (`'4'` picked to cm reads `4 cm`); decision 278 (item F16, 2026-11-12): the Value reads in the design's unit, so a Unit picked changes the Unit cell alone (U110) |
| U84 | An existing numeric row edited to a bare number in the table (added 2026-11-04, chunk 6b item N7; amended 2026-11-05 by decision 201: a new row is settled by Autodesk's `UserParameters.add`, which says creating a parameter through a string is "the same as creating a parameter in the user-interface", and an expression set through the API keeps the document's default units, `Parameter.expression`; no Autodesk page shows an existing row's cell itself) | the same rule as a new row: the table writes the row's own unit after the number: 25 in a cm row of an inch design becomes `25 cm`, Value 25 cm (since item F16, 2026-11-12: Value 9.8425, the design's inches, U110); decision 273 (2026-11-11): kept as built |
| U86 | A longer expression with no unit typed in a row not in the document's unit (added 2026-11-05, chunk 6b item F2; decision 201 settles a bare number alone, and `Parameter.expression` is the API's; U29 was written before a row had its own unit; no Autodesk page shows the cell) | it stays as typed, its bare numbers read in the document's unit: `2 * 3` in a cm row of an inch design is six inches, Value 15.24 cm (since item F16, 2026-11-12: Value 6, U110), where `6` in that row is 6 cm |
| U87 | What the canvas shows after a refused Move/Copy (added 2026-11-05, chunk 6b item N4, P37; Autodesk's `Sketch.move`: "Transform respects any constraints that would normally prohibit the move." and "Returns true if the move was successful.", with no word on the command's preview; the help's Move/Copy page says nothing of a refusal) | the preview goes: the selection and the manipulator stand where the document holds them, the dialog keeps what was typed beside the refusal, and any change to the move previews again; a grip dragged then starts from the held place, the distances back to 0; Enter on the canvas refused keeps the tool and the dialog, as OK does |
| U88 | What the status bar shows once a command ends (added 2026-11-05, chunk 6b item N5, P38, decision 150; searched in Autodesk's help and API reference, nothing on the status bar after a command) | the tool's own last prompt or refusal goes when the tool ends, whichever way it ends, and with a dialog that has no tool behind it; what the tool did stays until the next message or command (decisions 57, 77(c), 85), and so does a refusal said in the very moment the tool ends, which would otherwise go unread |
| U89 | An undo that cannot regenerate (added 2026-11-05, chunk 6b item F3, decision 203; Autodesk's help and API reference searched, nothing on a failed undo) | the step stays and what it did stands, the failure said in words; a design that fails with the step and without it takes the step off, to redo, and undo goes on (S32, S33) |
| U90 | The selection after a step takes a selected element away (added 2026-11-06, chunk 6b item F5, decision 205; no Autodesk page read on it) | the element leaves the selection and its label goes; a redo brings it back unselected (S48) |
| U91 | The curve of a closed fit point spline between its fit points (added 2026-11-06, chunk 6b item N12; no Autodesk page read on it) | smooth at every fit point, the seam among them, in chord-length parameters, as an open spline's (S53) |
| U92 | A chamfer's distance on a curved face (added 2026-11-07, decision 243, for Phase 4; Autodesk's Chamfer reference: "Equal Distance: Bevels edges based on an equal distance to each side."; the API's `EqualDistanceChamferTypeDefinition`: "a single distance and has an equal offset from the edge"; neither says how the distance is measured on a curved face, and the kernel probe found three meanings) | OCCT's straight-line (chord) setback, until Autodesk's words settle it |
| U93 | A line whose two ends are fixed one by one, without the line itself picked (added 2026-11-07, decision 246, for item F11; Autodesk's Fix/UnFix help: "The selected geometry turns green, indicating that the geometry is locked.", with no page on this case) | the line stays its own colour: only geometry that is itself fixed is drawn green (the least mechanism) |
| U94 | The status bar's words for a selection (added 2026-11-07, chunk 6b item F7, decision 208; Autodesk's Measure reference, help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/GUID-D070A3CB-729F-410F-9DA4-D9DF7F4D55B5.htm, names the selection types Sketch Point, Vertex, Sketch Line, Sketch Fit Point Spline, Edge, Sketch Arc, Sketch Profile, Face, Body, Component; Autodesk's blog of 7 May 2016, "Select and Get Simple Measurements", shows the readout of one object as "1 Edge" and "1 Face", by the research agent's reading of its picture; no Autodesk word on several objects, or on a circle, a dimension, a constraint, text, an ellipse, a control point spline or a Browser sketch row) | "<n> <Type> selected" in Autodesk's type names, the plural above one: "1 Face selected", "2 Sketch Lines selected"; a selection of more than one type "<n> objects selected"; the unnamed types after Fusion's object names: Sketch Circle, Sketch Ellipse, Sketch Elliptical Arc, Sketch Control Point Spline, Sketch Text, Sketch Dimension, Constraint, and a Browser sketch row "Sketch". Fusion's own readout also gives a measurement, the default measure (backlog P60) |
| U85 | The expression a number given through the API leaves (added 2026-11-04, chunk 6b item N8; Autodesk: "Fusion will create the equivalent expression to display in the dialog", with no word on its unit) | the number with the database unit written, in every design, whatever the row's own unit: `40 mm`, `90 deg`, a plain number as it is; decision 274 (2026-11-11): the equivalent expression in the row's own unit, built as backlog P66 (Phase 2.5); as built until then |
| U96 | The canvas and the window while the Parameters dialog is open (added 2026-11-08, chunk 6b item F10, decision 230; Autodesk Support: "it cannot be up at the same time" as other design work; no Autodesk page says whether the view can be orbited, or what Esc or the close button does with edits waiting for Apply) | the dialog is modal: no click or key reaches the window, the view included, until it closes; Esc and the close button close it with waiting edits kept in italics for the next time, OK applies them and closes (the least mechanism) |
| U95 | An empty design's default home view, its centre and scale (added 2026-11-08, decision 249, for items F12 and N24; Autodesk's ViewCube reference, help.autodesk.com/cloudhelp/ENU/Fusion-GetStarted/files/GS-VIEWCUBE.htm: "Go Home: Returns the camera to the home view." and "Reset Home: Resets the home view to its default."; the research notes' P28: a design opens in its own tab with its own Home view; no Autodesk page says what an empty design's default home view looks like) | the view the app launches with: the isometric corner, the origin at the centre, the launch scale, the same at every press of Home and for every new design; Home in a design that holds geometry is not changed (the least mechanism); with nothing to frame Fit leaves the view as it is, and a design whose only geometry is one point is framed as an empty one, its Home the default home view (S95, the least mechanism) |
| U97 | An expression naming a driven dimension when a parameter moves the geometry (added 2026-11-08, chunk 6b item F13's review, S97; reference 10.3: a driven dimension is "recomputed" and "referenceable by other expressions"; no Autodesk page says whether a dependent takes the same compute's measurement; sources added 2026-11-09 by the planner chat, Autodesk's page Dimension sketch geometry (help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/SKT-CREATE-DIMENSIONS.htm), under "Reference a driven dimension in another dimension": "The computed value for the dimension updates to reflect the value or expression that references the Driven dimension.", and its Tips: "From the Parameters dialog, you can also reference the parameter name of driven or driving dimensions in other sketches, modeling features, and parameter expressions."; neither says whether a later change to the driven dimension reaches the expression in the same compute, so the row stands as built) | as built: the dependent takes the value the driven dimension had at its sketch's last edit, so with `d3 = d2` and width set to 3 in, the driven row reads (38.1 mm) while d3 reads 25.4 mm and its line stays 25.4 mm until the sketch is next edited; a regeneration replays the saved values alone (architecture rules 3 and 8). To confirm in Fusion: whether d3 follows to 38.1 in the same compute |
| U98 | Line's press-drag that starts on an existing curve rather than at a chain's end (added 2026-11-09, chunk 6b item N16, decision 210, the plan's CN1; Autodesk's help settles only the press-drag from a chain's end, SKT-CREATE-LINES: "click and drag to create an arc segment that is tangent to the previous line segment"; section 5.1 infers "perpendicular when press-dragging away from an existing edge") | a first press on the inside of a line (its midpoint included, the midpoint snap or Shift), dragged past the click slop, draws a line perpendicular to that line from the press, and on an arc a line tangent to the arc there; the rubber band runs along the normal or the tangent on whichever side the cursor goes, not to the cursor, with the constraint's glyph beside the cursor, its end snapping to nothing; the release writes a point-on-curve coincident (a Midpoint at the midpoint) at the new line's start and a Perpendicular or Tangent, and the chain goes on from its end; no perpendicular arc; a click there, a drag that stays under 2 px off the line, a press at a crossing of two curves, with Ctrl, or on a circle, an ellipse or a spline start a line as before (S104) |
| U99 | Setup Curvature Display's controls (added 2026-11-09, chunk 6b item N17, backlog P3; Autodesk's "Create splines in a sketch", help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/SKT-CREATE-SPLINES.htm: select the spline, right-click, Toggle Curvature Display; "In the Setup Curvature Display dialog, adjust the Density and Scale of the curvature comb display."; its Curvature Comb Analysis reference gives Density as the teeth "per edge", "Range: 2-100", and Scale as "the scale of the gradient" with no range; no page gives the controls' kind, their defaults, a live preview, what Cancel does or whether the settings are per curve) | the dialog opens in the Command panel when Toggle Curvature Display turns a spline's comb on, and turning it off opens nothing; Density a whole number of teeth along the spline, 2 to 100, starting at the teeth the comb drew before (17 or more, 8 a span); Scale a number times the comb's longest tooth (40 px at 1), 0.1 to 10, starting at 1; both number boxes; each change shows on the comb at once; OK keeps the comb with them; Cancel, Esc, the Command panel's x, another command's dialog taking the panel, Finish Sketch and the spline's deletion take the command back, the comb off and its settings as they were; each spline keeps its own settings while the sketch is open, display state, never saved |
| U100 | Shift over an arc in Line once its start is placed outside the arc's circle, where a tangent line from the start can touch the arc (added 2026-11-09, chunk 6b item N19's review; section 2.3: Shift "forces a coincident snap to a line or arc midpoint, and in the Line tool makes a line tangent to a clicked circle"; section 11 the same; no Autodesk page in hand says which of the two an arc gets there) | the tangent, as built in chunk 4 for circles and arcs; the arc's middle is what Shift forces everywhere else (Line's first point, a start on or inside the arc's circle, where no tangent exists, and every other tool), and Shift over a curve with no tangent (an ellipse, a spline) leaves a line's midpoint beside it |
| U101 | Grid Settings' dialog (added 2026-11-09, chunk 6b item N20, backlog P14; section 2.2; Autodesk's "How to edit your grid spacing in Fusion": the navigation toolbar's Grids and Snaps menu, Grid Settings, "Change from Adaptive or Fixed", Fixed's "major grid spacing length" and "amount of subdivisions"; forum answers: the minor setting is a count, and Snap to Grid snaps to the subdivisions; no page gives the labels, the defaults, or whether the settings are kept with the design) | the dialog in the Command panel: Adaptive or Fixed (Adaptive the default); Major Grid Spacing, a length in the document's unit, 10 mm at first, and Minor Subdivisions, 1 to 100, 5 at first, both used only in Fixed; OK sets them as an app-wide preference and the sketch grid redraws: major lines that far apart, fainter minor lines between them (left out under 4 px apart, built only round what the view shows, and left out in a view tilted and turned so far that it would hold more than 3000 of them in a direction), Snap to grid on the minor step; a Fixed grid's major lines are drawn at any zoom, so far out they stand close (no rule thins them: the user set the spacing); Cancel and Esc change nothing; a major spacing that is not a length is refused in plain words, the dialog open |
| U102 | The toolbar panels' drop-downs and the narrow window (added 2026-11-10, chunk 6b item N22, backlog P26, decision 263; Autodesk's "Sketches in Fusion", help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/SKT-3D-SKETCH.htm, pictures the Sketch contextual tab's row of 25 icons and has no words on the panels' drop-downs; "Create rectangles in a sketch" (SKT-CREATE-RECTANGLES) gives "Create > Rectangle > 2-Point Rectangle" and "Create arcs in a sketch" (SKT-CREATE-ARCS) "Create > Arc > 3-Point Arc", so a family's variants are a submenu; "Create > Mirror" (SKT-CREATE-MIRROR) is flat; no page fetched gives the drop-downs' order or separators, the Select and Inspect panels' entries, or what the toolbar does in a window too narrow for it; decision 268, 2026-11-10: "Selection in Fusion" (help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/SLD-SELECTION.htm, read by the planner chat on 2026-11-10) has "Selection is always active. The active selection mode displays on the toolbar in the Select panel." and "Window selection is the default selection mode."; no Autodesk page found says what a click on Select does while a tool runs) | each panel's name carries a down arrow and opens a drop-down of every tool of the panel JJ CAD has; Create's in the order of the help's Create pages (Line, Rectangle, Circle, Arc, Polygon, Ellipse, Slot, Fit Point Spline, Point, Text; a line; Mirror, Circular Pattern, Rectangular Pattern; a line; Sketch Dimension), Rectangle, Circle, Arc, Polygon and Slot each a submenu of its variants, Fit Point Spline an entry of its own while it is the only spline; Modify's in the order of the help's "Sketch modification tools" list (Fillet, Trim, Extend, Break, Scale, Offset, Move/Copy; a line; Change Parameters); Constraints' the row's twelve in the row's order; Insert's Insert DXF and Insert SVG; the Select panel shows one icon, Select, drawn lit while no tool runs, its drop-down listing Select and Window Selection, and a click on Select while a tool runs ends that tool as Esc does and the icon lights (decision 268, built to the least mechanism); a panel with no tool built (Inspect, until Measure, backlog F7) is not shown; in a window too narrow for the row every panel keeps its name and arrow and icons hide from the right end of the panel showing the most (Constraints, then Create, by turns once they show as many), a hidden icon's tool still run from its drop-down; a tool run from a drop-down lights no icon (U34) |
| U103 | The pattern dialogs' Suppress setting at the dialog's opening (added 2026-11-10, chunk 6b item N25, backlog P29, decision 73; Autodesk's SKT-CREATE-RECTANGULAR-PATTERN and SKT-CREATE-CIRCULAR-PATTERN, Tips: "In the canvas, uncheck the box next to any instance in the pattern to suppress it. The instance is excluded from the pattern." and "Uncheck the Suppress setting to turn off suppression for the pattern. The check boxes are removed from the canvas."; the 3D Rectangular Pattern's page: "Optional: Check Suppression to display a suppression checkbox over each pattern instance in the canvas."; the API's sketch pattern inputs: "This defaults to all instances being visible."; no page says whether the sketch dialog's Suppress starts ticked, nor what ticking it again does to copies unticked before) | ticked when the dialog opens, a check box at each copy (the Tips' "Uncheck the Suppress setting" reads as a setting that starts ticked, and JJ CAD showed the boxes before N25); unticked, the boxes leave the canvas and every copy is made; ticked again, the boxes come back as they were; performed by p2c6b step 28 |
| U104 | Change Active Units' Set as Default and Preferences' Default Units > Design, where Autodesk's words stop (added 2026-11-11, chunk 6b item N26, backlog P33 and A1, decision 270; Autodesk support, "How to change units in Autodesk Fusion": "Click the profile in the upper right corner of Fusion. Select Preferences from the drop-down menu. Click Design under Default Units. Change the Default units for a new design to the desired unit. (metric or imperial) Choose Apply. Click OK."; the API guide's picture `UnitsChangeActiveUnits.png` shows the Unit Type list (Centimeter, Millimeter, Meter, Inch, Foot) and a greyed Set as Default in a millimetre design; no page says when the box is greyed, whether it starts ticked, which units the Preferences page lists, what Cancel does after Apply, how many decimals each unit shows, or what unit a design made by opening a DXF, SVG or STEP file starts in) | Set as Default is greyed and empty while the chosen Unit Type is the unit new designs start in already, live and empty once another is chosen; ticked, OK also makes that unit the default. Preferences opens from the profile button's menu in the Command panel (Fusion's is a window of its own with a page list) on Default Units: Design, listing the same five unit types; Apply writes and stays, OK writes and closes, Cancel and Esc close and keep what was applied; the open design keeps its unit. Shown decimals mm 3, cm 4, m 6, in 4, ft 5. A design made by opening a DXF, SVG or STEP file starts in millimetres (backlog P63); performed by p2c6b step 29 |
| U105 | Create Sketch's plane picked in the Browser (added 2026-11-11, chunk 6b item N27, backlog P34, decision 177; Autodesk's "Edit a sketch", help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/GUID-0EEF7073-6CDE-4E31-AF1A-0811F969F031.htm: "Select the plane or face to create the sketch on. Valid selections are: Origin planes, Work planes, Planar faces on geometry." and "Note: If you select an existing sketch entity or sketch node in the browser, that sketch is edited and a new sketch is not created."; "Selection in Fusion" (SLD-SELECTION): "You can click individual objects in the canvas, the Browser, or the Timeline to select them."; Autodesk Learn, "How to create and edit a basic sketch": "We can pick a plane from the origin folder, right click, and select Create a new sketch."; read by the planner chat on 2026-11-10; no page says in words that a click on an origin plane's Browser row while Create Sketch waits makes the sketch) | while Create Sketch, a tool key outside a sketch, or Insert DXF's or Insert SVG's plane selector waits for a plane, a click on XY plane, XZ plane or YZ plane under the Browser's Origin is taken as a click on that plane in the canvas; with no command waiting the row is only highlighted. The Learn course's right-click on a plane and the Note's sketch node are backlog P64; performed by p2c6b step 30 |
| U106 | Extend that joins a curve to another, and an arc extended until it closes (added 2026-11-11, chunk 6b item N28, backlog P24; the Fusion API's `SketchCurve.extend` (the same words on `SketchLine.extend`, `SketchArc.extend` and `SketchEllipticalArc.extend`, files/fusion_SketchCurve_extend.htm, read 2026-11-11), Return Value: "Returns the modified original curve if the start or end of the curve is extended"; "If the extend joins a curve to another, the two original curves are deleted and a new curve is returned"; "If an arc is extended so as to become a circle, the original arc is deleted and a new circle is returned"; Autodesk's help SKT-TRIM-EXTEND: "Click geometry to extend to the next intersection.", "If no intersection exists, you cannot extend the sketch geometry."; no page says which curves count as joined, what the one curve keeps of the two curves' constraints and dimensions, or when an arc closes) | a line whose extension reaches a line on the same infinite line, or an arc whose way round reaches an arc of the same circle, before any crossing, becomes one curve with it, ending at that curve's far end (elliptical arcs are not joined (backlog P65), nor a construction line with a normal one); a crossing at the very place the other curve begins is the next intersection and is reached first, a second Extend then joining; the one curve keeps the extended curve's own constraints and, of the other's, what still means the same (a join at its far end, Horizontal, Vertical, Parallel, Perpendicular, Concentric, an arc's Equal, a point held on it, a distance to it, its radius), a point that was joined to its near end is held on the curve, and the rest, with any dimension to the end that moves, is removed and named on the status bar; a fixed curve is not merged away (refused in plain words). An arc whose way round meets no crossing before a curve at its own other end becomes a circle, which keeps its centre, radius, Tangent, Concentric, Equal and the points held on it; with no curve at its other end it is refused as before; performed by p2c6b step 31 |
| U107 | Offset round the outside of a convex corner next to a spline or an elliptical arc (added 2026-11-11, chunk 6b item N29, backlog P25, decision 213; Autodesk's help SKT-OFFSET and the API's `OffsetConstraintInput` and `GeometricConstraints.addOffset2` pages name no corner rule for a sketch offset; the API's `OffsetCornerTypes`, the wire-body offset's, lists a Circular, a Linear and an Extended fill for the gap at a corner offset outwards; `OffsetConstraintInput.isTopologyMatched` is true by default; the pages under `files/fusion_*.htm`, read 2026-11-11) | the two offset curves are carried on until they meet at a sharp corner: a line continued, an arc completed, the spline's (or the elliptical arc's) offset straight on along its end tangent, never back past its own end; the copy stays one curve per source, the spline's copy one fit-point spline whose straight tail is sampled with the rest (within 0.001 mm of the ideal path); where the two do not meet that way the offset curves' own crossing is used as before, and with none the corner is refused in plain words ("the corner at the spline and the arc does not meet (offset the curve on its own)"); the inside of the same corner is cut at the crossing as before; performed by p2c6b step 32 |
| U108 | Insert DXF's display on the canvas before OK: what it follows, and where it stands with no sketch active (added 2026-11-11, chunk 6b item N30, KG23; Autodesk's help "Insert a DXF file", SLD-INS-DXF.htm, read whole 2026-11-11 (S149), step 3, the file chosen: "The DXF displays in the canvas and the DXF origin is placed at the sketch origin."; step 5: "Click OK to insert."; after it: "The DXF is inserted into a new sketch and displays in the canvas."; the page does not say that the shown drawing follows Units, X Distance, Y Distance or the ticked layers as they change, names no manipulator (Insert SVG's page names one) and does not say whether the view moves to show it) | the drawing shows in the preview colour as soon as the file is chosen and the sketch is known, and is what OK would insert: it follows Units, X Distance, Y Distance and the ticked layers as each changes (a distance that does not read keeps its last value, the reason on the dialog's message line); no manipulator and no rotation (DX8); the view is fitted to the shown drawing once, when it first shows, and again only when another file is chosen, never when a distance, the units or a layer changes; Cancel puts the view back where it was and OK fits the design as before (item F22, built 2026-11-13; Insert SVG's display the same); the shown curves are drawn as fine as the screen's scale asks, as the inserted curves are, not as fixed 32-sided polylines; with no sketch active the picked plane gets a sketch that holds the display once the file is chosen (Insert SVG's pattern), the plane then settled, and the camera turns square onto that plane as it does for any sketch entered (Auto look at sketch), turning back on Cancel and, before the fit, on OK, which OK replaces with the inserted sketches as one step and Cancel, Esc, the panel's close or Ctrl+Z take away with no step left (DX23); Enter on the canvas is OK and Esc is Cancel; performed by p2c6b step 33; decision 283 and item F22 (S174) |
| U109 | An open spline's own two ends joined to each other: the way to it and what follows (added 2026-11-12, chunk 6b item F17; Autodesk's API `SketchFittedSpline.isClosed` settles the state, section 5.8: merged end points leave the spline open, not periodic, a discontinuity possible at the joint; no Autodesk page read says that a Coincident constraint or a drag is the way to merge them, that the loop is then a sketch profile, which of the two points moves, or what a spline of two fit points does; the Coincident help page, SKT-CONSTRAIN-COINCIDENT, and `GeometricConstraints.addCoincident` name no restriction; forums.autodesk.com and the Fusion blog refused the fetch tool, 403) | the Coincident tool takes the two end points of one fit-point spline or one control-point curve of four poles or more, as it takes any two points: the ends come together where the solve puts them, the curve stays open with a corner at the joint and bounds a closed profile of one curve; a curve of three poles or fewer (a spline of two clicks, or of three clicks with no tangent given at its start; a quadratic curve of three poles), a line, an arc and an elliptical arc are refused as before (three poles joined end to end are a line run out and back, which bounds nothing); both ends' stable names resolve to the one vertex; Trim, Offset on either side (the copy joined at its own corner), Mirror, the patterns and a drag of the joint work on it; Close Spline on it closes it (amended 2026-11-13, chunk 6b item F25, decision 287; `SketchFittedSpline.isClosed` gives no exception for merged ends; what becomes of the repeated fit point, of what named it and of a spline too short is on no Autodesk page read): the joint goes, the last fit point, which repeats the first, goes and every constraint and dimension that named it names the first (one that then says nothing, or what another already says, is dropped), the curve periodic through the fit points that remain, one undo step; ends at one place with no joint, or joined through a third point, take the same path; with fewer than three fit points left it is refused, the count in the message; a dimension between the first and the last fit point refuses it, the dimension named; Open Spline afterwards is any closed spline's and brings no joint back; a drag that drops one end on the other joins them (amended 2026-11-13, F24, U115); performed by p2c6b step 34 |
| U110 | How the Parameters dialog's Value cell writes its number (added 2026-11-12, chunk 6b item F16, decision 278; Autodesk's API guide "Understanding Units in Fusion", Units_UM.htm, on the dialog's Value column: the internal value "shown in the current document default unit" with the decimals set in preferences, read by the planner chat 2026-11-11; the guide settles the unit and says the digits follow Fusion's preferences, section 10.4's general precision and its hide-trailing-zeros setting; it does not show the cell at Fusion's defaults, decision 278's own example reads `25.40`, and JJ CAD has no such preference yet: backlog row P72 (decision 286, 2026-11-12: the cell stays as built until P72 is)) | the number alone, no unit after it, a length in the design's unit and an angle in degrees whatever the row's own Unit, written as a dimension's label writes it: the design unit's decimals (mm 3, in 4), trailing zeros dropped (`25.4`, not `25.40`); a driven dimension's in parentheses; a number with no unit and a Text row as they are; performed by p2c6 step 20 and p2c6b steps 1 and 2 |
| U111 | A point dragged and let go on another point: which of the two keeps its place (added 2026-11-13, chunk 6b item F24, decision 287; Autodesk's API `SketchPoint.merge` (help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_SketchPoint_merge.htm, read on 2026-11-13 through a fetch tool's extraction of the page): "Merges the input sketch point into this sketch point.", "This is the equivalent of dragging a sketch point on top of another sketch point in the user interface."; the page says the input point is deleted and what referenced it references this point, and does not say which of the two is the dragged one or where the merged point lies) | the point let go on (the target) keeps its place and its holds and the dragged point lands on it, where the dragged point can reach it: it is moved onto the target as a drag there would move it, then the join is written; where its own constraints keep it from the target the solve places the two, and a solve that fails is U113's refused drop; JJ CAD's form of the merged point is the badge-less point-to-point Coincident a drawn chain's joints have (section 14.9), the drag and the join one undo step, taken apart by Delete Coincident; a Coincident that held the dragged point on a curve the target is a point of (or the target on the dragged point's curve) goes with the join, since it says nothing more once the two points are one; performed by p2c6b step 35 |
| U112 | How near the other point the release must be (added 2026-11-13, chunk 6b item F24; no Autodesk page read gives a distance) | the drawing tools' point snap: the pointer within 8 px of a point the drawing tools snap to (an end, a centre, a fit point, a sketch point, the sketch origin), the nearest one, read from the pointer as a drawing tool's pick is; while it is in reach the endpoint marker is drawn on that point and the coincident glyph beside the pointer; Ctrl held shows none and joins nothing, as it turns the drawing tools' snaps off (section 2.3); only a point drag joins, never a curve dragged by its body or a spline's handle; a point already joined to the dragged one is no target, nor is a point of construction geometry hidden by Show Construction Geometries off; the marker says a point is in reach, not that the sketch will take the join (a join the solve refuses is U113's); performed by p2c6b step 35 |
| U113 | A drop the sketch cannot take (added 2026-11-13, chunk 6b item F24; `SketchPoint.merge` returns false when the merge fails and says no more; no Autodesk page read says what the user interface does) | nothing is written: the geometry goes back to where it was before the drag, no undo step is left, and the status bar says why, naming what the join conflicts with ("... was not joined and went back: the join conflicts with d1 (28 mm) ..."); held by `tests/unit/sketch/test_drop_join.py` and `tests/ui/sketch/test_chunk6b_drop_join.py` |
| U114 | What is drawn at the joint a drop makes (added 2026-11-13, chunk 6b item F24; no Autodesk page read shows it) | what a drawn chain's joint shows: the two curves meeting with no free-end ring and no badge (section 14.9); performed by p2c6b step 35 |
| U115 | A curve's end dragged onto another point of the same curve (added 2026-11-13, chunk 6b item F24; no Autodesk page read covers it) | a spline's end on its own other end makes U109's joined spline; a line's, an arc's or an elliptical arc's end on its own other end (and the two ends of a spline too short to join, U109) is refused, the curve back where it was and the status bar saying "... two points of the same curve cannot be joined to each other", no marker shown over such a point; any other point of the dragged point's own curve (an arc's centre, a spline's neighbouring fit point) is no target at all, so a drag that ends near one is an ordinary drag and a point behind it can still be reached; performed by p2c6b step 35 |

---

## 16. ROADMAP Phase 2 items with no Fusion equivalent

These are JJ CAD decisions, not Fusion behaviours to copy:

- **Degrees-of-freedom display** (ROADMAP): Fusion has none. JJ CAD's DOF count is an addition; keep Fusion's colour cues too.
- **AutoCAD-style command line with typed aliases** (ROADMAP, optional): Fusion has only the S search box. Keep S behaviour; the command line is extra.
- **Over-constraint detection "flagged, never silently wrong"**: Fusion's behaviour (section 9.3) satisfies this; the UNCONFIRMED dialog texts can be written fresh in plain English.
- **DXF/SVG import and export**: Fusion's Insert DXF/SVG is outside this document's scope.
- **Ellipse constraints**: Fusion offers concentric on ellipses; tangent/equal on ellipses are not documented.

---

## 17. Sources

Autodesk help (static pages under `help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/`): SKT-CREATE-LINES, -RECTANGLES, -CIRCLES, -ARCS, -POLYGONS, -ELLIPSE, -SLOTS, -SPLINES, -CONIC-CURVE, -POINT, -TEXT, SKT-EXPLODE-TEXT, SKT-CREATE-MIRROR, -RECTANGULAR-PATTERN, -CIRCULAR-PATTERN, SKT-SKETCH-CREATE-PROJECT-INCLUDE, SKT-INCLUDE-3D-GEOMETRY, SKT-SKETCH-MODIFY-TOOLS, SKT-ADD-FILLETS, SKT-TRIM-EXTEND, SKT-BREAK, SKT-OFFSET, SKT-SCALE, SKT-CONSTRAINTS, SKT-CONSTRAIN-* (all twelve), SKT-FULLY-DEFINE-CONSTRAIN-SKETCH, SKT-CREATE-DIMENSIONS, SKT-SKETCH-CREATE-DIMENSIONS, SKT-CONSTRUCTION-GEOMETRY, SKT-3D-SKETCH, SKT-CREATE-3D-SKETCH, SKT-FINISH-SKETCH, the Sketch Palette reference (GUID-4183A4B7), Edit a sketch (GUID-0EEF7073), point coincidence (GUID-685B9D79); `Fusion-Model/files/`: SLD-USE-MOVE-COPY, SLD-MOVE-COPY-GEOMETRY, SLD-SELECTION, SLD-SELECTION-MODES, SLD-MODIFY-PARAMETERS, SLD-MODIFY-CHANGE-PARAMETERS, DSN-REF-PARAMETERS-UNITS, parameters reference (GUID-76272551); `Fusion-Drawing/files/DWG-SKETCH-CONSTRAIN`; `Fusion-GetStarted/files/` marking menu reference (GUID-6514ABC1) and preferences reference (GUID-878489CD); Fusion API pages: FusionProductPreferences, core_UnitAndValuePreferences, SketchDimensions_addAngularDimension, PolygonConstraint, fusion_CircularPatternConstraint, SketchConicCurve_rhoValue, SketchLines_addTwoPointRectangle, SketchLines_addCenterPointRectangle.

Autodesk shortcut list: https://www.autodesk.com/shortcuts/fusion-360

Autodesk blog: fusion-360-sketch-environment; fusion-sketches; fusion-360-sketch-fundamentals; how-to-create-and-modify-sketch-geometry-in-fusion-360; how-to-switch-between-sketching-modeling-environments-keyboard-shortcuts; fusion-360-tech-tip-sketching; how-to-project-geometry-onto-a-sketch-plane-in-fusion; view-edit-sketch-dimensions-autodesk-fusion; sketching-basics-in-autodesk-fusion; return-of-the-dimensions; sketch-dimensions-autodesk-fusion; dimensions-in-sketches-fusion; mastering-sketch-constraints-autodesk-fusion-tutorial; how-to-edit-a-sketch-dimension-in-fusion-360; arc-dimensioning-autodesk-fusion; quick-tip-sketching-tangent-arcs; sketch-control-point-splines-faq (all under https://www.autodesk.com/products/fusion-360/blog/).

Autodesk knowledge articles: How to edit your grid spacing; Grid changes its spacing after zooming; Cannot snap to objects when sketching; Cannot select edges to offset.

Autodesk University handout MFG121944 (Jeff Strater, "Sketching Tips").

Added in session 4g (2026-10-22): the forums.autodesk.com threads unfixed-origin-is-this-possible (td-p/9572771, 2020), how-do-i-quot-unlock-quot-a-sketch-point-from-the-origin (td-p/5955430, 2015), how-to-prevent-sketches-from-ever-snapping-to-origin (td-p/10137404, 2021) and drawing-workspace-cursor-feedback (m-p/13308060, 2022 to 2025); Autodesk support articles "Cannot select or snap to the origin in Fusion" (2025) and "How to edit the toolbar in Fusion" (2026); the Fusion API guide's User Interface Customization page; the blog post fusion-360-fresh-new-look (2018); the help pages SKT-CREATE-POLYGONS, SKT-CREATE-SLOTS, SKT-ADD-FILLETS, SKT-REF-TEXT-DIALOG and SKT-OFFSET (read for which tools have a dialog).

Autodesk forum threads (staff answers from Jeff Strater, Nicolas Xu, Rohit Bapat and Autodesk Support weighted highest): tab-key-won-t-lock-dimension; seeing-dimensions-while-applying-lines; glyphs; sketching-click-dragging-while-in-line-mode; continue-sketching-lines-after-the-second-click; erroneous-short-lines-in-sketches; centre-rectangles-centre-shifts; how-to-add-polygon-or-pattern-constraint; sketch-rectangular-pattern-copies-not-copying-all-constraints; break-link-on-pattern; how-to-edit-projections; convert-entities; help-using-fillet-tool-on-2d-sketch; fillet-in-sketch-does-not-work-between-circle-and-line; trim-removes-constraints; trim-operation-not-working; can-t-break-line-at-single-point; negative-offset-in-sketch-not-working; sketch-offset-bugs-and-weird-behaviour; offset-multiple-sketch-curves; change-an-offset-operation; offset-mode-change; drag-fully-constrained-sketch; sketch-mirror-with-optional-persistent-symmetry; keep-a-mirrored-fully-defined-sketch-symmetrical; moving-a-line-breaks-constraints; moving-a-sketch-changes-its-shape; moving-things-in-sketch; easy-way-to-remove-constraints; over-constrained-warning-when-deleting-dimension; missing-break-link-option; select-entire-area-enclosed-by-a-profile; red-lock-icon-on-a-sketch-icon; auto-project-preferences; after-extrude-the-sketch-is-hidden; create-a-sketch-doesn-t-focus-on-object; go-home-after-finished-sketch; don-t-create-empty-sketches; gridlines-change-when-zooming; setting-the-snaps; snap-option-in-sketch-palette; how-do-i-turn-object-snap-on; turning-off-the-grid; overconstrained-sketch; sketch-geometry-overconstrained; escape-key-does-not-function-like-it-used-to; using-last-command-again; hotkey-for-exiting-sketch; line-color-in-sketch; sketch-auto-hide; normal-construction-menu-entry; how-to-display-hidden-dimensions; constraints (td-p/5619317); underconstrained; dimension-diagonal-line; fix-unfix-error-message; identifying-and-removing-constraints; preference-to-disable-auto-constraint-creation; sketch-automatic-constraint-creation-disable-specific; naming-dimensions-as-you-go; dimensions-using-user-parameters-only-show-fx; display-sketch-dimension-as-expression; define-parameters-on-the-fly; no-auto-fit-after-first-dimension (all under https://forums.autodesk.com/).

Third-party: Product Design Online hotkeys; vdci.edu sketch tools; Noble Desktop constraints and marking menu; jheyman Fusion 360 survival guide; Kevin Lynagh / Craig clarifications; Lynda "Terminating line chain creation" and "Click-hold line"; SourceCAD Fusion tips; Imagine That 3D spline tutorial; Fabbaloo on Text On Path; UMD Dozuki sketch modifications guide; Langmuir forum on text profiles.
