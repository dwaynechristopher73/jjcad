"""JJ CAD public plugin API, version 1.22.0.

This is the only module plugins import. Built-in modules use it too, which
keeps the API honest: if a built-in tool needs something this module lacks,
the API is extended rather than bypassed.

A plugin is a package (or module) that defines a ``Plugin`` subclass, or a
module-level ``PLUGIN`` instance. The loader calls ``activate`` with a
``PluginContext`` through which the plugin registers feature types,
commands and UI contributions (workspaces, toolbar tabs and panels, regions,
command dialogs); ``deactivate`` is called before unload and everything the
plugin registered is removed automatically.

UI-invoked commands (anything placed in a panel, menu or shortcut) take the
``Session`` as their first argument. Region and dialog factories are called
as ``factory(session, parent)`` and return a Qt widget.

Version history:
    1.0.0  features, commands
    1.1.0  Session; icon, tooltip and shortcut on commands; workspaces,
           toolbar tabs, panels, panel items, regions, command dialogs
    1.2.0  view decorations (objects drawn inside the 3D view, such as the
           ViewCube); ``Session.view`` is the viewer once a canvas exists
    1.3.0  ``add_to_panel(..., dropdown=(...))``: a menu of commands under an
           arrow beside a panel button; ``Session.view.set_selection_filter``,
           ``thumbnail()``, ``show_benchmark()`` on the viewer
    1.4.0  ``CommandSpec.shortcut`` is bound window-wide by the host (a key
           press runs the command; the first registration of a key wins and
           later ones are logged); ``register_command(..., checked=)`` gives
           a toggle command a check mark in menus; ``add_to_panel(...,
           menu_only=True)`` makes a button that only opens its menu;
           ``register_close_check(callback)`` is asked before the window
           closes (return False to keep it open)
    1.5.0  ``register_command(..., enabled=)`` greys a command that does not
           apply right now (the callback returns True, or False or a reason);
           ``hidden=True`` keeps a menu-only command out of the command
           search; ``repeatable=False`` keeps Undo, Redo and Repeat Last out
           of Repeat Last; ``dynamic_label=`` gives a state-dependent label
           ("Repeat Fit", "Unisolate"); ``register_marking_menu_item(
           direction, command_id)`` puts a command in a wedge of the
           right-click marking menu; ``Session.last_command`` is the last
           repeatable command invoked from the UI
    1.6.0  sketch mode (Phase 2 chunk 1): ``Session.mode`` ("" or "sketch"),
           ``Session.active_sketch`` (the core ``SketchEditor``), the
           ``"mode"`` session event and ``Session.contexts()``;
           ``register_toolbar_tab(..., context=, finish_command=)`` for a
           contextual tab shown alone while that mode is active, with a
           finish button in the accent colour; ``register_sketch_tool(
           tool_id, command_id, handler_factory, repeats=True)`` binds an
           interaction handler to a command that the host installs on the
           canvas in sketch mode; ``register_canvas_overlay(id,
           painter_factory, order)`` paints screen-space graphics over the
           canvas on every frame; ``register_marking_menu_item(...,
           context=)`` overrides a wedge while a context is active, and
           ``direction="list"`` puts a command in the context list under the
           ring; ``Session.view.set_interaction``, ``plane_point_under_cursor``,
           ``project_to_screen`` and the ``frame_painted`` signal;
           ``Session.ui.set_status(key, text)`` for a permanent status label
           (the DOF readout); ``Session.preferences`` (preferences.json);
           ``RegenContext.sketches`` and ``Document.sketches``; the sketch
           model (``jjcad.api.sketch``) and ``SketchFeature`` reuse
           ``register_feature``
    1.7.0  sketch selection and constraints (Phase 2 chunk 2):
           ``Session.sketch_selection`` (entity IDs, point references such as
           ``L1.end`` and constraint IDs, apart from the 3D selection);
           ``register_sketch_constraint(type, spec, command_id)`` registers a
           constraint tool's rules (a ``jjcad.api.sketch.ConstraintSpec``:
           accepted picks per step, validation, the pre-solve move, badge);
           ``register_marking_menu_item(..., when=)`` leaves a context-list
           entry out when ``when(session)`` is False (only the constraints
           valid for the selection are listed); ``register_palette_option(
           option_id, label, getter, setter, order=, tooltip=)`` adds a check
           box to the Sketch Palette (``getter(session) -> bool``,
           ``setter(session, value)``); the editor's ``set_option``,
           ``option``, ``linetype`` and ``regions`` (the shaded profiles)
    1.8.0  dimensions (Phase 2 chunk 3): ``register_sketch_dimension(type,
           spec)`` registers a dimension type's rules (a
           ``jjcad.api.sketch.DimensionSpec``: its drawing in pixels, the
           sketch point its text hangs from, its unit); the six built-in
           types go through it; ``SketchEditor.add_dimension``,
           ``set_dimension_expression``, ``toggle_driven`` and
           ``set_dimension_offset``; ``Document.parameters`` v2
           (``ParameterTable``), ``SetParameterExpression``,
           ``RenameParameter`` and ``DeleteParameter``; the expression
           evaluator (``evaluate_expression``, ``Quantity``,
           ``EXPRESSION_FUNCTIONS``); the create tools' on-canvas value
           boxes (``jjcad.api.sketch.ToolValueBoxes`` and ``ValueField``: a
           sketch tool exposes one as ``tool.boxes`` and the host draws a
           box per field beside the cursor, typed values locked by Tab and
           committed by Enter, each becoming a driving dimension); the
           sketch axes ``axis:x`` and ``axis:y`` as angle dimension
           references; the viewer's ``double_clicked`` signal;
           ``SetModelParameterExpression`` (a dimension's expression or
           comment from the Parameters table, no sketch open) and
           ``Document.model_parameters()`` grouped per feature
    1.9.0  remaining geometry, snaps and the command line (Phase 2 chunk 4,
           growing through the chunk): ``register_sketch_entity(type, spec)``
           registers an entity type (a ``jjcad.api.sketch.EntitySpec``: ID
           prefix and class, point roles, free parameters, the solver
           mapping, a polyline in sketch millimetres, its OCCT edge and
           ``Geom2d`` curve, its noun, what a body drag moves); point, line,
           arc and circle go through it; ``EntitySpec.pieces`` (optional:
           the ``Geom2d`` curves the region split cuts, text's letters);
           ``register_snap(snap_id, finder, group, order)`` adds an object
           snap, tracking or grid finder (``jjcad.api.sketch.Snap``,
           ``SnapQuery``, ``SnapContext``; the built-in finders go through it);
           ``register_tool_subtype(group, tool_id, label, order)`` puts a
           sketch tool in a sub-type group: the palette's Feature Options
           list the group while one of its tools runs and switch between
           them (reference 2.1), and the Create panel's dropdowns offer them;
           a count field in ``ToolValueBoxes`` (``ValueField(unit="count",
           dimension_type="")``: a whole number from 3 to 64, shown whole,
           never a dimension; the polygon's Sides);
           ``register_command_alias(alias, command_id)``: typing the alias
           (any case) in the command line runs the command; a sketch tool's
           ``typed_point(point)`` places its next point at a typed
           coordinate as a click there would, exactly: it joins an existing
           point only when it lands on it within 1e-6 mm (that point's snap,
           as a click on it takes), snaps to nothing else, and adds no
           dimension and no Fix; ``prompt()`` is the line the command line
           shows while the tool runs; ``Feature.set_model_parameter(...,
           new_name=)`` renames a model parameter, whose ID stays
           (``ModelParameter.id``), and ``RenameParameter`` renames a
           sketch dimension as it does a user parameter; a command dialog's
           ``button_row`` (its OK and Cancel) is shown under the scrolling
           part of the Command panel, always in view; the sketch origin
           ``origin`` as a point reference (``jjcad.api.sketch.ORIGIN``,
           ``Sketch.is_origin``): fixed at (0, 0) in every sketch, offered
           by the built-in point finder, and joined by a coincident to a
           point snapped or typed onto it (schema 5)
    1.10.0 the modify tools (Phase 2 chunk 5): ``Constraint.params`` (a
           dict, empty for every earlier type; schema 6) and the composite
           types ``offset`` (schema 7: its dimension refers to the link) and
           ``pattern`` (schema 8) whose ``params`` hold the link's side and
           distance, or the pattern's kind, directions or centre, quantities,
           distances or angle and suppressed copies; the modify operations'
           modules through ``jjcad.api.sketch``: ``geometry2d`` (the
           crossings of curves as extended, the nearest crossings either side
           of a point, a curve's piece, an end's extension, the fillet arc),
           ``modify`` (split, trim, extend and fillet on the model, with
           what survives), ``offset``, ``mirror``, ``pattern``, ``scale``,
           ``relocate`` (``settle``: the moved selection held and the rest
           solved, the crossing constraints dropped round by round, or the
           ``"unmet"`` status with ``drop`` False) and ``move``
           (``MoveSpec``, ``MoveResult``, ``MOVE_TYPES``); the ``Sketch``
           operations ``split_entity``, ``trim_entity`` and ``extend_entity``;
           the ``SketchEditor`` operations a plugin or the command line can
           call, each one ``EditSketch`` commit: ``trim``, ``extend``,
           ``break_at``, ``fillet``, ``offset`` (and ``add_offset_dimension``),
           ``mirror``, ``pattern`` (``edit_pattern``, ``pattern_params``,
           ``on_pattern_copy``), ``scale`` (``evaluate_number``) and ``move``
           (``move_centre``), each with its ``*_refusal`` and ``*_preview``;
           the solver backend's ``hold_entity`` and ``residuals``; a sketch
           tool's on-canvas grips: ``handles()`` (name and sketch point), the
           host draws each and a press within ``HANDLE_PIXELS`` of one makes
           the drag the grip's, routed to ``drag_handle(name, point)``;
           ``handle_at(xy)`` as an override point (the Move/Copy ring is
           grabbed anywhere round it); the rubber-band item kinds
           ``("highlight", entity)`` (a curve piece in the trim highlight
           colour) and ``("manipulator", hub, tips, ring)`` (Move/Copy's
           arrows and ring); the modify tools' dialogs in the Command panel,
           opened by a tool as a registered command dialog with a
           ``button_row`` and ``ValueBox`` fields; the commands
           ``sketch.fillet``, ``sketch.trim`` (T), ``sketch.extend``,
           ``sketch.break``, ``sketch.offset`` (O), ``sketch.scale``,
           ``sketch.move`` (M), ``sketch.mirror``, ``sketch.pattern.rectangular``
           and ``sketch.pattern.circular`` with the aliases F, TR, EX, BR, O,
           SC, M, MI, AR and ARP; ``register_tool_subtype`` unchanged;
           ``register_command(within_command=True)``: a command that acts
           inside the running command rather than starting one (the
           sketch's Enter) leaves a message shown until the next command
           starts on the status bar (decisions 57 and 77(c))
    1.11.0 the state dump (Phase 2 chunk 6 item T1): ``state_dump(session)``,
           the session's state as one versioned JSON-ready dict keyed by
           stable IDs (the document, its parameters and features, the mode,
           the 3D selection, the undo stack's labels and the open sketch's
           entities, constraints, dimensions, solve report, selection,
           message and profile count, lengths in mm), with ``app.api`` this
           version; ``STATE_SCHEMA`` (``"jjcad.state/1"``), the schema's
           name, whose table is ``jjcad/core/state.py``'s docstring. The app
           keeps it in the file ``JJCAD_STATE_DUMP`` names, for test tooling
           (no on-screen control). Chunk 6's importers and exporters take
           the same minor version: ``SetDocumentUnit(document, unit)``
           (Change Active Units, item X2: the display unit, undoable, every
           plain number an expression reads in the old unit written in, so
           no length changes) and the command ``document.units``;
           ``register_file_opener(id, label, patterns, callback)``, a file
           type File > Open also takes (a DXF, item X4), and
           ``AddFeatures(document, features, label)``, several features as
           one undo step (Insert DXF's One Sketch per Layer);
           ``Session.withdraw(command, dirty)`` and ``UndoStack.last``, the
           last step undone and forgotten with no redo (Insert SVG's sketch
           for its preview, item X7), or a step undone already dropped from
           the redo list (Ctrl+Z while that preview was open, item X17)
    1.12.0 Phase 2 chunk 6b item N7 (schema 9): a user parameter's own unit:
           ``SetParameterExpression``'s ``unit`` takes any length or angle
           unit of ``OWN_UNITS``, ``text`` (a Text parameter, its expression
           quoted text joined by ``+``, its value the text) or ``""``; with
           none a new parameter starts in the document's unit; a record's
           ``unit`` is that unit, ``unit_kind`` what it measures. Item N8: a
           number assigned to ``Document.parameters`` or given to
           ``SetParameter`` is a value in database units (millimetres, degrees
           or a plain number by what the row measures), its row's own unit and
           comment kept, the expression the equivalent one with its unit
           Item F3 (decision 203): ``SetParameter``, ``RenameParameter``,
           ``DeleteParameter`` and ``SetModelParameterExpression`` put their
           change back when the regeneration fails and raise
           ``ExpressionError``, no longer ``RegenError``; a step whose undo
           fails stays on ``UndoStack`` with what it did standing, the failure
           going on to the caller, and one whose redo fails stays to redo;
           every command's ``do`` is all or nothing, ``RemoveFeature``,
           ``SetFeatureParams`` and ``SetSuppressed`` putting theirs back and
           raising ``RegenError``. Item F9: ``Document.base_bodies``, the
           bodies no feature makes (an opened STEP model), is where every
           regeneration starts: an add-on feature's ``ctx.bodies`` holds them
           before the first feature runs, and ``ctx.new_body`` numbers after
           them.
    1.13.0 Phase 2 chunk 6b item F10 (decision 230): the ``dialog`` slot: a
           region placed there is held in a window of its own over the canvas
           (titled with its label), hidden at placement and modal to the main
           window while shown; ``ui.set_dialog_visible(region_id, visible)``
           shows it (the first time over the middle of the canvas) or hides
           it, ``ui.dialog_visible(region_id)`` reads it, ``ui.dialogs`` holds
           the windows by region id. Change Parameters is its first region.
    1.14.0 Phase 2 chunk 6b item N22 (decisions 44 and 263): Fusion's
           toolbar panels. A toolbar tab's panel shows its name with a down
           arrow that opens a drop-down of every item of the panel; its row
           buttons are icons alone, each tooltip starting with the command's
           name. ``add_to_panel(..., on_row=False)`` lists an item in the
           drop-down alone; ``group_label`` names the submenu an item with
           ``dropdown`` becomes there (its row button then carries no
           arrow); ``separator_before`` draws a line above it. A row too
           wide for the window hides icons from the right end of its longest
           panel until it fits, each still run from its panel's drop-down;
           the toolbar's rows no longer scroll. The app bar's panels are
           unchanged. ``add_to_panel(..., lit=)`` draws a row icon lit while
           ``lit(session)`` is true: the Sketch tab's Select panel (decision
           268), whose commands ``select.select`` and ``select.window`` end
           the running tool as Esc does and leave the selection as it is.
    1.15.0 Phase 2 chunk 6b item N26 (backlog P33, decision 270): ``Unit``
           gains Fusion's other three unit types, ``CM``, ``M`` and ``FT``
           (``to_mm``, ``from_mm``, ``format_length`` and ``parse_length``
           take them; ``'`` reads as feet); a design saved in one of them
           is why the file format is schema 10. A new design starts in the
           preference ``default_design_unit`` (a ``Unit`` value, ``"mm"``
           until changed), read by ``Session.default_design_unit()`` and
           written by Change Active Units' Set as Default and by Preferences
           (``app.preferences``, opened from the profile button's menu
           ``app.profile_menu`` in the new panel ``app.profile``, the last of
           the app bar's right end).
    1.16.0 Phase 2 chunk 6b item N27 (backlog P34, decision 177): a canvas
           interaction handler (``view.set_interaction``) that waits for a
           plane may offer ``take_plane(plane) -> bool``; the Browser calls
           it with ``{"kind": "origin", "name": "XY"}`` (or XZ, YZ) when
           that plane's row under Origin is clicked, so Create Sketch, a
           tool key outside a sketch and the Insert dialogs' plane selector
           take a plane from the Browser as from the canvas.
    1.17.0 Phase 2 chunk 6b item N28 (backlog P24; the Fusion API's
           ``SketchCurve.extend``): Extend that joins a curve to another
           merges the two, and an arc extended until it closes becomes a
           circle. ``geometry2d.Crossing`` gains ``kind`` ("", "merge":
           the far end of the collinear line or same-circle arc ahead;
           "close": the arc's own other end), which
           ``CrossingCache.extension`` and so ``modify.plan_extend`` may
           now return (``geometry2d.join_ahead``, ``closing``);
           ``modify.apply_extend(sketch, plan)`` carries a plan out
           (``merge_extend``, ``close_arc``, or ``extend_entity`` as
           before), and ``ModifyResult`` gains ``joined`` (the curve
           merged away) and ``closed`` (the arc became the circle
           ``pieces[0]``). ``Sketch.extend_entity`` is unchanged: it
           moves the end and merges nothing. Item F19: a step a command
           sets up to work in and has not kept yet carries
           ``Command.provisional = True`` (the sketch that holds Insert
           DXF's or Insert SVG's display, an ``AddFeature``):
           ``Session.save`` leaves its ``feature`` out of the file, and
           ``Session.withdraw`` of any step gives back the redo list its
           push cleared; a design saved while a provisional step stood,
           and not changed since, is unchanged once the step is
           withdrawn. ``Session.withdraw`` ends the mark whatever it
           returns; a step kept is set back to ``False``.
    1.18.0 Phase 2.5 item E1a (decisions 187 and 188): the typed command
           record. ``CommandSpec`` gains ``params`` and ``result``
           (schemas of the subset ``check_schema`` checks: ``type``,
           ``properties``, ``required``, ``enum``, ``minimum``,
           ``maximum``, ``items``, ``description``, ``default``,
           ``additionalProperties`` false on every object, and JJ CAD's
           own ``format`` names ``length``, ``angle``, ``point``,
           ``handle``, ``path``; None means an object with no
           properties), ``version`` (a whole number from 1, raised when
           the parameters change), ``permission`` (one of
           ``PERMISSIONS``: read, edit, destructive, external, machine),
           ``kind`` (``operation`` or ``ui``), ``needs`` (any of design,
           sketch, view, window), the flags ``read_only``,
           ``destructive`` and ``idempotent`` (from the class unless
           stated; ``CommandSpec.flags()``) and ``execute`` (set by
           later items). ``PluginContext.register_command`` takes them
           as keywords, and ``PluginContext.describe_commands(table)``
           gives a plugin's commands their records from one table
           ``{command id: {field: value}}``. ``Registry.validate()``
           lists what is missing or wrong in any record;
           ``registry_json(registry)`` is the registry as data
           (``{"schema": "jjcad.registry/1", "api", "commands",
           "errors"}``, sorted), ``Registry.check_export`` checks it
           against ``REGISTRY_SCHEMA`` and ``python -m jjcad
           --export-registry [file]`` writes it with no window.
           ``validate_params(value, schema)`` and
           ``check_schema(schema)`` are the validator (plain sentences,
           no ``jsonschema`` package). A named-engine slot:
           ``PluginContext.register_engine(kind, name, factory)``,
           ``Registry.engine(kind)`` and ``Registry.engines(kind)``; the
           sketch solver is ``sketch_solver`` / ``planegcs``. Public
           listings: ``Registry.command_dialogs()``,
           ``marking_menu_entries()``, ``all_panel_items()`` and
           ``tool_subtype_groups()``.
    1.19.0 Phase 2.5 item E6a: error objects. ``CommandError`` (``code``,
           ``message``, ``params``, ``ids``, ``fixes``, ``detail``,
           ``severity``; ``to_dict`` and ``from_dict``) and ``Fix``
           (``command``, ``params``, ``label``); ``ERROR_CODES`` is the
           catalogue, every dotted code with one line saying what it
           means, exported in ``registry_json``'s ``errors``.
           ``error_of(exc)`` turns any exception into the object: one
           that carries a code keeps its own sentence; an exception of
           the geometry kernel becomes ``internal.kernel`` and any other
           ``internal.error``, each a plain sentence with the
           exception's text in ``detail`` only. Every exception class of
           JJ CAD carries its class's general code (``.code``); a raise
           site gives a finer one with ``coded(exc, code, params=...,
           ids=..., fixes=..., detail=...)``, which returns the
           exception, and ``carry(new, source)`` keeps a code across a
           rewording. ``RegenError`` carries its cause's code with the
           feature first among the ids; a feature whose ``execute``
           raises an exception with no code is now reported as
           "<name> could not be rebuilt: ..." in plain words, its text
           in ``detail`` and the log: an add-on's feature gives its own
           sentence with ``coded(ValueError("..."), "feature.refused")``.
           ``plain_words(exc)`` is what a window shows for an exception
           it caught: its own words, or the plain sentence for a kernel
           exception, the detail written to the log.
    1.20.0 Phase 2.5 item E2: ids that are never reused, and handles.
           ``Feature.body_ids`` holds the ids of the bodies a feature
           makes, given once by ``RegenContext.new_body`` and saved with
           the feature (``"bodies"`` in its ``serialize``), so removing
           or suppressing an earlier feature leaves a later body's id as
           it was. ``Feature.id_counters()`` (none by default; a sketch's
           ``next_ids``) feeds ``Document.id_marks``, the highest number
           each sketch has given by prefix, which an undo does not
           lower; ``Document.body_counter`` and the feature name
           counters are saved too (file schema 11). A profile's place in
           the sketch selection is ``profile:<id>``, the id made from
           its boundary's pieces (``SketchResult.profile_ids``), where
           it was ``profile:<index>``. ``Handle(kind, id, sketch="")``
           is a typed reference whose text is the id as before;
           ``Handle.parse(text, sketch="")`` reads one, and
           ``resolve(document, handle)`` answers a ``Resolution``:
           ``status`` (``exact``, ``several``, ``suppressed``, ``gone``,
           ``invalid``), ``entities`` and, for every status but
           ``exact``, the ``error`` coded ``handle.<status>``.
    1.21.0 Phase 2.5 item E7: the typed way through a command, and the
           query commands. ``Session.execute(command_id, params=None,
           preview=False, source="user")`` checks ``params`` against the
           command's schema (each stated default filled in), that the
           command applies and that what it ``needs`` is there, runs its
           ``execute(ctx, params)`` and answers a ``Result`` (``command``,
           ``ok``, ``value``, ``changed``: a ``Changed`` of ``added``,
           ``removed``, ``modified``; ``error``: the ``CommandError``, or
           None; ``to_dict()``; ``unwrap()`` gives the value or raises
           ``CommandRefused``, which carries the error). Nothing is
           raised by ``execute`` itself: a refusal is coded
           ``registry.unknown``, ``command.not_executable`` (no
           ``execute`` yet), ``command.record.invalid`` (the record is
           not whole), ``command.params.invalid``, ``needs.design``,
           ``needs.sketch``, ``needs.view``, ``needs.window`` or
           ``command.unavailable``, in that order, and an exception
           inside the command comes back through ``error_of``, its
           traceback written to the log when it is a fault. ``ctx`` is an
           ``ExecuteContext`` (``session``, ``document``, ``registry``,
           ``source``, ``preview``). Four commands of class ``read``, in
           the built-in plugin ``query``, each run with no window:
           ``query.summary`` (the unit, the features, the bodies, each
           sketch's solve status and degrees of freedom, the parameters'
           counts), ``query.measure`` (``handles``: bodies and faces,
           every body when none is given; each one's ``volume`` (a
           body's), ``area``, ``box``, ``centre_of_mass`` in millimetres
           and the ``accuracy`` each was computed to), ``query.snapshot``
           (the state dump, ``jjcad.state/1``; with ``model`` true also
           its ``model`` part, the bodies by id with their measures) and
           ``query.diff`` (``before`` and ``after``, two snapshots; the
           places ``added``, ``removed`` and ``changed``).
           ``state_diff(before, after)`` is that pure function, and
           ``state_dump(session, model=False)`` takes the same switch. A
           place is the keys down to it joined by ``/`` with a record of
           a list named by its ``id`` or ``name``
           (``sketch/entities/L1/points/end``). The schema subset gains
           the format ``data`` (type object): a JSON object whose keys
           are ids, described in words.
    1.22.0 Phase 2.5 item E3a: transactions and previews. A command of
           class ``edit`` run through ``Session.execute`` runs in a
           transaction of its own: what it pushed is one undo step, its
           ``Result.changed`` holds the ids it added, removed and
           modified (``feature:Box1``, ``Body1``, ``parameter:L``,
           ``Sketch1/L1``), and a failure part way leaves the design as
           it was. ``preview=True`` runs it and takes it back: the
           design, the undo and redo lists, the changed mark, the
           selection and the id counters are as before, and the result
           says what it would have changed, with the ids the commit that
           follows will give. ``with session.transaction(label) as
           step:`` groups what is done inside into one undo step named
           ``label`` (a ``Group``); a command inside that is refused or
           fails, or an exception leaving the block, takes every step
           back (``step.ok``, ``step.error``, ``step.changed``); nested
           ones fold into the outer one; the session's events are kept
           back until it closes and sent once. ``Session.batch(label,
           [(command id, params), ...])`` is that for a list and answers
           one ``Result``. A command of class destructive, external or
           machine is refused inside a transaction or as a preview
           (``transaction.not_allowed``), and a command after a failed
           one in the same transaction with ``transaction.failed``.
           ``UndoStack.mark()``, ``since(mark)``, ``rollback(mark)`` and
           ``fold(mark, label)``, with ``hold()`` and ``release()``
           round an open transaction, so that no step is dropped for the
           undo limit from under a mark; ``Document.counters()`` and
           ``restore_counters()``. The first commands with an
           ``execute``: ``solid.box`` (``length``, ``width``, ``height``,
           defaults 40, 20 and 10 mm), ``solid.fillet`` (``body``,
           ``edges``, ``radius``) and ``parameters.set`` (``name``,
           ``expression``, ``unit``, ``comment``; the built-in plugin
           ``design``). A length or angle is a number in millimetres or
           degrees, or an expression string (``length_mm``,
           ``angle_deg``, ``linked_length``). ``Session.invoke`` executes
           a command that has an ``execute`` and no dialog or sketch
           tool at once, on its defaults, raising ``CommandRefused`` for
           a refusal, which the window shows in the status bar.
    1.23.0 Phase 2.5 item E3b: the record of commands.
           ``Session.journal`` (a ``Journal``) writes one JSON line
           for each committed step of the open design to a file of
           its own in JJ CAD's own folder (``<data
           folder>/journal/<stamp>-<n>.jsonl``, never beside a
           design): the command, its version, the values it ran
           with, who asked, the ids it changed, the undo depth and
           the error's code (``JOURNAL_SCHEMA``, ``jjcad.journal/1``;
           the table is ``jjcad/core/journal.py``'s docstring). A
           transaction is one line holding its steps; an undo and a
           redo are lines; a step pushed outside ``execute`` is a
           line marked ``untyped`` with its undo label. The commands
           ``history.list`` (the steps between two points, ``after``
           and ``upto``) and ``history.diff`` (the ids changed
           between them, net of what was added and then removed),
           both of class read. ``replay(session, lines)`` runs a
           record on a session and raises ``JournalError`` where the
           two part; ``read_journal(path)`` reads a record file;
           ``net_changed(lines, after, upto)``. ``UndoStack.depth``.
           The codes ``history.replay.failed``,
           ``history.replay.untyped`` and ``history.unavailable``.
    1.24.0 Phase 2.5 item E4: the permission classes are enforced by
           who asks, on ``Session.execute``, ``invoke`` and ``run``
           (``jjcad.core.permission``). A plugin that leaves a command
           without a class is not loaded. A ``machine`` command runs
           only for the person at the window of a program that moves
           machines, never in JJ CAD (``permission.machine_refused``).
           A ``destructive`` command asks the person at the window
           first, naming who asks (``permission.declined`` for a no),
           and with no window is refused
           (``permission.needs_person``) unless the session was made
           with ``Session(allow_destructive=True)``. Two record fields:
           ``at_risk(session, params) -> str`` says what this run would
           destroy (nothing: no question), and ``confirm(session) ->
           bool`` is the command's own question to the person.
           ``overwrites("path")`` is the ``at_risk`` of a command that
           writes the file it is given: a file already there that is
           not the open design's own makes the write destructive
           (decision 307); an ``external`` command with a ``path``
           parameter must carry it.
    1.25.0 Phase 2.5 item E1b: one way in. ``Session.invoke(command_id,
           params=None)`` takes the values a command is started with
           (the Browser's Edit Sketch names its sketch): the command
           runs on them with nothing collected, through its
           ``execute`` when it has one, else its callback is handed
           them by name. ``Session.run`` is deprecated (kept through
           API major 1) and now checks that the command applies, as
           ``invoke`` does. An ``enabled`` check with a parameter named
           ``params`` is handed those values (None from a button):
           ``enabled(session, params)``. A command that gathers its
           values on the canvas (a sketch tool, the plane pick), or
           whose record says it needs the 3D view, is refused with
           ``needs.view`` when started with none. A tool opens its own
           dialog with ``session.invoke(dialog command)``; the dialog's
           command is registered ``within_command=True``.
    1.26.0 Phase 2.5 item E5a: New, Open, Save, Save As, Change Active
           Units, Undo, Redo, Create Sketch, Edit Sketch, Finish Sketch
           and Show Dimensions are typed operations, and five more
           (``parameters.rename``, ``parameters.delete``,
           ``feature.delete``, ``feature.suppress``; ``parameters.set``
           takes a ``value`` in database units and a dimension's name).
           A record field ``collects`` (``"selection"``, ``"window"``,
           ``"view"``) says where a command's callback gathers its
           values when it is started with none: ``invoke`` then runs
           the callback, the collector, which ends in ``invoke(id,
           values)``. ``invoke(..., asked=True)``: the collector says
           the person was asked already about what this run puts at
           risk, so the class's question is not asked twice.
           ``Session.outside_undo(put_back)``: a value changed with no
           undo step of its own is put back by a transaction that is
           taken back. Undo and Redo through ``execute`` run outside a
           transaction, their line naming who asked. The codes
           ``file.no_path`` and ``file.view_only``.
    1.27.0 Phase 2.5 item E5b: the sketch's create tools are typed
           operations: ``sketch.line``, the rectangles, circles, arcs
           (``sketch.arc.tangent`` too), ellipse, polygons, slots,
           ``sketch.spline``, ``sketch.point`` and ``sketch.text`` take
           ``points`` (each a place: ``at``, ``joins``, ``on``, or a
           snap written out), ``values`` (the boxes' texts, which
           become driving dimensions), ``linetype`` and ``scale``, and
           extras (``sweep``, ``sides``, ``lines``, ``closed``,
           ``tangent_to``, ``curve``, ``direction``; Text's ``text``,
           ``height``, ``settings``). A canvas tool is their collector:
           ``SketchTool.operate`` hands its entity to the command and
           ``build_given`` builds it on an instance with no view
           (``SketchTool.given``). ``SketchEditor.place_text`` takes a
           ``linetype``. A sketch tool handing its entity to its own
           command through ``invoke`` starts no new command.
    1.28.0 Phase 2.5 item E5c: the constraints and dimensions are typed
           operations: ``sketch.constraint.<type>`` takes ``refs`` (the
           picks, in order); ``sketch.dimension`` takes ``type``,
           ``refs``, ``text`` (where the text goes), ``quadrant``,
           ``driven``, ``diametral``, ``value`` and
           ``over_constrained`` (``driven`` or ``refuse``);
           ``sketch.dimension.set`` (the value box), ``sketch.dimension
           .move`` (the text's drag) and ``sketch.toggle_driven`` take
           ``dimension``. ``sketch.constraints.apply`` applies a list of
           ``{type, refs}`` in one transaction, one undo step, and
           answers ``taken`` and ``refused`` (each with its error
           object); ``all_or_nothing`` takes them all back on one
           refusal. The codes ``sketch.constraint.conflict``,
           ``sketch.constraint.redundant``, ``sketch.dimension.driven``
           and ``sketch.dimension.over_constrained``.
    1.29.0 Phase 2.5 item E5d: the modify tools are typed operations:
           ``sketch.trim`` (``picks``, each a curve and a place on it),
           ``sketch.extend`` (``curve``, ``end``), ``sketch.break``
           (``curves``), ``sketch.fillet`` (``first``, ``second``,
           ``radius`` a number or an expression, ``scale``),
           ``sketch.offset`` (``curve``, ``distance``, ``side``,
           ``mode``), ``sketch.offset.add_dimension``, ``sketch.mirror``
           (``items``, ``line``), ``sketch.pattern.rectangular`` and
           ``.circular`` (``items`` or ``pattern``, and the dialog's
           settings), ``sketch.scale`` (``items``, ``point``,
           ``factor``), ``sketch.move`` (``items``, ``type`` and its
           values), ``sketch.toggle_construction`` (``items``),
           ``sketch.delete_coincident`` (``point``), the spline's
           ``open_close``, ``insert_fit_point`` and ``curvature_handle``,
           ``sketch.text.edit`` and ``sketch.text.explode``, and
           ``edit.delete`` (``items``). ``SketchEditor
           .toggle_construction`` and ``delete_selection`` take
           ``items``.
    1.30.0 Phase 2.5 item E5e: ``sketch.drag`` (``item``, ``start``,
           ``path``, ``scale``, ``join``: a drag let go, its path
           replayed, the join with it), ``sketch.linetype`` (``linetype``,
           ``entities``), ``sketch.option`` (``option``, ``value``: a
           palette check box) and ``app.preferences.set`` (one or more
           preferences by name) are typed operations; a linetype for new
           geometry and a preference set inside a transaction that is
           taken back are put back. ``SketchEditor.set_linetype`` takes
           ``entities`` and returns the commit's report;
           ``SketchEditor.drag_path``, ``drag_scale`` and ``drag_ctrl``
           hold the drag in progress. A size typed in a tool's value box
           is never refused by the 2-pixel rule, only when degenerate
           (decision 337; ``SketchTool.too_small``'s ``typed``).
    1.31.0 Phase 2.5 item E5f: ``sketch.insert_dxf`` (``file``, ``plane``,
           ``mode``, ``units``, ``x``, ``y``, ``layers``), ``sketch
           .insert_svg`` (``file``, ``plane``, ``x``, ``y``, ``angle``,
           ``h_flip``, ``v_flip``, ``scale``), ``sketch.export_dxf`` and
           ``sketch.export_svg`` (``sketch``, ``path`` and their options;
           class external), the view commands, ``view.look_at``,
           ``view.isolate``, ``view.benchmark``, ``select.clear``,
           ``sketch.look_at`` and ``sketch.spline.comb`` (``spline``,
           ``shown``; now class read: display state) are typed
           operations: every operation has its ``execute``, and a command
           of the window's own (kind ui) is refused with no window in
           words. ``Session.hold(id, params)`` runs a command and holds its
           step back (``Held``: ``withdraw``, ``written``, ``quietly``):
           its line in the record of commands is written only once a
           later step keeps it. ``CommandSpec.example`` (a record's
           ``example``): valid values and the start they need, which the
           every-command test runs with no window.
    1.32.0 Phase 2.5 item E5f's review: ``sketch.insert_dxf`` and
           ``sketch.insert_svg`` take ``options``, the new sketch's saved
           options (the Sketch Palette's and the Browser's Show
           Dimensions, each left out at its default; refused with no
           plane), which the Insert dialogs hand over from their preview's
           sketch on OK. A command with no undo step that changes only
           what a held command made goes with it, and an undo or a redo of
           a held step made before a later step keeps it is kept back with
           it and written with it, in order.
    1.33.0 Phase 2.5 item E17 (decision 238): a command's help record.
           A ``describe_commands`` row may carry ``help``: ``one_liner``
           (one sentence), ``when_to_use`` (two or three), ``media``,
           ``fusion_equivalent`` and ``synonyms``; ``help_table`` builds the
           rows from a compact table. ``CommandSpec.help_record()`` adds the
           shortcut and the Learn-more link (``HELP_PAGE``); the registry's
           export holds it as ``help``. ``Registry.help_problems()`` is its
           own check: a command with none still runs, and the window's card
           shows its label alone.
    1.34.0 Phase 2.5 item E10: a dimension edit never turns a sketch into
           its mirror solution. ``solve_sketch(..., keep_sides=True)``
           solves geometry the sketch was solved to whose dimensions'
           values have since changed, keeping its sides
           (``jjcad.core.sketch.orientation``: the signature, the stepped
           solve); where only the mirror solves, the report is ``failed``
           with ``SolveReport.flipped`` set and nothing is written. The
           code ``sketch.dimension.flips``.
    1.35.0 Phase 2.5 item E11: heavy work runs as a job in a worker
           process (``jjcad.core.jobs``: ``Job``, ``Session.jobs``, the
           JSON-lines contract ``jjcad.job/1``). The commands ``jobs.list``
           and ``jobs.cancel``; the codes ``job.cancelled``, ``job.failed``,
           ``job.timed_out``, ``job.unknown`` and ``job.worker_crashed``.
           The STEP import is the first kind, ``import.step``; a STEP
           read whose worker crashed or ran past its time limit now
           carries ``job.worker_crashed`` or ``job.timed_out`` (each was
           ``import.step.failed``), its sentence unchanged.
    1.36.0 Phase 2.5 item E12: the add-on manifest. A third-party add-on
           (a folder in JJ CAD's ``plugins`` folder, or an installed
           package's entry point) carries ``addon.json``
           (``jjcad.core.addons``: id, version, an API range such as
           ``">=1.36, <2"``, type, entry, permissions each with its
           reason, bundled wheels, an SPDX ``license``, ``run_mode``
           ``in_process`` or ``external``, and its commands with their
           help records), read and checked before the add-on is
           imported; its source may import only ``jjcad.api``. Its id and
           version name it, and every saved feature records its owner
           (file schema 12). A feature whose type no loaded add-on
           provides opens as a ``MissingFeature`` placeholder that names
           the add-on it needs, is skipped by regeneration and is saved
           back as it was; a feature built on it waits
           (``Document.waiting``, ``Document.placeholders``). The codes
           ``plugin.manifest``, ``plugin.api_range``, ``plugin.license``,
           ``plugin.import.forbidden``, ``plugin.permission.undeclared``
           and ``plugin.command.unlisted``.
    1.37.0 Phase 2.5 item E25: the model checks itself.
           ``Sketch.check()`` and ``Document.check(built=True)`` return
           what is wrong inside, one plain sentence each (a reference that
           names nothing, an id past its counter or given twice, a number
           that is not finite, a constraint or a dimension with the wrong
           count of members, a body the rebuild did not make); the open
           refuses a design that is wrong inside with ``file.check``. No
           place or size in a sketch lies past 100 km (``REACH_MM``, 1e8
           mm) from its origin (decision 365): the solve refuses such a
           sketch (``SolveReport.reach``) and a command that would make one
           is refused before anything changes with ``sketch.reach``. With
           ``JJCAD_CHECKS=1`` the session checks the design after each
           commit, undo and redo, a finding refused as ``design.check``.
    1.38.0 Phase 2.5 item E13: recovery copies of unsaved work and the
           previous versions of saved files, both in JJ CAD's own folder
           (``jjcad.core.recovery``). The commands ``file.recover``,
           ``recovery.list``, ``recovery.open`` and ``recovery.delete``,
           the preference ``recovery_minutes``, ``Session.open_recovered``
           and the code ``recovery.gone``. Save and Save As answer with
           ``problem`` too: why the file's previous version could not be
           kept, or empty.
    1.39.0 Phase 2.5 item E19: an opened STEP model is a design. Its
           bodies are the design's base bodies
           (``Document.base_bodies``, grouped by the file that gave them
           in ``Document.base_groups``; ``Body.label`` and
           ``Body.healed``), saved with the design (file schema 13:
           ``base/<id>.brep`` and the history's ``base`` record), so
           ``file.save`` and ``file.save_as`` write it where they refused.
           ``Session.show_imported(source, bodies, unit)``. A design made
           by opening a STEP, DXF or SVG file takes the file's own unit
           when it states one JJ CAD offers, else the default unit for new
           designs (``jjcad.core.units.file_unit``). Deprecated, removed
           at API 2: ``view_only`` in ``file.open``'s result, the design
           summary and the state dump, ``Document.view_only`` (read
           only) and ``Session.can_save``, which answer false, false and
           true from here on, and the code ``file.view_only``, which
           stays in the catalogue and is no longer given.
           ``Body.brep``: a base body's BREP bytes as read, written
           again as they are by a save; leave it empty for a body built
           any other way (bytes that are not the shape's would be saved in
           its place).
           ``Document.deserialize(history, settings, base)``: a history
           that records base bodies needs ``base``, which gives each body
           from its record (``fileformat.load`` reads them from the
           file); without it such a history is refused.
    1.40.0 Phase 2.5 item E14: a sketch piece too large to count at each
           change (past ``jjcad.core.sketch.solve.COUNT_LIMIT``). The
           command ``sketch.count_freedoms`` counts its degrees of freedom
           on the person's ask, at once by the typed way and in a worker
           from the window (the job kind ``sketch.count``). A new
           constraint, a new dimension or Toggle Driving on such a piece is
           judged by the piece's own count, and the Fix constraint by the
           piece's solve with it alone (reference 9.3: only a conflict
           refuses it) (``jjcad.core.sketch.judgement``): at once by the
           typed way, in a worker from the window (the job kind
           ``sketch.judge``, a refusal's offered ``Fix`` that runs one of
           these commands included), the design held meanwhile:
           while ``Session.held`` holds a sentence, every other edit
           command and Undo and Redo is refused in it with the code
           ``command.held``. Such an add judged at once while a window is
           open logs a warning naming its command
           (``jjcad.core.sketch.editor.AT_ONCE_IN_THE_WINDOW``): in the
           window, add through its collectors (a registered constraint's
           tool, the Dimension tool, Toggle Driving's entry, a refusal's
           offered ``Fix``).
    1.41.0 Phase 2.5 item E8d: ``overwrites(name, writes)``: a command
           that writes the file it is given is refused when that file is
           the open design's own (``command.params.invalid``, on every
           way in and whatever the start options; decision 643 (c)),
           where before it wrote over the design with no question.
           ``writes`` names what it writes ("drawing") in the refusal.
           ``file.save_as`` alone still writes there. The code
           ``session.registry``: ``Session.open`` and
           ``Session.open_recovered`` on a session whose registry is not
           the one design files are read with. ``document.units``
           answers with ``problem`` too, and ``problem`` there and in
           ``app.preferences.set`` says so when the run does not write
           ``preferences.json`` (the MCP server's, whose preferences
           hold for its own run).

Semantic versioning applies to ``API_VERSION``. Anything removed is first
deprecated for one major version.
"""

