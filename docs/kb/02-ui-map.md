# UI map

**Who this is for:** anyone looking for a control: where it is on screen, what it is called in the code, and what Fusion calls it.
**Read this when:** you need to find a menu, button, dock, dialog, key or alias, or you are about to add or move one.

Back to [INDEX.md](INDEX.md). Related: [03-command-reference-a.md](03-command-reference-a.md) and [03-command-reference-b.md](03-command-reference-b.md) (what each command does), [08-fusion-parity.md](08-fusion-parity.md) (the Fusion side of every command).

The tables between the `kb:generated` markers come from the app itself (`tools/kb_gen.py` loads the six built-in plugins into a registry with no window). Everything else is read from the code, with the file and line it comes from. Labels: **BUILT** is the default for everything on this page (it is on screen today; the tests and hands-on steps are in 03); the Fusion side carries **FUSION-REFERENCE §n** when `docs/research/fusion-sketcher-reference.md` documents it and **UNCONFIRMED** when it does not.

## 0. The window at a glance

JJ CAD is one main window (`MainWindow`, `jjcad/ui/main_window.py`) laid out after Fusion 360. Its title is the document's name followed by ` - JJ CAD <version>` (`main_window.py:988`); an unsaved document carries a `*` after its name (the `Session.title` the app bar shows, `jjcad/plugins/shell/app_bar.py:54`).

A *region* is one piece of the window that a plugin registers (`register_region`; [04-plugin-api.md](04-plugin-api.md)); a *slot* is the place a region goes. The ten slots, top to bottom (`jjcad/core/registry.py`, `SLOTS`):

| Slot | What sits there today | Dockable |
|---|---|---|
| `app_bar` | the application bar (section 1) | no, a fixed strip |
| `workspace_selector` | the workspace drop-down (section 2) | no, left end of the toolbar row |
| `toolbar` | the toolbar tabs and panels (section 3) | no, the rest of the toolbar row |
| `left_dock` | the Browser (section 4) | yes: a *dock* is a panel with a title bar that can be dragged to the other side, floated or hidden |
| `center` | the 3D canvas (section 5) | no |
| `overlay_top_right` | nothing; the ViewCube is drawn inside the 3D view instead (section 5.2) | — |
| `overlay_bottom` | the navigation bar (section 5.3), an ordinary widget over the canvas | — |
| `right_dock` | the Command panel and the Sketch Palette (section 6) | yes |
| `dialog` | Change Parameters (section 6.3): a window of its own over the canvas, modal while open (F10) | no |
| `bottom_dock` | the command-line strip above the Timeline (section 7) | yes |

Every dock is a `QDockWidget` titled with its region's label (`main_window.py:622`); the left and right docks may be moved to either side, the bottom docks only sit at the bottom (`DOCK_AREAS`, `main_window.py:76-88`); the two bottom docks are stacked, the command line above the timeline (`main_window.py:640`). Where the docks are, their sizes, which are hidden and which are minimized is saved to `layout.json` in the app data folder shortly after every change and on close, and restored at the next launch; a damaged file falls back to the default layout with a status-bar message (`jjcad/ui/layout_store.py:1-23`). A hidden dock comes back from the View menu (section 1.3), and the status bar says so when the user hides one (`main_window.py:1031`).

<!-- kb:generated start:regions -->
| Slot | Region | ID | Owner | Factory |
|---|---|---|---|---|
| `app_bar` | Application bar | `app_bar` | shell | `AppBar` (`jjcad/plugins/shell/app_bar.py:23`) |
| `workspace_selector` | Workspace | `workspace_selector` | shell | `WorkspaceSelector` (`jjcad/plugins/shell/workspace_selector.py:17`) |
| `toolbar` | Toolbar | `toolbar` | shell | `Toolbar` (`jjcad/plugins/shell/toolbar.py:24`) |
| `left_dock` | Browser | `browser` | shell | `Browser` (`jjcad/plugins/shell/browser.py:66`) |
| `center` | Canvas | `canvas` | viewer | `ViewerWidget` (`jjcad/ui/viewer/widget.py:101`) |
| `overlay_top_right` | (empty) |  |  |  |
| `overlay_bottom` | Navigation bar | `navbar` | viewer | `NavBar` (`jjcad/plugins/viewer/navbar.py:26`) |
| `bottom_dock` | Command line | `command_line` | shell | `CommandLine` (`jjcad/plugins/shell/command_line.py:70`) |
| `bottom_dock` | Timeline | `timeline` | shell | `Timeline` (`jjcad/plugins/shell/timeline.py:31`) |
| `right_dock` | Command | `command_dialogs` | shell | `CommandDialogs` (`jjcad/plugins/shell/command_dialogs.py:44`) |
| `right_dock` | Sketch Palette | `sketch_palette` | sketch | `SketchPalette` (`jjcad/plugins/sketch/palette.py:37`) |
| `dialog` | Parameters | `parameters` | sketch | `ParametersPanel` (`jjcad/plugins/sketch/parameters_panel.py:225`) |

View decorations (drawn inside the 3D view):

| ID | Owner | Factory | Order |
|---|---|---|---|
| `viewcube` | viewer | `ViewCube` (`jjcad/plugins/viewer/viewcube.py:23`) | 0 |

Canvas overlays (painted over the canvas each frame):

| ID | Owner | Painter | Order |
|---|---|---|---|
| `sketch` | sketch | `SketchPainter` (`jjcad/plugins/sketch/painter.py:80`) | 0 |
<!-- kb:generated end:regions -->

Fusion equivalent: the same arrangement (application bar, toolbar tabs with panels, Browser left, canvas with ViewCube and navigation bar, dialogs right, timeline below) is Phase 1's target in `ROADMAP.md` ("Fusion-style layout"); the sketcher reference describes only what a sketch adds to it (§1, "What appears"). **UNCONFIRMED** for the Phase 1 parts, **FUSION-REFERENCE §1** for the Sketch tab, the palette and the timeline marker of a sketch.

## 1. The application bar

The strip across the top (`AppBar`, `jjcad/plugins/shell/app_bar.py:23`): the brand label "JJ CAD" (line 30), then the File and Edit buttons, the document title right-aligned in the middle (line 36), then the View and Help buttons and, last, the Profile button (section 1.5; chunk 6b item N26) at the right end, "where Fusion keeps its help and profile buttons" (lines 1-3). The buttons come from panels registered under two pseudo-tabs, `app_bar` and `app_bar_right`, so a plugin adds a button here with `add_to_panel` (lines 5-7).

<!-- kb:generated start:app-bar -->
**File** panel (`app.file`, App bar):

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| New | `file.new` | button | Ctrl+N |  |  |
| Open | `file.open` | button | Ctrl+O |  |  |
| Save | `file.save` | button | Ctrl+S | Save Ctrl+S; Save As Ctrl+Shift+S; Recover Documents |  |
| Export DXF | `sketch.export_dxf` | button |  |  | Export a sketch's curves as a DXF file |
| Export SVG | `sketch.export_svg` | button |  |  | Export a sketch's curves as an SVG file in millimetres, at its true size |

**Edit** panel (`app.edit`, App bar):

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Undo | `edit.undo` | button | Ctrl+Z |  |  |
| Redo | `edit.redo` | button | Ctrl+Y |  |  |

**View** panel (`app.view`, App bar (right)):

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| View | `view.layout_menu` | menu button (opens its menu only) |  | Browser (toggle, shows a tick); Command panel (toggle, shows a tick); Sketch Palette (toggle, shows a tick); Command line (toggle, shows a tick); Frame rate (toggle, shows a tick); Reset layout | Show or hide panels, reset the layout |

**Help** panel (`app.help`, App bar (right)):

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Keyboard shortcuts | `help.shortcuts` | button | Ctrl+/ |  | List every keyboard shortcut |

**Profile** panel (`app.profile`, App bar (right)):

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Profile | `app.profile_menu` | menu button (opens its menu only) |  | Preferences | Preferences |
<!-- kb:generated end:app-bar -->

### 1.1 File: New, Open, Save (with Save As under the arrow), Export DXF, Export SVG

