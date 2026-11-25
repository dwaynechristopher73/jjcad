"""Phase 2 chunk 6b hands-on steps (decisions 181 and 186): each UI item of the chunk writes its steps here as it is built
and runs them by real input at its end with ``--steps``, every view read; the chunk's close-out session runs the whole
script and merges (decision 182). Real mouse and keyboard under the input guard, the text of Qt controls read through UI
Automation; the probe (``JJCAD_HANDSON_RECTS``) only says where things are.

Every check has a view (decision 47): a screenshot with the expected view written beside it, the script's verdicts its
first pass only. A Claude Code session reads every view, writes what it sees and PASS or FAIL into a ``seen.json``, and
``--finalize`` writes the final report from it.

Step 1 is item N7 (backlog row P36, reference 10.5): a user parameter's own unit in Change Parameters. Step 2 is item F2
(decision 201): a bare number typed in a row's Expression takes the row's own unit. Step 3 is item N4 (P37): a refused
Move/Copy is no longer previewed. Step 4 is item N5 (P38): a tool's prompt goes when the tool ends. Step 5 is item F3
(decision 203): a parameter a feature reads cannot be deleted or renamed, the row and the body as they were; it runs on the
sample, the app opened a second time with ``--sample``, as no tool draws a Box. Step 6 is item N9 (S166): a copy a long
Translate takes along stays on its own side. Step 7 is item N10 (decisions 136, 145): the canvas and the part stay where
they were through a sketch, on the sample as step 5 is. Steps 8 and 9 are item N11 (decisions 60, 92, 93): a refusal no timer
clears, gone once its field holds a valid value; a lone pattern copy's drag refused. Step 10 is item F4 (decision 205): Enter on a
refused value keeps the tool and its dialog, in each of the five. Step 11 is item F5 (decision 205): an undo takes a selected
sketch away and its label with it, the one such step a user can make while no tool draws a body. Step 12 is item F6 (decision
207): a dimension placed, the Dimension tool says its first prompt again. Step 13 is item N12 (chunk 4's findings (b) and (c)): the
right column goes back when Change Parameters closes, and a closed spline through four points is smooth all the way round. Step 16 is
item F7 (decision 208): the selection in Fusion's words, and the S list's shortcut whole beside its scroll bar. Step 17 is item F8
(decision 208): Enter with nothing picked ends Move/Copy. Step 18 is item F9 (decision 217 rule 1): a sketch on an opened STEP
model's face keeps the model, through Finish Sketch and Ctrl+Z. Step 19 is items F12 and N24 (decision 249): a new design and an
empty design's Home show the default home view, the view the app launches with, the same each time. Step 20 is item N16 (decision
210, Confirm row U98): Line's press-drag from inside a line draws a line perpendicular to it, from an arc a line tangent to it. Step
21 is item N17 (backlog P3, Confirm row U99): Toggle Curvature Display opens Setup Curvature Display, the comb's Density and Scale.
Step 22 is item N18 (decision 211): 2-Tangent and 3-Tangent Circle refuse an arc or a circle in plain words naming it. Step 23 is
item N19 (backlog P5): an arc's middle is a midpoint snap Shift forces, and the Midpoint tool takes a point and an arc. Step 24 is
item N20 (backlog P14, Confirm row U101): Grid Settings from the navigation bar's Grids and Snaps menu, Adaptive or Fixed. Step 25 is item
N21 (backlog P22 and P30, decision 212): a Mirror's Symmetry badges on the mirror line inside its length, a tangent circle's badges where it touches.
Step 26 is item N22 (backlog P26, decisions 44 and 263, Confirm row U102): Fusion's toolbar panels, the Sketch row of default icons whole in the
window and every tool in the drop-down its panel's name opens. Step 27 is item N23 (backlog P27, Confirm row U73): Symmetric on a V joined at its apex
on the line of symmetry is accepted and mirrors the open ends. Step 28 is item N25 (backlog P29, decisions 73 and 127, Confirm row U103): the pattern
dialogs' Suppress setting, its check boxes off the canvas when unticked. Step 29 is item N26 (backlog P33 and A1, decision 270): Change Active Units'
five unit types and Set as Default, and Preferences from the profile button at the app bar's right end, its page Default Units > Design. Step 30 is item
N27 (backlog P34, decision 177, Confirm row U105): Create Sketch's plane picked by a click on its row in the Browser. Step 31 is item N28 (backlog P24,
Confirm row U106): Extend that joins a collinear line makes one line of the two, and an arc extended until it closes becomes a circle. Step 32 is item
N29 (backlog P25, decision 213, Confirm row U107): Offset round the outside of a corner between a spline and a line meets at a sharp corner.

Run with ``python tools/handson_check.py --chunk p2c6b`` (``--steps 1`` re-runs some steps, keeping the other steps' views
and verdicts from the last run's ``views.json``; the idle-input wait first, decision 215), then ``python tools/handson_check.py --chunk p2c6b
--finalize <seen.json>`` (no app). The report goes to ``handson_out/p2c6b/REPORT.md``, each view checked against its
hands-on golden.
"""

from __future__ import annotations

import argparse
import ctypes
import math
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import pyautogui

from handson import p2c5
from handson.driver import (
    ACCENT,
    REPO,
    App,
    OUT_ROOT,
    OutsideApp,
    Result,
    crop,
    fraction_near,
    fresh_out_dir,
    open_panel_menu,
    start_input,
    text_matches,
    unguard_input,
)
from handson.p2c1 import _find_dialog
from handson.p2c4 import body_point, choose_from_list, press, typed
from handson.p2c5 import type_field, widget_rect
from handson.p2c6 import (
    DATA,
    GateRun,
    add_parameter,
    canvas_count,
    change_units,
    choose_unit as choose_unit_type,
    clear_steps,
    close_parameters,
    create_sketch_on_xy,
    dimension_at,
    draw_line,
    earlier_run,
    frame,
    insert_file,
    is_fix_green,
    is_preview_blue,
    merged,
    near,
    new_document,
    open_parameters,
    open_units,
    press_drag_arc,
    row_texts,
    sketch_on_xy,
    units_are,
)

OUT_DIR = OUT_ROOT / "p2c6b"
INCH_BOX = REPO / "tests" / "data" / "inch_box.step"  # 1 x 2 x 0.5 inch, a corner on the origin
TITLE = "Phase 2 chunk 6b (p2c6b, the Phase 2 close's items)"
STEPS = [
    (
        1,
        "N7: in an inch design Change Parameters, Add, w, Tab, 25, Enter: the row reads Unit in, Expression 25 in, Value 25; its Unit list, cm: Unit cm, the expression still 25 in and the Value still 25, the design's inches (F16, decision 278); a row t, its Unit list, Text: "
        "Expression '3 in', Value 3 in; Hello there typed in its Expression: 'Hello there', Value Hello there; a row n, its Unit list, No unit: Unit No unit whole in its column, Expression 3, Value 3; "
        "Add, s, the new row's Unit list, Text, then Hi: Autodesk's order, Unit Text, Expression 'Hi', Value Hi.",
    ),
    (
        2,
        "F2: in an inch design a row w in cm, 25 typed in its Expression: the table writes the unit, Expression 25 cm, Value 9.8425, the design's inches (F16); 2 * 3 typed there stays as typed, its numbers in the document's unit, Value 6; "
        "a row a, 45, its Unit list, deg: Expression 45 deg, Value 45; Add, c, the new row's Unit list, cm, then 4: Expression 4 cm, Value 1.5748.",
    ),
    (
        3,
        "N4: Ctrl+N, a sketch: L (-45, 40) to (-25, 40), a vertical 40 from the origin to its left end; M, the line, Translate, Y Distance 10: the preview 10 mm up; OK: refused, no preview left, the line and the manipulator where the document holds them, "
        "the dialog keeping Y Distance 10; the X arrow dragged 40 px: the preview and the manipulator follow from the held place, Y Distance back to 0; Esc.",
    ),
    (
        4,
        "N5: Ctrl+N, a sketch, a line; D: the status bar reads the Dimension tool's prompt; Esc: the prompt gone, the Command panel reading No active command.",
    ),
    (
        5,
        "F3: the sample; Change Parameters; L's row, Delete: the message reads L cannot be deleted: it is used by Box1, the row and the body stay; M typed in L's Name: "
        "the message reads L cannot be renamed to M: Box1 reads it by that name, the row still L, the body still there.",
    ),
    (
        6,
        "N9: Ctrl+N, a sketch; two joined lines, the first horizontal; the first picked, O, the cursor above it, 3, OK: a chain 3 mm above; M, the second line, Translate, Y 30, OK: "
        "the status bar reads Moved this line 0 mm along X and 30 mm along Y; the first line rode up with it, its copy still 3 mm above it.",
    ),
    (
        7,
        "N10: the sample; Create Sketch on XY, Finish Sketch: the toolbar row and the canvas keep their height at launch, in the sketch and after it, the part back where it stood, in the same proportions.",
    ),
    (
        8,
        "N11: Ctrl+N, a sketch, a line, D, the line, a place: the value box; -5, Enter: the status bar reads A distance must be greater than zero, the box open; 8 s on it still reads so; 12 typed: the words gone, the box open; Enter. "
        "Change Parameters, nothing typed in d1's Expression: the message under the table and the status bar read nothing is not a parameter or dimension name, the cell back at 12; 8 s on they still do; 45 typed there: both gone.",
    ),
    (
        9,
        "N11: Ctrl+N, a sketch, a circle, Rectangular Pattern of two, 50 apart; the copy's centre dragged: it stays, the status bar reads this circle is a pattern copy, driven by its seed: drag the seed to change every copy; "
        "its rim dragged: the same; the seed's centre dragged: the seed and the copy go together.",
    ),
    (
        10,
        "F4: Ctrl+N, a sketch, a line; Mirror, the line, Enter on the canvas: refused, Pick the mirror line on the dialog's line and the status bar, the dialog open; Esc. "
        "Scale, the line, its end as the Point, d in Scale Factor, Enter; Rectangular Pattern, the line, d in Distance 1, Enter; Offset, the line, d in Offset position, Enter: each refused, d is not a parameter or dimension name, the dialog open, the d still in its field, nothing made; Esc. "
        "Circular Pattern, the line, the origin as Center Point, d in Quantity, Enter: refused, Quantity must be a whole number; Esc.",
    ),
    (
        11,
        "F5: Ctrl+N; Create Sketch on XY, Finish Sketch; Sketch1's row in the Browser clicked: the status bar's selection label reads 1 Sketch selected; Ctrl+Z: Sketch1 gone from the Browser, the label empty; Ctrl+Y: Sketch1 back, the label still empty.",
    ),
    (
        12,
        "F6: Ctrl+N, a sketch, a line; D, the line: the status bar reads Pick a second point, line, circle or arc, or click where the dimension text goes; a place: the value box open, the status bar back at Pick a line, point, circle or arc to dimension; "
        "Enter: the box gone, the tool running, the same prompt; Esc: the prompt gone with the tool.",
    ),
    (
        13,
        "N12 and F10: Ctrl+N, a sketch; Change Parameters: Fusion's Parameters dialog, a window of its own over the canvas, the right column and the canvas as wide as before (decision 230; before F10 the column opened out); OK: the dialog gone, the canvas as it was; "
        "Fit Point Spline, four clicks in a zigzag, a click on the first: one closed curve through all four, smooth at each, with no sharp turn at the last.",
    ),
    (
        14,
        "N13: Ctrl+N, a sketch; Center Rectangle, its centre, a corner: the two badges at the centre stand in a row under it, a gap between them; "
        "a click inside it: the profile selected, the grid seen through its blue, tinted by it; Center Diameter Circle, its centre, the cursor on its rim above right: "
        "the Diameter box and its caption stand off the rim, the whole circle in sight; Change Parameters: the Comments header reads whole.",
    ),
    (
        15,
        "N14: Ctrl+N, a sketch, the Sketch row at its left end with Trim's button out of view; T: Trim running, its button lit and in view, the row scrolled to it; "
        "Esc: Trim ended, its button no longer lit, the row where it was.",
    ),
    (
        16,
        "F7: Ctrl+N, a sketch, a line; the line clicked: the status bar's selection label reads 1 Sketch Line selected; Shift and the line's end clicked: 2 objects selected; Esc; "
        "S: the command search's list; Down past 2-Point Rectangle: its row in view, its shortcut R whole beside the list's scroll bar; Esc.",
    ),
    (
        17,
        "F8: Ctrl+N, a sketch, a line, nothing selected; M: the Move/Copy dialog; a click on empty canvas, Enter: Move/Copy ends as every other tool does, the dialog gone, "
        "the Command panel reading No active command, nothing moved.",
    ),
    (
        18,
        "F9: Ctrl+N; Ctrl+O, tests/data/inch_box.step typed, Enter: the model, a 1 x 2 x 0.5 inch block, open for viewing; Create Sketch, its top face clicked: a sketch on the face, seen square on, the model drawn under the grid; "
        "Finish Sketch: the model where it was, Sketch1 in the Browser; Ctrl+Z: Sketch1 gone, the model still there (before F9 the step emptied the view and the face could not be found).",
    ),
    (
        19,
        "F12 and N24: Ctrl+N; Create Sketch: the three origin plane squares round the origin in the middle of the canvas above the navigation bar, the view the app launches with; Esc; "
        "the wheel four notches in off the middle and a middle-button pan; Home from the marking menu; Create Sketch: the squares as after Ctrl+N; Esc; Home three times and Fit twice "
        "from the marking menu; Create Sketch: the same; Esc; the wheel and the pan again; Ctrl+N twice; Create Sketch: the same; Esc (before F12 each Home, Fit and new document "
        "zoomed an empty design out further and Home kept the zoom and the place the user left; before N24 a new design opened on the last design's camera).",
    ),
    (
        20,
        "N16 (Confirm row U98): Ctrl+N, a sketch; a line; L pressed inside it, right of its middle, and dragged up and to the right: the rubber band runs straight off the line, "
        "square to it, not to the cursor, the Perpendicular glyph beside the cursor; released, Esc: the new line placed square to the first, its foot on it. A line and its "
        "press-drag tangent arc; L pressed on the arc and dragged off its tangent: the rubber band runs along the arc's tangent at the press, the Tangent glyph beside the cursor; "
        "released, Esc: the new line placed touching the arc there (before N16 such a press-drag only set the line's first point).",
    ),
    (
        21,
        "N17 (Confirm row U99): Ctrl+N, a sketch, a spline through four clicks, Enter; the spline clicked, right-click, Toggle Curvature Display: the violet comb "
        "drawn and Setup Curvature Display open in the Command panel, its Density and Scale; Density 10 and Scale 2 typed: the comb at once with ten "
        "teeth, twice as long; OK: the dialog gone, the comb kept; right-click, Toggle Curvature Display: the comb gone, no dialog (before N17 the comb's "
        "density and scale were fixed and Toggle opened nothing).",
    ),
    (
        22,
        "N18 (decision 211): Ctrl+N, a sketch; a line and its press-drag tangent arc; a circle; 2-Tangent Circle, the arc clicked: the status bar reads "
        "2-Tangent Circle takes lines only, not a Sketch Arc: pick a line, nothing picked; the circle clicked: not a Sketch Circle; the line clicked: "
        "picked, drawn selected; Esc; 3-Tangent Circle, the arc, then the circle: each refused the same way (before N18 the words read takes lines; "
        "pick a line, naming neither; Fusion's tangent circles take lines only).",
    ),
    (
        23,
        "N19 (backlog P5, reference 9.2): Ctrl+N, a sketch; two lines, each with its press-drag tangent arc; L, Shift held over the lower arc near its start: "
        "the midpoint marker on the arc's middle, the Midpoint glyph beside the cursor; the Shift-click, a click, Esc: a line from the arc's middle with a "
        "Midpoint badge; Point, a click below the arcs, Esc; Midpoint, the point, the upper arc: the point at that arc's middle with a Midpoint badge "
        "(before N19 Shift over an arc gave its on-curve point and Midpoint took lines only).",
    ),
    (
        24,
        "N20 (backlog P14, reference 2.2; Confirm row U101): Ctrl+N, a sketch; the navigation bar's Grids and Snaps, Grid Settings: the dialog opens with Adaptive "
        "chosen, Major Grid Spacing and Minor Subdivisions greyed; Fixed, 20 and 4, OK: major grid lines 20 mm apart, three fainter minor lines between "
        "each pair; Snap to grid, a line by two clicks off the grid: its ends on the 5 mm minor crossings; Grid Settings, Major Grid Spacing wide, OK: "
        "refused in plain words, the dialog open; Cancel: nothing changed; Grid Settings, Adaptive, OK: the grid's lines alike again, spaced by the zoom "
        "(before N20 the grid was adaptive only, with no settings).",
    ),
    (
        25,
        "N21 (backlog P30 and P22, decision 212): Ctrl+N, a sketch; eight short lines left of a short upright line; Mirror, the eight, the upright line, OK: "
        "each line and each copy with a Symmetry badge beside it, the mirror line's eight badges in one column beside it, inside its length, none past its "
        "ends. Ctrl+N, a sketch; three lines as a triangle; 3-Tangent Circle, the three lines: the circle inside, a pair of Tangent badges where it touches "
        "each line, none stacked at its side (before N21 the mirror line's column ran past its end, and the circle's three badges stacked at its right).",
    ),
    (
        26,
        "N22 (backlog P26, decisions 44, 263 and 268; Confirm row U102): Ctrl+N, a sketch: the Sketch row whole in the window with no scroll bar, icons alone: "
        "Create's Line, 2-Point Rectangle, Center Diameter Circle, Fit Point Spline, Mirror and Sketch Dimension, Modify's Fillet, Trim and Offset, the twelve "
        "constraints, Select's one icon lit while no tool runs, each panel's name with a down arrow under its icons (CREATE, MODIFY, CONSTRAINTS, INSERT, SELECT), "
        "Finish Sketch at the right. CREATE clicked: the drop-down of every Create tool, Ellipse clicked: Ellipse runs and no icon is lit; Esc. Create > Slot > "
        "Overall Slot: the Slot submenu's five slots, Overall Slot runs; Esc. Modify > Break: the Modify drop-down, Break runs; Esc. Line's icon clicked: Line runs, "
        "its icon lit and Select's plain; Select's icon clicked: Line ends and Select's icon is lit again (before N22 the row scrolled, 13 of its 34 buttons in "
        "view, each with its name under it).",
    ),
    (
        27,
        "N23 (backlog P27, Confirm row U73, chunk 5 decision 58): Ctrl+N, a sketch; an upright line; a V of two lines whose apex is clicked onto the upright "
        "line, its open ends at different heights; Symmetric, the V's left line, its right line, the upright line: accepted with no refusal on the status bar, "
        "the right end moved to mirror the left across the upright line, the apex still joined on it, a Symmetry badge beside each line (before N23 refused "
        "as already satisfied by the existing constraints).",
    ),
    (
        28,
        "N25 (backlog P29, decisions 73 and 127, Confirm row U103): Ctrl+N, a sketch; a circle; Rectangular Pattern, the circle, Spacing, Distance 1 20, "
        "Quantity 2 2, Distance 2 15: a check box beside each of the five copies, the dialog's last row Suppress ticked, every row in view; the far copy's box "
        "unticked: that copy not drawn; Suppress unticked: the boxes gone from the canvas, all five copies drawn; ticked again: the boxes back, the far one "
        "empty; unticked, OK: six circles (before N25 the dialogs had no Suppress row).",
    ),
    (
        29,
        "N26 (backlog P33 and A1, decision 270): Ctrl+N; rest on the Browser's Units row, the ruler button: Change Active Units, its Unit Type list Centimeter, Millimeter, Meter, "
        "Inch, Foot; Foot picked, then Centimeter; Set as Default ticked; OK: the row reads Units: cm. Ctrl+N: the new design's row reads Units: cm. The profile button, the "
        "last of the app bar's right end: its menu holds Preferences alone; Preferences: Default Units: Design, Default units for a new design reading Centimeter, with Apply, "
        "OK and Cancel; Millimeter picked, Apply: the dialog stays; OK: closed. Ctrl+N: the new design's row reads Units: mm (before N26 the list held Millimeter and Inch, "
        "and there was no Set as Default, no profile button and no Preferences).",
    ),
    (
        30,
        "N27 (backlog P34, decision 177, Confirm row U105): Ctrl+N; Create Sketch: the three origin planes on the canvas, the status bar asking for a plane; a click on XZ plane "
        "under the Browser's Origin: a sketch opens on the XZ plane, Sketch1 in the Browser, the planes gone from the canvas (before N27 the row was highlighted and no sketch made).",
    ),
    (
        31,
        "N28 (backlog P24, Confirm row U106): Ctrl+N, a sketch; a long horizontal line and two uprights across it; Trim, the piece between the uprights: two parts on one line. "
        "Extend, the left part: it reaches the second upright, the next intersection; Extend again: a red preview along the right part, and a click makes one line of the two, "
        "the status bar saying so. A circle and a line across it; Trim, the piece under the line: an arc. Extend, the arc: a red preview round the rest of the circle, and a "
        "click makes it a circle again (before N28 the second Extend ran on through the right part, and the arc was refused: nothing to extend to).",
    ),
    (
        32,
        "N29 (backlog P25, decision 213, Confirm row U107): Ctrl+N, a sketch; a spline through four clicks, Enter; a line from the left ending on the spline's end: a "
        "corner where they join. The line clicked, O, the cursor below the line (the outside of the corner), 8 in Offset position: a preview of both curves' "
        "copies, met at one sharp corner below and to the right of the joint. OK: the two copies, the line's run on past the line's own end and the spline's "
        "straight on from its end to the same corner, and an offset dimension reading 8 between the two lines (before N29 the dialog refused: the corner at the "
        "spline and the line does not meet).",
    ),
    (
        33,
        "N30 (KG23, Confirm row U108): Ctrl+N, a sketch on XY; Insert DXF from the Sketch tab's Insert panel, Select DXF File..., tests\\data\\r12_bracket.dxf: the "
        "bracket is shown on the canvas in the preview blue before OK, its corner on the sketch origin, nothing in the sketch yet. X Distance 20: the shown bracket "
        "moves 20 mm to the right. The HOLES layer unticked: its two circles leave the display. Esc: the dialog closes and nothing is inserted. Insert DXF again, the "
        "file, X Distance 20, OK: the bracket arrives in the Fix green, moved 20 mm, every layer in it (before N30 nothing was drawn until OK).",
    ),
    (
        34,
        "F17 (Autodesk's API, SketchFittedSpline.isClosed; Confirm row U109): Ctrl+N, a sketch; a spline through five clicks round a loop, Enter: an open curve, "
        "nothing shaded. Coincident from the Constraints panel, the spline's first point, then its last: the two ends come together, the curve is a closed loop with "
        "a corner at the joint and its inside is shaded as any closed profile is; a click inside selects the profile. A line drawn next is kept (before F17 the "
        "Coincident tool refused the two points, and a sketch that held such a spline refused every later change). The joint dragged: both ends move together and "
        "the loop stays closed. F25 (decision 287): the spline clicked, right-click, Close Spline: the corner at the joint is gone, the curve runs smooth through "
        "its first fit point, four fit points left and the inside still shaded (before F25 Close Spline was refused: two fit points on top of each other).",
    ),
    (
        35,
        "F24 (decision 287; Autodesk's API, SketchPoint.merge; Confirm rows U111 to U115): Ctrl+N, a sketch; two lines apart, a free-end ring at each of their four "
        "ends. The first line's end dragged over the second line's start, the button still down: the endpoint marker on the second line's start and the coincident "
        "glyph beside the pointer, as a drawing tool's pick shows them. Released: the two ends are one corner with no ring, the second line where it was. Ctrl+Z "
        "takes the join and the drag back in one step, Ctrl+Y brings both again; the corner dragged moves both lines. A third line: its start dragged onto the first "
        "line's start with Ctrl held through the release joins nothing; its end dragged onto its own start goes back, the status bar saying why (before F24 a "
        "drag joined nothing on its release).",
    ),
]
STEP_TEXT = dict(STEPS)
STEP_TITLES = {
    1: "N7: a parameter's own unit",
    2: "F2: a bare number takes the row's own unit",
    3: "N4: a refused Move/Copy is no longer previewed",
    4: "N5: a tool's prompt goes when the tool ends",
    5: "F3: a parameter a feature reads is refused",
    6: "N9: a long move keeps a dragged line's copy on its side",
    7: "N10: the canvas keeps its height through a sketch",
    8: "N11: a refusal stands until its field holds a valid value",
    9: "N11: a lone pattern copy's drag is refused",
    10: "F4: Enter on a refused value keeps the tool and its dialog",
    11: "F5: an undo takes a selected sketch and its label away",
    12: "F6: a placed dimension puts the first prompt back",
    13: "N12: the column goes back, and a closed spline is smooth",
    14: "N13: badges in a row, the grid under a selected fill, the boxes off the rubber band, the Comments header",
    15: "N14: a running tool's button in view in the Sketch row",
    16: "F7: the selection in Fusion's words, the S list's shortcut whole",
    17: "F8: Enter with nothing picked ends Move/Copy",
    18: "F9: a sketch on an opened STEP model keeps the model",
    19: "F12 and N24: an empty design's Home and a new design show the launch view",
    20: "N16: a press-drag from inside a line or an arc draws a line square or tangent to it",
    21: "N17: Toggle Curvature Display opens Setup Curvature Display, Density and Scale",
    22: "N18: the tangent circles refuse an arc or a circle in plain words",
    23: "N19: an arc's midpoint as a snap and a Midpoint constraint",
    24: "N20: Grid Settings, Adaptive or Fixed with major and minor lines",
    25: "N21: a mirror line's badges inside its length, a tangent circle's where it touches",
    26: "N22: Fusion's toolbar panels: the default icons on the row, every tool in its panel's drop-down",
    27: "N23: Symmetric on a V joined at its apex on the line of symmetry",
    28: "N25: the pattern dialogs' Suppress setting",
    29: "N26: Fusion's five units, Set as Default, and Preferences from the profile button",
    30: "N27: Create Sketch's plane picked in the Browser",
    31: "N28: Extend makes one line of two on a line, and a circle of an arc that closes",
    32: "N29: Offset round the outside of a spline and line corner meets at a sharp corner",
    33: "N30: Insert DXF shows the drawing on the canvas before OK",
    34: "F17 and F25: Coincident on a spline's own two ends closes its profile; Close Spline then closes it smooth",
    35: "F24: a point dragged and let go on another point is joined to it",
}


