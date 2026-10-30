"""Spike T3a (Phase 2 chunk 6 item T3, ``docs/specs/phase-2-chunk-6.md``): what pywinauto 0.6.9's UI Automation backend
shows of JJ CAD's Qt controls, read only, while the real app is driven by p2c5's own steps with pyautogui under the
input guard (KB B10).

For one control of each kind (a toolbar button ``cmd:<id>``, a dropdown ``menu:<id>`` and its ``action:<id>``, the dock
title ``dock_title`` in ``dock:command_dialogs``, a modify dialog's selectors and value fields, the Text dialog's fields,
a message box's buttons, the native file dialog, the command search, the status labels) it records the control type,
Name, AutomationId and rectangle that UI Automation reports, the probe's rectangle for the same widget, and the time to
find it (one scoped ``FindFirst`` by AutomationId; target under 0.2 s). It also checks that a UI Automation client
attaching changes nothing in the app: no Qt warning on its stderr, p2c5's step 0 still PASS, the window in front
unchanged by a read.

    python tools/spikes/uia_names.py            (nobody at the PC; about two minutes)

Output: ``handson_out/uia_spike/`` (git-ignored): one JSON per phase (every element of the app's windows), TABLE.md
(one row per target) and stderr.txt. Stop rules (the SPEC): (a) the dock title's or a selector's text not shown, (b) an
attach that changes the app (a warning, a focus change), (c) pywinauto not importing or attaching on Python 3.12.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tools"))

import pyautogui  # noqa: E402
from pywinauto.uia_defines import IUIA  # noqa: E402

from handson import driver, p2c5  # noqa: E402
from handson.driver import App, foreground_owner, guard_input, unguard_input  # noqa: E402

OUT = REPO / "handson_out" / "uia_spike"
# UI Automation property ids (UIAutomationClient.h)
BOUNDS, PID, CONTROL_TYPE, NAME, AUTOMATION_ID, CLASS_NAME, OFFSCREEN = 30001, 30002, 30003, 30005, 30011, 30012, 30022
VALUE, TOGGLE = 30045, 30086
PROPS = (BOUNDS, CONTROL_TYPE, NAME, AUTOMATION_ID, CLASS_NAME, OFFSCREEN, VALUE, TOGGLE)
SCOPE_CHILDREN, SCOPE_DESCENDANTS, SCOPE_SUBTREE = 2, 4, 7


class Uia:
    """Raw UI Automation through comtypes (pywinauto's IUIA), read only: nothing here sends input."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.iuia = IUIA()
        self.u = self.iuia.iuia
        self.types = {v: k for k, v in self.iuia.known_control_types.items()}
        self.request = self.u.CreateCacheRequest()
        for prop in PROPS:
            self.request.AddProperty(prop)

    def tops(self):
        """The app's visible top-level windows (the main window, a popup menu, a message box, the file dialog), by
        handle: the process id is the window owner's (``.venv``'s python.exe is a launcher that starts another)."""
        import win32gui
        import win32process

        hwnds = []

        def visit(hwnd, _):
            if win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1] == self.pid:
                hwnds.append(hwnd)

        win32gui.EnumWindows(visit, None)
        return [self.u.ElementFromHandle(h) for h in hwnds]

    def _row(self, el) -> dict:
        def get(prop):
            try:
                return el.GetCachedPropertyValue(prop)
            except Exception:  # noqa: BLE001 - a property a control does not support
                return None

        rect = get(BOUNDS)
        rect = [int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3])] if rect else None
        return {
            "type": self.types.get(get(CONTROL_TYPE), get(CONTROL_TYPE)),
            "name": get(NAME),
            "id": get(AUTOMATION_ID),
            "class": get(CLASS_NAME),
            "rect": rect,
            "offscreen": bool(get(OFFSCREEN)),
            "value": get(VALUE),
            "toggle": get(TOGGLE),
        }

    def snapshot(self) -> tuple[list[dict], float]:
        """Every element of the app's top-level windows, with the time the cached walk took."""
        t0 = time.perf_counter()
        rows = []
        for top in self.tops():
            found = top.FindAllBuildCache(SCOPE_SUBTREE, self.u.CreateTrueCondition(), self.request)
            rows += [self._row(found.GetElement(i)) for i in range(found.Length)]
        return rows, time.perf_counter() - t0

    def find_time(self, automation_id: str) -> float | None:
        """Seconds for one scoped FindFirst by exact AutomationId over the app's windows; None when not found."""
        cond = self.u.CreatePropertyCondition(AUTOMATION_ID, automation_id)
        t0 = time.perf_counter()
        for top in self.tops():
            if top.FindFirst(SCOPE_SUBTREE, cond):
                return time.perf_counter() - t0
        return None


