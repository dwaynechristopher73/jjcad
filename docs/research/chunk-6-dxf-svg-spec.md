# Chunk 6's DXF and SVG items: the build order (planner chat, 2026-10-31)

Written by the planner chat on 2026-10-31 from `docs/PHASE2-PLAN.md` chunk 6 (its scope, on-screen controls, automated tests and hands-on steps, approved 2026-10-17), the research assistant's `fusion-dxf-svg-reference.md` (R1, 2026-10-27; Dwayne's D1 to D3 of the same day) checked again against Autodesk's own pages on 2026-10-31 (section 1), decision 104 (imported geometry diagnosed per connected piece, spike first) and decision 157 (the planner writes these items into `docs/specs/phase-2-chunk-6.md` and `docs/progress/items.json`). Section 3 is the source the SPEC copies verbatim; section 6 holds Dwayne's decisions 158 to 163.

## 1. R1 checked against Autodesk (2026-10-31)

Every R1 row that shapes a build was re-read on Autodesk's own page. Forum-only rows (DXF text and hatches, the SVG scale reports, the DXF version Fusion writes) stay Confirm rows; they were not re-read.

| R1 row | Verdict | Autodesk's words | Source |
|---|---|---|---|
| Insert DXF lands as fixed geometry, sketch geometry only | Confirmed | "inserts a DXF file as a fixed sketch objects into the current design"; "Both modes only insert sketch geometry - solid and surface geometry is not inserted." | [A1] |
| The active sketch is used in Single Sketch mode; otherwise a plane or face | Confirmed | "If a sketch is active and the Insert Mode is set to Single Sketch then the active sketch is selected automatically." | [A2] |
| Insert Mode: Single Sketch or One Sketch per Layer | Confirmed | "Inserts the layers selected in the DXF layers list into one sketch." / "Inserts each layer selected in the DXF Layers list into individual sketches." | [A3] |
| API default one sketch per layer, named after the layer; 3D ignored | Confirmed (API only; the UI default stays DX1) | "The default value for this property is false, resulting in a sketch for each layer."; "Any 3D geometry contained in the DXF file is ignored." | [A4] |
| DXF origin at the sketch origin; X and Y Distance signs | Confirmed | "Positive values move geometry above the origin, negative below the origin." (Y) | [A3] |
| Layers all ticked | Confirmed | "All layers are checked by default. Uncheck layers you don't want to insert." | [A3] |
| Units drop-down and the missing-units warning | Confirmed | "Specify the units to scale the imported DXF."; "The selected DXF file does not contain units information. The design's units will be used." | [A3] [A5] |
| Splines fixed unless Control Point Frame; view fits | Confirmed (API) | "Otherwise they will be created as fixed splines that cannot be edited."; isViewFit "defaults to true" | [A4] |
| Insert SVG centred on the sketch origin; signs | Confirmed | "the image geometry is centered on the sketch origin"; Y Distance "Positive values move geometry below the origin"; Z Angle "Positive values are clockwise" | [A6] |
| SVG flips | Help and API word the axes differently (DX21 stays) | help: Horizontal Flip "mirrors geometry using the Y axis"; API: "flipped along the sketch X axis", "along the center of the geometry's bounding box" | [A6] [A7] |
| Export DXF from a sketch: Browser right-click, Unit, three check boxes | Confirmed | "Right-click the sketch name and select Export DXF."; "The design's active unit type is the default for the exported DXF." | [A8] |
| The three check boxes' defaults | API only: all on (UI default stays DX10) | "Defaults to true, which will export all points." (and the same for projected and construction) | [A9] |
| R1: DXFSketchExportOptions "still marked preview" | **Corrected** | The page says "Introduced in version January 2025" and carries no preview mark | [A9] |
| No SVG export in Fusion | Confirmed (blank Export cell) | DXF: "All licenses can export DXF from a sketch using Export DXF."; SVG's Export cell is blank | [A10] |
| Polyline tolerance 0.1 mm | Confirmed | "Defaults to 0.01 cm." (`convertToPolylineTolerance`) | [A11] |

## 2. Sessions

Decision 141: a prompt carries up to five items and the session takes as many as fit; `tools/make_prompt.py` takes the next todo items in the SPEC's order. Opus 5.5 at xhigh builds them (decision 143).

