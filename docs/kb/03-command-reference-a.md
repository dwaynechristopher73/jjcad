# Command reference, part A: file, edit, view and solid commands; the sketch reference tables

**Who this is for:** anyone asking what a command does, where it is, what it takes and what proves it.
**Read this when:** you use, test, change or document a command that is not a sketch tool, or you need the tables of snaps, constraints, dimension types, entity types or expression functions.

Back to [INDEX.md](INDEX.md). Related: [03-command-reference-b.md](03-command-reference-b.md) (the sketch commands), [02-ui-map.md](02-ui-map.md) (where everything sits on screen), [08-fusion-parity.md](08-fusion-parity.md) (the Fusion side of every command).

## How to read an entry

A *command* is anything the user can run: a button, a menu entry, a key, a marking-menu wedge, a command-line alias or the S search all run a command registered by one of the six built-in plugins (`jjcad/plugins/shell`, `viewer`, `solid`, `sketch`) through the public API (`register_command`, `jjcad/api/__init__.py`). The generated entries below come from that registry (`tools/kb_gen.py`): each gives the command's category and owner, its callback with file and line, every place it is reached from, its flags (hidden from the search, not repeated by Repeat Last, when it is available, whether it is a toggle, whether its label changes), its tooltip, the sketch tool bound to it with its value boxes, its Fusion equivalent and the label. The hand-written notes before each block say what the command does and name the test or hands-on step that shows it; a hands-on report lives in `handson_out/<chunk>/REPORT.md` on Dwayne's PC only (not in git), cited by its run date.

Terms used here: a **value box** is the small text box beside the cursor that takes a typed length, angle or count while a tool runs; a **snap** is the marker that pulls a click onto an existing point, curve or alignment and writes the matching constraint; a **constraint** is a rule the solver keeps (two points joined, a line horizontal…), shown by a **badge** (a small pictogram beside the geometry); **degrees of freedom** (DOF) count the ways the geometry can still move; a **driving dimension** sets a size, a **driven** one (in parentheses) only reports it; `fx:` before a dimension's text means it comes from an expression or a parameter; the **padlock** marks a fully constrained sketch in the Browser and a locked typed value beside a value box.

Labels: **BUILT** when the command exists and its evidence is named; the Fusion side is **FUSION-REFERENCE §n** or **UNCONFIRMED** as the entry says; **PLANNED: Phase N** for the two commands with no on-screen control.

## 1. File and edit commands (the shell plugin)

What they do, with the evidence:

