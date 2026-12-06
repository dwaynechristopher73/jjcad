"""The two-stage tooltip card (Phase 2.5 item E17, decisions 239 and 302), with real input on the real window and judged
on the screen's own pixels: the first stage after its delay, the second after its own, each timed by the card's own
clock; gone on leave, click, key and focus change; never over the field being edited; a menu entry's card; Show
Tooltips off (through Preferences by real input), the second stage off, and each delay changed."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QGuiApplication, QHelpEvent, QHoverEvent, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QCheckBox, QDoubleSpinBox, QLabel, QLineEdit, QMenu, QPushButton, QToolButton, QToolTip, QWidget

from jjcad.ui.help_card import LEAVE_GRACE_MS, REPO
from jjcad.ui.theme import ACCENT
from tests.ui.conftest import move_mouse

ON_CI = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
SLACK_S = 1.5 if ON_CI else 0.5  # a stage may come late on a loaded runner, never early
EARLY_S = 0.02  # a timer fires no earlier than its interval, less the clock's own grain
COMMAND = "file.open"  # the app bar's Open: a command's button with room below it on every screen size
SETTLE_MS = 600  # docks animate after a dialog closes; a field paints after it shows


def control(window, command_id: str = COMMAND) -> QToolButton:
    button = window.findChild(QToolButton, f"cmd:{command_id}")
    assert button is not None and button.isVisible(), f"no visible button for {command_id}"
    return button


def screen_grab(rect: QRect) -> QImage:
    """The screen's own pixels in ``rect`` (global), whatever window draws them."""
    return QGuiApplication.primaryScreen().grabWindow(0, rect.x(), rect.y(), rect.width(), rect.height()).toImage()


