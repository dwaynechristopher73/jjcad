"""pytest-qt smoke test for each UI region (Phase 1 roadmap test).

Chunk 1 covers the six shell regions: application bar, workspace selector,
toolbar tabs with panels, browser tree, timeline strip and command dialogs.
The canvas, navigation bar and ViewCube (chunk 2) are covered here for
presence and in ``test_viewer.py`` for behaviour.
"""

from __future__ import annotations

import types

from PySide6.QtCore import QRect, Qt
from PySide6.QtWidgets import QDockWidget, QLabel, QWidget

from jjcad import __version__
from jjcad.api import Plugin
from jjcad.core.commands import AddFeature
from jjcad.plugins.solid.features import BoxFeature, FilletFeature
from jjcad.ui.app import apply_theme
from jjcad.ui.main_window import MainWindow
from tests.ui.conftest import discard_changes, simulated_screen

SHELL_REGIONS = {"app_bar", "workspace_selector", "toolbar", "browser", "timeline", "command_dialogs"}
VIEWER_REGIONS = {"canvas", "navbar"}
DOCKED = {"browser", "timeline", "command_dialogs"}


def _add_box(session, name="Box1"):
    session.push(AddFeature(session.document, BoxFeature(name, {"length": 40, "width": 20, "height": 10})))


# -- the host ---------------------------------------------------------------


def test_window_builds_every_registered_region(window, session):
    assert SHELL_REGIONS | VIEWER_REGIONS <= set(window.regions)
    for region_id in SHELL_REGIONS | VIEWER_REGIONS:
        widget = window.region(region_id)
        assert widget.isVisible(), region_id
        assert widget.objectName() == region_id
    assert window.windowTitle() == f"Untitled - JJ CAD {__version__}"


def test_docked_regions_are_dockable(window, qtbot):
    """Side docks move, float and close (an x on the title bar, the View
    menu brings them back); the timeline is locked (Fusion keeps it fixed at
    the bottom); every dock has the theme's own title bar."""
    for region_id in DOCKED:
        dock = window.docks[region_id]
        assert isinstance(dock, QDockWidget)
        title = dock.titleBarWidget()
        assert title is not None and title.objectName() == "dock_title" and title.label.text() == dock.windowTitle()
        closable = bool(dock.features() & QDockWidget.DockWidgetFeature.DockWidgetClosable)
        assert closable == (region_id != "timeline"), region_id
        assert (title.close_button is not None) == closable, region_id
    for region_id in ("browser", "command_dialogs"):
        dock = window.docks[region_id]
        features = dock.features()
        assert features & QDockWidget.DockWidgetFeature.DockWidgetMovable
        assert features & QDockWidget.DockWidgetFeature.DockWidgetFloatable
        dock.setFloating(True)
        qtbot.waitUntil(lambda: dock.isFloating())
        dock.setFloating(False)
        qtbot.waitUntil(lambda: not dock.isFloating())
        assert window.dockWidgetArea(dock) != Qt.DockWidgetArea.NoDockWidgetArea
    timeline = window.docks["timeline"]
    assert timeline.features() == QDockWidget.DockWidgetFeature.NoDockWidgetFeatures
    assert window.dockWidgetArea(window.docks["browser"]) == Qt.DockWidgetArea.LeftDockWidgetArea
    assert window.dockWidgetArea(window.docks["timeline"]) == Qt.DockWidgetArea.BottomDockWidgetArea
    assert window.dockWidgetArea(window.docks["command_dialogs"]) == Qt.DockWidgetArea.RightDockWidgetArea


def test_timeline_can_only_dock_at_the_bottom(window):
    """Dragging the timeline under the browser broke the layout in the chunk 2
    hands-on check; side docks may swap sides, the timeline stays a bottom strip."""
    timeline = window.docks["timeline"]
    assert timeline.isAreaAllowed(Qt.DockWidgetArea.BottomDockWidgetArea)
    for area in (Qt.DockWidgetArea.LeftDockWidgetArea, Qt.DockWidgetArea.RightDockWidgetArea, Qt.DockWidgetArea.TopDockWidgetArea):
        assert not timeline.isAreaAllowed(area), area
    for region_id in ("browser", "command_dialogs"):
        dock = window.docks[region_id]
        assert dock.isAreaAllowed(Qt.DockWidgetArea.LeftDockWidgetArea)
        assert dock.isAreaAllowed(Qt.DockWidgetArea.RightDockWidgetArea)
        assert not dock.isAreaAllowed(Qt.DockWidgetArea.BottomDockWidgetArea)


