"""Helper run by ``test_recovery.py`` in a subprocess: the real launch path (``jjcad.ui.app.build``) with its data folder
in ``JJCAD_DATA_DIR``, an edit made by typed keys, the recovery timer left to write its copy (its minute shortened),
and then nothing more: the test kills the process. It prints one line once the copy is there.

Not a test module itself (leading underscore)."""

from __future__ import annotations

import json
import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from jjcad.ui.app import build


def main() -> int:
    app, window, session = build([sys.argv[0]])
    sys.excepthook = sys.__excepthook__  # a fault here ends the process: no crash box nobody answers
    QTest.qWaitForWindowExposed(window)
    QTest.qWait(300)
    window.recovery_timer.minute_s = 0.01  # five of them: 50 ms
    window.recovery_timer.timer.setInterval(100)
    offered = window.region("command_dialogs").active_command
    search = window.show_command_search()  # its S key needs the window in front, which a process started here may not get
    QTest.keyClicks(search.field, "box")
    QTest.keyClick(search.field, Qt.Key.Key_Return)
    for _ in range(200):
        QTest.qWait(50)
        if session.recovery.file is not None:
            break
    result = {"pid": os.getpid(), "offered": offered, "features": [f.name for f in session.document.features], "copy": str(session.recovery.file or "")}
    print(json.dumps(result), flush=True)
    QTest.qWait(120_000)
    return 0


if __name__ == "__main__":
    sys.exit(main())
