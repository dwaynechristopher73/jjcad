"""The dimension value box (Phase 2 chunk 3 item 8, reference 10.1, 10.2,
10.4): the one ``ValueBox`` opened over a dimension's text.

It opens on placement when the palette's "Edit dimension when created"
check box is on (a preference, default on), on a double-click of the text
inside the sketch, and from outside the sketch when Show Dimensions is on
for that sketch (then on a sketch editor made for the edit alone). The
current value (or the expression) is pre-selected; typed digits replace
it. **Enter** takes a value, a unit, an expression, another dimension's
name (clicking that dimension inserts it) or ``Name=value``, which first
creates the user parameter and then sets the dimension to it; a refusal
(an unknown name, a value the sketch cannot take) shows a plain message in
the status bar, no timer clearing it (decision 60), and keeps the box open;
the message goes once the box holds a valid value (decision 92) and when the
box closes. **Esc** closes the box and keeps
the measured value (U9, U27); it never leaves the sketch. **Enter** with
nothing typed does the same (X16): the box shows the value rounded to the
display's decimals, which is never written back.
"""

from __future__ import annotations

import logging
from typing import Any

from PySide6.QtCore import QPoint

from jjcad.core.errors import error_of
from jjcad.core.execute import CommandRefused
from jjcad.core.expressions import ExpressionError, split_assignment
from jjcad.core.sketch.dimension_display import is_expression, value_text
from jjcad.core.sketch.model import SketchError
from jjcad.ui.value_box import ValueBox

log = logging.getLogger(__name__)

UNKNOWN_NAME = "{name} is not a parameter or dimension name. Type a value, a dimension's name or Name=value to make a parameter"


def _refusal(exc: Exception) -> str:
    """A refused set's words, an unknown name's in the box's own."""
    fault = exc.error if isinstance(exc, CommandRefused) else error_of(exc)
    if fault.code == "expression.name.unknown" and fault.params:
        return UNKNOWN_NAME.format(name=fault.params[0])
    return fault.message


def edit_text(dimension, display_unit) -> str:
    """What the box opens with: the expression when there is one, else the value."""
    if is_expression(dimension.expr):
        return dimension.expr
    return value_text(dimension.value, dimension.unit, display_unit)


