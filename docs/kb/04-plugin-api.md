# The plugin API

**Who this is for:** anyone adding a command, a tool, a panel or a whole module to JJ CAD, inside the repo or as a separate add-on.
**Read this when:** you write or change a plugin, or you need to know what each API version added and where it lives.

Back to [INDEX.md](INDEX.md). Related: [01-architecture.md](01-architecture.md) (the layers and the startup), [02-ui-map.md](02-ui-map.md) (where registrations appear on screen), [03-command-reference-a.md](03-command-reference-a.md) section 4 (the sketch tables a sketch plugin extends), [09-testing-and-verification.md](09-testing-and-verification.md) (how tests are written), [10-glossary.md](10-glossary.md).

Everything on this page is **BUILT** at API 1.17.0 unless it says otherwise; the evidence is the API test modules named in section 2. Each claim names its file and line, read at `phase-2-chunk-6b @ a6bc382` (2026-11-14). The tables between `kb:generated` markers are written by `python tools/kb_gen.py` from `jjcad.api` itself.

A *plugin* (Fusion and the roadmap also say *add-on*) is a Python package that adds things to JJ CAD: feature types, commands, toolbar buttons, docks, sketch tools, snaps and so on. Every built-in tool is a plugin too: the four in `jjcad/plugins/` (`shell`, `viewer`, `solid`, `sketch`) register through the same `PluginContext` a third party gets (`CLAUDE.md`, rule 2; `jjcad/core/registry.py:1-11`). One difference is recorded in [01-architecture.md](01-architecture.md) section 1: the built-in plugins' helper code also imports `jjcad.core` and `jjcad.ui` directly.

## 1. The version

<!-- kb:generated start:api-version -->
`jjcad.api.API_VERSION` = `1.41.0`, `API_MAJOR` = `1` (`jjcad/api/__init__.py`).
<!-- kb:generated end:api-version -->

**Versioning and deprecation** (`CLAUDE.md`, rule 7; `jjcad/api/__init__.py:282-283`): semantic versioning; anything removed is first deprecated for one major version. Every change so far added something, so every release from 1.0 to 1.17 is a minor version and nothing has been deprecated or removed (a search of `jjcad/` for "deprecat" finds only that docstring line). The loader checks the *major* version only: a plugin whose `api_major` differs from `API_MAJOR` is refused with the reason (`jjcad/core/plugins.py:74-77`; `tests/unit/test_plugins.py::test_api_version_mismatch_is_refused`). There is no minor-version check: a plugin written for 1.10 that loads into a 1.9 build fails when it calls a method that build lacks (read from the code: `load_module`, `plugins.py:69-87`, has no other version test). **BUILT**, API 1.24 (Phase 2.5 item E4): the first change of major 1 that is not an addition. A plugin whose `activate` leaves a command with no permission class, or with one that is not a class, is refused whole (`plugin.command.unclassed`; `PluginManager.load_module`), where API 1.0 to 1.23 loaded it; a command needs `permission=` (and `kind=`) in `register_command` or a row in `describe_commands`. Taken on item E4's own words, since no add-on exists outside this repository; S54 of `docs/status/phase-2-5-decisions.md` records it as an exception to rule 7, confirmed by decision 322 (`tests/unit/test_permission_classes.py::test_a_command_with_no_class_cannot_be_registered_and_every_registered_one_carries_one_of_the_five`).

## 2. What each version added

From the version history in `jjcad/api/__init__.py:18-280`, which is the canonical list; this table only says where each piece lives and where it was recorded.

