"""The suite's two tiers stay split by folder (chunk 6 item B1): the headless folders (``tests/unit``,
``tests/golden``, ``tests/regen``) need no display, and every test under ``tests/ui`` carries the ``ui`` marker.

A headless module may use QtCore's value types and signals (``QPointF``, ``QRect``, ``Signal``: four do), which
need no display; it may not import a PySide6 module that does (QtGui, QtWidgets, QtOpenGL and the rest) or ask
for pytest-qt's ``qtbot``, ``qapp`` or ``qtlog``. A module that does belongs under ``tests/ui``."""

from __future__ import annotations

import ast
from pathlib import Path

from tests.conftest import is_ui_test

REPO = Path(__file__).resolve().parents[2]
HEADLESS = ("tests/unit", "tests/golden", "tests/regen")
DISPLAY_FREE = {"PySide6", "PySide6.QtCore"}
QT_FIXTURES = {"qtbot", "qapp", "qtlog", "qtmodeltester"}


def display_ties(path: Path) -> list[str]:
    """What ties one module to a display: an import of a PySide6 module other than QtCore (or of pytest-qt), or a
    test or fixture asking for a pytest-qt fixture."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [f"import {a.name}" for a in node.names if _bound(a.name)]
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            if _bound(node.module):
                found.append(f"from {node.module} import ...")
            elif node.module == "PySide6":
                found += [f"from PySide6 import {a.name}" for a in node.names if _bound(f"PySide6.{a.name}")]
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found += [f"{node.name}({a.arg})" for a in node.args.args if a.arg in QT_FIXTURES]
    return found


def _bound(module: str) -> bool:
    root = module.split(".")[0]
    return (root == "PySide6" and module not in DISPLAY_FREE) or root in ("pytestqt", "shiboken6")


def test_no_headless_module_needs_a_display():
    offenders = {}
    for folder in HEADLESS:
        for path in sorted((REPO / folder).rglob("*.py")):
            ties = display_ties(path)
            if ties:
                offenders[path.relative_to(REPO).as_posix()] = ties
    assert not offenders, f"headless modules that need a display (move them under tests/ui): {offenders}"


def test_every_test_under_tests_ui_is_a_ui_test_and_no_other_is():
    assert is_ui_test(REPO / "tests" / "ui" / "test_launch.py")
    assert is_ui_test(REPO / "tests" / "ui" / "sketch" / "test_sketch_chunk1.py")
    assert not is_ui_test(REPO / "tests" / "unit" / "test_undo.py")
    assert not is_ui_test(REPO / "tests" / "unit" / "ui" / "test_named_ui.py")
    assert not is_ui_test(REPO / "tools" / "spikes" / "canvas_grab" / "real_pointer_proof.py")
