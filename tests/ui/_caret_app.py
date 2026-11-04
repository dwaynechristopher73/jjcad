"""Helper run by ``test_handson_caret.py`` in a subprocess: the real launch path (``jjcad.ui.app.build``), a field with
the keyboard, and how many different pictures of it a blink gives. Not a test module itself (leading underscore)."""

from __future__ import annotations

import json

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFocusEvent, QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit

from jjcad.ui.app import build

FLASH_MS = 400  # a whole blink, set here so the runner's own setting does not decide the answer


def main() -> None:
    app, window, _session = build(["jjcad"])
    QGuiApplication.styleHints().setCursorFlashTime(FLASH_MS)
    field = QLineEdit("12.5 mm", window)
    field.setGeometry(40, 120, 180, 26)
    field.show()
    # the focus event itself, as the runner's window need not be the active one: the field then draws its caret
    QApplication.sendEvent(field, QFocusEvent(QEvent.Type.FocusIn, Qt.FocusReason.OtherFocusReason))
    field.setCursorPosition(3)
    pictures = set()
    for _ in range(3 * FLASH_MS // 20):
        QTest.qWait(20)
        image = field.grab().toImage()
        pictures.add(bytes(image.constBits()))
    print(json.dumps({"pictures": len(pictures)}))
    window.close()
    app.quit()


if __name__ == "__main__":
    main()
