"""Scale (Phase 2 chunk 5 item 8; reference 6.6, 14.2; U21, U39; P20; departures 40 and 42).

**The tool:** the Scale dialog opens in the Command panel (the Text dialog's layout, departure 42: fields in rows,
OK and Cancel always in view, P19) with the fields U21 names: Entities (the curves, points and texts to scale; a
click adds or removes one), Point (the point to scale about: an end, a centre, a sketch point or the sketch
origin, P20) and Scale Factor (a plain number or an expression without a unit; a grip on the canvas drags it:
the grip sits on the image of the first entity's anchor point and slides along the ray from the point, so its
distance from the point over the anchor's is the factor), OK, Cancel. The Entities selector is active first; with
entities selected before the tool starts they are the Entities and the Point selector is active, so the next
click picks the point. While the entities, the point and a factor other than one are set the result is previewed.
OK scales through the editor (one undo step; U39 for what refers to the selection) and closes the dialog and the
tool, one-shot (14.2); Cancel, Esc or the panel's close button leave nothing; Enter is OK.
"""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtWidgets import QLineEdit

from jjcad.core.expressions import number_text
from jjcad.core.sketch import scale as sc
from jjcad.core.sketch.describe import describe_ref
from jjcad.core.sketch.hittest import PICK_PIXELS, pick_kinds
from jjcad.core.sketch.model import SketchError
from jjcad.plugins.sketch.mirror_tools import SelectionDialog, enter_is_ok, object_at
from jjcad.plugins.sketch.tools import SketchTool

DIALOG = "sketch.scale.dialog"
MIN_FACTOR = 1e-6


