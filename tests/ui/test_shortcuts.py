"""Keyboard shortcuts, driven by real key presses on the window.

Every shortcut comes from ``CommandSpec.shortcut`` and is bound window-wide
by ``ui.shortcuts.ShortcutBinder``: Ctrl+N, Ctrl+O, Ctrl+S, Ctrl+Shift+S,
Ctrl+Z, Ctrl+Y, Esc, F6 fit, F2 pan, F3 zoom, F4 orbit (Fusion's Inventor
preset), Ctrl+1 to Ctrl+7 standard views (SolidWorks), Ctrl+/ the list, S
the command search, Del (greyed in Phase 1). A
plugin's own shortcut works on load and stops on unload; a key claimed twice
goes to the first registration and is listed as a conflict. Inside a text
field, typing and the field's own Ctrl+Z, Ctrl+Y and Esc stay in the field.

The native file dialogs cannot be driven by test input; where a key opens
one, the dialog function is stubbed to prove the key reached it.
"""

from __future__ import annotations

import sys
import types

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog

from jjcad.api import Plugin
from jjcad.core.fileformat import load
from tests.ui.conftest import activate as _activate, add_box

CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier
EXPECTED_KEYS = {
    "file.new": "Ctrl+N", "file.open": "Ctrl+O", "file.save": "Ctrl+S", "file.save_as": "Ctrl+Shift+S",
    "edit.undo": "Ctrl+Z", "edit.redo": "Ctrl+Y", "select.clear": "Esc", "help.shortcuts": "Ctrl+/",
    "view.fit": "F6", "view.pan": "F2", "view.zoom": "F3", "view.orbit": "F4",
    "view.front": "Ctrl+1", "view.back": "Ctrl+2", "view.left": "Ctrl+3", "view.right": "Ctrl+4",
    "view.top": "Ctrl+5", "view.bottom": "Ctrl+6", "view.iso": "Ctrl+7",
    "edit.delete": "Del", "help.search": "S",
}


def _key(window, key, modifiers=Qt.KeyboardModifier.NoModifier):
    QTest.keyClick(window, key, modifiers)


def test_every_declared_shortcut_is_bound(window, session):
    binder = window.shortcuts
    declared = {spec.id: spec.shortcut for spec in session.registry.commands() if spec.shortcut}
    assert declared == EXPECTED_KEYS
    assert set(binder.actions) == set(EXPECTED_KEYS) and binder.conflicts == {}
    for command_id, key in EXPECTED_KEYS.items():
        action = binder.actions[command_id]
        assert action.shortcut().toString() == key.replace("Esc", "Esc"), command_id
        assert action.shortcutContext() == Qt.ShortcutContext.WindowShortcut


def test_file_and_edit_keys_run_the_commands(window, session, qtbot, tmp_path, monkeypatch):
    _activate(window, qtbot)
    add_box(session)
    assert len(session.document.features) == 1
    _key(window, Qt.Key.Key_Z, CTRL)
    assert session.document.features == []
    _key(window, Qt.Key.Key_Y, CTRL)
    assert len(session.document.features) == 1

    path = tmp_path / "keys.jjcad"
    session.run("file.save", str(path))  # gives the document a file; Ctrl+S then saves there
    add_box(session, "Box2")
    assert session.dirty
    _key(window, Qt.Key.Key_S, CTRL)
    assert not session.dirty
    assert [f.name for f in load(path).features] == ["Box1", "Box2"]
    assert window.statusBar().currentMessage() == "Saved keys.jjcad"

    calls: list[str] = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a: (calls.append("save_as"), ("", ""))[1]))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a: (calls.append("open"), ("", ""))[1]))
    _key(window, Qt.Key.Key_S, CTRL | SHIFT)
    _key(window, Qt.Key.Key_O, CTRL)
    assert calls == ["save_as", "open"]

    _key(window, Qt.Key.Key_N, CTRL)  # the document is clean, so no prompt
    assert session.document.features == [] and session.document.path is None
    assert window.windowTitle().startswith("Untitled - ")