def changed(before: QImage, after: QImage) -> float:
    """The share of pixels that differ by more than 24 in a channel."""
    width, height = min(before.width(), after.width()), min(before.height(), after.height())
    found = 0
    for y in range(0, height, 2):
        for x in range(0, width, 2):
            a, b = QColor(before.pixel(x, y)), QColor(after.pixel(x, y))
            found += max(abs(a.red() - b.red()), abs(a.green() - b.green()), abs(a.blue() - b.blue())) > 24
    return found / max(1, ((width + 1) // 2) * ((height + 1) // 2))


def count(image: QImage, test, rect: QRect | None = None) -> int:
    rect = rect or QRect(0, 0, image.width(), image.height())
    found = 0
    for y in range(max(0, rect.top()), min(image.height(), rect.bottom() + 1)):
        for x in range(max(0, rect.left()), min(image.width(), rect.right() + 1)):
            found += bool(test(QColor(image.pixel(x, y))))
    return found


def light(colour: QColor) -> bool:  # the card's text, TEXT on the dark panel
    return min(colour.red(), colour.green(), colour.blue()) >= 150


def accent(colour: QColor) -> bool:  # the Learn more link
    target = QColor(ACCENT)
    near = all(abs(a - b) <= 40 for a, b in ((colour.red(), target.red()), (colour.green(), target.green()), (colour.blue(), target.blue())))
    return near and colour.blue() > colour.red() + 60


def added(before: QImage, rect: QRect, test, origin: QPoint) -> int:
    """How many more pixels ``test`` takes in ``rect`` (global) on the screen now than in ``before`` (grabbed at ``origin``)."""
    return count(screen_grab(rect), test) - count(before, test, rect.translated(-origin))


def wait_stage(window, qtbot, stage: int, timeout_s: float) -> None:
    qtbot.waitUntil(lambda: window.help_cards.stage() >= stage, timeout=int(timeout_s * 1000))


def hover(window, qtbot, button: QToolButton) -> float:
    """The pointer moved onto ``button`` (synthetic input, the real pointer left alone): stage one's time, by the card's
    own clock from the pointer's arrival, which the test's own clock bounds (S150's note: a stage is never seen
    sooner by the test than the card says it came)."""
    sent = time.monotonic()
    move_mouse(button, button.rect().center())
    wait_stage(window, qtbot, 1, 0.5 + 1.0 + SLACK_S)
    seen = time.monotonic()
    times = window.help_cards.times
    assert sent <= times["hover"] <= times[1] <= seen, f"the card's own clock {times} is outside the test's, {sent:.3f} to {seen:.3f}"
    return times[1] - times["hover"]


def away(window, qtbot) -> None:
    """The pointer onto the canvas, off every control, and the card gone."""
    canvas = window.region("canvas")
    move_mouse(canvas, QPoint(canvas.width() * 3 // 4, canvas.height() * 3 // 4))
    qtbot.waitUntil(lambda: window.help_cards.stage() == 0, timeout=2000)
    window.help_cards.hide()  # a hover Qt sent as the window opened under the last synthetic place is not this test's
    qtbot.wait(SETTLE_MS)


@pytest.mark.timing
def test_the_card_shows_its_two_stages_on_time_on_the_screen_and_goes_on_leave_click_key_and_focus_change(window, qtbot):
    cards, button = window.help_cards, control(window)
    away(window, qtbot)
    region = QRect(button.mapToGlobal(QPoint(0, button.height())), button.size()).adjusted(0, 0, 320, 400)
    before = screen_grab(region)
    first = hover(window, qtbot, button)
    assert 0.5 - EARLY_S <= first <= 0.5 + SLACK_S, f"stage one after {first:.3f} s, not about 0.5 s"
    qtbot.wait(100)
    card = cards.card
    shown = card.frameGeometry()
    print(f"\nhelp card: stage one after {first:.3f} s at {shown.getRect()}")
    assert added(before, shown, light, region.topLeft()) >= 60, "stage one's words are not drawn on the screen"
    assert card.title.text() == "Open" and card.key.text() == "Ctrl+O" and card.one_liner.text().startswith("Opens a design"), card.one_liner.text()
    wait_stage(window, qtbot, 2, 1.5 + SLACK_S)
    second = cards.times[2] - cards.times[1]
    assert 1.5 - EARLY_S <= second <= 1.5 + SLACK_S, f"stage two after {second:.3f} s, not about 1.5 s"
    qtbot.wait(100)
    grown = card.frameGeometry()
    lower = QRect(grown.left(), grown.top() + shown.height(), grown.width(), grown.height() - shown.height())
    print(f"help card: stage two {second:.3f} s after stage one, {shown.height()} px high then {grown.height()} px")
    assert grown.height() > shown.height() + 30 and added(before, lower, light, region.topLeft()) >= 80, "stage two shows no words on when to use it"
    link = QRect(card.link.mapToGlobal(QPoint(0, 0)), card.link.size())  # its own place: ClearType fringes words in blue
    assert added(before, link, accent, region.topLeft()) >= 15, "stage two shows no Learn more link"
    canvas = window.region("canvas")
    move_mouse(canvas, QPoint(canvas.width() * 3 // 4, canvas.height() * 3 // 4))  # leave
    qtbot.wait(SETTLE_MS)
    assert changed(before, screen_grab(region)) < 0.02, "the card is still on the screen after the pointer left"
    assert cards.stage() == 0
    for name, end in (
        (
            "a click",
            lambda: QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(canvas.width() - 20, canvas.height() // 2)),
        ),
        ("a key", lambda: QTest.keyClick(window, Qt.Key.Key_Shift)),
        # a key the window binds reaches the watcher as ShortcutOverride, never KeyPress (S150's major 2)
        ("Esc, a key the window binds", lambda: QTest.keyClick(window, Qt.Key.Key_Escape)),
        ("F6, Fit's key", lambda: QTest.keyClick(window, Qt.Key.Key_F6)),
        ("a focus change", lambda: window.region("browser").setFocus(Qt.FocusReason.OtherFocusReason)),
    ):
        hover(window, qtbot, button)
        end()
        qtbot.wait(300)
        assert added(before, shown, light, region.topLeft()) < 10, f"the card is still on the screen after {name}"
        assert cards.stage() == 0, name
        away(window, qtbot)


@pytest.mark.timing
def test_a_pointer_that_leaves_the_control_and_keeps_moving_gets_no_card_and_a_shown_card_goes(window, qtbot):
    """S150's blocker: a move off the control restarted the leave timer and left the stages pending, so a pointer that
    kept moving across the canvas got stage one at 0.5 s and stage two at 2.0 s away from the control."""
    cards, button = window.help_cards, control(window)
    canvas = window.region("canvas")
    away(window, qtbot)
    region = QRect(button.mapToGlobal(QPoint(0, button.height())), button.size()).adjusted(0, 0, 320, 400)
    before = screen_grab(region)

    def sweep(steps: int = 60) -> list[tuple[float, int]]:
        """``steps`` moves 40 ms apart across the canvas, the stage read after each, by the test's own clock."""
        seen = []
        for step in range(steps):
            move_mouse(canvas, QPoint(canvas.width() // 4 + step * canvas.width() // (2 * steps), canvas.height() // 2 + step % 7))
            qtbot.wait(40)
            seen.append((time.monotonic(), cards.stage()))
        return seen

    move_mouse(button, button.rect().center())  # onto Open, then off it at once (no event loop between) and moving on for 2.4 s
    seen = sweep()
    on_screen = changed(before, screen_grab(region))  # the pointer still moving: no pause has let a card go
    print(f"\nhelp card: off the control at once, moving on: stages seen {sorted({stage for _, stage in seen})}, {on_screen:.3f} of the region changed")
    assert {stage for _, stage in seen} == {0}, "a card showed while the pointer moved on away from its control"
    assert on_screen < 0.02, "a card is drawn below the control though the pointer left it before its first stage"
    back = time.monotonic()
    move_mouse(button, button.rect().center())  # back onto Open to rest: the rest given up, a new one starts
    wait_stage(window, qtbot, 1, 0.5 + 1.0 + SLACK_S)
    again = cards.times[1] - back
    print(f"help card: back on the control, stage one {again:.3f} s after the return")
    assert cards.times["hover"] >= back and 0.5 - EARLY_S <= again <= 0.5 + SLACK_S, f"stage one {again:.3f} s after the return, not about 0.5 s"
    qtbot.wait(100)
    assert added(before, cards.card.frameGeometry(), light, region.topLeft()) >= 60, "no card is drawn after the pointer came back to rest on the control"
    away(window, qtbot)
    before = screen_grab(region)
    hover(window, qtbot, button)  # stage one showing, then off and moving on: gone after the grace, stage two never
    qtbot.wait(100)
    shown = cards.card.frameGeometry()
    start = time.monotonic()
    seen = sweep()
    left = added(before, shown, light, region.topLeft())
    gone = next((at - start for at, stage in seen if stage == 0), None)
    print(f"help card: shown, then off and moving on: gone after {gone} s, stages seen {sorted({stage for _, stage in seen})}")
    assert gone is not None and gone <= LEAVE_GRACE_MS / 1000 + 0.04 + SLACK_S, f"the card stayed {gone} s while the pointer moved on away from it"
    assert 2 not in {stage for _, stage in seen}, "stage two showed after the pointer left the control"
    assert left < 10, "the card is still drawn on the screen while the pointer moves on away from it"


@pytest.mark.timing
def test_a_pointer_that_reaches_the_card_within_the_grace_keeps_it_and_gets_its_second_stage(window, qtbot):
    """S151's first return path (round 2 of E17's review): from stage one off the control and onto the card within the
    grace, the card stays and its second stage comes after its delay from the card, Learn more on it."""
    cards, button = window.help_cards, control(window)
    canvas = window.region("canvas")
    away(window, qtbot)
    region = QRect(button.mapToGlobal(QPoint(0, button.height())), button.size()).adjusted(0, 0, 320, 400)
    before = screen_grab(region)
    hover(window, qtbot, button)
    shown = cards.card.frameGeometry()
    move_mouse(canvas, QPoint(canvas.width() * 3 // 4, canvas.height() * 3 // 4))  # off the control
    reached = time.monotonic()
    move_mouse(cards.card, QPoint(cards.card.width() // 2, 12))  # onto the card's body within the grace
    qtbot.wait(LEAVE_GRACE_MS + 400)
    kept = added(before, shown, light, region.topLeft())
    print(f"\nhelp card: off the control and onto the card, {kept} light pixels drawn {LEAVE_GRACE_MS + 400} ms later, stage {cards.stage()}")
    assert kept >= 60 and cards.stage() >= 1, "the card went though the pointer reached it within the grace"
    wait_stage(window, qtbot, 2, 1.5 + SLACK_S)
    second = cards.times[2] - reached
    print(f"help card: stage two {second:.3f} s after the pointer reached the card")
    assert 1.5 - EARLY_S <= second <= 1.5 + SLACK_S, f"stage two {second:.3f} s after the pointer reached the card, not about 1.5 s"
    qtbot.wait(100)
    link = QRect(cards.card.link.mapToGlobal(QPoint(0, 0)), cards.card.link.size())
    assert added(before, link, accent, region.topLeft()) >= 15, "stage two shows no Learn more link on the card the pointer reached"


@pytest.mark.timing
def test_a_pointer_that_comes_back_to_the_control_within_the_grace_keeps_the_card(window, qtbot):
    """S151's second return path (round 2 of E17's review): off the control and back onto it within the grace."""
    cards, button = window.help_cards, control(window)
    canvas = window.region("canvas")
    away(window, qtbot)
    region = QRect(button.mapToGlobal(QPoint(0, button.height())), button.size()).adjusted(0, 0, 320, 400)
    before = screen_grab(region)
    hover(window, qtbot, button)
    shown = cards.card.frameGeometry()
    move_mouse(canvas, QPoint(canvas.width() * 3 // 4, canvas.height() * 3 // 4))  # off the control
    move_mouse(button, button.rect().center())  # and back onto it within the grace
    qtbot.wait(LEAVE_GRACE_MS + 400)
    back = added(before, shown, light, region.topLeft())
    print(f"help card: off the control and back, {back} light pixels drawn {LEAVE_GRACE_MS + 400} ms later, stage {cards.stage()}")
    assert back >= 60 and cards.stage() >= 1, "the card went though the pointer came back to its control within the grace"


@pytest.mark.timing
def test_the_card_never_covers_the_field_being_edited(window, qtbot):
    button = control(window)
    away(window, qtbot)
    field = QLineEdit(window)  # a field being edited right where the card would go
    field.move(window.mapFromGlobal(button.mapToGlobal(QPoint(0, button.height() + 12))))
    field.resize(220, 26)
    field.setText("40 mm")
    field.show()
    field.setFocus(Qt.FocusReason.MouseFocusReason)
    qtbot.waitUntil(lambda: QApplication.focusWidget() is field, timeout=2000)
    qtbot.wait(SETTLE_MS)
    place = QRect(field.mapToGlobal(QPoint(0, 0)), field.size())
    before = screen_grab(place)
    hover(window, qtbot, button)
    qtbot.wait(100)
    card = window.help_cards.card.frameGeometry()
    print(f"\nhelp card: beside the field being edited at {card.getRect()}, the field at {place.getRect()}")
    assert changed(before, screen_grab(place)) < 0.02, "the field being edited is covered on the screen"
    assert not card.intersects(place), f"the card {card.getRect()} covers the field {place.getRect()}"
    field.deleteLater()


def test_a_menu_entry_shows_its_card_beside_the_menu(window, qtbot):
    cards = window.help_cards
    away(window, qtbot)
    button = control(window, "file.save")
    menu = button.findChild(QMenu, "menu:file.save")
    action = next(action for action in menu.actions() if action.objectName() == "action:file.save_as")
    menu.popup(button.mapToGlobal(QPoint(0, button.height())))  # the menu the Save button's arrow opens
    qtbot.waitUntil(menu.isVisible, timeout=2000)
    qtbot.wait(200)
    region = QRect(menu.mapToGlobal(QPoint(menu.width(), 0)), menu.size()).adjusted(0, 0, 320, 200)
    before = screen_grab(region)
    move_mouse(menu, menu.actionGeometry(action).center())
    wait_stage(window, qtbot, 1, 0.5 + 1.0 + SLACK_S)
    qtbot.wait(100)
    card = cards.card.frameGeometry()
    print(f"\nhelp card: a menu entry's stage one after {cards.times[1] - cards.times['hover']:.3f} s at {card.getRect()}")
    assert cards.card.title.text() == "Save As" and card.left() > menu.frameGeometry().right(), (cards.card.title.text(), card.getRect())
    assert added(before, card, light, region.topLeft()) >= 60, "the menu entry's card is not drawn on the screen"
    menu.hide()
    qtbot.waitUntil(lambda: cards.stage() == 0, timeout=1000)


def qt_tooltip_shown(window, qtbot) -> bool:
    """Whether Qt's own tooltip shows for a plain widget that has one, asked for as Qt asks after a rest."""
    label = window.findChild(QLabel, "help_card_test_label") or QLabel("Plain", window)
    label.setObjectName("help_card_test_label")
    label.setToolTip("A plain widget's own tooltip")
    label.move(40, window.height() // 2)
    label.show()
    QToolTip.hideText()
    qtbot.waitUntil(lambda: not QToolTip.isVisible(), timeout=1000)
    QApplication.sendEvent(label, QHelpEvent(QEvent.Type.ToolTip, QPoint(4, 4), label.mapToGlobal(QPoint(4, 4))))
    qtbot.wait(200)
    shown = QToolTip.isVisible()
    QToolTip.hideText()
    return shown


def test_with_show_tooltips_off_no_card_and_no_tooltip_shows(window, qtbot):
    assert qt_tooltip_shown(window, qtbot), "Qt's own tooltip does not show with Show Tooltips on: the check below cannot fail"
    window.session.invoke("app.preferences")
    switch = window.findChild(QCheckBox, "preferences_show_tooltips")
    qtbot.waitUntil(lambda: switch is not None and switch.isVisible(), timeout=3000)
    QTest.mouseClick(switch, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, switch.height() // 2))
    assert not switch.isChecked()
    QTest.mouseClick(window.findChild(QPushButton, "preferences_ok"), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.session.preferences.get("show_tooltips") is False, timeout=2000)
    button = control(window)
    away(window, qtbot)
    region = QRect(button.mapToGlobal(QPoint(0, button.height())), button.size()).adjusted(0, 0, 320, 300)
    before = screen_grab(region)
    move_mouse(button, button.rect().center())
    qtbot.wait(int((0.5 + 1.5 + 0.6) * 1000))
    assert added(before, region, light, region.topLeft()) < 10, "words are drawn below the control with Show Tooltips off"
    assert window.help_cards.stage() == 0 and not qt_tooltip_shown(window, qtbot), "a card or a tooltip shows with Show Tooltips off"


@pytest.mark.timing
def test_with_the_second_stage_off_the_first_shows_and_the_second_never(window, qtbot):
    window.session.preferences.set("show_second_level_tooltips", False)
    cards, button = window.help_cards, control(window)
    away(window, qtbot)
    region = QRect(button.mapToGlobal(QPoint(0, button.height())), button.size()).adjusted(0, 0, 320, 400)
    before = screen_grab(region)
    hover(window, qtbot, button)
    qtbot.wait(100)
    shown = cards.card.frameGeometry()
    under = QRect(shown.left(), shown.bottom() + 1, shown.width(), 150)
    qtbot.wait(int((1.5 + 0.6) * 1000))
    assert cards.stage() == 1 and cards.card.frameGeometry() == shown, f"the second stage showed with its switch off (stage {cards.stage()})"
    assert added(before, shown, light, region.topLeft()) >= 60 and added(before, under, light, region.topLeft()) < 10, (
        "the card grew on the screen with its second stage off"
    )


@pytest.mark.timing
def test_the_first_delay_moves_the_first_stage(window, qtbot):
    window.session.preferences.set("tooltip_delay_s", 1.2)
    away(window, qtbot)
    button = control(window)
    region = QRect(button.mapToGlobal(QPoint(0, button.height())), button.size()).adjusted(0, 0, 320, 300)
    before = screen_grab(region)
    first = hover(window, qtbot, button)
    print(f"\nhelp card: stage one after {first:.3f} s with a 1.2 s delay")
    assert 1.2 - EARLY_S <= first <= 1.2 + SLACK_S, f"stage one after {first:.3f} s, not about 1.2 s"
    qtbot.wait(100)
    assert added(before, window.help_cards.card.frameGeometry(), light, region.topLeft()) >= 60, "stage one is not drawn on the screen"


@pytest.mark.timing
def test_the_second_delay_moves_the_second_stage(window, qtbot):
    window.session.preferences.set("second_level_tooltip_delay_s", 0.4)
    cards = window.help_cards
    away(window, qtbot)
    hover(window, qtbot, control(window))
    wait_stage(window, qtbot, 2, 0.4 + 1.0 + SLACK_S)
    second = cards.times[2] - cards.times[1]
    print(f"\nhelp card: stage two {second:.3f} s after stage one with a 0.4 s delay")
    assert 0.4 - EARLY_S <= second <= 0.4 + SLACK_S, f"stage two after {second:.3f} s, not about 0.4 s"


@pytest.mark.timing
def test_the_one_liner_is_on_the_status_bar_at_stage_one_never_over_the_app_s_message_and_in_the_accessible_description(window, qtbot):
    button = control(window)
    one_liner = window.session.registry.command(COMMAND).help_record()["one_liner"]
    assert button.accessibleDescription() == one_liner, f"the control's accessible description is {button.accessibleDescription()!r}"
    bar, canvas = window.statusBar(), window.region("canvas")
    away(window, qtbot)
    bar.clearMessage()
    qtbot.wait(100)
    area = QRect(bar.mapToGlobal(QPoint(0, 0)), QSize(bar.message_room(), bar.height()))
    before = screen_grab(area)
    hover(window, qtbot, button)
    qtbot.wait(100)
    hint = added(before, area, light, area.topLeft())
    print(f"\nhelp card: the status bar's hint at stage one, {hint} light pixels added in {area.getRect()}")
    assert hint >= 40, "the one-liner is not drawn on the status bar at stage one"
    assert bar.currentMessage() == one_liner, bar.currentMessage()
    move_mouse(canvas, QPoint(canvas.width() * 3 // 4, canvas.height() * 3 // 4))  # leave
    qtbot.wait(SETTLE_MS)
    assert changed(before, screen_grab(area)) < 0.01, "the one-liner stays on the status bar after the pointer left"
    away(window, qtbot)
    bar.showMessage("Pick a face or a sketch plane")  # a message of the app's own
    qtbot.wait(100)
    before = screen_grab(area)
    hover(window, qtbot, button)
    qtbot.wait(100)
    assert changed(before, screen_grab(area)) < 0.01, "the one-liner replaced the app's own message on the status bar"
    assert bar.currentMessage() == "Pick a face or a sketch plane", bar.currentMessage()
    bar.clearMessage()


@pytest.mark.timing
def test_learn_more_clicked_on_the_card_opens_the_command_s_entry_on_the_help_page(window, qtbot):
    cards, button = window.help_cards, control(window)
    opened: list = []
    cards.card.opener = opened.append  # no page opens in a test
    away(window, qtbot)
    region = QRect(button.mapToGlobal(QPoint(0, button.height())), button.size()).adjusted(0, 0, 320, 400)
    before = screen_grab(region)
    hover(window, qtbot, button)
    wait_stage(window, qtbot, 2, 1.5 + SLACK_S)
    qtbot.wait(100)
    link = cards.card.link
    shown = cards.card.frameGeometry()
    move_mouse(link, QPoint(20, link.height() // 2))  # from the control onto the card's Learn more
    qtbot.wait(LEAVE_GRACE_MS + 400)
    kept = added(before, shown, light, region.topLeft())
    print(f"\nhelp card: the pointer on the card {LEAVE_GRACE_MS + 400} ms, {kept} light pixels drawn, stage {cards.stage()}")
    assert kept >= 80 and cards.stage() == 2, "the card went as the pointer moved from the control onto it"
    QTest.mouseClick(link, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(20, link.height() // 2))
    qtbot.waitUntil(lambda: bool(opened), timeout=2000)
    url = opened[0]
    print(f"help card: Learn more opened {url.toString()}")
    assert url.isLocalFile() and Path(url.toLocalFile()) == REPO / "docs" / "kb" / "11-command-help.md" and url.fragment() == "cmd-file-open", url.toString()
    assert Path(url.toLocalFile()).is_file()
    qtbot.wait(300)
    assert added(before, shown, light, region.topLeft()) < 10, "the card stays on the screen after Learn more was clicked"
    assert cards.stage() == 0 and cards.target is None, "the watcher still holds the card's control after Learn more"


def test_preferences_general_section_by_real_input_sets_the_four_and_greys_the_second_delay(window, qtbot):
    window.session.invoke("app.preferences")  # the profile button opens its menu by QMenu.exec, which a test's click would block in
    box = window.findChild(QDoubleSpinBox, "preferences_tooltip_delay")
    qtbot.waitUntil(lambda: box is not None and box.isVisible(), timeout=3000)
    second = window.findChild(QCheckBox, "preferences_show_second_level_tooltips")
    row = window.findChild(QWidget, "preferences_second_level_tooltip_delay_row")
    qtbot.wait(SETTLE_MS)
    field = box.lineEdit()
    QTest.mouseClick(field, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(field.width() - 4, field.height() // 2))
    QTest.keyClick(field, Qt.Key.Key_End)
    for _ in range(6):
        QTest.keyClick(field, Qt.Key.Key_Backspace)
    QTest.keyClicks(field, "1.2")
    place = QRect(row.mapToGlobal(QPoint(0, 0)), row.size())
    lit = count(screen_grab(place), light)
    assert lit >= 20, "the second delay's row shows no words while its switch is on"
    QTest.mouseClick(second, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, second.height() // 2))
    qtbot.waitUntil(lambda: count(screen_grab(place), light) * 3 < lit, timeout=1000)  # polled: the row repaints greyed
    print(f"\npreferences: the second delay's row {lit} light pixels, then {count(screen_grab(place), light)} with its switch cleared")
    QTest.mouseClick(window.findChild(QPushButton, "preferences_ok"), Qt.MouseButton.LeftButton)
    preferences = window.session.preferences
    qtbot.waitUntil(lambda: preferences.get("show_second_level_tooltips") is False, timeout=2000)
    values = {key: preferences.get(key) for key in ("show_tooltips", "tooltip_delay_s", "show_second_level_tooltips", "second_level_tooltip_delay_s")}
    assert values == {"show_tooltips": True, "tooltip_delay_s": 1.2, "show_second_level_tooltips": False, "second_level_tooltip_delay_s": 1.5}, values


def test_a_clicked_control_stays_quiet_while_the_pointer_is_on_it_whatever_its_parent_hears(window, qtbot):
    """S150's note: a hover move the control's parent hears, the pointer still on the control, ended its quiet."""
    cards = window.help_cards
    fit = control(window, "view.fit")  # the navigation bar's Fit: clicking it changes nothing on an empty design
    away(window, qtbot)
    move_mouse(fit, fit.rect().center())
    QTest.mouseClick(fit, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, fit.rect().center())
    parent = fit.parentWidget()
    inside = fit.mapTo(parent, fit.rect().center())
    QApplication.sendEvent(parent, QHoverEvent(QEvent.Type.HoverMove, inside, fit.mapToGlobal(fit.rect().center()), inside))
    move_mouse(fit, fit.rect().center() + QPoint(1, 0))
    qtbot.wait(int((0.5 + 0.6) * 1000))
    assert cards.stage() == 0, "a card showed on the control just clicked, the pointer never off it"
