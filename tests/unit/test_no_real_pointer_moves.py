"""Invariant 4 and decision 67, held headless: no test calls ``QTest.mouseMove``, which on Windows moves the real
pointer; a test sends its moves as events (``tests/ui/conftest.py``'s ``move_mouse``, the sketch tests' ``move_to``).
Only ``tests/ui/test_e2e_window.py`` moves the real pointer, through ``QCursor.setPos``, and puts it back. Chunk 6b item
F7's round-2 test called it and every local full run after it left the pointer on the box's side (S76)."""

from __future__ import annotations

import re
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]
CALL = re.compile(r"\bQTest\.mouseMove\s*\(")


def test_no_test_calls_qtest_mouse_move():
    found = []
    for path in sorted(TESTS.rglob("*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            code = line.split("#", 1)[0]
            if CALL.search(code):
                found.append(f"{path.relative_to(TESTS.parent).as_posix()}:{number}")
    assert not found, f"QTest.mouseMove moves the real pointer (decision 67): {found}"