from __future__ import annotations

from collections.abc import Callable
from types import MappingProxyType
from typing import Any

from jjcad.core.commands import (
    AddFeature,
    AddFeatures,
    Command,
    DeleteParameter,
    Group,
    RemoveFeature,
    RenameParameter,
    SetFeatureParams,
    SetModelParameterExpression,
    SetParameter,
    SetDocumentUnit,
    SetParameterExpression,
    SetSuppressed,
    UndoStack,
)
from jjcad.core.expressions import FUNCTIONS as EXPRESSION_FUNCTIONS
from jjcad.core.expressions import ExpressionError, Quantity, unit_kind
from jjcad.core.expressions import evaluate as evaluate_expression
from jjcad.core.parameters import OWN_UNITS, ModelParameter, ParameterTable
from jjcad.core.document import Body, Document, Feature, MissingFeature, RegenContext, RegenError
from jjcad.core.errors import CATALOGUE as _CATALOGUE
from jjcad.core.errors import CommandError, Fix, carry, coded, error_of, plain_words
from jjcad.core.sketch.check import REACH_MM
from jjcad.core.execute import Changed, CommandRefused, ExecuteContext, Result
from jjcad.core.handles import Handle, Resolution, resolve
from jjcad.core.permission import overwrites
from jjcad.core.journal import JOURNAL_SCHEMA, Journal, JournalError, Replayed, net_changed, replay
from jjcad.core.journal import read as read_journal
from jjcad.core.preferences import Preferences
from jjcad.core.registry import (
    HELP_PAGE,
    KINDS,
    MARKING_MENU_DIRECTIONS,
    MARKING_MENU_LIST,
    NEEDS,
    PERMISSIONS,
    RECORD_FIELDS,
    REGISTRY_SCHEMA,
    SLOTS,
    CanvasOverlaySpec,
    CloseCheckSpec,
    CommandAliasSpec,
    CommandDialogSpec,
    CommandSpec,
    FileOpenerSpec,
    MarkingMenuItemSpec,
    PaletteOptionSpec,
    PanelItemSpec,
    PanelSpec,
    RegionSpec,
    Registry,
    SketchConstraintSpec,
    SketchDimensionSpec,
    SketchEntitySpec,
    SnapSpec,
    ToolSubtypeSpec,
    SketchToolSpec,
    ToolbarTabSpec,
    ViewDecorationSpec,
    WorkspaceSpec,
)
from jjcad.core.schema import check_schema
from jjcad.core.schema import validate as validate_params
from jjcad.core.session import Session, Transaction
from jjcad.core.values import angle_deg, length_mm, linked_length
from jjcad.core.state import STATE_SCHEMA
from jjcad.core.state import diff as state_diff
from jjcad.core.state import state_dump as _core_state_dump
from jjcad.core.units import Unit, format_length, from_mm, parse_length, to_mm
from jjcad.kernel import shapes
from jjcad.kernel.shapes import OpResult
from jjcad.kernel.validate import InvalidGeometryError, validate

