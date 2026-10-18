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
dimension text rectangles, the value boxes and the Change Parameters table (chunk 3). The check script reads it to know *where* to send real
mouse and keyboard input; every verdict is judged from screenshots, never
from anything written here.

Off unless the variable is set; no effect on the app otherwise.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

import shiboken6
from PySide6.QtCore import QObject, QPoint, QRect, QTimer
from PySide6.QtWidgets import QApplication, QLabel, QWidget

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
        status = window.statusBar()
        data["status_bar"] = _rect(status)
        data["status_labels"] = {
            key: _rect(label) for key, label in getattr(window, "_status_labels", {}).items()
        }
        data["status_buttons"] = {
            key: _rect(button) for key, button in getattr(window, "_status_buttons", {}).items()
        }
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
        return data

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
        """The Change Parameters dock while it is shown: its buttons, the
        Automatic Compute box and every row's cells by key ("user:width",
        "model:d1", "draft", "group:Sketch1"), with the open cell editor (chunk 3 item 10)."""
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
        return {
            "rect": _rect(panel),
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
            "boxes": {option_id: (_rect(box) if not box.visibleRegion().isEmpty() else None) for option_id, box in palette.boxes.items()},  # None while scrolled out of view
            "checked": {option_id: bool(box.isChecked()) for option_id, box in palette.boxes.items()},
        }

    def _toolbar(self, toolbar) -> dict[str, Any]:
        out: dict[str, Any] = {"tab": None, "buttons": {}, "finish": None}
        if toolbar is None or not shiboken6.isValid(toolbar):
            return out
        try:
            out["tab"] = toolbar.current_tab()
            row = toolbar.panel_row()
            for panel in row.panels:
                for button in panel.buttons:
                    out["buttons"][button.command_id] = _rect(button)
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
            point = canvas.mapToGlobal(QPoint(round(p.x()), round(p.y())))
            return [point.x(), point.y()]

        entities: dict[str, Any] = {}
        for entity in editor.sketch.entities.values():
            points = {role or "at": to_screen(*xy) for role, xy in entity.points().items()}
            if entity.type == "line":
                mid = ((entity.start[0] + entity.end[0]) / 2, (entity.start[1] + entity.end[1]) / 2)
                points["mid"] = to_screen(*mid)
            elif entity.type == "circle":
                points["east"] = to_screen(entity.center[0] + entity.radius, entity.center[1])
            entities[entity.id] = {"type": entity.type, "points": points}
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
                dimension_texts = {did: overlay.painter("sketch").text_for(d) for did, d in editor.sketch.dimensions.items()}  # what the painter draws (a note for the script, never a verdict)
            except Exception:  # noqa: BLE001
                badges = {}
        return {
            "name": editor.name,
            "tool": editor.tool_id,
            "label": editor.label(),
            "selection": list(editor.selection),
            "selection_text": editor.describe_selection(),
            "badges": badges,
            "dimensions": dimensions,
            "dimension_texts": dimension_texts,
            "profiles": len(editor.regions),
            "entities": entities,
            "check": check,
            "free_endpoints": {ref: to_screen(*editor.sketch.point(ref)) for ref in editor.sketch.free_endpoints()},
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


def install(window) -> HandsOnProbe | None:
    """Start the probe when ``JJCAD_HANDSON_RECTS`` is set; else nothing."""
    path = os.environ.get(ENV_VAR)
    if not path:
        return None
    log.info("hands-on probe writing widget rectangles to %s", path)
    return HandsOnProbe(window, Path(path))