def test_view_keys_fit_arm_modes_and_set_standard_views(canvas, window, session, qtbot):
    _activate(window, qtbot)
    add_box(session)
    canvas.scene.zoom(3.0)
    _key(window, Qt.Key.Key_F6)
    w, h = canvas.scene.size()
    corners = [canvas.scene.project(x, y, z) for x in (0, 40) for y in (0, 20) for z in (0, 10)]
    assert all(0 < cx < w and 0 < cy < h - canvas._reserve_px() for cx, cy in corners), corners

    for key, mode in ((Qt.Key.Key_F2, "pan"), (Qt.Key.Key_F3, "zoom"), (Qt.Key.Key_F4, "orbit")):
        _key(window, key)
        assert canvas.mode == mode
        assert window.region("navbar").buttons[f"view.{mode}"].isChecked()
    _key(window, Qt.Key.Key_F4)  # the same key again disarms
    assert canvas.mode is None

    views = {
        Qt.Key.Key_1: "front", Qt.Key.Key_2: "back", Qt.Key.Key_3: "left", Qt.Key.Key_4: "right",
        Qt.Key.Key_5: "top", Qt.Key.Key_6: "bottom", Qt.Key.Key_7: "iso",
    }
    expected = {}
    for name in views.values():
        session.run(f"view.{name}")
        expected[name] = canvas.scene.camera_direction()
    assert len({tuple(round(c, 3) for c in d) for d in expected.values()}) == 7  # seven distinct directions
    for key, name in views.items():
        session.run("view.iso" if name != "iso" else "view.top")
        _key(window, key, CTRL)
        assert canvas.scene.camera_direction() == pytest.approx(expected[name]), name


def test_escape_clears_a_mode_then_the_selection_from_any_focus(canvas, window, session, qtbot):
    _activate(window, qtbot)
    add_box(session)
    browser = window.region("browser")
    browser.tree.setFocus()
    qtbot.waitUntil(lambda: browser.tree.hasFocus(), timeout=3000)
    session.set_selection(["F:Box1:top"])
    _key(window, Qt.Key.Key_F4)
    assert canvas.mode == "orbit"
    _key(browser.tree, Qt.Key.Key_Escape)
    assert canvas.mode is None and session.selection == ["F:Box1:top"]  # a mode goes first
    _key(browser.tree, Qt.Key.Key_Escape)
    assert session.selection == []


def _plugin(shortcut: str, command_id: str = "sample.hello"):
    module = types.ModuleType(f"sample_plugin_{command_id.replace('.', '_')}")
    calls: list = []

    class SamplePlugin(Plugin):
        name = f"sample_{command_id}"

        def activate(self, ctx):
            ctx.register_command(command_id, "Hello", lambda session: calls.append(session), "Test", shortcut=shortcut, kind="ui", permission="read")

    module.PLUGIN = SamplePlugin()
    module.calls = calls
    return module


def test_plugin_shortcut_works_while_loaded_and_conflicts_lose_to_the_first_owner(window, session, manager, qtbot, tmp_path):
    _activate(window, qtbot)
    module = _plugin("Ctrl+Alt+H")
    manager.load_module(module)
    qtbot.waitUntil(lambda: "sample.hello" in window.shortcuts.actions, timeout=3000)
    _key(window, Qt.Key.Key_H, CTRL | Qt.KeyboardModifier.AltModifier)
    assert module.calls == [session]

    clash = _plugin("Ctrl+S", "sample.clash")
    manager.load_module(clash)
    qtbot.waitUntil(lambda: "sample.clash" in window.shortcuts.conflicts, timeout=3000)
    assert window.shortcuts.conflicts == {"sample.clash": "file.save"}
    session.run("file.save", str(tmp_path / "c.jjcad"))
    add_box(session)
    _key(window, Qt.Key.Key_S, CTRL)
    assert clash.calls == [] and not session.dirty  # Ctrl+S still saves
    rows = dict(_open_list(window, qtbot).rows())
    assert rows["sample.clash"] == "Ctrl+S (used by file.save)"

    manager.unload(clash.PLUGIN.name)
    manager.unload(module.PLUGIN.name)
    qtbot.waitUntil(lambda: "sample.hello" not in window.shortcuts.actions, timeout=3000)
    _key(window, Qt.Key.Key_H, CTRL | Qt.KeyboardModifier.AltModifier)
    assert module.calls == [session]  # not run again
    assert window.shortcuts.conflicts == {}


