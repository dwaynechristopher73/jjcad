# JJ CAD Roadmap

Three tiers:

1. **Base platform** (Stage A): one program that everything else plugs into.
2. **Modules** (Stages B to D): add-ons built on the base through the public plugin API.
3. **Companion programs**: separate free tools launched from the app with automatic file handoff, used where a dedicated program gives a better result than building our own.

**Gate rule.** A phase starts only after the previous phase passes all of its automated tests and Dwayne has completed its hands-on check.

---

## Stage A: Base platform

### Phase 0: Foundations
**Features**
- Repository layout, Python 3.12 environment, GitHub Actions running tests on Windows
- Document model: ordered feature history, parameters, regeneration
- Stable element naming (persistent IDs for faces, edges, vertices from OCCT history)
- Units (stored in mm, displayed in inches or mm)
- Undo and redo
- `.jjcad` file format, version 1
- Plugin loader and public API skeleton
- Logging and crash reports

**Tests**
- Save and reload round trip
- Plugin load, register a command, unload
- Naming: box with one edge filleted keeps the same face IDs after the box size changes

**Pass criteria**
- An empty document saves and reloads identically
- A sample plugin registers a command
- All tests green in GitHub Actions

**Hands-on check:** install from a clean clone using the commands in `CLAUDE.md`.

### Phase 1: Shell and viewer
**Features**
- Fusion-style layout: application bar, workspace selector, toolbar tabs with panels, browser tree, canvas, ViewCube, navigation bar, timeline strip, right-docked command dialogs
- Marking menu (right-click radial) and S-key command search
- Dark theme
- OCCT viewer with orbit, pan, zoom, fit, and face/edge/vertex selection with highlighting

**Tests**
- pytest-qt smoke test for each UI region
- Picking test: clicking a known screen position returns the expected face
- Screenshot comparison of a reference scene

**Pass criteria**
- All nine UI regions present and dockable as designed
- Smooth navigation on a one-million-triangle model
- Picking returns the correct element

**Hands-on check:** open a sample STEP part, orbit it, select faces, and confirm it feels like Fusion.

### Phase 2: Sketcher
**Features**
- Line, arc, circle, ellipse, spline, rectangle, polygon, slot, point, text
- Offset, trim, extend, fillet, mirror, pattern
- Constraints: coincident, horizontal, vertical, parallel, perpendicular, tangent, equal, concentric, midpoint, symmetric, fix
- Dimensions with expressions and named parameters
- Degrees-of-freedom display, over-constraint detection
- Construction geometry, sketch palette
- Object snaps and an optional AutoCAD-style command line with typed aliases
- DXF and SVG import and export

**Tests**
- At least 100 solver cases, including conflicting and redundant constraints
- DXF export then import round trip
- Offset results compared against golden files

**Pass criteria**
- A fully constrained sketch solves in under 50 ms
- Over-constrained sketches are flagged, never silently wrong
- DXF round trip matches within 0.000001 mm

**Hands-on check:** draw and fully dimension a bracket profile and a card-holder outline.

---

## Stage B: First modules

### Phase 3: Leather module
Port and extend the existing browser prototype (Jack James Pattern Works).

**Features**
- Pattern pieces with line roles: cut, stitch, fold, skive zone, grain arrow, notch, punch, label
- Seam and stitch allowance as a parametric offset
- Stitch holes by pricking-iron pitch, machine stitches per inch, or laser hole diameter; corner rule that lands a hole on every corner; matching hole counts on mating edges
- Parametric templates: bifold, front-pocket card holder, long/checkbook wallet, trifold, tote, OWB pancake holster, IWB single-clip holster, belt with buckle, magazine pouch
- Gun outline from key dimensions or an imported traced image
- Hide import from photo or scan, with quality zones and defect areas
- Nesting with grain and rotation limits, defect avoidance, yield and cost report
- Output: layered DXF, SVG, HPGL, tiled 1:1 PDF with calibration square, clicker-die outlines

**Tests**
- Golden DXF for each template at three sizes
- Hole-count equality on every pair of mating edges
- Nesting: no overlaps, all pieces inside the hide, none on a defect
- Yield regression on a fixed hide and piece set

**Pass criteria**
- Every template regenerates at three sizes
- Zero overlaps in nesting output
- Printed calibration square within 0.25 mm

**Hands-on check:** print, cut, and stitch one card holder from the output.

### Phase 4: Solid modeling and timeline
**Features**
- Extrude, revolve, sweep, loft, hole, cosmetic thread, rib
- Fillet, chamfer, shell, draft, press-pull
- Rectangular, circular, and path patterns; mirror
- Combine, split body, split face
- Construction planes, axes, and points
- Parameters table with expressions
- Timeline: rollback, reorder, suppress, edit feature
- Measure, section view, mass properties
- Import and export: STEP, IGES, STL, 3MF, OBJ

**Hard items and methods**
- *Fillets and shells:* validate every result, retry with adjusted tolerance, then fail with a clear message. Maintain a library of known-difficult cases as tests.
- *Stable references:* all feature inputs use persistent IDs from Phase 0.

