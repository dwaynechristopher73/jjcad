# Command help: the Learn-more page

**Who this is for:** Dwayne, at the app: the page a tooltip's Learn more link opens; future sessions, for what each command's help record says.
**Read this when:** a tooltip's second stage sent you here, or you write or change a command's help record.

Back to [INDEX.md](INDEX.md). One entry per registered command, written by `python tools/kb_gen.py` from the commands' help records (Phase 2.5 item E17, decision 238): its one-liner (the tooltip's first stage and the status bar), its key, when to use it (the tooltip's second stage), Fusion's command it matches and the other words it is searched by. Each entry has an anchor, `cmd-` and the command's id with dots and underscores as hyphens (`jjcad.core.registry.help_anchor`), which the record's `kb_link` names. Every command listed is **BUILT**; a record is written in the plugin that registers the command (`jjcad/plugins/<plugin>/help.py`) and checked by `Registry.help_problems()`, which the gate holds every built-in command to (`tests/unit/test_help_records.py`). Do not edit the entries by hand: change the record and run the generator.

<!-- kb:generated start:command-help -->
<a id="cmd-app-preferences"></a>

### Preferences (`app.preferences`)

Opens Preferences: the settings JJ CAD keeps between starts.

Use it to set how JJ CAD behaves for every design, such as the unit a new design starts in, the tooltips and how often a recovery copy of unsaved work is written. Apply keeps the dialog open; OK keeps the settings and closes it.

- In Fusion: Preferences.
- Also found as: settings, options.

<a id="cmd-app-preferences-set"></a>

### Set Preferences (`app.preferences.set`)

Sets one or more of JJ CAD's preferences by name.

Use it from a script or an AI assistant to change a preference without the dialog. Each value is checked and kept for the next start.

- In Fusion: Preferences.
- Also found as: settings, options.

<a id="cmd-app-profile-menu"></a>

### Profile (`app.profile_menu`)

Opens the profile menu, which holds Preferences.

Use it to reach Preferences. JJ CAD has no account, so the menu holds no account entries.

- In Fusion: Profile menu.
- Also found as: account, user.

<a id="cmd-document-units"></a>

### Change Active Units (`document.units`)

Changes the unit every length in this design is shown and typed in.

Use it when a design is drawn in inches but shown in millimetres, or the other way round. Lengths are stored in millimetres, so nothing moves; only the numbers shown change.

- In Fusion: Change Active Units.
- Also found as: units, inches, millimetres.

<a id="cmd-edit-delete"></a>

### Delete (`edit.delete`)

Deletes the selection. Key: Del.

Use it to remove sketch geometry, constraints or dimensions you have selected. Undo brings them back.

- In Fusion: Delete.
- Also found as: remove, erase.

<a id="cmd-edit-redo"></a>

### Redo (`edit.redo`)

Does again the step Undo last took back. Key: Ctrl+Y.

Use it when you undid one step too many. Any new change clears what Redo could bring back.

- In Fusion: Redo.
- Also found as: redo.

<a id="cmd-edit-repeat"></a>

### Repeat Last (`edit.repeat`)

Runs the last command again.

Use it to repeat a tool you have just used without finding it in the toolbar again. Undo, Redo and Repeat Last itself are never repeated.

- In Fusion: Repeat.
- Also found as: again, repeat last.

<a id="cmd-edit-undo"></a>

### Undo (`edit.undo`)

Takes back the last step. Key: Ctrl+Z.

Use it to step back after a change you did not mean. Each command is one step, however many entities it changed.

- In Fusion: Undo.
- Also found as: back, revert.

<a id="cmd-feature-delete"></a>

### Delete Feature (`feature.delete`)

Deletes a feature from the timeline and rebuilds the design without it.

Use it when a step of the design is no longer wanted. Undo brings it back.

- In Fusion: Delete.
- Also found as: remove feature, erase.

<a id="cmd-feature-suppress"></a>

### Suppress Feature (`feature.suppress`)

Suppresses a feature, or brings a suppressed one back, without deleting it.

Use it to see the design without a step while keeping the step to bring back later. A suppressed feature stays in the timeline.

- In Fusion: Suppress Features.
- Also found as: unsuppress, disable feature.

<a id="cmd-file-new"></a>

### New (`file.new`)

Starts a new, empty design. Key: Ctrl+N.

Use it to begin a new part. With unsaved changes in the open design, JJ CAD asks first whether to save them.

- In Fusion: New Design.
- Also found as: new file, create.

<a id="cmd-file-open"></a>

### Open (`file.open`)

Opens a design, a STEP model, or a DXF or SVG drawing as a sketch. Key: Ctrl+O.

Use it to go on with a saved design or to bring in a model from another program. With unsaved changes in the open design, JJ CAD asks first whether to save them.

- In Fusion: Open.
- Also found as: load, import.

<a id="cmd-file-recover"></a>

### Recover Documents (`file.recover`)

Lists the recovery copies of designs whose last changes were not saved.

Use it after JJ CAD or the PC stopped with unsaved work: Open brings a copy back and Save makes it the design; Delete takes one away for good. A copy is kept until you do one or the other.

- In Fusion: Recover Documents.
- Also found as: recovery, autosave, backup, crash, restore.

<a id="cmd-file-save"></a>

### Save (`file.save`)

Saves the design to its file, or asks for a file the first time. Key: Ctrl+S.

Use it often while you work. Ctrl+S saves from anywhere in the window.

- In Fusion: Save.
- Also found as: store, write.

<a id="cmd-file-save-as"></a>

### Save As (`file.save_as`)

Saves the design to a new file, which it then works on. Key: Ctrl+Shift+S.

Use it to keep a copy under another name or in another folder. The design goes on in the new file.

- In Fusion: Save As.
- Also found as: save copy, rename file.

<a id="cmd-help-search"></a>

### Command search (`help.search`)

Opens the command search: type part of a command's name and press Enter to run it. Key: S.

Use it when you know what you want but not where its button is. A command that does not apply right now is listed grey.

- In Fusion: Toolbox search (S).
- Also found as: find command, search.

<a id="cmd-help-shortcuts"></a>

### Keyboard shortcuts (`help.shortcuts`)

Lists every keyboard shortcut. Key: Ctrl+/.

Use it to learn the keys for the tools you use most. The list shows each key beside its command.

- In Fusion: Keyboard Shortcuts.
- Also found as: keys, hotkeys.

<a id="cmd-history-diff"></a>

### Changes Between Steps (`history.diff`)

Lists what changed in the design between two steps of its record of commands.

Use it from a script or an AI assistant to see what a run of commands did. It names the entities added, removed and changed.

- In Fusion: none (a JJ CAD addition).
- Also found as: changes, difference.

<a id="cmd-history-list"></a>

### Record of Commands (`history.list`)

Lists the design's record of commands, each step with its values and what it changed.

Use it from a script or an AI assistant to read back what was done. Each line names its command, its values and the step it made.

- In Fusion: none (a JJ CAD addition).
- Also found as: journal, history, log.

<a id="cmd-jobs-cancel"></a>

### Cancel Job (`jobs.cancel`)

Stops a running job, such as the read of a STEP file; nothing it was making is kept.

Use it from a script or an AI assistant to stop long work. In the window, the Cancel button beside the progress in the status bar does the same.

- In Fusion: none (a JJ CAD addition).
- Also found as: stop, abort.

<a id="cmd-jobs-list"></a>

### Running Jobs (`jobs.list`)

Lists the jobs running in the background, each with its progress, and the last that ended.

Use it from a script or an AI assistant to see how far long work has got. In the window, the status bar shows the same progress.

- In Fusion: none (a JJ CAD addition).
- Also found as: progress, background, tasks.

<a id="cmd-parameters-change"></a>

### Change Parameters (`parameters.change`)

Opens the parameters table: add, rename and edit user and model parameters.

Use it to drive several sizes from one named value. A dimension's value box takes a parameter's name or an expression of it.

- In Fusion: Change Parameters.
- Also found as: parameters, variables, expressions.

<a id="cmd-parameters-delete"></a>

### Delete Parameter (`parameters.delete`)

Deletes a user parameter that nothing in the design refers to.

Use it to tidy the parameters table. A parameter that something in the design still uses is refused.

- In Fusion: Change Parameters.
- Also found as: remove parameter.

<a id="cmd-parameters-rename"></a>

### Rename Parameter (`parameters.rename`)

Renames a parameter and every expression that refers to it.

Use it when a parameter's name no longer says what it holds. Every expression that names it is rewritten to the new name in the same step.

- In Fusion: Change Parameters.
- Also found as: parameter name.

<a id="cmd-parameters-set"></a>

### Set Parameter (`parameters.set`)

Gives a parameter a new expression and rebuilds the design from it.

Use it to change a size held as a parameter. Every dimension and parameter that refers to it follows.

- In Fusion: Change Parameters.
- Also found as: parameter value, expression.

<a id="cmd-query-diff"></a>

### Compare Snapshots (`query.diff`)

Compares two snapshots of the design and lists the keys that differ.

Use it after a command to check exactly what it changed. Take a snapshot before and after, then compare the two.

- In Fusion: none (a JJ CAD addition).
- Also found as: compare, difference.

<a id="cmd-query-measure"></a>

### Measure (`query.measure`)

Measures a body or a face: its volume, area and centre, in millimetres.

Use it to check a part's size or mass properties. The values are the kernel's own, exact to the model.

- In Fusion: Measure.
- Also found as: volume, area, inspect.

<a id="cmd-query-snapshot"></a>

### State Snapshot (`query.snapshot`)

Takes a snapshot of the whole design's state as data.

Use it from a script or an AI assistant to read the design in one call. Two snapshots compared show what changed between them.

- In Fusion: none (a JJ CAD addition).
- Also found as: state, dump.

<a id="cmd-query-summary"></a>

### Design Summary (`query.summary`)

Summarises the design: its features, bodies, sketches and units.

Use it first from a script or an AI assistant to see what the design holds. It is short; take a snapshot for every detail.

- In Fusion: none (a JJ CAD addition).
- Also found as: inspect design, overview.

<a id="cmd-recovery-delete"></a>

### Delete Recovery Copy (`recovery.delete`)

Deletes a recovery copy for good.

Use it through Recover Documents' Delete, which asks first. The changes in the copy are gone with it.

- In Fusion: Recover Documents.
- Also found as: recovery, discard.

<a id="cmd-recovery-list"></a>

### List Recovery Copies (`recovery.list`)

Lists the recovery copies JJ CAD keeps, as data.

Use it from a script or an AI assistant to see which designs have unsaved work that can be brought back. A copy a running JJ CAD is still writing is not listed.

- In Fusion: Recover Documents.
- Also found as: recovery, autosave.

<a id="cmd-recovery-open"></a>

### Open Recovery Copy (`recovery.open`)

Opens a recovery copy as the open design, unsaved.

Use it through Recover Documents' Open. The copy is kept until the design is saved.

- In Fusion: Recover Documents.
- Also found as: recovery, restore.

<a id="cmd-select-clear"></a>

### Clear selection (`select.clear`)

Clears the selection. Key: Esc.

Use it to start a new selection from nothing. A navigation mode, and then an open command's dialog, are cleared first.

- In Fusion: none (a JJ CAD addition).
- Also found as: deselect, escape, select none.

<a id="cmd-select-select"></a>

### Select (`select.select`)

Selection is always on: click an object, and Ctrl-click or Shift-click for more.

Use it to end a running tool and go back to picking. Drag a box on the canvas to select several objects at once.

- In Fusion: Select.
- Also found as: pick, choose.

<a id="cmd-select-window"></a>

### Window Selection (`select.window`)

Drag a box: left to right selects what lies whole inside it, right to left what it touches.

Use it to select many objects in one go. The direction of the drag decides whether touching the box is enough.

- In Fusion: Window Selection.
- Also found as: box select, crossing, rubber band.

<a id="cmd-sketch-accept"></a>

### Accept (`sketch.accept`)

Takes the value typed in the open box, or ends the chain in progress. Key: Return.

Press Enter in a value box to keep what you typed. With no box open, Enter ends a running tool's chain.

- In Fusion: none (a JJ CAD addition).
- Also found as: enter, return, confirm.

<a id="cmd-sketch-arc"></a>

### 3-Point Arc (`sketch.arc`)

Draws an arc from its two ends and a point on it.

Use it when you know where an arc starts and ends. The third click sets how far it bulges.

- In Fusion: 3-Point Arc.
- Also found as: arc, curve.

<a id="cmd-sketch-arc-center"></a>

### Center Point Arc (`sketch.arc.center`)

Draws an arc from its centre and first end; the sweep follows the cursor.

Use it when you know an arc's centre and radius. Move the cursor either way round to set the sweep, then click.

- In Fusion: Center Point Arc.
- Also found as: arc, radius.

<a id="cmd-sketch-arc-tangent"></a>

### Tangent Arc (`sketch.arc.tangent`)

Draws an arc that leaves the end of a line or an arc along it.

Use it for a smooth turn at the end of a curve. Click the end to leave from, then where the arc ends.

- In Fusion: Tangent Arc.
- Also found as: arc, smooth turn.

<a id="cmd-sketch-break"></a>

### Break (`sketch.break`)

Splits a curve where other curves cross it.

Use it when one piece of a curve needs its own constraint or linetype. Shift-click to add more curves to break.

- In Fusion: Break.
- Also found as: split, divide.

<a id="cmd-sketch-cancel-tool"></a>

### Cancel (`sketch.cancel_tool`)

Stops the running tool and drops the entity in progress.

Use it to back out of a tool without drawing what you started. What the tool already finished stays.

- In Fusion: none (a JJ CAD addition).
- Also found as: escape, stop tool.

<a id="cmd-sketch-circle"></a>

### Center Diameter Circle (`sketch.circle`)

Draws a circle from its centre and a point on it. Key: C.

Use it for holes and round bosses. Type the diameter in its box or click a point on the circle.

- In Fusion: Center Diameter Circle.
- Also found as: circle, hole, round.

<a id="cmd-sketch-circle-2point"></a>

### 2-Point Circle (`sketch.circle.2point`)

Draws a circle from the two ends of a diameter.

Use it when you know two points straight across a circle. The circle's centre is midway between them.

- In Fusion: 2-Point Circle.
- Also found as: circle, diameter.

<a id="cmd-sketch-circle-2tangent"></a>

### 2-Tangent Circle (`sketch.circle.2tangent`)

Draws a circle touching two lines: pick both, then a point or a radius.

Use it to round between two lines with a whole circle. The circle is tangent to both lines.

- In Fusion: 2-Tangent Circle.
- Also found as: circle, tangent.

<a id="cmd-sketch-circle-3point"></a>

### 3-Point Circle (`sketch.circle.3point`)

Draws a circle through three points.

Use it when a circle must pass through three known places. The three points may lie on other geometry.

- In Fusion: 3-Point Circle.
- Also found as: circle, circumcircle.

<a id="cmd-sketch-circle-3tangent"></a>

### 3-Tangent Circle (`sketch.circle.3tangent`)

Draws the circle touching three lines, the one nearest the picks.

Use it to fit a circle inside a triangle of lines. Pick the three lines near where the circle should touch them.

- In Fusion: 3-Tangent Circle.
- Also found as: circle, incircle, tangent.

<a id="cmd-sketch-constraint-coincident"></a>

### Coincident (`sketch.constraint.coincident`)

Joins two points, or puts a point on a curve.

Use it to close a gap or to keep a point on a line or a circle. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Coincident.
- Also found as: join, connect.

<a id="cmd-sketch-constraint-collinear"></a>

### Collinear (`sketch.constraint.collinear`)

Puts two lines on one line.

Use it when two separate lines must line up end to end. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Collinear.
- Also found as: in line, aligned.

<a id="cmd-sketch-constraint-concentric"></a>

### Concentric (`sketch.constraint.concentric`)

Gives two circles or arcs one centre.

Use it for rings, counterbores and arcs about one centre. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Concentric.
- Also found as: same centre.

<a id="cmd-sketch-constraint-curvature"></a>

### Curvature (`sketch.constraint.curvature`)

Makes a spline's end continue a line or an arc smoothly, matching its curvature.

Use it where a spline meets another curve end to end and the join must not show. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Curvature.
- Also found as: g2, smooth join.

<a id="cmd-sketch-constraint-equal"></a>

### Equal (`sketch.constraint.equal`)

Gives the second entity the first one's length or radius.

Use it to keep sides or holes the same size with one dimension. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Equal.
- Also found as: same size.

<a id="cmd-sketch-constraint-fix"></a>

### Fix/UnFix (`sketch.constraint.fix`)

Pins a point or a curve where it is; on fixed geometry it unpins it.

Use it to hold geometry still while the rest of the sketch solves round it. Pick each point or curve to pin; picked again, fixed geometry is unpinned.

- In Fusion: Fix/UnFix.
- Also found as: lock, anchor, unfix.

<a id="cmd-sketch-constraint-horizontal-vertical"></a>

### Horizontal/Vertical (`sketch.constraint.horizontal_vertical`)

Makes a line, or two points, horizontal or vertical, whichever is nearer.

Use it to square up lines that were drawn nearly level or upright. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Horizontal/Vertical.
- Also found as: horizontal, vertical, level.

<a id="cmd-sketch-constraint-midpoint"></a>

### Midpoint (`sketch.constraint.midpoint`)

Puts a point at the middle of a line or an arc.

Use it to centre a point or an end on a line. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Midpoint.
- Also found as: middle, centre.

<a id="cmd-sketch-constraint-parallel"></a>

### Parallel (`sketch.constraint.parallel`)

Makes two lines parallel.

Use it to keep two edges running the same way. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Parallel.
- Also found as: parallel lines.

<a id="cmd-sketch-constraint-perpendicular"></a>

### Perpendicular (`sketch.constraint.perpendicular`)

Makes two lines meet at a right angle.

Use it to square two edges to each other. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Perpendicular.
- Also found as: right angle, square, normal.

<a id="cmd-sketch-constraint-symmetric"></a>

### Symmetry (`sketch.constraint.symmetric`)

Mirrors two entities about a line or a point: pick both, then the axis.

Use it to keep two sides of a part alike about a centreline. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Symmetry.
- Also found as: symmetric, mirror constraint.

<a id="cmd-sketch-constraint-tangent"></a>

### Tangent (`sketch.constraint.tangent`)

Makes a curve tangent to a line or another curve.

Use it for smooth joins between arcs and lines. Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words.

- In Fusion: Tangent.
- Also found as: smooth, touch.

<a id="cmd-sketch-constraints-apply"></a>

### Apply Constraints (`sketch.constraints.apply`)

Applies a set of constraints as one undo step, reporting each one refused.

Use it from a script or an AI assistant to constrain a sketch in one go. A constraint the sketch refuses is named with its reason, and the rest still apply.

- In Fusion: none (a JJ CAD addition).
- Also found as: auto constrain, batch constraints.

<a id="cmd-sketch-count-freedoms"></a>

### Count Freedoms (`sketch.count_freedoms`)

Counts the degrees of freedom of a sketch too large to count at each change.

Use it when the status bar says the degrees of freedom were not counted. The count runs while you go on working, then the status bar and the colours show it.

- In Fusion: none (a JJ CAD addition).
- Also found as: count dof, degrees of freedom.

<a id="cmd-sketch-create"></a>

### Create Sketch (`sketch.create`)

Starts a sketch on an origin plane or a flat face of a body.

Use it to begin any 2D drawing. Click Create Sketch, then the plane or the face you want to draw on.

- In Fusion: Create Sketch.
- Also found as: new sketch, 2d, drawing.

<a id="cmd-sketch-delete-coincident"></a>

### Delete Coincident (`sketch.delete_coincident`)

Takes a joint between two curves apart.

Use it when two curves that meet should move apart. Click the joint; both ends stay where they are, no longer tied.

- In Fusion: Delete Coincident.
- Also found as: unjoin, break joint.

<a id="cmd-sketch-dimension"></a>

### Sketch Dimension (`sketch.dimension`)

Dimensions a line, two points, two lines, a circle or an arc; where the cursor rests picks the type. Key: D.

Use it to give geometry an exact size, which then drives it. Click the geometry, move to where the text goes, click, and type the value.

- In Fusion: Sketch Dimension.
- Also found as: size, measure, dimension.

<a id="cmd-sketch-dimension-center-tangent"></a>

### Pick Circle/Arc Center/Tangent (`sketch.dimension.center_tangent`)

Measures to a circle's or an arc's centre, or to its tangent edge.

Use it from the dimension's right-click menu while dimensioning to a circle or an arc. It sets which place on the curve the dimension measures to.

- In Fusion: Sketch Dimension.
- Also found as: tangent dimension, centre.

<a id="cmd-sketch-dimension-diametral"></a>

### Diameter to centreline (`sketch.dimension.diametral`)

Dimensions a point's distance to a centreline as a diameter.

Use it for a turned part drawn as a half section about its axis. The value shown is twice the distance to the centreline.

- In Fusion: Sketch Dimension.
- Also found as: diameter, centreline, lathe.

<a id="cmd-sketch-dimension-driven"></a>

### Driven/Driving (`sketch.dimension.driven`)

Places the dimension as driven: it shows the size and does not drive it.

Use it from the dimension's right-click menu when the size only needs reading. A driven dimension is shown in parentheses.

- In Fusion: Driven Dimension.
- Also found as: reference dimension, driven.

<a id="cmd-sketch-dimension-lock-aligned"></a>

### Aligned (`sketch.dimension.lock_aligned`)

Makes the dimension being placed measure aligned, whatever side the cursor is on.

Use it from the dimension's right-click menu while placing a distance between two points. It holds until the dimension is placed.

- In Fusion: Sketch Dimension.
- Also found as: dimension direction, aligned.

<a id="cmd-sketch-dimension-lock-horizontal"></a>

### Horizontal (`sketch.dimension.lock_horizontal`)

Makes the dimension being placed measure horizontal, whatever side the cursor is on.

Use it from the dimension's right-click menu while placing a distance between two points. It holds until the dimension is placed.

- In Fusion: Sketch Dimension.
- Also found as: dimension direction, horizontal.

<a id="cmd-sketch-dimension-lock-vertical"></a>

### Vertical (`sketch.dimension.lock_vertical`)

Makes the dimension being placed measure vertical, whatever side the cursor is on.

Use it from the dimension's right-click menu while placing a distance between two points. It holds until the dimension is placed.

- In Fusion: Sketch Dimension.
- Also found as: dimension direction, vertical.

<a id="cmd-sketch-dimension-move"></a>

### Move Dimension Text (`sketch.dimension.move`)

Puts a dimension's text where it was dragged.

Dragging a dimension's text runs it for you; a script uses it to place the text. Only where the text sits changes, not the size.

- In Fusion: none (a JJ CAD addition).
- Also found as: move text, dimension position.

<a id="cmd-sketch-dimension-radius-diameter"></a>

### Radius/Diameter (`sketch.dimension.radius_diameter`)

Switches the circle or arc dimension being placed between radius and diameter.

Use it from the dimension's right-click menu while dimensioning a circle or an arc. The value box then takes the other measure.

- In Fusion: Sketch Dimension.
- Also found as: radius, diameter.

<a id="cmd-sketch-dimension-set"></a>

### Set Dimension (`sketch.dimension.set`)

Gives a dimension a value, an expression or another dimension's name.

Its value box runs it for you; a script uses it to set a size by name. The sketch solves again to the new value.

- In Fusion: Sketch Dimension.
- Also found as: edit dimension, change value.

<a id="cmd-sketch-drag"></a>

### Drag (`sketch.drag`)

Moves sketch geometry, or a spline's handle, along a path and lets it go as one undo step.

Dragging on the canvas runs it for you; a script uses it to move geometry as a person would. The sketch's constraints hold while it moves.

- In Fusion: none (a JJ CAD addition).
- Also found as: move point, drag geometry.

<a id="cmd-sketch-edit"></a>

### Edit Sketch (`sketch.edit`)

Opens the selected sketch again to change it.

Use it to add to or change a finished sketch. Select the sketch in the Browser first.

- In Fusion: Edit Sketch.
- Also found as: open sketch, modify sketch.

<a id="cmd-sketch-ellipse"></a>

### Ellipse (`sketch.ellipse`)

Draws an ellipse from its centre, the end of one axis and a point on it.

Use it for oval shapes. The second click sets one axis's length and direction, the third the other axis.

- In Fusion: Ellipse.
- Also found as: oval.

<a id="cmd-sketch-export-dxf"></a>

### Export DXF (`sketch.export_dxf`)

Exports a sketch's curves as a DXF file.

Use it to send a profile to a laser or plasma cutter or to another CAD program. Construction geometry goes on a layer of its own.

- In Fusion: Save As DXF.
- Also found as: export dxf, dxf, cutting file.

<a id="cmd-sketch-export-svg"></a>

### Export SVG (`sketch.export_svg`)

Exports a sketch's curves as an SVG file at their true size in millimetres.

Use it to send an outline to a vinyl or laser cutter that reads SVG. The file prints at the sketch's true size.

- In Fusion: none (a JJ CAD addition).
- Also found as: export svg, svg, vector file.

<a id="cmd-sketch-extend"></a>

### Extend (`sketch.extend`)

Lengthens a line or an arc from its nearer end to the next curve.

Use it to close a gap between a curve and one it should meet. Click again to go on to the curve after that.

- In Fusion: Extend.
- Also found as: lengthen, stretch.

<a id="cmd-sketch-fillet"></a>

### Fillet (`sketch.fillet`)

Rounds the corner between two curves with an arc.

Use it to round sharp corners of a profile. Click both curves, type the radius or drag its handle, and press Enter; the radius carries to the next pair.

- In Fusion: Fillet.
- Also found as: round corner, radius.

<a id="cmd-sketch-finish"></a>

### Finish Sketch (`sketch.finish`)

Leaves the sketch and keeps it.

Use it when the drawing is done. Every change made in the sketch stays, and the toolbar goes back to the design's tools.

- In Fusion: Finish Sketch.
- Also found as: exit sketch, done, stop sketch.

<a id="cmd-sketch-insert-dxf"></a>

### Insert DXF (`sketch.insert_dxf`)

Inserts the curves of a DXF file into the active sketch, or a new sketch on a plane, as fixed geometry.

Use it to bring in a drawing from another CAD program. Choose the file's units and where it goes; the curves arrive fixed so they keep their shape.

- In Fusion: Insert DXF.
- Also found as: import dxf, dxf, cad drawing.

<a id="cmd-sketch-insert-svg"></a>

### Insert SVG (`sketch.insert_svg`)

Inserts the curves of an SVG file into a sketch, centred on its origin, as fixed geometry.

Use it to bring in an outline drawn in a graphics program, such as a logo or a pattern piece. Set its size and turn before OK.

- In Fusion: Insert SVG.
- Also found as: import svg, svg, vector graphics.

<a id="cmd-sketch-line"></a>

### Line (`sketch.line`)

Draws straight lines one after another; press and drag from an end for a tangent arc. Key: L.

Use it for the straight sides of a profile. Each click ends one line and starts the next from it; Esc or Enter ends the chain.

- In Fusion: Line.
- Also found as: segment, polyline.

<a id="cmd-sketch-linetype"></a>

### Linetype (`sketch.linetype`)

Sets the linetype new geometry takes and converts the entities given to it.

Normal / Construction and the palette run it for you; a script uses it to set the linetype by name. Each change is one undo step.

- In Fusion: Normal / Construction.
- Also found as: construction, linetype.

<a id="cmd-sketch-look-at"></a>

### Look At (`sketch.look_at`)

Turns the camera to face the sketch plane square on.

Use it after orbiting while drawing, to get back to a flat view of the sketch. The Sketch Palette can do it on entering every sketch.

- In Fusion: Look At.
- Also found as: face sketch, plan view.

<a id="cmd-sketch-mirror"></a>

### Mirror (`sketch.mirror`)

Copies curves mirrored about a straight line, each copy tied to its original.

Use it to draw one half of a symmetric part and get the other half. Each copy keeps a Symmetry constraint with its original.

- In Fusion: Mirror.
- Also found as: mirror, symmetric copy, flip.

<a id="cmd-sketch-mirror-dialog"></a>

### Mirror (`sketch.mirror.dialog`)

Opens the Mirror dialog in the Command panel.

The Mirror button opens it for you; a script uses the Mirror command itself. The dialog's OK runs the command as one undo step.

- In Fusion: Mirror.
- Also found as: dialog, mirror.

<a id="cmd-sketch-move"></a>

### Move/Copy (`sketch.move`)

Moves or copies the selected entities: along, round a pivot, point to point or to a position. Key: M.

Use it to place geometry exactly or to make a copy of it. Drag the arrows or the ring, or type the values.

- In Fusion: Move/Copy.
- Also found as: move, copy, rotate, translate.

<a id="cmd-sketch-move-dialog"></a>

### Move/Copy (`sketch.move.dialog`)

Opens the Move/Copy dialog in the Command panel.

The Move/Copy button opens it for you; a script uses the Move/Copy command itself. The dialog's OK runs the command as one undo step.

- In Fusion: Move/Copy.
- Also found as: dialog, move/copy.

<a id="cmd-sketch-offset"></a>

### Offset (`sketch.offset`)

Copies a chain of curves a distance to one side. Key: O.

Use it for walls of an even thickness or a seam allowance round an outline. Click a curve, type the distance or drag its handle, then OK.

- In Fusion: Offset.
- Also found as: parallel copy, seam allowance, inset.

<a id="cmd-sketch-offset-add-dimension"></a>

### Add Offset Dimension (`sketch.offset.add_dimension`)

Puts a deleted offset dimension back on the selected offset.

Use it when an offset's distance dimension was deleted and the offset should be sized again. Select the offset's badge first.

- In Fusion: none (a JJ CAD addition).
- Also found as: offset dimension.

<a id="cmd-sketch-offset-dialog"></a>

### Offset (`sketch.offset.dialog`)

Opens the Offset dialog in the Command panel.

The Offset button opens it for you; a script uses the Offset command itself. The dialog's OK runs the command as one undo step.

- In Fusion: Offset.
- Also found as: dialog, offset.

<a id="cmd-sketch-ok-tool"></a>

### OK (`sketch.ok_tool`)

Ends the running tool and keeps what it drew.

Use it when a tool repeats and you have drawn all you need. It is the tool's OK, as Enter is.

- In Fusion: none (a JJ CAD addition).
- Also found as: done, end tool.

<a id="cmd-sketch-option"></a>

### Sketch Palette Option (`sketch.option`)

Ticks or clears one of the Sketch Palette's check boxes, saved with the sketch.

The palette's check boxes run it for you; a script uses it to set a sketch's option by name. Each change is one undo step.

- In Fusion: Sketch Palette.
- Also found as: sketch option, check box.

<a id="cmd-sketch-pattern-circular"></a>

### Circular Pattern (`sketch.pattern.circular`)

Copies objects round a centre point, each copy tied to the original.

Use it for bolt circles, spokes and other features repeated round a centre. Each copy stays tied to the original, so a change to the original reaches every copy.

- In Fusion: Circular Pattern.
- Also found as: polar array, radial pattern, bolt circle.

<a id="cmd-sketch-pattern-circular-dialog"></a>

### Circular Pattern (`sketch.pattern.circular.dialog`)

Opens the Circular Pattern dialog in the Command panel.

The Circular Pattern button opens it for you; a script uses the Circular Pattern command itself. The dialog's OK runs the command as one undo step.

- In Fusion: Circular Pattern.
- Also found as: dialog, circular pattern.

<a id="cmd-sketch-pattern-rectangular"></a>

### Rectangular Pattern (`sketch.pattern.rectangular`)

Copies objects along one or two directions, each copy tied to the original.

Use it for rows and grids of holes or stitches. Each copy stays tied to the original, so a change to the original reaches every copy.

- In Fusion: Rectangular Pattern.
- Also found as: array, grid pattern, linear pattern.

<a id="cmd-sketch-pattern-rectangular-dialog"></a>

### Rectangular Pattern (`sketch.pattern.rectangular.dialog`)

Opens the Rectangular Pattern dialog in the Command panel.

The Rectangular Pattern button opens it for you; a script uses the Rectangular Pattern command itself. The dialog's OK runs the command as one undo step.

- In Fusion: Rectangular Pattern.
- Also found as: dialog, rectangular pattern.

<a id="cmd-sketch-point"></a>

### Point (`sketch.point`)

Places sketch points; each click places one.

Use it to mark centres, hole places or construction points. Esc ends the tool.

- In Fusion: Point.
- Also found as: mark, vertex.

<a id="cmd-sketch-polygon"></a>

### Circumscribed Polygon (`sketch.polygon`)

Draws a regular polygon from its centre; the radius reaches the middle of a side.

Use it when the size across the flats matters, as for a hexagon nut. Type the number of sides in its box.

- In Fusion: Circumscribed Polygon.
- Also found as: hexagon, polygon, nut.

<a id="cmd-sketch-polygon-edge"></a>

### Edge Polygon (`sketch.polygon.edge`)

Draws a regular polygon from one side's two ends, then the side it goes on.

Use it when one edge of the polygon must sit on a known line. Type the number of sides in its box.

- In Fusion: Edge Polygon.
- Also found as: polygon, side.

<a id="cmd-sketch-polygon-inscribed"></a>

### Inscribed Polygon (`sketch.polygon.inscribed`)

Draws a regular polygon from its centre; the radius reaches a corner.

Use it when the size across the corners matters. Type the number of sides in its box.

- In Fusion: Inscribed Polygon.
- Also found as: polygon, hexagon.

<a id="cmd-sketch-rectangle"></a>

### 2-Point Rectangle (`sketch.rectangle`)

Draws a rectangle from two opposite corners. Key: R.

Use it for any square-cornered box shape lined up with the sketch's axes. Type its width and height in their boxes.

- In Fusion: 2-Point Rectangle.
- Also found as: rectangle, box, square.

<a id="cmd-sketch-rectangle-3point"></a>

### 3-Point Rectangle (`sketch.rectangle.3point`)

Draws a rectangle from a corner, the next corner and its height.

Use it for a rectangle turned at an angle. The first two clicks set one side and its direction.

- In Fusion: 3-Point Rectangle.
- Also found as: rectangle, rotated rectangle.

<a id="cmd-sketch-rectangle-center"></a>

### Center Rectangle (`sketch.rectangle.center`)

Draws a rectangle from its centre and a corner, with construction diagonals and a centre point.

Use it when a rectangle must be centred on a point, such as the origin. Its centre point can be dimensioned or constrained.

- In Fusion: Center Rectangle.
- Also found as: rectangle, centred.

<a id="cmd-sketch-scale"></a>

### Scale (`sketch.scale`)

Scales the selected entities about a point by a factor.

Use it to resize a drawing, such as an inserted outline, in one step. Dimensions given as plain numbers follow the new size.

- In Fusion: Scale.
- Also found as: resize, enlarge, shrink.

<a id="cmd-sketch-scale-dialog"></a>

### Scale (`sketch.scale.dialog`)

Opens the Scale dialog in the Command panel.

The Scale button opens it for you; a script uses the Scale command itself. The dialog's OK runs the command as one undo step.

- In Fusion: Scale.
- Also found as: dialog, scale.

<a id="cmd-sketch-show-dimensions"></a>

### Show Dimensions (`sketch.show_dimensions`)

Shows or hides a sketch's dimensions while the sketch is not being edited.

Use it to read a finished sketch's sizes on the canvas. It is the Browser's right-click entry for a sketch.

- In Fusion: Show Dimensions.
- Also found as: dimensions, show sizes.

<a id="cmd-sketch-slot"></a>

### Center to Center Slot (`sketch.slot`)

Draws a slot from its two arc centres, then its width.

Use it for a slot or an elongated hole in a profile. The slot is drawn with its arcs, lines and centre points constrained together.

- In Fusion: Center to Center Slot.
- Also found as: slot, oblong, center to center.

<a id="cmd-sketch-slot-3point-arc"></a>

### 3-Point Arc Slot (`sketch.slot.3point_arc`)

Draws a slot curved, from its two end centres and a point on its arc, then its width.

Use it for a slot or an elongated hole in a profile. The slot is drawn with its arcs, lines and centre points constrained together.

- In Fusion: Three Point Arc Slot.
- Also found as: slot, oblong, curved slot.

<a id="cmd-sketch-slot-center-point"></a>

### Center Point Slot (`sketch.slot.center_point`)

Draws a slot from its centre and one arc centre, then its width.

Use it for a slot or an elongated hole in a profile. The slot is drawn with its arcs, lines and centre points constrained together.

- In Fusion: Center Point Slot.
- Also found as: slot, oblong, centred slot.

<a id="cmd-sketch-slot-center-point-arc"></a>

### Center Point Arc Slot (`sketch.slot.center_point_arc`)

Draws a slot curved, from its arc's centre and its two end centres, then its width.

Use it for a slot or an elongated hole in a profile. The slot is drawn with its arcs, lines and centre points constrained together.

- In Fusion: Center Point Arc Slot.
- Also found as: slot, oblong, curved slot.

<a id="cmd-sketch-slot-overall"></a>

### Overall Slot (`sketch.slot.overall`)

Draws a slot from its two outer ends, then its width.

Use it for a slot or an elongated hole in a profile. The slot is drawn with its arcs, lines and centre points constrained together.

- In Fusion: Overall Slot.
- Also found as: slot, oblong, overall length.

<a id="cmd-sketch-spline"></a>

### Fit Point Spline (`sketch.spline`)

Draws a smooth curve through the points you click.

Use it for free-form shapes. Click its start again to close it, or click the green check or press Enter to finish it open.

- In Fusion: Fit Point Spline.
- Also found as: curve, freeform, bezier.

<a id="cmd-sketch-spline-comb"></a>

### Toggle Curvature Display (`sketch.spline.comb`)

Shows or hides a spline's curvature comb.

Use it to judge how smoothly a spline bends. The comb's spikes grow where the curve bends sharply.

- In Fusion: Show Curvature Comb Analysis.
- Also found as: curvature comb, smoothness.

<a id="cmd-sketch-spline-comb-setup"></a>

### Setup Curvature Display (`sketch.spline.comb_setup`)

Sets the curvature comb's density and scale.

Use it when the comb is too sparse or its spikes too long to read. It changes how the comb is drawn, never the spline.

- In Fusion: Curvature Comb Setup.
- Also found as: comb settings.

<a id="cmd-sketch-spline-curvature-handle"></a>

### Activate Curvature Handle (`sketch.spline.curvature_handle`)

Shows a spline point's curvature handle for dragging.

Use it to shape a spline at one point by its curvature. Drag the handle that appears at the point.

- In Fusion: Activate Curvature Handle.
- Also found as: spline handle.

<a id="cmd-sketch-spline-insert-fit-point"></a>

### Insert Fit Point (`sketch.spline.insert_fit_point`)

Adds a fit point to a spline where you click on it.

Use it when a spline needs one more point to take a shape. Drag the new point to reshape the curve there.

- In Fusion: Insert Fit Point.
- Also found as: add point, spline point.

<a id="cmd-sketch-spline-open-close"></a>

### Close Spline (`sketch.spline.open_close`)

Closes an open spline into a loop, or opens a closed one.

Use it when a spline should form a closed outline, or when a loop must be cut open. The curve is fitted again through the same points.

- In Fusion: Close Spline.
- Also found as: close curve, open spline.

<a id="cmd-sketch-text"></a>

### Text (`sketch.text`)

Places text: click two opposite corners of its frame, then type it in the dialog.

Use it to engrave or cut lettering into a part. The text keeps its words until it is exploded into curves.

- In Fusion: Text.
- Also found as: lettering, label, engrave.

<a id="cmd-sketch-text-dialog"></a>

### Text (`sketch.text.dialog`)

Opens the Text dialog in the Command panel.

The Text button opens it for you; a script uses the Text command itself. The dialog's OK runs the command as one undo step.

- In Fusion: Text.
- Also found as: dialog, text.

<a id="cmd-sketch-text-edit"></a>

### Edit Text (`sketch.text.edit`)

Changes a text's words, font or size.

Use it to correct or restyle text already placed. The text is rebuilt in its frame with the new words.

- In Fusion: Edit Text.
- Also found as: change text, font.

<a id="cmd-sketch-text-explode"></a>

### Explode Text (`sketch.text.explode`)

Turns a text into ordinary sketch curves.

Use it when the letters' outlines must be edited or dimensioned. After it the text can no longer be retyped.

- In Fusion: Explode Text.
- Also found as: outline text, text to curves.

<a id="cmd-sketch-toggle-construction"></a>

### Normal / Construction (`sketch.toggle_construction`)

Makes the selected geometry construction, or normal again. Key: X.

Use it for helper lines that guide a shape but bound no profile; they are drawn dashed. With nothing selected it flips the linetype new geometry takes.

- In Fusion: Normal / Construction.
- Also found as: construction line, reference geometry, dashed.

<a id="cmd-sketch-toggle-driven"></a>

### Toggle Driven (`sketch.toggle_driven`)

Makes the selected dimension driven, or driving again.

Use it when a dimension over-constrains the sketch or should only be read. A driven dimension is shown in parentheses and drives nothing.

- In Fusion: Driven Dimension.
- Also found as: reference dimension, driving.

<a id="cmd-sketch-trim"></a>

### Trim (`sketch.trim`)

Removes the piece of a curve up to the nearest curves crossing it. Key: T.

Use it to clear away overhanging ends after drawing crossing shapes. Press and drag across several pieces to trim them all.

- In Fusion: Trim.
- Also found as: cut, remove segment.

<a id="cmd-solid-box"></a>

### Box (`solid.box`)

Makes a box body, 40 by 20 by 10 mm unless its sizes are given.

Use it for a quick block to start a part from. Its dialog arrives with the solid tools; until then it is made at its default sizes.

- In Fusion: Box.
- Also found as: block, cube, cuboid.

<a id="cmd-solid-fillet"></a>

### Fillet (`solid.fillet`)

Rounds the selected edges of a body to a radius.

Use it to break sharp edges on a part. Select the edges first; an edge the radius cannot round is refused in words.

- In Fusion: Fillet.
- Also found as: round, edge fillet, blend.

<a id="cmd-view-back"></a>

### Back (`view.back`)

Turns the camera to the back view and fits the model. Key: Ctrl+2.

Use it to look square at the model from the back. The key Ctrl+2 does the same from anywhere in the window.

- In Fusion: ViewCube Back.
- Also found as: view, orthographic, back.

<a id="cmd-view-benchmark"></a>

### Benchmark (`view.benchmark`)

Loads a one-million-triangle mesh and shows the frame rate.

Use it to check that the graphics card draws a large model fast enough. The readout shows how many frames a second it draws.

- In Fusion: none (a JJ CAD addition).
- Also found as: performance, fps, speed test.

<a id="cmd-view-bottom"></a>

### Bottom (`view.bottom`)

Turns the camera to the bottom view and fits the model. Key: Ctrl+6.

Use it to look square at the model from the bottom. The key Ctrl+6 does the same from anywhere in the window.

- In Fusion: ViewCube Bottom.
- Also found as: view, orthographic, bottom.

<a id="cmd-view-command-line"></a>

### Command line (`view.command_line`)

Shows or hides the command line, where commands and points are typed.

Use it to type a command by its alias, such as L for Line, and points as x,y or @dx,dy. The setting is kept for the next start.

- In Fusion: none (a JJ CAD addition).
- Also found as: command prompt, alias, typing.

<a id="cmd-view-fit"></a>

### Fit (`view.fit`)

Zooms and pans so the whole model fills the view. Key: F6.

Use it when the model is lost off screen or too small to see. The strip under the navigation bar is kept clear.

- In Fusion: Fit.
- Also found as: zoom to fit, zoom extents, frame.

<a id="cmd-view-fps"></a>

### Frame rate (`view.fps`)

Shows or hides the frame-rate readout.

Use it to watch how fast the view draws while you turn a large model. Run it again to hide the readout.

- In Fusion: none (a JJ CAD addition).
- Also found as: frame rate, performance.

<a id="cmd-view-front"></a>

### Front (`view.front`)

Turns the camera to the front view and fits the model. Key: Ctrl+1.

Use it to look square at the model from the front. The key Ctrl+1 does the same from anywhere in the window.

- In Fusion: ViewCube Front.
- Also found as: view, orthographic, front.

<a id="cmd-view-grid-settings"></a>

### Grid Settings (`view.grid_settings`)

Sets the sketch grid's spacing: adaptive with the zoom, or fixed with its major spacing and subdivisions.

Use it when the grid's lines are too dense or too far apart for the sizes you draw. The setting is kept for the next start.

- In Fusion: Grid Settings.
- Also found as: grid spacing, snap grid.

<a id="cmd-view-home"></a>

### Home (`view.home`)

Returns the camera to the home view, the isometric corner, with the model fitted.

Use it to get back to a known view after orbiting. With nothing to frame it shows the view the app starts with.

- In Fusion: Home.
- Also found as: go home, reset view.

<a id="cmd-view-iso"></a>

### Isometric (`view.iso`)

Turns the camera to the isometric corner and fits the model. Key: Ctrl+7.

Use it to see three faces of the model at once. The key Ctrl+7 does the same from anywhere in the window.

- In Fusion: ViewCube corner.
- Also found as: isometric, 3d view.

<a id="cmd-view-isolate"></a>

### Isolate (`view.isolate`)

Hides every body except the selected ones; run it again to show them all.

Use it to work on one part of a crowded design. The hidden bodies are only out of sight and come back unchanged.

- In Fusion: Isolate.
- Also found as: hide others, show only, unisolate.

<a id="cmd-view-layout-menu"></a>

### View (`view.layout_menu`)

Opens the View menu: the panels to show or hide and Reset layout.

Use it to bring back a closed panel. Reset layout puts every panel back where it starts.

- In Fusion: none (a JJ CAD addition).
- Also found as: panels, window layout.

<a id="cmd-view-left"></a>

### Left (`view.left`)

Turns the camera to the left view and fits the model. Key: Ctrl+3.

Use it to look square at the model from the left. The key Ctrl+3 does the same from anywhere in the window.

- In Fusion: ViewCube Left.
- Also found as: view, orthographic, left.

<a id="cmd-view-look-at"></a>

### Look At (`view.look_at`)

Turns the camera to look straight at the selected flat face.

Use it to see a face square on before sketching or measuring on it. Select one flat face first.

- In Fusion: Look At.
- Also found as: face view, normal to.

<a id="cmd-view-orbit"></a>

### Orbit (`view.orbit`)

Makes a left-button drag orbit the camera round the model. Key: F4.

Use it when a mouse has no middle button to spare. A Shift and middle-button drag always orbits, whatever mode is on.

- In Fusion: Orbit.
- Also found as: rotate view, turn.

<a id="cmd-view-pan"></a>

### Pan (`view.pan`)

Makes a left-button drag slide the view without turning it. Key: F2.

Use it to move the model across the screen. A middle-button drag always pans, whatever mode is on.

- In Fusion: Pan.
- Also found as: move view, scroll.

<a id="cmd-view-reset-layout"></a>

### Reset layout (`view.reset_layout`)

Puts every panel and the window back where they start.

Use it when panels have been moved, resized or closed and the window is hard to work in. Only the layout changes; the design is untouched.

- In Fusion: Reset to Default Layout.
- Also found as: default layout, restore panels.

<a id="cmd-view-right"></a>

### Right (`view.right`)

Turns the camera to the right view and fits the model. Key: Ctrl+4.

Use it to look square at the model from the right. The key Ctrl+4 does the same from anywhere in the window.

- In Fusion: ViewCube Right.
- Also found as: view, orthographic, right.

<a id="cmd-view-show-browser"></a>

### Browser (`view.show_browser`)

Shows or hides the Browser.

Use it to make room on the screen or to bring the Browser back after closing it. The Browser holds the design's origin, bodies and sketches.

- In Fusion: Browser.
- Also found as: panel, dock, browser.

<a id="cmd-view-show-command-panel"></a>

### Command panel (`view.show_command_panel`)

Shows or hides the Command panel.

Use it to make room on the screen or to bring the Command panel back after closing it. The Command panel holds the open command's dialog.

- In Fusion: none (a JJ CAD addition).
- Also found as: panel, dock, command panel.

<a id="cmd-view-sketch-palette"></a>

### Sketch Palette (`view.sketch_palette`)

Opens or minimizes the Sketch Palette while a sketch is open.

Use it to reach the sketch's options, which change how the sketch is shown and drawn. It shows only while a sketch is open.

- In Fusion: Sketch Palette.
- Also found as: palette, sketch options.

<a id="cmd-view-top"></a>

### Top (`view.top`)

Turns the camera to the top view and fits the model. Key: Ctrl+5.

Use it to look square at the model from the top. The key Ctrl+5 does the same from anywhere in the window.

- In Fusion: ViewCube Top.
- Also found as: view, orthographic, top.

<a id="cmd-view-zoom"></a>

### Zoom (`view.zoom`)

Makes a left-button drag zoom the view in and out. Key: F3.

Use it for a smooth zoom with the mouse button. The wheel always zooms, whatever mode is on.

- In Fusion: Zoom.
- Also found as: magnify, scale view.
<!-- kb:generated end:command-help -->