- New (Ctrl+N), Open (Ctrl+O) and Save (Ctrl+S) run `file_commands.new_document`, `open_document` and `save_document` (`jjcad/plugins/shell/file_commands.py`). Save As (Ctrl+Shift+S) sits under the arrow beside Save, as in Fusion (`jjcad/plugins/shell/__init__.py:91-92`).
- A file opened for viewing (a STEP file) cannot be saved: the Save button and both menu entries are disabled with the tooltip "A file opened for viewing cannot be saved" (`app_bar.py:55-62`).
- New, Open and closing the window first ask about unsaved changes (section 10.1).
- Open's file dialog lists "All supported files" first, then JJ CAD projects, STEP, and every type a plugin registers with `register_file_opener` (API 1.11): DXF (`*.dxf`) and SVG (`*.svg`) since chunk 6 (`open_filter`, `file_commands.py:75-80`; `jjcad/plugins/sketch/__init__.py:610, 618`). A `.dxf` or `.svg` opens as a new, untitled document with Sketch1 on the XY plane holding the file's curves, fixed; a file named on the command line goes the same way (`jjcad/ui/app.py:47`). What it reads is in [03-command-reference-b.md](03-command-reference-b.md) section 14.5.
- Export DXF and Export SVG (chunk 6 items X5 and X8) follow Save on the File panel, both with the export icon. Each opens its dialog in the Command panel with a Sketch row (the sketch being edited, else the one selected in the Browser, else the first), and its OK then opens the native save dialog of the same name (section 10). With no sketch in the document a click says "There is no sketch to export: draw or insert one first" in the status bar (`can_export`, `jjcad/plugins/sketch/export_tools.py:45-46`; registered at `jjcad/plugins/sketch/__init__.py:624-634`). Export DXF is also on a sketch row's right-click in the Browser (section 4), Fusion's route.
- Fusion: File > New Design, Open, Save, Save As. **UNCONFIRMED** (outside the sketcher reference). Fusion's Export DXF is reached from the sketch's right-click in the Browser (Autodesk help [A8] in `docs/research/chunk-6-dxf-svg-spec.md`); File > Export DXF and Export SVG on the app bar are JJ CAD additions (that file's section 5), Fusion having no SVG export ([A10]); Open of a `.dxf` making a new design with one sketch on XY is Confirm row DX1, and Open of an `.svg` is a JJ CAD addition (DX22).

### 1.2 Edit: Undo and Redo

Undo (Ctrl+Z) and Redo (Ctrl+Y) are enabled only when there is something to undo or redo, and their tooltips name the step ("Undo Add Line") from the undo stack's labels (`app_bar.py:63-70`). Every command is undoable (`CLAUDE.md`, rule 8); inside a sketch each committed action is one undo step (`docs/status/phase-2-chunk-1.md`, chunk 1 decisions, U11). Fusion: Undo and Redo, Ctrl+Z and Ctrl+Y (**FUSION-REFERENCE §11**).

### 1.3 View: the layout menu

The View button opens its menu only; it runs nothing itself (`menu_only`, `jjcad/plugins/shell/__init__.py:108`). Its entries, in order:

| Entry | What it does | Code |
|---|---|---|
| Browser (tick) | shows or hides the Browser dock | `layout_commands.toggle_browser`, `jjcad/plugins/shell/layout_commands.py` |
| Command panel (tick) | shows or hides the Command panel dock | `layout_commands.toggle_command_panel` |
| Sketch Palette (tick while open) | inside a sketch only: expands a minimized or hidden palette, minimizes an open one; outside a sketch it is refused with "The Sketch Palette shows inside a sketch: create or edit a sketch first" | `toggle_palette`, `jjcad/plugins/sketch/__init__.py:178-192` |
| Command line (tick) | shows or hides the command-line strip; the choice is kept in `preferences.json` | `layout_commands.toggle_command_line`; `jjcad/plugins/shell/command_line.py:36` |
| Frame rate (tick) | shows or hides the frame-rate readout in the status bar | `toggle_fps`, `jjcad/plugins/viewer/__init__.py:173` |
| Reset layout | puts every panel and the window back where they start, with the status message "Layout reset to the default" | `layout_commands.reset_layout`; `main_window.py:1288` |

A tick is drawn as the entry's icon, because Qt's stylesheet renderer never draws its own check mark beside an icon (`jjcad/api/ui.py:30-40`, found at the chunk 4 hands-on check). Fusion: no equivalent in the sketcher reference for the panel toggles (**UNCONFIRMED**); Reset to Default Layout is how Fusion brings back a minimized Sketch Palette (the departure 36 note in `docs/PHASE2-PLAN.md`); the command line is a JJ CAD addition (**BUILT**, reference §16).

### 1.4 Help: the keyboard shortcut list, and the S search

The Help button (Ctrl+/) opens the shortcut list as a command dialog in the Command panel (section 6.1): a filter field, then every command that has a key, grouped by category, with the key in the second column; a command that lost its key to an earlier registration shows "used by …" in grey with the reason in its tooltip (`ShortcutList`, `jjcad/plugins/shell/shortcut_list.py:19-70`). The list is built from the window's bindings, so a plugin's keys appear without extra registration (lines 1-6).

The S key opens the command search (section 9.2); it has no button. Fusion: S is the "shortcuts toolbox" (**FUSION-REFERENCE §11**); a shortcut list dialog is not in the reference (**UNCONFIRMED**).

### 1.5 Profile: Preferences

The Profile button (the `user-circle` icon, tooltip "Preferences") opens its menu only, as the View button does; the menu holds **Preferences** alone (`jjcad/plugins/shell/__init__.py:130-142`; chunk 6b item N26, decision 270). Preferences opens as a command dialog in the Command panel (section 6.1) with one page so far, headed "Default Units: Design": the list "Default units for a new design" with Change Active Units' five unit types, then Apply, OK and Cancel (`PreferencesDialog`, `jjcad/plugins/shell/preferences_dialog.py:37-115`). Apply writes the unit and leaves the dialog open, OK writes it and closes, Cancel and Esc close and keep what was last applied; a write the preferences file refuses is said on the status bar ("The preferences were not saved: ...") and keeps the dialog open. The unit is the preference `default_design_unit`, which Change Active Units' Set as Default writes too (section 10): every new design starts in it, the launch's empty one included (`Session.default_design_unit`, `jjcad/core/session.py:230`), and the open design keeps its own unit. Fusion: Preferences opens from the profile menu at the window's top right, and its Default Units > Design sets the unit of a new design (Autodesk's support article, quoted in decision 270). JJ CAD has no account, so the menu has none of Fusion's account entries, a labelled difference (decision 270); Fusion's Preferences is a window of its own with a page list, and the dialog's place in the Command panel, the units its page lists and what Cancel does after Apply are Confirm row U104 (**UNCONFIRMED**); Fusion's other preferences are **PLANNED** (backlog A1, Phase 14). **BUILT**: `tests/ui/sketch/test_preferences.py`, `tests/unit/test_unit_types.py`; p2c6b step 29.

## 2. The workspace selector

The drop-down at the left end of the toolbar row, level with the panels and under the start of the tab row (`WorkspaceSelector`, `jjcad/plugins/shell/workspace_selector.py:17`): a button reading the current workspace's name in capitals (line 59) with a chevron, whose menu lists every registered workspace; the ones not built yet are greyed with the tooltip "<name> is not available yet" (lines 37-40), and the current one carries a tick (line 57). The first enabled workspace is chosen at start-up (lines 44-47).

<!-- kb:generated start:workspaces -->
| Workspace | ID | Enabled | Order | Owner |
|---|---|---|---|---|
| Design | `design` | yes | 0 | shell |
| Leather | `leather` | no (greyed; a later phase) | 1 | shell |
| Manufacture | `manufacture` | no (greyed; a later phase) | 2 | shell |
| Drawing | `drawing` | no (greyed; a later phase) | 3 | shell |
| Simulate | `simulate` | no (greyed; a later phase) | 4 | shell |
<!-- kb:generated end:workspaces -->

Fusion: the workspace drop-down at the left of the toolbar (Design, Generative Design, Render, Animation, Simulation, Manufacture, Drawing). JJ CAD's list is `ROADMAP.md`'s module plan (Leather is Phase 3, Manufacture Phase 9, Drawing Phase 8, Simulate Phase 11): **PLANNED** for the greyed ones, the names **UNCONFIRMED** against Fusion's.

## 3. The toolbar: tabs and panels

The toolbar (`Toolbar`, `jjcad/plugins/shell/toolbar.py:24`) shows the tabs of the current workspace; each tab is one row of *panels*, a panel being a named group of command buttons with its name in capitals under the buttons (`PanelWidget`, `jjcad/plugins/shell/panels.py:32-112`). A panel with no buttons is not shown, and a tab with no panels reads "No tools in this tab yet" (`panels.py:125, 153-163`). Since chunk 6b item N22 (decisions 44 and 263) a toolbar tab's panels are Fusion's: the row shows icons alone, and under them each panel's name with a down arrow, which opens a drop-down listing every tool of the panel, the ones kept off the row (`on_row=False`) among them. Such a row never scrolls: in a window too narrow for it (the Sketch tab on a 1024 px screen, found by the Windows Actions runner in chunk 2) icons hide from the right end of the longest panel first until the row fits, each hidden tool still run from its panel's drop-down (`PanelRow.fit`); only the app bar's row keeps the horizontal scroll area a wider row scrolls in. The Finish Sketch button is added after the panels and is always visible (`panels.py:1-17, 135-146`; `toolbar.py:84-89`). A button whose command has a key shows it in its tooltip, "Line (L)" (`jjcad/api/ui.py:132-135`).

While a sketch is open (`Session.mode == "sketch"`) the contextual Sketch tab replaces the workspace's tabs, as Fusion's does, with Finish Sketch at the right end in the accent colour (`toolbar.py:1-7, 64-67, 79-89`); the row icon of the sketch tool that is running is drawn checked (`toolbar.py:98-113`); a tool with no icon on the row, one run from a panel's drop-down or one whose icon a narrow window hid, lights none (U34, accepted 2026-10-23). A row item registered with `lit` (API 1.14) is drawn checked while its `lit(session)` says so: the Select panel's Select is lit while no tool runs (decision 268).

A button with an arrow beside it opens a menu of related commands and the button itself still runs its own command (`CommandButton`, `jjcad/api/ui.py:101-155`): the app bar's Save button is one. A toolbar panel's row icons are plain since N22 (a menu-only item keeps its menu): a family's variants (Rectangle, Circle, Arc, Polygon, Slot) are a submenu of the panel's drop-down under the family's name (`panels.py:58-60`), and Arc, Polygon and Slot have no icon on the row at all. Inside a sketch the same groups are also the Sketch Palette's Feature Options (section 6.2).

<!-- kb:generated start:toolbar-tabs -->
**Solid** tab (`solid`, Design)

*Create* panel (`solid.create`): 

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Create Sketch | `sketch.create` | icon on the row; the panel's drop-down |  |  | Start a sketch on an origin plane or a flat face |

*Modify* panel (`solid.modify`): 

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Change Parameters | `parameters.change` | icon on the row; the panel's drop-down |  |  | User and model parameters in a table: add, rename, edit expressions and comments |

*Construct* panel (`solid.construct`): no buttons yet.

*Inspect* panel (`solid.inspect`): no buttons yet.

*Insert* panel (`solid.insert`): 

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Insert DXF | `sketch.insert_dxf` | icon on the row; the panel's drop-down |  |  | Insert the curves of a DXF file into the active sketch, or a new sketch on a plane, as fixed geometry |
| Insert SVG | `sketch.insert_svg` | icon on the row; the panel's drop-down |  |  | Insert the curves of an SVG file into the active sketch, or a new sketch on a plane, centred on the sketch origin as fixed geometry |

*Select* panel (`solid.select`): no buttons yet.

**Surface** tab (`surface`, Design): no panels yet.

**Mesh** tab (`mesh`, Design): no panels yet.

**Sheet Metal** tab (`sheet_metal`, Design): no panels yet.

**Utilities** tab (`utilities`, Design): no panels yet.

**Sketch** tab (`sketch`, Design): contextual, shown alone while `Session.mode` is `sketch`; finish button Finish Sketch (`sketch.finish`) at its right end

*Create* panel (`sketch.create`): 

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Line | `sketch.line` | icon on the row; the panel's drop-down | L |  | Draw lines; click points, press-drag for a tangent arc |
| 2-Point Rectangle | `sketch.rectangle` | icon on the row; the panel's drop-down (Rectangle submenu) | R | 2-Point Rectangle R; 3-Point Rectangle; Center Rectangle | Draw a rectangle from two corners |
| Center Diameter Circle | `sketch.circle` | icon on the row; the panel's drop-down (Circle submenu) | C | Center Diameter Circle C; 2-Point Circle; 3-Point Circle; 2-Tangent Circle; 3-Tangent Circle | Draw a circle from its centre and a point on it |
| 3-Point Arc | `sketch.arc` | the panel's drop-down only (Arc submenu) |  | 3-Point Arc; Center Point Arc; Tangent Arc | Draw an arc from its two ends and a point on it |
| Circumscribed Polygon | `sketch.polygon` | the panel's drop-down only (Polygon submenu) |  | Circumscribed Polygon; Inscribed Polygon; Edge Polygon | Draw a regular polygon from its centre; the radius reaches the middle of a side |
| Ellipse | `sketch.ellipse` | the panel's drop-down only |  |  | Draw an ellipse from its centre, an axis end and a point on it |
| Center to Center Slot | `sketch.slot` | the panel's drop-down only (Slot submenu) |  | Center to Center Slot; Overall Slot; Center Point Slot; 3-Point Arc Slot; Center Point Arc Slot | Draw a slot from its two arc centres, then its width |
| Fit Point Spline | `sketch.spline` | icon on the row; the panel's drop-down |  |  | Draw a spline through points; click its start to close it or the green check to finish, Enter ends |
| Point | `sketch.point` | the panel's drop-down only |  |  | Place sketch points; each click places one, Esc ends |
| Text | `sketch.text` | the panel's drop-down only |  |  | Place text: click two opposite corners of its frame, then type it in the dialog |
| Mirror | `sketch.mirror` | icon on the row; the panel's drop-down |  |  | Copy curves mirrored about a straight line, each copy tied to its original by a Symmetry constraint |
| Circular Pattern | `sketch.pattern.circular` | the panel's drop-down only |  |  | Copy objects round a centre point, each copy tied to the original by a pattern constraint |
| Rectangular Pattern | `sketch.pattern.rectangular` | the panel's drop-down only |  |  | Copy objects along one or two directions, each copy tied to the original by a pattern constraint |
| Sketch Dimension | `sketch.dimension` | icon on the row; the panel's drop-down | D |  | Dimension a line, two points, two lines, a circle or an arc; the cursor zone picks the type |

*Modify* panel (`sketch.modify`): 

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Fillet | `sketch.fillet` | icon on the row; the panel's drop-down |  |  | Round the corner between two curves: click both, type the radius or drag its handle, Enter; the radius carries to the next pair |
| Trim | `sketch.trim` | icon on the row; the panel's drop-down | T |  | Remove the piece of a curve up to the nearest curves crossing it; press-drag across several pieces |
| Extend | `sketch.extend` | the panel's drop-down only |  |  | Lengthen a line or an arc from the end nearest the cursor to the next curve; click again to go on |
| Break | `sketch.break` | the panel's drop-down only |  |  | Split a curve where other curves cross it; Shift-click to add more curves |
| Scale | `sketch.scale` | the panel's drop-down only |  |  | Scale the selected entities about a point by a factor; plain-number dimensions among them follow |
| Offset | `sketch.offset` | icon on the row; the panel's drop-down | O |  | Copy a chain of curves a distance to one side: click a curve, type the distance or drag its handle, OK |
| Move/Copy | `sketch.move` | the panel's drop-down only | M |  | Move or copy the selected entities: translate, rotate about a pivot, point to point or to a position; drag the arrows or the ring, or type the values |
| Change Parameters | `parameters.change` | the panel's drop-down only |  |  | User and model parameters in a table: add, rename, edit expressions and comments |

*Constraints* panel (`sketch.constraints`): 

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Horizontal/Vertical | `sketch.constraint.horizontal_vertical` | icon on the row; the panel's drop-down |  |  | Make a line, or two points, horizontal or vertical, whichever is nearer |
| Coincident | `sketch.constraint.coincident` | icon on the row; the panel's drop-down |  |  | Join two points, or put a point on a curve |
| Tangent | `sketch.constraint.tangent` | icon on the row; the panel's drop-down |  |  | Make a curve tangent to a line or another curve |
| Equal | `sketch.constraint.equal` | icon on the row; the panel's drop-down |  |  | Give the second entity the first one's length or radius |
| Parallel | `sketch.constraint.parallel` | icon on the row; the panel's drop-down |  |  | Make two lines parallel |
| Perpendicular | `sketch.constraint.perpendicular` | icon on the row; the panel's drop-down |  |  | Make two lines perpendicular |
| Fix/UnFix | `sketch.constraint.fix` | icon on the row; the panel's drop-down |  |  | Pin a point or a curve where it is; the same tool on fixed geometry unpins it |
| Midpoint | `sketch.constraint.midpoint` | icon on the row; the panel's drop-down |  |  | Put a point at the middle of a line or an arc |
| Concentric | `sketch.constraint.concentric` | icon on the row; the panel's drop-down |  |  | Give two circles or arcs one centre |
| Collinear | `sketch.constraint.collinear` | icon on the row; the panel's drop-down |  |  | Put two lines in one line |
| Symmetry | `sketch.constraint.symmetric` | icon on the row; the panel's drop-down |  |  | Mirror two entities about a line or a point: pick both, then the axis |
| Curvature | `sketch.constraint.curvature` | icon on the row; the panel's drop-down |  |  | Make a spline's end continue a line or an arc smoothly (curvature, G2); they must meet end to end |

*Insert* panel (`sketch.insert`): 

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Insert DXF | `sketch.insert_dxf` | the panel's drop-down only |  |  | Insert the curves of a DXF file into the active sketch, or a new sketch on a plane, as fixed geometry |
| Insert SVG | `sketch.insert_svg` | the panel's drop-down only |  |  | Insert the curves of an SVG file into the active sketch, or a new sketch on a plane, centred on the sketch origin as fixed geometry |

*Select* panel (`sketch.select`): 

| Button | Command | Kind | Key | Menu entries | Tooltip |
|---|---|---|---|---|---|
| Select | `select.select` | icon on the row; the panel's drop-down |  |  | Selection is always on: click an object, Ctrl-click or Shift-click for more, drag a box for several. Clicked while a tool runs, ends that tool |
| Window Selection | `select.window` | the panel's drop-down only |  |  | Drag a box on the canvas: left to right selects what lies whole inside it, right to left what it touches |

**Leather** workspace: no toolbar tabs registered.

**Manufacture** workspace: no toolbar tabs registered.

**Drawing** workspace: no toolbar tabs registered.

**Simulate** workspace: no toolbar tabs registered.
<!-- kb:generated end:toolbar-tabs -->

The Sketch tab's **Modify** panel (chunk 5, 2026-10-24 and 2026-10-25) holds, in order, Fillet, Trim (T), Extend, Break, Scale, Offset (O) and Move/Copy (M), then Change Parameters after a separator (the help's list order, decision 263); since N22 Fillet, Trim and Offset have icons on the row and the rest are in the panel's drop-down (`jjcad/plugins/sketch/__init__.py:592-599`; Fusion's Modify panel order, **FUSION-REFERENCE §6**). Its **Create** panel gained Mirror, Circular Pattern and Rectangular Pattern after Text and before Sketch Dimension, which moved to the end; since N22 the two patterns are in the panel's drop-down only (`jjcad/plugins/sketch/__init__.py:533-548`; **FUSION-REFERENCE §7**). What each does is in [03-command-reference-b.md](03-command-reference-b.md) section 13.

