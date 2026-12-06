"""The modal-dialog watchdog (Phase 2 chunk 4 item 6; chunk 3 carry-over).

Run 117 hung 33 minutes on a modal dialog nobody could click. Every UI
test now runs under ``tests.ui.watchdog.ModalWatchdog`` (the autouse
fixture in ``tests/ui/conftest.py``): a modal box left open is closed after
10 s and the test fails naming it.
"""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from tests.ui.watchdog import ModalWatchdog

REPO = Path(__file__).resolve().parents[2]


def _close_any_modal_after(ms: int) -> None:
    """The test's own safety net, so a broken watchdog fails the test instead of hanging it."""

    def close() -> None:
        widget = QApplication.activeModalWidget()
        if widget is not None:
            widget.close()

    QTimer.singleShot(ms, close)


@pytest.mark.timing
def test_watchdog_closes_a_modal_box_left_open_and_names_it(qapp):
    watchdog = ModalWatchdog(timeout=0.5, poll_ms=50)
    watchdog.start()
    _close_any_modal_after(5000)
    box = QMessageBox(QMessageBox.Icon.Warning, "Over-constrained dimension", "Nobody answers this box")
    started = time.monotonic()
    box.exec()
    elapsed = time.monotonic() - started
    watchdog.stop()
    print(f"\nwatchdog closed the box after {elapsed:.2f} s")
    assert watchdog.closed == ["Over-constrained dimension: Nobody answers this box"]
    assert elapsed < 3.0


def test_watchdog_leaves_a_box_answered_in_time_alone(qapp):
    watchdog = ModalWatchdog(timeout=2.0, poll_ms=50)
    watchdog.start()
    box = QMessageBox(QMessageBox.Icon.Information, "Quick", "Answered at once")
    QTimer.singleShot(300, box.accept)
    _close_any_modal_after(5000)
    box.exec()
    watchdog.stop()
    assert watchdog.closed == []


def test_a_test_that_leaves_a_modal_box_open_fails_in_seconds_naming_it(tmp_path):
    """A child pytest run whose only test opens a modal box and waits: the
    autouse fixture's watchdog (at 1 s here) closes it and the test fails
    with the box's text, well inside the time the child is given."""
    (tmp_path / "conftest.py").write_text("from tests.ui.conftest import modal_watchdog  # noqa: F401\n", encoding="utf-8")
    (tmp_path / "test_hang.py").write_text(
        textwrap.dedent(
            """
            from PySide6.QtWidgets import QMessageBox

            def test_opens_a_box_nobody_answers(qapp):
                QMessageBox(QMessageBox.Icon.Warning, "Over-constrained dimension", "Nobody answers this box").exec()
            """
        ),
        encoding="utf-8",
    )
    env = dict(os.environ, PYTHONPATH=str(REPO), JJCAD_MODAL_TIMEOUT="1")
    started = time.monotonic()
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--basetemp={tmp_path / 'bt'}", str(tmp_path / "test_hang.py")],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=90,
    )
    elapsed = time.monotonic() - started
    output = result.stdout + result.stderr
    print(f"\nchild run took {elapsed:.1f} s, exit code {result.returncode}")
    assert result.returncode == 1, output
    assert "A modal dialog was left open" in output and "Nobody answers this box" in output, output
