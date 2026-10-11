"""Shared fixtures. Tests run headless; app data goes to a temp dir."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def _isolated_app_data(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("JJCAD_DATA_DIR", str(tmp_path_factory.mktemp("appdata")))


@pytest.fixture
def registry():
    """A clean registry with the built-in solid plugin loaded, torn down after."""
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry as global_registry

    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.solid", "builtin")
    yield global_registry
    manager.unload_all()
    global_registry.clear()


@pytest.fixture
def box_doc(registry):
    """Document with parameters L, W, H and a parametric box."""
    from jjcad.core.commands import AddFeature, UndoStack
    from jjcad.core.document import Document
    from jjcad.plugins.solid.features import BoxFeature

    doc = Document()
    doc.parameters.update({"L": 40.0, "W": 20.0, "H": 10.0})
    undo = UndoStack()
    undo.push(AddFeature(doc, BoxFeature("Box1", {"length": "L", "width": "W", "height": "H"})))
    return doc, undo