class DimensionValueBox:
    """Owns the one ``ValueBox`` on the canvas host and the dimension it edits."""

    def __init__(self, session: Any) -> None:
        self.session = session
        self.box: ValueBox | None = None
        self.refusal = ""  # the last refusal this box put on the status bar
        self.editor: Any = None  # the SketchEditor the dimension belongs to
        self.dimension_id: str = ""
        self.temporary = False  # the editor was made for this edit (outside the sketch): leave it afterwards

    # -- the widget ----------------------------------------------------------------------------------
    def widget(self) -> ValueBox | None:
        if self.box is not None:
            try:
                self.box.isVisible()
            except RuntimeError:
                self.box = None
        if self.box is None:
            host_getter = getattr(self.session.ui, "canvas_host", None)
            host = host_getter() if callable(host_getter) else None
            if host is None:
                return None
            self.box = ValueBox(host)
            self.box.accepted.connect(self._on_accepted)
            self.box.cancelled.connect(self._on_cancelled)
            self.box.textEdited.connect(self._on_edited)
        return self.box

    @property
    def is_open(self) -> bool:
        return self.box is not None and self.box.is_open

    def _say(self, text: str) -> bool:
        """``text`` on the status bar, no timer clearing it (decision 60); False with no bar."""
        bar = getattr(self.session.ui, "statusBar", None)
        if callable(bar):
            (getattr(bar(), "show_until_next_command", None) or bar().showMessage)(text)
        return callable(bar)

    def _status(self, text: str) -> None:
        """A refusal of the open box: said, and kept as the box's own, so it goes once the box reads or closes."""
        if self._say(text):
            self.refusal = text

    def _reads(self, text: str) -> bool:
        """Whether the box holds a valid value: one the dimension's rule takes, by itself or after ``Name=``."""
        dimension = self.editor.sketch.dimensions.get(self.dimension_id) if self.editor is not None else None
        try:
            assignment = split_assignment(text.strip())
            expression = assignment[1] if assignment is not None else text.strip()
            return bool(expression) and dimension is not None and self.editor.evaluate_dimension_text(dimension, expression) is not None
        except (ExpressionError, SketchError, KeyError, ValueError):
            return False

    def _on_edited(self, text: str) -> None:
        if self.refusal and self._reads(text):
            self._drop_refusal()  # the field holds a valid value (decision 92)

    def _drop_refusal(self) -> None:
        """The box closed or holds a valid value: what it refused is over, so its words go from the status bar (P38, U88)."""
        words, self.refusal = self.refusal, ""
        bar = getattr(self.session.ui, "statusBar", None)
        ended = getattr(bar(), "command_ended", None) if callable(bar) else None
        if words and callable(ended):
            ended(words)

    # -- opening ---------------------------------------------------------------------------------------
    def open_for(self, editor: Any, dimension_id: str, text_centre: QPoint | None, temporary: bool = False) -> bool:
        """Open the box over ``dimension_id`` of ``editor`` (``text_centre`` in
        canvas host coordinates; the middle of the canvas when None)."""
        box = self.widget()
        if box is None:
            return False
        dimension = editor.sketch.dimensions.get(dimension_id)
        if dimension is None:
            return False
        self.close(keep=True)
        self.editor, self.dimension_id, self.temporary = editor, dimension_id, temporary
        if text_centre is None:
            host = box.parentWidget()
            text_centre = host.rect().center() if host is not None else QPoint(0, 0)
        box.open_at(text_centre, edit_text(dimension, self.session.document.display_unit), purpose=f"dimension:{dimension_id}")
        return True

    def insert_name(self, dimension_id: str) -> bool:
        """A click on another dimension's text while the box is open inserts its name."""
        if not self.is_open or dimension_id == self.dimension_id:
            return False
        self.box.insert_name(dimension_id)
        return True

    # -- closing ---------------------------------------------------------------------------------------
    def close(self, keep: bool = True) -> None:
        """Close the box; the dimension keeps its value (Esc, or a click
        elsewhere). The keyboard goes back to the canvas, so the next tool
        key starts a tool rather than typing into whatever Qt would focus
        next (the Change Parameters table, p2c3 step 10)."""
        had_focus = self.box is not None and self.box.hasFocus()
        if self.box is not None:
            self.box.close_box()
        self._finish_editor()
        self._drop_refusal()
        view = self.session.view
        if had_focus and view is not None:
            view.setFocus()

    def _finish_editor(self) -> None:
        if self.temporary and self.editor is not None:
            try:
                self.editor.leave()
            except Exception:  # noqa: BLE001 - never a crash from tidying up
                log.exception("Could not close the temporary sketch editor")
        self.editor, self.dimension_id, self.temporary = None, "", False

    # -- the keys ---------------------------------------------------------------------------------------
    def _on_cancelled(self) -> None:
        self.close(keep=True)

    def _on_accepted(self, text: str) -> None:
        editor, dimension_id = self.editor, self.dimension_id
        if editor is None or dimension_id not in editor.sketch.dimensions:
            self.close()
            return
        if self.box is not None and not self.box.typed:
            # nothing typed: Enter keeps the value as Esc does (X16, finding 14; S120), never the box's rounded text
            self.close(keep=True)
            return
        text = text.strip()
        from jjcad.plugins.sketch.controller import controller

        if controller(self.session).judging is not None:  # another check runs (item E14b): the held sentence, the box kept
            self._keep_open(self.session.held)
            return
        made_parameter = False
        try:
            # each a typed edit (Phase 2.5 item E5c), run as the box's Enter: inside what is running, so no command
            # starts and the running tool's prompt stays; Name=value is two undo steps, the parameter's and the set's
            assignment = split_assignment(text)
            if assignment is not None:
                name, expr = assignment
                if not expr:
                    raise SketchError(f"Type a value after {name} =")
                document = self.session.document
                if name not in document.parameters and name in {m.name for m in document.model_parameters()}:
                    # a dimension's name: Set Parameter would set that dimension; the box makes user parameters only
                    self._keep_open(f"A parameter named {name} already exists (it is a dimension)")
                    return
                # through the window's check (item E14e): a name already in the design sets that parameter, which may
                # move a piece past the bound (item-check round 1); a new one is set at once, as no dimension reads it yet
                if self._set_parameter(name, expr, {"sketch": editor.name, "dimension": dimension_id, "value": name}):
                    self.close()
                    return
                made_parameter = True
                text = name
            if not self._set_value({"sketch": editor.name, "dimension": dimension_id, "value": text}, made_parameter):
                # on a piece past the bound the value is solved in a worker first (item E14b, decision 524 (c)): the box
                # closes on the check's words and its Cancel, and the value is set or refused when the answer comes
                self.close()
                return
        except (CommandRefused, ExpressionError, SketchError, KeyError, ValueError) as exc:
            if made_parameter:
                self.session.do_undo()  # the parameter was made for this dimension; a refused set takes it back
            self._keep_open(_refusal(exc))
            return
        self.close()

    def _set_parameter(self, name: str, expr: str, value: dict[str, Any]) -> bool:
        """``Name=value``'s parameter set through the window's check (``parameter_check.run_checked``), as a typed edit
        inside what is running. False when it ran now, its refusal raised; True when it waits on a check in a worker: the
        box closes, and when the answer sets the parameter the dimension's own set (``value``) goes on from there, a
        later refusal of it taking the parameter's set back, as with a ``Name=value`` set at once."""
        from jjcad.plugins.sketch.parameter_check import run_checked

        def checked(error: BaseException | None, words: str) -> None:
            if error is not None:
                self._say(_refusal(error))
                return
            if words:
                return  # the check's own sentence is on the bar already (cancelled, not finished, the design replaced)
            try:
                self._set_value(value, True)
            except (CommandRefused, ExpressionError, SketchError, KeyError, ValueError) as exc:
                self.session.do_undo()
                self._say(_refusal(exc))

        def typed_edit(command_id: str, params: dict[str, Any]) -> Any:
            return self.session.execute(command_id, params).unwrap()

        return run_checked(self.session, "parameters.set", {"name": name, "expression": expr}, checked, way=typed_edit) is not None

    def _set_value(self, params: dict[str, Any], made_parameter: bool) -> bool:
        """The set, through the window's look (``judging.run_judged``): True when it ran now (below the bound, or no
        window), its refusal raised to the caller; False when it waits on a check in a worker, its answer then setting
        the value or refusing it in the status bar. A ``Name=value`` parameter made for the set is taken back with a
        later refusal, and with a check that ends without an answer taken (Cancel, a check that did not finish, the
        sketch left: the review's major 3 on item E14b, S232). The later refusal is said after the box closed, so it is
        the bar's until the next command, never the next box's own to drop."""
        from jjcad.plugins.sketch.judging import run_judged

        later = [False]

        def take_back() -> None:
            self.session.do_undo()

        def go() -> None:
            if not later[0]:
                self.session.invoke("sketch.dimension.set", params)
                return
            try:
                self.session.invoke("sketch.dimension.set", params)
            except (CommandRefused, ExpressionError, SketchError, KeyError, ValueError) as exc:
                if made_parameter:
                    take_back()
                self._say(_refusal(exc))

        ran = run_judged(self.session, "sketch.dimension.set", params, go, undone=take_back) if made_parameter else run_judged(self.session, "sketch.dimension.set", params, go)
        if ran:
            return True
        later[0] = True
        return False

    def _keep_open(self, message: str) -> None:
        """A refused Enter: its words on the status bar, the box open with its text ready to be replaced."""
        self._status(message)
        if self.box is not None:
            self.box.selectAll()
            self.box.setFocus()
