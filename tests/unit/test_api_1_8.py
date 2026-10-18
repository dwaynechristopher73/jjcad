"""Plugin API 1.8 (Phase 2 chunk 3): ``ToolValueBoxes`` and ``ValueField``
(item 9); ``register_sketch_dimension``, ``Document.parameters`` v2,
``SetParameterExpression``, ``RenameParameter``, ``DeleteParameter`` and the
viewer's ``double_clicked`` signal (item 10). Headless."""

from __future__ import annotations

import pytest

from jjcad.api import API_VERSION
from jjcad.api.sketch import ToolValueBoxes, ValueField

FIELDS = (ValueField("length", "Length", "mm", "distance"), ValueField("angle", "Angle", "deg", "angle"))


def test_api_version_is_at_least_1_8():
    major, minor, _patch = (int(p) for p in API_VERSION.split("."))
    assert (major, minor) >= (1, 8)


def evaluate(text: str, field: ValueField) -> float:
    """A stand-in for the editor's evaluator: numbers, or ``2 in``; the field says the unit."""
    text = text.strip()
    if text.endswith(" in"):
        return float(text[:-3]) * 25.4
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"{text!r} is not a value") from None
    if field.unit == "mm" and value <= 0:
        raise ValueError("A distance must be greater than zero")
    return value


@pytest.fixture
def boxes():
    b = ToolValueBoxes(FIELDS, evaluate=evaluate)
    b.show((100.0, 50.0))
    b.set_live("length", 20.0)
    b.set_live("angle", 0.0)
    return b


def test_fields_live_values_and_the_text_the_boxes_show(boxes):
    assert boxes.keys == ["length", "angle"] and boxes.active == "length" and boxes.shown and boxes.position == (100.0, 50.0)
    assert boxes.text("length") == "20" and boxes.text("angle") == "0"
    boxes.set_live("length", 12.3456)
    assert boxes.text("length") == "12.346"  # the default format: three decimals, trailing zeros dropped
    assert boxes.constrained("length") is None and boxes.value("length") == pytest.approx(12.3456)
    assert boxes.dimensioned() == []  # nothing typed: no dimension
    with pytest.raises(KeyError):
        boxes.set_live("width", 1.0)
    with pytest.raises(ValueError):
        ToolValueBoxes(())


def test_typed_text_constrains_the_value_and_half_typed_text_does_not(boxes):
    boxes.set_typed("length", "3")
    assert boxes.text("length") == "3" and boxes.is_typed("length") and boxes.constrained("length") == 3.0
    boxes.set_typed("length", "2 in")
    assert boxes.constrained("length") == pytest.approx(50.8) and boxes.value("length") == pytest.approx(50.8)
    boxes.set_typed("length", "2 i")  # half-typed: no value yet, the cursor rules
    assert boxes.constrained("length") is None and boxes.value("length") == 20.0
    with pytest.raises(ValueError, match="Length: "):
        boxes.check()
    boxes.set_typed("length", "")  # cleared: nothing typed
    assert not boxes.is_typed("length") and boxes.text("length") == "20"
    assert boxes.dimensioned() == []


def test_tab_locks_only_a_typed_value_and_moves_on_shift_tab_goes_back(boxes):
    assert boxes.tab(True) == "angle" and boxes.locked == set()  # nothing typed: no lock (14.4)
    assert boxes.tab(False) == "length"  # Shift+Tab (U10)
    boxes.set_typed("length", "30")
    assert boxes.tab(True) == "angle" and boxes.is_locked("length")
    assert boxes.dimensioned() == [("length", "30")] and not boxes.all_locked
    boxes.set_typed("angle", "x")
    with pytest.raises(ValueError):
        boxes.tab(True)  # text that does not read is not locked and the focus stays
    assert boxes.active == "angle" and not boxes.is_locked("angle")
    boxes.set_typed("angle", "45")
    assert boxes.tab(True) == "length" and boxes.all_locked
    boxes.set_typed("length", "35")  # typing into a locked box unlocks it until Tab locks it again
    assert not boxes.is_locked("length") and boxes.constrained("length") == 35.0


def test_enter_commits_every_typed_value_and_reset_clears_for_the_next_entity(boxes):
    assert not boxes.any_typed
    boxes.set_typed("length", "30")
    assert boxes.commit() == ["length"] and boxes.is_locked("length") and not boxes.is_locked("angle")
    boxes.set_typed("angle", "oops")
    with pytest.raises(ValueError, match="Angle: "):
        boxes.commit()
    boxes.set_typed("angle", "90")
    assert boxes.commit() == ["length", "angle"] and boxes.all_locked
    assert boxes.dimensioned() == [("length", "30"), ("angle", "90")]
    boxes.tab(True)
    assert boxes.active == "angle"
    boxes.reset()
    assert not boxes.any_typed and not boxes.locked and boxes.active == "length" and boxes.shown
    boxes.hide()
    assert not boxes.shown


def test_the_evaluator_rules_apply_to_typed_values(boxes):
    boxes.set_typed("length", "-5")
    assert boxes.constrained("length") is None  # refused by the evaluator (a negative distance)
    with pytest.raises(ValueError, match="greater than zero"):
        boxes.typed_value("length")
    with pytest.raises(ValueError, match="Length: A distance must be greater than zero"):
        boxes.commit()
