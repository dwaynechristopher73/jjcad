# Fusion parity backlog

Kept by the Project review chat; started 2026-10-21. Every Fusion (or proven-leader) behaviour that JJ CAD has not built yet, so none is lost. Source rows point into `fusion-sketcher-reference.md` (§n) and the chunk 4 departures in `docs/PHASE2-PLAN.md`. Dwayne's decision (2026-10-21): track everything here and build it in the phase it belongs to; this list is audited at Phase 2 close-out (chunk 6) and before every phase's planning.

**Fusion-first rule (Dwayne, 2026-10-21; also in CLAUDE.md).** When something does not work, the fix restores Fusion's behaviour (or the proven leader's for non-Fusion tools). A departure is allowed only for a JJ CAD addition Dwayne asked for (DOF label, command line), a feature scheduled for a later phase (listed here), or Fusion behaviour that research cannot settle (a Confirm row). Never as a workaround for a bug or a library limit: that stops the session and is reported to Dwayne.

Status: **open** (not built), **research** (Fusion's behaviour to be settled first), **built** (with commit), **dropped** (Dwayne's decision, with reason).

## Phase 2: sketch items, placed when chunks 5 and 6 are planned

| # | Fusion behaviour | Source | Status |
|---|---|---|---|
| P1 | Line: press-drag away from an existing edge draws a perpendicular arc (as well as the tangent arc) | §5.1, departure 17 | placed: chunk 6b |
| P2 | Curvature (G2) spline to spline | §9.2, departure 19 | open to the Phase 2 close-out audit |
| P3 | Curvature comb density and scale settings | §5.8, departure 29 | placed: chunk 6b |
| P4 | 2-Tangent Circle accepting arcs and circles, not lines only | §5.3 (UNCONFIRMED), departure 13 | placed: chunk 6b |
| P5 | Midpoint snap and Midpoint constraint on arcs (lines only today) | §9.2, chunk 4 known issue | placed: chunk 6b |
| P6 | Dimensioning an arc's sweep with the Sketch Dimension tool (only Center Point Arc's typed angle makes one today) | §10.1, chunk 4 known issue | open to the Phase 2 close-out audit (research done: §10.1 gives an arc its radius by D, no sweep) |
| P7 | Control Point spline (degree 3 or 5, palette degree, Insert Control Point) | §5.8, plan 1.2 | open to the Phase 2 close-out audit |
| P8 | Conic curve (start, end, apex, Rho) | §5.9, plan 1.2 | open to the Phase 2 close-out audit |
| P9 | Text On Path (above/below, Fit to Path) | §5.11, plan 1.2 | open to the Phase 2 close-out audit |
| P10 | Freeform (key 2) and Paint (key 3) selection | §8, plan 1.2 | open to the Phase 2 close-out audit |
| P11 | Selection filters (Sketch Curves, Points, Profiles), Select Through, Select By Boundary | §8 | open to the Phase 2 close-out audit |
| P12 | Change Parameters: Favorites, search, sort by column or timeline order, CSV export and import | §10.5, plan 1.2 | open to the Phase 2 close-out audit |
| P13 | Preference "Scale entire sketch on first dimension" | §10.1, §13, plan 1.2 | open to the Phase 2 close-out audit |
| P14 | Grid Settings: Adaptive or Fixed spacing with subdivisions; layout grid menu | §2.2 | placed: chunk 6b |
| P15 | Polygon badge right-click Edit Polygon (change the side count) | §5.5 (one report) | open to the Phase 2 close-out audit (research done: one unreproduced report) |
| P16 | A spline crossing itself splits its own profile | chunk 4 known issue (Fusion not in the reference) | open to the Phase 2 close-out audit |
| P17 | Tangent inference for a line started on an existing arc's end (today only inside one Line chain) | §9.3 (U25, UNCONFIRMED), `p2c4` step 2 FAIL (session 4b) | built (session 4c, Fix A): a line started on the end of any registered curve with ends (arc, spline, an exploded letter's B-spline) through the registry's `Geom2d` curve; an elliptical arc takes it through the same code once Trim (chunk 5) makes one |
| P18 | Explode Text's pieces joined end to end (today each piece is separate, every end a free end) | §5.11, departures 10 and 32(i); `p2c4` step 12 (session 4b) | built (session 4d, Fix C, Dwayne's decision of 2026-10-22): the pieces' meeting ends joined by badge-less point-to-point coincidents (no free-end rings); the solver takes a joint between two fixed pieces whose points meet as satisfied by construction, so the pieces stay constants ("JJ CAD 42" solves in about 8 ms) |
| P19 | A command dialog shows whole, every field and OK and Cancel in view, scrolling only when the screen cannot fit it (JJ CAD's Text dialog in the right column's short Command panel shows only its String row; OK must be scrolled to) | §5.11 (the Text dialog), `p2c4` step 12 FAIL (session 4e) | built (session 4f fix 1, Dwayne's decision of 2026-10-22): a command dialog's OK and Cancel sit under its scrolling part, always in view, and the Command panel takes the dialog's whole height from its column when it opens (the docks beside it give way to their least height, the window never grows), given back on close |
| P20 | The sketch origin drawn when selected and pickable, so a dimension or a constraint can be put on it (session 4g fix 6 built it as a snap and join target only: a click or a typed point on it joins it) | §2.3 (as added in session 4g) | built: chunk 5 item 7's first commit (2026-10-25, decision 22): picked by Select, the Dimension tool and the constraint tools (and the patterns' Center Point and Scale's Point as they are built), drawn as a small cross when hovered or selected; never deleted, dragged or box-selected |
| P21 | A small icon beside the cursor showing the running sketch tool (one 2025 user report; no Autodesk source) | §4 (as added in session 4g) | open to the Phase 2 close-out audit |
| P22 | A tangent circle's badges each near their own touch point (today a 3-Tangent Circle's tangent badges stack on one side of the circle) | §9.2 (one badge per entity near the tangent point); Dwayne's chunk 4 hands-on check, 2026-10-23 | placed: chunk 6b |
| P23 | Document Settings: the document's display unit (mm or in) set from the Browser, as Fusion's Document Settings > Units (today the Browser shows 'Units: mm' only, jjcad/plugins/shell/browser.py; the model supports both) | reference §10.4, KB 06-user-manual-b §12 | open (chunk 6, Dwayne's decision 2026-10-23) |
| P24 | Extend that meets a collinear curve merges the two into one curve (the Fusion API, `SketchCurve.extend`: "If the extend joins a curve to another, the two original curves are deleted and a new curve is returned"; JJ CAD's Extend moves the end and joins it, decision 6) | reference §6.3 (as added 2026-10-24), chunk 5 decisions 6 to 9 | open to the Phase 2 close-out audit |
| P25 | Offset of a convex corner between a spline (or an elliptical arc) and a neighbour on the outside: Fusion offsets any chain (§6.5 names no exception); JJ CAD refuses it with a message ("the corner at the line and the spline does not meet (offset the curve on its own)") because a spline has no extension for the two offset curves to meet on; an inward offset of the same corner works (`jjcad/core/sketch/offset.py`, `_meet`) | reference §6.5; docs/status/phase-2-chunk-5.md, session 2c hand-off (w) | open to the Phase 2 close-out audit (decision 16 of 2026-10-25: stays refused with its message until the audit researches Fusion's corner rule, which §6.5 does not name) |
| P26 | Toolbar panels as Fusion's: each panel's label opens a dropdown listing all its tools, and only the default icons (plus the user's pins, A2) show on the row, so the Sketch tab fits a 1366 x 768 screen (today 13 of its 34 buttons show at 1366 px and the Modify panel is reached by the row's scroll bar) | Fusion's minimum screen, "1366x768 @60hz (100% scale)" (Autodesk's Fusion product details); an Autodesk staff answer (Pramod, forums.autodesk.com "losing tools on tool bar") on pinned tools vanishing: "Reduce the number of pinned tools that are not frequently used"; chunk 5 open point (yyyy), decision 44 (Dwayne, 2026-10-26) | placed: chunk 6b (which icons each panel shows by default is research for chunk 6b's planning) |
| P27 | Symmetric on two lines joined at a point on the line of symmetry (a V joined at its apex on its centreline) is accepted and the open ends snap to mirror each other: the joint the Symmetry implies is cleared in the solver while the Symmetry exists, the rule Mirror uses for a copy's joint (KB A18); today it is refused as "Already satisfied by the existing constraints, so nothing was added" though the open ends are not yet symmetric | Autodesk's help SKT-CONSTRAIN-SYMMETRY (the tool constrains "two or more objects so that they are symmetrical"; "The sketch geometry snaps to mirror across the line of symmetry"), which does not cover two lines joined on the line of symmetry: Confirm row U73; chunk 5 open point (kkkkk), decision 58 (Dwayne, 2026-10-27) | placed: chunk 6b |
| P28 | The camera a new design opens with: today a new empty document keeps the camera of the document before it (the canvas frames a new document and OCCT's `FitAll` has nothing to frame in an empty one), so Ctrl+N after a document with geometry opens the new document, and a sketch on it, at the old zoom; Fusion's New Design is thought to open at its home view (UNCONFIRMED: the reference does not cover it, no Fusion source read) | chunk 5 session 8b, step 19's root cause (`docs/status/phase-2-chunk-5.md`, "Session 8b hand-off"); open point (gggggg), decision 68 (Dwayne, 2026-10-27) | research, then placed: chunk 6b (Fusion's behaviour settled from Autodesk's sources by the research assistant before chunk 6b is planned) |
| P29 | The pattern dialogs' Suppress setting: unticked, the copies' check boxes are removed from the canvas (JJ CAD has no Suppress setting: its check boxes show at every copy while a pattern dialog is open, U38, see-through since decision 73); Fusion's default for it and what unticking it does to copies already suppressed are for the research | Autodesk help SKT-CREATE-RECTANGULAR-PATTERN and SKT-CREATE-CIRCULAR-PATTERN, Tips: "Uncheck the Suppress setting to turn off suppression for the pattern. The check boxes are removed from the canvas."; chunk 5 open point (llllll), decision 73 (Dwayne, 2026-10-27) | research, then placed: chunk 6b (not in chunk 5: one more row risks the Rectangular Pattern dialog's 1366 x 768 fit, decisions 43 and 62); **decision 127 (Dwayne, 2026-10-30, the golden batch's check):** the copy check box's tick is invisible on a copy drawn over the light shaded part (golden `pattern_rectangular`), placed with this row; fixing it changes that golden on purpose |
| P30 | Mirror's Symmetry badges placed near the pairs they tie: today a Mirror of many curves draws its Symmetry badges in one column on the mirror line, past the line's end and under the navigation bar (decision 55's explore pass, 2026-10-27: 12 badges from about y -82 to -136 mm on a line ending at -110, the pairs at -20 to -50) | the reference, section 9 (symmetry badges "can sit far from the entities"); chunk 5 explore pass finding 7, decision 80 (Dwayne, 2026-10-27) | research, then placed: chunk 6b with P22 (Fusion's Symmetry badge placement researched first); **decision 127 (Dwayne, 2026-10-30, the golden batch's check):** the equal badges of a slot can sit at or past the canvas edge (golden `sketch_curves`, one clipped at the left edge), and golden `mirror_result` shows this row's stacked Symmetry badges on the mirror line; both placed with this row, and fixing either changes its golden on purpose |

## Phase 4: needs bodies or 3D (as planned)

| # | Fusion behaviour | Source | Status |
|---|---|---|---|
| F1 | Project (P), Intersect, Include 3D Geometry, Project To Surface, Intersection Curve; Break Link; purple projected geometry | §7, §3 | open |
| F2 | Body edges and faces pickable inside a sketch (auto-project on reference) | §2.3, §13, plan 1.2 departure | open |
| F3 | Slice; Show Projected Geometries; 3D Sketch | §2.1, plan 1.2 | open |
| F4 | E (Extrude) and other Solid tools finish the sketch | §1, §11, U4 | open |
| F5 | Auto hide sketch on feature creation; auto-project preferences | §13 | open |
| F6 | Redefine Sketch Plane | §1 | open |
| F7 | Measure (I) | §11 | open |

## Phase 14: preferences and add-ons

| # | Fusion behaviour | Source | Status |
|---|---|---|---|
| A1 | A Preferences dialog (Auto look at sketch, Edit dimension when created live in the palette today) | §13, plan answer 15 | open |
| A2 | Toolbar customization: Pin to Toolbar from the three dots beside a dropdown entry (a pinned tool gets its own icon, highlighted while it runs), drag to reorder, Reset All Toolbar Customization | §4 (as added in session 4g, fix 7) | open |

## Later phases

Each later phase gets its own behaviour reference before planning, written the way `fusion-sketcher-reference.md` was (Fusion first, then the proven leader for tools Fusion lacks, such as LightBurn for laser and Zünd/Summa for knife cutting; see `capability-blueprint.md`). Their gaps are added here when those references exist.
