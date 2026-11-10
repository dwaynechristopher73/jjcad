"""Chunk 6b item N22 (decisions 44 and 263; backlog P26): Fusion's toolbar panels. The Sketch tab's row carries Fusion's
default icons alone, under each panel's name with a down arrow; the name opens a drop-down listing every tool of the
panel, so no tool is lost, and the row fits a 1366 x 768 screen with no scroll bar. In a window too narrow for the row
the icons hide from the right end of the longest panel first, every panel keeping its name and arrow, and a hidden
icon's tool still runs from its drop-down (the Windows Actions runner's 1024 px screen is such a window: tests must not
assume a screen larger than the real display). Real clicks and keys; verdicts from the window's pixels."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor

from jjcad.ui import theme
from jjcad.ui.app import apply_theme
from jjcad.ui.main_window import MainWindow
from tests.ui.conftest import activate, discard_changes, require_scene, simulated_screen
from tests.ui.sketch.conftest import at, click, draw_lines, editor, is_background, key, settle, start_sketch_on_xy, toolbar_run

CREATE_ROW = ["sketch.line", "sketch.rectangle", "sketch.circle", "sketch.spline", "sketch.mirror", "sketch.dimension"]
MODIFY_ROW = ["sketch.fillet", "sketch.trim", "sketch.offset"]
SELECT_ROW = ["select.select"]
CONSTRAINTS_ROW = [
    f"sketch.constraint.{kind}"
    for kind in (
        "horizontal_vertical",
        "coincident",
        "tangent",
        "equal",
        "parallel",
        "perpendicular",
        "fix",
        "midpoint",
        "concentric",
        "collinear",
        "symmetric",
        "curvature",
    )
]
CREATE_MENU = [
    "Line",
    "Rectangle",
    "Circle",
    "Arc",
    "Polygon",
    "Ellipse",
    "Slot",
    "Fit Point Spline",
    "Point",
    "Text",
    "",
    "Mirror",
    "Circular Pattern",
    "Rectangular Pattern",
    "",
    "Sketch Dimension",
]
MODIFY_MENU = ["Fillet", "Trim", "Extend", "Break", "Scale", "Offset", "Move/Copy", "", "Change Parameters"]
CONSTRAINTS_MENU = [
    "Horizontal/Vertical",
    "Coincident",
    "Tangent",
    "Equal",
    "Parallel",
    "Perpendicular",
    "Fix/UnFix",
    "Midpoint",
    "Concentric",
    "Collinear",
    "Symmetry",
    "Curvature",
]
SCREEN_1366 = 1366 - 16  # the window's width on Dwayne's 1366 px screen: the screen less the window frame


def _rgb(c) -> tuple[int, int, int]:
    return (c.red(), c.green(), c.blue())


def is_accent(rgb) -> bool:
    r, g, b = rgb
    return r < 90 and b > 170 and b > r + 100


def shot_of(window):
    return window.screen().grabWindow(window.winId()).toImage(), window.devicePixelRatioF()


def drawn_in(window, widget, shot=None) -> int:
    """How many of ``widget``'s pixels in the window's grab (every second one) are not the toolbar's background: an
    icon's strokes, a name's letters."""
    image, ratio = shot or shot_of(window)
    origin = widget.mapTo(window, QPoint(0, 0))
    return sum(
        1
        for x in range(0, widget.width(), 2)
        for y in range(0, widget.height(), 2)
        if not is_background(_rgb(image.pixelColor(round((origin.x() + x) * ratio), round((origin.y() + y) * ratio))))
    )


def share_in(window, widget, predicate) -> float:
    """The share of ``widget``'s pixels in the window's grab that ``predicate`` takes."""
    image, ratio = shot_of(window)
    origin = widget.mapTo(window, QPoint(0, 0))
    samples = [(x, y) for x in range(0, widget.width(), 2) for y in range(0, widget.height(), 2)]
    return sum(1 for x, y in samples if predicate(_rgb(image.pixelColor(round((origin.x() + x) * ratio), round((origin.y() + y) * ratio))))) / len(samples)


def sketch_row(window):
    return window.region("toolbar").panel_row("sketch")


def shown(row) -> dict[str, int]:
    return {panel.panel_id: len(panel.shown_buttons()) for panel in row.panels}


def window_on(qtbot, qapp, session, screen):
    apply_theme(qapp)
    window = MainWindow(session, available_geometry=screen)
    qtbot.addWidget(window, before_close_func=discard_changes)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()
    activate(window, qtbot)
    canvas = require_scene(window)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    return window, canvas


def test_the_sketch_row_is_fusions_default_icons_under_named_panels_and_fits_a_1366_screen(window, canvas, session, qtbot):
    """Decision 263's row: Create's six icons, Modify's three, the twelve constraints in Fusion's order, the Insert
    panel its name alone, Finish Sketch in the accent colour; no scroll bar; and the whole row asks for no more than a
    1366 px screen's window has, so on such a screen every icon shows."""
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas)
    toolbar = window.region("toolbar")
    row = sketch_row(window)
    assert [p.panel_id for p in row.panels] == ["sketch.create", "sketch.modify", "sketch.constraints", "sketch.insert", "sketch.select"]
    assert [[b.command_id for b in p.buttons] for p in row.panels] == [CREATE_ROW, MODIFY_ROW, CONSTRAINTS_ROW, [], SELECT_ROW]
    beside = window.width() - row.scroll.viewport().width()  # what the window holds beside the panels: the workspace list, Finish Sketch
    needed = beside + row.sizeHint().width()
    assert needed <= SCREEN_1366, f"the Sketch row with every icon needs a {needed} px window; a 1366 px screen gives {SCREEN_1366}"
    if window.width() >= needed:  # Dwayne's screen: every icon shows; the runner's 1024 px one is the next test's
        assert shown(row) == {"sketch.create": 6, "sketch.modify": 3, "sketch.constraints": 12, "sketch.insert": 0, "sketch.select": 1}
    shot = shot_of(window)
    viewport = row.scroll.viewport()
    for panel in row.panels:
        for button in panel.shown_buttons():
            left = button.mapTo(viewport, QPoint(0, 0)).x()
            assert 0 <= left and left + button.width() <= viewport.width(), f"{button.command_id}'s icon lies whole inside the row"
            assert drawn_in(window, button, shot) > 15, f"{button.command_id}'s icon is drawn"
            assert button.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly
        name = panel.menu_button
        assert name.text() == panel.panel_id.split(".")[1].upper() and drawn_in(window, name, shot) > 25, f"the {name.text()} panel's name and arrow are drawn"
    bar = row.scroll.horizontalScrollBar()
    assert not bar.isVisible() and bar.maximum() == 0, "the row has no scroll bar"
    assert row.button("sketch.line").toolTip().startswith("Line (L)\n"), "an icon's tooltip starts with the command's name and key"
    finish = toolbar.finish_button
    centre = finish.mapTo(window, finish.rect().center())
    assert 0 <= centre.x() < window.width() and is_accent(_rgb(shot[0].pixelColor(round(centre.x() * shot[1]), round(centre.y() * shot[1])))), (
        "Finish Sketch is drawn in the accent colour"
    )


