# Glossary

**Who this is for:** anyone who meets a CAD or JJ CAD word in the KB, the code or a report and wants it in plain words.
**Read this when:** a term in another KB file is unclear, or before reading `STATUS.md` or a hands-on report for the first time.

Back to [INDEX.md](INDEX.md). Related: every other KB file; each term below points to the one that uses it most.

How this page is made: hand-written from the KB files and their sources (`CLAUDE.md`, `STATUS.md`, `docs/PHASE2-PLAN.md`, `docs/research/fusion-sketcher-reference.md`, the code), read at `main @ 55ad577` (2026-10-23). A definition says what the word means in JJ CAD; where Fusion uses the same word the same way, it says so. A term for something not built yet is marked **PLANNED**. In the "Used most in" column, "reference §n" is a section of `docs/research/fusion-sketcher-reference.md`, and "07" is the proven-solutions library ([07-tricky-code-solutions.md](07-tricky-code-solutions.md), with its parts A and B).

## A to C

| Term | Plain meaning | Used most in |
|---|---|---|
| `.jjcad` | JJ CAD's project file: a ZIP holding `manifest.json`, `history.json`, a BREP copy of each body and a thumbnail. The history inside is what counts; the BREP copies are a cache. | [01-architecture.md](01-architecture.md) §9 |
| Actions run | One run of the test suite on GitHub's Windows machine after a push (`.github/workflows/tests.yml`), numbered (run 216) and with a long ID (39965836015). Green means every test passed; red means at least one failed. It is the second check, after the local run. | [09-testing-and-verification.md](09-testing-and-verification.md) §8 |
| add-on | Fusion's and the roadmap's word for a plugin made by someone else. In JJ CAD every add-on is a plugin. | [04-plugin-api.md](04-plugin-api.md) |
| alias | A short word typed in the command line that runs a command (`L` for Line, `C` for Circle), in any case; registered with `register_command_alias` (API 1.9). | [02-ui-map.md](02-ui-map.md) §7.1 |
| API | Application programming interface: here the set of names a plugin may use, `jjcad.api` (plus `jjcad.api.ui` and `jjcad.api.sketch`), version 1.10.0. | [04-plugin-api.md](04-plugin-api.md) |
| B-rep | Boundary representation: a solid described by its skin of faces, the edges where faces meet and the vertices where edges meet. OCCT is JJ CAD's B-rep kernel. | [01-architecture.md](01-architecture.md), Background box |
| badge | A small pictogram drawn beside a sketch curve showing a constraint it carries (a tangent sign, an equals sign). A chain's own joints carry no badge (reference §14.9). Clicking a badge selects that constraint. | [02-ui-map.md](02-ui-map.md) §5.5 |
| body | A solid in the model, such as `Body1`, rebuilt by regeneration; it carries its stable face, edge and vertex names. | [01-architecture.md](01-architecture.md) §4 |
| Browser | The tree on the left (a dock) listing the document's bodies, sketches and origin planes; its right-click menu has Edit Sketch and Show Dimensions. A sketch row shows a padlock when the sketch is fully constrained. | [02-ui-map.md](02-ui-map.md) §4 |
| canvas | The 3D view in the middle of the window, where the model and sketches are drawn and picked; an OpenGL widget OCCT draws into. | [02-ui-map.md](02-ui-map.md) §5 |
| canvas-grab fault | An intermittent failure of three sketch UI tests whose screen grab did not match what was drawn, with no cause found yet; it is open under the stop rule, and every local full run uses the trace plugin to catch it. | [09-testing-and-verification.md](09-testing-and-verification.md) §3 |
| centerline | A sketch line type, drawn dashed like construction geometry, but unlike it a centerline does bound a profile; a dimension from a point to a centerline can show twice the distance (a diameter). | [03-command-reference-b.md](03-command-reference-b.md) §11 |
| chain | The run of joined segments the Line tool draws until Esc, Enter or a click on its start; each joint is a coincident constraint with no badge. | [03-command-reference-b.md](03-command-reference-b.md) §2 |
| coincident | The constraint that joins two points (point to point) or keeps a point on a curve (point on curve). | [03-command-reference-a.md](03-command-reference-a.md) §4.3 |
| command | Anything the user can run: a toolbar button, a key, a menu entry, a marking-menu wedge. Each has an ID (`sketch.line`), a label and a callback, registered by a plugin. | [03-command-reference-a.md](03-command-reference-a.md) |
| command dialog | A dialog tied to a command (Text, Edit Text, Keyboard shortcuts) shown in the Command panel on the right, with its OK and Cancel always in view. | [02-ui-map.md](02-ui-map.md) §6.1 |
| command line | The strip above the Timeline (View > Command line) where commands are run by typing an alias and points placed by typing coordinates (`0,0`, `@30,20`, `30<90`). A JJ CAD addition Fusion does not have. | [02-ui-map.md](02-ui-map.md) §7.1 |
| Command panel | The dock on the right that hosts command dialogs; its header reads "No active command" when none is open. | [02-ui-map.md](02-ui-map.md) §6.1 |
| command search (S) | The S key's search box: type part of a command's name, pick it from the list. Fusion's shortcuts toolbox. | [02-ui-map.md](02-ui-map.md) §9.2 |
| composite constraint | One stored constraint that stands for several solver equations: `polygon` (all vertices equally far from the centre, all sides equal) and `slot_arc` (a curved slot's shared half-width). | [01-architecture.md](01-architecture.md) §7 |
| Confirm row | A behaviour built to the reference's stated expectation that research could not settle, put to Dwayne at a hands-on check to confirm against Fusion; a NEEDS-HUMAN row in the report. He has no Fusion install, so each is accepted "as stated, not verified". | [08-fusion-parity.md](08-fusion-parity.md) |
| conflicting | A constraint or dimension that cannot hold together with the others; the solve fails and the culprits are drawn red and named in a plain-English message. See also over-constrained. | [03-command-reference-b.md](03-command-reference-b.md) §12 |
| constraint | A rule on sketch geometry the solver keeps true: horizontal, coincident, tangent, equal, parallel, perpendicular, fix, midpoint, concentric, collinear, curvature, symmetric. | [03-command-reference-a.md](03-command-reference-a.md) §4.3 |
| construction geometry | Sketch curves drawn dashed that help place other geometry but never bound a profile and never become part of a solid. The X key toggles a curve between normal and construction. | [03-command-reference-b.md](03-command-reference-b.md) §12 |
| context list | The list of commands under the marking menu's ring, filtered to what applies to the selection (the constraints valid for the picked items, Delete, Toggle Driven). | [02-ui-map.md](02-ui-map.md) §5.4 |
| contextual tab | A toolbar tab shown alone while a mode is active: the Sketch tab while a sketch is open, with Finish Sketch at its right end in the accent colour. | [02-ui-map.md](02-ui-map.md) §3 |
| control point | A point that pulls a B-spline towards it without lying on it. Exploded text's curves are control-point B-splines; the Control Point Spline tool is **PLANNED** (backlog P7). | [03-command-reference-b.md](03-command-reference-b.md) §9 |
| curvature comb | Spikes drawn along a spline showing how sharply it bends at each place (Toggle Curvature Display on its right-click). | [03-command-reference-b.md](03-command-reference-b.md) §9 |

## D to M

| Term | Plain meaning | Used most in |
|---|---|---|
| degenerate | A solved result that is not real geometry: a zero-length line, a zero-radius circle, a zero-sweep arc. The solver backend checks for it and nothing is written back. | [01-architecture.md](01-architecture.md) §7 |
| degrees of freedom (DOF) | How many independent ways the sketch's geometry can still move. A free line has 4 (two ends, each x and y); each constraint or dimension takes some away. The number shows at the right end of the status bar. | [02-ui-map.md](02-ui-map.md) §8 |
| departure | A place where JJ CAD differs from Fusion on purpose, numbered and reviewed by Dwayne (accepted, changed or withdrawn), listed in `docs/PHASE2-PLAN.md`. Allowed only for an addition he asked for, a later-phase feature or behaviour research cannot settle; never as a workaround. | [08-fusion-parity.md](08-fusion-parity.md) |
| dimension | A measured size on a sketch (a distance, an angle, a radius, a diameter) with a name such as `d1`. See driving and driven. | [03-command-reference-b.md](03-command-reference-b.md) §11 |
| display unit | The unit lengths are shown and typed in, mm or inches, a setting of each document. Everything is stored in millimetres whatever it says. | [01-architecture.md](01-architecture.md) §15 (rule 9) |
| dock | A panel with a title bar that can be dragged to another side, floated or hidden (the Browser, the Command panel, the Sketch Palette, Change Parameters, the command line, the Timeline). | [02-ui-map.md](02-ui-map.md) §0 |
| driven dimension | A dimension that only measures; the geometry sets it. Shown in parentheses, `(40)`. Made when a new dimension would over-constrain the sketch and the dialog's Create driven is chosen, or with Toggle Driven. | [03-command-reference-b.md](03-command-reference-b.md) §11 |
| driving dimension | A dimension that sets the geometry: change its value and the sketch moves. The default. | [03-command-reference-b.md](03-command-reference-b.md) §11 |
| entity | One piece of sketch geometry with an ID: a line `L1`, an arc `A1`, a circle `C1`, a point `P1`, an ellipse, a spline, a text. | [03-command-reference-a.md](03-command-reference-a.md) §4.5 |
| expression | A value written as a calculation over numbers, units and parameter names (`d9 / 2`, `width + 3 mm`), evaluated in dependency order. | [03-command-reference-a.md](03-command-reference-a.md) §4.6 |
| fail-first | The rule that a new test counts only once it has been seen failing, with the fix reverted or the feature stubbed out, and the commit message says so. | [09-testing-and-verification.md](09-testing-and-verification.md) §10 |
| feature | One step of a document's history (Box1, Fillet1, Sketch1) with its parameters. Features never hold geometry; regeneration builds it. | [01-architecture.md](01-architecture.md) §4 |
| Feature Options | The Sketch Palette's list of a running tool's variants (2-Point, 3-Point and Center Rectangle; the circle and arc variants) for switching mid-tool. | [02-ui-map.md](02-ui-map.md) §6.2 |
| Finish Sketch | The accent-coloured button at the right end of the Sketch tab that ends sketch editing and returns to the model. | [03-command-reference-b.md](03-command-reference-b.md) §1 |
| fit point | A point a Fit Point Spline passes through, set by a click; Insert Fit Point adds one. | [03-command-reference-b.md](03-command-reference-b.md) §9 |
| fix | A constraint that pins a point or a curve where it is (drawn green). | [03-command-reference-a.md](03-command-reference-a.md) §4.3 |
| free end | A curve's endpoint joined to nothing (in no point-to-point coincident); drawn as a hollow dot. | [02-ui-map.md](02-ui-map.md) §5.5 |
| fully constrained | A sketch with no degrees of freedom left: nothing can move. The status bar says so, the Browser shows a padlock, and its curves take the constrained colour instead of the under-constrained blue (reference §3). An empty sketch counts as fully constrained. | [02-ui-map.md](02-ui-map.md) §8 |
| fx: | The prefix on a dimension's label when its value comes from an expression rather than a typed number (`fx: 20`). | [03-command-reference-b.md](03-command-reference-b.md) §11 |
| golden | An approved reference output a test compares against, such as `tests/golden/viewer/reference_scene.png`; changed only on purpose, said in the commit. | [09-testing-and-verification.md](09-testing-and-verification.md) §2 |
| hands-on check | The last check of a chunk: first `tools/handson_check.py` performs the checklist with real mouse and keys and writes a report; then Dwayne runs the checklist himself. A chunk merges only after his check passes. | [09-testing-and-verification.md](09-testing-and-verification.md) §9 |
| history | The ordered list of a document's features; replaying it rebuilds the model. Shown on the Timeline. | [01-architecture.md](01-architecture.md) §4 |
| hollow dot | The small ring drawn at a free end, so an unjoined endpoint is easy to see; its display follows the palette's Show Points. Also called the free-end ring. | [02-ui-map.md](02-ui-map.md) §5.5 |
| inference set | The points and curves the cursor has rested on for a moment (the dwell, 400 ms) while a tool runs; their points give tracking lines and their lines parallel and perpendicular hints (reference §2.3). | [03-command-reference-a.md](03-command-reference-a.md) §4.2 |
| kernel (OCCT) | The geometry engine, Open CASCADE Technology, that builds and checks solids, reached through the `OCP` bindings and wrapped in `jjcad/kernel/`. | [01-architecture.md](01-architecture.md) §6 |
| lock (Tab) | In a value box, Tab after typing a value locks it (a padlock appears beside the box) and moves to the next box; the locked value holds while the cursor moves. Tab without typing only moves on (reference §14.4). | [02-ui-map.md](02-ui-map.md) §9.3 |
| marking menu | The right-click menu: eight commands in a ring (the wedges) with the context list under it, chosen by a click or a flick of the mouse. Its contents change inside a sketch and while a tool runs. | [02-ui-map.md](02-ui-map.md) §5.4 |
| migration | A function that turns a file written at an older schema version into the next version's form (`migrate_v4_to_v5`), run in order when the file is opened. | [01-architecture.md](01-architecture.md) §9 |
| minimized dock | A dock collapsed to its title bar, keeping its place in the column; the Sketch Palette minimizes this way (as Fusion's does) and stays minimized across a restart. | [02-ui-map.md](02-ui-map.md) §6.2 |
| model parameter | A parameter owned by a feature, chiefly a sketch dimension (`d1`, or the name it was renamed to); listed in Change Parameters under its sketch. | [03-command-reference-a.md](03-command-reference-a.md) §4.6 |

## N to S

| Term | Plain meaning | Used most in |
|---|---|---|
| navigation bar | The strip of view buttons at the bottom centre of the canvas: Orbit, Pan, Zoom, Fit, Home and Standard views. | [02-ui-map.md](02-ui-map.md) §5.3 |
| NEEDS-HUMAN | A hands-on report verdict: the script cannot decide the step from pixels and a person must look, as every Confirm row must. | [09-testing-and-verification.md](09-testing-and-verification.md) §9.1 |
| OCR | Optical character recognition: the hands-on script reads labels on screen with Windows' own OCR. It cannot read a 12 px dimension label of one or two digits ("60", "(4)"), which made three `p2c3` rows NEEDS-HUMAN (`docs/status/phase-2-chunk-3.md`, chunk 3). | [05-scripts-and-tools.md](05-scripts-and-tools.md) |
| origin (sketch origin) | The fixed point at (0, 0) of every sketch: never drawn, never moved; a click or a typed `0,0` on it joins the new point to it with a coincident (schema 5; departure 38 gives a curve's own end on it priority). | [03-command-reference-b.md](03-command-reference-b.md) §2 |
| over-constrained | A sketch given more rules than its geometry can satisfy. When a new dimension would do that, a dialog asks: Create driven makes it a driven dimension instead, Cancel makes nothing. | [03-command-reference-b.md](03-command-reference-b.md) §11 |
| owner | The plugin that registered something; unloading a plugin removes everything it owns. | [04-plugin-api.md](04-plugin-api.md) §3.2 |
| padlock | Two places: the Browser's icon on a fully constrained sketch, and the small lock beside a value box whose typed value is locked with Tab. | [02-ui-map.md](02-ui-map.md) §4, §9.3 |
| panel | A named group of buttons inside a toolbar tab (Create, Modify, Constraints), each button possibly with a dropdown. | [02-ui-map.md](02-ui-map.md) §3 |
| parity backlog | `docs/research/fusion-parity-backlog.md`: every Fusion behaviour not built yet, with the phase it belongs to (P rows for Phase 2, F for Phase 4, A for Phase 14). Nothing is dropped from it without Dwayne's decision. | [08-fusion-parity.md](08-fusion-parity.md) |
| plugin | A Python package that registers features, commands and UI through `jjcad.api`. The four built-in ones (`shell`, `viewer`, `solid`, `sketch`) are plugins too. | [04-plugin-api.md](04-plugin-api.md) |
| probe (hands-on) | A test-only hook in the app: with `JJCAD_HANDSON_RECTS` set it writes where its widgets are on screen, so the hands-on script knows where to click. Verdicts never come from it. | [09-testing-and-verification.md](09-testing-and-verification.md) §9 |
| profile | A closed area of a sketch (inside a circle, between lines that close a loop), shaded when Show Profile is on; the shape Extrude will take in Phase 4. | [03-command-reference-b.md](03-command-reference-b.md) |
| redundant | A constraint that adds nothing because the others already imply it (a second Equal on lines already equal). The solver reports it and the message names it. | [01-architecture.md](01-architecture.md) §7 |
| region | A piece of the window a plugin registers (the Browser, the canvas, the Timeline), placed in a slot. | [02-ui-map.md](02-ui-map.md) §0 |
| regeneration | Rebuilding the model by replaying the history from the top, after any change, undo or redo. | [01-architecture.md](01-architecture.md) §4 |
| registry | The table every plugin registers into (`jjcad/core/registry.py`): commands, toolbar tabs, panels, docks, sketch tools, snaps and the rest, each with its owner. | [04-plugin-api.md](04-plugin-api.md) §3.3 |
| Repeat Last | The marking menu's top wedge: runs again the last command the user ran from a button, key or menu (never a selection action such as Esc's Clear selection). | [03-command-reference-a.md](03-command-reference-a.md) §1 |
| schema version | The number in a `.jjcad` file's manifest saying which form its contents take (5 today). A newer file is refused; an older one is migrated. | [01-architecture.md](01-architecture.md) §9 |
| session | The editing state in the code: the open document, its undo list, the selection, the mode (modelling or sketch). Every command receives it. | [01-architecture.md](01-architecture.md) §10 |
| Sketch Palette | The dock on the right while a sketch is open: Options (Linetype, Look At and check boxes such as Sketch Grid, Snap to grid, Show Profile, Show Points, Show Dimensions) and Feature Options. It minimizes to its title bar rather than closing. | [02-ui-map.md](02-ui-map.md) §6.2 |
| slot | A place in the main window a region goes (`app_bar`, `toolbar`, `left_dock`, `center`, `right_dock`, `bottom_dock`, ...); nine in all. | [02-ui-map.md](02-ui-map.md) §0 |
| snap | The cursor jumping to something exact as it moves: an endpoint, a centre, a midpoint, a point on a curve (object snaps), a tracking line, or the grid. An object snap wins over tracking, tracking over the grid; Ctrl suppresses snapping. | [03-command-reference-a.md](03-command-reference-a.md) §4.2 |
| solver (PlaneGCS) | The code that moves sketch geometry until every constraint and dimension holds: FreeCAD's PlaneGCS through the `planegcs` wheel, behind JJ CAD's own backend layer. | [01-architecture.md](01-architecture.md) §7 |
| spike | A throwaway measurement script, run before a test limit is written or a design chosen, whose figures go in `STATUS.md` (`tools/spikes/`). | [05-scripts-and-tools.md](05-scripts-and-tools.md) |
| stable name | A persistent ID for a face, edge or vertex that survives regeneration: `F:Box1:top`, an edge named by its two faces, a sketch edge `E:Sketch1:L1`. Later features refer to these, never to OCCT's numbering. | [01-architecture.md](01-architecture.md) §5 |
| STEP | A standard file format for exchanging solids between CAD programs (`.step`, `.stp`). JJ CAD opens one for viewing only, read in a separate process. | [01-architecture.md](01-architecture.md) §12 |
| stop rule | `STATUS.md`'s rule for a test failure with no found cause: if it fails again it is a real fault, found at its root and fixed in its own commit, test first; a passing rerun is not evidence. | [09-testing-and-verification.md](09-testing-and-verification.md) §3 |
| stub | A temporary edit that puts the old behaviour back (marked `STUB`) so a new test can be seen failing; always restored, then `git grep -n STUB` is checked empty. | [09-testing-and-verification.md](09-testing-and-verification.md) §10 |

## T to Z

| Term | Plain meaning | Used most in |
|---|---|---|
| Timeline | The strip at the bottom showing the history as markers, one per feature; a sketch's marker opens it for editing. Rollback is **PLANNED: Phase 4**. | [02-ui-map.md](02-ui-map.md) §7.2 |
| tracking line | A dashed horizontal or vertical guide line from a point in the inference set; the cursor snaps along it. | [03-command-reference-a.md](03-command-reference-a.md) §4.2 |
| trace plugin | A pytest plugin (`tools/spikes/canvas_grab/trace_diag.py`) used on every local full run: it records what each test did and writes a log and two pictures only for a test that fails. | [09-testing-and-verification.md](09-testing-and-verification.md) §3 |
| typed point | A point placed by typing its coordinates in the command line while a sketch tool runs: `x,y` from the sketch origin, `@dx,dy` from the last point placed, `r<angle` from the origin, `@r<angle` from the last point. Exact: it joins only a point it lands on exactly, snaps to nothing else and adds no dimension. | [06-user-manual-b.md](06-user-manual-b.md) §10 |
| two-tier timing | A timing test with a loose limit on a software renderer (the runner) and a tight one on a real GPU (Dwayne's PC), or a limit measured against a baseline taken in the same run; the figure is printed every run. | [09-testing-and-verification.md](09-testing-and-verification.md) §7 |
| UNCONFIRMED register | Section 15 of the sketcher reference: rows U1 to U34, Fusion behaviours research could not settle. Each is built to its stated expectation and becomes a Confirm row. In the KB, UNCONFIRMED also labels any behaviour not checked against Fusion. | [08-fusion-parity.md](08-fusion-parity.md) |
| undo, redo | Ctrl+Z and Ctrl+Y. Every document change is one undoable command; inside a sketch, one completed action is one step. | [01-architecture.md](01-architecture.md) §8 |
| user parameter | A named value the user creates in Change Parameters (such as `width = 40 mm`) for expressions to use. | [03-command-reference-a.md](03-command-reference-a.md) §4.6 |
| value box | The small text box beside the cursor while a tool runs (Length, Angle, Diameter) or when a dimension is placed: type a number, Tab to lock it and move on, Enter to commit. A typed value becomes a driving dimension. | [02-ui-map.md](02-ui-map.md) §9.3 |
| ViewCube | The cube drawn at the top right of the canvas: click a face, edge or corner and the view turns to face it. | [02-ui-map.md](02-ui-map.md) §5.2 |
| wedge | One of the eight commands in the marking menu's ring, named by compass direction (N at the top, E at the right). | [02-ui-map.md](02-ui-map.md) §5.4 |
| workspace | A set of toolbar tabs for one kind of work, chosen from the drop-down at the left of the toolbar. Design is the one in use; the others are greyed until their phase (**PLANNED**). | [02-ui-map.md](02-ui-map.md) §2 |
| 1024 x 728 rule | UI tests must also pass in a window sized for the runner's small screen (`JJCAD_TEST_SCREEN=1024x728`), because the runner's canvas is smaller than Dwayne's 1366 x 768 screen. | [09-testing-and-verification.md](09-testing-and-verification.md) §6 |