class ScaleTool(SketchTool):
    tool_id = "scale"
    label = "Scale"
    repeats = False

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        self.entities: list[str] = sc.objects_of(editor.sketch, editor.selection)
        self.point_ref: str | None = None
        self.factor: float = 1.0
        self.factor_text: str = "1"
        self.selector = "point" if self.entities else "entities"  # the selector a click answers
        self.preview: list = []
        self.dialog: ScaleDialog | None = None
        editor.set_selection(list(self.entities))
        if session.ui is not None:
            self.dialog = session.invoke(DIALOG)  # through the one checked way in (item E1b)
        self._update()

    # -- state --------------------------------------------------------------------------------------------------------
    def prompt(self) -> str:
        if self.selector == "entities":
            return "Scale: click the entities to scale, then the Point selector and the point to scale about; OK"
        return "Scale: click the point to scale about (an end, a centre or the sketch origin), type the factor or drag the grip; OK"

    def set_selector(self, which: str) -> None:
        self.selector = which
        self._update()

    def read_factor(self, text: str) -> tuple[float | None, str]:
        """The Scale Factor field's text: a plain number or an expression without a unit (the document's parameters may be
        named), empty for 1: the factor, or None and the plain-English reason it does not read."""
        if not text.strip():
            return 1.0, ""
        try:
            value = self.editor.evaluate_number(text)
        except (SketchError, ValueError) as exc:  # ValueError: the expression's own error (ExpressionError), "d" half-typed
            return None, str(exc)
        return (float(value), "") if value > MIN_FACTOR else (None, "The scale factor must be more than zero")

    def set_factor_text(self, text: str) -> str:
        """The field as typed: returns the reason it does not read ("" when it does); the factor then stays."""
        self.factor_text = text
        value, why = self.read_factor(text)
        if value is not None:
            self.factor = value
        self._update()
        return why

    def refusal(self) -> str:
        return self.editor.scale_refusal(self.entities, self.point_ref, self.factor)

    def _update(self) -> None:
        showing = bool(self.entities) and self.point_ref is not None and abs(self.factor - 1.0) > 1e-12
        self.preview = self.editor.scale_preview(self.entities, self.point_ref, self.factor) if showing else []
        selection = list(self.entities)
        if self.point_ref and self.editor.is_selectable(self.point_ref):
            selection.append(self.point_ref)
        self.editor.set_selection(selection)
        if self.dialog is not None:
            self.dialog.sync(self)
            self.dialog.asked(self)
        self.changed()

    def asked(self) -> tuple:
        return list(self.entities), self.point_ref, self.factor

    def sketch_changed(self) -> None:
        """Undo, Redo or Delete changed the sketch under the open dialog (Dwayne's finding F1): what it took away
        leaves the Entities, and the preview, the grip and the dialog follow; a Point taken away is left to the
        selector, which reads Select, and to OK's plain refusal."""
        self.entities = [i for i in self.entities if i in self.editor.sketch.entities]
        if self.dialog is not None:
            self.dialog.refusal_over()  # what held it may be gone
        self._update()

    def make(self) -> bool:
        """OK: the scale through the editor (one undo step); the tool then ends. False with a message when the
        entities or the point are missing or the scale is refused (U39's expression-driven dimension among them)."""
        why = self.refusal()
        if why:
            self.say(why)
            return False
        # the typed operation (item E5d), through the window's look: past the bound it is run in a worker first (item E14d)
        outcome = self.run_judged_typed({"items": list(self.entities), "point": self.point_ref, "factor": float(self.factor)})
        if outcome in ("refused", "held"):  # a refusal, or another check runs: refused in its sentence, the dialog stays
            return False
        self._close()  # done, or waiting on its check, the bar's words and Cancel carrying it
        self.editor.set_tool(None)
        self.editor.set_selection([])
        return True

    def _close(self) -> None:
        self.preview = []
        dialog, self.dialog = self.dialog, None
        if dialog is not None:
            dialog.close_quietly()

    # -- the grip (API 1.10) ------------------------------------------------------------------------------------------
    def _anchor(self) -> tuple[float, float] | None:
        """The selection's point farthest from the scale point: the grip lies on its image. A circle or an arc scaled
        about its own centre has no such point, so the grip takes the point on its rim to the right of the centre."""
        sketch = self.editor.sketch
        if not self.point_ref or not sketch.is_point_ref(self.point_ref):
            return None
        px, py = sketch.point(self.point_ref)
        points = [p for eid in self.entities if eid in sketch.entities for p in sketch.entities[eid].points().values()]
        far = max(points, key=lambda p: math.dist(p, (px, py)), default=None)
        if far is not None and math.dist(far, (px, py)) >= 1e-9:
            return far
        first = sketch.entities.get(self.entities[0]) if self.entities else None
        radius = getattr(first, "radius", None)
        center = getattr(first, "center", None)
        if radius and center is not None:
            return (center[0] + float(radius), center[1])
        return None

    def handles(self) -> list[tuple[str, tuple[float, float]]]:
        anchor = self._anchor()
        if anchor is None:
            return []
        px, py = self.editor.sketch.point(self.point_ref)
        return [("factor", (px + (anchor[0] - px) * self.factor, py + (anchor[1] - py) * self.factor))]

    def drag_handle(self, name: str, point: tuple[float, float]) -> None:
        anchor = self._anchor()
        if name != "factor" or anchor is None or not self.point_ref:
            return
        px, py = self.editor.sketch.point(self.point_ref)
        ax, ay = anchor[0] - px, anchor[1] - py
        length2 = ax * ax + ay * ay
        if length2 < 1e-18:
            return
        along = ((point[0] - px) * ax + (point[1] - py) * ay) / length2  # the grip slides along the ray from the point
        self.factor = max(MIN_FACTOR, along)
        self.factor_text = number_text(round(self.factor, 4))
        if self.dialog is not None:
            self.dialog.typed = False
        self._update()
        if self.dialog is not None:
            self.dialog.reads("")  # the drag rewrote the field: what a half-typed one said no longer stands

    # -- canvas callbacks ---------------------------------------------------------------------------------------------
    def _hovered(self, event) -> str | None:
        if self.selector == "point":
            return pick_kinds(self.editor.sketch, event.xy, self.project, ("point",), PICK_PIXELS, near=self.editor.nearby())
        return object_at(self.editor, event.xy, self.project)

    def move(self, event) -> bool:
        super().move(event)
        if self.grabbed is None:
            self.editor.set_hover(self._hovered(event))
        return True

    def release(self, event) -> bool:
        super().release(event)
        click = self.press_pos is not None and not self.dragging
        if self.let_go() and not click:  # the grip dragged; a press on it let go without a drag is a click, and picks (KB B20)
            return True
        self.press_pos = None
        if not click:
            return True
        picked = self._hovered(event)
        if picked is None:
            return True
        if self.selector == "point":
            self.point_ref = picked
            self.say(f"Point: {describe_ref(self.editor.sketch, picked, [picked])}")
        elif picked in self.entities:
            self.entities.remove(picked)
        else:
            self.entities.append(picked)
        self._update()
        return True

    def double_click(self, event) -> bool:
        self.press_pos = None
        return True

    def consume_enter(self) -> bool:
        return enter_is_ok(self, bool(self.entities))

    def preview_items(self) -> list[tuple]:
        return [("entity", e) for e in self.preview]

    def cancel(self) -> None:
        self._close()
        self.editor.set_selection([])
        self.editor.set_hover(None)
        super().cancel()

    def stop(self) -> None:
        self._close()
        super().stop()


