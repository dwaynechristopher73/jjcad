"""Knowledge-base generator: writes the generated blocks of docs/kb from the app itself.

The KB files are hand-written Markdown with marked blocks::

    <!-- kb:generated start:NAME -->
    ...rewritten by this script...
    <!-- kb:generated end:NAME -->

Everything outside the markers is left alone. NAME is one of ``BLOCKS``
(``--list``), optionally with a parameter after a slash (``commands/sketch``:
the commands the sketch plugin owns).

The facts come from the app loaded headless: the six built-in plugins go
into a fresh ``Registry`` (no QApplication; the UI factories are stored,
never called), plus ``pyproject.toml``, ``jjcad.api``, the expression
evaluator, the file format and the test and tool folders. Nothing
machine-specific goes in (no installed versions, no paths outside the repo,
no dates), so the committed blocks read the same on every machine, which is
what ``tests/unit/test_kb_gen.py`` checks (``--check`` here). Volatile facts
("Last verified", installed versions) are hand-written by the routine in
docs/kb/UPDATE.md.

Usage, from the repo root inside .venv::

    python tools/kb_gen.py              rewrite every block of docs/kb/*.md
    python tools/kb_gen.py --check      exit 1 naming the stale blocks (fix: run without --check)
    python tools/kb_gen.py --list       the block names
    python tools/kb_gen.py --print NAME print one block
    python tools/kb_gen.py --versions   installed versions on this machine (never written to the KB)
    python tools/kb_gen.py --refs REV   the hand-written ``path:line`` references into files changed
                                        since REV (several spans, a span or "lines a-b" after the path, a
                                        test count named beside a test file), each with what the line
                                        reads now, what it read at REV and "moved: now line M" when that
                                        text sits elsewhere; a bare or partial path several changed files
                                        share is listed as ambiguous (UPDATE.md step 5; D8, decision 94)
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import re
import sys
import tomllib
from collections.abc import Callable
from functools import cached_property
from pathlib import Path
from typing import Any, NamedTuple

REPO = Path(__file__).resolve().parents[1]
KB_DIR = REPO / "docs" / "kb"
START = "<!-- kb:generated start:{name} -->"
END = "<!-- kb:generated end:{name} -->"
_MARKER = re.compile(r"^<!-- kb:generated (start|end):([A-Za-z0-9_./-]+) -->[ \t]*$", re.MULTILINE)
REFERENCE = "docs/research/fusion-sketcher-reference.md"
UNKNOWN = f"Unknown: check {REFERENCE}"

WEDGE_NAMES = {"n": "N (top)", "ne": "NE", "e": "E (right)", "se": "SE", "s": "S (bottom)", "sw": "SW", "w": "W (left)", "nw": "NW"}
CONTEXTS = (
    ("outside a sketch", ()),
    ("a sketch open, no tool running", ("sketch",)),
    ("a sketch tool running", ("sketch", "sketch_command")),
)


class KbGenError(Exception):
    """A block name nobody renders, or markers that do not pair up."""


# ---------------------------------------------------------------------------- the Fusion table
# command ID -> (Fusion equivalent with its source, label). The reference is
# docs/research/fusion-sketcher-reference.md (section numbers); a row that
# names no section is outside that document and stays UNCONFIRMED. Every
# registered command must have a row (tests/unit/test_kb_gen.py checks it).
FUSION_EQUIVALENTS: dict[str, tuple[str, str]] = {
    # shell
    "file.new": ("File > New Design, Ctrl+N (outside the sketcher reference)", "UNCONFIRMED"),
    "file.open": ("File > Open, Ctrl+O (outside the sketcher reference)", "UNCONFIRMED"),
    "file.save": ("Save, Ctrl+S (outside the sketcher reference)", "UNCONFIRMED"),
    "file.save_as": ("Save As under the Save button's arrow, as in Fusion (`jjcad/plugins/shell/__init__.py`, the Save dropdown comment)", "UNCONFIRMED"),
    "edit.undo": ("Undo, Ctrl+Z; the W wedge of the marking menu (§11, §12)", "FUSION-REFERENCE §11, §12"),
    "edit.redo": ("Redo, Ctrl+Y; the E wedge (§11, §12)", "FUSION-REFERENCE §11, §12"),
    "edit.repeat": ("Repeat <last command> at the N wedge (§12)", "FUSION-REFERENCE §12"),
    "edit.delete": ("Delete: the Del key and the context list; Fusion's S wedge outside a sketch is Sketch (§6.8, §11, §12; plan 1.2 keeps Delete on S)", "FUSION-REFERENCE §11, §12"),
    "view.layout_menu": (UNKNOWN + " (Fusion's panel show/hide is outside it)", "UNCONFIRMED"),
    "view.show_browser": (UNKNOWN + " (Fusion's Browser show/hide is outside it)", "UNCONFIRMED"),
    "view.show_command_panel": (UNKNOWN + " (Fusion's dialog panel has no show/hide in it)", "UNCONFIRMED"),
    "view.command_line": ("none: a JJ CAD addition, Fusion has only the S search (§16; plan departure 1)", "BUILT (JJ CAD addition)"),
    "view.reset_layout": ("Reset to Default Layout, which also brings a minimized Sketch Palette back (the departure 36 note in docs/PHASE2-PLAN.md, from an Autodesk staff forum answer); the rest of Fusion's layout handling is outside the reference", "UNCONFIRMED"),
    "help.shortcuts": (UNKNOWN + " (Fusion lists keys under Preferences; no list dialog in it)", "UNCONFIRMED"),
    "help.search": ("S: the command search, Fusion's shortcuts toolbox (§11)", "FUSION-REFERENCE §11"),
    "document.units": ("Change Active Units: hover Units under the Browser's Document Settings, its icon opens the dialog's Unit Type (Autodesk support, 'How to change units in Fusion'; outside the sketcher reference; chunk 6 X2, S118)", "UNCONFIRMED"),
    "app.profile_menu": ("the profile at the upper right corner, whose drop-down holds Preferences (Autodesk support, 'How to change units in Autodesk Fusion'; outside the sketcher reference; chunk 6b N26, decision 270); JJ CAD's menu has no account entries (scope S3)", "UNCONFIRMED"),
    "app.preferences": ("Preferences from the profile's drop-down: Default Units > Design, 'Default units for a new design', Apply, OK (Autodesk support, 'How to change units in Autodesk Fusion'; outside the sketcher reference; chunk 6b N26, decision 270, S136); Fusion's other pages are backlog A1", "UNCONFIRMED"),
    "sketch.insert_dxf": ("Insert > Insert DXF: Plane/Sketch, the file, Insert Mode, Units with the missing-units warning, X and Y Distance, the layers (Autodesk help [A2] [A3] [A5] in docs/research/chunk-6-dxf-svg-spec.md; outside the sketcher reference; chunk 6 X4, S123; Confirm rows DX1, DX8)", "UNCONFIRMED"),
    "sketch.insert_svg": ("Insert > Insert SVG: the file selection first, then the plane, face or active sketch, X Distance, Y Distance, Z Angle, Horizontal and Vertical Flip, Scale and the manipulator, the geometry centred on the sketch origin (Autodesk help [A6] [A7] in docs/research/chunk-6-dxf-svg-spec.md; outside the sketcher reference; chunk 6 X7, S137; Confirm rows DX15, DX19, DX21); Open of an .svg is a JJ CAD addition (DX22)", "UNCONFIRMED"),
    "sketch.export_svg": ("none: Fusion has no SVG export (Autodesk's file-format table [A10] in docs/research/chunk-6-dxf-svg-spec.md); File > Export SVG is a JJ CAD addition by the W3C's rules (chunk 6 X8, S139)", "BUILT (JJ CAD addition)"),
    "sketch.export_dxf": ("the Browser's right-click on a sketch > Export DXF: the unit (the design's), Visible Geometry's Points, Projected Geometry and Construction Geometry, then the save dialog (Autodesk help [A8] [A9] in docs/research/chunk-6-dxf-svg-spec.md); File > Export DXF and the R2010 or R12 choice are JJ CAD additions (chunk 6 X5, S130; Confirm rows DX10, DX13)", "UNCONFIRMED"),
    # viewer
    "view.fit": ("Fit on the navigation bar; the NE wedge is a JJ CAD placement (§12 lists no Fit wedge; U33)", "UNCONFIRMED (U33)"),
    "view.home": ("the ViewCube's Home (outside the reference); the NW wedge is a JJ CAD placement (U33)", "UNCONFIRMED (U33)"),
    "view.orbit": ("Orbit; F4 is Fusion's Inventor key preset (`jjcad/plugins/viewer/__init__.py`, the navigation comment)", "UNCONFIRMED"),
    "view.pan": ("Pan; F2 is Fusion's Inventor key preset (same comment)", "UNCONFIRMED"),
    "view.zoom": ("Zoom; F3 is Fusion's Inventor key preset (same comment)", "UNCONFIRMED"),
    "view.front": ("Front view; Ctrl+1 is SolidWorks' key, Fusion's default preset has none (`jjcad/plugins/viewer/__init__.py`, STANDARD_VIEWS)", "UNCONFIRMED"),
    "view.back": ("Back view; Ctrl+2 as above", "UNCONFIRMED"),
    "view.left": ("Left view; Ctrl+3 as above", "UNCONFIRMED"),
    "view.right": ("Right view; Ctrl+4 as above", "UNCONFIRMED"),
    "view.top": ("Top view; Ctrl+5 as above", "UNCONFIRMED"),
    "view.bottom": ("Bottom view; Ctrl+6 as above", "UNCONFIRMED"),
    "view.iso": ("Isometric (Home) view; Ctrl+7 as above", "UNCONFIRMED"),
    "select.clear": ("Esc: exits the tool, clears the selection, never leaves the sketch (§11, §14.1)", "FUSION-REFERENCE §11"),
    "select.select": ("the SELECT panel's Select, its icon lit while no tool runs (Autodesk's \"Selection in Fusion\": \"Selection is always active\"; decision 268); a click while a tool runs ends the tool as Esc does (Confirm row U102)", "UNCONFIRMED (U102)"),
    "select.window": ("Select > Window Selection, the default selection mode (Autodesk's \"Selection in Fusion\"; decision 268); Freeform and Paint selection are backlog P10", "UNCONFIRMED (U102)"),
    "view.benchmark": ("none: a JJ CAD development aid (the one-million-triangle benchmark, ROADMAP Phase 1)", "BUILT (JJ CAD addition)"),
    "view.fps": ("none: a JJ CAD development aid (the frame-rate readout)", "BUILT (JJ CAD addition)"),
    "view.look_at": ("Look At on a face (the Browser's right-click Look At, §1); as a ring item UNCONFIRMED (§12, U33)", "UNCONFIRMED (U33)"),
    "view.isolate": ("Isolate in the context list (§12); the SW wedge is a JJ CAD placement (U33)", "UNCONFIRMED (U33)"),
    "view.grid_settings": ("Grid Settings in the navigation bar's Grids and Snaps menu (§2.2; Autodesk's grid spacing article); the rest of that menu backlog P62", "FUSION-REFERENCE §2.2 (the dialog's details: U101)"),
    # solid (Phase 0 features, no on-screen control until Phase 4)
    "solid.box": ("Create > Box (Phase 4); today a command with no button: from the command search it makes a 40 x 20 x 10 mm box at once (Phase 2.5 item E3a), and a script gives it its sizes", "PLANNED: Phase 4"),
    "solid.fillet": ("Modify > Fillet (Phase 4); today a command with no button, run with its values by a script; from the command search it is refused in a sentence, having nothing picked", "PLANNED: Phase 4"),
    "parameters.set": ("a row of Change Parameters (reference 10.4) as a typed command for scripts and the MCP add-on (Phase 2.5 item E3a); no on-screen control of its own", "BUILT (JJ CAD addition)"),
    "parameters.rename": ("a row's Name cell in Change Parameters (reference 10.5) as a typed command (Phase 2.5 item E5a); the cell is its control", "BUILT (JJ CAD addition)"),
    "parameters.delete": ("Change Parameters' Delete (reference 10.5) as a typed command (Phase 2.5 item E5a); the dialog's button is its control", "BUILT (JJ CAD addition)"),
    "feature.delete": ("Fusion's timeline and Browser Delete on a feature; here a typed command for scripts (Phase 2.5 item E5a), its window control with Phase 4's timeline", "PLANNED: Phase 4 (the window's control)"),
    "feature.suppress": ("Fusion's timeline Suppress Features; here a typed command for scripts (Phase 2.5 item E5a), its window control with Phase 4's timeline", "PLANNED: Phase 4 (the window's control)"),
    # query (Phase 2.5 item E7): answered through Session.execute, no on-screen control
    "query.summary": ("none: a typed command for scripts, tests and the MCP add-on (Phase 2.5 item E7); it answers with data and has no window", "BUILT (JJ CAD addition)"),
    "query.measure": ("the Fusion API's BRepBody.getPhysicalProperties and bounding box, as the SPEC's E7 cites them (docs/specs/phase-2-5.md); a typed command with no window, its accuracy stated", "BUILT (JJ CAD addition)"),
    "query.snapshot": ("none: the state dump as a typed command (Phase 2.5 item E7)", "BUILT (JJ CAD addition)"),
    "query.diff": ("none: what changed between two snapshots (Phase 2.5 item E7)", "BUILT (JJ CAD addition)"),
    "history.list": ("none: the steps of the record of commands between two points (Phase 2.5 item E3b)", "BUILT (JJ CAD addition)"),
    "history.diff": ("none: the ids changed between two points of the record of commands (Phase 2.5 item E3b)", "BUILT (JJ CAD addition)"),
    # jobs (Phase 2.5 item E11): the work in worker processes, read and stopped through Session.execute
    "jobs.list": ("none: the jobs running in worker processes with their progress (Phase 2.5 item E11); Fusion's own display of an import's progress was not read (Confirm row U125)", "BUILT (JJ CAD addition)"),
    "file.recover": ("File > Recover Documents (ASM-RECOVER-DESIGN.htm: Open, Delete); in JJ CAD under the arrow beside Save, its app bar having no File menu, and offered at a launch that finds a copy (Confirm row U122)", "BUILT"),
    "recovery.list": ("none: the recovery copies as data (Phase 2.5 item E13); in the window, Recover Documents", "BUILT (JJ CAD addition)"),
    "recovery.open": ("Recover Documents > Open", "BUILT"),
    "recovery.delete": ("Recover Documents > Delete; it asks first (Confirm row U126)", "BUILT"),
    "jobs.cancel": ("none: stops a running job (Phase 2.5 item E11); in the window, the status bar's Cancel beside the progress (Confirm row U125)", "BUILT (JJ CAD addition)"),
    # sketch: entering and leaving
    "sketch.create": ("Create Sketch: Solid tab, first Create button; Fusion also has it on the S wedge outside a sketch, where JJ CAD keeps Delete (§1, §12; plan 1.2)", "FUSION-REFERENCE §1"),
    "sketch.finish": ("Finish Sketch at the right end of the Sketch tab in the accent colour; the S wedge while a sketch is open (§1, §12; plan 1.2)", "FUSION-REFERENCE §1"),
    "sketch.edit": ("Edit Sketch from the Browser's or the timeline's right-click (§1); double-click on the timeline icon is U2", "FUSION-REFERENCE §1 (double-click: UNCONFIRMED U2)"),
    "sketch.cancel_tool": ("the W wedge reads Cancel while a command runs (§12)", "FUSION-REFERENCE §12"),
    "sketch.ok_tool": ("the E wedge reads OK while a command runs (§12)", "FUSION-REFERENCE §12"),
    "sketch.accept": ("Enter commits the value and finishes the tool (§11)", "FUSION-REFERENCE §11"),
    "sketch.look_at": ("Look At in the Sketch Palette: the camera faces the sketch plane (§2.1)", "FUSION-REFERENCE §2.1"),
    "sketch.count_freedoms": ("none: a departure on Confirm row U143 (decision 469 (f)), Fusion counts a sketch's freedoms at each change; JJ CAD counts a piece too large to count then on the person's ask, in a worker (Phase 2.5 item E14, S203)", "BUILT (departure on Confirm row U143)"),
    "sketch.toggle_construction": ("Normal / Construction, X (§2.4, §11)", "FUSION-REFERENCE §2.4, §11"),
    "sketch.delete_coincident": ("Delete Coincident on a point's right-click (§12; §6.8 and §14.9)", "FUSION-REFERENCE §12"),
    "sketch.show_dimensions": ("the Browser's right-click Show Dimensions on a finished sketch (§1, the row added 2026-10-22)", "FUSION-REFERENCE §1"),
    "view.sketch_palette": ("none: Fusion's palette is minimized and expanded from its title bar, which JJ CAD has too; the View menu entry is a JJ CAD backup (plan departure 36 as changed)", "BUILT (JJ CAD addition, departure 36)"),
    # sketch: create tools
    "sketch.line": ("Line, L (§5.1)", "FUSION-REFERENCE §5.1"),
    "sketch.rectangle": ("2-Point Rectangle, R (§5.2; its constraint set U13)", "FUSION-REFERENCE §5.2"),
    "sketch.rectangle.3point": ("3-Point Rectangle (§5.2; constraint set U13)", "FUSION-REFERENCE §5.2"),
    "sketch.rectangle.center": ("Center Rectangle (§5.2; no symmetric constraint U13)", "FUSION-REFERENCE §5.2"),
    "sketch.circle": ("Center Diameter Circle, C (§5.3)", "FUSION-REFERENCE §5.3"),
    "sketch.circle.2point": ("2-Point Circle (§5.3)", "FUSION-REFERENCE §5.3"),
    "sketch.circle.3point": ("3-Point Circle (§5.3)", "FUSION-REFERENCE §5.3"),
    "sketch.circle.2tangent": ("2-Tangent Circle (§5.3); lines only, as Fusion's (decision 211; an arc or a circle refused, chunk 6b item N18)", "FUSION-REFERENCE §5.3 (lines only: decision 211)"),
    "sketch.circle.3tangent": ("3-Tangent Circle (§5.3); JJ CAD takes the circle nearest the picks (plan departure 14)", "FUSION-REFERENCE §5.3"),
    "sketch.arc": ("3-Point Arc (§5.4; live bulge U15)", "FUSION-REFERENCE §5.4"),
    "sketch.arc.center": ("Center Point Arc (§5.4; the sweep follows the cursor U15)", "FUSION-REFERENCE §5.4"),
    "sketch.arc.tangent": ("Tangent Arc (§5.4)", "FUSION-REFERENCE §5.4"),
    "sketch.polygon": ("Circumscribed Polygon (§5.5; one composite constraint U14; plan departures 7 and 20)", "FUSION-REFERENCE §5.5"),
    "sketch.polygon.inscribed": ("Inscribed Polygon (§5.5)", "FUSION-REFERENCE §5.5"),
    "sketch.polygon.edge": ("Edge Polygon (§5.5)", "FUSION-REFERENCE §5.5"),
    "sketch.ellipse": ("Ellipse (§5.6); JJ CAD adds construction half-axis lines (plan departure 6)", "FUSION-REFERENCE §5.6"),
    "sketch.slot": ("Center to Center Slot (§5.7)", "FUSION-REFERENCE §5.7"),
    "sketch.slot.overall": ("Overall Slot (§5.7)", "FUSION-REFERENCE §5.7"),
    "sketch.slot.center_point": ("Center Point Slot (§5.7)", "FUSION-REFERENCE §5.7"),
    "sketch.slot.3point_arc": ("3-Point Arc Slot (§5.7; one badge on the path arc, plan departure 21)", "FUSION-REFERENCE §5.7"),
    "sketch.slot.center_point_arc": ("Center Point Arc Slot (§5.7; plan departure 21)", "FUSION-REFERENCE §5.7"),
    "sketch.spline": ("Fit Point Spline (§5.8; Esc drops it, U16 confirmed 2026-10-20)", "FUSION-REFERENCE §5.8"),
    "sketch.spline.insert_fit_point": ("Insert Fit Point on a spline's right-click (§5.8; plan departure 28)", "FUSION-REFERENCE §5.8"),
    "sketch.spline.open_close": ("Close Spline / Open Spline on a spline's right-click (§5.8; plan departure 27)", "FUSION-REFERENCE §5.8"),
    "sketch.spline.comb": ("Toggle Curvature Display (§5.8); turning a comb on opens Setup Curvature Display (chunk 6b item N17, backlog P3)", "FUSION-REFERENCE §5.8"),
    "sketch.spline.comb_setup": ("Setup Curvature Display, its Density and Scale (§5.8; SKT-CREATE-SPLINES; Confirm row U99 for what Autodesk does not say)", "FUSION-REFERENCE §5.8; UNCONFIRMED U99"),
    "sketch.spline.curvature_handle": ("Activate / Deactivate Curvature Handle (§5.8; plan departure 26)", "FUSION-REFERENCE §5.8"),
    "sketch.point": ("Point (§5.10; Esc exits U16)", "FUSION-REFERENCE §5.10"),
    "sketch.text": ("Text, T (§5.11; literal string and height parameter, plan departures 9 and 32)", "FUSION-REFERENCE §5.11"),
    "sketch.text.dialog": ("the Text dialog (§5.11, SKT-REF-TEXT-DIALOG); JJ CAD shows it in the Command panel (plan departure 32)", "FUSION-REFERENCE §5.11"),
    "sketch.text.edit": ("Edit Text by double-click or right-click (§5.11 as changed 2026-10-21; plan departure 32(h))", "FUSION-REFERENCE §5.11"),
    "sketch.text.explode": ("Explode Text (§5.11); fixed lines and B-splines joined end to end (plan departure 10; backlog P18 built)", "FUSION-REFERENCE §5.11"),
    # sketch: dimensions and parameters
    "sketch.dimension": ("Sketch Dimension, D (§10.1)", "FUSION-REFERENCE §10.1"),
    "sketch.dimension.radius_diameter": ("right-click Radius / Diameter before the placement click (§10.1, §14.12)", "FUSION-REFERENCE §10.1"),
    "sketch.dimension.driven": ("right-click Driven / Driving before the placement click (§10.1, §10.3)", "FUSION-REFERENCE §10.1"),
    "sketch.dimension.center_tangent": ("right-click Pick Circle/Arc Tangent or Center before the placement click (§10.1)", "FUSION-REFERENCE §10.1"),
    "sketch.dimension.lock_aligned": ("right-click Aligned before the placement click (§10.1)", "FUSION-REFERENCE §10.1"),
    "sketch.dimension.lock_horizontal": ("right-click Horizontal before the placement click (§10.1)", "FUSION-REFERENCE §10.1"),
    "sketch.dimension.lock_vertical": ("right-click Vertical before the placement click (§10.1)", "FUSION-REFERENCE §10.1"),
    "sketch.dimension.diametral": ("right-click Diameter to centreline before the placement click (§10.1)", "FUSION-REFERENCE §10.1"),
    "sketch.toggle_driven": ("Toggle Driven / Toggle Driving on a dimension's right-click (§10.3, §12)", "FUSION-REFERENCE §10.3"),
    "sketch.dimension.set": ("a dimension's value box, Enter (§10.1, §10.4), as a typed command (Phase 2.5 item E5c)", "FUSION-REFERENCE §10.1"),
    "sketch.dimension.move": ("a dimension's text dragged and let go (§10.2), as a typed command (Phase 2.5 item E5c)", "FUSION-REFERENCE §10.2"),
    "sketch.drag": ("sketch geometry or a selected spline's handle dragged and let go (§6.9, §5.8), as a typed command (Phase 2.5 item E5e)", "FUSION-REFERENCE §6.9"),
    "sketch.linetype": ("the Sketch Palette's Linetype (§2.1), as a typed command (Phase 2.5 item E5e)", "FUSION-REFERENCE §2.1"),
    "sketch.option": ("a Sketch Palette check box (§2.1), as a typed command (Phase 2.5 item E5e)", "FUSION-REFERENCE §2.1"),
    "app.preferences.set": ("none: what Fusion's Preferences dialog, the Sketch Palette's preferences and Grid Settings save, as one typed command (Phase 2.5 item E5e)", "BUILT (JJ CAD addition, the typed form)"),
    "sketch.constraints.apply": ("none on screen: a proposed set of constraints applied as one undo step, the seam for AutoConstrain (backlog P39; Phase 2.5 item E5c)", "BUILT (JJ CAD addition)"),
    "parameters.change": ("Modify > Change Parameters (§10.5); Favorites, search, sort and CSV are backlog P12", "FUSION-REFERENCE §10.5"),
    # sketch: modify tools (chunk 5; §6)
    "sketch.fillet": ("Modify > Fillet (§6.1, §14.2): two curves, the Radius box or the radius handle, Enter; the radius carries to the next pair (U35); parallel lines and a corner point refused (U19); a dimension on a filleted line kept (chunk 5 decision 4; plan departure 44)", "FUSION-REFERENCE §6.1"),
    "sketch.trim": ("Modify > Trim, T (§6.2, §14.15): the piece to the nearest curves as drawn (chunk 5 decision 7), the cut ends joined by a point-on-curve coincident with its badge (U42, U46), a press-drag stroke; the red highlight is plan departure 39", "FUSION-REFERENCE §6.2"),
    "sketch.extend": ("Modify > Extend (§6.3): to another curve as drawn or a line's extension (U43), chaining on a second click (U20), an end joined point-to-point or on a fixed curve refused, a point-on-curve hold replaced (U45, chunk 5 decision 11)", "FUSION-REFERENCE §6.3"),
    "sketch.offset": ("Modify > Offset, O (§6.5, §14.13): the chain selected whole, One Side / Two Sides / Symmetric, the distance typed or dragged, the cursor's side and Flip, OK; the copies, the offset link's badge and the offset dimension; delete the badge to detach, the dimension to free the distance (U21, U36, U41); the dialog's layout is plan departure 42", "FUSION-REFERENCE §6.5"),
    "sketch.offset.dialog": ("The Offset dialog in the Command panel (§6.5; plan departure 42: the Text dialog's layout, OK and Cancel always in view)", "FUSION-REFERENCE §6.5"),
    "sketch.offset.add_dimension": ("Right-click an offset badge > Add Offset Dimension (§6.5): the deleted offset dimension put back", "FUSION-REFERENCE §6.5"),
    "sketch.scale": ("Modify > Scale (§6.6): Entities, Point (any point, the sketch origin included), Scale Factor typed or dragged by the grip, OK; the constraints among the selection kept, plain-number dimensions among them rescaled, an expression-driven one refused by name, the links to the rest the solve cannot keep dropped and named (U21, U39); the dialog's layout is plan departure 42", "FUSION-REFERENCE §6.6"),
    "sketch.scale.dialog": ("The Scale dialog in the Command panel (§6.6; plan departure 42: the Text dialog's layout, OK and Cancel always in view)", "FUSION-REFERENCE §6.6"),
    "sketch.move": ("Modify > Move/Copy (§6.7, §14.14): Move Object, Move Type (Free Move, Translate, Rotate, Point to Point, Point to Position), Set Pivot (any point, the sketch origin included), X Distance, Y Distance and Angle typed or dragged by the manipulator's arrows and ring, Create Copy, OK; Translate honours the constraints and slides when they hold it short, Rotate and a Free Move with a turn drop the links to the rest that forbid it and name them (U40, U65), a Fix among the selection goes with it (U64); the dialog's layout is plan departure 42", "FUSION-REFERENCE §6.7"),
    "sketch.move.dialog": ("The Move/Copy dialog in the Command panel (§6.7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)", "FUSION-REFERENCE §6.7"),
    "sketch.break": ("Modify > Break (§6.4): at the crossings with curves as drawn, Shift-click for several, broken by the next click or Enter (U47); a broken circle's arcs (U44)", "FUSION-REFERENCE §6.4"),
    # sketch: Mirror and the patterns (chunk 5; §7)
    "sketch.mirror": ("Create > Mirror (§7, §14.13): Objects, a straight Mirror Line (normal or construction; a curve refused), OK; each copy tied to its original by a Symmetry constraint with its badges, a spline by its points and handles, a text with Flip H (U37); deleting a copy removes its own Symmetry (U36); the dialog's layout is plan departure 42", "FUSION-REFERENCE §7"),
    "sketch.mirror.dialog": ("The Mirror dialog in the Command panel (§7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)", "FUSION-REFERENCE §7"),
    "sketch.pattern.rectangular": ("Create > Rectangular Pattern (§7, §14.13): Objects, Direction 1 and 2 (the sketch axes or a picked line, Direction 2 perpendicular to a picked Direction 1), Distance Type Extent or Spacing, per direction Quantity, Distance and One Direction or Symmetric, a check box at each copy (U38), OK; the copies tied to the seed by one pattern constraint with its badge beside the seed (U55 to U57, U60, U62, U63); double-click the badge to edit; the dialog's layout is plan departure 42, the cap plan departure 43", "FUSION-REFERENCE §7"),
    "sketch.pattern.rectangular.dialog": ("The Rectangular Pattern dialog in the Command panel (§7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)", "FUSION-REFERENCE §7"),
    "sketch.pattern.circular": ("Create > Circular Pattern (§7, §14.13): Objects, Center Point (any point, the sketch origin included), Angular Spacing Full / Angle / Symmetric, Quantity, Total Angle, a check box at each copy (U38), OK; the copies tied to the seed by one pattern constraint with its badge at the centre (U55 to U57, U60, U61, U63); double-click the badge to edit; the dialog's layout is plan departure 42, the cap plan departure 43", "FUSION-REFERENCE §7"),
    "sketch.pattern.circular.dialog": ("The Circular Pattern dialog in the Command panel (§7; plan departure 42: the Text dialog's layout, OK and Cancel always in view)", "FUSION-REFERENCE §7"),
    # sketch: constraints (§9.2 table; no default keys §11)
    "sketch.constraint.horizontal_vertical": ("Horizontal/Vertical, one tool, the nearer axis (§9.2, §14.10)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.coincident": ("Coincident (§9.2)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.tangent": ("Tangent (§9.2)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.equal": ("Equal, the first pick's size (§9.2, §14.11)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.parallel": ("Parallel (§9.2)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.perpendicular": ("Perpendicular (§9.2)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.fix": ("Fix / UnFix (§9.2)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.midpoint": ("Midpoint (§9.2): a point and a line or an arc (arcs since chunk 6b item N19, backlog P5)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.concentric": ("Concentric (§9.2)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.collinear": ("Collinear (§9.2)", "FUSION-REFERENCE §9.2"),
    "sketch.constraint.curvature": ("Curvature, G2 (§9.2): spline to line and spline to arc only, spline to spline is backlog P2 (plan departure 19)", "FUSION-REFERENCE §9.2 (spline to spline: PLANNED, backlog P2)"),
    "sketch.constraint.symmetric": ("Symmetric (§9.2)", "FUSION-REFERENCE §9.2"),
}


# ---------------------------------------------------------------------------- the app, loaded headless
class Context:
    """Everything the renderers read, built once per run."""

    def __init__(self, repo: Path = REPO) -> None:
        self.repo = repo

    @cached_property
    def registry(self):
        from jjcad.core.plugins import PluginManager
        from jjcad.core.registry import Registry

        registry = Registry()
        PluginManager(registry).discover_builtin()  # the same order the app loads them in
        return registry

    @cached_property
    def pyproject(self) -> dict[str, Any]:
        return tomllib.loads((self.repo / "pyproject.toml").read_text(encoding="utf-8"))

    @cached_property
    def labels(self) -> dict[str, str]:
        return {spec.id: spec.label for spec in self.registry.commands()}

    @cached_property
    def tab_labels(self) -> dict[str, str]:
        return {t.id: t.label for t in self.registry.toolbar_tabs(None, context=None)}

    @cached_property
    def panel_place(self) -> dict[str, str]:
        """panel ID -> 'Tab > Panel'."""
        return {p.id: f"{self.tab_labels.get(p.tab, p.tab)} > {p.label}" for p in self.registry.panels()}

    @cached_property
    def reached_from(self) -> dict[str, list[str]]:
        """command ID -> where the user finds it (buttons, menus, wedges, lists, keys, aliases)."""
        reg = self.registry
        out: dict[str, list[str]] = {}

        def add(cid: str, text: str) -> None:
            out.setdefault(cid, []).append(text)

        for panel in reg.panels():
            place = self.panel_place[panel.id]
            named = named_panel(reg, panel)  # a toolbar tab's panel: its name opens the drop-down of all its tools (API 1.14)
            for item in reg.panel_items(panel.id):
                if item.menu_only:
                    add(item.command_id, f"{place}: the menu button (opens its menu only)")
                elif not named:
                    add(item.command_id, f"{place}: a button")
                elif item.dropdown:
                    if item.on_row:
                        add(item.command_id, f"{place}: an icon on the row")
                else:
                    add(item.command_id, f"{place}: {'an icon on the row and ' if item.on_row else ''}the panel's drop-down")
                for entry in item.dropdown:
                    if named:
                        add(entry, f"{place}: the panel's drop-down, {item.group_label or self.labels.get(item.command_id, item.command_id)} submenu")
                    else:
                        add(entry, f"{place}: the {self.labels.get(item.command_id, item.command_id)} button's menu")
        for tab in reg.toolbar_tabs(None, context=None):
            if tab.finish_command:
                add(tab.finish_command, f"the {tab.label} tab's right end (the finish button, accent colour)")
        for name, contexts in CONTEXTS:
            for wedge in reg.marking_menu_items(contexts):
                add(wedge.command_id, f"marking menu {WEDGE_NAMES[wedge.direction]} wedge, {name}")
            for entry in reg.marking_menu_list(contexts):
                when = f" when `{qualname(entry.when)}`" if entry.when is not None else ""
                add(entry.command_id, f"marking menu context list, {name}{when}")
        for alias, cid in reg.command_aliases().items():
            add(cid, f"command line alias `{alias}`")
        for cid, key in self.bound_keys.items():
            add(cid, f"key {key}")
        for dialog in reg.command_dialogs():
            add(dialog.command_id, "a command dialog in the Command panel (right dock)")
        return {cid: sorted(set(places)) for cid, places in out.items()}

    @cached_property
    def bindings(self) -> list[tuple[str, str, str]]:
        """(command ID, key text, conflict holder) in the host's binding order
        (``jjcad/ui/shortcuts.py``: registration order, first owner of a key wins)."""
        from PySide6.QtGui import QKeySequence

        out: list[tuple[str, str, str]] = []
        taken: dict[str, str] = {}
        for spec in self.registry.commands(registration_order=True):
            if not spec.shortcut:
                continue
            sequence = QKeySequence(spec.shortcut)
            key = sequence.toString(QKeySequence.SequenceFormat.PortableText)
            holder = taken.get(key, "")
            if not holder:
                taken[key] = spec.id
            out.append((spec.id, key, holder))
        return out

    @cached_property
    def bound_keys(self) -> dict[str, str]:
        return {cid: key for cid, key, holder in self.bindings if not holder}

    @cached_property
    def tool_by_command(self) -> dict[str, Any]:
        return {t.command_id: t for t in self.registry.sketch_tools()}

    def rel(self, path: Path | str) -> str:
        path = Path(path).resolve()
        try:
            return path.relative_to(self.repo).as_posix()
        except ValueError:
            return path.name  # never a path outside the repo

    def where(self, obj: Any) -> str:
        """``path:line`` of a callable or class in the repo, or ''."""
        try:
            target = inspect.unwrap(obj)
            if not (inspect.isclass(target) or inspect.isfunction(target) or inspect.ismethod(target)):
                target = type(target)
            file = inspect.getsourcefile(target)
            line = inspect.getsourcelines(target)[1]
        except (TypeError, OSError):
            return ""
        return f"{self.rel(file)}:{line}" if file else ""


def qualname(obj: Any) -> str:
    if obj is None:
        return ""
    return getattr(obj, "__qualname__", None) or getattr(obj, "__name__", None) or type(obj).__name__


def cell(text: Any) -> str:
    """One Markdown table cell: pipes escaped, newlines joined."""
    return str(text).replace("|", "\\|").replace("\r", "").replace("\n", " ").strip()


def table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(cell(h) for h in headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def first_doc_line(node_or_text: Any) -> str:
    """The first paragraph of a docstring, on one line. A class's own docstring
    only (nothing inherited from ``ABC`` or ``str``), and a dataclass's
    automatic one (``Name(field: type, ...)``) counts as none."""
    if isinstance(node_or_text, str):
        doc = node_or_text
    elif inspect.isclass(node_or_text):
        doc = node_or_text.__dict__.get("__doc__") or ""
        if doc.startswith(node_or_text.__name__ + "("):
            doc = ""
    else:
        doc = inspect.getdoc(node_or_text) or ""
    if not doc:
        return ""
    first = doc.strip().split("\n\n", 1)[0]
    return " ".join(first.split())


def module_doc(path: Path) -> str:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return ""
    return first_doc_line(ast.get_docstring(tree) or "")


def line_count(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines())


def py_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*.py") if "__pycache__" not in p.parts)


# ---------------------------------------------------------------------------- renderers
def render_module_map(ctx: Context, param: str = "") -> str:
    """Every module of the ``jjcad`` package: path, lines, first docstring line."""
    rows = [[f"`{ctx.rel(p)}`", line_count(p), module_doc(p) or "(no docstring)"] for p in py_files(ctx.repo / "jjcad")]
    total = sum(r[1] for r in rows)
    return table(["Module", "Lines", "What it is (first docstring line)"], rows) + f"\n\n{len(rows)} modules, {total} lines."


def render_dependencies(ctx: Context, param: str = "") -> str:
    """The pins declared in ``pyproject.toml`` (what a clean install resolves against)."""
    project = ctx.pyproject["project"]
    rows = [["Python", project["requires-python"], "`requires-python`"]]
    rows += [[dep.split(">")[0].split("=")[0].split("<")[0].strip(), dep, "`dependencies`"] for dep in project["dependencies"]]
    for extra, deps in project.get("optional-dependencies", {}).items():
        rows += [[dep.split(">")[0].split("=")[0].split("<")[0].strip(), dep, f"extra `{extra}`"] for dep in deps]
    rows += [[req.split(">")[0].strip(), req, "`build-system.requires`"] for req in ctx.pyproject["build-system"]["requires"]]
    note = "\n\nThe versions installed on a machine are read with `python tools/kb_gen.py --versions`; they are not written here, so this block reads the same everywhere."
    return table(["Package", "Constraint", "Where declared"], rows) + note


def render_pytest_options(ctx: Context, param: str = "") -> str:
    """``[tool.pytest.ini_options]`` from ``pyproject.toml``."""
    options = ctx.pyproject["tool"]["pytest"]["ini_options"]
    rows = [[f"`{key}`", f"`{value}`" if not isinstance(value, list) else "; ".join(f"`{v}`" for v in value)] for key, value in options.items()]
    return table(["Option", "Value"], rows)


def render_api_version(ctx: Context, param: str = "") -> str:
    import jjcad.api as api

    return f"`jjcad.api.API_VERSION` = `{api.API_VERSION}`, `API_MAJOR` = `{api.API_MAJOR}` (`jjcad/api/__init__.py`)."


def render_schema(ctx: Context, param: str = "") -> str:
    """The file format's schema version and its migration chain."""
    from jjcad.core import fileformat

    rows = []
    for old in sorted(fileformat.MIGRATIONS):
        fn = fileformat.MIGRATIONS[old]
        rows.append([f"{old} to {old + 1}", f"`{qualname(fn)}`", f"`{ctx.where(fn)}`", first_doc_line(fn) or "(no docstring)"])
    return f"`SCHEMA_VERSION` = {fileformat.SCHEMA_VERSION} (`jjcad/core/fileformat.py`).\n\n" + table(["Migration", "Function", "Where", "What it does"], rows)


