"""Phase 2 chunk 5 hands-on check (``p2c5``), rebuilt to decision 47 (Dwayne, 2026-10-26; STATUS.md, chunk 5,
"Decisions 43 to 49"): the real mouse and keyboard; a screenshot of the view at every check, each with the expected
view written beside it in plain words; the script's pixel and OCR verdicts are a first pass only. A Claude Code session
opens every screenshot, writes what it sees and PASS or FAIL into a ``seen.json``, and ``--finalize`` writes the final
report from it; a view whose session verdict disagrees with the script's first pass is a FAIL that must be explained.

Steps 0 to 12 are docs/PHASE2-PLAN.md's paragraph "Hands-on steps (p2c5, replacing the list above)", decision 40 in
step 10, every check now a view. Dwayne's steps left unchecked on 2026-10-26 are explicit views: Break once on a fresh
crossed circle (step 3); the origin's cross with Center Point clicked (step 8); Rotate, OK, Ctrl+Z, Rotate's message
still readable 10 s after OK (decision 57), Translate and Create Copy by dragging the X arrow (step 10); a dimensioned
line and one pattern copy deleted (step 11); save, Ctrl+N, reopen (step 12). New: steps 13 to 18, a rough-handling pass
of each modify dialog (Offset, Mirror, Rectangular Pattern, Circular Pattern, Scale, Move/Copy), and step 19, a Mirror
of a line whose end lies on the mirror line's extension (fault 4, decision 51, U58 widened), undone, redone, saved and
reopened. After every modify dialog's OK, ``after_ok`` presses S, Esc, Ctrl+Z and Ctrl+Y and checks where the keyboard
went (decision 53). After every step: no new crash report (the launched app's data folder and
``%LOCALAPPDATA%\\JJCAD\\crashes``) and the app still running; a dead app stops the run. Decision 75's fixes (session
8f) keep the checks with the app: step 3 looks for its circle where the probe puts it (its centre snaps to the sketch
origin), step 7 expects the general over-constraint warning (decision 74), step 13 Offset's message at once (decision
65), step 15's K is a 6 mm circle (a 4 mm one is picked by its centre point, U23), step 19 counts only what lies on the
visible canvas and bridges a dashed line's gaps, the active selectors are looked for in the accent (decision 72) and
the copy check boxes' ticks are read through their see-through background (decision 73).

The app is launched without ``--sample`` and with the command line strip shown (``preferences.json``,
``show_command_line``), as Dwayne has it; at launch the canvas holds the keyboard (decision 53). Step 0 makes a new
document, opens a sketch on XY and zooms in; every later step draws its own geometry and takes it back with Ctrl+Z at
its start (steps 12 and 19 save and reopen theirs). The steps run in the order of ``ORDER``: each rough-handling pass
follows its tool's step, and step 19 comes last. The Confirm rows are reported NEEDS-HUMAN with "confirm against Fusion
if available, else accept the stated expectation". The probe (``JJCAD_HANDSON_RECTS``) only says where things are;
every first-pass verdict comes from the screenshots.

Run: ``python tools/handson_check.py --chunk p2c5`` (``--steps 13,14`` for some steps, step 0 always first;
the idle-input wait first, decision 215). It writes ``handson_out/p2c5/REPORT.md``, whose views' last two columns read "(to be read)", and
``views.json`` with every view. Then ``python tools/handson_check.py --chunk p2c5 --finalize <seen.json>`` (no app
launched) rewrites REPORT.md from the session's readings: ``{"<screenshot file name>": {"seen": "...", "verdict":
"PASS" or "FAIL", "why": "..."}}``.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import sys
import time
import traceback
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pyautogui
from PIL import Image

from handson import report
from handson.driver import (
    ACCENT,
    App,
    crop,
    fraction_near,
    fresh_out_dir,
    NOT_COMPARED,
    ocr_best,
    OUT_ROOT,
    OutsideApp,
    region_diff,
    Result,
    save_path,
    run_from_toolbar,
    start_input,
    stopped_by,
    text_matches,
    unguard_input,
    VIEWS,
)
from handson.p2c1 import RING_PX, _find_dialog, blue_near, coverage, is_sketch_blue, part_mask
from handson.p2c2 import circle_coverage, is_accent, is_badge_grey, is_hover, lattice_fraction, tick_state
from handson.p2c3 import answer_over_constrained
from handson.p2c4 import (
    ZOOM_NOTCHES,
    SketchRun as _P4Run,
    badge_drawn,
    count_in,
    count_near,
    dashed_coverage,
    draw_line,
    enter_line,
    is_amber_line,
    is_handle_amber,
    lines_between,
    mid,
    press,
    prompt_text,
    restore_window,
    samples_blue,
    short_match,
    typed,
    window_fits,
)

OUT_DIR = OUT_ROOT / "p2c5"
REPO = Path(__file__).resolve().parents[2]
USER_CRASHES = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "JJCAD" / "crashes"  # Dwayne's own app's reports (jjcad/core/logging_setup.py, app_data_dir)
PREFERENCES = {"show_command_line": True}  # the command line strip shown, as on Dwayne's PC (jjcad/core/preferences.py)
TITLE = "Phase 2 chunk 5 (p2c5)"
NATIVE_FILE_DIALOG = "a native file dialog: its path holds a new temporary folder each run and its list that folder's files, so no golden can hold it (S48)"
TO_BE_READ = "(to be read)"
ZOOM_FACTOR_PER_NOTCH = 1.15  # the canvas's zoom per wheel notch (jjcad/ui/viewer/scene.py, WHEEL_ZOOM_STEP)

STEPS = [
    (0, "S with the pointer on the canvas at launch opens the search box and Esc closes it (decision 53: at launch, with the command line strip shown, the canvas holds the keyboard); Ctrl+N for a new document (the app launched without --sample), the command line strip shown above the timeline; Create Sketch on XY, Snap to grid off (the palette box clear); zoom in 17 notches; a sketch is open (the status label reads Sketch1), every place the steps draw at on the canvas."),
    (1, "Trim: two crossing lines drawn; T; hovering the piece of one line past the crossing shows it in the highlight red while the rest stays sketch blue; the click removes that piece and the rest stays, the tool still running; two more crossing lines and a press-drag stroke across both: both pieces go; Esc ends Trim (U20), the stroke's message kept on the status bar (decision 85)."),
    (2, "Extend: a line short of another; hovering its end previews the extension in red; the click reaches the other line (sketch blue up to it); a second click reaches a third line beyond (U20); a line with nothing ahead gives a plain message."),
    (3, "Break (Dwayne's unchecked step: Break once on a fresh crossed circle): a circle crossed by a line; Break, one click on the circle (looked for where the probe puts it): two arcs (the entity count rises by one, a note) with the circle's pixels still drawn and 'Broke this circle into 2 pieces'; Break on a line that crosses nothing: refused with a message (U20)."),
    (4, "Fillet two corner lines, type 5, Enter: a 5 mm arc with two tangent badges and a radius dimension reading R5, the corner trimmed, the tool still running; click the next corner's two lines: that corner rounds at 5 mm at once; Enter ends the tool (U35), its message kept on the status bar (decision 77(c)); Fillet on two parallel lines: refused (U19); a click on a corner vertex: refused (U19)."),
    (5, "Click a rectangle's side, press O (the loop is the chain), One Side, cursor outside, type 3, OK: a loop 3 mm out, an offset dimension reading 3, one offset badge; after OK, S, Esc, Ctrl+Z and Ctrl+Y as decision 53 has them; double-click the dimension, type 4, Enter: it moves out; delete the badge: the dimension is gone, the loop stays; a construction line offsets too (U21)."),
    (6, "Draw a vertical construction line, select two circles, Mirror (the Mirror Line selector drawn pressed in the accent, decision 72), click the line, OK: mirrored circles with symmetry badges; after OK, S, Esc, Ctrl+Z, Ctrl+Y; drag an original: its mirror follows."),
    (7, "Select a circle, Rectangular Pattern, Spacing 20 and 15, 3 and 2, OK: six circles, one badge; untick one copy through the badge's dialog: five circles; after each OK, S, Esc, Ctrl+Z, Ctrl+Y; Ctrl+Z twice removes the pattern; Ctrl+Y brings it back (U38); D on the seed changes every copy; D on a copy is created driven after the general over-constraint warning (U55; decision 74: as Fusion's, no reason naming the pattern)."),
    (8, "Select a circle, Circular Pattern, click the Center Point selector (drawn pressed in the accent, decision 72) and the sketch origin as the centre (Dwayne's unchecked step: the origin's cross shows on hover, P20), Full, 6, OK: six circles round the origin, the badge at the origin; after OK, S, Esc, Ctrl+Z, Ctrl+Y."),
    (9, "Select a square, Scale, click its corner, 2, OK: twice the size about that corner; the dialog's fields read Entities, Point, Scale Factor (U21); after OK, S, Esc, Ctrl+Z, Ctrl+Y."),
    (10, "Select a rectangle, press M, Rotate, drag the ring about 30 degrees, OK: the rectangle turned, the status bar names the dropped constraints (U40) and still shows that message 10 s after OK (decision 57); after OK, S, Esc, Ctrl+Z (Dwayne's unchecked step: Rotate, OK, Ctrl+Z restores the rectangle), Ctrl+Y; Ctrl+Z; M, Free Move, Angle 30 and X Distance 10, OK: turned and shifted, the message naming the removed constraints (decision 40, U65); Ctrl+Z; M, Translate, X Distance 10, OK: moved 10 mm, the DOF label unchanged (Dwayne's unchecked step); Ctrl+Z; M, Translate, tick Create Copy, drag the X arrow: a copy, the original in place (Dwayne's unchecked step); after every OK, S, Esc, Ctrl+Z, Ctrl+Y."),
    (11, "Dimension a line, select the line, Del: the line, its dimension and its constraints are gone (U22; Dwayne's unchecked step); delete one copy of a pattern: the pattern badge goes and the other copies stay as free geometry (U36; Dwayne's unchecked step); after the pattern's OK, S, Esc, Ctrl+Z, Ctrl+Y."),
    (12, "Finish Sketch, Ctrl+S, Ctrl+N, Ctrl+O the file and edit the sketch (Dwayne's unchecked step: save, Ctrl+N, reopen): everything is there (the file's schema is 8, a note)."),
    (13, "Offset rough handling: a line and two circles (B, then C last); O with nothing selected; click C, then B (picked instead, though the click lands on the distance grip: decision 71), then C again ('1 curve' read by a person when the OCR cannot, KB B10); d in Offset position, OK; d1, OK (each explained at once as typed, decision 65, and refused at OK in plain English, the dialog open); 3 (the message line cleared); a click on the empty canvas, Ctrl+Z (C undone under the open dialog); click B, a click on the empty canvas, Del (B deleted); Esc; select the line, O, 3, OK: the line offset 3 mm; after OK, S, Esc, Ctrl+Z, Ctrl+Y; no crash at any point."),
    (14, "Mirror rough handling: a dashed vertical construction line and three circles (K, B, then C last); Mirror from the toolbar with nothing selected (Objects drawn pressed in the accent, decision 72); click B and C (2 selected), B again (1 selected); a click on the empty canvas, Ctrl+Z (C undone); click B, Del (B deleted); Esc; select K, Mirror, click the line, OK: K mirrored; after OK, S, Esc, Ctrl+Z, Ctrl+Y; no crash."),
    (15, "Rectangular Pattern rough handling: a 6 mm circle K and two 4 mm circles B and C (C last; K 6 mm so a click on its rim picks the circle, not its centre point, U23); Rectangular Pattern from the toolbar with nothing selected; click B and C, B again (one check box per instance, each copy's preview showing through the see-through boxes, decision 73); untick then re-tick a copy's check box; d and d1 in Quantity 1, Distance 1, Quantity 2 and Distance 2, each put back; a click on the empty canvas, Ctrl+Z (C undone); click B, Del; Esc; select K, Rectangular Pattern, OK: K patterned 3 x 3; after OK, S, Esc, Ctrl+Z, Ctrl+Y; no crash."),
    (16, "Circular Pattern rough handling, started from the S search: three small circles (K, B, then C last); S, 'circular', its row; click B and C; Center Point (drawn pressed in the accent, decision 72), the sketch origin (one check box per instance, not per copied circle); Objects, B again; untick then re-tick a copy; d and d1 in Quantity; Angular Spacing Angle; d and d1 in Total Angle, each put back; a click on the empty canvas, Ctrl+Z; click B, Del; Esc; select K, S, Circular Pattern, Center Point, the origin, OK: K patterned round the origin; after OK, S, Esc, Ctrl+Z, Ctrl+Y; no crash."),
    (17, "Scale rough handling, typed in the command line strip: a square and two circles (B, then C last); SC typed in the strip (Entities drawn pressed in the accent, decision 72); click B and C, B again; d and d1 in Scale Factor, put back; a click on the empty canvas, Ctrl+Z; click B, Del; Esc (the keyboard goes back to the strip, decision 53); SC typed again, the square's four sides, Point, its corner, 2, OK: the square twice the size; after OK the keyboard is in the strip: S types an s there and opens no search box; Ctrl+Z and Ctrl+Y from the canvas; no crash."),
    (18, "Move/Copy rough handling: a rectangle and two circles (B, then C last); M with nothing selected; click B and C, B again; d and d1 in X Distance, Y Distance and Angle, each put back; a click on the empty canvas, Ctrl+Z; click B, Del; Esc; M, the rectangle's four sides, Translate, X Distance 10, OK: the rectangle moved 10 mm; after OK, S, Esc, Ctrl+Z, Ctrl+Y; no crash."),
    (19, "Mirror of a line whose end lies on the mirror line's extension (fault 4, decision 51, U58 widened), typed in the command line strip: Finish Sketch, Ctrl+N, a new sketch on XY; a vertical construction line from (2.5, -25) to (2.5, 5) and a line from (2.5, 20), on its extension, to (-22.5, -5); MI typed in the strip, the line, Mirror Line, the construction line, OK: the copy is the line's mirror image, no joint at the shared end (a hollow free end), the DOF label unchanged; after OK the keyboard is in the strip; Ctrl+Z and Ctrl+Y: the sketch solves each time; Finish Sketch, Ctrl+S, Ctrl+N, Ctrl+O, edit the sketch: everything back and solved (looked for on the visible canvas only: at the file's own camera the dashed line's lower end lies under the navigation bar)."),
]
STEP_TEXT = dict(STEPS)
STEP_TITLES = {
    0: "New document and sketch", 1: "Trim", 2: "Extend", 3: "Break", 4: "Fillet", 5: "Offset", 6: "Mirror", 7: "Rectangular Pattern",
    8: "Circular Pattern", 9: "Scale", 10: "Move/Copy", 11: "Delete", 12: "Save and reopen", 13: "Offset, rough handling",
    14: "Mirror, rough handling", 15: "Rectangular Pattern, rough handling", 16: "Circular Pattern, rough handling",
    17: "Scale, rough handling (from the command line strip)", 18: "Move/Copy, rough handling",
    19: "Mirror of a line ending on the mirror line's extension, undo, redo, save and reopen",
}
ORDER = [0, 1, 2, 3, 4, 5, 13, 6, 14, 7, 15, 8, 16, 9, 17, 10, 18, 11, 12, 19]  # each rough pass after its tool's step; 12 needs 11's geometry; 19 opens its own document

U58_TEXT = "an original's end lying on the mirror line or on its extension gets no joint to its copy's end there; both stay hollow free ends (widened to the extension by decision 51)"
U72_TEXT = ("which control holds the keyboard when a command dialog opens and after it closes: the dialog while it is open, however it was started; after OK, Cancel or Esc the command line strip if the command "
            "was typed there, else the canvas; a draw command typed in the strip keeps the strip's keyboard; at launch the canvas holds the keyboard")
CONFIRM = [
    ("U20", 1, "Esc exits Trim; Extend chains on repeated clicks; Break needs crossing geometry"),
    ("U42", 1, "a trimmed or extended end is joined to the curve it stopped at by a point-on-curve coincident, drawn with its badge as any point-on-curve coincident is"),
    ("U46", 1, "an end held on a curve by a point-on-curve coincident shows that coincident's badge and keeps its hollow free-end dot"),
    ("U20", 2, "Esc exits Trim; Extend chains on repeated clicks; Break needs crossing geometry"),
    ("U43", 2, "Extend reaches a line's infinite extension (a virtual intersection), never an arc's, a circle's, an ellipse's or a spline's"),
    ("U45", 2, "Extend refuses an end joined point-to-point to anything (another curve's end, a point, a centre, the origin) and any end of a fixed curve, with a plain message; an end whose holds are only point-on-curve coincidents is extended, each of them replaced by one to the new target and named in the status bar"),
    ("U20", 3, "Esc exits Trim; Extend chains on repeated clicks; Break needs crossing geometry"),
    ("U44", 3, "a broken circle's arcs are joined end to end and each carries the circle's own constraints (Concentric, Equal, Fix), its diameter on the first, nothing added between them"),
    ("U47", 3, "Break's Shift-click set is broken by the next plain click together with the curve clicked, or by Enter, which then ends the tool"),
    ("U19", 4, "Fillet on two parallel lines is refused; a click on a corner vertex is refused"),
    ("U35", 4, "Fillet stays active; the radius carries to the next pair; Enter or Esc ends it; no titled dialog: the Radius box is on the canvas"),
    ("U48", 4, "the first radius Fillet offers is a fifth of the smaller curve, halved while it does not fit"),
    ("U49", 4, "while a fillet pair is pending, a click that is not on the radius grip does nothing; Enter makes the fillet, Esc drops it"),
    ("U50", 4, "the radius dimension's text sits just outside the arc on the line from the centre through the arc's middle"),
    ("U51", 4, "Fillet refuses a fixed curve with a plain message and changes nothing"),
    ("U21", 5, "a construction chain offsets too (first half)"),
    ("U41", 5, "the offset of an ellipse or a spline is a fit-point spline through equidistant points"),
    ("U52", 5, "an ellipse's or a spline's offset copy follows its source exactly and cannot be dragged on its own"),
    ("U53", 5, "an offset chain stops at a branch (three curve ends in one joint) and at a free end; a circle, an ellipse or a closed spline is a chain of one"),
    ("U54", 5, "the offset dimension runs between the first measurable source's middle and its copy, its text on that line; the offset badge sits midway between the chains at the chain's middle source (a quarter along a lone curve)"),
    ("U72", 5, U72_TEXT),
    ("U37", 6, "Mirror of a fit-point spline mirrors its fit points and handles as a spline; of a text, as a text with Flip H"),
    ("U58", 6, U58_TEXT),
    ("U59", 6, "Mirror copies only the joints among the objects (badge-less), no other constraint or dimension: the Symmetry holds each copy whole"),
    ("U75", 6, "one selector of a modify dialog is active at a time and is drawn pressed with the theme's accent (the background a checked toolbar button takes); the others are drawn as plain buttons"),
    ("U36", 7, "deleting any member of a pattern or offset group, copy or seed, removes that group's constraint and leaves the other copies as free geometry; one copy is hidden only through the pattern dialog's check boxes (U38); deleting a mirror copy removes its own symmetry constraint only"),
    ("U38", 7, "a pattern copy is suppressed by a check box drawn at the copy while the dialog is open, and the badge's double-click reopens the dialog with the values"),
    ("U55", 7, "a dimension whose references include a pattern copy's geometry is created driven, always, through the over-constraint warning; a constraint put on a copy is allowed and goes through the conflict and redundancy refusal like any other"),
    ("U56", 7, "dragging a pattern copy drags the seed and the whole pattern follows; the pattern's Distance, Quantity and angle stay as set"),
    ("U57", 7, "Symmetric counts every instance including the original in the Quantity, centred on the original, an even Quantity putting the extra copy on the positive side; Extent is the whole span, Spacing the gap between neighbours"),
    ("U60", 7, "the pattern dialogs open with Quantity 3 and Distance 10 mm in each direction, Distance Type Extent and Direction Type One Direction; the Circular Pattern with Angular Spacing Full, Quantity 3, and a Total Angle of 90 degrees once Angle or Symmetric is chosen"),
    ("U62", 7, "a negative Distance puts the copies the other way along that direction"),
    ("U63", 7, "the Rectangular Pattern badge sits beside the seed, the Circular Pattern badge at the centre point"),
    ("U71", 7, "while a command dialog needs more room than the Command panel has, the Sketch Palette collapses to its title bar alone and comes back expanded when the dialog closes (a palette the user minimized stays minimized), and the six modify dialogs take a tighter row pitch, so every row and OK and Cancel show at 1366 x 768 without scrolling"),
    ("U60", 8, "the pattern dialogs open with Quantity 3 and Distance 10 mm in each direction, Distance Type Extent and Direction Type One Direction; the Circular Pattern with Angular Spacing Full, Quantity 3, and a Total Angle of 90 degrees once Angle or Symmetric is chosen"),
    ("U61", 8, "a seed point lying on the circular pattern's centre has each copy's point joined to it there by a badge-less point-to-point coincident in place of the distance-and-angle tie; the pattern is made, not refused"),
    ("U63", 8, "the Rectangular Pattern badge sits beside the seed, the Circular Pattern badge at the centre point"),
    ("U21", 9, "Scale's fields read Entities, Point, Scale Factor (second half)"),
    ("U39", 9, "Scale rescales the plain-number dimensions among the selection with the geometry and refuses when an expression-driven one is among them, naming it"),
    ("U64", 9, "a Fix among a scaled or moved selection is kept: the fixed entity moves with the selection and holds its new place; a Fix on an entity outside the selection belongs to the rest and follows the drop rules"),
    ("U40", 10, "Rotate names the dropped constraints in the status bar; Translate drops none"),
    ("U64", 10, "a Fix among a scaled or moved selection is kept: the fixed entity moves with the selection and holds its new place (Scale, and Move/Copy's Translate, Free Move, Rotate, Point to Point and Point to Position; a Create Copy's copy keeps the Fix)"),
    ("U65", 10, "a Free Move whose angle is not zero drops the constraints that forbid the turn and keeps those among the selection, as Rotate does, the status bar naming what was removed; a Free Move with no turn honours the constraints and slides as Translate does"),
    ("U66", 10, "Point to Point and Point to Position honour the constraints and slide as Translate does: pure moves with no turn"),
    ("U67", 10, "the Move/Copy dialog's rows by move type: Free Move Set Pivot, X Distance, Y Distance and Angle; Translate X Distance and Y Distance; Rotate Set Pivot and Angle; Point to Point Origin Point and Target Point; Point to Position Origin Point, X Position and Y Position; Move Object, Move Type and Create Copy always"),
    ("U68", 10, "the default pivot is the centre of the box round the selection's points, and the manipulator sits at the pivot's image under the move, moving with the preview"),
    ("U69", 10, "a move that moves nothing is refused in plain English and commits no empty step"),
    ("U70", 10, "Create Copy copies the constraints and plain-number dimensions whose references are all among the selection, an offset link or a pattern only when everything it names is among the selection, and never the links to the rest; an expression-driven dimension stays on the original only and is named"),
    ("U22", 11, "deleting an entity removes its constraints and dimensions (first half)"),
    ("U36", 11, "deleting any member of a pattern or offset group, copy or seed, removes that group's constraint and leaves the other copies as free geometry; one copy is hidden only through the pattern dialog's check boxes (U38); deleting a mirror copy removes its own symmetry constraint only"),
    ("U38", 11, "a pattern copy is suppressed by a check box drawn at the copy while the dialog is open, and the badge's double-click reopens the dialog with the values"),
    ("U72", 17, U72_TEXT),
    ("U58", 19, U58_TEXT),
]
CONFIRM_TEXT = "confirm against Fusion if available, else accept the stated expectation"

# The status bar and dialog messages, read from the tests and the code (file and line beside each), never guessed.
MSG_TRIMMED_ONE = "Trimmed this line"  # tests/unit/sketch/test_modify_tools.py:38 (its start)
MSG_TRIMMED_TWO = "Trimmed 2 curves"  # tests/unit/sketch/test_modify_tools.py:63
MSG_EXTENDED = "Extended this line"  # tests/unit/sketch/test_modify_tools.py:73 and :92 (their start)
MSG_NOTHING_AHEAD = "The line's extension meets no other curve, so there is nothing to extend to"  # tests/unit/sketch/test_modify_tools.py:77
MSG_BROKE = "Broke this circle into 2 pieces"  # jjcad/core/sketch/editor.py:547 (f"Broke {what} into {pieces} pieces"); test_modify_tools.py:105 has 4 pieces; STATUS.md F4
MSG_NOWHERE_TO_BREAK = "This line crosses no other curve, so there is nowhere to break it"  # tests/unit/sketch/test_modify_tools.py:109; editor.py:545
MSG_PARALLEL = "Two parallel lines cannot be filleted"  # tests/unit/sketch/test_fillet.py:117; geometry2d.py:500
MSG_CORNER = "Fillet rounds the corner between two curves: click each of the two curves, not the corner point"  # tests/unit/sketch/test_fillet.py:119; modify.py:522
MSG_FILLETED = "with a 5 mm radius"  # tests/unit/sketch/test_fillet.py:147
MSG_OFFSET_LOOP = "Offset this line's chain of 4 curves by 3 mm"  # tests/unit/sketch/test_offset.py:65 (5 mm there; editor.py:618-621)
MSG_OFFSET_LINE = "Offset this line by 3 mm"  # editor.py:618-621; the form of tests/unit/sketch/test_offset.py:219 ("Offset this circle by 3 mm")
MSG_MIRRORED = "Mirrored 2 objects about the mirror line"  # editor.py:656; the form of tests/unit/sketch/test_mirror.py:70
MSG_MIRRORED_ONE = "Mirrored this {what} about the mirror line"  # editor.py:655-656: one object is named, describe_entities' "this line", "this circle"
MSG_PATTERN = "Made 5 copies of this circle"  # tests/unit/sketch/test_pattern.py:74 (its start)
MSG_MADE = "Made {n} copies of this circle in a {kind} pattern"  # editor.py:691; tests/unit/sketch/test_pattern.py:74
MSG_SCALED = "Scaled 4 objects by 2 about this line"  # tests/unit/sketch/test_scale.py:45 (its start); editor.py:752
MSG_ROTATED = "Rotated 4 objects"  # tests/unit/sketch/test_move.py:93; tests/ui/sketch/test_sketch_chunk5_status.py:75
MSG_FREE_MOVE = "Moved 4 objects 10 mm along X and 0 mm along Y, turned 30 degrees about the centre of the selection"  # the form of tests/unit/sketch/test_move.py:207
MSG_REMOVED = "removed the Horizontal constraints"  # tests/unit/sketch/test_move.py:93
MSG_TRANSLATED = "Moved 4 objects 10 mm along X and 0 mm along Y"  # editor.py:829 and :851 (the shift words); the start of tests/unit/sketch/test_move.py:207's form
MSG_COPIED = "Copied 4 objects"  # tests/ui/sketch/test_sketch_chunk5_move.py:105; tests/unit/sketch/test_move.py:163
MSG_NOT_A_NAME = "{name} is not a parameter or dimension name"  # jjcad/core/expressions.py:467; tests/unit/sketch/test_modify_tool_fields.py:42 and :49
MSG_QUANTITY = "Quantity must be a whole number"  # jjcad/plugins/sketch/pattern_tools.py:379 (_count: "d" and "d1" are not numbers)
MSG_CANNOT_SOLVE = "cannot be solved"  # jjcad/core/sketch/describe.py:259-260 (report_message, a failed solve)

DIALOG_TITLES = {
    "offset_dialog": "Offset dialog", "mirror_dialog": "Mirror dialog", "pattern_rectangular_dialog": "Rectangular Pattern dialog",
    "pattern_circular_dialog": "Circular Pattern dialog", "scale_dialog": "Scale dialog", "move_dialog": "Move/Copy dialog",
}

# Where the steps draw (sketch mm): with the strip shown the canvas is about 30 px shorter than in the earlier runs, so
# step 0 checks that each of these lies on the canvas, clear of the navigation bar and the ViewCube.
EXTENT_POINTS = [(-85.0, -45.0), (-70.0, -55.0), (-60.0, -55.0), (-45.0, -52.0), (-80.0, -27.5), (52.5, 2.5), (45.0, 22.5), (2.5, 30.0), (2.5, -30.0), (-62.5, -27.5), (25.0, -22.5)]


# ---------------------------------------------------------------------------
# pixel predicates (theme colours from jjcad/ui/theme.py, as they land on screen)
# ---------------------------------------------------------------------------


def is_text_white(c) -> bool:
    """A dimension label's glyph pixels (SKETCH_DIMENSION_TEXT (216, 216, 216)), apart from a badge's grey (190)."""
    return min(c[:3]) >= 200


def is_trim_red(c) -> bool:
    """The trim and extend highlight (SKETCH_TRIM_HIGHLIGHT, (230, 80, 80)), drawn 3 px wide (the UI test's measure)."""
    r, g, b = c[:3]
    return r >= 170 and r > g + 70 and r > b + 70


def blue_or_red(c) -> bool:
    return is_sketch_blue(c) or is_trim_red(c)


def drawn_curve(c) -> bool:
    """A curve drawn in the sketch blue or in the selection colour (a dialog's objects are selected)."""
    return is_sketch_blue(c) or is_accent(c)


def red_near(shot, origin, point, radius: int = 2) -> bool:
    return blue_near(shot, origin, point, radius, is_trim_red)


def changed_pixels(a: Image.Image, b: Image.Image, tol: int = 40) -> int:
    """How many pixels differ by more than ``tol`` in some channel between two crops of the same screen area."""
    w, h = min(a.width, b.width), min(a.height, b.height)
    if w <= 0 or h <= 0:
        return 0
    x = np.asarray(a.convert("RGB").crop((0, 0, w, h)), dtype=np.int16)
    y = np.asarray(b.convert("RGB").crop((0, 0, w, h)), dtype=np.int16)
    return int((np.abs(x - y).max(axis=2) > tol).sum())


def copy_tick_state(shot, origin, rect) -> str:
    """A pattern copy's check box through its see-through background (decision 73): the curves under the box (the
    copy's own rim, a made copy in the badge's dialog, a neighbour's preview) now show inside it, and ``tick_state``
    counts their sketch blue, selection or hover colour as a tick. Here the tick is looked for inside the indicator
    only (5 px in from the box's corner, clear of its outline and of a neighbour's tick 14 px away) and only in pixels
    brighter than 100 whose blue does not lead their red by more than 30 (the glyph's grey and ClearType fringes,
    measured on session 8c's step 7, 15 and 16 views; a blue curve and its anti-aliasing always lead by more); the
    empty box is its dark outline, as for ``tick_state``. Since chunk 6b item N25 the box is a 16 px square drawn by
    the app (decision 127: a light square and tick on a dark edge), the square's sides 2 and 13 px in, so the tick is
    looked for 5 to 11 px in, clear of the sides."""
    x, y, w, h = rect
    inner = crop(shot, origin, [x + 5, y + 5, 7, 6] if w <= 18 else [x + 5, y + 5, 13, h - 10]).convert("RGB")  # 16 px, a pixel or two either way
    tick = sum(1 for px in inner.getdata() if max(px[:3]) >= 100 and px[2] <= px[0] + 30)
    if tick >= 3:
        return "ticked"
    outline = crop(shot, origin, [x, y, 20, h]).convert("RGB")
    dark = sum(1 for px in outline.getdata() if max(px[:3]) <= 35)
    return "clear" if dark >= 20 else "unknown"


def confirm_rows(results: list[Result], step: int) -> None:
    for code, at_step, text in CONFIRM:
        if at_step == step:
            r = Result(f"Confirm {code}", f"after step {step}", text)
            r.human(CONFIRM_TEXT)
            results.append(r)


# ---------------------------------------------------------------------------
# views: one screenshot, its expected view, the script's first pass on it
# ---------------------------------------------------------------------------


@dataclass
class View:
    """One screenshot with its expected view in plain words (what a person should see in it), the script's first pass
    on it (the checks made after this view was taken and before the next) and, after ``--finalize``, the session's."""

    step: str
    file: str
    expected: str
    path: str = ""
    observed: list[str] = field(default_factory=list)
    first_pass: str = "NONE"  # NONE (no check on it, notes only), PASS, FAIL or NEEDS-HUMAN
    golden: str = ""  # PASS, FAIL or NEW-VIEW against its hands-on golden (chunk 6 item T3); "" when not compared

    def record(self, kind: str, text: str) -> None:
        if kind == "ok":
            self.observed.append("ok: " + text)
            if self.first_pass == "NONE":
                self.first_pass = "PASS"
        elif kind == "fail":
            self.observed.append("FAIL: " + text)
            self.first_pass = "FAIL"
        elif kind == "human":
            self.observed.append("needs a human: " + text)
            if self.first_pass in ("NONE", "PASS"):
                self.first_pass = "NEEDS-HUMAN"
        else:
            self.observed.append(text)

    def to_dict(self) -> dict:
        return {"step": self.step, "file": self.file, "path": self.path, "expected": self.expected, "first_pass": self.first_pass, "observed": list(self.observed), "golden": self.golden}


@dataclass
class StepResult(Result):
    """driver.Result with the step's views: each check, human line and note goes to the view taken last (until
    ``end_views``), else to the step's own lines; ``observed`` and ``verdict`` still collect everything as before."""

    views: list[View] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)
    current_view: View | None = field(default=None, repr=False, compare=False)

    def add_view(self, view: View) -> None:
        self.views.append(view)
        self.current_view = view

    def end_views(self) -> None:
        self.current_view = None

    def _route(self, kind: str, text: str) -> None:
        if self.current_view is not None:
            self.current_view.record(kind, text)
            return
        self.lines.append({"ok": "ok: ", "fail": "FAIL: ", "human": "needs a human: "}.get(kind, "") + text)

    def check(self, ok: bool, text: str) -> None:
        super().check(ok, text)
        self._route("ok" if ok else "fail", text)

    def human(self, text: str) -> None:
        super().human(text)
        self._route("human", text)

    def note(self, text: str) -> None:
        super().note(text)
        self._route("note", text)

    @property
    def first_pass(self) -> str:
        texts = [*self.lines, *(o for v in self.views for o in v.observed)]
        if any(t.startswith("FAIL: ") for t in texts):
            return "FAIL"
        if any(t.startswith("needs a human: ") for t in texts):
            return "NEEDS-HUMAN"
        return "PASS"


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------


