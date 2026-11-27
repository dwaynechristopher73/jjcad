"""The sketch plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it,
Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by."""

from __future__ import annotations

from jjcad.api import help_table


PICKING = "Pick the geometry in the order the status bar asks for; a constraint the sketch already holds, or one that would contradict it, is refused in words."


def _constraint(name: str, does: str, when: str, *synonyms: str, picking: str = PICKING) -> tuple[str, str, str, tuple[str, ...]]:
    """A constraint's record; ``picking``, how its geometry is picked and what it refuses, where that differs."""
    return (does, f"{when} {picking}", name, synonyms)


def _dialog(name: str) -> tuple[str, str, str, tuple[str, ...]]:
    return (
        f"Opens the {name} dialog in the Command panel.",
        f"The {name} button opens it for you; a script uses the {name} command itself. The dialog's OK runs the command as one undo step.",
        name,
        ("dialog", name.lower()),
    )


def _lock(direction: str) -> tuple[str, str, str, tuple[str, ...]]:
    return (
        f"Makes the dimension being placed measure {direction.lower()}, whatever side the cursor is on.",
        "Use it from the dimension's right-click menu while placing a distance between two points. It holds until the dimension is placed.",
        "Sketch Dimension",
        ("dimension direction", direction.lower()),
    )


def _slot(name: str, how: str, *synonyms: str) -> tuple[str, str, str, tuple[str, ...]]:
    return (
        f"Draws a slot {how}, then its width.",
        "Use it for a slot or an elongated hole in a profile. The slot is drawn with its arcs, lines and centre points constrained together.",
        name,
        ("slot", "oblong", *synonyms),
    )


