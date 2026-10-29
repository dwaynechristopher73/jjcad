"""Test-only: the state dump kept current in the file ``JJCAD_STATE_DUMP`` names (Phase 2 chunk 6 item T1).

Installed at startup as the hands-on probe is (``jjcad/ui/app.py``) and off unless the variable is set; there is no
on-screen control (decision 108: it is test tooling). Every 100 ms the writer reads a cheap revision key (the
document's path, modified flag, unit and counts, the undo stack's labels, the mode, both selections, the open
sketch's solve report, counts, message, running tool and profile count) and, when it changed, writes
``jjcad.api.state_dump`` to the file atomically (a temporary file beside it, then ``os.replace``), as the probe
writes its own. The key holds values, never ``id()`` of objects, which Python may reuse once an object is freed. It
writes nothing during a direct drag: the dump waits for the release, so a drag frame never pays for it. The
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
from jjcad.core.state import dumps

log = logging.getLogger(__name__)

ENV_VAR = "JJCAD_STATE_DUMP"
INTERVAL_MS = 100


def _report_key(report: Any) -> tuple:
    return (report.status, report.dof, tuple(report.conflicting), tuple(report.redundant), tuple(report.partially_redundant),
            tuple(report.degenerate), tuple(sorted(report.constrained.items())), report.probe_complete)


def revision(session: Any) -> tuple:
    """What changes whenever the dump would: cheap to read, compared every interval."""
    document = session.document
    editor = session.active_sketch if session.mode == "sketch" else None
    sketch = None
    if editor is not None:
        model = editor.sketch
        sketch = (editor.name, _report_key(editor.report), len(model.entities), len(model.constraints), len(model.dimensions), editor.message,
                  editor.tool_id if editor.tool is not None else None, tuple(editor.selection), len(editor.regions))
    labels, redo_labels = session.undo.labels()
    return (document.path, session.dirty, document.display_unit, len(document.features), len(document.parameters), tuple(labels),
            tuple(redo_labels), session.mode, tuple(session.selection), sketch)


class StateWriter(QObject):
    def __init__(self, parent: QObject, session: Any, path: Path) -> None:
        super().__init__(parent)
        self.session = session
        self.path = Path(path)
        self.writes = 0
        self._last: tuple | None = None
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
            key = revision(self.session)
            if key == self._last:
                return
            self.write()
            self._last = key
        except Exception:  # noqa: BLE001 - test tooling must never take the app down
            log.exception("state writer could not write %s", self.path)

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