The **Insert** panel (chunk 6 items X4 and X7) holds Insert DXF and Insert SVG on two tabs: on the Sketch tab after Constraints, as Fusion's sketch tab has INSERT after CONSTRAINTS (S123 (1) in `docs/status/phase-2-chunk-6-decisions.md`), and on the Solid tab, whose Insert panel had no buttons before; with no sketch active the dialog asks for an origin plane or a planar face (`jjcad/plugins/sketch/__init__.py:601-618`). Each opens its dialog in the Command panel (section 10); Insert SVG opens the native "Select SVG File" dialog first, as Fusion's help orders it ([A6]; Confirm row DX25). What each does is in [03-command-reference-b.md](03-command-reference-b.md) section 14.

Fusion: the Design workspace's Solid, Surface, Mesh, Sheet Metal and Utilities tabs with Create, Modify, Construct, Inspect, Insert and Select panels; the contextual Sketch tab with Create, Modify, Constraints, Inspect, Insert and Select panels and Finish Sketch at its right end (**FUSION-REFERENCE §1**, "What appears"). JJ CAD's Sketch tab has Create, Modify, Constraints, Insert and Select today (Insert since chunk 6: Fusion's Insert > Insert DXF and Insert SVG, from Autodesk's help [A1] to [A7] in `docs/research/chunk-6-dxf-svg-spec.md`, outside the sketcher reference, so **UNCONFIRMED**); its Inspect panel (with Measure, backlog F7), the Solid tab's Select panel (backlog P11) and the Solid tab's other buttons are later phases (**PLANNED**: Phase 4; the parity backlog has the Fusion details, rows P-, F- and A-).

The Sketch row's icons are Fusion's default ones, from Autodesk's picture of the Sketch tab (chunk 6b item N22, decision 263; backlog P26 built): 22 today, Create's six, Modify's three, the twelve constraints and Select's one, against Fusion's 25; Inspect's Measure and Insert's Canvas join when they are built, and until then Insert shows its name and arrow alone and Inspect is not shown. The **Select** panel, the row's last (decision 268; `jjcad/plugins/sketch/__init__.py:621-623`), has one icon, Select, lit while no sketch tool runs, and under its name Select and Window Selection, the one selection mode JJ CAD has (Fusion's Freeform and Paint selection and its filters are backlog P10 and P11, **PLANNED**: Phase 4). A click on either while a sketch tool runs ends that tool as Esc does and keeps the selection; with no tool running it changes nothing, except that an armed Orbit, Pan or Zoom mode is disarmed (`select`, `jjcad/plugins/viewer/__init__.py:84-95`). The drop-downs' order and separators, the narrow-window rule and what Select does while a tool runs are Confirm row U102 (**UNCONFIRMED**). **BUILT**: `tests/ui/sketch/test_toolbar_panels.py`; p2c6b step 26.

## 4. The Browser (left dock)

A tree (`Browser`, `jjcad/plugins/shell/browser.py:66`) with one root row named after the document, then (`browser.py:96-134`):

| Row | What it shows |
|---|---|
| Document Settings | one child, `Units: mm` (or `cm`, `m`, `in` or `ft`: five units since chunk 6b item N26), the document's display unit; while the pointer is over that row a ruler button shows at its right end, tooltip "Change Active Units", which opens the Change Active Units dialog (section 10); a click on the row itself selects nothing (`UnitsRow`, `browser.py:31-63`; chunk 6 item X2) |
| Origin | the three origin planes, `XY plane`, `XZ plane`, `YZ plane` (a click on a plane's row answers a command waiting for a plane, Create Sketch or Insert DXF's and Insert SVG's selector, as a click on the plane in the canvas does: chunk 6b item N27, `jjcad/plugins/shell/browser.py:154-173`; with no command waiting the row is only highlighted) |
| Bodies (n) | one row per body, selectable: selecting rows here selects those bodies in the view and the other way round (`browser.py:258-271`), except while a sketch is edited, when the 3D selection is left alone (lines 262-263) |
| Sketches (n) | one row per sketch feature with a **padlock** icon when the sketch is fully constrained (nothing in it can move; an empty sketch counts) and a quarter-circle icon when it still has freedom (`browser.py:124-128`; `docs/status/phase-2-chunk-1.md`, chunk 1 decisions); the tooltip reads "Sketch1, 3 degrees of freedom. Double-click or right-click to edit" (line 131) |

**Double-click** on a sketch row edits that sketch (`browser.py:204-207`; U2). **Right-click** on a sketch row opens a menu (`browser.py:209-235`): *Edit Sketch*; *Show Dimensions* (a tick), which shows that finished sketch's dimensions in the design, off until turned on here and saved with the file (lines 219-228; the reference's §1 row added 2026-10-22); and *Export DXF* (chunk 6 item X5, lines 229-233), which opens the Export DXF dialog with that sketch chosen and its Sketch row hidden, as Fusion's dialog has none (`_export_dxf`, lines 237-248; `select_sketch`, `jjcad/plugins/sketch/export_tools.py:162-167`). Rows that are not sketches have no menu.

Fusion: the Browser with a "Sketches" folder (**UNCONFIRMED** U2, accepted 2026-10-17), the padlock on a fully constrained sketch (**FUSION-REFERENCE §3**), Edit Sketch and Show Dimensions on the sketch's right-click (**FUSION-REFERENCE §1**); Fusion's other right-click rows there (Show/Hide Profile, Show/Hide Projected Geometry, Show/Hide Construction Geometry, Show/Hide Sketch, Redefine Sketch Plane, Look At) are **PLANNED** (backlog F3, F6) or **NOT PLANNED** where no backlog row names them: check `docs/research/fusion-parity-backlog.md`.

Chunk 6 (items X2 and X5): the Units row's button follows Autodesk's support article "How to change units in Fusion" (the Change Active Units icon shown on hover over Units; S118), and Export DXF on a sketch's right-click is Fusion's route ([A8] in `docs/research/chunk-6-dxf-svg-spec.md`); both are outside the sketcher reference (**UNCONFIRMED**). Since chunk 6b item N26 the dialog lists Fusion's five unit types and has its Set as Default box (backlog P33 built, file schema 10; decision 270); when the box is greyed and that it starts unticked are Confirm row U104 (**UNCONFIRMED**), and a design made by opening a DXF, SVG or STEP file still starts in millimetres (backlog P63, **PLANNED**: Phase 2.5). **BUILT**: `tests/ui/sketch/test_document_units.py` (the button found on the screen's pixels after the hover and not before; centimetres with Set as Default, then a new design in cm), `tests/unit/test_unit_types.py`, `tests/ui/sketch/test_export_dxf.py:89` (the menu's Export DXF clicked); p2c6 step 3 (`handson_out/p2c6/REPORT.md`, local, 2026-11-02); p2c6b step 29 (the five units, Set as Default and Preferences).

## 5. The canvas

The 3D view in the middle (`ViewerWidget`, `jjcad/ui/viewer/widget.py:100`): a `QOpenGLWidget` into which OCCT renders; everything drawn over it (the navigation bar, the marking menu, the command search, the value boxes, the sketch overlay) is an ordinary Qt widget, never a native child window, because that approach failed on Windows in Phase 1 (`widget.py:1-14`; `docs/HANDOFF.md`, "3D canvas").

### 5.1 Mouse and keys on the canvas (`widget.py:16-32`)

| Input | Does |
|---|---|
| middle drag | pan |
| Shift + middle drag | orbit |
| wheel | zoom about the cursor |
| left click | selects the face, edge or vertex under the cursor; Ctrl + click adds it to or removes it from the selection; a click on empty space clears the selection |
| left drag (more than the click slop) | box selection: left-to-right selects what lies fully inside the box, right-to-left (a dashed frame) everything the box touches; Ctrl adds to the selection |
| right click | the marking menu (section 5.4), after selecting the element under the cursor if it was not selected |
| left click on the ViewCube | goes to the ViewCube (section 5.2) |
| Esc | the `select.clear` command: disarms a navigation mode first, then (no sketch tool running) cancels an open command's dialog (X17), then ends a sketch tool with its dialog or clears the selection, never leaving a sketch (`jjcad/plugins/viewer/__init__.py:59-81`) |
| the navigation bar's Orbit, Pan or Zoom mode | the left button then orbits, pans or zooms (F4, F2, F3) |

Inside a sketch the sketch tool sees the left button first (`set_interaction`, `widget.py:38-53`): pan, orbit, the wheel, the navigation modes and the marking menu keep working under a running tool, as in Fusion mid-command; a right click inside a sketch picks sketch items only, never a body element (plan 1.2 departure). Fusion: middle drag, wheel and Shift + middle are the reference's confirmed mouse mapping (**FUSION-REFERENCE §11**); the selection rules are Phase 1's (**UNCONFIRMED**).

### 5.2 The ViewCube

OCCT's `AIS_ViewCube` in the top-right corner of the view, 42 px on a side, 90 px in from the corner, with its axes drawn; a click on a face, edge or corner turns the view there over 0.4 s, animated one step per painted frame so input is never blocked (`jjcad/plugins/viewer/viewcube.py:15-42`). It is a *view decoration* (drawn inside the OCCT view, not a widget). Fusion: the ViewCube (**UNCONFIRMED**, outside the reference).

### 5.3 The navigation bar

A translucent rounded strip at the bottom centre of the canvas (`NavBar`, `jjcad/plugins/viewer/navbar.py:26-79`) with, left to right: Orbit, Pan, Zoom (each a mode button drawn checked while its mode is armed), Fit, Home, a cube button "Standard views" whose menu lists Top, Bottom, Front, Back, Left, Right, Isometric (lines 19-21, 50-63), and a grid button "Grids and Snaps" whose menu holds Grid Settings (lines 22, 64-78; chunk 6b item N20; the dialog is in section 10). Home turns to the isometric home corner and frames the model; in a design with nothing to frame (an empty one, or one whose only geometry is a point) Home shows the default home view, the view the app launches with, the same at every press, Fit leaves the view as it is, and every new design opens on that view, never on the last design's camera (chunk 6b items F12 and N24, decision 249; `Scene.home` and `default_home`, `jjcad/ui/viewer/scene.py:1200-1217`; backlog P28 built; what Fusion's default home view looks like is Confirm row U95, **UNCONFIRMED**; **BUILT**, `tests/ui/sketch/test_chunk6b_empty_home.py`, p2c6b step 19). Fusion: the navigation bar with the same tools and the Display Settings and grid menus; JJ CAD's Grids and Snaps menu holds Grid Settings (chunk 6b item N20, **FUSION-REFERENCE §2.2**, the dialog's details Confirm row U101), the rest of the menu backlog P62, and Display Settings is not built (**UNCONFIRMED**, outside the reference).