def render_plugin_imports(ctx: Context, param: str = "") -> str:
    """Each built-in plug-in's import statements of JJ CAD outside ``jjcad.api`` and itself, and of OCP, by module
    (architecture rule 2, item E12: a built-in may import the core and the UI directly; what it does is listed here,
    read with ``ast``)."""
    rows = []
    for plugin in sorted(p for p in (ctx.repo / "jjcad" / "plugins").iterdir() if (p / "__init__.py").is_file()):
        counts: dict[str, int] = {}
        api = 0
        for path in sorted(plugin.rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                modules = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module else []
                for module in modules:
                    if module == "jjcad.api" or module.startswith("jjcad.api."):
                        api += 1
                    elif (module.startswith("jjcad.") and not module.startswith("jjcad.plugins")) or module == "OCP" or module.startswith("OCP."):
                        counts[module] = counts.get(module, 0) + 1
        listed = ", ".join(f"`{m}` {n}" for m, n in sorted(counts.items(), key=lambda item: (-item[1], item[0])))
        rows.append([f"`{plugin.name}`", api, sum(counts.values()), listed or "none"])
    return table(["Plug-in", "Imports of jjcad.api", "Other imports", "Those imports by module (statements)"], rows)


def render_api_exports(ctx: Context, param: str = "") -> str:
    """``jjcad.api.__all__`` with where each name comes from."""
    import jjcad.api as api

    rows = []
    for name in api.__all__:
        obj = getattr(api, name)
        origin = getattr(obj, "__module__", None) if inspect.isclass(obj) or inspect.isfunction(obj) else None
        if origin is None:
            origin = "jjcad.api" if name in ("API_VERSION", "API_MAJOR", "Plugin", "PluginContext") else _origin_of(obj)
        kind = "class" if inspect.isclass(obj) else "function" if inspect.isfunction(obj) else "module" if inspect.ismodule(obj) else type(obj).__name__
        doc = first_doc_line(obj) if (inspect.isclass(obj) or inspect.isfunction(obj)) else ""
        rows.append([f"`{name}`", kind, f"`{origin}`", doc])
    return table(["Name", "Kind", "Defined in", "First docstring line"], rows)


def _origin_of(obj: Any) -> str:
    import jjcad.core.expressions
    import jjcad.core.registry
    import jjcad.core.units
    import jjcad.kernel.shapes

    for module in (jjcad.core.registry, jjcad.core.units, jjcad.core.expressions, jjcad.kernel.shapes):
        for name, value in vars(module).items():
            if value is obj and not name.startswith("_"):
                return module.__name__
    return "jjcad.api"


def render_plugin_context(ctx: Context, param: str = "") -> str:
    """The methods of ``PluginContext`` and ``Plugin`` with their signatures."""
    from jjcad.api import Plugin, PluginContext

    rows = []
    for cls in (PluginContext, Plugin):
        for name, member in inspect.getmembers(cls, inspect.isfunction):
            if name.startswith("_"):
                continue
            rows.append([f"`{cls.__name__}.{name}`", f"`{inspect.signature(member)}`", first_doc_line(member) or "(no docstring)"])
    attrs = ", ".join(f"`{n}`" for n in ("name", "version", "api_major"))
    return table(["Method", "Signature", "First docstring line"], rows) + f"\n\n`Plugin` class attributes: {attrs}."


def render_registry_kinds(ctx: Context, param: str = "") -> str:
    """The spec dataclasses of ``jjcad.core.registry`` (what a plugin can register)."""
    import jjcad.core.registry as registry

    rows = []
    for name, cls in inspect.getmembers(registry, inspect.isclass):
        if cls.__module__ != registry.__name__ or not dataclasses.is_dataclass(cls):
            continue
        fields = ", ".join(f"`{f.name}`" for f in dataclasses.fields(cls))
        rows.append([f"`{name}`", fields, first_doc_line(cls) or "(no docstring; the fields say it)"])
    return table(["Spec", "Fields", "First docstring line"], rows)


def render_expression_functions(ctx: Context, param: str = "") -> str:
    """The evaluator's functions and units (``jjcad/core/expressions.py``)."""
    from jjcad.core import expressions

    rows = []
    for name, (arities, _fn) in expressions.FUNCTIONS.items():
        arities = tuple(arities)
        if len(arities) == 1:
            count = str(arities[0])
        elif arities == tuple(range(arities[0], arities[-1] + 1)):
            count = f"{arities[0]} to {arities[-1]}"
        else:
            count = " or ".join(str(a) for a in arities)
        rows.append([f"`{name}`", count])
    units = [[f"`{name}`", kind, factor] for name, (kind, factor) in expressions.UNITS.items()]
    return "Functions (name, number of arguments):\n\n" + table(["Function", "Arguments"], rows) + "\n\nUnits (the factor is to millimetres for a length, to degrees for an angle):\n\n" + table(["Unit", "Kind", "Factor"], units)


def render_workspaces(ctx: Context, param: str = "") -> str:
    rows = [[w.label, f"`{w.id}`", "yes" if w.enabled else "no (greyed; a later phase)", w.order, w.owner] for w in ctx.registry.workspaces()]
    return table(["Workspace", "ID", "Enabled", "Order", "Owner"], rows)


def named_panel(reg, panel) -> bool:
    """A toolbar tab's panel, whose name opens the drop-down of all its tools (API 1.14); the app bar's panels have no
    names and keep each button's own menu."""
    return any(tab.id == panel.tab and tab.workspace for tab in reg.toolbar_tabs(None, context=None))


def _button_rows(ctx: Context, panel_id: str) -> list[list[Any]]:
    reg = ctx.registry
    rows = []
    named = any(named_panel(reg, panel) for panel in reg.panels() if panel.id == panel_id)
    for item in reg.panel_items(panel_id):
        spec = reg.command(item.command_id)
        key = ctx.bound_keys.get(spec.id, "")
        if item.menu_only:
            kind = "menu button (opens its menu only)"
        elif not named:
            kind = "button"
        else:
            where = "icon on the row; the panel's drop-down" if item.on_row else "the panel's drop-down only"
            kind = f"{where} ({item.group_label or spec.label} submenu)" if item.dropdown else where
        entries = []
        for cid in item.dropdown:
            entry = reg.command(cid)
            mark = " (toggle, shows a tick)" if entry.checked is not None else ""
            ekey = f" {ctx.bound_keys[cid]}" if cid in ctx.bound_keys else ""
            entries.append(f"{entry.label}{ekey}{mark}")
        rows.append([spec.label, f"`{spec.id}`", kind, key, "; ".join(entries), spec.tooltip])
    return rows


def render_app_bar(ctx: Context, param: str = "") -> str:
    """The application bar: the panels of the two app-bar pseudo-tabs, left to right."""
    reg = ctx.registry
    parts = []
    for tab in reg.toolbar_tabs("", context=None):
        for panel in reg.panels(tab.id):
            parts.append(f"**{panel.label}** panel (`{panel.id}`, {tab.label}):\n\n" + table(["Button", "Command", "Kind", "Key", "Menu entries", "Tooltip"], _button_rows(ctx, panel.id)))
    return "\n\n".join(parts)


def render_toolbar_tabs(ctx: Context, param: str = "") -> str:
    """The Design workspace's toolbar: tabs, panels and buttons; then the contextual tabs."""
    reg = ctx.registry
    parts = []
    for workspace in reg.workspaces():
        tabs = reg.toolbar_tabs(workspace.id)
        contextual = [t for t in reg.toolbar_tabs(workspace.id, context=None) if t.context]
        if not tabs and not contextual:
            parts.append(f"**{workspace.label}** workspace: no toolbar tabs registered.")
            continue
        for tab in tabs + contextual:
            head = f"**{tab.label}** tab (`{tab.id}`, {workspace.label})"
            if tab.context:
                head += f": contextual, shown alone while `Session.mode` is `{tab.context}`; finish button {ctx.labels.get(tab.finish_command, tab.finish_command)} (`{tab.finish_command}`) at its right end"
            panels = reg.panels(tab.id)
            if not panels:
                parts.append(head + ": no panels yet.")
                continue
            body = []
            for panel in panels:
                rows = _button_rows(ctx, panel.id)
                body.append(f"*{panel.label}* panel (`{panel.id}`): " + ("no buttons yet." if not rows else "\n\n" + table(["Button", "Command", "Kind", "Key", "Menu entries", "Tooltip"], rows)))
            parts.append(head + "\n\n" + "\n\n".join(body))
    return "\n\n".join(parts)


def render_regions(ctx: Context, param: str = "") -> str:
    """Every registered region by slot (``SLOTS`` order), with its factory."""
    from jjcad.core.registry import SLOTS

    rows = []
    for slot in SLOTS:
        regions = ctx.registry.regions(slot)
        if not regions:
            rows.append([f"`{slot}`", "(empty)", "", "", ""])
        for r in regions:
            rows.append([f"`{slot}`", r.label, f"`{r.id}`", r.owner, f"`{qualname(r.factory)}` (`{ctx.where(r.factory)}`)"])
    decorations = [[f"`{d.id}`", d.owner, f"`{qualname(d.factory)}` (`{ctx.where(d.factory)}`)", d.order] for d in ctx.registry.view_decorations()]
    overlays = [[f"`{o.id}`", o.owner, f"`{qualname(o.painter_factory)}` (`{ctx.where(o.painter_factory)}`)", o.order] for o in ctx.registry.canvas_overlays()]
    return (
        table(["Slot", "Region", "ID", "Owner", "Factory"], rows)
        + "\n\nView decorations (drawn inside the 3D view):\n\n" + table(["ID", "Owner", "Factory", "Order"], decorations)
        + "\n\nCanvas overlays (painted over the canvas each frame):\n\n" + table(["ID", "Owner", "Painter", "Order"], overlays)
    )


def render_command_dialogs(ctx: Context, param: str = "") -> str:
    rows = []
    for spec in ctx.registry.command_dialogs():
        cid = spec.command_id
        rows.append([ctx.labels.get(cid, cid), f"`{cid}`", spec.owner, f"`{qualname(spec.factory)}` (`{ctx.where(spec.factory)}`)"])
    return table(["Dialog", "Command", "Owner", "Factory"], rows)


def render_marking_menu(ctx: Context, param: str = "") -> str:
    """The eight wedges in each context, then the context lists."""
    reg = ctx.registry
    header = ["Wedge"] + [name for name, _ in CONTEXTS]
    rows = []
    for direction in WEDGE_NAMES:
        row = [WEDGE_NAMES[direction]]
        for _name, contexts in CONTEXTS:
            wedges = {w.direction: w for w in reg.marking_menu_items(contexts)}
            w = wedges.get(direction)
            row.append(f"{ctx.labels.get(w.command_id, w.command_id)} (`{w.command_id}`)" if w else "(empty)")
        rows.append(row)
    parts = ["Wedges (clockwise from the top; a later context overrides the wedge):\n\n" + table(header, rows)]
    for name, contexts in CONTEXTS:
        entries = reg.marking_menu_list(contexts)
        if not entries:
            parts.append(f"Context list, {name}: no entries.")
            continue
        erows = [[ctx.labels.get(e.command_id, e.command_id), f"`{e.command_id}`", f"`{qualname(e.when)}`" if e.when is not None else "always", e.context or "(default)"] for e in entries]
        parts.append(f"Context list under the ring, {name} (registration order; an entry whose condition returns False is left out):\n\n" + table(["Entry", "Command", "Shown when", "Registered for context"], erows))
    return "\n\n".join(parts)


def render_shortcuts(ctx: Context, param: str = "") -> str:
    """Every command with a key, in binding order (``jjcad/ui/shortcuts.py``: the first registration of a key wins)."""
    rows = []
    for cid, key, holder in ctx.bindings:
        spec = ctx.registry.command(cid)
        state = f"not bound: {holder} registered it first" if holder else "bound"
        rows.append([key, spec.label, f"`{cid}`", spec.category, spec.owner, state])
    return table(["Key", "Command", "ID", "Category", "Owner", "State"], rows) + "\n\nKeys work anywhere in the window except inside a text field (`jjcad/ui/shortcuts.py`, `TextEntryGuard`)."


def render_aliases(ctx: Context, param: str = "") -> str:
    aliases = ctx.registry.command_aliases()
    rows = [[f"`{alias}`", ctx.labels.get(cid, cid), f"`{cid}`"] for alias, cid in sorted(aliases.items(), key=lambda item: (len(item[0]), item[0]))]
    return table(["Alias (any case)", "Runs", "Command"], rows)


def render_palette_options(ctx: Context, param: str = "") -> str:
    rows = [[o.order, o.label, f"`{o.id}`", o.owner, o.tooltip] for o in ctx.registry.palette_options()]
    return table(["Order", "Check box", "ID", "Owner", "Tooltip"], rows)


def render_feature_options(ctx: Context, param: str = "") -> str:
    """The sub-type groups (the palette's Feature Options and the Create panel's dropdowns)."""
    reg = ctx.registry
    groups = reg.tool_subtype_groups()
    parts = []
    for group in groups:
        rows = [[s.order, s.label, f"`{s.tool_id}`", f"`{reg.sketch_tool(s.tool_id).command_id}`"] for s in reg.tool_subtypes(group)]
        parts.append(f"Group `{group}`:\n\n" + table(["Order", "Feature Option", "Tool", "Command"], rows))
    return "\n\n".join(parts)


def render_sketch_tools(ctx: Context, param: str = "") -> str:
    rows = []
    for t in ctx.registry.sketch_tools():
        rows.append([f"`{t.tool_id}`", ctx.labels.get(t.command_id, t.command_id), f"`{t.command_id}`", "yes" if t.repeats else "no (one-shot)", f"`{qualname(t.handler_factory)}` (`{ctx.where(t.handler_factory)}`)", value_boxes(ctx, t.handler_factory)])
    return table(["Tool", "Command", "ID", "Repeats", "Handler", "Value boxes"], rows)


def value_boxes(ctx: Context, cls: Any) -> str:
    """The value boxes a tool class declares at class level (``FIELDS``, ``SECOND_FIELDS``, ``STAGE_FIELDS``)."""
    if not inspect.isclass(cls):
        return "none"

    def fmt(fields: Any) -> str:
        return ", ".join(f"{f.label} ({f.unit}{', ' + f.dimension_type if f.dimension_type else ', no dimension'})" for f in fields)

    parts = []
    fields = getattr(cls, "FIELDS", ())
    if fields:
        parts.append(fmt(fields))
    second = getattr(cls, "SECOND_FIELDS", ())
    if second:
        parts.append("then " + fmt(second))
    staged = getattr(cls, "STAGE_FIELDS", {})
    if staged:
        parts.append("; ".join(f"stage {stage}: {fmt(f)}" for stage, f in sorted(staged.items())))
    elif hasattr(cls, "LENGTH"):
        length = cls.LENGTH
        parts.append(f"set in `__init__` (`{ctx.where(cls.__init__)}`): stage 1 {length.label} ({length.unit}, {length.dimension_type}) and Angle, stage 2 Width")
    return "; ".join(parts) if parts else "none"


def render_snaps(ctx: Context, param: str = "") -> str:
    rows = []
    for s in sorted(ctx.registry.snaps(), key=lambda s: (("object", "tracking", "grid").index(s.finder.group), s.finder.order)):
        rows.append([s.finder.group, s.finder.order, f"`{s.id}`", s.owner, f"`{qualname(s.finder.finder)}` (`{ctx.where(s.finder.finder)}`)", first_doc_line(s.finder.finder)])
    return table(["Group", "Order", "Snap", "Owner", "Finder", "First docstring line"], rows) + "\n\nAn object snap wins over tracking, tracking over the grid; within a group the lower order wins (`jjcad/core/sketch/snaps.py`)."


def render_constraints(ctx: Context, param: str = "") -> str:
    rows = []
    for c in ctx.registry.sketch_constraints():
        s = c.spec
        steps = "; ".join(" or ".join(kinds) for kinds in s.steps)
        rows.append([s.label, f"`{c.type}`", f"`{c.command_id}`", s.badge or "(none)", steps, s.min_picks, "yes" if s.repeats_with_first else "no", s.tooltip])
    return table(["Tool", "Type", "Command", "Badge", "Picks accepted per step", "Min picks", "Further picks pair with the first", "Tooltip"], rows)


def render_dimension_types(ctx: Context, param: str = "") -> str:
    rows = [[d.spec.label, f"`{d.type}`", d.spec.unit, d.owner, f"`{qualname(d.spec.layout)}`"] for d in ctx.registry.sketch_dimensions()]
    return table(["Dimension", "Type", "Unit", "Owner", "Layout"], rows)


def render_entity_types(ctx: Context, param: str = "") -> str:
    rows = []
    for e in ctx.registry.sketch_entities():
        s = e.spec
        free = s.free_params if isinstance(s.free_params, int) else f"per entity (`{qualname(s.free_params)}`)"
        rows.append([f"`{e.type}`", s.prefix, f"`{s.cls.__name__}`", s.noun or "", ", ".join(s.roles) or ("per entity" if s.ends else "(its own ID)"), free, "no" if not s.is_curve else "yes", "yes" if s.closed else "no", "no" if not s.bounds_profiles else "yes"])
    return table(["Type", "ID prefix", "Class", "Noun", "Point roles", "Free parameters", "Curve", "Closed", "Bounds profiles"], rows)


def render_commands(ctx: Context, param: str = "") -> str:
    """One entry per registered command (``param``: an owner, to list that plugin's only)."""
    reg = ctx.registry
    parts = []
    for spec in reg.commands():
        if param and spec.owner != param:
            continue
        lines = [f"#### {spec.label} (`{spec.id}`)", ""]
        lines.append(f"- Category {spec.category}; owner `{spec.owner}`; callback `{qualname(spec.callback)}` (`{ctx.where(spec.callback)}`).")
        reached = ctx.reached_from.get(spec.id)
        lines.append("- Reached from: " + ("; ".join(reached) if reached else "no on-screen control (see the Fusion equivalent)") + ".")
        flags = []
        if spec.hidden:
            flags.append("hidden from the command search (lends its label to a menu entry)")
        if not spec.repeatable:
            flags.append("not repeated by Repeat Last")
        if spec.enabled is not None:
            flags.append(f"available when `{qualname(spec.enabled)}` says so")
        if spec.checked is not None:
            flags.append(f"a toggle; its tick reads `{qualname(spec.checked)}`")
        if spec.dynamic_label is not None:
            flags.append(f"label changes with the state (`{qualname(spec.dynamic_label)}`)")
        if flags:
            sentence = "; ".join(flags)
            lines.append("- " + sentence[0].upper() + sentence[1:] + ".")
        if spec.tooltip:
            lines.append(f"- Tooltip: {spec.tooltip}")
        tool = ctx.tool_by_command.get(spec.id)
        if tool is not None:
            lines.append(f"- Sketch tool `{tool.tool_id}`: handler `{qualname(tool.handler_factory)}` (`{ctx.where(tool.handler_factory)}`), {'repeats until Esc or Enter' if tool.repeats else 'one-shot'}; value boxes: {value_boxes(ctx, tool.handler_factory)}.")
        group = reg.subtype_group(tool.tool_id) if tool is not None else None
        if group:
            lines.append(f"- Feature Options group `{group}`.")
        equivalent, label = FUSION_EQUIVALENTS.get(spec.id, (UNKNOWN, "UNCONFIRMED"))
        lines.append(f"- Fusion equivalent: {equivalent}")
        lines.append(f"- Label: **{label}**")
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def render_parity_table(ctx: Context, param: str = "") -> str:
    """Every built command against its Fusion equivalent, with the label."""
    rows = []
    for spec in ctx.registry.commands():
        equivalent, label = FUSION_EQUIVALENTS.get(spec.id, (UNKNOWN, "UNCONFIRMED"))
        reached = ctx.reached_from.get(spec.id)
        rows.append([spec.label, f"`{spec.id}`", "; ".join(reached) if reached else "no on-screen control", equivalent, label])
    counts: dict[str, int] = {}
    for row in rows:
        head = row[4].split(" ")[0].rstrip(":")
        counts[head] = counts.get(head, 0) + 1
    summary = ", ".join(f"{n} {label}" for label, n in sorted(counts.items()))
    return table(["Command", "ID", "Reached from", "Fusion equivalent (source)", "Label"], rows) + f"\n\n{len(rows)} commands: {summary}."


def render_command_help(ctx: Context, param: str = "") -> str:
    """Every command's help record (Phase 2.5 item E17, decision 238): the Learn-more entries the tooltip's second
    stage links to, one per command under its anchor (``jjcad.core.registry.help_anchor``), sorted by id."""
    from jjcad.core.registry import help_anchor

    parts = []
    for spec in sorted(ctx.registry.commands(), key=lambda spec: spec.id):
        record = spec.help_record()
        key = f" Key: {record['shortcut']}." if record["shortcut"] else ""
        lines = [f'<a id="{help_anchor(spec.id)}"></a>', "", f"### {spec.label} (`{spec.id}`)", "", f"{record['one_liner'] or '(no help record)'}{key}", ""]
        if record["when_to_use"]:
            lines += [record["when_to_use"], ""]
        lines.append(f"- In Fusion: {record['fusion_equivalent'] or 'none (a JJ CAD addition)'}.")
        if record["synonyms"]:
            lines.append("- Also found as: " + ", ".join(record["synonyms"]) + ".")
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def render_scripts(ctx: Context, param: str = "") -> str:
    """Every script under ``tools/`` and the sample-file makers under ``tests/data``."""
    files = py_files(ctx.repo / "tools") + sorted((ctx.repo / "tests" / "data").glob("make_*.py")) + sorted(p for p in (ctx.repo / "tests" / "ui").glob("_*.py") if p.name != "__init__.py")
    rows = [[f"`{ctx.rel(p)}`", line_count(p), module_doc(p) or "(no docstring)"] for p in files]
    workflow = ctx.repo / ".github" / "workflows" / "tests.yml"
    rows.append([f"`{ctx.rel(workflow)}`", line_count(workflow), "GitHub Actions: the Windows test run (see 09-testing-and-verification.md)"])
    return table(["Script", "Lines", "What it is (first docstring line)"], rows)


def render_test_inventory(ctx: Context, param: str = "") -> str:
    """Every test module with its test count, and the modules that need a real OpenGL view."""
    rows = []
    total = 0
    for p in py_files(ctx.repo / "tests"):
        if not (p.name.startswith("test_") or p.name == "conftest.py"):
            continue
        tree = ast.parse(p.read_text(encoding="utf-8"))
        count = sum(1 for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"))
        total += count
        rows.append([f"`{ctx.rel(p)}`", count, module_doc(p) or "(no docstring)"])
    conftest = (ctx.repo / "tests" / "conftest.py").read_text(encoding="utf-8")
    match = re.search(r"GL_TEST_MODULES = (\(.*?\))", conftest, re.DOTALL)
    gl = ast.literal_eval(match.group(1)) if match else ()
    return (
        table(["Module", "Tests (def test_)", "What it is (first docstring line)"], rows)
        + f"\n\n{total} test functions in {len(rows)} modules (parametrised cases multiply them; the run's count is the one `pytest` prints).\n\n"
        + "Modules that need a real OpenGL view and must never skip on Windows (`tests/conftest.py`, `GL_TEST_MODULES`): " + ", ".join(f"`{m}`" for m in gl) + "."
    )


BLOCKS: dict[str, Callable[[Context, str], str]] = {
    "module-map": render_module_map,
    "dependencies": render_dependencies,
    "pytest-options": render_pytest_options,
    "api-version": render_api_version,
    "schema": render_schema,
    "api-exports": render_api_exports,
    "plugin-imports": render_plugin_imports,
    "plugin-context": render_plugin_context,
    "registry-kinds": render_registry_kinds,
    "expression-functions": render_expression_functions,
    "workspaces": render_workspaces,
    "app-bar": render_app_bar,
    "toolbar-tabs": render_toolbar_tabs,
    "regions": render_regions,
    "command-dialogs": render_command_dialogs,
    "marking-menu": render_marking_menu,
    "shortcuts": render_shortcuts,
    "aliases": render_aliases,
    "palette-options": render_palette_options,
    "feature-options": render_feature_options,
    "sketch-tools": render_sketch_tools,
    "snaps": render_snaps,
    "constraints": render_constraints,
    "dimension-types": render_dimension_types,
    "entity-types": render_entity_types,
    "commands": render_commands,
    "parity-table": render_parity_table,
    "command-help": render_command_help,
    "scripts": render_scripts,
    "test-inventory": render_test_inventory,
}


# ---------------------------------------------------------------------------- blocks in files
def render(name: str, ctx: Context) -> str:
    base, _, param = name.partition("/")
    try:
        fn = BLOCKS[base]
    except KeyError:
        raise KbGenError(f"No renderer for the block {name!r}; the known blocks are {', '.join(BLOCKS)}") from None
    return fn(ctx, param).rstrip("\n")


def block_spans(text: str) -> list[tuple[str, int, int]]:
    """``(name, body start, body end)`` for every block, in order: the body is
    what lies between the start marker's line and the end marker's line (it
    ends with its own newline, or is empty when the two markers are
    adjacent). Markers that do not pair up are refused."""
    spans: list[tuple[str, int, int]] = []
    open_name: str | None = None
    body_start = 0
    for match in _MARKER.finditer(text):
        kind, name = match.group(1), match.group(2)
        if kind == "start":
            if open_name is not None:
                raise KbGenError(f"Block {open_name!r} is not closed before {name!r} starts")
            open_name = name
            body_start = match.end() + 1 if text[match.end():match.end() + 1] == "\n" else match.end()
        else:
            if open_name != name:
                raise KbGenError(f"Block {name!r} ends without starting (open: {open_name!r})")
            spans.append((name, body_start, max(body_start, match.start())))
            open_name = None
    if open_name is not None:
        raise KbGenError(f"Block {open_name!r} is never closed")
    return spans


def blocks_in(text: str) -> list[str]:
    """The block names a file holds, in order."""
    return [name for name, _start, _end in block_spans(text)]


def rewrite_text(text: str, ctx: Context) -> tuple[str, list[str]]:
    """The text with every block regenerated, and the names of the blocks that
    changed. Only the bodies between the markers are replaced; the text
    before, between and after the blocks is copied through untouched."""
    changed: list[str] = []
    out: list[str] = []
    position = 0
    for name, body_start, body_end in block_spans(text):
        old = text[body_start:body_end]
        new = render(name, ctx) + "\n"
        if new != old:
            changed.append(name)
        out.append(text[position:body_start])
        out.append(new)
        position = body_end
    out.append(text[position:])
    return "".join(out), changed


def kb_files(folder: Path = KB_DIR) -> list[Path]:
    return sorted(folder.glob("*.md")) if folder.is_dir() else []


def check(paths: list[Path], ctx: Context) -> dict[Path, list[str]]:
    """path -> stale block names, for the paths that have any."""
    stale: dict[Path, list[str]] = {}
    for path in paths:
        _new, changed = rewrite_text(path.read_text(encoding="utf-8"), ctx)
        if changed:
            stale[path] = changed
    return stale


def rewrite(paths: list[Path], ctx: Context) -> dict[Path, list[str]]:
    """Rewrite the files in place; path -> the block names that changed."""
    changed_all: dict[Path, list[str]] = {}
    for path in paths:
        text = path.read_text(encoding="utf-8")
        new, changed = rewrite_text(text, ctx)
        if changed:
            path.write_text(new, encoding="utf-8", newline="\n")
            changed_all[path] = changed
    return changed_all


# ---------------------------------------------------------------------------- file:line references
# A hand-written citation: `jjcad/ui/app.py:56`, `app.py:42-53` (a bare name, matched to any changed
# file of that name; two changed files sharing it are reported as ambiguous) or
# `.github/workflows/tests.yml:15-24`; the line numbers were read at a commit and must be looked at
# again when the file changes (docs/kb/UPDATE.md, step 5). The forms session 8f fixed by hand (D8,
# decision 94) are read too: several spans in one citation (`path:12-20, 31-40`, `path:12, 40`), a span
# after a backticked path (`path`:a-b) and "lines a-b" or "line a" after the path in the same sentence,
# and a KB line naming a changed test file with "N tests" or "N passed" (a count to check again).
_PATH = r"(?P<path>[\w.-]+(?:/[\w.-]+)*\.[A-Za-z0-9]+)"
_SOURCE = r"(?P<path>[\w.-]+(?:/[\w.-]+)*\.(?:py|pyi|yml|yaml|json|toml|md|txt|ps1|cfg|ini|rst))"  # the prose forms: a source file, not `os.replace`
_SPAN = r"\d+(?:\s*(?:-|to)\s*\d+)?"
_SPANS = rf"(?P<spans>{_SPAN}(?:(?:,\s*|,?\s+and\s+){_SPAN})*)"
_REF = re.compile(rf"`{_PATH}:{_SPANS}`")
_REF_AFTER = re.compile(rf"`{_SOURCE}`:{_SPANS}")
_REF_PROSE = re.compile(rf"`{_SOURCE}`(?P<between>[^`.\n|]{{0,100}}?)\blines?\s+{_SPANS}")
_COUNT = re.compile(r"`(?P<path>(?:[\w.-]+/)*test_[\w.-]*\.py)`[^`\n]{0,80}?\b(?P<count>\d+ (?:tests|passed))\b")
_TEST_DEF = re.compile(r"^\s*(?:async\s+)?def\s+test_\w+", re.MULTILINE)


class LineReference(NamedTuple):
    """One ``path:line`` or ``path:first-last`` citation in the hand-written text
    (a NamedTuple, not a dataclass: the test loads this module from its file
    without a ``sys.modules`` entry, which a dataclass's string annotations need);
    with ``count`` set, a test count ("3 tests", "2 passed") named beside a test file instead of a line."""

    kb_line: int
    path: str  # as written: a repo path, or a bare file name
    first: int
    last: int
    kb_file: str = ""
    count: str = ""


def hand_written_text(text: str) -> str:
    """The text with every generated block's body blanked, line numbers kept
    (a citation inside a block regenerates with the block and is never listed)."""
    out: list[str] = []
    position = 0
    for _name, body_start, body_end in block_spans(text):
        out.append(text[position:body_start])
        out.append("\n" * text.count("\n", body_start, body_end))
        position = body_end
    out.append(text[position:])
    return "".join(out)


def _spans(text: str) -> list[tuple[int, int]]:
    """``"12-20, 31-40"``, ``"12, 40"``, ``"1, 2 and 4"`` or ``"40 to 48"`` as (first, last) pairs."""
    pairs = []
    for span in re.split(r",\s*|\s+and\s+", text):
        first, _, last = re.sub(r"\s*(?:-|to)\s*", "-", span.strip()).partition("-")
        if first:
            pairs.append((int(first), int(last or first)))
    return pairs


def line_references(text: str, kb_file: str = "") -> list[LineReference]:
    """Every line citation in the hand-written text, in order: the backticked ``path:spans`` form first, then a span
    after the path (``path``:a-b) and "lines a-b" after the path in the same sentence."""
    refs: list[LineReference] = []
    for kb_line, line in enumerate(hand_written_text(text).splitlines(), 1):
        for pattern in (_REF, _REF_AFTER, _REF_PROSE):
            for match in pattern.finditer(line):
                for first, last in _spans(match["spans"]):
                    refs.append(LineReference(kb_line, match["path"], first, last, kb_file))
    return refs


def count_references(text: str, kb_file: str = "") -> list[LineReference]:
    """Every KB line that names a test file beside a count ("3 tests", "2 passed"), as a reference with ``count`` set
    and no line: the count is checked again when the file changes."""
    refs: list[LineReference] = []
    for kb_line, line in enumerate(hand_written_text(text).splitlines(), 1):
        for match in _COUNT.finditer(line):
            refs.append(LineReference(kb_line, match["path"], 0, 0, kb_file, match["count"]))
    return refs


def candidates_for(ref_path: str, changed: list[str]) -> list[str]:
    """The changed repo paths a citation's path can mean: the path itself, a changed path ending in it (a partial
    path such as ``api/__init__.py`` for ``jjcad/api/__init__.py``), or any changed file of a bare name."""
    if ref_path in changed:
        return [ref_path]
    if "/" in ref_path:
        return sorted(c for c in changed if c.endswith("/" + ref_path))
    return sorted(c for c in changed if Path(c).name == ref_path)


def references_into(changed: list[str], kb_paths: list[Path], root: Path = REPO) -> list[LineReference]:
    """The citations of ``kb_paths`` that point into one of the ``changed``
    repo paths (``candidates_for``); the test counts after the line citations of each file."""
    changed = [c.replace("\\", "/") for c in changed]
    found: list[LineReference] = []
    for kb in kb_paths:
        rel = kb.relative_to(root).as_posix() if kb.is_absolute() and kb.is_relative_to(root) else kb.as_posix()
        text = kb.read_text(encoding="utf-8")
        for ref in line_references(text, rel) + count_references(text, rel):
            if candidates_for(ref.path, changed):
                found.append(ref)
    return found


def rev_lines(rev: str, path: str, root: Path = REPO) -> list[str] | None:
    """The file's lines at a revision (``git show REV:path``; the left side of a range ``A..B``); None when it did not
    exist there; a byte that is not UTF-8 is replaced, never an error."""
    import subprocess

    done = subprocess.run(["git", "show", f"{rev.split('..')[0]}:{path}"], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout.splitlines() if done.returncode == 0 else None


def _where_now(old: str, lines: list[str], first: int) -> str:
    """"moved: now line M" when the cited line's text at the revision sits elsewhere today (once), else nothing."""
    old = old.strip()
    if not old:
        return ""
    hits = [number for number, line in enumerate(lines, 1) if line.strip() == old and number != first]
    return f"  |  moved: now line {hits[0]}" if len(hits) == 1 else ("  |  moved: that text is at several lines now" if hits else "  |  moved: that text is gone")


def refs_report(changed: list[str], kb_paths: list[Path], root: Path = REPO, rev: str | None = None) -> str:
    """The review list: one line per citation into a changed file, with the
    KB line it sits on and what the cited source line reads now (the person
    re-checking the KB confirms it still says what the text claims); with
    ``rev``, the line's text at that revision beside it and, when today's
    line reads differently, where that text sits now, so a hand fix is
    mechanical. A test count shows today's number of test functions."""
    changed = [c.replace("\\", "/") for c in changed]
    found = references_into(changed, kb_paths, root)
    lines = [f"{len(changed)} changed file(s); {len(found)} reference(s) into them in the hand-written text:"]
    old_cache: dict[str, list[str] | None] = {}
    for ref in found:
        candidates = candidates_for(ref.path, changed)
        cited = f"`{ref.path}` {ref.count}" if ref.count else f"`{ref.path}:{_span_text(ref)}`"
        if len(candidates) > 1:
            kind = "a partial path" if "/" in ref.path else "a bare name"
            lines.append(f"  {ref.kb_file}:{ref.kb_line}  {cited}  ->  (ambiguous: {kind} {len(candidates)} changed files share: {', '.join(candidates)})")
            continue
        rel = candidates[0]
        source = root / rel
        if ref.count:
            if source.is_file():
                today = len(_TEST_DEF.findall(source.read_text(encoding="utf-8", errors="replace")))
                now = f"{today} test function(s) today" + (" (a run's count: run the file again)" if ref.count.endswith("passed") else "")
            else:
                now = "(the file is gone)"
            lines.append(f"  {ref.kb_file}:{ref.kb_line}  `{ref.path}` {ref.count}  ->  {now}")
            continue
        if not source.is_file():
            now, text = "(the file is gone)", []
        else:
            text = source.read_text(encoding="utf-8", errors="replace").splitlines()
            now = text[ref.first - 1].strip() if ref.first <= len(text) else f"(past the end: the file has {len(text)} lines)"
        was = ""
        if rev:
            if rel not in old_cache:
                old_cache[rel] = rev_lines(rev, rel, root)
            old = old_cache[rel]
            if old is None:
                was = f"  |  at {rev}: (no such file)"
            elif ref.first <= len(old):
                was = f"  |  at {rev}: {old[ref.first - 1].strip()}"
                if old[ref.first - 1].strip() != now:
                    was += _where_now(old[ref.first - 1], text, ref.first)
            else:
                was = f"  |  at {rev}: beyond its {len(old)} lines then"  # not "(past the end", which the docs-only gate reads as today's failure
        lines.append(f"  {ref.kb_file}:{ref.kb_line}  `{ref.path}:{_span_text(ref)}`  ->  {now}{was}")
    return "\n".join(lines)


def _span_text(ref: LineReference) -> str:
    return f"{ref.first}" if ref.last == ref.first else f"{ref.first}-{ref.last}"


def changed_files(revision: str) -> list[str]:
    """The repo paths ``git diff --name-only REVISION`` lists: what differs
    between that commit (or range) and the working tree."""
    import subprocess

    out = subprocess.run(["git", "diff", "--name-only", revision], cwd=REPO, capture_output=True, text=True, check=True).stdout
    return [line.strip() for line in out.splitlines() if line.strip()]


def installed_versions() -> list[tuple[str, str]]:
    from importlib import metadata

    out = []
    for dist in ("cadquery-ocp", "PySide6", "planegcs", "pytest", "pytest-qt", "pyautogui"):
        try:
            out.append((dist, metadata.version(dist)))
        except metadata.PackageNotFoundError:
            out.append((dist, "not installed"))
    return out


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--list" in argv:
        print("\n".join(BLOCKS))
        return 0
    if "--versions" in argv:
        print(f"Python {sys.version.split()[0]}")
        for dist, version in installed_versions():
            print(f"{dist} {version}")
        return 0
    if "--refs" in argv:
        rev = argv[argv.index("--refs") + 1]
        print(refs_report(changed_files(rev), kb_files(), REPO, rev=rev))
        return 0
    ctx = Context()
    if "--print" in argv:
        name = argv[argv.index("--print") + 1]
        print(render(name, ctx))
        return 0
    paths = [Path(a) for a in argv if not a.startswith("--")] or kb_files()
    if "--check" in argv:
        stale = check(paths, ctx)
        for path, names in stale.items():
            print(f"stale: {path.relative_to(REPO) if path.is_absolute() else path}: {', '.join(names)}")
        if stale:
            print("Run `python tools/kb_gen.py` to regenerate them, then commit.")
            return 1
        print(f"{len(paths)} file(s) checked, every generated block is fresh.")
        return 0
    changed = rewrite(paths, ctx)
    for path, names in changed.items():
        print(f"rewrote: {path.relative_to(REPO) if path.is_absolute() else path}: {', '.join(names)}")
    if not changed:
        print(f"{len(paths)} file(s), nothing to change.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
