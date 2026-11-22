"""A placeholder's row in the timeline (Phase 2.5 item E12): a design opened with a feature whose add-on is not loaded
shows that feature's marker, and the markers of the features built on it, as the warning glyph in amber, and says
why in the status bar; a feature that is built keeps its own glyph. Read from the grabbed pixels."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog

from jjcad.api.ui import theme

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "addon_v11.jjcad"


def amber(image) -> int:
    """How many pixels of a grab lie near the theme's amber for a feature that is not built."""
    want = tuple(int(theme.FEATURE_NOT_BUILT[i : i + 2], 16) for i in (1, 3, 5))
    count = 0
    for y in range(image.height()):
        for x in range(image.width()):
            colour = image.pixelColor(x, y)
            if abs(colour.red() - want[0]) < 40 and abs(colour.green() - want[1]) < 40 and abs(colour.blue() - want[2]) < 40:
                count += 1
    return count


def test_a_placeholder_and_what_is_built_on_it_show_the_amber_warning_in_the_timeline(window, session, qtbot, monkeypatch):
    assert not session.registry.has_command("spacers.add"), "the test add-on is not loaded"
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *_args, **_kwargs: (str(SAMPLE), "")))
    bar = window.statusBar()
    quiet = bar.grab().toImage()
    QTest.keyClick(window, Qt.Key.Key_O, Qt.KeyboardModifier.ControlModifier)  # File > Open's key; the dialog answers the sample
    qtbot.waitUntil(lambda: session.document.path == str(SAMPLE), timeout=5000)
    timeline = window.region("timeline")
    names = ("Box1", "Spacer1", "Fillet1", "Box2")
    qtbot.waitUntil(lambda: all((m := timeline.marker(name)) is not None and m.isVisible() for name in names), timeout=2000)
    markers = {name: timeline.marker(name) for name in names}
    qtbot.wait(50)
    counts = {name: amber(marker.grab().toImage()) for name, marker in markers.items()}
    assert counts["Spacer1"] > 20, f"the placeholder's marker draws the amber warning ({counts})"
    assert counts["Fillet1"] > 20, f"the fillet built on it draws it too ({counts})"
    assert counts["Box1"] == counts["Box2"] == 0, f"a built feature keeps its own glyph ({counts})"
    assert markers["Spacer1"].toolTip() == (
        "Spacer1 (Spacer): needs the add-on that provides the feature type Spacer, which is not loaded; kept as it was saved and not rebuilt"
    )
    assert markers["Fillet1"].toolTip() == "Fillet1 (Fillet): not rebuilt: it is built on Spacer1, which is not built"
    # The bar shortens a message that does not fit and keeps it whole as its tooltip (KB B15): on the runner's narrow
    # window the shown text ended "... and so is Fillet1…" (run 1035), so the whole text is read as the sketch tests'
    # full_status reads it, and the shown text must begin it.
    shown = bar.currentMessage()
    assert (bar.toolTip() or shown) == (
        "Spacer1 needs the add-on that provides the feature type Spacer, which is not loaded: it is kept as it was saved and not rebuilt, "
        "and so is Fillet1, which is built on it."
    )
    assert shown.startswith("Spacer1 needs the add-on"), shown
    qtbot.waitUntil(lambda: bar.grab().toImage() != quiet, timeout=1000)  # the words are on the screen


def test_a_feature_waiting_on_two_says_both_in_its_tooltip(session):
    """A note of E12's review: the tooltip said "built on Fillet1, Spacer1, which is not built"."""
    from jjcad.api import Document
    from jjcad.plugins.shell.timeline import not_built_words

    document = Document.deserialize(
        {
            "features": [
                {"name": "Box1", "type": "Box", "params": {"length": 1, "width": 1, "height": 1}},
                {"name": "Box2", "type": "Box", "params": {"length": 1, "width": 1, "height": 1}},
            ]
        }
    )
    document.waiting = {"Box2": ["Fillet1", "Spacer1"], "Box1": ["Spacer1"]}
    assert not_built_words(document, document.features[1]) == "not rebuilt: it is built on Fillet1 and Spacer1, which are not built"
    assert not_built_words(document, document.features[0]) == "not rebuilt: it is built on Spacer1, which is not built"