def _open_list(window, qtbot):
    _key(window, Qt.Key.Key_Slash, CTRL)
    dialogs = window.region("command_dialogs")
    qtbot.waitUntil(lambda: dialogs.active_command == "help.shortcuts", timeout=3000)
    return dialogs.active_widget


def test_shortcut_list_opens_from_key_and_help_button_and_matches_the_registry(window, session, qtbot):
    _activate(window, qtbot)
    panel = _open_list(window, qtbot)
    assert window.docks["command_dialogs"].isVisible()
    rows = dict(panel.rows())
    assert set(rows) == set(EXPECTED_KEYS)
    for command_id, key in EXPECTED_KEYS.items():
        assert rows[command_id] == window.shortcuts.key_for(command_id), command_id
    assert window.region("command_dialogs").header_label.text() == "Keyboard shortcuts"
    categories = [panel.tree.topLevelItem(i).text(0) for i in range(panel.tree.topLevelItemCount())]
    assert categories == ["File", "Edit", "Help", "View", "Select"]

    panel.filter.setFocus()
    qtbot.waitUntil(lambda: panel.filter.hasFocus(), timeout=3000)
    QTest.keyClicks(panel.filter, "save")
    assert panel.filter.text() == "save"
    assert sorted(dict(panel.rows())) == ["file.save", "file.save_as"]

    window.region("command_dialogs").close_command()
    assert window.region("command_dialogs").active_command is None
    help_button = window.region("app_bar").button("help.shortcuts")
    assert help_button is not None and help_button.toolTip().endswith("(Ctrl+/)")
    qtbot.mouseClick(help_button, Qt.MouseButton.LeftButton)
    assert window.region("command_dialogs").active_command == "help.shortcuts"


def test_text_field_keeps_typing_and_its_own_undo_redo_and_escape(canvas, window, session, qtbot):
    """Addition D: with the focus in a text field, no app command runs on
    the keys the field needs."""
    _activate(window, qtbot)
    add_box(session)
    session.set_selection(["F:Box1:top"])
    panel = _open_list(window, qtbot)
    field = panel.filter
    field.setFocus()
    qtbot.waitUntil(lambda: field.hasFocus(), timeout=3000)
    before = len(session.document.features)

    QTest.keyClicks(field, "fit")
    assert field.text() == "fit"
    _key(field, Qt.Key.Key_Z, CTRL)  # the field's undo, not the document's
    assert field.text() == "" and len(session.document.features) == before and session.undo.can_undo
    _key(field, Qt.Key.Key_Y, CTRL)  # the field's redo, not the document's
    assert len(session.document.features) == before and not session.undo.can_redo
    if sys.platform == "win32":
        assert field.text() == "fit"  # Ctrl+Y is redo in Windows text fields
    QTest.keyClicks(field, "x")
    assert field.text().endswith("x")
    _key(field, Qt.Key.Key_Escape)  # stays in the field: the selection and the field survive
    assert session.selection == ["F:Box1:top"] and field.text().endswith("x")
    _key(window, Qt.Key.Key_F4)
    assert canvas.mode == "orbit"
    _key(field, Qt.Key.Key_Escape)
    assert canvas.mode == "orbit"  # Esc in the field does not reach the command
    canvas.setFocus()
    qtbot.waitUntil(lambda: canvas.hasFocus(), timeout=3000)
    _key(canvas, Qt.Key.Key_Escape)
    assert canvas.mode is None  # outside the field Esc is the command again