API_VERSION = "1.41.0"
ERROR_CODES = MappingProxyType(_CATALOGUE)  # read-only: an add-on reads the catalogue and cannot add to it
API_MAJOR = 1


def registry_json(registry: Registry) -> dict[str, Any]:
    """The registry as one JSON-ready dict (API 1.18): every command's typed record, sorted by id, and the catalogue
    of error codes; ``api`` is this API's version. ``Registry.dumps`` turns it into the text ``python -m jjcad
    --export-registry`` writes."""
    return registry.to_json(API_VERSION)


def command_record(kind: str, permission: str, *needs: str, **more: Any) -> dict[str, Any]:
    """One row of a ``describe_commands`` table (API 1.18): ``command_record("operation", "edit", "design", "sketch")``
    is ``{"kind": "operation", "permission": "edit", "needs": ("design", "sketch")}``; any other field of the record
    (``params``, ``result``, ``version``, a flag) goes in by keyword."""
    return {"kind": kind, "permission": permission, "needs": needs, **more}


def help_table(table: dict[str, tuple[Any, ...]]) -> dict[str, dict[str, Any]]:
    """``describe_commands`` rows of help records (API 1.33, decision 238) from a compact table: ``{command id:
    (one_liner, when_to_use, fusion_equivalent, synonyms[, media])}``, ``fusion_equivalent`` empty for a JJ CAD
    addition, ``synonyms`` a tuple of short words."""
    rows: dict[str, dict[str, Any]] = {}
    for command_id, (one_liner, when_to_use, fusion_equivalent, synonyms, *media) in table.items():
        help_row = {"one_liner": one_liner, "when_to_use": when_to_use, "fusion_equivalent": fusion_equivalent, "synonyms": tuple(synonyms)}
        rows[command_id] = {"help": {**help_row, "media": media[0] if media else ""}}
    return rows