TABLE: list[str] = [
    "| Phase | Target | Control type | Name | AutomationId | UIA rect (l, t, r, b) | Probe rect (x, y, w, h) | Find (ms) |",
    "|---|---|---|---|---|---|---|---|",
]


def record(uia: Uia, phase: str, targets: list[tuple[str, callable, list | None]]) -> list[dict]:
    """A snapshot of every element and one table row per target (a predicate over a row, the probe's rectangle)."""
    before = foreground_owner()
    rows, seconds = uia.snapshot()
    after = foreground_owner()
    (OUT / f"{phase}.json").write_text(json.dumps({"seconds": seconds, "rows": rows}, indent=1), encoding="utf-8")
    TABLE.append(f"| {phase} | (the whole tree) | {len(rows)} elements | | | | | {seconds * 1000:.0f} (cached walk) |")
    if before != after:
        TABLE.append(f"| {phase} | FOCUS CHANGED by the read | {before} -> {after} | | | | | |")
    for label, predicate, probe in targets:
        hits = [r for r in rows if predicate(r)]
        if not hits:
            TABLE.append(f"| {phase} | {label} | NOT FOUND | | | | {probe} | |")
            continue
        for r in hits[:6]:
            ms = uia.find_time(r["id"]) if r["id"] else None
            name = (r["name"] or "").replace("|", "/").replace("\n", " ")[:60]
            TABLE.append(f"| {phase} | {label} | {r['type']} | {name!r} | `{r['id']}` | {r['rect']} | {probe} | {'' if ms is None else f'{ms * 1000:.0f}'} |")
    return rows