def test_a_panels_name_opens_the_drop_down_of_all_its_tools_and_a_tool_run_from_it_lights_no_icon(window, canvas, session, qtbot):
    """Each panel's drop-down lists every tool of the panel, in the order of Fusion's help (decision 263); Ellipse,
    which has no icon on the row, runs from Create's by real clicks, its entry drawn; no icon is lit for it (U34)."""
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas)
    row = sketch_row(window)
    menus = {panel.panel_id: [a.text() for a in panel.menu.actions()] for panel in row.panels}
    assert menus == {
        "sketch.create": CREATE_MENU,
        "sketch.modify": MODIFY_MENU,
        "sketch.constraints": CONSTRAINTS_MENU,
        "sketch.insert": ["Insert DXF", "Insert SVG"],
        "sketch.select": ["Select", "Window Selection"],
    }
    assert row.button("sketch.ellipse") is None
    assert toolbar_run(qtbot, window, "sketch.ellipse") >= 20, "the Ellipse entry's label is drawn in the drop-down"
    settle(qtbot, canvas)
    assert editor(session).tool_id == "ellipse"
    lit = {b.command_id: share_in(window, b, is_accent) for panel in row.panels for b in panel.shown_buttons()}
    assert max(lit.values()) < 0.1, f"no icon is lit for a tool run from a drop-down: {lit}"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_running_tools_icon_is_lit_and_esc_puts_it_out(window, canvas, session, qtbot):
    """Trim started by its key: its icon is drawn in the accent colour, where it stands (chunk 6b item N14: the row is
    not rebuilt for it); Esc ends Trim and the icon is plain again."""
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas)
    row = sketch_row(window)
    trim = row.button("sketch.trim")
    assert not trim.isHidden() and share_in(window, trim, is_accent) < 0.1, "Trim's icon starts in view and unlit"
    key(qtbot, window, Qt.Key.Key_T)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "trim" and sketch_row(window) is row and row.button("sketch.trim") is trim, "the row was not rebuilt"
    share = share_in(window, trim, is_accent)
    assert share > 0.3, f"Trim's icon is lit while it runs ({share:.2f} of it in the accent colour)"
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    share = share_in(window, trim, is_accent)
    assert editor(session).tool_id in ("", None) and share < 0.1, f"Esc ended Trim and its icon is plain ({share:.2f})"