- **New, Open, Save, Save As** (`jjcad/plugins/shell/file_commands.py:70-241`): a `.jjcad` project is a ZIP holding `manifest.json` with the schema version, `history.json` with the feature list, the bodies' BREP cache and a thumbnail (`jjcad/core/fileformat.py`; `CLAUDE.md`, the stack table). Open also takes a STEP file, read and validated by a worker process on a background thread with a "Reading name…" status message and a Cancel button in the status bar; a STEP document is view-only and cannot be saved (`file_commands.py:1-8, 125-172`; `app_bar.py:55-62`). Since chunk 6b item F9 Create Sketch on a face of the opened model or on an origin plane makes the sketch and the model stays, through undo and redo: the model's bodies, which no feature makes, are what every regeneration starts from (`Document.base_bodies`, `jjcad/core/document.py`; `tests/unit/sketch/test_sketch_on_an_import.py:31`, `tests/ui/sketch/test_chunk6b_step_model.py:64, 81`; p2c6b step 18). Saving is still refused ("<name> was opened for viewing. Import it into a design (Phase 4) to save it."), so after such a sketch New, Open or closing goes on only by Don't Save (backlog P61, **PLANNED: Phase 2.5**). New, Open and closing the window ask about unsaved changes first (`confirm_close`, lines 42-67). Evidence: `tests/ui/test_save.py`, `tests/ui/test_unsaved.py`, `tests/ui/sketch/test_unsaved_sketch.py`, `tests/ui/test_step_open.py`, `tests/unit/test_fileformat.py`, `tests/unit/test_migrations.py`; `handson_out/p2c1/REPORT.md` step 9 and `handson_out/p2c4/REPORT.md` step 16 (local, 2026-10-17 and 2026-10-22). **BUILT**.
- **Open of a `.dxf` or an `.svg`** (chunk 6 items X4 and X7): Open's dialog lists DXF and SVG beside projects and STEP, the types the sketch plugin registers with `register_file_opener` (API 1.11; `open_filter`, `file_commands.py:75-80`), and such a file opens as a new, untitled document with Sketch1 on XY holding its curves, fixed; what it reads, the warnings and the evidence are in [03-command-reference-b.md](03-command-reference-b.md) section 14.5. **BUILT**.
- **Undo, Redo** (`file_commands.py:254-267`): every command goes through the undo stack (`jjcad/core/commands.py`, `UndoStack`; `CLAUDE.md` rule 8). Inside a sketch each committed action (a placed entity, a drag's release, a constraint, a dimension) is one `EditSketch` step (`jjcad/core/sketch/editor.py:1-11`); undoing past the sketch's own creation closes the sketch with a status message (`docs/status/phase-2-chunk-1.md`, chunk 1 decisions). With nothing to undo the key says "Nothing to undo" in the status bar (lines 262-267). Evidence: `tests/unit/test_undo.py`, `tests/ui/sketch/test_sketch_chunk1.py`; p2c1 step 6, p2c2 step 3, chunk5 step 11 (local, 2026-10-17 and 2026-10-18). **BUILT**.
- **Repeat Last** (`file_commands.py:272-293`): runs the last repeatable command invoked from the UI again; its label reads "Repeat <command>" ("Repeat Fit", "Repeat Line", "Repeat Create Sketch"); Undo, Redo, Esc's Clear selection and Repeat Last itself are never repeated (`repeatable=False`; session 4f fix 4). Only commands invoked from the UI count, not `session.run` from code (`docs/status/phase-1.md`, Phase 1 known issues). Evidence: `tests/ui/test_marking_menu.py`; chunk5 step 3, p2c1 step 7. **BUILT**.
- **Delete** (`file_commands.py:296-320`): inside a sketch, deletes the selected sketch entities with their constraints and dimensions, a selected badge (the constraint) or a selected dimension; a bare endpoint or centre cannot go on its own ("A line's end or a circle's centre cannot be deleted on its own; delete the line or circle"); outside a sketch it is greyed with "Delete comes with the sketch tools (Phase 2) and bodies (Phase 4)". Evidence: p2c1 step 10, p2c4 step 8 (the polygon badge deleted); chunk5 step 11. **BUILT** inside a sketch; **PLANNED: Phase 4** for bodies.
- **The View menu** (`jjcad/plugins/shell/layout_commands.py`): Browser, Command panel, Command line and Frame rate are toggles with a tick, Sketch Palette (from the sketch plugin) expands or minimizes the palette inside a sketch, Reset layout restores the default layout. Evidence: `tests/ui/test_layout.py`, `tests/ui/test_menu_ticks.py`, `tests/ui/sketch/test_sketch_chunk4_command_line.py`; p2c4 steps 14 and 16. **BUILT**.
- **Keyboard shortcuts** (Ctrl+/): the shortcut list as a command dialog (`jjcad/plugins/shell/shortcut_list.py`); **Command search** (S): the search box over the canvas (`jjcad/ui/command_search.py`). Evidence: `tests/ui/test_shortcuts.py`, `tests/ui/test_command_search.py`; chunk5 steps 7 and 8. **BUILT**.
- **Change Active Units** (`document.units`, `jjcad/plugins/shell/document_settings.py`; chunk 6 item X2, backlog P23 built): reached from the ruler button the Browser's Units row shows while the pointer is over it ([02-ui-map.md](02-ui-map.md) section 4) and from the S search by name. The dialog's Unit Type lists Fusion's five in Fusion's order, Centimeter, Millimeter, Meter, Inch and Foot (chunk 6b item N26), the document's unit selected; under it Set as Default is greyed and empty while the chosen unit is the one new designs start in already, and live once another is chosen: ticked, OK also makes that unit the default for new designs (the preference `default_design_unit`, which Ctrl+N and the launch's empty design read); OK pushes one undoable `SetDocumentUnit` ("Change Active Units to in", `jjcad/core/commands.py:539`), saved with the document. It changes what every length is shown and typed in (the value boxes, the dimensions, the Parameters table, the Insert dialogs' distances) and the default unit of Export DXF and of a DXF that names none; it moves no geometry, since every expression that reads a plain number in the old unit has that unit written after it first (section 4.6; S118 to S120 in `docs/status/phase-2-chunk-6-decisions.md`). Cancel or Esc change nothing. Evidence: `tests/unit/sketch/test_document_unit.py` (the pinning, the numbers the app writes in an inch document, undo and redo, the unit saved with the document), `tests/ui/sketch/test_document_units.py::test_change_active_units_from_the_browser_shows_lengths_in_inches_and_ctrl_z_puts_millimetres_back` (the button seen only after the hover, "Units: in" and the dimension's label judged on the screen's pixels, Ctrl+Z back to millimetres), `tests/ui/sketch/test_document_units.py::test_centimetres_with_set_as_default_show_lengths_in_cm_and_a_new_design_starts_in_cm`, `tests/unit/test_unit_types.py` (the three units, the default a new design starts in), `tests/ui/test_relaunch.py::test_the_launchs_empty_design_starts_in_the_default_unit`; p2c6b step 29. **BUILT**; Fusion's way is Autodesk's support article "How to change units in Fusion" (**UNCONFIRMED**, outside the sketcher reference); its Centimeter, Meter and Foot, Set as Default and the Preferences default are built since chunk 6b item N26 (backlog P33 **BUILT**; file schema 10 for the three units, API 1.15); what Autodesk's words do not say (when the box is greyed, the decimals each unit shows: mm 3, cm 4, m 6, in 4, ft 5) is Confirm row U104, **UNCONFIRMED**; a design made by opening a DXF, SVG or STEP file starts in millimetres whatever the default (backlog P63, **PLANNED: Phase 2.5**).
- **Preferences** (`app.preferences`, `jjcad/plugins/shell/preferences_dialog.py`; chunk 6b item N26, decision 270): from the profile button at the app bar's right end, whose menu holds Preferences alone ([02-ui-map.md](02-ui-map.md) section 1). The dialog opens in the Command panel on its one page, Default Units: Design, whose list "Default units for a new design" holds Change Active Units' five unit types. Apply writes the unit new designs start in and leaves the dialog open, OK writes it and closes, Cancel and Esc close and keep what was last applied; the open design keeps its unit. A preferences file that cannot be written is said on the status bar ("The preferences were not saved: ...") and OK then keeps the dialog. Evidence: `tests/ui/sketch/test_preferences.py:37, 67, 108`, `tests/unit/test_api_1_15.py`; p2c6b step 29. **BUILT**; Fusion's way is Autodesk's support article "How to change units in Autodesk Fusion" (**UNCONFIRMED**, outside the sketcher reference): Fusion's Preferences is a window of its own with a page list, and its profile menu holds account entries JJ CAD has none of, the labelled difference decision 270 names; what the article does not say is Confirm row U104; Fusion's other Preferences pages are backlog A1.
- **Export DXF and Export SVG** sit on the File panel and **Insert DXF and Insert SVG** on the Insert panels, but they are the sketch plugin's commands: [03-command-reference-b.md](03-command-reference-b.md) section 14.

<!-- kb:generated start:commands/shell -->
#### Preferences (`app.preferences`)

- Category Profile; owner `shell`; callback `preferences` (`jjcad/plugins/shell/preferences_dialog.py:38`).
- Reached from: App bar (right) > Profile: the Profile button's menu; a command dialog in the Command panel (right dock).
- Not repeated by Repeat Last.
- Tooltip: The unit new designs start in (Default Units > Design)
- Fusion equivalent: Preferences from the profile's drop-down: Default Units > Design, 'Default units for a new design', Apply, OK (Autodesk support, 'How to change units in Autodesk Fusion'; outside the sketcher reference; chunk 6b N26, decision 270, S136); Fusion's other pages are backlog A1
- Label: **UNCONFIRMED**

#### Set Preferences (`app.preferences.set`)

- Category Profile; owner `shell`; callback `_set_preferences` (`jjcad/plugins/shell/__init__.py:27`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Set one or more of JJ CAD's preferences by name
- Fusion equivalent: none: what Fusion's Preferences dialog, the Sketch Palette's preferences and Grid Settings save, as one typed command (Phase 2.5 item E5e)
- Label: **BUILT (JJ CAD addition, the typed form)**

#### Profile (`app.profile_menu`)

- Category Profile; owner `shell`; callback `profile_menu` (`jjcad/plugins/shell/preferences_dialog.py:34`).
- Reached from: App bar (right) > Profile: the menu button (opens its menu only).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Preferences
- Fusion equivalent: the profile at the upper right corner, whose drop-down holds Preferences (Autodesk support, 'How to change units in Autodesk Fusion'; outside the sketcher reference; chunk 6b N26, decision 270); JJ CAD's menu has no account entries (scope S3)
- Label: **UNCONFIRMED**

#### Change Active Units (`document.units`)

- Category Document; owner `shell`; callback `change_units` (`jjcad/plugins/shell/document_settings.py:26`).
- Reached from: a command dialog in the Command panel (right dock).
- Not repeated by Repeat Last.
- Tooltip: The unit every length in this design is shown in (Document Settings > Units)
- Fusion equivalent: Change Active Units: hover Units under the Browser's Document Settings, its icon opens the dialog's Unit Type (Autodesk support, 'How to change units in Fusion'; outside the sketcher reference; chunk 6 X2, S118)
- Label: **UNCONFIRMED**

#### Delete (`edit.delete`)

- Category Edit; owner `shell`; callback `delete` (`jjcad/plugins/shell/file_commands.py:481`).
- Reached from: key Del; marking menu S (bottom) wedge, outside a sketch; marking menu context list, a sketch open, no tool running; marking menu context list, a sketch tool running.
- Not repeated by Repeat Last; available when `can_delete_given` says so.
- Tooltip: Delete the selection
- Fusion equivalent: Delete: the Del key and the context list; Fusion's S wedge outside a sketch is Sketch (§6.8, §11, §12; plan 1.2 keeps Delete on S)
- Label: **FUSION-REFERENCE §11, §12**

#### Redo (`edit.redo`)

- Category Edit; owner `shell`; callback `redo` (`jjcad/plugins/shell/file_commands.py:411`).
- Reached from: App bar > Edit: a button; key Ctrl+Y; marking menu E (right) wedge, a sketch open, no tool running; marking menu E (right) wedge, outside a sketch.
- Not repeated by Repeat Last; available when `can_redo` says so.
- Fusion equivalent: Redo, Ctrl+Y; the E wedge (§11, §12)
- Label: **FUSION-REFERENCE §11, §12**

#### Repeat Last (`edit.repeat`)

- Category Edit; owner `shell`; callback `repeat_last` (`jjcad/plugins/shell/file_commands.py:454`).
- Reached from: marking menu N (top) wedge, a sketch open, no tool running; marking menu N (top) wedge, a sketch tool running; marking menu N (top) wedge, outside a sketch.
- Not repeated by Repeat Last; available when `can_repeat` says so; label changes with the state (`repeat_label`).
- Tooltip: Run the last command again
- Fusion equivalent: Repeat <last command> at the N wedge (§12)
- Label: **FUSION-REFERENCE §12**

#### Undo (`edit.undo`)

- Category Edit; owner `shell`; callback `undo` (`jjcad/plugins/shell/file_commands.py:406`).
- Reached from: App bar > Edit: a button; key Ctrl+Z; marking menu W (left) wedge, a sketch open, no tool running; marking menu W (left) wedge, outside a sketch.
- Not repeated by Repeat Last; available when `can_undo` says so.
- Fusion equivalent: Undo, Ctrl+Z; the W wedge of the marking menu (§11, §12)
- Label: **FUSION-REFERENCE §11, §12**

#### New (`file.new`)

- Category File; owner `shell`; callback `new_document` (`jjcad/plugins/shell/file_commands.py:78`).
- Reached from: App bar > File: a button; key Ctrl+N.
- Fusion equivalent: File > New Design, Ctrl+N (outside the sketcher reference)
- Label: **UNCONFIRMED**

#### Open (`file.open`)

- Category File; owner `shell`; callback `open_document` (`jjcad/plugins/shell/file_commands.py:131`).
- Reached from: App bar > File: a button; key Ctrl+O.
- Fusion equivalent: File > Open, Ctrl+O (outside the sketcher reference)
- Label: **UNCONFIRMED**

#### Recover Documents (`file.recover`)

- Category File; owner `shell`; callback `recover_documents` (`jjcad/plugins/shell/recover_documents.py:87`).
- Reached from: App bar > File: the Save button's menu; a command dialog in the Command panel (right dock).
- Not repeated by Repeat Last.
- Tooltip: Open or delete the recovery copies of designs whose last changes were not saved
- Fusion equivalent: File > Recover Documents (ASM-RECOVER-DESIGN.htm: Open, Delete); in JJ CAD under the arrow beside Save, its app bar having no File menu, and offered at a launch that finds a copy (Confirm row U122)
- Label: **BUILT**

#### Save (`file.save`)

- Category File; owner `shell`; callback `save_document` (`jjcad/plugins/shell/file_commands.py:369`).
- Reached from: App bar > File: a button; App bar > File: the Save button's menu; key Ctrl+S.
- Fusion equivalent: Save, Ctrl+S (outside the sketcher reference)
- Label: **UNCONFIRMED**

#### Save As (`file.save_as`)

- Category File; owner `shell`; callback `save_document_as` (`jjcad/plugins/shell/file_commands.py:381`).
- Reached from: App bar > File: the Save button's menu; key Ctrl+Shift+S.
- Fusion equivalent: Save As under the Save button's arrow, as in Fusion (`jjcad/plugins/shell/__init__.py`, the Save dropdown comment)
- Label: **UNCONFIRMED**

#### Command search (`help.search`)

- Category Help; owner `shell`; callback `show_search` (`jjcad/plugins/shell/file_commands.py:542`).
- Reached from: key S.
- Not repeated by Repeat Last.
- Tooltip: Find and run a command by typing its name
- Fusion equivalent: S: the command search, Fusion's shortcuts toolbox (§11)
- Label: **FUSION-REFERENCE §11**

#### Keyboard shortcuts (`help.shortcuts`)

- Category Help; owner `shell`; callback `show_shortcuts` (`jjcad/plugins/shell/file_commands.py:396`).
- Reached from: App bar (right) > Help: a button; a command dialog in the Command panel (right dock); key Ctrl+/.
- Tooltip: List every keyboard shortcut
- Fusion equivalent: Unknown: check docs/research/fusion-sketcher-reference.md (Fusion lists keys under Preferences; no list dialog in it)
- Label: **UNCONFIRMED**

#### Cancel Job (`jobs.cancel`)

- Category File; owner `shell`; callback `jobs_cancel` (`jjcad/plugins/shell/file_commands.py:268`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: none: stops a running job (Phase 2.5 item E11); in the window, the status bar's Cancel beside the progress (Confirm row U125)
- Label: **BUILT (JJ CAD addition)**

#### Running Jobs (`jobs.list`)

- Category File; owner `shell`; callback `jobs_list` (`jjcad/plugins/shell/file_commands.py:264`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: none: the jobs running in worker processes with their progress (Phase 2.5 item E11); Fusion's own display of an import's progress was not read (Confirm row U125)
- Label: **BUILT (JJ CAD addition)**

#### Delete Recovery Copy (`recovery.delete`)

- Category File; owner `shell`; callback `delete_copy` (`jjcad/plugins/shell/recover_documents.py:83`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: Recover Documents > Delete; it asks first (Confirm row U126)
- Label: **BUILT**

#### List Recovery Copies (`recovery.list`)

- Category File; owner `shell`; callback `list_copies` (`jjcad/plugins/shell/recover_documents.py:75`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: none: the recovery copies as data (Phase 2.5 item E13); in the window, Recover Documents
- Label: **BUILT (JJ CAD addition)**

#### Open Recovery Copy (`recovery.open`)

- Category File; owner `shell`; callback `open_copy` (`jjcad/plugins/shell/recover_documents.py:79`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Fusion equivalent: Recover Documents > Open
- Label: **BUILT**

#### Command line (`view.command_line`)

- Category View; owner `shell`; callback `toggle_command_line` (`jjcad/plugins/shell/layout_commands.py:39`).
- Reached from: App bar (right) > View: the View button's menu.
- A toggle; its tick reads `command_line_visible`.
- Tooltip: Show or hide the command line: type L, C, REC... and points as x,y  @dx,dy  @r<angle
- Fusion equivalent: none: a JJ CAD addition, Fusion has only the S search (§16; plan departure 1)
- Label: **BUILT (JJ CAD addition)**

#### View (`view.layout_menu`)

- Category View; owner `shell`; callback `view_menu` (`jjcad/plugins/shell/layout_commands.py:17`).
- Reached from: App bar (right) > View: the menu button (opens its menu only).
- Hidden from the command search (lends its label to a menu entry); not repeated by Repeat Last.
- Tooltip: Show or hide panels, reset the layout
- Fusion equivalent: Unknown: check docs/research/fusion-sketcher-reference.md (Fusion's panel show/hide is outside it)
- Label: **UNCONFIRMED**

#### Reset layout (`view.reset_layout`)

- Category View; owner `shell`; callback `reset_layout` (`jjcad/plugins/shell/layout_commands.py:57`).
- Reached from: App bar (right) > View: the View button's menu.
- Tooltip: Put every panel and the window back where they start
- Fusion equivalent: Reset to Default Layout, which also brings a minimized Sketch Palette back (the departure 36 note in docs/PHASE2-PLAN.md, from an Autodesk staff forum answer); the rest of Fusion's layout handling is outside the reference
- Label: **UNCONFIRMED**

#### Browser (`view.show_browser`)

- Category View; owner `shell`; callback `toggle_browser` (`jjcad/plugins/shell/layout_commands.py:21`).
- Reached from: App bar (right) > View: the View button's menu.
- A toggle; its tick reads `browser_visible`.
- Tooltip: Show or hide the Browser
- Fusion equivalent: Unknown: check docs/research/fusion-sketcher-reference.md (Fusion's Browser show/hide is outside it)
- Label: **UNCONFIRMED**

#### Command panel (`view.show_command_panel`)

- Category View; owner `shell`; callback `toggle_command_panel` (`jjcad/plugins/shell/layout_commands.py:30`).
- Reached from: App bar (right) > View: the View button's menu.
- A toggle; its tick reads `command_panel_visible`.
- Tooltip: Show or hide the Command panel
- Fusion equivalent: Unknown: check docs/research/fusion-sketcher-reference.md (Fusion's dialog panel has no show/hide in it)
- Label: **UNCONFIRMED**
<!-- kb:generated end:commands/shell -->

## 2. View commands (the viewer plugin)

What they do, with the evidence (`jjcad/plugins/viewer/__init__.py`):

- **Fit, Home, Orbit, Pan, Zoom, the standard views** (lines 51-56, 181-209): Fit frames the model, leaving the sketch grid out of the framing so that inside a sketch it reaches the sketch's geometry (chunk 6 item X4, S123 (5): the grid, sized from the view's own scale, had kept the view as it was; `Scene.fit`, `jjcad/ui/viewer/scene.py:1141-1168`; `tests/ui/sketch/test_insert_svg.py::test_ok_fits_the_view_to_geometry_placed_out_of_sight`), Home is the isometric home view (with nothing to frame, in an empty design or one that holds a single point, the default home view: the view the app launches with, the same at every press; a new design opens on it too, never on the last design's camera, and Fit with nothing to frame leaves the view; chunk 6b items F12 and N24, decision 249; `Scene.default_home`, `jjcad/ui/viewer/scene.py:1207`; backlog P28 **BUILT**, Confirm row U95 **UNCONFIRMED**; `tests/ui/sketch/test_chunk6b_empty_home.py:115, 125, 134, 156`; p2c6b step 19), Orbit/Pan/Zoom arm a mode the left button then performs (the navigation bar's buttons show it checked), the seven standard views turn the camera. Evidence: `tests/ui/test_viewer.py`; chunk5 steps 3, 5, 7 (local, 2026-10-17). **BUILT**.
- **Clear selection** (Esc, lines 59-81): disarms a navigation mode first; then, with no sketch tool running, cancels an open command's dialog as its Cancel (Change Active Units, Export DXF and SVG, Insert DXF; chunk 6 item X17, S173: the window's Esc shortcut takes the key before any dialog sees it; the command line's Esc does the same, S176); then asks the canvas interaction (inside a sketch: ends the running tool with its dialog, cancels a plane pick, clears the sketch selection, never leaves the sketch); otherwise clears the 3D selection. Evidence: `tests/ui/sketch/test_sketch_chunk1.py`, `tests/ui/test_selection.py`, `tests/ui/sketch/test_document_units.py` and `tests/ui/sketch/test_export_dxf.py` (Esc wherever the keyboard is); p2c1 step 2, p2c2 step 1. **BUILT**.
- **Look At** (lines 104-135): needs exactly one flat face selected ("Look At needs one flat face selected" otherwise); turns the view square on to it, centred, at the same zoom, with "Looking at the selected face" in the status bar. Evidence: chunk5 steps 2 and 4 (step 4's "same zoom" was confirmed by Dwayne by hand, `STATUS.md`). **BUILT**.
- **Isolate / Unisolate** (lines 138-166): hides every body but the selected ones; a view state, not saved in the file, dropped when another document opens; needs two bodies and a selection, else the reason is shown. Evidence: `tests/ui/test_selection.py`; chunk5 step 12 with `tests/data/two_boxes.step`. **BUILT**.
- **Benchmark, Frame rate** (lines 169-178): the one-million-triangle mesh with the frame-rate readout (`python -m jjcad --benchmark`), and the readout's toggle. Evidence: `tests/ui/test_benchmark.py` (two-tier timing limits: a loose limit on a software renderer, the tight one on a GPU); the figures in `docs/status/phase-1.md`. **BUILT** (JJ CAD development aids).

<!-- kb:generated start:commands/viewer -->
#### Clear selection (`select.clear`)

- Category Select; owner `viewer`; callback `clear_selection` (`jjcad/plugins/viewer/__init__.py:80`).
- Reached from: key Esc.
- Not repeated by Repeat Last.
- Tooltip: Deselect everything (a navigation mode, then an open command's dialog, is cleared first)
- Fusion equivalent: Esc: exits the tool, clears the selection, never leaves the sketch (§11, §14.1)
- Label: **FUSION-REFERENCE §11**

#### Select (`select.select`)

- Category Select; owner `viewer`; callback `select` (`jjcad/plugins/viewer/__init__.py:105`).
- Reached from: Sketch > Select: an icon on the row and the panel's drop-down.
- Not repeated by Repeat Last.
- Tooltip: Selection is always on: click an object, Ctrl-click or Shift-click for more, drag a box for several. Clicked while a tool runs, ends that tool
- Fusion equivalent: the SELECT panel's Select, its icon lit while no tool runs (Autodesk's "Selection in Fusion": "Selection is always active"; decision 268); a click while a tool runs ends the tool as Esc does (Confirm row U102)
- Label: **UNCONFIRMED (U102)**

#### Window Selection (`select.window`)

- Category Select; owner `viewer`; callback `select` (`jjcad/plugins/viewer/__init__.py:105`).
- Reached from: Sketch > Select: the panel's drop-down.
- Not repeated by Repeat Last.
- Tooltip: Drag a box on the canvas: left to right selects what lies whole inside it, right to left what it touches
- Fusion equivalent: Select > Window Selection, the default selection mode (Autodesk's "Selection in Fusion"; decision 268); Freeform and Paint selection are backlog P10
- Label: **UNCONFIRMED (U102)**

#### Back (`view.back`)

- Category View; owner `viewer`; callback `_view_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:211`).
- Reached from: key Ctrl+2.
- Tooltip: Back view
- Fusion equivalent: Back view; Ctrl+2 as above
- Label: **UNCONFIRMED**

#### Benchmark (`view.benchmark`)

- Category View; owner `viewer`; callback `benchmark` (`jjcad/plugins/viewer/__init__.py:190`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Tooltip: Load the one-million-triangle benchmark mesh and show the frame rate
- Fusion equivalent: none: a JJ CAD development aid (the one-million-triangle benchmark, ROADMAP Phase 1)
- Label: **BUILT (JJ CAD addition)**

#### Bottom (`view.bottom`)

- Category View; owner `viewer`; callback `_view_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:211`).
- Reached from: key Ctrl+6.
- Tooltip: Bottom view
- Fusion equivalent: Bottom view; Ctrl+6 as above
- Label: **UNCONFIRMED**

#### Fit (`view.fit`)

- Category View; owner `viewer`; callback `fit` (`jjcad/plugins/viewer/__init__.py:72`).
- Reached from: key F6; marking menu NE wedge, a sketch open, no tool running; marking menu NE wedge, a sketch tool running; marking menu NE wedge, outside a sketch.
- Tooltip: Fit the model in the view
- Fusion equivalent: Fit on the navigation bar; the NE wedge is a JJ CAD placement (§12 lists no Fit wedge; U33)
- Label: **UNCONFIRMED (U33)**

#### Frame rate (`view.fps`)

- Category View; owner `viewer`; callback `toggle_fps` (`jjcad/plugins/viewer/__init__.py:194`).
- Reached from: App bar (right) > View: the View button's menu.
- A toggle; its tick reads `fps_visible`.
- Tooltip: Show or hide the frame-rate readout
- Fusion equivalent: none: a JJ CAD development aid (the frame-rate readout)
- Label: **BUILT (JJ CAD addition)**

#### Front (`view.front`)

- Category View; owner `viewer`; callback `_view_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:211`).
- Reached from: key Ctrl+1.
- Tooltip: Front view
- Fusion equivalent: Front view; Ctrl+1 is SolidWorks' key, Fusion's default preset has none (`jjcad/plugins/viewer/__init__.py`, STANDARD_VIEWS)
- Label: **UNCONFIRMED**

#### Grid Settings (`view.grid_settings`)

- Category View; owner `viewer`; callback `grid_settings` (`jjcad/plugins/viewer/grid_settings.py:27`).
- Reached from: a command dialog in the Command panel (right dock).
- Not repeated by Repeat Last.
- Tooltip: Adaptive or Fixed grid spacing, Fixed's major spacing and subdivisions
- Fusion equivalent: Grid Settings in the navigation bar's Grids and Snaps menu (§2.2; Autodesk's grid spacing article); the rest of that menu backlog P62
- Label: **FUSION-REFERENCE §2.2 (the dialog's details: U101)**

#### Home (`view.home`)

- Category View; owner `viewer`; callback `home` (`jjcad/plugins/viewer/__init__.py:76`).
- Reached from: marking menu NW wedge, a sketch open, no tool running; marking menu NW wedge, a sketch tool running; marking menu NW wedge, outside a sketch.
- Tooltip: Home view (isometric)
- Fusion equivalent: the ViewCube's Home (outside the reference); the NW wedge is a JJ CAD placement (U33)
- Label: **UNCONFIRMED (U33)**

#### Isometric (`view.iso`)

- Category View; owner `viewer`; callback `_view_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:211`).
- Reached from: key Ctrl+7.
- Tooltip: Isometric view
- Fusion equivalent: Isometric (Home) view; Ctrl+7 as above
- Label: **UNCONFIRMED**

#### Isolate (`view.isolate`)

- Category View; owner `viewer`; callback `isolate` (`jjcad/plugins/viewer/__init__.py:176`).
- Reached from: marking menu SW wedge, a sketch open, no tool running; marking menu SW wedge, a sketch tool running; marking menu SW wedge, outside a sketch.
- Not repeated by Repeat Last; available when `isolate_enabled` says so; label changes with the state (`isolate_label`).
- Tooltip: Hide every body except the selected ones (again: show them all)
- Fusion equivalent: Isolate in the context list (§12); the SW wedge is a JJ CAD placement (U33)
- Label: **UNCONFIRMED (U33)**

#### Left (`view.left`)

- Category View; owner `viewer`; callback `_view_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:211`).
- Reached from: key Ctrl+3.
- Tooltip: Left view
- Fusion equivalent: Left view; Ctrl+3 as above
- Label: **UNCONFIRMED**

#### Look At (`view.look_at`)

- Category View; owner `viewer`; callback `look_at` (`jjcad/plugins/viewer/__init__.py:148`).
- Reached from: marking menu SE wedge, a sketch open, no tool running; marking menu SE wedge, a sketch tool running; marking menu SE wedge, outside a sketch.
- Available when `look_at_enabled` says so.
- Tooltip: Look straight at the selected flat face
- Fusion equivalent: Look At on a face (the Browser's right-click Look At, §1); as a ring item UNCONFIRMED (§12, U33)
- Label: **UNCONFIRMED (U33)**

#### Orbit (`view.orbit`)

- Category View; owner `viewer`; callback `_mode_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:203`).
- Reached from: key F4.
- Tooltip: Orbit with the left button (Shift + middle drag always orbits)
- Fusion equivalent: Orbit; F4 is Fusion's Inventor key preset (`jjcad/plugins/viewer/__init__.py`, the navigation comment)
- Label: **UNCONFIRMED**

#### Pan (`view.pan`)

- Category View; owner `viewer`; callback `_mode_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:203`).
- Reached from: key F2.
- Tooltip: Pan with the left button (middle drag always pans)
- Fusion equivalent: Pan; F2 is Fusion's Inventor key preset (same comment)
- Label: **UNCONFIRMED**

#### Right (`view.right`)

- Category View; owner `viewer`; callback `_view_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:211`).
- Reached from: key Ctrl+4.
- Tooltip: Right view
- Fusion equivalent: Right view; Ctrl+4 as above
- Label: **UNCONFIRMED**

#### Top (`view.top`)

- Category View; owner `viewer`; callback `_view_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:211`).
- Reached from: key Ctrl+5.
- Tooltip: Top view
- Fusion equivalent: Top view; Ctrl+5 as above
- Label: **UNCONFIRMED**

#### Zoom (`view.zoom`)

- Category View; owner `viewer`; callback `_mode_command.<locals>.command` (`jjcad/plugins/viewer/__init__.py:203`).
- Reached from: key F3.
- Tooltip: Zoom with the left button (wheel always zooms)
- Fusion equivalent: Zoom; F3 is Fusion's Inventor key preset (same comment)
- Label: **UNCONFIRMED**
<!-- kb:generated end:commands/viewer -->

## 3. Solid commands (the solid plugin)

Box and Fillet are Phase 0 features (`jjcad/plugins/solid/features.py`) with two registered commands that take a document and an undo stack, not the session, so no button or key reaches them (`jjcad/plugins/solid/__init__.py:11-31`). They build the sample part (`python -m jjcad --sample`: a 40 x 20 x 10 box with one 2 mm filleted edge driven by the parameters L, W, H and R, `jjcad/core/sample.py`) and are used by the tests (`tests/unit/test_document.py`, `tests/regen/test_box_fillet_naming.py`, `tests/unit/test_kernel.py`). The Phase 4 solid tools and their buttons are **PLANNED** (`ROADMAP.md`, Phase 4).

The Solid tab's Insert panel holds Insert DXF and Insert SVG since chunk 6; they are the sketch plugin's commands ([03-command-reference-b.md](03-command-reference-b.md) section 14).

<!-- kb:generated start:commands/solid -->
#### Box (`solid.box`)

- Category Create; owner `solid`; callback `add_box` (`jjcad/plugins/solid/__init__.py:34`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Fusion equivalent: Create > Box (Phase 4); today a command with no button: from the command search it makes a 40 x 20 x 10 mm box at once (Phase 2.5 item E3a), and a script gives it its sizes
- Label: **PLANNED: Phase 4**

#### Fillet (`solid.fillet`)

- Category Modify; owner `solid`; callback `add_fillet` (`jjcad/plugins/solid/__init__.py:38`).
- Reached from: no on-screen control (see the Fusion equivalent).
- Fusion equivalent: Modify > Fillet (Phase 4); today a command with no button, run with its values by a script; from the command search it is refused in a sentence, having nothing picked
- Label: **PLANNED: Phase 4**
<!-- kb:generated end:commands/solid -->

## 4. The sketch reference tables

The sketch commands themselves are in [03-command-reference-b.md](03-command-reference-b.md); these tables are what they build on.

### 4.1 Sketch tools and their value boxes

A *sketch tool* is the interaction handler the canvas runs while its command is active (`register_sketch_tool`, API 1.6). Every create tool repeats until Esc or Enter; the table says which value boxes each shows and in which order (a "count" box, the polygon's Sides, never becomes a dimension). The three straight slots set their boxes in `__init__`, so the generator reads their class attribute instead; the constraint tools have none.

<!-- kb:generated start:sketch-tools -->
| Tool | Command | ID | Repeats | Handler | Value boxes |
|---|---|---|---|---|---|
| `line` | Line | `sketch.line` | yes | `LineTool` (`jjcad/plugins/sketch/tools.py:806`) | Length (mm, distance), Angle (deg, angle) |
| `rectangle` | 2-Point Rectangle | `sketch.rectangle` | yes | `RectangleTool` (`jjcad/plugins/sketch/tools.py:1166`) | Width (mm, distance), Height (mm, distance) |
| `circle` | Center Diameter Circle | `sketch.circle` | yes | `CircleTool` (`jjcad/plugins/sketch/tools.py:1314`) | Diameter (mm, diameter) |
| `rectangle.3point` | 3-Point Rectangle | `sketch.rectangle.3point` | yes | `ThreePointRectangleTool` (`jjcad/plugins/sketch/shape_tools.py:160`) | Distance 1 (mm, distance); then Distance 2 (mm, distance) |
| `rectangle.center` | Center Rectangle | `sketch.rectangle.center` | yes | `CenterRectangleTool` (`jjcad/plugins/sketch/shape_tools.py:378`) | Width (mm, distance), Height (mm, distance) |
| `circle.2point` | 2-Point Circle | `sketch.circle.2point` | yes | `TwoPointCircleTool` (`jjcad/plugins/sketch/shape_tools.py:651`) | Diameter (mm, diameter) |
| `circle.3point` | 3-Point Circle | `sketch.circle.3point` | yes | `ThreePointCircleTool` (`jjcad/plugins/sketch/shape_tools.py:686`) | none |
| `circle.2tangent` | 2-Tangent Circle | `sketch.circle.2tangent` | yes | `TwoTangentCircleTool` (`jjcad/plugins/sketch/shape_tools.py:823`) | Radius (mm, radius) |
| `circle.3tangent` | 3-Tangent Circle | `sketch.circle.3tangent` | yes | `ThreeTangentCircleTool` (`jjcad/plugins/sketch/shape_tools.py:874`) | none |
| `arc.3point` | 3-Point Arc | `sketch.arc` | yes | `ThreePointArcTool` (`jjcad/plugins/sketch/arc_tools.py:67`) | Chord length (mm, distance) |
| `arc.center` | Center Point Arc | `sketch.arc.center` | yes | `CenterPointArcTool` (`jjcad/plugins/sketch/arc_tools.py:240`) | Angle (deg, sweep) |
| `arc.tangent` | Tangent Arc | `sketch.arc.tangent` | yes | `TangentArcTool` (`jjcad/plugins/sketch/arc_tools.py:424`) | Radius (mm, radius) |
| `polygon.circumscribed` | Circumscribed Polygon | `sketch.polygon` | yes | `CircumscribedPolygonTool` (`jjcad/plugins/sketch/polygon_tools.py:171`) | stage 1: Radius (mm, distance), Sides (count, no dimension) |
| `polygon.inscribed` | Inscribed Polygon | `sketch.polygon.inscribed` | yes | `InscribedPolygonTool` (`jjcad/plugins/sketch/polygon_tools.py:176`) | stage 1: Radius (mm, distance), Sides (count, no dimension) |
| `polygon.edge` | Edge Polygon | `sketch.polygon.edge` | yes | `EdgePolygonTool` (`jjcad/plugins/sketch/polygon_tools.py:182`) | stage 1: Length (mm, distance), Angle (deg, angle); stage 2: Sides (count, no dimension) |
| `slot.center_to_center` | Center to Center Slot | `sketch.slot` | yes | `CenterToCenterSlotTool` (`jjcad/plugins/sketch/slot_tools.py:218`) | set in `__init__` (`jjcad/plugins/sketch/slot_tools.py:125`): stage 1 Distance (mm, distance) and Angle, stage 2 Width |
| `slot.overall` | Overall Slot | `sketch.slot.overall` | yes | `OverallSlotTool` (`jjcad/plugins/sketch/slot_tools.py:226`) | set in `__init__` (`jjcad/plugins/sketch/slot_tools.py:125`): stage 1 Overall length (mm, distance) and Angle, stage 2 Width |
| `slot.center_point` | Center Point Slot | `sketch.slot.center_point` | yes | `CenterPointSlotTool` (`jjcad/plugins/sketch/slot_tools.py:253`) | set in `__init__` (`jjcad/plugins/sketch/slot_tools.py:125`): stage 1 Half-length (mm, distance) and Angle, stage 2 Width |
| `slot.3point_arc` | 3-Point Arc Slot | `sketch.slot.3point_arc` | yes | `ThreePointArcSlotTool` (`jjcad/plugins/sketch/slot_tools.py:354`) | stage 1: Distance (mm, distance); stage 3: Width (mm, distance) |
| `slot.center_point_arc` | Center Point Arc Slot | `sketch.slot.center_point_arc` | yes | `CenterPointArcSlotTool` (`jjcad/plugins/sketch/slot_tools.py:410`) | stage 1: Radius (mm, radius); stage 2: Angle (deg, sweep); stage 3: Width (mm, distance) |
| `ellipse` | Ellipse | `sketch.ellipse` | yes | `EllipseTool` (`jjcad/plugins/sketch/ellipse_tools.py:62`) | stage 1: Major (mm, distance), Angle (deg, angle); stage 2: Minor (mm, distance) |
| `spline` | Fit Point Spline | `sketch.spline` | yes | `SplineTool` (`jjcad/plugins/sketch/spline_tools.py:35`) | none |
| `spline_insert` | Insert Fit Point | `sketch.spline.insert_fit_point` | yes | `InsertFitPointTool` (`jjcad/plugins/sketch/spline_tools.py:235`) | none |
| `point` | Point | `sketch.point` | yes | `PointTool` (`jjcad/plugins/sketch/shape_tools.py:903`) | none |
| `text` | Text | `sketch.text` | yes | `TextTool` (`jjcad/plugins/sketch/text_tools.py:75`) | none |
| `dimension` | Sketch Dimension | `sketch.dimension` | yes | `DimensionTool` (`jjcad/plugins/sketch/dimension_tool.py:89`) | none |
| `constraint.horizontal_vertical` | Horizontal/Vertical | `sketch.constraint.horizontal_vertical` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.coincident` | Coincident | `sketch.constraint.coincident` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.tangent` | Tangent | `sketch.constraint.tangent` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.equal` | Equal | `sketch.constraint.equal` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.parallel` | Parallel | `sketch.constraint.parallel` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.perpendicular` | Perpendicular | `sketch.constraint.perpendicular` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.fix` | Fix/UnFix | `sketch.constraint.fix` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.midpoint` | Midpoint | `sketch.constraint.midpoint` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.concentric` | Concentric | `sketch.constraint.concentric` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.collinear` | Collinear | `sketch.constraint.collinear` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.curvature` | Curvature | `sketch.constraint.curvature` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `constraint.symmetric` | Symmetry | `sketch.constraint.symmetric` | yes | `constraint_tool_factory.<locals>.factory` (`jjcad/plugins/sketch/constraint_tools.py:140`) | none |
| `mirror` | Mirror | `sketch.mirror` | yes | `MirrorTool` (`jjcad/plugins/sketch/mirror_tools.py:155`) | none |
| `pattern.rectangular` | Rectangular Pattern | `sketch.pattern.rectangular` | yes | `RectangularPatternTool` (`jjcad/plugins/sketch/pattern_tools.py:390`) | none |
| `pattern.circular` | Circular Pattern | `sketch.pattern.circular` | yes | `CircularPatternTool` (`jjcad/plugins/sketch/pattern_tools.py:397`) | none |
| `fillet` | Fillet | `sketch.fillet` | yes | `FilletTool` (`jjcad/plugins/sketch/modify_tools.py:94`) | Radius (mm, radius) |
| `trim` | Trim | `sketch.trim` | yes | `TrimTool` (`jjcad/plugins/sketch/modify_tools.py:253`) | none |
| `extend` | Extend | `sketch.extend` | yes | `ExtendTool` (`jjcad/plugins/sketch/modify_tools.py:344`) | none |
| `break` | Break | `sketch.break` | yes | `BreakTool` (`jjcad/plugins/sketch/modify_tools.py:392`) | none |
| `offset` | Offset | `sketch.offset` | yes | `OffsetTool` (`jjcad/plugins/sketch/offset_tools.py:40`) | none |
| `scale` | Scale | `sketch.scale` | yes | `ScaleTool` (`jjcad/plugins/sketch/scale_tools.py:34`) | none |
| `move` | Move/Copy | `sketch.move` | yes | `MoveTool` (`jjcad/plugins/sketch/move_tools.py:67`) | none |
<!-- kb:generated end:sketch-tools -->

How a typed value behaves (`jjcad/plugins/sketch/tools.py:42-54`; `jjcad/plugins/sketch/staged.py:1-17`): the first box takes digits with no click; Tab locks a typed value (a padlock beside the box) and moves on, Shift+Tab moves back; Enter commits the typed values and the rest follow the cursor; with every box locked Enter places the entity; a typed value becomes a driving dimension on the new geometry with the typed text as its expression; a click without typing leaves none; Esc exits the tool and drops the entity in progress. Evidence: `tests/ui/sketch/test_sketch_chunk3_tool_boxes.py`, `test_sketch_chunk3_value_box.py`; p2c3 steps 7 and 8 (local, 2026-10-18). **BUILT**; **FUSION-REFERENCE §4, §14.4**.

### 4.2 Snaps

Fusion has no snap-mode set: hovering near geometry shows a marker, a dashed tracking line shows an alignment, and the click writes the matching constraint (`jjcad/core/sketch/snaps.py:1-37`). The rules: Ctrl held gives no snap for that pick; Shift forces the midpoint of the line or arc under the cursor (an arc's since chunk 6b item N19) and, in Line once its start is placed, makes the line tangent to a clicked circle or arc; resting the cursor on a point or a curve for 400 ms adds it to the tool's *inference set*, from which tracking lines and parallel/perpendicular hints come (`jjcad/plugins/sketch/tools.py:9-23`; departure 5). Precedence: object snaps first (points before curves; a point of the geometry lying on the sketch origin before the origin itself, departure 38), then tracking, then the grid (Snap to grid). No quadrant snap (departure 4). What each click writes: a badge-less coincident on a point, a coincident on a curve, a midpoint, two coincidents at an intersection, Concentric for a centre placed on a circle's centre, Tangent for Shift over a circle or a line leaving an arc along it, Horizontal or Vertical for an alignment, Parallel or Perpendicular; the grid writes nothing. Evidence: `tests/unit/sketch/test_snaps.py`, `tests/ui/sketch/test_sketch_chunk4_inference.py`; p2c4 steps 2, 3 and 13 (local, 2026-10-22). **BUILT**; **FUSION-REFERENCE §2.3, §9.3, §14.7**; the 400 ms dwell and the precedence are JJ CAD readings (Confirm rows accepted 2026-10-23).

<!-- kb:generated start:snaps -->
| Group | Order | Snap | Owner | Finder | First docstring line |
|---|---|---|---|---|---|
| object | 10 | `endpoint` | sketch | `find_points` (`jjcad/core/sketch/snaps.py:300`) | Endpoint and centre (concentric while a centre is placed onto a circle's or arc's centre), the sketch origin among them; a point of the geometry on the origin is taken before the origin, so a curve's end there keeps its tangent and a chain its start (departure 38). |
| object | 20 | `intersection` | sketch | `find_intersections` (`jjcad/core/sketch/snaps.py:322`) |  |
| object | 30 | `midpoint` | sketch | `find_midpoints` (`jjcad/core/sketch/snaps.py:344`) | A line's or an arc's midpoint near the cursor; with Shift, the midpoint of the line or arc under the cursor wherever it is along it (9.2, chunk 6b item N19). Where Shift offers Line's tangent to an arc (2.3, 11: ``find_tangent_to_circle``, once Line has its start outside the arc's circle), that arc offers no midpoint, near or forced (Confirm row U100); anywhere else Shift forces the middle (N19's review, major 1). |
| object | 40 | `tangent` | sketch | `find_tangent_to_circle` (`jjcad/core/sketch/snaps.py:370`) | Line with Shift over a circle or arc: the end goes to the tangent point from the line's start (2.3, 11). |
| object | 50 | `on_curve` | sketch | `find_on_curve` (`jjcad/core/sketch/snaps.py:398`) |  |
| tracking | 10 | `tangent_continuation` | sketch | `find_tangent_continuation` (`jjcad/core/sketch/snaps.py:447`) | A line leaving an arc's end along the arc's tangent (9.3, U25). |
| tracking | 20 | `alignment` | sketch | `find_alignment` (`jjcad/core/sketch/snaps.py:419`) | Horizontal and vertical tracking from the inference points (the anchor among them): a point level with one and plumb with another lands where the two tracking lines cross. |
| tracking | 30 | `parallel` | sketch | `find_parallel_perpendicular` (`jjcad/core/sketch/snaps.py:458`) | The line being drawn parallel or perpendicular to a line in the inference set. |
| grid | 10 | `grid` | sketch | `find_grid` (`jjcad/core/sketch/snaps.py:478`) |  |

An object snap wins over tracking, tracking over the grid; within a group the lower order wins (`jjcad/core/sketch/snaps.py`).
<!-- kb:generated end:snaps -->

### 4.3 Constraints

Each constraint tool is one `ConstraintSpec` (`jjcad/core/sketch/constraints.py:1-17`): what it accepts at each pick, how a selection becomes the constraint, and how the geometry is moved *before* the solve so the result is Fusion's (Equal copies the first pick's size onto the second, Coincident and Concentric move the second pick onto the first, Midpoint moves the point to the middle). Horizontal/Vertical is one tool: a line or two points, the nearer axis decides. The tool stays active for the next pair until Esc; a tool started with a valid selection applies it at once; Fix on several selected items fixes them all in one step (`jjcad/plugins/sketch/constraint_tools.py:1-20`). A Fix on a point greens that point alone, drawn as a green marked dot, and the curve it ends keeps its own colour, also when both its ends are fixed one by one (chunk 6b item F11, decision 246; **UNCONFIRMED**, Confirm row U93; `tests/ui/sketch/test_chunk6b_fixed_point.py:43`; p2c2 step 5). Symmetry takes two lines joined at a point on the line of symmetry (a V joined at its apex on its centreline): the open ends snap to mirror each other and the joint stays, held on the axis in the solver while the Symmetry exists (chunk 6b item N23, chunk 5 decision 58; backlog P27 **BUILT**; **UNCONFIRMED**, Confirm row U73; `tests/unit/sketch/test_constraints.py:226, 265`; p2c6b step 27). A conflicting constraint is refused with the constraints named; one already satisfied is refused with "Already satisfied by the existing constraints (the Horizontal constraint on this line), so nothing was added", naming a minimal set that already sets it (Phase 2.5 item E9, S154 to S158; `tests/unit/sketch/test_constraint_refusals.py`); a constraint the commit refuses answers in its own words ("Perpendicular cannot be added: ..."). Evidence: `tests/unit/sketch/test_constraints.py`, `tests/unit/sketch/test_solver_cases.py` (140 solver cases), `tests/ui/sketch/test_sketch_chunk2_constraints.py`, `test_sketch_chunk2_badges.py`; p2c2 steps 4 to 6 and 8 (local, 2026-10-18). **BUILT**; **FUSION-REFERENCE §9.1, §9.2, §14.10, §14.11**.

<!-- kb:generated start:constraints -->
| Tool | Type | Command | Badge | Picks accepted per step | Min picks | Further picks pair with the first | Tooltip |
|---|---|---|---|---|---|---|---|
| Horizontal/Vertical | `horizontal_vertical` | `sketch.constraint.horizontal_vertical` | hv | line or point; point | 1 | no | Make a line, or two points, horizontal or vertical, whichever is nearer |
| Coincident | `coincident` | `sketch.constraint.coincident` | coincident | point or line or circle or arc; point or line or circle or arc | 0 | no | Join two points, or put a point on a curve |
| Tangent | `tangent` | `sketch.constraint.tangent` | tangent | line or circle or arc; line or circle or arc | 0 | no | Make a curve tangent to a line or another curve |
| Equal | `equal` | `sketch.constraint.equal` | equal | line or circle or arc; line or circle or arc | 0 | yes | Give the second entity the first one's length or radius |
| Parallel | `parallel` | `sketch.constraint.parallel` | parallel | line; line | 0 | no | Make two lines parallel |
| Perpendicular | `perpendicular` | `sketch.constraint.perpendicular` | perpendicular | line; line | 0 | no | Make two lines perpendicular |
| Fix/UnFix | `fix` | `sketch.constraint.fix` | (none) | point or line or circle or arc | 0 | no | Pin a point or a curve where it is; the same tool on fixed geometry unpins it |
| Midpoint | `midpoint` | `sketch.constraint.midpoint` | midpoint | point or line or arc; point or line or arc | 0 | no | Put a point at the middle of a line or an arc |
| Concentric | `concentric` | `sketch.constraint.concentric` | concentric | circle or arc; circle or arc | 0 | yes | Give two circles or arcs one centre |
| Collinear | `collinear` | `sketch.constraint.collinear` | collinear | line; line | 0 | yes | Put two lines in one line |
| Curvature | `curvature` | `sketch.constraint.curvature` | curvature | spline or line or arc; spline or line or arc | 0 | no | Make a spline's end continue a line or an arc smoothly (curvature, G2); they must meet end to end |
| Symmetry | `symmetric` | `sketch.constraint.symmetric` | symmetric | point or line or circle or arc; point or line or circle or arc; line or point | 0 | no | Mirror two entities about a line or a point: pick both, then the axis |
<!-- kb:generated end:constraints -->

### 4.4 Dimension types

A dimension type (`register_sketch_dimension`, API 1.8) gives a dimension its drawing on the canvas, the point its text hangs from and its unit (`jjcad/core/sketch/dimension_display.py:57-70`). The six built-in types of chunk 3 plus `sweep` (an arc's angle, chunk 4) and `text_height` (a text's height, a Parameters-table row never drawn on the canvas, departure 32(c)). Evidence: `tests/unit/sketch/test_dimension_display.py`, `test_dimensions.py`, `tests/ui/sketch/test_sketch_chunk3_dimensions.py`. **BUILT**; **FUSION-REFERENCE §10.1**.

<!-- kb:generated start:dimension-types -->
| Dimension | Type | Unit | Owner | Layout |
|---|---|---|---|---|
| Aligned | `distance` | mm | sketch | `layout_linear` |
| Horizontal | `distance_x` | mm | sketch | `layout_linear` |
| Vertical | `distance_y` | mm | sketch | `layout_linear` |
| Angle | `angle` | deg | sketch | `layout_angle` |
| Radius | `radius` | mm | sketch | `layout_radius` |
| Diameter | `diameter` | mm | sketch | `layout_diameter` |
| Arc angle | `sweep` | deg | sketch | `layout_sweep` |
| Text height | `text_height` | mm | sketch | `layout_text_height` |
<!-- kb:generated end:dimension-types -->

### 4.5 Entity types

An entity type (`register_sketch_entity`, API 1.9) is one kind of sketch geometry with its ID prefix (`L1`, `A2`…), its point roles (`L1.start`, `C1.center`), its own degrees of freedom, its solver mapping, its polyline for picking and its OCCT edge (`jjcad/core/sketch/entity_types.py:32-54`). `bspline` is the internal control-point curve Explode Text makes (departure 10); `text` is a frame of two corners that bounds no profile. Evidence: `tests/unit/sketch/test_entity_types.py`, `tests/unit/test_api_1_9.py`. **BUILT**.

<!-- kb:generated start:entity-types -->
| Type | ID prefix | Class | Noun | Point roles | Free parameters | Curve | Closed | Bounds profiles |
|---|---|---|---|---|---|---|---|---|
| `point` | P | `Point` | point | (its own ID) | 2 | no | no | yes |
| `line` | L | `Line` | line | start, end | 4 | yes | no | yes |
| `arc` | A | `Arc` | arc | center, start, end | 5 | yes | no | yes |
| `circle` | C | `Circle` | circle | center | 3 | yes | yes | yes |
| `ellipse` | E | `Ellipse` | ellipse | center | 5 | yes | yes | yes |
| `ellipse_arc` | EA | `EllipseArc` | elliptical arc | center, start, end | 7 | yes | no | yes |
| `spline` | S | `Spline` | spline | per entity | per entity (`<lambda>`) | yes | no | yes |
| `bspline` | B | `BSpline` | curve | start, end | per entity (`<lambda>`) | yes | no | yes |
| `text` | T | `Text` | text | corner, opposite | 4 | yes | no | yes |
<!-- kb:generated end:entity-types -->

### 4.6 Expression functions and units

A dimension's or a parameter's expression (`jjcad/core/expressions.py`) may use numbers with units, other parameters and dimensions by name, the operators and these functions; a bare number is read in the document's display unit (one typed alone in a user parameter's Expression cell takes the row's own unit, written by the table, decision 201), `3/8 in` reads as three eighths of an inch (U29). Evidence: `tests/unit/test_expressions.py`, `tests/unit/test_parameters.py`; p2c3 steps 4, 5 and 10. **BUILT**; **FUSION-REFERENCE §10.4**.

Changing the document's unit (Change Active Units, section 1; chunk 6 item X2) keeps every value: before it switches, each plain number an expression reads in the document unit gets the old unit written after it (`25` reads `25 mm`, `w + 5` reads `w + 5 mm`; `w * 2`, `10 in` and `max(w; 5)` keep their text), and Undo puts the texts back (`pin_units`, `jjcad/core/expressions.py:644`; S118, S119). A number the app itself writes as a dimension's expression from millimetres (the Dimension tool's measured value, Toggle Driving's value, an offset's or a fillet's distance with nothing typed, Edit Text's height) carries `mm` in an inch document, so the next regeneration reads it unchanged; an angle's degrees stay bare (`Sketch.plain_expr`, `jjcad/core/sketch/model.py:520-525`; S119, S120). Evidence: `tests/unit/sketch/test_document_unit.py`. **BUILT**; the plain number read in the document unit is **FUSION-REFERENCE §10.4**, and "3 in" read as three inches whatever the active unit is Autodesk's API Units page (S118).

<!-- kb:generated start:expression-functions -->
Functions (name, number of arguments):

| Function | Arguments |
|---|---|
| `sin` | 1 |
| `cos` | 1 |
| `tan` | 1 |
| `asin` | 1 |
| `acos` | 1 |
| `atan` | 1 |
| `sinh` | 1 |
| `cosh` | 1 |
| `tanh` | 1 |
| `sqrt` | 1 |
| `exp` | 1 |
| `pow` | 2 |
| `ln` | 1 |
| `log` | 1 |
| `floor` | 1 |
| `ceil` | 1 |
| `round` | 1 to 2 |
| `abs` | 1 |
| `sign` | 1 |
| `max` | 1 to 32 |
| `min` | 1 to 32 |
| `random` | 0 |
| `if` | 3 |
| `and` | 2 to 32 |
| `or` | 2 to 32 |
| `not` | 1 |

Units (the factor is to millimetres for a length, to degrees for an angle):

| Unit | Kind | Factor |
|---|---|---|
| `mm` | mm | 1.0 |
| `cm` | mm | 10.0 |
| `m` | mm | 1000.0 |
| `in` | mm | 25.4 |
| `"` | mm | 25.4 |
| `ft` | mm | 304.8 |
| `yd` | mm | 914.4 |
| `mil` | mm | 0.0254 |
| `micron` | mm | 0.001 |
| `deg` | deg | 1.0 |
| `rad` | deg | 57.29577951308232 |
| `grad` | deg | 0.9 |
<!-- kb:generated end:expression-functions -->
