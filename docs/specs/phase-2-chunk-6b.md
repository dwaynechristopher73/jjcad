# Phase 2 chunk 6b: the SPEC

What this is: the SPEC of chunk 6b, the Phase 2 close (decision 199; the close-out plan `docs/research/phase-2-closeout/ARCHITECTURE-UPDATE-PLAN.md` section 4), the item file `docs/progress/items.json` and `tools/make_prompt.py` point to. Each item's section is the plan's row with its source and research column, copied verbatim; the five items of session PL1 lead with the fuller text of the planner chat's prompt (2026-11-04). One branch `phase-2-chunk-6b`. Every UI item writes its hands-on steps into `tools/handson/p2c6b.py` and runs them at its end (decision 186); the close-out session runs the whole script and `handson_check.py --all`, then merges (decisions 181, 182).

## The sessions (decision 199)

| Session | Items | When |
|---|---|---|
| 1 (PL1) | N1, N2, N3, N7, N8 | no research needed. |
| 2 | N4, N5, N6, N9, N10 | once the research assistant's notes on P37, P38 and P35 exist, else each is built to its Confirm row (decision 191). PL3 takes F2 first and N4, N5, N6, N9 after it (decision 201); F3 leads PL4 (decision 203), then N9, N10, N11 and F4; F5 leads PL5, N12 behind it (decision 205, the planner chat 2026-11-05). |
| 3 | N11, N12, N13, N14, N15 | as the plan has it. |
| 4 | N16, N17, N18, N19, N20 | as the plan has it. |
| 5 | N21, N22, N23, N24, N25 | as the plan has it. |
| 6 | N26, N27, N28, N29, N30 | as the plan has it. |
| Close-out | the whole `tools/handson/p2c6b.py` by real input, `python tools/handson_check.py --all`, the merge | decisions 181, 182 |

## The items

### N1. Every chunk's hands-on script run whole after X21, every view read

**ITEM N1:** every chunk's hands-on script run whole by real input after X21's screen-scale change (`python tools/handson_check.py --all`, gap 21), every view read by eye (decision 47), each changed view promoted with its cause named (decision 185), the text caret hidden before a grab (S151). An app FAIL: root cause, a failing test, the fix as its own item (F1 on); a script FAIL: fix the script, re-run the step. Source: gaps 21, S151, decision 185. Research first? no. The plan's row: The every-chunk script run `python tools/handson_check.py --all` after X21's screen-scale change, every changed view read and promoted with its cause (decision 185), the text caret hidden before a grab (S151); first, as gap 21 asks.

