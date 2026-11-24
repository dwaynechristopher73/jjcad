"""Test-only hook for the automated hands-on check (``tools/handson_check.py``).

When the environment variable ``JJCAD_HANDSON_RECTS`` names a file, the app
writes the *screen rectangles* of its widgets to that file as JSON every
100 ms (atomically: a temporary file beside it, then ``os.replace``): the
window, the canvas, the status bar and its labels, the navigation bar, the
Browser's body rows, the marking menu's items and the command search's
rows while they are open, the shortcut list's filter field, and the screen
projection of each body's bounding box. Phase 2 adds the toolbar buttons of
the current tab (with Finish Sketch), the Browser's sketch rows, the
timeline markers, the origin-plane squares while a plane is picked and, in
a sketch, the projected points of every entity, the green check mark, the
running tool, the badge rectangles, the selection, the Constraints panel
buttons (with the toolbar) and the Sketch Palette's controls (chunk 2), and the
dimension text rectangles, the value boxes and the Change Parameters table (chunk 3). Chunk 4 adds
the docks, the command line strip (its field and prompt), the app bar's
buttons, the open popup menu's entries (the View menu, a toolbar dropdown)
with their checked state, the toolbar's dropdown arrows and the part of
each button not scrolled out of view, the Text dialog's fields and
buttons, the inference glyph and snap marker rectangles, the spline
handles drawn, and per entity a few points along each curve, a spline's
poles, a text's frame corners and points inside its letters. Chunk 5 adds
the modify dialogs' widgets and row labels (Offset, Scale, Move/Copy, Mirror,
the two patterns), the running tool's grips, the trim and extend highlight
pieces, Move/Copy's manipulator (its hub, arrow tips and ring), the pattern
copies' check boxes on the canvas and the sketch origin's cross while it is
hovered or selected. The check script reads it to know *where* to send real
mouse and keyboard input; every verdict is judged from screenshots, never
from anything written here.

Off unless the variable is set; no effect on the app otherwise.
"""

from __future__ import annotations

import json
import logging
import math
import os
from pathlib import Path
from typing import Any

import shiboken6
from PySide6.QtCore import QObject, QPoint, QRect, QTimer
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QLabel, QLineEdit, QMenu, QPlainTextEdit, QProxyStyle, QPushButton, QStyle, QTextEdit, QWidget

log = logging.getLogger(__name__)

ENV_VAR = "JJCAD_HANDSON_RECTS"
INTERVAL_MS = 100


def _rect(widget: QWidget | None) -> list[int] | None:
    if widget is None or not shiboken6.isValid(widget) or not widget.isVisible():
        return None
    top_left = widget.mapToGlobal(QPoint(0, 0))
    return [top_left.x(), top_left.y(), widget.width(), widget.height()]


def _global_rect(widget: QWidget, rect: QRect) -> list[int]:
    top_left = widget.mapToGlobal(rect.topLeft())
    return [top_left.x(), top_left.y(), rect.width(), rect.height()]


def _visible_rect(widget: QWidget | None) -> list[int] | None:
    """The part of a widget not clipped by a scroll area (the toolbar row scrolls on a small screen), or None."""
    if widget is None or not shiboken6.isValid(widget) or not widget.isVisible():
        return None
    region = widget.visibleRegion()
    if region.isEmpty():
        return None
    return _global_rect(widget, region.boundingRect())


