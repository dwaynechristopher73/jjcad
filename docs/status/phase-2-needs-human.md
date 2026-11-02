# Phase 2: the open NEEDS-HUMAN rows of chunks 1 to 6

What this is: every row the hands-on scripts leave for a person, listed by chunk 6 item X10 (build session M8) from
the `python tools/handson_check.py --all` run of 2026-11-02 06:02 (`handson_out/all/REPORT.md`, local; 30.5 minutes,
every chunk's steps passing their own checks). Each is a Confirm row: Fusion behaviour no Autodesk page settles, kept as
built until it is checked against Fusion (`docs/PHASE2-PLAN.md`, `docs/research/fusion-sketcher-reference.md`
section 15, `docs/research/chunk-6-dxf-svg-spec.md` section 4). They are the phase-close explore pass's to check
against Fusion where it can (decision 171) and Dwayne's to accept as stated or change; none blocks the merge.

57 rows in all: 53 Confirm rows and four of p2c3's steps.

## p2c1 (8)

| Row | When | The behaviour as built |
|---|---|---|
| U3 | after step 1 | Finish Sketch is on the Sketch tab only, not in the palette |
| U12 | after step 4 | the line-to-arc transition writes a tangent constraint |
| U13 | after step 5 | the 2-Point Rectangle gets horizontal and vertical constraints (JJ CAD writes H and V only: a perpendicular on top of them would be redundant in the solver) |
| U11 | after step 6 | one undo step per committed action (one circle per Ctrl+Z) |
| U33 | after step 7 | Cancel and OK wedges while a command runs; Trim, Extend and Look At stay out of the ring |
| U1 | after step 8 | Auto look at sketch is on by default and Finish Sketch restores the pre-sketch camera when it is on |
| U2 | after step 10 | the Browser folder is named Sketches and a double-click on the timeline marker edits the sketch |
| U5 | after step 10 | an empty sketch is kept on Finish |

## p2c2 (10)

| Row | When | The behaviour as built |
|---|---|---|
| 3D selection | after step 0 | entering a sketch clears the 3D selection (no source either way) |
| U23 | after step 3 | pick priority point over curve: the grab at the free end took the point, not the line |
| U22 | after step 3 | a circle's edge drag changes its radius, a centre drag moves it |
| U24 | after step 4 | constraint tools stay active for the next pair; Ctrl+click on a badge does not remove the constraint |
| U25 | after step 4 | cursor glyphs: JJ CAD draws the pictograms on the badges only and changes no cursor; confirm whether Fusion's cursor carries them |
| U26 | after step 5 | over-constraint message texts are plain-English equivalents, naming the constraints involved |
| Redundancy wording | after step 5 | "Already satisfied by the existing constraints, so nothing was added" is JJ CAD's wording (approved 2026-10-17) |
| U7 | after step 7 | construction geometry is dashed in the normal colour; the profile fill is white at 8 percent (not light blue) |
| U6 | after step 9 | palette defaults: grid on, snap off, every Show option on |
| U8 | after step 10 | Fusion shows no red for conflicting geometry; JJ CAD's red appears on an unsolvable load only, with the message naming the culprits |

## p2c3 (14: 10 Confirm rows and 4 steps)

| Row | When | The behaviour as built |
|---|---|---|
| U30 | after step 1 | Sketch Dimension has no dialog: everything is on the canvas (the value box over the text, the overrides in the right-click list) |
| U31 | after step 1 | Edit dimension when created is on by default (the box opened at once); Scale entire sketch on first dimension is off and not built (the sketch did not rescale in step 2) |
| U27 | after step 1 | the dimension's value is pre-selected when the box opens; Esc keeps the measured value; letter keys type into the focused box (step 3); a point + line dimension is by the two picks |
| U26 | after step 2 | the over-constraint dialog's exact wording is JJ CAD's plain English (Fusion shows a dialog and creates the dimension driven on acceptance, reference 9.3) |
| U9 | after step 7 | the first value box is highlighted (focused, the value selected) as soon as the first point is placed; Esc with a typed uncommitted entry exits the tool and discards the rubber band (performed in step 7) |
| U10 | after step 7 | Shift+Tab goes back a box (performed in step 7); the spacebar does not repeat the last command (not built) |
| U28 | after step 10 | dragging a dimension's text repositions it |
| U29 | after step 10 | 3/8 in reads as three eighths of an inch (9.525 mm); bare numbers are in the document unit |
| Negative values | after step 10 | a negative or zero distance, radius or diameter is refused in plain English (a JJ CAD departure, no Fusion source either way) |
| Two circles | after step 10 | two circles picked for a dimension measure centre to centre by default (Pick Circle/Arc Tangent gives edge to edge); reference 10.1 has no row for the pair |

Steps 2, 3, 6 and 8: every check of each step passed but one, a dimension's number read by the OCR, which cannot read the 12 px label (KB [B10](../kb/07-tricky-code-solutions-b.md#b10-pyautogui-hands-on-checks-and-the-limits-of-windows-ocr)); the number is read by eye from the step's screenshot (`handson_out/p2c3/step_02_sixty.png` and the others the report names).

## p2c4 (22)

| Row | When | The behaviour as built |
|---|---|---|
| U34 | after step 1 | a tool started from a toolbar button's dropdown (Tangent Arc, Center Point Arc, the Center and 3-Point Rectangles, the 2-Point and tangent circles) highlights no toolbar button; a button lights only while its own tool runs (session 4g fix 7: Fusion highlights the running tool's own icon; for a dropdown tool no source settles it) |
| U25 | after step 2 | tangent inference while continuing from an arc: the tangent glyph and constraint for a line leaving an arc's end along it |
| U25 | after step 3 | inference glyphs beside the cursor (tracking, parallel) from the badge pictograms |
| Tracking writes H/V | after step 3 | JJ CAD reading: a tracking alignment writes a horizontal or vertical point constraint |
| Grid yields, dwell | after step 3 | JJ CAD reading: grid snap yields to object snaps, and a point or curve joins the inference set after a 400 ms dwell (departure 5) |
| U15 | after step 4 | Center Point Arc sweep follows the cursor's travel; 3-Point Arc's bulge preview updates live |
| U13 | after step 5 | 3-Point Rectangle writes perpendicular and parallel only; Center Rectangle has no symmetric constraint |
| U12 (second half) | after step 6 | 2-Tangent and 3-Tangent circles write tangent constraints |
| Tangent circles | after step 6 | JJ CAD reading: 2-Tangent Circle takes lines only and 3-Tangent Circle takes the circle nearest the picks (departures 13, 14) |
| Concentric | after step 6 | JJ CAD reading: a centre snap between circles writes Concentric |
| U14 | after step 8 | the polygon is one composite polygon constraint (one badge), and deleting it leaves free lines |
| Polygon centre point | after step 8 | JJ CAD reading: the polygon's construction centre point (departure 7) |
| Ellipse half-axes | after step 9 | JJ CAD reading: the ellipse's construction half-axis lines (departure 6) |
| U16 | after step 10 | Esc exits the Spline tool and drops the spline in progress (Fusion, departure 24 withdrawn) |
| Curvature (G2) | after step 10 | JJ CAD reading: Curvature (G2) is built for spline to line and spline to arc only; spline to spline is not built (departure 19) |
| U16 | after step 11 | Esc exits the Point tool |
| U18 | after step 12 | text letters take part in profile detection with surrounding geometry |
| Text readings | after step 12 | JJ CAD reading: text's literal string, the height as a model parameter, rotation by the dialog's Angle field, Explode giving fixed curves (departures 9, 10, 32) |
| Grid yields | after step 13 | JJ CAD reading: grid snap yields to object snaps (departure 5) |
| Typed points | after step 14 | JJ CAD reading: typed points are exact and join only a point they land on exactly; @ is from the last point placed and r<angle from the sketch origin (departures 33 and 34 as changed on 2026-10-21) |
| Departure 38 | after step 14 | JJ CAD reading: a point of the geometry lying on the sketch origin is snapped to before the origin itself (a curve's end there keeps its tangent, a chain closes on its start); one 2021 forum report has Fusion's origin winning over a circle's centre on the same spot (session 4g fix 6) |
| Departure 36 as changed | after step 16 | the Sketch Palette minimizes like Fusion's: a minimize control in its title bar in place of a close X; minimized, only its title bar shows and stays so while tools start and end; a click on the title bar expands it; View > Reset layout restores it expanded; the View menu's Sketch Palette entry stays as a backup (it opens a minimized palette and minimizes an open one; ticked while open). A minimized palette stays minimized across a restart, as the other panels keep their layout (departure 37 dropped, Dwayne's decision of 2026-10-22) |

## p2c5 (0)

None: p2c5 checks its Confirm rows' behaviour in its steps (chunk 5's decisions settled them).

## p2c6 (3)

| Row | When | The behaviour as built |
|---|---|---|
| DX1 | after step 3 | Insert DXF's Insert Mode starts at Single Sketch |
| DX2 | after step 3 | the inserted lines, arcs and circles arrive Fix-constrained (green), their ends joined without badges |
| DX23 | after step 3 | with no sketch active, Insert DXF's OK leaves the new sketch closed (decision 169) |
