"""Phase 2 chunk 6b hands-on steps (decisions 181 and 186): each UI item of the chunk writes its steps here as it is built
and runs them by real input at its end with ``--steps``, every view read; the chunk's close-out session runs the whole
script and merges (decision 182). Real mouse and keyboard under the input guard, the text of Qt controls read through UI
Automation; the probe (``JJCAD_HANDSON_RECTS``) only says where things are.

Every check has a view (decision 47): a screenshot with the expected view written beside it, the script's verdicts its
first pass only. A Claude Code session reads every view, writes what it sees and PASS or FAIL into a ``seen.json``, and
``--finalize`` writes the final report from it.

Step 1 is item N7 (backlog row P36, reference 10.5): a user parameter's own unit in Change Parameters. Step 2 is item F2
(decision 201): a bare number typed in a row's Expression takes the row's own unit.

Run with ``python tools/handson_check.py --chunk p2c6b`` (``--steps 1`` re-runs some steps, keeping the other steps' views
and verdicts from the last run's ``views.json``; ``--no-countdown``), then ``python tools/handson_check.py --chunk p2c6b
--finalize <seen.json>`` (no app). The report goes to ``handson_out/p2c6b/REPORT.md``, each view checked against its
hands-on golden.
"""

from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

import pyautogui

from handson import p2c5
from handson.driver import App, OUT_ROOT, OutsideApp, Result, fresh_out_dir, start_input, text_matches, unguard_input
from handson.p2c4 import press, typed
from handson.p2c6 import GateRun, add_parameter, change_units, clear_steps, close_parameters, earlier_run, merged, open_parameters, row_texts

OUT_DIR = OUT_ROOT / "p2c6b"
TITLE = "Phase 2 chunk 6b (p2c6b, the Phase 2 close's items)"
STEPS = [
    (
        1,
        "N7: in an inch design Change Parameters, Add, w, Tab, 25, Enter: the row reads Unit in, Expression 25 in, Value 25 in; its Unit list, cm: Unit cm, Value 63.5 cm, the expression still 25 in; a row t, its Unit list, Text: "
        "Expression '3 in', Value 3 in; Hello there typed in its Expression: 'Hello there', Value Hello there; a row n, its Unit list, No unit: Unit No unit whole in its column, Expression 3, Value 3; "
        "Add, s, the new row's Unit list, Text, then Hi: Autodesk's order, Unit Text, Expression 'Hi', Value Hi.",
    ),
    (
        2,
        "F2: in an inch design a row w in cm, 25 typed in its Expression: the table writes the unit, Expression 25 cm, Value 25 cm; 2 * 3 typed there stays as typed, its numbers in the document's unit, Value 15.24 cm; "
        "a row a, 45, its Unit list, deg: Expression 45 deg, Value 45 deg; Add, c, the new row's Unit list, cm, then 4: Expression 4 cm, Value 4 cm.",
    ),
]
STEP_TEXT = dict(STEPS)
STEP_TITLES = {1: "N7: a parameter's own unit", 2: "F2: a bare number takes the row's own unit"}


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


def retype_expression(run: Run, r: Result, name: str, text: str) -> dict | None:
    row = run.show_row(f"user:{name}")
    if not row or not row.get("expression"):
        run.fail(r, f"no_expression_{name}", f"{name}'s Expression cell is not on screen")
        return None
    double_click_cell(run, row["expression"])
    pyautogui.hotkey("ctrl", "a")
    typed(text)
    press("enter")
    time.sleep(0.8)
    return run.show_row(f"user:{name}")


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
        "Change Parameters over an inch design: a user parameter w, Unit in, Expression 25 in, Value 25 in, a new one starting in the document's unit (before N7: Unit mm, Value 635 mm; before F2: Expression 25).",
        settle=0.4,
    )
    r.check(cells.get("unit") == "in" and text_matches(cells.get("value", ""), "25 in", 0.9), f"w reads Unit in, Value 25 in ({cells})")
    cells = row_texts(run, choose_unit(run, r, "w", "c"))
    run.view(
        r, "step_01_unit_cm", "w's Unit list, cm: the row reads Unit cm, Expression 25 in, Value 63.5 cm: the same length in the row's own unit.", settle=0.4
    )
    r.check(
        cells.get("unit") == "cm" and cells.get("expression") == "25 in" and text_matches(cells.get("value", ""), "63.5 cm", 0.9),
        f"w reads Unit cm, Value 63.5 cm ({cells})",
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
        "Confirm rows U82 (text typed with no quotes) and U83 (a row's Unit changed with its expression kept): no Autodesk source says what the dialog does; built to the least mechanism."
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
        "25 typed in w's Expression, a cm row of an inch design: the table writes the unit after it: Unit cm, Expression 25 cm, Value 25 cm (decision 201's example; before F2: 25, Value 63.5 cm).",
        settle=0.4,
    )
    r.check(cells.get("expression") == "25 cm" and text_matches(cells.get("value", ""), "25 cm", 0.9), f"w reads Expression 25 cm, Value 25 cm ({cells})")
    cells = row_texts(run, retype_expression(run, r, "w", "2 * 3"))
    run.view(
        r,
        "step_02_expression",
        "2 * 3 typed in w's Expression: not a bare number, so it stays as typed, its numbers in the document's unit: Expression 2 * 3, Value 15.24 cm, six inches.",
        settle=0.4,
    )
    r.check(cells.get("expression") == "2 * 3" and text_matches(cells.get("value", ""), "15.24 cm", 0.9), f"w reads Expression 2 * 3, Value 15.24 cm ({cells})")
    add_parameter(run, r, "a", "45")
    cells = row_texts(run, choose_unit(run, r, "a", "d"))
    run.view(
        r,
        "step_02_angle",
        "A row a, 45, then its Unit list, deg: the number keeps its figure and takes the unit of the other kind: Unit deg, Expression 45 deg, Value 45 deg.",
        settle=0.4,
    )
    r.check(cells.get("expression") == "45 deg" and text_matches(cells.get("value", ""), "45 deg", 0.9), f"a reads Expression 45 deg, Value 45 deg ({cells})")
    cells = row_texts(run, new_row_in(run, r, "c", "c", "4"))
    run.view(
        r,
        "step_02_new_row",
        "Add, c, the new row's Unit list, cm, then 4: Autodesk's order: Unit cm, Expression 4 cm, Value 4 cm, in an inch design.",
        settle=0.4,
    )
    r.check(
        cells.get("unit") == "cm" and cells.get("expression") == "4 cm" and text_matches(cells.get("value", ""), "4 cm", 0.9),
        f"c reads cm, 4 cm, 4 cm ({cells})",
    )
    close_parameters(run)
    r.note(
        "Confirm rows U83 (a number picked to a unit of another kind), U84 (an existing row edited to a bare number) and U86 (2 * 3 in a row not in the document's unit): no Autodesk page shows the cell. The new row follows Autodesk's UserParameters.add."
    )


SAMPLE_STEPS = {1: step_1, 2: step_2}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 chunk 6b hands-on check (the steps each item of the chunk adds)")
    parser.add_argument("--steps", default="", help="comma-separated steps to run (default: all); a re-run keeps the other steps' views from the last run")
    parser.add_argument("--no-countdown", action="store_true")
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
        app = App([], "new")
        try:
            app.wait_ready()
            start_input(app, notes, countdown_first=not args.no_countdown)  # the input guard on (KB B10)
            run = Run(app, results)
            for number in wanted:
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
