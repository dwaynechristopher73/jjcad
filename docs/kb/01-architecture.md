# Architecture

**Who this is for:** anyone who needs to know how JJ CAD's code is put together before changing it, Claude Code sessions above all.
**Read this when:** you start work in a part of the code you have not touched, or you need to know where a rule from `CLAUDE.md` is enforced.

Back to [INDEX.md](INDEX.md). Related: [02-ui-map.md](02-ui-map.md) (the window, control by control), [04-plugin-api.md](04-plugin-api.md) (how a plugin registers things), [05-scripts-and-tools.md](05-scripts-and-tools.md) (the scripts), [09-testing-and-verification.md](09-testing-and-verification.md) (the tests), [10-glossary.md](10-glossary.md) (the words), [07-tricky-code-solutions.md](07-tricky-code-solutions.md) (the proven fixes behind several sections here).

Every statement about the code names its file and line, read at `phase-2-chunk-6b @ a6bc382` (2026-11-14). The tables between `kb:generated` markers are written by `python tools/kb_gen.py` from the code itself. Everything on this page describes code that exists, so its label is **BUILT** unless a line says otherwise; the evidence for each rule is named in section 15. Where the code and a plan document disagree, both paths are given (section 16).

> **Background: B-rep and constraint solving.** A *B-rep* (boundary representation) describes a solid by its skin: *faces* (bounded surfaces), the *edges* where faces meet and the *vertices* where edges meet. JJ CAD's B-rep kernel is Open CASCADE (OCCT), reached through the `cadquery-ocp` bindings (the `OCP` package); its shape type is `TopoDS_Shape`. A *constraint solver* takes a sketch's geometry as unknowns (each point's x and y, each circle's radius) and its rules as equations (this line horizontal, these two points joined, this distance 40 mm) and moves the geometry until every equation holds. The number of unknowns the equations leave free is the sketch's *degrees of freedom* (DOF); zero means *fully constrained*. JJ CAD's solver is PlaneGCS, the one inside FreeCAD's sketcher, through the `planegcs` wheel. JJ CAD keeps both behind its own thin layers (sections 6 and 7), so nothing above them names an OCCT or PlaneGCS type it does not have to.

## 1. The three layers

`CLAUDE.md` (Architecture rules, rule 1) sets three layers with a strict direction: `core` never imports from `ui`, `ui` calls `core`, and modules (plugins) call both through the public API.

| Layer | Folders | Holds | May import |
|---|---|---|---|
| core (no Qt) | `jjcad/core/`, `jjcad/kernel/`, `jjcad/solver/` | the document and its history, the registry, undo, the file format, units, expressions and parameters, the sketch model, the DXF and SVG readers and writers (chunk 6), the OCCT wrappers, the solver | the standard library, `OCP`, `planegcs`, `pyclipr` (chunk 5, `core/sketch/offset.py`) and `ezdxf` (chunk 6, `core/sketch/dxf.py` and `dxf_export.py`), the last two imported inside the functions that use them; never `PySide6`, `jjcad.ui` or `jjcad.plugins` |
| ui (Qt) | `jjcad/ui/` | the host window, the 3D viewer, the marking menu, the command search, value boxes, layout and shortcuts | `core`, `PySide6` |
| public API | `jjcad/api/` (`__init__.py` headless, `sketch.py` headless, `ui.py` Qt-facing) | the names a plugin may use | `core`; `ui.py` also `jjcad.ui` |
| plugins | `jjcad/plugins/<name>/` (six built-in: `shell`, `viewer`, `solid`, `sketch`, `query`, `design`) | every command, toolbar entry, dock and tool | the API (see the note below) |
| companions | `jjcad/companions/` | launchers for outside programs | empty today: **PLANNED: Phase 12** (`ROADMAP.md`, Companion links) |

How rule 1 is held: the layers contract in `pyproject.toml` (`[tool.importlinter]`, lines 114-123: `jjcad.ui` above the three core packages `jjcad.core : jjcad.kernel : jjcad.solver`), checked by the gate's static checks (`tools/static_checks.py`, chunk 6 item B9) and by `tests/unit/test_static_checks.py::test_the_layers_contract_is_kept_on_today_s_tree`. A search re-run on 2026-11-02 for any `PySide6`, `jjcad.ui` or `jjcad.plugins` import (at any indentation) under `jjcad/core`, `jjcad/kernel` and `jjcad/solver`, chunk 6's DXF and SVG modules included, finds one: the plugin loader's `import jjcad.plugins as builtin_pkg` (`jjcad/core/plugins.py:125`), which lists the built-in packages to load and is outside the contract, whose layers name `jjcad.ui` only. Where Qt is unavoidable in core-side code it is imported inside a function in a plugin, never in core (the inference dwell timer, `jjcad/plugins/sketch/tools.py:101-108`).

**A disagreement found here (reported, not changed):** `CLAUDE.md` says modules call `core` and `ui` "through the public API", and `jjcad/api/__init__.py:3-5` says "This is the only module plugins import. Built-in modules use it too". The built-in plugins also import `jjcad.core`, `jjcad.ui`, `jjcad.kernel` and `jjcad.solver` directly: a search in this session counts 88 such import lines in 24 files under `jjcad/plugins/` (for example `jjcad/plugins/shell/file_commands.py:19-20` imports `jjcad.core.fileformat` and `jjcad.core.importers`). Every *registration* still goes through `PluginContext` (rule 2 holds for what appears in the app); it is the helper code that reaches past the API. Recorded for Dwayne in section 16 and settled by his decision in chunk 5 item 0 (2026-10-24, `03058fe`): `CLAUDE.md` rule 2 now reads that built-in plugins may import `core` and `ui` directly while third-party plugins use the API only, the refactor revisited in Phase 2.5.

## 2. The module map