- Session: 1 (PL1) (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N2. The quick gate made faster and still reliable; PySide6 pinned exactly

**ITEM N2:** the quick gate faster and still reliable (decision 172; about 7 minutes a code commit today): `tools/gate_map.py`'s map measured and cut, decision 113's trigger 5; the before and after minutes, and a planted regression the faster gate still catches. Also PySide6 pinned exactly at the installed version (decision 188), its own commit. Source: decision 172. Research first? no. The plan's row: The quick gate's test selection (about 7 minutes a code commit today) made faster and still reliable: `tools/gate_map.py`'s map measured and cut; decision 113's trigger 5; the first method item, as decision 172 asks.

- Session: 1 (PL1) (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N3. make_prompt's merge block; verify_report's false claims stopped

**ITEM N3:** `tools/make_prompt.py` writes decision 182's merge block into a chunk's closing prompt (every step PASS and green runs, the fast-forward pushed by sha, `main`'s run green); `tools/verify_report.py` stops reading its own table pasted into a report, and a gate record's tree id ("record `531aae62de50`"), as claims (BC1's three and AP1's one false FAIL). Headless tests, each seen failing first. Source: gap 20. Research first? no. The plan's row: `tools/make_prompt.py` learns decision 182's merge block for a chunk's closing prompt (every step PASS and green runs, then the fast-forward, pushed by sha, `main`'s run green).

- Session: 1 (PL1) (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N7. P36: a user parameter's own unit

**ITEM N7:** P36: a user parameter's own unit as Fusion's (in, cm, m, ft and the rest, Text, No unit; reference 10.5), its Value in that unit; a schema change with its migration and a test opening an older sample file (decision 179; S175). Source: decision 179; S175. Research first? no (reference 10.5). The plan's row: P36: a user parameter's own unit (in, cm, m, ft, Text, No unit), a schema change with its migration test.

- Session: 1 (PL1) (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N8. S150: a bare number assigned through the API to a length parameter

**ITEM N8:** S150: a bare number assigned through the API to a length parameter in a document that is not in millimetres, fixed to Fusion's API behaviour (Autodesk's API reference for a parameter's expression and value, quoted in the S-entry). Source: S150, group T59. Research first? no. The plan's row: S150: a bare number assigned through the API to a length parameter writes "mm" in a non-millimetre document.

- Session: 1 (PL1) (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### F2. A bare number in a user parameter's Expression cell takes the row's own unit

**ITEM F2:** Decision 201: the table writes a numeric user parameter's own unit after a bare number typed into its Expression cell (25 in a cm row of an inch design becomes "25 cm", Value 25 cm), as Autodesk's `UserParameters.add` says creating a parameter does; the API's expression unchanged (`UserParameter.expression`, S16); an existing row edited to a bare number by the same rule, Confirm row U84; p2c6b's script step by real input, its views read and promoted. Source: decision 201 (S16, U84). Research first? no (decision 201 quotes Autodesk).

- Session: PL3, first (decision 201). Part: chunk 6b-1 (the plan's section 4.1).

### N4. P37: the preview after a refused Move/Copy

**ITEM N4:** P37: after a refused Move/Copy the canvas still previews the move at the refused place. Source: decision 184. Research first? yes: Autodesk's words, else a Confirm row.

- Session: 2 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N5. P38: the status bar keeping a finished command's last prompt

**ITEM N5:** P38 with decision 150's thirteen views: the status bar keeps a finished command's last prompt or refusal. Source: decision 184; S67, decision 150. Research first? yes: Autodesk's words, else a Confirm row.

- Session: 2 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N6. P35: Fillet on two lines that do not meet

**ITEM N6:** P35: Fillet on two lines that do not meet, fixed to Fusion's behaviour if Fusion lengthens or trims them. Source: decisions 178, 180 (U79). Research first? yes: the research assistant settles it first.

- Session: 2 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### F3. A failed regeneration rolled back; a step dropped only after its undo

**ITEM F3:** Decision 203: `DeleteParameter`, `RenameParameter`, `SetModelParameterExpression` and `SetParameter` roll their change back when the regeneration fails, and `UndoStack` drops a step only once its undo has succeeded; Phase 2.5's E3 takes it over later. Source: decision 203 (S22, S23). Research first? no.

- Session: PL4, first (decision 203). Part: chunk 6b-1 (the plan's section 4.1).

### N9. S166: a dragged source's offset copies and a long Translate

**ITEM N9:** S166: a dragged source's offset copies seated after a first solve without the links, so a long Translate reaches its full distance. Source: S166. Research first? no.

- Session: 2 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N10. Decisions 136 and 145: the toolbar row's height and Finish Sketch's camera aspect

**ITEM N10:** Decisions 136 and 145: the toolbar row 10 px shorter after the first sketch, and Finish Sketch restoring the camera with the saved canvas's aspect (2.4 percent taller until the next resize). Source: decisions 136, 145; S190. Research first? no.

- Session: 2 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N11. Decisions 60, 92 and 93: the no-timer message rule, a refusal clearing, a lone pattern copy's drag

**ITEM N11:** Decisions 60, 92 and 93: the no-timer message rule on the dimension value box and Change Parameters; a refusal clears when its field holds a valid value; a lone pattern copy's drag refused with a message pointing to the seed (Confirm row U77). Source: PHASE2-PLAN chunk 6b. Research first? no.

- Session: 3 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### F4. Enter on a refused value keeps the tool and its dialog

**ITEM F4:** Decision 205: Enter on a refused value in Mirror, Scale, Rectangular and Circular Pattern and Offset keeps the tool and its dialog with the refusal, as OK does; each tool's path tested on pixels by real input. Source: decision 205 (S27). Research first? no.

- Session: PL4, after N11 (decision 205). Part: chunk 6b-1 (the plan's section 4.1).

### F5. An undo that removes a selected face or body

**ITEM F5:** Decision 205: an undo that removes a selected face or body, run by real input first, its selection label cleared if it stays (N5's review, round 2). Source: decision 205 (S31). Research first? no.

- Session: PL5, first (decision 205; N12 behind it). Part: chunk 6b-1 (the plan's section 4.1).

### F6. The Dimension tool's prompt once a dimension is placed

**ITEM F6:** Decision 207's reading of `p2c4.step_07_value_box` (S39): a dimension placed, its value box open and the tool waiting for its next pick, the status bar still reads "Pick a second point, line, circle or arc, or click where the dimension text goes", the prompt of the step just done. The tool says its first prompt once a dimension is placed; the golden put right by a corrected run. Source: decision 207 (S39). Research first? no.

- Session: PL5, after F5 (decision 207). Part: chunk 6b-1 (the plan's section 4.1).

### N12. Chunk 4 findings (b) and (c): the right column widening; the closed spline's sharp turn

**ITEM N12:** Chunk 4 findings (b) and (c): the right column widening about 60 px when Change Parameters opens; a closed spline through four points turning sharply at its last fit point. Source: PHASE2-PLAN chunk 6b. Research first? no.

- Session: 3 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### M-F. A generated prompt needs no hand edit

**ITEM M-F:** Decision 218: `tools/make_prompt.py` and `docs/prompt-template.md` take the standing-rules range from the decisions file's last number; carry the 30-second warning line (R1's idle-input check once M-H builds it); cap the open points at five lines after the items; add decision 182's merge block when the chunk's last item is todo; and take new decisions from a file the planner chat writes under `docs/research/`; `tools/lint_prompt.py` checks each. After M-F no generated prompt is edited by hand. Source: decision 218. Research first? no.

- Session: PL7, first (decision 218). Part: chunk 6b-1 (the plan's section 4.1).

### N13. Chunk 4 finding (d): the nine cosmetics

**ITEM N13:** Chunk 4 finding (d), the nine cosmetics: stacked badges under the rectangles' centre, the grid through a selected profile's fill, a dimension under the ViewCube after reopening, the see-through unsaved-changes prompt, value boxes over the preview, "Comme" and "Change Paran" cut at 1366 px, the strip's field shrinking, no caption backgrounds. Source: PHASE2-PLAN chunk 6b. Research first? no.

- Session: 3 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N14. The running tool's button scrolled out of the Sketch row at 1366 px

**ITEM N14:** The running tool's button scrolled out of the Sketch row at 1366 px (with P26's panels, N22; if 6b-1 reaches it first the row is scrolled back). Source: decision 145 (session C4's open point 1), with P26. Research first? no.

- Session: 3 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### N15. Test-only: the mirror selector test, Q13's minors, the solver-case floor, p2c4 step 9's caption

**ITEM N15:** Test-only: the mirror selector test's two weak points (decision 119); Q13's three minors (decision 134); the solver-case floor raised from 70 to the ROADMAP's 100; p2c4 step 9's caption read (S82). Source: decisions 119, 134; section 2. Research first? no.

- Session: 3 (decision 199). Part: chunk 6b-1 (the plan's section 4.1).

### F7. The status bar in plain words

**ITEM F7:** Decision 208: the status bar in plain words (invariant 4): no raw name such as `F:Box1:top` or `sketch:Sketch1 selected`, the S list's 2-Point Rectangle row with its whole shortcut, a file's "Saved ..." gone when a new document opens, Fusion's wording for a selection from Autodesk's words, else a Confirm row. Source: decision 208 (S39). Research first? yes: Autodesk's words for a selection, else a Confirm row.

Note (the planner chat, checked on Autodesk's pages 2026-11-06; decision 218): Fusion shows a selection's readout at the canvas's lower right (the "default measure", API `GeneralPreferences.isDefaultMeasureShown`). Autodesk's Measure reference labels selections in its pictures as "<type> selected" ("edge selected", "sketch line selected") and names the types Sketch Point, Vertex, Sketch Line, Sketch Fit Point Spline, Edge, Sketch Arc, Sketch Profile, Face, Body, Component. The count wording is UNCONFIRMED: build "<n> <type> selected" with those names, plural above one, a mixed selection "<n> objects selected", as a Confirm row; never an internal name such as `F:Box1:top`.

- Session: after N15 (decision 208). Part: chunk 6b-1 (the plan's section 4.1).

### F8. Enter with nothing picked ends Move/Copy

**ITEM F8:** Decision 208: Enter with nothing picked ends Move/Copy as it ends every other tool (the help: "press Enter to finish"). Source: decision 208 (S44). Research first? no.

- Session: after F7 (decision 208). Part: chunk 6b-1 (the plan's section 4.1).

### F9. Create Sketch on an opened STEP model empties the view

**ITEM F9:** Decision 217 rule 1, from S49: Create Sketch, or any step, on an opened STEP model empties the view (the imported body is gone until the file is opened again; the file is not touched). Fixed so the model stays and a sketch can be made on its plane or face, as Fusion makes a sketch on a face of an inserted body; root cause first, a real-input test seen failing. Source: decision 217 (S49). Research first? no.

- Session: after F8 (decision 217). Part: chunk 6b-1 (the plan's section 4.1).

### F12. Home in an empty design zooms out further each time

**ITEM F12:** Decision 249 (Q15), built with N24: Home in an empty design zoomed the view out a little further at each press (S80: OCCT's `FitAll` has nothing to frame and the navigation bar's reserve still zooms out). An empty design's Home and a new design both show the default home view, the view the app launches with (the isometric corner, the origin at the centre, the launch scale), the same at every press, never the last document's centre or scale (U95); Home in a design that holds geometry does not change. F12's put-back code (S84, S85) may be the starting point. One whole `handson_check.py --all` run reads and promotes the views this and F10 move (decisions 216, 249; S90), and p2c6b steps 16 and 17 pass again. Root cause first, a test seen failing. Research first? no.

- Session: right after F11, built together with N24 (decision 249; first placed after F9 by decision 217 rule 1, S80). Part: chunk 6b-1 (the plan's section 4.1).

### F13. A driven row of the Parameters dialog keeps its old value under Automatic Compute

**ITEM F13:** Decision 217 rule 1, from S96 (F12's whole hands-on run, `p2c3.step_05_width_row`): in the Parameters dialog with Automatic Compute on, `width` typed as 3 in, `d1 = width / 2` reads 38.1 mm and the design behind the dialog has updated, but the driven `d2`, the same side's length (p2c3 step 2), still reads (25.4 mm). A driven row shows the measured value of the design as it now stands, refreshed with every automatic update as the driving rows are (decision 230: "Automatic Update is on by default and automatically updates the design in the background as you edit parameters."). Root cause first (the table's model rows come from `document.model_parameters()` while the sketch is open), a real-input test on rendered pixels seen failing, `p2c3.step_05_width_row` read and promoted with the cause named. Research first? no.

- Session: right after F12 and N24 (decision 217 rule 1). Part: chunk 6b-1 (the plan's section 4.1).

### F14. A sketch point's marker drawn without its cross bar

**ITEM F14:** Decision 217 rule 1, from S96 (F12's whole hands-on run, p2c4 steps 5, 8 and 11): a sketch point's marker (a circle with a plus: a Center Rectangle's or a polygon's centre point, a point made with the Point tool) is drawn without its horizontal stroke and its bottom row at the sub-pixel places the launch view's framing gives, where every golden shows it whole (`p2c4.step_11_points`' golden had already lost its bottom row). A point's marker is drawn whole wherever it stands on the screen. Root cause first (how the marker image is drawn at a fractional pixel), a test on rendered pixels seen failing at such a place, the seven p2c4 views (`step_05_center_rectangle`, `step_05_three_point_rectangle`, `step_08_hexagon`, `step_08_badge_selected`, `step_08_badge_deleted`, `step_11_points`, `step_11_after_esc_click`) read and promoted with the cause named. Research first? no.

- Session: right after F13 (decision 217 rule 1). Part: chunk 6b-1 (the plan's section 4.1).

### F10. Change Parameters as Fusion's Parameters dialog

**ITEM F10:** Decision 230: Change Parameters opens as Fusion's Parameters dialog: its own window over the canvas, not docked in the right column; the design updates as the parameters are edited, as Fusion's Automatic Update does (on by default); and it is closed before other design work goes on. Sources: the help, "Create or edit parameters" (SLD-MODIFY-CHANGE-PARAMETERS): "The Parameters dialog displays."; "Parameters in Fusion" (SLD-MODIFY-PARAMETERS): "Automatic Update is on by default and automatically updates the design in the background as you edit parameters."; Autodesk Support (forum thread "Dock "Change Parameters" dialog?"): "Since it's a dialog box and because you are essentially modifying the parametric timeline it cannot be up at the same time". This replaces chunk 3's answer 9 (the modeless right-dock region, `docs/PHASE2-PLAN.md`'s departure line), which ends that departure; the Sketch Palette is no longer squeezed by the table. Source: decision 230 (S59). Research first? no.

- Session: after F9 (decision 231). Part: chunk 6b-1 (the plan's section 4.1).

### F11. A Fix on a point draws that point green, not the curve it ends

**ITEM F11:** Decision 246: a Fix on a point draws that point green and leaves the curve it ends in its own colour: geometry is drawn green only when it is itself fixed, as Autodesk's Fix/UnFix help says ("In the canvas, select the sketch geometry you want to constrain." and "The size and location of the sketch geometry is locked. The selected geometry turns green, indicating that the geometry is locked.", help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/SKT-CONSTRAIN-FIX-UNFIX.htm). Today a Fix on a line's end draws the whole line green (`display.fixed_entities`; S64, `p2c2.step_05_fixed`), though a line with one end fixed can still turn and stretch about it. A line whose two ends are fixed one by one, without the line itself picked, stays its own colour (Confirm row U93). Root cause first, a real-input test on rendered pixels seen failing (the fixed end point green, the line its own colour), `p2c2.step_05_fixed`'s view and state read and promoted again with the cause named. Source: decision 246 (S64). Research first? no.

- Session: after F10 (decision 246). Part: chunk 6b-1 (the plan's section 4.1).

### M-H. The idle-input check in place of the 30-second warning

**ITEM M-H:** Decision 215: the 30-second warning becomes an idle-input check: a real-input run starts only after 5 minutes with no mouse or keyboard input, and `.gate/dwayne-here` pauses real input; the input guard's change reviewed before any real-input run (decision 138). Source: decision 215. Research first? no.

- Session: after F10, before N16 and before decision 215's scheduled task (decisions 215, 231). Part: chunk 6b-1 (the plan's section 4.1).

### M-I. The weekly upstream digest and its lessons section

**ITEM M-I:** Decisions 235, 236, 241 and 245: a weekly scheduled workflow `.github/workflows/upstream-digest.yml` on `ubuntu-latest` (about a minute; a third, non-test workflow; the two test jobs stay on `windows-latest`, unchanged, decisions 153 and 221) with `issues: write` and nothing more, never committing. It reads `tools/upstream_watch.toml`: every pin in `pyproject.toml` plus about thirty watched projects by group (kernel: OCCT, CadQuery/OCP, usd-brep, smlibpy, solidcore, truck; UI: PySide6; sketch and 2D: planegcs, pyclipr/Clipper2, ezdxf; nesting: jagua-rs, sparrow, spyrrow; CAM and mesh: OpenCAMLib, manifold3d, lib3mf; AI and install: mcp, velopack; base: numpy, Pillow, pyautogui, the dev tools; references: SolidCraft, FreeCAD, build123d/CadQuery, KiCad, PrusaSlicer/OrcaSlicer, Blender), and for each checks PyPI's JSON and GitHub releases for a new version, a `cp312 win_amd64` wheel (yes or no), a changed licence field, a changed `requires-python` and a published security advisory (`pip-audit` or OSV on the pins), keeping one GitHub issue current. No Dependabot and no bot branches: a pin moves only through a build item under decision 236. Its lessons section (decision 245), in the same run and the same issue, through GitHub's API with the workflow's own token and public repos only: SolidCraft (`tangency-labs/solidcraft`) issues labelled `area:kernel` or `kernel-perf` and titles starting FILLET, CHAMFER, SHELL, DRAFT, THREAD or STEP; its PRs whose titles mention solidcore; commits touching `tests/KNOWN_FAILING*`, solidcore's `plan/upstream-issues/` and `known_failing.json`, usd-brep's `CHANGELOG.md` and `KNOWN_ISSUES.md`, and smlibpy's `third_party/patches/README.md`; and the releases of all four; one line per matching item (the problem, the link, the ladder part that covers it or "none"), a failure class with no ladder part listed as a proposed new part for the planner chat, never added on its own; SolidCraft's Discord not read. `tools/run_count.py`, `tools/make_prompt.py`, `tools/verify_report.py`, the push gate and the planner chat's checks read only the `tests` workflow's runs (a test seen failing first: a digest run on a sha never counts as that sha's run). Docs: `docs/testing/` gains the workflow's note; CLAUDE.md's working rules gain "Upgrades" with decision 236's eight steps, its cadence (the monthly reference read copying the lessons rows worth keeping into `docs/kb/kernel-lessons.md` in a build session's docs commit) and its never-without-Dwayne list; `docs/kb/licences.md` created with every pinned library's licence at its exact version and the planegcs note (SSPL-1.0 on libraries.io against LGPL-2.1-or-later on PyPI and in its README, a known metadata error); `docs/kb/kernel-lessons.md` created with its header and no rows. Source: decisions 235, 236, 241, 245. Research first? no.

- Session: after M-H (decision 235). Part: chunk 6b-1 (the plan's section 4.1).

### M-G. Region goldens with state checks

**ITEM M-G:** Decision 216: each hands-on step captures the region its words are about, located by the widget's geometry through UI Automation, the caret and clock-like parts masked, a few whole-window views per chunk kept as sentinels, a state-dump check (T1) beside every view; the session and the planner chat read FAIL and NEW-VIEW pictures at full size before a promote (decisions 47, 183 and 186 as amended); `tools/golden.py` keeps each replaced golden until the planner chat's check (decision 209), so no session copies them by hand again. Before N22. Source: decisions 209, 216. Research first? no.

- Session: first, before N14 (decision 231); its conversion run takes the place of PL7's open point, the whole p2c6b script and `handson_check.py --all` with N13's moved views. Part: chunk 6b-1 (the plan's section 4.1).

### UP1. Pillow 13.0.0

**ITEM UP1:** Decision 259: Pillow moves from 12.3.0 to 13.0.0 as its own build item, through decision 236's eight steps: the licence re-checked at 13.0.0 and recorded in `docs/kb/licences.md`; the wheel installed clean in a fresh venv; 12.3.0's pin tagged for rollback; the pin moved in `pyproject.toml`; the full gate and the hands-on smoke run green with every golden and hands-on view unchanged (a view that moves is read at full size and its cause named before any promote); a changelog line and a KB note. Reason: OSV lists 59 advisories against 12.3.0 and none against 13.0.0; 13.0.0 has a `cp312-cp312-win_amd64` wheel. Source: decision 259. Research first? no.

- Session: PL15, first, before M-J and N16 (decision 259). Part: chunk 6b-1 (the plan's section 4.1).

### M-J. The quick gate's idle-input wait

**ITEM M-J:** Decision 261: `python tools/gate.py quick` waits for `tools/idle_input.py`'s check (no mouse or keyboard input for 5 minutes, `.gate/dwayne-here` absent; S101) before its pytest run collects any UI test, and a quick gate that reaches no UI test does not wait; the same wait and the same plain sentence as the full and screen levels, no option that skips it. A test seen failing first on the quick level's start; the change to the gate's start reviewed before any real-input run (decision 138). Decision 215's scheduled task is set up only after M-J passes; CLAUDE.md's Setup or gate wording follows if it names the quick gate's UI tests. Source: decision 261. Research first? no.

- Session: PL15, right after UP1 (decision 261). Part: chunk 6b-1 (the plan's section 4.1).

### N16. P1: Line's press-drag perpendicular arc

**ITEM N16:** P1: Line's press-drag perpendicular arc (reference 5.1). Research first? no. Reworded by decision 210: Autodesk's help settles only the Line tool's press-drag from a chain's end, a tangent arc (SKT-CREATE-LINES: "click and drag to create an arc segment that is tangent to the previous line segment"). N16 builds, as a Confirm row (CN1), a press-drag that starts inside an existing line drawing a line perpendicular to it, and one that starts on an arc drawing a line tangent to it, each with a point-on-curve coincident at its start and a Perpendicular or Tangent constraint; no perpendicular arc.

- Session: 4 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N17. P3: the curvature comb's density and scale settings

**ITEM N17:** P3: the curvature comb's density and scale settings (5.8). Research first? no.

- Session: 4 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N18. P4: 2-Tangent Circle accepting arcs and circles

**ITEM N18:** P4: 2-Tangent Circle accepting arcs and circles, kept as a Confirm row (5.3 UNCONFIRMED). Research first? no. Reworded by decision 211: Fusion's 2-Tangent and 3-Tangent Circle take lines only (SKT-CREATE-CIRCLES: "select 2 lines", "select 3 lines"; the API's `SketchCircles.addByTwoTangents` takes two SketchLine). Backlog P4 is dropped as not Fusion; N18 checks that JJ CAD's tangent circles refuse an arc or a circle with a plain message.

- Session: 4 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N19. P5: the Midpoint snap and constraint on arcs

**ITEM N19:** P5: the Midpoint snap and constraint on arcs (9.2). Research first? no.

- Session: 4 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N20. P14: Grid Settings, with S189 note 2

**ITEM N20:** P14: Grid Settings, adaptive or fixed spacing with subdivisions (2.2), with S189 note 2 (the grid's scale read along x only). Research first? no.

- Session: 4 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N21. P22 and P30: the badges near what they tie

**ITEM N21:** P22 and P30: a tangent circle's badges each near their own touch point; Mirror's Symmetry badges near the pairs they tie (decision 80). Research first? yes: Fusion's badge placement. Reworded by decision 212, a Confirm row (SKT-CREATE-MIRROR has no words on badges; the research note's reading of its picture): after a Mirror, each copy keeps a Symmetry badge beside its piece, and the mirror line's badges stay in a column on the line, inside its length, never past its ends or under the navigation bar.

Decision 265: accepted as built (S114, S115); 'never under the navigation bar' is dropped from decision 212's wording.

- Session: 5 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N22. P26: Fusion's toolbar panels

**ITEM N22:** P26: Fusion's toolbar panels, each label opening a dropdown of all its tools, only the default icons on the row, so the Sketch tab fits 1366 x 768 (decision 44). Research first? yes: which icons each panel shows by default.

Decision 263: Fusion's default row of 25 icons, the drop-downs and the narrow-window rule as that decision's text; no research left for the row.

Decision 209: the changes that move every view go with this item, so the views move once: the app bar's 10 px (49 against 39 px, S37, S38), the overlay's 2 px in y (`V3d_View.Convert`'s rounding, S39) and `p2c6.frame`'s zoom (S43); before them, a promote keeps each replaced golden until the planner chat's check (decision 137).

Decision 268: the Select panel and its Select command now; Inspect with Measure (F7).

- Session: 5 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### M-K. The scheduled task's start check

**ITEM M-K:** Decision 266: the scheduled task's start check is a script before the task is switched on. `python tools/session_start.py` prints GO, or STOP with its reason in one plain sentence, and exits 0 or 1; standard library, `git` and `gh` only. It stops when: the tree is not clean or holds a stash; the branch is not the chunk's; HEAD is not level with origin; HEAD's subject is not a session's hand-off; `docs/research/next-session-prompt.md`'s header sha is not HEAD's parent; HEAD's run is not green at attempt 1; `.gate/run.lock` is held by a live process; three items are blocked; `docs/progress/handoff.md` says STOP; or the one-ahead cap fails: `.gate/planner-ok` (git-ignored, written by the planner chat on the PC, holding the full sha of the last hand-off commit it has checked) names neither HEAD nor the hand-off commit before HEAD on the branch. Headless tests on a temporary repository with recorded `gh` output, each stop seen failing first. A session Dwayne starts by pasting a prompt is not held by it: the prompt's own SETUP stands. `docs/testing/build-task.md` holds the scheduled task `jjcad-build`'s one fixed instruction (run the start check; on STOP print its sentence and end; on GO carry out `docs/research/next-session-prompt.md`), its model Opus 5.5 at xhigh (decision 143), the effort set without a typed step by the means Claude Code's model page documents, each run's report naming its model and effort. Dwayne sets the task up from the planner chat's steps once M-K has passed. Source: decision 266. Research first? no.

- Session: PL19, right after N22 passes (decision 266). Part: chunk 6b-2 (the plan's section 4.2).

### M-L. The start check stops while another session works in the folder

**ITEM M-L:** Decision 269 (amends decision 266): a session the scheduled task starts and a session Dwayne pastes never work in the folder together. A build session that starts in the folder, by the task or by a paste, leaves a mark that it is at work, by a means the session need not remember (the SessionStart hook is the first place to look), and `python tools/session_start.py` stops, as its eleventh stop, while another session's mark stands that no hand-off commit has followed. The run that asks is never stopped by its own mark; how it knows its own is the item's to settle, and if Claude Code gives a session no way to know it, the item is blocked for the planner chat with what was found. The check still fails closed: a mark it cannot read is a STOP. A mark cannot hold the folder for ever: the item states when a mark stops counting (a hand-off commit that follows it is HEAD, or an age the item sets), and the STOP sentence names the mark's time and how Dwayne clears it. Headless tests on a temporary repository, each seen failing first: another session's mark newer than HEAD's commit stops; the asking run's own mark does not; a mark that HEAD's hand-off follows does not; an unreadable mark stops. No hook is removed or bypassed (invariant 10); the hook's change is read in the item's one review round. `docs/testing/build-task.md` holds the rule of decision 269 (a) (Dwayne sets `jjcad-build` to Paused before he pastes a prompt into a session in the folder, and back to Active after that session's hand-off) and the eleventh stop once M-L passes. Source: decision 269. Research first? no.

- Session: PL21, first (decision 269). Part: chunk 6b-2 (the plan's section 4.2).

### N23. P27: Symmetric on two lines joined on the line of symmetry

**ITEM N23:** P27: Symmetric on two lines joined at a point on the line of symmetry accepted (Confirm row U73, decision 58). Research first? no.

- Session: 5 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N24. P28: the camera a new design opens with

**ITEM N24:** P28, built with F12 (decision 249): a new design opens on the default home view (U95), in its own camera, never on the previous design's canvas (the research notes' P28, `docs/research/chunk-6b-fusion-notes.md` section 9). Research first? no: decision 249 settled it.

- With it, the view an empty design's Home returns to (S85, decision 249): the default home view at every press, never the last document's centre or scale.

- Session: right after F12, built with it (decision 249; first session 5 by decision 199). Part: chunk 6b-2 (the plan's section 4.2), taken in chunk 6b-1's order.

### N25. P29: the pattern dialogs' Suppress setting

**ITEM N25:** P29: the pattern dialogs' Suppress setting (decision 73; 1366 x 768 fit, decisions 43 and 62). Research first? yes.

- Session: 5 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N26. P33: Change Active Units as Fusion's whole

**ITEM N26:** P33: Change Active Units as Fusion's whole (Centimeter, Meter, Foot; Set as Default; Preferences > Default Units). Research first? no.

- Session: 6 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).
- Decision 270: Preferences from a button at the app bar's right end, its first page Default Units > Design.

### N27. P34: Create Sketch's plane picked in the Browser

**ITEM N27:** P34: Create Sketch's plane picked in the Browser (decision 177). Research first? yes.

- Session: 6 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N28. P24: Extend that meets a collinear curve merges the two

**ITEM N28:** P24: Extend that meets a collinear curve merges the two (the Fusion API's words). Research first? no (settled by the API reference). Added by the planner chat (2026-11-06): an arc extended until it closes becomes a circle (the API's `SketchCurve.extend`: "If an arc is extended so as to become a circle, the original arc is deleted and a new circle is returned").

- Session: 6 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N29. P25: Offset of a convex corner between a spline and a neighbour

**ITEM N29:** P25: Offset of a convex corner between a spline and a neighbour on the outside; built only if the research settles Fusion's corner rule, else it stays refused and moves to Phase 4. Research first? yes. Reworded by decision 213, a Confirm row (CN11; SKT-OFFSET is silent on corners; the API's wire-body `OffsetCornerTypes` names an Extended fill; `OffsetConstraintInput.isTopologyMatched` defaults to true): an outward offset round a convex corner next to a spline extends both offset curves until they meet at a sharp corner, the spline's offset along its end tangent; a plain refusal only when they cannot meet.

- Session: 6 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

### N30. KG23, conditional: Insert DXF's preview on the canvas before OK

**ITEM N30:** KG23, conditional: Insert DXF previews the drawing on the canvas before OK, built only if the research assistant finds Autodesk's words that Fusion previews; else closed as a Confirm row (X4 places on OK). Research first? yes (S190).

- Session: 6 (decision 199). Part: chunk 6b-2 (the plan's section 4.2).

## The fix items (an app FAIL found on the way, N1's words)

### F1. A new dimension's expression reads 40.0

**ITEM F1:** a dimension placed by a tool writes its expression with `repr(float)` (`Sketch.add_dimension`, and decision 176's `_resolve_removed` and `value_expression`), so Change Parameters reads `40.0` where it read `40`: N1's reading of p2c4's step 15, exposed by X16 (`e372cad`), since when Enter on an untouched value box no longer writes the box's `40`. Every number the app writes as an expression back to the shortest text that reads as the same number (`number_text`), a failing test first through Enter on an untouched box, p2c4's five views re-taken with `--steps` and promoted.

- Session: 1 (PL1). Source: N1, S7.

### F17. A spline's two ends joined to each other

**ITEM F17:** an open spline whose two ends are joined to each other (a Coincident between its own ends, or an end dragged onto the other) is accepted and the sketch rebuilds as a closed chain of one curve. Research first? yes.

Decision 217 rule 1, from PL23's finding (S147 note 5; the 2026-11-11 entry of `items.json`'s findings): with such a spline in a sketch every commit is refused ("... was not done, so nothing changed: the model could not be rebuilt with the result"), the regeneration raising "Sub-shape already named 'V:Sketch1:S1.p0'" in `jjcad/core/sketch/profiles.py` `build_result` (the spline's end vertex is its start vertex, named twice; `jjcad/core/naming.py`). Root cause first. Try by real input which ways reach it (the Coincident tool on the two ends, a drag of one end onto the other, Insert DXF or Insert SVG of a closed spline) and say which in your report. Fusion's behaviour for that joint is quoted from Autodesk's own words, the whole page read; where no page settles it, a Confirm row built to the least new mechanism: the joint accepted as any Coincident between two points is, the profile closed, and Offset, Trim and the stable names working on it. A refusal as a way round the naming fault is not allowed (the Fusion-first rule). Tests seen failing first: a headless one on the rebuild and the names, a real-input one on the window; a hands-on step in p2c6b.

- Session: PL25 (decision 217 rule 1; placed by the planner chat, 2026-11-12). Source: S147 note 5.

### F19. Insert DXF's and Insert SVG's display leaves nothing behind

**ITEM F19:** Insert DXF's and Insert SVG's display in a sketch of its own leaves nothing behind: Cancel keeps the redo list, and a document saved while the dialog is open holds no display sketch. Research first? no.

Decision 217 rule 1, from PL24's finding (S151 notes a and b): with no sketch active the display is held in a sketch made on the picked plane; that step clears the redo list, so Cancel loses a pending Ctrl+Y, and a save while the dialog is open writes an empty Sketch1 that stays on disk if the dialog is then cancelled. Both dialogs share the lines. Root cause first. Outcome: after Cancel (Esc, the panel's close, another dialog) the undo and redo lists, the changed flag and a file saved in between are as if the dialog had never opened; OK stays one step (DX23). What Fusion does with Save while a command's dialog is open is not looked for: a saved file never holds a display's sketch. Tests seen failing first at the level the user meets them (Ctrl+Y after Cancel; save, cancel, reopen).

- Session: PL25 (decision 217 rule 1). Source: S151.

### F16. The Parameters dialog's Value column is in the design's unit

**ITEM F16:** decision 278: the Parameters dialog's Value column shows a length row's value in the design's unit (an angle row in degrees), not in the row's own unit. Research first? no.

After Change Active Units from inch to millimetre a 1 in row reads 25.40. Source: Autodesk's API guide "Understanding Units in Fusion" (help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Units_UM.htm), on the Value column: the internal value "shown in the current document default unit" with the decimals set in preferences (read by the planner chat, 2026-11-11). N7 built the column in the row's Unit. The Expression column and decision 273 (a bare number shows with its row's unit) do not change. What the guide does not settle for today's dialog is a Confirm row. A real-input test on rendered pixels seen failing first; the dialog's views that show the column re-run with `--steps`, read and promoted once with the cause named.

- Session: PL25 (decision 278).

### M-M. p2c3's four OCR steps become state or UI Automation checks

**ITEM M-M:** decision 217 rule 3: p2c3's steps 2, 3, 6 and 8 check their dimension text through the state or UI Automation in place of the OCR, so each reports PASS or FAIL. Research first? no.

The four steps read 12 px dimension text the OCR cannot read and have reported NEEDS-HUMAN in every run (`handson_out\p2c3\REPORT.md`; the `--all` run of 2026-11-11: p2c3 7 PASS, 14 NEEDS-HUMAN). Rule 3's second half was never built and no item held it. Each step's words stay; its check reads the dimension's text from the state dump or the widget, the view still compared with its golden. Proof: each new check seen failing with the value changed under it; p2c3 run by real input, every view read.

- Session: PL25 (decision 217 rule 3).

### F15. Check boxes follow the dark theme

**ITEM F15:** decision 272: every check box of the app reads clearly on the dark theme, unticked, ticked and disabled, in the style of the radio button beside it. Research first? yes.

S137's finding: `jjcad/ui/theme.py` holds no `QCheckBox` rule, so an unticked box is a near-black outline (RGB 24 on 43). A `TEXT_DIM` border, the accent when ticked with a tick that reads on it, a dimmer border when disabled. Anything Autodesk's pages show of Fusion's own check box is read first; where no page shows it the radio button's rule is the model, and a colour needs no Confirm row. A check box the canvas draws itself keeps its look. A test on rendered pixels seen failing first: an unticked box's outline stands off its panel, a ticked box shows the accent and its tick, a disabled box is dimmer than a live one. The views that hold a check box are measured first, re-run, read and promoted once with the cause named (decision 183).

- Session: after PL25's four items (decision 272).

### F20. The right column gives a closed dialog's room back

**ITEM F20:** after a command dialog closes, the Command panel and the Sketch Palette stand at the heights they had before it opened (P19: "given back on close"); today the Command panel with no command running stays 28 to 136 px taller. Research first? no.

Decision 217 rule 1, from PL24's findings (S152; two entries): after a dialog that shared the right column with the Sketch Palette (Insert DXF, Insert SVG; older than N30) the Command panel with no command stays taller (`_give_dialog_room`). Root cause first. A real-input test on the panel's measured height seen failing; the p2c6 views PL24 promoted at the taller height (steps 3, 4, 7, 8, 9, 19 and 20) re-run, read and promoted once more with the cause named.

- Session: with F15 (decision 217 rule 1). Source: S152.

### M-N. The app's summarising point, and the hand-off line set from it

**ITEM M-N:** decision 284: the point at which the app summarises a session's context is found for the model in use and recorded with its source, and a hand-off line is proposed as a share of it. Research first? yes.

The app summarised PL24's context after a 44 per cent reading and PL25's after a 54 per cent reading of `get_usage`'s 1M window, so the 70 per cent line of decisions 141 and 155 did not hold. Read Claude Code's model-config page whole (code.claude.com/docs/en/model-config: "Default auto-compact thresholds", "Set the auto-compact window") and what this session itself reports (`/autocompact`, the settings, `get_usage`'s fields): which window the summary is measured against for `claude-fable-5-2` and for `claude-opus-5-5`, the default point, and whether a setting moves it. Record the figures with the page's words quoted in an S-entry and in `docs/testing/build-task.md`. Propose, as an open point for Dwayne and the planner chat, the hand-off line as about 80 per cent of that point, in `get_usage`'s own units; change no setting and no rule beyond decision 284's edits. No code; no review round (docs only).

- Session: PL26 (decision 284).

### F23. The origin planes drawn lit in a hands-on view: the cause

**ITEM F23:** the origin planes drawn lit in one p2c6b view in about one run of three (step 19 or step 30; S116, S158) have their cause found and removed, so three whole p2c6b runs in a row read every view PASS. Research first? no.

Decision 217 rule 1 (a defect a check finds). S158 measured it: the three origin planes at the launch view's centre drawn lit where the golden has them dim, 20 pixels over the tolerance in a box of 10 by 16 pixels at (386, 646) of `step_30_waiting`; S116 saw the same in `step_19_new_design`. Root cause first, by measurement, not by a rerun: where the pointer rests when the view is taken, what lights a plane (a hover that outlives the pointer's move, a late repaint, the script's parking place over the planes), and whether a user would see it (a plane left lit with the pointer elsewhere is an app fault and is fixed in the app with a real-input test seen failing; a pointer parked over the planes is the script's and is fixed there). The close-out needs every step PASS, so a rerun is not the fix. Evidence: the cause in an S-entry, the failing test or the script change, three whole p2c6b runs by real input with every view PASS.

- Session: PL26 (decision 217 rule 1). Source: S116, S158.

### F21. An offset's badge stands clear of its dimension's text

**ITEM F21:** decision 282: the Offset badge of a chain with two or more curves and only one line is drawn clear of its offset dimension's text, so both read. Research first? yes.

S148's finding: `offset._pair` prefers a line pair for the dimension and for the badge, so a chain of a line with a spline or an arc gives both the same place (measured: badge anchor (-10, -14), the dimension from (-10, -10) to (-10, -18)); only the dimension's value shows. Anything Autodesk's pages show of where Fusion draws the Offset badge beside its dimension is read first (reference U54); where no page shows it, the badge keeps its curve and moves along it to the nearest place clear of the dimension's text, a Confirm row. A real-input test on rendered pixels seen failing first; p2c6b step 32's view and any other view the badge moves in re-run, read and promoted once with the cause named.

- Session: after PL26, with F15, F20 and F22 (decision 282). Source: S148.

### F22. Insert DXF's and Insert SVG's display is fitted to the view and drawn as fine as what OK inserts

**ITEM F22:** decision 283: when a file is chosen in Insert DXF or Insert SVG the view is fitted to the drawing shown, and the display's curves are drawn as fine as the curves OK inserts. Research first? no.

PL24's finding (S150's call 3; p2c6 steps 10 and 19): in a new design's launch view a 60 mm drawing shows as a speck and a large one in part. Autodesk's page (SLD-INS-DXF) is silent on the view: U108 is amended, a Confirm row. The view is fitted once, when the drawing first shows, and again only when another file is chosen; Cancel puts the view back where it was; OK fits as it does today. PL25's finding (2026-11-12): the display is each curve's sampled polyline (`ARC_STEP` of pi/16, a circle of 32 sides whatever its size on screen), so a shown circle looks many-sided; it is drawn by the screen's scale or as the sketch's own curves are. Real-input tests on rendered pixels seen failing first (the drawing's box fills the view's middle; a shown circle's edge is round at a close zoom); the p2c6 and p2c6b views that show a display re-run, read and promoted once with the cause named.

- Session: after PL26, with F15, F20 and F21 (decision 283). Source: S150, U108; PL25's finding.
