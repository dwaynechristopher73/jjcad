# Fusion 360 versus SolidCraft: the capability gap list for JJ CAD

Research document, 25 Oct 2026, by the CAD/CAM BUILD Project review chat. Companion to `capability-blueprint.md`, `solidcraft-analysis.md` and `solidcraft-command-list.md`; planning input for the Phase 2 close-out planning session (Block C) and for every later phase's planning. Nothing here changes the approved Phase 2 plan.

**Updated 28 Oct 2026 at chunk 5's merge (the review chat):** the Sketch rows for Rectangular and Circular Pattern, Move/Copy and Sketch Scale read built (chunk 5 items 7 to 9), and section 20's Sketch and total counts follow. Nothing else changed.

**The roles, stated by Dwayne on 25 Oct 2026.** Autodesk Fusion 360, with every workspace and every add-on extension, is the target: JJ CAD is to be as good as or better than Fusion. SolidCraft (Tangency Labs, open source, Rust, MIT OR Apache-2.0) is a speed-up tool only: a reference for layout and, where its licence and quality allow, for code snippets, so JJ CAD's code gets up to speed quickly. It has bugs and it lacks capabilities Fusion has. This document lists, capability by capability, what Fusion has, whether SolidCraft has it, and where JJ CAD stands, so the work to add is known and nothing SolidCraft lacks is mistaken for "not needed".

**Sources, and only these.** Fusion's capabilities: the Project's capability blueprint (20 Oct 2026) and Autodesk's product structure (workspaces and the extensions named in the Fusion column). SolidCraft: `solidcraft-command-list.md` (its `docs/features.md` at commit `edf57ce`, 23 Oct 2026), `solidcraft-analysis.md` (code read the same day) and a survey of the repository on 25 Oct 2026 at HEAD `bbc3aa4` (v0.22.0; section 22 says what it found and how). JJ CAD: `ROADMAP.md` and `STATUS.md` at `689c95b` (25 Oct 2026). A cell no source settles reads **not found**.

**How to read a row.** *Fusion*: `core` means in Fusion's standard product; `ext: <name>` means it needs one of Fusion's paid extensions (Manufacturing, Simulation, Generative Design, Product Design, Signal Integrity, Nesting & Fabrication). *SolidCraft*: `has` (a command exists), `partial: <what is missing>`, `lacks` (no command; "deferred" in its roadmap counts as lacks), `planned` (an issue or RFC exists, nothing built), `buggy: #<issue>` (exists, with an open bug named), `not found`. *JJ CAD*: `built (<where>)`, `planned: Phase <n>`, `backlog <row>` (in `fusion-parity-backlog.md`), `later (<where the blueprint puts it>)`, `not planned (<reason>)`. A gap for JJ CAD is any row whose JJ CAD cell is not `built`.

**Glossary (plain words).** *Workspace*: Fusion's top-level mode (Design, Render, Animation, Simulation, Manufacture, Drawing, Electronics). *Extension*: a paid Fusion add-on that unlocks tools. *Parametric / timeline*: every step is recorded and can be edited later; the part rebuilds. *Direct edit*: pushing and pulling faces without a recorded step. *Constraint*: a rule between sketch parts (parallel, equal). *DOF*: how many numbers a sketch can still change. *B-rep*: exact solid geometry (faces, edges). *Mesh*: triangles only (STL). *T-spline / Form*: clay-like freeform surface modelling. *Toolpath*: the route a cutter follows. *Post-processor*: turns a toolpath into a machine's G-code dialect. *Nesting*: packing parts on a sheet or hide. *PMI / GD&T*: tolerance symbols on drawings. *Kernel*: the geometry engine (OCCT for JJ CAD; truck for SolidCraft, being replaced).

---