| Session | Items | Why this order |
|---|---|---|
| M3 | X1, X2, X3, X4, X5 | decision 104's spike before any importer; the document unit (P23) before the units defaults that use it; DXF read, insert and export together, so the round trip closes in one session |
| M4 | X6, X7, X8, X9, X10 | SVG read, insert and export; then the Phase 2 gate and the close-out on the finished importers |

## 3. The items (the SPEC copies this section verbatim)

### X1. Imported geometry diagnosed per connected piece (decision 104)

**ITEM X1:** imported geometry diagnosed per connected piece (decision 104), spike first. Outcome: a spike measures solve and diagnose time on sketches of 400, 2,000 and 8,000 imported segments (fixed and free, one piece and many); then each independent connected piece is solved and diagnosed on its own, its limits set from the spike's figures, timed on both renderer tiers.

- Today the diagnose cost grows about cubically (150 ms at 400 dimensioned segments, decision 104). A large DXF is many pieces (outline, holes, text), so a piece-by-piece diagnosis keeps an import responsive.
- The spike's figures and the limits chosen go into the item's S-entry; whether the split also lifts departure 43's pattern cap stays a Phase 2.5 item (decision 104, with decision 38).
- Fixed geometry (X3) has no freedom, so the spike also measures the cost once the user unfixes a piece.

### X2. The document unit (backlog P23)

**ITEM X2:** the document unit (backlog P23, Dwayne's decision of 2026-10-23). Outcome: the Browser's Document Settings › Units sets the document's display unit (mm or in) as Fusion's does; undoable, saved with the document, every value box and dimension shown in it; the default for Export DXF's units and for a unitless import.

- The model already carries it (`Document.display_unit`, saved in the settings); today the Browser shows "Units: mm" only.
- Fusion: the design's units are the default for Export DXF ("The design's active unit type is the default for the exported DXF." [A8]) and for a DXF without units [A5].

### X3. DXF reading

**ITEM X3:** DXF reading (headless). Outcome: `ezdxf`, pinned exactly (decision 159), reads lines, arcs, circles, ellipses, splines, points and polylines with bulges into sketch geometry as Fusion's Insert DXF does: 3D ignored, blocks exploded, `$INSUNITS` scaled, layers kept, unknown entities counted, a malformed file a plain message.

- Geometry arrives fixed, as Autodesk's overview says ("a fixed sketch objects" [A1]); ends that meet within 0.000001 mm are joined by badge-less coincidents, the rule P18 used for exploded text; others stay free (Confirm rows DX2, DX3; decision 163).
- Text and MTEXT, dimensions and hatches: skipped and counted (decision 160). The count in a plain-English message is a JJ CAD addition (Fusion documents no message).
- Blocks (INSERT) exploded with their insertion point, scale and rotation: the proven leader's (AutoCAD's explode), DX4.
- Splines arrive as fit or control splines fixed; Control Point Frame editing waits for backlog P7 (G7).
- Committed test files under `tests/data/`, hand-written like `inch_box.step`: an AutoCAD-style R12 DXF, an inch DXF, a DXF with no units, one with a block, one malformed. Each imports with the expected entity counts.
- Parsing is pure Python in-process (architecture rule 10's subprocess is for OCCT's checker); a malformed file is caught and named in one sentence.

### X4. Insert DXF

**ITEM X4:** Insert DXF. Outcome: Insert › Insert DXF on the Sketch tab opens Fusion's dialog (file, plane or active sketch, Insert Mode, Units with the missing-units warning, X and Y Distance, the layer list), places the DXF origin at the sketch origin and fits the view; Open accepts `.dxf`.

- Fusion's fields and words [A2] [A3] [A5]: Single Sketch puts the ticked layers into one sketch (the active one when a sketch is active); One Sketch per Layer makes a sketch per layer named after it; with no sketch active the user picks a plane or planar face (G3, G4).
- Insert Mode's default: Single Sketch (Confirm row DX1). No rotation field (DX8). Zoom to fit after OK (G6).
- Open of a `.dxf` makes a new document with one sketch on XY (DX1's second half).
- The dialog fits 1366 x 768 (decisions 43, 62); the controls are found by name (T3).

### X5. Export DXF

**ITEM X5:** Export DXF. Outcome: the Browser's right-click Export DXF on a sketch (Fusion's route) and File › Export DXF open Fusion's dialog (Unit, Points, Projected, Construction) plus a version choice, R2010 or R12 (a JJ CAD addition); the export re-imports within 0.000001 mm.

