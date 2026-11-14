# Phase 2.5: the audit and the world-class check

What this is: parts (a) and (b) of item PLAN (`docs/specs/phase-2-5.md`), written by planning session PP1 on 2026-11-14 for the tree `phase-2-5 @ 90b150b` (the code is `main @ b1910ec`'s; the three commits since are docs). Part (a) says what the code holds today for every Phase 2.5 feature in ROADMAP.md and every backlog row placed in Phase 2.5. Part (b) compares the planned command layer with Fusion, SolidWorks and the other established platforms (decision 299) and says what is planned differently and why. The SPEC's items are built from both.

How it was made. Four read-only subagents measured the code and six read the vendors' documentation (decision 142; they ran on Opus 5.5, S2). Session PP1 read `jjcad/api/__init__.py`, `jjcad/core/session.py`, `jjcad/core/commands.py` (to line 230) and `jjcad/core/sketch/editor.py` (lines 64 to 288) itself, read every subagent's findings whole, and re-ran the headline counts itself (the box below). A figure the session did not re-run carries the subagent's evidence (a `file:line` or the script's output) and is marked **(subagent)** where it rests on a script's run; "not measured" and "not read" mean what they say.

Re-run by session PP1 on `90b150b`, headless, the built-in plug-ins loaded as `tools/kb_gen.py:223-229` loads them (`PluginManager(Registry()).discover_builtin()`), no callback run:

| Figure | Value |
|---|---|
| Registered commands; with a tooltip; with an `enabled` check; hidden; with a shortcut | 126; 96; 34; 26; 30 |
| Command dialogs; sketch tools; command-line aliases; feature types | 17; 48; 21; Box, Fillet, Sketch |
| Files outside `jjcad/kernel` that import OCP; import statements in them (an `ast` walk) | 18; 135 |
| `fileformat.SCHEMA_VERSION`; `jjcad.api.API_VERSION` | 10; 1.17.0 |
| Items started per session, chunk 6 and chunk 6b (`docs/progress/items.json`) | 42 items in 21 sessions (2.0); 67 items in 29 sessions (2.3) |
| Runs on `b1910ec` (`python tools/run_count.py`) | 819: 2787 passed (ui 735 in 1533.66 s, headless 2052 in 485.5 s); 820: 2787 passed (headless 2052 in 397.93 s, ui 735 in 1560.16 s) |

## Part (a): what the code holds today

ROADMAP's own figures are from 2026-11-04 to 2026-11-08; the column "ROADMAP said" holds them where they differ.

### a.1 The command layer (E1, the help records, E4, E5)

| Claim | Today | ROADMAP said | Evidence |
|---|---|---|---|
| A registered command is a button's action, not a typed operation: `CommandSpec` has 14 fields (id, label, callback, category, owner, icon, tooltip, shortcut, checked, enabled, hidden, repeatable, dynamic_label, within_command); no params schema, version, permission class or flag | as stated | the same | `jjcad/core/registry.py:23-78`; `jjcad/api/__init__.py:436-475` |
| Registered commands | 126 (sketch 86, viewer 20, shell 18, solid 2) | 93 | PP1's re-run |
| Commands with a tooltip | 96 (30 without) | 63 | PP1's re-run |
| Dialog commands | 17 | 14 | PP1's re-run; the ids in the subagent's census |
| Canvas-tool commands | 48 | 48 | PP1's re-run |
| `Session.run`'s callers, none through the availability check | 6: `ui/app.py:94`, `plugins/sketch/insert_tools.py:606`, `insert_svg_tools.py:621`, `plugins/shell/browser.py:198`, `browser.py:252`, `timeline.py:98`; one target (`sketch.edit`) has an `enabled` check and is truly bypassed | six | `jjcad/core/session.py:85-87` (subagent for the sites) |
| Six tools open their dialogs by `ui.open_command_dialog` directly, round `Session.invoke` | `mirror_tools.py:168`, `move_tools.py:83`, `offset_tools.py:60`, `pattern_tools.py:195`, `scale_tools.py:50`, `text_tools.py:112` | not named | (subagent) |
| Edits that start from no registered command | drags (`plugins/sketch/controller.py:280,283,299`), the dimension text's drag (`:307`), the dimension value box (`dimension_box.py:176-194`), the palette's Linetype and option boxes (`palette.py:224,231`), typed points on the command line (`plugins/shell/command_line.py:183`), the Parameters dialog's cells (10 pushes in `parameters_panel.py`) | not named | (subagent) |
| Saved sketch values changed outside undo | two places: `SketchEditor.set_option` (`core/sketch/editor.py:316-323`) and the Browser's Show Dimensions (`controller.py:548-549`), each with `mark_dirty` | not named | (subagent) |
| Places that push an undo step | 20 `session.push`, 2 `UndoStack.push` direct (`plugins/solid/__init__.py:13,19`: no dirty flag, no history event), 82 commit-like calls in 13 plug-in files | not named | (subagent) |
| Commands that run with no window as they stand | 12 of 126 by reading (10 model edits and `solid.box`, `solid.fillet`, whose callbacks take `(document, undo, ...)`); 84 need the window, the view or Qt; 29 touch only the view, layout or selection; 1 is Repeat Last | "the 14 dialog commands and the 48 canvas-tool commands" to be made headless | (subagent; no callback was run) |
| `enabled` never asks whether a window exists | 35 tool commands report available with no window and then raise "A sketch needs the 3D view" | not named | `controller.py:553-556` (subagent) |
| `solid.box` and `solid.fillet` are listed in the S search but their callbacks do not take a Session | by reading, picking either there ends in a "Command failed" box; not checked on screen | not named | `plugins/solid/__init__.py:11-19`; `session.py:106` (subagent) |
| An export of the registry, a batch mode, an argument parser | none: no `Registry.to_json`, no `--export-registry`; the flags are `--sample`, `--benchmark`, a file, `--step-worker` | "the registry exports as JSON" is planned | `jjcad/ui/app.py:70-73`; `jjcad/__main__.py:11-19` (subagent) |
| The command line takes | an alias, a point while a tool runs, or an empty Enter; a command id cannot be typed | not named | `jjcad/core/command_line.py:46-65` (subagent) |
| A permission class, a confirm before a destructive act | none; the one such confirm is the unsaved-changes box (`plugins/shell/file_commands.py:42-67`) | the same | the close-out plan's T2, unchanged since |
| Tooltips | Qt's own (`setToolTip`, 74 calls in 27 files); no status tip, no accessible description, no `QAction.hovered`; menu entries carry a tooltip but no menu calls `setToolTipsVisible`, so by reading they never show (not checked on screen); no Show-tooltips preference (the Preferences dialog holds one control, the default unit) | "63 of the 93 carry `tooltip`" | `jjcad/api/ui.py:66,94-98,132-135`; `core/preferences.py:31-41` (subagent) |