## 1. Sketch

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Line and polyline chain, tangent arc by drag | core | has | built (Phase 2 chunks 1, 4) | |
| Rectangles: 2-point, 3-point, center | core | has | built (chunk 4) | SolidCraft adds Rounded Rectangle (not Fusion) |
| Circles: center, 2-point, 3-point, 2-tangent, 3-tangent | core | has | built (chunk 4); 2-tangent to lines only, backlog P4 | |
| Arcs: 3-point, center point, tangent | core | has | built (chunk 4) | |
| Polygons: circumscribed, inscribed, edge | core | has | built (chunk 4, composite constraint) | |
| Ellipse | core | has | built (chunk 4) | |
| Slots: center-to-center, overall, center point, 3-point arc, center point arc | core | has | built (chunk 4) | |
| Conic curve (Rho) | core | has | backlog P8 | |
| Fit-point spline with handles | core | has | built (chunk 4) | |
| Control-point spline, degree 3 and 5 | core | has | backlog P7 | |
| Point | core | has | built (chunk 4) | |
| Text (font, size, flips, explode to curves) | core | has | built (chunk 4) | |
| Text on Path | core | not found | backlog P9 | |
| Mirror (symmetry links) | core | has | built (chunk 5 item 6) | |
| Rectangular and Circular Pattern (pattern constraint, suppress, edit by glyph) | core | has; buggy: #6529 (rectangular pattern "operation failed"); circular pattern cannot take a construction axis reference | built (chunk 5 item 7; P20 the origin pickable); the dialog's Suppress setting backlog P29 | decisions 18 to 22 settle the Fusion rules |
| Project / Intersect / Include 3D Geometry / Project To Surface / Intersection Curve | core | has | backlog F1 (Phase 4) | needs bodies |
| Sketch Dimension: all types, driven, expressions with units | core | has (14 kinds, driven, inline boxes) | built (chunk 3) | |
| Constraints: coincident, collinear, concentric, midpoint, fix, parallel, perpendicular, horizontal/vertical, tangent, curvature, equal, symmetry | core | has; buggy: #6537 (crash in `sketch.constraint.coincident`) | built (chunk 2); curvature spline-to-spline backlog P2 | |
| Over-constraint handling: dimension goes driven, constraint refused with a reason | core | has (redundant-vs-conflict rule; DOF by Jacobian rank) | built (chunks 2, 3) | SolidCraft's rule is a second source (analysis B2) |
| AutoConstrain (AI proposes constraint sets) | core (2025 feature) | has (AutoConstrain, from datum, finish with AutoConstrain) | later (blueprint: AI add-on) | |
| Sketch Fillet (repeating, radius carried) | core | has | built (chunk 5 item 4) | |
| Trim, Extend, Break | core | has (+ Trim Along Path, not Fusion) | built (chunk 5 item 3) | |
| Offset (associative link, offset dimension, flip, sides) | core | has; buggy: #6543, #6547 (offset "operation failed", "cannot offset a G2 curve"), `kernel-paused` | built (chunk 5 item 5) | convex spline corner refused, backlog P25 |
| Move/Copy with manipulator; Rotate drops blockers | core | has | built (chunk 5 item 9) | |
| Sketch Scale | core | has | built (chunk 5 item 8) | |
| Sketch chamfers | not in Fusion | has (3 kinds) | not planned (not Fusion; close-out "Not Fusion" list) | |
| Sketch palette: grid, snap, slice, show points/dimensions/constraints/profiles/projected/construction, Look At, 3D sketch | core | partial: palette options exist; 3D sketch through 3D line/point/spline commands, not a palette mode | built (chunk 1); slice and 3D sketch backlog F3; grid settings P14 | |
| Normal/Construction and Centerline toggles | core | has | built (chunk 1) | |
| Snapping and inference glyphs, tracking lines, Ctrl suppress, Shift midpoint | core | has (snap inference) | built (chunk 4) | |
| Change Parameters: user parameters, expressions, favorites, search, sort, CSV import/export | core | has (favourites, comments, graph, CSV/JSON import/export, autocomplete) | built (chunk 3) minus favorites/CSV/sort: backlog P12 | |
| Insert DXF / SVG into a sketch | core | has | planned: chunk 6 (importers, API 1.11) | |
| Insert Canvas (image) and calibrate; Decal | core | has | planned: Phase 3 (traced outline from a photo); decal not planned | |
| Insert McMaster-Carr part | core | partial: a local standard-parts and fastener library, no McMaster link | not planned | |
| Sketch on a body face; Redefine Sketch Plane | core | has | face: Phase 4 (F2); redefine: backlog F6 | |
| Finish Sketch; a solid tool (E) finishes implicitly | core | has | finish built; implicit finish backlog F4 | |
| Fully constrained padlock in the Browser; DOF readout | padlock only | partial: fully constrained geometry turns black; no padlock found | built (padlock, chunk 3) + DOF label (JJ CAD addition) | |
| Curvature comb display | core | has (inspect) | built (chunk 4); density/scale backlog P3 | |
| Selection: window, crossing, freeform, paint; filters; select through / Select Other | core | partial: window, crossing, Select Other, a selection filter; no freeform or paint | window and crossing built (Phase 1); freeform/paint P10; filters P11 | |
| Marking menu with fixed Undo/Redo/OK/Cancel/Repeat | core | has (right-click, eight commands around the cursor) | built (Phase 1) | |
| Command line (typed coordinates and aliases) | not in Fusion | partial: the S search runs `id {json}`; CLI and scripts, not an in-canvas line | built (chunk 4, JJ CAD addition) | |
| Sketch units in document settings (mm/in) | core | has (document.units) | model yes; UI backlog P23 (chunk 6) | |
| Export sketch as DXF | core (via drawing/export) | has | planned: chunk 6 | |

## 2. Solid modelling

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Extrude (one/two sides, to object, thin, taper, join/cut/intersect/new body) | core | has; buggy: #6518, #6535, #6536, #6559 (extrude "operation failed" / "unexpected result") | planned: Phase 4 | |
| Revolve | core | has; buggy: #6548 | planned: Phase 4 | |
| Sweep (path, path + guide rail, guide surface) | core | partial: rails along sharp-corner paths refused | planned: Phase 4 | |
| Loft (rails, centerline, tangent/smooth ends) | core | partial: holes through sections only with matching counts; buggy: #6542 (surface loft) | planned: Phase 4 | |
| Rib and Web | core | has | rib planned: Phase 4; web not planned (add to Phase 4) | |
| Emboss | core | partial: planar faces and full cylinders; general curved faces missing | not planned (add to Phase 4 list) | |
| Hole (simple, counterbore, countersink, threaded, standards) | core | has (ISO metric, UNC/UNF, G, Rp) | planned: Phase 4 | |
| Thread (modelled and cosmetic) | core | partial: modelled threads are faceted cuts, M3 to M20 only, no tolerance classes or left-hand | planned: Phase 4 (exact helical) | |
| Primitives: box, cylinder, sphere, torus, coil, pipe | core | has | not planned (Phase 4 covers them by sketch + extrude; add primitives) | |
| Press Pull / direct edit recorded in history | core | has | planned: Phase 4 | |
| Fillet: constant, variable radius, rule fillet, G2 curvature-continuous, chordal, setbacks | core | partial: constant, variable, chord, per-edge radius, corner patches; G2 only on straight edges between planes; no setbacks, no fillets along curved edges between curved faces; buggy: #6520, #6522, `kernel-paused` | planned: Phase 4 (OCCT; validate and retry) | the hardest open item for any OCCT-based CAD |
| Chamfer (equal, two distance, distance + angle) | core | has; buggy: #6555 | planned: Phase 4 | |
| Shell (inside/outside, multiple thickness) | core | partial: planes, cylinders, cones, spheres, tori; corner limits; buggy: #6564 | planned: Phase 4 | |
| Draft | core | partial: convex planar bodies and walls | planned: Phase 4 | |
| Scale | core | has | not listed (add to Phase 4) | |
| Combine (join, cut, intersect, keep tools) | core | partial: about half of its own fuzzed designs pass without a kernel error; buggy: #6544 | planned: Phase 4 (OCCT BOPAlgo) | |
| Offset Face, Replace Face, Split Face, Split Body, Silhouette Split | core | partial: replace face parallel only; silhouette split not found; buggy: #6534 (split body) | split body/face planned: Phase 4; offset/replace face not listed | |
| Move/Copy bodies and components; Align | core | has | planned: Phase 4 | |
| Rectangular, circular and path patterns; Mirror; suppress instances | core | has (features, bodies, components) | planned: Phase 4 | |
| Boundary Fill | core | has | not planned (add to Phase 4 or 10) | |
| Thicken (surface to solid) | core | has | planned: Phase 10 | |
| Physical Material and Appearance libraries | core | has | planned: Phase 4 (material for mass), Phase 12 (appearance via Blender) | |
| Construction planes (offset, at angle, tangent, midplane, 3 points, 2 edges, along path), axes, points | core | has (8 plane, 5 axis, 6 point types) | planned: Phase 4 | |
| Derive (one design from another, linked) | core | partial: insert design with link, update, relink, break | not planned | |
| Base feature (non-parametric edits inside history) | core | not found | not planned | |
| Timeline: rollback, reorder, suppress, group, edit, compute all, dependents | core | has; buggy: #6539 (crash in `timeline.edit`) | planned: Phase 4 | |
| Capture Design History on/off (direct modelling mode) | core | not found | not planned | |
| Configurations (table, rules, themes) | core | has (table, typed rules, per-row materials) | later (blueprint Phase 4 P2) | |
| Measure, section analysis, mass properties, centre of mass | core | has | planned: Phase 4; measure backlog F7 | |
| Interference, clearance | core | has | planned: Phase 6 | |
| Zebra, draft, curvature map, accessibility, minimum radius, isocurve analysis | core | has | not planned (add to Phase 10) | |
| Validate every result with a plain-English error and fix | Fusion: timeline warnings | has (panic guard, result check, retry diagnostics) | rule 5 since Phase 0 | |

