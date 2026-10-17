"""What an interaction handler receives from the canvas (API 1.6).

``InteractionEvent`` carries the logical canvas position, the global
position (for popups), the mouse buttons and keyboard modifiers of the Qt
event, and ``plane_point``: where the eye ray through the cursor meets the
handler's ``plane`` in sketch coordinates (None when the handler has no
plane or the ray is parallel to it). Handlers are plain objects with any of
``press``, ``move``, ``release``, ``double_click`` (returning True to
consume), ``escape``, ``enter`` and ``stop``.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QPointF, Qt


@dataclass
class InteractionEvent:
    pos: QPointF
    global_pos: QPointF
    buttons: Qt.MouseButton
    modifiers: Qt.KeyboardModifier
    plane_point: tuple[float, float] | None

    @property
    def ctrl(self) -> bool:
        return bool(self.modifiers & Qt.KeyboardModifier.ControlModifier)

    @property
    def shift(self) -> bool:
        return bool(self.modifiers & Qt.KeyboardModifier.ShiftModifier)

    @property
    def xy(self) -> tuple[float, float]:
        return (self.pos.x(), self.pos.y())