- Fusion [A8] [A9]: the Unit defaults to the document's (X2); the three check boxes start ticked (API defaults; DX10). Projected geometry is Phase 4, so its box is shown and inert until then.
- JJ CAD additions, labelled: File › Export DXF on the app bar (Fusion's File › Export is the 3D model); the version choice (Inventor offers versions); construction geometry on its own layer; polyline chains as LWPOLYLINE (DX13).
- R2010 writes `$INSUNITS`. R12 cannot hold `$INSUNITS`, ELLIPSE, SPLINE or LWPOLYLINE: it writes ellipses and splines as polylines at 0.1 mm, Fusion's own flat-pattern tolerance ("Defaults to 0.01 cm." [A11]), and the dialog says R12 carries no units.
- Sketch text written as letter outlines (D3, 2026-10-27).
- Tests: the round trip of the bracket, the card holder, a slot, a spline, a polygon and text within 0.000001 mm (ROADMAP's criterion), both versions.

### X6. SVG reading

**ITEM X6:** SVG reading (headless, our own parser). Outcome: paths (M L H V C S Q T A Z, absolute and relative), rect, circle, ellipse, line, polyline, polygon, groups and `use` with every transform, the `width`/`height` units and the viewBox (decision 162), Y flipped; text and unknown elements skipped and counted; a malformed file a plain message.

- The W3C rules (SVG 1.1 coordinates and paths; CSS's 96 px to the inch) are the proven leader's; Inkscape writes `matrix(...)` transforms and S and T path commands, which PHASE2-PLAN's list missed.
- Stroke, fill and style ignored: geometry only (DX18). Text skipped with its count (decision 161, a labelled departure: one 2024 user report has Fusion importing it as text).
- Arcs (A) become sketch arcs or elliptical arcs, cubic and quadratic Béziers become splines, fixed as in X3.
- Committed test files: an Inkscape SVG in mm, a pixel SVG, one with nested transforms and `use`, one malformed.

### X7. Insert SVG

**ITEM X7:** Insert SVG. Outcome: Insert › Insert SVG opens Fusion's dialog (X and Y Distance, Z Angle, Horizontal and Vertical Flip, Scale) with the on-canvas manipulator, centres the geometry on the sketch origin, signs as Autodesk's help gives them, and fits the view; Open accepts `.svg`.

- Fusion [A6] [A7]: "the image geometry is centered on the sketch origin"; Y Distance positive below; Z Angle positive clockwise; flips about the geometry's bounding-box centre (DX15, DX21); Scale applies once, default 1 (DX19).
- The manipulator moves, rotates and scales before OK, giving the same result as typed values (G5, D2 of 2026-10-27).
- Open of an `.svg` (a new document, sketch on XY) is a JJ CAD addition (DX22).

### X8. Export SVG

**ITEM X8:** Export SVG (a JJ CAD addition; Fusion has none). Outcome: File › Export SVG writes a sketch as paths with arc commands, millimetre user units, a viewBox and 6 decimals; it re-imports within 0.001 mm and opens at its true size in a browser.

- The proven leader's rules (W3C, Inkscape): `width` and `height` in mm with a viewBox in mm user units; Y flipped back.
- Construction geometry left out unless asked; text as letter outlines, as in X5.

### X9. The Phase 2 gate

**ITEM X9:** the Phase 2 gate. Outcome: the acceptance test draws and fully dimensions the bracket in the window and asserts "Fully constrained", the padlock and the solve time; `tools/handson/p2c6.py` runs PHASE2-PLAN's six hands-on steps (bracket, DXF round trip, card holder, SVG, save and reopen) with its goldens for Dwayne's batch.

- The acceptance test drives the window as the UI tests do (no real pointer: invariant 4); the script drives real input under the input guard (invariant 7), its views read by eye (decision 47) through T3's harness.
- The solve time: a fully constrained sketch in under 50 ms (ROADMAP's pass criterion), on both renderer tiers.

### X10. Chunk 6's close-out

**ITEM X10:** chunk 6's close-out. Outcome: every chunk's hands-on script re-run (`handson_check.py --all`), the chunk 6 explore pass, the open NEEDS-HUMAN rows of chunks 1 to 6 listed, the KB's UPDATE.md pass, STATUS.md's close-out, and Dwayne's short hands-on checklist; the merge waits for his word.

- The explore pass (T4's kit) on the new tools within its 50-screenshot cap; findings to the planner chat.
- Chunk 6b's list (backlog P1 to P30 rows placed there) and Block C (the `closeout` side stream) are not this item's.

## 4. Confirm rows (what no Autodesk page settles; R1's register)

| # | Item | Expectation built | Item |
|---|---|---|---|
| DX1 | Insert DXF's UI default Insert Mode; what Open of a DXF makes | Single Sketch (the help's active-sketch sentence and an Autodesk training centre's walk-through); Open gives a new document with one sketch on XY | X4 |
| DX2 | Inserted lines, arcs and circles arrive Fix-constrained | Fixed (green), as the overview's words [A1]; Fix/UnFix frees them | X3, X6 |
| DX3 | Ends that meet are joined, and at what tolerance | Joined within 0.000001 mm by badge-less coincidents (P18's rule); others free | X3, X6 |
| DX4 | DXF blocks | Exploded with insertion point, scale and rotation (AutoCAD) | X3 |
| DX8 | No rotation on Insert DXF | None, move only | X4 |
| DX10 | Export DXF's check boxes in the UI | All ticked (API defaults) | X5 |
| DX13 | Polyline chains on export | LWPOLYLINE (R2010), old POLYLINE (R12); re-import gives back the same lines and arcs | X5 |
| DX14 | SVG units and viewBox | Honoured (decision 162) | X6 |
| DX15 | Insert SVG's signs | As the help gives them; the manipulator matches typed values | X7 |
| DX18 | SVG stroke and fill | Ignored | X6 |
| DX19 | Insert SVG's scale | Applied once, default 1 | X7 |
| DX21 | Flip axes and pivot | Horizontal mirrors left to right, Vertical top to bottom, about the bounding-box centre | X7 |
| DX22 | Fusion's Open of an `.svg` | Not Fusion's (no current Autodesk page says so); JJ CAD's Open `.svg` labelled an addition | X7 |
| DX23 | Insert DXF and SVG with no sketch active; One Sketch per Layer from an active sketch (decision 169; S123, S137) | OK leaves the new sketches closed; Cancel or Esc leave no sketch and no step; from an active sketch, One Sketch per Layer finishes it and puts the new sketches on its plane, not entered | X4, X7 |
| DX24 | Insert SVG's flips and the Y arrow (decision 169; S138) | The flips mirror the geometry about its box centre before Z Angle's turn; the Y arrow dragged up lowers Y Distance | X7 |
| DX25 | Insert SVG's order of file and plane (decision 169; S137) | The file selection first (the current help); an older Autodesk support article picks the plane first; either order works | X7 |

## 5. Departures and additions (labelled)

| Item | Label | Why |
|---|---|---|
| File › Export DXF and Export SVG on the app bar | JJ CAD addition | PHASE2-PLAN; Fusion's sketch route (the Browser) is built too |
| DXF version choice, R2010 or R12 | JJ CAD addition | Inventor's flat-pattern export offers versions incl. R12 |
| Construction on its own DXF layer | JJ CAD addition | Inventor's named layers |
| LWPOLYLINE chains | JJ CAD addition | not documented by Autodesk (DX13) |
| A count of skipped entities in a plain message | JJ CAD addition | Fusion documents no message |
| SVG export | JJ CAD addition | Fusion has none [A10] |
| Open `.svg` | JJ CAD addition | DX22 |
| DXF TEXT/MTEXT skipped | Fusion's probable behaviour (a hedged Autodesk staff answer) | decision 160 |
| SVG text skipped | Departure, labelled | a 2024 user report only; decision 161 |
| Control Point Frame (G7) | Backlog, with P7 | needs control-point splines |
| Projected Geometry box inert | Later phase (Phase 4) | projected geometry is Phase 4 |

## 6. Decisions 158 to 163 (Dwayne, 2026-10-31)

Put to Dwayne as multiple choice with the recommendation first; he took the recommendation each time (2026-10-31, about 16:50 to 16:55 ET). The next build session's step 0 records them verbatim in `docs/status/phase-2-chunk-6-decisions.md` with decision 157, whose text (Dwayne, 2026-10-31 16:40 ET) is the first below.

157. (The DXF and SVG SPEC by the planner) The planner chat writes chunk 6's DXF and SVG items into `docs/specs/phase-2-chunk-6.md` (SPEC sections) and `docs/progress/items.json` (item entries) itself, as one docs commit on `phase-2-chunk-6` (its write area widens to `docs/specs/` and `docs/progress/` for that), then runs `python tools/make_prompt.py` from its clone on the pushed green HEAD for session M3 and lints it.
158. (Chunk 6's DXF and SVG build order) Items X1 to X10 as section 3 of `docs/research/chunk-6-dxf-svg-spec.md` words them, in that order: session M3 takes X1 to X5 (the per-piece diagnosis spike, the document unit P23, DXF reading, Insert DXF, Export DXF), session M4 X6 to X10 (SVG reading, Insert SVG, Export SVG, the Phase 2 gate, chunk 6's close-out); Opus 5.5 at xhigh builds them (decision 143).
159. (ezdxf) `ezdxf==1.4.5` (MIT, released 2026-10-16, a cp312 Windows wheel) joins the runtime dependencies for X3 and X5, pinned exactly with its requirements: `numpy==2.5.4` and `typing-extensions==4.16.0` (the versions already pinned), `pyparsing==3.3.3` and `fonttools==4.67.0`; in its own dependency commit with the baseline checked, as decision 124's pin was. A conflict at install stops the session.
160. (DXF text on import) Insert DXF skips TEXT and MTEXT, as Fusion is thought to (a hedged Autodesk staff answer, R1's DX5), and counts them in the plain-English message with the other skipped entities; importing DXF text as JJ CAD text becomes backlog row P32, a JJ CAD addition for a later phase. This replaces PHASE2-PLAN chunk 6's "the same entities" for text on import; export keeps writing text as letter outlines (D3 of 2026-10-27).
161. (SVG text on import) Insert SVG skips `<text>` and counts it in the message, a labelled departure (one 2024 user report has Fusion importing it as a text object; no Autodesk page says so); SVG text import becomes backlog row P31, Fusion's behaviour researched first.
162. (SVG size) Insert SVG and Open `.svg` honour the file's `width` and `height` units and its viewBox (the W3C rules, and Autodesk's stated intent in R1's [S21]: "we will always transform 1mm in SVG file to 1mm in Fusion"); a size with no unit is pixels at 96 to the inch (CSS). Confirm row DX14.
163. (The Confirm rows) The thirteen rows of section 4 (DX1, DX2, DX3, DX4, DX8, DX10, DX13, DX14, DX15, DX18, DX19, DX21, DX22) are built to the expectations listed there and stay Confirm rows for the phase-close pass against Fusion.

## 7. Sources (read 2026-10-31)

- [A1] Insert tools — https://help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/SLD-INSERT-TOOLS.htm
- [A2] Insert DXF reference — https://help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/GUID-38C3F2E6-BFA0-420C-B266-A6DDD6550B07.htm
- [A3] Insert a DXF file — https://help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/SLD-INS-DXF.htm
- [A4] DXF2DImportOptions — https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_DXF2DImportOptions.htm
- [A5] Missing-units warning (Autodesk support) — https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/The-selected-DXF-file-does-not-contain-units-information.html
- [A6] Add an SVG image — https://help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/SLD-INS-SVG.htm
- [A7] SVGImportOptions — https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_SVGImportOptions.htm
- [A8] Export sketch as DXF — https://help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/GUID-BC1A5C26-F7DC-499B-8411-5C191784BA3D.htm
- [A9] DXFSketchExportOptions — https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_DXFSketchExportOptions.htm
- [A10] Supported file formats — https://help.autodesk.com/cloudhelp/ENU/Fusion-Designs/files/TPD-SUPPORTED-FILE-FORMATS.htm
- [A11] DXFFlatPatternExportOptions — https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_DXFFlatPatternExportOptions.htm
- R1 (`fusion-dxf-svg-reference.md`) for the forum, proven-leader and third-party rows, unchanged.
- ezdxf 1.4.5 on PyPI (read 2026-10-31): MIT licence, released 2026-10-16, a cp312 Windows wheel; requires pyparsing, typing-extensions, numpy and fonttools. Resolved for Windows and Python 3.12 with the repo's pins: pyparsing 3.3.3 (MIT, 2026-09-20); fonttools 4.67.0 (MIT, 2026-10-14) chosen over 4.68.0 (2026-10-27, four days old).