| Version | Added (short) | Where in the code | Recorded in | API tests |
|---|---|---|---|---|
| 1.0.0 | feature types and commands | `PluginContext.register_feature`, `register_command` (`api/__init__.py:433-475`) | Phase 0 | `tests/unit/test_plugins.py` |
| 1.1.0 | `Session`; icon, tooltip and shortcut on commands; workspaces, toolbar tabs, panels, panel items, regions, command dialogs | `api/__init__.py:477-543`; `jjcad/core/session.py` | `docs/status/phase-1.md`, Phase 1 decisions, "Plugin API 1.1.0" | `tests/unit/test_registry_ui.py` |
| 1.2.0 | view decorations (things drawn inside the 3D view, the ViewCube); `Session.view` | `register_view_decoration` (`api/__init__.py:652-661`) | Phase 1 decisions, "1.2.0" | `tests/unit/test_registry_ui.py`; `tests/ui/test_viewer.py::test_viewcube_is_drawn_top_right_and_click_changes_the_view` |
| 1.3.0 | a dropdown menu beside a panel button; the viewer's selection filter, thumbnail, benchmark | `add_to_panel(dropdown=)` (`api/__init__.py:494-527`) | Phase 1 decisions, "1.3.0" | `tests/unit/test_registry_ui.py` |
| 1.4.0 | window-wide shortcuts; toggle commands with a tick; menu-only buttons; close checks | `register_command(checked=)`, `add_to_panel(menu_only=)`, `register_close_check` (lines 545-548) | Phase 1 decisions, "1.4.0" | `tests/ui/test_shortcuts.py`, `test_menu_ticks.py`, `test_unsaved.py` |
| 1.5.0 | `enabled`, `hidden`, `repeatable`, `dynamic_label` on commands; marking-menu wedges; `Session.last_command` | `register_marking_menu_item` (lines 556-565) | Phase 1 decisions, "1.5.0" | `tests/unit/test_api_1_5.py` |
| 1.6.0 | sketch mode: `Session.mode`, `active_sketch`, the `mode` event, `contexts()`; contextual toolbar tabs with a finish button; sketch tools; canvas overlays; the context list under the marking menu; `Session.ui.set_status`; `Session.preferences`; `jjcad.api.sketch` | `register_toolbar_tab(context=, finish_command=)` (lines 481-489), `register_sketch_tool` (635-643), `register_canvas_overlay` (645-650) | `docs/status/phase-2-chunk-1.md`, chunk 1, "API 1.6" (`7c1d590`) | `tests/unit/test_api_1_6.py` |
| 1.7.0 | the sketch selection; constraint tools by spec; `when=` on context-list entries; Sketch Palette check boxes | `register_sketch_constraint` (lines 567-573), `register_palette_option` (627-633) | `docs/status/phase-2-chunk-2.md`, chunk 2 build state (`32a71cc`, `5c625f0`) and decisions | `tests/unit/test_api_1_7.py` |
| 1.8.0 | dimension types; the expression evaluator and parameter commands; the create tools' value boxes (`ToolValueBoxes`, `ValueField`); the sketch axes as references; `SetModelParameterExpression` | `register_sketch_dimension` (lines 575-582); `jjcad.api.sketch` | `docs/status/phase-2-chunk-3.md`, chunk 3 build state (`37090c1`) and decisions | `tests/unit/test_api_1_8.py` |
| 1.9.0 | entity types (`EntitySpec`); snap finders; tool sub-types (Feature Options); a count field; command-line aliases; `typed_point` and `prompt()` on sketch tools; renaming a model parameter; a dialog's `button_row`; the sketch origin `ORIGIN` (schema 5) | `register_sketch_entity` (lines 584-590), `register_snap` (592-607), `register_tool_subtype` (609-617), `register_command_alias` (619-625); `register_command_dialog`'s `button_row` (535-543) | `docs/status/phase-2-chunk-4.md`, chunk 4 build state (`31d7744`, `be5fbce`, `403988f`, item 13) and `docs/status/phase-2-chunk-4-decisions.md` (session 4f fix 1, session 4g fix 6) | `tests/unit/test_api_1_9.py` |
| 1.10.0 | the modify tools (Phase 2 chunk 5): `Constraint.params` and the composite types `offset` and `pattern` (schemas 6 to 8); the modify operations' modules through `jjcad.api.sketch` (`geometry2d`, `modify`, `offset`, `mirror`, `pattern`, `scale`, `relocate`, `move` with `MoveSpec`, `MoveResult`, `MOVE_TYPES`); the `Sketch` operations `split_entity`, `trim_entity`, `extend_entity`; the `SketchEditor` operations `trim`, `extend`, `break_at`, `fillet`, `offset`, `mirror`, `pattern`, `scale`, `move`, each one `EditSketch` commit, with their refusals and previews; the backend's `hold_entity` and `residuals`; a sketch tool's grips (`handles`, `drag_handle`, `handle_at`); the rubber-band kinds `highlight` and `manipulator`; the modify dialogs in the Command panel; the ten commands with keys T, O and M and the aliases F, TR, EX, BR, O, SC, M, MI, AR, ARP | `jjcad/api/sketch.py` (the imports and `__all__`); `SketchTool.handles`, `drag_handle`, `handle_at` and `HANDLE_PIXELS` (`jjcad/plugins/sketch/tools.py`); `SketchEditor` (`jjcad/core/sketch/editor.py`, the chunk 5 section); the painter's `highlight` and `manipulator` kinds (`jjcad/plugins/sketch/painter.py`); `register_command(within_command=True)`, a command that acts inside the running command (the sketch's Enter, `sketch.accept`) and so leaves a message shown until the next command on the status bar (`jjcad/core/session.py`, `Session.invoke`; chunk 5 session 8d, decision 77(c)); Esc (`select.clear`) and the marking menu's OK and Cancel (`sketch.ok_tool`, `sketch.cancel_tool`) register with it too since session 8f (decision 85) | `docs/status/phase-2-chunk-5.md` (the session hand-offs' "API 1.10 additions" lists) and `docs/PHASE2-PLAN.md`, chunk 5 section (c) | `tests/unit/test_api_1_10.py`; `within_command`: `tests/ui/sketch/test_sketch_chunk5_status.py:102, 300` |
| 1.11.0 | the state dump (Phase 2 chunk 6 item T1): `state_dump(session)`, the session's state as one versioned JSON-ready dict keyed by stable IDs (lengths in mm, `app.api` the API version), and `STATE_SCHEMA` (`"jjcad.state/1"`); the app keeps it in the file `JJCAD_STATE_DUMP` names, for test tooling, with no on-screen control (decision 108). Chunk 6's importers and exporters took the same minor version: `SetDocumentUnit(document, unit)` and the command `document.units` (Change Active Units, item X2: the display unit as one undo step, every plain number an expression reads in the document unit written in the old unit first, so no length changes); `register_file_opener(id, label, patterns, callback)` with its record `FileOpenerSpec`, a file type File > Open and a file named at launch also take, its patterns matched whatever the case (`*.dxf`, item X4; `*.svg`, item X7); `AddFeatures(document, features, label)`, several features as one undo step (Insert DXF's One Sketch per Layer); `UndoStack.last` and `UndoStack.withdraw(command)`, with `Session.withdraw(command, dirty)`, the last step undone and forgotten with no redo and the changed flag put back (Insert SVG's sketch on a picked plane, item X7); `jjcad.api.sketch.geometry2d.angle_at(arc, u)`, and `geometry2d`'s parameter along an arc turning right (a negative sweep) read from its start the way it turns, a fix (item X12, S152, S155); `geometry2d.Crossing.touch` (the curves only touch there) and `geometry2d.end_points(curve)` (items X14 and X13's review, S161, S163) | `jjcad/core/state.py` (the schema table in its docstring); `jjcad/api/__init__.py` (`state_dump`); the writer `jjcad/ui/state_writer.py`, installed by `jjcad/ui/app.py`; the hands-on scripts' `App.state()` and `App.wait_state()` (`tools/handson/driver.py`, through `tools/handson/state_file.py`); `SetDocumentUnit` (`jjcad/core/commands.py:539-600`) with `pin_units` (`jjcad/core/expressions.py:644-702`) and its dialog (`jjcad/plugins/shell/document_settings.py`); `PluginContext.register_file_opener` (`api/__init__.py:550-554`), `FileOpenerSpec` and the registry's `register_file_opener`, `file_openers` and `file_opener_for` (`jjcad/core/registry.py:337-354, 730-742`), used by `open_document` (`jjcad/plugins/shell/file_commands.py`) and `open_path` (`jjcad/ui/app.py:42-59`); `AddFeatures` (`commands.py:165-192`); `UndoStack.last` and `withdraw` (`commands.py:81-101`), `Session.withdraw` (`jjcad/core/session.py:116-141`) | `docs/specs/phase-2-chunk-6.md`, T1, X2, X4 and X7; `docs/status/phase-2-chunk-6.md`, harness session B2's hand-off; `docs/status/phase-2-chunk-6-decisions.md`, S118 (X2), S123 (X4), S137 and S138 (X7; S138's note 7 put `Session.withdraw` and `UndoStack.last` in the changelog) | `tests/unit/test_api_1_11.py` (the state dump only); `tests/unit/test_state_dump.py`; `tests/ui/sketch/test_state_writer.py`; chunk 6's additions have no API test module of their own and are tested where they are used: `tests/unit/sketch/test_document_unit.py`, `tests/ui/sketch/test_document_units.py`, `tests/unit/sketch/test_insert_dxf_core.py` (`test_a_file_opener_matches_its_patterns_whatever_the_case_and_goes_with_its_owner`, and One Sketch per Layer's one undo step), `tests/unit/sketch/test_svg_insert.py::test_withdraw_takes_back_the_last_step_with_no_redo_and_nothing_else` |
| 1.12.0 | a user parameter's own unit (Phase 2 chunk 6b item N7, schema 9; backlog P36): `SetParameterExpression`'s `unit` takes any of `OWN_UNITS`, `text` or `""`, a new one starting in the document's unit; a record's `unit` is that unit, `unit_kind` what it measures. Item N8: a number assigned to `Document.parameters` or given to `SetParameter` is a value in database units (millimetres, degrees or a plain number by what the row measures), the row's own unit and comment kept, its expression the equivalent one with the database unit written (`40 mm`, `90 deg`) in every design; a Text parameter refuses a number. Autodesk's words name no unit for that expression: Confirm row U85, **UNCONFIRMED**; writing it in the row's own unit is backlog P66, **PLANNED: Phase 2.5** (decision 274). Item F3 (decision 203): `SetParameter`, `RenameParameter`, `DeleteParameter` and `SetModelParameterExpression` put their change back when the regeneration fails and raise `ExpressionError`, no longer `RegenError`; every command's `do` is all or nothing; a step whose undo fails stays on `UndoStack` ([01-architecture.md](01-architecture.md) section 8; Confirm row U89). Item F9: `Document.base_bodies`, the bodies no feature makes (an opened STEP model): an add-on feature's `ctx.bodies` holds them before the first feature runs, and `ctx.new_body` numbers after them | `OWN_UNITS` (`jjcad/core/parameters.py:62`), `jjcad/core/expressions.py`; `number_record` (`jjcad/core/parameters.py:71-80`) through `ParameterTable.__setitem__` (lines 106-107), `SetParameter` (`jjcad/core/commands.py:215-241`); `_regenerate_or_refuse` (`jjcad/core/commands.py:260-276`), `UndoStack._take_back` (`jjcad/core/commands.py:52-72`); `Document.base_bodies` (`jjcad/core/document.py:151-153`), `RegenContext` (`jjcad/core/document.py:51-59`) | `docs/status/phase-2-chunk-6b-decisions.md`, S16 to S18 (N7), S20 and S23 (N8), S32 and S33 (F3), S81 and S82 (F9) | `tests/unit/test_parameter_units.py` (N8: `test_a_bare_number_assigned_through_the_api_is_a_value_in_database_units`, `test_set_parameter_keeps_a_rows_own_unit_and_comment_and_undo_puts_the_row_back`); `tests/unit/test_rollback.py`; `tests/unit/sketch/test_sketch_on_an_import.py` |
| 1.13.0 | the `dialog` slot (chunk 6b item F10, decision 230): a region placed there is held in a window of its own over the canvas, titled with its label, hidden at placement and modal to the main window while shown; `ui.set_dialog_visible(region_id, visible)` shows it (the first time over the middle of the canvas) or hides it, `ui.dialog_visible(region_id)` reads it, `ui.dialogs` holds the windows by region id. Change Parameters is its first region, as Fusion's Parameters dialog (what no Autodesk page says of the canvas, Esc and the close button is Confirm row U96) | `SLOTS` (`jjcad/core/registry.py:148-159`); `RegionDialog` (`jjcad/ui/main_window.py:344-362`), the slot's placement (lines 654-657), `dialog_visible` and `set_dialog_visible` (lines 1036-1062) | `docs/status/phase-2-chunk-6b-decisions.md`, decision 230, S88 and S89 | no API test module; `tests/ui/sketch/test_chunk6b_parameters_dialog.py`; p2c6b step 13 |
| 1.14.0 | Fusion's toolbar panels (chunk 6b item N22, decisions 44 and 263; backlog P26): a toolbar tab's panel shows its name with a down arrow that opens a drop-down of every item of the panel, and its row buttons are icons alone, each tooltip starting with the command's name; `add_to_panel(..., on_row=False)` lists an item in the drop-down alone, `group_label` names the submenu an item with `dropdown` becomes there, `separator_before` draws a line above it; a row too wide for the window hides icons from the right end of its longest panel until it fits, each still run from its panel's drop-down, and the toolbar's rows no longer scroll; the app bar's panels are unchanged. `add_to_panel(..., lit=)` draws a row icon lit while `lit(session)` is true: the Sketch tab's Select panel (decision 268), whose commands `select.select` and `select.window` end the running tool as Esc does and leave the selection as it is. What Autodesk's picture of the row does not say is Confirm row U102 | `PluginContext.add_to_panel` (`jjcad/api/__init__.py:494-527`), `PanelItemSpec`'s four fields (`jjcad/core/registry.py:141-144`); the panels' widgets `jjcad/plugins/shell/panels.py`; the Select commands (`jjcad/plugins/viewer/__init__.py:219-222`) | `docs/status/phase-2-chunk-6b-decisions.md`, decisions 263 and 268, S117, S121 and S122 | no API test module; `tests/ui/sketch/test_toolbar_panels.py`; p2c6b step 26 |
| 1.15.0 | Fusion's five unit types and the default unit (chunk 6b item N26, backlog P33, decision 270): `Unit` gains `CM`, `M` and `FT` (`to_mm`, `from_mm`, `format_length` and `parse_length` take them; `'` reads as feet); a design saved in one of them is why the file format is schema 10. A new design starts in the preference `default_design_unit` (a `Unit` value, `"mm"` until changed), read by `Session.default_design_unit()` and written by Change Active Units' Set as Default and by Preferences (`app.preferences`, opened from the profile button's menu `app.profile_menu` in the new panel `app.profile`, the last of the app bar's right end). Where Autodesk's words stop is Confirm row U104 | `Unit` (`jjcad/core/units.py:17-25`); `Session.new_document` and `default_design_unit` (`jjcad/core/session.py:222-234`); the preference's default (`jjcad/core/preferences.py:39-40`); `jjcad/plugins/shell/document_settings.py`, `jjcad/plugins/shell/preferences_dialog.py`; the panel and its commands (`jjcad/plugins/shell/__init__.py:130-142`) | `docs/status/phase-2-chunk-6b-decisions.md`, decision 270, S135 to S137 | `tests/unit/test_api_1_15.py`; `tests/unit/test_unit_types.py`; `tests/ui/sketch/test_preferences.py`; p2c6b step 29 |
| 1.16.0 | a plane taken from the Browser (chunk 6b item N27, backlog P34, decision 177): a canvas interaction handler (`view.set_interaction`) that waits for a plane may offer `take_plane(plane) -> bool`; the Browser calls it with `{"kind": "origin", "name": "XY"}` (or XZ, YZ) when that plane's row under Origin is clicked, so Create Sketch, a tool key outside a sketch and the Insert dialogs' plane selector take a plane from the Browser as from the canvas (Confirm row U105; a right-click on the row is backlog P64) | `PlanePick.take_plane` (`jjcad/plugins/sketch/controller.py:132-137`); the Browser's `_on_click` and `_give_plane` (`jjcad/plugins/shell/browser.py:154-173`) | `docs/status/phase-2-chunk-6b-decisions.md`, S139 | `tests/unit/test_api_1_16.py`; `tests/ui/sketch/test_chunk6b_browser_plane.py`; p2c6b step 30 |
| 1.17.0 | Extend that joins a curve to another merges the two, and an arc extended until it closes becomes a circle (chunk 6b item N28, backlog P24; the Fusion API's `SketchCurve.extend`; Confirm row U106): `geometry2d.Crossing` gains `kind` (`""`, `"merge"`: the far end of the collinear line or same-circle arc ahead; `"close"`: the arc's own other end), which `CrossingCache.extension` and so `modify.plan_extend` may return (`geometry2d.join_ahead`, `closing`); `modify.apply_extend(sketch, plan)` carries a plan out (`merge_extend`, `close_arc`, or `extend_entity` as before), and `ModifyResult` gains `joined` and `closed`; `Sketch.extend_entity` is unchanged. Item F19: a step a command sets up to work in and has not kept yet carries `Command.provisional = True` (the sketch that holds Insert DXF's or Insert SVG's display): `Session.save` leaves its `feature` out of the file, and `Session.withdraw` of any step gives back the redo list its push cleared | `Crossing` (`jjcad/core/sketch/geometry2d.py:64-74`), `join_ahead` (line 464), `closing` (line 512), `CrossingCache.extension` (line 561); `ModifyResult` (`jjcad/core/sketch/modify.py:80-85`), `merge_extend` (line 449), `close_arc` (line 546), `apply_extend` (lines 601-610); `Command.provisional` (`jjcad/core/commands.py:29`), `UndoStack.withdraw` and `provisional_steps` (`jjcad/core/commands.py:86-105`), `Session.withdraw` and `save` (`jjcad/core/session.py:116-141, 263-288`) | `docs/status/phase-2-chunk-6b-decisions.md`, S141 (N28) and S156 (F19) | no API test module; `tests/unit/sketch/test_extend_merge.py` (`test_the_api_is_1_17_and_reaches_the_merge_through_its_modify_module`), `tests/ui/sketch/test_chunk6b_extend_merge.py`, p2c6b step 31; `tests/unit/sketch/test_provisional_step.py`, `tests/ui/sketch/test_chunk6b_insert_display_leaves_nothing.py` |

Fault session R1 (2026-11-01) added no name but made one contract explicit: a view decoration's `teardown()` drops every OCCT object the decoration holds, because the scene's own die at the end of its release, under its GL context, and one kept alive past that would die later under another window's (`register_view_decoration`, `api/__init__.py:652-661`; S125 and S128 in `docs/status/phase-2-chunk-6-decisions.md`; `tests/ui/test_redraw_fault.py`). The ViewCube's own `teardown` deletes its `AIS_ViewCube` for that reason.

## 3. The names a plugin may import

`jjcad.api` is headless (no Qt). A plugin that builds widgets also imports `jjcad.api.ui`; a sketch plugin imports `jjcad.api.sketch`. Nothing else is promised to stay stable (`jjcad/api/__init__.py:1-16`).

### 3.1 `jjcad.api`

<!-- kb:generated start:api-exports -->
| Name | Kind | Defined in | First docstring line |
|---|---|---|---|
| `API_VERSION` | str | `jjcad.api` |  |
| `API_MAJOR` | int | `jjcad.api` |  |
| `REACH_MM` | float | `jjcad.api` |  |
| `state_dump` | function | `jjcad.api` | The session's state as one versioned JSON-ready dict (API 1.11; the schema is ``STATE_SCHEMA``, its table ``jjcad/core/state.py``'s docstring); ``app.api`` is this API's version. With ``model`` (API 1.21) it also holds the ``model`` part: the built bodies by id with their measures. |
| `state_diff` | function | `jjcad.core.state` | What changed between two state dumps, and nothing else: the places ``added``, ``removed`` and ``changed``, each sorted. A place is the keys down to it joined by ``/`` (``sketch/entities/L1/points/end``, ``document/features/Box1/suppressed``): a list of records (the features, the parameters) is read by each record's ``id`` or ``name``, so a place is named by stable id and never by an index. What was added or removed is named once, at its top; what changed is named at the value that differs. A pure function (item E7). |
| `STATE_SCHEMA` | str | `jjcad.api` |  |
| `JOURNAL_SCHEMA` | str | `jjcad.api` |  |
| `Journal` | class | `jjcad.core.journal` | One session's record of commands: the open design's file and the lines being made (the module's text). |
| `JournalError` | class | `jjcad.core.journal` | A record of commands could not be replayed, or could not be read or written; the sentence says which step and why. |
| `Replayed` | class | `jjcad.core.journal` | What a replay did: how many steps it ran, and the steps it left out because they write a file or do what Undo cannot bring back (by their ``seq``). |
| `net_changed` | function | `jjcad.core.journal` | The ids changed between two points of a record, net: what was added and then removed (or done and then undone) is left out; what was changed and then removed is removed. ``untyped`` lists the steps in between whose changes the record does not know (made outside ``execute``), so the answer is whole only when it is empty. |
| `replay` | function | `jjcad.core.journal` | Run a record on ``session``, whose design is at the record's start: each command with the values it ran with, a transaction as one, an undo and a redo as they were. A step that failed when it was recorded changed nothing and is passed over; a command that writes a file or does what Undo cannot bring back is left out (``skipped``). A step made outside ``execute`` cannot be run, and a step that fails here, or changes other ids than the record says, means the two have parted: each stops the replay with its sentence (``JournalError``), the session left as the steps before it made it. A header that says the design began new sets its unit on the session's empty design. |
| `read_journal` | function | `jjcad.core.journal` | A record file's lines, in order. A line that does not read (the last one, cut short by a crash) is left out. |
| `registry_json` | function | `jjcad.api` | The registry as one JSON-ready dict (API 1.18): every command's typed record, sorted by id, and the catalogue of error codes; ``api`` is this API's version. ``Registry.dumps`` turns it into the text ``python -m jjcad --export-registry`` writes. |
| `command_record` | function | `jjcad.api` | One row of a ``describe_commands`` table (API 1.18): ``command_record("operation", "edit", "design", "sketch")`` is ``{"kind": "operation", "permission": "edit", "needs": ("design", "sketch")}``; any other field of the record (``params``, ``result``, ``version``, a flag) goes in by keyword. |
| `help_table` | function | `jjcad.api` | ``describe_commands`` rows of help records (API 1.33, decision 238) from a compact table: ``{command id: (one_liner, when_to_use, fusion_equivalent, synonyms[, media])}``, ``fusion_equivalent`` empty for a JJ CAD addition, ``synonyms`` a tuple of short words. |
| `HELP_PAGE` | str | `jjcad.core.registry` |  |
| `REGISTRY_SCHEMA` | dict | `jjcad.core.registry` |  |
| `PERMISSIONS` | tuple | `jjcad.core.registry` |  |
| `KINDS` | tuple | `jjcad.core.registry` |  |
| `NEEDS` | tuple | `jjcad.core.registry` |  |
| `check_schema` | function | `jjcad.core.schema` | What in ``schema`` is outside the subset, each with its place (``params.radius``). ``own`` allows the format ``schema``, which only the registry's own export schema uses. |
| `validate_params` | function | `jjcad.core.schema` | What in ``value`` does not fit ``schema``: every problem, each a plain sentence that starts with the parameter's name (``radius must be at least 0.001, not 0``). |
| `Plugin` | class | `jjcad.api` | Base class for plugins. Override ``activate``; ``deactivate`` is optional. |
| `PluginContext` | class | `jjcad.api` | Handed to ``Plugin.activate``; records ownership of every registration. |
| `Feature` | class | `jjcad.core.document` | One step in the history. Subclasses are registered through the plugin API. |
| `MissingFeature` | class | `jjcad.core.document` | A saved feature of a type no loaded add-on provides (item E12): a placeholder that names the add-on it needs, is skipped by regeneration and is saved back as it was read, where before the whole open failed. Each type gets a class of its own (``missing_feature``), so ``type_name`` reads as the saved type everywhere. |
| `RegenContext` | class | `jjcad.core.document` | What a feature sees while executing. |
| `RegenError` | class | `jjcad.core.document` | A feature could not be rebuilt. The sentence names the feature and gives its cause's own words when the cause carries a code (``jjcad.core.errors``); a cause that carries none, the geometry kernel's above all, is said in a plain sentence and its text goes to ``detail`` and the log only (item E6a). The error's code, and what is at fault, are the cause's, with the feature first among the ids. |
| `CommandError` | class | `jjcad.core.errors` | One refusal: see the module. ``params`` are the names of a command's parameters at fault, ``ids`` the stable ids of the entities at fault; ``detail`` is never shown on screen. |
| `CommandRefused` | class | `jjcad.core.execute` | A command run the typed way was refused or failed, raised by ``Result.unwrap`` for a caller that wants the value or an exception; ``error`` is the result's error object, whose code and sentence this carries. |
| `overwrites` | function | `jjcad.core.permission` | An ``at_risk`` for a command that writes the file its parameter ``name`` names: the words when that file is already there, else nothing (decision 307 (b)). ``writes`` is what it writes, in a word ("drawing"), for the refusal of the open design's own file, which such a command never writes over (``check``; decision 643 (c)). |
| `Result` | class | `jjcad.core.execute` | What ``Session.execute`` answers: ``ok`` with the command's ``value`` and the ids it ``changed``, or not ok with the ``error`` object. |
| `Changed` | class | `jjcad.core.execute` | The ids a command changed: added, removed and modified (empty for a read command). |
| `ExecuteContext` | class | `jjcad.core.execute` | What a command's ``execute`` is handed first: the session it runs on, who asked (``user``, ``script``, ``assistant`` or ``mcp:<client>``) and whether this run is a preview. |
| `Transaction` | class | `jjcad.core.session` | Several steps as one (Phase 2.5 item E3a), made by ``Session.transaction``. While it is open every step pushed is its own; when it closes they become one undo step named ``label``, or, when a command in it failed, an exception left it or it is a ``preview``, every step since it opened is undone in reverse and dropped, the redo list, the changed mark, the selection and the id counters put back as they were, and every value changed inside it with no undo step of its own put back too (``Session.outside_undo``, item E5a). Afterwards ``ok`` and ``error`` say how it went and ``changed`` holds the ids it added, removed and modified (a preview's: what it would have). One opened inside another is part of it: kept, its steps are the outer one's; failed, it takes the outer one with it. |
| `Group` | class | `jjcad.core.commands` | Several steps as one (a transaction's, item E3a): undone last first, done again first first. All or nothing as every step is (decision 203). A ``do`` that fails part way undoes the steps already done, in reverse, and the failure goes on. An ``undo`` that fails part way does again the step whose undo failed (as the undo stack does for a lone step: a failed undo may have taken half of it back) and then the steps undone before it, so the group stands whole; the stack's own ``do`` after a failed undo then finds nothing left to do. |
| `length_mm` | function | `jjcad.core.values` | ``value`` as a length in millimetres: a number as it is, a string evaluated in ``document``. ``name`` is the parameter's, for the refusal's sentence. |
| `angle_deg` | function | `jjcad.core.values` | ``value`` as an angle in degrees: a number as it is, a string evaluated in ``document``. |
| `linked_length` | function | `jjcad.core.values` | A feature's length: the bare name of a user parameter that is a length stays the name, so the feature follows the parameter (as a feature's params have held one since Phase 0); anything else is its value in millimetres. A parameter of another kind is never a link, since a feature reads a linked value as millimetres: an angle's name is refused as it is inside an expression, and a plain number's is the number in the design's unit, as it is inside one. |
| `Fix` | class | `jjcad.core.errors` | A command that would mend a fault: its id, the values to run it with and the words for a button. |
| `ERROR_CODES` | mappingproxy | `jjcad.api` |  |
| `error_of` | function | `jjcad.core.errors` | Any exception as an error object (the module's three cases). |
| `coded` | function | `jjcad.core.errors` | ``exc`` given a finer code than its class's, with what is at fault: ``raise coded(KeyError("..."), "feature.body.missing", ids=[body_id])``. The exception is returned, so its type and its sentence stay. |
| `carry` | function | `jjcad.core.errors` | ``exc``, raised in place of ``source`` with other words, keeps ``source``'s code and what was at fault; ``source`` is an exception or a refusal kept as text (``worded``). |
| `plain_words` | function | `jjcad.core.errors` | What a window shows for an exception it caught: the exception's own words as ``str`` gives them, or the plain sentence when the geometry kernel raised it, so the kernel's text never reaches the screen. A detail kept off the screen (the kernel's words, a coded refusal's ``detail``) is written to the log here, since the window that shows the sentence is the last to see the exception. An exception that carries no code still shows its own text, as before item E6a, until item E6b codes every refusal. |
| `Handle` | class | `jjcad.core.handles` |  |
| `Resolution` | class | `jjcad.core.handles` | What a handle's lookup found: ``entities`` holds one thing when ``status`` is ``exact`` (a body, an OCCT sub-shape, a feature, a sketch entity, a constraint, a dimension, a point's place, a profile's face, the sketch for its origin or an axis), several in Phase 4, none otherwise; ``kind`` is the kind of what was found (the handle's own, or the one the sketch holds the id under); ``error`` is None only when the status is ``exact``. |
| `resolve` | function | `jjcad.core.handles` | Look ``handle`` up in ``document`` (the module's five answers). Text is parsed first, as something inside ``sketch`` when one is named. |
| `Document` | class | `jjcad.core.document` |  |
| `Body` | class | `jjcad.core.document` |  |
| `Command` | class | `jjcad.core.commands` | One undoable step. ``do`` is all or nothing: one that raises leaves the document as it was, as the undo stack's way back and a redo tried again rely on (decision 203). |
| `UndoStack` | class | `jjcad.core.commands` |  |
| `AddFeature` | class | `jjcad.core.commands` |  |
| `AddFeatures` | class | `jjcad.core.commands` | Several features added as one undo step (Insert DXF's One Sketch per Layer, chunk 6 item X4). |
| `RemoveFeature` | class | `jjcad.core.commands` |  |
| `SetParameter` | class | `jjcad.core.commands` | Set (or create) a named document parameter to a value in database units, millimetres, degrees or a plain number by what the row measures (the Phase 0 path; ``SetParameterExpression`` takes text). |
| `SetParameterExpression` | class | `jjcad.core.commands` | Set (or create) a user parameter from text: a value, a unit, an expression over other parameters and dimensions (reference 10.4). A new one starts in the document's unit (backlog row P36; Autodesk's ``UserParameters.add``: "the current default units specified for the current document"). Refused, before anything changes, for a bad name, an expression that does not read, an unknown name, a cycle or a unit mismatch. |
| `SetModelParameterExpression` | class | `jjcad.core.commands` | Give a sketch dimension a new expression or comment from the Parameters table (reference 10.5), with no sketch open or with one open: the feature's params change and the document regenerates. Refused before anything changes for a driven dimension, an expression that does not read, an unknown name, a cycle or a unit mismatch, and after the regeneration when it fails or the sketch cannot be solved with the value, the dimension put back. |
| `RenameParameter` | class | `jjcad.core.commands` | Rename a user parameter or a model parameter (a sketch dimension: its name changes, its ID stays, chunk 4 item 14); every expression that uses it follows (reference 10.5). A name already used by a parameter or a dimension, or one that cannot be used in an expression, is refused in plain English before anything changes, and one a feature reading the old name cannot take after the regeneration, all of it put back. |
| `DeleteParameter` | class | `jjcad.core.commands` | Delete a user parameter; refused while any expression or feature uses it. |
| `ModelParameter` | class | `jjcad.core.parameters` | A sketch dimension seen as a parameter (reference 10.5, Model Parameters). |
| `OWN_UNITS` | tuple | `jjcad.api` |  |
| `ParameterTable` | class | `jjcad.core.parameters` | ``dict`` of parameter records that accepts bare numbers on assignment. |
| `ExpressionError` | class | `jjcad.core.expressions` | A plain-English reason an expression cannot be read or evaluated. |
| `Quantity` | class | `jjcad.core.expressions` |  |
| `unit_kind` | function | `jjcad.core.expressions` | What a parameter's own unit measures: ``mm`` for every length unit, ``deg`` for every angle unit; ``text`` and ``""`` (No unit) are their own kinds. |
| `EXPRESSION_FUNCTIONS` | dict | `jjcad.core.expressions` |  |
| `evaluate_expression` | function | `jjcad.core.expressions` | Evaluate ``text`` (or an already parsed tree). ``names`` gives the value of a parameter or dimension by name and raises ``KeyError`` for an unknown one. A plain number that meets a length is read in ``default_unit``; the result's kind says what came out. |
| `SetFeatureParams` | class | `jjcad.core.commands` |  |
| `SetSuppressed` | class | `jjcad.core.commands` |  |
| `SetDocumentUnit` | class | `jjcad.core.commands` | Change Active Units (chunk 6 item X2, backlog P23; Fusion's Browser > Document Settings > Units): the document's display unit, which every length on screen is shown in and a plain number typed later is read in. The model does not change: before the switch every user parameter's and driving dimension's expression has the old unit written after each plain number it reads in the document unit (``pin_units``), so ``25`` typed in millimetres becomes ``25 mm`` and stays 25 mm in inches; an expression that does not read one is left as typed. Undo puts the expressions and the unit back. |
| `Session` | class | `jjcad.core.session` |  |
| `CommandSpec` | class | `jjcad.core.registry` |  |
| `WorkspaceSpec` | class | `jjcad.core.registry` |  |
| `ToolbarTabSpec` | class | `jjcad.core.registry` | A toolbar tab of a workspace. A tab with a ``context`` (API 1.6) is a contextual tab: it is shown alone, in place of the workspace's tabs, while ``Session.mode`` equals that context (the Sketch tab). |
| `PanelSpec` | class | `jjcad.core.registry` |  |
| `PanelItemSpec` | class | `jjcad.core.registry` | A command button in a panel. ``dropdown`` lists command IDs shown in a menu under an arrow beside the button (Save / Save As, as in Fusion); the button itself still runs ``command_id``. With ``menu_only`` the whole button opens the menu and ``command_id`` only lends its label and icon (the View menu; API 1.4). |
| `RegionSpec` | class | `jjcad.core.registry` | A UI region. ``factory(session, parent) -> widget``. |
| `CommandDialogSpec` | class | `jjcad.core.registry` | A right-docked command dialog. ``factory(session, parent) -> widget``. |
| `CommandAliasSpec` | class | `jjcad.core.registry` | A command line alias (API 1.9): typing ``alias`` (any case) in the command line runs ``command_id``. |
| `CloseCheckSpec` | class | `jjcad.core.registry` | Asked before the main window closes: ``callback(session) -> bool``; False keeps the window open (the unsaved-changes prompt; API 1.4). |
| `FileOpenerSpec` | class | `jjcad.core.registry` | A file type File > Open also takes (API 1.11, chunk 6 item X4: a DXF opens as a new document with a sketch on XY): ``patterns`` are the dialog's ``*.dxf`` globs, matched case-insensitively against a path's name, and ``callback(session, path)`` opens it. |
| `MarkingMenuItemSpec` | class | `jjcad.core.registry` | A command in one wedge of the right-click marking menu (API 1.5), or in the context list under the ring (``direction`` ``"list"``, API 1.6). ``direction`` is one of ``MARKING_MENU_DIRECTIONS``; a later registration for the same wedge replaces the earlier one. ``context`` (API 1.6) makes the entry apply only while that context is active (``Session.contexts()``: the mode, ``"sketch"``, plus ``"sketch_command"`` while a sketch tool runs); a context entry overrides the default wedge. |
| `MARKING_MENU_DIRECTIONS` | tuple | `jjcad.core.registry` |  |
| `MARKING_MENU_LIST` | str | `jjcad.core.registry` |  |
| `SketchToolSpec` | class | `jjcad.core.registry` | A sketch tool (API 1.6): an interaction handler bound to a command. When ``command_id`` runs in sketch mode the host installs ``handler_factory(session, editor)`` on the canvas. ``repeats`` is the create-tool persistence rule (the tool stays active for the next entity until Esc or Enter). |
| `SketchConstraintSpec` | class | `jjcad.core.registry` | A constraint tool (API 1.7): the core ``ConstraintSpec`` (picks, validation, badge) under its type, with the command that runs it. |
| `SketchDimensionSpec` | class | `jjcad.core.registry` | A dimension type (API 1.8): the core ``DimensionSpec`` (its drawing, its anchor, its unit) under its type name. |
| `SketchEntitySpec` | class | `jjcad.core.registry` | A sketch entity type (API 1.9): the core ``EntitySpec`` (its points, its solver mapping, its polyline, its edge) under its type name. |
| `SnapSpec` | class | `jjcad.core.registry` | A snap finder (API 1.9): ``finder`` is a ``jjcad.core.sketch.snaps.SnapFinder`` (its function, its precedence group, its order in the group). |
| `ToolSubtypeSpec` | class | `jjcad.core.registry` | A sketch tool's place in a sub-type group (API 1.9): the tools of one group ("rectangle", "circle", "arc") are the Create panel's dropdown and the palette's Feature Options while one of them runs (reference 2.1). |
| `PaletteOptionSpec` | class | `jjcad.core.registry` | A check box in the Sketch Palette (API 1.7): ``getter(session) -> bool`` reads it, ``setter(session, value)`` applies it; the host draws the boxes in ``order`` while a sketch is open. |
| `CanvasOverlaySpec` | class | `jjcad.core.registry` | A screen-space painter over the canvas (API 1.6): ``painter_factory(session, canvas) -> object`` with ``paint(painter)`` (a ``QPainter`` on the overlay widget, logical pixels) and optional ``teardown()``. Painted in ``order`` whenever the canvas paints a frame. |
| `Preferences` | class | `jjcad.core.preferences` |  |
| `ViewDecorationSpec` | class | `jjcad.core.registry` | Something drawn inside the 3D view rather than as a Qt widget (the ViewCube, a grid, a trihedron). ``factory(session, scene) -> object``; the object may offer ``teardown()``. Built by the canvas when its scene starts, in ``order``. |
| `SLOTS` | tuple | `jjcad.core.registry` |  |
| `OpResult` | class | `jjcad.kernel.shapes` |  |
| `shapes` | module | `jjcad.api` |  |
| `validate` | function | `jjcad.kernel.validate` | Return a valid version of ``shape`` or raise ``InvalidGeometryError``. |
| `InvalidGeometryError` | class | `jjcad.kernel.validate` | Raised when a shape fails validation even after healing. |
| `Unit` | class | `jjcad.core.units` | A design's length unit, Fusion's Unit Type list (chunk 6b item N26, backlog P33): Centimeter, Millimeter, Meter, Inch, Foot. Lengths stay stored in millimetres; the unit is what they are shown in and a bare number is read in. |
| `to_mm` | function | `jjcad.core.units` | Convert a length expressed in ``unit`` to millimetres. |
| `from_mm` | function | `jjcad.core.units` | Convert a length in millimetres to ``unit``. |
| `format_length` | function | `jjcad.core.units` | Format a stored length for display, e.g. ``"25.4 mm"`` or ``"1.000 in"``. |
| `parse_length` | function | `jjcad.core.units` | Parse user text such as ``"1.5 in"``, ``"12mm"`` or ``"3"`` into millimetres. |
<!-- kb:generated end:api-exports -->

### 3.2 `PluginContext` and `Plugin`

`activate(ctx)` receives a `PluginContext`; every `register_...` call records the plugin's name as the owner, which is how unloading removes exactly what the plugin added (`jjcad/api/__init__.py:426-431`; `jjcad/core/registry.py:745-758`). The full docstrings are in `api/__init__.py:426-661`; this table has the first line of each.

<!-- kb:generated start:plugin-context -->
| Method | Signature | First docstring line |
|---|---|---|
| `PluginContext.add_to_panel` | `(self, panel_id: 'str', command_id: 'str', order: 'int' = 0, dropdown: 'tuple[str, ...] \| list[str]' = (), menu_only: 'bool' = False, on_row: 'bool' = True, group_label: 'str' = '', separator_before: 'bool' = False, lit: 'Callable[..., bool] \| None' = None) -> 'None'` | Place a command button in a panel. ``dropdown`` lists commands offered in a menu under an arrow beside the button (API 1.3). With ``menu_only`` the button only opens that menu and ``command_id`` lends its label and icon (API 1.4). |
| `PluginContext.describe_commands` | `(self, table: 'dict[str, dict[str, Any]]') -> 'None'` | Give this plugin's registered commands their typed records from one table (API 1.18): ``{command id: {"permission": "edit", "kind": "operation", "needs": ("design", "sketch"), ...}}``. A row for a command this plugin has not registered is an error, so a table never outlives its command. |
| `PluginContext.register_canvas_overlay` | `(self, overlay_id: 'str', painter_factory: 'Callable[..., Any]', order: 'int' = 0) -> 'None'` | Paint screen-space graphics over the canvas (API 1.6): the host calls ``painter_factory(session, canvas)`` once and then ``paint(qpainter)`` on the result whenever the canvas paints a frame (logical pixels of the canvas); ``teardown()`` is optional. |
| `PluginContext.register_close_check` | `(self, callback: 'Callable[..., bool]') -> 'None'` | Ask ``callback(session)`` before the main window closes; return False to keep it open (the unsaved-changes prompt; API 1.4). |
| `PluginContext.register_command` | `(self, command_id: 'str', label: 'str', callback: 'Callable[..., Any]', category: 'str' = 'General', icon: 'str' = '', tooltip: 'str' = '', shortcut: 'str' = '', checked: 'Callable[..., bool] \| None' = None, enabled: 'Callable[..., Any] \| None' = None, hidden: 'bool' = False, repeatable: 'bool' = True, dynamic_label: 'Callable[..., str] \| None' = None, within_command: 'bool' = False, **record: 'Any') -> 'None'` | ``shortcut`` is Qt key sequence text ("Ctrl+S", "F6"); the host binds it window-wide. ``checked(session) -> bool`` marks a toggle command's menu entry with a check (API 1.4). |
| `PluginContext.register_command_alias` | `(self, alias: 'str', command_id: 'str') -> 'None'` | A command line alias (API 1.9): typing ``alias`` (letters, then letters or digits; any case) in the command line runs ``command_id`` as its button would. |
| `PluginContext.register_command_dialog` | `(self, command_id: 'str', factory: 'Callable[..., Any]') -> 'None'` | Attach a right-docked dialog to a command. ``factory(session, parent)`` returns a widget. |
| `PluginContext.register_engine` | `(self, kind: 'str', name: 'str', factory: 'Callable[[], Any]') -> 'None'` | A named engine of a kind (API 1.18): ``factory()`` makes one; ``Registry.engine(kind)`` gives the first registered of the kind, ``Registry.engine(kind, name)`` a named one. The sketch solver is ``sketch_solver`` / ``planegcs``. |
| `PluginContext.register_feature` | `(self, feature_cls: 'type[Feature]') -> 'None'` | (no docstring) |
| `PluginContext.register_file_opener` | `(self, opener_id: 'str', label: 'str', patterns: 'tuple[str, ...] \| list[str]', callback: 'Callable[..., Any]') -> 'None'` | A file type File > Open also takes (API 1.11): ``patterns`` are globs such as ``"*.dxf"`` (matched case-insensitively), listed in the Open dialog under ``label``; ``callback(session, path)`` opens the file, after Open has asked about unsaved changes. |
| `PluginContext.register_marking_menu_item` | `(self, direction: 'str', command_id: 'str', context: 'str' = '', when: 'Callable[..., bool] \| None' = None) -> 'None'` | Put a command in one wedge of the right-click marking menu (API 1.5). ``direction`` is a compass point from ``MARKING_MENU_DIRECTIONS`` ("n", "ne", "e", "se", "s", "sw", "w", "nw"), or ``"list"`` for the context list under the ring (API 1.6); the command's ``enabled`` callback greys the entry when it does not apply. With ``context`` (API 1.6: "sketch", "sketch_command") the entry applies only while that context is active and overrides the default wedge. ``when(session) -> bool`` (API 1.7) leaves a list entry out while it returns False. |
| `PluginContext.register_palette_option` | `(self, option_id: 'str', label: 'str', getter: 'Callable[..., bool]', setter: 'Callable[..., Any]', order: 'int' = 0, tooltip: 'str' = '') -> 'None'` | A check box in the Sketch Palette (API 1.7): ``getter(session) -> bool`` gives its state, ``setter(session, value)`` applies a click; drawn in ``order`` while a sketch is open. A sketch option is kept in ``Session.active_sketch.option(key)`` / ``set_option(key, value)`` and saved with the sketch. |
| `PluginContext.register_panel` | `(self, panel_id: 'str', label: 'str', tab: 'str', order: 'int' = 0) -> 'None'` | (no docstring) |
| `PluginContext.register_region` | `(self, region_id: 'str', slot: 'str', factory: 'Callable[..., Any]', label: 'str' = '', order: 'int' = 0) -> 'None'` | Add a UI region. ``slot`` is one of ``SLOTS``; ``factory(session, parent)`` returns a widget. |
| `PluginContext.register_sketch_constraint` | `(self, type_name: 'str', spec: 'Any', command_id: 'str') -> 'None'` | Register a constraint tool's rules (API 1.7): ``spec`` is a ``jjcad.api.sketch.ConstraintSpec`` (the kinds accepted at each pick, validation, the move made before the solve, the badge pictogram); ``command_id`` is the command that starts the tool, bound to its interaction with ``register_sketch_tool``. |
| `PluginContext.register_sketch_dimension` | `(self, type_name: 'str', spec: 'Any') -> 'None'` | Register a dimension type (API 1.8): ``spec`` is a ``jjcad.api.sketch.DimensionSpec`` (``layout(sketch, dimension, project)`` gives the drawing in canvas pixels, ``anchor(sketch, dimension)`` the sketch point the text offset hangs from, ``unit`` is ``"mm"`` or ``"deg"``). The overlay painter and the Dimension tool look a dimension's type up here. |
| `PluginContext.register_sketch_entity` | `(self, type_name: 'str', spec: 'Any') -> 'None'` | Register a sketch entity type (API 1.9): ``spec`` is a ``jjcad.api.sketch.EntitySpec`` whose ``type`` is ``type_name``. The sketch model, the solver, picking, box selection, dragging, messages and the sketch's OCCT edges look the type up through it; a file holding a type nobody registered is refused in plain English. |
| `PluginContext.register_sketch_tool` | `(self, tool_id: 'str', command_id: 'str', handler_factory: 'Callable[..., Any]', repeats: 'bool' = True) -> 'None'` | Bind an interaction handler to a command (API 1.6). When the command runs in sketch mode the host installs ``handler_factory(session, editor)`` on the canvas; the handler gets ``press``, ``move``, ``release``, ``double_click``, ``escape`` and ``enter`` calls (see ``jjcad.ui.viewer.ViewerWidget.set_interaction``). ``repeats`` keeps the tool active for the next entity until Esc or Enter (the create-tool rule); a one-shot tool ends after one entity. |
| `PluginContext.register_snap` | `(self, snap_id: 'str', finder: 'Callable[..., Any]', group: 'str' = 'object', order: 'int' = 100) -> 'None'` | Register a snap finder (API 1.9): ``finder(context, query)`` returns the ``Snap`` candidates (or one, or None) for a cursor position, ``context`` being the sketch's per-commit tables (``SnapContext``) and ``query`` the cursor in sketch millimetres with the scale, Ctrl and Shift and what the tool knows (``SnapQuery``). ``group`` is "object", "tracking" or "grid": an object snap wins over tracking, tracking over the grid; ``order`` sorts the group. A finder registered under a built-in's ID replaces it while its plugin is loaded, whichever of the two loads first; two add-ons under one ID are refused. |
| `PluginContext.register_tool_subtype` | `(self, group: 'str', tool_id: 'str', label: 'str', order: 'int' = 0) -> 'None'` | Put a sketch tool (``register_sketch_tool``) in a sub-type group (API 1.9): while any tool of ``group`` runs, the Sketch Palette's Feature Options list the group's tools by ``label`` in ``order`` and choosing one starts it in place of the running one (the picks so far are dropped; departure 15). |
| `PluginContext.register_toolbar_tab` | `(self, tab_id: 'str', label: 'str', workspace: 'str', order: 'int' = 0, context: 'str' = '', finish_command: 'str' = '') -> 'None'` | A toolbar tab. With ``context`` (API 1.6) the tab is contextual: shown alone while ``Session.mode`` equals it, with ``finish_command`` as a button in the accent colour at its right end (Finish Sketch). |
| `PluginContext.register_view_decoration` | `(self, decoration_id: 'str', factory: 'Callable[..., Any]', order: 'int' = 0) -> 'None'` | Draw something inside the 3D view (API 1.2). ``factory(session, scene)`` is called when the canvas starts its scene and receives the viewer's ``Scene``; it returns an object that may offer ``teardown()``, which drops every OCCT object it holds: the scene's own die at the end of its release, under its GL context, and one kept alive past that would die later under another window's (fault session R1, S125). |
| `PluginContext.register_workspace` | `(self, workspace_id: 'str', label: 'str', enabled: 'bool' = True, order: 'int' = 0) -> 'None'` | (no docstring) |
| `Plugin.activate` | `(self, ctx: 'PluginContext') -> 'None'` | (no docstring) |
| `Plugin.deactivate` | `(self, ctx: 'PluginContext') -> 'None'` | (no docstring) |

`Plugin` class attributes: `name`, `version`, `api_major`.
<!-- kb:generated end:plugin-context -->

### 3.3 What can be registered

Each `register_...` call stores one of these frozen records in the registry. The registry holds strings and callables only and never imports Qt; the UI reads it and builds the widgets (`jjcad/core/registry.py:8-10`).

<!-- kb:generated start:registry-kinds -->
| Spec | Fields | First docstring line |
|---|---|---|
| `CanvasOverlaySpec` | `id`, `painter_factory`, `owner`, `order` | A screen-space painter over the canvas (API 1.6): ``painter_factory(session, canvas) -> object`` with ``paint(painter)`` (a ``QPainter`` on the overlay widget, logical pixels) and optional ``teardown()``. Painted in ``order`` whenever the canvas paints a frame. |
| `CloseCheckSpec` | `callback`, `owner` | Asked before the main window closes: ``callback(session) -> bool``; False keeps the window open (the unsaved-changes prompt; API 1.4). |
| `CommandAliasSpec` | `alias`, `command_id`, `owner` | A command line alias (API 1.9): typing ``alias`` (any case) in the command line runs ``command_id``. |
| `CommandDialogSpec` | `command_id`, `factory`, `owner` | A right-docked command dialog. ``factory(session, parent) -> widget``. |
| `CommandSpec` | `id`, `label`, `callback`, `category`, `owner`, `icon`, `tooltip`, `shortcut`, `checked`, `enabled`, `hidden`, `repeatable`, `dynamic_label`, `within_command`, `params`, `result`, `version`, `permission`, `kind`, `needs`, `read_only`, `destructive`, `idempotent`, `execute`, `at_risk`, `confirm`, `collects`, `example`, `help` | (no docstring; the fields say it) |
| `FileOpenerSpec` | `id`, `label`, `patterns`, `callback`, `owner` | A file type File > Open also takes (API 1.11, chunk 6 item X4: a DXF opens as a new document with a sketch on XY): ``patterns`` are the dialog's ``*.dxf`` globs, matched case-insensitively against a path's name, and ``callback(session, path)`` opens it. |
| `MarkingMenuItemSpec` | `direction`, `command_id`, `owner`, `context`, `when` | A command in one wedge of the right-click marking menu (API 1.5), or in the context list under the ring (``direction`` ``"list"``, API 1.6). ``direction`` is one of ``MARKING_MENU_DIRECTIONS``; a later registration for the same wedge replaces the earlier one. ``context`` (API 1.6) makes the entry apply only while that context is active (``Session.contexts()``: the mode, ``"sketch"``, plus ``"sketch_command"`` while a sketch tool runs); a context entry overrides the default wedge. |
| `PaletteOptionSpec` | `id`, `label`, `getter`, `setter`, `owner`, `order`, `tooltip` | A check box in the Sketch Palette (API 1.7): ``getter(session) -> bool`` reads it, ``setter(session, value)`` applies it; the host draws the boxes in ``order`` while a sketch is open. |
| `PanelItemSpec` | `panel`, `command_id`, `owner`, `order`, `dropdown`, `menu_only`, `on_row`, `group_label`, `separator_before`, `lit` | A command button in a panel. ``dropdown`` lists command IDs shown in a menu under an arrow beside the button (Save / Save As, as in Fusion); the button itself still runs ``command_id``. With ``menu_only`` the whole button opens the menu and ``command_id`` only lends its label and icon (the View menu; API 1.4). |
| `PanelSpec` | `id`, `label`, `tab`, `owner`, `order` | (no docstring; the fields say it) |
| `RegionSpec` | `id`, `slot`, `factory`, `label`, `owner`, `order` | A UI region. ``factory(session, parent) -> widget``. |
| `SketchConstraintSpec` | `type`, `spec`, `command_id`, `owner` | A constraint tool (API 1.7): the core ``ConstraintSpec`` (picks, validation, badge) under its type, with the command that runs it. |
| `SketchDimensionSpec` | `type`, `spec`, `owner` | A dimension type (API 1.8): the core ``DimensionSpec`` (its drawing, its anchor, its unit) under its type name. |
| `SketchEntitySpec` | `type`, `spec`, `owner` | A sketch entity type (API 1.9): the core ``EntitySpec`` (its points, its solver mapping, its polyline, its edge) under its type name. |
| `SketchToolSpec` | `tool_id`, `command_id`, `handler_factory`, `repeats`, `owner` | A sketch tool (API 1.6): an interaction handler bound to a command. When ``command_id`` runs in sketch mode the host installs ``handler_factory(session, editor)`` on the canvas. ``repeats`` is the create-tool persistence rule (the tool stays active for the next entity until Esc or Enter). |
| `SnapSpec` | `id`, `finder`, `owner` | A snap finder (API 1.9): ``finder`` is a ``jjcad.core.sketch.snaps.SnapFinder`` (its function, its precedence group, its order in the group). |
| `ToolSubtypeSpec` | `tool_id`, `group`, `label`, `owner`, `order` | A sketch tool's place in a sub-type group (API 1.9): the tools of one group ("rectangle", "circle", "arc") are the Create panel's dropdown and the palette's Feature Options while one of them runs (reference 2.1). |
| `ToolbarTabSpec` | `id`, `label`, `workspace`, `owner`, `order`, `context`, `finish_command` | A toolbar tab of a workspace. A tab with a ``context`` (API 1.6) is a contextual tab: it is shown alone, in place of the workspace's tabs, while ``Session.mode`` equals that context (the Sketch tab). |
| `ViewDecorationSpec` | `id`, `factory`, `owner`, `order` | Something drawn inside the 3D view rather than as a Qt widget (the ViewCube, a grid, a trihedron). ``factory(session, scene) -> object``; the object may offer ``teardown()``. Built by the canvas when its scene starts, in ``order``. |
| `WorkspaceSpec` | `id`, `label`, `owner`, `enabled`, `order` | (no docstring; the fields say it) |
<!-- kb:generated end:registry-kinds -->

### 3.4 `jjcad.api.ui` (Qt-facing)

`jjcad/api/ui.py:1-23`: `Region` (a widget base that holds the session, subscribes to its events and tears down when the host rebuilds, `jjcad/ui/region.py:1-29`; any `QWidget` will do), `CommandButton` (a toolbar button bound to a command, with an optional dropdown or menu-only mode, lines 101-175), `icon` and `pixmap` (the bundled Tabler icons by name), `theme` (the colours), `run_safely` (invoke a command so a failure becomes a dialog and a "not available" reason goes to the status bar, never a crash, lines 43-57) and `set_check_mark` (the tick on a toggle's menu entry, lines 30-40).

### 3.5 `jjcad.api.sketch`

`jjcad/api/sketch.py:1-59`: the sketch model (`Sketch`, `Line`, `Arc`, `Circle`, `Point`, `Constraint`, `Dimension`, `SketchPlane`, `SketchResult`, `ORIGIN`), `solve_sketch` and `SolveReport`, the editor (`SketchEditor`, `EditSketch`), the specs a sketch plugin registers (`ConstraintSpec`, `DimensionSpec`, `EntitySpec`), picking (`pick`, `hit_test`, `box_select`), the snap types (`Snap`, `SnapQuery`, `SnapContext`, `find_snap`), the value boxes (`ToolValueBoxes`, `ValueField`) and, since API 1.10 (Phase 2 chunk 5), the modify operations' modules as submodule names (`geometry2d`, `modify`, `offset`, `mirror`, `pattern`, `scale`, `relocate`, `move`) with `MoveSpec`, `MoveResult` and `MOVE_TYPES`. No Qt. What the built-in sketch tools register through it is listed in [03-command-reference-a.md](03-command-reference-a.md) section 4.

## 4. Where plugins come from and how they load

`jjcad/core/plugins.py:1-12` and `63-159`. At startup the app, and the MCP server as it does (item E8d), calls `plugin_manager.load_all(<app data>/plugins)` (`jjcad/core/launch.py`), which loads, in this order:

1. **Built-in packages** under `jjcad.plugins`, in name order: `shell`, `sketch`, `solid`, `viewer` (`discover_builtin`, `plugins.py:124-132`).
2. **The user folder**: every `<app data>\plugins\<name>\__init__.py` (on Windows `%LOCALAPPDATA%\JJCAD\plugins\...`, `jjcad/core/logging_setup.py:32-41, 56-59`), imported as the module `jjcad_user_plugin_<name>` (`discover_user`, `load_path`, `plugins.py:92-106, 134-139`).
3. **Installed packages** that declare an entry point in the `jjcad.plugins` group (`discover_entry_points`, lines 141-145). JJ CAD's own `pyproject.toml:92-93` declares the group with no entries; an add-on package declares `[project.entry-points."jjcad.plugins"]` with `name = "package.module"` in its own `pyproject.toml`.

Loading one plugin (`load_module`, `plugins.py:69-87`): find the module's `PLUGIN` instance or its one `Plugin` subclass (two or none is refused, lines 46-60); use its `name`, or the module name when it has none; refuse a second plugin of the same name; check the API major version; call `activate(ctx)`. If `activate` raises, everything the plugin registered so far is removed and the load fails (lines 80-83; `test_plugins.py::test_failed_activation_rolls_back_registrations`). A plugin that fails to load is logged and skipped; the app carries on (`_try`, lines 154-159; `test_plugins.py::test_user_folder_discovery` loads a good plugin beside a broken one). Two plugins registering the same command ID is refused (`test_plugins.py::test_duplicate_command_from_another_plugin_is_refused`).

Unloading (`unload`, lines 108-117) calls `deactivate(ctx)`, then strips every registration the plugin owns, even if `deactivate` raised. The window rebuilds when the registry changes (`jjcad/ui/main_window.py:1-7`). Today nothing in the app unloads a plugin (a search of `jjcad/` finds `unload` called only by `unload_all`, `plugins.py:119-121`); the tests do.

### 4.1 The add-on manifest (API 1.36, item E12)

**BUILT** (Phase 2.5 item E12; `jjcad/core/addons.py`; `tests/unit/test_addon_manifest.py`). Since API 1.36 a third-party add-on (sources 2 and 3 above) is a folder holding `addon.json` beside its source, and the loader reads and checks it before anything of the add-on is imported (`PluginManager.load_folder`, `load_entry_point`; for an entry point the manifest sits in the package's own folder, found with `importlib.util.find_spec` on its top-level name, which does not run it). The fields: `id` (small letters, digits and underscores; the owner name of everything it registers), `version` (any text), `api` (clauses such as `">=1.36, <2"` that `API_VERSION` must meet), `type` (`addon`), `entry` (the file imported, inside the folder), `permissions` (each permission class its commands use, with the reason in a sentence), `wheels` (bundled wheels by file name; each wheel's licence is read from its `METADATA` and held to the run mode, and an `in_process` add-on's wheels go on the import path), `license` (an SPDX expression), `run_mode` (`in_process`, allowed only when some way of meeting the licence is permissive or LGPL, MPL-2.0 counted with them; `external` for GPL and AGPL tools, decision 196: checked and kept in `PluginManager.external`, never imported, since this build starts no add-on process yet), `commands` (each command id with its help record, decision 238; the record becomes the command's help), and the optional `description` and `author`. Refused at load, each with its sentence and code: a manifest missing or malformed (`plugin.manifest`), an API range the running API does not meet (`plugin.api_range`), a licence that contradicts the run mode or names a licence JJ CAD cannot classify (`plugin.license`), a source file that imports any of `jjcad` but `jjcad.api` (`plugin.import.forbidden`, decision 122: every `.py` file under the folder read with `ast`, `import`, `from ... import` and a written `__import__` or `import_module` name; a contract check, not a sandbox); after `activate`, a command of a class not declared (`plugin.permission.undeclared`), a command registered and not listed or listed and not registered (`plugin.command.unlisted`), a help record that does not read. A refused add-on leaves nothing registered (its `deactivate` runs if `activate` did) and is kept in `PluginManager.refused` with its sentence; the app carries on. The import check reads the source files only: not compiled files, a bundled wheel's modules or an installed package's dependencies. An add-on with no `addon.json`, which loaded under API 1.35, still loads under API 1 with a deprecation warning (`PluginManager.deprecated`), its imports checked all the same, and is refused from API 2 (architecture rule 7, decision 322; S167). A built-in plug-in, or a module a script or a test hands to `load_module`, has no manifest.

A saved feature records its owner, `{"addon": id, "version": version}` (file schema 12, `migrate_v11_to_v12`; `Registry.feature_owner`). A feature whose type no loaded add-on provides opens as a `MissingFeature` placeholder (`jjcad/core/document.py`) that names the add-on it needs, is skipped by regeneration and is saved back as it was read; a later feature that fails and names the placeholder or its bodies waits (`Document.waiting`) instead of failing the open; the status bar says which, and the timeline draws each such marker as an amber warning (`tests/unit/test_addon_placeholder.py`, `tests/ui/test_timeline_placeholder.py`). The test add-on `tests/data/addons/spacers` is a whole example: a feature type, an edit command and a machine-class stub, its manifest beside them.

### 4.2 The built-in plug-ins' direct imports (architecture rule 2)

A built-in plug-in may import `jjcad.core` and `jjcad.ui` directly (rule 2); third-party add-ons may not (4.1). Item E12 moved the imports whose names the API already gives (`viewer/grid_settings.py`'s `format_length` and `parse_length`, `shell/panels.py`'s `PanelSpec` and `PanelItemSpec`); the rest are below, read from the source by `tools/kb_gen.py`, so the table follows the code.

<!-- kb:generated start:plugin-imports -->
| Plug-in | Imports of jjcad.api | Other imports | Those imports by module (statements) |
|---|---|---|---|
| `design` | 3 | 1 | `jjcad.core.parameters` 1 |
| `mcp` | 3 | 8 | `jjcad.core.logging_setup` 2, `jjcad.ui.viewer.scene` 2, `jjcad.core` 1, `jjcad.core.launch` 1, `jjcad.core.recovery` 1, `jjcad.kernel` 1 |
| `query` | 3 | 1 | `jjcad.core` 1 |
| `shell` | 26 | 15 | `jjcad.core.preferences` 3, `jjcad.core` 1, `jjcad.core.command_line` 1, `jjcad.core.errors` 1, `jjcad.core.fileformat` 1, `jjcad.core.importers` 1, `jjcad.core.permission` 1, `jjcad.core.sketch` 1, `jjcad.core.sketch.check` 1, `jjcad.core.sketch.model` 1, `jjcad.kernel.step` 1, `jjcad.ui.elided_label` 1, `jjcad.ui.shortcuts` 1 |
| `sketch` | 14 | 257 | `jjcad.core.sketch.model` 30, `jjcad.core.errors` 24, `jjcad.core.sketch` 14, `jjcad.core.sketch.dimension_display` 14, `jjcad.core.execute` 13, `jjcad.core.sketch.hittest` 13, `jjcad.core.sketch.snaps` 10, `jjcad.core.expressions` 9, `jjcad.core.sketch.value_boxes` 8, `jjcad.core.sketch.entity_types` 7, `jjcad.core.sketch.check` 6, `jjcad.core.sketch.profiles` 6, `jjcad.ui.theme` 6, `jjcad.core.sketch.editor` 5, `jjcad.core.sketch.imported` 5, `jjcad.core.sketch.transform` 5, `jjcad.core.units` 5, `jjcad.solver.backend` 5, `jjcad.core` 4, `jjcad.core.document` 4, `jjcad.core.sketch.constraints` 4, `jjcad.core.sketch.curve_types` 4, `jjcad.core.sketch.describe` 4, `jjcad.core.sketch.dimensions` 4, `jjcad.core.sketch.solve` 4, `jjcad.core.sketch.badges` 3, `jjcad.core.sketch.read_job` 3, `jjcad.core.parameters` 2, `jjcad.core.selection` 2, `jjcad.core.session` 2, `jjcad.core.sketch.dxf` 2, `jjcad.core.sketch.dxf_export` 2, `jjcad.core.sketch.insert_job` 2, `jjcad.core.sketch.judgement` 2, `jjcad.core.sketch.pattern` 2, `jjcad.core.sketch.svg` 2, `jjcad.core.sketch.svg_export` 2, `jjcad.core.values` 2, `jjcad.ui` 2, `jjcad.ui.value_box` 2, `OCP.GeomAbs` 1, `jjcad.core.schema` 1, `jjcad.core.sketch.display` 1, `jjcad.core.sketch.grid` 1, `jjcad.core.sketch.mirror` 1, `jjcad.core.sketch.modify` 1, `jjcad.core.sketch.move` 1, `jjcad.core.sketch.regions` 1, `jjcad.kernel` 1, `jjcad.kernel.text` 1, `jjcad.ui.shortcuts` 1, `jjcad.ui.viewer.interaction` 1 |
| `solid` | 4 | 0 | none |
| `viewer` | 7 | 11 | `jjcad.ui.viewer` 2, `OCP.AIS` 1, `OCP.Aspect` 1, `OCP.GeomAbs` 1, `OCP.Graphic3d` 1, `OCP.Quantity` 1, `jjcad.core.errors` 1, `jjcad.core.selection` 1, `jjcad.core.sketch` 1, `jjcad.kernel` 1 |
<!-- kb:generated end:plugin-imports -->

## 5. Writing a plugin

### 5.1 The smallest plugin, run in this session

Written for this page and run on Dwayne's PC on 2026-10-23 (in the session's scratchpad, not in the repo). The plugin, saved as `plugins\hello\__init__.py` inside a test folder:

```python
"""A minimal JJ CAD plugin: one command and a command-line alias."""