<!-- kb:generated start:module-map -->
| Module | Lines | What it is (first docstring line) |
|---|---|---|
| `jjcad/__init__.py` | 3 | JJ CAD: a desktop CAD/CAM application for Jack James LLC. |
| `jjcad/__main__.py` | 72 | Entry point: ``python -m jjcad [--sample \| --benchmark] [file]``. |
| `jjcad/api/__init__.py` | 1222 | JJ CAD public plugin API, version 1.22.0. |
| `jjcad/api/sketch.py` | 59 | Sketch half of the public API (API 1.6 to 1.10): the sketch model, entity specs, constraint specs, dimension specs and their layout, picking, solver report, plane and result types, the ``SketchEditor`` and the create tools' value boxes (``ToolValueBoxes``), the snap finders' types (``Snap``, ``SnapQuery``, ``SnapContext``) and, since 1.10 (Phase 2 chunk 5), the modify operations' modules (``geometry2d``, ``modify``, ``offset``, ``mirror``, ``pattern``, ``scale``, ``relocate``, ``move``) with ``MoveSpec``, ``MoveResult`` and ``MOVE_TYPES``, so a plugin's sketch tool works on the same objects the built-in tools do. No Qt. |
| `jjcad/api/ui.py` | 191 | Qt-facing half of the public plugin API (import only from UI plugins). |
| `jjcad/companions/__init__.py` | 1 | jjcad.companions |
| `jjcad/core/__init__.py` | 1 | jjcad.core |
| `jjcad/core/addons.py` | 521 | The add-on manifest (Phase 2.5 item E12; decisions 122, 196, 237 and 238). |
| `jjcad/core/collecting.py` | 123 | Python's cyclic garbage collector kept to one thread while a window is open (Phase 2.5 item E28; no Qt). |
| `jjcad/core/command_line.py` | 108 | The command line's input (Phase 2 chunk 4 item 13; plan departures 1 to 3 and 33 to 35; reference section 16: an AutoCAD-style addition, Fusion has only the S search box). |
| `jjcad/core/command_search.py` | 47 | Ranking for the S-key command search (no Qt, so it is unit-tested headless). |
| `jjcad/core/commands.py` | 738 | Undoable document edits (command pattern, rule 8). |
| `jjcad/core/document.py` | 689 | Document model: an ordered, replayable feature history. |
| `jjcad/core/errors.py` | 334 | Error objects (Phase 2.5 item E6a): a refusal is one object. |
| `jjcad/core/execute.py` | 245 | The typed way through a command (Phase 2.5; item E7 builds the path a read command takes, item E3a the transaction a mutating one runs in). |
| `jjcad/core/expressions.py` | 712 | Expressions for dimensions and parameters (Phase 2 chunk 3, reference section 10.4). |
| `jjcad/core/fileformat.py` | 574 | The ``.jjcad`` project file at schema ``SCHEMA_VERSION``; older files migrate through ``MIGRATIONS``. |
| `jjcad/core/handles.py` | 199 | Handles (Phase 2.5 item E2): a typed, saved reference to something in a design, and its lookup. |
| `jjcad/core/importers.py` | 222 | Importing geometry from outside files, in a worker process. |
| `jjcad/core/jobs.py` | 788 | Heavy work as a job in a worker process (Phase 2.5 item E11; architecture rule 12). |
| `jjcad/core/journal.py` | 684 | The record of commands (Phase 2.5 item E3b; API 1.23): every committed step of a design as one JSON line, kept in JJ CAD's own folder, read back by ``history.list`` and ``history.diff`` and run again by ``replay``. |
| `jjcad/core/launch.py` | 30 | The start both launches share (Phase 2.5 item E8d): the window's (``jjcad.ui.app.build``) and the MCP server's (``jjcad.plugins.mcp.server.start``), so an AI's session and the person's are made the same way. |
| `jjcad/core/logging_setup.py` | 316 | Logging and crash reports. |
| `jjcad/core/naming.py` | 253 | Stable element naming. |
| `jjcad/core/parameters.py` | 431 | Document parameters, version 2 (Phase 2 chunk 3, reference section 10.4 and 10.5). |
| `jjcad/core/permission.py` | 180 | The permission classes, enforced by who asks (Phase 2.5 item E4; decisions 198 and 307). |
| `jjcad/core/plugins.py` | 278 | Plugin discovery and lifecycle. |
| `jjcad/core/preferences.py` | 158 | User preferences: ``<app data>/preferences.json`` beside ``layout.json``. |
| `jjcad/core/query.py` | 93 | The query API's two own answers (Phase 2.5 item E7): a design's summary and a measure. Both only read; the commands ``query.summary`` and ``query.measure`` (the built-in ``query`` plugin) call them, as ``query.snapshot`` and ``query.diff`` call ``jjcad.core.state``. Lengths are millimetres (architecture rule 9), areas square millimetres, volumes cubic millimetres. |
| `jjcad/core/recovery.py` | 404 | Recovery copies of unsaved work, and the previous versions of saved files (Phase 2.5 item E13; decisions 197, 296 and 300). Both live in JJ CAD's own folder (``logging_setup.recovery_dir`` and ``backup_dir``): nothing is written beside a design file but the save's own safe replace. |
| `jjcad/core/registry.py` | 1176 | Registry of feature types, commands and UI contributions. |
| `jjcad/core/sample.py` | 24 | The sample part: the Phase 0 box with one filleted edge. |
| `jjcad/core/schema.py` | 188 | JJ CAD's own validator of a command's parameters (Phase 2.5 item E1a, decision 188). |
| `jjcad/core/selection.py` | 118 | Selection helpers shared by core, the viewer and the UI (no Qt). |
| `jjcad/core/session.py` | 863 | The editing session: one open document, its undo stack, and the selection. |
| `jjcad/core/sketch/__init__.py` | 37 | The sketch document model (no Qt): entities, constraints and dimensions in sketch-plane millimetres, the solver bridge and the OCCT geometry built from a solved sketch. See docs/PHASE2-PLAN.md, section 2.1. |
| `jjcad/core/sketch/badges.py` | 487 | Where constraint badges sit (reference 9.2, 6.8, 14.9; no Qt). |
| `jjcad/core/sketch/carry.py` | 328 | A built sketch carried from a worker process to the app's (Phase 2.5 item E28; architecture rule 12). |
| `jjcad/core/sketch/check.py` | 320 | What is wrong inside a sketch, in plain words, and the sketch's reach (Phase 2.5 item E25; decisions 358 and 365). |
| `jjcad/core/sketch/constraints.py` | 374 | The constraint tools' rules (reference 9.1, 9.2, 14.10, 14.11; no Qt). |
| `jjcad/core/sketch/curve_types.py` | 702 | The chunk 4 entity types: ellipse, fit-point spline, control-point B-spline and text (Phase 2 chunk 4 item 3; no Qt), and chunk 5's elliptical arc, what Trim and Break leave of an ellipse (item 2). Registered through the same ``EntitySpec`` table as the built-ins (``core.sketch.entity_types``) and, by the sketch plugin, through API 1.9 like an add-on's. |
| `jjcad/core/sketch/describe.py` | 281 | Constraints and geometry named in plain English (Phase 2 chunk 3 item 5, chunk 2 finding 5; no Qt). |
| `jjcad/core/sketch/dimension_display.py` | 480 | How a dimension is drawn (Phase 2 chunk 3 item 6, reference 3 and 10; no Qt). The screen geometry of a dimension's text, dimension line, extension lines, arrow heads and angle arc, the text's place in sketch coordinates, the label text, and the ``DimensionSpec`` a plugin registers through API 1.8 ``register_sketch_dimension(type, spec)``. |
| `jjcad/core/sketch/dimensions.py` | 278 | Dimensions measured from the geometry, and the solver's view of them (Phase 2 chunk 3 item 4, reference section 10; no Qt, no solver). |
| `jjcad/core/sketch/display.py` | 120 | Which display style each sketch entity gets (no Qt, no OCCT). |
| `jjcad/core/sketch/drag.py` | 152 | Direct drag of sketch geometry with the live solver (reference 6.9, no Qt). |
| `jjcad/core/sketch/dxf.py` | 909 | DXF reading through ezdxf (Phase 2 chunk 6 item X3; decision 159; no Qt). |
| `jjcad/core/sketch/dxf_export.py` | 274 | DXF writing through ezdxf (Phase 2 chunk 6 item X5; decision 159; no Qt). |
| `jjcad/core/sketch/editor.py` | 2382 | ``SketchEditor``: the sketch being edited, and ``EditSketch``, the one undoable command every sketch action becomes (plan 2.4). |
| `jjcad/core/sketch/entity_types.py` | 281 | Sketch entity types (API 1.9 ``register_sketch_entity``; Phase 2 chunk 4 item 2; no Qt). |
| `jjcad/core/sketch/geometry2d.py` | 770 | Curve geometry for the modify tools (Phase 2 chunk 5 item 2; no Qt). |
| `jjcad/core/sketch/grid.py` | 105 | The sketch grid's spacing and its snap step (reference 2.2; chunk 6b item N20, backlog P14; no Qt). |
| `jjcad/core/sketch/hittest.py` | 291 | Picking, snapping and box selection on the projected 2D geometry (no Qt). |
| `jjcad/core/sketch/imported.py` | 562 | Geometry read from an outside 2D file, and its placement in a sketch (Phase 2 chunk 6 items X3, X6 and X7; no Qt). |
| `jjcad/core/sketch/insert_job.py` | 188 | Insert SVG and Insert DXF of a large drawing in a worker (Phase 2.5 item E28; architecture rule 12). |
| `jjcad/core/sketch/judgement.py` | 316 | A new constraint's, a new dimension's or Toggle Driving's judgement on a sketch piece too large to count at each change (Phase 2.5 item E14, decision 481; queue row Q28, the ``hamilton`` subagent's FAIL of session PP40, row 1). |
| `jjcad/core/sketch/mirror.py` | 99 | The sketch Mirror: the model operation (Phase 2 chunk 5 item 6; reference 7, 9.2, 14.13; U36, U37; decision 1 of 2026-10-24; no Qt). |
| `jjcad/core/sketch/model.py` | 871 | Sketch entities, constraints and dimensions, and the ``Sketch`` container. |
| `jjcad/core/sketch/modify.py` | 1056 | Split, trim and extend a sketch curve, re-attaching what can survive (Phase 2 chunk 5 item 2; no Qt), and round a corner with a fillet (item 4, the last section). ``Sketch.split_entity``, ``Sketch.trim_entity`` and ``Sketch.extend_entity`` call these; Break, Trim, Extend (item 3) and Fillet (item 4) are the tools on top. The geometry is ``core.sketch.geometry2d``'s. |
| `jjcad/core/sketch/move.py` | 345 | The sketch Move/Copy: the model operation (Phase 2 chunk 5 item 9; reference 6.7, 14.14; U40, U64, U65; P20; departure 41; decisions 39 and 40; no Qt). |
| `jjcad/core/sketch/offset.py` | 1180 | The sketch Offset: the geometry and the model operation (Phase 2 chunk 5 item 5; reference 6.5, 14.13; U21, U36, U41; no Qt). |
| `jjcad/core/sketch/orientation.py` | 470 | Which way round a sketch is, and a dimension edit that keeps it (Phase 2.5 item E10). |
| `jjcad/core/sketch/passes.py` | 34 | The sketch's whole-sketch passes, counted (Phase 2.5 item E14c, decisions 533 and 541 (c)). |
| `jjcad/core/sketch/pattern.py` | 421 | The sketch patterns: the model operation (Phase 2 chunk 5 item 7; reference 7, 14.13; U36, U38, U55 to U57, U60 to U63; decisions 2, 3, 18 to 21 and 26 to 31; departure 43; no Qt). |
| `jjcad/core/sketch/profiles.py` | 717 | The 3D side of a sketch: its plane, its OCCT edges, closed profiles and stable element names. |
| `jjcad/core/sketch/read_job.py` | 170 | A large SVG or DXF read for its Insert dialog in a worker (Phase 2.5 item E28; architecture rule 12). |
| `jjcad/core/sketch/regions.py` | 1127 | Closed regions of a sketch: the full planar region split (reference 2.1, 8; no Qt). |
| `jjcad/core/sketch/relocate.py` | 509 | Relocating selected geometry rewritten in place (Phase 2 chunk 5 items 8 and 9: Scale, Move/Copy; reference 6.6, 6.7, 14.14; U39, U40; departure 41; no Qt). |
| `jjcad/core/sketch/scale.py` | 173 | The sketch Scale: the model operation (Phase 2 chunk 5 item 8; reference 6.6; U21, U39; P20; departure 41; no Qt). |
| `jjcad/core/sketch/shown.py` | 122 | A large sketch made ready to draw, off the window's thread (Phase 2.5 item E28; architecture rule 12). |
| `jjcad/core/sketch/snaps.py` | 579 | Object snaps, tracking and the grid snap (Phase 2 chunk 4 item 5; reference 2.3, 9.3, 14.7; no Qt). |
| `jjcad/core/sketch/solve.py` | 1318 | Build the solver system from a ``Sketch``, run it and write the result back. |
| `jjcad/core/sketch/splines.py` | 368 | B-spline helpers for the sketch's fit-point and control-point splines (Phase 2 chunk 4; no Qt). |
| `jjcad/core/sketch/svg.py` | 927 | SVG reading, our own parser (Phase 2 chunk 6 item X6; decisions 161 and 162; no Qt). |
| `jjcad/core/sketch/svg_export.py` | 250 | SVG writing (Phase 2 chunk 6 item X8; a JJ CAD addition, Fusion has none [A10]; no Qt). |
| `jjcad/core/sketch/transform.py` | 133 | Copies and moves of sketch entities by a similarity map (Phase 2 chunk 5 items 6 to 8: Mirror, the patterns and Scale; reference 6.6, 7; no Qt). |
| `jjcad/core/sketch/value_boxes.py` | 195 | ``ToolValueBoxes`` (API 1.8, Phase 2 chunk 3 item 9): the on-canvas value boxes a create tool shows while placing geometry (reference section 4, 14.4; U9, U10). No Qt: this is the state the tool reads and the host's widgets mirror. |
| `jjcad/core/state.py` | 473 | The state dump: what the app holds, as one versioned JSON document (Phase 2 chunk 6 item T1). |
| `jjcad/core/thumbnail.py` | 44 | Thumbnail helpers. |
| `jjcad/core/units.py` | 120 | Length units. |
| `jjcad/core/values.py` | 69 | A command's values (Phase 2.5 item E3a): a length or an angle given to a command is a number in database units (millimetres, degrees: architecture rule 9) or an expression string that may carry its unit and name the design's parameters, as Fusion's ``ValueInput`` takes a real or a string. A plain number inside a string is read in the design's unit, as it is everywhere an expression is typed. |
| `jjcad/kernel/__init__.py` | 1 | jjcad.kernel |
| `jjcad/kernel/bspline2d.py` | 317 | A 2D B-spline from another program's knots and weights, in the form the sketch's control-point B-spline takes (Phase 2 chunk 6 item X3), and a sketch curve in the forms another program's file takes (item X5; no Qt, no ``core`` imports). |
| `jjcad/kernel/carry.py` | 212 | Shapes and 2D curves carried from one process to another in files (Phase 2.5 item E28; architecture rule 12). |
| `jjcad/kernel/measure.py` | 93 | What a shape measures (Phase 2.5 item E7): volume, area, the centre of mass and the bounding box, in millimetres. |
| `jjcad/kernel/meshes.py` | 55 | Triangle meshes (no UI). |
| `jjcad/kernel/shapes.py` | 95 | Primitive and modifying operations, each returning the shape plus the OCCT history needed for stable naming. |
| `jjcad/kernel/shown.py` | 159 | A large drawing shown as plain vertex arrays (Phase 2.5 item E28; architecture rule 12). |
| `jjcad/kernel/step.py` | 148 | STEP reading (no UI, no subprocess logic here). |
| `jjcad/kernel/step_worker.py` | 98 | The STEP import's work, run in a worker process: a STEP file is read and validated and the result written to a directory, so a crash in OCCT's reader or checker takes down the worker, never the app (rule 10). |
| `jjcad/kernel/text.py` | 218 | Text outlines from the system fonts through OCCT (Phase 2 chunk 4 item 4; no Qt, no ``core`` imports). |
| `jjcad/kernel/topo.py` | 112 | Topology helpers over OCP: sub-shape enumeration, adjacency, identity. |
| `jjcad/kernel/validate.py` | 55 | Shape validation and healing. |
| `jjcad/plugins/__init__.py` | 1 | jjcad.plugins |
| `jjcad/plugins/design/__init__.py` | 143 | Built-in design plugin (Phase 2.5): the operations on a design itself that need no window. Item E3a registered the first, ``parameters.set``; item E5a adds the parameters' other operations and a feature's removal and suppression. |
| `jjcad/plugins/design/help.py` | 41 | The design plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it, Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by. |
| `jjcad/plugins/design/records.py` | 85 | The typed records of the design plugin's commands (Phase 2.5 items E3a and E5a; API 1.22): each one's parameters and what it answers with, in the schema subset ``jjcad.core.schema`` checks. |
| `jjcad/plugins/mcp/__init__.py` | 19 | The bundled MCP add-on (Phase 2.5 item E8): JJ CAD served over MCP's stdio transport, on a design with no window. |
| `jjcad/plugins/mcp/__main__.py` | 8 | ``python -m jjcad.plugins.mcp``: the MCP add-on's server (``server.py``). |
| `jjcad/plugins/mcp/screenshot.py` | 74 | The ``screenshot`` tool's picture: the design drawn off screen through the viewer's own scene (Phase 2.5 item E8). |
| `jjcad/plugins/mcp/server.py` | 179 | The MCP add-on's server: JJ CAD over MCP's stdio transport on a design with no window (Phase 2.5 item E8). |
| `jjcad/plugins/mcp/tools.py` | 563 | The MCP add-on's fifteen tools, with no MCP library in them (Phase 2.5 item E8; the SDK's glue is ``server.py``). |
| `jjcad/plugins/query/__init__.py` | 108 | Built-in query plugin (Phase 2.5 items E7 and E3b): six commands of class ``read`` that answer with data and need no window. A script, a test and the MCP add-on (item E8) run them through ``Session.execute``: |
| `jjcad/plugins/query/help.py` | 47 | The query plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it, Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by. |
| `jjcad/plugins/query/records.py` | 187 | The typed records of the query plugin's commands (Phase 2.5 items E7 and E3b; API 1.21 and 1.23): each one's parameters and what it answers with, in the schema subset ``jjcad.core.schema`` checks. All six are of class ``read``: none changes the design, a file or the window. Lengths are millimetres, areas square millimetres, volumes cubic millimetres. |
| `jjcad/plugins/shell/__init__.py` | 203 | Built-in shell plugin: the Fusion-style layout regions, workspaces, toolbar tabs and panels, and the file and edit commands. Registered through the same public API a third-party add-on uses (rule 2). |
| `jjcad/plugins/shell/app_bar.py` | 62 | Application bar: file and edit buttons on the left, the document title, then the View and Help buttons at the right end (where Fusion keeps its help and profile buttons). |
| `jjcad/plugins/shell/browser.py` | 271 | Browser tree: the document, its settings, origin, bodies and sketches. |
| `jjcad/plugins/shell/command_dialogs.py` | 180 | Right-docked command dialog host. |
| `jjcad/plugins/shell/command_line.py` | 243 | The command line (Phase 2 chunk 4 item 13; plan departures 1 to 3 and 33 to 35; reference section 16: an AutoCAD-style addition, Fusion has only the S search box, which stays as it is). |
| `jjcad/plugins/shell/document_settings.py` | 135 | Document Settings > Units: Change Active Units (Phase 2 chunk 6 item X2, backlog P23). |
| `jjcad/plugins/shell/file_commands.py` | 564 | File and edit commands for the app bar. Each takes the session. |
| `jjcad/plugins/shell/help.py` | 161 | The shell plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it, Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by. |
| `jjcad/plugins/shell/layout_commands.py` | 58 | The View menu (right end of the app bar, where Fusion keeps File > View): show or hide the Browser, the Command panel and the command line, reset the layout. The commands talk to the window through ``session.ui``. |
| `jjcad/plugins/shell/panels.py` | 244 | Panel rendering shared by the app bar and the toolbar. |
| `jjcad/plugins/shell/preference_ops.py` | 37 | JJ CAD's preferences as a typed operation (Phase 2.5 item E5e; API 1.30). |
| `jjcad/plugins/shell/preferences_dialog.py` | 203 | Preferences, opened from the profile button at the app bar's right end (chunk 6b item N26, decision 270). |
| `jjcad/plugins/shell/records.py` | 207 | The typed records of the shell plugin's commands (Phase 2.5 item E1a; API 1.18): each command's permission class, its kind and what it needs, in one table the plugin's ``activate`` hands to ``PluginContext.describe_commands``. The classes are ``jjcad.core.registry.PERMISSIONS``' (read: nothing but the view, the selection and the window's layout changes; edit: the open design or JJ CAD's own preferences change, and Undo or the same dialog takes it back; destructive: Undo cannot bring it back; external: a file outside JJ CAD's own folder is written); item E4 enforces them. ``operation``: the command does work of its own; ``ui``: a switch, a dialog's shell or a key that acts inside a running tool. A parameter schema is added to a row by the item that gives the command its ``execute`` (E3a, E5a to E5f). |
| `jjcad/plugins/shell/recover_documents.py` | 232 | Recover Documents (Phase 2.5 item E13): the recovery copies JJ CAD keeps of designs that were never saved, listed with Open and Delete, as Fusion's File > Recover Documents lists them ("The recovered design opens in a document tab."; "The recovery file is removed from the cache."; https://help.autodesk.com/cloudhelp/ENU/Fusion-Designs/files/ASM-RECOVER-DESIGN.htm). What a copy is, and how long it stays, is ``jjcad.core.recovery``. |
| `jjcad/plugins/shell/shortcut_list.py` | 82 | The keyboard shortcut list: a command dialog in the right dock, opened by the Help button or Ctrl+/. Rows come from the window's shortcut bindings (every command with a shortcut, grouped by category), so a plugin's keys appear here without any extra registration. A filter field narrows the list and doubles as the chunk 4 text-entry test field. |
| `jjcad/plugins/shell/timeline.py` | 135 | Timeline strip: one marker per feature, in history order. |
| `jjcad/plugins/shell/toolbar.py` | 141 | Toolbar: tabs for the active workspace, each tab a row of panels. |
| `jjcad/plugins/shell/workspace_selector.py` | 59 | Workspace selector: the drop-down at the left of the toolbar row. |
| `jjcad/plugins/sketch/__init__.py` | 1005 | Built-in sketch plugin (Phase 2). Chunk 1: the ``Sketch`` feature with regeneration, profiles and stable edge names; Create Sketch with the plane pick; the contextual Sketch tab with Line (L), 2-Point Rectangle (R), Center Diameter Circle (C) and Finish Sketch; Edit Sketch; the marking menu's sketch wedges; the overlay painter. Chunk 2: the constraint tools, the palette options. Chunk 3: the dimension types (API 1.8), Sketch Dimension (D) with its right-click overrides, Toggle Driven / Driving. Registered through the public API like any add-on (rule 2). |
| `jjcad/plugins/sketch/arc_tools.py` | 577 | Chunk 4 item 9: the arcs (reference 5.4; U12, U15; spike C). |
| `jjcad/plugins/sketch/comb_dialog.py` | 155 | Setup Curvature Display (Phase 2 chunk 6b item N17, backlog P3; reference 5.8; Confirm row U99). |
| `jjcad/plugins/sketch/constraint_ops.py` | 390 | The sketch's constraints and dimensions as typed operations (Phase 2.5 item E5c; API 1.28). |
| `jjcad/plugins/sketch/constraint_tools.py` | 156 | The Constraints panel's tools as one canvas interaction (reference 9.1, 9.2, 14.10, 14.11; API 1.6 sketch tool, API 1.7 constraint spec). |
| `jjcad/plugins/sketch/controller.py` | 1027 | Sketch mode in the window: Create Sketch's plane pick, entering and leaving the mode, the active sketch's display on the topmost layer, the tools on the canvas, the DOF label and the status messages. |
| `jjcad/plugins/sketch/create_ops.py` | 302 | The sketch's create tools as typed operations (Phase 2.5 item E5b; API 1.27). |
| `jjcad/plugins/sketch/dimension_box.py` | 282 | The dimension value box (Phase 2 chunk 3 item 8, reference 10.1, 10.2, 10.4): the one ``ValueBox`` opened over a dimension's text. |
| `jjcad/plugins/sketch/dimension_tool.py` | 414 | The Sketch Dimension tool (D), reference 10.1 (Phase 2 chunk 3 item 7). |
| `jjcad/plugins/sketch/edit_ops.py` | 210 | A drag let go, the palette's Linetype and its check boxes as typed operations (Phase 2.5 item E5e; API 1.30). |
| `jjcad/plugins/sketch/ellipse_tools.py` | 173 | Chunk 4 item 10: Ellipse (reference 5.6; spike C; departure 6). |
| `jjcad/plugins/sketch/examples.py` | 129 | An example of valid values, with the start it needs, for every command of the sketch plugin (Phase 2.5 item E5f; ``CommandSpec.example``, API 1.31): what the every-command test runs with no window, and what a tool host can show as a first call. Each start is typed commands run in order on a new design; ``{tmp}`` is a folder of the caller's. |
| `jjcad/plugins/sketch/export_tools.py` | 348 | Export DXF (Phase 2 chunk 6 item X5; the SPEC's X5; Confirm row DX10). |
| `jjcad/plugins/sketch/feature.py` | 222 | ``SketchFeature``: the one history feature that holds a whole sketch in its params (plan 2.1), registered through the public API like every other feature. |
| `jjcad/plugins/sketch/file_ops.py` | 420 | Insert DXF, Insert SVG, Export DXF and Export SVG as typed operations (Phase 2.5 item E5f; API 1.31). |
| `jjcad/plugins/sketch/help.py` | 518 | The sketch plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it, Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by. |
| `jjcad/plugins/sketch/insert_display.py` | 228 | What Insert DXF and Insert SVG show on the canvas before OK (chunk 6b item F22, decision 283, Confirm row U108). |
| `jjcad/plugins/sketch/insert_read.py` | 176 | A large file in an Insert dialog: read by a worker and shown by its arrays (Phase 2.5 item E28). |
| `jjcad/plugins/sketch/insert_svg_tools.py` | 752 | Insert SVG (Phase 2 chunk 6 item X7; the SPEC's X7; [A6] [A7]; Confirm rows DX15, DX19, DX21 and DX22). |
| `jjcad/plugins/sketch/insert_tools.py` | 917 | Insert DXF (Phase 2 chunk 6 item X4; the SPEC's X4; Confirm rows DX1 and DX8). |
| `jjcad/plugins/sketch/insert_worker.py` | 269 | Insert SVG and Insert DXF of a large drawing on the Job class (Phase 2.5 item E28; architecture rule 12). |
| `jjcad/plugins/sketch/judging.py` | 258 | The window's new constraint, new dimension and Toggle Driving on a sketch piece too large to count at each change (Phase 2.5 item E14, decision 481; queue row Q28). |
| `jjcad/plugins/sketch/mirror_tools.py` | 415 | Mirror (Phase 2 chunk 5 item 6; reference 7, 9.2, 14.2, 14.13; U36, U37; departures 40 and 42). |
| `jjcad/plugins/sketch/modify_ops.py` | 600 | The sketch's modify tools as typed operations (Phase 2.5 item E5d; API 1.29). |
| `jjcad/plugins/sketch/modify_tools.py` | 453 | The Modify panel's Fillet (chunk 5 item 4; reference 6.1, 14.2; U19, U35), Trim (T), Extend and Break (Phase 2 chunk 5 item 3; reference 6.2 to 6.4, 14.15; API 1.6 sketch tools). |
| `jjcad/plugins/sketch/move_tools.py` | 508 | Move/Copy (Phase 2 chunk 5 item 9; reference 6.7, 14.2, 14.14; U40, U64; P20; decision 39; departures 40 to 42). |
| `jjcad/plugins/sketch/offset_tools.py` | 493 | Offset (O) (Phase 2 chunk 5 item 5b; reference 6.5, 11, 14.2, 14.13; U21, U36, U41; departures 40 and 42). |
| `jjcad/plugins/sketch/painter.py` | 861 | The sketch plugin's canvas overlay painter (API 1.6): the rubber preview of the entity being drawn, the snap marker, the green check mark at a line chain's current endpoint, the constraint badges (chunk 2) and the dimensions (chunk 3), painted with QPainter in logical pixels over the canvas. Everything that is geometry lives in the OCCT view; this is screen-space only (plan 2.3). |
| `jjcad/plugins/sketch/palette.py` | 250 | The Sketch Palette (reference 2.1, plan 1.1 palette row, answer 9): a right-docked region shown while a sketch is open. |
| `jjcad/plugins/sketch/parameter_check.py` | 259 | The window's run of a parameter command whose new value moves a sketch piece too large to count at each change (Phase 2.5 item E14e, decision 541 (b); S234 (2)). |
| `jjcad/plugins/sketch/parameters_panel.py` | 751 | Change Parameters (Phase 2 chunk 3 item 10, reference 10.5): Fusion's Parameters dialog, a window of its own over the canvas (the main window's ``dialog`` slot, chunk 6b item F10, decision 230; until then a modeless right-dock region). It is modal: nothing else reaches the window until it closes (OK, Esc or its close button), as Fusion's "cannot be up at the same time" as other design work; the design updates behind it as the parameters are edited. On the Sketch tab's Modify panel and the Solid tab's Modify panel (parameters belong to the document). |
| `jjcad/plugins/sketch/pattern_tools.py` | 656 | Rectangular Pattern and Circular Pattern (Phase 2 chunk 5 item 7; reference 7, 14.2, 14.13; U36, U38, U55 to U57, U60 to U63; decisions 18 to 21 and 26 to 31; departures 40, 42 and 43). |
| `jjcad/plugins/sketch/polygon_tools.py` | 253 | Chunk 4 item 10: Polygon in its three modes (reference 5.5; U14; spike C; departures 7 and 20). |
| `jjcad/plugins/sketch/records.py` | 162 | The typed records of the sketch plugin's commands (Phase 2.5 item E1a; API 1.18): each command's permission class, its kind and what it needs, in one table the plugin's ``activate`` hands to ``PluginContext.describe_commands``. The classes are ``jjcad.core.registry.PERMISSIONS``' (read: nothing but the view, the selection and the window's layout changes; edit: the open design or JJ CAD's own preferences change, and Undo or the same dialog takes it back; destructive: Undo cannot bring it back; external: a file outside JJ CAD's own folder is written); item E4 enforces them. ``operation``: the command does work of its own; ``ui``: a switch, a dialog's shell or a key that acts inside a running tool. A parameter schema is added to a row by the item that gives the command its ``execute`` (E3a, E5a to E5f). |
| `jjcad/plugins/sketch/scale_tools.py` | 288 | Scale (Phase 2 chunk 5 item 8; reference 6.6, 14.2; U21, U39; P20; departures 40 and 42). |
| `jjcad/plugins/sketch/shape_tools.py` | 957 | Chunk 4 item 8: the Create panel's other rectangles and circles, and Point (reference 5.2, 5.3, 5.10, 2.1 Feature Options; U12, U13, U16; departures 13, 14, 15). |
| `jjcad/plugins/sketch/slot_tools.py` | 526 | Chunk 4 item 10: Slot in its five modes (reference 5.7; spike C; departure 8). |
| `jjcad/plugins/sketch/spline_tools.py` | 376 | Fit Point Spline (Phase 2 chunk 4 item 11; reference 5.8, U16; departures 25 to 28). |
| `jjcad/plugins/sketch/staged.py` | 301 | A create tool placed by a fixed sequence of clicks, each with its own value boxes (chunk 4 item 10: Polygon, Slot, Ellipse; reference 5.5 to 5.7). |
| `jjcad/plugins/sketch/text_tools.py` | 388 | Text (Phase 2 chunk 4 item 12; reference 5.11, U18; departures 9, 10 and 32). |
| `jjcad/plugins/sketch/tool_boxes.py` | 266 | The create tools' value boxes on screen (Phase 2 chunk 3 item 9): one ``ValueBox`` widget per field of the running tool's ``ToolValueBoxes`` (API 1.8), drawn beside the cursor on the canvas host and kept in step with the tool's state after every move, keystroke and placement. |
| `jjcad/plugins/sketch/tools.py` | 1462 | Chunk 1 sketch tools as canvas interaction handlers (API 1.6): Line (L), 2-Point Rectangle (R), Center Diameter Circle (C). |
| `jjcad/plugins/solid/__init__.py` | 84 | Built-in solid-modelling plugin. Phase 0 provides Box and Fillet; Phase 4 adds the rest. Registered through the public API like any third-party add-on. |
| `jjcad/plugins/solid/features.py` | 42 | Box and Fillet features. |
| `jjcad/plugins/solid/help.py` | 23 | The solid plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it, Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by. |
| `jjcad/plugins/solid/records.py` | 79 | The typed records of the solid plugin's commands (Phase 2.5 item E1a; API 1.18): each command's permission class, its kind and what it needs, in one table the plugin's ``activate`` hands to ``PluginContext.describe_commands``. The classes are ``jjcad.core.registry.PERMISSIONS``' (read: nothing but the view, the selection and the window's layout changes; edit: the open design or JJ CAD's own preferences change, and Undo or the same dialog takes it back; destructive: Undo cannot bring it back; external: a file outside JJ CAD's own folder is written); item E4 enforces them. ``operation``: the command does work of its own; ``ui``: a switch, a dialog's shell or a key that acts inside a running tool. Item E3a gave both commands their ``execute`` and the parameter schemas below. A length is a number in mm or an expression string (``jjcad.core.values``); the name of a user parameter keeps the feature linked to it. |
| `jjcad/plugins/viewer/__init__.py` | 268 | Built-in viewer plugin: the canvas (OCCT view), the ViewCube, the navigation bar and the view commands. Registered through the public API like any add-on (rule 2). |
| `jjcad/plugins/viewer/grid_settings.py` | 142 | Grid Settings (Phase 2 chunk 6b item N20, backlog P14; reference 2.2; Confirm row U101). |
| `jjcad/plugins/viewer/help.py` | 111 | The viewer plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it, Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by. |
| `jjcad/plugins/viewer/navbar.py` | 91 | Navigation bar: the strip at the bottom centre of the canvas with orbit, pan and zoom modes, fit, home, the standard views and the Grids and Snaps menu with Grid Settings (Autodesk: "On the navigation toolbar ... select the Grids and Snaps menu", "Select Grid Settings"; chunk 6b item N20). |
| `jjcad/plugins/viewer/records.py` | 42 | The typed records of the viewer plugin's commands (Phase 2.5 item E1a; API 1.18): each command's permission class, its kind and what it needs, in one table the plugin's ``activate`` hands to ``PluginContext.describe_commands``. The classes are ``jjcad.core.registry.PERMISSIONS``' (read: nothing but the view, the selection and the window's layout changes; edit: the open design or JJ CAD's own preferences change, and Undo or the same dialog takes it back; destructive: Undo cannot bring it back; external: a file outside JJ CAD's own folder is written); item E4 enforces them. ``operation``: the command does work of its own; ``ui``: a switch, a dialog's shell or a key that acts inside a running tool. A parameter schema is added to a row by the item that gives the command its ``execute`` (E3a, E5a to E5f). Item E5f gave every ``operation`` here its ``execute``: none takes values (Look At and Isolate read the selection, as the window's do); Benchmark answers the triangle count under ``value``. |
| `jjcad/plugins/viewer/viewcube.py` | 60 | The ViewCube: OCCT's ``AIS_ViewCube`` drawn in the top-right corner of the view. Registered as a view decoration (API 1.2), so it is built by the canvas when the scene starts and removed with it. |
| `jjcad/solver/__init__.py` | 1 | jjcad.solver |
| `jjcad/solver/backend.py` | 206 | The sketch solver behind a small protocol, so the backend can be swapped. |
| `jjcad/solver/planegcs_backend.py` | 2382 | PlaneGCS (FreeCAD's sketch solver) through the ``planegcs`` wheel. |
| `jjcad/ui/__init__.py` | 1 | jjcad.ui |
| `jjcad/ui/app.py` | 96 | Qt application entry: load plugins, build the session and the host window. |
| `jjcad/ui/collector.py` | 38 | The window's side of ``core.collecting``: a timer that collects on the window's thread (Phase 2.5 item E28). |
| `jjcad/ui/command_search.py` | 209 | The S-key command search, after Fusion 360's shortcut box. |
| `jjcad/ui/elided_label.py` | 74 | Text that never widens its window: the status bar's shortening (Dwayne's chunk 3 finding 4) and a one-line label that uses it. |
| `jjcad/ui/handson_probe.py` | 723 | Test-only hook for the automated hands-on check (``tools/handson_check.py``). |
| `jjcad/ui/help_card.py` | 431 | The two-stage tooltip card (Phase 2.5 item E17, decision 239). |
| `jjcad/ui/icons.py` | 58 | Bundled icons (Tabler Icons, MIT, see ``assets/LICENSE-tabler-icons.txt``), tinted for the dark theme. |
| `jjcad/ui/layout_store.py` | 193 | Saved window and dock layout: ``<app data>/layout.json``. |
| `jjcad/ui/main_window.py` | 1557 | The main window: a host of named slots, with no content of its own. |
| `jjcad/ui/marking_menu.py` | 342 | The marking menu: Fusion 360's right-click radial menu. |
| `jjcad/ui/recovery_timer.py` | 117 | The window's recovery timer (Phase 2.5 item E13): while the open design has unsaved changes, its recovery copy is written every few minutes (the preference ``recovery_minutes``; ``jjcad.core.recovery`` holds what a copy is, whose, and when it is due: ``Schedule``, which the MCP server's loop goes by too, item E8d). |
| `jjcad/ui/region.py` | 29 | Base class for UI regions. |
| `jjcad/ui/shortcuts.py` | 166 | Keyboard shortcuts bound from the command registry. |
| `jjcad/ui/state_writer.py` | 79 | Test-only: the state dump kept current in the file ``JJCAD_STATE_DUMP`` names (Phase 2 chunk 6 item T1). |
| `jjcad/ui/theme.py` | 159 | Dark theme styled after Fusion 360. One stylesheet, one set of colours. |
| `jjcad/ui/value_box.py` | 187 | ``ValueBox``: the one on-canvas text box (Phase 2 chunk 3 item 8; reference 10.1, 14.4, 14.18; U9, U10, U27). |
| `jjcad/ui/viewer/__init__.py` | 8 | The OCCT viewer: a Qt-free ``Scene`` over V3d/AIS and the ``ViewerWidget``, a ``QOpenGLWidget`` the scene renders into, so Qt composites the canvas like any other widget (overlays, docks and status bar included). |
| `jjcad/ui/viewer/interaction.py` | 37 | What an interaction handler receives from the canvas (API 1.6). |
| `jjcad/ui/viewer/rubber_band.py` | 50 | The box-selection rectangle drawn over the canvas during a left drag. |
| `jjcad/ui/viewer/scene.py` | 1467 | Qt-free wrapper over the OCCT viewer (V3d_Viewer, V3d_View, AIS_InteractiveContext). |
| `jjcad/ui/viewer/sketch_overlay.py` | 88 | ``CanvasOverlay``: the one transparent widget over the canvas that hosts every registered canvas overlay painter (API 1.6). |
| `jjcad/ui/viewer/widget.py` | 665 | ``ViewerWidget``: the canvas region, a ``QOpenGLWidget`` that OCCT renders into. |

201 modules, 69145 lines.
<!-- kb:generated end:module-map -->

## 3. The startup sequence

`python -m jjcad` runs `jjcad/__main__.py`; the steps below are in the order the code runs them.

1. **The job worker check, before any Qt import** (`jjcad/__main__.py:48-51`). If the arguments hold `--job <kind>`, the process is a job's worker (section 12; the STEP import is the kind `import.step`), not the app: it runs `jjcad.core.jobs.worker_main` and exits (Phase 2.5 item E11). Dispatching here means a frozen executable (Phase 14) can serve as its own worker (`__main__.py:11-15`).
2. **Logging** (`jjcad/core/logging_setup.py`, `setup_logging`): a rotating log at `<app data>/logs/jjcad.log` (2 MB, five old files), the MCP server's at `jjcad-mcp.log` beside it. No two processes write one log: a second window or server at once takes `jjcad-2.log` or `jjcad-mcp-2.log`, and the lock file beside each says which are taken (item E8d).
3. **`jjcad.ui.app.run`** (`__main__.py:23-25`) calls `build` (`jjcad/ui/app.py:62-95`), which:
   1. splits the arguments: `--sample`, `--benchmark` and the first file name (lines 70-73);
   2. sets the default OpenGL surface format, depth 24 and stencil 8, which must happen before the `QApplication` exists (line 74; `jjcad/ui/viewer/scene.py:266-274`);
   3. creates the `QApplication` named "JJ CAD" (lines 75-76) and applies the dark theme and the point-sized font (line 77; `apply_theme`, lines 24-29);
   4. makes the session through `start_session` (`jjcad/core/launch.py`, item E8d), which the MCP server's start calls too (`jjcad/plugins/mcp/server.py`), so both are made the same way: it installs the crash reports, the one that writes `<app data>/crashes/crash-<timestamp>.txt` and shows a dialog among them;
   5. there, loads every plugin: the built-in packages, then the user folder `<app data>/plugins`, then pip entry points (`jjcad/core/plugins.py`, `load_all`; [04-plugin-api.md](04-plugin-api.md));
   6. there, creates the `Session` over the loaded registry, the process's own, which is the one a design file is read with (`document.reading_registry`; a session on another refuses to open one, `session.registry`), and reads `preferences.json` into it;
   7. with `--sample`, opens the sample part, a box with one filleted edge (lines 84-85; `jjcad/core/sample.py`);
   8. builds the `MainWindow` (line 86), which reads the registry and builds every region (section 11);
   9. restores the last window layout from `layout.json`, or the default with a status-bar message (line 87; `jjcad/ui/layout_store.py`);
   10. shows the window (line 88) and installs the hands-on probe, which does nothing unless `JJCAD_HANDSON_RECTS` is set (line 89; [05-scripts-and-tools.md](05-scripts-and-tools.md));
   11. opens a file given on the command line: a `.jjcad` project, a STEP file for viewing, or a file type a plugin registered with `register_file_opener` (API 1.11; since chunk 6 a `.dxf` or an `.svg` opens as a new document with one sketch on XY, items X4 and X7) (lines 91-92; `open_path`, lines 42-59);
   12. with `--benchmark`, loads the one-million-triangle mesh (lines 93-94).
4. **The event loop** (`app.py:98-100`): `app.exec()` until the window closes. Every close check a plugin registered (the unsaved-changes prompt) is asked first ([04-plugin-api.md](04-plugin-api.md), `register_close_check`).

## 4. The document, its history and regeneration

A document is an ordered list of *features* (steps such as "Box1", "Fillet1", "Sketch1"), each with its parameters. The geometry is never stored in a feature: *regeneration* replays the list from the top and builds every body a feature makes afresh, starting from the bodies no feature makes (an opened STEP model's, chunk 6b item F9), which it never changes (`jjcad/core/document.py:1-8`). This is rule 3 of `CLAUDE.md`.

| Piece | Where | What it does |
|---|---|---|
| `Feature` | `document.py:92-132` | one step: a `name`, a `params` dict, a `suppressed` flag; `execute(ctx)` builds geometry into the context (lines 102-104); `serialize` and `deserialize` (lines 117-129); `model_parameters` for the parameters a feature owns, such as a sketch's dimensions (lines 106-115) |
| `RegenContext` | `document.py:48-89` | what a feature sees while it runs: `bodies`, `sketches`, `resolve` (a number, or a parameter's name read as its value in mm, lines 61-70), `new_body` and `replace_body`, which carry the stable names (lines 72-83) |
| `Body` | `document.py:40-45` | an ID such as `Body1`, an OCCT shape, its `NameMap` and the feature that made it |
| `Document` | `document.py:135-325` | the features, the user parameters (`ParameterTable`), the dimension counter (d-numbers unique across the document), the display unit, the path; `view_only` for a STEP opened for viewing (lines 147-150) |
| `Document.base_bodies` | `document.py:151-153` | the bodies no feature makes, an opened STEP model's (chunk 6b item F9, S81): `Session.show_imported` fills them (`jjcad/core/session.py:251-261`), and every regeneration's `RegenContext` starts from a copy of them and numbers a body a feature makes after theirs (lines 51-59), so a sketch on the model's plane or face, its undo or any other step keeps the model. The document stays view only and its Save is still refused (Fusion saves such a design: backlog P61, **PLANNED: Phase 2.5**). **BUILT**: `tests/unit/sketch/test_sketch_on_an_import.py`, `tests/ui/sketch/test_chunk6b_step_model.py`; p2c6b step 18 |
| `Document.regenerate` | `document.py:277-292` | evaluates every parameter expression in dependency order (lines 207-222), then runs each unsuppressed feature in turn; a failure raises `RegenError` naming the feature (lines 32-37, 284-290) |

Feature types come from plugins (`register_feature`); a file names each feature's type and `Document.deserialize` looks it up in the registry (`document.py:316-318`). Today's feature types: `Box` and `Fillet` (`jjcad/plugins/solid/features.py`, Phase 0, no toolbar button until Phase 4) and `Sketch` (`jjcad/plugins/sketch/feature.py`).

**The display unit** (chunk 6 item X2; backlog P23, built): `Document.display_unit`, one of Fusion's five unit types (millimetres, centimetres, metres, inches or feet: `Unit`, `jjcad/core/units.py:17-25`; centimetres, metres and feet since chunk 6b item N26, backlog P33, schema 10), saved in the manifest's settings (`document.py:141, 304, 321-322`), is what every length on screen is shown in and what a plain number typed later is read in. Change Active Units sets it through one undoable command, `SetDocumentUnit` (section 8). The model never changes (rule 9): before the switch every user parameter's and driving dimension's expression has the old unit written after each plain number it reads in the document unit (`pin_units`, `jjcad/core/expressions.py:644-702`), so `25` typed in millimetres reads `25 mm` and stays 25 mm in an inch document, while an expression that reads none (`w * 2`, `10 in`) keeps its text; undo puts the texts and the unit back (S118 to S120 in `docs/status/phase-2-chunk-6-decisions.md`). Evidence: `tests/unit/sketch/test_document_unit.py`, `tests/ui/sketch/test_document_units.py`. A new design, and the empty one the app launches with, starts in the preference `default_design_unit`, millimetres until Change Active Units' Set as Default or Preferences changes it (`Session.new_document` and `default_design_unit`, `jjcad/core/session.py:222-234`; `jjcad/ui/app.py:83`; N26, decision 270; where Autodesk's words stop is Confirm row U104, and the unit of a design made by opening a file is backlog P63); `tests/unit/test_unit_types.py`, `tests/unit/test_api_1_15.py`, `tests/ui/test_relaunch.py`.

### 4.1 The sketch inside the history

A sketch is one feature whose whole content lives in its `params` (`jjcad/core/sketch/model.py:1-20`): the `plane`, the `entities` (each with its own coordinates in sketch millimetres), the `constraints`, the `dimensions`, the sketch `options` (Show Profile and the like) and `next_ids`, per-kind counters so an ID such as `L3` is never reused. Because it is all in `params`, the file format, undo and regeneration needed nothing new for sketches.

| Piece | Where | What it does |
|---|---|---|
| `Sketch` and the entity classes | `jjcad/core/sketch/model.py` | the container and the line, arc, circle, point, ellipse, spline and text entities, and since chunk 5 the elliptical arc (`ellipse_arc`, a cut ellipse, `jjcad/core/sketch/curve_types.py`; schema 6); entity types are registered (API 1.9), see `jjcad/core/sketch/entity_types.py`. An arc keeps the sweep it was drawn with, counter-clockwise when positive and negative for an arc turning right (the tangent-arc tools keep one so); `Arc.span` (`model.py:165-170`; chunk 6 item X11, decision 170) gives the angles the drawn arc covers, counter-clockwise, and is the one reading the region split and the snaps use, so a profile, a pick and a snap follow the drawn arc, never the rest of its circle (S147; `tests/unit/sketch/test_regions.py::test_a_half_turn_arc_drawn_either_way_round_bounds_the_profile_it_draws`, `tests/unit/sketch/test_snaps.py::test_an_arc_of_negative_sweep_snaps_only_where_it_is_drawn`). Until chunk 6 item X12 the modify tools' `geometry2d` read an arc counter-clockwise from its start, so Break, Trim and Fillet misread such an arc (S148); since X12 every reader of an arc reads it as drawn (decision 174, `a08d550`; [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md) A23). While a sketch is edited it carries the document's unit, `Sketch.length_unit` (not saved), and `Sketch.plain_expr` writes "mm" after a number the app puts into a dimension's expression in a document not in millimetres (`model.py:516-525`; chunk 6 item X2, S119). A constraint record is `id`, `type`, `refs`, `badge` and, since schema 6, `params`, a dict of settings empty for every plain type and holding an offset link's distance and side or a pattern's directions, counts and suppressed copies (`model.py:420-435`) |
| `solve_sketch`, `SolveReport` | `jjcad/core/sketch/solve.py:1-25`, `41-74`, `243-302` | builds the solver system, solves, writes the result back only on a good solve; the report carries the status, the DOF, the conflicting and redundant constraints, the degenerate entities, the per-entity "fully determined" flags and a plain-English message; since chunk 6 (item X1, decision 104) each connected piece is solved and diagnosed on its own backend (`_split`, `pieces`, lines 109-152; section 7) |
| `SketchEditor`, `EditSketch` | `jjcad/core/sketch/editor.py:1-34`, `64`, `103` | the sketch being edited: a *working copy* that tools draw into; `commit` turns one completed action into one undoable `EditSketch` (section 8); a commit whose solve fails is refused and the working copy restored. The modify operations of chunk 5 are methods here, each one commit: `trim`, `extend`, `break_at`, `fillet`, `offset`, `mirror`, `pattern`, `edit_pattern`, `scale`, `move` (`editor.py:549-952`), with their refusals and previews |
| the modify operations | `jjcad/core/sketch/geometry2d.py`, `modify.py`, `offset.py`, `mirror.py`, `pattern.py`, `scale.py`, `relocate.py`, `move.py`, `transform.py` | Phase 2 chunk 5, no Qt in any of them (API 1.10 exports them through `jjcad.api.sketch`): `geometry2d` finds the crossings of two curves as extended (OCCT's 2D curves and the analytic line, arc and circle cases), the pieces of a curve, an extension and the fillet arc, with a per-commit `CrossingCache` for the hover (spike G); `modify` splits, trims, extends and fillets, re-attaching what survives; `offset` is the chain, the analytic offset, Clipper2's union through `pyclipr` for a self-crossing loop, the offset link and its dimension (spike F); `transform` is the similarity map every copy uses; `mirror`, `pattern` and `scale` are the copying and scaling operations; `relocate.settle` holds a rewritten selection in the solver and drops only the links that forbid the change (spike I); `move` is Move/Copy's five move types. The composite constraint types `offset` and `pattern` join `polygon` and `slot_arc` in the four hand-kept tables (section 7) |
| profiles and regions | `jjcad/core/sketch/profiles.py`, `regions.py` | the closed areas a sketch encloses (shaded when Show Profile is on, the input to Extrude in Phase 4); each face is checked with OCCT's checker and an invalid one is left out with a log line (`profiles.py:436-437`) |
| DXF and SVG in and out | `jjcad/core/sketch/dxf.py`, `svg.py`, `imported.py`, `dxf_export.py`, `svg_export.py`; `jjcad/kernel/bspline2d.py` (section 6) | Phase 2 chunk 6 items X3 to X8, no Qt in any of them. `read_dxf` (through ezdxf, decision 159) and `read_svg` (JJ CAD's own parser on Python's `xml.etree`: every path command, the shapes, transforms, `use` and the W3C's size rules, decision 162) turn a file into an `ImportedDrawing` (`imported.py:87`): sketch entities in the file's units, each with its layer, a count of what was skipped by kind (text, decisions 160 and 161; 3D; anything unknown) and notes. `place` (`imported.py:228`) maps a drawing into a sketch by one `Similarity` (the unit's exact scale, X and Y Distance; Insert SVG's `centred_map` first centres the exact bounding box, `drawing_box`, on the sketch origin), gives each entity the sketch's next ID and a Fix, and joins the ends that meet within 0.000001 mm by badge-less coincidents (`join_piece_ends`, `curve_types.py:579`, P18's rule kept in a grid of 0.000001 mm cells; Confirm rows DX2, DX3), so an import is fixed geometry the solver holds as constants (section 7, rule 5). A DXF layer named Construction, in any case, comes back as construction geometry (decision 167). `write_dxf` (R2010 or R12, the unit's exact factor, joined lines and arcs as one polyline with bulges, an LWPOLYLINE or R12's 2D POLYLINE, construction on its own layer) and `write_svg` (millimetre user units, a viewBox, 6 decimals, arcs in quarter turns at most, splines and letters as Bezier commands) refuse a sketch with nothing to write before any file is written. The commands are plugins: Insert DXF (`jjcad/plugins/sketch/insert_tools.py`), Insert SVG (`insert_svg_tools.py`), Export DXF and Export SVG (`export_tools.py`). Evidence: `tests/unit/sketch/test_dxf_import.py`, `test_dxf_export.py`, `test_svg_read.py`, `test_svg_export.py`, `test_svg_insert.py`, `test_insert_dxf_core.py`, on the files in `tests/data/` that `make_dxf_fixtures.py` and `make_svg_fixtures.py` write |

A sketch that cannot be solved still regenerates from its stored coordinates with the conflict named, so a saved file always opens (`docs/status/phase-2-chunk-1.md`, "Chunk 1 decisions").

## 5. Stable element names

Rule 4: faces, edges and vertices carry persistent IDs derived from OCCT's history, and later features refer to those IDs, never to OCCT's index numbers (`jjcad/core/naming.py:1-24`).

- A face is `F:<feature>:<tag>` (`F:Box1:top`); an edge is named by the two faces that meet at it (`E:Box1:front|Box1:top`); a vertex by its three faces (`naming.py:7-17`).
- When a feature runs, `carry_names` walks OCCT's history: a face reported *modified* keeps its ID, a face *generated* from a consumed edge gets an ID derived from that edge, untouched faces are matched by identity, and only a face no rule explains falls back to a numbered tag, which is logged because it means a rule is missing (`naming.py:19-23`).
- A sketch's edges and points are named `E:Sketch1:L1` and `V:Sketch1:L1.start` (`docs/status/phase-2-chunk-1.md`, chunk 1, "Sketch model and feature").
- Picking in the viewer returns these IDs (`jjcad/ui/viewer/widget.py:55-57`), so the selection is a list of stable names.

Known limits (`docs/status/phase-1.md`, Phase 1 "Known issues and shortcuts"): imported STEP bodies get numbered names that are not stable across re-imports (Phase 4 decides); a document loaded from the BREP cache without regenerating has no element names.

## 6. The OCCT kernel wrappers

`jjcad/kernel/` is the only place that builds shapes with OCCT; it never imports Qt.

| Module | What it wraps |
|---|---|
| `kernel/shapes.py` | the primitive and modifying operations (box, fillet), each returning the shape plus the OCCT history the naming needs (`OpResult`); every result is validated (lines 1-4; `validate` calls at lines 55 and 85) |
| `kernel/topo.py` | walking a shape's faces, edges and vertices and their ancestors (used by `core/naming.py`) |
| `kernel/validate.py` | rule 5: `BRepCheck_Analyzer`, then healing with `ShapeFix_Shape` at 1e-6, 1e-5 and 1e-4, then `InvalidGeometryError` (lines 15-53) |
| `kernel/text.py` | sketch text: the outlines of the system fonts, built through OCCT, each glyph checked (line 157); no Qt and no `core` imports (its docstring) |
| `kernel/bspline2d.py` | chunk 6: another program's B-spline (its knots, weights, an unclamped domain) as the sketch's clamped, unweighted control-point spline (`clamped`: OCCT's `Segment`, exact; a rational one approximated within 0.000001 mm by `Geom2dConvert_ApproxCurve`), and a sketch curve in the forms the writers need: `control_form` (a DXF SPLINE's clamped poles), `polyline_within` (R12's polylines within 0.1 mm, measured and refined), `bezier_spans` (an SVG's Bezier commands); no Qt and no `core` imports (its docstring) |
| `kernel/meshes.py` | the benchmark terrain mesh |
| `kernel/step.py`, `kernel/step_worker.py` | reading a STEP file in the worker process, each solid validated (`step.py:103`) |

The module map in section 2 has every file's first docstring line.

### 6.1 The Kernel interface and its boundary (decision 234, 2026-11-07)

Decision 234 freezes the boundary now and clears it in Phase 4: Phase 2.5's kernel-boundary item adds an import-linter contract "OCP imports only under `jjcad/kernel`", with the 18 files outside it on `main @ 38729a1` as a measured exception list that may only shrink, and Phase 4's first item (decision 190, the OCCT 8.0.1 move behind `ocp_compat.py`) clears the list as each area is rebuilt, the 2D sketch files through a `kernel/geom2d` wrapper; the viewer's AIS use stays on the OCCT side of the boundary. This is the interface the rest of the app will call, a sketch to be filled in by those two items, not code yet:

- faces from profiles;
- extrude, revolve, sweep, loft;
- booleans returning a status object;
- fillet and chamfer;
- shell, offset, thicken;
- patterns and mirror;
- tessellation to a neutral mesh with per-face ids;
- mass properties, measure, bounding box, distance;
- STEP and IGES;
- a validity report;
- history maps the app turns into stable names (rule 4).

Forbidden anywhere outside `jjcad/kernel` once the item passes, held by the contract and a test: OCP `TopoDS_*` or `gp_*` types in the document model, the timeline, the file format or the command layer; kernel face indices or hash codes saved in history; `.brep` blobs as the only truth (the recipe, `history.json`, stays the truth, rule 3); a command calling OCP directly; viewer selection keyed on OCCT sub-shape identity instead of neutral per-face ids.

## 7. The PlaneGCS solver as used

`jjcad/solver/backend.py:1-68` defines a small protocol, `SketchSolverBackend`, that takes the sketch's entities and constraints by JJ CAD's own IDs (`L1`, `L1.end`, `K3`, `d1`), solves, diagnoses and hands the coordinates back; nothing above it knows which library solves. Its docstring lists every constraint type a backend must accept and its references (lines 15-57). `jjcad/solver/planegcs_backend.py` is the one backend; `planegcs==0.9.6` is pinned (`pyproject.toml:15-16`; `docs/PHASE2-PLAN.md` 2.2).

The rules that backend holds (`planegcs_backend.py:1-58`; why each was needed is in [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md), entries A1 to A5):

1. **Tangency at a shared point uses the angle-via-point form** (lines 6-14). When the two curves share a point, PlaneGCS's distance form has a degenerate gradient exactly at the solution: it reports the constraint redundant and the DOF come out wrong. FreeCAD's `angle_via_point`, with the angle read from the geometry and snapped to 0 or pi, is used there; the distance form elsewhere. Tangents are realised at the first solve, when all the coincidents are known (lines 19-20). Two endpoints within `SHARED_POINT_TOLERANCE`, 1e-6 mm, count as one point (line 72).
2. **Values read from the geometry are computed, never assumed, and every result is checked for degeneracy** (zero-length lines, zero-radius circles, zero-sweep arcs) before anything is written back (lines 15-17).
3. **"Fully determined" flags are probed** (lines 22-34): PlaneGCS does not say which curves are fully constrained, so the backend fixes every parameter of a set of entities and re-diagnoses, splitting the set while the DOF drop. The probe has a time budget; when it runs out the report says the colouring is partial (`SolveReport.probe_complete`, `solve.py:50`).
4. **Composite forms** (lines 36-47): Collinear is parallel plus a point on the other line; Equal on two lines is two distances sharing one free length; Fix on an arc pins five equations for its five DOF; Symmetric pairs the entities' points the way the geometry is nearest to, and for two arcs mirrors the centres and one end pair with a shared sweep parameter (chunk 5 decision 1: chunk 2's form was redundant at exactly a half-turn; A17). Since chunk 5 two more composites are realised here: the **offset link** (`_c_offset`, line 585: the copies parallel or concentric at the shared distance, the joints between copies realised by the link itself and an ellipse's or a spline's copy held as constants, A18 and A19) and the **pattern** (`_c_pattern`, line 801: every parameter of each copy tied to the seed's by the pattern's fixed steps or turn, spike J). A joint the model holds between two copies that Mirror's Symmetries or a pattern's ties imply already is cleared before the first solve (`_clear_mirrored_joints`, `_clear_pattern_joints`), or it would be named redundant.
5. **Fixed geometry nothing refers to is held as constants** (lines 50-57), so exploded text is not solved piece by piece; fixed geometry that something refers to keeps its Fix equations, because holding it as constants turned conflicts into silent successes.
6. **The sketch origin and axes** are fixed references the backend creates on first use (`backend.py` `ORIGIN`, `AXES`; `docs/status/phase-2-chunk-4-decisions.md`, session 4g fix 6).
7. **A held solve for Scale and Move/Copy** (chunk 5 items 8 and 9): `hold_entity` fixes every parameter of a selected entity where the tool put it and `residuals` reports each constraint's worst equation error after the solve (`backend.py:155-156`), because PlaneGCS reports "ok" on a violated constraint whose parameters are all held when nothing else is free; `relocate.settle` judges the solve by both (A21).

**Each connected piece on its own** (chunk 6 item X1, decision 104; `jjcad/core/sketch/solve.py:1-25`, `solve_sketch`, lines 243-302): the entities joined by a constraint or a dimension are one piece (an offset distance joins its link's curves; the origin and the axes join nothing, each backend makes its own fixed copy), and each piece is loaded, solved and diagnosed on its own backend, the probes sharing one 50 ms budget spent by their own time. The pieces share no equation, so the DOF is their sum and their conflicts and redundancies are the sketch's; a failed solve's DOF is the one difference from a single backend (S115). The value-only path (a dimension or parameter edit) keeps one backend. The backend skips the probe for a piece nothing anchors (no Fix, constant, pin, origin or axis reference, offset or pattern: every point moves with a translation, so nothing is determined; `_anchored`, `planegcs_backend.py:1828`) and finds an entity's points through an index by entity instead of a prefix search. The spike `tools/spikes/sketch_import_pieces.py` measured the gain (S115): 500 free slots of four segments 52.7 s on one backend and 153 ms in pieces; 2,000 fixed slots of 8,000 segments 16.6 s and 487 ms. One large free piece still costs its own diagnosis (47 s at 2,000 segments): **OPEN**, for Phase 2.5 with the large-pattern cost (A22). Evidence: `tests/unit/sketch/test_pieces.py`, each limit three times the spike's figure on Dwayne's PC and four times that on the runner, the faster of two passes.

The plain-English messages that name the culprits ("the Coincident constraint joining ... conflicts with ...") are written in `jjcad/core/sketch/describe.py`, from the report. The entries behind rules 1 to 7 are A1 to A5 and A17 to A21 in [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md).

## 8. Undo and redo

Rule 8: every change to a document is an undoable command (`jjcad/core/commands.py:1-6`).

- `Command` has `do` and `undo` and a `label` (`commands.py:24-35`). `UndoStack` keeps at most 200 (lines 38-43); `push` runs the command and clears the redo list (lines 45-50). `undo` and `withdraw` take a step off the list only after its undo succeeded (`_take_back`, lines 52-72; chunk 6b item F3, decision 203): a step whose undo fails is done again, so what it did stands, and the failure goes on to the caller (Ctrl+Z's "Command failed" box); when doing it again fails too, the design fails with the step and without it, and the step comes off so that undo can go on (S33); `redo` keeps a step whose `do` fails, to redo (lines 107-114). No Autodesk page says what a failed undo does: Confirm row U89, **UNCONFIRMED**. Since chunk 6 (API 1.11) `last` gives the last step done and `withdraw(command)` undoes the last step and forgets it with no redo (a step undone already that is the next redo is taken too, X17), refusing any other step (lines 81-101): Insert SVG's sketch on a picked plane, taken back by Cancel (item X7). Since chunk 6b item F19 a withdrawn step gives back the redo list its push cleared, and a step marked `Command.provisional` (the sketch that holds Insert DXF's or Insert SVG's display while the dialog is open) has its feature left out of `Session.save`; **BUILT**, `tests/unit/sketch/test_provisional_step.py` and `tests/ui/sketch/test_chunk6b_insert_display_leaves_nothing.py`.
- Each document command regenerates after it applies or reverts: `AddFeature` (and removes the feature again if the regeneration fails, lines 152-158), `AddFeatures` (several features as one step, all removed again if the regeneration fails: Insert DXF's One Sketch per Layer, chunk 6 item X4, lines 165-192), `RemoveFeature`, `SetParameter`, `SetParameterExpression`, `SetModelParameterExpression`, `RenameParameter`, `DeleteParameter`, `SetFeatureParams`, `SetDocumentUnit` (Change Active Units, chunk 6 item X2, lines 539-600; section 4) and `SetSuppressed` (lines 145-621). The parameter commands refuse a bad change before anything moves, in plain English. What only the regeneration shows is refused after it, with everything put back (chunk 6b item F3, decision 203, S32): `SetParameter`, `SetParameterExpression`, `SetModelParameterExpression`, `RenameParameter` and `DeleteParameter` regenerate through `_regenerate_or_refuse` (lines 260-276), which on a failure puts the change back, regenerates again and raises `ExpressionError` with the reason, "L cannot be deleted: it is used by Box1" or "L cannot be renamed to M: Box1 reads it by that name" (Fusion's rename follows into the feature: backlog P47, **PLANNED: Phase 4**, a labelled departure until then, decision 206); a value that leaves a sketch unsolvable that solved before is refused the same way (`_check_sketches`, lines 356-361). Every command's `do` is all or nothing (`Command`, lines 24-26): `RemoveFeature`, `SetFeatureParams` and `SetSuppressed` put theirs back too and raise `RegenError` (S33). **BUILT**: `tests/unit/test_rollback.py`; p2c6b step 5.
- Plugins and the UI never call `UndoStack.push` directly: `Session.push` does, then marks the document dirty and sends the `history` event (`jjcad/core/session.py:108-114`); `do_undo` and `do_redo` likewise (lines 143-159), and `withdraw` for `UndoStack.withdraw` (API 1.11, lines 116-141), which also puts the changed flag back to what it was before the step.
- Inside a sketch every completed action (a line chain's segment, a drag's release, a constraint) becomes one `EditSketch` holding the old and new `params`, so Ctrl+Z undoes one action (`jjcad/core/sketch/editor.py:1-15`; Fusion's behaviour, U11).
- The commit safety net (decision 52, rules 5 and 8; session 7c): `SketchEditor.commit` solves the params it is about to commit once more on their own, as an undo, a redo or a reload would, and refuses the edit when they do not solve; `EditSketch.do` puts the old params back and regenerates when the regeneration raises, and the commit refuses that edit too. Either way the document and the undo stack stay as they were and the status bar says "<action> was not done, so nothing changed: ..." in plain English, never the crash dialog; each catch is logged as "The commit safety net refused ..." at warning or error level, since it means a fault was caught (`jjcad/core/sketch/editor.py:88-96, 211-277`; `tests/unit/sketch/test_commit_safety_net.py`).
- Opening another document clears the stack (`session.py:290-302`).

## 9. The file format and schema migrations

Rule 6. A `.jjcad` file is a ZIP (`jjcad/core/fileformat.py:3-8`):

| Entry | Holds |
|---|---|
| `manifest.json` | `schema_version`, `app`, `app_version`, the document settings (display unit, created), the body list (`save`, lines 279-285) |
| `history.json` | the parameters, their creation order, the dimension counter and the features (`Document.serialize`, `document.py:295-301`) |
| `bodies/<id>.brep` | each body's BREP, a cache for fast open and preview; the history is the source of truth and is regenerated on load unless `regenerate=False` (`fileformat.py:10-12`, `303-328`) |
| `thumbnail.png` | the viewer's picture; saved without a viewer (the MCP server), the one the design's file has, or a placeholder when it has none |

Saving is deterministic (fixed ZIP times and sorted JSON keys, lines 14-15, 45, 242-250), so an unchanged document saves to the same bytes, and atomic (a `.tmp` file beside the target, then `os.replace`, lines 286-293). A file newer than the build is refused in plain English; an older one is migrated step by step (`migrate`, lines 219-234).

<!-- kb:generated start:schema -->
`SCHEMA_VERSION` = 13 (`jjcad/core/fileformat.py`).

| Migration | Function | Where | What it does |
|---|---|---|---|
| 1 to 2 | `migrate_v1_to_v2` | `jjcad/core/fileformat.py:85` | Schema 2 (Phase 2 chunk 3): parameters become expression records ``{"expr", "value", "unit", "comment"}`` (a version 1 float was a millimetre value); sketch dimensions gain a comment and their d-numbers become unique across the document (a clash is renumbered, in history order; version 1 had no expressions, so nothing referred to them); the document records its dimension counter. |
| 2 to 3 | `migrate_v2_to_v3` | `jjcad/core/fileformat.py:136` | Schema 3 (Phase 2 chunk 3, Dwayne's finding 5): ``history.json`` is written with sorted keys, so the ``parameters`` object came back in alphabetical order and the table lost the creation order. Schema 3 adds ``parameter_order``, the names in creation order, which the reader follows. A version 2 file holds only the sorted order, so that is what the migration records. |
| 3 to 4 | `migrate_v3_to_v4` | `jjcad/core/fileformat.py:151` | Schema 4 (Phase 2 chunk 4 item 3): sketches may hold ellipses, fit-point splines, control-point B-splines and text; composite constraints (``polygon``, ``slot_arc``) and the internal ellipse axis constraints; the ``sweep`` dimension; and a dimension's ``name`` when it has been renamed. All are additions an older reader would refuse, which is why the version moves; a version 3 file holds none of them, so nothing in it changes. |
| 4 to 5 | `migrate_v4_to_v5` | `jjcad/core/fileformat.py:165` | Schema 5 (Phase 2 chunk 4 session 4g, fix 6): a sketch's constraints and dimensions may refer to the sketch origin (``origin``), the fixed point a click or a typed point on it joins. An older reader would refuse the reference, which is why the version moves; a version 4 file has none, and its points that lie on the origin stay joined to nothing new, so nothing in it changes. |
| 5 to 6 | `migrate_v5_to_v6` | `jjcad/core/fileformat.py:178` | Schema 6 (Phase 2 chunk 5 item 2): a sketch constraint may carry ``params``, a dict of settings for the chunk 5 composites (a pattern's counts and spacing, an offset's side), written only when not empty; and a sketch may hold elliptical arcs (``ellipse_arc``, what Trim and Break leave of an ellipse). An older reader would drop the one and refuse the other, which is why the version moves; a version 5 file has neither, and every constraint in it reads with empty ``params``, so nothing in it changes. |
| 6 to 7 | `migrate_v6_to_v7` | `jjcad/core/fileformat.py:193` | Schema 7 (Phase 2 chunk 5 item 5): a sketch dimension may refer to an offset link by its constraint ID (the offset distance is a ``distance`` dimension on the link, reference 6.5), where every reference was an entity, a point, an axis or the origin before. An older reader refuses such a file as a dangling reference, which is why the version moves; a version 6 file has no such dimension, so nothing in it changes. |
| 7 to 8 | `migrate_v7_to_v8` | `jjcad/core/fileformat.py:206` | Schema 8 (Phase 2 chunk 5 item 7, decision 30 of 2026-10-25): the ``pattern`` constraint type (a rectangular or circular pattern's copies tied to their seed, its settings in the constraint's ``params``, reference 7). An older reader would refuse such a file by an unknown constraint type at its first solve rather than by its schema number, which is why the version moves (rule 6); a version 7 file has no pattern, so nothing in it changes. |
| 8 to 9 | `migrate_v8_to_v9` | `jjcad/core/fileformat.py:220` | Schema 9 (chunk 6b item N7, backlog row P36, decision 179): a user parameter's ``unit`` is its own unit, any of Fusion's the expressions read, ``text`` or ``""``, where it was ``mm``, ``deg`` or ``""``. An older reader would refuse the new units, which is why the version moves. A version 8 ``mm`` meant only "a length", so in a document not in millimetres each length takes the document's unit, as a new parameter does: 25 in an inch design reads 25 in, not 635 mm (S175). Its expression and its value do not change, a bare number being read in the document's unit either way. |
| 9 to 10 | `migrate_v9_to_v10` | `jjcad/core/fileformat.py:236` | Schema 10 (chunk 6b item N26, backlog P33): a design's ``display_unit`` may be ``cm``, ``m`` or ``ft``, Fusion's other unit types, where it was ``mm`` or ``in``. An older reader would fail on the unit's name rather than by its schema number, which is why the version moves (rule 6); a version 9 file is in millimetres or inches (or, saved by this branch's build between b285054 and the bump, already in one of the three, which reads the same), so nothing in it changes. |
| 10 to 11 | `migrate_v10_to_v11` | `jjcad/core/fileformat.py:248` | Schema 11 (Phase 2.5 item E2): an id is never used twice in a design's life. The history gains ``feature_counter`` (the highest number given to a name of each type), ``body_counter`` and ``id_marks`` (each sketch's highest number by prefix), and a feature gains ``bodies``, the ids of the bodies it makes. A version 10 file holds none of them: the name counters are read from the names in use and each sketch's marks from its own ``next_ids``; no feature is given a body id here, so the first regeneration gives them in the features' order from 1, which is how version 10 numbered them at every regeneration, and from then on they stay. |
| 11 to 12 | `migrate_v11_to_v12` | `jjcad/core/fileformat.py:274` | Schema 12 (Phase 2.5 item E12): each saved feature records its owner, ``{"addon": id, "version": version}``, the add-on that wrote it, so that a file whose add-on is missing opens with a placeholder naming it. A version 11 file holds none and nothing here can know them: a feature of a type a loaded add-on provides takes that add-on as its owner at the next save, and a placeholder from a version 11 file names the type it needs instead. An older reader would take a placeholder's saved owner for nothing and fail on the type, which is why the version moves. |
| 12 to 13 | `migrate_v12_to_v13` | `jjcad/core/fileformat.py:286` | Schema 13 (Phase 2.5 item E19, decision 250): a design may hold base bodies, the bodies no feature makes (an opened STEP model's): the history gains ``base``, the groups of them by the file that gave them, and the archive their ``base/<id>.brep`` members. An older reader would open such a design without its model and fail on the sketch made on it, which is why the version moves. A version 12 file holds none (an opened STEP model could not be saved), so its record is empty. |
<!-- kb:generated end:schema -->

Each schema change has a test that opens an older sample file (`tests/unit/test_migrations.py`); the samples in `tests/data/` (`box_v1.jjcad`, `params_v2.jjcad`, `sketch_v3.jjcad`, `sketch_v4.jjcad`, chunk 5's `sketch_v5.jjcad`, `sketch_v6.jjcad`, `sketch_v7.jjcad`, and chunk 6b's `params_v8.jjcad` and `units_v9.jjcad`) are written by the `make_*.py` scripts beside them, each run at the commit whose code had that schema ([05-scripts-and-tools.md](05-scripts-and-tools.md)). Chunk 5 moved the schema from 5 to 8 in three steps, each a no-op migration that records the version because an older reader would refuse the new content by an unknown field or constraint type rather than by its number (rule 6): 6 for `Constraint.params`, 7 for a dimension that refers to an offset link, 8 for the `pattern` constraint type (`docs/status/phase-2-chunk-5.md`, the session 1b, 2c and 3c hand-offs; decision 30). Other files the app keeps have their own schema numbers, separate from the project file's: `preferences.json` (schema 1, `jjcad/core/preferences.py:29-41`) and `layout.json` (schema 1, `jjcad/ui/layout_store.py`).

Chunk 6 changed no schema (8 still): the display unit Change Active Units sets was in the manifest's settings already (section 4); an imported drawing lands as ordinary fixed entities joined by badge-less coincidents, with no layer kept on the entities; `Sketch.length_unit` is not saved; and item X11 reads an arc's stored angles as drawn (`Arc.span`, section 4.1) instead of storing every arc counter-clockwise, which would have needed a migration rewriting every `.start` and `.end` reference in Dwayne's files (S147).

Chunk 6b moved the schema from 8 to 10 in two steps. Schema 9 (item N7, backlog P36, S17) changes a file: a user parameter's `unit` became its own unit, where a version 8 `mm` meant only "a length", so `migrate_v8_to_v9` gives each length of a design not in millimetres the document's unit (25 in an inch design reads 25 in, not 635 mm), the expressions and values unchanged; `tests/data/params_v8.jjcad` was written at `91ced70`, before the bump. Schema 10 (item N26, backlog P33) is a no-op that records the version: a design may be in centimetres, metres or feet, and an older reader would fail on the unit's name, not on the schema number (rule 6; N26's review found it, S137); `tests/data/units_v9.jjcad` was written at `46e682d`. Evidence: `tests/unit/test_migrations.py` (`test_v8_params_sample_opens_through_the_migration_each_length_in_the_documents_unit`, `test_v9_units_sample_opens_through_the_migration_unchanged`, `test_a_design_in_one_of_the_new_units_saves_at_schema_10_and_reopens_in_it`).

## 10. The session, events and the app data folder

`Session` (`jjcad/core/session.py:46-324`) is the one open document, its undo stack, the 3D selection, the dirty flag, the workspace, the editing mode and the active sketch. A command run from the UI gets the session as its only argument (`session.py:3-6`); `invoke` opens the command's dialog if it has one, refuses a command whose `enabled` check fails with the reason, remembers repeatable commands for Repeat Last and, unless the command acts inside the running one (`within_command`, API 1.10: the sketch's Enter, Esc and the marking menu's OK and Cancel), tells the window a command starts, which clears a sketch message (decisions 57, 77(c) and 85; lines 89-106). The UI listens for events, sent as plain strings (lines 8-17): `document`, `history`, `selection`, `dirty`, `workspace`, `view`, `mode`. So `core` never needs Qt to tell the window something changed.

The app data folder is `%LOCALAPPDATA%\JJCAD` on Windows, or the folder in `JJCAD_DATA_DIR` when set (the tests set it per test, [09-testing-and-verification.md](09-testing-and-verification.md)) (`jjcad/core/logging_setup.py:32-41`). It holds `logs/jjcad.log` (and `logs/jjcad-mcp.log`, the MCP server's), `crashes/`, `plugins/` (user plugins, line 56-59), `preferences.json` (`jjcad/core/preferences.py:1-14`: Auto look at sketch, Edit dimension when created, Show command line, and since chunk 6b Grid Settings' mode, major spacing and subdivisions (item N20) and the unit a new design starts in (`default_design_unit`, item N26); atomic writes; a bad file falls back to the defaults) and `layout.json` (the docks, written 750 ms after a change settles and on close; `docs/status/phase-1.md`, Phase 1 known issues). Nothing is uploaded anywhere (`logging_setup.py:5`).

**The state dump** (chunk 6 item T1, API 1.11): `jjcad/core/state.py` assembles what the session already holds (the document's features and parameters, the undo labels, the selections, the open sketch's entities, constraints, dimensions and solve report, keyed by today's stable IDs, lengths in millimetres, floats to nine decimals, the keys sorted) as one JSON document under the schema `jjcad.state/1` (the table in its docstring), with no Qt and no new model code; `revision(session)` is the cheap key the writer compares. `jjcad/ui/state_writer.py`, installed by `jjcad/ui/app.py` only when `JJCAD_STATE_DUMP` names a file, rewrites that file atomically every 100 ms when the key or its count of `history` and `document` events changed; the hands-on scripts read it through `tools/handson/state_file.py` and the explore pass through `tools/explore/evidence.py`. Nothing on screen shows it (decision 108).

## 11. The Qt UI

- **The host window** (`jjcad/ui/main_window.py:1-34`) has no content of its own: it reads the registry, calls each region's factory and puts the widget in its slot; when a plugin loads or unloads it rebuilds. The ten slots (the tenth, `dialog`, a window of its own over the canvas, hidden until shown: API 1.13, decision 230) and what fills them are in [02-ui-map.md](02-ui-map.md) section 0.
- **The 3D canvas** (`jjcad/ui/viewer/widget.py:1-62`) is a `QOpenGLWidget` that OCCT draws into through Qt's own OpenGL context. It is not a native child window: the first build gave OCCT its own window, and on Windows the overlays above it smeared and the status bar vanished after a dock drag (lines 11-14; `docs/HANDOFF.md`, the canvas row). Everything drawn over the canvas (the navigation bar, the marking menu, the command search, value boxes, the sketch overlay) is an ordinary Qt widget (`.claude/rules/ui-and-tests.md`).
- **The scene** (`jjcad/ui/viewer/scene.py`) is Qt-free code over OCCT's viewer: bodies, sketches, the grid, fit and standard views, picking and dumps to PNG. It never redraws by itself; it asks the widget to (`docs/status/phase-1.md`, Phase 1 decisions, "Scene and host GL contract"). Since fault session R1 (2026-11-01, S125 and S128) `Scene.release` (`scene.py:425-454`) runs each view decoration's `teardown()` (`_teardown_decorations`, lines 456-467) and then drops the scene's OCCT objects (the interactive context, the view, the viewer, the driver, the display connection) under the widget's own GL context, even when a teardown raised, so none can die later under another window's context: that was the Redraw fault ([07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md) B23; `tests/ui/test_redraw_fault.py`; Dwayne closed its stop rule, decision 166).
- **The sketch overlay** paints badges, dimensions, snap markers and the like on every painted frame, only while it has something to draw (`docs/status/phase-2-chunk-1.md`, chunk 1 decisions, "Overlay").
- **Theme and icons**: colours and point sizes in `jjcad/ui/theme.py`; a Tabler Icons subset (v3.31.0, MIT) in `jjcad/ui/assets/tabler`, shipped as package data (`pyproject.toml:98-99`; `docs/status/phase-1.md`, Phase 1 decisions, "Theme").
- **Keys**: every command's shortcut is a window-wide action owned by `jjcad/ui/shortcuts.py` (`ShortcutBinder`); a text field keeps its keys through `TextEntryGuard` ([02-ui-map.md](02-ui-map.md) section 9).
- **The renderer**: Dwayne's PC has an NVIDIA and an AMD GPU and Windows picks one per executable; how to force NVIDIA for the venv's `python.exe` is in `docs/status/phase-1.md`, Phase 1 decisions, "Two GPUs on Dwayne's PC". The status bar names the renderer in use.

## 12. Threads, processes and timers

All Qt work and all solving run on the main thread. The exceptions:

| What | Kind | Where |
|---|---|---|
| The STEP import | a job in a separate process (`python -m jjcad --job import.step`, or the frozen app with that flag; `jjcad/core/jobs.py`, Phase 2.5 item E11: JSON lines both ways, `start` and `cancel` to the worker, `progress`, `done` and `error` back), so a malformed file that crashes OCCT's reader cannot take the app down (rule 10) and heavy work never runs on the UI thread (rule 12) | `jjcad/core/importers.py:1-28`; `jjcad/kernel/step_worker.py` |
| Waiting for that process | the job's own thread, `job-<job id>`, reads the worker's lines and then loads the bodies the worker wrote (the job's `after`, `importers.py:102`), so the window keeps painting; the UI polls the read with a `QTimer`, shows its stage and how far through it in the status bar, and a Cancel button beside it (`jjcad/plugins/shell/file_commands.py:186-248`); every worker is tied to the app by a Windows job object and ends with it (`jjcad/core/jobs.py`, `tie_to_this_process`) | the worker's time limit 30 minutes, only to catch a hung worker (`importers.py:26-31`, `53`) |
| Python's cyclic garbage collector | while a window is open, the window's thread alone: CPython collects on whichever thread its count comes up on, and a collection on the thread reading a drawing, or on a job's, destroyed the Qt objects a closed window had left and crashed the next event (S354). Every `MainWindow` installs the application's collector (`jjcad/ui/collector.py`, a timer every 200 ms), which switches the automatic one off and collects by CPython's own rule (`jjcad/core/collecting.py`); a stretch that makes millions of objects that stay holds it off (`collecting.held_off`). A process with no window collects as CPython does | `tests/ui/test_collector.py`, `tests/unit/test_collecting.py` |
| Reading a DXF or an SVG | in the app's own process, on the main thread: pure Python parsing (ezdxf; Python's expat through `xml.etree`, which stops an entity bomb and fetches no external entity, S134), never OCCT's reader or checker, so rule 10's worker is not used (the SPEC's X3, approved with decision 158); a DXF's splines pass through OCCT's 2D curve code in `kernel/bspline2d.py`, whose failures come back as a plain `ValueError` (S122); a file that cannot be read is refused in one plain sentence. Hardening against a hostile file (a `use` fan-out cap, expat's amplification limit) is **PLANNED: Phase 2.5** (S134 note 5, S135 note 5) | `jjcad/core/sketch/dxf.py:30-31`; `jjcad/core/sketch/svg.py:26-31` |
| A large DXF or SVG (item E28) | by jobs: `sketch.read` reads a file of 250 KB or 5,000 entities and more for its Insert dialog (`core/sketch/read_job.py`), `sketch.insert` reads, places, solves, splits and builds it for a new sketch, the sketch being edited or File > Open (`core/sketch/insert_job.py`); the job's own thread reads what the worker wrote back in short calls, resting 2 ms after each, with the collector held off, and makes the vertex arrays the sketch is drawn by (`core/sketch/shown.py`, `kernel/shown.py`). A sketch of 5,000 curves or more is shown by those arrays, finished or open; picks in it ask the curves near the pointer (`hittest.Nearby`), and a command reads its members again only where a list of it is another (`state.read_keys`) | `tests/ui/sketch/test_insert_large.py`, `test_large_drawing_window.py`, `test_large_sketch_shown.py`, `tests/unit/sketch/test_large_sketch_paths.py`, `test_large_drawing_shown.py` |
| Saving the layout | a single-shot `QTimer` after a dock change settles | `jjcad/ui/main_window.py:417-420` |
| The frame-rate readout | a `QTimer` refreshing the label | `jjcad/ui/viewer/widget.py:126` |
| The inference dwell | a single-shot `QTimer` per tool: the cursor resting on a point or curve adds it to the tracking set | `jjcad/plugins/sketch/tools.py:87-121` |
| The hands-on probe | a `QTimer` writing widget rectangles, only when `JJCAD_HANDSON_RECTS` is set | `jjcad/ui/handson_probe.py:93` |

## 13. Dependencies

<!-- kb:generated start:dependencies -->
| Package | Constraint | Where declared |
|---|---|---|
| Python | >=3.12,<3.13 | `requires-python` |
| cadquery-ocp | cadquery-ocp==7.8.1.1.post1 | `dependencies` |
| PySide6 | PySide6==6.12.0 | `dependencies` |
| planegcs | planegcs==0.9.6 | `dependencies` |
| pyclipr | pyclipr==0.1.8 | `dependencies` |
| ezdxf | ezdxf==1.4.5 | `dependencies` |
| numpy | numpy==2.5.4 | `dependencies` |
| typing-extensions | typing-extensions==4.16.0 | `dependencies` |
| pyparsing | pyparsing==3.3.3 | `dependencies` |
| fonttools | fonttools==4.67.0 | `dependencies` |
| PySide6_Essentials | PySide6_Essentials==6.12.0 | `dependencies` |
| PySide6_Addons | PySide6_Addons==6.12.0 | `dependencies` |
| PySide6_Pdf | PySide6_Pdf==6.12.0.140 | `dependencies` |
| PySide6_WebEngine | PySide6_WebEngine==6.12.0.140 | `dependencies` |
| shiboken6 | shiboken6==6.12.0 | `dependencies` |
| vtk | vtk==9.3.1 | `dependencies` |
| matplotlib | matplotlib==3.11.2 | `dependencies` |
| contourpy | contourpy==1.4.0 | `dependencies` |
| cycler | cycler==0.12.1 | `dependencies` |
| kiwisolver | kiwisolver==1.5.1 | `dependencies` |
| python-dateutil | python-dateutil==2.9.0.post0 | `dependencies` |
| packaging | packaging==26.3 | `dependencies` |
| Pillow | Pillow==13.0.0 | `dependencies` |
| six | six==1.17.0 | `dependencies` |
| pytest | pytest==9.2.0 | extra `dev` |
| pytest-qt | pytest-qt==4.5.0 | extra `dev` |
| pytest-split | pytest-split==0.11.0 | extra `dev` |
| pytest-xdist | pytest-xdist==3.8.0 | extra `dev` |
| execnet | execnet==2.1.2 | extra `dev` |
| ruff | ruff==0.17.3 | extra `dev` |
| import-linter | import-linter==2.15 | extra `dev` |
| pyright[nodejs] | pyright[nodejs]==1.1.414 | extra `dev` |
| grimp | grimp==3.18 | extra `dev` |
| click | click==8.5.0 | extra `dev` |
| rich | rich==15.0.0 | extra `dev` |
| markdown-it-py | markdown-it-py==4.2.0 | extra `dev` |
| mdurl | mdurl==0.1.2 | extra `dev` |
| nodeenv | nodeenv==1.11.0 | extra `dev` |
| nodejs-wheel-binaries | nodejs-wheel-binaries==24.19.0 | extra `dev` |
| typing-extensions | typing-extensions==4.16.0 | extra `dev` |
| pygments | pygments==2.21.0 | extra `dev` |
| numpy | numpy==2.5.4 | extra `dev` |
| Pillow | Pillow==13.0.0 | extra `dev` |
| hypothesis | hypothesis==6.170.14 | extra `dev` |
| mutmut | mutmut==2.5.1 | extra `dev` |
| glob2 | glob2==0.7 | extra `dev` |
| junit-xml | junit-xml==1.9 | extra `dev` |
| parso | parso==0.8.7 | extra `dev` |
| pony | pony==0.7.20 | extra `dev` |
| toml | toml==0.10.2 | extra `dev` |
| six | six==1.17.0 | extra `dev` |
| colorama | colorama==0.4.6 | extra `dev` |
| iniconfig | iniconfig==2.3.1 | extra `dev` |
| pluggy | pluggy==1.6.0 | extra `dev` |
| packaging | packaging==26.3 | extra `dev` |
| sortedcontainers | sortedcontainers==2.4.0 | extra `dev` |
| pyautogui | pyautogui==0.9.54 | extra `handson` |
| numpy | numpy==2.5.4 | extra `handson` |
| Pillow | Pillow==13.0.0 | extra `handson` |
| winrt-runtime | winrt-runtime==3.2.1 | extra `handson` |
| winrt-Windows.Media.Ocr | winrt-Windows.Media.Ocr==3.2.1 | extra `handson` |
| winrt-Windows.Graphics.Imaging | winrt-Windows.Graphics.Imaging==3.2.1 | extra `handson` |
| winrt-Windows.Storage.Streams | winrt-Windows.Storage.Streams==3.2.1 | extra `handson` |
| winrt-Windows.Foundation | winrt-Windows.Foundation==3.2.1 | extra `handson` |
| winrt-Windows.Foundation.Collections | winrt-Windows.Foundation.Collections==3.2.1 | extra `handson` |
| winrt-Windows.Globalization | winrt-Windows.Globalization==3.2.1 | extra `handson` |
| pywinauto | pywinauto==0.6.9 | extra `handson` |
| comtypes | comtypes==1.4.17 | extra `handson` |
| pywin32 | pywin32==312 | extra `handson` |
| six | six==1.17.0 | extra `handson` |
| MouseInfo | MouseInfo==0.1.3 | extra `handson` |
| PyMsgBox | PyMsgBox==2.0.1 | extra `handson` |
| PyGetWindow | PyGetWindow==0.0.9 | extra `handson` |
| PyRect | PyRect==0.2.0 | extra `handson` |
| PyScreeze | PyScreeze==1.0.1 | extra `handson` |
| pytweening | pytweening==1.2.0 | extra `handson` |
| pyperclip | pyperclip==1.11.0 | extra `handson` |
| mcp | mcp==2.3.0 | extra `mcp` |
| mcp-types | mcp-types==2.3.0 | extra `mcp` |
| annotated-types | annotated-types==0.8.0 | extra `mcp` |
| anyio | anyio==4.16.0 | extra `mcp` |
| attrs | attrs==26.1.0 | extra `mcp` |
| cffi | cffi==2.1.1 | extra `mcp` |
| click | click==8.5.0 | extra `mcp` |
| cryptography | cryptography==50.0.2 | extra `mcp` |
| h11 | h11==0.16.0 | extra `mcp` |
| httpcore2 | httpcore2==2.16.2 | extra `mcp` |
| httpx2 | httpx2==2.16.2 | extra `mcp` |
| idna | idna==3.20 | extra `mcp` |
| jsonschema | jsonschema==4.26.0 | extra `mcp` |
| jsonschema-specifications | jsonschema-specifications==2025.9.1 | extra `mcp` |
| opentelemetry-api | opentelemetry-api==1.45.2 | extra `mcp` |
| pycparser | pycparser==3.12 | extra `mcp` |
| pydantic | pydantic==2.14.4 | extra `mcp` |
| pydantic-core | pydantic-core==2.50.5 | extra `mcp` |
| PyJWT | PyJWT==2.15.1 | extra `mcp` |
| python-multipart | python-multipart==0.0.34 | extra `mcp` |
| pywin32 | pywin32==312 | extra `mcp` |
| referencing | referencing==0.37.0 | extra `mcp` |
| rpds-py | rpds-py==2026.9.1 | extra `mcp` |
| sse-starlette | sse-starlette==3.7.0 | extra `mcp` |
| starlette | starlette==1.10.0 | extra `mcp` |
| truststore | truststore==0.10.5 | extra `mcp` |
| typing-extensions | typing-extensions==4.16.0 | extra `mcp` |
| typing-inspection | typing-inspection==0.4.5 | extra `mcp` |
| uvicorn | uvicorn==0.54.0 | extra `mcp` |
| setuptools | setuptools>=68 | `build-system.requires` |

The versions installed on a machine are read with `python tools/kb_gen.py --versions`; they are not written here, so this block reads the same everywhere.
<!-- kb:generated end:dependencies -->

<!-- kb:generated start:api-version -->
`jjcad.api.API_VERSION` = `1.41.0`, `API_MAJOR` = `1` (`jjcad/api/__init__.py`).
<!-- kb:generated end:api-version -->

The stack table in the charter (`docs/research/jjcad-charter.md`, section 4; in `CLAUDE.md` until 2026-10-31) names more libraries; of those, Clipper2 arrived in chunk 5 as `pyclipr==0.1.8` (its cp312 Windows wheel installs; spike F measured it, `docs/status/phase-2-chunk-5.md`, chunk 5 spikes, F: the analytic offset stays the result, Clipper2's union decides which pieces of a self-crossing offset survive). OpenCAMLib, Manifold, lib3mf, Gmsh, CalculiX and Velopack are not dependencies yet. Each arrives with the phase that needs it (**PLANNED**, `ROADMAP.md`), and a library that does not work on Windows with Python 3.12 is reported to Dwayne, never swapped silently (`CLAUDE.md`, working rules).

Chunk 6 added one runtime library, a dependency change Dwayne made by decision 159 (invariant 3; the charter's stack table does not name it): `ezdxf==1.4.5` (MIT, a cp312 Windows wheel) for reading and writing DXF, pinned exactly with what it brings, `numpy==2.5.4` and `typing-extensions==4.16.0` at the dev extra's pins, `pyparsing==3.3.3` and `fonttools==4.67.0` (`pyproject.toml:20-26`), in its own dependency commit `624c44d` (pip check clean, the static baseline unchanged, run 471 green: S121); `tests/unit/test_static_checks.py::test_ezdxf_and_what_it_brings_are_pinned_exactly_in_the_runtime_dependencies` holds the pins. SVG needs no library: its reader and writer are JJ CAD's own (S132). The dev extra gained Hypothesis 6.170.14 and mutmut 2.5.1 with the five packages mutmut brings, for the property tests and the nightly runs (item B10, decisions 152 and 154; [09-testing-and-verification.md](09-testing-and-verification.md)).

## 14. Set up, run, test and package

From `CLAUDE.md`, "Commands", run from the repo root inside the virtual environment (in a new PowerShell terminal: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then `.venv\Scripts\Activate.ps1`):

| Task | Command |
|---|---|
| Install | `pip install -e ".[dev]"` (add `handson` for the hands-on check: `pip install -e ".[dev,handson]"`) |
| Run the app | `python -m jjcad` |
| With the sample part | `python -m jjcad --sample` |
| Open a file at launch | `python -m jjcad <file.jjcad or .step>` |
| The one-million-triangle benchmark | `python -m jjcad --benchmark` |
| Every test | `pytest` (locally with the trace plugin: [09-testing-and-verification.md](09-testing-and-verification.md)) |
| Fast headless tests | `pytest tests/unit tests/golden tests/regen` |
| Refresh the KB's generated tables | `python tools/kb_gen.py` ([05-scripts-and-tools.md](05-scripts-and-tools.md)) |

Packaging is **PLANNED: Phase 14** (`ROADMAP.md`: the Windows installer and auto-update, Velopack to be confirmed then). Today the app runs from the source tree only. The code already allows for a frozen executable in one place: a job worker's launch (`jjcad/core/jobs.py`, `worker_command`).

## 15. The ten architecture rules and where each lives

`CLAUDE.md` has twelve architecture rules since 2026-11-04 (the Phase 2 close-out's decisions 187 to 198). Rule 11 (Python on OCCT; Rust only through PyO3 where the best library is Rust) is the stack's rule and has no code of its own; rule 12 (heavy work in worker processes) binds once Phase 2.5's item E11 passes. The table holds rules 1 to 10.

| Rule (`CLAUDE.md`) | Where in the code | Evidence |
|---|---|---|
| 1. Three layers, strict direction | the folders in section 1; the layers contract `[tool.importlinter]` (`pyproject.toml:114-123`, chunk 6 item B9) | `tests/unit/test_static_checks.py::test_the_layers_contract_is_kept_on_today_s_tree`; the gate's static checks (`tools/static_checks.py`); a grep (section 1) |
| 2. Everything is a plugin | `jjcad/core/registry.py:1-11` (every registration has an owner; `unregister_owner`, lines 745-758); the six built-in plugins register through `PluginContext` | `tests/unit/test_plugins.py`, `tests/unit/test_registry_ui.py`; the API tests `test_api_1_5.py` to `test_api_1_11.py`, `test_api_1_15.py` and `test_api_1_16.py` |
| 3. The model is a replayable history | `jjcad/core/document.py` (`Feature`, `Document.regenerate`) | `tests/unit/test_document.py` |
| 4. Stable element names | `jjcad/core/naming.py` | `tests/regen/test_box_fillet_naming.py`, `tests/regen/test_sketch_naming.py`, `tests/unit/test_naming.py` |
| 5. Validate every feature result | `jjcad/kernel/validate.py`, called by `kernel/shapes.py:55, 85` and `kernel/step.py:103`; sketch faces `core/sketch/profiles.py:436`; text glyphs `kernel/text.py:157` | `tests/unit/test_kernel.py::test_validate_retries_with_healing_then_fails` |
| 6. Versioned file format | `jjcad/core/fileformat.py:43-234` | `tests/unit/test_migrations.py`; `tests/unit/test_fileformat.py::test_newer_schema_is_refused` |
| 7. Versioned plugin API | `jjcad/api/__init__.py:282-284, 346-347`; the major-version check `jjcad/core/plugins.py:74-77` | `tests/unit/test_plugins.py::test_api_version_mismatch_is_refused` |
| 8. All commands undoable | `jjcad/core/commands.py`; `EditSketch` in `jjcad/core/sketch/editor.py:64`; the commit safety net (decision 52) in `SketchEditor.commit` | `tests/unit/test_undo.py`; `tests/unit/sketch/test_commit_safety_net.py`; `tests/unit/test_rollback.py` (a failed regeneration put back, a step kept until its undo succeeds, chunk 6b item F3) |
| 9. Units stored in mm | `jjcad/core/units.py:1-6`; `Document.display_unit`, set by Change Active Units' `SetDocumentUnit` with `pin_units`, which keeps every length (chunk 6 item X2, section 4) | `tests/unit/test_units.py`; `tests/unit/sketch/test_document_unit.py::test_changing_the_unit_keeps_every_length_and_undo_and_redo_put_it_back` |
| 10. Untrusted imports in a subprocess | `jjcad/core/importers.py`, `jjcad/kernel/step_worker.py`; a DXF or an SVG is parsed in-process, never by OCCT's reader (section 12; the SPEC's X3) | `tests/unit/test_step.py` (the worker crash, hang and cancel tests); a malformed or damaged DXF and a malformed SVG refused in a sentence: `tests/unit/sketch/test_dxf_import.py`, `tests/unit/sketch/test_svg_read.py` |

## 16. Where the code and the plan documents disagree

Found while writing this page (2026-10-23); none was changed by the KB build. Dwayne decided the first three on 2026-10-23 and chunk 5 item 0 applied them (`03058fe`, 2026-10-24; `docs/status/known-issues-closed.md`, "From the knowledge-base build"), so they are settled:

1. **Rule 3's signature.** `CLAUDE.md` said each feature implements `execute(params, context) -> shape`; the code's is `Feature.execute(self, ctx: RegenContext) -> None` (`jjcad/core/document.py:102-104`). Settled: `CLAUDE.md` now reads `execute(ctx)`.
2. **The file format docstring.** `jjcad/core/fileformat.py:1` read "The `.jjcad` project file, schema version 1" while `SCHEMA_VERSION` was 5. Settled: it reads "The `.jjcad` project file at schema `SCHEMA_VERSION`; older files migrate through `MIGRATIONS`" (line 1), and `SCHEMA_VERSION` is 10 today (line 43).
3. **Plugins and the API.** Built-in plugins import `core`, `ui`, `kernel` and `solver` directly (section 1), where `CLAUDE.md` and `jjcad/api/__init__.py:3-5` said they use the API. Settled by rewording rule 2: built-ins register through the API and may use `core` and `ui` directly; third-party plugins use the API only; the refactor is revisited in Phase 2.5 (`api/__init__.py:3-5` still reads "Built-in modules use it too", which is true of the registrations).
4. **Historical records** (labelled, not errors): `docs/HANDOFF.md` gives API 1.3.0 and an empty `solver/` (the 2026-10-11 state); `ROADMAP.md` Phase 0 lists "`.jjcad` file format, version 1" (the Phase 0 deliverable).