def _clearance(p: tuple[float, float], loops: list[list[tuple[float, float]]]) -> float:
    """Distance from p to the nearest edge of the loops (sketch mm)."""
    best = float("inf")
    for loop in loops:
        for a, b in zip(loop, loop[1:] + loop[:1]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length2 = dx * dx + dy * dy or 1.0
            t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
            qx, qy = a[0] + t * dx - p[0], a[1] + t * dy - p[1]
            best = min(best, (qx * qx + qy * qy) ** 0.5)
    return best


class HandsOnProbe(QObject):
    def __init__(self, window, path: Path) -> None:
        super().__init__(window)
        self.window = window
        self.path = Path(path)
        self._timer = QTimer(self)
        self._timer.setInterval(INTERVAL_MS)
        self._timer.timeout.connect(self.write)
        self._timer.start()

    def write(self) -> None:
        if not shiboken6.isValid(self.window):
            return
        try:
            data = self.snapshot()
            tmp = self.path.with_suffix(self.path.suffix + ".tmp")
            tmp.write_text(json.dumps(data), encoding="utf-8")
            os.replace(tmp, self.path)
        except Exception:  # noqa: BLE001 - the probe must never take the app down
            log.exception("hands-on probe could not write %s", self.path)

    def snapshot(self) -> dict[str, Any]:
        window = self.window
        data: dict[str, Any] = {
            "window_frame": list(window.frameGeometry().getRect()),
            "window": _rect(window),
            "active": bool(window.isActiveWindow()),
        }
        regions = getattr(window, "regions", {})
        canvas = regions.get("canvas")
        data["canvas"] = _rect(canvas)
        data["canvas_host"] = _rect(window.canvas_host()) if hasattr(window, "canvas_host") else None
        data["navbar"] = _rect(regions.get("navbar"))
        cards = getattr(window, "help_cards", None)  # the tooltip card (Phase 2.5 item E17): its stage, place and command
        if cards is not None:
            card = cards.card
            data["help_card"] = {
                "stage": cards.stage(),
                "rect": list(card.frameGeometry().getRect()) if card.isVisible() else None,
                "command": cards.target[2] if cards.target is not None else "",
                "title": card.title.text(),
                "link": list(QRect(card.link.mapToGlobal(QPoint(0, 0)), card.link.size()).getRect()) if cards.stage() == 2 else None,
            }
        status = window.statusBar()
        data["status_bar"] = _rect(status)
        data["status_labels"] = {
            key: _rect(label) for key, label in getattr(window, "_status_labels", {}).items()
        }
        data["status_buttons"] = {
            key: _rect(button) for key, button in getattr(window, "_status_buttons", {}).items()
        }
        offer = getattr(status, "_offer", None)  # a refusal's offered fix beside its sentence (Phase 2.5 item E6b)
        offered = status.offered() if hasattr(status, "offered") else ""
        data["status_offer"] = _rect(offer) if offered else None
        data["status_offer_text"] = offered
        data["status_full"] = getattr(status, "_full", "") if status.currentMessage() else ""  # the whole sentence, cut or not
        # The message area: from the status bar's left edge to the first permanent widget.
        if data["status_bar"] is not None:
            lefts = [r[0] for r in list(data["status_labels"].values()) + list(data["status_buttons"].values()) if r]
            x, y, w, h = data["status_bar"]
            right = min(lefts) if lefts else x + w
            data["status_message"] = [x, y, max(0, right - x), h]
        else:
            data["status_message"] = None
        browser = regions.get("browser")
        bodies: dict[str, list[int]] = {}
        if browser is not None and shiboken6.isValid(browser) and browser.isVisible():
            try:
                for item in browser.body_items():
                    bodies[item.text(0)] = _global_rect(browser.tree.viewport(), browser.tree.visualItemRect(item))
            except Exception:  # noqa: BLE001
                pass
        data["browser_bodies"] = bodies
        menu = getattr(window, "marking_menu", None)
        if menu is not None and shiboken6.isValid(menu) and menu.isVisible():
            data["marking_menu"] = {
                "geometry": _rect(menu),
                "centre": list(menu.mapToGlobal(menu.centre()).toTuple()),
                "items": {d: _global_rect(menu, item.rect) for d, item in menu.items.items()},
                "list": {item.spec.id: _global_rect(menu, item.rect) for item in getattr(menu, "list_items", [])},
            }
        else:
            data["marking_menu"] = None
        search = getattr(window, "command_search", None)
        if search is not None and shiboken6.isValid(search) and search.isVisible():
            rows: dict[str, list[int]] = {}
            for i in range(search.tree.topLevelItemCount()):
                item = search.tree.topLevelItem(i)
                cid = item.data(0, 0x0100) or f"row{i}"
                rows[str(cid)] = _global_rect(search.tree.viewport(), search.tree.visualItemRect(item))
            data["command_search"] = {"geometry": _rect(search), "field": _rect(search.field), "rows": rows}
        else:
            data["command_search"] = None
        dialogs = regions.get("command_dialogs")
        data["shortcut_filter"] = None
        data["command_dialog_close"] = None
        if dialogs is not None and shiboken6.isValid(dialogs):
            widget = getattr(dialogs, "active_widget", None)
            field = getattr(widget, "filter", None) if widget is not None and shiboken6.isValid(widget) else None
            data["shortcut_filter"] = _rect(field) if isinstance(field, QWidget) else None
            close_button = getattr(dialogs, "close_button", None)
            data["command_dialog_close"] = _rect(close_button) if isinstance(close_button, QWidget) else None
            if data["command_dialog_close"] is None and widget is not None:  # decision 62: a dialog's Cancel is the dock title's close button
                dock = getattr(window, "docks", {}).get("command_dialogs")
                title = dock.titleBarWidget() if dock is not None and shiboken6.isValid(dock) else None
                title_close = getattr(title, "close_button", None)
                data["command_dialog_close"] = _rect(title_close) if isinstance(title_close, QWidget) else None
        data["projected"] = self._projected(canvas)
        data["toolbar"] = self._toolbar(regions.get("toolbar"))
        data["browser_sketches"] = self._browser_sketches(browser)
        data["timeline_markers"] = self._timeline_markers(regions.get("timeline"))
        data["origin_planes"] = self._origin_planes(canvas)
        data["sketch"] = self._sketch(canvas)
        data["external_dimensions"] = self._external_dimensions(canvas)
        data["value_boxes"] = self._value_boxes()
        data["value_box"] = self._value_box(data["value_boxes"])
        data["palette"] = self._palette(regions.get("sketch_palette"))
        data["parameters"] = self._parameters(regions.get("parameters"))
        session = getattr(window, "session", None)
        labels = getattr(getattr(session, "undo", None), "labels", None)
        data["undo"] = {"undo": labels()[0], "redo": labels()[1]} if callable(labels) else None
        # chunk 4
        data["docks"] = {rid: _rect(dock) for rid, dock in getattr(window, "docks", {}).items() if shiboken6.isValid(dock)}
        data["dock_close"] = {}
        for rid, dock in getattr(window, "docks", {}).items():
            title = dock.titleBarWidget() if shiboken6.isValid(dock) else None
            close_button = getattr(title, "close_button", None)
            if isinstance(close_button, QWidget) and shiboken6.isValid(close_button):
                data["dock_close"][rid] = _rect(close_button)
        data["command_panel"] = _rect(dialogs) if dialogs is not None and shiboken6.isValid(dialogs) else None
        data["command_line"] = self._command_line(regions.get("command_line"))
        data["app_bar"] = self._app_bar(regions.get("app_bar"))
        data["popup_menu"] = self._popup_menu()
        data["text_dialog"] = self._text_dialog(dialogs)
        data["modify_dialog"] = self._modify_dialog(dialogs)  # chunk 5
        focus = QApplication.focusWidget()
        data["focus"] = focus.objectName() if isinstance(focus, QWidget) else ""  # a note for the script, never a verdict
        return data

    # -- chunk 4 ------------------------------------------------------------------------------------
    def _command_line(self, strip) -> dict[str, Any] | None:
        """The command line strip while it is shown: its rectangle, the field and the prompt label."""
        if strip is None or not shiboken6.isValid(strip) or not strip.isVisible():
            return None
        field = getattr(strip, "field", None)
        prompt = getattr(strip, "prompt", None)
        return {
            "rect": _rect(strip),
            "field": _rect(field) if isinstance(field, QWidget) else None,
            "prompt": _rect(prompt) if isinstance(prompt, QWidget) else None,
            "field_text": field.text() if isinstance(field, QWidget) else "",
            "prompt_text": prompt.text() if isinstance(prompt, QLabel) else "",
            "focused": bool(isinstance(field, QWidget) and field.hasFocus()),
        }

    def _app_bar(self, bar) -> dict[str, list[int]]:
        """The app bar's buttons by command ID (the View menu's button among them)."""
        out: dict[str, list[int]] = {}
        if bar is None or not shiboken6.isValid(bar):
            return out
        for row in (getattr(bar, "panels", None), getattr(bar, "right_panels", None)):
            for panel in getattr(row, "panels", []) or []:
                for button in panel.buttons:
                    out[button.command_id] = _rect(button)
        return out

    def _popup_menu(self) -> dict[str, Any] | None:
        """The popup menu open now (the View menu, a toolbar dropdown): its
        rectangle and each entry's rectangle, text and checked state."""
        popup = QApplication.activePopupWidget()
        if popup is None or not shiboken6.isValid(popup) or not isinstance(popup, QMenu) or not popup.isVisible():
            return None
        actions: dict[str, Any] = {}
        for action in popup.actions():
            if action.isSeparator():
                continue
            key = action.objectName() or action.text()
            actions[key] = {"rect": _global_rect(popup, popup.actionGeometry(action)), "text": action.text(), "checked": bool(action.isChecked()), "checkable": bool(action.isCheckable())}
        return {"rect": _rect(popup), "name": popup.objectName(), "actions": actions}

    def _text_dialog(self, dialogs) -> dict[str, Any] | None:
        """The Text dialog in the Command panel while it is open: its fields and buttons."""
        widget = getattr(dialogs, "active_widget", None) if dialogs is not None and shiboken6.isValid(dialogs) else None
        if widget is None or not shiboken6.isValid(widget) or widget.objectName() != "text_dialog" or not widget.isVisible():
            return None

        def r(name: str):
            w = getattr(widget, name, None)
            return _rect(w) if isinstance(w, QWidget) and shiboken6.isValid(w) else None

        string = getattr(widget, "string", None)
        font = getattr(widget, "font_box", None)
        height = getattr(widget, "height_field", None)
        return {
            "rect": _rect(widget),
            "mode": getattr(widget, "mode", ""),
            "string": r("string"), "font": r("font_box"), "height": r("height_field"), "angle": r("angle"),
            "ok": r("ok"), "cancel": r("cancel_button"), "message": r("message"),
            "string_text": string.toPlainText() if string is not None and hasattr(string, "toPlainText") else "",  # notes for the script, never a verdict
            "font_text": font.currentText() if font is not None and hasattr(font, "currentText") else "",
            "height_text": height.text() if height is not None and hasattr(height, "text") else "",
        }

    def _modify_dialog(self, dialogs) -> dict[str, Any] | None:
        """A chunk 5 modify dialog in the Command panel while it is open (Offset, Scale, Move/Copy, Mirror, the two
        patterns): its name, every named widget (its rectangle as far as it is in view, its text, a check box's or a
        selector's state, whether it is enabled) and the form's row labels by their text."""
        widget = getattr(dialogs, "active_widget", None) if dialogs is not None and shiboken6.isValid(dialogs) else None
        if widget is None or not shiboken6.isValid(widget) or not widget.isVisible():
            return None
        name = widget.objectName()
        if not name.endswith("_dialog") or name == "text_dialog":
            return None
        widgets: dict[str, Any] = {}
        labels: dict[str, list[int] | None] = {}
        row = getattr(widget, "button_row", None)  # OK and Cancel: the panel shows them under its scrolling part (P19), so they are not the dialog's children
        roots = [widget] + ([row] if isinstance(row, QWidget) and shiboken6.isValid(row) else [])
        for child in [c for root in roots for c in root.findChildren(QWidget)]:
            if not shiboken6.isValid(child) or not child.isVisible():
                continue
            child_name = child.objectName()
            if not child_name:
                if isinstance(child, QLabel) and child.text():
                    labels[child.text()] = _visible_rect(child)
                continue
            info: dict[str, Any] = {"kind": type(child).__name__, "rect": _visible_rect(child), "enabled": bool(child.isEnabled())}
            if isinstance(child, QLineEdit):
                info["text"] = child.text()  # a note for the script, never a verdict
            elif isinstance(child, QComboBox):
                info["text"] = child.currentText()
            elif isinstance(child, (QCheckBox, QPushButton)):
                info["text"] = child.text()
                info["checked"] = bool(child.isChecked())
            elif isinstance(child, QLabel):
                info["text"] = child.text()
            widgets[child_name] = info
        return {"name": name, "rect": _rect(widget), "widgets": widgets, "labels": labels}

    def _letter_insides(self, editor, to_screen) -> dict[str, list[list[int]]]:
        """Per text entity, a point deep inside each of its letters' profiles (a
        region bounded by that text alone), cached per set of regions."""
        regions = list(getattr(editor, "regions", []) or [])
        texts = {e.id: (e.string, e.corner, e.opposite) for e in editor.sketch.entities.values() if e.type == "text"}
        key = (id(editor), len(regions), tuple(sorted((k, str(v)) for k, v in texts.items())), tuple(round(r.area, 6) for r in regions))
        cached = getattr(self, "_insides_cache", None)
        if cached is not None and cached[0] == key:
            plane_points = cached[1]
        else:
            plane_points: dict[str, list[tuple[float, float]]] = {}
            for region in regions:
                ids = region.entity_ids
                if len(ids) != 1 or ids[0] not in texts or not region.polygon:
                    continue
                loops = [region.polygon, *region.hole_polygons]
                xs, ys = [p[0] for p in region.polygon], [p[1] for p in region.polygon]
                best, room = None, -1.0
                n = 24
                for i in range(1, n):
                    for j in range(1, n):
                        p = (min(xs) + (max(xs) - min(xs)) * i / n, min(ys) + (max(ys) - min(ys)) * j / n)
                        if not region.contains(p):
                            continue
                        c = _clearance(p, loops)
                        if c > room:
                            best, room = p, c
                if best is not None:
                    plane_points.setdefault(ids[0], []).append(best)
            self._insides_cache = (key, plane_points)
        return {tid: [to_screen(*p) for p in pts] for tid, pts in plane_points.items()}

    def _external_dimensions(self, canvas) -> dict[str, list[int]]:
        """The text rectangles of the dimensions drawn outside a sketch (Show Dimensions on), keyed "Sketch1:d1" (chunk 3)."""
        overlay = getattr(self.window, "canvas_overlay", None)
        if canvas is None or not shiboken6.isValid(canvas) or overlay is None or not shiboken6.isValid(overlay):
            return {}
        try:
            boxes = overlay.painter("sketch").external_boxes
        except Exception:  # noqa: BLE001
            return {}
        return {f"{sketch}:{did}": _global_rect(canvas, rect.toRect()) for (sketch, did), rect in boxes.items()}

    def _value_boxes(self) -> list[dict[str, Any]]:
        """Every on-canvas value box that is open (the dimension box, a tool's
        boxes): rectangle, text, purpose, the padlock's and the caption's
        rectangles and whether it holds the keyboard (chunk 3)."""
        out: list[dict[str, Any]] = []
        for box in self.window.findChildren(QWidget, "value_box"):
            if not shiboken6.isValid(box) or not box.isVisible():
                continue
            padlock = getattr(box, "padlock", None)
            caption = getattr(box, "caption", None)
            out.append({
                "rect": _rect(box),
                "text": box.text(),
                "selected": box.selectedText(),
                "purpose": getattr(box, "purpose", ""),
                "locked": bool(getattr(box, "locked", False)),
                "focused": bool(box.hasFocus()),
                "padlock": _rect(padlock) if padlock is not None and shiboken6.isValid(padlock) else None,
                "caption": _rect(caption) if caption is not None and shiboken6.isValid(caption) else None,
                "caption_text": caption.text() if caption is not None and shiboken6.isValid(caption) else "",
            })
        out.sort(key=lambda b: (b["rect"][1], b["rect"][0]) if b["rect"] else (0, 0))
        return out

    def _value_box(self, boxes: list[dict[str, Any]]) -> dict[str, Any] | None:
        """The one box that holds the keyboard (else the first open one), as the chunk 3 item 8 scripts read it."""
        for box in boxes:
            if box["focused"]:
                return box
        return boxes[0] if boxes else None

    def _parameters(self, panel) -> dict[str, Any] | None:
        """The Change Parameters table while it is shown: its buttons, the
        Automatic Compute box and every row's cells by key ("user:width",
        "model:d1", "draft", "group:Sketch1"), with the open cell editor (chunk 3 item 10);
        since chunk 6b item F10 its dialog's window, title bar and frame included, and OK."""
        if panel is None or not shiboken6.isValid(panel) or not panel.isVisible():
            return None
        rows: dict[str, dict[str, list[int] | None]] = {}
        viewport = panel.tree.viewport()
        try:
            for item in panel.tree.rows():
                kind, name = item.data(0, 0x0100), item.data(0, 0x0101)
                key = "draft" if kind == "draft" else f"{kind}:{name}"
                cells: dict[str, list[int] | None] = {}
                for column, header in enumerate(("name", "unit", "expression", "value", "comments")):
                    rect = panel.tree.visualRect(panel.tree.indexFromItem(item, column))
                    cells[header] = _global_rect(viewport, rect) if rect.isValid() and viewport.rect().contains(rect) else None  # only a cell wholly on screen is somewhere to click
                cells["text"] = {header: item.text(column) for column, header in enumerate(("name", "unit", "expression", "value", "comments"))}
                rows[key] = cells
        except Exception:  # noqa: BLE001
            pass
        editor = QApplication.focusWidget()
        editing = _rect(editor) if isinstance(editor, QWidget) and editor.objectName() in ("parameters_cell", "parameters_unit") and panel.isAncestorOf(editor) else None
        frame = panel.window().frameGeometry()
        return {
            "rect": _rect(panel),
            "dialog": [frame.x(), frame.y(), frame.width(), frame.height()],
            "ok": _rect(getattr(panel, "ok_button", None)),
            "auto": _rect(panel.auto),
            "auto_checked": bool(panel.auto.isChecked()),
            "apply": _rect(panel.apply_button),
            "apply_enabled": bool(panel.apply_button.isEnabled()),
            "add": _rect(panel.add_button),
            "delete": _rect(panel.delete_button),
            "message": panel.message.text(),
            "editing": editing,
            "editing_text": editor.text() if editing is not None and hasattr(editor, "text") else "",
            "rows": rows,
        }

    def _palette(self, palette) -> dict[str, Any] | None:
        """The Sketch Palette's controls while it is shown: the Linetype
        selector, Look At and every check box by option ID."""
        if palette is None or not shiboken6.isValid(palette) or not palette.isVisible():
            return None
        return {
            "linetype": _rect(palette.linetype),
            "linetype_value": str(palette.linetype.currentData()),
            "look_at": _rect(palette.look_at),
            # None unless the box is whole in view: one the palette's scroll area cuts gave its whole rectangle, the part
            # under the dock below it included, so a script read or clicked what was not drawn (p2c2 step 9, PL19's run)
            "boxes": {option_id: (_rect(box) if box.visibleRegion().boundingRect() == box.rect() else None) for option_id, box in palette.boxes.items()},
            "checked": {option_id: bool(box.isChecked()) for option_id, box in palette.boxes.items()},
        }

    def _toolbar(self, toolbar) -> dict[str, Any]:
        out: dict[str, Any] = {"tab": None, "buttons": {}, "finish": None}
        if toolbar is None or not shiboken6.isValid(toolbar):
            return out
        try:
            out["tab"] = toolbar.current_tab()
            row = toolbar.panel_row()
            out["visible"] = {}
            out["panel_menus"] = {}  # chunk 6b item N22: each panel's name, the button that opens its drop-down
            out["menu_of"] = {}  # where a command's entry is: its panel and, inside a family's submenu, the group's entry
            for panel in row.panels:
                for button in panel.buttons:
                    if button.isHidden():  # an icon a narrow window hid: its tool runs from the panel's drop-down
                        continue
                    out["buttons"][button.command_id] = _rect(button)
                    out["visible"][button.command_id] = _visible_rect(button)
                menu_button = getattr(panel, "menu_button", None)
                if menu_button is None or panel.menu is None:
                    continue
                out["panel_menus"][panel.panel_id] = _rect(menu_button)
                for action in panel.menu.actions():
                    for entry in action.menu().actions() if action.menu() is not None else [action]:
                        if entry.objectName().startswith("action:"):
                            out["menu_of"][entry.objectName()[len("action:"):]] = {"panel": panel.panel_id, "group": action.objectName() if action.menu() is not None else None}
            finish = getattr(toolbar, "finish_button", None)
            out["finish"] = _rect(finish) if finish is not None and shiboken6.isValid(finish) else None
            out["tabs"] = {toolbar.tabs.tabText(i): _global_rect(toolbar.tabs, toolbar.tabs.tabRect(i)) for i in range(toolbar.tabs.count())}
        except Exception:  # noqa: BLE001
            pass
        return out

    def _browser_sketches(self, browser) -> dict[str, list[int]]:
        out: dict[str, list[int]] = {}
        if browser is None or not shiboken6.isValid(browser) or not browser.isVisible():
            return out
        try:
            for item in browser.sketch_items():
                out[item.text(0)] = _global_rect(browser.tree.viewport(), browser.tree.visualItemRect(item))
        except Exception:  # noqa: BLE001
            pass
        return out

    def _timeline_markers(self, timeline) -> dict[str, list[int]]:
        out: dict[str, list[int]] = {}
        if timeline is None or not shiboken6.isValid(timeline):
            return out
        for marker in getattr(timeline, "markers", []):
            name = marker.property("feature_name") if shiboken6.isValid(marker) else None
            if name:
                out[str(name)] = _rect(marker)
        return out

    def _origin_planes(self, canvas) -> dict[str, list[int]] | None:
        """A pixel on each origin-plane square while they are shown, else None."""
        out: dict[str, list[int]] = {}
        if canvas is None or not shiboken6.isValid(canvas) or canvas.scene is None or not canvas.scene.is_attached or not canvas.scene.origin_planes_shown:
            return None
        for name in ("XY", "XZ", "YZ"):
            px, py = canvas.scene.origin_plane_pixel(name)
            logical = canvas.from_device(px, py)
            point = canvas.mapToGlobal(QPoint(round(logical.x()), round(logical.y())))
            out[name] = [point.x(), point.y()]
        return out

    def _sketch(self, canvas) -> dict[str, Any] | None:
        session = getattr(self.window, "session", None)
        if session is None or session.mode != "sketch" or session.active_sketch is None:
            return None
        editor = session.active_sketch
        if canvas is None or not shiboken6.isValid(canvas) or canvas.scene is None or not canvas.scene.is_attached:
            return None

        def to_screen(x: float, y: float) -> list[int]:
            p = canvas.plane_to_screen(editor.plane, x, y)
            point = canvas.mapToGlobal(QPoint(round(p.x()), round(p.y())))  # on the pixel grid already (plane_to_screen)
            return [point.x(), point.y()]

        entities: dict[str, Any] = {}
        for entity in editor.sketch.entities.values():
            points = {role or "at": to_screen(*xy) for role, xy in entity.points().items()}
            info: dict[str, Any] = {"type": entity.type, "points": points, "linetype": getattr(entity, "linetype", "")}
            if entity.type == "line":
                mid = ((entity.start[0] + entity.end[0]) / 2, (entity.start[1] + entity.end[1]) / 2)
                points["mid"] = to_screen(*mid)
            elif entity.type == "circle":
                points["east"] = to_screen(entity.center[0] + entity.radius, entity.center[1])
            elif entity.type == "arc":  # chunk 4: the arc's middle, to click it or look at it
                a = (entity.start_angle + entity.end_angle) / 2
                points["mid"] = to_screen(entity.center[0] + entity.radius * math.cos(a), entity.center[1] + entity.radius * math.sin(a))
            elif entity.type == "ellipse":  # chunk 4: the four axis ends
                for name, r, t in (("major", entity.major, 0.0), ("minor", entity.minor, math.pi / 2), ("major_neg", entity.major, math.pi), ("minor_neg", entity.minor, 3 * math.pi / 2)):
                    a = entity.angle + t
                    points[name] = to_screen(entity.center[0] + r * math.cos(a), entity.center[1] + r * math.sin(a))
            elif entity.type == "spline":  # chunk 4: the poles (a selected spline's handles end on them)
                info["poles"] = [to_screen(*p) for p in entity.poles]
                info["closed"] = bool(entity.closed)
            elif entity.type == "text":  # chunk 4: the frame's four corners
                info["frame"] = [to_screen(*c) for c in entity.frame()]
            if entity.type not in ("line", "point", "text"):  # chunk 4: points along the curve (where to look for its pixels)
                try:
                    from jjcad.core.sketch.entity_types import spec_of

                    poly = spec_of(entity).sample(entity)
                    step = max(1, len(poly) // 24)
                    info["samples"] = [to_screen(*p) for p in poly[::step]]
                except Exception:  # noqa: BLE001
                    info["samples"] = []
            entities[entity.id] = info
        try:
            insides = self._letter_insides(editor, to_screen)
        except Exception:  # noqa: BLE001
            insides = {}
        for tid, pts in insides.items():
            if tid in entities:
                entities[tid]["inside"] = pts
        check = None
        overlay = getattr(self.window, "canvas_overlay", None)
        if overlay is not None and shiboken6.isValid(overlay):
            try:
                rect = overlay.painter("sketch").check_rect()
                if rect is not None:
                    check = _global_rect(canvas, rect.toRect())
            except Exception:  # noqa: BLE001
                check = None
        badges: dict[str, list[list[int]]] = {}
        dimensions: dict[str, list[int]] = {}
        dimension_texts: dict[str, str] = {}
        if overlay is not None and shiboken6.isValid(overlay):
            try:
                boxes = overlay.painter("sketch").badge_boxes
                badges = {cid: [_global_rect(canvas, r.toRect()) for r in rects] for cid, rects in boxes.items()}
                dimensions = {did: _global_rect(canvas, r.toRect()) for did, r in overlay.painter("sketch").dimension_boxes.items()}  # chunk 3: the text boxes
                dimension_texts = {did: overlay.painter("sketch").text_for(d) for did, d in editor.sketch.dimensions.items()}  # what the painter draws: p2c3's label checks read it (item M-M)
            except Exception:  # noqa: BLE001
                badges = {}
        glyph = marker = origin_cross = manipulator = None
        handles: list[dict[str, Any]] = []
        grips: dict[str, list[int]] = {}
        highlights: list[list[int]] = []
        if overlay is not None and shiboken6.isValid(overlay):  # chunk 4: the inference glyph, the snap marker, the spline handles drawn
            try:
                sketch_painter = overlay.painter("sketch")
                g, m = getattr(sketch_painter, "glyph_rect", None), getattr(sketch_painter, "marker_rect", None)
                glyph = _global_rect(canvas, g.toRect()) if g is not None else None
                marker = _global_rect(canvas, m.toRect()) if m is not None else None
                for spline_id, name, a, b in sketch_painter.handles(editor):
                    handles.append({"spline": spline_id, "name": name, "from": to_screen(*a), "to": to_screen(*b)})
                # chunk 5 (item 11): the tool's grips, the trim and extend highlight pieces, Move/Copy's manipulator, the origin's cross
                grips = {name: _global_rect(canvas, r.toRect()) for name, r in getattr(sketch_painter, "grip_rects", {}).items()}
                highlights = [_global_rect(canvas, r.toRect()) for r in getattr(sketch_painter, "highlight_rects", [])]
                o = getattr(sketch_painter, "origin_rect", None)
                origin_cross = _global_rect(canvas, o.toRect()) if o is not None else None
                man = getattr(sketch_painter, "manipulator", None)
                if man is not None:
                    def to_global(p) -> list[int]:
                        q = canvas.mapToGlobal(QPoint(round(p[0]), round(p[1])))
                        return [q.x(), q.y()]

                    manipulator = {"hub": to_global(man["hub"]), "tips": [to_global(t) for t in man["tips"]], "ring": float(man["ring"])}
            except Exception:  # noqa: BLE001
                pass
        checks: dict[str, Any] = {}
        boxes_by_index = getattr(getattr(getattr(editor, "tool", None), "checks", None), "widgets", None)
        if isinstance(boxes_by_index, dict):  # chunk 5: the pattern copies' check boxes on the canvas host, by the copy's index
            for index, box in boxes_by_index.items():
                if shiboken6.isValid(box) and box.isVisible():
                    key = "/".join(str(k) for k in (index if isinstance(index, tuple) else (index,)))
                    checks[key] = {"rect": _rect(box), "checked": bool(box.isChecked())}
        return {
            "name": editor.name,
            "plane": {"origin": [float(c) for c in editor.plane.origin], "normal": [float(c) for c in editor.plane.normal]},  # chunk 6b F9: a face's sketch told from a plane's
            "tool": editor.tool_id,
            "label": editor.label(),
            "solve_ms": round(float(getattr(editor.report, "seconds", 0.0)) * 1000, 3),  # chunk 6 X9: the last solve, a figure for p2c6's report (the status bar shows none)
            "selection": list(editor.selection),
            "selection_text": editor.describe_selection(),
            "badges": badges,
            "dimensions": dimensions,
            "dimension_texts": dimension_texts,
            "profiles": len(editor.regions),
            "entities": entities,
            "check": check,
            "free_endpoints": {ref: to_screen(*editor.sketch.point(ref)) for ref in editor.sketch.free_endpoints()},
            "glyph": glyph,
            "marker": marker,
            "handles": handles,
            "origin": to_screen(0.0, 0.0),  # chunk 4: where the sketch origin, (100, 0) and (0, 100) mm are on screen (where to click)
            "x100": to_screen(100.0, 0.0),
            "y100": to_screen(0.0, 100.0),
            "constraint_types": {cid: c.type for cid, c in editor.sketch.constraints.items()},  # which badge rectangle to crop (chunk 4)
            "constraint_refs": {cid: list(c.refs) for cid, c in editor.sketch.constraints.items()},
            # chunk 5 (item 11)
            "grips": grips,
            "highlights": highlights,
            "manipulator": manipulator,
            "origin_cross": origin_cross,
            "pattern_checks": checks,
        }

    def _projected(self, canvas) -> dict[str, Any]:
        """Screen points of each body's bounding box (eight corners and the
        centre of its top), so the script knows where the part is."""
        out: dict[str, Any] = {}
        if canvas is None or not shiboken6.isValid(canvas) or canvas.scene is None or not canvas.scene.is_attached:
            return out
        from OCP.Bnd import Bnd_Box
        from OCP.BRepBndLib import BRepBndLib

        def to_screen(x: float, y: float, z: float) -> list[int]:
            px, py = canvas.scene.project(x, y, z)
            logical = canvas.from_device(px, py)
            point = canvas.mapToGlobal(QPoint(round(logical.x()), round(logical.y())))
            return [point.x(), point.y()]

        for body_id, body in canvas.session.document.bodies.items():
            box = Bnd_Box()
            BRepBndLib.Add_s(body.shape, box, False)
            if box.IsVoid():
                continue
            xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
            corners = [to_screen(x, y, z) for x in (xmin, xmax) for y in (ymin, ymax) for z in (zmin, zmax)]
            out[body_id] = {
                "corners": corners,
                "top_centre": to_screen((xmin + xmax) / 2, (ymin + ymax) / 2, zmax),
                "centre": to_screen((xmin + xmax) / 2, (ymin + ymax) / 2, (zmin + zmax) / 2),
                "hidden": body_id in canvas.scene.hidden_bodies,
            }
        return out


class _NoCaretStyle(QProxyStyle):
    """The desktop style with a text caret no pixels wide, the app's own stylesheet still on top of it: a line field reads
    the width from the style, a plain-text field keeps its own, which is set as the style first sees the field."""

    def pixelMetric(self, metric, option=None, widget=None) -> int:
        if metric == QStyle.PixelMetric.PM_TextCursorWidth:
            return 0
        return super().pixelMetric(metric, option, widget)

    def polish(self, target):
        if isinstance(target, (QPlainTextEdit, QTextEdit)):
            target.setCursorWidth(0)
        return super().polish(target)


def hide_text_caret(app: QApplication) -> None:
    """Test-only, with the probe on: no text caret in any field, so a screen grab never catches it in its blink (S151:
    two views flipped with the blink, which no approved golden can hold). A style is the one place that reaches every
    field at once: the width is the style's, and a flash time of 0 would leave the caret on, not off. Off unless the
    variable is set; the window's other pixels are the same either way."""
    if os.environ.get(ENV_VAR):
        app.setStyle(_NoCaretStyle())


def shorten_recovery(window) -> None:
    """``JJCAD_HANDSON_RECOVERY_MINUTE_S`` (with ``JJCAD_HANDSON_RECTS``): the seconds a minute of the recovery timer
    takes in this launch (item E13's hands-on step, whose copy is not waited five minutes for)."""
    seconds = os.environ.get("JJCAD_HANDSON_RECOVERY_MINUTE_S")
    if os.environ.get(ENV_VAR) and seconds:
        window.recovery_timer.minute_s = float(seconds)


def install(window) -> HandsOnProbe | None:
    """Start the probe when ``JJCAD_HANDSON_RECTS`` is set; else nothing."""
    path = os.environ.get(ENV_VAR)
    if not path:
        return None
    log.info("hands-on probe writing widget rectangles to %s", path)
    return HandsOnProbe(window, Path(path))