from jjcad.api import Plugin


def say_hello(session):
    return f"Hello from a plugin; the open document has {len(session.document.features)} features"


class HelloPlugin(Plugin):
    name = "hello"
    version = "0.1.0"

    def activate(self, ctx):
        ctx.register_command("hello.say", "Say hello", say_hello, category="Examples", tooltip="Says hello")
        ctx.register_command_alias("HI", "hello.say")
```

A script that loads that folder the way the app loads the user folder, runs the command as a button would and unloads it:

```python
import sys
from pathlib import Path

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.session import Session

registry = Registry()
manager = PluginManager(registry)
loaded = manager.discover_user(Path(sys.argv[1]))
print("loaded:", [(p.name, p.plugin.version, p.source) for p in loaded])
session = Session(registry)
print("invoke:", session.invoke("hello.say"))
print("aliases:", registry.command_aliases())
manager.unload("hello")
print("owners after unload:", registry.owners())
```

Its output (`.venv\Scripts\python.exe load_hello.py <the folder>`, with `JJCAD_DATA_DIR` pointed at a scratch folder):

```text
loaded: [('hello', '0.1.0', 'user')]
invoke: Hello from a plugin; the open document has 0 features
aliases: {'HI': 'hello.say'}
owners after unload: set()
```

To use it in the app, copy the `hello` folder into `%LOCALAPPDATA%\JJCAD\plugins\` and start JJ CAD: the command is found by the S search and by typing `HI` in the command line (View > Command line). It has no toolbar button: placing one takes `ctx.add_to_panel("<panel id>", "hello.say")` with a panel ID from [02-ui-map.md](02-ui-map.md) section 3.

### 5.2 A feature type: the built-in solid plugin

Copied from `jjcad/plugins/solid/features.py:8-23`. A feature reads its `params`, resolves a parameter name to millimetres through the context, builds geometry with the kernel wrappers (which validate it) and hands the result to the context, which names its faces:

```python
class BoxFeature(Feature):
    """Axis-aligned box at the origin.

    params: ``length`` (X), ``width`` (Y), ``height`` (Z); each a number in mm
    or the name of a document parameter.
    """

    type_name = "Box"

    def execute(self, ctx: RegenContext) -> None:
        result = shapes.make_box(
            ctx.resolve(self.params["length"]),
            ctx.resolve(self.params["width"]),
            ctx.resolve(self.params["height"]),
        )
        ctx.new_body(self, result)
