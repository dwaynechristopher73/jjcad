"""Base class for UI regions.

A region is a widget created by a plugin's region factory and placed in one
of the main window's slots. ``Region`` adds the session, automatic
subscription to session events, and teardown when the host rebuilds.
Third-party regions may be any ``QWidget``; this base is a convenience.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from jjcad.core.session import Session


class Region(QWidget):
    region_id: str = ""

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session = session
        session.subscribe(self.on_session_event)

    def on_session_event(self, event: str) -> None:  # noqa: B027 - optional hook
        """Override to react to ``document``, ``history``, ``selection``, ``dirty``, ``workspace``."""

    def teardown(self) -> None:
        """Called by the host before the region is destroyed."""
        self.session.unsubscribe(self.on_session_event)
