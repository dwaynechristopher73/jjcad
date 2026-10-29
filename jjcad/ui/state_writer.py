"""Test-only: the state dump kept current in the file ``JJCAD_STATE_DUMP`` names (Phase 2 chunk 6 item T1).

Installed at startup as the hands-on probe is (``jjcad/ui/app.py``) and off unless the variable is set; there is no
on-screen control (decision 108: it is test tooling). Every 100 ms the writer reads a cheap revision key
(``jjcad.core.state.revision`` with the writer's count of the session's ``history`` and ``document`` events, which
an undo followed by a command of the same label moves when the labels do not) and, when it changed, writes
``jjcad.api.state_dump`` to the file atomically (a temporary file beside it, then ``os.replace``), as the probe
writes its own. It writes nothing during a direct drag: the dump waits for the release, so a drag frame never pays
for it. The
hands-on scripts read the file through ``tools/handson/state_file.py`` (``App.state()`` and ``App.wait_state()``
in ``tools/handson/driver.py``).
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QTimer

from jjcad.api import state_dump
from jjcad.core.state import dumps, revision

log = logging.getLogger(__name__)

ENV_VAR = "JJCAD_STATE_DUMP"
INTERVAL_MS = 100


class StateWriter(QObject):
    def __init__(self, parent: QObject, session: Any, path: Path) -> None:
        super().__init__(parent)
        self.session = session
        self.path = Path(path)
        self.writes = 0
        self._last: tuple | None = None
        self._events = 0  # the session's history and document events: an undo then a same-labelled command moves it
        session.subscribe(self._count)
        self._timer = QTimer(self)
        self._timer.setInterval(INTERVAL_MS)
        self._timer.timeout.connect(self.check)
        self._timer.start()
        self.check()

    def check(self) -> None:
        """Write the dump when the revision changed (never during a drag)."""
        try:
            editor = self.session.active_sketch if self.session.mode == "sketch" else None
            if editor is not None and getattr(editor, "drag", None) is not None:
                return
            key = (self._events, revision(self.session))
            if key == self._last:
                return
            self.write()
            self._last = key
        except Exception:  # noqa: BLE001 - test tooling must never take the app down
            log.exception("state writer could not write %s", self.path)

    def _count(self, event: str) -> None:
        if event in ("history", "document"):
            self._events += 1

    def write(self) -> None:
        text = dumps(state_dump(self.session))
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, self.path)
        self.writes += 1


def install(parent: QObject, session: Any) -> StateWriter | None:
    """Start the writer when ``JJCAD_STATE_DUMP`` is set; else nothing."""
    path = os.environ.get(ENV_VAR)
    if not path:
        return None
    log.info("state writer keeping the state dump in %s", path)
    return StateWriter(parent, session, Path(path))