def test_selects_icon_is_lit_while_no_tool_runs_and_select_ends_a_running_tool_keeping_the_selection(window, canvas, session, qtbot):
    """Decision 268, Fusion's SELECT panel: the row's last panel, one icon, lit in the accent colour while no tool runs
    (Autodesk's "Selection is always active"), its drop-down listing Select and Window Selection. A click on the icon
    with no tool running changes nothing: the icon stays lit and the selection stays. While Trim runs the icon is plain;
    a click on it ends Trim as Esc does and the icon lights again; Window Selection, picked in the drop-down, ends a
    running Line the same way (Confirm row U102). Real clicks and keys; the verdicts from the window's pixels."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-30, 10), (30, 10)], window=window)
    click(qtbot, canvas, at(canvas, session, 0, 10))
    settle(qtbot, canvas)
    picked = list(editor(session).selection)
    assert len(picked) == 1, f"the line is selected by a click on it: {picked}"
    row = sketch_row(window)
    panel = row.panels[-1]
    assert panel.panel_id == "sketch.select" and [b.command_id for b in panel.shown_buttons()] == SELECT_ROW and panel.menu_button.text() == "SELECT"
    assert [a.text() for a in panel.menu.actions()] == ["Select", "Window Selection"]
    select, trim = row.button("select.select"), row.button("sketch.trim")
    assert drawn_in(window, select) > 15, "Select's icon is drawn"

    def lit(button) -> float:
        settle(qtbot, canvas)
        return share_in(window, button, is_accent)

    assert lit(select) > 0.3, f"Select's icon is lit while no tool runs ({lit(select):.2f} of it in the accent colour)"
    qtbot.mouseClick(select, Qt.MouseButton.LeftButton)
    assert lit(select) > 0.3, f"a click on Select with no tool running leaves it lit ({lit(select):.2f})"
    assert list(editor(session).selection) == picked, "and leaves the selection as it was"
    key(qtbot, window, Qt.Key.Key_T)
    assert editor(session).tool_id == "trim" and lit(trim) > 0.3 and lit(select) < 0.1, f"while Trim runs its icon is lit and Select's is plain ({lit(select):.2f})"
    qtbot.mouseClick(select, Qt.MouseButton.LeftButton)
    assert editor(session).tool_id in ("", None), "a click on Select ends the running tool, as Esc does"
    assert lit(select) > 0.3 and lit(trim) < 0.1, f"and Select's icon is lit again, Trim's plain ({lit(select):.2f}, {lit(trim):.2f})"
    key(qtbot, window, Qt.Key.Key_L)
    assert editor(session).tool_id == "line" and lit(select) < 0.1
    assert toolbar_run(qtbot, window, "select.window") >= 20, "the Window Selection entry's label is drawn in the drop-down"
    assert editor(session).tool_id in ("", None) and lit(select) > 0.3, "Window Selection, picked in the drop-down, ends the running tool too"
    key(qtbot, window, Qt.Key.Key_F4)
    assert canvas.mode == "orbit", "F4 arms Orbit on the left button"
    qtbot.mouseClick(select, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert canvas.mode is None, "a click on Select disarms an armed navigation mode, as Esc does: the left button selects again"


def test_the_app_bar_is_as_tall_as_its_buttons_and_no_taller_in_a_window_its_row_scrolls_in(window, canvas, session, qtbot):
    """Decision 209 (S37, S38): the app bar's row asked for a scroll bar's height and kept it for good, 49 px for 39.
    The bar is as tall as its buttons need, in a wide window and in one so narrow that its row scrolls."""
    bar = window.region("app_bar")
    need = bar.panels.inner.sizeHint().height()
    assert bar.height() == need, f"the app bar is {bar.height()} px tall; its buttons need {need}"
    wide = window.width()
    window.resize(620, window.height())
    settle(qtbot, canvas, 3)
    assert bar.panels.scroll.horizontalScrollBar().maximum() > 0, "at 620 px the app bar's row is wider than its room and scrolls"
    assert bar.height() == need, f"in the narrow window the app bar is {bar.height()} px tall; its buttons need {need}"
    window.resize(wide, window.height())
    settle(qtbot, canvas, 3)
    assert bar.height() == need


def test_a_narrow_window_hides_icons_from_the_longest_panel_first_and_a_hidden_tool_runs_from_its_drop_down(qtbot, qapp, session):
    """On a 1024 px screen the row does not fit: the window stays on the screen, the row has no scroll bar, Constraints
    (the longest panel) loses icons from its right end and the other panels keep theirs; every panel keeps its name;
    Curvature, hidden, runs from the Constraints drop-down. Narrower still, Constraints comes down to Create's count
    before Create loses one, then they take turns; with the room back the icons return."""
    screen = simulated_screen(1024, 768 - 40)
    window, canvas = window_on(qtbot, qapp, session, screen)
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas)
    assert screen.contains(window.frameGeometry()), f"the window grew past the simulated screen: {window.frameGeometry()} outside {screen}"
    row = sketch_row(window)
    start = shown(row)
    assert start["sketch.create"] == 6 and start["sketch.modify"] == 3 and 6 <= start["sketch.constraints"] < 12, start
    constraints = row.panel("sketch.constraints")
    assert [b.command_id for b in constraints.shown_buttons()] == CONSTRAINTS_ROW[: start["sketch.constraints"]], "the icons hide from the panel's right end"
    bar = row.scroll.horizontalScrollBar()
    assert not bar.isVisible() and bar.maximum() == 0, "the row has no scroll bar"
    shot = shot_of(window)
    viewport = row.scroll.viewport()
    for panel in row.panels:
        assert drawn_in(window, panel.menu_button, shot) > 25, f"the {panel.menu_button.text()} panel keeps its name and arrow"
        right = panel.mapTo(viewport, QPoint(panel.width(), 0)).x()
        assert right <= viewport.width(), f"the {panel.menu_button.text()} panel lies whole inside the row"
        for button in panel.shown_buttons():
            assert drawn_in(window, button, shot) > 15, f"{button.command_id}'s icon is drawn"
    finish = window.region("toolbar").finish_button
    centre = finish.mapTo(window, finish.rect().center())
    assert 0 <= centre.x() < window.width() and is_accent(_rgb(shot[0].pixelColor(round(centre.x() * shot[1]), round(centre.y() * shot[1])))), (
        "Finish Sketch is on screen in the accent colour"
    )
    assert row.button("sketch.constraint.curvature").isHidden()
    assert toolbar_run(qtbot, window, "sketch.constraint.curvature") >= 20, "the Curvature entry's label is drawn in the drop-down"
    settle(qtbot, canvas)
    assert editor(session).tool_id == "constraint.curvature", "a hidden icon's tool runs from its panel's drop-down"
    key(qtbot, window, Qt.Key.Key_Escape)
    wide = window.width()
    seen = []
    for width in (900, 760, 660):  # 660: the five panels' names alone, with Finish Sketch, take about 630 px (the Select panel, decision 268)
        window.resize(width, window.height())
        settle(qtbot, canvas, 3)
        counts = shown(row)
        create, constraints_shown = counts["sketch.create"], counts["sketch.constraints"]
        assert (create == 6 and constraints_shown >= 6) or create - 1 <= constraints_shown <= create, f"at {width} px: {counts}"
        assert row.scroll.horizontalScrollBar().maximum() == 0 and all(p.menu_button.isVisible() for p in row.panels)
        seen.append(create + constraints_shown + counts["sketch.modify"])
    assert seen[0] > seen[1] > seen[2] and seen[0] < sum(start.values()), f"each narrower window shows fewer icons: {seen}"
    window.resize(wide, window.height())
    settle(qtbot, canvas, 3)
    assert shown(row) == start, "the icons return with the room"


@pytest.mark.parametrize("opened_by", ["a panel's name", "a split button"])
def test_a_button_whose_menu_picked_an_entry_is_not_left_drawn_hovered(window, canvas, session, qtbot, opened_by):
    """Chunk 6b item N14's whole run (S67): a button's drop-down, opened and an entry picked, left the button drawn in
    the hover grey with the pointer elsewhere, since the menu took the pointer and the button never had its leave
    event. Held for a panel's name (Create, Ellipse picked: item N22) and for a button with its own menu (the app bar's
    View menu, Frame rate picked). Real clicks; the verdict from the window's pixels."""
    from tests.ui.sketch.test_sketch_chunk4_shapes import pick_from_dropdown

    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas)
    panel = sketch_row(window).panel("sketch.create")
    button = panel.menu_button if opened_by == "a panel's name" else window.region("app_bar").button("view.layout_menu")
    hover = _rgb(QColor(theme.BG_HOVER))

    def hovered_share() -> float:
        return share_in(window, button, lambda rgb: max(abs(a - b) for a, b in zip(rgb, hover)) <= 6)

    assert hovered_share() < 0.1, "the button starts unhovered"
    menu = button.menu()

    def as_real_input_leaves_it() -> None:
        # Real input leaves the button under the mouse when its menu closes (the hands-on run's p2c4 views); QTest's
        # synthetic events do not, so the state is set here, at the menu's close, as real input leaves it.
        button.setAttribute(Qt.WidgetAttribute.WA_UnderMouse, True)
        button.update()

    menu.aboutToHide.connect(as_real_input_leaves_it)
    try:
        if opened_by == "a panel's name":
            toolbar_run(qtbot, window, "sketch.ellipse")
        else:
            pick_from_dropdown(qtbot, button, "view.fps")
    finally:
        menu.aboutToHide.disconnect(as_real_input_leaves_it)
    settle(qtbot, canvas)
    if opened_by == "a panel's name":
        assert editor(session).tool_id == "ellipse"
    share = hovered_share()
    assert share < 0.1, f"the button is not left drawn hovered once its menu closed ({share:.2f} of it in the hover grey)"