### 5.4 The marking menu (right-click)

Fusion's radial menu (`jjcad/ui/marking_menu.py:1-30`): eight items around the point of the right press, one per compass direction, each a registered command, plus a vertical context list under the ring. Two ways to use it: **click** (right-click, then left-click an item; Esc or a click outside closes it) or **gesture** (right-press, drag towards an item past the 24 px dead zone, release). An item is chosen by direction, not by hitting its box. Items whose command does not apply now are drawn dim; clicking one puts the reason in the status bar. The wedges change with the context: inside a sketch the S wedge reads Finish Sketch, and while a tool runs W and E read Cancel and OK (plan 1.2, answer 14). The menu is a child widget of the canvas host, kept inside it near an edge (so near the bottom it may cover the navigation bar until it closes: `docs/status/phase-1.md`, Phase 1 known issues).

<!-- kb:generated start:marking-menu -->
Wedges (clockwise from the top; a later context overrides the wedge):

| Wedge | outside a sketch | a sketch open, no tool running | a sketch tool running |
|---|---|---|---|
| N (top) | Repeat Last (`edit.repeat`) | Repeat Last (`edit.repeat`) | Repeat Last (`edit.repeat`) |
| NE | Fit (`view.fit`) | Fit (`view.fit`) | Fit (`view.fit`) |
| E (right) | Redo (`edit.redo`) | Redo (`edit.redo`) | OK (`sketch.ok_tool`) |
| SE | Look At (`view.look_at`) | Look At (`view.look_at`) | Look At (`view.look_at`) |
| S (bottom) | Delete (`edit.delete`) | Finish Sketch (`sketch.finish`) | Finish Sketch (`sketch.finish`) |
| SW | Isolate (`view.isolate`) | Isolate (`view.isolate`) | Isolate (`view.isolate`) |
| W (left) | Undo (`edit.undo`) | Undo (`edit.undo`) | Cancel (`sketch.cancel_tool`) |
| NW | Home (`view.home`) | Home (`view.home`) | Home (`view.home`) |

Context list, outside a sketch: no entries.

Context list under the ring, a sketch open, no tool running (registration order; an entry whose condition returns False is left out):

| Entry | Command | Shown when | Registered for context |
|---|---|---|---|
| Toggle Driven | `sketch.toggle_driven` | `_has_dimension_selected` | sketch |
| Delete | `edit.delete` | always | sketch |
| Delete Coincident | `sketch.delete_coincident` | `_has_joint_selected` | sketch |
| Add Offset Dimension | `sketch.offset.add_dimension` | `has_offset_badge` | sketch |
| Normal / Construction | `sketch.toggle_construction` | `_has_entity_selected` | sketch |
| Close Spline | `sketch.spline.open_close` | `has_one_spline` | sketch |
| Insert Fit Point | `sketch.spline.insert_fit_point` | `has_one_spline` | sketch |
| Toggle Curvature Display | `sketch.spline.comb` | `has_one_spline` | sketch |
| Activate Curvature Handle | `sketch.spline.curvature_handle` | `on_handle` | sketch |
| Edit Text | `sketch.text.edit` | `has_one_text` | sketch |
| Explode Text | `sketch.text.explode` | `has_one_text` | sketch |
| Horizontal/Vertical | `sketch.constraint.horizontal_vertical` | `_valid_for_selection.<locals>.when` | sketch |
| Coincident | `sketch.constraint.coincident` | `_valid_for_selection.<locals>.when` | sketch |
| Tangent | `sketch.constraint.tangent` | `_valid_for_selection.<locals>.when` | sketch |
| Equal | `sketch.constraint.equal` | `_valid_for_selection.<locals>.when` | sketch |
| Parallel | `sketch.constraint.parallel` | `_valid_for_selection.<locals>.when` | sketch |
| Perpendicular | `sketch.constraint.perpendicular` | `_valid_for_selection.<locals>.when` | sketch |
| Fix/UnFix | `sketch.constraint.fix` | `_valid_for_selection.<locals>.when` | sketch |
| Midpoint | `sketch.constraint.midpoint` | `_valid_for_selection.<locals>.when` | sketch |
| Concentric | `sketch.constraint.concentric` | `_valid_for_selection.<locals>.when` | sketch |
| Collinear | `sketch.constraint.collinear` | `_valid_for_selection.<locals>.when` | sketch |
| Curvature | `sketch.constraint.curvature` | `_valid_for_selection.<locals>.when` | sketch |
| Symmetry | `sketch.constraint.symmetric` | `_valid_for_selection.<locals>.when` | sketch |

Context list under the ring, a sketch tool running (registration order; an entry whose condition returns False is left out):

| Entry | Command | Shown when | Registered for context |
|---|---|---|---|
| Radius/Diameter | `sketch.dimension.radius_diameter` | `_offers.<locals>.when` | sketch_command |
| Driven/Driving | `sketch.dimension.driven` | `_offers.<locals>.when` | sketch_command |
| Pick Circle/Arc Center/Tangent | `sketch.dimension.center_tangent` | `_offers.<locals>.when` | sketch_command |
| Aligned | `sketch.dimension.lock_aligned` | `_offers.<locals>.when` | sketch_command |
| Horizontal | `sketch.dimension.lock_horizontal` | `_offers.<locals>.when` | sketch_command |
| Vertical | `sketch.dimension.lock_vertical` | `_offers.<locals>.when` | sketch_command |
| Diameter to centreline | `sketch.dimension.diametral` | `_offers.<locals>.when` | sketch_command |
| Toggle Driven | `sketch.toggle_driven` | `_has_dimension_selected` | sketch |
| Delete | `edit.delete` | always | sketch |
| Delete Coincident | `sketch.delete_coincident` | `_has_joint_selected` | sketch |
| Add Offset Dimension | `sketch.offset.add_dimension` | `has_offset_badge` | sketch |
| Normal / Construction | `sketch.toggle_construction` | `_has_entity_selected` | sketch |
| Close Spline | `sketch.spline.open_close` | `has_one_spline` | sketch |
| Insert Fit Point | `sketch.spline.insert_fit_point` | `has_one_spline` | sketch |
| Toggle Curvature Display | `sketch.spline.comb` | `has_one_spline` | sketch |
| Activate Curvature Handle | `sketch.spline.curvature_handle` | `on_handle` | sketch |
| Edit Text | `sketch.text.edit` | `has_one_text` | sketch |
| Explode Text | `sketch.text.explode` | `has_one_text` | sketch |
| Horizontal/Vertical | `sketch.constraint.horizontal_vertical` | `_valid_for_selection.<locals>.when` | sketch |
| Coincident | `sketch.constraint.coincident` | `_valid_for_selection.<locals>.when` | sketch |
| Tangent | `sketch.constraint.tangent` | `_valid_for_selection.<locals>.when` | sketch |
| Equal | `sketch.constraint.equal` | `_valid_for_selection.<locals>.when` | sketch |
| Parallel | `sketch.constraint.parallel` | `_valid_for_selection.<locals>.when` | sketch |
| Perpendicular | `sketch.constraint.perpendicular` | `_valid_for_selection.<locals>.when` | sketch |
| Fix/UnFix | `sketch.constraint.fix` | `_valid_for_selection.<locals>.when` | sketch |
| Midpoint | `sketch.constraint.midpoint` | `_valid_for_selection.<locals>.when` | sketch |
| Concentric | `sketch.constraint.concentric` | `_valid_for_selection.<locals>.when` | sketch |
| Collinear | `sketch.constraint.collinear` | `_valid_for_selection.<locals>.when` | sketch |
| Curvature | `sketch.constraint.curvature` | `_valid_for_selection.<locals>.when` | sketch |
| Symmetry | `sketch.constraint.symmetric` | `_valid_for_selection.<locals>.when` | sketch |
<!-- kb:generated end:marking-menu -->

Fusion: the eight-wedge ring with Repeat at N, Redo at E, Undo at W; Fusion's S wedge outside a sketch is Sketch (JJ CAD keeps Delete there, plan 1.2), its context list has Pan/Zoom/Orbit, Isolate and workspace switches (**FUSION-REFERENCE §12**); the NE/SE/SW/NW placements (Fit, Look At, Isolate, Home) and the exact ring with an entity selected are **UNCONFIRMED** (U33, accepted 2026-10-17).

### 5.5 What a sketch draws on the canvas