HELP = help_table(
    {
        # -- the sketch itself ----------------------------------------------------------------------
        "sketch.create": (
            "Starts a sketch on an origin plane or a flat face of a body.",
            "Use it to begin any 2D drawing. Click Create Sketch, then the plane or the face you want to draw on.",
            "Create Sketch",
            ("new sketch", "2d", "drawing"),
        ),
        "sketch.edit": (
            "Opens the selected sketch again to change it.",
            "Use it to add to or change a finished sketch. Select the sketch in the Browser first.",
            "Edit Sketch",
            ("open sketch", "modify sketch"),
        ),
        "sketch.finish": (
            "Leaves the sketch and keeps it.",
            "Use it when the drawing is done. Every change made in the sketch stays, and the toolbar goes back to the design's tools.",
            "Finish Sketch",
            ("exit sketch", "done", "stop sketch"),
        ),
        "sketch.count_freedoms": (
            "Counts the degrees of freedom of a sketch too large to count at each change.",
            "Use it when the status bar says the degrees of freedom were not counted. The count runs while you go on working, then the status bar and the colours show it.",
            "",
            ("count dof", "degrees of freedom"),
        ),
        "sketch.look_at": (
            "Turns the camera to face the sketch plane square on.",
            "Use it after orbiting while drawing, to get back to a flat view of the sketch. The Sketch Palette can do it on entering every sketch.",
            "Look At",
            ("face sketch", "plan view"),
        ),
        "view.sketch_palette": (
            "Opens or minimizes the Sketch Palette while a sketch is open.",
            "Use it to reach the sketch's options, which change how the sketch is shown and drawn. It shows only while a sketch is open.",
            "Sketch Palette",
            ("palette", "sketch options"),
        ),
        "sketch.option": (
            "Ticks or clears one of the Sketch Palette's check boxes, saved with the sketch.",
            "The palette's check boxes run it for you; a script uses it to set a sketch's option by name. Each change is one undo step.",
            "Sketch Palette",
            ("sketch option", "check box"),
        ),
        "sketch.show_dimensions": (
            "Shows or hides a sketch's dimensions while the sketch is not being edited.",
            "Use it to read a finished sketch's sizes on the canvas. It is the Browser's right-click entry for a sketch.",
            "Show Dimensions",
            ("dimensions", "show sizes"),
        ),
        "sketch.accept": (
            "Takes the value typed in the open box, or ends the chain in progress.",
            "Press Enter in a value box to keep what you typed. With no box open, Enter ends a running tool's chain.",
            "",
            ("enter", "return", "confirm"),
        ),
        "sketch.cancel_tool": (
            "Stops the running tool and drops the entity in progress.",
            "Use it to back out of a tool without drawing what you started. What the tool already finished stays.",
            "",
            ("escape", "stop tool"),
        ),
        "sketch.ok_tool": (
            "Ends the running tool and keeps what it drew.",
            "Use it when a tool repeats and you have drawn all you need. It is the tool's OK, as Enter is.",
            "",
            ("done", "end tool"),
        ),
        "sketch.drag": (
            "Moves sketch geometry, or a spline's handle, along a path and lets it go as one undo step.",
            "Dragging on the canvas runs it for you; a script uses it to move geometry as a person would. The sketch's constraints hold while it moves.",
            "",
            ("move point", "drag geometry"),
        ),
        "sketch.linetype": (
            "Sets the linetype new geometry takes and converts the entities given to it.",
            "Normal / Construction and the palette run it for you; a script uses it to set the linetype by name. Each change is one undo step.",
            "Normal / Construction",
            ("construction", "linetype"),
        ),
        "sketch.toggle_construction": (
            "Makes the selected geometry construction, or normal again.",
            "Use it for helper lines that guide a shape but bound no profile; they are drawn dashed. With nothing selected it flips the linetype new geometry takes.",
            "Normal / Construction",
            ("construction line", "reference geometry", "dashed"),
        ),
        # -- drawing tools --------------------------------------------------------------------------
        "sketch.line": (
            "Draws straight lines one after another; press and drag from an end for a tangent arc.",
            "Use it for the straight sides of a profile. Each click ends one line and starts the next from it; Esc or Enter ends the chain.",
            "Line",
            ("segment", "polyline"),
        ),
        "sketch.arc": (
            "Draws an arc from its two ends and a point on it.",
            "Use it when you know where an arc starts and ends. The third click sets how far it bulges.",
            "3-Point Arc",
            ("arc", "curve"),
        ),
        "sketch.arc.center": (
            "Draws an arc from its centre and first end; the sweep follows the cursor.",
            "Use it when you know an arc's centre and radius. Move the cursor either way round to set the sweep, then click.",
            "Center Point Arc",
            ("arc", "radius"),
        ),
        "sketch.arc.tangent": (
            "Draws an arc that leaves the end of a line or an arc along it.",
            "Use it for a smooth turn at the end of a curve. Click the end to leave from, then where the arc ends.",
            "Tangent Arc",
            ("arc", "smooth turn"),
        ),
        "sketch.circle": (
            "Draws a circle from its centre and a point on it.",
            "Use it for holes and round bosses. Type the diameter in its box or click a point on the circle.",
            "Center Diameter Circle",
            ("circle", "hole", "round"),
        ),
        "sketch.circle.2point": (
            "Draws a circle from the two ends of a diameter.",
            "Use it when you know two points straight across a circle. The circle's centre is midway between them.",
            "2-Point Circle",
            ("circle", "diameter"),
        ),
        "sketch.circle.2tangent": (
            "Draws a circle touching two lines: pick both, then a point or a radius.",
            "Use it to round between two lines with a whole circle. The circle is tangent to both lines.",
            "2-Tangent Circle",
            ("circle", "tangent"),
        ),
        "sketch.circle.3point": (
            "Draws a circle through three points.",
            "Use it when a circle must pass through three known places. The three points may lie on other geometry.",
            "3-Point Circle",
            ("circle", "circumcircle"),
        ),
        "sketch.circle.3tangent": (
            "Draws the circle touching three lines, the one nearest the picks.",
            "Use it to fit a circle inside a triangle of lines. Pick the three lines near where the circle should touch them.",
            "3-Tangent Circle",
            ("circle", "incircle", "tangent"),
        ),
        "sketch.ellipse": (
            "Draws an ellipse from its centre, the end of one axis and a point on it.",
            "Use it for oval shapes. The second click sets one axis's length and direction, the third the other axis.",
            "Ellipse",
            ("oval",),
        ),
        "sketch.point": (
            "Places sketch points; each click places one.",
            "Use it to mark centres, hole places or construction points. Esc ends the tool.",
            "Point",
            ("mark", "vertex"),
        ),
        "sketch.polygon": (
            "Draws a regular polygon from its centre; the radius reaches the middle of a side.",
            "Use it when the size across the flats matters, as for a hexagon nut. Type the number of sides in its box.",
            "Circumscribed Polygon",
            ("hexagon", "polygon", "nut"),
        ),
        "sketch.polygon.edge": (
            "Draws a regular polygon from one side's two ends, then the side it goes on.",
            "Use it when one edge of the polygon must sit on a known line. Type the number of sides in its box.",
            "Edge Polygon",
            ("polygon", "side"),
        ),
        "sketch.polygon.inscribed": (
            "Draws a regular polygon from its centre; the radius reaches a corner.",
            "Use it when the size across the corners matters. Type the number of sides in its box.",
            "Inscribed Polygon",
            ("polygon", "hexagon"),
        ),
        "sketch.rectangle": (
            "Draws a rectangle from two opposite corners.",
            "Use it for any square-cornered box shape lined up with the sketch's axes. Type its width and height in their boxes.",
            "2-Point Rectangle",
            ("rectangle", "box", "square"),
        ),
        "sketch.rectangle.3point": (
            "Draws a rectangle from a corner, the next corner and its height.",
            "Use it for a rectangle turned at an angle. The first two clicks set one side and its direction.",
            "3-Point Rectangle",
            ("rectangle", "rotated rectangle"),
        ),
        "sketch.rectangle.center": (
            "Draws a rectangle from its centre and a corner, with construction diagonals and a centre point.",
            "Use it when a rectangle must be centred on a point, such as the origin. Its centre point can be dimensioned or constrained.",
            "Center Rectangle",
            ("rectangle", "centred"),
        ),
        "sketch.slot": _slot("Center to Center Slot", "from its two arc centres", "center to center"),
        "sketch.slot.3point_arc": _slot("Three Point Arc Slot", "curved, from its two end centres and a point on its arc", "curved slot"),
        "sketch.slot.center_point": _slot("Center Point Slot", "from its centre and one arc centre", "centred slot"),
        "sketch.slot.center_point_arc": _slot("Center Point Arc Slot", "curved, from its arc's centre and its two end centres", "curved slot"),
        "sketch.slot.overall": _slot("Overall Slot", "from its two outer ends", "overall length"),
        "sketch.spline": (
            "Draws a smooth curve through the points you click.",
            "Use it for free-form shapes. Click its start again to close it, or click the green check or press Enter to finish it open.",
            "Fit Point Spline",
            ("curve", "freeform", "bezier"),
        ),
        "sketch.text": (
            "Places text: click two opposite corners of its frame, then type it in the dialog.",
            "Use it to engrave or cut lettering into a part. The text keeps its words until it is exploded into curves.",
            "Text",
            ("lettering", "label", "engrave"),
        ),
        "sketch.text.dialog": _dialog("Text"),
        "sketch.text.edit": (
            "Changes a text's words, font or size.",
            "Use it to correct or restyle text already placed. The text is rebuilt in its frame with the new words.",
            "Edit Text",
            ("change text", "font"),
        ),
        "sketch.text.explode": (
            "Turns a text into ordinary sketch curves.",
            "Use it when the letters' outlines must be edited or dimensioned. After it the text can no longer be retyped.",
            "Explode Text",
            ("outline text", "text to curves"),
        ),
        # -- splines ------------------------------------------------------------------------------------
        "sketch.spline.comb": (
            "Shows or hides a spline's curvature comb.",
            "Use it to judge how smoothly a spline bends. The comb's spikes grow where the curve bends sharply.",
            "Show Curvature Comb Analysis",
            ("curvature comb", "smoothness"),
        ),
        "sketch.spline.comb_setup": (
            "Sets the curvature comb's density and scale.",
            "Use it when the comb is too sparse or its spikes too long to read. It changes how the comb is drawn, never the spline.",
            "Curvature Comb Setup",
            ("comb settings",),
        ),
        "sketch.spline.curvature_handle": (
            "Shows a spline point's curvature handle for dragging.",
            "Use it to shape a spline at one point by its curvature. Drag the handle that appears at the point.",
            "Activate Curvature Handle",
            ("spline handle",),
        ),
        "sketch.spline.insert_fit_point": (
            "Adds a fit point to a spline where you click on it.",
            "Use it when a spline needs one more point to take a shape. Drag the new point to reshape the curve there.",
            "Insert Fit Point",
            ("add point", "spline point"),
        ),
        "sketch.spline.open_close": (
            "Closes an open spline into a loop, or opens a closed one.",
            "Use it when a spline should form a closed outline, or when a loop must be cut open. The curve is fitted again through the same points.",
            "Close Spline",
            ("close curve", "open spline"),
        ),
        # -- constraints --------------------------------------------------------------------------------
        "sketch.constraint.coincident": _constraint(
            "Coincident", "Joins two points, or puts a point on a curve.", "Use it to close a gap or to keep a point on a line or a circle.", "join", "connect"
        ),
        "sketch.constraint.collinear": _constraint(
            "Collinear", "Puts two lines on one line.", "Use it when two separate lines must line up end to end.", "in line", "aligned"
        ),
        "sketch.constraint.concentric": _constraint(
            "Concentric", "Gives two circles or arcs one centre.", "Use it for rings, counterbores and arcs about one centre.", "same centre"
        ),
        "sketch.constraint.curvature": _constraint(
            "Curvature",
            "Makes a spline's end continue a line or an arc smoothly, matching its curvature.",
            "Use it where a spline meets another curve end to end and the join must not show.",
            "g2",
            "smooth join",
        ),
        "sketch.constraint.equal": _constraint(
            "Equal", "Gives the second entity the first one's length or radius.", "Use it to keep sides or holes the same size with one dimension.", "same size"
        ),
        "sketch.constraint.fix": _constraint(
            "Fix/UnFix",
            "Pins a point or a curve where it is; on fixed geometry it unpins it.",
            "Use it to hold geometry still while the rest of the sketch solves round it.",
            "lock",
            "anchor",
            "unfix",
            picking="Pick each point or curve to pin; picked again, fixed geometry is unpinned.",
        ),
        "sketch.constraint.horizontal_vertical": _constraint(
            "Horizontal/Vertical",
            "Makes a line, or two points, horizontal or vertical, whichever is nearer.",
            "Use it to square up lines that were drawn nearly level or upright.",
            "horizontal",
            "vertical",
            "level",
        ),
        "sketch.constraint.midpoint": _constraint(
            "Midpoint", "Puts a point at the middle of a line or an arc.", "Use it to centre a point or an end on a line.", "middle", "centre"
        ),
        "sketch.constraint.parallel": _constraint("Parallel", "Makes two lines parallel.", "Use it to keep two edges running the same way.", "parallel lines"),
        "sketch.constraint.perpendicular": _constraint(
            "Perpendicular", "Makes two lines meet at a right angle.", "Use it to square two edges to each other.", "right angle", "square", "normal"
        ),  # the contradiction clause true since item E9 refuses the right angle that collapses a line
        "sketch.constraint.symmetric": _constraint(
            "Symmetry",
            "Mirrors two entities about a line or a point: pick both, then the axis.",
            "Use it to keep two sides of a part alike about a centreline.",
            "symmetric",
            "mirror constraint",
        ),
        "sketch.constraint.tangent": _constraint(
            "Tangent", "Makes a curve tangent to a line or another curve.", "Use it for smooth joins between arcs and lines.", "smooth", "touch"
        ),
        "sketch.constraints.apply": (
            "Applies a set of constraints as one undo step, reporting each one refused.",
            "Use it from a script or an AI assistant to constrain a sketch in one go. A constraint the sketch refuses is named with its reason, and the rest still apply.",
            "",
            ("auto constrain", "batch constraints"),
        ),
        "sketch.delete_coincident": (
            "Takes a joint between two curves apart.",
            "Use it when two curves that meet should move apart. Click the joint; both ends stay where they are, no longer tied.",
            "Delete Coincident",
            ("unjoin", "break joint"),
        ),
        # -- dimensions ---------------------------------------------------------------------------------
        "sketch.dimension": (
            "Dimensions a line, two points, two lines, a circle or an arc; where the cursor rests picks the type.",
            "Use it to give geometry an exact size, which then drives it. Click the geometry, move to where the text goes, click, and type the value.",
            "Sketch Dimension",
            ("size", "measure", "dimension"),
        ),
        "sketch.dimension.set": (
            "Gives a dimension a value, an expression or another dimension's name.",
            "Its value box runs it for you; a script uses it to set a size by name. The sketch solves again to the new value.",
            "Sketch Dimension",
            ("edit dimension", "change value"),
        ),
        "sketch.dimension.move": (
            "Puts a dimension's text where it was dragged.",
            "Dragging a dimension's text runs it for you; a script uses it to place the text. Only where the text sits changes, not the size.",
            "",
            ("move text", "dimension position"),
        ),
        "sketch.dimension.driven": (
            "Places the dimension as driven: it shows the size and does not drive it.",
            "Use it from the dimension's right-click menu when the size only needs reading. A driven dimension is shown in parentheses.",
            "Driven Dimension",
            ("reference dimension", "driven"),
        ),
        "sketch.dimension.lock_aligned": _lock("Aligned"),
        "sketch.dimension.lock_horizontal": _lock("Horizontal"),
        "sketch.dimension.lock_vertical": _lock("Vertical"),
        "sketch.dimension.radius_diameter": (
            "Switches the circle or arc dimension being placed between radius and diameter.",
            "Use it from the dimension's right-click menu while dimensioning a circle or an arc. The value box then takes the other measure.",
            "Sketch Dimension",
            ("radius", "diameter"),
        ),
        "sketch.dimension.diametral": (
            "Dimensions a point's distance to a centreline as a diameter.",
            "Use it for a turned part drawn as a half section about its axis. The value shown is twice the distance to the centreline.",
            "Sketch Dimension",
            ("diameter", "centreline", "lathe"),
        ),
        "sketch.dimension.center_tangent": (
            "Measures to a circle's or an arc's centre, or to its tangent edge.",
            "Use it from the dimension's right-click menu while dimensioning to a circle or an arc. It sets which place on the curve the dimension measures to.",
            "Sketch Dimension",
            ("tangent dimension", "centre"),
        ),
        "sketch.toggle_driven": (
            "Makes the selected dimension driven, or driving again.",
            "Use it when a dimension over-constrains the sketch or should only be read. A driven dimension is shown in parentheses and drives nothing.",
            "Driven Dimension",
            ("reference dimension", "driving"),
        ),
        "parameters.change": (
            "Opens the parameters table: add, rename and edit user and model parameters.",
            "Use it to drive several sizes from one named value. A dimension's value box takes a parameter's name or an expression of it.",
            "Change Parameters",
            ("parameters", "variables", "expressions"),
        ),
        # -- modify tools -------------------------------------------------------------------------------
        "sketch.trim": (
            "Removes the piece of a curve up to the nearest curves crossing it.",
            "Use it to clear away overhanging ends after drawing crossing shapes. Press and drag across several pieces to trim them all.",
            "Trim",
            ("cut", "remove segment"),
        ),
        "sketch.extend": (
            "Lengthens a line or an arc from its nearer end to the next curve.",
            "Use it to close a gap between a curve and one it should meet. Click again to go on to the curve after that.",
            "Extend",
            ("lengthen", "stretch"),
        ),
        "sketch.break": (
            "Splits a curve where other curves cross it.",
            "Use it when one piece of a curve needs its own constraint or linetype. Shift-click to add more curves to break.",
            "Break",
            ("split", "divide"),
        ),
        "sketch.fillet": (
            "Rounds the corner between two curves with an arc.",
            "Use it to round sharp corners of a profile. Click both curves, type the radius or drag its handle, and press Enter; the radius carries to the next pair.",
            "Fillet",
            ("round corner", "radius"),
        ),
        "sketch.offset": (
            "Copies a chain of curves a distance to one side.",
            "Use it for walls of an even thickness or a seam allowance round an outline. Click a curve, type the distance or drag its handle, then OK.",
            "Offset",
            ("parallel copy", "seam allowance", "inset"),
        ),
        "sketch.offset.dialog": _dialog("Offset"),
        "sketch.offset.add_dimension": (
            "Puts a deleted offset dimension back on the selected offset.",
            "Use it when an offset's distance dimension was deleted and the offset should be sized again. Select the offset's badge first.",
            "",
            ("offset dimension",),
        ),
        "sketch.mirror": (
            "Copies curves mirrored about a straight line, each copy tied to its original.",
            "Use it to draw one half of a symmetric part and get the other half. Each copy keeps a Symmetry constraint with its original.",
            "Mirror",
            ("mirror", "symmetric copy", "flip"),
        ),
        "sketch.mirror.dialog": _dialog("Mirror"),
        "sketch.move": (
            "Moves or copies the selected entities: along, round a pivot, point to point or to a position.",
            "Use it to place geometry exactly or to make a copy of it. Drag the arrows or the ring, or type the values.",
            "Move/Copy",
            ("move", "copy", "rotate", "translate"),
        ),
        "sketch.move.dialog": _dialog("Move/Copy"),
        "sketch.scale": (
            "Scales the selected entities about a point by a factor.",
            "Use it to resize a drawing, such as an inserted outline, in one step. Dimensions given as plain numbers follow the new size.",
            "Scale",
            ("resize", "enlarge", "shrink"),
        ),
        "sketch.scale.dialog": _dialog("Scale"),
        "sketch.pattern.circular": (
            "Copies objects round a centre point, each copy tied to the original.",
            "Use it for bolt circles, spokes and other features repeated round a centre. Each copy stays tied to the original, so a change to the original reaches every copy.",
            "Circular Pattern",
            ("polar array", "radial pattern", "bolt circle"),
        ),
        "sketch.pattern.circular.dialog": _dialog("Circular Pattern"),
        "sketch.pattern.rectangular": (
            "Copies objects along one or two directions, each copy tied to the original.",
            "Use it for rows and grids of holes or stitches. Each copy stays tied to the original, so a change to the original reaches every copy.",
            "Rectangular Pattern",
            ("array", "grid pattern", "linear pattern"),
        ),
        "sketch.pattern.rectangular.dialog": _dialog("Rectangular Pattern"),
        # -- files --------------------------------------------------------------------------------------
        "sketch.insert_dxf": (
            "Inserts the curves of a DXF file into the active sketch, or a new sketch on a plane, as fixed geometry.",
            "Use it to bring in a drawing from another CAD program. Choose the file's units and where it goes; the curves arrive fixed so they keep their shape.",
            "Insert DXF",
            ("import dxf", "dxf", "cad drawing"),
        ),
        "sketch.insert_svg": (
            "Inserts the curves of an SVG file into a sketch, centred on its origin, as fixed geometry.",
            "Use it to bring in an outline drawn in a graphics program, such as a logo or a pattern piece. Set its size and turn before OK.",
            "Insert SVG",
            ("import svg", "svg", "vector graphics"),
        ),
        "sketch.export_dxf": (
            "Exports a sketch's curves as a DXF file.",
            "Use it to send a profile to a laser or plasma cutter or to another CAD program. Construction geometry goes on a layer of its own.",
            "Save As DXF",
            ("export dxf", "dxf", "cutting file"),
        ),
        "sketch.export_svg": (
            "Exports a sketch's curves as an SVG file at their true size in millimetres.",
            "Use it to send an outline to a vinyl or laser cutter that reads SVG. The file prints at the sketch's true size.",
            "",
            ("export svg", "svg", "vector file"),
        ),
    }
)
