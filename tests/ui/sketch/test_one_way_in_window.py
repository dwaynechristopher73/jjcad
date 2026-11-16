"""One way in, at the window (Phase 2.5 item E1b): every toolbar button, menu entry, key, marking-menu wedge, search
row, alias, Browser and timeline action maps to a registry record; a control with none is found by the walk; Edit
Sketch from the Browser and a tool's own dialog go through the command's availability check."""

from __future__ import annotations

import dataclasses

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QAbstractButton, QMenu, QToolBar, QToolButton, QWidget

from jjcad.core.command_search import rank
from tests.ui.sketch.conftest import draw_lines, editor, settle, start_sketch_on_xy, toolbar_run

LEFT, NONE = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
# The controls of the tool bars and the navigation bar that start no command, each with why (by the start of its name).
NOT_COMMANDS = {
    "panel_menu:": "a toolbar panel's name: it opens the drop-down of that panel's own commands",
    "qt_toolbar_ext_button": "Qt's own overflow arrow of a tool bar",
    "workspace_button": "the workspace selector: it opens the list of workspaces, registry records of their own",
    "ScrollLeftButton": "Qt's own arrow of the toolbar's tab bar when the tabs do not fit",
    "ScrollRightButton": "Qt's own arrow of the toolbar's tab bar when the tabs do not fit",
    "cmd:view.menu": "the navigation bar's views button: it only opens the menu of the registered view commands",
    "cmd:view.grids_menu": "the navigation bar's grid button: it only opens the menu of the registered grid commands",
}


def strays(window) -> list[str]:
    """Every control of the window that starts something and maps to no registry record, in plain words."""
    registry, found = window.session.registry, []
    holders = [*window.findChildren(QToolBar), *(w for w in window.findChildren(QWidget) if type(w).__name__ == "NavBar")]
    for holder in holders:
        for button in holder.findChildren(QAbstractButton):
            name = button.objectName()
            command = getattr(button, "command_id", None) or (name[len("cmd:") :] if name.startswith("cmd:") else None)
            if any(name.startswith(prefix) for prefix in NOT_COMMANDS):
                continue
            if command is not None:
                if not registry.has_command(command):
                    found.append(f"the button {name} names the command {command}, which is not registered")
            else:
                found.append(f"the button {name or '(no name)'} of {holder.objectName()} starts no registered command")
    for menu in window.findChildren(QMenu):
        for action in menu.actions():
            if action.isSeparator() or action.menu() is not None:
                continue
            name = action.objectName()
            target = name[len("action:") :] if name.startswith("action:") else None
            known = target is not None and (
                registry.has_command(target) or (target.startswith("workspace.") and any(w.id == target[len("workspace.") :] for w in registry.workspaces()))
            )
            if not known:
                found.append(f"the menu entry {action.text()!r} ({name or 'no name'}) of {menu.objectName()} maps to no registered command")
    for action in window.findChildren(QAction):
        if action.objectName().startswith("shortcut:") and not registry.has_command(action.objectName()[len("shortcut:") :]):
            found.append(f"the key {action.shortcut().toString()} names {action.objectName()}, which is not registered")
    for entry in registry.marking_menu_entries():
        if not registry.has_command(entry.command_id):
            found.append(f"the marking menu's {entry.direction} entry names {entry.command_id}, which is not registered")
    for item in registry.all_panel_items():
        for command in (item.command_id, *item.dropdown):
            if not registry.has_command(command):
                found.append(f"the panel {item.panel} names {command}, which is not registered")
    for alias, command in registry.command_aliases().items():
        if not registry.has_command(command):
            found.append(f"the alias {alias} names {command}, which is not registered")
    for query in ("", "l", "box", "dim"):
        for spec in rank(registry.commands(), query):
            if not registry.has_command(spec.id):
                found.append(f"the search row {spec.label} names {spec.id}, which is not registered")
    return found


def test_every_control_maps_to_a_registry_record_and_a_planted_button_is_found(window, canvas, session, qtbot):
    registry = session.registry
    assert not strays(window), chr(10).join(strays(window))
    buttons = [b for b in window.findChildren(QAbstractButton) if getattr(b, "command_id", None)]
    entries = [a for a in window.findChildren(QAction) if a.objectName().startswith("action:")]
    assert len(buttons) >= 20 and len(entries) >= 40 and len(registry.marking_menu_entries()) >= 8 and len(registry.command_aliases()) >= 20
    print(
        f"\nthe walk: {len(buttons)} buttons, {len(entries)} menu entries, {len(registry.marking_menu_entries())} marking-menu entries, {len(registry.command_aliases())} aliases"
    )
    start_sketch_on_xy(qtbot, canvas, session)  # the Sketch tab's panels and the sketch's own menus
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    assert not strays(window), chr(10).join(strays(window))
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    # the Browser's and the timeline's own menus on a sketch
    browser, timeline = window.region("browser"), window.region("timeline")
    browser.tree.customContextMenuRequested.emit(browser.tree.visualItemRect(browser.sketch_item("Sketch1")).center())
    marker = timeline.marker("Sketch1")
    marker.customContextMenuRequested.emit(marker.rect().center())
    assert not strays(window), chr(10).join(strays(window))
    for menu in window.findChildren(QMenu):
        menu.close()
    # the plant: a button on the toolbar row that starts no command, and a menu entry that names none
    bar = next(b for b in window.findChildren(QToolBar) if b.objectName() == "toolbar_row_toolbar")
    planted = QToolButton(bar)
    planted.setObjectName("planted_button")
    bar.addWidget(planted)
    menu = next(m for m in window.findChildren(QMenu) if m.objectName() == "menu:app.file")
    entry = menu.addAction("Planted")
    entry.setObjectName("action:planted.nothing")
    assert strays(window) == [
        "the button planted_button of toolbar_row_toolbar starts no registered command",
        "the menu entry 'Planted' (action:planted.nothing) of menu:app.file maps to no registered command",
    ]
    menu.removeAction(entry)
    planted.setParent(None)
    planted.deleteLater()