### a.2 Ids, transactions, errors, queries (E2, E3, E6, E7, P66)

| Claim | Today | Evidence |
|---|---|---|
| A sketch id is reused after an undo | draw L2, undo, and the next line is L2 again: the counters `next_ids` are saved in the sketch's params and an undo puts the whole params back. No test covers it | `core/sketch/model.py:528-532`; `editor.py:68-100` (subagent's run) |
| A sketch id is not reused after a delete; a d-number is not reused after an undo | held today | `tests/unit/sketch/test_model.py:14`; `core/document.py:190-201` |
| Body ids are renumbered at every regeneration (S49) | `RegenContext` starts its counter again each time (`core/document.py:59`, `:72-76`): remove Box1 and Box2's body becomes `Body1`; `still_there(['Body1','Body2'])` then keeps `Body1`, which now names the other body; a saved Fillet's `"body": "Body2"` fails with "No body 'Body2' exists" once Box1 is suppressed. No test covers it | (subagent's runs); S49 at `docs/status/phase-2-chunk-6b-decisions.md:313` |
| A feature's name comes back after a reload | the per-type counter is not saved: delete Box3, save, reopen, and the next box is Box3 again | `core/document.py:158-166`, `:295-301` (subagent's run) |
| A profile is selected by its place in a list | `profile:<i>`, the regions smallest first: not a stable id | `core/sketch/editor.py:409-411` |
| A typed handle, a lookup that answers "no longer exists" | none: ids are bare strings and a lookup raises `KeyError` | `core/naming.py:101-105`; `core/document.py:85-89` |
| Tests that hold id stability | names across a parameter change and undo (`tests/regen/test_box_fillet_naming.py:37,54,66`, `test_sketch_naming.py:20,52`), across save and reload (`tests/unit/test_fileformat.py:46`), d-numbers (`tests/unit/test_parameters.py:225`) | (subagent) |
| Undoable steps | 12 `Command` classes; each `do` all or nothing (decision 203; 16 tests in `tests/unit/test_rollback.py`); a sketch action is one `EditSketch` holding the whole params before and after | `core/commands.py`; `core/sketch/editor.py:64-100` |
| A group of steps as one undo step, a checkpoint, a nested transaction | none but `AddFeatures` | grep (subagent) |
| A preview | four mechanisms: the editor's five `*_preview` calls (a transform only, which can differ from the committed result: `editor.py:905-910`), each tool's overlay items, the working copy with `commit` or `revert`, and a provisional step with `Session.withdraw` (Insert DXF and SVG) | (subagent) |
| A record of commands with their arguments | none; the log is free text (`<LOCALAPPDATA>\JJCAD\logs\jjcad.log`) | `core/logging_setup.py:62-76` |
| Error classes; a code catalogue; a structured error | 18 exception classes; none; none | (subagent) |
| Distinct refusal sentences | about 303, a lower bound (literal messages counted by an `ast` walk) | (subagent's script) |
| OCCT's own text reaches the screen | `RegenError` copies the cause's text (`core/document.py:284-290`), which reaches the Parameters status bar (`core/commands.py:276`), the "Command failed" box (`jjcad/api/ui.py:55-57`) and nine status-bar sites; Export DXF and SVG show "OCCT could not write the curve as a spline: ..." | (subagent) |
| Code that matches on an error's text | two places: `core/commands.py:274`, `plugins/sketch/dimension_box.py:184` | (subagent) |
| Volume, area, centre of mass | `kernel/topo.py:74,80,86`; only tests call them; no Measure command; a bounding box only in the hands-on probe and the view fit | (subagent) |
| The state dump | `jjcad.state/1`; it holds no bodies and no element names | `core/state.py:14-32` |
| A diff of two dumps | none in `jjcad/`; the hands-on tool has one (`tools/handson/regions.py:171`) | (subagent) |
| A value set through the API (P66) | on an inch row `SetParameter(L, 50.8)` leaves `{'expr': '50.8 mm', 'unit': 'in'}`, not `2`; assigning `ModelParameter.value` changes nothing | `core/parameters.py:71-107`; `core/commands.py:227-234` (subagent's run) |

### a.3 Boundaries and infrastructure (the kernel boundary, E11, E12, E13, E16, P61, P63, the shards)

| Claim | Today | ROADMAP said | Evidence |
|---|---|---|---|
| Files outside `jjcad/kernel` importing OCP | the same 18; 135 import statements, 48 at module level and 87 inside functions; 134 at `38729a1`: the one new one is `from OCP.Bnd import Bnd_Box` at `ui/viewer/scene.py:68` | 18 files at `38729a1` | PP1's re-run; the per-file counts (subagent) |
| OCP types held in the model outside the kernel | `Body.shape` (`core/document.py:40-45`), `NameMap`'s OCCT map (`core/naming.py:65-71`), `SketchResult`'s shapes (`core/sketch/profiles.py:177-189`); the sketch model itself has none | not named | (subagent) |
| Import-linter | one contract (core, kernel and solver never import ui), kept: "Analyzed 143 files, 577 dependencies ... 1 kept, 0 broken"; nothing guards OCP outside the kernel; `gate.py full` does not run it, `gate.py quick` and the edit hook do | "no test enforces rule 1" (now held, B9) | `pyproject.toml:114-123`; `tools/static_checks.py:88-93` (subagent's run) |
| Work off the UI thread | the STEP read only: a subprocess (`python -m jjcad --step-worker`) watched by a thread; no progress figure ("one blocking OCCT call with no progress to watch", `core/importers.py:21-24`); Cancel kills the worker; a 30 minute limit; no general Job class | the same | `core/importers.py:50-205`; `kernel/step_worker.py:66-87` (subagent) |
| Work on the UI thread | the DXF and SVG reads, all 26 `.regenerate()` call sites, the sketch solve, the save | not named | (subagent) |
| The plug-in loader | checks the API major only; no manifest; no check of a third-party add-on's imports; a saved feature records no owner and no version | the same | `core/plugins.py:46-159`; `core/document.py:117-123` (subagent) |
| The built-in plug-ins' direct imports | sketch: 135 of `jjcad.core`, 12 of `jjcad.ui`, 5 of `jjcad.api`; shell: 22 of `jjcad.api`, 4 core, 2 ui; viewer: 5 api, 3 core, 2 ui, 5 OCP; solid: 2 api | "measured" is planned | (subagent's `ast` script) |
| The file format | a ZIP of `manifest.json`, `history.json`, `bodies/<id>.brep`, `thumbnail.png`; schema 10; nine migrations; an unknown feature type fails the whole open ("Unknown feature type 'X'; is the plugin that provides it loaded?", `core/registry.py:420-422`) | schema 8 when T3 was written | `core/fileformat.py` (subagent) |
| The per-body BREP in the file | written on save, never read by File > Open, which regenerates (`core/session.py:237`; `fileformat.py:303,319-327`) | "the file's per-body BREP cache" is where P61's base bodies are to go | (subagent) |
| An opened STEP model | view only; Save and Save As refused: "... was opened for viewing. Import it into a design (Phase 4) to save it." | the same | `plugins/shell/file_commands.py:181-188`; `core/session.py:264-265` |
| The unit of an opened file (P63) | always millimetres: STEP (the reader converts to mm and the file's own unit is not kept), DXF (`$INSUNITS` is read to scale the geometry, the design stays mm), SVG; the default-unit preference is not used | "makes a design in millimetres" | `kernel/step.py:80,92`; `core/sketch/dxf.py:53-70`; `core/session.py:251-261` (subagent) |
| Autosave, a recovery copy, a restore prompt | none; the profile folder is `%LOCALAPPDATA%\JJCAD` (`JJCAD_DATA_DIR` overrides); a crash report is written by Python's `sys.excepthook` only, so a native crash writes none | none | `core/logging_setup.py:25-116` (subagent) |
| Installed distributions with a GPL licence | MouseInfo 0.1.3 (GPLv3+) and PyMsgBox 2.0.1 (GPLv3+), both required by PyAutoGUI, the hands-on driver's library; neither is pinned or in `docs/kb/licences.md`; 33 installed distributions are unpinned and unlisted (vtk and matplotlib through cadquery-ocp among them); `mcp` and `pytest-split` are neither installed nor pinned | not named | (subagent's run over `importlib.metadata`, 76 distributions) |
| The hosted ui job | one job, 735 passed and 18 deselected on the runner; 28 min 09 s, 27 min 19 s and 33 min 26 s on runs 820, 819 and 816; its step limit 50 minutes; 753 UI tests and 2,052 headless collected here | 30 minutes then | `.github/workflows/tests.yml:105-179` (subagent's `gh run view --json jobs`) |
| What assumes one `ui` job | `tools/verify_report.py:60` (the pattern `N passed (headless A in X s, ui B in Y s)`, that order), `:368` (a skipped run is valid only if the skipped list is `["ui"]`), `:380-381`; `tests/unit/test_ci_ui_rule.py:17-28,131`; `tests/unit/test_run_count.py:27,34`; `tests/unit/test_verify_report.py:32,240,255`. `tools/run_count.py` is generic in the number of jobs | not named | (subagent) |
| A fault found on the way | `run_count.py` prints the jobs in log order, so runs 819 and 816 read "ui ..., headless ...", which `verify_report.py:60`'s pattern cannot match | not named | PP1's own `run_count.py` output for run 819, above |

### a.4 The sketch items (E9, E10, E14, E15)

| Claim | Today | Evidence |
|---|---|---|
| A redundant constraint | refused: "Already satisfied by the existing constraints, so nothing was added"; the DOF unchanged (4 to 4 on a free rectangle) | `core/sketch/editor.py:958,992-1000`; `tests/unit/sketch/test_constraints.py:187` (subagent's run) |
| A conflicting constraint | refused with the culprits named: "Equal cannot be added: it conflicts with d1 (40 mm) and d2 (25 mm)" | `editor.py:979-991`; `test_constraints.py:170` |
| A dimension that would over-constrain | created driven, with the question first in the window (`confirm_driven`) | `editor.py:1099-1165`; `tests/unit/sketch/test_dimensions.py:239` |
| A defect found: Perpendicular on a free rectangle's two horizontal sides | the first solve converges on lines 3.5e-4 mm long (above the 1e-7 collapse limit), the commit's second solve refuses, yet `add_constraint` returns True with nothing pushed, and the message is the collapse sentence, not "Perpendicular cannot be added" | `editor.py:1001-1004` (subagent's run) |
| A flip on a dimension edit | none found in five families (a line, a rectangle, a triangle through its collinear state and back, an arc's radius and sweep, an angle). A zero or negative distance is refused before the solve (`core/sketch/dimensions.py:249-267`), so ROADMAP's case E (40 to -40, 0, 0.001, 80) does not fail on today's app path; nothing in the solve path keeps orientation (the solve starts from the last positions). A wider hunt is in section a.6 | (subagent's runs) |
| The 10 x 10 pattern of a rectangle (792 copied points, under departure 43's cap of 800 at `core/sketch/pattern.py:39`) | solve and diagnosis 2,059 and 2,064 ms; the app's full solve 2.55 s; the probe runs 475 to 485 ms against its 50 ms budget (the budget is checked only between diagnoses); on a partly constrained seed all 396 copies are coloured free. A circle: 54 and 55 ms. The per-piece split does not help: a pattern is one piece | `solver/planegcs_backend.py:1855-1876`; `core/sketch/solve.py:94-146` (subagent's runs, twice each, on a PC shared with other agents: indicative) |
| One large free piece | 400 segments: 460 and 463 ms, 1,600 equations over 2,600 parameters; 2,000 segments: 8,000 equations by the same count, timing not measured (47 s in S115) | `tools/spikes/sketch_import_pieces.py` (subagent's runs) |
| What planegcs 0.9.6 lets a caller choose | the solve algorithm on `diagnose` and `solve` (BFGS, DogLeg, LevenbergMarquardt); no QR method, tolerance or debug setting | (subagent's `dir()`) |
| The SVG reader | the standard library's ElementTree on the whole file; no size limit; expat 2.7.1 refuses a billion-laughs file in about 50 ms, but an expansion under expat's 8 MiB threshold is accepted (a 374-byte file gives 200,000 lines in 0.44 to 0.49 s; a 404-byte file 800,000 lines in 1.86 s) | `core/sketch/svg.py:38,616-629` (subagent's runs) |
| `use` | a depth cap of 32 (`svg.py:92`), no cap on copies: a thousand-fold fan-out is read in 6 to 10 ms; a 1,173-byte file gives 65,536 lines in 0.57 s | (subagent's runs) |
| The Insert SVG preview's drag | no timing test; S138's figure is 71 ms a move for 2,000 Beziers | `docs/status/phase-2-chunk-6-decisions.md:436` |
| The imported arc's centre drift | the export writes six decimals in endpoint form and the reader rebuilds the centre from the ends: about R x 7e-7 / half-chord (S141) | `core/sketch/svg.py:333-358` |

### a.5 The backlog rows placed in Phase 2.5

| Row | What it asks | Today | Its item |
|---|---|---|---|
| P39 | the AutoConstrain seam: a registered command that applies a proposed constraint set as one transaction | no such command; no transaction | E5c (on E3a) |
| P57 | Fusion's tooltip stages and its Show-tooltips switch | Qt's tooltips, no switch | E17 |
| P61 | an opened STEP model saved as a design | view only | E19 |
| P63 | the unit of a design made by opening a file (decision 298) | always millimetres | E19 |
| P66 | a value set through the API written in the row's own unit (decision 274) | written in millimetres | E5a |

### a.6 The flip hunt (E10)

A second, wider hunt found flips on today's solve (subagent's runs, random seed 20261114; every edit through `SketchEditor.set_dimension_expression`, so a value the app refuses before the solve counts as refused). A flip is an accepted edit that changed a non-zero sign of the sketch's signature (the turn at each joint, an arc's turn and its centre's side, a point's or line's side of the line it is dimensioned from, a tangent circle's side, a point's side of a symmetry axis, a loop's signed area) although the same edit made in 16 steps kept every sign.

| Family | Edits | Flips | There-and-back edits that did not restore the start |
|---|---|---|---|
| A four-bar linkage, five shapes | 150 | 1 (the coupler cut from 28.28 to 0.01) | 1 |
| A fillet arc between two lines | 75 | 0 | 0 |
| A tangent line from a fixed point; a circle's centre across a line | 57 | 1 (the radius from 40 to 2) | 3 |
| A point to a line; parallel lines | 60 | 1 (a slanted parallel line, its length times ten) | 2 |
| Two tangent circles | 60 | 0 | 2 |
| A symmetric pair, an equal chain, a slot | 143 | 3 (a pair's length times 40 and times 10; a slot's length from 30 to 300) | 0 |
| Triangles by two sides and their angle, and by base and height | 71 | 0 | 0 |
| A zig-zag with angles near 180 degrees | 270 and 60 sequences | 0 | 0 |
| 500 random closed chains of three to six lines | 500 | 1 (a length times 0.143) | 2 |
| In all | 1,386 and 60 sequences | 7 | 7 |

Stepping the value removes all seven flips and four of the seven on the way back. Five recipes of under 25 lines each reproduce through the app's path; the plainest is a triangle with its base fixed and two side lengths dimensioned: one length taken from 14.88 to 72.70 keeps its signs, and taken back to 14.88 the triangle comes back mirrored with no message. They are E10's failing-first tests (the SPEC's E10 section). ROADMAP's case E does not fail today: a zero or negative distance is refused before the solve.

## Part (b): the world-class check

The yardstick is Fusion and SolidWorks, and beside them Inventor, AutoCAD, Onshape, NX, Solid Edge, Creo, Rhino and FreeCAD (decision 299). Every quote below was read on 2026-11-14 by a research subagent from the page named, through a fetch tool's extraction of the page (so a quote is the tool's reading of the page, not a byte-for-byte check, except SolidWorks' pages, whose text a script compared). **Not read:** CATIA's developer documentation and NX Open's reference (both behind a login; NX rests on a 2007 Siemens fact sheet and on search snippets, each marked), Autodesk's forums and most of autodesk.com (HTTP 403), wiki.freecad.org (read through FreeCAD's own copy on GitHub). SolidCraft is named only as where an idea came from.

URL prefixes: `FA/` = `https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/`; `SW/` = `https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.`; `SU/` = `https://help.solidworks.com/2024/english/SolidWorks/sldworks/`; `IV/` = `https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-API/files/`; `AC/` = `https://help.autodesk.com/cloudhelp/2025/ENU/`; `ON/` = `https://cad.onshape.com/FsDoc/`; `RH/` = `https://developer.rhino3d.com/api/rhinocommon/`; `MCP/` = `https://modelcontextprotocol.io/specification/2026-07-28/`.

### b.1 The registry: one typed command behind the window and the script

| Platform | What it does, in its vendor's words |
|---|---|
| Fusion | Two surfaces. A command definition "contains the information that defines the user-interface" (`FA/core_CommandDefinition.htm`); its `execute` "is the same as the user clicking a button" and its input argument "is ignored and exists for possible future use" (`FA/core_CommandDefinition_execute.htm`). Scripts use a second surface: "An input object can be thought of as the API equivalent of a command dialog" and "The Add method is the equivalent of clicking the “OK” button in the dialog" (`FA/BasicConcepts_UM.htm`) |
| SolidWorks | Two surfaces. `RunCommand` "Runs the specified SOLIDWORKS command" by an id and takes no inputs (`SW/ISldWorks~RunCommand.html`); scripts call positional methods (`FeatureExtrusion3` has 23 arguments) or the newer feature-data objects, of which "Not all feature types are supported" (`SW/IFeature~GetDefinition.html`) |
| Onshape | One definition. "Preconditions are also used to define feature dialogs." (`ON/top-level.html`); "Onshape creates the feature dialog by doing a static analysis (rather than an execution) of the feature declaration" (`ON/uispec.html`); a failed precondition: "an exception is raised and the subroutine call is aborted" |
| AutoCAD | One command, two ways in. "In many cases, you can enter a hyphen before the command to restrict the dialog box and display prompts to the command line instead." (`AC/AutoCAD-Core/files/GUID-A02E1B47-AED7-4308-A6A3-94368852C2D8.htm`); the engine with no window runs only those: "Any command that displays a dialog box or palette will not be available, you will need to use the equavilent command-line version of that command" (`AC/AutoCAD-Core-Console/files/AUTOCAD_CORE_CONSOLE.html`) |
| Rhino | One command, a mode flag: `RunCommand(RhinoDoc doc, RunMode mode)`; Interactive "Can use dialogs for input."; Scripted "All input must come from command line" (`RH/rhino.commands.runmode`) |
| Inventor | A command's change is a registered definition whose processor "is at the heart of Inventor's transaction and transcripting mechanism" and writes its arguments "for eventual replay, such as a transcript replay" (`IV/ChangeProcessor.htm`) |
| NX | "The Journal capability is a rapid automation tool that records, edits and replays interactive NX sessions." (Siemens' NX programming fact sheet, 2007); that each dialog and the API share one Builder object rests on search snippets only (page not opened) |
| FreeCAD | Parity one layer down: "every action you do, such as pressing a button, outputs a Python command" (FreeCAD's `Macros` page); the GUI commands themselves "are only available in GUI-mode" |
| Creo | "The feature element tree contains all the information required to define the feature." (Creo TOOLKIT user guide, `Feature_Creation.html`) |

**Planned, better than Fusion (decision 290).** One record per command holds its typed parameters and the one function that does the work; a canvas tool or a dialog only collects the parameters and then calls that function through the registry. The window therefore cannot do what the path with no window cannot, and the record of what the user did is a list of commands with their values that replays. Evidence that this is the better design: Fusion's own page says its commands take no inputs, so its scripts need a second, parallel surface (the same split SolidWorks has, with partial coverage, in its vendor's words); Onshape, AutoCAD, Rhino and Inventor each run one definition both ways, each in its vendor's words above. What it costs: the drawing logic of 48 canvas tools and 17 dialogs moves from mouse handlers into typed operations (section a.1): the phase's largest item, cut into six family steps.

**Where ROADMAP's E1 and E5 would have cost later, and the fix.**
- ROADMAP adds a schema to today's `CommandSpec` and asks the tools to take "keyword arguments". That leaves two code paths per tool (the handler's and the keyword one), which drift apart as 3D, CAM and the add-ons add tools. Planned: the handler calls the operation; there is one path.
- A command's metadata must say what it needs (a document, an open sketch, a view, the window), or the path with no window cannot know what to refuse: 35 tool commands report available today and then raise. AutoCAD's flags are the precedent: `Session` ("executed in the context of the application rather than the current document context"), `DocReadLock`, `NoUndoMarker` ("for commands that do not modify the database"), `Transparent` (`AC/OARX-DevGuide-Managed/files/GUID-F77E8FE0-8034-4704-93BD-F717608F8223.htm`).
- Values: Fusion takes a number as database units and a string as an expression ("if you create a value using the double value 2 and use it as input for a length, it will be interpreted as 2 cm", `FA/core_ValueInput.htm`; "The expression can also contain the units so "6.25 in" will always be evaluated as inches", `FA/fusion_Parameter_expression.htm`). JJ CAD's parameters take the same two forms, a number in its own database units (millimetres and degrees, architecture rule 9) or an expression string: equal to Fusion.
- The schema's keywords: a tool host may reject range keywords (Anthropic's strict mode does not support "Numerical constraints (such as `minimum`, `maximum`, `multipleOf`)", `https://platform.claude.com/docs/en/build-with-claude/structured-outputs`), so the registry's own validator holds the ranges (decision 188's own validator stands) and each parameter's description states its unit and range.

### b.2 Transactions, preview and the record of commands

| Platform | What it does, in its vendor's words |
|---|---|
| Fusion | The command is the only unit: "any creation or edits that are done within the execute event handler are automatically grouped into a single transaction"; "Without this, every API call that causes a change within Fusion will show up as a separate operation in the undo list." Preview: "all of those changes are captured within a single transaction"; "The next time the executePreview event is fired, Fusion automatically aborts the previous transaction" (`FA/Commands_UM.htm`). A failure: `executeFailed` is "to get or set that the execute operations failed and the commands transaction should be aborted" (`FA/core_CommandEventArgs_executeFailed.htm`). No call groups several API calls |
| SolidWorks | "place the SOLIDWORKS API calls between IModelDocExtension::StartRecordingUndoObject and IModelDocExtension::FinishRecordingUndoObject2"; a limit: "Only SOLIDWORKS operations that support Undo are undone." (`SW/IModelDocExtension~StartRecordingUndoObject.html`, `...~FinishRecordingUndoObject2.html`) |
| Inventor | A named outer transaction is one undo step; Abort "aborts this transaction" (`IV/Transaction.htm`); `SetCheckPoint` "Sets a bookmark in the current transaction in progress." and `GoToCheckPoint` "Aborts back up to the checkpoint specified." (`IV/TransactionManager.htm`) |
| AutoCAD | "If Commit is not called before Dispose is called, all changes made within the transaction are rolled back."; "If you abort the first transaction, the changes made by all three transactions are undone." (`AC/OARX-DevGuide-Managed/files/GUID-C3DE4301-EAC3-4745-A434-9F28EE87AB73.htm`, `GUID-8D8B9EE8-9D85-4C29-93A0-0BDC90F66EA7.htm`) |
| FreeCAD | One transaction is one undo step; "Abort an Undo/Redo transaction (rollback)" (`Document.pyi`) |
| Onshape | The record is the document: "A document is stored in Onshape as a collection of changes."; "Each individual change to the document creates a new document microversion." (`https://onshape-public.github.io/docs/api-intro/architecture/`); Compare reports each feature as the same, changed, added, removed or moved (`https://cad.onshape.com/help/Content/Document/compare.htm`) |
| Rhino | One command run is one undo record; no McNeel page read says what happens to changes when a command fails |

**ROADMAP's E3 came from SolidCraft's batch rule; it is kept on the platforms' evidence.** A group of commands as one undo step that leaves nothing behind when one fails is what Inventor, AutoCAD, SolidWorks and FreeCAD each do, in their vendors' words above; Fusion does the same for one command and offers no grouping to a script. Preview as "run it, show it, take it back" is Fusion's own model.

**Planned, better than Fusion (decision 290), two points.** (1) A script or an AI can group commands into one undo step and have a failure take everything back: Fusion's API cannot (its page: every changing call outside a command is its own undo entry), Inventor's, AutoCAD's and SolidWorks' can. (2) Every committed step is written to a record as its command, version, values, who asked and the ids it changed, and the record replays: Inventor's transcript and NX's journal are the evidence that the leaders keep one; Fusion documents none.

**Where ROADMAP's E3 would have cost later, and the fix.**
- A record that replays needs ids that come out the same on a replay; today a sketch id is reused after an undo and body ids renumber (a.2). E2 is therefore built before E3.
- Two edits change saved values outside undo today (a.1); a transaction cannot take them back. They become undoable steps in E5e.
- A file command (save, export) cannot be taken back, so it is refused inside a group with its code.
- The record lives in JJ CAD's own folder in the user profile, never beside or inside a design file (decision 197's rule for recovery copies, applied to it).
- Not built, as ROADMAP's D3 already says: Onshape's immutable history of every change. The record is this session's; the design's saved history stays the feature list.

### b.3 Stable ids as handles

| Platform | What a saved reference answers, in its vendor's words |
|---|---|
| Fusion | "the token string returned for a specific entity can be different over time"; `findEntityByToken` "Returns an array of entities associated with the provided token, or an empty array in the case where there are no matches"; for a split face "the first face being the most logical match" (`FA/fusion_BRepFace_entityToken.htm`, `FA/fusion_Design_findEntityByToken.htm`) |
| SolidWorks | A persistent reference is "consistent across rebuilds and SOLIDWORKS releases" (`SW/IModelDocExtension~GetPersistReference3.html`); a lookup returns the object and a status: Ok, Invalid, Suppressed, Deleted (`swPersistReferencedObjectStates_e`) |
| Inventor | `BindKeyToObject` "Returns a specific object, if there is a unique solution."; else "an ObjectCollection containing all the candidate matches", "The primary match is always the first member of this collection." (`IV/ReferenceKeyManager_BindKeyToObject.htm`) |
| AutoCAD | "Handles are persistent between AutoCAD sessions" (`AC/OARX-DevGuide-Managed/files/GUID-8D56532D-2B17-48D1-8C81-B4AD89603A1C.htm`) |
| Onshape | "Onshape does not expose a persistent ID for any of these entities."; ids are carried forward by a call that answers OK, SPLIT or FAILED_TO_RESOLVE (`https://onshape-public.github.io/docs/api-adv/associativity/`) |

**Planned.** ROADMAP's E2 answers "exact" or "no longer exists" and leaves the rest to Phase 4. That would cost Phase 4 an API break: every platform above answers with more than two cases. The lookup's answer is therefore typed now with the whole set the leaders use (exact; several, the best first; suppressed; gone; not a handle), and Phase 2.5 builds the cases that exist without 3D features (exact, suppressed, gone, not a handle); Phase 4 adds "several" with no change to the type. Equal to SolidWorks and Inventor; better than Fusion only in that the answer says why nothing was found (a status against an empty array), which is not claimed as a "better" point.

The faults of a.2 are E2's to fix first: an id never reused in a design's life (an undo included), body ids that stay with their feature, a feature name that does not come back after a reload, and a profile named by its boundary curves, which Phase 4's Extrude will need.

### b.4 Permission classes

| Platform | What it does, in its vendor's words |
|---|---|
| Fusion | Its add-in manifest declares nothing of the kind; its own MCP server: "Local-only. Runs on the same machine as Fusion — no remote connections or authentication required." and the only permission step named is the client's ("check Tool permissions") (`https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-FusionDesktopMcp/files/ADSKMCP_FusionDesktopMcp_autodesk_fusion_mcp_server_html.html` and `..._connecting_to_the_fusion_mcp_server_html.html`); the in-product Assistant "only makes changes when you ask it to or confirm its suggestions." (`https://help.autodesk.com/view/fusion360/ENU/?guid=AA_Capabilities`) |
| SolidWorks | An add-in is handed the whole application object; no permission model in the pages read |
| Onshape | Classes at the grant: Read, Write, and Delete apart from Write ("allow the application access to delete your documents and workspaces"), Share, Purchase (`https://cad.onshape.com/help/Content/Plans/my_account_developer.htm`) |
| PTC (Creo's roadmap) | "Every AI-driven change is made on behalf of the user and is reviewable." (`https://support.ptc.com/help/creo/creo_ai/usascii/ai_assistant/faq_versions_releases_roadmap.html`) |
| AutoCAD | Its MCP server is "Read-only, with write tools in Civil 3D" (`https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-AutoCADCivil3DMcp/files/ADSKMCP_AutoCADCivil3DMcp_autodesk_autocad_civil_3d_mcp_html.html`) |
| The MCP specification | A tool's hints are not protection: "clients MUST consider tool annotations to be untrusted unless they come from trusted servers" (`MCP/server/tools`) |

**Planned, better than Fusion (decision 290).** Every command carries one of five classes (read, edit, destructive, external, machine) and JJ CAD enforces them itself on every path: a destructive command asks in JJ CAD's own window, and a machine command is refused where no person is at the window. Evidence: Autodesk's pages document no class and no confirmation of the server's own; Onshape separates delete from write in its vendor's words; the MCP specification and OpenAI's guidance say the hints "do not replace server-side authorization, input validation, or confirmation for consequential actions" (`https://developers.openai.com/plugins/plan/tools`).

**What "destructive" means here** (ROADMAP does not say): a command whose effect Undo cannot bring back (closing or replacing a design with unsaved changes, writing over a file that exists, deleting a recovery copy). A sketch delete is `edit`: Undo brings it back. With E13's previous-file copy a Save over an existing file can be brought back from JJ CAD's folder, and it still asks on a path with no person.

### b.5 Error objects

| Platform | What an error carries, in its vendor's words |
|---|---|
| Fusion | `getLastError` "Returns the number of the specific error." with "A description of the last error in English."; ten generic codes (`FA/core_GenericErrors.htm`); a feature's health is a state and a message |
| SolidWorks | A code per operation family and per feature; some carry a hint in the code's own description: "This mate is over-defining the assembly; consider deleting some of the over-defining mates" (`swFeatureError_e`) |
| Onshape | A code, the parameters at fault and the entities at fault: "Throwing a regenError with faultyParameters will highlight them in red inside the feature dialog."; "The enum values correspond to messages which can be translated into multiple languages." (`ON/library.html`) |
| Creo | The remedy offered with the conflict: "Undo", "Delete", "Dim > Ref—Converts a conflicting dimension to a reference dimension." (`https://support.ptc.com/help/creo/creo_pma/r13/usascii/part_modeling/sketcher/About_Sketcher_Constraints.html`) |
| Inventor, FreeCAD | Messages with no codes (`IV/ErrorManager.htm`); "The reason for the failed execution." and "The object that caused the failed execution." (`DocumentObject.h`) |
| Autodesk's MCP servers | "a structured error response that includes an error code and a descriptive message" (`https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-CommonContent/files/ADSKMCP_CommonContent_handling_unexpected_results_html.html`) |

**Planned, better than Fusion (decision 290).** An error is one object: a code, the plain sentence (unchanged, invariant 4), the parameter and the ids at fault, and the commands that would fix it. Evidence: Onshape's error carries the code, the parameters and the entities in its vendor's words; Creo and SolidWorks offer the remedy with the fault; Fusion's API gives a number and English text. No platform read carries all four parts in one object, so "the fix as a command the caller can run" is claimed as JJ CAD's addition, not as a platform's.

### b.6 The query API

Fusion (`PhysicalProperties`: "The default value of 'LowCalculationAccuracy' returns results within a +/- 1% error margin."), SolidWorks (`IMassProperty2`; its body box "should not be used for comparison or calculation purposes"), Onshape (`evVolume`, `evArea`, `evBox3d`, `evApproximateCentroid`) each offer volume, area, a box and a centre of mass as read-only calls. ROADMAP's E7 is equal to them. One fix: the measure's answer states its accuracy and its box is exact to a stated tolerance, since both Fusion's and SolidWorks' pages warn that theirs is approximate; no "better" claim.

### b.7 The MCP add-on

| Platform | What its official server is, in its vendor's words |
|---|---|
| Fusion | Three servers. The desktop one "turns a running Fusion desktop session into an MCP endpoint" at `http://127.0.0.1:27182/mcp`, with no authentication; "Available tools are discovered by your MCP client at connection time". The cloud one's tools include `start_fusion` ("Boots a headless Fusion instance in the cloud") and `invoke_fusion` ("the tool that carries out modeling, CAM, document, and export operations"), with a script-running namespace `MCP.ExecuteTypeScript` (`https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-FusionComputeMcp/files/fusioncomputemcp_tools.html`) |
| AutoCAD | A discovery tool first: "Call this first, before querying, checking, or updating objects, to learn which fields are queryable and writable." (`https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-AutoCADCivil3DMcp/files/autocadcivil3dmcp_tools.html`) |
| Rhino | "The Rhino MCP Platform is a free MCP from McNeel"; it can "create geometry, run commands, write & edit scripts" (`https://mcneel.github.io/RhinoAI/`) |
| Onshape | An early-access server that writes custom-feature code, not a design's features (`https://www.onshape.com/en/features/featurescript-mcp`) |
| SolidWorks | None found on Dassault's pages; its assistants are inside the product |

**ROADMAP's E8 came from SolidCraft's shape; it is kept on Autodesk's evidence, with three changes.** A small fixed set of tools with one that lists the commands, one that describes a command and one that runs it is the shape of Autodesk's own servers (`invoke_fusion`; AutoCAD's "Call this first"). The changes:
1. The protocol moved. The current specification is 2026-07-28 and has no session handshake; the SDK is `mcp` 2.3.0 (MIT, released 2026-10-02; `FastMCP` renamed `MCPServer`), and it requires `jsonschema` (MIT), which decision 188 excludes. That is an open question for Dwayne (the plan's question 1). The server uses the SDK's low-level `Server`, which never applies a tool's schema to its arguments ("Your `input_schema` is _advertised_ to the client; it is never _applied_", `https://py.sdk.modelcontextprotocol.io/advanced/low-level-server/`), so E1's validator checks every call and a refusal goes back as a result with `isError` true, as the specification asks ("reported inside the result object, with `isError` set to true").
2. Every tool sets all four hints, because an unset one defaults to the unsafe reading (`destructiveHint` "Default: true", `readOnlyHint` "Default: false", `MCP/schema`), and destructive tools also carry the host's always-ask mark (`_meta["anthropic/requiresUserInteraction"]`, `https://code.claude.com/docs/en/mcp`). The classes are still enforced by JJ CAD (b.4).
3. With no window there is no one to ask. A destructive command on the stdio path is refused with its code unless the person who started the server allowed it at the start (a start option), and where the client supports it the server asks through the protocol's own question to the user.

**A Fusion capability not built, for the backlog (row P76).** Fusion's cloud server runs scripts (`MCP.ExecuteTypeScript`) and Rhino's writes them. JJ CAD's raw scripting stays off (decision 198); a sandboxed script tool is a new backlog row for the planner chat to place.

**Fusion's own desktop server is the live app over local HTTP.** ROADMAP places JJ CAD's live-app transport in Phase 3; Phase 2.5's stdio server on a design with no window is the part every later test stands on. No change.

### b.8 The help layer

| Platform | What it does, in its vendor's words |
|---|---|
| Fusion | "Gets or sets the tooltip string. This is always shown for commands."; with a description or a tool clip "the tooltip will progressively display more information as the user hovers the mouse over the control."; "The width of all tooltips is limited to 300 pixels." (`FA/core_CommandDefinition_tooltip.htm`); one switch: "Gets and sets if tooltips are shown." (`FA/core_GeneralPreferences.htm`). No delay is stated |
| Inventor | Two stages by name: `IsProgressive` "Gets and sets whether the second level content (ExpandedDescription and Image) is displayed after a delay."; Image and Video "The standard recommended size is 304 x 188 pixels." (`IV/ProgressiveToolTip.htm`); two switches, "Show Tooltips" and "Show second-level Tooltips", with "Seconds to delay"; F1 while the tooltip shows opens the command's help (`IV/ButtonDefinition.htm`) |
| AutoCAD | "Sets the delay time between the display of basic tooltips and extended tooltips." (`AC/AutoCAD-Core/files/GUID-F464608C-15BC-48E8-9484-D311053D9B73.htm`); no default stated |
| SolidWorks | "Show tooltips" with Large tooltips ("Displays a brief description with the tooltip. Some tooltips may include an image or short animation.") or Small ("Displays the tool name.") (`SU/HIDD_CUSTOMIZE_TOOLBARS.htm`); a command's status-bar hint is a separate string from its tooltip (`SW/ICommandGroup~AddCommandItem2.html`) |
| FreeCAD | A command declares `sToolTipText`, `sWhatsThis` and `sStatusTip` (`src/Gui/Command.h`) |

**Planned.** The two-stage card of decision 239 is equal to Fusion's progressive tooltip and to Inventor's and AutoCAD's two levels; the one-liner in the status bar is SolidWorks' hint string and FreeCAD's status tip. The card's width is Fusion's 300 pixels and its picture Inventor's 304 x 188. No Autodesk page states a delay, so decision 239's timers stand as a Confirm row. One switch, Fusion's (P57); Inventor's second switch is not built: Fusion has one. The help record's `synonyms` are a JJ CAD addition (labelled: an addition for the S search of Phase 3). No "better" claim. (amended by decision 302)

### b.9 ROADMAP's other designs that came from SolidCraft (decision 299, point 4)

| Item | The established platforms | Kept or changed |
|---|---|---|
| E9: a conflict named, a redundant one told apart | SolidWorks names them (SketchXpert: "The relations or dimensions that would be deleted appear under More Information/Options.", `SU/HIDD_DVE_SKETCH_XPERT.htm`); Creo highlights them ("any conflicting dimensions or constraints are highlighted and the Resolve Sketch dialog box opens"); FreeCAD lists them and "Clicking the underlined text will select them."; D-Cubed's solver, which Siemens licenses to CAD makers, gives a status for each dimension and constraint ("Feedback is always provided about the status of the sketch, including under-constrained or over-constrained geometry.", `https://www.siemens.com/en-us/products/plm-components/d-cubed/2d-dcm/`). Fusion: "Fusion does not allow over-constrained sketches." (the planner chat's reading of `SketchDimension.isDriving`); its words name no culprit | Kept: JJ CAD names the conflicting constraints today, equal to SolidWorks, Creo and FreeCAD and better than Fusion (decision 290; the planner chat's fact table). Planned on top: the redundant set named the same way, and the defect of a.4 fixed |
| E10: a dimension edit never flips the sketch | No vendor's public page describes it: SolidWorks makes a flip explicit ("This is helpful when you want to flip an entity's sense of direction.", by a negative value or Reverse Direction, `SU/t_zero_negative_dimensions.htm`); D-Cubed's public pages say only "Specify preferred solving outcomes, such as minimal movement of geometry."; its manual is for licensees. Autodesk: each flip logged as a bug and "no flipping" the goal (the planner chat's fact table, from an Autodesk University handout its research read) | Kept as the goal, on Autodesk's own statement of it; the design (hold the side; step from the old value; refuse where only the mirror solves) is JJ CAD's own, shown by its own measurements, since no platform publishes one. A Confirm row |
| E3's batch rule, E8's shape | b.2 and b.7 | Kept, on the platforms' evidence |

## What is claimed "better than Fusion (decision 290)", in one table

| Point | The evidence | Section |
|---|---|---|
| One typed command behind the window and the script | Fusion's `execute` ignores its inputs (Autodesk's page); Onshape, AutoCAD, Rhino and Inventor run one definition both ways (each vendor's page) | b.1 |
| A script groups commands into one undo step that fails whole | Fusion's API: each call its own undo entry (Autodesk's page); Inventor, AutoCAD, SolidWorks, FreeCAD group and roll back (each vendor's page) | b.2 |
| A record of commands that replays | Inventor's transcript, NX's journal (vendors' pages); none documented for Fusion | b.2 |
| Permission classes enforced by the program itself | Autodesk documents none for its server; Onshape's scopes; the MCP specification's and OpenAI's words | b.4 |
| An error names its code, what is at fault and the fix | Onshape (code, parameters, entities), Creo and SolidWorks (the remedy); Fusion: a number and text | b.5 |
| A conflict's constraints named (built today) | SolidWorks, Creo, FreeCAD name them; Fusion's words name none | b.9 |