## 3. Surfaces

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Patch (boundary fill of a loop, tangent/curvature) | core | has | planned: Phase 10 | |
| Surface extrude, revolve, sweep, loft | core | has; buggy: #6542 (surface loft) | planned: Phase 10 (loft) | |
| Ruled surface | core | has | not listed (add to Phase 10) | |
| Offset surface | core | has | planned: Phase 10 | |
| Trim, Extend, Untrim | core | partial: extend on straight edges of planar surfaces only | trim/extend planned: Phase 10 | |
| Stitch / Unstitch | core | has | planned: Phase 10 | |
| Reverse Normal | core | has | not listed | |
| Surface fillet | core | planned (#769) | not listed (add to Phase 10) | |
| Boundary surface, Blend surface, Match, Fair | partly (Fusion has blend via fillet; no "fair") | has | not planned | SolidCraft exceeds Fusion here |
| Thicken | core | has | planned: Phase 10 | |
| Continuity analysis (G0/G1/G2) | core | has | not planned (add to Phase 10) | |

## 4. Form (T-spline / SubD)

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Create form: box, plane, cylinder, sphere, torus, quadball, pipe, face, extrude, revolve, sweep, loft | core | lacks ("FORM (T-splines)" deferred until further notice) | planned: Phase 12 as SubD in Blender over the live bridge (decision S1, 25 Oct 2026); native SubD on OpenSubdiv a Phase 10 option | `scope-blender-electronics-cloud.md` §1 |
| Edit Form (push/pull, rotate, scale, soft modification), symmetry, crease, insert edge, subdivide, bridge, fill hole, merge edge, weld vertices | core | lacks | planned: Phase 12 (Blender's SubD and sculpt tools; S1) | |
| Convert Form to B-rep; Thicken; Make Uniform | core | lacks | planned: Phase 10 (mesh and SubD to solid; S1) | no open T-splines exist; SubD-to-NURBS by bicubic patches (Rhino's method) |

## 5. Mesh

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Insert mesh (STL/OBJ/3MF/glTF), units, scale | core | has (render, measure, move, export) | planned: Phase 5 | |
| Convert Mesh to B-rep: faceted, prismatic (planar/cylindrical faces), organic (T-spline) | core | partial: constant-section reconstruction only | planned: Phase 10 "mesh to solid for simple meshes"; prismatic later (blueprint P3) | |
| Repair (holes, flips, self-intersections), Reduce, Remesh, Smooth | core | lacks ("MESH" deferred) | planned: Phase 5 (repair), Phase 10 (remesh, reduce) | |
| Plane Cut, Combine (mesh booleans), Separate, Shell, Erase and Fill, Reverse Normal | core | lacks | planned: Phase 5 (Manifold booleans); others not listed | |
| Generate face groups; Mesh Section sketch; Fit curves to section | core | partial: fit curves to a mesh section | planned: Phase 10 | |
| Tessellate (body to mesh, quality controls) | core | has (save as mesh, 3MF with face tags) | planned: Phase 5 (export resolution) | |
| Mesh paint / selection by face group | core | lacks | planned: Phase 12 (Blender sculpt over the bridge; S1) | |

## 6. Sheet metal

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Sheet metal rules (thickness, K-factor, bend radius, reliefs), rule library | core | has | planned: Phase 7 | |
| Flange (edge, contour, multiple edges, height datum), Bend | core | has (base, edge, contour flange; fold) | planned: Phase 7 | |
| Hem | core | has | not listed (add to Phase 7) | |
| Unfold / Refold | core | has | planned: Phase 7 | |
| Flat pattern, bend lines, bend table, DXF export | core | has (oracle-tested) | planned: Phase 7 | SolidCraft's unfold design is borrow B9 |
| Convert to sheet metal | core | has | later (blueprint P2) | |
| Perforate / punch | partial (hole, library punches via add-ins) | has | not planned | |
| Sheet metal drawing notes (bend table in drawing) | core | lacks (no drawings) | planned: Phase 8 | |

## 7. Plastic parts

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Plastic rules (wall, draft, rib ratios) | core (Plastic tab) | has | not planned | |
| Boss, Lip, Rest, Snap Fit | core | has | not planned | SolidCraft matches Fusion; JJ CAD has no plastic tab in the roadmap |
| Draft analysis for moulding | core | has | not planned | |
| Injection moulding simulation (fill, sink, weld lines) | ext: Simulation / Product Design | lacks | not planned | |
| Volumetric lattice | ext: Product Design | lacks | later (blueprint Phase 13 implicit/lattice) | |

## 8. Assemblies and joints

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Components, occurrences, activate, ground, isolate | core | has | planned: Phase 6 | |
| Joint (rigid, revolute, slider, cylindrical, pin-slot, planar, ball), As-built joint, Joint origin | core | has (all seven) | planned: Phase 6 | |
| Joint limits, Drive joints, Motion link, Rigid group | core | has | drive and limits not listed (add to Phase 6) | |
| Gear, rack and pinion, cam, screw relations | partial (motion link covers ratios) | has (dedicated commands) | not planned | SolidCraft exceeds Fusion's dedicated set |
| Contact sets, enable all contact | core | has (contact checks sampled, not continuous) | not planned (add to Phase 6) | |
| Motion study (keyframes, playback, trace, plot) | core | has (play, plot, trace, interference, export) | later (blueprint Phase 5 P2) | |
| Interference and clearance check | core | has | planned: Phase 6 | |
| Bill of materials (properties, export) | core (via Drawing parts list and BOM add-in) | has | planned: Phase 6 | |
| Exploded view (Animation workspace) | core | has | planned: Phase 6 | |
| Insert external design with link; update links; break link | core | has | not planned (Phase 12 lists Git versions only) | |
| Standard parts / fastener library | core (McMaster-Carr insert) | has (local library, insert, resize); buggy: #6552 | later (blueprint Phase 5 P2) | |
| URDF export (robotics) | not in Fusion core | has | not planned | |

## 9. Parameters and configurations

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| User parameters with units and expressions, model parameters, favorites | core | has | built (chunk 3) minus favorites: P12 | |
| Expression functions, unit conversion in fields | core | has | built (chunk 3) | |
| Parameter import/export (CSV) | via add-ins | has (CSV and JSON) | backlog P12 | |
| Configurations: table, rows, columns, rules, preview, activate | core | has | later (blueprint Phase 4 P2) | |
| Design properties / metadata; part number, description | core | has | not planned (add to Phase 6 BOM) | |

## 10. Drawing

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Drawing from design or animation; sheets, sizes, title blocks, templates | core | planned (M11 deferred; RFC #860; workspace shown "coming later"); only Export Current View as DXF exists | planned: Phase 8 | |
| Base, projected, section, detail, auxiliary, break, exploded views; scale, style, hidden lines | core | lacks | planned: Phase 8 | |
| Dimensions: linear, aligned, angular, radius/diameter, ordinate, baseline, chain; retrieve model dimensions | core | lacks | planned: Phase 8 | |
| Notes, leaders, center marks and lines, hole and thread notes, bend notes/table | core | lacks | planned: Phase 8 | |
| GD&T feature control frames, datums, surface texture symbols (ASME/ISO) | core | lacks | later (blueprint Phase 6 P2) | |
| Balloons and parts list (BOM table), custom tables | core | lacks | planned: Phase 8 | |
| Associativity (model edits update the drawing) | core | lacks | planned: Phase 8 | |
| Export PDF, DWG, DXF, CSV; print | core | lacks (no PDF or DWG anywhere) | planned: Phase 8 (PDF, DXF) | |
| Drawing Automation (AI places views and dimensions, fastener detection) | core (2025) | lacks | later (blueprint Phase 6 AI hook) | |
| Model-based definition / PMI on 3D | partial | lacks | later (blueprint P3) | |

## 11. Render

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Appearances library and per-face assignment, texture map controls | core | has | planned: Phase 12 (via Blender) | |
| Scene settings: environment HDRI, ground, shadows, camera, exposure | core | has (HDR environments, studio lights, camera settings; v0.22.0) | planned: Phase 12 (Blender renders set up from JJ CAD's materials; S1) | |
| In-canvas ray-traced render; local render; cloud render | core | partial: CPU raster and a GPU path tracer on Vulkan only (#3217), "a draft" by its own docs; buggy: #6561, #6519 (shader compile, memory); no cloud | planned: Phase 12 (Blender Cycles in the background; S1); an in-app preview through Qt Quick 3D or Mitsuba/LuxCore wheels is a later option; no cloud | |
| Render gallery, turntable image | core | not found | planned: Phase 12 (Blender turntables; S1) | |
| AI render from prompt | core (Autodesk Assistant) | lacks | not planned | |
| Decals | core | has | not planned | |

## 12. Animation

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Storyboards, timeline, transform components, callouts | core | partial: motion-study animation export, no storyboard workspace ("coming later") | planned: Phase 12 (Blender animation over the bridge; S1) | |
| Auto explode (one level, all levels), manual explode | core | has (exploded views) | planned: Phase 6 (exploded view) | |
| Video export (AVI/MP4) | core | partial: motion animation export | planned: Phase 12 (Blender; S1) | |

## 13. Simulation

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Static stress (linear), modal frequencies | core (local solve) | lacks (workspace "coming later"; material cards "do not provide a solver"; sibling fieldcraft is a separate program) | planned: Phase 11 (Gmsh + CalculiX) | |
| Thermal, thermal stress | core | lacks | not planned | |
| Structural buckling, nonlinear static, event simulation | ext: Simulation | lacks | not planned | |
| Shape optimization | ext: Simulation | lacks | planned: Phase 13 (topology optimization) | |
| Injection moulding simulation | ext: Simulation | lacks | not planned | |
| Electronics cooling | ext: Simulation | lacks | not planned | |
| Study setup: materials, constraints, loads, contacts; mesh settings; results (stress, displacement, safety factor); report | core | lacks | planned: Phase 11 | |

## 14. Generative design

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Design space: preserve and obstacle geometry, starting shape | ext: Generative Design | lacks | planned: Phase 13 (as topology optimization) | |
| Load cases, materials, objectives (mass, stiffness), manufacturing constraints (additive, 2.5/3/5-axis milling, die casting, 2-axis cutting) | ext: Generative Design | lacks | partial in Phase 13 (loads, constraints); manufacturing constraints not planned | |
| Cloud solve, outcome explorer, compare, create design from outcome (editable) | ext: Generative Design | lacks | Phase 13 returns a mesh body only | |

## 15. Manufacture (CAM)

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Setup: milling, turning, cutting, additive; stock; WCS; fixtures | core | lacks (deferred; "out of scope for now, anyone who wants to own one is welcome") | planned: Phase 9 | |
| Tool library (local and cloud), feeds and speeds, holders | core | lacks | planned: Phase 9 | |
| 2D: Face, 2D Adaptive, 2D Pocket, 2D Contour, Slot, Trace, Thread, Bore, Circular, Engrave, 2D Chamfer | core | lacks | planned: Phase 9 (face, contour, pocket, drill, engrave, adaptive); slot/trace/thread/bore/circular/chamfer not listed | |
| Drilling (drill, bore, tap, chip-break cycles) | core | lacks | planned: Phase 9 (drill) | |
| 3D: Adaptive, Pocket, Parallel, Contour, Ramp, Horizontal, Pencil, Scallop, Spiral, Radial, Morphed Spiral, Project, Morph, Flat | core (several ext: Manufacturing) | lacks | planned: Phase 9 (parallel, waterline via OpenCAMLib); the rest not listed | |
| Steep and Shallow, Rotary, Swarf, Multi-axis contour, Flow, Blade | ext: Manufacturing | lacks | later (blueprint Phase 10 P2/P3) | |
| Turning: face, profile, groove, thread, part, drill, chamfer; mill-turn | core; mill-turn ext | lacks | later (blueprint Phase 10 P2) | |
| Cutting (laser, plasma, waterjet): 2D profile, lead-ins, kerf, tabs, cut order | core | lacks | planned: Phase 9 (laser and knife) | |
| Nesting (true-shape, multi-sheet, reports) | ext: Nesting & Fabrication | lacks | planned: Phase 3 (leather nesting, own NFP + GA) | |
| Additive: FFF, MBJ, SLS/SLM setups, orientation, supports, slicing, arrangement | core (FFF) + ext (metal) | partial: STL/3MF export and "Send to slicer" to an installed slicer; no slicing, orientation or supports in-app | planned: Phase 5 (checks, 3MF, slicer hand-off) | |
| Toolpath simulation: stock removal, collision, machine simulation | core; machine sim ext | lacks | planned: Phase 9 (stock removal, gouge check) | |
| Rest machining, stock from previous operation | core | lacks | later (blueprint Phase 9 P2) | |
| Post processors (.cps library, editor), NC programs, machine library with kinematics | core | lacks | planned: Phase 9 (Python posts, versioned API; machine definitions Phase 2.5) | |
| Probing: WCS probe, geometry inspection; Inspection results | ext: Manufacturing | lacks | later (blueprint Phase 10 P3) | |
| Manufacturing templates, operation templates, Compare and Edit | core | lacks | planned: Phase 9 (templates per blueprint) | |
| Toolpath edit (trim), feed optimization, smoothing, tool orientation | core | lacks | not listed (Dwayne wants toolpaths visible and editable before they run) | |
| Automatic toolpath/feature recognition (Fusion Automation: hole and pocket recognition) | ext: Manufacturing | lacks | not planned | |

## 16. Electronics

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Schematic editor, component libraries, PCB layout, routing, DRC, Gerber/ODB++ output | core (Electronics workspace) | lacks ("PCB / 3D PCB / Package" deferred; sibling pcbcraft is GPL-3, separate) | planned: Phase 12c, KiCad as the engine behind a JJ CAD front door (device library, part search, new-board wizard, one-click fab; decision S2, 25 Oct 2026) | `scope-blender-electronics-cloud.md` §2; JJ CAD never re-implements the editors |
| 3D PCB in the Design workspace (board outline, enclosure fit) | core | lacks | planned: Phase 12a (outline and holes to the board file, STEP back) and 12b (live link over KiCad's IPC API with out-of-sync markers; S2) | |
| SPICE simulation; Signal Integrity | core; ext: Signal Integrity | lacks | SPICE planned: Phase 12c through KiCad's ngspice (S2); Signal Integrity not planned (Fusion's is a paid Ansys extension) | |

## 17. Data management and collaboration

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Versions, version history, promote, compare | core (cloud) | partial: checkpoints, atomic saves with `.bak`, autosave every 5 min, crash recovery; no named versions or compare | planned: Phase 12 (Git behind a Versions panel) | |
| Projects, folders, hubs, Team collaboration, sharing links, comments, markup | core (cloud) | lacks (a future "craft-cloud" is mentioned in principles only) | not planned (decision S3, 25 Oct 2026: local only, versions on the PC; a copy off the PC through his own GitHub or OneDrive, not a JJ CAD feature) | roadmap "Out of scope" |
| Offline mode with sync | core | always offline (the web app saves to browser storage) | always offline | |
| Design references and links between files (xrefs), update/break | core | has (insert design, links) | not planned | |
| File import: F3D/F3Z, STEP, IGES, SAT, SMT, DXF, DWG, OBJ, STL, 3MF, FBX, SKP, SLDPRT, IPT, CATIA, etc. | core (cloud translation) | partial: STEP AP203/214/242 (no freeform offset surfaces or pcurve-only edges), IGES 5.3, FreeCAD FCStd, Rhino 3dm, 3MF/STL/OBJ/glTF as mesh, DXF/SVG into a sketch; no DWG, SAT, SMT, SLDPRT, IPT, CATIA, F3D | STEP, IGES, STL, 3MF, OBJ planned: Phase 4; DXF/SVG chunk 6; DWG and native vendor formats not planned | |
| File export: F3D, STEP, IGES, SAT, SMT, OBJ, STL, 3MF, DXF, DWG, FBX, USD, SKP | core | partial: STEP AP242, IGES, 3MF (+face tags), STL, OBJ, glTF, URDF, DXF (sketch, flat pattern, view), PNG, CSV/JSON tables; no DWG, PDF, SAT, SMT, FBX, USD, SKP | as above; FBX/USD/SKP not planned | |
| Cloud compute (render, simulation, generative) | core credits | lacks | not planned | |

## 18. API, automation and AI

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Python and C++ API; Scripts and Add-Ins manager; App Store | core | partial: JSON command scripts, CLI, control channel, browser API; the plugin runtime is a design doc (#1221), Preferences "does not load or run anything" | API 1.x live since Phase 0; add-on manager Phase 14 | |
| Text Commands window | core | has (CLI exec; the S search runs ids) | command line built (chunk 4) | |
| MCP servers (desktop, data, cloud Compute) | core (2026) | has (18 tools on the command registry; off by default) | planned: Phase 2.5 (gates Phase 3) | SolidCraft's tool shape is borrow B1 |
| Autodesk Assistant: prompt-to-API, help chat with sources | core | has (agent chat panel, desktop, off by default) | planned: Phase 3-4 (assistant panel, Ask/Do/Review) | |
| AutoConstrain, Drawing Automation, AI render | core | AutoConstrain has; the other two lack | later | |
| Vendor-agnostic AI (Claude, OpenAI, Gemini, Grok, local) | Autodesk's own only | partial (MCP works with any client; the chat panel's vendors not found) | planned: blueprint 4.4 adapters | JJ CAD exceeds Fusion by design |
| Headless parity (every command from scripts) | partial | has (CLI run/script/render/oracle/fuzz; script export leaves out components and joints) | planned: Phase 2.5 (headless exists since Phase 0) | |

## 19. UI and workflow

| Capability | Fusion | SolidCraft | JJ CAD | Note |
|---|---|---|---|---|
| Workspace switcher (Design/Render/Animation/Simulation/Manufacture/Drawing) and tabs (Solid/Surface/Mesh/Sheet Metal/Plastic/Utilities) | core | partial: Design and Render work; Animation, Simulation, Manufacture, Drawing shown disabled "coming later" | built (Phase 1 shell; tabs grow per phase) | |
| Toolbar customization: pin, reorder, reset | core | has (drag and drop) | backlog A2 (Phase 14) | |
| S-key command search (Toolbox) | core | has | built (Phase 1) | |
| Marking menu | core | has | built (Phase 1) | |
| Browser (components, bodies, sketches, visibility, groups) | core | has | built (Phase 1); groups later | |
| Timeline with rollback marker, groups, suppress, edit | core | has | planned: Phase 4 | |
| ViewCube, navigation bar (orbit, pan, zoom, look at, fit), display modes, environments, grid, viewports (4) | core | partial: axis view, nav bar, presets, clipping; multiple viewports not found | built (Phase 1) minus multi-viewport (not planned) | |
| Named views | core | has | not listed (add to Phase 4 or 6b) | |
| Section analysis, component colour cycling | core | has (section) | later (Phase 4 measure/section) | |
| Preferences (general, design, units, graphics, API, network) | core | has (themes, navigation presets incl. Fusion default, graphics presets, layouts, 25 locales) | backlog A1 (Phase 14) | |
| Keyboard shortcuts (editable) | core | has | list built (Phase 1); editing not planned | |
| Undo/Redo unlimited; checkpoints | core | has | built (Phase 0 command pattern) | |
| Crash recovery (autosave, recover design) | core | has (recovery, crash reports with replay, Create Issue drafts) | not planned (add to Phase 14) | |
| Learning panel, in-app help, Autodesk Assistant help | core | partial (a user guide book; the agent chat) | KB docs; assistant Ask mode later | |
| Dark/light theme, UI scale, colour-blind-safe status | core | has (dark, light, system, custom JSON themes) | dark theme built; others later | |

---

## 20. Summary: what SolidCraft lacks, per area

Counts: *SolidCraft short* is a row whose SolidCraft cell is anything but a plain `has` (partial, lacks, planned, not found, or has-with-an-open-bug); *JJ CAD open* is a row not yet `built`. Rows in all: 203. (28 Oct 2026: Sketch's JJ CAD open count went from 17 to 14 with chunk 5's patterns, Move/Copy and Scale.)

| Area | Rows | SolidCraft short | JJ CAD open |
|---|---|---|---|
| Sketch | 42 | 9 | 14 |
| Solid modelling | 32 | 16 | 32 |
| Surfaces | 11 | 3 | 11 |
| Form (T-spline / SubD) | 3 | 3 | 3 |
| Mesh | 7 | 5 | 7 |
| Sheet metal | 8 | 1 | 8 |
| Plastic parts | 5 | 2 | 5 |
| Assemblies and joints | 12 | 0 | 12 |
| Parameters and configurations | 5 | 0 | 3 |
| Drawing | 10 | 10 | 10 |
| Render | 6 | 3 | 6 |
| Animation | 3 | 2 | 3 |
| Simulation | 7 | 7 | 7 |
| Generative design | 3 | 3 | 3 |
| Manufacture (CAM) | 17 | 17 | 17 |
| Electronics | 3 | 3 | 3 |
| Data management and collaboration | 7 | 6 | 7 |
| API, automation and AI | 7 | 3 | 7 |
| UI and workflow | 15 | 3 | 9 |
| **All areas** | **203** | **96** | **167** |

**The ten largest gaps JJ CAD's ROADMAP does not yet place** (Fusion has them; no JJ CAD phase names them; SolidCraft's state in brackets):

1. **Fillet quality** at Parasolid grade: variable, rule, G2 on curved neighbours, chordal, setbacks. Phase 4 plans "validate and retry", not the set. (SolidCraft: partial, its kernel paused.)
2. **CAM breadth**: Fusion's 2D set (slot, trace, thread, bore, circular, 2D chamfer) and 3D set (pocket, contour, ramp, horizontal, pencil, scallop, spiral, radial, morph, flat). Phase 9 lists six 2D and two 3D strategies. (SolidCraft: none.)
3. **Rest machining, toolpath editing and feature recognition**: Dwayne's stated want for editable toolpaths has no phase. (SolidCraft: none.)
4. **Form / T-spline modelling**: placed on 25 Oct 2026 (decision S1): SubD and sculpting in Blender over a live bridge in Phase 12, native SubD a Phase 10 option. (SolidCraft: deferred.)
5. **Plastic tab** (rules, boss, lip, rest, snap fit) and the solid tools **Emboss, Web, primitives, Boundary Fill, Offset Face, Replace Face, Scale, Silhouette Split**: Fusion core, no JJ CAD phase names them. (SolidCraft: has most.)
6. **Drawing GD&T/PMI and Drawing Automation**: Phase 8 covers views, dimensions, notes and parts list; tolerance frames and AI placement are "later". (SolidCraft: no drawings at all.)
7. **Thermal and nonlinear simulation, generative design's manufacturing constraints and outcome explorer**: Phases 11 and 13 cover linear static, modal and plain topology optimization. (SolidCraft: none.)
8. **Assembly motion**: drive joints, limits, contact sets, motion study; Phase 6 lists joints, interference, BOM and exploded view. (SolidCraft: has them all.)
9. **Surface analysis and surface fillet**: zebra, draft, curvature map, continuity, surface fillet; Phase 10 lists construction tools only. (SolidCraft: analyses yes, surface fillet planned.)
10. **Configurations, standard-parts library, crash recovery and named views**: Fusion core conveniences with no phase. (SolidCraft: has all four.)

Settled on 25 Oct 2026 by `scope-blender-electronics-cloud.md`: Form, Render, Animation and sculpting (S1, the Blender bridge), Electronics (S2, KiCad as the engine behind a JJ CAD front door, three stages) now have phases; cloud collaboration (S3) stays out by decision.

Where SolidCraft is ahead of Fusion (sketch chamfers, Trim Along Path, Blend/Fair/Match surfaces, dedicated gear/rack/cam/screw joints, URDF export, perforate, frames in progress, crash replay) the Fusion-first rule applies: these go to the close-out's "Not Fusion: Dwayne decides" list, not into the plan by default.

## 21. SolidCraft open bugs and known gaps (do not copy these patterns)

**Scale, 25 Oct 2026:** 1,907 open issues, of which 1,662 carry the `bug` label and 162 `priority:P1`; a `kernel-paused` label parks kernel bugs until the kernel is replaced by solidcore. Most bug issues are filed automatically by the app's own "Create Issue" and crash-report flow, so the titles are terse. Source: GitHub search `repo:tangency-labs/solidcraft is:issue is:open label:bug`.

**The newest 30 bug-labelled issues (all opened 25 Oct 2026):**

| # | Title | Labels |
|---|---|---|
| 6568 | CREATE SKETCH: operation failed | bug, area:sketch, needs-triage |
| 6565 | Modeling: unexpected result | bug, needs-triage |
| 6564 | SHELL: operation failed | bug, area:kernel |
| 6561 | Memory saturation during GPU path tracer: compiling shaders | bug, area:render |
| 6559 | EXTRUDE: operation failed | bug, area:kernel |
| 6557 | Crash: assertion failed: !previous_region.is_empty() \|\| from == final_vertex | bug, P1 |
| 6555 | CHAMFER: operation failed | bug, area:kernel, kernel-paused |
| 6552 | INSERT PART: unexpected result | bug |
| 6550 | Crash reports: commands right after file.new or doc.open are not journaled | bug, in progress, P1 |
| 6548 | REVOLVE: operation failed | bug, area:kernel |
| 6547 | OFFSET: Cannot not offset a G2 curve | bug, area:kernel, kernel-paused |
| 6544 | COMBINE: operation failed | bug, area:kernel |
| 6543 | OFFSET: operation failed | bug, area:kernel, kernel-paused |
| 6542 | SURFACE LOFT: operation failed | bug, area:kernel, kernel-paused |
| 6541 | Modeling: unexpected result | bug |
| 6539 | Crash: 0.21.0 ended without a clean exit while running `timeline.edit` | bug, area:doc, P1 |
| 6537 | Crash: 0.22.0 ended without a clean exit while running `sketch.constraint.coincident` | bug, area:sketch, P1 |
| 6536 | EXTRUDE: operation failed | bug, area:kernel |
| 6535 | EXTRUDE: unexpected result | bug, area:kernel |
| 6534 | SPLIT BODY: unexpected result | bug, needs-info |
| 6531 | Modeling: unexpected result | bug |
| 6529 | RECTANGULAR PATTERN: operation failed | bug, area:kernel |
| 6528 | Crash: called `Result::unwrap()` on an `Err` value: Lost | bug, P1 |
| 6526 | Crash: 0.21.0 ended without a clean exit between commands | bug, P1 |
| 6523 | Crash: 0.22.0 crashed with EXCEPTION_BREAKPOINT (0x80000003) in nvgpucomp64.dll between commands | bug, P1 |
| 6522 | FILLET: unexpected result | bug, area:kernel, kernel-paused |
| 6520 | FILLET: unexpected result | bug, area:kernel, kernel-paused |
| 6519 | Crash: 0.22.0 ended without a clean exit during startup (viewport pipelines, shader compile) | bug, area:render, P1 |
| 6518 | EXTRUDE: operation failed | bug, area:kernel, needs-info |
| 6517 | Modeling: unexpected result | bug, needs-info |

**What its own documents say is not done (paths in the SolidCraft repository at `bbc3aa4`):**
- `ROADMAP.md` lines 45-46: "Deferred until further notice: MESH, FORM (T-splines), SURFACE beyond what solids need, PCB / 3D PCB / Package, Render, Animation, Simulation, Manufacture/CAM, Drawings." (Render has since shipped as a draft in v0.22.0; the roadmap's status is dated 14 Oct.)
- `ROADMAP.md` line 15: about 82 agent hours remain to a useful alpha (M0 to M6); only M0 and M13 are marked done; M1 to M7, M9, M10, M12, M14, M15 "in progress"; M8 and M11 "deferred".
- `ROADMAP.md` "Known limitations": G2 fillets only on straight edges between planar faces; coincident curved boolean configurations "can still fail"; STEP import skips freeform offset surfaces and pcurve-only edges; modelled threads faceted; sweep rails on sharp-corner paths refused; nested shell attachments unsupported; contact checks sampled, not continuous; the Pi-case assembly opens in 15.87 s median on Windows.
- `ROADMAP.md` M5: persistent naming "left: history through sheet metal, plastic, surface and emboss features"; M7: "left: general curved-face emboss and exact (unfaceted) modelled threads"; M12: downloads unsigned.
- `CONTRIBUTING.md` "Where help is wanted most": the kernel is being replaced by solidcore; the random-design fuzzer gets "about half" of designs through without a kernel error; drawings, CAM and mesh tools are out of scope.
- `docs/render-path.md`: "This integration is a draft. Final combined CPU, wasm and GPU verification and full-resolution showcase acceptance remain incomplete."; the path tracer runs on Vulkan only (#3217).
- `docs/plugins.md` is a design document; `crates/ui-egui/src/plugins.rs` "does not load or run anything from the folder".
- `docs/book/src/introduction.md`: "SolidCraft is early... surfaces, drawings, CAM and simulation are deferred."
- Script export leaves out appearances, folders, views and configurations; "components and joints are not supported yet".

**What this means for borrowing.** A SolidCraft pattern in sketching, parameters, timeline, assemblies, sheet metal or the command registry is on firm ground (its oracle tests pass 83 of 83 and those areas have few open bugs). Anything touching its kernel (fillet, shell, boolean, offset, thread, sweep, loft) is where its bugs concentrate and its own team has paused work; JJ CAD builds those on OCCT and borrows nothing there. The render path is a draft. Its file format changes at nearly every release (`solidcraft/35` at v0.22.0; older builds refuse newer files), so nothing in JJ CAD should read or write it.

## 22. What the 25 Oct 2026 survey of the repository found

| Fact | Finding |
|---|---|
| State | `main` at `bbc3aa4` (25 Oct 2026, 06:02 UTC, "Offset Plane: through a point (#3765)"); latest release v0.22.0 (24 Oct 2026, 47 assets, unsigned); nightly tags daily; workspace version 0.22.0, Rust 1.95, edition 2024 |
| Size | 1,936 commits on main; 666 open pull requests; about 9.5k stars, 1.1k forks; Rust 96 %, Python 3 %; 1,417 `.rs` files |
| Self-description | "An open-source parametric 3D CAD application built in pure Rust... Run it on your desktop, in your browser, or let AI agents model through the built-in MCP server." Status: "Early but usable for simple parts." |
| Kernel | truck (Apache-2.0, vendored and patched) behind its own `kernel` crate with its own fillet and boolean retry logic; being replaced by solidcore (a Rust port of a NVIDIA SMLib subset, "early", 16 stars) |
| Fusion parity statements | None. The README and NOTICE say SolidCraft "is independent. Behaviour is designed from public documentation, general CAD conventions and user feedback", and its agent rules forbid driving or taking data from commercial CAD ("no test data, measurements, command lists, ids or files produced with them"). The only explicit Fusion tie is the default "Fusion" mouse-navigation preset. Its workspaces, ribbon tabs, feature names, marking menu and single-key shortcuts nevertheless mirror Fusion's. |
| Consequence for JJ CAD | SolidCraft's behaviour is an interpretation of public descriptions of Fusion, not a measurement of Fusion. As a source for a Fusion behaviour it ranks below Autodesk's help and staff answers and above JJ CAD's own guess, as `solidcraft-analysis.md` section 4 already says; where it departs from Autodesk's words, Autodesk's words win. |
| Changes since the 23 Oct survey | Render workspace shipped (v0.22.0, draft, Vulkan only); MCP grew from 15 to 18 tools; Offset Plane through a point; frames and weldments (M15) started; `docs/features.md` is now generated from the registry on every merge (the most current list); `docs/capabilities.md` and the README are hand-written and partly stale (the README says 75 of 76 oracle parts pass; `docs/oracle.md` at HEAD says 83 of 83) |
| Method and limits | Facts from a shallow clone of `tangency-labs/solidcraft` at `bbc3aa4` (files, commits, tags) and from github.com pages and the GitHub search API fetched on 25 Oct (stars, issues, releases). The plain repository API returned a stale 17 Oct snapshot (3,123 stars), so counts come from the HTML and search results. Not obtained: contributor count, total release count, full label list. The clone is kept read-only in the review chat's workspace at `tangency-labs/solidcraft`. |

## 23. How this document is used

- **Block C (Phase 2 close-out planning):** section 20's list of unplaced gaps goes into the planning prompt's gap table; each gets a phase or a "not planned, because" with Dwayne's decision. Dwayne re-examined the three scope choices on 25 Oct 2026 (`scope-blender-electronics-cloud.md`): Form and rendering through the Blender bridge, electronics on KiCad with a JJ CAD front door, cloud collaboration out; Block C plans the phases from those decisions.
- **Every later phase's planning:** the area's table is the parity checklist, alongside that phase's own Fusion behaviour reference; SolidCraft's `has` rows are candidates for layout and code-snippet reference (licence MIT OR Apache-2.0; keep its NOTICE), its `buggy` and kernel rows a warning.
- **Keeping it current:** re-survey SolidCraft at each phase's planning (it moves at a release a day; cite the commit); re-read Fusion's release notes for new core features and extensions.