```

And its registration, copied from `jjcad/plugins/solid/__init__.py:23-31`. A command that changes the document pushes an undoable command (`AddFeature`), never edits the list directly (rule 8):

```python
class SolidPlugin(Plugin):
    name = "solid"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_feature(BoxFeature)
        ctx.register_feature(FilletFeature)
        ctx.register_command("solid.box", "Box", add_box, category="Create")
        ctx.register_command("solid.fillet", "Fillet", add_fillet, category="Modify")
```

`solid.box` and `solid.fillet` keep programmatic signatures (a document, an undo stack and sizes) and have no toolbar button until Phase 4 gives them dialogs (`docs/status/phase-1.md`, Phase 1 decisions, "UI-invoked commands take the `Session`"). A command meant for a button, a key or the marking menu takes the `Session` as its only argument (`jjcad/core/session.py:3-6, 89-106`).

### 5.3 The rules a plugin keeps

From `CLAUDE.md` and the API docstrings:

- Import only `jjcad.api`, `jjcad.api.ui` and `jjcad.api.sketch` (section 3). If something is missing, the API is extended, with a version bump and an entry in the history (`api/__init__.py:3-5`).
- Change the document only through undoable commands pushed with `Session.push` (rule 8; [01-architecture.md](01-architecture.md) section 8).
- Never put Qt in headless code; a region or dialog factory is called as `factory(session, parent)` and returns a widget (`api/__init__.py:14-16`).
- Anything drawn over the canvas is an ordinary Qt widget or a canvas overlay painter, never a native window (`.claude/rules/ui-and-tests.md`, the standing rules until 2026-10-31 in `CLAUDE.md`).
- Every feature has a reachable on-screen control and every error message is plain English (`.claude/rules/ui-and-tests.md`).
- In the window, add a sketch constraint, a dimension or Toggle Driving through the window's own collectors: a constraint registered with `register_sketch_constraint` and picked with its tool, the Dimension tool, Toggle Driving's entry, or a refusal's `Fix` the status bar offers. On a piece too large to count at each change these hand the add to the window's look, which checks it in a worker with progress and Cancel (Phase 2.5 item E14, decisions 481 and 514). An add-on's own `Session.execute` or `invoke` of such a command from inside the window is judged at once on the window's thread, which can freeze JJ CAD for a minute on a 2,000-segment import; each such judgement logs a warning naming the command (`jjcad.core.sketch.editor`, `AT_ONCE_IN_THE_WINDOW`), and a UI test that makes one fails (`tests/judged_at_once.py`).

## 6. Testing a plugin

- **Headless**: build a fresh `Registry`, load the plugin with a `PluginManager`, call its commands and read the registry, then unload and check `registry.owners()` is empty. The worked example is `tests/unit/test_plugins.py:12-64`: its `SAMPLE_PLUGIN` registers a feature type and a command, and `test_load_register_run_unload` loads, runs, unloads and checks nothing is left. The API version tests (`tests/unit/test_api_1_5.py` to `test_api_1_9.py`) show each later registration kind, for example `test_api_1_9.py::test_register_snap_replaces_a_built_in_finder_while_loaded_and_refuses_an_unknown_group` and `test_register_command_alias_in_any_case_and_an_unknown_aliass_plain_message`.
- **With the window**: the UI fixtures load the built-in plugins into the global registry and build the real window (`tests/ui/conftest.py:48-87`; the sketch tests add the sketch plugin, `tests/ui/sketch/conftest.py:39-47`). A UI test drives real mouse and key input and judges the result on screen pixels ([09-testing-and-verification.md](09-testing-and-verification.md)).
- Every new test is seen failing first, with the feature stubbed out, and the commit message says so (`CLAUDE.md`, working rules).

> **PLANNED: Phase 14** (`ROADMAP.md`, "Phase 14: Add-on kit, installer, and updates"): public API documentation, a plugin template, an Add-on Manager to install, update and remove third-party add-ons, and running CadQuery and build123d scripts; its pass criterion is a sample third-party add-on that installs, updates and uninstalls cleanly. The parity backlog's Phase 14 rows are A1 (a Preferences dialog) and A2 (toolbar customization: Pin to Toolbar, reorder, reset) (`docs/research/fusion-parity-backlog.md`, "Phase 14: preferences and add-ons"). None of this exists today: a plugin is installed by copying its folder or with pip, and there is no screen that lists, loads or unloads plugins.

## 7. The AI-parity list (item E8c)

The charter's AI-parity rule (section 2; decisions 619 and 620): a feature is not done until an AI can do it through the MCP command layer and check its result there. The MCP add-on (`jjcad/plugins/mcp`) offers every registered command but those `Host.listed` leaves out (`jjcad/plugins/mcp/tools.py`): a machine command (decision 321), one that runs only from the window (no headless `execute`), and one that needs what a design with no window has not (the 3D view, the window). Each command it does not offer is below, with that reason and its way in now or the item or phase that makes it reachable: 53 of the 151 registered commands at item E8c (2026-12-15). `tests/unit/test_ai_parity.py` holds the list to the registry: a registered command neither offered nor listed fails it, as do a listed command the add-on offers, a row with no reason or with another reason than the add-on's, and a row for a command that is not registered; through the MCP path, `list_commands` gives the registry's commands less these. A command added or changed adds its MCP-path test, or its row here (`CLAUDE.md`, the AI-parity rule).

| Command | Label | Why the MCP path does not offer it | Its way in, now or later |
|---|---|---|---|
| `app.preferences` | Preferences | runs only from the window | `app.preferences.set` is offered (one or more by name) for the server's own run: the preferences file is the person's, read at the server's start and never written by it, so what he keeps he sets in the window |
| `app.profile_menu` | Profile | runs only from the window | none planned: the window's own menu of profiles |
| `edit.repeat` | Repeat Last | runs only from the window | none planned: the agent runs the command again through `execute` |
| `file.recover` | Recover Documents | runs only from the window | `recovery.list` is offered; a copy is opened with `recovery.open`, which needs the window |
| `help.search` | Command search | runs only from the window | `list_commands` and `describe_command` are offered: each command with its help record |
| `help.shortcuts` | Keyboard shortcuts | runs only from the window | none planned: the window's own keys |
| `parameters.change` | Change Parameters | runs only from the window | `parameters.set`, `parameters.rename` and `parameters.delete` are offered, and the `set_parameter` tool |
| `recovery.delete` | Delete Recovery Copy | needs the window, which this path has not: its record declares the need, though its headless `execute` asks none | for the planner chat (S351): a risky step on an AI path confirmed in JJ CAD's own card (decision 618), to Phase 3's planning, or the record's need taken back |
| `recovery.open` | Open Recovery Copy | needs the window, which this path has not: its record declares the need, though its headless `execute` asks none | `recovery.list` is offered; for the planner chat (S351): a risky step on an AI path confirmed in JJ CAD's own card (decision 618), to Phase 3's planning, or the record's need taken back |
| `select.select` | Select | runs only from the window | none planned: a command run through `execute` takes its entities by id; `select.clear` is offered |
| `select.window` | Window Selection | runs only from the window | none planned: a command run through `execute` takes its entities by id |
| `sketch.accept` | Accept | runs only from the window | none planned: an interactive tool's own button; a command run through `execute` is done when it returns |
| `sketch.cancel_tool` | Cancel | runs only from the window | none planned: an interactive tool's own button; a command run through `execute` is done when it returns |
| `sketch.dimension.center_tangent` | Pick Circle/Arc Center/Tangent | runs only from the window | `sketch.dimension` is offered and takes the choice in its `refs`: a circle's or an arc's id for its tangent, the id with `.center` for its centre |
| `sketch.dimension.diametral` | Diameter to centreline | runs only from the window | `sketch.dimension` is offered and takes the choice as a value (its `type`, `driven`, `diametral` and `quadrant`) |
| `sketch.dimension.driven` | Driven/Driving | runs only from the window | `sketch.dimension` is offered and takes the choice as a value (its `type`, `driven`, `diametral` and `quadrant`) |
| `sketch.dimension.lock_aligned` | Aligned | runs only from the window | `sketch.dimension` is offered and takes the choice as a value (its `type`, `driven`, `diametral` and `quadrant`) |
| `sketch.dimension.lock_horizontal` | Horizontal | runs only from the window | `sketch.dimension` is offered and takes the choice as a value (its `type`, `driven`, `diametral` and `quadrant`) |
| `sketch.dimension.lock_vertical` | Vertical | runs only from the window | `sketch.dimension` is offered and takes the choice as a value (its `type`, `driven`, `diametral` and `quadrant`) |
| `sketch.dimension.radius_diameter` | Radius/Diameter | runs only from the window | `sketch.dimension` is offered and takes the choice as a value (its `type`, `driven`, `diametral` and `quadrant`) |
| `sketch.look_at` | Look At | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `sketch.mirror.dialog` | Mirror | runs only from the window | `sketch.mirror` is offered |
| `sketch.move.dialog` | Move/Copy | runs only from the window | `sketch.move` is offered |
| `sketch.offset.dialog` | Offset | runs only from the window | `sketch.offset` is offered |
| `sketch.ok_tool` | OK | runs only from the window | none planned: an interactive tool's own button; a command run through `execute` is done when it returns |
| `sketch.pattern.circular.dialog` | Circular Pattern | runs only from the window | `sketch.pattern.circular` is offered |
| `sketch.pattern.rectangular.dialog` | Rectangular Pattern | runs only from the window | `sketch.pattern.rectangular` is offered |
| `sketch.scale.dialog` | Scale | runs only from the window | `sketch.scale` is offered |
| `sketch.spline.comb_setup` | Setup Curvature Display | runs only from the window | `sketch.spline.comb` is offered; the comb's display settings are the window's |
| `sketch.text.dialog` | Text | runs only from the window | `sketch.text` is offered |
| `view.back` | Back | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.benchmark` | Benchmark | needs the 3D view, which this path has not | none planned: a measure of the window's drawing speed |
| `view.bottom` | Bottom | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.command_line` | Command line | runs only from the window | none planned: the line is the window's; `app.preferences.set` is offered and takes its choice, `show_command_line`, but holds it for the server's own run and never saves it |
| `view.fit` | Fit | needs the 3D view, which this path has not | the `screenshot` tool gives the design framed to fit today; a chosen view: Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.fps` | Frame rate | runs only from the window | none planned: the window's own layout |
| `view.front` | Front | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.grid_settings` | Grid Settings | runs only from the window | `app.preferences.set` is offered and takes the three values its OK saves, `grid_mode`, `grid_major_mm` and `grid_subdivisions`, for the server's own run, never saved in the person's preferences file |
| `view.home` | Home | needs the 3D view, which this path has not | the `screenshot` tool gives the design framed to fit today; a chosen view: Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.iso` | Isometric | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.isolate` | Isolate | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.layout_menu` | View | runs only from the window | none planned: the window's own layout |
| `view.left` | Left | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.look_at` | Look At | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.orbit` | Orbit | runs only from the window | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.pan` | Pan | runs only from the window | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.reset_layout` | Reset layout | runs only from the window | none planned: the window's own layout |
| `view.right` | Right | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.show_browser` | Browser | runs only from the window | none planned: the window's own layout |
| `view.show_command_panel` | Command panel | runs only from the window | none planned: the window's own layout |
| `view.sketch_palette` | Sketch Palette | runs only from the window | none planned: the window's own layout |
| `view.top` | Top | needs the 3D view, which this path has not | Phase 3's planning: views at each milestone and on request (decision 618) |
| `view.zoom` | Zoom | runs only from the window | Phase 3's planning: views at each milestone and on request (decision 618) |