def ends(suffix: str):
    return lambda r: bool(r["id"]) and (r["id"] == suffix or r["id"].endswith("." + suffix) or r["id"].endswith(suffix))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    stderr = open(OUT / "stderr.txt", "w", encoding="utf-8")  # noqa: SIM115 - held for the app's life
    popen = subprocess.Popen
    driver.subprocess.Popen = lambda *a, **k: popen(*a, **{**k, "stderr": stderr})
    try:
        app = App([], "uia_spike", preferences=p2c5.PREFERENCES)
    finally:
        driver.subprocess.Popen = popen
    results: list = []
    notes: list[str] = []
    try:
        app.wait_ready()
        app.activate()
        time.sleep(0.6)
        pid, title = foreground_owner()
        if "JJ CAD" not in title:
            raise RuntimeError(f"the window in front is '{title}', not JJ CAD")
        guard_input(pid)
        uia = Uia(pid)  # the window owner's process, not the launcher's (app.proc.pid)
        record(uia, "launch", [("status labels", lambda r: bool(r["id"]) and "status:" in r["id"], None)])
        run = p2c5.SketchRun(app, results)
        run.base_undo = None
        p2c5.step_0(run)  # with the UI Automation client attached
        step0 = next(x for x in results if x.step == "0")
        failed = [o for o in step0.observed if o.startswith("FAIL")]
        notes.append(f"p2c5 step 0 with the client attached: {step0.verdict} by its checks" + (f"; failed: {failed}" if failed else ""))
        rects = app.read()
        toolbar = rects.get("toolbar") or {}
        first = next(iter((toolbar.get("visible") or {}).items()), (None, None))
        record(
            uia,
            "sketch",
            [
                (f"toolbar button cmd:{first[0]}", ends(f"cmd:{first[0]}"), first[1]),
                ("status labels", lambda r: bool(r["id"]) and "status:" in r["id"], None),
                ("the sketch palette's boxes", lambda r: r["type"] == "CheckBox", None),
            ],
        )
        arrows = toolbar.get("arrows") or {}
        if arrows:
            button, arrow = next(iter(arrows.items()))
            run.click_rect(arrow)
            menu = app.wait_for("popup_menu", True, timeout=3.0) or {}
            time.sleep(0.4)
            record(
                uia,
                "dropdown",
                [
                    (f"dropdown menu:{button}", ends(f"menu:{button}"), menu.get("rect")),
                    ("its entries action:*", lambda r: bool(r["id"]) and "action:" in r["id"], None),
                    ("menu items by type", lambda r: r["type"] == "MenuItem", None),
                ],
            )
            pyautogui.press("esc")
            app.wait_for("popup_menu", False, timeout=3.0)
        r = run.begin("spike", "the Rectangular Pattern dialog", "")
        if p2c5.click_button(run, r, "sketch.pattern.rectangular", "pattern.rectangular"):
            time.sleep(0.8)
            dialog = app.read().get("modify_dialog") or {}
            widgets = dialog.get("widgets") or {}
            record(
                uia,
                "pattern_dialog",
                [
                    ("dock title", ends("dock_title"), None),
                    ("dock title label", ends("dock_title_label"), None),
                    ("the Command panel dock", ends("dock:command_dialogs"), None),
                    ("the selectors: pressed (objects) and not (direction1)", lambda r: (r["id"] or "").endswith(("_objects", "_direction1")), None),
                    ("value fields (edits)", lambda r: r["type"] == "Edit", None),
                    ("combo boxes", lambda r: r["type"] == "ComboBox", None),
                ],
            )
            notes.append(f"the probe's pattern dialog widgets: {sorted(widgets)[:20]}")
            pyautogui.press("esc")
            time.sleep(0.6)
        r = run.begin("spike2", "the Text dialog", "")
        if p2c5.click_button(run, r, "sketch.text", "text"):
            run.click_at(run.canvas_point(0.35, 0.45))  # the frame's two corners (p2c4 step 11)
            run.click_at(run.canvas_point(0.6, 0.6))
            app.wait_for("text_dialog", True, timeout=4.0)
            time.sleep(0.6)
            rows = record(
                uia,
                "text_dialog",
                [
                    (
                        "the Text dialog's own controls",
                        lambda r: "text_dialog" in (r["id"] or "") and r["type"] in ("Edit", "ComboBox", "Button", "CheckBox", "Spinner"),
                        None,
                    ),
                    ("the dialog's name in the dock title", ends("command_dialogs.dock_title.dock_title_label"), None),
                ],
            )
            for row in rows:  # every control of the Text dialog, named or not, for the SPEC's names to add
                if "text_dialog" in (row["id"] or ""):
                    notes.append(f"text dialog: {row['type']} {row['name']!r} `{(row['id'] or '').split('.')[-1]}` value {row['value']!r}")
            pyautogui.press("esc")
            time.sleep(0.4)
            pyautogui.press("esc")
            time.sleep(0.4)
        pyautogui.press("s")
        app.wait_for("command_search", True, timeout=2.0)
        time.sleep(0.4)
        record(
            uia,
            "command_search",
            [
                ("search field", lambda r: r["type"] == "Edit", (app.read().get("command_search") or {}).get("geometry")),
                ("search rows", lambda r: r["type"] in ("ListItem", "DataItem", "TreeItem"), None),
            ],
        )
        pyautogui.press("esc")
        time.sleep(0.4)
        pyautogui.hotkey("ctrl", "n")
        time.sleep(1.2)
        record(
            uia,
            "message_box",
            [
                (
                    "message box buttons",
                    lambda r: (
                        r["type"] == "Button" and r["class"] in ("QPushButton", "QDialogButtonBox") or (r["type"] == "Button" and "Save" in (r["name"] or ""))
                    ),
                    None,
                ),
                ("message box window", lambda r: r["type"] == "Window" and r["class"] == "QMessageBox", None),
            ],
        )
        boxes = [r for r in uia.snapshot()[0] if r["type"] == "Button" and r["name"] == "Don't Save"]
        if boxes:  # a click at the rectangle UI Automation gives, found by the button's Name (T3's way to click)
            x, y, w, h = boxes[0]["rect"]
            pyautogui.click(x + w // 2, y + h // 2)
            notes.append(f"Don't Save clicked at its UI Automation rectangle {boxes[0]['rect']}")
        else:
            pyautogui.press("esc")
        time.sleep(1.0)
        pyautogui.hotkey("ctrl", "o")
        time.sleep(2.0)
        record(
            uia,
            "file_dialog",
            [
                ("file dialog window", lambda r: r["type"] == "Window" and r["class"] == "#32770", None),
                ("file dialog file-name field", lambda r: r["type"] in ("Edit", "ComboBox") and r["id"] in ("1148", "1001"), None),
                ("file dialog buttons", lambda r: r["type"] == "Button" and r["id"] in ("1", "2"), None),
            ],
        )
        pyautogui.press("esc")
        time.sleep(0.8)
    finally:
        unguard_input()
        app.close()
        stderr.close()
    warnings = [ln for ln in (OUT / "stderr.txt").read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    notes.append(f"the app's stderr: {len(warnings)} line(s)" + (f": {warnings[:5]}" if warnings else " (no Qt warning)"))
    (OUT / "TABLE.md").write_text(
        "# Spike T3a: UI Automation names\n\n" + "\n".join(TABLE) + "\n\n" + "\n".join(f"- {n}" for n in notes) + "\n", encoding="utf-8"
    )
    print("\n".join(TABLE))
    print("\n".join(notes))
    return 0


if __name__ == "__main__":
    from desktop_lock import DesktopLock

    with DesktopLock("tools/spikes/uia_names.py"):
        sys.exit(main())