def state_dump(session: Session, model: bool = False) -> dict[str, Any]:
    """The session's state as one versioned JSON-ready dict (API 1.11; the schema is ``STATE_SCHEMA``, its table
    ``jjcad/core/state.py``'s docstring); ``app.api`` is this API's version. With ``model`` (API 1.21) it also holds
    the ``model`` part: the built bodies by id with their measures."""
    return _core_state_dump(session, API_VERSION, model)


__all__ = [
    "API_VERSION",
    "API_MAJOR",
    "REACH_MM",
    "state_dump",
    "state_diff",
    "STATE_SCHEMA",
    "JOURNAL_SCHEMA",
    "Journal",
    "JournalError",
    "Replayed",
    "net_changed",
    "replay",
    "read_journal",
    "registry_json",
    "command_record",
    "help_table",
    "HELP_PAGE",
    "REGISTRY_SCHEMA",
    "PERMISSIONS",
    "KINDS",
    "NEEDS",
    "check_schema",
    "validate_params",
    "Plugin",
    "PluginContext",
    "Feature",
    "MissingFeature",
    "RegenContext",
    "RegenError",
    "CommandError",
    "CommandRefused",
    "overwrites",
    "Result",
    "Changed",
    "ExecuteContext",
    "Transaction",
    "Group",
    "length_mm",
    "angle_deg",
    "linked_length",
    "Fix",
    "ERROR_CODES",
    "error_of",
    "coded",
    "carry",
    "plain_words",
    "Handle",
    "Resolution",
    "resolve",
    "Document",
    "Body",
    "Command",
    "UndoStack",
    "AddFeature",
    "AddFeatures",
    "RemoveFeature",
    "SetParameter",
    "SetParameterExpression",
    "SetModelParameterExpression",
    "RenameParameter",
    "DeleteParameter",
    "ModelParameter",
    "OWN_UNITS",
    "ParameterTable",
    "ExpressionError",
    "Quantity",
    "unit_kind",
    "EXPRESSION_FUNCTIONS",
    "evaluate_expression",
    "SetFeatureParams",
    "SetSuppressed",
    "SetDocumentUnit",
    "Session",
    "CommandSpec",
    "WorkspaceSpec",
    "ToolbarTabSpec",
    "PanelSpec",
    "PanelItemSpec",
    "RegionSpec",
    "CommandDialogSpec",
    "CommandAliasSpec",
    "CloseCheckSpec",
    "FileOpenerSpec",
    "MarkingMenuItemSpec",
    "MARKING_MENU_DIRECTIONS",
    "MARKING_MENU_LIST",
    "SketchToolSpec",
    "SketchConstraintSpec",
    "SketchDimensionSpec",
    "SketchEntitySpec",
    "SnapSpec",
    "ToolSubtypeSpec",
    "PaletteOptionSpec",
    "CanvasOverlaySpec",
    "Preferences",
    "ViewDecorationSpec",
    "SLOTS",
    "OpResult",
    "shapes",
    "validate",
    "InvalidGeometryError",
    "Unit",
    "to_mm",
    "from_mm",
    "format_length",
    "parse_length",
]


