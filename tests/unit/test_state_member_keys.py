"""Item E14c: the change record's kept member texts (``state.MEMBER_KEYS``) where a feature cannot be read that way:
the whole form is written for it, the form every reading wrote before."""

from __future__ import annotations

from decimal import Decimal

import pytest

from jjcad.core import state
from jjcad.core.sketch.passes import recording


class Feature:
    def __init__(self, name: str, params: dict) -> None:
        self.name, self.params = name, params

    def serialize(self) -> dict:
        return {"type": "Sketch", "name": self.name, "suppressed": False, "params": dict(self.params)}


class Slotted:
    """A feature no weak reference can be made to: its members' texts cannot be kept beside it."""

    __slots__ = ("name", "params")

    def __init__(self, name: str, params: dict) -> None:
        self.name, self.params = name, params

    def serialize(self) -> dict:
        return {"type": "Sketch", "name": self.name, "suppressed": False, "params": dict(self.params)}


class Document:
    def __init__(self, *features) -> None:
        self.features, self.parameters, self.bodies = list(features), {}, {}


def params(weight) -> dict:
    return {
        "plane": {"origin": "XY"},
        "entities": [
            {"id": "L1", "type": "line", "start": [0.0, 0.0], "end": [10.0, 0.0], "weight": weight},
            {"id": "L2", "type": "line", "start": [0.0, 5.0], "end": [10.0, 5.0]},
        ],
        "constraints": [{"id": "K1", "type": "horizontal", "refs": ["L1"]}],
        "dimensions": [],
    }


def whole(document, monkeypatch) -> dict:
    monkeypatch.setattr(state, "MEMBER_KEYS", False)
    try:
        return state.entity_keys(document)
    finally:
        monkeypatch.setattr(state, "MEMBER_KEYS", True)


@pytest.mark.parametrize(
    "feature", [Feature("Sketch1", params(Decimal("1.5"))), Slotted("Sketch1", params(1.5))], ids=["a value marshal cannot write", "no weak reference"]
)
def test_a_feature_whose_members_texts_cannot_be_kept_is_written_whole(feature, monkeypatch):
    document = Document(feature)
    keys = state.entity_keys(document)
    assert keys == whole(document, monkeypatch)
    assert {"feature:Sketch1", "Sketch1/L1", "Sketch1/L2", "Sketch1/K1"} <= set(keys)


def test_kept_texts_name_what_a_change_touched_as_the_whole_form_names_it(monkeypatch):
    document = Document(Feature("Sketch1", params(1.5)))
    before, before_whole = state.entity_keys(document), whole(document, monkeypatch)
    document.features[0].params = params(1)  # 1.5 to the whole number 1, then to 1.0: each a change the text shows
    after, after_whole = state.entity_keys(document), whole(document, monkeypatch)
    assert state.changed_ids(before, after) == state.changed_ids(before_whole, after_whole) == ([], [], ["Sketch1/L1", "feature:Sketch1"])
    document.features[0].params = params(1.0)
    last, last_whole = state.entity_keys(document), whole(document, monkeypatch)
    assert state.changed_ids(after, last) == state.changed_ids(after_whole, last_whole) == ([], [], ["Sketch1/L1", "feature:Sketch1"])
    assert state.changed_ids(last, state.entity_keys(document)) == ([], [], [])


def test_every_feature_is_read_and_the_texts_written_are_counted(monkeypatch):
    """Two sketches and a feature with no members: each is read whatever the one before it gave; the count of texts
    written is every member at the first reading and none at the next, and every member at each reading of the whole
    form."""
    document = Document(Feature("Sketch1", params(1.5)), Feature("Box1", {"width": 10.0}), Feature("Sketch2", params(2.5)))
    with recording() as first:
        keys = state.entity_keys(document)
    assert {"feature:Sketch1", "feature:Box1", "feature:Sketch2", "Sketch2/L1", "Sketch2/K1"} <= set(keys)
    with recording() as again:
        assert state.entity_keys(document) == keys
    # the feature with no member tables is written whole: no members, a count of none
    # the members read are counted beside the texts written (item-check round 1, row 3): every reading reads them all
    assert first == {"entity_keys": [3, 0, 3], "entity_keys_read": [3, 0, 3]} and again == {"entity_keys": [0, 0, 0], "entity_keys_read": [3, 0, 3]}
    monkeypatch.setattr(state, "MEMBER_KEYS", False)
    with recording() as whole_form:
        state.entity_keys(document)
    assert whole_form == {"entity_keys": [3, 0, 3], "entity_keys_read": [3, 0, 3]}


def test_a_member_saved_with_its_fields_in_another_order_is_the_same_member(monkeypatch):
    """The text sorts a member's fields, as the whole form's does: a member written again with its fields in another
    order is not a change."""
    document = Document(Feature("Sketch1", params(1.5)))
    before = state.entity_keys(document)
    again = params(1.5)
    again["entities"][0] = dict(reversed(list(again["entities"][0].items())))
    document.features[0].params = again
    with recording() as passes:
        after = state.entity_keys(document)
    assert state.changed_ids(before, after) == ([], [], [])
    assert passes == {"entity_keys": [1], "entity_keys_read": [3]}  # the member in its new order was written again, to the same text
    assert after == before and {k: v for k, v in after.items() if "/" in k} == {k: v for k, v in whole(document, monkeypatch).items() if "/" in k}


def test_a_members_text_is_kept_whatever_else_holds_its_values():
    """Item-check round 1, row 4: ``marshal`` from version 3 writes a reference where an object is held more than once,
    so the same saved form gives other bytes once a second name holds one of its values, or where two fields are one
    object. Version 2 writes values alone: nothing is written again, and the key is the whole form's."""
    one = float("5.25")
    shared = params(1.5)
    shared["entities"][1]["start"] = [one, one]  # two fields, one object
    document = Document(Feature("Sketch1", shared))
    before = state.entity_keys(document)
    apart = params(1.5)
    apart["entities"][1]["start"] = [float("5.25"), float("5.25")]  # the same values, two objects
    held = apart["entities"][0]["end"]  # and a second name for a value of the other member
    document.features[0].params = apart
    with recording() as passes:
        after = state.entity_keys(document)
    assert held == [10.0, 0.0] and passes == {"entity_keys": [0], "entity_keys_read": [3]}, passes
    assert after == before