class ScaleDialog(SelectionDialog):
    """The Scale dialog in the Command panel: Entities, Point, Scale Factor, OK, Cancel (U21's labels; departure 42)."""

    tool_class = ScaleTool
    name = "scale"

    def __init__(self, session, parent=None) -> None:
        super().__init__(session, parent)
        self.typed = False
        self.entities = self.selector_button("entities", "The curves, points and texts to scale: click one to add or remove it")
        self.entities.clicked.connect(lambda: self._choose("entities"))
        self.form.addRow("Entities", self.entities)
        self.point = self.selector_button("point", "The point to scale about: an end, a centre, a sketch point or the sketch origin")
        self.point.clicked.connect(lambda: self._choose("point"))
        self.form.addRow("Point", self.point)
        self.factor = QLineEdit("1", self)
        self.factor.setObjectName("scale_factor")
        self.factor.setToolTip("How many times larger (more than 1) or smaller (less than 1): a plain number or an expression; the grip on the canvas drags it")
        self.factor.textEdited.connect(self._factor_edited)
        self.factor.returnPressed.connect(self.accept)
        self.form.addRow("Scale Factor", self.factor)

    def _choose(self, which: str) -> None:
        tool = self._tool()
        if tool is not None:
            tool.set_selector(which)

    def unread(self, tool: ScaleTool) -> str:
        return tool.read_factor(self.factor.text())[1] if self.typed else ""

    def _factor_edited(self, text: str) -> None:
        self.typed = True
        tool = self._tool()
        if tool is not None:
            self.reads(tool.set_factor_text(text))

    def sync(self, tool: ScaleTool) -> None:
        n = len(tool.entities)
        self.entities.setText(f"{n} selected" if n else "Select")
        sketch = tool.editor.sketch
        if tool.point_ref and sketch.is_point_ref(tool.point_ref):
            self.point.setText("The sketch origin" if sketch.is_origin(tool.point_ref) else describe_ref(sketch, tool.point_ref, [tool.point_ref]).capitalize())
        else:
            self.point.setText("Select")
        self.entities.setChecked(tool.selector == "entities")
        self.point.setChecked(tool.selector == "point")
        if not self.typed and not self.factor.hasFocus() and self.factor.text() != tool.factor_text:
            self.factor.setText(tool.factor_text)


def scale_dialog(session, parent=None) -> ScaleDialog:
    return ScaleDialog(session, parent)


def open_dialog(session) -> None:
    """The dialog command runs through its registered dialog; called directly, nothing to do."""


__all__ = ["DIALOG", "MIN_FACTOR", "ScaleDialog", "ScaleTool", "open_dialog", "scale_dialog"]