class SketchRun(_P4Run):
    def __init__(self, app: App, results: list[Result]) -> None:
        super().__init__(app, results)
        self.out_dir = OUT_DIR
        self.used_names: set[str] = set()

    def begin(self, step: str, action: str, expected: str) -> StepResult:
        result = StepResult(step, action, expected)
        self.results.append(result)
        self.current = result
        return result

    # -- views ----------------------------------------------------------------------------------------
    def prefix(self) -> str:
        step = self.current.step if self.current is not None else ""
        return f"step_{int(step):02d}" if step.isdigit() else "step_xx"

    def unique(self, name: str) -> str:
        base, n = name, 2
        while name in self.used_names or (self.out_dir / f"{name}.png").exists():
            name = f"{base}_{n}"
            n += 1
        self.used_names.add(name)
        return name

    def _add_view(self, r: Result, name: str, path: str, expected: str, add_shot: bool = True) -> View:
        view = View(r.step, f"{name}.png", expected, path)
        if isinstance(r, StepResult):
            r.add_view(view)
        if add_shot:
            r.screenshots.append(path)
        self.golden_check(r, view, name)
        return view

    def golden_check(self, r: Result, view: View, name: str) -> None:
        """The view's comparison with its hands-on golden (Run.shot, T3) as a line on it: PASS an ok line, FAIL a FAIL
        line, NEW-VIEW a note (S47); nothing while the view has no screenshot yet (``view_pending``)."""
        golden = VIEWS.get(self.out_dir.name, {}).get(name)
        if golden is None:
            return
        view.golden = golden["state"]
        if golden["state"] == "NEW-VIEW":
            r.note(f"NEW-VIEW: {golden['reason']} (its candidate in golden_pending/handson/{golden['name']})")
        else:
            r.check(golden["state"] == "PASS", "the view matches its hands-on golden" if golden["state"] == "PASS" else f"the view differs from its hands-on golden: {golden['reason']}")

    def pending_golden(self, r: Result, name: str) -> None:
        """A ``view_pending`` view's golden line, once its helper has taken the grab (the over-constraint dialog's)."""
        view = next((v for v in getattr(r, "views", []) if v.file == f"{name}.png"), None)
        if view is not None:
            self.golden_check(r, view, name)

    def view(self, r: Result, name: str, expected: str, settle: float = 0.45, mask_status_message: bool = False) -> tuple[Image.Image, tuple[int, int]]:
        """A screenshot of the window, saved as ``name``.png, with the expected view beside it in the report; the
        checks made next are its first pass. ``mask_status_message``: the status bar's message area is left out of the
        golden comparison (``Run.status_message_mask``)."""
        name = self.unique(name)
        image, origin, path = self.shot(name, settle=settle, mask_status_message=mask_status_message, words=expected)
        self._add_view(r, name, path, expected)
        return image, origin

    def view_screen(self, r: Result, name: str, expected: str, settle: float = 0.3, not_compared: str = "", mask_status_message: bool = False) -> tuple[Image.Image, tuple[int, int]]:
        """The whole screen (a native dialog, the crash dialog, a window off the screen), compared with its hands-on
        golden like a window view (``Run.shot_region``: the taskbar's band masked), unless ``not_compared`` says why no
        golden can hold it (a native file dialog), which the report's Views section then lists."""
        name = self.unique(name)
        image, _origin, path = self.shot_region(name, settle=settle, not_compared=not_compared, mask_status_message=mask_status_message)
        self._add_view(r, name, path, expected)
        return image, (0, 0)

    def view_pending(self, r: Result, name: str, expected: str) -> str:
        """A view whose screenshot another helper saves as ``name``.png (the over-constraint dialog's grab)."""
        name = self.unique(name)
        self._add_view(r, name, str((self.out_dir / f"{name}.png").relative_to(REPO)), expected, add_shot=False)
        return name

    def fail(self, r: Result, name: str, text: str, mask_status_message: bool = False) -> None:
        """The script cannot go on with the step: a screenshot of where things stand, its FAIL line beside it."""
        self.view(r, f"{self.prefix()}_{name}", f"(no expected view: the script stopped the step here because {text})", settle=0.3, mask_status_message=mask_status_message)
        r.check(False, text)

    # -- the keyboard -----------------------------------------------------------------------------------
    def canvas_keyboard(self) -> None:
        """A click on an empty spot of the canvas (its lower right corner): the canvas takes the keyboard (decision 53;
        ``jjcad/ui/viewer/widget.py``), and with no tool running nothing is picked."""
        time.sleep(0.5)  # never a double-click with a click just before at the same place
        self.click_at(self.away())
        time.sleep(0.3)

    def clear_to(self, count: int | None) -> None:
        """Esc out of any tool and selection, give the canvas the keyboard (the strip keeps Ctrl+Z for its own text,
        KB B3), then Ctrl+Z back to ``count`` undo steps: an empty sketch for the next step."""
        press("esc")
        press("esc")
        if not self.sketch():
            return
        self.canvas_keyboard()
        if count is None:
            return
        for _ in range(80):
            if self.undo_count() <= count:
                break
            pyautogui.hotkey("ctrl", "z")
            time.sleep(0.25)
        time.sleep(0.3)

    def strip(self) -> dict:
        return self.app.read().get("command_line") or {}

    def click_strip(self, r: Result) -> bool:
        field_rect = self.strip().get("field")
        if not field_rect:
            r.check(False, "the command line strip's field is not on screen (the probe lists none)")
            return False
        self.click_rect(field_rect)
        time.sleep(0.3)
        return True

    def keyboard_note(self) -> str:
        data = self.app.read()
        bar = data.get("command_line") or {}
        return f"the probe's keyboard holder '{data.get('focus')}', the strip focused {bar.get('focused')}, its field text {bar.get('field_text')!r} (a note for the root cause, never the verdict)"

    # -- the probe (positions only) -----------------------------------------------------------------
    def modify_dialog(self) -> dict | None:
        return self.app.read().get("modify_dialog")

    def wait_dialog(self, name: str, timeout: float = 4.0) -> dict | None:
        deadline = time.time() + timeout
        while time.time() < deadline:
            dialog = self.modify_dialog()
            if dialog and dialog.get("name") == name:
                return dialog
            time.sleep(0.05)
        dialog = self.modify_dialog()
        return dialog if dialog and dialog.get("name") == name else None

    def wait_dialog_gone(self, timeout: float = 4.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.modify_dialog() is None:
                return True
            time.sleep(0.05)
        return self.modify_dialog() is None

    def widget(self, name: str, key: str) -> dict | None:
        dialog = self.modify_dialog()
        if not dialog or dialog.get("name") != name:
            return None
        return (dialog.get("widgets") or {}).get(f"{name[: -len('_dialog')]}_{key}")

    def grips(self) -> dict[str, list[int]]:
        return (self.sketch() or {}).get("grips") or {}

    def highlights(self) -> list[list[int]]:
        return (self.sketch() or {}).get("highlights") or []

    def manipulator(self) -> dict | None:
        return (self.sketch() or {}).get("manipulator")

    def pattern_checks(self) -> dict[str, dict]:
        return (self.sketch() or {}).get("pattern_checks") or {}

    def selection(self) -> list[str]:
        return list((self.sketch() or {}).get("selection") or [])

    def visible_button(self, command_id: str) -> list[int] | None:
        return (self.toolbar().get("visible") or {}).get(command_id)

    # -- readings ----------------------------------------------------------------------------------------
    def status_check(self, r: Result, shot, origin, expected: str, what: str, threshold: float = 0.6) -> tuple[bool, str]:
        reading = self.ocr_status(shot, origin, expected)
        ok = text_matches(reading, expected, threshold)
        r.check(ok, f"{what} (status bar '{reading[:110]}')")
        return ok, reading

    def status_note(self, r: Result, shot, origin, expected: str, what: str, threshold: float = 0.6) -> bool:
        """A long message the 1366 px status bar shortens (KB B15): a note and a NEEDS-HUMAN line unless the OCR reads it."""
        reading = self.ocr_status(shot, origin, expected)
        ok = text_matches(reading, expected, threshold)
        if ok:
            r.check(True, f"{what} (status bar '{reading[:110]}')")
        else:
            r.note(f"status bar '{reading[:110]}'")
            r.human(f"{what}: the status bar shortens a long message at the window's width, so the reading (the message as shown) does not hold that part; the whole text is the label's tooltip, see the screenshot")
        return ok

    def tool_lit(self, shot, origin, command_id: str) -> bool | None:
        """Is the button drawn in the accent (its tool running)? None when the button is not wholly in view."""
        full, visible = self.button(command_id), self.visible_button(command_id)
        if not full or not visible or visible[2] < full[2] - 2:
            return None
        return fraction_near(crop(shot, origin, visible).convert("RGB"), ACCENT, 30) > 0.15

    def circle_at(self, shot, origin, centre_mm, radius_mm: float, neighbourhood: int = 2, predicate=is_sketch_blue) -> float:
        return circle_coverage(shot, origin, self.at(*centre_mm), radius_mm * self.px_per_mm(), neighbourhood, predicate)


# ---------------------------------------------------------------------------
# helpers: the toolbar, the dialogs, drawing
# ---------------------------------------------------------------------------


def click_button(run: SketchRun, r: Result, command_id: str, tool: str) -> bool:
    if not run_from_toolbar(run, r, command_id):  # its icon, or its panel's drop-down (chunk 6b item N22)
        return False
    ok = run.wait_tool(tool)
    if not ok:
        run.fail(r, f"no_{tool.replace('.', '_')}", f"the {command_id} button did not start its tool (probe tool '{run.tool()}')")
    return ok


def widget_rect(run: SketchRun, r: Result, name: str, key: str, what: str = "") -> list[int] | None:
    """A modify dialog widget's rectangle in view in the Command panel. A widget the panel shows only after scrolling is
    scrolled to with the wheel over the panel, as a user would, and that is a FAIL of the step (the p2c4 verdict rule)."""
    widget = run.widget(name, key)
    if widget is None:
        r.check(False, f"the {name} has no widget {name[: -len('_dialog')]}_{key} on screen (the probe lists none)")
        return None
    rect = widget.get("rect")
    if rect is not None:
        return rect
    r.check(False, f"the dialog had to be scrolled: {what or key} is out of view in the Command panel")
    dock = (run.app.read().get("docks") or {}).get("command_dialogs")
    if not dock:
        return None
    pyautogui.moveTo(dock[0] + 24, dock[1] + dock[3] // 2, duration=0.2)
    for notches in (-1,) * 12 + (1,) * 24:
        pyautogui.scroll(notches * 120)
        time.sleep(0.25)
        widget = run.widget(name, key) or {}
        if widget.get("rect") is not None:
            return widget["rect"]
    return None


def dialog_in_view(run: SketchRun, r: Result, name: str, keys: tuple[str, ...]) -> bool:
    """Every widget the step uses, and OK, lies in view without scrolling (else a FAIL of the step)."""
    out = []
    for key in (*keys, "ok"):
        widget = run.widget(name, key)
        out.append((key, widget is not None and widget.get("rect") is not None))
    missing = [k for k, ok in out if not ok]
    r.check(not missing, f"the {name.replace('_', ' ')} shows its rows and OK in the Command panel without scrolling" + (f" (out of view: {missing})" if missing else ""))
    return not missing


def click_widget(run: SketchRun, r: Result, name: str, key: str, dx: int | None = None) -> bool:
    rect = widget_rect(run, r, name, key)
    if rect is None:
        return False
    x = rect[0] + (dx if dx is not None else rect[2] // 2)
    pyautogui.moveTo(x, rect[1] + rect[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.3)
    return True


def type_field(run: SketchRun, r: Result, name: str, key: str, text: str) -> bool:
    """Click a dialog field, select its text, type the value."""
    rect = widget_rect(run, r, name, key)
    if rect is None:
        return False
    pyautogui.moveTo(rect[0] + min(12, rect[2] // 2), rect[1] + rect[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.2)
    pyautogui.hotkey("ctrl", "a")
    time.sleep(0.1)
    typed(text)
    return True


def append_field(run: SketchRun, r: Result, name: str, key: str, text: str) -> bool:
    """Click a dialog field near its right end, End, and type on after what is there (d, then 1: d1)."""
    rect = widget_rect(run, r, name, key)
    if rect is None:
        return False
    pyautogui.moveTo(rect[0] + max(4, rect[2] - 8), rect[1] + rect[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.2)
    press("end")
    typed(text)
    return True


def pick_combo(run: SketchRun, r: Result, name: str, key: str, downs: int, label: str, view_name: str | None = None, expected: str = "") -> bool:
    """A dialog list: a real click opens it, the arrow keys move, Return picks (KB B17); the entry read back through UI
    Automation (``combo_reads``, chunk 6 item T3) with a view."""
    rect = widget_rect(run, r, name, key)
    if rect is None:
        return False
    run.click_rect(rect)
    time.sleep(0.4)
    press("down", downs)
    press("enter")
    time.sleep(0.4)
    pretty = key.replace("_", " ")
    shot, origin = run.view(r, view_name or f"{run.prefix()}_{key}_{re.sub(r'[^a-z0-9]+', '_', label.lower())}",
                            expected or f"The {DIALOG_TITLES.get(name, name)}'s {pretty} list now reads {label}; the dialog still open.")
    return combo_reads(run, r, shot, origin, name, key, label)


def dialog_control(run: SketchRun, name: str, key: str):
    """A modify dialog's control by its objectName (``<tool>_<key>``) in the Command panel, through UI Automation
    (chunk 6 item T3); None when it is not there."""
    return run.control(f"{name[: -len('_dialog')]}_{key}", within="dock:command_dialogs", timeout=1.0)


def combo_reads(run: SketchRun, r: Result, shot, origin, name: str, key: str, label: str) -> bool:
    control = dialog_control(run, name, key)
    if control is None:
        r.check(False, f"the {key} list is not in view")
        return False
    ok = control.text == label
    r.check(ok, f"the {key.replace('_', ' ')} list reads {label} (UI Automation '{control.text}')")
    return ok


def ok_dialog(run: SketchRun, r: Result, name: str) -> bool:
    if not click_widget(run, r, name, "ok"):
        return False
    gone = run.wait_dialog_gone()
    time.sleep(0.4)
    return gone


def widget_text(run: SketchRun, shot, origin, name: str, key: str, expected: str) -> str:
    """A dialog control's text through UI Automation (chunk 6 item T3; decision 91's misread selector text gone)."""
    control = dialog_control(run, name, key)
    return control.text if control is not None else ""


def selector_matches(reading: str, expected: str) -> bool:
    """A selector's or a count's text, strictly: "Select" (empty) must not pass for "2 selected", nor "Select a curve"
    for "1 curve" (``text_matches`` alone is too fuzzy for these: "acurve" against "1curve" scores 0.83)."""
    low = reading.lower().strip()
    if expected == "Select":
        return re.sub(r"[^a-z0-9]", "", low) == "select"
    count = re.match(r"(\d+)\s+(\w+)", expected)
    if count:
        fixed = re.sub(r"(?<![a-z0-9])[il|](?=\s*[a-z])", "1", low)  # OCR reads 1 as l, I or |
        return re.search(rf"(?<!\d){count.group(1)}\s*{re.escape(count.group(2).lower()[:5])}", fixed) is not None
    return text_matches(reading, expected, 0.75)


def selector_reads(run: SketchRun, r: Result, shot, origin, name: str, key: str, expected: str, what: str) -> bool:
    """The selector's text through UI Automation (decision 91, D7: the OCR misread the active selector's white text on
    the accent); whether it is drawn pressed stays a pixel check (``selector_pressed``), and the view its golden's."""
    reading = widget_text(run, shot, origin, name, key, expected)
    ok = selector_matches(reading, expected)
    r.check(ok, f"{what} reads {expected} (UI Automation '{reading}')")
    return ok


def selector_pressed(run: SketchRun, r: Result, shot, origin, name: str, active: str, others: tuple[str, ...], what: str) -> bool:
    """The active selector drawn pressed in the theme's accent (decision 72: ``QPushButton:checked`` takes ACCENT
    #2f8fd8, jjcad/ui/theme.py:52; driver.ACCENT (47, 143, 216)) and the dialog's other selectors not: more than half
    of the active one's pixels in the accent, under 5 per cent of each other one's (the UI test's measure,
    tests/ui/sketch/test_sketch_chunk5_mirror.py); the probe's checked states a note."""

    def share(key: str) -> float:
        rect = (run.widget(name, key) or {}).get("rect")
        return fraction_near(crop(shot, origin, rect).convert("RGB"), ACCENT, 30) if rect else 0.0

    on, off = share(active), {key: round(share(key), 2) for key in others}
    ok = on > 0.5 and all(v < 0.05 for v in off.values())
    r.check(ok, f"{what} is drawn pressed in the accent and the other selectors are not (decision 72; accent share {on:.2f}, the others {off})")
    checked = {key: (run.widget(name, key) or {}).get("checked") for key in (active, *others)}
    r.note(f"the probe's checked states {checked} (a note, never the verdict)")
    return ok


def row_labels(run: SketchRun, name: str) -> list[str]:
    """The row labels of the modify dialog ``name`` on the screen, top to bottom, through UI Automation (chunk 6 item
    T3): the form's unnamed Qt labels, ``QLabel`` at the end of their AutomationId."""
    labels = sorted(run.controls_named("QLabel", within=name, kind="Text"), key=lambda c: c.rect[1])
    return [c.name for c in labels if c.name]


def dialog_drawn(run: SketchRun, r: Result, shot, origin, name: str, label: str) -> bool:
    """The dialog still shown in the Command panel: one of its row labels found on the screen through UI Automation
    (``row_labels``); the view is its golden's."""
    dialog = run.modify_dialog()
    title = DIALOG_TITLES.get(name, name)
    if not dialog or dialog.get("name") != name:
        r.check(False, f"the {title} is no longer open (the probe lists {dialog.get('name') if dialog else 'no dialog'})")
        return False
    labels = row_labels(run, name)
    ok = label in labels
    r.check(ok, f"the {title} is still drawn in the Command panel (its row label '{label}' among its labels {labels})")
    return ok


def label_rect(run: SketchRun, name: str, label: str) -> list[int] | None:
    dialog = run.modify_dialog()
    return ((dialog or {}).get("labels") or {}).get(label) if dialog and dialog.get("name") == name else None


def dialog_gone(run: SketchRun, r: Result, shot, origin, name: str, rect: list[int] | None, label: str, title: str) -> bool:
    """The dialog's row label no longer on the screen (UI Automation finds no such label in the dialog, ``row_labels``);
    ``rect``, the probe's place for it before, says it was shown then."""
    labels = row_labels(run, name)
    ok = rect is not None and label not in labels
    r.check(ok, f"the {title} is gone from the Command panel (no '{label}' row label on the screen; its labels {labels})")
    return ok


def message_reads(run: SketchRun, r: Result, shot, origin, name: str, expected: str | None, what: str) -> bool:
    """The dialog's message line. With item E (decision 43) the line is hidden while it has no text, so the probe lists
    the ``*_message`` label only while it shows a message. ``expected`` "" is an empty line, None no check."""
    if expected is None:
        return True
    widget = run.widget(name, "message") or {}
    rect = widget.get("rect")
    control = dialog_control(run, name, "message") if rect and rect[3] >= 6 else None
    reading = control.text if control is not None else ""
    if expected == "":
        ok = not reading.strip()
        r.check(ok, f"{what}: no message shown under the fields (UI Automation '{reading}')")
        return ok
    if control is None:
        r.check(False, f"{what}: no message line is drawn (the probe lists it as {widget or 'absent'}; the message expected: '{expected}')")
        return False
    ok = text_matches(reading, expected, 0.9)
    r.check(ok, f"{what}: the message line reads '{expected}' (UI Automation '{reading}')")
    return ok


def field_reads(run: SketchRun, r: Result, shot, origin, name: str, key: str, expected: str, what: str) -> bool:
    """A field's value through UI Automation (chunk 6 item T3): what the field holds, not an OCR of a short text."""
    control = dialog_control(run, name, key)
    reading = control.text if control is not None else ""
    ok = reading.strip() == expected
    r.check(ok, f"{what} reads {expected} (UI Automation '{reading}')")
    return ok


def draw_rect(run: SketchRun, a_mm, b_mm) -> list[str]:
    before = set(run.entity_ids("line"))
    press("r")
    run.wait_tool("rectangle")
    run.click_mm(*a_mm)
    run.click_mm(*b_mm)
    press("esc")
    time.sleep(0.3)
    return run.new_ids(before, "line")


def draw_circle(run: SketchRun, centre_mm, radius_mm: float) -> str | None:
    before = set(run.entity_ids("circle"))
    press("c")
    run.wait_tool("circle")
    run.click_mm(*centre_mm)
    run.click_mm(centre_mm[0] + radius_mm, centre_mm[1])
    press("esc")
    time.sleep(0.3)
    new = run.new_ids(before, "circle")
    return new[0] if new else None


def side_mids(x: float, y: float, w: float, h: float) -> list[tuple[float, float]]:
    """The midpoints of a rectangle's four sides, 2.5 mm off the grid lines (KB B6)."""
    return [(x + w / 2 + 2.5, y), (x + w, y + h / 2 + 2.5), (x + w / 2 + 2.5, y + h), (x, y + h / 2 + 2.5)]


def make_construction(run: SketchRun, point_mm) -> None:
    """Select the curve under the point and press X (Normal / Construction), then Esc."""
    run.click_mm(*point_mm)
    time.sleep(0.2)
    press("x")
    time.sleep(0.4)
    press("esc")
    time.sleep(0.2)


def line_coverage(run: SketchRun, shot, origin, eid: str, predicate=is_sketch_blue) -> float:
    info = run.entity(eid)
    if not info or info.get("type") != "line":
        return 0.0
    return coverage(shot, origin, info["points"]["start"], info["points"]["end"], predicate=predicate)


def badges_referring(run: SketchRun, eid: str) -> list[list[int]]:
    """The badge rectangles of every constraint that names the entity (or one of its points)."""
    rects = run.badge_rects()
    out = []
    for cid, refs in run.constraints().items():
        if any(ref == eid or ref.startswith(eid + ".") for ref in refs):
            out.extend(rects.get(cid, []))
    return out


def place_dimension(run: SketchRun, r: Result, pick_mm, place_mm, value: str | None, name: str = "") -> str | None:
    """D, a click on the entity, a click where the text goes, the value typed (or Enter for the measured one), Esc."""
    dims0 = set(run.dimensions())
    press("d")
    run.wait_tool("dimension")
    run.click_mm(*pick_mm)
    place = run.at(*place_mm)
    pyautogui.moveTo(*place, duration=0.3)
    run.click_at(place)
    if name and _find_dialog("Over-constrained sketch", timeout=1.5) is not None:  # Fusion's title (Phase 2.5 item E9)
        answer_over_constrained(run, r, name, "Create")
        run.pending_golden(r, name)
    box = run.wait_box("dimension:", timeout=3.0)
    if box is not None:
        if value:
            typed(value)
        press("enter")
        time.sleep(0.5)
    press("esc")
    time.sleep(0.3)
    new = [d for d in run.dimensions() if d not in dims0]
    return new[0] if new else None


def finish_sketch(run: SketchRun, r: Result) -> bool:
    finish = run.toolbar().get("finish")
    if not finish:
        run.fail(r, "no_finish", "no Finish Sketch button on the toolbar")
        return False
    run.click_rect(finish)
    run.wait_sketch(False)
    time.sleep(0.8)
    return True


def search_start(run: SketchRun, r: Result, query: str, command_id: str, label: str, view_name: str) -> bool:
    """S with the pointer on the canvas, the query typed, the command's row clicked (a click on a row runs it,
    jjcad/ui/command_search.py's docstring): the command started from the S search (decision 53: the canvas is home)."""
    run.park()
    press("s")
    if run.app.wait_for("command_search", True, timeout=2.0) is None:
        run.fail(r, "no_search_box", "S did not open the command search box")
        return False
    typed(query)
    time.sleep(0.5)
    shot, origin = run.view(r, view_name, f"The command search box over the canvas with '{query}' typed in its field, its list showing {label} among the matches.")
    rows = (run.app.read().get("command_search") or {}).get("rows") or {}
    rect = rows.get(command_id)
    listed = [c.name for c in run.uia().all("command_search_list") if c.type == "TreeItem" and c.name]  # the rows' text (T3)
    r.check(rect is not None and label in listed, f"the search lists {label} (its rows through UI Automation: {listed[:8]}; the probe's rows {sorted(rows)})")
    if rect is None:
        press("esc")
        return False
    run.click_rect(rect)
    return True


# ---------------------------------------------------------------------------
# after a dialog's OK (decision 53): S, Esc, Ctrl+Z, Ctrl+Y and where the keyboard went
# ---------------------------------------------------------------------------


def search_box_checks(run: SketchRun, r: Result, ref, ref_origin, shot, origin, when: str) -> None:
    box = run.app.read().get("command_search") or {}
    geom = box.get("geometry")
    changed = changed_pixels(crop(ref, ref_origin, geom), crop(shot, origin, geom)) if geom else 0
    r.check(bool(geom) and changed >= 300, f"{when}, S opened the command search box over the canvas ({changed} pixels changed in its rectangle {geom})")
    field_rect = run.strip().get("field")
    if field_rect:
        typed_px = changed_pixels(crop(ref, ref_origin, field_rect), crop(shot, origin, field_rect))
        r.check(typed_px <= 20, f"nothing was typed into the command line strip's field ({typed_px} pixels changed there)")
    else:
        r.check(False, "the command line strip is not on screen (the probe lists no field), though the run shows it")
    r.note(run.keyboard_note())


def after_ok(run: SketchRun, r: Result, label: str, home: str = "canvas", undone: str = "", redone: str = "", undo_check=None, redo_check=None) -> None:
    """After a modify dialog's OK (decision 53; the session's item (3)): S and Esc, then Ctrl+Z (the step undone) and
    Ctrl+Y (redone), each a view. ``home`` "canvas" (started from the toolbar, a key, the S search or the canvas): S
    opens the search box, which is the evidence that the keyboard went back to the canvas. ``home`` "strip" (typed in
    the command line strip): S types an s into the strip's field and opens no box, then Esc clears the field; the strip
    keeps Ctrl+Z for its own text (KB B3), so the canvas is clicked on an empty spot first, as a user would.
    ``undo_check`` and ``redo_check`` take (shot, origin) and give (ok, text): the step's own first pass; the canvas
    compared with the view after OK is always one too."""
    run.park()
    time.sleep(0.4)
    ref, ref_origin = run.app.screenshot()
    canvas_rect = run.canvas()
    field_rect = run.strip().get("field")
    if home == "canvas":
        press("s")
        run.app.wait_for("command_search", True, timeout=2.0)
        geom = (run.app.read().get("command_search") or {}).get("geometry")
        shot, origin = run.view(r, f"{label}_s", "S pressed with the pointer on the canvas: the command search box open over the canvas (a text field over a list of commands); the command line strip's field at the bottom unchanged, nothing typed into it (decision 53: the dialog's command was started from the toolbar, a key, the S search or the canvas, so the keyboard went back to the canvas when it closed).")
        search_box_checks(run, r, ref, ref_origin, shot, origin, "after OK")
        press("esc")
        run.app.wait_for("command_search", False, timeout=2.0)
        shot, origin = run.view(r, f"{label}_s_esc", "Esc closed the search box: the canvas exactly as right after OK.")
        left = changed_pixels(crop(ref, ref_origin, canvas_rect), crop(shot, origin, canvas_rect))
        r.check(left <= 30, f"Esc closed the box and the canvas is as after OK ({left} pixels differ; the box was at {geom})")
    else:
        press("s")
        time.sleep(0.6)
        shot, origin = run.view(r, f"{label}_s_in_strip", "S pressed: an 's' typed into the command line strip's field (its dim placeholder gone) and no search box over the canvas (decision 53: the dialog's command was typed in the strip, so the keyboard went back to the strip when the dialog closed).")
        r.check(run.app.read().get("command_search") is None and changed_pixels(crop(ref, ref_origin, canvas_rect), crop(shot, origin, canvas_rect)) <= 30,
                "S opened no search box: the canvas is as after OK")
        if field_rect:
            reading = run.control_text("command_line_input")
            typed_px = changed_pixels(crop(ref, ref_origin, field_rect), crop(shot, origin, field_rect))
            r.check(short_match(reading, "s") or typed_px >= 40, f"the s landed in the strip's field ('{reading}'; {typed_px} pixels changed there)")
        else:
            r.check(False, "the command line strip is not on screen (the probe lists no field)")
        r.note(run.keyboard_note())
        press("esc")
        time.sleep(0.4)
        shot, origin = run.view(r, f"{label}_strip_cleared", "Esc in the strip cleared its field (its placeholder back); nothing else changed.")
        if field_rect:
            back = changed_pixels(crop(ref, ref_origin, field_rect), crop(shot, origin, field_rect))
            r.check(back <= 25, f"the strip's field is empty again ({back} pixels differ from before S; a caret may blink)")
        r.note("the strip keeps Ctrl+Z for its own text (KB B3, the text-entry guard), so the script clicks an empty spot of the canvas before Ctrl+Z, as a user would")
        run.canvas_keyboard()
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.7)
    run.park()
    shot_z, origin_z = run.view(r, f"{label}_ctrl_z", undone or "Ctrl+Z: the dialog's step undone, the canvas as it was before OK.")
    changed_z = changed_pixels(crop(ref, ref_origin, canvas_rect), crop(shot_z, origin_z, canvas_rect))
    if undo_check is not None:
        ok, text = undo_check(shot_z, origin_z)
        r.check(ok, text)
    r.check(changed_z >= 25, f"Ctrl+Z changed the canvas ({changed_z} pixels differ from the view after OK)")
    pyautogui.hotkey("ctrl", "y")
    time.sleep(0.7)
    run.park()
    shot_y, origin_y = run.view(r, f"{label}_ctrl_y", redone or "Ctrl+Y: the step redone, the canvas as it was right after OK.")
    changed_y = changed_pixels(crop(ref, ref_origin, canvas_rect), crop(shot_y, origin_y, canvas_rect))
    if redo_check is not None:
        ok, text = redo_check(shot_y, origin_y)
        r.check(ok, text)
    r.check(changed_y <= max(20, changed_z // 4), f"Ctrl+Y put the canvas back as it was after OK ({changed_y} pixels differ; {changed_z} after Ctrl+Z)")
    r.end_views()


# ---------------------------------------------------------------------------
# steps 0 to 12
# ---------------------------------------------------------------------------


def zoom_in_while_it_fits(run: SketchRun, centre, most: int) -> int:
    """Wheel notches in at ``centre``, ``most`` at most, each only while the next keeps every place the steps draw at on
    the canvas, clear of the navigation bar and the ViewCube (step 0's check, 4 px to spare), judged from where the probe
    puts them after the notch before (a notch scales their distance from the cursor by ``ZOOM_FACTOR_PER_NOTCH``; judged
    from the far-out start the probe's whole pixels grew elevenfold and missed by 9 px). Returns the notches taken. Since
    F12 and N24 a new design opens on the launch view, where the old Ctrl+N zoomed out by the navigation bar's reserve
    first, and 17 notches from it put the lower-left group at the canvas's foot: step 1's stroke lost a line there (S96)."""
    nav = run.app.read().get("navbar")
    cx, cy, cw, ch = run.canvas()

    def next_fits() -> bool:
        for x0, y0 in (run.at(*p_mm) for p_mm in EXTENT_POINTS):
            x, y = centre[0] + (x0 - centre[0]) * ZOOM_FACTOR_PER_NOTCH, centre[1] + (y0 - centre[1]) * ZOOM_FACTOR_PER_NOTCH
            inside = cx + 12 <= x <= cx + cw - 12 and cy + 12 <= y <= cy + ch - 12
            on_nav = bool(nav) and nav[0] - 10 <= x <= nav[0] + nav[2] + 10 and nav[1] - 10 <= y <= nav[1] + nav[3] + 10
            in_cube = x >= cx + cw - 144 and y <= cy + 144
            if not inside or on_nav or in_cube:
                return False
        return True

    taken = 0
    while taken < most and next_fits():
        pyautogui.moveTo(*centre)
        pyautogui.scroll(120)
        taken += 1
        time.sleep(0.35)  # the probe writes every 100 ms: the places read again after this notch
    return taken


def step_0(run: SketchRun) -> None:
    r = run.begin("0", "S and Esc at launch; Ctrl+N; Create Sketch on XY; zoom in", STEP_TEXT[0])
    run.park()
    ref, ref_origin = run.app.screenshot()
    press("s")
    run.app.wait_for("command_search", True, timeout=2.0)
    geom = (run.app.read().get("command_search") or {}).get("geometry")
    shot, origin = run.view(r, "step_00_s_at_launch", "Straight after the launch, S with the pointer on the canvas: the command search box open over the canvas (a text field over a list of commands); the Command line strip at the bottom, above the timeline, shows 'Command:' and its dim placeholder, nothing typed into it (decision 53: at launch the canvas holds the keyboard).")
    search_box_checks(run, r, ref, ref_origin, shot, origin, "at launch")
    press("esc")
    run.app.wait_for("command_search", False, timeout=2.0)
    shot, origin = run.view(r, "step_00_s_closed", "Esc closed the search box: the window as at launch.")
    left = changed_pixels(crop(ref, ref_origin, run.canvas()), crop(shot, origin, run.canvas()))
    r.check(left <= 30, f"the box is gone and the canvas is as at launch ({left} pixels differ; the box was at {geom})")
    pyautogui.hotkey("ctrl", "n")
    time.sleep(1.0)
    prompt = _find_dialog("Unsaved changes", timeout=1.0)
    if prompt is not None:  # nothing was changed since the launch, so there should be none
        r.note("an unsaved-changes prompt appeared after Ctrl+N; answered with the keyboard (Don't Save is not expected here)")
        press("esc")
    shot0, origin0 = run.view(r, "step_00_new_document", "A new, empty document: no body on the canvas, the timeline empty; the Command line strip shown above the timeline, its prompt reading 'Command:' beside an empty field (the strip shown from the preferences).", settle=0.8)
    cx, cy, cw, ch = run.canvas()
    mask = part_mask(crop(shot0, origin0, [cx, cy, cw - 230, ch - 70]))  # the canvas less the ViewCube's column and the navigation bar's strip
    r.check(int(mask.sum()) < 50, f"a new document: no body on the canvas ({int(mask.sum())} part-grey pixels outside the ViewCube and the navigation bar)")
    words = prompt_text(run, shot0, origin0, "Command:")
    r.check(bool(run.strip()) and text_matches(words, "Command", 0.7), f"the command line strip is shown with its prompt (prompt '{words}'; the probe's strip {run.strip().get('rect')})")
    title = run.control_text("MainWindow")
    r.note(f"title bar '{title}'")
    run.click_rect(run.button("sketch.create"))
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    run.click_at(planes["XY"])
    run.wait_sketch(True)
    time.sleep(0.8)
    run.base_undo = run.undo_count()  # an empty sketch: every later step goes back to this many undo steps
    centre = run.canvas_point(0.5, 0.5)
    taken = zoom_in_while_it_fits(run, centre, ZOOM_NOTCHES)
    time.sleep(0.8)
    ppm = run.px_per_mm()
    run.step0_ppm = ppm  # the scale every later new sketch is zoomed to (zoom_to_step0)
    r.note(f"zoomed in at the canvas centre {taken} notches, as far as every drawing place fits ({ZOOM_NOTCHES} at most): {ppm:.2f} px per mm (probe)")
    run.park()
    shot1, origin1 = run.view(r, "step_00_sketch", "Sketch1 open on the XY plane and zoomed in: the sketch grid with the two axis lines crossing at the origin; the Sketch tab's toolbar; the Sketch Palette with Snap to grid unticked; the status bar's sketch label reading Sketch1 with its degrees of freedom; the strip still above the timeline.", settle=0.6)
    box = ((run.palette() or {}).get("boxes") or {}).get("snap_grid")
    r.check(box is not None and tick_state(shot1, origin1, box) == "clear", f"Snap to grid is off: its palette box is drawn clear ({tick_state(shot1, origin1, box) if box else 'not on screen'})")
    label = run.label_text(shot1, origin1)
    r.check(text_matches(label, "Sketch1", 0.7), f"a sketch is open (status label '{label}')")
    o = run.at(0, 0)
    axes = count_near(shot1, origin1, o, 3, lambda c: abs(c[0] - 104) <= 12 and abs(c[1] - 104) <= 12 and abs(c[2] - 104) <= 12)
    r.check(axes >= 10, f"the axes cross at the origin on screen ({axes} axis-grey pixels within 3 px of it)")
    nav = run.app.read().get("navbar")
    cx, cy, cw, ch = run.canvas()
    off = []
    for p_mm in EXTENT_POINTS:
        x, y = run.at(*p_mm)
        inside = cx + 8 <= x <= cx + cw - 8 and cy + 8 <= y <= cy + ch - 8
        on_nav = bool(nav) and nav[0] - 6 <= x <= nav[0] + nav[2] + 6 and nav[1] - 6 <= y <= nav[1] + nav[3] + 6
        in_cube = x >= cx + cw - 140 and y <= cy + 140
        if not inside or on_nav or in_cube:
            off.append((p_mm, (x, y)))
    r.check(not off, f"every place the steps draw at lies on the canvas, clear of the navigation bar and the ViewCube (canvas {[cx, cy, cw, ch]}, navigation bar {nav}; off: {off})")
    r.note(f"the Sketch tab's row: {sum(1 for v in (run.toolbar().get('visible') or {}).values() if v)} of {len(run.toolbar().get('buttons') or {})} buttons in view on this screen (probe, a note)")


def step_1(run: SketchRun) -> None:
    r = run.begin("1", "L: a long line crossed by two; T; hover the middle piece; click; two lines crossed by one; press-drag across both; Esc", STEP_TEXT[1])
    run.clear_to(run.base_undo)
    draw_line(run, [(-40.0, 2.5), (40.0, 2.5)])
    draw_line(run, [(2.5, -17.5), (2.5, 22.5)])
    draw_line(run, [(22.5, -17.5), (22.5, 22.5)])
    run.key_tool("t", "trim")
    r.note(f"T started '{run.tool()}' (probe, a note)")
    hover = run.at(12.5, 2.5)
    pyautogui.moveTo(hover[0], hover[1] + 25, duration=0.2)
    pyautogui.moveTo(*hover, duration=0.2)
    shot0, origin0 = run.view(r, "step_01_highlight", "A long level line crossed by two upright lines; Trim running (its button lit). The piece of the level line between the two upright lines, under the pointer, is drawn in the highlight red; the rest of the level line stays sketch blue.", settle=0.6)
    highlights = run.highlights()
    r.note(f"the probe lists {len(highlights)} highlight piece(s): {highlights} (where to look)")
    red_on = [red_near(shot0, origin0, run.at(x, 2.5), 2) for x in (7.5, 17.5)]
    red_off = [red_near(shot0, origin0, run.at(x, 2.5), 2) for x in (-20.0, 32.5)]
    blue_rest = [blue_near(shot0, origin0, run.at(x, 2.5), 2) for x in (-20.0, 32.5)]
    r.check(all(red_on) and not any(red_off), f"the piece between the crossings is drawn in the highlight red ({red_on}), the rest of the line not ({red_off})")
    r.check(all(blue_rest), f"the rest of the line stays sketch blue ({blue_rest})")
    in_box = count_in(shot0, origin0, highlights[0], is_trim_red) if highlights else 0
    r.check(len(highlights) == 1 and in_box >= 10, f"one highlight piece, red pixels filling the probe's rectangle for it ({in_box})")
    run.click_at(hover)
    run.park()
    shot1, origin1 = run.view(r, "step_01_trimmed", "The clicked middle piece is gone: the level line now stops at each upright line, its two outer pieces still drawn; the status bar starts 'Trimmed this line'; the Trim button still lit (the tool runs on).", settle=0.6)
    gone = [blue_near(shot1, origin1, run.at(x, 2.5), 1, blue_or_red) for x in (7.5, 12.5, 17.5)]
    kept = [blue_near(shot1, origin1, run.at(x, 2.5), 2) for x in (-20.0, -7.5, 32.5)]
    r.check(not any(gone), f"the clicked piece is gone (sketch blue or red there: {gone})")
    r.check(all(kept), f"the rest of the line stays ({kept})")
    run.status_check(r, shot1, origin1, MSG_TRIMMED_ONE, "the status bar reads the trim", 0.7)
    lit = run.tool_lit(shot1, origin1, "sketch.trim")
    r.check(lit is not False and run.tool() == "trim", f"Trim still runs after the click (the Trim button lit: {lit}; probe tool '{run.tool()}')")
    # the stroke: two level lines crossed by one, a press-drag up across both right-hand pieces (left of the navigation
    # bar and above the canvas's bottom edge: the first run drew this geometry 57 to 67 mm below the origin, off the canvas)
    draw_line(run, [(-80.0, -27.5), (-30.0, -27.5)])
    draw_line(run, [(-80.0, -45.0), (-30.0, -45.0)])
    draw_line(run, [(-60.0, -55.0), (-60.0, -17.5)])
    run.key_tool("t", "trim")
    run.drag(run.at(-45.0, -52.0), run.at(-45.0, -20.0), steps=6)
    time.sleep(0.5)
    run.park()
    shot2, origin2 = run.view(r, "step_01_stroke", "Lower left: two level lines crossed by one upright line. After the press-drag stroke up across their right-hand pieces both right-hand pieces are gone; the left-hand pieces and the upright line stay; the status bar reads 'Trimmed 2 curves'.", settle=0.6)
    gone2 = [blue_near(shot2, origin2, run.at(-40.0, y), 1, blue_or_red) for y in (-27.5, -45.0)]
    kept2 = [blue_near(shot2, origin2, run.at(-70.0, y), 2) for y in (-27.5, -45.0)]
    r.check(not any(gone2), f"the stroke removed both right-hand pieces (blue or red at x = -40: {gone2})")
    r.check(all(kept2), f"the left-hand pieces stay ({kept2})")
    run.status_check(r, shot2, origin2, MSG_TRIMMED_TWO, "the status bar reads the stroke's trim", 0.7)
    press("esc")
    time.sleep(0.4)
    shot3, origin3 = run.view(r, "step_01_esc", "Esc ended Trim: the Trim button no longer lit; the drawing unchanged; the status bar still reads 'Trimmed 2 curves' (decision 85: Esc keeps a message shown until the next command, as Enter does).", settle=0.4)
    lit = run.tool_lit(shot3, origin3, "sketch.trim")
    r.check(lit is not True and run.tool() == "", f"Esc ends Trim (U20; the Trim button lit: {lit}; probe tool '{run.tool()}')")
    run.status_check(r, shot3, origin3, MSG_TRIMMED_TWO, "Esc kept the stroke's message on the status bar (decision 85)", 0.7)
    confirm_rows(run.results, 1)


def step_2(run: SketchRun) -> None:
    r = run.begin("2", "L two lines; Extend: hover the parallel line's end, click (nothing ahead); L two crossing lines; Extend: hover the short line's end, click, click again", STEP_TEXT[2])
    run.clear_to(run.base_undo)
    a, b = draw_line(run, [(-40.0, 2.5), (-10.0, 2.5)])
    short = lines_between(run, a, b)
    draw_line(run, [(-40.0, -22.5), (-10.0, -22.5)])  # parallel to the first: its extension meets nothing
    if not click_button(run, r, "sketch.extend", "extend"):
        return
    near = run.at(-14.0, -22.5)
    pyautogui.moveTo(near[0], near[1] + 25, duration=0.2)
    pyautogui.moveTo(*near, duration=0.2)
    shot0, origin0 = run.view(r, "step_02_nothing_ahead_hover", "Two short level lines; Extend running; the pointer on the right end of the lower line, which has nothing ahead of it: no red preview beyond its end.", settle=0.6)
    ahead = [red_near(shot0, origin0, run.at(x, -22.5), 2) for x in (-5.0, 10.0)]
    r.check(not any(ahead) and not run.highlights(), f"a line with nothing ahead previews no extension (red beyond its end: {ahead}; the probe lists {len(run.highlights())} highlight pieces)")
    run.click_at(near)
    shot1, origin1 = run.view(r, "step_02_nothing_ahead", "After the click the lower line is unchanged and the status bar reads 'The line's extension meets no other curve, so there is nothing to extend to'.", settle=0.6)
    run.status_check(r, shot1, origin1, MSG_NOTHING_AHEAD, "the status bar reads the plain message", 0.6)
    r.check(not blue_near(shot1, origin1, run.at(-5.0, -22.5), 2), "and the line did not grow")
    # two lines across the first line's way
    draw_line(run, [(20.0, -17.5), (20.0, 22.5)])
    draw_line(run, [(45.0, -17.5), (45.0, 22.5)])
    if not click_button(run, r, "sketch.extend", "extend"):
        return
    near = run.at(-14.0, 2.5)
    pyautogui.moveTo(near[0], near[1] + 25, duration=0.2)
    pyautogui.moveTo(*near, duration=0.2)
    shot2, origin2 = run.view(r, "step_02_preview", "Two upright lines now stand right of the upper level line; hovering its right end previews the extension in red from its end to the first upright line, and no further.", settle=0.6)
    highlights = run.highlights()
    r.note(f"the probe lists {len(highlights)} highlight piece(s): {highlights} (where to look)")
    red = [red_near(shot2, origin2, run.at(x, 2.5), 2) for x in (-2.5, 5.0, 12.5)]
    stop = blue_near(shot2, origin2, run.at(27.5, 2.5), 1, blue_or_red)
    r.check(all(red) and not stop, f"the extension previews in red up to the crossing ({red}) and stops there (drawn past it: {stop})")
    run.click_at(near)
    run.park()
    shot3, origin3 = run.view(r, "step_02_extended", "After the click the upper line reaches the first upright line, sketch blue all the way, nothing past it; the status bar starts 'Extended this line'.", settle=0.6)
    reach = coverage(shot3, origin3, run.at(-10.0, 2.5), run.at(20.0, 2.5))
    r.check(reach >= 0.9 and not blue_near(shot3, origin3, run.at(27.5, 2.5), 1), f"the click lengthened the line to the second line (sketch blue along the extension {reach:.2f}, nothing past it)")
    run.status_check(r, shot3, origin3, MSG_EXTENDED, "the status bar reads the extension", 0.7)
    if short:
        e = run.entity(short)["points"]["end"]
        r.note(f"the line's end now at {tuple(e)}, the second line at {run.at(20.0, 2.5)} (probe positions)")
    again = run.at(16.0, 2.5)
    pyautogui.moveTo(again[0], again[1] + 25, duration=0.2)
    pyautogui.moveTo(*again, duration=0.2)
    shot4, origin4 = run.view(r, "step_02_second_preview", "Hovering the line's new end previews in red the extension on to the second upright line.", settle=0.6)
    red2 = [red_near(shot4, origin4, run.at(x, 2.5), 2) for x in (27.5, 37.5)]
    r.check(all(red2), f"hovered again, the extension to the third line previews ({red2})")
    run.click_at(again)
    run.park()
    shot5, origin5 = run.view(r, "step_02_chained", "A second click: the line now reaches the second upright line (U20, Extend chains), nothing past it; the status bar reads 'Extended this line to the ... line; replaced the Coincident constraint ...' (its end may be cut off at the window's width, the rest in the tooltip).", settle=0.6)
    reach2 = coverage(shot5, origin5, run.at(20.0, 2.5), run.at(45.0, 2.5))
    r.check(reach2 >= 0.9 and not blue_near(shot5, origin5, run.at(52.5, 2.5), 1), f"a second click reaches the third line (U20; sketch blue along it {reach2:.2f}, nothing past it)")
    run.status_check(r, shot5, origin5, MSG_EXTENDED, "the status bar reads the second extension", 0.7)
    run.status_note(r, shot5, origin5, "replaced the Coincident constraint", "and names the point-on-curve coincident it replaced (decision 11, U45)")
    press("esc")
    confirm_rows(run.results, 2)


def circle_crossings(hub, rim: float, a, b) -> list[tuple[int, int]]:
    """Where the segment from ``a`` to ``b`` crosses the circle round ``hub`` of radius ``rim`` (screen pixels)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    fx, fy = a[0] - hub[0], a[1] - hub[1]
    qa, qb, qc = dx * dx + dy * dy, 2 * (fx * dx + fy * dy), fx * fx + fy * fy - rim * rim
    disc = qb * qb - 4 * qa * qc
    if qa == 0 or disc < 0:
        return []
    ts = ((-qb - math.sqrt(disc)) / (2 * qa), (-qb + math.sqrt(disc)) / (2 * qa))
    return [(round(a[0] + t * dx), round(a[1] + t * dy)) for t in ts if 0.0 <= t <= 1.0]


def step_3(run: SketchRun) -> None:
    r = run.begin("3", "C a circle, L a line across it; Break: hover the circle, one click; L a line that crosses nothing; Break: click it", STEP_TEXT[3])
    run.clear_to(run.base_undo)
    centre, radius = (2.5, 2.5), 15.0
    cid = draw_circle(run, centre, radius)
    ends = draw_line(run, [(-27.5, 2.5), (32.5, 2.5)])
    draw_line(run, [(-60.0, -40.0), (-30.0, -40.0)])  # crosses nothing
    # the click is about 10 px from the sketch origin: it snapped there until X21 made a snap's reach a true 8 px (N1's reading; session 8c's
    # markers were sampled 7 to 9 px off), so the circle and the crossings are looked for where the probe puts them, snapped or not
    pts = (run.entity(cid).get("points") or {}) if cid else {}
    hub = tuple(pts.get("center") or run.at(*centre))
    rim = math.dist(hub, pts["east"]) if pts.get("east") else radius * run.px_per_mm()
    line = run.entity(lines_between(run, *ends) or "").get("points") or {}
    crossings = circle_crossings(hub, rim, line["start"], line["end"]) if line else []
    r.note(f"the circle's centre at {tuple(round(v, 2) for v in run.to_mm(hub))} mm, its radius {rim / run.px_per_mm():.2f} mm; the line crosses it at {crossings} (probe positions, where to look)")
    if not click_button(run, r, "sketch.break", "break"):
        return
    count0 = len(run.entities())
    top = (round(hub[0]), round(hub[1] - rim))
    pyautogui.moveTo(top[0], top[1] - 25, duration=0.2)
    pyautogui.moveTo(*top, duration=0.2)
    shot0, origin0 = run.view(r, "step_03_hover", "A fresh circle crossed by a level line, a lone line at the lower left; Break running; hovering the circle shows its two split points (small markers on the circle where the line crosses it).", settle=0.6)
    markers = [count_near(shot0, origin0, p, 7) for p in crossings]
    r.check(len(markers) == 2 and all(m >= 6 for m in markers), f"hovered, the circle shows its split points where the line crosses it ({markers} blue-cyan marker pixels within 7 px of each crossing, at {crossings})")
    run.click_at(top)
    run.park()
    shot1, origin1 = run.view(r, "step_03_broken", "Dwayne's unchecked step, one click on the fresh crossed circle: the circle is still drawn whole (now two arcs meeting at the crossings) and the status bar reads 'Broke this circle into 2 pieces' (his F4 expectation).", settle=0.6)
    count1 = len(run.entities())
    r.note(f"entities before the break {count0}, after {count1}; arcs now {run.entity_ids('arc')} (probe, a note)")
    r.check(count1 == count0 + 1, f"the entity count rose by one: the circle is two arcs ({count0} to {count1}, probe)")
    cov = circle_coverage(shot1, origin1, hub, rim, 2)
    r.check(cov >= 0.85, f"the circle's pixels are all still drawn ({cov:.2f} of 48 points round it)")
    run.status_check(r, shot1, origin1, MSG_BROKE, "the status bar reads the break", 0.7)
    lone = run.at(-45.0, -40.0)
    pyautogui.moveTo(lone[0], lone[1] + 25, duration=0.2)
    pyautogui.moveTo(*lone, duration=0.2)
    time.sleep(0.3)
    run.click_at(lone)
    shot2, origin2 = run.view(r, "step_03_refused", "A click on the lone line at the lower left (it crosses nothing) changes nothing: the line still whole, the status bar reads 'This line crosses no other curve, so there is nowhere to break it'.", settle=0.6)
    run.status_check(r, shot2, origin2, MSG_NOWHERE_TO_BREAK, "Break on a line that crosses nothing is refused with the message", 0.6)
    r.check(len(run.entities()) == count1 and coverage(shot2, origin2, run.at(-60.0, -40.0), run.at(-30.0, -40.0)) >= 0.9, "and nothing changed (the line still drawn whole, the entity count the same)")
    press("esc")
    confirm_rows(run.results, 3)


def arc_drawn(run: SketchRun, shot, origin, centre_mm, radius_mm: float, angles) -> list[bool]:
    return [blue_near(shot, origin, run.at(centre_mm[0] + radius_mm * math.cos(math.radians(a)), centre_mm[1] + radius_mm * math.sin(math.radians(a))), 1) for a in angles]


def step_4(run: SketchRun) -> None:
    r = run.begin("4", "R a 60 x 30 rectangle; Fillet: bottom line, right line, 5, Enter; right line, top line; Enter; Fillet: bottom line, top line; Fillet: a corner point", STEP_TEXT[4])
    run.clear_to(run.base_undo)
    draw_rect(run, (-30.0, -12.5), (30.0, 17.5))
    if not click_button(run, r, "sketch.fillet", "fillet"):
        return
    run.click_mm(15.0, -12.5)  # the bottom line
    run.click_mm(30.0, 2.5)  # the right line: the fillet waits with the Radius box open
    box = run.wait_box("tool:radius")
    pyautogui.moveTo(*run.at(-45.0, 30.0), duration=0.3)
    shot0, origin0 = run.view(r, "step_04_pending", "A 60 x 30 rectangle; Fillet running with its bottom and right sides picked: a pending arc at the bottom right corner with an amber radius grip on it, and a Radius box on the canvas (no titled dialog, U35).", settle=0.6)
    r.check(box is not None, f"a Radius box opens on the canvas with the pair pending (probe purpose '{(box or {}).get('purpose')}', caption '{(box or {}).get('caption_text')}'; U35: no titled dialog)")
    grip = run.grips().get("radius")
    amber = count_in(shot0, origin0, grip, is_handle_amber) if grip else 0
    r.check(grip is not None and amber >= 6, f"the radius grip is drawn on the pending arc ({amber} amber pixels in its box)")
    typed("5")
    press("enter")
    time.sleep(0.6)
    run.park()
    shot1, origin1 = run.view(r, "step_04_first_fillet", "5 and Enter: the bottom right corner rounded by a 5 mm arc, the corner point gone, two tangent badges by the arc's ends, a radius dimension reading R5; the status bar 'Filleted the first line and the second line with a 5 mm radius ...'; the Fillet button still lit (U35).", settle=0.6)
    arc1 = arc_drawn(run, shot1, origin1, (25.0, -7.5), 5.0, (-80, -65, -25, -10))
    r.check(all(arc1), f"a 5 mm arc is drawn at the bottom right corner ({arc1})")
    r.check(not blue_near(shot1, origin1, run.at(30.0, -12.5), 1), "the corner itself is gone")
    tangents = run.badges_of("tangent")
    ok, counts = badge_drawn(shot1, origin1, [rect for rects in tangents.values() for rect in rects])
    r.check(len(tangents) == 2 and ok, f"two tangent badges are drawn ({len(tangents)} tangents; badge-grey pixels {counts})")
    dims = list(run.dimensions())
    if dims:
        run.reads(r, shot1, origin1, dims[-1], "R5", "the radius dimension reads R5")
    else:
        r.check(False, "no radius dimension came with the fillet")
    run.status_check(r, shot1, origin1, MSG_FILLETED, "the status bar names the fillet and its 5 mm radius", 0.6)
    lit = run.tool_lit(shot1, origin1, "sketch.fillet")
    r.check(lit is not False and run.tool() == "fillet", f"the tool still runs (U35; the Fillet button lit: {lit}; probe tool '{run.tool()}')")
    run.click_mm(30.0, 7.5)  # the right line again, near the top corner
    run.click_mm(15.0, 17.5)  # the top line: filleted at once with the carried 5 mm
    time.sleep(0.6)
    run.park()
    shot2, origin2 = run.view(r, "step_04_second_fillet", "The right and top sides clicked: the top right corner also rounded at 5 mm at once, no Radius box asked.", settle=0.6)
    arc2 = arc_drawn(run, shot2, origin2, (25.0, 12.5), 5.0, (10, 25, 65, 80))
    r.check(all(arc2) and not blue_near(shot2, origin2, run.at(30.0, 17.5), 1), f"the next corner rounds at 5 mm at once, no box ({arc2}; the corner gone)")
    r.check(run.value_box("tool:radius") is None, "no Radius box waited for the second pair (probe, where a box would be)")
    dims2 = list(run.dimensions())
    r.note(f"dimensions now {dims2}, the app draws {[run.dimension_label(d) for d in dims2]} (a note)")
    press("enter")
    time.sleep(0.5)
    shot3, origin3 = run.view(r, "step_04_enter_ends", "Enter with nothing pending ended Fillet: its button no longer lit; the two fillets stay; the status bar still reads the second fillet's 'Filleted ... with a 5 mm radius' (decision 77(c): Enter keeps a message shown until the next command).", settle=0.4)
    lit = run.tool_lit(shot3, origin3, "sketch.fillet")
    r.check(lit is not True and run.tool() == "", f"Enter with nothing pending ends the tool (U35; the Fillet button lit: {lit}; probe tool '{run.tool()}')")
    run.status_check(r, shot3, origin3, MSG_FILLETED, "Enter kept the fillet's message on the status bar (decision 77(c))", 0.6)
    # parallel lines: refused
    if not click_button(run, r, "sketch.fillet", "fillet"):
        return
    entities = len(run.entities())
    run.click_mm(-15.0, -12.5)  # the bottom line
    run.click_mm(-15.0, 17.5)  # the top line, parallel to it
    shot4, origin4 = run.view(r, "step_04_parallel", "Fillet on the bottom and top sides, which are parallel: nothing made, no Radius box; the status bar reads 'Two parallel lines cannot be filleted' (U19).", settle=0.6)
    run.status_check(r, shot4, origin4, MSG_PARALLEL, "Fillet on two parallel lines is refused (U19)", 0.6)
    r.check(len(run.entities()) == entities and run.value_box("tool:radius") is None, "nothing was made and no Radius box opened")
    press("esc")
    time.sleep(0.3)
    # a corner vertex: refused
    if not click_button(run, r, "sketch.fillet", "fillet"):
        return
    run.click_mm(-30.0, -12.5)  # the bottom left corner point
    shot5, origin5 = run.view(r, "step_04_corner", "A click on the bottom left corner point: nothing made; the status bar reads 'Fillet rounds the corner between two curves: click each of the two curves, not the corner point' (U19; it may be cut off at the window's width).", settle=0.6)
    run.status_check(r, shot5, origin5, "Fillet rounds the corner between two curves", "a click on a corner vertex is refused (U19)", 0.6)
    r.note(f"the full message is '{MSG_CORNER}' (from the unit test; the status bar may shorten it)")
    r.check(len(run.entities()) == entities, "nothing was made")
    press("esc")
    confirm_rows(run.results, 4)


def step_5(run: SketchRun) -> None:
    r = run.begin("5", "R a rectangle; click a side; O; cursor outside; 3 in Offset position; OK; S, Esc, Ctrl+Z, Ctrl+Y; double-click the dimension, 4, Enter; click the badge, Del; L a line, X; click it, O, 3, OK; S, Esc, Ctrl+Z, Ctrl+Y", STEP_TEXT[5])
    run.clear_to(run.base_undo)
    draw_rect(run, (-30.0, -12.5), (30.0, 17.5))
    corners = ((-30.0, -12.5), (30.0, -12.5), (30.0, 17.5), (-30.0, 17.5))
    run.click_mm(2.5, -12.5)  # the bottom side
    time.sleep(0.3)
    run.key_tool("o", "offset")
    dialog = run.wait_dialog("offset_dialog")
    if dialog is None:
        run.fail(r, "no_offset_dialog", "the Offset dialog did not open in the Command panel")
        return
    time.sleep(0.5)
    restore_window(run, r, "step 5, the Offset dialog open")
    outside = run.at(2.5, -30.0)
    pyautogui.moveTo(*outside, duration=0.3)
    time.sleep(0.4)
    shot0, origin0 = run.view(r, "step_05_dialog", "A 60 x 30 rectangle, its four sides in the selection colour. The Offset dialog in the Command panel: Sketch curves '4 curves (a closed chain)', Offset position (following the cursor), Direction 'One Side', Flip, OK and Cancel, all in view with no scroll bar (decision 43). The cursor below the rectangle: a preview loop outside it with an amber distance grip.", settle=0.4)
    dialog_in_view(run, r, "offset_dialog", ("curves", "distance", "direction", "flip"))
    combo_reads(run, r, shot0, origin0, "offset_dialog", "direction", "One Side")
    curves = run.widget("offset_dialog", "curves") or {}
    reading = run.control_text("offset_curves", within="dock:command_dialogs")
    r.check(text_matches(reading, "4 curves", 0.6), f"Sketch curves reads the whole loop, 4 curves ('{reading}'; the probe text '{curves.get('text')}')")
    preview = [blue_near(shot0, origin0, run.at(x, y), 3, lambda c: max(c[:3]) >= 90 and not is_sketch_blue(c)) for x, y in ((2.5, -30.0),)]
    r.note(f"a preview under the cursor outside the rectangle (bright, not sketch blue, within 3 px: {preview}; a note)")
    grip = run.grips().get("distance")
    r.check(grip is not None and count_in(shot0, origin0, grip, is_handle_amber) >= 6, f"the distance grip is drawn on the preview ({count_in(shot0, origin0, grip, is_handle_amber) if grip else 0} amber pixels)")
    if not type_field(run, r, "offset_dialog", "distance", "3"):
        return
    dims0 = set(run.dimensions())
    if not ok_dialog(run, r, "offset_dialog"):
        run.fail(r, "ok_did_not_close", "OK did not close the Offset dialog")
        return
    run.park()
    shot1, origin1 = run.view(r, "step_05_offset", "3 typed and OK: a second loop 3 mm outside the rectangle, an offset dimension reading 3 and one offset badge; the dialog gone from the Command panel; the status bar reads 'Offset this line's chain of 4 curves by 3 mm'.", settle=0.6)

    def corner_pixels(shot, origin, d: float, radius: int = 1) -> list[bool]:
        return [blue_near(shot, origin, run.at(x + (1 if x > 0 else -1) * d, y + (1 if y > 0 else -1) * d), radius) for x, y in corners]

    out3 = corner_pixels(shot1, origin1, 3.0)
    r.check(all(out3), f"a loop 3 mm out: sketch blue at each projected corner ({out3})")
    r.check(all(corner_pixels(shot1, origin1, 0.0)), "the rectangle itself stays")
    run.status_check(r, shot1, origin1, MSG_OFFSET_LOOP, "the status bar reads the offset", 0.6)
    dims = [d for d in run.dimensions() if d not in dims0]
    if dims:
        run.reads(r, shot1, origin1, dims[0], "3", "the offset dimension reads 3")
    else:
        r.check(False, "no offset dimension came with the loop")
    links = run.badges_of("offset")
    ok, counts = badge_drawn(shot1, origin1, [rect for rects in links.values() for rect in rects])
    r.check(len(links) == 1 and ok, f"one offset badge is drawn ({len(links)} offset links; badge-grey pixels {counts})")
    after_ok(run, r, "step_05_loop", "canvas",
             undone="Ctrl+Z: the 3 mm loop, its offset dimension and its badge gone; the rectangle alone.",
             redone="Ctrl+Y: the loop 3 mm out, the dimension reading 3 and the offset badge back, as right after OK.",
             undo_check=lambda s, o: (not any(corner_pixels(s, o, 3.0)) and all(corner_pixels(s, o, 0.0)), f"the loop is gone, the rectangle stays (corners at 3 mm {corner_pixels(s, o, 3.0)})"),
             redo_check=lambda s, o: (all(corner_pixels(s, o, 3.0)), f"the loop is back (corners at 3 mm {corner_pixels(s, o, 3.0)})"))
    dims = [d for d in run.dimensions() if d not in dims0]  # read again after the undo and redo
    if not dims:
        return
    rect = run.dimensions().get(dims[0])
    pyautogui.moveTo(rect[0] + rect[2] // 2, rect[1] + rect[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    box = run.wait_box("dimension:")
    if box is None:
        r.check(False, "the double-click on the dimension opened no value box")
    else:
        typed("4")
        press("enter")
        time.sleep(0.6)
    press("esc")
    run.park()
    shot2, origin2 = run.view(r, "step_05_four", "The dimension double-clicked, 4 typed, Enter: the outer loop moved out to 4 mm and the dimension reads 4.", settle=0.6)
    out4 = corner_pixels(shot2, origin2, 4.0)
    r.check(all(out4) and not any(corner_pixels(shot2, origin2, 3.0, 0)), f"4 typed: the loop moved out to 4 mm (corners at 4 mm {out4}; at 3 mm {corner_pixels(shot2, origin2, 3.0, 0)})")
    run.reads(r, shot2, origin2, dims[0], "4", "the dimension reads 4")
    badge = next(iter(run.badges_of("offset").values()), [None])[0]
    if badge is None:
        r.check(False, "no offset badge to click")
        return
    dim_rect = run.dimensions().get(dims[0])
    badge_before = crop(shot2, origin2, badge)
    text_before = count_in(shot2, origin2, dim_rect, is_text_white) if dim_rect else 0
    run.click_rect(badge)
    time.sleep(0.3)
    press("delete")
    time.sleep(0.6)
    run.park()
    shot3, origin3 = run.view(r, "step_05_badge_deleted", "The offset badge clicked and deleted: the badge and the offset dimension gone; the outer loop still drawn, now free geometry.", settle=0.6)
    # the rectangle's own Horizontal and Vertical badges sit at the same anchors (the first run read one of them as the
    # offset badge still there), so the verdict is the drawing in the badge's box changing and the probe listing no link
    changed = region_diff(badge_before, crop(shot3, origin3, badge))
    r.check(changed > 3.0 and not run.badges_of("offset"), f"the offset badge is gone: the drawing in its box changed (mean difference {changed:.1f}) and the probe lists no offset link")
    text_after = count_in(shot3, origin3, dim_rect, is_text_white) if dim_rect else 0
    r.check(dim_rect is not None and text_before >= 3 and text_after <= text_before * 0.3 and dims[0] not in run.dimensions(), f"the offset dimension went with it (text-white pixels in its box {text_before} before, {text_after} after; a 12 px '4' has only a few)")
    r.check(all(corner_pixels(shot3, origin3, 4.0)), "the loop stays as free geometry")
    r.note(f"the DOF label now '{run.dof(shot3, origin3)[1]}' (a note)")
    # a construction line offsets too (U21)
    draw_line(run, [(-85.0, -45.0), (-55.0, -45.0)])
    make_construction(run, (-70.0, -45.0))
    run.park()
    shot4, origin4 = run.view(r, "step_05_construction_line", "At the lower left a new level line, turned to construction with X: drawn dashed.", settle=0.5)
    bare, on = dashed_coverage(shot4, origin4, run.at(-83.0, -45.0), run.at(-57.0, -45.0)), coverage(shot4, origin4, run.at(-83.0, -45.0), run.at(-57.0, -45.0))
    r.note(f"the line after X: bare coverage {bare:.2f}, neighbourhood coverage {on:.2f} (a dashed line reads low bare; a note)")
    run.click_mm(-70.0, -45.0)
    time.sleep(0.3)
    run.key_tool("o", "offset")
    if run.wait_dialog("offset_dialog") is None:
        run.fail(r, "no_offset_dialog_2", "the Offset dialog did not open for the construction line")
        return
    below = run.at(-70.0, -55.0)
    pyautogui.moveTo(*below, duration=0.3)
    time.sleep(0.4)
    cx, cy, cw, ch = run.canvas()
    pyautogui.moveTo(cx + cw - 6, below[1], duration=0.3)  # leave the canvas level with the cursor, still below the line: the preview keeps that side (the first run's straight move to the field crossed the line's level on the canvas and the copy went above)
    time.sleep(0.2)
    dims1 = set(run.dimensions())
    if not type_field(run, r, "offset_dialog", "distance", "3"):
        return
    ok_dialog(run, r, "offset_dialog")
    run.park()
    shot5, origin5 = run.view(r, "step_05_construction", "The construction line offset by 3: a dashed copy 3 mm below it with an offset dimension reading 3; the status bar reads 'Offset this line by 3 mm' (U21).", settle=0.6)
    copy_cov = coverage(shot5, origin5, run.at(-83.0, -48.0), run.at(-57.0, -48.0))
    r.check(copy_cov >= 0.4, f"the construction line offsets too: a copy 3 mm below it ({copy_cov:.2f} of 12 samples sketch blue within 2 px; dashed) (U21)")
    run.status_check(r, shot5, origin5, MSG_OFFSET_LINE, "the status bar reads the offset", 0.6)
    new_dims = [d for d in run.dimensions() if d not in dims1]
    if new_dims:
        run.reads(r, shot5, origin5, new_dims[0], "3", "its offset dimension reads 3")
    after_ok(run, r, "step_05_construction", "canvas",
             undone="Ctrl+Z: the dashed copy and its dimension gone; the construction line alone at the lower left.",
             redone="Ctrl+Y: the dashed copy 3 mm below the line and its dimension back.",
             undo_check=lambda s, o: (coverage(s, o, run.at(-83.0, -48.0), run.at(-57.0, -48.0)) <= 0.15, f"the copy is gone ({coverage(s, o, run.at(-83.0, -48.0), run.at(-57.0, -48.0)):.2f} of its samples drawn)"),
             redo_check=lambda s, o: (coverage(s, o, run.at(-83.0, -48.0), run.at(-57.0, -48.0)) >= 0.4, f"the copy is back ({coverage(s, o, run.at(-83.0, -48.0), run.at(-57.0, -48.0)):.2f} of its samples drawn)"))
    confirm_rows(run.results, 5)


def step_6(run: SketchRun) -> None:
    r = run.begin("6", "L a vertical line, X; C two circles; click one, Ctrl+click the other; Mirror; click the line; OK; S, Esc, Ctrl+Z, Ctrl+Y; drag a circle's centre", STEP_TEXT[6])
    run.clear_to(run.base_undo)
    draw_line(run, [(2.5, -30.0), (2.5, 30.0)])
    make_construction(run, (2.5, 12.5))
    c1, r1 = (-20.0, -10.0), 5.0
    c2, r2 = (-25.0, 12.0), 4.0
    id1, id2 = draw_circle(run, c1, r1), draw_circle(run, c2, r2)
    run.click_mm(c1[0] + r1, c1[1])
    run.click_mm(c2[0] + r2, c2[1], hold=("ctrl",))
    time.sleep(0.3)
    r.note(f"selected before Mirror (probe, a note): {run.selection()}")
    if not click_button(run, r, "sketch.mirror", "mirror"):
        return
    if run.wait_dialog("mirror_dialog") is None:
        run.fail(r, "no_mirror_dialog", "the Mirror dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 6, the Mirror dialog open")
    objects = run.widget("mirror_dialog", "objects") or {}
    if objects.get("text") != "2 selected":  # the selection did not carry: pick the circles through the Objects selector
        r.note(f"the Objects selector read '{objects.get('text')}' after the pre-selection; the circles are picked through the selector")
        click_widget(run, r, "mirror_dialog", "objects")
        for c, rad, cid in ((c1, r1, id1), (c2, r2, id2)):
            if cid not in run.selection():
                run.click_mm(c[0] + rad, c[1])
        click_widget(run, r, "mirror_dialog", "line")
    shot0, origin0 = run.view(r, "step_06_dialog", "A dashed vertical construction line and two circles left of it, both in the selection colour. The Mirror dialog in the Command panel: Objects '2 selected', Mirror Line (its selector active: drawn pressed in the accent blue, decision 72; Objects not), OK and Cancel, in view.", settle=0.4)
    dialog_in_view(run, r, "mirror_dialog", ("objects", "line"))
    selector_reads(run, r, shot0, origin0, "mirror_dialog", "objects", "2 selected", "Objects")
    selector_pressed(run, r, shot0, origin0, "mirror_dialog", "line", ("objects",), "the Mirror Line selector")
    run.click_mm(2.5, -20.0)  # the mirror line
    time.sleep(0.4)
    m1, m2 = (2 * 2.5 - c1[0], c1[1]), (2 * 2.5 - c2[0], c2[1])
    if not ok_dialog(run, r, "mirror_dialog"):
        run.fail(r, "ok_did_not_close", "OK did not close the Mirror dialog")
        return
    run.park()
    shot1, origin1 = run.view(r, "step_06_mirrored", "OK: two mirrored circles right of the line at the mirrored places, the originals still left of it, symmetry badges by each pair; the dialog gone; the status bar reads 'Mirrored 2 objects about the mirror line'.", settle=0.6)
    cov = [run.circle_at(shot1, origin1, m1, r1), run.circle_at(shot1, origin1, m2, r2)]
    r.check(all(c >= 0.85 for c in cov), f"two mirrored circles are drawn at the mirrored centres ({[round(c, 2) for c in cov]} of 48 points each)")
    r.check(run.circle_at(shot1, origin1, c1, r1) >= 0.85 and run.circle_at(shot1, origin1, c2, r2) >= 0.85, "the originals stay")
    symmetries = run.badges_of("symmetric")
    ok, counts = badge_drawn(shot1, origin1, [rect for rects in symmetries.values() for rect in rects])
    r.check(len(symmetries) == 2 and ok, f"a symmetry badge per pair is drawn ({len(symmetries)} Symmetry constraints; badge-grey pixels {counts})")
    run.status_check(r, shot1, origin1, MSG_MIRRORED, "the status bar reads the mirror", 0.6)
    after_ok(run, r, "step_06_mirror", "canvas",
             undone="Ctrl+Z: the two mirrored circles and their symmetry badges gone; the originals and the dashed line stay.",
             redone="Ctrl+Y: the two mirrored circles and their badges back.",
             undo_check=lambda s, o: (all(run.circle_at(s, o, m, rad, 1) <= 0.2 for m, rad in ((m1, r1), (m2, r2))), "the copies are gone"),
             redo_check=lambda s, o: (all(run.circle_at(s, o, m, rad) >= 0.85 for m, rad in ((m1, r1), (m2, r2))), "the copies are back"))
    # drag an original's centre: its mirror follows
    pairs = {refs[0]: refs[1] for refs in run.constraints("symmetric").values() if len(refs) >= 2}
    copy = pairs.get(id1)
    start = run.at(*c1)
    target = run.at(c1[0] + 8.0, c1[1])
    run.drag(start, target, steps=8)
    time.sleep(0.5)
    run.park()
    shot2, origin2 = run.view(r, "step_06_dragged", "The lower original's centre dragged 8 mm right: its mirror copy moved with it and is still its mirror image about the dashed line (the free line may have shifted a little too).", settle=0.6)
    if copy and copy in run.entities():
        # the construction mirror line is free, so the solve may move it with the drag (the first run: the line 3 mm, the
        # copy 1.5 mm); the Symmetry holds when the copy is drawn at the original's image about the line as it lies now
        # the mirror line by the Symmetry's own reference, never by a literal id: since Phase 2.5 item E2 an id is not
        # given twice, so after the earlier steps' undos the line is no longer L1 (session PP3, S27)
        entities = run.entities()
        mirror = next((ref for refs in run.constraints("symmetric").values() if id1 in refs for ref in refs
                       if ref in entities and ref not in (id1, copy) and "start" in run.entity(ref)["points"]), None)
        line_pts = run.entity(mirror)["points"] if mirror else None
        pts = run.entity(copy)["points"]
        radius_px = math.dist(pts["center"], pts["east"])
        original_now = run.to_mm(run.entity(id1)["points"]["center"])
        if line_pts:
            a, b = run.to_mm(line_pts["start"]), run.to_mm(line_pts["end"])
            ux, uy = b[0] - a[0], b[1] - a[1]
            norm = math.hypot(ux, uy) or 1.0
            ux, uy = ux / norm, uy / norm
            dx, dy = original_now[0] - a[0], original_now[1] - a[1]
            along = dx * ux + dy * uy
            foot = (a[0] + along * ux, a[1] + along * uy)
            image = (2 * foot[0] - original_now[0], 2 * foot[1] - original_now[1])
        else:
            image = (2 * 2.5 - original_now[0], original_now[1])
        at_image = circle_coverage(shot2, origin2, run.at(*image), radius_px, 2)
        off = math.dist(pts["center"], run.at(*image)) / run.px_per_mm()
        moved_original = math.dist(original_now, c1)
        moved_copy = math.dist(pts["center"], run.at(*m1)) / run.px_per_mm()
        r.check(at_image >= 0.85 and off <= 1.0 and moved_original >= 4.0, f"the mirror follows the drag: the original moved {moved_original:.1f} mm and its copy is drawn at the original's image about the mirror line as it now lies ({at_image:.2f} of 48 points round that place; the probe's copy centre {off:.1f} mm from it)")
        r.note(f"the copy moved {moved_copy:.1f} mm from where it was; the mirror line is free construction geometry, so the solve may move it with the drag (a note)")
        r.check(not blue_near(shot2, origin2, run.at(m1[0] + r1, m1[1]), 1) or moved_copy >= 2.0, "and the copy is no longer where it was")
    else:
        r.check(False, f"no Symmetry copy of {id1} to look at ({pairs})")
    confirm_rows(run.results, 6)


def step_7(run: SketchRun) -> None:
    r = run.begin("7", "C a circle; Rectangular Pattern; click it; Spacing, 20, 2, 15; OK; S, Esc, Ctrl+Z, Ctrl+Y; double-click the badge, untick a copy, OK; S, Esc, Ctrl+Z, Ctrl+Y; Ctrl+Z twice; Ctrl+Y; D on the seed, 12; D on a copy", STEP_TEXT[7])
    run.clear_to(run.base_undo)
    seed, radius = (-25.0, -10.0), 4.0
    draw_circle(run, seed, radius)
    copies = [(seed[0] + i * 20.0, seed[1] + j * 15.0) for j in (0, 1) for i in (0, 1, 2) if (i, j) != (0, 0)]
    far = (seed[0] + 40.0, seed[1] + 15.0)
    name = "pattern_rectangular_dialog"
    if not click_button(run, r, "sketch.pattern.rectangular", "pattern.rectangular"):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_pattern_dialog", "the Rectangular Pattern dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 7, the Rectangular Pattern dialog open")
    shot0, origin0 = run.view(r, "step_07_dialog", "A circle. The Rectangular Pattern dialog in the Command panel with its defaults (U60): Objects, Direction 1 'X axis', Distance Type 'Extent', Quantity 1 '3', Distance 1 '10', Direction Type 1, Direction 2 'Y axis', Quantity 2 '3', Distance 2 '10', Direction Type 2, OK and Cancel; every row in view with no scroll bar (decision 43; the Sketch Palette squeezed to its least height beside the dialog, or shrunk to its title bar where the column cannot hold both, U71).", settle=0.4)
    dialog_in_view(run, r, name, ("objects", "distance_type", "quantity1", "distance1", "quantity2", "distance2"))
    for key, expected in (("quantity1", "3"), ("distance1", "10"), ("quantity2", "3"), ("distance2", "10")):
        reading = widget_text(run, shot0, origin0, name, key, expected)
        r.check(short_match(reading, expected), f"the dialog opens with {key.replace('quantity', 'Quantity ').replace('distance', 'Distance ')} {expected} (U60; '{reading}')")
    combo_reads(run, r, shot0, origin0, name, "distance_type", "Extent")
    run.click_mm(seed[0] + radius, seed[1])  # the circle: the Objects selector is active first
    time.sleep(0.3)
    if not pick_combo(run, r, name, "distance_type", 1, "Spacing", "step_07_spacing", "The circle in the selection colour, Objects '1 selected'; Distance Type now reads Spacing; a 3 x 3 preview."):
        return
    type_field(run, r, name, "distance1", "20")
    type_field(run, r, name, "quantity2", "2")
    type_field(run, r, name, "distance2", "15")
    time.sleep(0.5)
    shot1, origin1 = run.view(r, "step_07_preview", "Spacing, Distance 1 20, Quantity 2 2, Distance 2 15: five faint preview circles in a 3 x 2 grid from the seed (20 mm along X, 15 mm along Y), a check box drawn at each copy.", settle=0.5)
    checks = run.pattern_checks()
    r.note(f"the probe lists {len(checks)} copy check boxes: {sorted(checks)} (where to look)")
    drawn_boxes = [count_in(shot1, origin1, c["rect"], lambda px: max(px[:3]) >= 150) for c in checks.values()]
    r.check(len(checks) == 5 and all(n >= 4 for n in drawn_boxes), f"a check box is drawn at each of the five previewed copies ({drawn_boxes} light pixels in each)")
    previews = [blue_near(shot1, origin1, run.at(c[0] + radius, c[1]), 2, lambda px: max(px[:3]) >= 90 and not is_sketch_blue(px)) for c in copies]
    r.note(f"a faint preview at each copy's rim (bright, not sketch blue: {previews}; a note)")
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the dialog")
        return
    run.park()
    shot2, origin2 = run.view(r, "step_07_pattern", "OK: six circles (the seed and five copies, 20 mm apart along X and 15 mm along Y), one pattern badge beside the seed; the check boxes gone; the status bar reads 'Made 5 copies of this circle in a rectangular pattern'.", settle=0.6)
    cov = [run.circle_at(shot2, origin2, c, radius) for c in (seed, *copies)]
    r.check(all(c >= 0.85 for c in cov), f"six circles are drawn, the seed and five copies ({[round(c, 2) for c in cov]})")
    patterns = run.badges_of("pattern")
    rects = [rect for rs in patterns.values() for rect in rs]
    ok, counts = badge_drawn(shot2, origin2, rects)
    r.check(len(patterns) == 1 and len(rects) == 1 and ok, f"one pattern badge is drawn ({len(patterns)} pattern constraints, {len(rects)} badge rectangles; badge-grey pixels {counts})")
    if rects:
        beside = math.dist(mid((rects[0][0], rects[0][1]), (rects[0][0] + rects[0][2], rects[0][1] + rects[0][3])), run.at(*seed)) / run.px_per_mm()
        r.note(f"the badge sits {beside:.1f} mm from the seed's centre (U63, a note)")
    run.status_check(r, shot2, origin2, MSG_PATTERN, "the status bar reads the pattern", 0.6)
    dof_pattern, text_pattern = run.dof(shot2, origin2)
    after_ok(run, r, "step_07_pattern", "canvas",
             undone="Ctrl+Z: the five copies and the pattern badge gone; the seed alone.",
             redone="Ctrl+Y: the six circles and the badge back.",
             undo_check=lambda s, o: (all(run.circle_at(s, o, c, radius, 1) <= 0.2 for c in copies), "the copies are gone"),
             redo_check=lambda s, o: (all(run.circle_at(s, o, c, radius) >= 0.85 for c in copies), "the copies are back"))
    # the badge's double-click: the dialog with the values; untick the far copy
    rects = [rect for rs in run.badges_of("pattern").values() for rect in rs]
    if not rects:
        r.check(False, "no pattern badge after the redo")
        return
    badge = rects[0]
    pyautogui.moveTo(badge[0] + badge[2] // 2, badge[1] + badge[3] // 2, duration=0.25)
    pyautogui.click(clicks=2, interval=0.12)
    if run.wait_dialog(name) is None:
        run.fail(r, "no_edit_dialog", "a double-click on the pattern badge opened no dialog (U38)")
        return
    time.sleep(0.6)
    shot3, origin3 = run.view(r, "step_07_edit_dialog", "The badge double-clicked: the Rectangular Pattern dialog reopens with the pattern's values (U38): Quantity 1 '3', Distance 1 '20', Quantity 2 '2', Distance 2 '15'; a check box at each copy.", settle=0.4)
    for key, expected in (("quantity1", "3"), ("distance1", "20"), ("quantity2", "2"), ("distance2", "15")):
        reading = widget_text(run, shot3, origin3, name, key, expected)
        r.check(short_match(reading, expected), f"the reopened dialog shows {key.replace('quantity', 'Quantity ').replace('distance', 'Distance ')} {expected} (U38; '{reading}')")
    checks = run.pattern_checks()
    far_box = (checks.get("2/1") or {}).get("rect")
    if far_box is None:
        r.check(False, f"no check box at the far copy ({sorted(checks)})")
        press("esc")
        return
    pyautogui.moveTo(far_box[0] + 7, far_box[1] + far_box[3] // 2, duration=0.25)
    pyautogui.click()
    time.sleep(0.5)
    shot4, origin4 = run.view(r, "step_07_unticked", "The far (top right) copy's check box drawn unticked (in the badge's dialog the copy stays drawn until OK takes it out, and shows through the see-through box, decision 73).", settle=0.4)
    r.check(copy_tick_state(shot4, origin4, far_box) == "clear", f"the far copy's check box is drawn unticked ({copy_tick_state(shot4, origin4, far_box)}; its tick read through the see-through box, decision 73)")
    r.note("in the badge's dialog the copy is made geometry already, so it stays drawn until OK takes it out (a note; the first run read that as a failed preview)")
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close_2", "OK did not close the dialog")
        return
    run.park()
    shot5, origin5 = run.view(r, "step_07_five", "OK: five circles, the top right copy gone, the others where they were; the badge still beside the seed.", settle=0.6)
    five = [run.circle_at(shot5, origin5, c, radius) for c in (seed, *copies) if c != far]
    r.check(all(c >= 0.85 for c in five) and run.circle_at(shot5, origin5, far, radius, 1) <= 0.2, f"five circles: the unticked copy is gone ({run.circle_at(shot5, origin5, far, radius, 1):.2f} round it), the others stay ({[round(c, 2) for c in five]})")
    after_ok(run, r, "step_07_untick", "canvas",
             undone="Ctrl+Z: the edit undone, the top right copy back: six circles.",
             redone="Ctrl+Y: the edit redone: five circles, the top right copy gone again.",
             undo_check=lambda s, o: (run.circle_at(s, o, far, radius) >= 0.85, "the far copy is back"),
             redo_check=lambda s, o: (run.circle_at(s, o, far, radius, 1) <= 0.2, "the far copy is gone again"))
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.4)
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.6)
    run.park()
    shot6, origin6 = run.view(r, "step_07_undone", "Ctrl+Z twice: the edit and then the pattern undone: the copies and the badge gone, the seed alone.", settle=0.6)
    left = [run.circle_at(shot6, origin6, c, radius, 1) for c in copies]
    r.check(all(c <= 0.2 for c in left) and run.circle_at(shot6, origin6, seed, radius) >= 0.85, f"Ctrl+Z twice removes the pattern: the copies are gone ({[round(c, 2) for c in left]}), the seed stays")
    pyautogui.hotkey("ctrl", "y")
    time.sleep(0.6)
    run.park()
    shot7, origin7 = run.view(r, "step_07_redone", "Ctrl+Y: the pattern back as first made: six circles (the seed and five copies) and its badge; the DOF label as after the pattern.", settle=0.6)
    back = [run.circle_at(shot7, origin7, c, radius) for c in copies]
    r.check(all(c >= 0.85 for c in back), f"Ctrl+Y brings it back: all five copies drawn ({[round(c, 2) for c in back]}) (U38)")
    dof_back, text_back = run.dof(shot7, origin7)
    r.check(dof_back is not None and dof_back == dof_pattern, f"the DOF label is as it was after the pattern ('{text_pattern}' then '{text_back}'; a pattern adds no freedom)")
    # D on the seed changes every copy
    did = place_dimension(run, r, (seed[0] + radius, seed[1]), (seed[0] - 6.0, seed[1] - 22.0), "12")
    run.park()
    shot8, origin8 = run.view(r, "step_07_seed_dimension", "D on the seed, 12 typed: the seed and every copy now 12 mm across; the seed's dimension reads 12.", settle=0.6)
    grown = [run.circle_at(shot8, origin8, c, 6.0) for c in (seed, *copies)]
    old = [run.circle_at(shot8, origin8, c, radius, 1) for c in copies]
    r.check(all(c >= 0.85 for c in grown) and all(c <= 0.25 for c in old), f"the seed's diameter typed 12: every copy follows to radius 6 ({[round(c, 2) for c in grown]} round the new rims; {[round(c, 2) for c in old]} round the old)")
    if did:
        # a circle's diameter is drawn with its sign: "12" was the expectation while the OCR matched loosely (M-O)
        run.reads(r, shot8, origin8, did, "Ø12", "the seed's dimension reads Ø12")
    # D on a copy: created driven after the warning (U55)
    copy = copies[0]
    dims0 = set(run.dimensions())
    press("d")
    run.wait_tool("dimension")
    run.click_mm(copy[0] + 6.0, copy[1])
    place = run.at(copy[0] + 2.0, copy[1] - 22.0)
    pyautogui.moveTo(*place, duration=0.3)
    run.click_at(place)
    if _find_dialog("Over-constrained sketch", timeout=3.0) is not None:  # Fusion's title (Phase 2.5 item E9)
        warning = run.view_pending(r, "step_07_warning", "The over-constraint dialog (a separate window, grabbed alone): it asks in plain English whether the dimension 'would over-constrain the sketch' and offers a driven (reference) dimension instead, with Create driven and Cancel: the general warning (decision 74: as Fusion's, it does not name the pattern).")
        answered = answer_over_constrained(run, r, warning, "Create")
        run.pending_golden(r, warning)
    else:
        run.view(r, "step_07_no_warning", "(the over-constraint warning was expected here, U55, and is not on the screen)", settle=0.2)
        r.note("no over-constraint warning appeared within 3 s of the dimension's placing click")
        answered = False
    box = run.wait_box("dimension:", timeout=2.0)
    if box is not None:
        press("enter")
        time.sleep(0.5)
    press("esc")
    run.park()
    shot9, origin9 = run.view(r, "step_07_copy_dimension", "A dimension on the first copy, created driven: its value drawn in parentheses (U55), after the general over-constraint warning of the view before; no reason naming the pattern is expected on the screen (decision 74: the general warning stays, as Fusion's).", settle=0.6)
    new = [d for d in run.dimensions() if d not in dims0]
    if new:
        label = run.dimension_label(new[0])
        rect = run.dimensions()[new[0]]
        # the app's own text for it, in parentheses, and its glyphs drawn (M-O, decision 217 rule 3): the OCR could not
        # make out the brackets of the 12 px label, and the reading was left to a human
        bracketed = len(label) > 2 and label.startswith("(") and label.endswith(")")
        drawn = run.text_drawn(shot9, origin9, rect)
        r.check(bracketed and drawn, f"the copy's dimension is drawn in parentheses, driven (U55): the app's text for it is '{label}', its glyphs drawn in the text rectangle: {drawn}")
        r.check(answered, "the general over-constraint warning appeared for the copy and was answered Create driven (U55; decision 74: as Fusion's, it does not name the pattern)")
        r.note(f"status bar '{run.ocr_status(shot9, origin9)[:110]}' (a note: decision 74 keeps the general warning, so no reason naming the pattern is expected here)")
    else:
        r.check(False, "no dimension was made on the copy")
    confirm_rows(run.results, 7)


def step_8(run: SketchRun) -> None:
    r = run.begin("8", "C a circle; Circular Pattern; click it; Center Point; hover the sketch origin, click it; Quantity 6; OK; S, Esc, Ctrl+Z, Ctrl+Y", STEP_TEXT[8])
    run.clear_to(run.base_undo)
    centre0, radius = (22.5, 2.5), 4.0
    draw_circle(run, centre0, radius)
    name = "pattern_circular_dialog"
    if not click_button(run, r, "sketch.pattern.circular", "pattern.circular"):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_pattern_dialog", "the Circular Pattern dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 8, the Circular Pattern dialog open")
    shot0, origin0 = run.view(r, "step_08_dialog", "A circle right of the origin. The Circular Pattern dialog with its defaults (U60): Objects, Center Point 'Select', Angular Spacing 'Full', Quantity '3', no Total Angle row; OK and Cancel in view.", settle=0.4)
    dialog_in_view(run, r, name, ("objects", "center", "spacing", "quantity"))
    combo_reads(run, r, shot0, origin0, name, "spacing", "Full")
    reading = widget_text(run, shot0, origin0, name, "quantity", "3")
    r.check(short_match(reading, "3"), f"the dialog opens with Quantity 3 (U60; '{reading}')")
    angle = run.widget(name, "angle")
    r.check(angle is None or angle.get("rect") is None, f"no Total Angle row while Angular Spacing is Full (U60; the probe lists its field as {'absent' if angle is None else 'out of view'})")
    run.click_mm(centre0[0] + radius, centre0[1])  # the circle: Objects first
    time.sleep(0.3)
    if not click_widget(run, r, name, "center"):
        return
    origin_pt = run.at(0.0, 0.0)
    pyautogui.moveTo(origin_pt[0] + 25, origin_pt[1] + 25, duration=0.2)
    pyautogui.moveTo(origin_pt[0] + 2, origin_pt[1] + 1, duration=0.25)
    shot1, origin1 = run.view(r, "step_08_origin_hover", "Dwayne's unchecked step: with the Center Point selector clicked (drawn pressed in the accent blue, decision 72; Objects not), the pointer on the sketch origin shows the origin's small cross in the hover colour (P20).", settle=0.6)
    cross = (run.sketch() or {}).get("origin_cross")
    arms = [blue_near(shot1, origin1, (origin_pt[0] + dx, origin_pt[1] + dy), 1, is_hover) for dx, dy in ((4, 0), (-4, 0), (0, 4), (0, -4))]
    r.check(cross is not None and all(arms), f"hovered, the sketch origin shows its cross in the hover colour (P20; the four arms {arms}; the probe's cross {cross})")
    selector_pressed(run, r, shot1, origin1, name, "center", ("objects",), "the Center Point selector")
    run.click_at((origin_pt[0] + 2, origin_pt[1] + 1))
    time.sleep(0.4)
    shot2, origin2 = run.view(r, "step_08_centre_picked", "The origin clicked: the Center Point selector reads 'The sketch origin'; a preview of three circles round it.", settle=0.4)
    reading = widget_text(run, shot2, origin2, name, "center", "The sketch origin")
    r.check(text_matches(reading, "sketch origin", 0.6), f"the Center Point selector reads The sketch origin ('{reading}')")
    type_field(run, r, name, "quantity", "6")
    time.sleep(0.4)
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the dialog")
        return
    run.park()
    shot3, origin3 = run.view(r, "step_08_pattern", "Quantity 6 and OK: six circles evenly round the origin (60 degrees apart), the pattern badge at the origin (U63); the status bar 'Made 5 copies of this circle in a circular pattern'.", settle=0.6)
    rad0, a0 = math.hypot(*centre0), math.atan2(centre0[1], centre0[0])
    copies = [(rad0 * math.cos(a0 + k * math.pi / 3), rad0 * math.sin(a0 + k * math.pi / 3)) for k in range(1, 6)]
    cov = [run.circle_at(shot3, origin3, c, radius) for c in (centre0, *copies)]
    r.check(all(c >= 0.85 for c in cov), f"six circles round the origin at 60 degrees ({[round(c, 2) for c in cov]})")
    patterns = run.badges_of("pattern")
    rects = [rect for rs in patterns.values() for rect in rs]
    ok, counts = badge_drawn(shot3, origin3, rects)
    at_origin = [math.dist(mid((x, y), (x + w, y + h)), origin_pt) / run.px_per_mm() for x, y, w, h in rects]
    r.check(len(rects) == 1 and ok and all(d <= 6.0 for d in at_origin), f"the pattern badge is drawn at the origin (U63; badge-grey pixels {counts}; {[round(d, 1) for d in at_origin]} mm from it)")
    run.status_check(r, shot3, origin3, MSG_PATTERN, "the status bar reads the pattern", 0.6)
    after_ok(run, r, "step_08_pattern", "canvas",
             undone="Ctrl+Z: the five copies and the badge gone; the first circle alone.",
             redone="Ctrl+Y: six circles round the origin and the badge back.",
             undo_check=lambda s, o: (all(run.circle_at(s, o, c, radius, 1) <= 0.2 for c in copies), "the copies are gone"),
             redo_check=lambda s, o: (all(run.circle_at(s, o, c, radius) >= 0.85 for c in copies), "the copies are back"))
    confirm_rows(run.results, 8)


def step_9(run: SketchRun) -> None:
    r = run.begin("9", "R a 20 x 20 square; Scale; click the four sides; Point; click the bottom left corner; 2; OK; S, Esc, Ctrl+Z, Ctrl+Y", STEP_TEXT[9])
    run.clear_to(run.base_undo)
    corner, side = (-30.0, -20.0), 20.0
    draw_rect(run, corner, (corner[0] + side, corner[1] + side))
    name = "scale_dialog"
    if not click_button(run, r, "sketch.scale", "scale"):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_scale_dialog", "the Scale dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 9, the Scale dialog open")
    shot0, origin0 = run.view(r, "step_09_dialog", "A 20 x 20 square. The Scale dialog in the Command panel: rows Entities, Point and Scale Factor (reading 1), OK and Cancel, in view (U21).", settle=0.4)
    dialog_in_view(run, r, name, ("entities", "point", "factor"))
    labels = row_labels(run, name)
    r.check(all(k in labels for k in ("Entities", "Point", "Scale Factor")), f"the dialog's rows read Entities, Point, Scale Factor (U21; its row labels {labels})")
    reading = widget_text(run, shot0, origin0, name, "factor", "1")
    r.check(short_match(reading, "1"), f"Scale Factor starts at 1 ('{reading}')")
    for m in side_mids(corner[0], corner[1], side, side):
        run.click_mm(*m)
    time.sleep(0.3)
    shot1, origin1 = run.view(r, "step_09_entities", "The four sides clicked: Entities reads '4 selected', the sides in the selection colour.", settle=0.3)
    selector_reads(run, r, shot1, origin1, name, "entities", "4 selected", "Entities")
    if not click_widget(run, r, name, "point"):
        return
    run.click_mm(*corner)
    time.sleep(0.4)
    shot2, origin2 = run.view(r, "step_09_point", "The Point selector clicked, then the bottom left corner: the Point selector names that corner ('This line's start' or 'This line's end').", settle=0.4)
    reading = widget_text(run, shot2, origin2, name, "point", "This line's")
    r.check(text_matches(reading, "This line", 0.6), f"the Point selector names the corner ('{reading}')")
    type_field(run, r, name, "factor", "2")
    time.sleep(0.5)
    shot3, origin3 = run.view(r, "step_09_preview", "Factor 2 typed: a preview of the square twice the size from that corner, an amber grip on the preview's far corner.", settle=0.4)
    grip = run.grips().get("factor")
    r.check(grip is not None and count_in(shot3, origin3, grip, is_handle_amber) >= 6, f"the scale grip is drawn on the preview's far corner ({count_in(shot3, origin3, grip, is_handle_amber) if grip else 0} amber pixels)")
    dof0, text0 = run.dof(shot3, origin3)
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the dialog")
        return
    run.park()
    shot4, origin4 = run.view(r, "step_09_scaled", "OK: the square is now 40 x 40, its bottom left corner where it was; the status bar starts 'Scaled 4 objects by 2 about this line's'; the DOF label unchanged.", settle=0.6)
    big = [blue_near(shot4, origin4, run.at(*m), 1) for m in side_mids(corner[0], corner[1], 2 * side, 2 * side)]
    old_top = blue_near(shot4, origin4, run.at(corner[0] + side / 2 + 2.5, corner[1] + side), 1)
    r.check(all(big) and not old_top, f"the square is twice the size about the corner (sides at 40 mm {big}; the old top side gone: {not old_top})")
    r.check(blue_near(shot4, origin4, run.at(corner[0] + 2.5, corner[1]), 1) and blue_near(shot4, origin4, run.at(corner[0], corner[1] + 2.5), 1), "the corner stays in place")
    run.status_check(r, shot4, origin4, MSG_SCALED, "the status bar reads the scale", 0.6)
    dof1, text1 = run.dof(shot4, origin4)
    r.check(dof0 is not None and dof1 == dof0, f"the DOF label is unchanged ('{text0}' then '{text1}')")
    small_mids, big_mids = side_mids(corner[0], corner[1], side, side), side_mids(corner[0], corner[1], 2 * side, 2 * side)
    after_ok(run, r, "step_09_scale", "canvas",
             undone="Ctrl+Z: the square back to 20 x 20 about the same corner.",
             redone="Ctrl+Y: the square 40 x 40 again.",
             undo_check=lambda s, o: (all(blue_near(s, o, run.at(*m), 1) for m in small_mids[2:]) and not any(blue_near(s, o, run.at(*m), 1) for m in big_mids[1:3]), "the 20 mm square is back, the 40 mm sides gone"),
             redo_check=lambda s, o: (all(blue_near(s, o, run.at(*m), 1) for m in big_mids), "the 40 mm square is back"))
    confirm_rows(run.results, 9)


def ring_path(run: SketchRun, hub, ring_px: float, degrees) -> list[tuple[int, int]]:
    hub_mm = run.to_mm(hub)
    rad_mm = ring_px / run.px_per_mm()
    return [run.at(hub_mm[0] + rad_mm * math.cos(math.radians(d)), hub_mm[1] + rad_mm * math.sin(math.radians(d))) for d in degrees]


def select_sides(run: SketchRun, rect_mm) -> None:
    for m in side_mids(*rect_mm):
        run.click_mm(*m)
    time.sleep(0.3)


def step_10(run: SketchRun) -> None:
    r = run.begin("10", "R a 20 x 15 rectangle; M, the four sides, Rotate, drag the ring 30 degrees, OK; 10 s; S, Esc, Ctrl+Z, Ctrl+Y; Ctrl+Z; M, sides, Angle 30, X Distance 10, OK; S, Esc, Ctrl+Z, Ctrl+Y; Ctrl+Z; M, sides, Translate, 10, OK; S, Esc, Ctrl+Z, Ctrl+Y; Ctrl+Z; M, sides, Translate, Create Copy, drag the X arrow, OK; S, Esc, Ctrl+Z, Ctrl+Y", STEP_TEXT[10])
    run.clear_to(run.base_undo)
    rect_mm = (-45.0, -12.0, 20.0, 15.0)
    draw_rect(run, (rect_mm[0], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1] + rect_mm[3]))
    sides = run.entity_ids("line")
    mids_mm = side_mids(*rect_mm)
    corners_mm = [(rect_mm[0], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1] + rect_mm[3]), (rect_mm[0], rect_mm[1] + rect_mm[3])]
    name = "move_dialog"
    shot_start, origin_start = geometry_view(run, r, "step_10_geometry", "A 20 x 15 rectangle at the left, level, with its Horizontal and Vertical badges; the DOF label reads its degrees of freedom (the figure the Translate must leave unchanged).", [((rect_mm[0], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1]))])
    dof_start, text_start = run.dof(shot_start, origin_start)
    r.note(f"the DOF label at the start '{text_start}'")

    def level(s, o) -> tuple[bool, str]:
        at_corners = [blue_near(s, o, run.at(*c), 1) for c in corners_mm]
        return all(at_corners), f"the rectangle is drawn level where it was (its corners {at_corners})"

    def not_level(s, o) -> tuple[bool, str]:
        at_corners = [blue_near(s, o, run.at(*c), 1) for c in corners_mm]
        return not any(at_corners), f"nothing at the old corners ({at_corners})"

    # Rotate by the ring
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_move_dialog", "the Move/Copy dialog did not open in the Command panel")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 10, the Move/Copy dialog open")
    shot0, origin0 = run.view(r, "step_10_dialog", "A 20 x 15 rectangle. M opened the Move/Copy dialog: Move Object 'Select', Move Type 'Free Move', Set Pivot, X Distance 0, Y Distance 0, Angle 0, Create Copy, OK and Cancel, in view; no manipulator yet.", settle=0.4)
    dialog_in_view(run, r, name, ("objects", "type", "pivot", "dx", "dy", "angle", "copy"))
    combo_reads(run, r, shot0, origin0, name, "type", "Free Move")
    r.check(run.manipulator() is None and not run.grips(), "no manipulator before a selection (the probe lists none)")
    select_sides(run, rect_mm)
    shot1, origin1 = run.view(r, "step_10_selected", "The four sides clicked: Move Object '4 selected', the sides in the selection colour; the manipulator on the rectangle: two amber arrows along X and Y and an amber ring, with three grips.", settle=0.5)
    man = run.manipulator() or {}
    hub = man.get("hub")
    tips = man.get("tips") or []
    r.check(bool(hub) and len(tips) == 2 and man.get("ring", 0) > 0, f"the manipulator sits on the selection: two arrows and a ring (probe hub {hub}, tips {tips}, ring {man.get('ring')})")
    if hub:
        shaft = [blue_near(shot1, origin1, (hub[0] + (t[0] - hub[0]) // 3, hub[1] + (t[1] - hub[1]) // 3), 1, is_amber_line) for t in tips]
        ring_px = blue_near(shot1, origin1, (round(hub[0] - man["ring"]), hub[1]), 1, is_amber_line)
        grips = [count_in(shot1, origin1, g, is_handle_amber) for g in run.grips().values()]
        r.check(all(shaft) and ring_px and len(grips) == 3 and all(g >= 6 for g in grips), f"its arrows, ring and three grips are drawn in amber (shafts {shaft}, ring {ring_px}, grip pixels {grips})")
    if not pick_combo(run, r, name, "type", 2, "Rotate", "step_10_type_rotate", "Move Type now reads Rotate."):
        return
    time.sleep(0.4)
    shot2, origin2 = run.view(r, "step_10_rotate", "Rotate: the ring alone on the rectangle, no arrows; the rows Set Pivot and Angle shown, X Distance and Y Distance hidden (U67).", settle=0.5)
    man = run.manipulator() or {}
    hub = man.get("hub")
    r.check(bool(hub) and not man.get("tips") and man.get("ring", 0) > 0 and set(run.grips()) == {"ring"}, f"Rotate: the ring alone, no arrows (probe tips {man.get('tips')}, grips {sorted(run.grips())})")
    for key, shown in (("pivot", True), ("angle", True), ("dx", False), ("dy", False)):
        widget = run.widget(name, key)
        r.check((widget is not None) == shown, f"the {key.replace('dx', 'X Distance').replace('dy', 'Y Distance').replace('pivot', 'Set Pivot').replace('angle', 'Angle')} row is {'shown' if shown else 'hidden'} for Rotate (U67; the probe lists it: {widget is not None})")
    if not hub:
        return
    arrow_gone = blue_near(shot2, origin2, (hub[0] + 40, hub[1]), 1, is_amber_line)
    r.check(not arrow_gone and blue_near(shot2, origin2, (round(hub[0] - man["ring"]), hub[1]), 1, is_amber_line), "the ring is drawn and the X arrow's shaft is not")
    path = ring_path(run, hub, man["ring"], (-90, -86, -82, -78, -74, -70, -66, -62, -60))
    pyautogui.moveTo(*path[0], duration=0.25)
    pyautogui.mouseDown()
    for p in path[1:]:
        pyautogui.moveTo(*p, duration=0.06)
        time.sleep(0.03)
    time.sleep(0.2)
    shot3, origin3 = run.view(r, "step_10_ring_drag", "Mid-drag on the ring (the button still down): the preview turned about 30 degrees and the Angle field following it, about 30.", settle=0.3)
    reading = widget_text(run, shot3, origin3, name, "angle", "30")  # mid-drag, the button still down, as in the view
    pyautogui.mouseUp()
    time.sleep(0.4)
    number = re.search(r"-?\d+(?:\.\d+)?", reading.replace("O", "0").replace("o", "0"))
    turned = float(number.group()) if number else None
    r.check(turned is not None and 25.0 <= turned <= 35.0, f"the Angle field follows the ring, about 30 degrees ('{reading}')")
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the dialog")
        return
    t_ok = time.time()
    run.park()
    shot4, origin4 = run.view(r, "step_10_rotated", "OK: the rectangle turned about 30 degrees about its centre; its Horizontal and Vertical badges gone; the status bar reads 'Rotated 4 objects 30... degrees about the centre of the selection; removed the Horizontal constraints ...' (U40; cut off at the window's width).", settle=0.6)
    drawn = [line_coverage(run, shot4, origin4, eid) for eid in sides]
    old = [blue_near(shot4, origin4, run.at(*c), 1) for c in corners_mm]
    r.check(all(c >= 0.85 for c in drawn) and not any(old), f"the rectangle turned: its sides are drawn where the probe puts them now ({[round(c, 2) for c in drawn]}) and nothing at its old corners ({old})")
    run.status_check(r, shot4, origin4, MSG_ROTATED, "the status bar reads the rotation", 0.7)
    run.status_note(r, shot4, origin4, MSG_REMOVED, "and names the dropped Horizontal and Vertical constraints (U40)")
    # decision 57: the message stays until the next message or command; read 10 s after OK, nothing touched before
    time.sleep(max(0.0, 10.0 - (time.time() - t_ok)))
    shot_10, origin_10 = run.view(r, "step_10_rotate_message_10s", "Ten seconds after OK, nothing pressed or clicked since: the status bar still shows Rotate's message starting 'Rotated 4 objects' (decision 57: no timer clears it).", settle=0.0)
    r.note(f"taken {time.time() - t_ok:.1f} s after OK")
    run.status_check(r, shot_10, origin_10, MSG_ROTATED, "the message is still there 10 s after OK (decision 57)", 0.7)
    after_ok(run, r, "step_10_rotate", "canvas",
             undone="Dwayne's unchecked step, Rotate, OK, Ctrl+Z: the rectangle back level where it was, its Horizontal and Vertical badges back (F2: Ctrl+Z undoes the rotate, it does not go to the strip).",
             redone="Ctrl+Y: the rectangle turned about 30 degrees again.",
             undo_check=level, redo_check=not_level)
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.6)
    run.park()
    shot_l, origin_l = run.view(r, "step_10_level_again", "Ctrl+Z once more: the rectangle level again, ready for the Free Move.", settle=0.5)
    ok, text = level(shot_l, origin_l)
    r.check(ok, text)
    # decision 40: a Free Move with a turn drops the blockers as Rotate does
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_move_dialog_2", "the Move/Copy dialog did not open for the Free Move")
        return
    time.sleep(0.4)
    select_sides(run, rect_mm)
    type_field(run, r, name, "angle", "30")
    type_field(run, r, name, "dx", "10")
    time.sleep(0.5)
    shot5, origin5 = run.view(r, "step_10_free_move_preview", "Free Move with Angle 30 and X Distance 10 typed: the preview turned 30 degrees and shifted 10 mm right; the manipulator moved with it.", settle=0.4)
    r.note(run.keyboard_note())
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close_2", "OK did not close the dialog")
        return
    run.park()
    shot6, origin6 = run.view(r, "step_10_free_move", "OK: the rectangle turned 30 degrees and shifted 10 mm right; the status bar 'Moved 4 objects 10 mm along X and 0 mm along Y, turned 30 degrees about the centre of the selection; removed the Horizontal constraints ...' (decision 40, U65; cut off at the window's width).", settle=0.6)
    drawn = [line_coverage(run, shot6, origin6, eid) for eid in sides]
    old = [blue_near(shot6, origin6, run.at(*c), 1) for c in corners_mm[::3]]  # the two left corners, far from the shifted and turned sides
    r.check(all(c >= 0.85 for c in drawn) and not any(old), f"the Free Move turned and shifted the rectangle (sides drawn where the probe puts them {[round(c, 2) for c in drawn]}; nothing at the old left corners {old})")
    if sides:
        s, e = run.entity(sides[0])["points"]["start"], run.entity(sides[0])["points"]["end"]
        slope = abs(math.degrees(math.atan2(-(e[1] - s[1]), e[0] - s[0]))) % 180
        r.note(f"the first side now lies at {slope:.1f} degrees on screen (probe positions; 30 or 120 expected)")
    run.status_check(r, shot6, origin6, MSG_TRANSLATED, "the status bar starts with the move's distances", 0.6)
    run.status_note(r, shot6, origin6, MSG_FREE_MOVE, "and the turn (the whole first clause)")
    run.status_note(r, shot6, origin6, MSG_REMOVED, "and names the removed Horizontal constraints (decision 40, U65)")
    after_ok(run, r, "step_10_free_move", "canvas",
             undone="Ctrl+Z: the rectangle back level where it was.",
             redone="Ctrl+Y: turned and shifted again.",
             undo_check=level, redo_check=lambda s, o: (not any(blue_near(s, o, run.at(*c), 1) for c in corners_mm[::3]), "nothing at the old left corners"))
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.6)
    # Translate honours the constraints (Dwayne's unchecked step)
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_move_dialog_3", "the Move/Copy dialog did not open for the Translate")
        return
    time.sleep(0.4)
    select_sides(run, rect_mm)
    if not pick_combo(run, r, name, "type", 1, "Translate", "step_10_type_translate", "Move Type reads Translate: the rows X Distance and Y Distance shown, Set Pivot and Angle hidden (U67); the two arrows on the rectangle, no ring."):
        return
    for key, shown in (("dx", True), ("dy", True), ("pivot", False), ("angle", False)):
        widget = run.widget(name, key)
        r.check((widget is not None) == shown, f"the {key.replace('dx', 'X Distance').replace('dy', 'Y Distance').replace('pivot', 'Set Pivot').replace('angle', 'Angle')} row is {'shown' if shown else 'hidden'} for Translate (U67)")
    type_field(run, r, name, "dx", "10")
    time.sleep(0.4)
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close_3", "OK did not close the dialog")
        return
    run.park()
    shot7, origin7 = run.view(r, "step_10_translated", "Dwayne's unchecked step, Translate: X Distance 10 and OK moved the rectangle 10 mm right, still level, its badges kept; the status bar 'Moved 4 objects 10 mm along X and 0 mm along Y' with nothing removed; the DOF label unchanged.", settle=0.6)
    moved = [blue_near(shot7, origin7, run.at(m[0] + 10.0, m[1]), 1) for m in mids_mm]
    r.check(all(moved) and not blue_near(shot7, origin7, run.at(rect_mm[0], rect_mm[1] + 5.0), 1), f"the rectangle moved 10 mm along X (sides at +10 mm {moved}; the old left side gone)")
    run.status_check(r, shot7, origin7, MSG_TRANSLATED, "the status bar reads the translation, nothing removed", 0.7)
    dof7, text7 = run.dof(shot7, origin7)
    r.check(dof_start is not None and dof7 == dof_start, f"the DOF label is unchanged ('{text_start}' then '{text7}')")
    after_ok(run, r, "step_10_translate", "canvas",
             undone="Ctrl+Z: the rectangle back 10 mm left where it was.",
             redone="Ctrl+Y: moved 10 mm right again.",
             undo_check=level, redo_check=lambda s, o: (all(blue_near(s, o, run.at(m[0] + 10.0, m[1]), 1) for m in mids_mm), "moved 10 mm right again"))
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.6)
    # Create Copy by a drag of the X arrow (Dwayne's unchecked step)
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_move_dialog_4", "the Move/Copy dialog did not open for the copy")
        return
    time.sleep(0.4)
    select_sides(run, rect_mm)
    if not pick_combo(run, r, name, "type", 1, "Translate", "step_10_type_translate_copy", "Move Type reads Translate; the two arrows on the rectangle."):
        return
    click_widget(run, r, name, "copy", dx=8)
    time.sleep(0.4)
    shot8, origin8 = run.view(r, "step_10_copy_ticked", "Create Copy drawn ticked.", settle=0.4)
    copy_rect = (run.widget(name, "copy") or {}).get("rect")
    r.check(copy_rect is not None and tick_state(shot8, origin8, copy_rect) == "ticked", f"Create Copy is drawn ticked ({tick_state(shot8, origin8, copy_rect) if copy_rect else 'not on screen'})")
    x_grip = run.grips().get("x")
    if x_grip is None:
        r.check(False, f"no X arrow grip to drag ({sorted(run.grips())})")
        return
    start = (x_grip[0] + x_grip[2] // 2, x_grip[1] + x_grip[3] // 2)
    before = set(run.entity_ids("line"))
    run.drag(start, (start[0] + 100, start[1]), steps=6)
    time.sleep(0.5)
    shot9, origin9 = run.view(r, "step_10_arrow_dragged", "Dwayne's unchecked step, Create Copy by dragging the X arrow 100 px right: a preview copy to the right of the rectangle, the X Distance field following (100 px in millimetres at this zoom, about 42), the original still in place.", settle=0.4)
    expected_dx = 100 / run.px_per_mm()
    reading = widget_text(run, shot9, origin9, name, "dx", f"{expected_dx:.0f}")
    number = re.search(r"\d+(?:\.\d+)?", reading.replace("O", "0").replace("o", "0"))
    r.check(number is not None and abs(float(number.group()) - expected_dx) <= max(3.0, 0.15 * expected_dx), f"the X Distance field follows the drag ('{reading}'; about {expected_dx:.0f} mm for 100 px)")
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close_4", "OK did not close the dialog")
        return
    run.park()
    shot10, origin10 = run.view(r, "step_10_copied", "OK: the original in place and a copy of its four lines to its right; the status bar starts 'Copied 4 objects'.", settle=0.6)
    new = run.new_ids(before, "line")
    original = [blue_near(shot10, origin10, run.at(*m), 1) for m in mids_mm]
    copy = [line_coverage(run, shot10, origin10, eid) for eid in new]
    r.check(all(original), f"the original stays in place ({original})")
    r.check(len(new) == 4 and all(c >= 0.85 for c in copy), f"a copy of four lines is drawn to the right ({len(new)} new lines, {[round(c, 2) for c in copy]})")
    run.status_check(r, shot10, origin10, MSG_COPIED, "the status bar reads the copy", 0.7)
    copy_pts = [(run.entity(eid).get("points") or {}).get("mid") for eid in new]
    copy_pts = [p for p in copy_pts if p]
    after_ok(run, r, "step_10_copy", "canvas",
             undone="Ctrl+Z: the copy gone; the original alone, in place.",
             redone="Ctrl+Y: the copy back to the right of the original.",
             undo_check=lambda s, o: (bool(copy_pts) and not any(blue_near(s, o, p, 1) for p in copy_pts), "the copy's lines are gone"),
             redo_check=lambda s, o: (bool(copy_pts) and all(blue_near(s, o, p, 2) for p in copy_pts), "the copy's lines are back"))
    confirm_rows(run.results, 10)


def step_11(run: SketchRun) -> None:
    r = run.begin("11", "R a rectangle; D on its bottom side; click the side; Del; C a circle; Rectangular Pattern, 3 x 1; OK; S, Esc, Ctrl+Z, Ctrl+Y; click a copy; Del", STEP_TEXT[11])
    run.clear_to(run.base_undo)
    rect_mm = (-50.0, -30.0, 25.0, 15.0)  # within 30 mm of the origin: step 12 looks for it after reopening at the file's own zoom (about 6.4 px per mm on this screen, the first run)
    draw_rect(run, (rect_mm[0], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1] + rect_mm[3]))
    bottom_mid = (rect_mm[0] + rect_mm[2] / 2 + 2.5, rect_mm[1])
    bottom = lines_between(run, run.at(rect_mm[0], rect_mm[1]), run.at(rect_mm[0] + rect_mm[2], rect_mm[1]), 6.0)
    did = place_dimension(run, r, bottom_mid, (bottom_mid[0], bottom_mid[1] - 15.0), None)
    run.park()
    shot0, origin0 = run.view(r, "step_11_dimensioned", "A rectangle of about 25 x 15, drawn by clicks, whose bottom side carries a dimension (its length, about 25) below it.", settle=0.6)
    dim_rect = run.dimensions().get(did) if did else None
    r.check(did is not None and dim_rect is not None and run.text_drawn(shot0, origin0, dim_rect), f"the bottom side carries a dimension ({did}, the app draws '{run.dimension_label(did) if did else ''}')")
    badges = badges_referring(run, bottom) if bottom else []
    r.note(f"constraints naming the side before Del: {[cid for cid, refs in run.constraints().items() if bottom and any(ref == bottom or ref.startswith(bottom + '.') for ref in refs)]}, badge rectangles {badges} (probe, where to look)")
    others = [eid for eid in run.entity_ids("line") if eid != bottom]
    run.click_mm(*bottom_mid)
    time.sleep(0.3)
    press("delete")
    time.sleep(0.6)
    run.park()
    shot1, origin1 = run.view(r, "step_11_deleted", "Dwayne's unchecked step, deleting a dimensioned line: the bottom side clicked and deleted; the side, its dimension and its constraints' badges all gone; the other three sides stay (U22).", settle=0.6)
    gone = coverage(shot1, origin1, run.at(rect_mm[0] + 2.0, rect_mm[1]), run.at(rect_mm[0] + rect_mm[2] - 2.0, rect_mm[1]))
    r.check(gone <= 0.1 and bottom not in run.entities(), f"the line is gone ({gone:.2f} of its samples still sketch blue)")
    r.check(dim_rect is not None and not run.text_drawn(shot1, origin1, dim_rect) and did not in run.dimensions(), "its dimension is gone (no glyphs where its text was)")
    left = [count_in(shot1, origin1, rect, is_badge_grey) for rect in badges]
    r.check(bool(badges) and all(n <= 3 for n in left), f"its constraints are gone: no badge-grey pixels where its badges were ({left}) (U22)")
    kept = [line_coverage(run, shot1, origin1, eid) for eid in others]
    r.check(len(others) == 3 and all(c >= 0.85 for c in kept), f"the other three sides stay ({[round(c, 2) for c in kept]})")
    # one copy of a pattern deleted: the pattern goes, the other copy stays as free geometry (U36)
    seed, radius = (20.0, -22.0), 4.0
    draw_circle(run, seed, radius)
    name = "pattern_rectangular_dialog"
    if not click_button(run, r, "sketch.pattern.rectangular", "pattern.rectangular"):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_pattern_dialog", "the Rectangular Pattern dialog did not open")
        return
    time.sleep(0.4)
    run.click_mm(seed[0] + radius, seed[1])
    type_field(run, r, name, "distance1", "30")
    type_field(run, r, name, "quantity2", "1")
    time.sleep(0.4)
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the dialog")
        return
    run.park()
    shot2, origin2 = run.view(r, "step_11_pattern", "A circle patterned 3 x 1 along X over 30 mm (Extent): three circles 15 mm apart and one pattern badge.", settle=0.6)
    copies = [(seed[0] + 15.0, seed[1]), (seed[0] + 30.0, seed[1])]
    cov = [run.circle_at(shot2, origin2, c, radius) for c in (seed, *copies)]
    r.check(all(c >= 0.85 for c in cov), f"a pattern of three circles along X ({[round(c, 2) for c in cov]})")
    rects = [rect for rs in run.badges_of("pattern").values() for rect in rs]
    ok, counts = badge_drawn(shot2, origin2, rects)
    r.check(len(rects) == 1 and ok, f"its badge is drawn ({counts})")
    after_ok(run, r, "step_11_pattern", "canvas",
             undone="Ctrl+Z: the two copies and the badge gone; the seed alone beside the three-sided rectangle.",
             redone="Ctrl+Y: three circles and the badge back.",
             undo_check=lambda s, o: (all(run.circle_at(s, o, c, radius, 1) <= 0.2 for c in copies), "the copies are gone"),
             redo_check=lambda s, o: (all(run.circle_at(s, o, c, radius) >= 0.85 for c in copies), "the copies are back"))
    rects = [rect for rs in run.badges_of("pattern").values() for rect in rs]
    shot2b, origin2b = run.app.screenshot()  # the state of the view step_11_pattern_ctrl_y: the DOF label's baseline for the copy's delete
    dof2, text2 = run.dof(shot2b, origin2b)
    run.click_mm(copies[0][0] + radius, copies[0][1])
    time.sleep(0.3)
    r.note(f"selected (probe, a note): {run.selection()}")
    press("delete")
    time.sleep(0.6)
    run.park()
    shot3, origin3 = run.view(r, "step_11_copy_deleted", "Dwayne's unchecked step, deleting one pattern copy: the middle circle clicked and deleted; it is gone, the pattern badge gone, the seed and the far copy stay as free geometry; the DOF label higher (U36).", settle=0.6)
    left = [count_in(shot3, origin3, rect, is_badge_grey) for rect in rects]
    r.check(bool(rects) and all(n <= 3 for n in left) and not run.badges_of("pattern"), f"the pattern badge goes ({left} badge-grey pixels where it was) (U36)")
    r.check(run.circle_at(shot3, origin3, copies[0], radius, 1) <= 0.2, "the deleted copy is gone")
    r.check(run.circle_at(shot3, origin3, copies[1], radius) >= 0.85 and run.circle_at(shot3, origin3, seed, radius) >= 0.85, "the other copy and the seed stay")
    dof3, text3 = run.dof(shot3, origin3)
    r.check(dof2 is not None and dof3 is not None and dof3 > dof2, f"the other copy is free geometry: the degrees of freedom rose ('{text2}' to '{text3}')")
    confirm_rows(run.results, 11)


def shapes_in_mm(run: SketchRun) -> dict[str, tuple[str, list[tuple[float, float]]]]:
    """Each entity's points in sketch mm: after reopening they are looked for wherever the camera puts them."""
    shapes = {}
    for eid, info in run.entities().items():
        if info.get("type") == "line":
            kind = "dashed" if info.get("linetype") in ("construction", "centerline") else "line"  # both drawn dashed (jjcad/core/sketch/display.py:67)
            shapes[eid] = (kind, [run.to_mm(info["points"]["start"]), run.to_mm(info["points"]["end"])])
        elif info.get("samples"):
            shapes[eid] = ("curve", [run.to_mm(p) for p in info["samples"]])
        else:
            shapes[eid] = ("point", [run.to_mm(p) for p in info["points"].values()])
    return shapes


def shapes_drawn(run: SketchRun, shot, origin, shapes) -> dict[str, float]:
    def drawn_colour(c) -> bool:  # under-constrained blue, fully constrained white, a badge or a dimension on top
        return is_sketch_blue(c) or max(c[:3]) >= 150

    # only what a person can see counts: a point past the canvas's edge or under the navigation bar is not looked for
    # (session 8c's step 19: at the file's own camera the dashed line's lower end lay under both, about 18 per cent of
    # it, which with the dashes' gaps read 0.75; the bar's own white icons also read as drawn there)
    cx, cy, cw, ch = run.canvas()
    nav = run.app.read().get("navbar")

    def visible(p) -> bool:
        on_nav = bool(nav) and nav[0] - 3 <= p[0] <= nav[0] + nav[2] + 3 and nav[1] - 3 <= p[1] <= nav[1] + nav[3] + 3
        return cx + 3 <= p[0] <= cx + cw - 3 and cy + 3 <= p[1] <= cy + ch - 3 and not on_nav

    drawn = {}
    for eid, (kind, pts) in shapes.items():
        screen = [run.at(*q) for q in pts]
        if kind in ("line", "dashed"):  # coverage's 12 samples between the ends
            (ax, ay), (bx, by) = screen
            screen = [(round(ax + (bx - ax) * i / 13), round(ay + (by - ay) * i / 13)) for i in range(1, 13)]
        seen = [p for p in screen if visible(p)]
        # a dashed line is looked for within 3 px, not 2: its dashes are 10 px on and 6 off (session 8c's step 19 view),
        # so a 5 px window misses a sample in the middle of a gap (2 of the 9 visible there) and a 7 px one never does
        drawn[eid] = samples_blue(shot, origin, seen, 3 if kind == "dashed" else 2, drawn_colour) if seen else 0.0
    return drawn


def save_as(run: SketchRun, r: Result, target: Path, tag: str) -> bool:
    """Ctrl+S on a document with no file: the Save As dialog, the path typed, Enter (as p2c1 step 9 does)."""
    pyautogui.hotkey("ctrl", "s")
    if _find_dialog("Save project as", timeout=5.0) is None:
        run.fail(r, f"{tag}_no_save_dialog", "the Save As dialog did not appear")
        return False
    time.sleep(0.5)
    pyautogui.typewrite(str(target), interval=0.01)
    time.sleep(0.3)
    run.view_screen(r, f"{run.prefix()}_{tag}_save_dialog", f"The 'Save project as' dialog over the app with the path {target} typed in its file name field (the whole screen).", not_compared=NATIVE_FILE_DIALOG)
    r.note(f"the path typed: {target}")
    pyautogui.press("enter")
    deadline = time.time() + 10
    while time.time() < deadline and not target.exists():
        time.sleep(0.2)
    time.sleep(0.8)
    run.view(r, f"{run.prefix()}_{tag}_saved", "Enter: the Save As dialog gone; the app as before the save.", settle=0.3)
    r.check(target.exists(), f"the file was written ({target.name})")
    if target.exists():
        try:
            with zipfile.ZipFile(target) as archive:
                manifest = json.loads(archive.read("manifest.json"))
            r.note(f"the file's manifest says schema_version {manifest.get('schema_version')} (a note; the current file schema)")
        except Exception as exc:  # noqa: BLE001 - a note, never a verdict
            r.note(f"the manifest could not be read: {exc!r}")
    return target.exists()


def new_then_open(run: SketchRun, r: Result, target: Path, tag: str) -> bool:
    """Ctrl+N (no prompt after saving), Ctrl+O, the path typed, Enter, then a double-click on Sketch1 in the Browser.
    Every view here masks the status bar's message area: the first comes 4 to 5 s after the save, at the edge of the
    "Saved ..." message's 4 s, so that message is on screen in one run and gone in the next (T3D)."""
    pyautogui.hotkey("ctrl", "n")
    time.sleep(1.0)
    prompt = _find_dialog("Unsaved changes", timeout=1.0)
    if prompt is not None:
        run.view_screen(r, f"{run.prefix()}_{tag}_unsaved_prompt", "(no expected view: an unsaved-changes prompt appeared after Ctrl+N straight after a save)", mask_status_message=True)
        r.check(False, "a prompt appeared after Ctrl+N though the document was just saved")
        press("esc")
        return False
    shot, origin = run.view(r, f"{run.prefix()}_{tag}_new_document", "Ctrl+N straight after the save: no prompt; a new, empty document (an empty canvas, an empty timeline).", settle=0.6, mask_status_message=True)
    r.check(True, "no prompt after saving: a new document")
    cx, cy, cw, ch = run.canvas()
    blue = lattice_fraction(shot, origin, [cx, cy, cw - 230, ch - 70], is_sketch_blue)  # the canvas less the ViewCube's column and the navigation bar's strip (step 0's area)
    r.check(blue < 0.002, f"nothing of the saved sketch on the canvas ({blue:.4f} of a lattice over the canvas sketch blue)")
    pyautogui.hotkey("ctrl", "o")
    if _find_dialog("Open", timeout=5.0) is None:
        run.fail(r, f"{tag}_no_open_dialog", "the Open dialog did not appear", mask_status_message=True)
        return False
    time.sleep(0.5)
    pyautogui.typewrite(str(target), interval=0.01)
    time.sleep(0.3)
    run.view_screen(r, f"{run.prefix()}_{tag}_open_dialog", f"The Open dialog over the app with the path {target} typed in its file name field (the whole screen).", not_compared=NATIVE_FILE_DIALOG)
    pyautogui.press("enter")
    run.app.wait_for("browser_sketches", True, timeout=10.0)
    time.sleep(1.0)
    run.app.activate()
    rows = run.app.read().get("browser_sketches") or {}
    row = rows.get("Sketch1")
    shot, origin = run.view(r, f"{run.prefix()}_{tag}_opened", "The file open: Sketch1 listed in the Browser, the finished sketch drawn on the canvas.", settle=0.4, mask_status_message=True)
    if not row:
        r.check(False, f"no Sketch1 in the Browser after opening ({list(rows)})")
        return False
    browser = [c.name for c in run.controls_named("browser_tree", kind="TreeItem")]
    r.check("Sketch1" in browser, f"the Browser lists Sketch1 (its rows: {browser})")
    pyautogui.moveTo(row[0] + row[2] // 2, row[1] + row[3] // 2, duration=0.2)
    pyautogui.click(clicks=2, interval=0.12)
    run.wait_sketch(True)
    time.sleep(1.0)
    run.park()
    return run.sketch() is not None


def step_12(run: SketchRun) -> None:
    r = run.begin("12", "Finish Sketch; Ctrl+S; Ctrl+N; Ctrl+O; double-click Sketch1 in the Browser", STEP_TEXT[12])
    run.click_at(run.away())
    press("esc")
    if not run.entities():
        draw_line(run, [(-30.0, 10.0), (20.0, 25.0)])
    before = {eid: info.get("type") for eid, info in run.entities().items()}
    shapes_mm = shapes_in_mm(run)
    constraints_before = sorted(((run.sketch() or {}).get("constraint_types") or {}).values())
    run.park()
    run.view(r, "step_12_before_finish", "What step 11 left, the sketch still open: three sides of the rectangle and two circles (the seed and the far copy).", settle=0.5)
    finish = run.toolbar().get("finish")
    if not finish_sketch(run, r):
        return
    shot1, origin1 = run.view(r, "step_12_finished", "Finish Sketch: the Finish Sketch button and the Sketch tab gone, the Solid tab back; the sketch drawn as a finished sketch.", settle=0.6)
    accent = fraction_near(crop(shot1, origin1, finish).convert("RGB"), ACCENT, 30)
    tabs = run.tab_names()
    r.check(accent < 0.15 and "Solid" in tabs, f"Finish Sketch: the button is gone and the Solid tab is back (accent fraction {accent:.2f} where it was; its tabs: {tabs})")
    target = save_path("p2c5", parent=run.app.data_dir)
    if not save_as(run, r, target, "file"):
        return
    run.saved = target
    if not new_then_open(run, r, target, "file"):
        return
    shot3, origin3 = run.view(r, "step_12_reopened", "Dwayne's unchecked step, save, Ctrl+N, reopen: Sketch1 open for editing again (the Sketch tab back) and everything step 11 left drawn where it was.", settle=0.8)
    after = run.entities()
    r.note(f"entities before saving {len(before)}, after reopening {len(after)}; constraints before {constraints_before}, after {sorted(((run.sketch() or {}).get('constraint_types') or {}).values())} (probe, a note)")
    drawn = shapes_drawn(run, shot3, origin3, shapes_mm)
    poor = {eid: round(v, 2) for eid, v in drawn.items() if v < 0.8}
    r.check(bool(drawn) and not poor, f"every entity of the saved sketch is drawn where it was after reopening ({len(drawn)} entities looked for at their saved positions in mm; under 0.8 of their points drawn: {poor})")
    r.check(len(after) == len(before), f"the same number of entities is back ({len(before)} saved, {len(after)} reopened; probe)")


# ---------------------------------------------------------------------------
# steps 13 to 18: the rough-handling passes
# ---------------------------------------------------------------------------


def geometry_view(run: SketchRun, r: Result, name: str, expected: str, lines_mm=(), circles_mm=()) -> tuple:
    run.park()
    shot, origin = run.view(r, name, expected, settle=0.5)
    for a, b in lines_mm:
        cov = coverage(shot, origin, run.at(*a), run.at(*b))
        r.check(cov >= 0.85, f"the line from {a} to {b} is drawn ({cov:.2f})")
    for centre, rad in circles_mm:
        cov = run.circle_at(shot, origin, centre, rad)
        r.check(cov >= 0.85, f"the circle at {centre} (radius {rad}) is drawn ({cov:.2f})")
    return shot, origin


def rough_select(run: SketchRun, r: Result, name: str, key: str, what: str, b_rim, c_rim, both: str, one: str) -> None:
    """With the dialog open: click B and C on the canvas (the selector takes both), then B again (it leaves)."""
    run.click_mm(*b_rim)
    run.click_mm(*c_rim)
    time.sleep(0.4)
    run.park()
    shot, origin = run.view(r, f"{run.prefix()}_two_selected", both)
    dialog_drawn(run, r, shot, origin, name, what)
    selector_reads(run, r, shot, origin, name, key, "2 selected", what)
    run.click_mm(*b_rim)
    time.sleep(0.4)
    run.park()
    shot, origin = run.view(r, f"{run.prefix()}_one_selected", one)
    selector_reads(run, r, shot, origin, name, key, "1 selected", what)


def rough_undo_delete_esc(run: SketchRun, r: Result, name: str, key: str, what: str, b, c, radius: float, undo_view: str, pick_view: str, del_view: str, esc_view: str,
                          empty: str = "Select", picked: str = "1 selected") -> None:
    """With the dialog open: a click on the empty canvas (the canvas takes the keyboard), Ctrl+Z (C, the last commit,
    undone under the dialog); a click on B and Del (B deleted); Esc (the dialog closes, nothing made). Each a view."""
    title = DIALOG_TITLES.get(name, name)
    run.canvas_keyboard()
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.7)
    run.park()
    shot, origin = run.view(r, f"{run.prefix()}_ctrl_z_in_dialog", undo_view)
    dialog_drawn(run, r, shot, origin, name, what)
    selector_reads(run, r, shot, origin, name, key, empty, what)
    gone = run.circle_at(shot, origin, c, radius, 1, drawn_curve)
    r.check(gone <= 0.2, f"Ctrl+Z took C away under the open {title} ({gone:.2f} of 48 points round it drawn)")
    run.click_mm(b[0] + radius, b[1])
    time.sleep(0.4)
    run.park()
    shot, origin = run.view(r, f"{run.prefix()}_b_picked", pick_view)
    selector_reads(run, r, shot, origin, name, key, picked, what)
    if name == "offset_dialog":
        run.canvas_keyboard()  # Offset's pick gives its distance field the keyboard (focus_distance): Del there would edit the field
    press("delete")
    time.sleep(0.7)
    run.park()
    shot, origin = run.view(r, f"{run.prefix()}_del_in_dialog", del_view)
    dialog_drawn(run, r, shot, origin, name, what)
    selector_reads(run, r, shot, origin, name, key, empty, what)
    gone = run.circle_at(shot, origin, b, radius, 1, drawn_curve)
    r.check(gone <= 0.2, f"Del removed B with the {title} open ({gone:.2f} of 48 points round it drawn)")
    where = label_rect(run, name, what)
    press("esc")
    time.sleep(0.7)
    run.park()
    shot, origin = run.view(r, f"{run.prefix()}_esc", esc_view)
    dialog_gone(run, r, shot, origin, name, where, what, title)


def half_typed(run: SketchRun, r: Result, name: str, key: str, field_label: str, row_label: str, typed_msgs: tuple[str, str], restore: str, after_restore: str,
               ok_msgs: tuple[str, str] | None = None, restored_msg: str | None = "") -> None:
    """A half-finished expression in a dialog field (the session's item (3)): d, then 1 typed after it (d1), each with a
    view of the dialog and its message line; with ``ok_msgs`` OK is clicked after each (Offset: the reason it gives at
    once, decision 65, said again at OK); then a valid value back. ``typed_msgs`` and ``ok_msgs``: the messages
    expected ("" none); ``restored_msg`` None: not checked."""
    tag = f"{run.prefix()}_{key}"
    if "d1" in run.dimensions():
        r.note("a dimension named d1 is in this sketch, so d1 reads as its value (a note)")
    for text, typed_msg, ok_msg in (("d", typed_msgs[0], ok_msgs[0] if ok_msgs else None), ("d1", typed_msgs[1], ok_msgs[1] if ok_msgs else None)):
        if text == "d":
            if not type_field(run, r, name, key, "d"):
                return
        elif not append_field(run, r, name, key, "1"):
            return
        time.sleep(0.5)
        words = f"the dialog's message line reads '{typed_msg}'" if typed_msg else "no message under the fields"
        first = " (the first letter of d1)" if text == "d" else ""
        kept = " (the status bar keeps what OK refused until the field holds a valid value, decision 92)" if ok_msgs and text == "d1" else ""
        shot, origin = run.view(r, f"{tag}_{text}", f"The {field_label} field reads {text}{first}; {words}; the dialog still open and nothing else changed{kept}; no crash dialog.")
        dialog_drawn(run, r, shot, origin, name, row_label)
        field_reads(run, r, shot, origin, name, key, text, f"the {field_label} field")
        message_reads(run, r, shot, origin, name, typed_msg, f"{text} typed")
        if ok_msg is not None:
            click_widget(run, r, name, "ok")
            time.sleep(0.6)
            shot, origin = run.view(r, f"{tag}_{text}_ok", f"OK with {text} in the field: refused, the message line reads '{ok_msg}'; the dialog still open; nothing made.")
            dialog_drawn(run, r, shot, origin, name, row_label)
            message_reads(run, r, shot, origin, name, ok_msg, f"OK with {text}")
    type_field(run, r, name, key, restore)
    time.sleep(0.5)
    shot, origin = run.view(r, f"{tag}_restored", f"The {field_label} field reads {restore} again; {after_restore} The status bar's message area holds no refusal (decision 92).")
    dialog_drawn(run, r, shot, origin, name, row_label)
    field_reads(run, r, shot, origin, name, key, restore, f"the {field_label} field")
    message_reads(run, r, shot, origin, name, restored_msg, f"{restore} typed back")
    said = run.status_text(None, None)
    r.check("is not a parameter" not in said, f"the status bar kept no refusal beside {restore} ('{said[:120]}')")


def toggle_copy(run: SketchRun, r: Result, prefer: str) -> None:
    """Untick a copy's check box on the canvas, then tick it again (U38), a view after each."""
    checks = run.pattern_checks()
    if not checks:
        r.check(False, "no copy check box on the canvas (the probe lists none)")
        return
    key = prefer if prefer in checks else sorted(checks)[-1]
    rect = checks[key]["rect"]
    pyautogui.moveTo(rect[0] + 7, rect[1] + rect[3] // 2, duration=0.25)
    pyautogui.click()
    time.sleep(0.5)
    shot, origin = run.view(r, f"{run.prefix()}_copy_unticked", f"The check box at copy {key} clicked: drawn unticked, and that copy gone from the preview; the other copies still previewed.")
    rect = (run.pattern_checks().get(key) or {}).get("rect") or rect
    state = copy_tick_state(shot, origin, rect)
    r.check(state == "clear", f"the copy's check box is drawn unticked ({state}; its tick read through the see-through box, decision 73)")
    pyautogui.moveTo(rect[0] + 7, rect[1] + rect[3] // 2, duration=0.25)
    pyautogui.click()
    time.sleep(0.5)
    shot, origin = run.view(r, f"{run.prefix()}_copy_reticked", f"Clicked again: the check box at copy {key} drawn ticked and the copy back in the preview.")
    rect = (run.pattern_checks().get(key) or {}).get("rect") or rect
    state = copy_tick_state(shot, origin, rect)
    r.check(state == "ticked", f"the copy's check box is drawn ticked again ({state})")


def step_13(run: SketchRun) -> None:
    r = run.begin("13", "Offset rough handling (see Expected)", STEP_TEXT[13])
    run.clear_to(run.base_undo)
    name, title = "offset_dialog", "Sketch curves"
    k_a, k_b = (-62.5, -27.5), (-32.5, -27.5)
    b, c, rad = (-17.5, 12.5), (17.5, 12.5), 5.0
    b_rim, c_rim = (b[0] + rad, b[1]), (c[0] + rad, c[1])
    draw_line(run, [k_a, k_b])
    draw_circle(run, b, rad)
    draw_circle(run, c, rad)
    geometry_view(run, r, "step_13_geometry", "A level line at the lower left and two 10 mm circles, B left of the origin and C right of it (C drawn last); nothing selected, no tool running.", [(k_a, k_b)], [(b, rad), (c, rad)])
    run.key_tool("o", "offset")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_offset_dialog", "O did not open the Offset dialog")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 13, the Offset dialog open")
    run.park()
    shot, origin = run.view(r, "step_13_dialog", "O with nothing selected: the Offset dialog in the Command panel, Sketch curves reading 'Select a curve', an empty Offset position field, Direction 'One Side', Flip, OK and Cancel; nothing previewed on the canvas.")
    dialog_in_view(run, r, name, ("curves", "distance", "direction", "flip"))
    selector_reads(run, r, shot, origin, name, "curves", "Select a curve", "Sketch curves")
    for rim, centre, label, words in ((c_rim, c, "c_picked", "C clicked: Sketch curves reads '1 curve', C in the selection colour, and a preview circle round C following the cursor."),
                                      (b_rim, b, "b_instead", "B clicked: B picked instead (Offset holds one chain: a click on another curve picks it, nothing deselects; decision 71: the click lands on the preview's distance grip, which has followed the cursor onto B's rim, and a press let go without a drag is a click that picks), Sketch curves '1 curve', B in the selection colour, C sketch blue again, the preview round B."),
                                      (c_rim, c, "c_again", "C clicked again: C picked again, B sketch blue, the preview round C.")):
        run.click_mm(*rim)
        time.sleep(0.4)
        pyautogui.moveTo(*run.at(centre[0] + rad + 6.0, centre[1] + 4.0), duration=0.2)  # outside the circle: the preview follows the cursor
        time.sleep(0.4)
        shot, origin = run.view(r, f"step_13_{label}", words)
        selector_reads(run, r, shot, origin, name, "curves", "1 curve", "Sketch curves")
        sel = run.circle_at(shot, origin, centre, rad, 1, is_accent)
        r.check(sel >= 0.5, f"the picked circle is drawn in the selection colour ({sel:.2f} of 48 points)")
    half_typed(run, r, name, "distance", "Offset position", title, (MSG_NOT_A_NAME.format(name="d"), MSG_NOT_A_NAME.format(name="d1")), "3",
               "a preview circle 3 mm from C, on the side where the cursor last was on the canvas; the message line gone (decision 65: a value that makes an offset clears it).",
               ok_msgs=(MSG_NOT_A_NAME.format(name="d"), MSG_NOT_A_NAME.format(name="d1")))
    rough_undo_delete_esc(run, r, name, "curves", title, b, c, rad,
                          "A click on the empty canvas, then Ctrl+Z: C (the last thing drawn) is gone, under the open dialog; Sketch curves reads 'Select a curve', nothing previewed; the dialog still open; no crash dialog.",
                          "B clicked: Sketch curves '1 curve', B in the selection colour, a preview round it.",
                          "A click on the empty canvas, then Del: B deleted; Sketch curves 'Select a curve', nothing previewed; the dialog still open; no crash dialog.",
                          "Esc: the Offset dialog gone from the Command panel; only the line left (C undone, B deleted); nothing offset.",
                          empty="Select a curve", picked="1 curve")
    # reopen on the line, 3, OK
    run.click_mm(-47.5, -27.5)
    time.sleep(0.3)
    run.key_tool("o", "offset")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_offset_dialog_2", "O did not open the Offset dialog again")
        return
    below = run.at(-47.5, -40.0)
    pyautogui.moveTo(*below, duration=0.3)
    time.sleep(0.4)
    cx, cy, cw, ch = run.canvas()
    pyautogui.moveTo(cx + cw - 6, below[1], duration=0.3)  # off the canvas level with the cursor, still below the line (step 5's way)
    time.sleep(0.2)
    if not type_field(run, r, name, "distance", "3"):
        return
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the Offset dialog")
        return
    run.park()
    shot, origin = run.view(r, "step_13_offset", "The line selected, O, 3, OK: a copy of the line 3 mm below it, an offset dimension reading 3 and one offset badge; the dialog gone; the status bar reads 'Offset this line by 3 mm'.", settle=0.6)
    copy_line = (run.at(-60.5, -30.5), run.at(-34.5, -30.5))
    cov = coverage(shot, origin, *copy_line)
    r.check(cov >= 0.8, f"the copy is drawn 3 mm below the line ({cov:.2f})")
    run.status_check(r, shot, origin, MSG_OFFSET_LINE, "the status bar reads the offset", 0.6)
    after_ok(run, r, "step_13_offset", "canvas",
             undone="Ctrl+Z: the copy, its dimension and its badge gone; the line alone.",
             redone="Ctrl+Y: the copy 3 mm below the line, its dimension and badge back.",
             undo_check=lambda s, o: (coverage(s, o, *copy_line) <= 0.15, f"the copy is gone ({coverage(s, o, *copy_line):.2f})"),
             redo_check=lambda s, o: (coverage(s, o, *copy_line) >= 0.8, f"the copy is back ({coverage(s, o, *copy_line):.2f})"))


def step_14(run: SketchRun) -> None:
    r = run.begin("14", "Mirror rough handling (see Expected)", STEP_TEXT[14])
    run.clear_to(run.base_undo)
    name, title = "mirror_dialog", "Objects"
    k, b, c, rad = (-20.0, -17.5), (-22.5, 7.5), (-12.5, 20.0), 3.0
    draw_line(run, [(2.5, -27.5), (2.5, 27.5)])
    make_construction(run, (2.5, 12.5))
    draw_circle(run, k, rad)
    draw_circle(run, b, rad)
    draw_circle(run, c, rad)
    geometry_view(run, r, "step_14_geometry", "A dashed vertical construction line through x = 2.5 and three 6 mm circles left of it: K low, B in the middle, C high (C drawn last); nothing selected.", [], [(k, rad), (b, rad), (c, rad)])
    if not click_button(run, r, "sketch.mirror", "mirror"):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_mirror_dialog", "the Mirror dialog did not open")
        return
    time.sleep(0.4)
    run.park()
    shot, origin = run.view(r, "step_14_dialog", "Mirror from the toolbar with nothing selected: the Mirror dialog with Objects 'Select' (its selector drawn pressed in the accent blue, decision 72; Mirror Line not) and Mirror Line 'Select', OK and Cancel.")
    dialog_in_view(run, r, name, ("objects", "line"))
    selector_reads(run, r, shot, origin, name, "objects", "Select", title)
    selector_pressed(run, r, shot, origin, name, "objects", ("line",), "the Objects selector")
    rough_select(run, r, name, "objects", title, (b[0] + rad, b[1]), (c[0] + rad, c[1]),
                 "B and C clicked: Objects reads '2 selected', both in the selection colour; no preview yet (no mirror line).",
                 "B clicked again: it leaves the selection; Objects '1 selected', only C in the selection colour.")
    rough_undo_delete_esc(run, r, name, "objects", title, b, c, rad,
                          "A click on the empty canvas, then Ctrl+Z: C is gone, under the open dialog; Objects reads 'Select'; the dialog still open; no crash dialog.",
                          "B clicked: Objects '1 selected', B in the selection colour.",
                          "Del: B deleted; Objects 'Select'; the dialog still open; no crash dialog.",
                          "Esc: the Mirror dialog gone; K and the dashed line left; nothing mirrored.")
    run.click_mm(k[0] + rad, k[1])
    time.sleep(0.3)
    if not click_button(run, r, "sketch.mirror", "mirror") or run.wait_dialog(name) is None:
        run.fail(r, "no_mirror_dialog_2", "the Mirror dialog did not open again")
        return
    time.sleep(0.4)
    run.click_mm(2.5, -12.5)  # the mirror line (the Mirror Line selector is active with K selected first)
    time.sleep(0.5)
    image = (2 * 2.5 - k[0], k[1])
    run.park()
    shot, origin = run.view(r, "step_14_reopened", "K selected, Mirror again: Objects '1 selected'; the dashed line clicked as the Mirror Line ('1 selected'); a preview of K's mirror image right of the line.")
    selector_reads(run, r, shot, origin, name, "objects", "1 selected", title)
    selector_reads(run, r, shot, origin, name, "line", "1 selected", "Mirror Line")
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the Mirror dialog")
        return
    run.park()
    shot, origin = run.view(r, "step_14_mirrored", "OK: K's mirror image drawn right of the line, symmetry badges by the pair; the dialog gone; the status bar reads 'Mirrored this circle about the mirror line'.", settle=0.6)
    cov = run.circle_at(shot, origin, image, rad)
    r.check(cov >= 0.85, f"K's mirror copy is drawn at its image ({cov:.2f})")
    run.status_check(r, shot, origin, MSG_MIRRORED_ONE.format(what="circle"), "the status bar reads the mirror", 0.6)
    after_ok(run, r, "step_14_mirror", "canvas",
             undone="Ctrl+Z: K's copy and its badges gone.", redone="Ctrl+Y: K's copy and its badges back.",
             undo_check=lambda s, o: (run.circle_at(s, o, image, rad, 1) <= 0.2, "the copy is gone"),
             redo_check=lambda s, o: (run.circle_at(s, o, image, rad) >= 0.85, "the copy is back"))


def step_15(run: SketchRun) -> None:
    r = run.begin("15", "Rectangular Pattern rough handling (see Expected)", STEP_TEXT[15])
    run.clear_to(run.base_undo)
    name, title = "pattern_rectangular_dialog", "Objects"
    k, b, c, rad = (-50.0, -25.0), (-40.0, 7.5), (-17.5, 7.5), 2.0
    # K a 6 mm circle (decision 75): at this zoom a click on a 4 mm circle's rim lies within PICK_PIXELS of its centre
    # point, which Select picks first (U23), so session 8c's reopen took K's centre point and OK refused; step 14's
    # 6 mm K picks the circle
    k_rad = 3.0
    for centre, radius in ((k, k_rad), (b, rad), (c, rad)):
        draw_circle(run, centre, radius)
    geometry_view(run, r, "step_15_geometry", "Three circles: K, 6 mm across, at the lower left, and B and C, 4 mm across, above it in a row (C drawn last); nothing selected.", [], [(k, k_rad), (b, rad), (c, rad)])
    if not click_button(run, r, "sketch.pattern.rectangular", "pattern.rectangular"):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_pattern_dialog", "the Rectangular Pattern dialog did not open")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 15, the Rectangular Pattern dialog open")
    run.park()
    shot, origin = run.view(r, "step_15_dialog", "Rectangular Pattern from the toolbar with nothing selected: the dialog with Objects 'Select' and its defaults (Quantity 3 and Distance 10 mm each way, Extent), every row and OK and Cancel in view; nothing previewed.")
    dialog_in_view(run, r, name, ("objects", "quantity1", "distance1", "quantity2", "distance2"))
    selector_reads(run, r, shot, origin, name, "objects", "Select", title)
    rough_select(run, r, name, "objects", title, (b[0] + rad, b[1]), (c[0] + rad, c[1]),
                 "B and C clicked: Objects '2 selected'; each previewed 3 x 3 (copies 5 and 10 mm along X and Y), one check box per instance (eight, each beside the first picked circle's copy, not one per copied circle), every copy's preview showing through the see-through boxes (decision 73).",
                 "B clicked again: Objects '1 selected'; only C's 3 x 3 preview and its eight check boxes left, the copies showing through the boxes (decision 73).")
    toggle_copy(run, r, "2/2")
    row = "Objects"
    half_typed(run, r, name, "quantity1", "Quantity 1", row, (MSG_QUANTITY, MSG_QUANTITY), "3", "the message line gone; C's preview as before.")
    half_typed(run, r, name, "distance1", "Distance 1", row, (MSG_NOT_A_NAME.format(name="d"), MSG_NOT_A_NAME.format(name="d1")), "10", "the message line gone; C's preview as before.")
    half_typed(run, r, name, "quantity2", "Quantity 2", row, (MSG_QUANTITY, MSG_QUANTITY), "3", "the message line gone; C's preview as before.")
    half_typed(run, r, name, "distance2", "Distance 2", row, (MSG_NOT_A_NAME.format(name="d"), MSG_NOT_A_NAME.format(name="d1")), "10", "the message line gone; C's preview as before.")
    rough_undo_delete_esc(run, r, name, "objects", title, b, c, rad,
                          "A click on the empty canvas, then Ctrl+Z: C is gone, under the open dialog, with its preview and check boxes; Objects 'Select'; the dialog still open; no crash dialog (Dwayne's F1 case).",
                          "B clicked: Objects '1 selected'; B previewed 3 x 3 with its check boxes.",
                          "Del: B deleted, its preview and check boxes gone; Objects 'Select'; the dialog still open; no crash dialog.",
                          "Esc: the Rectangular Pattern dialog gone; only K left; nothing patterned.")
    run.click_mm(k[0] + k_rad, k[1])
    time.sleep(0.3)
    if not click_button(run, r, "sketch.pattern.rectangular", "pattern.rectangular") or run.wait_dialog(name) is None:
        run.fail(r, "no_pattern_dialog_2", "the Rectangular Pattern dialog did not open again")
        return
    time.sleep(0.5)
    run.park()
    shot, origin = run.view(r, "step_15_reopened", "K selected (the click on its rim picked the circle, not its centre point), Rectangular Pattern again: Objects '1 selected', K previewed 3 x 3 with eight check boxes, one per instance, each copy's preview showing through the see-through boxes (decision 73).")
    selector_reads(run, r, shot, origin, name, "objects", "1 selected", title)
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the dialog")
        return
    run.park()
    copies = [(k[0] + i * 5.0, k[1] + j * 5.0) for j in (0, 1, 2) for i in (0, 1, 2) if (i, j) != (0, 0)]
    shot, origin = run.view(r, "step_15_pattern", "OK: nine 6 mm circles, K and eight copies 5 and 10 mm apart along X and Y (neighbours overlapping); one pattern badge beside K; the status bar reads 'Made 8 copies of this circle in a rectangular pattern'.", settle=0.6)
    cov = [run.circle_at(shot, origin, p, k_rad) for p in copies]
    r.check(all(v >= 0.8 for v in cov), f"eight copies drawn ({[round(v, 2) for v in cov]})")
    run.status_check(r, shot, origin, MSG_MADE.format(n=8, kind="rectangular"), "the status bar reads the pattern", 0.6)
    after_ok(run, r, "step_15_pattern", "canvas",
             undone="Ctrl+Z: the eight copies and the badge gone; K alone.", redone="Ctrl+Y: nine circles and the badge back.",
             undo_check=lambda s, o: (all(run.circle_at(s, o, p, k_rad, 1) <= 0.25 for p in copies), "the copies are gone"),
             redo_check=lambda s, o: (all(run.circle_at(s, o, p, k_rad) >= 0.8 for p in copies), "the copies are back"))


def origin_pick(run: SketchRun, r: Result, name: str, view_name: str) -> bool:
    """The Center Point selector pressed, the pointer over the sketch origin (its cross, P20), a click on it."""
    if not click_widget(run, r, name, "center"):
        return False
    o = run.at(0.0, 0.0)
    pyautogui.moveTo(o[0] + 25, o[1] + 25, duration=0.2)
    pyautogui.moveTo(o[0] + 2, o[1] + 1, duration=0.25)
    time.sleep(0.4)
    run.click_at((o[0] + 2, o[1] + 1))
    time.sleep(0.5)
    run.park()
    shot, origin = run.view(r, view_name, "The Center Point selector drawn pressed in the accent blue (decision 72; Objects not) and the sketch origin clicked: Center Point reads 'The sketch origin'; each selected circle previewed with its two copies round the origin, one check box per instance (two: Full, 3), each beside the first selected circle's copy, not one per copied circle.")
    reading = widget_text(run, shot, origin, name, "center", "The sketch origin")
    ok = text_matches(reading, "sketch origin", 0.6)
    r.check(ok, f"Center Point reads The sketch origin ('{reading}')")
    selector_pressed(run, r, shot, origin, name, "center", ("objects",), "the Center Point selector")
    return ok


def step_16(run: SketchRun) -> None:
    r = run.begin("16", "Circular Pattern rough handling, from the S search (see Expected)", STEP_TEXT[16])
    run.clear_to(run.base_undo)
    name, title = "pattern_circular_dialog", "Objects"
    k, b, c, rad = (22.5, -12.5), (-22.5, 12.5), (-12.5, -22.5), 3.0
    for centre in (k, b, c):
        draw_circle(run, centre, rad)
    geometry_view(run, r, "step_16_geometry", "Three 6 mm circles about 25 mm from the origin: K lower right, B upper left, C lower left (C drawn last); nothing selected.", [], [(k, rad), (b, rad), (c, rad)])
    if not search_start(run, r, "circular", "sketch.pattern.circular", "Circular Pattern", "step_16_search"):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_pattern_dialog", "the Circular Pattern dialog did not open from the search")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 16, the Circular Pattern dialog open")
    run.park()
    shot, origin = run.view(r, "step_16_dialog", "Its row clicked: the search box gone, the Circular Pattern dialog open with Objects 'Select', Center Point 'Select', Angular Spacing 'Full', Quantity '3', no Total Angle row; OK and Cancel in view.")
    dialog_in_view(run, r, name, ("objects", "center", "spacing", "quantity"))
    selector_reads(run, r, shot, origin, name, "objects", "Select", title)
    run.click_mm(b[0] + rad, b[1])
    run.click_mm(c[0] + rad, c[1])
    time.sleep(0.4)
    run.park()
    shot, origin = run.view(r, "step_16_two_selected", "B and C clicked: Objects '2 selected', both in the selection colour; no preview yet (no centre picked).")
    selector_reads(run, r, shot, origin, name, "objects", "2 selected", title)
    origin_pick(run, r, name, "step_16_centre")
    if not click_widget(run, r, name, "objects"):
        return
    run.click_mm(b[0] + rad, b[1])
    time.sleep(0.4)
    run.park()
    shot, origin = run.view(r, "step_16_one_selected", "The Objects selector clicked again (drawn pressed in the accent blue, decision 72; Center Point not) and B clicked: B leaves; Objects '1 selected'; only C's two copies previewed, with their two check boxes (one per instance).")
    selector_reads(run, r, shot, origin, name, "objects", "1 selected", title)
    selector_pressed(run, r, shot, origin, name, "objects", ("center",), "the Objects selector")
    toggle_copy(run, r, "2")
    half_typed(run, r, name, "quantity", "Quantity", title, (MSG_QUANTITY, MSG_QUANTITY), "3", "the message line gone; C's preview as before.")
    if not pick_combo(run, r, name, "spacing", 1, "Angle", "step_16_spacing_angle", "Angular Spacing reads Angle: a Total Angle row shown, reading 90 (U60); C's copies now over 90 degrees."):
        return
    half_typed(run, r, name, "angle", "Total Angle", title, (MSG_NOT_A_NAME.format(name="d"), MSG_NOT_A_NAME.format(name="d1")), "90", "the message line gone; C's preview over 90 degrees as before.")
    rough_undo_delete_esc(run, r, name, "objects", title, b, c, rad,
                          "A click on the empty canvas, then Ctrl+Z: C is gone, under the open dialog, with its preview and check boxes; Objects 'Select'; the dialog still open; no crash dialog.",
                          "B clicked: Objects '1 selected'; B previewed round the origin with its check boxes.",
                          "Del: B deleted, its preview gone; Objects 'Select'; the dialog still open; no crash dialog.",
                          "Esc: the Circular Pattern dialog gone; only K left; nothing patterned.")
    run.click_mm(k[0] + rad, k[1])
    time.sleep(0.3)
    if not search_start(run, r, "circular", "sketch.pattern.circular", "Circular Pattern", "step_16_search_again") or run.wait_dialog(name) is None:
        run.fail(r, "no_pattern_dialog_2", "the Circular Pattern dialog did not open again from the search")
        return
    time.sleep(0.4)
    if not origin_pick(run, r, name, "step_16_reopened"):
        return
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the dialog")
        return
    run.park()
    rk, ak = math.hypot(*k), math.atan2(k[1], k[0])
    copies = [(rk * math.cos(ak + n * 2 * math.pi / 3), rk * math.sin(ak + n * 2 * math.pi / 3)) for n in (1, 2)]
    shot, origin = run.view(r, "step_16_pattern", "OK (Full, 3): K and two copies 120 degrees apart round the origin, the pattern badge at the origin; the status bar reads 'Made 2 copies of this circle in a circular pattern'.", settle=0.6)
    cov = [run.circle_at(shot, origin, p, rad) for p in copies]
    r.check(all(v >= 0.85 for v in cov), f"two copies round the origin ({[round(v, 2) for v in cov]})")
    run.status_check(r, shot, origin, MSG_MADE.format(n=2, kind="circular"), "the status bar reads the pattern", 0.6)
    after_ok(run, r, "step_16_pattern", "canvas",
             undone="Ctrl+Z: the two copies and the badge gone; K alone.", redone="Ctrl+Y: the copies and the badge back.",
             undo_check=lambda s, o: (all(run.circle_at(s, o, p, rad, 1) <= 0.2 for p in copies), "the copies are gone"),
             redo_check=lambda s, o: (all(run.circle_at(s, o, p, rad) >= 0.85 for p in copies), "the copies are back"))


def strip_command(run: SketchRun, r: Result, alias: str, view_name: str, expected: str, click_first: bool = True) -> bool:
    """An alias typed in the command line strip, a view of the field before Enter, Enter."""
    if click_first and not run.click_strip(r):
        return False
    typed(alias)
    time.sleep(0.3)
    shot, origin = run.view(r, view_name, expected, settle=0.2)
    reading = run.control_text("command_line_input")
    ok = short_match(reading, alias) and run.app.read().get("command_search") is None
    r.check(ok, f"'{alias}' typed in the strip's field and no search box open ('{reading}')")
    r.note(run.keyboard_note())
    if not ok and run.app.read().get("command_search") is not None:  # the keys went to the canvas: S opened the box
        press("esc")
        if not run.click_strip(r):
            return False
        typed(alias)
    press("enter")
    time.sleep(0.6)
    return True


def step_17(run: SketchRun) -> None:
    r = run.begin("17", "Scale rough handling, typed in the strip (see Expected)", STEP_TEXT[17])
    run.clear_to(run.base_undo)
    name, title = "scale_dialog", "Entities"
    sq, side = (-47.5, -27.5), 20.0
    b, c, rad = (12.5, -12.5), (12.5, 15.0), 5.0
    draw_rect(run, sq, (sq[0] + side, sq[1] + side))
    draw_circle(run, b, rad)
    draw_circle(run, c, rad)
    geometry_view(run, r, "step_17_geometry", "A 20 x 20 square at the lower left and two 10 mm circles right of the origin, B low and C high (C drawn last); nothing selected.", [], [(b, rad), (c, rad)])
    if not strip_command(run, r, "sc", "step_17_sc_typed", "The strip's field clicked and 'sc' typed in it (the alias of Scale), before Enter; no search box."):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_scale_dialog", "SC typed in the strip did not open the Scale dialog")
        return
    time.sleep(0.4)
    run.park()
    shot, origin = run.view(r, "step_17_dialog", "Enter: the Scale dialog open with Entities 'Select' (drawn pressed in the accent blue, decision 72; Point not), Point 'Select', Scale Factor 1, OK and Cancel; the strip's field empty again.")
    dialog_in_view(run, r, name, ("entities", "point", "factor"))
    selector_reads(run, r, shot, origin, name, "entities", "Select", title)
    selector_pressed(run, r, shot, origin, name, "entities", ("point",), "the Entities selector")
    rough_select(run, r, name, "entities", title, (b[0] + rad, b[1]), (c[0] + rad, c[1]),
                 "B and C clicked: Entities '2 selected', both in the selection colour; no preview (no Point yet).",
                 "B clicked again: Entities '1 selected', only C in the selection colour.")
    half_typed(run, r, name, "factor", "Scale Factor", title, (MSG_NOT_A_NAME.format(name="d"), MSG_NOT_A_NAME.format(name="d1")), "2", "the message line gone (no Point yet, so no preview).")
    rough_undo_delete_esc(run, r, name, "entities", title, b, c, rad,
                          "A click on the empty canvas, then Ctrl+Z: C is gone, under the open dialog; Entities 'Select'; the dialog still open; no crash dialog.",
                          "B clicked: Entities '1 selected'.",
                          "Del: B deleted; Entities 'Select'; the dialog still open; no crash dialog.",
                          "Esc: the Scale dialog gone; the square alone; nothing scaled (the keyboard back in the strip, decision 53).")
    # the keyboard went back to the strip with Esc (decision 53): sc typed straight away, no click on the strip first
    if not strip_command(run, r, "sc", "step_17_sc_again", "Straight after Esc, 'sc' typed with no click: it shows in the strip's field (the keyboard went back to the strip, where Scale was typed; decision 53); no search box.", click_first=False):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_scale_dialog_2", "SC did not open the Scale dialog again")
        return
    time.sleep(0.4)
    for m in side_mids(sq[0], sq[1], side, side):
        run.click_mm(*m)
    time.sleep(0.3)
    if not click_widget(run, r, name, "point"):
        return
    run.click_mm(*sq)
    time.sleep(0.4)
    type_field(run, r, name, "factor", "2")
    time.sleep(0.5)
    run.park()
    shot, origin = run.view(r, "step_17_reopened", "Scale again: the square's four sides clicked (Entities '4 selected'), Point its bottom left corner, factor 2: a preview twice the size from that corner.")
    selector_reads(run, r, shot, origin, name, "entities", "4 selected", title)
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the Scale dialog")
        return
    run.park()
    big = side_mids(sq[0], sq[1], 2 * side, 2 * side)
    shot, origin = run.view(r, "step_17_scaled", "OK: the square 40 x 40 about its bottom left corner; the status bar starts 'Scaled 4 objects by 2 about this line's'.", settle=0.6)
    hits = [blue_near(shot, origin, run.at(*m), 1) for m in big]
    r.check(all(hits), f"the square is twice the size ({hits})")
    run.status_check(r, shot, origin, MSG_SCALED, "the status bar reads the scale", 0.6)
    after_ok(run, r, "step_17_scale", "strip",
             undone="A click on the empty canvas, then Ctrl+Z: the square back to 20 x 20.", redone="Ctrl+Y: the square 40 x 40 again.",
             undo_check=lambda s, o: (not any(blue_near(s, o, run.at(*m), 1) for m in big[1:3]), "the 40 mm sides are gone"),
             redo_check=lambda s, o: (all(blue_near(s, o, run.at(*m), 1) for m in big), "the 40 mm square is back"))
    confirm_rows(run.results, 17)


def step_18(run: SketchRun) -> None:
    r = run.begin("18", "Move/Copy rough handling (see Expected)", STEP_TEXT[18])
    run.clear_to(run.base_undo)
    name, title = "move_dialog", "Move Object"
    rect_mm = (-47.5, -27.5, 20.0, 15.0)
    b, c, rad = (12.5, -12.5), (12.5, 15.0), 4.0
    draw_rect(run, (rect_mm[0], rect_mm[1]), (rect_mm[0] + rect_mm[2], rect_mm[1] + rect_mm[3]))
    draw_circle(run, b, rad)
    draw_circle(run, c, rad)
    geometry_view(run, r, "step_18_geometry", "A 20 x 15 rectangle at the lower left and two 8 mm circles right of the origin, B low and C high (C drawn last); nothing selected.", [], [(b, rad), (c, rad)])
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_move_dialog", "M did not open the Move/Copy dialog")
        return
    time.sleep(0.4)
    restore_window(run, r, "step 18, the Move/Copy dialog open")
    run.park()
    shot, origin = run.view(r, "step_18_dialog", "M with nothing selected: the Move/Copy dialog with Move Object 'Select', Move Type 'Free Move', Set Pivot, X Distance 0, Y Distance 0, Angle 0, Create Copy, OK and Cancel; no manipulator.")
    dialog_in_view(run, r, name, ("objects", "type", "dx", "dy", "angle"))
    selector_reads(run, r, shot, origin, name, "objects", "Select", title)
    rough_select(run, r, name, "objects", title, (b[0] + rad, b[1]), (c[0] + rad, c[1]),
                 "B and C clicked: Move Object '2 selected', both in the selection colour; the manipulator (two arrows and a ring) between them.",
                 "B clicked again: Move Object '1 selected', the manipulator on C.")
    for key, label in (("dx", "X Distance"), ("dy", "Y Distance"), ("angle", "Angle")):
        half_typed(run, r, name, key, label, title, (MSG_NOT_A_NAME.format(name="d"), MSG_NOT_A_NAME.format(name="d1")), "0", "the message line gone; the manipulator on C as before.")
    rough_undo_delete_esc(run, r, name, "objects", title, b, c, rad,
                          "A click on the empty canvas, then Ctrl+Z: C is gone, under the open dialog, the manipulator with it; Move Object 'Select'; the dialog still open; no crash dialog.",
                          "B clicked: Move Object '1 selected', the manipulator on B.",
                          "Del: B deleted, no manipulator; Move Object 'Select'; the dialog still open; no crash dialog.",
                          "Esc: the Move/Copy dialog gone; the rectangle alone; nothing moved.")
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_move_dialog_2", "M did not open the Move/Copy dialog again")
        return
    time.sleep(0.4)
    select_sides(run, rect_mm)
    if not pick_combo(run, r, name, "type", 1, "Translate", "step_18_type_translate", "The rectangle's four sides selected (Move Object '4 selected'); Move Type reads Translate; the two arrows on the rectangle."):
        return
    type_field(run, r, name, "dx", "10")
    time.sleep(0.4)
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the dialog")
        return
    run.park()
    mids = side_mids(*rect_mm)
    shot, origin = run.view(r, "step_18_moved", "OK: the rectangle moved 10 mm right; the status bar 'Moved 4 objects 10 mm along X and 0 mm along Y'.", settle=0.6)
    hits = [blue_near(shot, origin, run.at(m[0] + 10.0, m[1]), 1) for m in mids]
    r.check(all(hits), f"the rectangle moved 10 mm along X ({hits})")
    run.status_check(r, shot, origin, MSG_TRANSLATED, "the status bar reads the move", 0.7)
    after_ok(run, r, "step_18_move", "canvas",
             undone="Ctrl+Z: the rectangle back where it was.", redone="Ctrl+Y: moved 10 mm right again.",
             undo_check=lambda s, o: (all(blue_near(s, o, run.at(*m), 1) for m in mids), "the rectangle is back"),
             redo_check=lambda s, o: (all(blue_near(s, o, run.at(m[0] + 10.0, m[1]), 1) for m in mids), "moved again"))


# ---------------------------------------------------------------------------
# step 19: a Mirror of a line whose end lies on the mirror line's extension (fault 4)
# ---------------------------------------------------------------------------


def zoom_to_step0(run: SketchRun, r: Result) -> None:
    """Wheel notches at the canvas centre, in or out, until the probe's scale is within half a notch of step 0's.
    A new document opens at the camera the one before it had (the canvas frames a new document, and an empty one
    has nothing to frame), so step 0's fixed notches from the launch camera are not the same zoom after step 12's
    reopen: from that file's camera, about 5 px per mm, they gave about 55, and step 19's click on its construction
    line at (2.5, -12.5) mm lay below the screen, clamped by Windows to (820, 767) on the taskbar."""
    target = getattr(run, "step0_ppm", None) or 0.0
    centre = run.canvas_point(0.5, 0.5)
    start = run.px_per_mm()
    if target <= 0:  # step 0 did not measure its scale: its own notches
        for _ in range(ZOOM_NOTCHES):
            pyautogui.moveTo(*centre)
            pyautogui.scroll(120)
            time.sleep(0.12)
        time.sleep(0.8)
        r.note(f"zoomed in {ZOOM_NOTCHES} notches from {start:.2f} px per mm (no scale of step 0's to match): {run.px_per_mm():.2f} px per mm (probe)")
        return
    half_notch = math.log(ZOOM_FACTOR_PER_NOTCH) / 2
    notches = 0
    for _ in range(60):
        ppm = run.px_per_mm()
        if ppm > 0 and abs(math.log(ppm / target)) <= half_notch:
            break
        pyautogui.moveTo(*centre)
        pyautogui.scroll(120 if ppm < target else -120)
        notches += 1 if ppm < target else -1
        time.sleep(0.3)  # the probe writes every 100 ms
    time.sleep(0.5)
    r.note(f"zoomed from {start:.2f} to {run.px_per_mm():.2f} px per mm ({notches:+d} notches) to match step 0's {target:.2f} (probe)")


def new_sketch(run: SketchRun, r: Result, tag: str) -> bool:
    """Finish the open sketch, Ctrl+N, Create Sketch on XY, zoom in as step 0 does; the new empty sketch is the base."""
    if run.sketch() is not None and not finish_sketch(run, r):
        return False
    pyautogui.hotkey("ctrl", "n")
    time.sleep(1.0)
    if _find_dialog("Unsaved changes", timeout=1.0) is not None:
        run.view_screen(r, f"{run.prefix()}_{tag}_unsaved_prompt", "An unsaved-changes prompt after Ctrl+N (expected only when the document before had changes: after step 12's reopen it had none; after step 0 alone, its new sketch); the script answers Don't Save.")
        r.note("an unsaved-changes prompt appeared after Ctrl+N; answered Don't Save (a note: the session judges whether the document before had changes)")
        dont = run.control("unsaved_changes_dont_save", within="unsaved_changes")
        if dont is None:  # UI Automation found no Don't Save button
            press("esc")
            return False
        run.click_control(dont)
        time.sleep(1.0)
    create = run.button("sketch.create")
    if not create:
        run.fail(r, f"{tag}_no_create_sketch", "no Create Sketch button after Ctrl+N")
        return False
    run.click_rect(create)
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    if "XY" not in planes:
        run.fail(r, f"{tag}_no_planes", "the origin planes did not show for Create Sketch")
        return False
    run.click_at(planes["XY"])
    run.wait_sketch(True)
    time.sleep(0.8)
    run.base_undo = run.undo_count()
    zoom_to_step0(run, r)
    run.park()
    shot, origin = run.view(r, f"{run.prefix()}_{tag}", "A new document with a new Sketch1 open on XY, zoomed in as in step 0, empty; the strip above the timeline.", settle=0.6)
    label = run.label_text(shot, origin)
    r.check(text_matches(label, "Sketch1", 0.7), f"a sketch is open (status label OCR '{label}')")
    return True


def step_19(run: SketchRun) -> None:
    r = run.begin("19", "Finish Sketch, Ctrl+N, a new sketch; typed in the strip: L 2.5,-25 2.5,5 Esc, X on it; L 2.5,20 -22.5,-5 Esc; MI, the line, Mirror Line, the construction line, OK; S (in the strip), Esc, a click on the canvas, Ctrl+Z, Ctrl+Y; Finish Sketch, Ctrl+S, Ctrl+N, Ctrl+O, edit the sketch", STEP_TEXT[19])
    run.clear_to(None)  # Esc and a click on the canvas only: step 12's reopened document is left as it was (an undo there would make Ctrl+N ask to save)
    if not new_sketch(run, r, "new_sketch"):
        return
    axis = ((2.5, -25.0), (2.5, 5.0))
    shared, far_end = (2.5, 20.0), (-22.5, -5.0)  # the line's start on the axis's extension, 15 mm past its top end
    image_end = (2 * 2.5 - far_end[0], far_end[1])
    if not run.click_strip(r):
        return
    for text in ("l", "2.5,-25", "2.5,5"):
        enter_line(text)
    press("esc")  # Esc in the strip ends the Line tool (the strip keeps the keyboard)
    time.sleep(0.4)
    make_construction(run, (2.5, -12.5))  # a click on the line (the canvas takes the keyboard), X, Esc
    if not run.click_strip(r):
        return
    for text in ("l", "2.5,20", "-22.5,-5"):
        enter_line(text)
    press("esc")
    time.sleep(0.4)
    run.park()
    shot, origin = run.view(r, "step_19_geometry", "Typed in the strip: a dashed vertical construction line from (2.5, -25) to (2.5, 5) and a solid line from (2.5, 20), on the dashed line's extension 15 mm past its top end, down to the left to (-22.5, -5); a hollow free-end ring at each end of the solid line.", settle=0.6)
    line_cov = coverage(shot, origin, run.at(*shared), run.at(*far_end))
    r.check(line_cov >= 0.85, f"the line is drawn from (2.5, 20) to (-22.5, -5) ({line_cov:.2f})")
    axis_cov = coverage(shot, origin, run.at(*axis[0]), run.at(*axis[1]))
    r.check(axis_cov >= 0.4, f"the construction line is drawn, dashed ({axis_cov:.2f})")
    gap = coverage(shot, origin, run.at(2.5, 8.0), run.at(2.5, 17.0))
    r.check(gap <= 0.2, f"nothing between the dashed line's top end and the line's start ({gap:.2f}): the start lies on the extension, not on the line")
    dof_before, text_before = run.dof(shot, origin)
    r.note(f"the DOF label before the Mirror '{text_before}'")
    original = lines_between(run, run.at(*shared), run.at(*far_end), 6.0)
    if not strip_command(run, r, "mi", "step_19_mi_typed", "'mi' typed in the strip's field (the alias of Mirror), before Enter; no search box.", click_first=True):
        return
    name = "mirror_dialog"
    if run.wait_dialog(name) is None:
        run.fail(r, "no_mirror_dialog", "MI typed in the strip did not open the Mirror dialog")
        return
    time.sleep(0.4)
    run.click_mm(-10.0, 7.5)  # the solid line's middle: Objects
    time.sleep(0.3)
    if not click_widget(run, r, name, "line"):
        return
    run.click_mm(2.5, -12.5)  # the construction line: Mirror Line
    time.sleep(0.5)
    run.park()
    shot, origin = run.view(r, "step_19_dialog", "The Mirror dialog: Objects '1 selected' (the solid line, in the selection colour) and Mirror Line '1 selected' (the dashed line); a preview of the copy from (2.5, 20) down to the right to (27.5, -5).")
    selector_reads(run, r, shot, origin, name, "objects", "1 selected", "Objects")
    selector_reads(run, r, shot, origin, name, "line", "1 selected", "Mirror Line")
    if not ok_dialog(run, r, name):
        run.fail(r, "ok_did_not_close", "OK did not close the Mirror dialog")
        return
    run.park()
    shot, origin = run.view(r, "step_19_mirrored", "OK: the copy drawn from (2.5, 20) down to the right to (27.5, -5), the original's mirror image about the dashed line; symmetry badges by the pair; at the shared start (2.5, 20) no joint badge and a hollow free-end ring (U58 widened); the DOF label as before the Mirror; the status bar reads 'Mirrored this line about the mirror line', no 'cannot be solved'.", settle=0.6)
    copy_cov = coverage(shot, origin, run.at(*shared), run.at(*image_end))
    r.check(copy_cov >= 0.85, f"the copy is drawn at the mirror image ({copy_cov:.2f})")
    p = run.at(*shared)
    ring = blue_near(shot, origin, (p[0], p[1] - RING_PX), 1)
    r.check(ring, f"a free-end ring is drawn at the shared start (sketch blue {RING_PX} px above it: {ring}; U58)")
    dof_after, text_after = run.dof(shot, origin)
    r.check(dof_after is not None and dof_after == dof_before, f"the copy adds no freedom ('{text_before}' then '{text_after}')")
    run.status_check(r, shot, origin, MSG_MIRRORED_ONE.format(what="line"), "the status bar reads the mirror", 0.6)
    status = run.ocr_status(shot, origin)
    r.check(not text_matches(status, MSG_CANNOT_SOLVE, 0.8), f"no 'cannot be solved' in the status bar ('{status[:90]}')")
    copy_id = next((eid for eid in run.entity_ids("line") if eid != original and lines_between(run, run.at(*shared), run.at(*image_end), 6.0) == eid), None)
    joints = [cid for cid, refs in run.constraints().items() if original and copy_id and f"{original}.start" in refs and f"{copy_id}.start" in refs]
    r.note(f"the original {original}, its copy {copy_id}; constraints naming both starts (probe, a note; U58 expects none): {joints}")

    def solved(s, o, want_copy: bool) -> tuple[bool, str]:
        cov = coverage(s, o, run.at(*shared), run.at(*image_end))
        dof, text = run.dof(s, o)
        status_now = run.ocr_status(s, o)
        drawn_ok = cov >= 0.85 if want_copy else cov <= 0.15
        want_dof = dof_after if want_copy else dof_before
        ok = drawn_ok and dof is not None and dof == want_dof and not text_matches(status_now, MSG_CANNOT_SOLVE, 0.8)
        return ok, f"the copy {'drawn' if want_copy else 'gone'} ({cov:.2f}), the DOF label '{text}' ({want_dof} expected), no 'cannot be solved' (status bar '{status_now[:80]}')"

    after_ok(run, r, "step_19_mirror", "strip",
             undone="A click on the empty canvas, then Ctrl+Z: the copy gone, the original and the dashed line stay; the DOF label as before the Mirror; no 'cannot be solved' message (fault 4: the sketch solves after the undo).",
             redone="Ctrl+Y: the copy back as the original's mirror image, the shared start a hollow free end; the DOF label as after the Mirror; no 'cannot be solved' message (fault 4: the sketch solves after the redo).",
             undo_check=lambda s, o: solved(s, o, False), redo_check=lambda s, o: solved(s, o, True))
    shapes = shapes_in_mm(run)
    if not finish_sketch(run, r):
        return
    target = save_path("p2c5", "mirror", parent=run.app.data_dir)
    if not save_as(run, r, target, "file"):
        return
    if not new_then_open(run, r, target, "file"):
        return
    shot, origin = run.view(r, "step_19_reopened", "Saved, Ctrl+N, reopened and edited: the dashed line, the original and its copy drawn where they were (the dashed line's lower end may lie past the canvas's bottom edge, under the navigation bar, at the file's own camera: only the part on the visible canvas is looked for), the copy still the mirror image, the shared start a hollow free-end ring; the DOF label as after the Mirror; no 'cannot be solved' message (fault 4: the sketch solves after reload).", settle=0.8)
    drawn = shapes_drawn(run, shot, origin, shapes)
    poor = {eid: round(v, 2) for eid, v in drawn.items() if v < 0.8}
    r.check(bool(drawn) and not poor, f"every entity is drawn where it was ({len(drawn)} looked for at their saved places in mm, on the visible canvas only, the dashed line within 3 px; under 0.8 drawn: {poor})")
    dof_reload, text_reload = run.dof(shot, origin)
    r.check(dof_reload is not None and dof_reload == dof_after, f"the DOF label after the reload as after the Mirror ('{text_after}' then '{text_reload}')")
    status = run.ocr_status(shot, origin)
    r.check(not text_matches(status, MSG_CANNOT_SOLVE, 0.8), f"no 'cannot be solved' in the status bar after the reload ('{status[:90]}')")
    p = run.at(*shared)
    ring = blue_near(shot, origin, (p[0], p[1] - RING_PX), 1)
    r.check(ring, f"after the reload the shared start keeps its free-end ring (sketch blue {RING_PX} px above it: {ring}; at {p} on screen, the file's own zoom; U58)")
    confirm_rows(run.results, 19)


ALL_STEPS = {0: step_0, 1: step_1, 2: step_2, 3: step_3, 4: step_4, 5: step_5, 6: step_6, 7: step_7, 8: step_8, 9: step_9, 10: step_10, 11: step_11, 12: step_12,
             13: step_13, 14: step_14, 15: step_15, 16: step_16, 17: step_17, 18: step_18, 19: step_19}


# ---------------------------------------------------------------------------
# after every step: crashes, the app alive, the window on the screen
# ---------------------------------------------------------------------------


class CrashWatch:
    """The crash report folders as they were at the start: the launched app's (JJCAD_DATA_DIR, set by driver.App) and
    Dwayne's own app's (%LOCALAPPDATA%\\JJCAD\\crashes); ``new`` gives the files that appeared since the last call."""

    def __init__(self, app: App, user_snapshot: set[str]) -> None:
        self.dirs = [Path(app.data_dir) / "crashes", USER_CRASHES]
        self.seen = {self.dirs[0]: self._files(self.dirs[0]), self.dirs[1]: set(user_snapshot)}

    @staticmethod
    def _files(d: Path) -> set[str]:
        return {p.name for p in d.glob("crash-*.txt")} if d.is_dir() else set()

    def new(self) -> list[Path]:
        out = []
        for d in self.dirs:
            now = self._files(d)
            out += [d / n for n in sorted(now - self.seen[d])]
            self.seen[d] |= now
        return out


def close_crash_dialogs() -> None:
    for _ in range(8):  # each painted frame may raise again (session 7b's F1)
        box = _find_dialog("JJ CAD crashed", timeout=0.5)
        if box is None:
            return
        try:
            box.activate()
        except Exception:  # noqa: BLE001
            pass
        press("enter")
        time.sleep(0.4)


def after_step(run: SketchRun, r: StepResult, watch: CrashWatch) -> bool:
    """No new crash report and no crash dialog; the app still running (False: it is not)."""
    r.end_views()
    fresh = watch.new()
    box = _find_dialog("JJ CAD crashed", timeout=0.3)
    if fresh or box is not None:
        run.view_screen(r, f"step_{int(r.step):02d}_crash", "(no expected view: a crash report appeared during this step or the crash dialog is open; the whole screen as it stands)")
        for path in fresh:
            kept = OUT_DIR / path.name
            try:
                shutil.copy2(path, kept)
                tail = " | ".join(t.strip() for t in path.read_text(encoding="utf-8", errors="replace").splitlines()[-4:])
            except OSError as exc:
                tail = f"(could not be read: {exc})"
            r.check(False, f"a new crash report appeared during this step: {path} (copied beside the report as {kept.name}): {tail}")
        if box is not None:
            r.check(False, "the crash dialog 'JJ CAD crashed' is open")
            close_crash_dialogs()
        r.end_views()
    else:
        r.check(True, f"no new crash report in {watch.dirs[0]} or {watch.dirs[1]}, no crash dialog")
    alive = run.app.proc.poll() is None
    r.check(alive, "the app is still running" if alive else f"the app is no longer running (exit code {run.app.proc.returncode})")
    return alive


def fit_check_view(run: SketchRun, r: StepResult) -> None:
    """After a step: the window must still fit the screen (CLAUDE.md: never assume a larger screen)."""
    fits, rect, status = window_fits(run)
    if fits:
        return
    r.end_views()
    sw, sh = pyautogui.size()
    run.view_screen(r, f"step_{int(r.step):02d}_window_off_screen", "The whole window on the screen, its status bar above the taskbar (the 1366 x 768 rule); the whole screen.")
    r.check(False, f"the window grew past the {sw} x {sh} screen during this step (frame {rect}, status bar {status})")
    restore_window(run, r, f"after step {r.step}")
    r.end_views()


# ---------------------------------------------------------------------------
# the report: REPORT.md and views.json; --finalize
# ---------------------------------------------------------------------------


def results_data(results: list[Result], notes: list[str], out_dir: Path = OUT_DIR, title: str = TITLE, step_titles: dict | None = None) -> dict:
    """The run's steps and views for views.json; ``out_dir``, ``title`` and ``step_titles`` are p2c5's unless another
    chunk's script (p2c6, chunk 6 item X18) shares this report."""
    steps: list[dict] = []
    views: list[dict] = []
    for r in results:
        if isinstance(r, StepResult):
            steps.append({"step": r.step, "action": r.action, "expected": r.expected, "first_pass": r.first_pass, "lines": list(r.lines), "views": [v.file for v in r.views], "confirm": []})
            views += [v.to_dict() for v in r.views]
        else:  # a Confirm row: NEEDS-HUMAN by design
            row = {"code": r.step.replace("Confirm ", ""), "after": r.action, "text": r.expected, "verdict": "NEEDS-HUMAN"}
            if steps:
                steps[-1]["confirm"].append(row)
    goldens = list(VIEWS.get(out_dir.name, {}).values())  # every view against its hands-on golden (T3)
    not_compared = dict(NOT_COMPARED.get(out_dir.name, {}))  # the views no golden can hold, listed with their reasons
    titles = {str(k): v for k, v in (STEP_TITLES if step_titles is None else step_titles).items()}
    return {"title": title, "run_at": time.strftime("%Y-%m-%d %H:%M"), "notes": list(notes), "steps": steps, "views": views, "goldens": goldens, "not_compared": not_compared, "step_titles": titles}


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\r", "").replace("\n", "<br>")


def norm_seen(seen: dict) -> dict:
    return {(k if k.endswith(".png") else k + ".png"): v for k, v in seen.items()}


def seen_problems(data: dict, seen: dict) -> list[str]:
    """What stops a finalize: an unknown screenshot, a verdict that is not PASS or FAIL, an empty reading, or a
    disagreement with the script's first pass that 'why' does not explain."""
    files = {v["file"]: v for v in data["views"]}
    problems = []
    for name, entry in seen.items():
        if name not in files:
            problems.append(f"{name}: no such screenshot in views.json")
            continue
        if not isinstance(entry, dict):
            problems.append(f"{name}: the entry must be an object with seen, verdict and why")
            continue
        if entry.get("verdict") not in ("PASS", "FAIL"):
            problems.append(f"{name}: the verdict must be PASS or FAIL (got {entry.get('verdict')!r})")
        if not str(entry.get("seen", "")).strip():
            problems.append(f"{name}: 'seen' is empty: write what the screenshot shows")
        first = files[name]["first_pass"]
        if first in ("PASS", "FAIL") and entry.get("verdict") in ("PASS", "FAIL") and entry["verdict"] != first and not str(entry.get("why", "")).strip():
            problems.append(f"{name}: the session says {entry['verdict']}, the script's first pass {first}: 'why' must explain the disagreement")
    return problems


def view_verdict(view: dict, entry: dict | None) -> str:
    """A view the session did not read is PASS when it matches its hands-on golden and its checks passed (the
    comparison is its first pass, chunk 6 item T3), else NOT READ."""
    if entry is None:
        return "PASS" if view.get("golden") == "PASS" and view["first_pass"] == "PASS" else "NOT READ"
    first = view["first_pass"]
    if entry.get("verdict") == "FAIL" or (first in ("PASS", "FAIL") and entry.get("verdict") != first):
        return "FAIL"
    return "PASS"


def step_verdict(step: dict, verdicts: dict[str, str]) -> str:
    own = [verdicts.get(f) for f in step["views"]]
    if "FAIL" in own or any(line.startswith("FAIL: ") for line in step["lines"]):
        return "FAIL"
    if not step["views"]:
        return "FAIL"  # no screenshot was taken: nothing to judge
    if "NOT READ" in own:
        return "NOT READ"
    if any(line.startswith("needs a human: ") for line in step["lines"]):
        return "NEEDS-HUMAN"
    return "PASS"


def render(data: dict, seen: dict | None) -> str:
    final = seen is not None
    views = {v["file"]: v for v in data["views"]}
    verdicts = {f: view_verdict(v, (seen or {}).get(f)) for f, v in views.items()} if final else {}
    lines = [f"# {data['title']} hands-on check (decision 47)", ""]
    lines.append(f"Run on {data['run_at']} with real mouse and keyboard input (pyautogui). Every check has a screenshot and the expected view beside it; the script's pixel and OCR verdicts are a first pass only. "
                 + ("The session's readings are filled in (finalized on " + time.strftime("%Y-%m-%d %H:%M") + ")." if final else "The last two columns are written by the session that reads the screenshots (`--finalize <seen.json>`)."))
    lines.append("")
    for note in data["notes"]:
        lines.append(f"- {_cell(note)}")
    lines += ["", "A view's verdict is FAIL when the session says FAIL, or when the session's verdict disagrees with the script's first pass (the disagreement explained in the session's column). A step is FAIL if any of its views is, or any of its own script lines is; the Confirm rows stay NEEDS-HUMAN.", ""]
    step_counts: dict[str, int] = {}
    confirm_count = 0
    for step in data["steps"]:
        number = int(step["step"]) if str(step["step"]).isdigit() else None
        titles = data.get("step_titles")  # a views.json written before X18 has none: p2c5's own
        heading = titles.get(str(step["step"]), "") if titles is not None else (STEP_TITLES.get(number, "") if number is not None else "")
        verdict = step_verdict(step, verdicts) if final else TO_BE_READ
        step_counts[verdict] = step_counts.get(verdict, 0) + 1
        lines += [f"## Step {step['step']}: {heading}", "", f"**Action.** {_cell(step['action'])}", "", f"**Expected.** {_cell(step['expected'])}", "",
                  f"**Verdict:** {verdict} (the script's first pass: {step['first_pass']})", ""]
        if step["lines"]:
            lines.append("The script's lines for the step (not tied to a screenshot):")
            lines += [f"- {_cell(t)}" for t in step["lines"]]
            lines.append("")
        lines += ["| Screenshot | Expected view | Script's first pass | Seen by the session | Verdict |", "|---|---|---|---|---|"]
        for name in step["views"]:
            v = views[name]
            entry = (seen or {}).get(name)
            first = f"**{v['first_pass']}**" + ("<br>" + "<br>".join(_cell(o) for o in v["observed"]) if v["observed"] else "")
            if not final:
                said, judged = TO_BE_READ, TO_BE_READ
            elif entry is None:  # the row says what view_verdict gave the Totals (T3's first review, finding 6)
                if verdicts[name] == "PASS":
                    said, judged = "(no reading: it matches its hands-on golden and its checks passed)", "**PASS**"
                else:
                    said, judged = "(no reading)", f"**{verdicts[name]}**"
            else:
                said = _cell(entry.get("seen", ""))
                if str(entry.get("why", "")).strip():
                    said += "<br>Why: " + _cell(entry["why"])
                judged = f"**{verdicts[name]}**"
            lines.append(f"| [{name}]({name}) | {_cell(v['expected'])} | {first} | {said} | {judged} |")
        lines.append("")
        if step["confirm"]:
            lines += ["| Confirm row | Expectation | Verdict |", "|---|---|---|"]
            for row in step["confirm"]:
                confirm_count += 1
                lines.append(f"| {row['code']} ({row['after']}) | {_cell(row['text'])} | **NEEDS-HUMAN**: {CONFIRM_TEXT} |")
            lines.append("")
    lines.append("## Totals")
    lines.append("")
    if final:
        view_counts = {k: sum(1 for x in verdicts.values() if x == k) for k in ("PASS", "FAIL", "NOT READ")}
        disagreements = [f for f, v in views.items() if f in (seen or {}) and v["first_pass"] in ("PASS", "FAIL") and seen[f].get("verdict") != v["first_pass"]]
        lines.append(f"Steps: {step_counts.get('PASS', 0)} PASS, {step_counts.get('FAIL', 0)} FAIL, {step_counts.get('NOT READ', 0)} NOT READ, {step_counts.get('NEEDS-HUMAN', 0)} NEEDS-HUMAN; Confirm rows: {confirm_count} NEEDS-HUMAN.")
        lines.append(f"Screenshots: {len(views)}: {view_counts['PASS']} PASS, {view_counts['FAIL']} FAIL, {view_counts['NOT READ']} not read; {len(disagreements)} where the session disagreed with the script's first pass" + (f" ({', '.join(disagreements)})" if disagreements else "") + ".")
        unread = [f for f, x in verdicts.items() if x == "NOT READ"]
        lines += ["", "## Screenshots with no reading", ""]
        lines += [f"- [{f}]({f})" for f in unread] or ["- none"]
    else:
        first_counts = {k: sum(1 for s in data["steps"] if s["first_pass"] == k) for k in ("PASS", "FAIL", "NEEDS-HUMAN")}
        lines.append(f"The script's first pass: {first_counts['PASS']} PASS, {first_counts['FAIL']} FAIL, {first_counts['NEEDS-HUMAN']} NEEDS-HUMAN steps; Confirm rows: {confirm_count} NEEDS-HUMAN. {len(views)} screenshots {TO_BE_READ}.")
    lines += ["", *report.views_section(data.get("goldens", []), not_compared=data.get("not_compared", {}))]  # only the FAIL and NEW-VIEW images (D4)
    return "\n".join(lines) + "\n"


def write_views_report(results: list[Result], notes: list[str], out_dir: Path, title: str = TITLE, step_titles: dict | None = None) -> Path:
    return write_data_report(results_data(results, notes, out_dir, title, step_titles), out_dir)


def write_data_report(data: dict, out_dir: Path) -> Path:
    """views.json, REPORT.md (its readings to be written) and summary.json from the run's data."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "views.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    path = out_dir / "REPORT.md"
    path.write_text(render(data, None), encoding="utf-8")
    report.write_summary(out_dir, out_dir.name, [s["first_pass"] for s in data["steps"]], data["goldens"], stopped_by(data["notes"]))
    return path


def finalize(seen_path: Path, out_dir: Path = OUT_DIR) -> int:
    """``--finalize <seen.json>``: no app launched; REPORT.md rewritten with the session's readings, or refused."""
    views_path = out_dir / "views.json"
    if not views_path.is_file():
        print(f"no {views_path}: run the check first")
        return 1
    data = json.loads(views_path.read_text(encoding="utf-8"))
    try:
        raw = json.loads(Path(seen_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"{seen_path} could not be read as JSON: {exc}")
        return 1
    if not isinstance(raw, dict):
        print(f"{seen_path} must hold one object: {{\"<screenshot file name>\": {{\"seen\": ..., \"verdict\": \"PASS\" or \"FAIL\", \"why\": ...}}}}")
        return 1
    seen = norm_seen(raw)
    problems = seen_problems(data, seen)
    if problems:
        print(f"finalize refused: {len(problems)} problem(s) in {seen_path}; REPORT.md is unchanged")
        for p in problems:
            print(f"  {p}")
        return 1
    path = out_dir / "REPORT.md"
    path.write_text(render(data, seen), encoding="utf-8")
    verdicts = {v["file"]: view_verdict(v, seen.get(v["file"])) for v in data["views"]}
    unread = [f for f, x in verdicts.items() if x == "NOT READ"]
    print(f"report: {path}")
    for step in data["steps"]:
        print(f"step {step['step']}: {step_verdict(step, verdicts)}")
    print(f"{len(unread)} screenshot(s) with no reading" + (": " + ", ".join(unread) if unread else ""))
    return 0


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 chunk 5 hands-on check (decision 47: a view per check, read by the session)")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: all, in the order of ORDER; step 0 always runs first)")
    parser.add_argument("--finalize", default="", metavar="SEEN_JSON", help="no app: rewrite handson_out/p2c5/REPORT.md from views.json and the session's readings")
    args = parser.parse_args(argv)
    if args.finalize:
        return finalize(Path(args.finalize))
    chosen = {int(s) for s in args.steps.split(",") if s.strip()} or set(ALL_STEPS)
    wanted = [n for n in ORDER if n in chosen or n == 0]
    fresh_out_dir(OUT_DIR)  # the report folder and this chunk's earlier hands-on candidates cleared
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    notes.append("Confirm rows are NEEDS-HUMAN by design: " + CONFIRM_TEXT + ".")
    notes.append("The app is launched without --sample and with the command line strip shown (preferences.json in its data folder: show_command_line true), as Dwayne has it; at launch the canvas holds the keyboard (decision 53).")
    notes.append("Step 0 opens the sketch and zooms in; each later step takes its own geometry back with Ctrl+Z at its start, after a click on the empty canvas (the strip keeps Ctrl+Z for its own text, KB B3); step 12 saves what step 11 left and reopens it; step 19 opens a new document of its own.")
    notes.append(f"Steps run in this order: {', '.join(str(n) for n in wanted)} (each rough-handling pass after its tool's step).")
    notes.append("Verdict rules (STATUS.md, the p2c4 rules): a modify dialog that must be scrolled in the Command panel is a FAIL of its step; any use of View > Reset layout is a FAIL of that step; the window must stay on the screen. After every step: no new crash report and the app still running.")
    user_snapshot = {p.name for p in USER_CRASHES.glob("crash-*.txt")} if USER_CRASHES.is_dir() else set()
    try:
        app = App([], "plain", preferences=PREFERENCES)
        watch = CrashWatch(app, user_snapshot)
        try:
            app.wait_ready()
            start_input(app, notes)  # the input guard on (KB B10)
            run = SketchRun(app, results)
            run.base_undo = None
            for number in wanted:
                try:
                    ALL_STEPS[number](run)
                except pyautogui.FailSafeException:
                    raise
                except Exception as exc:  # noqa: BLE001 - one broken step must not stop the report
                    r = run.current if run.current is not None and run.current.step == str(number) else run.begin(str(number), "", STEP_TEXT[number])
                    if isinstance(r, StepResult):
                        r.end_views()
                    r.check(False, f"the step could not be completed by the script: {exc!r}")
                    r.note("traceback: " + " | ".join(t.strip() for t in traceback.format_exc().splitlines()[-6:]))
                    try:
                        run.view_screen(r, f"step_{number:02d}_exception", "(no expected view: the script raised here; the whole screen as it stands)")
                    except Exception:  # noqa: BLE001
                        pass
                    data = run.app.read()
                    if data.get("marking_menu") or data.get("command_search") or data.get("popup_menu"):
                        pyautogui.press("esc")
                step_result = next((x for x in reversed(results) if isinstance(x, StepResult) and x.step == str(number)), None)
                if step_result is not None:
                    step_result.end_views()
                    fit_check_view(run, step_result)
                    if not after_step(run, step_result, watch):
                        notes.append(f"The app stopped running during step {number}; the run stopped there.")
                        break
            notes.extend(run.notes)
            late = watch.new()
            if late:
                notes.append(f"Crash reports that appeared after the last step's check: {[str(p) for p in late]}.")
        finally:
            app.close()
            unguard_input()
    except OutsideApp as exc:
        notes.append(f"STOPPED by the input guard: {exc}.")
    except pyautogui.FailSafeException:
        notes.append("ABORTED by the mouse fail-safe (top-left corner).")
    report = write_views_report(results, notes, OUT_DIR)
    print(f"report: {report}")
    for r in results:
        if isinstance(r, StepResult):
            print(f"step {r.step}: first pass {r.first_pass}, {len(r.views)} screenshots")
    return 0


_ = (Image, is_amber_line, dashed_coverage, region_diff, ocr_best)  # kept importable for the later steps


if __name__ == "__main__":
    sys.exit(main())
