"""``SketchEditor``: the sketch being edited, and ``EditSketch``, the one
undoable command every sketch action becomes (plan 2.4).

The editor owns a *working copy* of its feature's sketch. Tools draw into
the working copy, solve it and then ``commit``: one ``EditSketch`` command
(old params, new params) goes through ``Session.push``, so Ctrl+Z inside a
sketch undoes one completed action (U11), the document is dirty, the
timeline refreshes and ``Document.regenerate`` runs (a solve plus wire
building). After an undo or redo the working copy is re-read from the
feature's params. A commit whose solve fails or degenerates is refused:
the working copy is restored and the report says why.

The editor also holds what the chunk 1 UI needs around the geometry: the
active tool (an interaction handler), the sketch selection (entity IDs),
the pending tool to start once a plane is picked, and the camera to go
back to on Finish Sketch. It knows nothing about Qt.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from jjcad.core.commands import Command
from jjcad.core.document import Document, Feature
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.profiles import SketchPlane, plane_from_params
from jjcad.core.sketch.solve import SolveReport, solve_sketch

log = logging.getLogger(__name__)


class EditSketch(Command):
    """Replace a sketch feature's params (one completed sketch action)."""

    def __init__(self, document: Document, feature: Feature, old_params: dict[str, Any], new_params: dict[str, Any], label: str = "Edit sketch") -> None:
        self.document = document
        self.feature = feature
        self.old = dict(old_params)
        self.new = dict(new_params)
        self.label = f"{label} ({feature.name})"

    def do(self) -> None:
        self.feature.params = dict(self.new)
        self.document.regenerate()

    def undo(self) -> None:
        self.feature.params = dict(self.old)
        self.document.regenerate()


class SketchEditor:
    def __init__(self, session: Any, feature: Feature) -> None:
        self.session = session
        self.feature = feature
        self.name = feature.name
        self.sketch: Sketch = Sketch.from_params(feature.params)
        self.report: SolveReport = solve_sketch(self.sketch)
        self.plane: SketchPlane = plane_from_params(self.sketch.plane, session.document.bodies, self.name)
        self.tool: Any = None  # the running interaction handler, or None
        self.tool_id: str = ""
        self.selection: list[str] = []  # selected entity IDs (chunk 1: click, Ctrl+click, Esc, Del)
        self.saved_camera: Any = None  # restored on Finish when Auto look at sketch is on
        self.message: str = ""  # the last plain-English message for the status bar
        self._listeners: list[Callable[[str], None]] = []
        session.subscribe(self._on_session_event)

    # -- events -------------------------------------------------------------------
    def subscribe(self, callback: Callable[[str], None]) -> None:
        self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[str], None]) -> None:
        self._listeners = [c for c in self._listeners if c != callback]

    def notify(self, event: str) -> None:
        """``"sketch"`` (geometry or report changed), ``"selection"``, ``"tool"``, ``"preview"``."""
        for callback in list(self._listeners):
            callback(event)

    def _on_session_event(self, event: str) -> None:
        if event == "history" and self.session.active_sketch is self:
            # undo, redo or another command touched the document: re-read the working copy
            if self.feature not in self.session.document.features:
                return
            self.sketch = Sketch.from_params(self.feature.params)
            self.report = solve_sketch(self.sketch)
            self.selection = [i for i in self.selection if i in self.sketch.entities]
            self.notify("sketch")

    # -- the working copy -------------------------------------------------------------
    def solve(self) -> SolveReport:
        self.report = solve_sketch(self.sketch)
        self.notify("sketch")
        return self.report

    def commit(self, label: str = "Edit sketch") -> SolveReport:
        """Solve the working copy and push it as one undoable action. A solve
        that fails or degenerates is refused: the working copy goes back to
        the feature's params and the report carries the message."""
        report = solve_sketch(self.sketch)
        if report.status in ("failed", "degenerate"):
            self.sketch = Sketch.from_params(self.feature.params)
            self.report = solve_sketch(self.sketch)
            self.message = report.message
            log.info("Sketch edit refused: %s", report.message)
            self.notify("sketch")
            return report
        self.report = report
        self.message = report.message
        new_params = self.sketch.to_params()
        if new_params != self.feature.params:
            self.session.push(EditSketch(self.session.document, self.feature, self.feature.params, new_params, label))
        self.notify("sketch")
        return report

    def revert(self) -> None:
        """Drop uncommitted changes to the working copy (a cancelled tool)."""
        self.sketch = Sketch.from_params(self.feature.params)
        self.report = solve_sketch(self.sketch)
        self.notify("sketch")

    def label(self) -> str:
        return self.report.label(self.name)

    # -- tools --------------------------------------------------------------------------
    def set_tool(self, tool: Any, tool_id: str = "") -> None:
        if self.tool is not None and self.tool is not tool:
            stop = getattr(self.tool, "stop", None)
            if callable(stop):
                stop()
        self.tool = tool
        self.tool_id = tool_id if tool is not None else ""
        self.notify("tool")
        self.session.notify("mode")  # the contexts changed (sketch_command)

    def escape(self) -> bool:
        """Esc: the tool first (exit it, drop the rubber-band entity), else
        clear the selection. Never leaves the sketch (section 14.1).
        Returns True when something was done."""
        if self.tool is not None:
            handler = getattr(self.tool, "cancel", None)
            if callable(handler):
                handler()
            self.set_tool(None)
            return True
        if self.selection:
            self.set_selection([])
            return True
        return False

    def enter(self) -> None:
        """Enter with nothing typed ends the tool (section 4)."""
        if self.tool is not None:
            handler = getattr(self.tool, "accept", None)
            if callable(handler):
                handler()
            self.set_tool(None)

    # -- selection (chunk 1 minimum; chunk 2 adds hover, box and badges) ------------------
    def set_selection(self, ids: list[str]) -> None:
        ids = [i for i in ids if i in self.sketch.entities]
        if ids != self.selection:
            self.selection = ids
            self.notify("selection")

    def toggle_selected(self, entity_id: str) -> None:
        if entity_id in self.selection:
            self.set_selection([i for i in self.selection if i != entity_id])
        else:
            self.set_selection([*self.selection, entity_id])

    def delete_selection(self) -> list[str]:
        """Del: remove the selected entities with their constraints and dimensions (U22)."""
        if not self.selection:
            raise SketchError("Select a sketch line, arc, circle or point to delete")
        removed: list[str] = []
        for entity_id in list(self.selection):
            if entity_id in self.sketch.entities:
                removed += self.sketch.remove_entity(entity_id)
        self.selection = []
        self.notify("selection")
        self.commit("Delete")
        return removed

    # -- leaving ------------------------------------------------------------------------------
    def leave(self) -> None:
        """Finish Sketch: stop the tool, keep the feature (an empty sketch
        stays, U5) and stop listening to the session."""
        if self.tool is not None:
            self.set_tool(None)
        self.session.unsubscribe(self._on_session_event)
        self.notify("leave")
