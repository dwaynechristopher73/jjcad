"""The replay-parity check the UI suite runs at the end of every test (Phase 2.5 item E3b, ``tests/replay_parity.py``;
the SPEC's guard 2): a record of typed steps is replayed with no window and compared; a record that holds a step made
outside ``execute`` is counted, not compared; a test compared until now may not stop being compared."""

from __future__ import annotations

from pathlib import Path

import pytest

from jjcad.api import AddFeature
from jjcad.core.document import Document
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.plugins.solid.features import BoxFeature
from tests import replay_parity

ROOT = Path(__file__).resolve().parents[2]
FLOOR = 673  # how many UI tests are compared: raised with the list, never lowered (the SPEC's "may only rise"); 73 at item E3b, 164 at item E5a, 261 at item E5b, 290 at item E5c, 330 at item E5d, 352 at item E5e (PP12 test replaced by its opposite under decision 337: the old name goes, the new one is compared), 489 at item E5f's first part (Insert and Export typed, add_box typed, a new design replayed from its start), 589 with the shared setups typed, 676 with the tests' own setups typed and a sketch an undo takes away left by the undo itself (item E5f's end, S106 and S107), 673 with the three spike-scale timing tests' setups put back after run 943 (S112)


@pytest.fixture
def session(monkeypatch, tmp_path):
    # the tests' own tallies and report: a whole run's (tests/ui ran in this process before these) are left as they are
    monkeypatch.setattr(replay_parity, "compared", [])
    monkeypatch.setattr(replay_parity, "not_compared", {})
    monkeypatch.setattr(replay_parity, "REPORT", tmp_path / "replay_parity.json")
    monkeypatch.delenv("JJCAD_REPLAY_PARITY", raising=False)
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch", "query", "design"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def test_a_record_of_typed_steps_is_replayed_with_no_window_and_compared(session):
    session.execute("solid.box", {"length": 12})  # before the test's own steps: the replay starts from the design as it stands
    session.undo.clear()
    session.dirty = False
    mark = replay_parity.begin(session)
    assert session.execute("solid.box", {"length": 5}).ok and session.execute("parameters.set", {"name": "R", "expression": "3"}).ok
    session.do_undo()
    session.set_selection(["F:Box2:top"])  # the window's own: left out of the comparison
    assert replay_parity.end(session, mark, "tests/ui/test_x.py::test_typed", known=set()) == "compared"
    assert replay_parity.compared == ["tests/ui/test_x.py::test_typed"] and replay_parity.not_compared == {}
    nothing = replay_parity.begin(session)  # a test that changes nothing is compared too: its design is as it began
    # undo steps from before the test, on a design made new here: replayed from its start (item E5f)
    assert nothing.from_start and not nothing.why_not
    given = Session(session.registry, Document())  # a design handed in, with a step: it cannot be set up again
    given.push(AddFeature(given.document, BoxFeature("Box1", {"length": 5, "width": 5, "height": 5})))
    assert replay_parity.begin(given).why_not == "start"
    fresh = Session(session.registry)
    assert replay_parity.end(fresh, replay_parity.begin(fresh), "tests/ui/test_x.py::test_looks", known=set()) == "compared"
    # a test that clears the window's changed mark to close its window without the question (discard_changes, which
    # says so on the session) is still compared, the mark left out for it alone (item E5a and its review's note 5)
    closing = Session(session.registry)
    mark = replay_parity.begin(closing)
    assert closing.execute("parameters.set", {"name": "R", "expression": "3"}).ok
    closing.dirty, closing.parity_mark_cleared = False, True
    assert replay_parity.end(closing, mark, "tests/ui/test_x.py::test_closes", known=set()) == "compared"
    forgot = Session(session.registry)  # a mark that differs with nothing said: an operation that forgot to mark the change
    mark = replay_parity.begin(forgot)
    assert forgot.execute("parameters.set", {"name": "R", "expression": "3"}).ok
    forgot.dirty = False
    with pytest.raises(replay_parity.ParityError, match=r"they differ at: \['document/modified'\]"):
        replay_parity.end(forgot, mark, "tests/ui/test_x.py::test_forgot", known=set())


def test_a_record_that_holds_a_step_made_outside_execute_is_counted_not_compared(session):
    mark = replay_parity.begin(session)
    session.push(AddFeature(session.document, BoxFeature("Box1", {"length": 5, "width": 5, "height": 5})))
    assert replay_parity.end(session, mark, "tests/ui/test_x.py::test_untyped", known=set()) == "untyped"
    assert replay_parity.end(None, replay_parity.begin(None), "tests/ui/test_x.py::test_bare", known=set()) == "no session"
    assert replay_parity.not_compared == {"tests/ui/test_x.py::test_untyped": "untyped", "tests/ui/test_x.py::test_bare": "no session"}
    line = replay_parity.summary()
    assert line == "replay parity: 0 UI test(s) compared with a replay of their record of commands, 2 not compared (1 no session, 1 untyped)", line


def test_a_design_changed_with_no_line_in_the_record_fails_the_test_and_names_the_place(session):
    mark = replay_parity.begin(session)
    assert session.execute("solid.box", {"length": 5}).ok
    session.document.parameters["L"] = {"expr": "40", "value": 40.0, "unit": "mm", "comment": ""}  # by hand: no step, no line
    with pytest.raises(replay_parity.ParityError, match=r"does not give the state the window gave. Only the window has: \['document/parameters/L'\]"):
        replay_parity.end(session, mark, "tests/ui/test_x.py::test_by_hand", known=set())


def test_a_test_compared_until_now_fails_when_it_no_longer_can_be(session):
    mark = replay_parity.begin(session)
    session.push(AddFeature(session.document, BoxFeature("Box1", {"length": 5, "width": 5, "height": 5})))
    with pytest.raises(replay_parity.ParityError, match="was replayed and compared until now .* holds a step made outside execute.* may only rise"):
        replay_parity.end(session, mark, "tests/ui/test_x.py::test_was_typed", known={"tests/ui/test_x.py::test_was_typed"})


def test_the_list_of_compared_tests_names_real_tests_and_never_shrinks():
    names = [line.strip() for line in replay_parity.LIST.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    assert names == sorted(set(names)), "the list is sorted, each test once"
    print(f"\nreplay parity: {len(names)} UI test(s) listed as compared (the floor is {FLOOR})")
    assert len(names) == FLOOR, (
        f"{len(names)} UI tests are listed as compared and {FLOOR} are recorded: the count may only rise, and FLOOR is raised with the list"
    )
    for name in names:
        path, _, test = name.partition("::")
        function = test.split("[")[0].split("::")[-1]
        assert (ROOT / path).is_file() and f"def {function}(" in (ROOT / path).read_text(encoding="utf-8"), (
            f"{name} is listed and is not a test of the UI suite any more"
        )


def test_a_design_that_differs_where_the_state_dump_does_not_look_fails_the_test(session):
    mark = replay_parity.begin(session)
    assert session.execute("solid.box", {"length": 5}).ok
    session.document.features[-1].params["length"] = 41.0  # the window's box is not the replay's; the state dump holds a feature's name only
    with pytest.raises(replay_parity.ParityError, match=r"does not give the design the window gave.*features/Box1/params/length"):
        replay_parity.end(session, mark, "tests/ui/test_x.py::test_sizes", known=set())