**Tests**
- Validity check after every feature on 50 benchmark parts
- Volume, area, and centre-of-mass compared to golden values
- Regeneration suite: change an upstream dimension, confirm downstream features survive
- Import of the NIST model-based-engineering STEP test files

**Pass criteria**
- All 50 benchmark parts regenerate valid
- At least 95 percent of the regeneration suite survives upstream edits
- NIST STEP files import as valid solids

**Hands-on check:** model a real part from the shop, change three dimensions, confirm nothing breaks.

### Phase 5: 3D printing
**Features**
- 3MF and STL export with resolution settings
- Checks: overhang, minimum wall thickness, small features, bed fit, volume and mass
- Mesh import and repair; mesh booleans with Manifold
- Companion link: send to PrusaSlicer or OrcaSlicer with a chosen profile

**Tests**
- Known thin-wall and overhang parts are flagged
- Slicer command-line run produces G-code without errors

**Pass criteria**
- All known-bad parts flagged
- Exported 3MF slices cleanly

**Hands-on check:** print a 20 mm calibration cube; it measures within 0.1 mm.

---

## Stage C: Shop modules

### Phase 6: Assemblies
**Features:** components and occurrences; joints (rigid, revolute, slider, cylindrical, planar, ball); as-built joints; interference check; bill of materials; exploded view.
**Method:** SolveSpace solver for joint constraints. Start with rigid, revolute, and slider, then add the rest.
**Tests:** degrees-of-freedom count per joint type; interference volumes against golden values.
**Pass criteria:** joints move only within their limits; interference results match.
**Hands-on check:** assemble a hinge and drive it.

### Phase 7: Sheet metal and leather folding
**Features:** flange, bend, unfold, flat pattern with K-factor and bend tables; leather fold preview from fold lines to 3D with material thickness; flattening of developable surfaces; shoe-last flattening prototype using mesh flattening.
**Tests:** flat length against the bend-allowance formula; fold then flatten returns the original outline.
**Pass criteria:** flat length within 0.05 mm of formula; fold/flatten round trip within 0.1 mm.
**Hands-on check:** compare a flattened last against a taped real last.

### Phase 8: Drawings
**Features:** sheets and title blocks; base, projected, section, and detail views; dimensions and notes; parts list; PDF and DXF export.
**Tests:** visible-edge counts against golden values; scale check on exported PDF.
**Pass criteria:** printed drawing measures to scale; dimensions update when the model changes.
**Hands-on check:** produce a shop drawing for a Phase 4 part.

### Phase 9: CAM
**Features**
- Setup, stock, work coordinate system, tool library
- 2D: face, contour, pocket, drill, engrave, 2D adaptive clearing
- Laser and knife cutting: lead-ins, tabs, cut ordering, oscillating-knife tangent control
- 3D: parallel and waterline finishing through OpenCAMLib
- Stock-removal simulation
- Post-processors: GRBL, LinuxCNC, Marlin, laser, knife, on a versioned post API

**Method:** start with 2.5D. No G-code is released unless the simulation and gouge check pass.

**Tests:** golden G-code per post; gouge check on benchmark parts; simulated removal volume against expected.
**Pass criteria:** zero gouges; G-code matches approved references.
**Hands-on check:** air cut, then a cut in foam or scrap leather.

---

## Stage D: Extensions

### Phase 10: Surfaces and mesh
**Features:** patch, loft, offset, trim, extend, and stitch surfaces; thicken; mesh remesh and reduce; mesh to solid for simple meshes.
**Pass criteria:** stitched closed surfaces become valid solids.

### Phase 11: Stress analysis
**Features:** linear static and modal studies using Gmsh for meshing and CalculiX for solving, with loads, constraints, and results shown inside the app.
**Pass criteria:** cantilever beam deflection within 5 percent of beam theory.

### Phase 12: Companion links
| Need | Program | Handoff |
|---|---|---|
| Photoreal rendering | Blender | Export mesh with materials, open in Blender |
| Organic sculpting | Blender | Round trip: mesh out, mesh back in as a body |
| Electronics | KiCad | Import board STEP into an assembly; export enclosure outline to KiCad |
| Version history | Git | Hidden behind a Versions panel |

**Pass criteria:** each handoff completes with one click and the returned file loads valid.

### Phase 13: Topology optimization
The substitute for Fusion's generative design: given a design space, loads, and constraints, remove low-stress material and return a mesh body.
**Pass criteria:** a standard bracket benchmark converges to the expected shape and passes a Phase 11 stress check.

### Phase 14: Add-on kit, installer, and updates
**Features:** public API documentation; plugin template; Add-on Manager for installing, updating, and removing third-party add-ons; Windows installer; auto-update; file migrations; running CadQuery and build123d scripts.
**Tests:** API compatibility across versions; version-1 files open in the current build.
**Pass criteria:** a sample third-party add-on installs, updates, and uninstalls cleanly; every older sample file opens.

---

## Out of scope

- Fusion's T-spline Form workspace (Blender covers organic shapes)
- Cloud collaboration (local Git versions instead)
- Running existing Fusion 360 or FreeCAD add-ins (different internal APIs)