def status_words(window) -> str:
    return window.statusBar().currentMessage()


def changed(a, b) -> float:
    """The share of sampled pixels (every fourth, each way) that differ between two grabs of the same widget."""
    if a.size() != b.size():
        return 1.0
    points = [(x, y) for x in range(0, a.width(), 4) for y in range(0, a.height(), 4)]
    return sum(1 for x, y in points if a.pixel(x, y) != b.pixel(x, y)) / len(points)


def refuse(monkeypatch, registry, command_id: str, check) -> None:
    """Give a registered command another ``enabled`` check for this test. The record is swapped in place: registering
    it again would tell the window, which builds its regions anew (the canvas with them)."""
    monkeypatch.setitem(registry._commands, command_id, dataclasses.replace(registry.command(command_id), enabled=check))


def test_edit_sketch_from_the_browser_on_a_sketch_that_cannot_be_edited_is_refused_with_the_reason(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    registry = session.registry
    spec = registry.command("sketch.edit")
    reason = "Sketch1 is being read by another program and cannot be edited"
    refuse(monkeypatch, registry, "sketch.edit", lambda session, params=None: reason)
    try:
        settle(qtbot, canvas)
        before = canvas.grab().toImage()
        bar = window.statusBar().grab().toImage()
        browser = window.region("browser")
        rect = browser.tree.visualItemRect(browser.sketch_item("Sketch1"))
        qtbot.mouseClick(browser.tree.viewport(), LEFT, NONE, rect.center())
        qtbot.mouseDClick(browser.tree.viewport(), LEFT, NONE, rect.center())
        settle(qtbot, canvas)
        assert session.mode == "" and status_words(window) == reason
        qtbot.waitUntil(lambda: window.statusBar().grab().toImage() != bar, timeout=1000)  # the reason is on the screen
        timeline = window.region("timeline")
        marker = timeline.marker("Sketch1")
        told = window.statusBar().grab().toImage()
        window.statusBar().clearMessage()
        qtbot.waitUntil(lambda: window.statusBar().grab().toImage() != told, timeout=1000)  # the words are gone
        qtbot.mouseDClick(marker, LEFT, NONE, marker.rect().center())
        settle(qtbot, canvas)
        assert session.mode == "" and status_words(window) == reason, "the timeline's way in is checked as well"
        qtbot.waitUntil(lambda: changed(window.statusBar().grab().toImage(), told) < 0.01, timeout=1000)  # the same words are on the screen again
        session.set_selection([])
        settle(qtbot, canvas)
        assert changed(canvas.grab().toImage(), before) < 0.02, "no sketch was entered: the view is as it was (entering turns the camera to the sketch)"
    finally:
        monkeypatch.setitem(registry._commands, "sketch.edit", spec)
    # with the command's own check back, the timeline enters the sketch though nothing is selected in the Browser
    session.set_selection([])
    marker = window.region("timeline").marker("Sketch1")
    qtbot.mouseDClick(marker, LEFT, NONE, marker.rect().center())
    settle(qtbot, canvas)
    assert session.mode == "sketch" and editor(session).name == "Sketch1"


def test_a_tools_own_dialog_is_started_through_the_checked_path(window, canvas, session, qtbot, monkeypatch):
    """Mirror opens its dialog as it starts. With the dialog's command refused, Mirror does not start and the reason
    is in the status bar; before item E1b the tool opened the dialog round the check."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    registry = session.registry
    spec = registry.command("sketch.mirror.dialog")
    refuse(monkeypatch, registry, "sketch.mirror.dialog", lambda session: "The Mirror dialog is switched off for this test")
    quiet = window.statusBar().grab().toImage()
    try:
        toolbar_run(qtbot, window, "sketch.mirror")  # by real input: its icon, or its entry in the panel's drop-down
        settle(qtbot, canvas)
        assert editor(session).tool is None and not window.command_dialog_open()
        assert status_words(window) == "The Mirror dialog is switched off for this test"
        qtbot.waitUntil(lambda: window.statusBar().grab().toImage() != quiet, timeout=1000)  # the reason is on the screen
    finally:
        monkeypatch.setitem(registry._commands, "sketch.mirror.dialog", spec)
    toolbar_run(qtbot, window, "sketch.mirror")
    settle(qtbot, canvas)
    assert editor(session).tool is not None and window.command_dialog_open(), "with the check back, Mirror starts with its dialog"