class Run(GateRun):
    """p2c6's run with this chunk's report folder."""

    def __init__(self, app: App, results: list[Result]) -> None:
        super().__init__(app, results)
        self.out_dir = OUT_DIR


def double_click_cell(run: Run, rect: list[int]) -> None:
    run.click_rect(rect)
    time.sleep(0.5)
    pyautogui.click(clicks=2, interval=0.12)  # a zero-interval double-click is not seen as one by Windows
    time.sleep(0.6)


def choose_unit(run: Run, r: Result, name: str, letter: str) -> dict | None:
    """A double-click on the row's Unit cell opens its list; the line's first letter and Enter pick it."""
    row = run.show_row(f"user:{name}")
    if not row or not row.get("unit"):
        run.fail(r, f"no_unit_{name}", f"{name}'s Unit cell is not on screen")
        return None
    double_click_cell(run, row["unit"])
    press(letter)
    press("enter")
    time.sleep(0.8)
    return run.show_row(f"user:{name}")


def retype_expression(run: Run, r: Result, name: str, text: str, kind: str = "user") -> dict | None:
    row = run.show_row(f"{kind}:{name}")
    if not row or not row.get("expression"):
        run.fail(r, f"no_expression_{name}", f"{name}'s Expression cell is not on screen")
        return None
    double_click_cell(run, row["expression"])
    pyautogui.hotkey("ctrl", "a")
    typed(text)
    press("enter")
    time.sleep(0.8)
    return run.show_row(f"{kind}:{name}")


def new_row_in(run: Run, r: Result, name: str, letter: str, text: str) -> dict | None:
    """Autodesk's order: Add, the name, the new row's Unit list by a line's first letter, then the expression (Esc leaves the Expression cell Tab opened)."""
    add = (run.parameters() or {}).get("add")
    if not add:
        r.check(False, "Change Parameters shows no Add button")
        return None
    run.click_rect(add)
    time.sleep(0.5)
    typed(name)
    press("tab")
    press("esc")
    time.sleep(0.5)
    draft = run.show_row("draft")
    if not draft or not draft.get("unit"):
        run.fail(r, "no_draft", "the new row's Unit cell is not on screen")
        return None
    double_click_cell(run, draft["unit"])
    press(letter)
    press("enter")
    time.sleep(0.8)
    draft = run.show_row("draft")
    if not draft or not draft.get("expression"):
        run.fail(r, "no_draft_expression", "the new row's Expression cell is not on screen")
        return None
    double_click_cell(run, draft["expression"])
    typed(text)
    press("enter")
    time.sleep(0.8)
    return run.show_row(f"user:{name}")


def step_1(run: Run) -> None:
    r = run.begin("1", "Inch; Change Parameters; Add, w, Tab, 25, Enter; the Unit list, cm; a row t, Text, Hello there; a row n, No unit", STEP_TEXT[1])
    if not change_units(run, r, "Inch", "search"):
        return
    if open_parameters(run, r) is None:
        return
    cells = row_texts(run, add_parameter(run, r, "w", "25"))
    run.view(
        r,
        "step_01_new_row_inch",
        "Change Parameters over an inch design: a user parameter w, Unit in, Expression 25 in, Value 25, the number alone in the design's unit (F16), a new one starting in the document's unit (before N7: Unit mm, Value 635 mm; before F2: Expression 25).",
        settle=0.4,
    )
    r.check(cells.get("unit") == "in" and cells.get("value") == "25", f"w reads Unit in, Value 25 ({cells})")
    cells = row_texts(run, choose_unit(run, r, "w", "c"))
    run.view(
        r, "step_01_unit_cm", "w's Unit list, cm: the row reads Unit cm, Expression 25 in, Value 25 still: the Value is in the design's inches whatever the row's unit (F16, decision 278; before it: 63.5 cm).", settle=0.4
    )
    r.check(
        cells.get("unit") == "cm" and cells.get("expression") == "25 in" and cells.get("value") == "25",
        f"w reads Unit cm, Value 25 ({cells})",
    )
    add_parameter(run, r, "t", "3")
    cells = row_texts(run, choose_unit(run, r, "t", "t"))
    run.view(
        r,
        "step_01_text_row",
        "A row t, 3, then its Unit list, Text: Unit Text, Expression '3 in' in single quotes, Value 3 in: the expression the table wrote, as text.",
        settle=0.4,
    )
    r.check(cells.get("unit") == "Text" and cells.get("expression") == "'3 in'" and cells.get("value") == "3 in", f"t reads Text, '3 in', 3 in ({cells})")
    cells = row_texts(run, retype_expression(run, r, "t", "Hello there"))
    run.view(
        r,
        "step_01_text_typed",
        "Hello there typed in t's Expression: the cell keeps it in single quotes ('Hello there'), the Value reads Hello there; the expression cell may cut the end of the text.",
        settle=0.4,
    )
    r.check(cells.get("expression") == "'Hello there'" and cells.get("value") == "Hello there", f"t holds the typed text ({cells})")
    add_parameter(run, r, "n", "3")
    cells = row_texts(run, choose_unit(run, r, "n", "n"))
    run.view(
        r,
        "step_01_no_unit",
        "A row n, 3, then its Unit list, No unit: 'No unit' drawn whole in the Unit column, Expression 3, Value 3 with no unit after it, read as a plain number: the number keeps its figure when the unit goes.",
        settle=0.4,
    )
    r.check(cells.get("unit") == "No unit" and cells.get("value") == "3", f"n reads No unit, 3 ({cells})")
    cells = row_texts(run, new_row_in(run, r, "s", "t", "Hi"))
    run.view(
        r,
        "step_01_text_first",
        "Add, s, the new row's Unit list, Text, then Hi: Autodesk's order, the row reads Unit Text, Expression 'Hi', Value Hi.",
        settle=0.4,
    )
    r.check(cells.get("unit") == "Text" and cells.get("expression") == "'Hi'" and cells.get("value") == "Hi", f"s reads Text, 'Hi', Hi ({cells})")
    close_parameters(run)
    r.note(
        "Confirm rows U82 (text typed with no quotes), U83 (a row's Unit changed with its expression kept) and U110 (the Value cell's number, written as a dimension's label is): no Autodesk source says what the dialog does; built to the least mechanism."
    )


def step_2(run: Run) -> None:
    r = run.begin("2", "Inch; a row w in cm, 25 typed; 2 * 3 typed; a row a, 45 typed; Add, c, cm, then 4", STEP_TEXT[2])
    if not change_units(run, r, "Inch", "search"):
        return
    if open_parameters(run, r) is None:
        return
    if run.show_row("user:w") is None:  # step 1 left one, unless this step runs alone
        add_parameter(run, r, "w", "25")
    choose_unit(run, r, "w", "c")
    cells = row_texts(run, retype_expression(run, r, "w", "25"))
    run.view(
        r,
        "step_02_cm_row",
        "25 typed in w's Expression, a cm row of an inch design: the table writes the unit after it: Unit cm, Expression 25 cm, Value 9.8425, the 25 cm in the design's inches (decision 201's example; F16; before F2: 25, Value 63.5 cm).",
        settle=0.4,
    )
    r.check(cells.get("expression") == "25 cm" and cells.get("value") == "9.8425", f"w reads Expression 25 cm, Value 9.8425 ({cells})")
    cells = row_texts(run, retype_expression(run, r, "w", "2 * 3"))
    run.view(
        r,
        "step_02_expression",
        "2 * 3 typed in w's Expression: not a bare number, so it stays as typed, its numbers in the document's unit: Expression 2 * 3, Value 6, six inches.",
        settle=0.4,
    )
    r.check(cells.get("expression") == "2 * 3" and cells.get("value") == "6", f"w reads Expression 2 * 3, Value 6 ({cells})")
    add_parameter(run, r, "a", "45")
    cells = row_texts(run, choose_unit(run, r, "a", "d"))
    run.view(
        r,
        "step_02_angle",
        "A row a, 45, then its Unit list, deg: the number keeps its figure and takes the unit of the other kind: Unit deg, Expression 45 deg, Value 45, an angle's Value in degrees.",
        settle=0.4,
    )
    r.check(cells.get("expression") == "45 deg" and cells.get("value") == "45", f"a reads Expression 45 deg, Value 45 ({cells})")
    cells = row_texts(run, new_row_in(run, r, "c", "c", "4"))
    run.view(
        r,
        "step_02_new_row",
        "Add, c, the new row's Unit list, cm, then 4: Autodesk's order: Unit cm, Expression 4 cm, Value 1.5748, in an inch design.",
        settle=0.4,
    )
    r.check(
        cells.get("unit") == "cm" and cells.get("expression") == "4 cm" and cells.get("value") == "1.5748",
        f"c reads cm, 4 cm, 1.5748 ({cells})",
    )
    close_parameters(run)
    r.note(
        "Confirm rows U83 (a number picked to a unit of another kind), U84 (an existing row edited to a bare number) and U86 (2 * 3 in a row not in the document's unit): no Autodesk page shows the cell. The new row follows Autodesk's UserParameters.add."
    )


def step_3(run: Run) -> None:
    r = run.begin("3", "Ctrl+N; a sketch: L (-45, 40) to (-25, 40), D a vertical 40; M, the line, Translate, Y 10; OK; the X arrow dragged; Esc", STEP_TEXT[3])
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 30), 70):
        return
    draw_line(run, [(-45, 40), (-25, 40)])
    did, _reading = dimension_at(run, [(0, 0), (-45, 40)], (8, 20), "40")
    if did is None:
        run.fail(r, "no_dimension", "no dimension was made")
        return
    run.rest()
    name = "move_dialog"
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_move_dialog", "the Move/Copy dialog did not open")
        return
    time.sleep(0.4)
    run.click_mm(-30, 40)
    time.sleep(0.4)
    if not p2c5.pick_combo(
        run,
        r,
        name,
        "type",
        1,
        "Translate",
        "step_03_translate",
        "The line selected (Move Object '1 selected'); Move Type reads Translate; the two arrows on the line.",
    ):
        return
    p2c5.type_field(run, r, name, "dy", "10")
    time.sleep(0.4)
    run.view(r, "step_03_preview", "Y Distance 10 typed: the line's preview 10 mm above it and the manipulator with the preview.", settle=0.4)
    p2c5.click_widget(run, r, name, "ok")
    time.sleep(1.0)
    run.view(
        r,
        "step_03_refused",
        "OK: refused: 'This line cannot move that way: its constraints hold it where it is'; no preview left above the line, the manipulator back on it where the document holds it (before N4: both 10 mm up); the dialog open, Y Distance still 10.",
        settle=0.4,
    )
    said = run.status_text(None, None)
    r.check("cannot move that way" in said, f"refused with the plain message ('{said[:180]}')")
    grip = run.grips().get("x")
    if not grip:
        run.fail(r, "no_x_grip", "the probe names no X arrow grip")
        return
    start = (grip[0] + grip[2] // 2, grip[1] + grip[3] // 2)
    run.drag(start, (start[0] + 40, start[1]), steps=8)
    time.sleep(0.6)
    run.view(
        r,
        "step_03_dragged",
        "The X arrow dragged 40 px: the preview and the manipulator 40 px right of the held line, level with it; Y Distance back to 0, X Distance the drag's distance; the refusal gone from the dialog's line and the status bar (before N11 both kept it beside the live preview).",
        settle=0.4,
    )
    press("esc")
    r.note(
        "Confirm row U87 (a refused move's preview): no Autodesk page says what the canvas shows; built to the least mechanism, the preview back at the held place."
    )


def step_4(run: Run) -> None:
    r = run.begin("4", "Ctrl+N; a sketch, a line; D; Esc", STEP_TEXT[4])
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 30), 70):
        return
    draw_line(run, [(-45, 20), (-25, 20)])
    run.rest()
    run.key_tool("d", "dimension")
    time.sleep(0.4)
    run.view(r, "step_04_prompt", "D: the Dimension tool running: the status bar reads 'Pick a line, point, circle or arc to dimension'.", settle=0.4)
    said = run.status_text(None, None)
    r.check("Pick a line" in said, f"the prompt is on the status bar ('{said[:120]}')")
    press("esc")
    time.sleep(0.5)
    run.view(
        r,
        "step_04_prompt_gone",
        "Esc: the tool ended: the status bar's message area empty, the Command panel 'No active command' (before N5 the prompt stayed beside it).",
        settle=0.4,
    )
    said = run.status_text(None, None)
    r.check(not said.strip(), f"the prompt went with the tool ('{said[:120]}')")
    press("esc")
    r.note(
        "Confirm row U88 (what the status bar shows once a command ends): no Autodesk page says; built to the least mechanism, a tool's own prompt and refusal go, what it did stays (decisions 57, 77(c), 85)."
    )


def step_5(run: Run) -> None:
    r = run.begin("5", "The sample; Change Parameters; L's row, Delete; M typed in L's Name", STEP_TEXT[5])
    if open_parameters(run, r) is None:
        return
    row = run.show_row("user:L")
    if not row:
        run.fail(r, "no_row_L", "L's row is not on screen")
        return
    run.click_rect(row["value"])  # the Comments column is cut off at this width
    time.sleep(0.4)
    run.click_control(run.control("parameters_delete"))
    time.sleep(0.8)
    said = run.status_text(None, None)
    cells = row_texts(run, run.show_row("user:L"))
    run.view(
        r,
        "step_05_delete_refused",
        "L's row, Delete: the table's message line reads 'L cannot be deleted: it is used by Box1'; L still the first row, Expression 40; the box and its fillet still in the design behind the dialog, held by the state check (since F10 the Parameters dialog stands over the canvas's middle; before F3: the crash box, the row and the body gone).",
        settle=0.4,
    )
    r.check("L cannot be deleted: it is used by Box1" in said, f"the refusal is on the status bar ('{said[:120]}')")
    r.check(cells.get("name") == "L" and cells.get("expression") == "40", f"L's row stays ({cells})")
    row = run.show_row("user:L")
    if not row:
        run.fail(r, "no_row_L_again", "L's row left the screen")
        return
    double_click_cell(run, row["name"])
    pyautogui.hotkey("ctrl", "a")
    typed("M")
    press("enter")
    time.sleep(0.8)
    said = run.status_text(None, None)
    cells = row_texts(run, run.show_row("user:L"))
    run.view(
        r,
        "step_05_rename_refused",
        "M typed in L's Name: the message line reads 'L cannot be renamed to M: Box1 reads it by that name'; the row still reads L, the box still in the design behind the dialog, held by the state check (before F3: the crash box, the body gone).",
        settle=0.4,
    )
    r.check("L cannot be renamed to M" in said, f"the refusal is on the status bar ('{said[:120]}')")
    r.check(cells.get("name") == "L", f"the row still reads L ({cells})")
    close_parameters(run)
    r.note("Backlog row P47: Fusion's rename updates every reference; a solid feature reading a parameter by name does not follow here yet, so the rename is refused (decision 203, S32).")


def step_6(run: Run) -> None:
    r = run.begin("6", "Ctrl+N; a sketch: two joined lines; the first picked, O above it, 3, OK; M, the second line, Translate, Y 30, OK", STEP_TEXT[6])
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 30), 80):
        return
    draw_line(run, [(-45, 20), (-25, 20), (-15, 5)])
    run.rest()
    run.click_mm(-36, 20)  # clear of the line's end point at this zoom
    time.sleep(0.3)
    run.key_tool("o", "offset")
    if run.wait_dialog("offset_dialog") is None:
        run.fail(r, "no_offset_dialog", "the Offset dialog did not open")
        return
    time.sleep(0.5)
    pyautogui.moveTo(*run.at(-35, 30), duration=0.3)
    time.sleep(0.4)
    if not p2c5.type_field(run, r, "offset_dialog", "distance", "3") or not p2c5.ok_dialog(run, r, "offset_dialog"):
        run.fail(r, "offset_not_made", "the Offset dialog did not take 3 and close")
        return
    run.park()
    run.view(r, "step_06_offset", "A horizontal line joined to a sloping one, and their copies 3 mm above and to the right, an offset dimension reading 3.", settle=0.4)
    before = run.entities()
    r.check(set(before) >= {"L1", "L2", "L3", "L4"}, f"two lines and two copies ({sorted(before)})")
    name = "move_dialog"
    run.key_tool("m", "move")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_move_dialog", "the Move/Copy dialog did not open")
        return
    time.sleep(0.4)
    run.click_mm(-17, 8)
    time.sleep(0.4)
    if not p2c5.pick_combo(run, r, name, "type", 1, "Translate", "step_06_translate", "The sloping line selected (Move Object '1 selected'); Move Type reads Translate; the two arrows on it."):
        return
    p2c5.type_field(run, r, name, "dy", "30")
    time.sleep(0.4)
    if not p2c5.ok_dialog(run, r, name):
        run.fail(r, "move_not_made", "OK did not close the Move/Copy dialog")
        return
    run.park()
    run.view(
        r,
        "step_06_moved",
        "The sloping line 30 mm up, the horizontal line riding up with it by their joint, full length; the copies 3 mm above and to the right of them, joined, the dimension still 3 (before N9: the copy below the line, the line shortened).",
        settle=0.4,
    )
    said = run.status_text(None, None)
    r.check("Moved this line 0 mm along X and 30 mm along Y" in said, f"the whole distance ('{said[:120]}')")
    after = run.entities()
    line, copy = (after.get(k, {}).get("points", {}).get("start", (0, 0)) for k in ("L1", "L3"))
    r.check(copy[1] < line[1], f"the copy stays above the line on screen (line {line}, copy {copy})")
    press("esc")
    r.note("S166, S34: where the sources go comes from a first solve without the links; the copies are seated at the link's distance before the held solve.")


def step_7(run: Run) -> None:
    r = run.begin("7", "The sample; Create Sketch on XY; Finish Sketch", STEP_TEXT[7])
    launch = run.canvas()
    run.park()
    # step 5's closed table leaves its 6 s hint on the bar in a whole run, gone in a lone one: the strip is not this view's
    run.view(r, "step_07_launch", "The sample part in the canvas, no face highlighted, the Solid tab's row with its panel names, before any sketch.", settle=0.4, mask_status_message=True)
    if not create_sketch_on_xy(run, r):
        return
    time.sleep(0.5)
    sketching = run.canvas()
    run.view(r, "step_07_sketch", "A sketch on XY, seen from above: the toolbar row its one height, the Sketch tab's icons alone over their panels' names, no scroll bar (N22).", settle=0.4)
    if not p2c5.finish_sketch(run, r):
        return
    time.sleep(0.8)
    run.view(r, "step_07_finished", "Finish Sketch: the Solid tab back; the part where it stood at launch, in the same proportions (before N10: the canvas 10 px taller and the part drawn 2.4 percent taller and no wider).", settle=0.6)
    after = run.canvas()
    r.check(launch == sketching == after, f"the canvas keeps its place and height (launch {launch}, in the sketch {sketching}, after {after})")


READ_WAIT = 8.0  # past the old 6 s


def step_8(run: Run) -> None:
    r = run.begin("8", "Ctrl+N; a sketch, a line; D, the line, a place; -5, Enter; 8 s; 12; Enter; Change Parameters: nothing in d's Expression; 8 s; 45", STEP_TEXT[8])
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 30), 70):
        return
    draw_line(run, [(-45, 20), (-25, 20)])
    run.rest()
    dims = set(run.dimensions())
    press("d")
    run.wait_tool("dimension")
    run.click_mm(-35, 20)
    pyautogui.moveTo(*run.clear_place(run.mm(-35, 10)), duration=0.3)
    time.sleep(0.2)
    pyautogui.click()
    if run.wait_box("dimension:", timeout=3.0) is None:
        run.fail(r, "no_box", "no value box opened on the new dimension")
        return
    typed("-5")
    press("enter")
    time.sleep(0.6)
    refusal = "A distance must be greater than zero"
    run.view(r, "step_08_box_refused", f"-5, Enter: the status bar reads '{refusal}'; the value box open, -5 selected in it.", settle=0.4)
    said = run.status_text(None, None)
    r.check(refusal in said, f"the box's refusal is on the status bar ('{said[:120]}')")
    time.sleep(READ_WAIT)
    run.view(r, "step_08_box_8_s", f"8 s on: the status bar still reads '{refusal}' (before N11 it was gone at 6 s); the box as it was.", settle=0.2)
    said = run.status_text(None, None)
    r.check(refusal in said, f"no timer took the refusal ('{said[:120]}')")
    typed("12")
    time.sleep(0.6)
    run.view(r, "step_08_box_valid", "12 typed over it, no Enter yet: the status bar's message area empty (before N11 the refusal stayed until Enter); the box open, reading 12.", settle=0.4)
    said = run.status_text(None, None)
    r.check(refusal not in said, f"the refusal went once the box held a valid value ('{said[:120]}')")
    press("enter")
    time.sleep(0.5)
    press("esc")
    time.sleep(0.3)
    new = [d for d in run.dimensions() if d not in dims]
    if not new:
        run.fail(r, "no_dimension", "no dimension was made")
        return
    name = new[0]
    if open_parameters(run, r) is None:
        return
    if retype_expression(run, r, name, "nothing", "model") is None:
        return
    refusal = "nothing is not a parameter or dimension name"
    run.view(r, "step_08_table_refused", f"nothing typed in {name}'s Expression: the line under the table and the status bar read '{refusal}'; the cell back at 12.", settle=0.4)
    said = run.status_text(None, None)
    r.check(refusal in said, f"the table's refusal is on the status bar ('{said[:120]}')")
    time.sleep(READ_WAIT)
    run.view(r, "step_08_table_8_s", f"8 s on: the status bar still reads '{refusal}' (before N11 it was gone at 6 s), and the line under the table.", settle=0.2)
    said = run.status_text(None, None)
    r.check(refusal in said, f"no timer took the refusal ('{said[:120]}')")
    if retype_expression(run, r, name, "45", "model") is None:
        return
    run.view(r, "step_08_table_taken", f"45 typed there: the refusal gone from the line and the status bar (before N11 the status bar kept it for its 6 s); {name}'s Expression 45, the line 45 mm long behind the dialog, held by the state check.", settle=0.4)
    said = run.status_text(None, None)
    r.check(refusal not in said, f"the refusal went with the edit taken ('{said[:120]}')")
    close_parameters(run)
    press("esc")
    r.note("Decision 92 for the table: a refused cell goes back to what it held at once, so its refusal stands until an edit is taken, or it would never be read (S40).")