class PluginContext:
    """Handed to ``Plugin.activate``; records ownership of every registration."""

    def __init__(self, registry: Registry, plugin_name: str) -> None:
        self._registry = registry
        self.plugin_name = plugin_name

    def register_feature(self, feature_cls: type[Feature]) -> None:
        self._registry.register_feature(feature_cls, owner=self.plugin_name)

    def register_command(
        self,
        command_id: str,
        label: str,
        callback: Callable[..., Any],
        category: str = "General",
        icon: str = "",
        tooltip: str = "",
        shortcut: str = "",
        checked: Callable[..., bool] | None = None,
        enabled: Callable[..., Any] | None = None,
        hidden: bool = False,
        repeatable: bool = True,
        dynamic_label: Callable[..., str] | None = None,
        within_command: bool = False,
        **record: Any,
    ) -> None:
        """``shortcut`` is Qt key sequence text ("Ctrl+S", "F6"); the host
        binds it window-wide. ``checked(session) -> bool`` marks a toggle
        command's menu entry with a check (API 1.4).

        API 1.5: ``enabled(session)`` returns True when the command applies
        right now, or False or a plain-English reason when it does not; the
        marking menu greys it, the search lists it grey, and a key press
        shows the reason in the status bar. ``hidden`` keeps a command that
        only lends its label and icon to a menu button out of the command
        search. ``repeatable=False`` keeps a command (Undo, Redo) out of
        Repeat Last. ``dynamic_label(session) -> str`` replaces ``label``
        where the text depends on state ("Unisolate").

        API 1.10: ``within_command=True`` marks a command that acts inside
        the running command rather than starting one (the sketch's Enter):
        a message shown until the next command starts stays through it.

        API 1.18: the typed record as keywords, any of ``params``,
        ``result``, ``version``, ``permission``, ``kind``, ``needs``,
        ``read_only``, ``destructive``, ``idempotent`` and ``execute``
        (``CommandSpec``), and from API 1.24 ``at_risk`` and ``confirm``, from API 1.26 ``collects``; or one table for
        the whole plugin through ``describe_commands``."""
        unknown = [name for name in record if name not in RECORD_FIELDS]
        if unknown:  # before anything is registered, as a wrong keyword was refused before API 1.18
            raise TypeError(f"register_command({command_id!r}): {', '.join(unknown)} is not part of a command's record ({', '.join(RECORD_FIELDS)})")
        self._registry.register_command(
            CommandSpec(
                command_id, label, callback, category, owner=self.plugin_name,
                icon=icon, tooltip=tooltip, shortcut=shortcut, checked=checked,
                enabled=enabled, hidden=hidden, repeatable=repeatable, dynamic_label=dynamic_label,
                within_command=within_command,
            )
        )
        if record:
            self._registry.describe_command(command_id, self.plugin_name, **record)

    def describe_commands(self, table: dict[str, dict[str, Any]]) -> None:
        """Give this plugin's registered commands their typed records from one table (API 1.18):
        ``{command id: {"permission": "edit", "kind": "operation", "needs": ("design", "sketch"), ...}}``. A row
        for a command this plugin has not registered is an error, so a table never outlives its command."""
        for command_id, record in table.items():
            self._registry.describe_command(command_id, self.plugin_name, **record)

    def register_engine(self, kind: str, name: str, factory: Callable[[], Any]) -> None:
        """A named engine of a kind (API 1.18): ``factory()`` makes one; ``Registry.engine(kind)`` gives the first
        registered of the kind, ``Registry.engine(kind, name)`` a named one. The sketch solver is
        ``sketch_solver`` / ``planegcs``."""
        self._registry.register_engine(kind, name, factory, owner=self.plugin_name)

    # -- UI contributions (API 1.1) ----------------------------------------
    def register_workspace(self, workspace_id: str, label: str, enabled: bool = True, order: int = 0) -> None:
        self._registry.register_workspace(WorkspaceSpec(workspace_id, label, self.plugin_name, enabled, order))

    def register_toolbar_tab(
        self, tab_id: str, label: str, workspace: str, order: int = 0, context: str = "", finish_command: str = ""
    ) -> None:
        """A toolbar tab. With ``context`` (API 1.6) the tab is contextual:
        shown alone while ``Session.mode`` equals it, with ``finish_command``
        as a button in the accent colour at its right end (Finish Sketch)."""
        self._registry.register_toolbar_tab(
            ToolbarTabSpec(tab_id, label, workspace, self.plugin_name, order, context, finish_command)
        )

    def register_panel(self, panel_id: str, label: str, tab: str, order: int = 0) -> None:
        self._registry.register_panel(PanelSpec(panel_id, label, tab, self.plugin_name, order))

    def add_to_panel(
        self,
        panel_id: str,
        command_id: str,
        order: int = 0,
        dropdown: tuple[str, ...] | list[str] = (),
        menu_only: bool = False,
        on_row: bool = True,
        group_label: str = "",
        separator_before: bool = False,
        lit: Callable[..., bool] | None = None,
    ) -> None:
        """Place a command button in a panel. ``dropdown`` lists commands
        offered in a menu under an arrow beside the button (API 1.3). With
        ``menu_only`` the button only opens that menu and ``command_id``
        lends its label and icon (API 1.4).

        API 1.14: a toolbar tab's panel shows its name with a down arrow
        that opens a drop-down of every item of the panel, in ``order``, so
        the row carries only the icons worth a place: ``on_row=False`` lists
        an item in that drop-down alone. There an item with ``dropdown`` is
        a submenu of those commands, named ``group_label`` ("Rectangle"; the
        command's label without one), and its row button carries no arrow;
        ``separator_before`` draws a line above the item. ``lit(session) ->
        bool`` draws the item's row icon lit while it returns True, read
        again whenever a tool starts or ends (Fusion's Select, lit while no
        tool runs); without it an icon is lit while its own sketch tool
        runs."""
        self._registry.add_panel_item(
            PanelItemSpec(
                panel_id, command_id, self.plugin_name, order, tuple(dropdown), menu_only,
                on_row, group_label, separator_before, lit,
            )
        )

    def register_region(
        self, region_id: str, slot: str, factory: Callable[..., Any], label: str = "", order: int = 0
    ) -> None:
        """Add a UI region. ``slot`` is one of ``SLOTS``; ``factory(session, parent)`` returns a widget."""
        self._registry.register_region(RegionSpec(region_id, slot, factory, label, self.plugin_name, order))

    def register_command_dialog(self, command_id: str, factory: Callable[..., Any]) -> None:
        """Attach a right-docked dialog to a command. ``factory(session, parent)`` returns a widget.

        A dialog taller than the Command panel scrolls there. Its OK and
        Cancel go in a child widget named by the attribute ``button_row``
        (API 1.9): the panel shows that row under the scrolling part, so it
        is always in view, and gives the panel the dialog's whole height when
        it opens, as far as the screen allows."""
        self._registry.register_command_dialog(CommandDialogSpec(command_id, factory, self.plugin_name))

    def register_close_check(self, callback: Callable[..., bool]) -> None:
        """Ask ``callback(session)`` before the main window closes; return
        False to keep it open (the unsaved-changes prompt; API 1.4)."""
        self._registry.register_close_check(CloseCheckSpec(callback, self.plugin_name))

    def register_file_opener(self, opener_id: str, label: str, patterns: tuple[str, ...] | list[str], callback: Callable[..., Any]) -> None:
        """A file type File > Open also takes (API 1.11): ``patterns`` are globs such as ``"*.dxf"`` (matched
        case-insensitively), listed in the Open dialog under ``label``; ``callback(session, path)`` opens the file,
        after Open has asked about unsaved changes."""
        self._registry.register_file_opener(FileOpenerSpec(opener_id, label, tuple(patterns), callback, self.plugin_name))

    def register_marking_menu_item(self, direction: str, command_id: str, context: str = "", when: Callable[..., bool] | None = None) -> None:
        """Put a command in one wedge of the right-click marking menu (API
        1.5). ``direction`` is a compass point from ``MARKING_MENU_DIRECTIONS``
        ("n", "ne", "e", "se", "s", "sw", "w", "nw"), or ``"list"`` for the
        context list under the ring (API 1.6); the command's ``enabled``
        callback greys the entry when it does not apply. With ``context``
        (API 1.6: "sketch", "sketch_command") the entry applies only while
        that context is active and overrides the default wedge. ``when(session)
        -> bool`` (API 1.7) leaves a list entry out while it returns False."""
        self._registry.register_marking_menu_item(MarkingMenuItemSpec(direction, command_id, self.plugin_name, context, when))

    def register_sketch_constraint(self, type_name: str, spec: Any, command_id: str) -> None:
        """Register a constraint tool's rules (API 1.7): ``spec`` is a
        ``jjcad.api.sketch.ConstraintSpec`` (the kinds accepted at each
        pick, validation, the move made before the solve, the badge
        pictogram); ``command_id`` is the command that starts the tool, bound
        to its interaction with ``register_sketch_tool``."""
        self._registry.register_sketch_constraint(SketchConstraintSpec(type_name, spec, command_id, self.plugin_name))

    def register_sketch_dimension(self, type_name: str, spec: Any) -> None:
        """Register a dimension type (API 1.8): ``spec`` is a
        ``jjcad.api.sketch.DimensionSpec`` (``layout(sketch, dimension,
        project)`` gives the drawing in canvas pixels, ``anchor(sketch,
        dimension)`` the sketch point the text offset hangs from, ``unit``
        is ``"mm"`` or ``"deg"``). The overlay painter and the Dimension
        tool look a dimension's type up here."""
        self._registry.register_sketch_dimension(SketchDimensionSpec(type_name, spec, self.plugin_name))

    def register_sketch_entity(self, type_name: str, spec: Any) -> None:
        """Register a sketch entity type (API 1.9): ``spec`` is a
        ``jjcad.api.sketch.EntitySpec`` whose ``type`` is ``type_name``. The
        sketch model, the solver, picking, box selection, dragging, messages
        and the sketch's OCCT edges look the type up through it; a file
        holding a type nobody registered is refused in plain English."""
        self._registry.register_sketch_entity(SketchEntitySpec(type_name, spec, self.plugin_name))

    def register_snap(self, snap_id: str, finder: Callable[..., Any], group: str = "object", order: int = 100) -> None:
        """Register a snap finder (API 1.9): ``finder(context, query)``
        returns the ``Snap`` candidates (or one, or None) for a cursor
        position, ``context`` being the sketch's per-commit tables
        (``SnapContext``) and ``query`` the cursor in sketch millimetres with
        the scale, Ctrl and Shift and what the tool knows (``SnapQuery``).
        ``group`` is "object", "tracking" or "grid": an object snap wins
        over tracking, tracking over the grid; ``order`` sorts the group.
        A finder registered under a built-in's ID replaces it while its
        plugin is loaded, whichever of the two loads first; two add-ons
        under one ID are refused."""
        from jjcad.core.sketch.snaps import GROUPS, SnapFinder

        if group not in GROUPS:
            raise ValueError(f"A snap group is one of {', '.join(GROUPS)}, not {group!r}")
        self._registry.register_snap(SnapSpec(snap_id, SnapFinder(snap_id, finder, group, order), self.plugin_name))

    def register_tool_subtype(self, group: str, tool_id: str, label: str, order: int = 0) -> None:
        """Put a sketch tool (``register_sketch_tool``) in a sub-type group
        (API 1.9): while any tool of ``group`` runs, the Sketch Palette's
        Feature Options list the group's tools by ``label`` in ``order`` and
        choosing one starts it in place of the running one (the picks so far
        are dropped; departure 15)."""
        if not group or not tool_id:
            raise ValueError("A tool sub-type needs a group and a tool ID")
        self._registry.register_tool_subtype(ToolSubtypeSpec(tool_id, group, label, self.plugin_name, order))

    def register_command_alias(self, alias: str, command_id: str) -> None:
        """A command line alias (API 1.9): typing ``alias`` (letters, then
        letters or digits; any case) in the command line runs ``command_id``
        as its button would."""
        if not alias or not alias[0].isalpha() or not alias.replace("_", "").isalnum():
            raise ValueError(f"A command alias is a word such as L or REC, not {alias!r}")
        self._registry.register_command_alias(CommandAliasSpec(alias, command_id, self.plugin_name))

    def register_palette_option(self, option_id: str, label: str, getter: Callable[..., bool], setter: Callable[..., Any], order: int = 0, tooltip: str = "") -> None:
        """A check box in the Sketch Palette (API 1.7): ``getter(session) ->
        bool`` gives its state, ``setter(session, value)`` applies a click;
        drawn in ``order`` while a sketch is open. A sketch option is kept in
        ``Session.active_sketch.option(key)`` / ``set_option(key, value)`` and
        saved with the sketch."""
        self._registry.register_palette_option(PaletteOptionSpec(option_id, label, getter, setter, self.plugin_name, order, tooltip))

    def register_sketch_tool(self, tool_id: str, command_id: str, handler_factory: Callable[..., Any], repeats: bool = True) -> None:
        """Bind an interaction handler to a command (API 1.6). When the
        command runs in sketch mode the host installs
        ``handler_factory(session, editor)`` on the canvas; the handler gets
        ``press``, ``move``, ``release``, ``double_click``, ``escape`` and
        ``enter`` calls (see ``jjcad.ui.viewer.ViewerWidget.set_interaction``).
        ``repeats`` keeps the tool active for the next entity until Esc or
        Enter (the create-tool rule); a one-shot tool ends after one entity."""
        self._registry.register_sketch_tool(SketchToolSpec(tool_id, command_id, handler_factory, repeats, self.plugin_name))

    def register_canvas_overlay(self, overlay_id: str, painter_factory: Callable[..., Any], order: int = 0) -> None:
        """Paint screen-space graphics over the canvas (API 1.6): the host
        calls ``painter_factory(session, canvas)`` once and then
        ``paint(qpainter)`` on the result whenever the canvas paints a frame
        (logical pixels of the canvas); ``teardown()`` is optional."""
        self._registry.register_canvas_overlay(CanvasOverlaySpec(overlay_id, painter_factory, self.plugin_name, order))

    def register_view_decoration(self, decoration_id: str, factory: Callable[..., Any], order: int = 0) -> None:
        """Draw something inside the 3D view (API 1.2). ``factory(session, scene)``
        is called when the canvas starts its scene and receives the viewer's
        ``Scene``; it returns an object that may offer ``teardown()``, which
        drops every OCCT object it holds: the scene's own die at the end of its
        release, under its GL context, and one kept alive past that would die
        later under another window's (fault session R1, S125)."""
        self._registry.register_view_decoration(
            ViewDecorationSpec(decoration_id, factory, self.plugin_name, order)
        )


class Plugin:
    """Base class for plugins. Override ``activate``; ``deactivate`` is optional."""

    name: str = ""
    version: str = "0.0.0"
    api_major: int = API_MAJOR  # the API major version the plugin was written for

    def activate(self, ctx: PluginContext) -> None:
        raise NotImplementedError

    def deactivate(self, ctx: PluginContext) -> None:  # noqa: B027 - optional hook
        pass