def test_canvas_fills_the_center_slot(window, session):
    assert window.canvas_host().findChild(QLabel, "canvas_placeholder") is None
    canvas = window.region("canvas")
    assert canvas.parent() is window.canvas_host() and session.view is canvas
    assert canvas.width() >= window.canvas_host().width() - 2
    # overlays are children of the canvas host, sized and anchored by it
    navbar = window.region("navbar")
    assert navbar.parent() is window.canvas_host()
    assert navbar.size() == navbar.sizeHint()
    assert navbar.geometry().bottom() <= window.canvas_host().height()
    assert abs(navbar.geometry().center().x() - window.canvas_host().width() // 2) <= 1
    # ViewCube is a view decoration (API 1.2), not a widget
    assert [d.id for d in session.registry.view_decorations()] == ["viewcube"]


def test_dark_theme_applied(window, qapp):
    assert "#2b2b2b" in qapp.styleSheet()
    assert window.palette().window().color().lightness() < 80


# -- app bar ----------------------------------------------------------------


def test_app_bar_buttons_and_undo_state(window, session, qtbot):
    bar = window.region("app_bar")
    for command_id in ("file.new", "file.open", "file.save", "edit.undo", "edit.redo"):
        assert bar.panels.button(command_id) is not None, command_id
    assert not bar.panels.button("edit.undo").isEnabled()
    _add_box(session)
    assert bar.panels.button("edit.undo").isEnabled() and not bar.panels.button("edit.redo").isEnabled()
    assert bar.title.text() == "Untitled*"
    qtbot.mouseClick(bar.panels.button("edit.undo"), Qt.MouseButton.LeftButton)
    assert session.document.features == [] and bar.panels.button("edit.redo").isEnabled()
    qtbot.mouseClick(bar.panels.button("edit.redo"), Qt.MouseButton.LeftButton)
    assert len(session.document.features) == 1


def test_app_bar_save_and_new(window, session, qtbot, tmp_path):
    _add_box(session)
    session.run("file.save", str(tmp_path / "a.jjcad"))
    assert (tmp_path / "a.jjcad").exists()
    assert window.region("app_bar").title.text() == "a.jjcad"
    assert window.windowTitle().startswith("a.jjcad - ")
    qtbot.mouseClick(window.region("app_bar").panels.button("file.new"), Qt.MouseButton.LeftButton)
    assert session.document.features == [] and window.region("app_bar").title.text() == "Untitled"
    session.run("file.open", str(tmp_path / "a.jjcad"))
    assert [f.name for f in session.document.features] == ["Box1"]


# -- workspace selector -----------------------------------------------------


def test_workspace_selector_lists_workspaces_and_greys_out_future_ones(window, session):
    selector = window.region("workspace_selector")
    assert list(selector.actions) == ["design", "leather", "manufacture", "drawing", "simulate"]
    assert selector.actions["design"].isEnabled() and selector.actions["design"].isChecked()
    for wid in ("leather", "manufacture", "drawing", "simulate"):
        assert not selector.actions[wid].isEnabled(), wid
    assert selector.button.text() == "DESIGN" and session.workspace == "design"


# -- toolbar ----------------------------------------------------------------


def test_toolbar_shows_design_tabs(window):
    toolbar = window.region("toolbar")
    assert toolbar.tab_ids == ["solid", "surface", "mesh", "sheet_metal", "utilities"]
    assert [toolbar.tabs.tabText(i) for i in range(toolbar.tabs.count())] == [
        "Solid", "Surface", "Mesh", "Sheet Metal", "Utilities"
    ]
    assert toolbar.current_tab() == "solid"
    toolbar.select_tab("mesh")
    assert toolbar.current_tab() == "mesh" and toolbar.stack.currentIndex() == 2


def _sample_plugin():
    module = types.ModuleType("sample_ui_plugin")
    calls = []

    class SampleRegion(QWidget):
        pass

    class SamplePlugin(Plugin):
        name = "sample_ui"

        def activate(self, ctx):
            ctx.register_command("sample.hello", "Hello", lambda session: calls.append(session), "Test", icon="bolt", kind="ui", permission="read")
            ctx.register_panel("sample.panel", "Sample", tab="solid", order=99)
            ctx.add_to_panel("sample.panel", "sample.hello")
            ctx.register_region("sample.dock", "right_dock", lambda s, p: SampleRegion(p), "Sample dock")
            ctx.register_command("sample.dialog", "With dialog", lambda session: calls.append("ran"), "Test", kind="ui", permission="read")
            ctx.register_command_dialog("sample.dialog", lambda s, p: QLabel("dialog body", p))

    module.PLUGIN = SamplePlugin()
    module.calls = calls
    return module


def test_plugin_panel_item_becomes_toolbar_button_and_runs_with_session(window, session, manager, qtbot):
    module = _sample_plugin()
    manager.load_module(module)
    qtbot.waitUntil(lambda: "sample.dock" in window.regions)  # host rebuilt on registry change
    toolbar = window.region("toolbar")
    row = toolbar.panel_row("solid")
    assert [p.panel_id for p in row.panels] == ["sample.panel"]
    button = row.button("sample.hello")
    assert button is not None and button.text() == "Hello"
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    assert module.calls == [session]

    manager.unload("sample_ui")
    qtbot.waitUntil(lambda: "sample.dock" not in window.regions)
    assert window.region("toolbar").panel_row("solid").panels == []
    assert "sample.dock" not in window.docks


# -- browser ----------------------------------------------------------------


def test_browser_lists_bodies_and_syncs_selection(window, session):
    browser = window.region("browser")
    assert browser.body_items() == []
    _add_box(session)
    items = browser.body_items()
    assert [i.text(0) for i in items] == ["Body1"]
    items[0].setSelected(True)
    assert session.selection == ["Body1"]
    session.set_selection([])
    assert not items[0].isSelected()
    assert browser.tree.topLevelItem(0).text(0) == "Untitled*"


# -- timeline ---------------------------------------------------------------


def test_timeline_shows_features_in_order(window, session):
    timeline = window.region("timeline")
    assert [m.text() for m in timeline.markers] == ["Empty history"]
    _add_box(session)
    session.push(AddFeature(session.document, FilletFeature("Fillet1", {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": 2})))
    assert [m.objectName() for m in timeline.markers] == ["marker:Box1", "marker:Fillet1"]
    session.do_undo()
    assert [m.objectName() for m in timeline.markers] == ["marker:Box1"]
    assert all(not b.isEnabled() for b in timeline.transport.values())  # rollback is Phase 4


# -- command dialogs --------------------------------------------------------


def test_command_dialog_opens_and_closes(window, session, manager, qtbot):
    module = _sample_plugin()
    manager.load_module(module)
    qtbot.waitUntil(lambda: "sample.dock" in window.regions)
    dialogs = window.region("command_dialogs")
    assert dialogs.active_command is None
    session.invoke("sample.dialog")
    assert module.calls == []  # the dialog opened instead of running the callback
    assert dialogs.active_command == "sample.dialog"
    title = window.docks["command_dialogs"].titleBarWidget()
    assert title.label.text() == "With dialog" and not dialogs.header.isVisible()  # one title, the dock's (decision 62)
    assert isinstance(dialogs.active_widget, QLabel) and dialogs.active_widget.text() == "dialog body"
    qtbot.mouseClick(title.close_button, Qt.MouseButton.LeftButton)  # the dock title's close button is the dialog's Cancel
    assert dialogs.active_command is None and dialogs.stack.currentWidget() is dialogs.empty
    assert window.dock_visible("command_dialogs") and title.label.text() == "Command" and dialogs.header.isVisible()
    manager.unload("sample_ui")


# -- layout (Fusion 360 arrangement) ------------------------------------------


def _rect_in_window(window, widget):
    return widget.rect().translated(widget.mapTo(window, widget.rect().topLeft()))


def test_top_rows_span_full_width_above_the_docks(window, qtbot):
    qtbot.waitUntil(lambda: window.region("toolbar").isVisible())
    app_bar = _rect_in_window(window, window.region("app_bar"))
    toolbar = _rect_in_window(window, window.region("toolbar"))
    selector = _rect_in_window(window, window.region("workspace_selector"))
    width = window.width()
    # app bar is the first row, toolbar row the second; both span the window
    assert app_bar.top() < 8 and app_bar.width() > width - 24
    assert toolbar.top() >= app_bar.bottom()
    assert selector.left() < 16 and selector.top() >= app_bar.bottom()
    assert toolbar.right() > width - 24
    # side docks start below the toolbar row, never beside it
    for region_id in ("browser", "command_dialogs"):
        dock = _rect_in_window(window, window.docks[region_id])
        assert dock.top() >= toolbar.bottom(), region_id
    browser = _rect_in_window(window, window.docks["browser"])
    command = _rect_in_window(window, window.docks["command_dialogs"])
    assert browser.left() < 8 and command.right() > width - 8


def test_timeline_spans_bottom_below_side_docks(window, qtbot):
    qtbot.waitUntil(lambda: window.docks["timeline"].isVisible())
    timeline = _rect_in_window(window, window.docks["timeline"])
    browser = _rect_in_window(window, window.docks["browser"])
    command = _rect_in_window(window, window.docks["command_dialogs"])
    assert timeline.width() > window.width() - 8
    assert timeline.top() >= browser.bottom() - 1 and timeline.top() >= command.bottom() - 1
    assert timeline.bottom() <= window.statusBar().geometry().top() + 1


def test_timeline_has_visible_height_when_empty(window, session, qtbot):
    assert session.document.features == []
    qtbot.waitUntil(lambda: window.docks["timeline"].isVisible())
    region = window.region("timeline")
    assert region.height() >= 40
    assert window.docks["timeline"].height() >= region.height() + 16  # title bar plus strip


# -- screen fit ----------------------------------------------------------------

def laptop_1366() -> QRect:
    """1366 x 768 at 100 percent with a 40 px taskbar, clamped to the real display."""
    return simulated_screen(1366, 768 - 40)


def _shown(qtbot, qapp, session, available=None):
    apply_theme(qapp)
    window = MainWindow(session, available_geometry=available)
    qtbot.addWidget(window, before_close_func=discard_changes)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()  # lets the deferred frame-aware refit run
    return window


def test_window_fits_inside_simulated_1366x768_screen(qtbot, qapp, session):
    screen = laptop_1366()
    window = _shown(qtbot, qapp, session, screen)
    frame = window.frameGeometry()
    assert screen.contains(frame), f"frame {frame} outside {screen}"
    # uses most of the simulated screen rather than shrinking to a minimum
    assert frame.width() >= screen.width() - 64 and frame.height() >= screen.height() - 80


def test_window_fits_inside_real_available_screen(qtbot, qapp, session):
    window = _shown(qtbot, qapp, session)
    avail = window.screen().availableGeometry()
    frame = window.frameGeometry()
    assert avail.contains(frame), f"frame {frame} outside available {avail}"


def test_timeline_strip_and_status_bar_visible_at_1366x768(qtbot, qapp, session):
    window = _shown(qtbot, qapp, session, laptop_1366())
    strip = window.region("timeline")
    qtbot.waitUntil(lambda: strip.isVisible())
    visible = strip.visibleRegion().boundingRect()
    assert visible.height() >= 40, f"timeline strip visible height {visible.height()}"
    strip_rect = _rect_in_window(window, strip)
    status = window.statusBar().geometry()
    assert strip_rect.bottom() <= window.height() and status.bottom() <= window.height()
    assert status.top() >= strip_rect.bottom() - 1
    assert window.statusBar().isVisible() and status.height() >= 16