def step_9(run: Run) -> None:
    r = run.begin("9", "Ctrl+N; a sketch; a circle; Rectangular Pattern of two, Spacing 50; OK; the copy's centre dragged; its rim dragged; the seed's centre dragged", STEP_TEXT[9])
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 30), 70):
        return
    seed, radius, copy = (-40.0, 20.0), 12.0, (10.0, 20.0)  # large enough at any zoom: the frame falls short in a whole run, and the badge picks first
    p2c5.draw_circle(run, seed, radius)
    name = "pattern_rectangular_dialog"
    if not p2c5.click_button(run, r, "sketch.pattern.rectangular", "pattern.rectangular"):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_pattern_dialog", "the Rectangular Pattern dialog did not open")
        return
    time.sleep(0.4)
    run.click_mm(seed[0] + radius, seed[1])
    time.sleep(0.3)
    if not p2c5.pick_combo(run, r, name, "distance_type", 1, "Spacing", "step_09_spacing", "The circle selected (Objects '1 selected'); Distance Type reads Spacing; a preview of the copies."):
        return
    p2c5.type_field(run, r, name, "distance1", "50")
    p2c5.type_field(run, r, name, "quantity1", "2")
    p2c5.type_field(run, r, name, "quantity2", "1")
    time.sleep(0.4)
    if not p2c5.ok_dialog(run, r, name):
        run.fail(r, "pattern_not_made", "OK did not close the dialog")
        return
    run.park()
    run.view(r, "step_09_pattern", "Two circles 50 mm apart, the seed on the left, one pattern badge.", settle=0.4)
    before = run.entities()
    words = "is a pattern copy, driven by its seed: drag the seed to change every copy"
    for part, where, view in (("centre", run.at(*copy), "step_09_centre_dragged"), ("rim", run.at(copy[0] + radius, copy[1]), "step_09_rim_dragged")):
        run.drag(where, (where[0] + 40, where[1] - 25), steps=8)
        time.sleep(0.5)
        run.park()
        run.view(r, view, f"The copy dragged by its {part}: both circles where they stood, the copy no larger; the status bar reads 'This circle {words}' (before N11 the seed and the copy moved with no message).", settle=0.4)
        said = run.status_text(None, None)
        r.check(words in said, f"the drag on the copy's {part} is refused in words ('{said[:140]}')")
        r.check(run.entities() == before, f"the drag on the copy's {part} changed nothing")
        run.key_tool("l", "line")  # a command takes the words, so the next drag has to say them itself
        press("esc")
        time.sleep(0.3)
    start = run.at(*seed)
    run.drag(start, (start[0], start[1] - 40), steps=8)
    time.sleep(0.5)
    run.park()
    run.view(r, "step_09_seed_dragged", "The seed dragged 40 px up by its centre: the seed and the copy gone up together, still 50 mm apart; the status bar's message area empty, the Line tool having taken the words and a drag saying none.", settle=0.4)
    after = run.entities()
    r.check(after != before, "the seed's drag moved the pattern")
    press("esc")
    r.note("Confirm row U77: Autodesk says instances are updated from the original; the refused drag is decision 93's, as Scale and Move/Copy refuse a lone copy.")


def refused_by_enter(run: Run, r: Result, name: str, view: str, words: str, field_word: str = "") -> None:
    """Enter pressed: the view, the dialog still open with the refusal, nothing made; Esc."""
    before = run.entities()
    press("enter")
    time.sleep(0.6)
    run.view(r, view, f"Enter: refused: the dialog's message line and the status bar read '{words}'; the dialog open{field_word}; nothing made (before F4 the tool ended{' and the last value that read was used' if field_word else ''}).", settle=0.4)
    said = run.status_text(None, None)
    r.check(words in said, f"the refusal is on the status bar ('{said[:120]}')")
    r.check(run.wait_dialog(name, timeout=1.0) is not None, "the dialog stayed open")
    r.check(run.entities() == before, "nothing was made")
    press("esc")
    time.sleep(0.5)


def step_10(run: Run) -> None:
    r = run.begin("10", "Ctrl+N; a sketch, a line; Mirror, Scale, Rectangular Pattern, Offset and Circular Pattern, each with a refused value, Enter; Esc", STEP_TEXT[10])
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 30), 70):
        return
    draw_line(run, [(-45, 20), (-5, 20)])
    run.rest()
    on_line = (-25, 20)
    not_d = "d is not a parameter or dimension name"

    def start(command: str, tool: str, name: str) -> bool:
        if not p2c5.click_button(run, r, command, tool):
            return False
        if run.wait_dialog(name) is None:
            run.fail(r, f"no_{tool}_dialog", f"the {tool} dialog did not open")
            return False
        time.sleep(0.4)
        run.click_mm(*on_line)
        time.sleep(0.3)
        return True

    if not start("sketch.mirror", "mirror", "mirror_dialog"):
        return
    run.click_mm(-25, 45)  # the canvas takes the keyboard; a click on nothing picks nothing
    time.sleep(0.3)
    refused_by_enter(run, r, "mirror_dialog", "step_10_mirror", "Pick the mirror line: a straight line, normal or construction")
    name = "scale_dialog"
    if not start("sketch.scale", "scale", name):
        return
    p2c5.click_widget(run, r, name, "point")
    time.sleep(0.3)
    run.click_mm(-45, 20)
    time.sleep(0.3)
    p2c5.type_field(run, r, name, "factor", "d")
    refused_by_enter(run, r, name, "step_10_scale", not_d, ", d still in Scale Factor")
    name = "pattern_rectangular_dialog"
    if not start("sketch.pattern.rectangular", "pattern.rectangular", name):
        return
    p2c5.type_field(run, r, name, "distance1", "d")
    refused_by_enter(run, r, name, "step_10_rectangular", not_d, ", d still in Distance 1")
    name = "offset_dialog"
    run.key_tool("o", "offset")
    if run.wait_dialog(name) is None:
        run.fail(r, "no_offset_dialog", "the Offset dialog did not open")
        return
    time.sleep(0.4)
    run.click_mm(*on_line)
    time.sleep(0.4)
    p2c5.type_field(run, r, name, "distance", "d")
    refused_by_enter(run, r, name, "step_10_offset", not_d, ", d still in Offset position")
    name = "pattern_circular_dialog"
    if not start("sketch.pattern.circular", "pattern.circular", name):
        return
    p2c5.click_widget(run, r, name, "center")
    time.sleep(0.3)
    run.click_mm(0, 0)
    time.sleep(0.3)
    p2c5.type_field(run, r, name, "quantity", "d")
    refused_by_enter(run, r, name, "step_10_circular", "Quantity must be a whole number", ", d still in Quantity")
    r.note("Decision 205 and S44: Enter is OK by every road, and OK acts on what the fields say; Move/Copy's road is step 3's and N4's.")


