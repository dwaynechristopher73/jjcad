"""Phase 2.5 item E20: the two lines of the record of commands (``core/journal.py``) that item E5f's review left with
no test below the window (S110 note 7): a diversion inside another puts the outer one back when it ends, and a held
command's step is the design's own (no longer provisional) once a later step keeps it."""

from __future__ import annotations

from types import SimpleNamespace

from jjcad.core import journal
from jjcad.core.journal import Journal


class Step:
    """An undo step as the record sees one: its label and whether it is provisional."""

    def __init__(self, label: str, provisional: bool = False) -> None:
        self.label, self.provisional = label, provisional


def a_record(command: str) -> dict:
    return {
        "source": "user",
        "command": command,
        "version": 1,
        "params": {},
        "ok": True,
        "changed": {"added": ["Sketch1"], "removed": [], "modified": []},
        "error": None,
        "undo_depth": 1,
    }


def test_a_diversion_inside_another_puts_the_outer_one_back(tmp_path):
    record = Journal(folder=lambda: tmp_path)
    record.start("new", SimpleNamespace(path=None))
    with record.keeping_back() as outer:
        record.note("before", 0)
        with record.keeping_back() as inner:
            record.note("inside", 0)
        record.note("after", 0)  # the outer diversion again: kept back, not written
    assert [line["label"] for line in inner] == ["inside"]
    assert [line["label"] for line in outer] == ["before", "after"], "a line made after an inner diversion ended did not go to the outer one"
    assert record.lines() == [], "a line made while lines were kept back was written to the record"
    record.note("written", 0)  # and with no diversion left, a line is written
    assert [line.get("label") for line in record.lines()] == [None, "written"]


def test_a_held_step_kept_by_a_later_step_is_the_designs_own(tmp_path):
    record = Journal(folder=lambda: tmp_path)
    record.start("new", SimpleNamespace(path=None))
    held = Step("Insert DXF", provisional=True)
    kept = record.keep_back(held, [a_record("sketch.insert_dxf")])
    assert held.provisional and record.lines() == [], "a held command's line was written before anything kept it"
    record.step(Step("Line"), 2)  # a step pushed after it keeps it
    assert kept.written and held.provisional is False, "a held step kept by a later step is still provisional: a save would leave its sketch out"
    lines = journal.read(record.path)
    assert [(line.get("command"), line.get("label")) for line in lines[1:]] == [("sketch.insert_dxf", None), (None, "Line")]