Inside a sketch the plane gets a grid with brighter in-plane axes (spacing adapting to the zoom from the steps in `jjcad/core/sketch/grid.py:19-20`), and the sketch overlay (`SketchPainter`, `jjcad/plugins/sketch/painter.py:80`) paints over the 3D view every frame: the **badges** (small pictograms beside geometry showing its constraints; since chunk 5 also the **offset badge**, two parallel strokes with a tie midway between a chain and its offset copy, and the **pattern badge**, a grid of dots beside a rectangular pattern's seed or dots on a ring at a circular pattern's centre, `jjcad/core/sketch/badges.py:87-88`), the **hollow dots** at free endpoints (a point that is not joined to anything), the dimension texts, the green check mark that ends a chain, the snap markers and dashed tracking lines, and the glyph beside the cursor that says which constraint a click would write. Since chunk 6b item F24 the same marker and the Coincident glyph also show with no tool running, while a point is dragged within reach of a point it would join if let go there (the drawing tools' 8 px point snap, read from the pointer; none while Ctrl is held; `SketchPainter.drop_items`, `jjcad/plugins/sketch/painter.py:358-368`): letting go there joins the two points with a Coincident that has no badge, in one undo step with the drag, and a join the sketch refuses puts the point back with the reason on the status bar (decision 287; backlog P70 built; Confirm rows U111 to U115, **UNCONFIRMED**; **BUILT**, `tests/unit/sketch/test_drop_join.py`, `tests/ui/sketch/test_chunk6b_drop_join.py`, p2c6b step 35). Chunk 5 added four things the running tool asks for: the **grips**, small amber dots (`theme.SKETCH_HANDLE`, 4.5 px radius, `painter.py:74, 463-468`) that drag a tool's value (Fillet's radius, Offset's distance, Scale's factor, Move/Copy's arrow tips and ring; API 1.10 `SketchTool.handles`): a grip's drag starts only once the pointer has moved past the 3 px click slop, and a press let go within it is a click that picks what lies under the grip, the value unchanged (decisions 71 and 83; [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md) B20); the **highlight**, the piece Trim would remove or Extend would add, in the theme's conflict red (`theme.SKETCH_TRIM_HIGHLIGHT`, `jjcad/ui/theme.py:131`; `painter.py:442-449`; plan departure 39); Move/Copy's **manipulator**, two arrows along the sketch axes and a ring, 2 px wide in the handle amber (`painter.py:451-452, 471-492`; reference §6.7); and the **origin cross**, two 12 px strokes at the sketch origin while it is hovered (the hover colour) or selected (the selection colour) (`painter.py:536-546`; backlog P20 built, reference §2.3). While a pattern dialog is open and its Suppress row is ticked (it is when the dialog opens; backlog P29, chunk 6b item N25) a **check box** sits at each copy, a `CopyCheckBox` (a `QCheckBox` that paints its own square and tick light on a dark edge, decision 127; `pattern_tools.py:52-83`) on the canvas host moved with every painted frame, 10 px right and up from the copy's anchor point (`jjcad/plugins/sketch/pattern_tools.py:44, 86-154`; U38), drawn see-through so a copy under a box still shows and only the tick covers it (decision 73; `SEE_THROUGH_PROPERTY`, `jjcad/ui/theme.py:30, 94`; **BUILT**, `tests/ui/sketch/test_sketch_chunk5_pattern.py:167`). The sketch's own geometry is OCCT presentations coloured by state (`jjcad/ui/viewer/scene.py`; `docs/status/phase-2-chunk-1.md`, chunk 1, "Scene"): under-constrained, constrained, fixed (green), selected, conflicting (red, a JJ CAD theme choice, plan 1.2) and construction dashed. Fusion: **FUSION-REFERENCE §3** (visual states) for the colours' roles and §2.2 for the grid; the values are JJ CAD's (answer 4).

While the Insert SVG dialog is open (chunk 6 item X7) its tool draws the file's geometry as a preview with Move/Copy's **manipulator** at the geometry's centre (the same `manipulator` item, `painter.py:451-452`): the X and Y arrows (60 px) drag X Distance and Y Distance, the ring (44 px, grabbed anywhere round it) Z Angle, and a fourth grip on the image of the geometry box's top right corner drags Scale along the ray from the centre (`InsertSvgTool.handles` and `handle_at`, `jjcad/plugins/sketch/insert_svg_tools.py:165-186`). A drag writes the field's text and the preview is what the fields read, so a drag and the values it shows give one result (Confirm row DX15); the Y arrow dragged up lowers Y Distance, which Fusion counts positive below the origin (DX24). Fusion: the Insert SVG manipulator ([A6] in `docs/research/chunk-6-dxf-svg-spec.md`; outside the sketcher reference, **UNCONFIRMED**). **BUILT**, `tests/ui/sketch/test_insert_svg.py::test_the_manipulator_s_drags_write_the_fields_and_the_same_values_typed_give_the_same_geometry`.

## 6. The right dock

### 6.1 The Command panel

The host for command dialogs (`CommandDialogs`, `jjcad/plugins/shell/command_dialogs.py:44`): with no dialog open, a header reading "No active command", or "No command dialog" while a sketch tool without a dialog runs (chunk 5 item 0, question 3; `command_dialogs.py:37-41`; the running tool is named by its toolbar highlight, Fusion's way), and the body "Pick a command from the toolbar"; with a dialog open, the dialog itself in a scroll area and, under the scrolling part, its OK and Cancel row, always in view (lines 89-120; session 4f fix 1, backlog P19). While a dialog is open the panel's own header is hidden and folds into the dock's title bar: the title reads the dialog's name and the title's X is the dialog's Cancel (tooltip "Cancel"); when the dialog closes the title reads "Command" again and its X hides the dock (decision 62 of 2026-10-27; `dock_title_changed` and `close_from_dock`, lines 47 and 146-152; `jjcad/ui/main_window.py`, `DockTitleBar.show_dialog_title` and `_dock_close_clicked`; **BUILT**, `tests/ui/sketch/test_sketch_chunk5_dialog_fit.py`, `tests/ui/test_regions.py::test_command_dialog_opens_and_closes`). The panel asks for the dialog's whole height when it opens and never for more than the screen gives (lines 166-179). While the dialog needs more than the column can give beside the other docks' least heights, the Sketch Palette is collapsed to its title bar for it and comes back expanded when the dialog closes; a palette the user minimized stays minimized, a dock with no minimize button keeps its rows (Change Parameters is no longer in the column: a dialog of its own since chunk 6b item F10, section 6.3), and a collapse made for a dialog is never saved as minimized (decision 43 of 2026-10-26, Confirm row U71; `jjcad/ui/main_window.py`, `_give_dialog_room` and `_dialog_closed`; **BUILT**, `tests/ui/sketch/test_sketch_chunk5_dialog_fit.py`). At least 260 px wide (line 51).

<!-- kb:generated start:command-dialogs -->
| Dialog | Command | Owner | Factory |
|---|---|---|---|
| Preferences | `app.preferences` | shell | `preferences_dialog` (`jjcad/plugins/shell/preferences_dialog.py:202`) |
| Change Active Units | `document.units` | shell | `units_dialog` (`jjcad/plugins/shell/document_settings.py:133`) |
| Recover Documents | `file.recover` | shell | `recover_dialog` (`jjcad/plugins/shell/recover_documents.py:231`) |
| Keyboard shortcuts | `help.shortcuts` | shell | `ShortcutList` (`jjcad/plugins/shell/shortcut_list.py:19`) |
| Export DXF | `sketch.export_dxf` | sketch | `export_dxf_dialog` (`jjcad/plugins/sketch/export_tools.py:232`) |
| Export SVG | `sketch.export_svg` | sketch | `export_svg_dialog` (`jjcad/plugins/sketch/export_tools.py:347`) |
| Insert DXF | `sketch.insert_dxf` | sketch | `insert_dxf_dialog` (`jjcad/plugins/sketch/insert_tools.py:662`) |
| Insert SVG | `sketch.insert_svg` | sketch | `insert_svg_dialog` (`jjcad/plugins/sketch/insert_svg_tools.py:675`) |
| Mirror | `sketch.mirror.dialog` | sketch | `mirror_dialog` (`jjcad/plugins/sketch/mirror_tools.py:407`) |
| Move/Copy | `sketch.move.dialog` | sketch | `move_dialog` (`jjcad/plugins/sketch/move_tools.py:500`) |
| Offset | `sketch.offset.dialog` | sketch | `offset_dialog` (`jjcad/plugins/sketch/offset_tools.py:457`) |
| Circular Pattern | `sketch.pattern.circular.dialog` | sketch | `circular_dialog` (`jjcad/plugins/sketch/pattern_tools.py:647`) |
| Rectangular Pattern | `sketch.pattern.rectangular.dialog` | sketch | `rectangular_dialog` (`jjcad/plugins/sketch/pattern_tools.py:643`) |
| Scale | `sketch.scale.dialog` | sketch | `scale_dialog` (`jjcad/plugins/sketch/scale_tools.py:280`) |
| Setup Curvature Display | `sketch.spline.comb_setup` | sketch | `comb_dialog` (`jjcad/plugins/sketch/comb_dialog.py:154`) |
| Text | `sketch.text.dialog` | sketch | `new_dialog` (`jjcad/plugins/sketch/text_tools.py:358`) |
| Edit Text | `sketch.text.edit` | sketch | `edit_dialog` (`jjcad/plugins/sketch/text_tools.py:362`) |
| Grid Settings | `view.grid_settings` | viewer | `grid_dialog` (`jjcad/plugins/viewer/grid_settings.py:141`) |
<!-- kb:generated end:command-dialogs -->

The six **modify dialogs** of chunk 5 (Offset, Scale, Move/Copy, Mirror, Rectangular Pattern, Circular Pattern) use the Text dialog's layout: fields in rows at a 24 px pitch (22 px controls 2 px apart: the dialogs set the theme's `COMPACT_ROWS_PROPERTY`, `jjcad/ui/theme.py`, which cuts the fields' and buttons' padding to 1 to 2 px; `ROW_SPACING`; decision 43 made it 28 px, decision 62 24 px), a message line for a refusal that takes no room while it is empty (`MessageLabel`), OK and Cancel under the scrolling part and always in view, the message line with them, so a refusal shows however the form is scrolled (plan departure 42; backlog P19; decision 63 of 2026-10-27: the line sits in the dialog's `button_row` above OK and Cancel, and the Command panel's dock grows by the line's height when it appears, `DockBody.eventFilter` in `jjcad/ui/main_window.py`; **BUILT**, `test_a_refusal_shown_while_the_form_is_scrolled_is_in_view_beside_ok_and_cancel` in the test file below). At 1366 x 768, and at 1024 x 728 simulated on this PC (both 720 px tall to work in), every row of every one of them and OK and Cancel show without scrolling, with the command line strip shown too: the Rectangular Pattern's ten with the palette collapsed to its title bar when the strip is shown, beside the open palette when it is not (session 8b's measure after decision 62; the header fold alone gave 9 of 10 with the strip, so the 24 px pitch was needed; **BUILT**, the test above writes the rows in view to `test-output/dialog_fit.txt` and the right column's screenshot to `test-output/dialog_fit_*.png` on every run, the Actions runner's in its `screenshots-windows` artifact). Each is opened by its tool and is one-shot: OK makes the result and closes it, Cancel, the X in the dock's title or Esc leave the sketch as it was (`jjcad/plugins/sketch/mirror_tools.py:281-375`, `SelectionDialog`, the base the Mirror, Scale, Move/Copy and pattern dialogs share; `offset_tools.py:294-452`). The dialog's active selector (Objects, Mirror Line, Entities, Point, Center Point, a pivot or a point to pick) is drawn pressed with the theme's accent, the others as plain buttons (decision 72, Confirm row U75, **UNCONFIRMED**; `QPushButton:checked`, `jjcad/ui/theme.py:64`; **BUILT**, `tests/ui/sketch/test_sketch_chunk5_mirror.py:95`). Their fields are in section 10's table. Fusion: command dialogs dock on the right and show whole (**FUSION-REFERENCE §5.11** for the Text dialog, **§6.5 to §7** for the modify dialogs' fields and their order; the panel itself is Phase 1, **UNCONFIRMED**).

The **file dialogs** of chunk 6, Insert DXF, Insert SVG, Export DXF and Export SVG (items X4, X5, X7 and X8), share that layout: the 24 px rows, the message line with OK and Cancel under the scrolling part, the panel's X and Esc as Cancel (`COMPACT_ROWS_PROPERTY` in each: `jjcad/plugins/sketch/insert_tools.py:261`, `insert_svg_tools.py:270`, `export_tools.py:85, 255`). One that grows after it opens (Insert DXF's Layers row and missing-units sentence once a file is read, Export DXF's R12 note) asks the window for room again (`MainWindow.refit_command_dialog`, `jjcad/ui/main_window.py:797`; S123 (4)). The four are held to the modify dialogs' fit rules with the command-line strip hidden (**BUILT**, `tests/ui/sketch/test_sketch_chunk5_dialog_fit.py`, their filled-in fit in their own test files); whether each shows whole without a scroll at 1366 x 768 is left to chunk 6's phase-close explore pass (Unknown: check S146 note 3 and decision 171 in `docs/status/phase-2-chunk-6-decisions.md`). **Change Active Units** (item X2) is two rows, Unit Type and Set as Default (a check box, greyed while the chosen unit is already the one new designs start in; chunk 6b item N26), with OK and Cancel (`UnitsDialog`, `jjcad/plugins/shell/document_settings.py:39-115`). Their fields are in section 10's table.

### 6.2 The Sketch Palette

Shown while a sketch is open and hidden on Finish Sketch, with no message (`SketchPalette`, `jjcad/plugins/sketch/palette.py:146-162`); minimized to its title bar rather than closed, like Fusion's (`dock_minimizes`, line 41; departure 36 as changed), and remembered minimized across a restart (`layout_store.py:6-8`). It is also collapsed to its title bar while a command dialog needs its room, and comes back expanded when the dialog closes (section 6.1; decision 43, U71). Its rows, top to bottom (`palette.py:62-101`):

1. **Options** heading.
2. **Linetype**: Normal, Construction, Centerline. Sets the type of new geometry and converts the selection; construction geometry is dashed and never bounds a profile, a centerline is dashed but does (reference §2.1, §2.4; X toggles Normal/Construction, section 9).
3. **Look At**: turns the camera square on to the sketch plane (`sketch.look_at`).
4. One check box per registered palette option, in the order below. Sketch options are saved with the sketch; the two preferences (Auto look at sketch, Edit dimension when created) are saved in `preferences.json`.
5. **Feature Options** heading, then either the text "Feature Options appear while a create tool runs", "<tool> has no other types", or a drop-down of the running tool's group (the rectangles, circles, arcs, polygons or slots): choosing another type starts it in place of the running tool, dropping the picks so far (lines 188-218; departure 15).

<!-- kb:generated start:palette-options -->
| Order | Check box | ID | Owner | Tooltip |
|---|---|---|---|---|
| 0 | Auto look at sketch | `auto_look_at_sketch` | sketch | Face the plane on entering a sketch and restore the camera on Finish (a preference) |
| 0 | Edit dimension when created | `edit_dimension_when_created` | sketch | Open the value box as soon as a dimension is placed (a preference, reference 10.1) |
| 1 | Sketch Grid | `grid` | sketch | Show the grid on the sketch plane (spacing follows the zoom) |
| 2 | Snap to grid | `snap_grid` | sketch | Snap picks to the grid's step (also with the grid hidden); object snaps come first |
| 3 | Show Profile | `show_profile` | sketch | Shade closed profiles; off also skips profile picking |
| 4 | Show Points | `show_points` | sketch | Show the hollow dots at free endpoints |
| 5 | Show Dimensions | `show_dimensions` | sketch | Show sketch dimensions |
| 6 | Show Constraints | `show_constraints` | sketch | Show the constraint badges |
| 7 | Show Construction Geometries | `show_construction` | sketch | Show construction geometry |
<!-- kb:generated end:palette-options -->

<!-- kb:generated start:feature-options -->
Group `arc`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 8 | 3-Point Arc | `arc.3point` | `sketch.arc` |
| 9 | Center Point Arc | `arc.center` | `sketch.arc.center` |
| 10 | Tangent Arc | `arc.tangent` | `sketch.arc.tangent` |

Group `circle`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 3 | Center Diameter Circle | `circle` | `sketch.circle` |
| 4 | 2-Point Circle | `circle.2point` | `sketch.circle.2point` |
| 5 | 3-Point Circle | `circle.3point` | `sketch.circle.3point` |
| 6 | 2-Tangent Circle | `circle.2tangent` | `sketch.circle.2tangent` |
| 7 | 3-Tangent Circle | `circle.3tangent` | `sketch.circle.3tangent` |

Group `polygon`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 11 | Circumscribed Polygon | `polygon.circumscribed` | `sketch.polygon` |
| 12 | Inscribed Polygon | `polygon.inscribed` | `sketch.polygon.inscribed` |
| 13 | Edge Polygon | `polygon.edge` | `sketch.polygon.edge` |

Group `rectangle`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 0 | 2-Point Rectangle | `rectangle` | `sketch.rectangle` |
| 1 | 3-Point Rectangle | `rectangle.3point` | `sketch.rectangle.3point` |
| 2 | Center Rectangle | `rectangle.center` | `sketch.rectangle.center` |

Group `slot`:

| Order | Feature Option | Tool | Command |
|---|---|---|---|
| 14 | Center to Center Slot | `slot.center_to_center` | `sketch.slot` |
| 15 | Overall Slot | `slot.overall` | `sketch.slot.overall` |
| 16 | Center Point Slot | `slot.center_point` | `sketch.slot.center_point` |
| 17 | 3-Point Arc Slot | `slot.3point_arc` | `sketch.slot.3point_arc` |
| 18 | Center Point Arc Slot | `slot.center_point_arc` | `sketch.slot.center_point_arc` |
<!-- kb:generated end:feature-options -->

Fusion: the Sketch Palette's Linetype, Look At, Sketch Grid, Snap, Show Profile, Show Points, Show Dimensions, Show Constraints, Show Construction Geometries and Feature Options (**FUSION-REFERENCE §2.1**; the defaults are U6, **UNCONFIRMED**). Not built: Slice, Show Projected Geometries and 3D Sketch (**PLANNED**: backlog F3, Phase 4); Fusion keeps "Auto look at sketch" and "Edit dimension when created" in Preferences, which JJ CAD's Preferences dialog does not hold yet (it has Default Units alone, section 1.5; the rest **PLANNED**: backlog A1, Phase 14), so both sit in the palette (plan answer 15). The tooltip of Show Dimensions read "nothing to show until chunk 3" until chunk 5 item 0 changed it to "Show sketch dimensions" (`682e490`), as the table above shows.

### 6.3 Change Parameters

Fusion's **Parameters** dialog (`ParametersPanel` in the main window's `dialog` slot, a window of its own over the middle of the canvas, modal: chunk 6b item F10, decision 230; a modeless dock before it) opened by Modify > Change Parameters on the Solid and Sketch tabs. A table with the columns Name, Unit, Expression, Value and Comments (line 80): *user parameters* (named values you add) and *model parameters* (every sketch dimension, as `d1`, `d2` …, renamable) grouped per feature. Buttons: Apply, Add ("A new user parameter: type its name, Tab, its expression"), Delete ("Delete the selected user parameter (refused while an expression uses it)") and OK ("Apply what waits and close the dialog"); Esc and the close button close it too; the Delete key does the same with a row selected; Tab moves between Name, Expression and Comments. While the dialog is open nothing else in the window takes a click or a key (U96). Fusion: Modify > Change Parameters with Favorites, search, sort and CSV (**FUSION-REFERENCE §10.5**; the extras are **PLANNED**, backlog P12).

## 7. The bottom dock

### 7.1 The command line

A 30 px strip above the timeline, hidden until the View menu's Command line entry shows it (`CommandLine`, `jjcad/plugins/shell/command_line.py:70-94`): on the left the running tool's prompt or a message (shortened to the room it has, the whole text in its tooltip), on the right a text field whose placeholder reads "Type a command (L, C, REC, A, D...) or a point (x,y  @dx,dy  @r<angle)" (line 54). Enter reads the line (`jjcad/core/command_line.py`): an alias runs its command, a point goes to the running tool, an empty line is Enter inside a tool or repeats the last command; Esc clears the field and ends a running tool; Up and Down step through what was typed; an error shows in the strip and the status bar for 6 s (lines 42, 56-67, 148-243). The field keeps the keyboard until you click elsewhere, so `s` typed here is an s and opens no search (lines 9-11, 52). Where the keyboard goes is decision 53 (**BUILT**, `tests/ui/sketch/test_sketch_chunk5_keyboard.py`; Confirm row U72, Dwayne's finding F2): at launch the canvas holds it even with the strip shown, and the strip takes it after a click in it or when the View menu turns the strip on; a command typed here that opens no dialog (a draw tool) leaves the typing here; one that opens a dialog gives the dialog the keyboard while it is open, and the dialog gives it back here when it closes (OK, Cancel or Esc); a dialog started from the toolbar, a menu, the S search, a key or the canvas gives it back to the canvas, and a toolbar click never takes it (`CommandLine._run`, `MainWindow.command_dialog_closed`).

<!-- kb:generated start:aliases -->
| Alias (any case) | Runs | Command |
|---|---|---|
| `A` | 3-Point Arc | `sketch.arc` |
| `C` | Center Diameter Circle | `sketch.circle` |
| `D` | Sketch Dimension | `sketch.dimension` |
| `F` | Fillet | `sketch.fillet` |
| `L` | Line | `sketch.line` |
| `M` | Move/Copy | `sketch.move` |
| `O` | Offset | `sketch.offset` |
| `T` | Text | `sketch.text` |
| `AR` | Rectangular Pattern | `sketch.pattern.rectangular` |
| `BR` | Break | `sketch.break` |
| `EL` | Ellipse | `sketch.ellipse` |
| `EX` | Extend | `sketch.extend` |
| `MI` | Mirror | `sketch.mirror` |
| `PO` | Point | `sketch.point` |
| `SC` | Scale | `sketch.scale` |
| `TR` | Trim | `sketch.trim` |
| `ARP` | Circular Pattern | `sketch.pattern.circular` |
| `POL` | Circumscribed Polygon | `sketch.polygon` |
| `REC` | 2-Point Rectangle | `sketch.rectangle` |
| `SPL` | Fit Point Spline | `sketch.spline` |
| `SLOT` | Center to Center Slot | `sketch.slot` |
<!-- kb:generated end:aliases -->

Fusion has no command line; this is a JJ CAD addition after AutoCAD's (**BUILT**, reference §16; plan departures 1 to 3 and 33 to 35; the modify tools' aliases F, TR, EX, BR, O, SC, M, MI, AR and ARP, AutoCAD's names where it has them, are departure 40).

### 7.2 The Timeline

One marker per feature in history order, with the feature's icon and a tooltip "Sketch1 (Sketch)" (`Timeline`, `jjcad/plugins/shell/timeline.py:19-88`); "Empty history" in a new document (line 84). The transport buttons at its left (first, previous, play, next, last) are present but disabled, "(Phase 4)" in their tooltips (lines 28-41). A sketch marker opens **Edit Sketch** on right-click (lines 104-111) and on double-click (lines 113-117). Fusion: the timeline with a sketch feature; Edit Sketch from its right-click (**FUSION-REFERENCE §1**); double-click **UNCONFIRMED** (U2); rollback, reorder and suppress **PLANNED** (Phase 4, `ROADMAP.md`).

## 8. The status bar

Left: messages (a refusal, "Layout reset to the default", "Looking at the selected face"…), shortened to fit the bar with the whole text in a tooltip (`main_window.py:130-134, 170-180`). A new document (New, Open, a STEP, DXF or SVG opened) clears it, a file's "Saved name.jjcad" with it (`document_opened`, lines 154-162; chunk 6b item F7). A running tool's own prompt or refusal goes when the tool ends (U88, chunk 6b item N5). A refusal goes sooner once the field that caused it holds a valid value: a dialog's, the dimension value box's or a tool's box; the table's goes with the next edit taken or when the Parameters dialog closes (decisions 60 and 92, chunk 6b item N11). Any other sketch message (a modify tool's result, "Sketch1 was undone, so the sketch was closed") has no timer: it stays until the next message replaces it or the next command starts, from the toolbar, a key, a choice in the S search (opening the box starts nothing, decision 92), the strip, the marking menu or a double-click on the canvas (decision 57, Dwayne's finding F5; `show_until_next_command` and `command_started`, lines 136-146, the second called through `command_starting`, line 868, from `Session.invoke`, `jjcad/core/session.py:101-103`; the sketch's `_status`, `jjcad/plugins/sketch/controller.py:74-84`); ending a tool from inside it starts no command, so Enter, Esc and the marking menu's OK and Cancel leave the message shown (decisions 77(c) and 85: `sketch.accept`, `select.clear`, `sketch.ok_tool` and `sketch.cancel_tool` register with `within_command=True`, API 1.10; **BUILT**, `tests/ui/sketch/test_sketch_chunk5_status.py:102, 300`); the other messages go after a few seconds. At launch it reads `JJ CAD <version>` (`main_window.py:448`). Right, permanent labels, left to right (`jjcad/ui/viewer/widget.py:167-171`; `main_window.py:726-767`; a label joins at the right end when its key is first set, `main_window.py:735`, so the sketch's label, first set when a sketch opens, sits after the renderer):

| Label | Key | Text |
|---|---|---|
| the selection | `selection` | Fusion's "<n> <type> selected" with Autodesk's type names: "1 Face selected", "2 Edges selected", "1 Body selected", "1 Sketch selected" (a Browser row), "3 objects selected" for more than one type, or the sketch's selection while a sketch is edited ("1 Sketch Line selected"); never an element's own name (chunk 6b item F7, Confirm row U94; `jjcad/core/selection.py:63-89`; `jjcad/plugins/sketch/controller.py:795-800`) |
| the frame rate | `fps` | hidden until View > Frame rate or the benchmark |
| the renderer | `renderer` | the OpenGL renderer's name: NVIDIA on Dwayne's PC, Mesa llvmpipe on the Actions runner |
| the **degrees of freedom** label | `sketch` | at the far right while a sketch is open: "Sketch1: Fully constrained", "Sketch1: 3 degrees of freedom" (how many ways the geometry can still move), "Sketch1: Over-constrained: d3 conflicts with d1" or a degenerate-geometry message (`jjcad/core/sketch/solve.py:65-75`; the key `STATUS_KEY`, `controller.py:59`) |

A Cancel button appears at the left of the labels while a STEP file is being read (`file_commands.py:28, 112-145`). Fusion: Fusion has no numeric degrees-of-freedom readout; the label is a JJ CAD addition (**BUILT**, reference §16, plan 1.2); the rest is **UNCONFIRMED**.

## 9. Keyboard

### 9.1 Shortcuts

Every command that declares a key gets a window-wide binding, so the key works wherever the focus is inside the window except in a text field, where typing and the field's own Esc, Enter, Ctrl+Z and Ctrl+Y stay with the field (`ShortcutBinder` and `TextEntryGuard`, `jjcad/ui/shortcuts.py`); the command line strip's field keeps Ctrl+Z and Ctrl+Y only while text is typed in it, and empty leaves them to Undo and Redo (decision 64 of 2026-10-27, Confirm row U74; `UNDO_WHEN_EMPTY_PROPERTY`; **BUILT**, `tests/ui/sketch/test_sketch_chunk5_keyboard.py`, `test_ctrl_z_and_ctrl_y_in_an_empty_strip_undo_and_redo_the_sketch_and_with_text_typed_the_text`). The first registration of a key wins; a later one is logged and listed as a conflict (lines 116-135). The list below is the binding order.

<!-- kb:generated start:shortcuts -->
| Key | Command | ID | Category | Owner | State |
|---|---|---|---|---|---|
| Ctrl+N | New | `file.new` | File | shell | bound |
| Ctrl+O | Open | `file.open` | File | shell | bound |
| Ctrl+S | Save | `file.save` | File | shell | bound |
| Ctrl+Shift+S | Save As | `file.save_as` | File | shell | bound |
| Ctrl+Z | Undo | `edit.undo` | Edit | shell | bound |
| Ctrl+Y | Redo | `edit.redo` | Edit | shell | bound |
| Del | Delete | `edit.delete` | Edit | shell | bound |
| Ctrl+/ | Keyboard shortcuts | `help.shortcuts` | Help | shell | bound |
| S | Command search | `help.search` | Help | shell | bound |
| L | Line | `sketch.line` | Sketch | sketch | bound |
| R | 2-Point Rectangle | `sketch.rectangle` | Sketch | sketch | bound |
| C | Center Diameter Circle | `sketch.circle` | Sketch | sketch | bound |
| Return | Accept | `sketch.accept` | Sketch | sketch | bound |
| D | Sketch Dimension | `sketch.dimension` | Sketch | sketch | bound |
| X | Normal / Construction | `sketch.toggle_construction` | Sketch | sketch | bound |
| T | Trim | `sketch.trim` | Sketch | sketch | bound |
| O | Offset | `sketch.offset` | Sketch | sketch | bound |
| M | Move/Copy | `sketch.move` | Sketch | sketch | bound |
| F6 | Fit | `view.fit` | View | viewer | bound |
| F4 | Orbit | `view.orbit` | View | viewer | bound |
| F2 | Pan | `view.pan` | View | viewer | bound |
| F3 | Zoom | `view.zoom` | View | viewer | bound |
| Ctrl+1 | Front | `view.front` | View | viewer | bound |
| Ctrl+2 | Back | `view.back` | View | viewer | bound |
| Ctrl+3 | Left | `view.left` | View | viewer | bound |
| Ctrl+4 | Right | `view.right` | View | viewer | bound |
| Ctrl+5 | Top | `view.top` | View | viewer | bound |
| Ctrl+6 | Bottom | `view.bottom` | View | viewer | bound |
| Ctrl+7 | Isometric | `view.iso` | View | viewer | bound |
| Esc | Clear selection | `select.clear` | Select | viewer | bound |

Keys work anywhere in the window except inside a text field (`jjcad/ui/shortcuts.py`, `TextEntryGuard`).
<!-- kb:generated end:shortcuts -->

Inside a sketch, Shift held forces the midpoint snap and makes a Line tangent to a clicked circle, and Ctrl held suppresses snapping and inference (reference §11; `jjcad/core/sketch/snaps.py`); Tab and Shift+Tab move between value boxes (section 9.3); Del deletes the selection; Enter ends the running tool (`sketch.accept`, bound to Return). Fusion: L, R, C, D, X, T (Trim), O (Offset), M (Move/Copy), S, Esc, Enter, Tab, Del, Ctrl+Z/Y are the confirmed sketch keys and all are bound (**FUSION-REFERENCE §11**; T, O and M since chunk 5, `jjcad/plugins/sketch/__init__.py:558, 568, 584`); the T *alias* on the command line is Text, the T *key* is Trim. P, I and E are **PLANNED** (Phase 4; backlog F1, F4, F7); F2/F3/F4, Ctrl+1 to 7, F6 and Ctrl+/ are Phase 1 choices (**UNCONFIRMED**, see 08).

An undo or a redo that takes a selected element away (Ctrl+Z on the step that made a selected sketch, body or face) takes it out of the selection, and the status bar's selection label goes with it; a redo brings the element back unselected (chunk 6b item F5, decision 205; `Session._history_changed`, `jjcad/core/session.py:161-169`; no Autodesk page read on it, Confirm row U90, **UNCONFIRMED**; **BUILT**, `tests/ui/sketch/test_chunk6b_selection.py`, p2c6b step 11).

### 9.2 The S command search

S anywhere outside a text field opens a 320 px box over the canvas near the pointer with the keyboard in its field (`CommandSearch`, `jjcad/ui/command_search.py:1-14, 27-28`): typing filters every visible command by label, ID and category, up to eight rows; Enter runs the highlighted one, Up and Down move the highlight, a click runs a row, Esc or the focus leaving closes it; a command that does not apply now is listed grey and running it puts the reason in the status bar. Hidden commands (menu-only entries) are not listed. Fusion: the S shortcuts toolbox (**FUSION-REFERENCE §11**).

### 9.3 Value boxes

The small text boxes beside the cursor while a create tool or the Dimension tool runs (`ValueBox`, `jjcad/ui/value_box.py:1-21`): a box opens with its text selected and the keyboard in it, so typed digits replace the value with no click; **Enter** commits, **Esc** cancels and leaves the sketch alone, **Tab** moves to the next box and, only when something was typed, locks the value (a padlock is drawn beside the box), **Shift+Tab** moves back, **Ctrl+Z** undoes the typing. A typed value becomes a *driving dimension* (one that sets the geometry); a value merely clicked makes none (reference §4, §14.4). Which boxes each tool shows is in [03-command-reference-b.md](03-command-reference-b.md). Fusion: **FUSION-REFERENCE §4, §10.1**; the first box highlighted and Shift+Tab reversing are U9 and U10 (**UNCONFIRMED**, accepted at the chunk 3 check).

A box's caption (Length, Angle...) stands left of its box, over the cursor's own column below it; since chunk 6 a click on a caption goes through to the canvas, so the point is placed where clicked (S145, found by p2c6's real-input runs, which lost the card holder's notch twice; `WA_TransparentForMouseEvents`, `jjcad/ui/value_box.py:62`; **BUILT**, `tests/ui/sketch/test_sketch_chunk3_tool_boxes.py::test_a_click_on_a_box_caption_reaches_the_canvas_so_a_short_line_drawn_straight_down_ends_where_clicked`; reference §5.1).

## 10. Dialogs and prompts

| Dialog | When | Buttons and text | Code |
|---|---|---|---|
| Unsaved changes | New, Open or closing the window with unsaved changes | "Save changes to name.jjcad?" with Save (default), Don't Save, Cancel (Esc) | `confirm_close`, `jjcad/plugins/shell/file_commands.py:39-67` |
| Open | Ctrl+O | the native file dialog titled "Open"; its first filter, "All supported files", takes JJ CAD projects, STEP, DXF and SVG together, then one filter each | `file_commands.py:87`; `open_filter`, lines 75-80 |
| Save project as | Ctrl+Shift+S, or Save on a document with no file | the native file dialog titled "Save project as" | `file_commands.py:236` |
| Cannot open STEP file / Save failed / Import running | a STEP read fails; a save fails; a second STEP is opened while one is still being read | a plain message | `file_commands.py:137, 160, 216` |
| Cannot open file | a file named on the command line cannot be opened | the path and the reason | `jjcad/ui/app.py:42-59` |
| JJ CAD crashed | an unhandled error | the error and where the crash report was written | `jjcad/ui/app.py:32-39` |
| Over-constrained sketch | a dimension that would over-constrain the sketch | Fusion's words since Phase 2.5 item E9: "This dimension would over-constrain the sketch. Create a Driven dimension instead?" with Create driven, Cancel | `jjcad/plugins/sketch/controller.py:52-53, 544-566` |
| Text / Edit Text | the Text tool after its two corner clicks; Edit Text | in the Command panel: String (several lines), Font (an editable list of the installed fonts), Bold and Italic, Height, Spacing % (of the height), Flip H and Flip V, Horizontal and Vertical alignment, Angle, a message line, then OK and Cancel always in view | `TextDialog`, `jjcad/plugins/sketch/text_tools.py:158-262` |
| Offset | O, or the Modify panel's Offset | in the Command panel: Sketch curves (the picked chain), Offset position (the distance; a negative value changes side), Direction (One Side, Two Sides, Symmetric), Flip, a message line, then OK and Cancel always in view | `OffsetDialog`, `jjcad/plugins/sketch/offset_tools.py:294-452` |
| Scale | the Modify panel's Scale | in the Command panel: Entities, Point (the scale centre), Scale Factor (a plain number or an expression without a unit), a message line, OK and Cancel (U21's labels) | `ScaleDialog`, `jjcad/plugins/sketch/scale_tools.py:228-275` |
| Move/Copy | M, or the Modify panel's Move/Copy | in the Command panel: Move Object, Move Type (Free Move, Translate, Rotate, Point to Point, Point to Position), then by type Set Pivot, X Distance, Y Distance, Angle, Origin Point, Target Point, X Position, Y Position (U67), Create Copy, a message line, OK and Cancel | `MoveDialog`, `jjcad/plugins/sketch/move_tools.py:356-481` |
| Mirror | the Create panel's Mirror | in the Command panel: Objects, Mirror Line (a straight line, normal or construction), a message line, OK and Cancel | `MirrorDialog`, `jjcad/plugins/sketch/mirror_tools.py:378-404` |
| Rectangular Pattern | the Create panel's Rectangular Pattern; a double-click on a pattern badge to edit | in the Command panel: Objects, Direction 1 and Direction 2 (the sketch axes, or a picked line), Distance Type (Extent, Spacing), per direction Quantity, Distance and Direction Type (One Direction, Symmetric), Suppress (a check box, ticked when the dialog opens; backlog P29), a message line, OK and Cancel; a check box at each copy on the canvas while Suppress is ticked (U38); opens with Quantity 3, Distance 10 mm, Extent, One Direction (U60) | `RectangularPatternDialog`, `jjcad/plugins/sketch/pattern_tools.py:507-565` |
| Circular Pattern | the Create panel's Circular Pattern; a double-click on its badge to edit | in the Command panel: Objects, Center Point (any point, the sketch origin included), Angular Spacing (Full, Angle, Symmetric), Quantity, Total Angle (shown for Angle and Symmetric), Suppress, a message line, OK and Cancel; the check boxes as above; opens with Full and Quantity 3, Total Angle 90 once Angle or Symmetric is chosen (U60) | `CircularPatternDialog`, `pattern_tools.py:568-622` |
| Keyboard shortcuts | Ctrl+/ or the Help button | in the Command panel: a filter and the list (section 1.4) | `jjcad/plugins/shell/shortcut_list.py` |
| Change Active Units | the ruler button on the Browser's Units row (shown on hover), or "Change Active Units" in the S search | in the Command panel: Unit Type (Centimeter, Millimeter, Meter, Inch, Foot; the document's unit selected), Set as Default (a check box: the chosen unit becomes the one new designs start in; greyed while it already is), OK and Cancel; Esc cancels; OK is one undo step, "Change Active Units to in" | `UnitsDialog`, `jjcad/plugins/shell/document_settings.py:39-115` |
| Preferences | the Profile button's menu at the app bar's right end (section 1.5) | in the Command panel: the page "Default Units: Design" with the list "Default units for a new design" (Centimeter, Millimeter, Meter, Inch, Foot; the unit new designs start in selected), then Apply (writes and stays), OK (writes and closes) and Cancel; Esc cancels; a preference, so the open design is not changed | `PreferencesDialog`, `jjcad/plugins/shell/preferences_dialog.py:37-115` |
| Grid Settings | the navigation bar's Grids and Snaps button, then Grid Settings (section 5.3) | in the Command panel: Adaptive or Fixed (radio buttons, Adaptive at first), Major Grid Spacing (a length, a plain number read in the document's unit; 10 mm at first) and Minor Subdivisions (1 to 100; 5 at first), both greyed unless Fixed is chosen, a message line for a major spacing that is not a length or is out of range, OK and Cancel; Esc cancels; OK keeps the settings as app-wide preferences and the sketch grid redraws | `GridSettingsDialog`, `jjcad/plugins/viewer/grid_settings.py:44-139` |
| Setup Curvature Display | Toggle Curvature Display on a spline's right-click, when it turns the comb on | in the Command panel: Density (the comb's teeth along the spline, 2 to 100) and Scale (0.1 to 10; 1 at first), each change shown on the comb at once, OK (keeps the comb) and Cancel; Cancel and Esc turn the comb off and put its settings back | `CombDialog`, `jjcad/plugins/sketch/comb_dialog.py:31` |
| Insert DXF | the Insert panel's Insert DXF, on the Sketch tab or the Solid tab | in the Command panel: Plane/Sketch (the active sketch's name, greyed, or "<sketch>'s plane" for One Sketch per Layer; with no sketch active "Select" while an origin plane or a planar face is clicked, then "XY plane" or "Planar face"), DXF File ("Select DXF File..."), Insert Mode (Single Sketch, One Sketch per Layer), Units (mm, cm, m, in, ft, set to the file's unit; a unit outside them added by its name) with "The selected DXF file does not contain units information. The design's units will be used." under it for a file with none, X Distance and Y Distance (in the document unit; Y positive above the origin), Layers (once a file is read: each layer that holds geometry, ticked, with its count, "OUTLINE (7)"; six rows, then it scrolls), a message line, OK and Cancel; no rotation (DX8) | `InsertDxfDialog`, `jjcad/plugins/sketch/insert_tools.py:255-649` |
| Insert SVG | the Insert panel's Insert SVG, on the Sketch tab or the Solid tab | the native "Select SVG File" dialog first; then in the Command panel: Plane/Sketch (as Insert DXF's), SVG File (the file's name; a click chooses again), X Distance (positive right), Y Distance (positive below the origin), Z Angle (degrees, positive clockwise), Horizontal Flip and Vertical Flip (check boxes), Scale (1; a plain number or an expression), a message line, OK and Cancel; the preview and the manipulator on the canvas (section 5.5) | `InsertSvgDialog`, `jjcad/plugins/sketch/insert_svg_tools.py:261-661` |
| Export DXF | File > Export DXF, or Export DXF on a sketch row's right-click in the Browser | in the Command panel: Sketch (File's route only), Unit (mm, cm, m, in, ft; the document's unit selected), Visible Geometry: Points, Projected Geometry (greyed until Phase 4) and Construction Geometry, all three ticked, Version (R2010, R12; R12 shows "R12 carries no units: the numbers are in <unit>. Ellipses, splines and text curves become polylines within 0.1 mm."), a message line, OK and Cancel; OK then opens the native save dialog titled "Export DXF" | `ExportDxfDialog`, `jjcad/plugins/sketch/export_tools.py:79-232` |
| Export SVG | File > Export SVG | in the Command panel: Sketch, Construction Geometry (unticked; its tooltip says points are never written), a message line, OK and Cancel; OK then opens the native save dialog titled "Export SVG" | `ExportSvgDialog`, `export_tools.py:248-346` |
| Select DXF File / Select SVG File / the export save dialogs | the file rows of Insert DXF and Insert SVG; OK in Export DXF and Export SVG | the native open or save dialog of that title, filtered to `*.dxf` or `*.svg`; a save dialog starts in the document's folder (else the home folder) with the sketch's name, a name typed without an extension gets `.dxf` or `.svg`, and a cancelled save ends the command, writing nothing | `insert_tools.py:405`; `insert_svg_tools.py:419`; `export_tools.py:200, 314` |
| Cannot open DXF file / Cannot open SVG file | Open of a `.dxf` or `.svg` that cannot be read or holds nothing a sketch can hold | a warning naming the file and the reason ("<name> could not be read: it is not a DXF file, or it is damaged."); the open document stays | `insert_tools.py:167`; `insert_svg_tools.py:101` |
| Command failed | a command raises an error | the command's ID and the error | `run_safely`, `jjcad/api/ui.py:43-57` |

A *driven dimension* is a reference measure drawn in parentheses that follows the geometry instead of setting it (reference §10.3); a *driving* one sets it. `fx:` before a dimension's text means its value comes from an expression or a parameter (reference §10.4).

Fusion: the over-constraint refusal and the driven downgrade are Fusion's rules with JJ CAD's plain-English texts (**FUSION-REFERENCE §9.3, §10.1**; U26 texts **UNCONFIRMED**); the Text dialog's fields follow Fusion's (**FUSION-REFERENCE §5.11**; Spacing's base is departure 32(b)); the six modify dialogs' fields and their order follow Fusion's (**FUSION-REFERENCE §6.5, §6.6, §6.7, §7**), their layout in the Command panel is departure 42, and the rows the Move/Copy dialog shows per type (U67), the opening values of the pattern dialogs (U60) and Scale's labels (U21) are **UNCONFIRMED**; the file prompts are Phase 1 (**UNCONFIRMED**).

Fusion, for chunk 6's dialogs: the fields of Insert DXF and Insert SVG, their names and their signs are Autodesk's help ([A2] [A3] [A5] and [A6] [A7] in `docs/research/chunk-6-dxf-svg-spec.md` section 1; note that Insert DXF counts Y Distance positive above the origin and Insert SVG positive below, as the two help pages do), Export DXF's Unit and Visible Geometry boxes are [A8] [A9], and Change Active Units' Unit Type is Autodesk's support article (S118), all outside the sketcher reference (**UNCONFIRMED**); what no Autodesk page settles is a Confirm row (DX1, DX8, DX10, DX15, DX19, DX21, DX23 to DX25, that file's section 4); Export DXF's Sketch row and Version, the layers' counts, the status-bar summaries and the whole Export SVG dialog are JJ CAD additions (its section 5; S129 note 5, S130 (5) and (7)); Projected Geometry stays greyed until projected geometry exists (**PLANNED: Phase 4**).

Fusion, for chunk 6b's dialogs: Preferences' Default Units > Design with its Apply and OK is Autodesk's support article (decision 270), and Change Active Units' five unit types and Set as Default are the API guide's picture (S135); where those stop is Confirm row U104. Grid Settings, Adaptive or Fixed with a major spacing and subdivisions, is Autodesk's grid spacing article (**FUSION-REFERENCE §2.2**); its labels, its opening values and where the settings are kept are U101. Setup Curvature Display's Density and Scale are Autodesk's words; when the dialog opens, Scale's range and what Cancel does are U99. The pattern dialogs' Suppress is Autodesk's (backlog P29 built); that it starts ticked is U103. The Parameters dialog as a modal window is decision 230; what Esc and its close button do with edits that wait is U96. Each of these rows is **UNCONFIRMED**.

## 11. Preferences and files the UI keeps

- `layout.json` in the app data folder: the window frame, the screen, the dock state, the hidden and the minimized docks (`jjcad/ui/layout_store.py:1-23`).
- `preferences.json` beside it: `auto_look_at_sketch`, `edit_dimension_when_created`, `show_command_line`, Grid Settings' `grid_mode`, `grid_major_mm` and `grid_subdivisions` (chunk 6b item N20) and `default_design_unit`, the unit a new design starts in (item N26) (`jjcad/core/preferences.py`; `jjcad/plugins/sketch/__init__.py:323-332`; `jjcad/plugins/shell/command_line.py:36`).
- A rotating log and crash reports in the same folder (`jjcad/core/logging_setup.py`); the `JJCAD_DATA_DIR` variable moves the folder (the tests use it, `tests/conftest.py:132-134`).

Fusion: Preferences > General > Design holds Auto look at sketch, Auto hide sketch on feature creation, auto-project and Edit dimension when created (**FUSION-REFERENCE §13**); JJ CAD's Preferences dialog (section 1.5; chunk 6b item N26, decision 270) holds Default Units > Design alone so far, and these preferences join it with backlog A1 (**PLANNED**: Phase 14).