def step_11(run: Run) -> None:
    r = run.begin("11", "Ctrl+N; Create Sketch on XY, Finish Sketch; Sketch1's row clicked; Ctrl+Z; Ctrl+Y", STEP_TEXT[11])
    if not new_document(run, r) or not create_sketch_on_xy(run, r):
        return
    finish = run.toolbar().get("finish")
    if not finish:
        r.check(False, "no Finish Sketch button on the toolbar")
        return
    run.click_rect(finish)
    run.wait_sketch(False)
    time.sleep(0.5)
    row = (run.app.read().get("browser_sketches") or {}).get("Sketch1")
    if not row:
        r.check(False, "no Sketch1 row in the Browser")
        return
    run.click_at((row[0] + row[2] // 2, row[1] + row[3] // 2))
    time.sleep(0.4)
    run.view(r, "step_11_selected", "Sketch1's row clicked: the row lit in the Browser, the status bar's selection label reading 1 Sketch selected (F7: before, sketch:Sketch1 selected).", settle=0.4, mask_status_message=True)
    said = run.selection_text(None, None)
    r.check(said == "1 Sketch selected", f"the label reads 1 Sketch selected, Fusion's words, not the row's own name ('{said}')")
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.6)
    run.view(r, "step_11_undone", "Ctrl+Z: Sketch1 gone from the Browser, Sketches (0), and the status bar's selection label empty.", settle=0.4, mask_status_message=True)
    said = run.selection_text(None, None)
    r.check(not said.strip(), f"the label went with the sketch ('{said}')")
    rows = run.app.read().get("browser_sketches") or {}
    r.check("Sketch1" not in rows, f"the Browser no longer lists Sketch1 ({sorted(rows)})")
    pyautogui.hotkey("ctrl", "y")
    time.sleep(0.6)
    run.view(r, "step_11_redone", "Ctrl+Y: Sketch1 back in the Browser, Sketches (1), its row not lit, the status bar's selection label still empty.", settle=0.4, mask_status_message=True)
    said = run.selection_text(None, None)
    r.check(not said.strip(), f"the redo brought the sketch back unselected ('{said}')")
    rows = run.app.read().get("browser_sketches") or {}
    r.check("Sketch1" in rows, f"the Browser lists Sketch1 again ({sorted(rows)})")
    r.note(
        "Decision 205 asked for a face or a body; no tool makes either yet, so the face and the body are tests/ui/sketch/test_chunk6b_selection.py's, by a real click and a real Ctrl+Z on a box made through the API. "
        "Confirm row U90 (the selection after a step takes a selected element away): the element leaves it, and a redo brings it back unselected."
    )


def step_12(run: Run) -> None:
    r = run.begin("12", "Ctrl+N; a sketch, a line; D, the line, a place; Enter; Esc", STEP_TEXT[12])
    if not new_document(run, r) or not create_sketch_on_xy(run, r):
        return
    # in canvas pixels: by here a whole run's framing has fallen to 0.03 px a millimetre (S43; decision 209 leaves it for N22)
    cx, cy, cw, ch = run.canvas()
    y = cy + ch // 3
    left, right = cx + cw // 5, cx + cw // 2 - 40
    press("l")
    run.wait_tool("line")
    run.click_at((left, y))
    run.click_at((right, y))
    press("esc")
    time.sleep(0.4)
    run.rest()
    first = "Pick a line, point, circle or arc to dimension"
    second = "Pick a second point, line, circle or arc, or click where the dimension text goes"
    press("d")
    run.wait_tool("dimension")
    run.click_at(((left + right) // 2, y))
    time.sleep(0.4)
    said = run.status_text(None, None)
    r.check(second in said, f"the line picked: the second prompt ('{said[:120]}')")
    pyautogui.moveTo((left + right) // 2, y + 70, duration=0.3)
    time.sleep(0.2)
    pyautogui.click()
    if run.wait_box("dimension:", timeout=3.0) is None:
        run.fail(r, "no_box", "no value box opened on the new dimension")
        return
    run.view(r, "step_12_placed", f"The dimension placed: its value box open, the status bar reading '{first}' (before F6 the second prompt stayed).", settle=0.4)
    said = run.status_text(None, None)
    r.check(first in said, f"the first prompt is back ('{said[:120]}')")
    press("enter")
    time.sleep(0.6)
    run.view(r, "step_12_entered", f"Enter: the box gone, the dimension drawn, the tool running, the status bar still reading '{first}'.", settle=0.4)
    said = run.status_text(None, None)
    r.check(first in said, f"the prompt stands with the tool waiting ('{said[:120]}')")
    press("esc")
    time.sleep(0.5)
    run.view(r, "step_12_ended", "Esc: the tool ended, the status bar's message area empty, the dimension still drawn.", settle=0.4)
    said = run.status_text(None, None)
    r.check(not said.strip(), f"the prompt went with the tool ('{said[:120]}')")


def step_13(run: Run) -> None:
    r = run.begin("13", "Ctrl+N; a sketch; Change Parameters, OK; Fit Point Spline, four clicks, a click on the first", STEP_TEXT[13])
    if not new_document(run, r) or not create_sketch_on_xy(run, r):
        return
    before = run.canvas()
    if open_parameters(run, r) is None:
        return
    opened = run.canvas()
    dialog = (run.parameters() or {}).get("dialog")
    run.view(r, "step_13_table_open", "Change Parameters open: the Parameters dialog, a window of its own titled Parameters, over the middle of the canvas; the right column and the canvas as wide as before (F10).", settle=0.4, mask_status_message=True)
    r.check(opened[2] == before[2], f"the column stayed as it was (canvas {before[2]} px wide, {opened[2]} px with the dialog open)")
    centre = (opened[0] + opened[2] / 2, opened[1] + opened[3] / 2)
    r.check(bool(dialog) and dialog[0] <= centre[0] <= dialog[0] + dialog[2] and dialog[1] <= centre[1] <= dialog[1] + dialog[3], f"the dialog stands over the canvas's middle (dialog {dialog}, canvas {opened})")
    close_parameters(run)
    time.sleep(0.6)
    after = run.canvas()
    run.view(r, "step_13_table_closed", "OK: the dialog gone, the right column and the canvas as wide as before it opened.", settle=0.4, mask_status_message=True)
    r.check(after[2] == before[2], f"the canvas has its width back ({before[2]} px before, {after[2]} px now)")
    run.click_toolbar_button("sketch.spline")
    run.wait_tool("spline")
    cx, cy, cw, ch = run.canvas()
    middle = (cx + cw // 2, cy + ch // 2)
    # p2c4's four points, in canvas pixels: the far end of the zigzag is where the curve turned sharply (a whole run's framing, S43)
    clicks = [(middle[0] + dx, middle[1] + dy) for dx, dy in ((-160, 36), (-90, -42), (-18, 18), (54, -36))]
    before_ids = set(run.entities())
    for point in clicks:
        run.click_at(point)
    run.click_at(clicks[0])
    time.sleep(0.5)
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_13_closed_spline", "The four clicks and the first again: one closed curve through all four, smooth at each; the zigzag crosses itself once, with a rounded end at the last click where it used to turn back on itself.", settle=0.5, mask_status_message=True)
    made = [e for e in run.entities() if e not in before_ids]
    r.check(len(made) == 1 and bool((run.entity(made[0]) or {}).get("closed")), f"one closed spline was made ({made})")
    r.note("Confirm row U91 (the closed fit point spline's curve between its fit points): smooth at every fit point, in chord-length parameters.")


def step_14(run: Run) -> None:
    r = run.begin("14", "Ctrl+N; a sketch; Center Rectangle; a click inside it; Center Diameter Circle, the rim above right; Change Parameters", STEP_TEXT[14])
    if not new_document(run, r) or not create_sketch_on_xy(run, r):
        return
    cx, cy, cw, ch = run.canvas()  # in canvas pixels: a whole run's framing falls to 0.03 px a millimetre (S43)
    centre = (cx + cw // 4, cy + ch // 2)
    corner = (centre[0] + 90, centre[1] - 60)
    if not run.pick_dropdown(r, "sketch.rectangle", "sketch.rectangle.center", "Center Rectangle", "step_14_dropdown_center"):
        return
    run.click_at(centre)
    run.click_at(corner)
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_14_center_badges", "The Center Rectangle: under its centre point the two point-on-curve badges (an L with a dot) stand in a row, a gap between them, neither on a dashed diagonal.", settle=0.5, mask_status_message=True)
    run.click_at((centre[0] - 50, centre[1] + 25))  # inside, between the diagonals
    time.sleep(0.4)
    run.park()
    run.view(r, "step_14_profile_selected", "A click inside it: the profile selected in the sketch blue; the grid's lines seen through the fill, tinted by it, not drawn over it in grey.", settle=0.5, mask_status_message=True)
    picked = run.selection()
    r.check(len(picked) == 1 and picked[0].startswith("profile:"), f"the profile is selected ({picked})")
    press("esc")
    time.sleep(0.3)
    press("c")
    run.wait_tool("circle")
    middle = (cx + cw * 3 // 5, cy + ch * 3 // 5)
    run.click_at(middle)
    rim = (middle[0] + 78, middle[1] - 78)  # 110 px out, 45 degrees above right
    pyautogui.moveTo(*rim, duration=0.3)
    time.sleep(0.2)
    pyautogui.moveTo(rim[0] + 1, rim[1], duration=0.1)
    run.view(r, "step_14_circle_box", "Center Diameter Circle, the cursor on the rim above right of the centre: the Diameter box and its caption stand on the side of the cursor that covers least of the rim (read the view: a 110 px circle cannot leave every side clear of a box and its caption); before N13 they stood below right whatever the rim did.", settle=0.5, mask_status_message=True)
    press("esc")
    time.sleep(0.3)
    press("esc")
    time.sleep(0.3)
    if open_parameters(run, r) is None:
        return
    run.view(r, "step_14_table_header", "Change Parameters open in the sketch: the table's last header reads Comments whole (it read Comme, then Commen); the column opened 12 px wider than before, the other columns as they were.", settle=0.4, mask_status_message=True)
    close_parameters(run)
    time.sleep(0.5)
    r.note("The command line strip's field keeping its width under a message (N13) is p2c4 step 14's to show (step_14_unknown) in the close-out's whole run; tests/ui/sketch/test_sketch_chunk4_command_line.py reads it on pixels.")


def step_15(run: Run) -> None:
    r = run.begin("15", "Ctrl+N; a sketch; T; Esc", STEP_TEXT[15])
    if not new_document(run, r) or not create_sketch_on_xy(run, r):
        return
    run.park()
    shot, origin = run.view(r, "step_15_row", "A new sketch: the Sketch row whole in the window with no scroll bar, Trim's icon in the Modify panel in view and unlit (chunk 6b item N22; before it the row scrolled and Trim started out of view).", settle=0.4, mask_status_message=True)
    shown = (run.toolbar().get("visible") or {}).get("sketch.trim")
    lit = fraction_near(crop(shot, origin, shown), ACCENT, 40) if shown else 1.0
    r.check(bool(shown) and lit < 0.05, f"Trim's icon starts in view and unlit (its place {shown}, accent fraction {lit:.2f})")
    run.key_tool("t", "trim")
    time.sleep(0.4)
    shot, origin = run.view(r, "step_15_trim_lit", "T: Trim running; its icon lit in the accent colour in the Sketch row, where it stood (before N14 the row went back to its left end and Trim's lit button was out of the picture).", settle=0.5, mask_status_message=True)
    shown = (run.toolbar().get("visible") or {}).get("sketch.trim")
    lit = fraction_near(crop(shot, origin, shown), ACCENT, 40) if shown else 0.0
    r.check(bool(shown) and lit > 0.2, f"Trim's button is in view and lit (its part in view {shown}, accent fraction {lit:.2f})")
    where = (run.toolbar().get("buttons") or {}).get("sketch.trim")  # the button's place on the screen: the row's scroll
    press("esc")
    time.sleep(0.5)
    shot, origin = run.view(r, "step_15_esc", "Esc: Trim ended: its button no longer lit, the row where it was with Trim still in view; the Command panel 'No active command'.", settle=0.4, mask_status_message=True)
    shown = (run.toolbar().get("visible") or {}).get("sketch.trim")
    lit = fraction_near(crop(shot, origin, shown), ACCENT, 40) if shown else 0.0
    r.check(bool(shown) and lit < 0.05, f"Trim's button stays in view, no longer lit (accent fraction {lit:.2f})")
    after = (run.toolbar().get("buttons") or {}).get("sketch.trim")
    r.check(where is not None and after == where, f"the row stayed where it was (Trim's button at {where}, then {after})")
    press("esc")


def step_16(run: Run) -> None:
    r = run.begin("16", "Ctrl+N; a sketch, a line; the line clicked; Shift, its end clicked; Esc; S, Down past 2-Point Rectangle; Esc", STEP_TEXT[16])
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 30), 70):  # framed as step 3 is, the line's clicks on the canvas
        return
    draw_line(run, [(-45, 20), (-25, 20)])
    time.sleep(0.3)
    lines = [e for e in run.entities() if e.startswith("L")]
    if not lines:
        r.check(False, f"no line was drawn ({run.entities()})")
        return
    run.click_mm(-35, 20)
    time.sleep(0.4)
    run.park()
    run.view(r, "step_16_line_selected", "The line clicked: the line in the selection blue; the status bar's selection label reads 1 Sketch Line selected (Fusion's type name; before F7, 1 line selected).", settle=0.4, mask_status_message=True)
    said = run.selection_text(None, None)
    r.check(said == "1 Sketch Line selected", f"the label reads 1 Sketch Line selected ('{said}')")
    run.click_mm(-25, 20, hold=("shift",))
    time.sleep(0.4)
    run.park()
    run.view(r, "step_16_mixed", "Shift and the line's end clicked: the line and its end point selected; the label reads 2 objects selected, two types (Confirm row U94; before F7, 1 line, 1 point selected).", settle=0.4, mask_status_message=True)
    said = run.selection_text(None, None)
    r.check(said == "2 objects selected", f"the label reads 2 objects selected ('{said}')")
    press("esc")
    time.sleep(0.3)
    run.park()
    press("s")
    if run.app.wait_for("command_search", True, timeout=2.0) is None:
        r.check(False, "S did not open the command search box")
        return
    order = list((run.app.read().get("command_search") or {}).get("rows") or {})
    if "sketch.rectangle" not in order:
        r.check(False, f"the S list has no 2-Point Rectangle row ({order[:8]})")
        press("esc")
        return
    for _ in range(order.index("sketch.rectangle") + 1):  # the highlight one row past it: its row in view, not lit
        press("down")
    time.sleep(0.4)
    box = run.app.read().get("command_search") or {}
    rect, geometry = (box.get("rows") or {}).get("sketch.rectangle"), box.get("geometry")
    run.view(r, "step_16_search_list", "S, Down past 2-Point Rectangle: the command search's list scrolled, the 2-Point Rectangle row in view and not lit, its shortcut R whole at the right beside the list's scroll bar (before F7 the bar covered half the R).", settle=0.4, mask_status_message=True)
    inside = bool(rect and geometry) and geometry[1] <= rect[1] and rect[1] + rect[3] <= geometry[1] + geometry[3]
    r.check(inside, f"the 2-Point Rectangle row is in view ({rect} in the box {geometry})")
    press("esc")
    time.sleep(0.3)
    r.note(
        "Confirm row U94 (the status bar's words for a selection): Autodesk's type names, the count's wording and the words for more than one type built to the least mechanism. "
        "The status bar cleared when a new document opens is p2c4 step 16's view (step_16_new_document) in the close-out's whole run, and Look At's words chunk5 step 4's; "
        "tests/ui/sketch/test_chunk6b_status_words.py reads all of F7 on pixels, the R's glyph whole by its columns."
    )


def step_17(run: Run) -> None:
    r = run.begin("17", "Ctrl+N; a sketch, a line; nothing selected; M; a click on empty canvas; Enter", STEP_TEXT[17])
    if not new_document(run, r) or not sketch_on_xy(run, r, (-20, 30), 70):
        return
    draw_line(run, [(-45, 20), (-25, 20)])
    run.rest()
    press("esc")
    time.sleep(0.3)
    if not [e for e in run.entities() if e.startswith("L")]:  # a whole run once lost the line to an unframed view (S80)
        r.check(False, f"no line was drawn ({run.entities()})")
        return
    run.key_tool("m", "move")
    if run.wait_dialog("move_dialog") is None:
        run.fail(r, "no_move_dialog", "the Move/Copy dialog did not open")
        return
    time.sleep(0.4)
    run.click_mm(-10, 40)  # empty canvas: nothing picked, the keyboard on the canvas
    time.sleep(0.3)
    run.park()
    run.view(r, "step_17_move_open", "M with nothing selected, then a click on empty canvas: the Move/Copy dialog in the Command panel, Move Object reading Select; the line not selected.", settle=0.4, mask_status_message=True)
    before = run.entities()
    press("enter")
    time.sleep(0.6)
    run.view(r, "step_17_enter_ends", "Enter with nothing picked: Move/Copy ended as every other tool ends (the help: press Enter to finish): the dialog gone, the Command panel reading No active command; the line where it was (before F8 the tool and its dialog stayed).", settle=0.4, mask_status_message=True)
    r.check(not run.tool(), f"the tool ended (the running tool: {run.tool()!r})")
    r.check(run.wait_dialog("move_dialog", timeout=0.5) is None, "the Move/Copy dialog closed")
    r.check(run.entities() == before, "nothing was moved")
    said = run.status_text(None, None)
    r.check("Select the objects to move" in said, f"what the tool said stays on the status bar, S31 ('{said[:80]}')")
    r.note("S44 left Move/Copy's Enter on N4's road; decision 208 asked for this: with something picked Enter is still OK through the dialog, a refusal keeping the tool (U87, F4). tests/ui/sketch/test_chunk6b_enter.py holds it with the other four tools.")


def model_drawn(run: Run, shot, origin) -> tuple[bool, str]:
    """The model's top face on the screen, from the probe: the pixels a little off its centre (where a face sketch's origin
    glyph sits) in the model's shaded grey-blue, at least 100 in every channel, blue the most: not the background, a grid
    line or the sketch's blue (the review of F9)."""
    body = (run.app.read().get("projected") or {}).get("Body1")
    if not body:
        return False, "no Body1 in the document"
    x, y = body["top_centre"]
    image = shot.convert("RGB")
    colours = [image.getpixel((x + dx - origin[0], y + dy - origin[1])) for dx, dy in ((-14, -8), (14, -8), (-14, 8), (14, 8))]
    model = [c for c in colours if min(c) >= 100 and c[0] <= c[1] <= c[2] and c[2] - c[0] <= 40]
    return len(model) >= 3, f"Body1's top face round {body['top_centre']} reads {colours}"


def step_18(run: Run) -> None:
    r = run.begin("18", "Ctrl+N; Ctrl+O inch_box.step; Create Sketch, the top face; Finish Sketch; Ctrl+Z", STEP_TEXT[18])
    if not new_document(run, r):
        return
    pyautogui.hotkey("ctrl", "o")
    if _find_dialog("Open", timeout=5.0) is None:
        r.check(False, "the Open dialog did not appear")
        return
    time.sleep(0.5)
    pyautogui.typewrite(str(INCH_BOX), interval=0.01)
    pyautogui.press("enter")
    run.app.wait_bodies(1, timeout=60.0)
    time.sleep(1.0)
    run.app.activate()
    run.park()
    shot, origin = run.view(r, "step_18_opened", "inch_box.step opened: the 1 x 2 x 0.5 inch block fitted in the canvas, the title reading inch_box.step, Body1 in the Browser.", settle=0.5, mask_status_message=True)
    seen, said = model_drawn(run, shot, origin)
    r.check(seen, f"the model is drawn ({said})")
    if not run.click_toolbar_button("sketch.create"):
        return
    run.app.wait_for("origin_planes", True, timeout=4.0)
    top = None
    for _ in range(12):  # the camera turns to show the planes: the face's centre read again once it has held still
        time.sleep(0.25)
        again = ((run.app.read().get("projected") or {}).get("Body1") or {}).get("top_centre")
        if again is not None and again == top:
            break
        top = again
    if top is None:
        r.check(False, "the probe gives no place for the model's top face")
        return
    run.click_at(top)
    sketch = run.wait_sketch(True)
    if sketch is None:
        run.fail(r, "no_sketch", f"no sketch started on the top face (clicked at {top}); before F9 the face was not found")
        return
    time.sleep(0.8)
    run.park()
    shot, origin = run.view(r, "step_18_on_face", "The top face clicked: a sketch on it, the face seen square on (auto look at), the sketch grid over the model's grey face, Sketch1 in the Browser; before F9 the face could not be found.", settle=0.5, mask_status_message=True)
    plane = (run.app.read().get("sketch") or {}).get("plane") or {}
    normal, height = plane.get("normal") or [], (plane.get("origin") or [0, 0, 0])[2]
    r.check(len(normal) == 3 and abs(normal[2] - 1) < 1e-6 and abs(height - 12.7) < 1e-6, f"the sketch is on the top face, 12.7 mm up, facing +Z (the plane {plane})")
    seen, said = model_drawn(run, shot, origin)
    r.check(seen, f"the model is still drawn under the sketch ({said})")
    finish = run.toolbar().get("finish")
    if not finish:
        r.check(False, "no Finish Sketch button")
        return
    run.click_rect(finish)
    run.wait_sketch(False)
    time.sleep(0.8)
    run.park()
    shot, origin = run.view(r, "step_18_finished", "Finish Sketch: the model where it stood before the sketch, the empty sketch drawing nothing on its top face; Body1 and Sketch1 in the Browser.", settle=0.5, mask_status_message=True)
    seen, said = model_drawn(run, shot, origin)
    r.check(seen, f"the model is still drawn after Finish Sketch ({said})")
    r.check("Sketch1" in (run.app.read().get("browser_sketches") or {}), "Sketch1 is in the Browser")
    run.canvas_keyboard()  # the canvas takes the keyboard: the command line strip keeps Ctrl+Z for its own text (KB B3)
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.8)
    run.park()
    shot, origin = run.view(r, "step_18_undone", "Ctrl+Z: Sketch1 gone from the Browser; the model still drawn, Body1 in the Browser (before F9 the step's undo left no body).", settle=0.5, mask_status_message=True)
    seen, said = model_drawn(run, shot, origin)
    r.check(seen, f"the model is still drawn after the undo ({said})")
    r.check(not (run.app.read().get("browser_sketches") or {}), "no sketch is left in the Browser")
    r.note("Since Phase 2.5 item E19 the model is a design that saves with its sketches (p25c1 step 12); it was view only when F9 was built. tests/ui/sketch/test_chunk6b_step_model.py holds F9 on pixels, the XY plane too.")


def planes_drawn(run: Run, shot, origin) -> tuple[int, float, float]:
    """Create Sketch's origin plane squares on the screen: the canvas pixels off its background, the ViewCube's corner
    and the navigation bar's strip left out; how many and their middle (tests/ui/sketch/test_chunk6b_empty_home.py reads
    them so)."""
    cx, cy, cw, ch = run.canvas()
    image = np.asarray(shot.convert("RGB"), dtype=np.int16)
    region = image[cy - origin[1] : cy - origin[1] + ch - 70, cx - origin[0] : cx - origin[0] + cw]
    off = (np.abs(region - 40) > 14).any(axis=2)
    off[:151, max(0, cw - 150) :] = False  # the ViewCube, 90 px in from the top right corner
    ys, xs = np.nonzero(off)
    if not len(xs):
        return 0, 0.0, 0.0
    return int(len(xs)), cx + float(xs.mean()), cy + float(ys.mean())


def planes_view(run: Run, r: Result, name: str, words: str) -> tuple[int, float, float] | None:
    """Create Sketch, its view and the squares read from it, then Esc: no sketch made."""
    if not run.click_toolbar_button("sketch.create"):
        return None
    if run.app.wait_for("origin_planes", True, timeout=4.0) is None:
        r.check(False, "Create Sketch showed no origin planes")
        return None
    time.sleep(0.6)
    run.rest()  # on the canvas's empty corner: parked off the canvas, the last move over it could leave a square lit (the whole run's step_19_presses)
    shot, origin = run.view(r, name, words, settle=0.5, mask_status_message=True)
    drawn = planes_drawn(run, shot, origin)
    press("esc")
    time.sleep(0.5)
    return drawn


def move_the_view(run: Run) -> None:
    """Four wheel notches in about a point off the middle, then a middle-button pan: as a user leaves a view."""
    cx, cy, cw, ch = run.canvas()
    run.wheel(4, at=(cx + cw // 3, cy + ch // 3))
    run.drag((cx + cw // 2, cy + ch // 2), (cx + cw // 2 + 60, cy + ch // 2 + 25), button="middle", steps=10)
    time.sleep(0.4)
    run.park()


def marking_menu(run: Run, r: Result, direction: str, what: str) -> bool:
    cx, cy, cw, ch = run.canvas()
    if run.right_click((cx + cw // 2, cy + ch // 3)) is None:
        r.check(False, f"the marking menu did not open for {what}")  # a press skipped would let the check pass (F12's review, S85)
        return False
    run.click_item(direction)
    time.sleep(0.8)
    return True


def step_19(run: Run) -> None:
    r = run.begin("19", "Ctrl+N; Create Sketch; Esc; wheel, pan; Home; Create Sketch; Esc; Home x3, Fit x2; Create Sketch; Esc; wheel, pan; Ctrl+N x2; Create Sketch; Esc", STEP_TEXT[19])
    if not new_document(run, r):  # ends with Home: a bare Ctrl+N then, so the first picture is the new design's own
        return
    pyautogui.hotkey("ctrl", "n")
    time.sleep(1.0)
    run.park()
    first = planes_view(run, r, "step_19_new_design", "Ctrl+N, then Create Sketch: the three translucent origin plane squares round the origin from the iso corner, small, in the middle of the canvas above the navigation bar: the view the app launches with (N24, U95).")
    if first is None:
        return
    cx, cy, cw, ch = run.canvas()
    navbar = run.app.read().get("navbar")
    top = (navbar[1] - 12) if navbar else cy + ch - 59  # the canvas keeps the navigation bar and its 12 px margins clear (main_window.OVERLAY_MARGIN)
    middle = (cx + cw / 2, (cy + top) / 2)
    r.check(first[0] > 50 and abs(first[1] - middle[0]) <= 2 and abs(first[2] - middle[1]) <= 2, f"the squares ({first[0]} pixels) stand round ({first[1]:.1f}, {first[2]:.1f}), the middle above the navigation bar ({middle[0]:.1f}, {middle[1]:.1f})")

    def same(again, what: str) -> None:
        r.check(
            again is not None and abs(again[0] - first[0]) <= 0.03 * first[0] and abs(again[1] - first[1]) <= 1.5 and abs(again[2] - first[2]) <= 1.5,
            f"{what}: the squares cover {again[0] if again else None} pixels round ({again[1] if again else 0:.1f}, {again[2] if again else 0:.1f}); after Ctrl+N {first[0]} round ({first[1]:.1f}, {first[2]:.1f})",
        )

    move_the_view(run)
    if not marking_menu(run, r, "nw", "Home"):
        return
    same(planes_view(run, r, "step_19_home", "Zoomed in and panned, then Home: the squares as after Ctrl+N, the same size in the same place (before F12 Home kept the zoom and the place left and zoomed out a little)."), "Home after a zoom and a pan")
    for direction, what in (("nw", "Home 2"), ("nw", "Home 3"), ("ne", "Fit 1"), ("nw", "Home 4"), ("ne", "Fit 2")):
        if not marking_menu(run, r, direction, what):
            return
    same(planes_view(run, r, "step_19_presses", "Home three times and Fit twice more: the squares unchanged (before F12 each press zoomed the empty design out further, the squares shrinking)."), "three more Homes and two Fits")
    move_the_view(run)
    for _ in range(2):
        pyautogui.hotkey("ctrl", "n")
        time.sleep(1.0)
    run.park()
    same(planes_view(run, r, "step_19_new_again", "Zoomed and panned, then Ctrl+N twice: each new design opens on the launch view, the squares as after the first Ctrl+N (before N24 a new design kept the last one's camera)."), "two new designs after a zoom and a pan")
    r.note("U95 (decision 249): the default home view is the launch view; Home in a design that holds geometry frames it as before. tests/ui/sketch/test_chunk6b_empty_home.py holds F12 and N24 on pixels against the launch view, Fit and a lone point too.")


def new_line(sketch: dict, before: set[str]) -> tuple[str, dict] | None:
    """The one line the step added, by the state dump."""
    added = [(eid, e) for eid, e in (sketch.get("entities") or {}).items() if eid not in before and e.get("type") == "line"]
    return added[0] if len(added) == 1 else None


def has_constraint(sketch: dict, kind: str, refs: list[str], ordered: bool = False) -> bool:
    found = [list(c.get("refs") or []) for c in (sketch.get("constraints") or {}).values() if c.get("type") == kind]
    return any(f == refs if ordered else set(f) == set(refs) for f in found)


def press_drag_from(run: Run, r: Result, start_mm, path_mm, name: str, words: str) -> None:
    """L's first press at ``start_mm`` and moves through ``path_mm`` with the button held, the preview's view taken before the
    release; the press waits out Windows' double-click time after the last click (p2c6's press_drag_arc)."""
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    pyautogui.moveTo(*run.mm(*start_mm), duration=0.2)
    time.sleep(0.2)
    pyautogui.mouseDown()
    try:
        for point in path_mm:
            pyautogui.moveTo(*run.mm(*point), duration=0.08)
        run.view(r, name, words, settle=0.5, mask_status_message=True)
    finally:
        pyautogui.mouseUp()
    time.sleep(0.4)


def step_20(run: Run) -> None:
    r = run.begin("20", "Ctrl+N; a sketch; a line; L, press-drag from inside it; Esc; a line and a press-drag tangent arc; L, press-drag from the arc; Esc", STEP_TEXT[20])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    draw_line(run, [(-30, 10), (30, 10)])
    time.sleep(0.3)
    before = set(((run.app.state() or {}).get("sketch") or {}).get("entities") or {})
    run.key_tool("l", "line")
    press_drag_from(run, r, (12, 10), [(13, 14), (15, 20), (18, 26), (20, 30)], "step_20_perpendicular_preview",
                    "L pressed on the line 12 mm right of its middle and dragged up and to the right, the button still down: the rubber band runs straight up off the line, "
                    "square to it, not to the cursor, with the Perpendicular glyph (an upside-down T) beside the cursor.")
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_20_perpendicular_placed", "Released, then Esc: the new line stands on the first one 12 mm right of its middle, square to it, drawn in the sketch blue, with "
             "a Perpendicular badge and a point-on-curve badge (an L with a dot) near its foot.", settle=0.5, mask_status_message=True)
    sketch = (run.app.state() or {}).get("sketch") or {}
    found = new_line(sketch, before)
    if found is None:
        r.check(False, f"one new line placed by the press-drag (entities: {sorted((sketch.get('entities') or {}))})")
        return
    lid, line = found
    (x0, y0), (x1, y1) = line["params"]["start"], line["params"]["end"]
    (ax, ay), (bx, by) = sketch["entities"]["L1"]["params"]["start"], sketch["entities"]["L1"]["params"]["end"]
    square = abs((bx - ax) * (x1 - x0) + (by - ay) * (y1 - y0)) / (math.hypot(bx - ax, by - ay) * math.hypot(x1 - x0, y1 - y0))
    r.check(has_constraint(sketch, "perpendicular", [lid, "L1"]) and has_constraint(sketch, "coincident", [f"{lid}.start", "L1"], ordered=True) and square < 1e-6,
            f"{lid} from ({x0:.2f}, {y0:.2f}) to ({x1:.2f}, {y1:.2f}): Perpendicular to L1 and its start coincident on L1 (cosine {square:.1e})")

    press("l")
    run.wait_tool("line")
    run.click_mm(-40, -25)
    run.click_mm(-10, -25)
    press_drag_arc(run, (-10, -25), (0, -15))
    press("esc")
    time.sleep(0.4)
    sketch = (run.app.state() or {}).get("sketch") or {}
    arc_id = next((eid for eid, e in (sketch.get("entities") or {}).items() if e.get("type") == "arc"), None)
    if arc_id is None:
        r.check(False, "the press-drag tangent arc to start from")
        return
    arc = sketch["entities"][arc_id]["params"]
    (cx, cy), radius = arc["center"], arc["radius"]
    a0, a1 = arc["start_angle"], arc["end_angle"]
    angle = (a0 + a1) / 2 + (a1 - a0) / 6  # inside the arc, off its middle
    on = (cx + radius * math.cos(angle), cy + radius * math.sin(angle))
    tangent, radial = (-math.sin(angle), math.cos(angle)), (math.cos(angle), math.sin(angle))
    far = (on[0] + 18 * tangent[0] + 3 * radial[0], on[1] + 18 * tangent[1] + 3 * radial[1])
    before = set(sketch.get("entities") or {})
    run.key_tool("l", "line")
    press_drag_from(run, r, on, [(on[0] + k * (far[0] - on[0]) / 4, on[1] + k * (far[1] - on[1]) / 4) for k in range(1, 5)], "step_20_tangent_preview",
                    "L pressed on the arc between its middle and its end and dragged off its tangent, the button still down: the rubber band runs along the arc's tangent at "
                    "the press, not to the cursor, with the Tangent glyph beside the cursor.")
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_20_tangent_placed", "Released, then Esc: the new line leaves the arc at the press, touching it there and running on along its tangent, with a Tangent "
             "badge and a point-on-curve badge near its foot.", settle=0.5, mask_status_message=True)
    sketch = (run.app.state() or {}).get("sketch") or {}
    found = new_line(sketch, before)
    if found is None:
        r.check(False, f"one new line placed by the press-drag from the arc (entities: {sorted((sketch.get('entities') or {}))})")
        return
    lid, line = found
    (x0, y0), (x1, y1) = line["params"]["start"], line["params"]["end"]
    reach = abs((x1 - x0) * (cy - y0) - (y1 - y0) * (cx - x0)) / math.hypot(x1 - x0, y1 - y0)
    on_arc = abs(math.dist((x0, y0), (cx, cy)) - radius)
    r.check(has_constraint(sketch, "tangent", [lid, arc_id]) and has_constraint(sketch, "coincident", [f"{lid}.start", arc_id], ordered=True) and abs(reach - radius) < 1e-6 and on_arc < 1e-6,
            f"{lid}: Tangent to {arc_id} and its start coincident on it (the centre {reach:.4f} mm from the line, the radius {radius:.4f}; the start {on_arc:.1e} mm off the arc)")
    r.note("Confirm row U98 (decision 210, the plan's CN1): Autodesk's help settles only Line's press-drag from a chain's end (a tangent arc); a press-drag from inside a line "
           "drawing a line perpendicular to it, and from an arc a line tangent to it, is the reference's inference, built as its expectation. "
           "tests/ui/sketch/test_chunk6b_line_press_drag.py holds both on pixels.")


COMB_VIOLET = (200, 120, 230)  # theme.SKETCH_COMB


def comb_mask(run: Run, shot, origin):
    """The comb's violet pixels on the canvas (within 40 of the theme's colour in each channel)."""
    cx, cy, cw, ch = run.canvas()
    image = np.asarray(crop(shot, origin, (cx, cy, cw, ch)).convert("RGB")).astype(int)
    return np.all(np.abs(image - np.array(COMB_VIOLET)) <= 40, axis=2)


def comb_pixels(run: Run, shot, origin) -> int:
    return int(comb_mask(run, shot, origin).sum())


def comb_reach(run: Run, shot, origin) -> int:
    """The area of the box round the comb's violet pixels: its teeth's reach off the spline. Ten teeth at Scale 2 hold
    about as many violet pixels as the starting comb, but reach twice as far (p2c6b step 21's first real run)."""
    ys, xs = np.nonzero(comb_mask(run, shot, origin))
    return int((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)) if len(xs) else 0


def step_21(run: Run) -> None:
    r = run.begin("21", "Ctrl+N; a sketch; a spline, Enter; the spline clicked, right-click, Toggle Curvature Display; Density 10, Scale 2; OK; right-click, Toggle Curvature Display", STEP_TEXT[21])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    run.click_toolbar_button("sketch.spline")
    run.wait_tool("spline")
    for x, y in ((-30.0, -10.0), (-10.0, 12.0), (10.0, -6.0), (30.0, 10.0)):
        run.click_mm(x, y)
    press("enter")  # the spline in progress finished, the tool ended
    time.sleep(0.5)
    splines = run.entity_ids("spline")
    if not splines:
        r.check(False, "no spline to show a comb on")
        return
    info = run.entity(splines[0])
    on = body_point(info)
    run.click_at(on)
    time.sleep(0.4)
    if not choose_from_list(run, r, on, "sketch.spline.comb", "Toggle Curvature Display", "step_21_list"):
        return
    run.park()
    shot, origin = run.view(r, "step_21_dialog", "Toggle Curvature Display chosen: the spline's violet curvature comb drawn, its teeth on the side away from each turn; "
                            "Setup Curvature Display open in the Command panel with Density (a whole number) and Scale (1.00) and OK and Cancel.", settle=0.6, mask_status_message=True)
    dialog = run.app.read().get("modify_dialog") or {}
    first = comb_pixels(run, shot, origin)
    first_reach = comb_reach(run, shot, origin)
    r.check(dialog.get("name") == "comb_dialog" and {"comb_density", "comb_scale", "comb_ok"} <= set(dialog.get("widgets") or {}) and first > 100,
            f"Setup Curvature Display open (dialog {dialog.get('name')}, widgets {sorted(dialog.get('widgets') or {})}) and the comb drawn ({first} violet pixels)")
    if not type_field(run, r, "comb_dialog", "density", "10") or not type_field(run, r, "comb_dialog", "scale", "2"):
        return
    run.park()
    shot, origin = run.view(r, "step_21_density_scale", "Density 10 and Scale 2 typed: the comb at once with ten teeth, about twice as long as before, the dialog still open.",
                            settle=0.6, mask_status_message=True)
    longer = comb_pixels(run, shot, origin)
    reach = comb_reach(run, shot, origin)
    r.check(reach > first_reach * 1.4, f"the comb redrawn reaching further at Scale 2 (its box {reach} square pixels, {first_reach} at the start; the view's reading counts the ten teeth)")
    ok = widget_rect(run, r, "comb_dialog", "ok")
    if ok is None:
        return
    run.click_rect(ok)
    time.sleep(0.5)
    run.park()
    shot, origin = run.view(r, "step_21_ok", "OK: Setup Curvature Display gone, the Command panel back to No active command; the comb as it was set, ten teeth twice as long.",
                            settle=0.6, mask_status_message=True)
    kept = comb_pixels(run, shot, origin)
    r.check(run.app.read().get("modify_dialog") is None and kept > longer * 0.85, f"OK closed the dialog and kept the comb ({kept} violet pixels; {longer} before OK)")
    if not choose_from_list(run, r, on, "sketch.spline.comb", "Toggle Curvature Display", "step_21_list_again"):
        return
    run.park()
    shot, origin = run.view(r, "step_21_off", "Toggle Curvature Display again: the comb gone and no dialog opened; the spline as before.", settle=0.6, mask_status_message=True)
    gone = comb_pixels(run, shot, origin)
    r.check(run.app.read().get("modify_dialog") is None and gone < 20, f"the comb gone with no dialog ({gone} violet pixels)")
    press("esc")
    r.note("Confirm row U99 (Autodesk names the dialog, Setup Curvature Display, and its Density and Scale; Density's 2 to 100 is its Curvature Comb Analysis "
           "page's): the number boxes, the live preview, Cancel taking the command back and each spline's own settings are built to the least mechanism. "
           "tests/ui/sketch/test_chunk6b_comb_settings.py holds them on pixels, Cancel and Esc too.")


def refused_pick(run: Run, r: Result, at_mm, label: str, noun: str, name: str) -> None:
    """A tangent circle tool running: a click on a curve it cannot take, the status bar's words read, nothing picked."""
    run.click_mm(*at_mm)
    time.sleep(0.4)
    run.park()
    words = f"{label} takes lines only, not a {noun}: pick a line"
    run.view(r, name, f"{label}, the {noun.split()[-1].lower()} clicked: the status bar reads '{words}'; the curve not drawn selected, nothing picked.", settle=0.4)
    said = run.status_text(None, None)
    sketch = (run.app.state() or {}).get("sketch") or {}
    r.check(said.startswith(words[:40]) and not sketch.get("selection"),
            f"refused in plain words ('{said[:120]}'), nothing picked (selection {sketch.get('selection')})")


def step_22(run: Run) -> None:
    r = run.begin("22", "Ctrl+N; a sketch; a line and its press-drag tangent arc; a circle; 2-Tangent Circle, the arc, the circle, the line; Esc; 3-Tangent Circle, the arc, the circle; Esc",
                  STEP_TEXT[22])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    run.key_tool("l", "line")
    run.click_mm(-40, -25)
    run.click_mm(-10, -25)
    press_drag_arc(run, (-10, -25), (0, -15))
    press("esc")
    time.sleep(0.4)
    run.key_tool("c", "circle")
    run.click_mm(-20, 15)
    run.click_mm(-12, 15)
    press("esc")
    time.sleep(0.4)
    sketch = (run.app.state() or {}).get("sketch") or {}
    entities = sketch.get("entities") or {}
    arc_id = next((eid for eid, e in entities.items() if e.get("type") == "arc"), None)
    circle_id = next((eid for eid, e in entities.items() if e.get("type") == "circle"), None)
    line_id = next((eid for eid, e in entities.items() if e.get("type") == "line"), None)
    if arc_id is None or circle_id is None or line_id is None:
        r.check(False, f"a line, an arc and a circle to click (entities: {sorted(entities)})")
        return
    arc = entities[arc_id]["params"]
    middle = (arc["start_angle"] + arc["end_angle"]) / 2
    on_arc = (arc["center"][0] + arc["radius"] * math.cos(middle), arc["center"][1] + arc["radius"] * math.sin(middle))
    circle = entities[circle_id]["params"]
    on_circle = (circle["center"][0] + circle["radius"], circle["center"][1])
    (x0, y0), (x1, y1) = entities[line_id]["params"]["start"], entities[line_id]["params"]["end"]

    if not run.pick_dropdown(r, "sketch.circle", "sketch.circle.2tangent", "2-Tangent Circle", "step_22_dropdown_2tangent"):
        return
    refused_pick(run, r, on_arc, "2-Tangent Circle", "Sketch Arc", "step_22_two_arc")
    refused_pick(run, r, on_circle, "2-Tangent Circle", "Sketch Circle", "step_22_two_circle")
    run.click_mm((x0 + x1) / 2, (y0 + y1) / 2)
    time.sleep(0.4)
    run.park()
    run.view(r, "step_22_two_line", "The line clicked: taken, drawn in the selection colour; the tool waiting for its second line.", settle=0.4, mask_status_message=True)
    sketch = (run.app.state() or {}).get("sketch") or {}
    r.check(sketch.get("selection") == [line_id] and sketch.get("tool") == "circle.2tangent", f"the line picked (selection {sketch.get('selection')}, tool {sketch.get('tool')})")
    press("esc")
    time.sleep(0.4)
    press("esc")
    time.sleep(0.3)

    if not run.pick_dropdown(r, "sketch.circle", "sketch.circle.3tangent", "3-Tangent Circle", "step_22_dropdown_3tangent"):
        return
    refused_pick(run, r, on_arc, "3-Tangent Circle", "Sketch Arc", "step_22_three_arc")
    refused_pick(run, r, on_circle, "3-Tangent Circle", "Sketch Circle", "step_22_three_circle")
    press("esc")
    time.sleep(0.3)
    circles = [eid for eid, e in (((run.app.state() or {}).get("sketch") or {}).get("entities") or {}).items() if e.get("type") == "circle"]
    r.check(circles == [circle_id], f"no circle made from the refused picks (circles {circles})")
    r.note("Decision 211: Fusion's 2-Tangent and 3-Tangent Circle take lines only (SKT-CREATE-CIRCLES: 'select 2 lines', 'select 3 lines'); the refusal's words "
           "are JJ CAD's, Fusion's object names in them. tests/ui/sketch/test_chunk6b_tangent_circles.py holds both tools on the status bar's pixels.")


def arc_of(sketch: dict, arc_id: str, fraction: float = 0.2) -> tuple[tuple[float, float], tuple[float, float]]:
    """An arc's middle (half way round its sweep) and a point on it ``fraction`` of the way from its start, in sketch mm."""
    arc = sketch["entities"][arc_id]["params"]
    (cx, cy), radius, a0, a1 = arc["center"], arc["radius"], arc["start_angle"], arc["end_angle"]

    def on(angle: float) -> tuple[float, float]:
        return (cx + radius * math.cos(angle), cy + radius * math.sin(angle))

    return on((a0 + a1) / 2), on(a0 + (a1 - a0) * fraction)


def glide(target, step_px: int = 8) -> None:
    """The pointer taken to ``target`` (screen pixels) in steps of ``step_px`` at most, each reaching the app before the
    next, as a hand's move does: a running tool's value boxes follow the cursor 26 px to its right, and a move in a few
    long jumps towards them lands on a box, which then takes the click (step 23)."""
    x0, y0 = pyautogui.position()
    steps = max(1, math.ceil(math.dist((x0, y0), target) / step_px))
    for i in range(1, steps + 1):
        pyautogui.moveTo(round(x0 + (target[0] - x0) * i / steps), round(y0 + (target[1] - y0) * i / steps))
        time.sleep(0.03)


def step_23(run: Run) -> None:
    r = run.begin("23", "Ctrl+N; a sketch; two lines with press-drag arcs; L, Shift over the lower arc, Shift-click, a click, Esc; Point, a click, Esc; Midpoint, the point, the upper arc",
                  STEP_TEXT[23])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    for y in (-25.0, 10.0):
        run.key_tool("l", "line")
        run.click_mm(-40, y)
        run.click_mm(-10, y)
        press_drag_arc(run, (-10, y), (5, y + 15))
        press("esc")
        time.sleep(0.4)
    sketch = (run.app.state() or {}).get("sketch") or {}
    arcs = sorted((eid for eid, e in (sketch.get("entities") or {}).items() if e.get("type") == "arc"),
                  key=lambda eid: sketch["entities"][eid]["params"]["center"][1])
    if len(arcs) != 2:
        r.check(False, f"two press-drag arcs (entities: {sorted(sketch.get('entities') or {})})")
        return
    lower, upper = arcs
    # near the arc's start, well short of its middle: the Midpoint glyph stands beside the cursor, and from 0.3 of the
    # way round it lay over the marker on the arc's middle once `frame` reached its aim (chunk 6b item N22's reading)
    middle, near_start = arc_of(sketch, lower, 0.10)
    _middle, further = arc_of(sketch, lower, 0.17)
    before = set(sketch.get("entities") or {})
    run.key_tool("l", "line")
    pyautogui.moveTo(*run.mm(*near_start), duration=0.2)
    pyautogui.keyDown("shift")
    try:
        # a move with Shift held, a few pixels along the arc: the first real run's 0.2 mm was under a pixel, so no move
        # reached the app and its marker stayed the on-curve one of the move before Shift (S108)
        pyautogui.moveTo(*run.mm(*further), duration=0.15)
        time.sleep(0.3)
        run.view(r, "step_23_shift_marker", "L, Shift held over the lower arc near its start: the blue-cyan midpoint marker (a small triangle) on the arc's middle, "
                 "away from the cursor, and the Midpoint glyph beside the cursor.", settle=0.4, mask_status_message=True)
        pyautogui.click()
    finally:
        pyautogui.keyUp("shift")
    time.sleep(0.4)
    # The line's end, right of the navigation bar and above it, reached in steps shorter than the Length and Angle boxes
    # stand from the cursor. One quick move down to the right (pyautogui takes a 0.2 s move in four jumps) set the pointer
    # down on the Length box itself, 26 px right of where the cursor last was: the canvas had no more moves, the box
    # stayed, and the click went to it, so no line was made (chunk 6b item N22's whole runs, at 4.84 px a millimetre,
    # where `frame` now reaches its aim, S119; a hand's move reaches the app every few pixels and never overtakes a box).
    glide(run.mm(32, -30))
    time.sleep(0.4)
    r.note(f"at the line's end before the click: the tool's boxes {[(b.get('purpose'), b.get('text')) for b in run.value_boxes()]} (a note)")
    pyautogui.click()
    time.sleep(0.3)
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_23_shift_placed", "The Shift-click, a click, Esc: a new line from the lower arc's middle down to the right, a Midpoint badge (an outlined "
             "downward triangle) beside the arc's middle.", settle=0.5, mask_status_message=True)
    sketch = (run.app.state() or {}).get("sketch") or {}
    found = new_line(sketch, before)
    if found is None:
        r.check(False, f"one new line from the arc's middle (entities: {sorted(sketch.get('entities') or {})})")
        return
    lid, line = found
    middle, _start = arc_of(sketch, lower)
    off = math.dist(line["params"]["start"], middle)
    r.check(has_constraint(sketch, "midpoint", [f"{lid}.start", lower]) and off < 1e-6, f"{lid}'s start held at {lower}'s middle by a Midpoint ({off:.1e} mm off it)")

    run.click_toolbar_button("sketch.point")
    run.wait_tool("point")
    run.click_mm(25, -3)  # level and plumb with no point: a dwell's tracking writes nothing
    press("esc")
    time.sleep(0.4)
    sketch = (run.app.state() or {}).get("sketch") or {}
    points =[eid for eid, e in (sketch.get("entities") or {}).items() if e.get("type") == "point"]
    if len(points) != 1:
        r.check(False, f"one point placed (points {points})")
        return
    _middle, upper_low = arc_of(sketch, upper)
    run.click_toolbar_button("sketch.constraint.midpoint")
    run.wait_tool("constraint.midpoint")
    run.click_mm(25, -3)
    run.click_mm(*upper_low)
    time.sleep(0.4)
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_23_tool", "Midpoint, the point, the upper arc: the point gone from below the arcs to the upper arc's middle, a Midpoint badge beside it.",
             settle=0.5, mask_status_message=True)
    sketch = (run.app.state() or {}).get("sketch") or {}
    upper_middle, _low = arc_of(sketch, upper)
    at = sketch["entities"][points[0]]["params"]["at"]
    r.check(has_constraint(sketch, "midpoint", [points[0], upper]) and math.dist(at, upper_middle) < 1e-6,
            f"{points[0]} held at {upper}'s middle by a Midpoint (at ({at[0]:.3f}, {at[1]:.3f}), the middle ({upper_middle[0]:.3f}, {upper_middle[1]:.3f}))")
    r.note("Reference 9.2: Midpoint takes a point and a line or an arc; 2.3: Shift forces a midpoint. tests/ui/sketch/test_chunk6b_arc_midpoint.py holds the "
           "marker, the badge and the press-drag from an arc's middle on pixels.")


GRIDS_BUTTON, GRIDS_MENU, GRID_ENTRY = "cmd:view.grids_menu", "menu:view.grids_menu", "action:view.grid_settings"
GRID_REFUSAL = "Major Grid Spacing must be a length, such as 10 mm"


def open_grid_settings(run: Run, r: Result, menu_view: str = "") -> bool:
    """The navigation bar's Grids and Snaps clicked, Grid Settings clicked in its menu: both found and read through UI
    Automation, the clicks pyautogui's; the menu's grab is kept as ``menu_view`` when one is named."""
    button = run.control(GRIDS_BUTTON, within="navbar")
    if button is None:
        r.check(False, f"the navigation bar has no Grids and Snaps (UI Automation found no {GRIDS_BUTTON} in it)")
        return False
    run.click_control(button)
    menu = run.app.wait_for("popup_menu", True, timeout=3.0)
    if not menu:
        r.check(False, "the Grids and Snaps menu did not open")
        return False
    time.sleep(0.35)
    if menu_view:
        _image, _origin, path = run.shot_region(menu_view, menu["rect"])
        r.screenshots.append(path)
    entry = run.control(GRID_ENTRY, within=GRIDS_MENU)
    if entry is None:
        r.check(False, f"the Grids and Snaps menu lists Grid Settings: UI Automation found no {GRID_ENTRY} in it (the probe lists {list(menu.get('actions') or {})})")
        press("esc")
        return False
    if menu_view:
        r.check(text_matches(entry.name, "Grid Settings", 0.8), f"the Grids and Snaps menu lists Grid Settings ('{entry.name}')")
    run.click_control(entry)
    run.app.wait_for("popup_menu", False, timeout=3.0)
    deadline = time.time() + 3.0
    while time.time() < deadline and (run.modify_dialog() or {}).get("name") != "grid_dialog":
        time.sleep(0.05)
    if (run.modify_dialog() or {}).get("name") != "grid_dialog":
        r.check(False, "Grid Settings did not open beside the canvas")
        return False
    time.sleep(0.3)
    return True


def click_choice(run: Run, r: Result, key: str) -> bool:
    """A click on Grid Settings' Adaptive or Fixed, on its round mark at the left of its row."""
    rect = widget_rect(run, r, "grid_dialog", key)
    if rect is None:
        return False
    pyautogui.moveTo(rect[0] + 10, rect[1] + rect[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.3)
    return True


def click_grid_ok(run: Run, r: Result) -> bool:
    ok = widget_rect(run, r, "grid_dialog", "ok")
    if ok is None:
        return False
    run.click_rect(ok)
    time.sleep(0.4)
    return True


def grid_levels(run: Run, shot, origin, xs, y: float = 12.5) -> list[int]:
    """How light the canvas is on the sketch's vertical grid lines x = ``xs`` (mm), read at height ``y`` between the
    horizontal ones: the lightest red value within a pixel of each point (the background about 40, a line lighter)."""
    out = []
    for x in xs:
        px, py = run.mm(x, y)
        box = (px - origin[0] - 1, py - origin[1] - 1, px - origin[0] + 2, py - origin[1] + 2)
        out.append(int(np.asarray(shot.convert("RGB").crop(box))[:, :, 0].max()))
    return out


def adaptive_spacing(ppm: float) -> float:
    """The adaptive grid's spacing at ``ppm`` pixels a millimetre (reference 2.2: the smallest 1-2-5 step 24 px apart or more);
    the app's own series (``jjcad/core/sketch/grid.py``) written out again, as far as a step framed at a few pixels a
    millimetre needs it: the hands-on scripts import nothing of the app they drive."""
    return next((s for s in (0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0) if s * ppm >= 24.0), 100.0)


def step_24(run: Run) -> None:
    r = run.begin("24", "Ctrl+N; a sketch; Grids and Snaps, Grid Settings; Fixed, 20, 4, OK; Snap to grid, Line, two clicks, Esc; Grid Settings, wide, OK; Cancel; "
                  "Grid Settings, Adaptive, OK", STEP_TEXT[24])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    run.park()
    if not open_grid_settings(run, r, "step_24_menu"):
        return
    run.park()
    run.view(r, "step_24_dialog", "Grids and Snaps, Grid Settings: Grid Settings open beside the canvas, Adaptive chosen and Fixed under it, Major Grid Spacing "
             "(10 mm) and Minor Subdivisions (5) greyed, OK and Cancel; the sketch's grid as it was.", settle=0.5, mask_status_message=True)
    widgets = (run.modify_dialog() or {}).get("widgets") or {}
    wanted = {"grid_adaptive", "grid_fixed", "grid_major", "grid_subdivisions", "grid_ok", "grid_cancel"}
    adaptive = run.control("grid_adaptive", within="dock:command_dialogs")
    r.check(wanted <= set(widgets) and adaptive is not None and adaptive.checked is True and not widgets["grid_major"]["enabled"] and not widgets["grid_subdivisions"]["enabled"],
            f"Grid Settings open with Adaptive chosen (UI Automation: {adaptive.checked if adaptive else 'not found'}) and Fixed's two fields greyed (widgets {sorted(widgets)})")
    if not click_choice(run, r, "fixed") or not type_field(run, r, "grid_dialog", "major", "20") or not type_field(run, r, "grid_dialog", "subdivisions", "4"):
        return
    if not click_grid_ok(run, r):
        return
    run.wait_dialog_gone()
    run.park()
    shot, origin = run.view(r, "step_24_fixed", "Fixed, Major Grid Spacing 20, Minor Subdivisions 4, OK: Grid Settings gone; the sketch's grid with major lines 20 mm "
                            "apart and three fainter minor lines between each pair, 5 mm apart.", settle=0.6, mask_status_message=True)
    background, minor, major = grid_levels(run, shot, origin, (22.5, 25.0, 20.0))
    r.check(run.modify_dialog() is None and minor >= background + 4 and major >= minor + 4,
            f"the Fixed grid drawn: the major line x = 20 mm ({major}) lighter than the minor line x = 25 mm ({minor}), that lighter than the canvas between them at 22.5 mm ({background})")

    box = run.palette_box("snap_grid")
    if box is None:
        r.check(False, "the Snap to grid box is not on screen in the palette")
        return
    pyautogui.moveTo(box[0] + 9, box[1] + box[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.3)
    before = set(((run.app.state() or {}).get("sketch") or {}).get("entities") or {})
    run.click_toolbar_button("sketch.line")
    run.wait_tool("line")
    run.click_mm(7.3, -21.8)
    run.click_mm(23.6, -8.9)
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_24_snapped", "Snap to grid ticked in the palette; Line, a click near (7, -22), a click near (24, -9), Esc: the line drawn from one minor grid "
             "crossing to another, (5, -20) to (25, -10), not where the clicks were.", settle=0.5, mask_status_message=True)
    found = new_line((run.app.state() or {}).get("sketch") or {}, before)
    if found is None:
        r.check(False, "one line drawn with Snap to grid on")
    else:
        start, end = found[1]["params"]["start"], found[1]["params"]["end"]
        r.check(math.dist(start, (5.0, -20.0)) < 1e-6 and math.dist(end, (25.0, -10.0)) < 1e-6,
                f"the clicks snapped to the 5 mm minor step: the line from ({start[0]:.3f}, {start[1]:.3f}) to ({end[0]:.3f}, {end[1]:.3f})")
    box = run.palette_box("snap_grid")  # back to the default
    if box:
        pyautogui.moveTo(box[0] + 9, box[1] + box[3] // 2, duration=0.2)
        pyautogui.click()
        time.sleep(0.3)

    if not open_grid_settings(run, r) or not type_field(run, r, "grid_dialog", "major", "wide") or not click_grid_ok(run, r):
        return
    run.park()
    run.view(r, "step_24_refused", f"Grid Settings again, Major Grid Spacing wide, OK: Grid Settings still open, under its fields '{GRID_REFUSAL}', "
             "the status bar reading the same; the grid as it was.", settle=0.5)
    message = run.control_text("grid_message", within="dock:command_dialogs")
    said = run.status_text(None, None)
    r.check((run.modify_dialog() or {}).get("name") == "grid_dialog" and message == GRID_REFUSAL and said.startswith(GRID_REFUSAL),
            f"refused in plain words, the dialog open (its message '{message}', the status bar '{said[:120]}')")
    cancel = widget_rect(run, r, "grid_dialog", "cancel")
    if cancel is None:
        return
    run.click_rect(cancel)
    run.wait_dialog_gone()
    run.park()
    time.sleep(0.5)
    shot, origin = run.app.screenshot()
    again = grid_levels(run, shot, origin, (22.5, 25.0, 20.0))
    same = all(abs(a - b) <= 2 for a, b in zip(again, (background, minor, major), strict=True))  # a renderer's noise of a level is no change
    r.check(run.modify_dialog() is None and same, f"Cancel closed Grid Settings and changed nothing (the grid's levels {again}, before {[background, minor, major]})")

    if not open_grid_settings(run, r) or not click_choice(run, r, "adaptive") or not click_grid_ok(run, r):
        return
    run.wait_dialog_gone()
    run.park()
    shot, origin = run.view(r, "step_24_adaptive", "Grid Settings, Adaptive, OK: Grid Settings gone; the grid's lines all alike again, spaced by the zoom, no fainter "
                            "lines between them; the snapped line as it was.", settle=0.6, mask_status_message=True)
    step = adaptive_spacing(run.px_per_mm())
    k = max(1, round(10.0 / step))
    between, first, second = grid_levels(run, shot, origin, (step * (k + 0.5), step * k, step * (k + 1)))
    r.check(run.modify_dialog() is None and min(first, second) >= between + 4 and abs(first - second) < 4,
            f"the adaptive grid back: lines {step:g} mm apart at {run.px_per_mm():.2f} px a millimetre, x = {step * k:g} mm ({first}) and {step * (k + 1):g} mm ({second}) "
            f"alike and lighter than the canvas between them ({between})")
    r.note("Autodesk's 'How to edit your grid spacing in Fusion': the navigation toolbar's Grids and Snaps menu, Grid Settings, 'Change from Adaptive or Fixed', Fixed "
           "setting 'major grid spacing length, and the amount of subdivisions'. Confirm row U101: the dialog's place and fields, the settings app-wide, the fainter "
           "minor lines. tests/ui/sketch/test_chunk6b_grid_settings.py holds the Fixed grid, the snap and the refusal on pixels.")


def badge_boxes(run: Run, kind: str) -> dict[str, list[list[int]]]:
    """The probe's badge rectangles (screen pixels) of the sketch's constraints of one type, by constraint."""
    sketch = run.sketch() or {}
    kinds = sketch.get("constraint_types") or {}
    return {cid: rects for cid, rects in (sketch.get("badges") or {}).items() if kinds.get(cid) == kind}


def step_25(run: Run) -> None:
    r = run.begin("25", "Ctrl+N; a sketch; eight lines and an upright line; Mirror, the eight, the upright line, OK; Ctrl+N; a sketch; a triangle; 3-Tangent Circle, its three lines",
                  STEP_TEXT[25])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    rows = [-16.0 + 4.0 * i for i in range(8)]
    for y in rows:
        draw_line(run, [(-38.0, y + 3.0), (-22.0, y)])  # well off level: no Horizontal is inferred, so each carries its Symmetry badge alone
    draw_line(run, [(6.0, -9.0), (6.0, 9.0)])  # the mirror line, off the sketch's y axis
    press("esc")
    time.sleep(0.4)
    sketch = (run.app.state() or {}).get("sketch") or {}
    lines = {eid: e["params"] for eid, e in (sketch.get("entities") or {}).items() if e.get("type") == "line"}
    upright = next((eid for eid, p in lines.items() if abs(p["start"][0] - p["end"][0]) < 0.5 and abs(p["start"][0] - 6.0) < 1.0), None)
    if upright is None or len(lines) != 9:
        r.check(False, f"eight lines and the upright mirror line to pick (lines {sorted(lines)})")
        return
    if not run.click_toolbar_button("sketch.mirror"):
        return
    run.wait_tool("mirror")
    for y in rows:
        run.click_mm(-30.0, y + 1.5)
    selector = widget_rect(run, r, "mirror_dialog", "line")
    if selector is None:
        return
    run.click_rect(selector)
    time.sleep(0.3)
    run.click_mm(6.0, -6.0)
    time.sleep(0.4)
    ok = widget_rect(run, r, "mirror_dialog", "ok")
    if ok is None:
        return
    run.click_rect(ok)
    run.wait_dialog_gone()
    run.park()
    run.view(r, "step_25_mirror", "Mirror, the eight lines, the upright line, OK: eight copies right of the upright line; each line and each copy with a Symmetry badge "
             "(a bracket pair) beside it; the mirror line's eight Symmetry badges in one column beside it, inside its length, none past its ends.", settle=0.6, mask_status_message=True)
    boxes = badge_boxes(run, "symmetric")
    top, bottom = run.mm(6.0, 9.0)[1], run.mm(6.0, -9.0)[1]
    column_x = run.mm(6.0, 0.0)[0]
    on_line = [rect for rects in boxes.values() for rect in rects if abs(rect[0] + rect[2] / 2 - column_x) <= 24]
    r.check(len(boxes) == 8 and len(on_line) == 8 and all(top - 2 <= rect[1] and rect[1] + rect[3] <= bottom + 2 for rect in on_line),  # the probe's boxes are whole pixels
            f"eight Symmetry constraints ({len(boxes)}), their eight badges on the mirror line inside its length (rows {sorted(rect[1] for rect in on_line)}, the line's ends at {top} and {bottom})")

    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    corners = [(-28.0, -16.0), (28.0, -16.0), (0.0, 32.497)]  # side 56
    draw_line(run, [corners[0], corners[1], corners[2], corners[0]])
    press("esc")
    time.sleep(0.4)
    if not run.pick_dropdown(r, "sketch.circle", "sketch.circle.3tangent", "3-Tangent Circle", "step_25_dropdown_3tangent"):
        return
    for a, b in ((corners[0], corners[1]), (corners[1], corners[2]), (corners[2], corners[0])):
        run.click_mm(a[0] + (b[0] - a[0]) * 0.25, a[1] + (b[1] - a[1]) * 0.25)  # a quarter along each, away from where the circle will touch it
    time.sleep(0.5)
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_25_tangent_circle", "3-Tangent Circle, the triangle's three lines: the circle inside the triangle touching each side at its middle; a pair of Tangent "
             "badges (a circle with a line) where it touches each side, none stacked at the circle's right.", settle=0.6, mask_status_message=True)
    sketch = (run.app.state() or {}).get("sketch") or {}
    circles = [e["params"] for e in (sketch.get("entities") or {}).values() if e.get("type") == "circle"]
    boxes = badge_boxes(run, "tangent")
    if len(circles) != 1:
        r.check(False, f"one circle made by 3-Tangent Circle (circles {len(circles)})")
        return
    cx, cy, radius = circles[0]["center"][0], circles[0]["center"][1], circles[0]["radius"]
    touches = [((corners[i][0] + corners[(i + 1) % 3][0]) / 2, (corners[i][1] + corners[(i + 1) % 3][1]) / 2) for i in range(3)]
    far = []
    for rects in boxes.values():
        for rect in rects:
            middle = (rect[0] + rect[2] / 2, rect[1] + rect[3] / 2)
            if min(math.dist(middle, run.mm(*touch)) for touch in touches) > 34:
                far.append(rect)
    r.check(len(boxes) == 3 and all(len(rects) == 2 for rects in boxes.values()) and not far,
            f"three Tangent constraints ({len(boxes)}), each with its two badges within 34 px of a touch point (badges elsewhere: {far}); the circle at ({cx:.2f}, {cy:.2f}), radius {radius:.2f}")
    r.note("Reference 9.2: one Tangent badge per entity near the tangent point. Decision 212 (a Confirm row; Autodesk's Mirror page has no words on badges): each copy keeps a "
           "Symmetry badge beside its piece, the mirror line's in a column on the line, inside its length. tests/ui/sketch/test_chunk6b_badge_placement.py holds both on pixels.")


def step_27(run: Run) -> None:
    r = run.begin("27", "Ctrl+N; a sketch; an upright line; a V whose apex is clicked onto it; Symmetric, the V's two lines, the upright line", STEP_TEXT[27])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    draw_line(run, [(6.0, -14.0), (6.0, 14.0)])  # the line of symmetry, off the sketch's y axis
    time.sleep(0.3)
    draw_line(run, [(-10.0, -6.0), (6.0, 6.0)])  # the apex clicked onto the upright line, which ends the chain (reference 5.1)
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    draw_line(run, [(6.0, 6.0), (20.0, -1.0)])  # from the apex, joined there; the open ends not mirrored
    time.sleep(0.4)
    run.park()
    run.view(r, "step_27_drawn", "An upright line, and a V of two lines whose apex is on the upright line, joined there; the V's right end higher than its left end.",
             settle=0.5, mask_status_message=True)
    sketch = (run.app.state() or {}).get("sketch") or {}
    lines = {eid: e["params"] for eid, e in (sketch.get("entities") or {}).items() if e.get("type") == "line"}
    upright = next((eid for eid, p in lines.items() if abs(p["start"][0] - p["end"][0]) < 0.5 and abs(p["start"][0] - 6.0) < 1.0), None)
    legs = sorted((eid for eid in lines if eid != upright), key=lambda eid: min(lines[eid]["start"][0], lines[eid]["end"][0]))
    if upright is None or len(legs) != 2:
        drawn = {eid: (tuple(round(v, 2) for v in p["start"]), tuple(round(v, 2) for v in p["end"])) for eid, p in lines.items()}
        r.check(False, f"the upright line and the V's two lines to pick (lines {drawn})")
        return
    run.click_toolbar_button("sketch.constraint.symmetric")
    run.wait_tool("constraint.symmetric")
    run.click_mm(-2.0, 0.0)  # the left leg, half way along
    run.click_mm(13.0, 2.5)  # the right leg, half way along
    run.click_mm(6.0, -10.0)  # the upright line, below the V
    time.sleep(0.5)
    said = run.status_text(None, None)
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_27_symmetric", "Symmetric, the V's left line, its right line, the upright line: the V's right end moved to mirror its left end across the upright "
             "line, both ends at one height; the apex still on the upright line, the two lines still meeting there; a Symmetry badge beside each of the three lines; "
             "no refusal on the status bar.", settle=0.6, mask_status_message=True)
    r.check("already satisfied" not in said.lower() and "cannot" not in said.lower(), f"no refusal when the third line is picked (the status bar read '{said}')")
    sketch = (run.app.state() or {}).get("sketch") or {}
    entities = sketch.get("entities") or {}
    if not all(eid in entities for eid in (*legs, upright)):
        r.check(False, f"the three lines still there ({sorted(entities)})")
        return
    left, right = (entities[eid]["params"] for eid in legs)
    apex_l = min((left["start"], left["end"]), key=lambda p: math.dist(p, (6.0, 6.0)))
    apex_r = min((right["start"], right["end"]), key=lambda p: math.dist(p, (6.0, 6.0)))
    open_l = left["end"] if apex_l is left["start"] else left["start"]
    open_r = right["end"] if apex_r is right["start"] else right["start"]
    axis = entities[upright]["params"]  # as solved: the upright line is not fixed, so the Symmetry may move it
    (ax, ay), (bx, by) = axis["start"], axis["end"]
    dx, dy = bx - ax, by - ay

    def foot(p):
        t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)
        return (ax + t * dx, ay + t * dy)

    mirrored = (2 * foot(open_l)[0] - open_l[0], 2 * foot(open_l)[1] - open_l[1])
    r.check(
        has_constraint(sketch, "symmetric", [*legs, upright]) and math.dist(open_r, mirrored) < 1e-6 and math.dist(apex_l, apex_r) < 1e-6 and math.dist(apex_l, foot(apex_l)) < 1e-6,
        f"a Symmetry on {legs[0]}, {legs[1]} about {upright}: the open ends ({open_l[0]:.3f}, {open_l[1]:.3f}) and ({open_r[0]:.3f}, {open_r[1]:.3f}) mirrored, "
        f"the apex at ({apex_l[0]:.3f}, {apex_l[1]:.3f}) joined and on the line",
    )
    r.note("Backlog P27, Confirm row U73 (chunk 5 decision 58): Autodesk's SKT-CONSTRAIN-SYMMETRY does not cover two lines joined on the line of symmetry; the "
           "expectation is that Fusion accepts it. tests/unit/sketch/test_constraints.py holds it headless, the apex clicked onto the line or joined alone.")


def step_28(run: Run) -> None:
    r = run.begin("28", "Ctrl+N; a sketch; a circle; Rectangular Pattern 3 x 2, Spacing; the far copy's box unticked; Suppress unticked; ticked; unticked; OK", STEP_TEXT[28])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    seed, radius = (-30.0, -10.0), 5.0
    p2c5.draw_circle(run, seed, radius)
    name = "pattern_rectangular_dialog"
    if not p2c5.click_button(run, r, "sketch.pattern.rectangular", "pattern.rectangular"):
        return
    if run.wait_dialog(name) is None:
        run.fail(r, "no_pattern_dialog", "the Rectangular Pattern dialog did not open")
        return
    time.sleep(0.4)
    run.click_mm(seed[0] + radius, seed[1])
    time.sleep(0.3)
    if not p2c5.pick_combo(run, r, name, "distance_type", 1, "Spacing", "step_28_spacing", "The circle selected (Objects '1 selected'); Distance Type reads Spacing; a preview of the copies, each with a check box."):
        return
    for key, text in (("distance1", "20"), ("quantity2", "2"), ("distance2", "15")):
        p2c5.type_field(run, r, name, key, text)
    time.sleep(0.5)
    suppress = p2c5.widget_rect(run, r, name, "suppress", "the Suppress row")  # out of view in the Command panel: a FAIL (decisions 43 and 62)
    if suppress is None:
        return
    far = (seed[0] + 40.0, seed[1] + 15.0)
    x, y = run.mm(*far)
    pyautogui.moveTo(x + 10, y - 10, duration=0.2)  # the far copy's check box, 10 px right of and above its centre (CHECK_OFFSET)
    pyautogui.click()
    time.sleep(0.5)
    run.park()
    run.view(r, "step_28_suppress_on", "Suppress ticked, the far copy's box unticked: a check box beside each of the five copies, four ticked, the far one (right, upper row) "
             "empty and its copy not drawn; the dialog's last row reads Suppress with a tick.", settle=0.5, mask_status_message=True)
    pyautogui.moveTo(suppress[0] + 8, suppress[1] + suppress[3] // 2, duration=0.2)  # the Suppress box
    pyautogui.click()
    time.sleep(0.5)
    run.park()
    run.view(r, "step_28_suppress_off", "Suppress unticked: no check box on the canvas; all five copies previewed, the far one back; the dialog's Suppress row with no tick.",
             settle=0.5, mask_status_message=True)
    pyautogui.moveTo(suppress[0] + 8, suppress[1] + suppress[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.5)
    run.park()
    run.view(r, "step_28_suppress_again", "Suppress ticked again: the five check boxes back as they were, the far one empty and its copy not drawn.", settle=0.5, mask_status_message=True)
    pyautogui.moveTo(suppress[0] + 8, suppress[1] + suppress[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.4)
    if not p2c5.ok_dialog(run, r, name):
        run.fail(r, "pattern_not_made", "OK did not close the dialog")
        return
    run.park()
    run.view(r, "step_28_made", "OK with Suppress unticked: six circles, three in each row, the far one made; one pattern badge.", settle=0.5, mask_status_message=True)
    sketch = (run.app.state() or {}).get("sketch") or {}
    circles = [e["params"] for e in (sketch.get("entities") or {}).values() if e.get("type") == "circle"]
    centres = sorted((round(c["center"][0], 3), round(c["center"][1], 3)) for c in circles)
    drawn = min(centres, default=seed)  # the seed as drawn: the lowest, leftmost centre (a click lands within a pixel of its aim)
    made_far = (drawn[0] + 40.0, drawn[1] + 15.0)
    r.check(len(circles) == 6 and any(math.dist(c, made_far) < 1e-3 for c in centres), f"six circles made, the far copy 40 mm right of and 15 mm above the seed among them (centres {centres})")
    r.note("Backlog P29 (decision 73): Autodesk's Tips, SKT-CREATE-RECTANGULAR-PATTERN: 'Uncheck the Suppress setting to turn off suppression for the pattern. "
           "The check boxes are removed from the canvas.' Confirm row U103: no Autodesk page says whether Suppress starts ticked; built ticked, as JJ CAD "
           "showed the boxes before. tests/ui/sketch/test_chunk6b_pattern_suppress.py holds it on pixels, with decision 127's tick over the light part.")


def pick_unit_type(run: Run, r: Result, dialog: str, key: str, order: list[str], label: str) -> bool:
    """A dialog's unit list: a real click opens it, the arrow keys move from the entry it shows, Enter picks (KB B17)."""
    name = f"{dialog[: -len('_dialog')]}_{key}"
    current = run.control_text(name, within="dock:command_dialogs")
    rect = p2c5.widget_rect(run, r, dialog, key)
    if rect is None or current not in order:
        r.check(False, f"the {key.replace('_', ' ')} list is not in view or reads '{current}'")
        return False
    run.click_rect(rect)
    time.sleep(0.4)
    delta = order.index(label) - order.index(current)
    if delta:
        press("down" if delta > 0 else "up", abs(delta))
    press("enter")
    time.sleep(0.4)
    now = run.control_text(name, within="dock:command_dialogs")
    r.check(now == label, f"the {key.replace('_', ' ')} list reads {label} (UI Automation '{now}')")
    return now == label


UNIT_TYPES = ["Centimeter", "Millimeter", "Meter", "Inch", "Foot"]  # Fusion's Unit Type list, in its order


def step_29(run: Run) -> None:
    r = run.begin("29", "Ctrl+N; Units row, the ruler button; Foot, Centimeter, Set as Default, OK; Ctrl+N; the profile button, Preferences; Millimeter, Apply, OK; Ctrl+N", STEP_TEXT[29])
    if not new_document(run, r) or not open_units(run, r, "browser"):
        return
    greyed = (run.widget("units_dialog", "set_default") or {}).get("enabled")
    r.check(greyed is False, f"Set as Default is greyed while Unit Type reads Millimeter, the default already (Confirm row U104; the probe reads enabled {greyed})")
    seen = []
    for label in ("Foot", "Meter", "Inch", "Millimeter", "Centimeter"):  # each of the five reached by the arrow keys, Centimeter last
        if not choose_unit_type(run, r, label):
            return
        seen.append(label)
        if label == "Foot":
            run.park()
            run.view(r, "step_29_foot", "Change Active Units in the Command panel: Unit Type reads Foot; under it the row Set as Default with an empty check box (a light grey outline, F15); OK and Cancel "
                     "in view; the Browser's row still reads Units: mm (nothing changes before OK).", settle=0.5, mask_status_message=True)
    r.check(sorted(seen) == sorted(UNIT_TYPES), f"the Unit Type list holds Fusion's five, each picked in turn ({seen})")
    box = p2c5.widget_rect(run, r, "units_dialog", "set_default", "the Set as Default row")
    if box is None:
        return
    live = (run.widget("units_dialog", "set_default") or {}).get("enabled")
    r.check(live is True, f"Set as Default is live once another unit is chosen (the probe reads enabled {live})")
    pyautogui.moveTo(box[0] + 8, box[1] + box[3] // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.4)
    run.park()
    run.view(r, "step_29_set_default", "Unit Type reads Centimeter and Set as Default is ticked; OK and Cancel in view.", settle=0.5, mask_status_message=True)
    ticked = (run.widget("units_dialog", "set_default") or {}).get("checked")
    r.check(ticked is True, f"Set as Default is ticked after a click on its box (the probe reads {ticked})")
    if not p2c5.ok_dialog(run, r, "units_dialog"):
        run.fail(r, "units_ok", "OK did not close the Change Active Units dialog")
        return
    run.park()
    run.view(r, "step_29_cm", "OK: the dialog gone; the Browser's row under Document Settings reads Units: cm.", settle=0.5, mask_status_message=True)
    units_are(run, r, "cm", "Centimeter with Set as Default, OK")
    if not new_document(run, r):
        return
    time.sleep(0.6)
    run.park()
    run.view(r, "step_29_new_design_cm", "Ctrl+N, Don't Save: a new, empty design whose Browser row reads Units: cm, the default Set as Default wrote.", settle=0.5, mask_status_message=True)
    units_are(run, r, "cm", "a new design starts in the default unit")

    bar = run.app.read().get("app_bar") or {}
    profile = bar.get("app.profile_menu")
    if not profile:
        r.check(False, "no profile button on the app bar")
        return
    others = [rect[0] + rect[2] for cid, rect in bar.items() if cid != "app.profile_menu" and rect]
    shot, origin = run.app.screenshot()
    window_right = origin[0] + shot.width
    r.check(profile[0] >= max(others, default=0) and window_right - 24 <= profile[0] + profile[2] <= window_right,
            f"the profile button is the last of the app bar, at the window's right edge (the button {profile}, the other buttons end at {max(others, default=0)}, the window's right edge {window_right})")
    r.check(np.count_nonzero(np.asarray(crop(shot, origin, profile).convert("L")) > 150) >= 12, "the profile button's icon is drawn")
    run.click_rect(profile)
    menu = run.app.wait_for("popup_menu", True, timeout=3.0)
    time.sleep(0.4)
    entries = [entry["text"] for entry in ((menu or {}).get("actions") or {}).values()]
    if not menu or "action:app.preferences" not in (menu.get("actions") or {}):
        r.check(False, f"the profile menu has no Preferences entry ({entries})")
        press("esc")
        return
    _image, _origin, path = run.shot_region("step_29_profile_menu", menu["rect"])
    r.screenshots.append(path)
    r.check(entries == ["Preferences"], f"the profile menu holds Preferences alone, JJ CAD having no account ({entries})")
    run.click_rect(menu["actions"]["action:app.preferences"]["rect"])
    if run.wait_dialog("preferences_dialog") is None:
        run.fail(r, "no_preferences", "Preferences did not open in the Command panel")
        return
    time.sleep(0.4)
    run.park()
    run.view(r, "step_29_preferences", "Preferences, opened from the profile button (a person in a circle), the last button at the app bar's right end: in the Command panel "
             "the heading Default Units: Design, under it Default units for a new design and a list reading Centimeter; Apply, OK and Cancel in view.",
             settle=0.5, mask_status_message=True)
    p2c5.dialog_in_view(run, r, "preferences_dialog", ("page", "default_units", "apply", "cancel"))
    shown = run.control_text("preferences_default_units", within="dock:command_dialogs")
    r.check(shown == "Centimeter", f"Preferences reads the unit Set as Default wrote (UI Automation '{shown}')")
    if not pick_unit_type(run, r, "preferences_dialog", "default_units", UNIT_TYPES, "Millimeter"):
        return
    if not p2c5.click_widget(run, r, "preferences_dialog", "apply"):
        return
    time.sleep(0.4)
    run.park()
    run.view(r, "step_29_applied", "Millimeter picked and Apply clicked: Preferences still open, its list reading Millimeter; this design's row still reads Units: cm.",
             settle=0.5, mask_status_message=True)
    r.check(run.widget("preferences_dialog", "ok") is not None, "Apply leaves Preferences open")
    units_are(run, r, "cm", "Apply leaves the open design's unit as it was")
    if not p2c5.ok_dialog(run, r, "preferences_dialog"):
        run.fail(r, "preferences_ok", "OK did not close Preferences")
        return
    if not new_document(run, r):
        return
    time.sleep(0.6)
    run.park()
    run.view(r, "step_29_new_design_mm", "Preferences closed by OK; Ctrl+N: a new, empty design whose Browser row reads Units: mm again.", settle=0.5, mask_status_message=True)
    units_are(run, r, "mm", "a new design starts in the unit Preferences applied")
    r.note("Autodesk's support article 'How to change units in Autodesk Fusion': 'Click the profile in the upper right corner of Fusion. Select Preferences from the drop-down "
           "menu. Click Design under Default Units. Change the Default units for a new design to the desired unit. Choose Apply. Click OK.' Decision 270: JJ CAD has no "
           "account, so the menu holds Preferences alone, a labelled difference; the dialog's look beyond those words is a Confirm row (S136). "
           "tests/ui/sketch/test_preferences.py and test_document_units.py hold it on pixels.")


def step_30(run: Run) -> None:
    r = run.begin("30", "Ctrl+N; Create Sketch; the Browser's XZ plane row clicked", STEP_TEXT[30])
    if not new_document(run, r) or not run.click_toolbar_button("sketch.create"):
        return
    planes = run.app.wait_for("origin_planes", True, timeout=4.0) or {}
    time.sleep(1.2)  # the squares on the screen (the camera does not move for them)
    run.park()
    run.view(r, "step_30_waiting", "Create Sketch waiting: the three origin planes drawn on the canvas, the status bar asking for a plane; the Browser's Origin folder "
             "lists XY plane, XZ plane and YZ plane, Sketches (0).", settle=0.5)
    r.check(bool(planes), f"Create Sketch shows the origin planes ({sorted(planes)})")
    rows = [c for c in run.controls_named("browser_tree", kind="TreeItem") if c.name == "XZ plane"]
    if not rows:
        r.check(False, "the Browser lists no XZ plane row under Origin")
        press("esc")
        return
    x, y, w, h = rows[0].rect
    pyautogui.moveTo(x + min(30, w // 2), y + h // 2, duration=0.25)  # on the row's words
    pyautogui.click()
    if run.wait_sketch(True) is None:
        run.fail(r, "no_sketch", f"the click on the Browser's XZ plane row at ({x + min(30, w // 2)}, {y + h // 2}) started no sketch")
        press("esc")
        return
    time.sleep(0.8)
    run.park()
    run.view(r, "step_30_sketch_on_xz", "The XZ plane's row clicked in the Browser: a sketch open on that plane, the canvas showing its grid face on and no origin plane "
             "squares; the Browser lists Sketches (1) with Sketch1; the status bar no longer asks for a plane.", settle=0.6, mask_status_message=True)
    state = run.app.state() or {}
    plane = ((state.get("sketch") or {}).get("plane")) or {}
    names = [f.get("name") for f in ((state.get("document") or {}).get("features") or [])]
    r.check(plane == {"kind": "origin", "name": "XZ"} and names == ["Sketch1"], f"the sketch is Sketch1 on the XZ origin plane (the state's plane {plane}, features {names})")
    r.check(not (run.app.read().get("origin_planes") or {}), "the origin plane squares have left the canvas")
    r.note("Backlog P34, decision 177, Confirm row U105: Autodesk's 'Edit a sketch' lists origin planes as valid selections for Create Sketch and 'Selection in Fusion' "
           "says objects are clicked in the canvas, the Browser or the Timeline; no page says in words that the row's click makes the sketch, built to that reading. "
           "tests/ui/sketch/test_chunk6b_browser_plane.py holds the three planes, a tool key's pending tool and Insert DXF's selector on pixels.")


def step_31(run: Run) -> None:
    r = run.begin("31", "Ctrl+N; a sketch; a long line cut in two by Trim between two uprights; Extend twice; a circle cut by a line and Trim; Extend", STEP_TEXT[31])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    for points in ([(-35.0, 14.0), (10.0, 14.0)], [(-18.0, 6.0), (-18.0, 22.0)], [(-6.0, 6.0), (-6.0, 22.0)]):
        draw_line(run, points)
        time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    if not p2c5.click_button(run, r, "sketch.trim", "trim"):
        return
    run.click_mm(-12.0, 14.0)  # the piece of the long line between the two uprights
    time.sleep(0.5)
    press("esc")
    time.sleep(0.3)
    run.park()
    run.view(r, "step_31_two_lines", "A long horizontal line cut in two by Trim: a left part ending on the first upright and a right part starting on the second, "
             "a gap between the uprights; both parts on one straight line.", settle=0.5, mask_status_message=True)

    def level() -> list[tuple[float, float]]:
        entities = ((run.app.state() or {}).get("sketch") or {}).get("entities") or {}
        spans = [(e["params"]["start"], e["params"]["end"]) for e in entities.values() if e.get("type") == "line"]
        return sorted((round(min(a[0], b[0]), 2), round(max(a[0], b[0]), 2)) for a, b in spans if abs(a[1] - b[1]) < 0.5 and abs(a[1] - 14.0) < 1.5)

    parts = level()
    r.check(len(parts) == 2, f"Trim left two parts of the long line (their x spans {parts})")
    if not p2c5.click_button(run, r, "sketch.extend", "extend"):
        return
    pyautogui.moveTo(*run.mm(-22.0, 14.0), duration=0.25)  # near the left part's right-hand end
    time.sleep(0.6)
    run.click_mm(-22.0, 14.0)  # the next intersection: the second upright, at the very place the right part begins
    time.sleep(0.6)
    after_first = level()
    pyautogui.moveTo(*run.mm(-9.0, 14.5), duration=0.25)
    pyautogui.moveTo(*run.mm(-9.0, 14.0), duration=0.2)  # near the end again: Extend goes on (U20)
    time.sleep(0.6)
    run.view(r, "step_31_join_preview", "Extend, the left part clicked once: it now reaches the second upright; the pointer near its end again: a red preview "
             "from there along the right part to that part's far end, and no further.", settle=0.4, mask_status_message=True)
    run.click_mm(-9.0, 14.0)
    time.sleep(0.6)
    said = run.status_text(None, None)
    run.park()
    run.view(r, "step_31_one_line", "Clicked: one horizontal line again, from the long line's left end to its right end, crossing both uprights; "
             "the status bar says the line was extended to join the other and is one line now.", settle=0.5)
    whole = level()
    r.check(len(after_first) == 2 and abs(after_first[0][1] - (-6.0)) < 1.0, f"the first Extend reaches the second upright, the next intersection (the parts' x spans {after_first})")
    r.check(len(whole) == 1 and abs(whole[0][0] - (-35.0)) < 1.0 and abs(whole[0][1] - 10.0) < 1.0, f"the second Extend makes one line of the two (x spans {whole})")
    r.check("one line now" in said, f"the status bar says so ('{said}')")
    press("esc")
    time.sleep(0.3)

    # right of the uprights: continued, they would cross the circle, and Extend reaches a line's extension (decision 7)
    centre, radius = (22.0, -8.0), 9.0
    p2c5.draw_circle(run, centre, radius)
    time.sleep(0.4)
    draw_line(run, [(8.0, -11.0), (36.0, -11.0)])  # crossing the circle below its centre
    time.sleep(0.4)
    if not p2c5.click_button(run, r, "sketch.trim", "trim"):
        return
    run.click_mm(centre[0], centre[1] - radius)  # the circle's lower piece, under the line
    time.sleep(0.5)
    press("esc")
    time.sleep(0.3)

    def rounds() -> list[tuple[str, float]]:
        entities = ((run.app.state() or {}).get("sketch") or {}).get("entities") or {}
        return sorted((e["type"], round(float(e["params"]["radius"]), 2)) for e in entities.values() if e.get("type") in ("arc", "circle"))

    trimmed = rounds()
    r.check([kind for kind, _radius in trimmed] == ["arc"], f"Trim left an arc above the line ({trimmed})")
    if not p2c5.click_button(run, r, "sketch.extend", "extend"):
        return
    near_end = (centre[0] + radius * math.cos(math.asin(-2.0 / radius)), centre[1] - 2.0)  # on the arc, 1 mm above the line, at its right-hand end
    pyautogui.moveTo(*run.mm(near_end[0], near_end[1] + 0.5), duration=0.25)
    pyautogui.moveTo(*run.mm(*near_end), duration=0.2)
    time.sleep(0.6)
    run.view(r, "step_31_circle_preview", "A circle cut by a line and trimmed to the arc above it; Extend, the pointer near the arc's right-hand end: a red preview "
             "of the rest of the circle, under the line, round to the arc's other end.", settle=0.4, mask_status_message=True)
    run.click_mm(*near_end)
    time.sleep(0.6)
    said = run.status_text(None, None)
    run.park()
    run.view(r, "step_31_circle", "Clicked: the arc is a whole circle again, crossing the line at both places; the status bar says the arc was extended all the way "
             "round and is a circle now.", settle=0.5)
    closed = rounds()
    r.check(len(closed) == 1 and closed[0][0] == "circle" and abs(closed[0][1] - trimmed[0][1]) < 0.01, f"the arc became a circle of the same radius ({trimmed} -> {closed})")
    r.check("a circle now" in said, f"the status bar says so ('{said}')")
    r.note("Backlog P24, Confirm row U106: the Fusion API's SketchCurve.extend, Return Value: 'If the extend joins a curve to another, the two original curves are deleted "
           "and a new curve is returned' and 'If an arc is extended so as to become a circle, the original arc is deleted and a new circle is returned'. What the one curve "
           "keeps of the other's constraints, and that a crossing at the place the other curve begins is reached first, are built to the least mechanism. "
           "tests/unit/sketch/test_extend_merge.py and tests/ui/sketch/test_chunk6b_extend_merge.py hold it.")


def step_32(run: Run) -> None:
    r = run.begin("32", "Ctrl+N; a sketch; a spline of four clicks, Enter; a line ending on the spline's end; the line clicked; O; the cursor below the line; 8 in Offset position; OK", STEP_TEXT[32])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    run.click_toolbar_button("sketch.spline")
    run.wait_tool("spline")
    for x, y in ((-10.0, 25.0), (5.0, 20.0), (15.0, 5.0), (10.0, -10.0)):
        run.click_mm(x, y)
    press("enter")  # the spline finished, the tool ended
    time.sleep(0.5)
    # the line second, ending on the spline's end: a corner (a spline started on a line's end would leave it tangent, reference 5.8)
    draw_line(run, [(-30.0, -10.0), (10.0, -10.0)])
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.click_mm(-10.0, -10.0)  # the line
    time.sleep(0.3)
    run.key_tool("o", "offset")
    if run.wait_dialog("offset_dialog") is None:
        run.fail(r, "no_offset_dialog", "the Offset dialog did not open in the Command panel")
        return
    time.sleep(0.5)
    below = run.at(-10.0, -30.0)  # below the line: the outside of the corner
    pyautogui.moveTo(*below, duration=0.3)
    time.sleep(0.4)
    if not type_field(run, r, "offset_dialog", "distance", "8"):
        return
    time.sleep(0.4)
    pyautogui.moveTo(*below, duration=0.3)
    time.sleep(0.4)
    reading = run.control_text("offset_curves", within="dock:command_dialogs")
    r.check(p2c5.selector_matches(reading, "2 curves (an open chain)"), f"the line's chain is the line and the spline ('{reading}')")
    run.view(r, "step_32_preview", "A spline from the upper left curving down to a corner, a line from that corner to the left, both in the selection colour. The Offset "
             "dialog: Sketch curves '2 curves (an open chain)', Offset position 8, no refusal under its fields. A preview 8 mm outside both curves: below the line and to "
             "the right of the spline, the two met at one sharp corner below and to the right of the joint, nothing drawn past it.", settle=0.4, mask_status_message=True)
    if not p2c5.ok_dialog(run, r, "offset_dialog"):
        run.fail(r, "ok_did_not_close", "OK did not close the Offset dialog: the corner was refused")
        return
    said = run.status_text(None, None)
    run.park()
    shot, origin = run.view(r, "step_32_offset", "OK: a second line 8 mm below the first and a second curve 8 mm to the right of the spline (its fit points drawn as grey dots "
                            "along it), met at one sharp corner; the line's copy runs on past the line's own right-hand end to reach it; an offset dimension reading 8 between the two lines, the offset badge "
                            "(two short strokes with a tie) beside its text, between the two lines and inside the line's length, both read (F21); the dialog gone; the status bar reads 'Offset this line's chain of 2 curves by 8 mm'.", settle=0.6)
    entities = ((run.app.state() or {}).get("sketch") or {}).get("entities") or {}
    lines = [e["params"] for e in entities.values() if e.get("type") == "line"]
    splines = sorted((e["params"] for e in entities.values() if e.get("type") == "spline"), key=lambda p: len(p["fit"]))
    copy_line = next((p for p in lines if abs(p["start"][1] + 18.0) < 0.5 and abs(p["end"][1] + 18.0) < 0.5), None)
    r.check(len(lines) == 2 and len(splines) == 2 and copy_line is not None, f"one copy per curve: {len(lines)} lines and {len(splines)} splines, the line's copy 8 mm below it")
    if copy_line is None or len(splines) != 2:
        return
    corner = max(copy_line["start"], copy_line["end"], key=lambda p: p[0])  # its right-hand end
    fit = splines[1]["fit"]
    fit = fit if math.dist(fit[0], corner) <= math.dist(fit[-1], corner) else fit[::-1]
    bend = abs((fit[1][0] - fit[0][0]) * (fit[2][1] - fit[0][1]) - (fit[1][1] - fit[0][1]) * (fit[2][0] - fit[0][0])) / math.dist(fit[0], fit[2])
    r.check(corner[0] > 10.5, f"the line's copy runs on past the line's own end (x = 10) to the corner (its end at x = {corner[0]:.2f} mm)")
    r.check(math.dist(fit[0], corner) < 1e-6, f"the spline's copy ends at that very corner ({math.dist(fit[0], corner):.1e} mm apart)")
    r.check(bend < 1e-6, f"the copy's first stretch from the corner is straight, the end tangent carried on (its second fit point {bend:.1e} mm off the line through the first and the third)")
    r.check(p2c5.blue_near(shot, origin, run.at(*corner), 1), "the sharp corner is drawn: sketch blue at its place")
    r.check(not p2c5.blue_near(shot, origin, run.at(corner[0] + 3.0, corner[1]), 2), "nothing runs on past the corner along the line's copy")
    r.check("chain of 2 curves by 8 mm" in said, f"the status bar reads the offset ('{said}')")
    # F21 (decision 282, Confirm row U54): the badge stands clear of its dimension's text, the two boxes as the app drew them
    sketch = run.sketch() or {}
    badge = next((rects[0] for cid, rects in (sketch.get("badges") or {}).items() if (sketch.get("constraint_types") or {}).get(cid) == "offset" and rects), None)
    text = next(iter((sketch.get("dimensions") or {}).values()), None)
    if badge is None or text is None:
        r.check(False, f"the offset badge and the offset dimension's text are both drawn (badge {badge}, text {text})")
    else:
        across = min(badge[0] + badge[2], text[0] + text[2]) - max(badge[0], text[0])
        down = min(badge[1] + badge[3], text[1] + text[3]) - max(badge[1], text[1])
        r.check(min(across, down) <= 1, f"the offset badge at {badge} stands clear of its dimension's text at {text} (they share {across} px across and {down} px down)")
        a, b = run.at(-30.0, -14.0), run.at(10.0, -14.0)
        r.check(min(a[0], b[0]) <= badge[0] and badge[0] + badge[2] <= max(a[0], b[0]), f"the badge at {badge} lies inside the line's length (x {a[0]} to {b[0]})")
    r.note("Backlog P25, decision 213, Confirm row U107: Autodesk's help SKT-OFFSET and the API's OffsetConstraintInput pages name no rule for a sketch offset's corner (the API's "
           "OffsetCornerTypes, with its Extended fill, is the wire-body offset's); isTopologyMatched defaults to true, so the copy is one curve per source. "
           "tests/unit/sketch/test_offset_spline_corner.py and tests/ui/sketch/test_chunk6b_offset_spline_corner.py hold it.")


def open_insert_dxf(run: Run, r: Result, path: Path) -> bool:
    """Insert DXF from the toolbar with a sketch open, the file chosen in the native selection."""
    if not run.click_toolbar_button("sketch.insert_dxf") or run.wait_dialog("insert_dxf_dialog") is None:
        run.fail(r, "no_insert_dxf_dialog", "the Insert DXF dialog did not open in the Command panel")
        return False
    choose = run.control("insert_dxf_file")
    if choose is None:
        run.fail(r, "no_file_button", "the Insert DXF dialog has no Select DXF File button")
        return False
    run.click_control(choose)
    if not insert_file(run, r, "Select DXF File", path):
        return False
    time.sleep(0.6)
    return True


def step_33(run: Run) -> None:
    r = run.begin("33", "Ctrl+N; a sketch; Insert DXF, r12_bracket.dxf; X Distance 20; HOLES unticked; Esc; Insert DXF, the file, X Distance 20, OK", STEP_TEXT[33])
    if not new_document(run, r) or not sketch_on_xy(run, r, (40, 20), 90):
        return
    if not open_insert_dxf(run, r, DATA / "r12_bracket.dxf"):
        return
    run.park()
    shot, origin = run.view(r, "step_33_shown", "The Insert DXF dialog with r12_bracket.dxf chosen, Plane/Sketch reading Sketch1, the missing-units note, X and Y Distance 0 "
                            "and the layers OUTLINE (7), HOLES (2) and DETAIL (2) ticked. On the canvas the bracket in the preview blue before OK: an L of 60 by 40 with its "
                            "corner on the sketch origin, a rounded inside corner, two small circles and a half circle, the view fitted to it so it fills the canvas's middle (F22); nothing in the "
                            "Fix green.", settle=0.5, mask_status_message=True)
    outline = [(30.0, 0.0), (60.0, 5.0), (40.0, 10.0), (10.0, 28.0), (5.0, 40.0), (0.0, 20.0)]  # a place on each of the outline's six lines
    holes = [(40.0, 7.5), (5.0, 32.5)]  # the top of each of the HOLES layer's circles
    on = [near(shot, origin, run.at(x, y), is_preview_blue) for x, y in outline + holes]
    entities = ((run.app.state() or {}).get("sketch") or {}).get("entities") or {}
    r.check(all(on), f"the bracket is shown in the preview blue where the file has it, the DXF origin on the sketch origin (the outline's six lines and the two circles: {on})")
    r.check(not entities and canvas_count(run, shot, origin, is_fix_green) == 0, f"nothing is inserted before OK ({len(entities)} curves in the sketch, no Fix green on the canvas)")
    # F22 (decision 283, Confirm row U108): the view was fitted to the bracket when its file was chosen; its box on the canvas
    canvas_rect = run.canvas()
    corners = [run.at(0.0, 0.0), run.at(60.0, 40.0)]
    wide, high = abs(corners[1][0] - corners[0][0]), abs(corners[1][1] - corners[0][1])
    inside = all(canvas_rect[0] <= x <= canvas_rect[0] + canvas_rect[2] and canvas_rect[1] <= y <= canvas_rect[1] + canvas_rect[3] for x, y in corners)
    r.check(inside and max(wide / canvas_rect[2], high / canvas_rect[3]) >= 0.6,
            f"the view is fitted to the shown bracket: its 60 x 40 mm box is {wide} x {high} px on a canvas of {canvas_rect[2]} x {canvas_rect[3]} px, wholly on it: {inside}")
    frame(run, r, (40, 20), 90)  # room for the bracket to move 20 mm: the view is fitted when a file is chosen, not when a distance is typed
    if not type_field(run, r, "insert_dxf_dialog", "x", "20"):
        return
    time.sleep(0.5)
    run.park()
    shot, origin = run.view(r, "step_33_moved", "X Distance 20 typed: the shown bracket stands 20 mm to the right of where it was, its corner at x = 20 on the sketch's X "
                            "axis; still in the preview blue, the dialog open.", settle=0.5, mask_status_message=True)
    moved = [near(shot, origin, run.at(x + 20.0, y), is_preview_blue) for x, y in outline + holes]
    left = [near(shot, origin, run.at(x, y), is_preview_blue) for x, y in ((0.0, 20.0), (5.0, 40.0), (5.0, 32.5))]  # where its left side, top and upper circle stood
    r.check(all(moved) and not any(left), f"the shown bracket followed X Distance 20 (at the moved places {moved}; left behind at the old ones {left})")
    rows = [c for c in run.controls_named("insert_dxf_layers") if (c.name or "").startswith("HOLES")]
    if not rows:
        run.fail(r, "no_holes_row", "the Layers list shows no HOLES row to untick")
        return
    x, y, _w, h = rows[0].rect
    pyautogui.moveTo(x + 10, y + h // 2, duration=0.25)  # the row's check box, at its left end
    pyautogui.click()
    time.sleep(0.5)
    run.park()
    shot, origin = run.view(r, "step_33_layer_out", "The HOLES layer unticked in the dialog's list: the two small circles are gone from the shown bracket; the outline and the "
                            "half circle stay, in the preview blue.", settle=0.5, mask_status_message=True)
    kept = [near(shot, origin, run.at(x + 20.0, y), is_preview_blue) for x, y in outline]
    gone = [near(shot, origin, run.at(x + 20.0, y), is_preview_blue) for x, y in holes]
    r.check(all(kept) and not any(gone), f"the unticked layer left the display and the rest stayed (the outline {kept}; the circles {gone})")
    press("esc")
    gone_dialog = run.wait_dialog_gone()
    time.sleep(0.5)
    run.park()
    shot, origin = run.view(r, "step_33_cancelled", "Esc: the Insert DXF dialog closed; the sketch still open and empty, nothing shown and nothing inserted.", settle=0.5,
                            mask_status_message=True)
    entities = ((run.app.state() or {}).get("sketch") or {}).get("entities") or {}
    r.check(gone_dialog and run.sketch() is not None and not entities, f"Esc closed the dialog and inserted nothing (the sketch still open, {len(entities)} curves in it)")
    r.check(canvas_count(run, shot, origin, is_preview_blue) == 0 and canvas_count(run, shot, origin, is_fix_green) == 0, "nothing of the bracket is left on the canvas")
    if not open_insert_dxf(run, r, DATA / "r12_bracket.dxf") or not type_field(run, r, "insert_dxf_dialog", "x", "20"):
        return
    time.sleep(0.4)
    if not p2c5.ok_dialog(run, r, "insert_dxf_dialog"):
        run.fail(r, "ok_did_not_close", "OK did not close the Insert DXF dialog")
        return
    time.sleep(1.2)  # the view fits the inserted curves
    said = run.status_text(None, None)
    run.park()
    shot, origin = run.view(r, "step_33_inserted", "OK: the bracket in the Fix green, every layer in it (the two circles too), the view fitted to it; no preview blue left; the "
                            "dialog gone; the status bar says 11 entities were inserted from r12_bracket.dxf.", settle=0.6)
    entities = ((run.app.state() or {}).get("sketch") or {}).get("entities") or {}
    lines = [e["params"] for e in entities.values() if e.get("type") == "line"]
    base = next((p for p in lines if abs(p["start"][1]) < 1e-6 and abs(p["end"][1]) < 1e-6), None)
    r.check(len(entities) == 11 and base is not None and sorted((round(base["start"][0], 6), round(base["end"][0], 6))) == [20.0, 80.0],
            f"what was shown is what arrived: 11 curves, the base from x = 20 to x = 80 ({len(entities)} curves; the base {base})")
    green = [near(shot, origin, run.at(x + 20.0, y), is_fix_green) for x, y in outline + holes]
    blue = [near(shot, origin, run.at(x + 20.0, y), is_preview_blue) for x, y in outline + holes]  # the curves, not their end points' blue marks
    r.check(all(green) and not any(blue), f"the curves are drawn in the Fix green where they were shown, no preview left on them (green {green}; blue {blue})")
    r.check("Inserted 11 entities from r12_bracket.dxf" in said, f"the status bar names the insert ('{said[:120]}')")
    r.note("KG23, Confirm row U108: Autodesk's 'Insert a DXF file' (SLD-INS-DXF.htm, read whole 2026-11-11, S149), step 3: 'The DXF displays in the canvas and the DXF "
           "origin is placed at the sketch origin.'; step 5: 'Click OK to insert.' The page does not say that the display follows the distances, the units or the layers, "
           "names no manipulator and does not say whether the view moves: built to Insert SVG's pattern. tests/ui/sketch/test_insert_dxf_preview.py holds it on pixels; "
           "p2c6's steps 3, 10 and 19 show it with no sketch active.")


SKETCH_ROW = [
    "sketch.line", "sketch.rectangle", "sketch.circle", "sketch.spline", "sketch.mirror", "sketch.dimension",
    "sketch.fillet", "sketch.trim", "sketch.offset",
    *(f"sketch.constraint.{kind}" for kind in ("horizontal_vertical", "coincident", "tangent", "equal", "parallel", "perpendicular", "fix", "midpoint", "concentric", "collinear", "symmetric", "curvature")),
    "select.select",  # the Select panel's one icon (decision 268)
]
CREATE_ENTRIES = ["Line", "Rectangle", "Circle", "Arc", "Polygon", "Ellipse", "Slot", "Fit Point Spline", "Point", "Text", "Mirror", "Circular Pattern", "Rectangular Pattern", "Sketch Dimension"]
MODIFY_ENTRIES = ["Fillet", "Trim", "Extend", "Break", "Scale", "Offset", "Move/Copy", "Change Parameters"]
SLOT_ENTRIES = ["Center to Center Slot", "Overall Slot", "Center Point Slot", "3-Point Arc Slot", "Center Point Arc Slot"]


def step_34(run: Run) -> None:
    r = run.begin("34", "Ctrl+N; a sketch; a spline of five clicks round a loop, Enter; Coincident, the spline's first point, its last point; Esc; a click inside; Esc; a line; the joint dragged", STEP_TEXT[34])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    run.click_toolbar_button("sketch.spline")
    run.wait_tool("spline")
    for x, y in ((-25.0, -5.0), (-12.0, 12.0), (6.0, 5.0), (2.0, -14.0), (-18.0, -16.0)):
        run.click_mm(x, y)
    press("enter")  # the spline finished, the tool ended
    time.sleep(0.5)
    splines = run.entity_ids("spline")
    if len(splines) != 1:
        r.check(False, f"one spline was to be drawn ({splines})")
        return
    sid = splines[0]

    def spline() -> dict:
        """The spline's saved values in sketch millimetres, by the state dump."""
        entities = ((run.app.state() or {}).get("sketch") or {}).get("entities") or {}
        return (entities.get(sid) or {}).get("params") or {}

    fit = [tuple(p) for p in spline().get("fit") or []]
    last = f"{sid}.p{len(fit) - 1}"
    run.park()
    run.view(r, "step_34_open", "A spline through five points round a loop, its two ends about 13 mm apart at the lower left: an open curve, nothing shaded inside it.",
             settle=0.5, mask_status_message=True)
    r.check(len(fit) == 5 and not spline().get("closed") and math.dist(fit[0], fit[-1]) > 5.0, f"an open spline of five fit points, its ends {math.dist(fit[0], fit[-1]):.1f} mm apart")
    run.click_toolbar_button("sketch.constraint.coincident")
    run.wait_tool("constraint.coincident")
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.click_mm(*fit[0])
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.click_mm(*fit[-1])
    time.sleep(0.5)
    said = run.status_text(None, None)
    press("esc")
    time.sleep(0.4)
    run.park()
    run.view(r, "step_34_joined", "Coincident on the spline's first and last points: the two ends at one place, the curve a closed loop with a corner at that joint, its inside "
             "shaded as a closed profile; no refusal in the status bar.", settle=0.6, mask_status_message=True)
    sketch = (run.app.state() or {}).get("sketch") or {}
    fit = [tuple(p) for p in spline().get("fit") or []]
    r.check("does not apply" not in said and "cannot be added" not in said, f"the Coincident tool took the two points (the status bar: '{said}')")
    r.check(has_constraint(sketch, "coincident", [f"{sid}.p0", last]), f"a Coincident joins {sid}.p0 and {last}")
    if len(fit) != 5 or math.dist(fit[0], fit[-1]) > 1e-6:
        r.check(False, f"the spline's two ends are one place ({fit[:1]}, {fit[-1:]})")
        return
    r.check(not spline().get("closed"), "it is still an open spline (a corner at the joint, not Close Spline's smooth curve)")
    centre = (sum(p[0] for p in fit[:4]) / 4, sum(p[1] for p in fit[:4]) / 4)
    run.click_mm(*centre)
    time.sleep(0.4)
    run.park()
    run.view(r, "step_34_profile", "A click inside the loop: its profile selected in the sketch blue, right up to the corner at the joint.", settle=0.5, mask_status_message=True)
    picked = run.selection()
    r.check(len(picked) == 1 and picked[0].startswith("profile:"), f"the loop is a closed profile, selected by the click inside it ({picked})")
    press("esc")
    time.sleep(0.3)
    lines_before = set(run.entity_ids("line"))
    draw_line(run, [(12.0, 14.0), (26.0, 18.0)])
    time.sleep(0.4)
    said = run.status_text(None, None)
    r.check(len(set(run.entity_ids("line")) - lines_before) == 1 and "was not done" not in said, f"a line drawn next is kept: the sketch goes on taking changes (the status bar: '{said}')")
    joint = fit[0]
    target = (joint[0] - 6.0, joint[1] - 5.0)
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.drag(run.at(*joint), run.at(*target), steps=8)
    time.sleep(0.5)
    run.park()
    run.view(r, "step_34_dragged", "The joint dragged 6 mm left and 5 mm down: both ends moved together, the loop still closed and shaded, its other three fit points where they "
             "were; the line drawn after the joint at the upper right.", settle=0.6, mask_status_message=True)
    moved = [tuple(p) for p in spline().get("fit") or []]
    r.check(len(moved) == 5 and math.dist(moved[0], moved[-1]) < 1e-6 and math.dist(moved[0], target) < 1.0,
            f"the joint followed the drag with both ends together (now at {moved[0][0]:.2f}, {moved[0][1]:.2f}; dragged to {target[0]:.2f}, {target[1]:.2f})")
    r.check(all(math.dist(a, b) < 1e-6 for a, b in zip(moved[1:4], fit[1:4])), "the three fit points between stayed where they were")
    run.click_mm(*centre)  # after the view: the loop is still a closed profile
    time.sleep(0.4)
    picked = run.selection()
    r.check(len(picked) == 1 and picked[0].startswith("profile:"), f"after the drag the loop is still a closed profile, selected by a click inside it ({picked})")
    press("esc")
    time.sleep(0.3)
    # F25 (decision 287): Close Spline on the joined spline
    on = body_point(run.entity(sid))
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.click_at(on)
    time.sleep(0.4)
    if not choose_from_list(run, r, on, "sketch.spline.open_close", "Close Spline", "step_34_list"):
        return
    time.sleep(0.4)
    said = run.status_text(None, None)
    press("esc")
    run.park()
    run.view(r, "step_34_closed", "Close Spline chosen from the right-click list: the loop's corner at the joint is gone, the curve runs smooth through that point and "
             "round, four grey fit points on it, its inside still shaded; the line drawn earlier at the upper right.", settle=0.6, mask_status_message=True)
    closed = spline()
    sketch = (run.app.state() or {}).get("sketch") or {}
    r.check("on top of each other" not in said and "was not done" not in said, f"Close Spline was taken (the status bar: '{said}')")
    r.check(bool(closed.get("closed")) and len(closed.get("fit") or []) == 4, f"the spline is closed through four fit points ({len(closed.get('fit') or [])} fit points, closed {closed.get('closed')})")
    r.check(not any(c.get("type") == "coincident" and all(str(ref).startswith(f"{sid}.") for ref in c.get("refs") or []) for c in (sketch.get("constraints") or {}).values()),
            "the joint between the spline's own two ends is gone")
    run.click_mm(*centre)
    time.sleep(0.4)
    picked = run.selection()
    r.check(len(picked) == 1 and picked[0].startswith("profile:"), f"the closed spline is a profile, selected by a click inside it ({picked})")
    press("esc")
    r.note("F25: Autodesk's SketchFittedSpline.isClosed gives no exception for merged ends: setting it makes the spline periodic. The joint goes, the repeated last "
           "fit point goes with its references moved to the first; one undo step. tests/unit/sketch/test_close_joined_spline.py holds the rest (Confirm row U109).")
    r.note("Autodesk's API, SketchFittedSpline.isClosed: the property can be false while the spline is physically closed, when the start and end points of an open curve "
           "are merged; the curve is then not periodic and can have a discontinuity at the joint. Confirm row U109: that the Coincident tool is the way to it, and the "
           "refusal of a spline of two fit points. tests/unit/sketch/test_spline_joined_ends.py and tests/ui/sketch/test_chunk6b_spline_joined_ends.py hold it, Trim and "
           "Offset on the joined spline too.")


def step_35(run: Run) -> None:
    r = run.begin("35", "Ctrl+N; a sketch; two lines; the first line's end dragged onto the second line's start; Ctrl+Z; Ctrl+Y; the corner dragged; a third line; Ctrl held; its own start", STEP_TEXT[35])
    if not new_document(run, r) or not sketch_on_xy(run, r, (0, 0), 90):
        return
    draw_line(run, [(-30.0, -10.0), (-8.0, -5.0)])
    time.sleep(0.3)
    draw_line(run, [(0.0, -8.0), (5.0, 14.0)])
    time.sleep(0.4)

    def sketch() -> dict:
        return (run.app.state() or {}).get("sketch") or {}

    def point(ref: str) -> tuple[float, float]:
        """A line's end in sketch millimetres, by the state dump."""
        eid, role = ref.split(".")
        value = (((sketch().get("entities") or {}).get(eid) or {}).get("points") or {}).get(role) or (math.nan, math.nan)
        return (float(value[0]), float(value[1]))

    def coincidents() -> list[list[str]]:
        return [list(c.get("refs") or []) for c in (sketch().get("constraints") or {}).values() if c.get("type") == "coincident"]

    def free() -> set[str]:
        return set((run.sketch() or {}).get("free_endpoints") or {})

    def hold_drag(start, end, steps: int = 8) -> None:
        """Press at ``start`` and move to ``end``, the button left down."""
        pyautogui.moveTo(*start, duration=0.2)
        pyautogui.mouseDown(button="left")
        for i in range(1, steps + 1):
            pyautogui.moveTo(round(start[0] + (end[0] - start[0]) * i / steps), round(start[1] + (end[1] - start[1]) * i / steps), duration=0.04)
        time.sleep(0.35)

    lines = run.entity_ids("line")
    if len(lines) != 2:
        r.check(False, f"two lines were to be drawn ({lines})")
        return
    l1, l2 = lines
    a0, a1, b0, b1 = point(f"{l1}.start"), point(f"{l1}.end"), point(f"{l2}.start"), point(f"{l2}.end")
    run.park()
    run.view(r, "step_35_two_lines", "Two lines apart: one rising gently to the right at the left, one rising steeply at the right, about 8 mm between the first line's end and the "
             "second line's start; a small ring at each of the four free ends.", settle=0.5, mask_status_message=True)
    r.check(not sketch().get("constraints") and free() == {f"{l1}.start", f"{l1}.end", f"{l2}.start", f"{l2}.end"}, f"two lines with no constraint, four free ends ({sorted(free())})")

    # over the target, the button still down
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    over = (run.at(*b0)[0] + 3, run.at(*b0)[1] - 2)
    hold_drag(run.at(*a1), over)
    probe = run.sketch() or {}
    run.view(r, "step_35_over", "The first line's end dragged to the second line's start, the button still down: the first line drawn to the pointer, a small square marker on "
             "the second line's start and the coincident glyph beside the pointer, above and to its right, both in the light blue of the inference marks.",
             settle=0.4, mask_status_message=True)
    r.check(bool(probe.get("marker")) and bool(probe.get("glyph")), f"the endpoint marker and the coincident glyph are drawn while the point is over the target (marker {probe.get('marker')}, glyph {probe.get('glyph')})")
    r.check(coincidents() == [], f"nothing is joined before the release ({coincidents()})")
    pyautogui.mouseUp(button="left")
    time.sleep(0.5)
    run.park()
    run.view(r, "step_35_joined", "Released: the first line now runs to the second line's start, the two a corner with no ring at it; the second line where it was; rings only at "
             "the two outer ends; no marker and no glyph left.", settle=0.6, mask_status_message=True)
    probe = run.sketch() or {}
    r.check(coincidents() == [[f"{l2}.start", f"{l1}.end"]], f"one Coincident joins the two ends, written as a drawn chain's joint is ({coincidents()})")
    r.check(math.dist(point(f"{l1}.end"), b0) < 1e-6 and math.dist(point(f"{l2}.start"), b0) < 1e-6 and math.dist(point(f"{l2}.end"), b1) < 1e-6,
            f"the dragged end is on the target, which kept its place ({point(f'{l1}.end')}, {point(f'{l2}.start')}; it was {b0})")
    r.check(free() == {f"{l1}.start", f"{l2}.end"}, f"the corner's two ends are no longer free ends ({sorted(free())})")
    r.check(not probe.get("marker") and not probe.get("glyph"), "the marker and the glyph went with the release")

    # one undo step
    pyautogui.hotkey("ctrl", "z")
    time.sleep(0.5)
    r.check(coincidents() == [] and math.dist(point(f"{l1}.end"), a1) < 1e-6, f"one Ctrl+Z takes the join and the drag back together (the end at {point(f'{l1}.end')}, drawn at {a1})")
    pyautogui.hotkey("ctrl", "y")
    time.sleep(0.5)
    r.check(len(coincidents()) == 1 and math.dist(point(f"{l1}.end"), b0) < 1e-6, "Ctrl+Y brings the join and the drag again")

    # the corner moves as one
    corner = (b0[0] - 5.0, b0[1] - 6.0)
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.drag(run.at(*b0), run.at(*corner), steps=8)
    time.sleep(0.5)
    run.park()
    run.view(r, "step_35_corner_dragged", "The corner dragged 5 mm left and 6 mm down: both lines came with it, still one corner with no ring; their outer ends where they were.",
             settle=0.6, mask_status_message=True)
    r.check(math.dist(point(f"{l1}.end"), point(f"{l2}.start")) < 1e-6 and math.dist(point(f"{l1}.end"), corner) < 1.0 and math.dist(point(f"{l1}.start"), a0) < 1e-6
            and math.dist(point(f"{l2}.end"), b1) < 1e-6, f"the corner followed the drag as one point (now {point(f'{l1}.end')}; dragged to {corner})")

    # Ctrl through the release joins nothing
    draw_line(run, [(-34.0, 12.0), (-20.0, 16.0)])
    time.sleep(0.4)
    third = [lid for lid in run.entity_ids("line") if lid not in (l1, l2)]
    if len(third) != 1:
        r.check(False, f"a third line was to be drawn ({third})")
        return
    l3 = third[0]
    c0, c1 = point(f"{l3}.start"), point(f"{l3}.end")
    joined = len(coincidents())
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.drag(run.at(*c0), (run.at(*a0)[0] + 3, run.at(*a0)[1] - 2), steps=8, hold=("ctrl",))
    time.sleep(0.5)
    run.park()
    run.view(r, "step_35_ctrl", "A third line, its start dragged onto the first line's start with Ctrl held through the release: its start lies beside the first line's start, each "
             "still with its own ring: nothing joined.", settle=0.6, mask_status_message=True)
    r.check(len(coincidents()) == joined and {f"{l3}.start", f"{l1}.start"} <= free(), f"with Ctrl held the drop joined nothing ({coincidents()}; free ends {sorted(free())})")
    r.check(math.dist(point(f"{l3}.start"), a0) < 2.0, f"the drag itself was kept (the third line's start at {point(f'{l3}.start')}, the first line's start at {a0})")

    # a line's end on its own start: refused, back where it was, the reason said
    c0, c1 = point(f"{l3}.start"), point(f"{l3}.end")
    time.sleep(ctypes.windll.user32.GetDoubleClickTime() / 1000 + 0.2)
    run.drag(run.at(*c1), (run.at(*c0)[0] + 3, run.at(*c0)[1] - 2), steps=8)
    time.sleep(0.5)
    said = run.status_text(None, None)
    run.park()
    run.view(r, "step_35_own_start", "The third line's end dragged onto its own start and released: the line is back as it was before the drag, its end where it was, a ring at "
             "each of its ends.", settle=0.6)
    r.check("was not joined and went back" in said and "two points of the same curve cannot be joined" in said, f"the status bar says why the drop was refused ('{said}')")
    r.check(math.dist(point(f"{l3}.end"), c1) < 1e-6 and math.dist(point(f"{l3}.start"), c0) < 1e-6 and len(coincidents()) == joined,
            f"the line went back to where the drag began and nothing was written (its end at {point(f'{l3}.end')}, it was {c1})")
    r.note("Autodesk's API, SketchPoint.merge: 'Merges the input sketch point into this sketch point.' and 'This is the equivalent of dragging a sketch point on top of "
           "another sketch point in the user interface.' JJ CAD's form of the merged point is the badge-less point-to-point Coincident a drawn chain's joints have "
           "(reference 14.9). Confirm rows U111 to U115: which point keeps its place, the distance, a refused drop, what is drawn at the joint, a curve's end on its own "
           "other end. tests/unit/sketch/test_drop_join.py and tests/ui/sketch/test_chunk6b_drop_join.py hold it, a drop the solver refuses and a spline's end on its own "
           "other end too.")


def pick_entry(run: Run, r: Result, command_id: str, label: str, shot_name: str, entries: list[str], what: str) -> bool:
    """Open the drop-down that lists ``command_id`` by real clicks (its panel's name, then its family's entry for a
    variant), compare the open menu's grab with its hands-on golden, check its entries read ``entries`` in order, and
    click the command's entry, found and read through UI Automation."""
    opened = open_panel_menu(run, r, command_id)
    if opened is None:
        return False
    menu, menu_name = opened
    _image, _origin, path = run.shot_region(shot_name, menu["rect"])
    r.screenshots.append(path)
    listed = [entry["text"] for entry in (menu.get("actions") or {}).values()]
    r.check(listed == entries, f"{what} ({listed})")
    entry = run.control(f"action:{command_id}", within=menu_name)
    if entry is None:
        r.check(False, f"UI Automation finds the {label} entry in {menu_name}")
        pyautogui.press("esc", presses=2, interval=0.15)
        return False
    r.check(text_matches(entry.name, label, 0.7), f"the entry reads {label} ('{entry.name}')")
    run.click_control(entry)
    run.app.wait_for("popup_menu", False, timeout=3.0)
    time.sleep(0.35)
    return True


def step_26(run: Run) -> None:
    r = run.begin("26", "Ctrl+N; a sketch; CREATE, Ellipse; Esc; Create > Slot > Overall Slot; Esc; Modify > Break; Esc; Line's icon; Select's icon", STEP_TEXT[26])
    if not new_document(run, r) or not create_sketch_on_xy(run, r):
        return
    run.park()
    shot, origin = run.view(r, "step_26_row", "A new sketch: the Sketch row whole in the window, no scroll bar, icons alone with no words under them: Create's six (a line, a rectangle, "
                            "a circle, a spline, the mirror, the dimension), Modify's three (Fillet, Trim, Offset), the twelve constraints; under the icons each panel's name "
                            "with a small down arrow: CREATE, MODIFY, CONSTRAINTS, INSERT with no icon above it, and SELECT under one icon (a dashed box with a pointer) "
                            "lit in blue, since no tool runs; Finish Sketch at the row's right end in blue.", settle=0.5, mask_status_message=True)
    toolbar = run.toolbar()
    icons = toolbar.get("visible") or {}
    in_order = sorted((cid for cid, rect in icons.items() if rect), key=lambda cid: icons[cid][0])
    r.check(in_order == SKETCH_ROW, f"the row shows Fusion's default icons in order, each whole in view ({len(in_order)} icons; not as decision 263 lists them: {[c for c in in_order if c not in SKETCH_ROW] + [c for c in SKETCH_ROW if c not in in_order]})")
    faint = [cid for cid in in_order if np.count_nonzero(np.asarray(crop(shot, origin, icons[cid]).convert("L")) > 150) < 12]
    r.check(not faint, f"each icon is drawn (icons with under 12 bright pixels: {faint})")
    finish = toolbar.get("finish")
    right_most = max((icons[cid][0] + icons[cid][2] for cid in in_order), default=0)
    window_right = origin[0] + shot.width
    r.check(bool(finish) and right_most <= finish[0] and finish[0] + finish[2] <= window_right and fraction_near(crop(shot, origin, finish), ACCENT, 40) > 0.3,
            f"Finish Sketch stands right of the last icon, inside the window, in the accent colour (the last icon ends at {right_most}, Finish Sketch {finish}, the window's right edge {window_right})")
    names = {panel: run.control_text(f"panel_menu:{panel}") for panel in toolbar.get("panel_menus") or {}}
    r.check(names == {"sketch.create": "CREATE", "sketch.modify": "MODIFY", "sketch.constraints": "CONSTRAINTS", "sketch.insert": "INSERT", "sketch.select": "SELECT"}, f"the panels' names read {names}")
    r.check(run.lit_buttons(shot, origin) == ["select.select"], f"with no tool running Select's icon is lit, and no other (decision 268; lit: {run.lit_buttons(shot, origin)})")

    if not pick_entry(run, r, "sketch.ellipse", "Ellipse", "step_26_create_menu", CREATE_ENTRIES, "CREATE opens the drop-down of every Create tool, in the help's order"):
        return
    r.check(run.wait_tool("ellipse"), f"Ellipse, clicked in the drop-down, runs (probe tool '{run.tool()}')")
    run.park()
    shot, origin = run.view(r, "step_26_ellipse_runs", "Ellipse run from the Create drop-down: the drop-down closed, the Sketch row as before with no icon lit (Ellipse has no icon on the row), "
                            "CREATE's name no longer highlighted.", settle=0.5, mask_status_message=True)
    r.check(not run.lit_buttons(shot, origin), f"no icon is lit for a tool run from a drop-down (U34; lit: {run.lit_buttons(shot, origin)})")
    press("esc")
    time.sleep(0.4)

    if not pick_entry(run, r, "sketch.slot.overall", "Overall Slot", "step_26_slot_menu", SLOT_ENTRIES, "Create > Slot opens the submenu of the five slots"):
        return
    r.check(run.wait_tool("slot.overall"), f"Create > Slot > Overall Slot runs Overall Slot (probe tool '{run.tool()}')")
    press("esc")
    time.sleep(0.4)

    if not pick_entry(run, r, "sketch.break", "Break", "step_26_modify_menu", MODIFY_ENTRIES, "MODIFY opens the drop-down of every Modify tool, in the help's order"):
        return
    r.check(run.wait_tool("break"), f"Break, clicked in the Modify drop-down, runs (probe tool '{run.tool()}')")
    press("esc")
    time.sleep(0.4)

    if not run.click_toolbar_button("sketch.line"):
        return
    run.wait_tool("line")
    run.park()
    shot, origin = run.view(r, "step_26_line_lit", "Line's icon clicked: Line running, its icon, the first of the Sketch row, lit in the accent colour; no other icon lit.", settle=0.5, mask_status_message=True)
    r.check(run.lit_buttons(shot, origin) == ["sketch.line"], f"Line's own icon is lit while it runs, and no other ({run.lit_buttons(shot, origin)})")
    if not run.click_toolbar_button("select.select"):
        return
    r.check(run.wait_tool(""), f"a click on Select's icon ends Line, as Esc does (probe tool '{run.tool()}')")
    run.park()
    shot, origin = run.view(r, "step_26_select_lit", "Select's icon clicked while Line ran: Line ended, its icon plain again, and Select's icon, the row's last, lit in the accent colour; "
                            "no other icon lit.", settle=0.5, mask_status_message=True)
    r.check(run.lit_buttons(shot, origin) == ["select.select"], f"Select's icon is lit again once no tool runs, and no other ({run.lit_buttons(shot, origin)})")
    r.note("Decision 268: Fusion's SELECT panel, its one icon lit while no tool runs, Select and Window Selection in its drop-down; a click on Select while a tool runs ends it as "
           "Esc does (Confirm row U102: no Autodesk page found says what that click does).")
    r.note("Decision 263: the row is Autodesk's picture of the Sketch tab (SKT-3D-SKETCH); a family's variants are a submenu (Autodesk's 'Create > Rectangle > Center Rectangle'); the "
           "drop-downs' order and the narrow-window rule are Confirm row U102. tests/ui/sketch/test_toolbar_panels.py holds the row, the drop-downs and the narrow window on pixels.")


SAMPLE_STEPS = {1: step_1, 2: step_2, 3: step_3, 4: step_4, 5: step_5, 6: step_6, 7: step_7, 8: step_8, 9: step_9, 10: step_10, 11: step_11, 12: step_12, 13: step_13, 14: step_14, 15: step_15, 16: step_16, 17: step_17, 18: step_18, 19: step_19,
                20: step_20, 21: step_21, 22: step_22, 23: step_23, 24: step_24, 25: step_25, 26: step_26, 27: step_27, 28: step_28, 29: step_29, 30: step_30, 31: step_31, 32: step_32, 33: step_33, 34: step_34, 35: step_35}
ON_THE_SAMPLE = {5, 7}  # the app opened again with --sample: no tool draws the Box these steps need


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 chunk 6b hands-on check (the steps each item of the chunk adds)")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: all); a re-run keeps the other steps' views from the last run")
    parser.add_argument(
        "--finalize", default="", metavar="SEEN_JSON", help="no app: rewrite handson_out/p2c6b/REPORT.md from views.json and the session's readings"
    )
    args = parser.parse_args(argv)
    if args.finalize:
        return p2c5.finalize(Path(args.finalize), OUT_DIR)
    wanted = sorted({int(s) for s in args.steps.split(",") if s.strip()}) or list(SAMPLE_STEPS)
    earlier = earlier_run(OUT_DIR) if args.steps else None
    if earlier is None:
        fresh_out_dir(OUT_DIR)  # the report folder and this chunk's earlier hands-on candidates cleared
    else:
        clear_steps(OUT_DIR, wanted)
    results: list[Result] = []
    notes: list[str] = []
    screen = pyautogui.size()
    notes.append(f"Screen {screen.width} x {screen.height}; pyautogui fail-safe on (top-left corner aborts).")
    try:
        for launch, label, numbers in (([], "new", [n for n in wanted if n not in ON_THE_SAMPLE]), (["--sample"], "sample", [n for n in wanted if n in ON_THE_SAMPLE])):
            if not numbers:
                continue
            app = App(launch, label)
            try:
                app.wait_ready()
                start_input(app, notes)  # the input guard on (KB B10)
                run = Run(app, results)
                for number in numbers:
                    try:
                        SAMPLE_STEPS[number](run)
                    except pyautogui.FailSafeException:
                        raise
                    except Exception as exc:  # noqa: BLE001 - one broken step must not stop the report
                        r = run.current if run.current is not None and run.current.step == str(number) else run.begin(str(number), "", STEP_TEXT[number])
                        r.end_views()
                        r.check(False, f"the step could not be completed by the script: {exc!r} ({traceback.format_exc(limit=3).splitlines()[-3].strip()})")
                        pyautogui.press("esc")
            finally:
                app.close()
                unguard_input()
    except RuntimeError as exc:  # an app that did not start: the steps run so far still get their report
        notes.append(f"STOPPED: {exc}.")
    except OutsideApp as exc:
        notes.append(f"STOPPED by the input guard: {exc}.")
    except pyautogui.FailSafeException:
        notes.append("ABORTED by the mouse fail-safe (top-left corner).")
    data = p2c5.results_data(results, notes, OUT_DIR, TITLE, STEP_TITLES)
    if earlier is not None:
        data = merged(earlier, data, wanted)
    report = p2c5.write_data_report(data, OUT_DIR)
    print(f"report: {report}")
    for step in data["steps"]:
        print(f"step {step['step']}: {step['first_pass']} (the script's first pass; {len(step['views'])} views to read)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
