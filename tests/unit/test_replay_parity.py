"""The replay-parity check the UI suite runs at the end of every test (Phase 2.5 item E3b, ``tests/replay_parity.py``;
the SPEC's guard 2): a record of typed steps is replayed with no window and compared; a record that holds a step made
outside ``execute`` is counted, not compared; a test compared until now may not stop being compared."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from jjcad.api import AddFeature, PluginContext
from jjcad.core import recovery
from jjcad.core.document import Document
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.plugins.solid.features import BoxFeature
from tests import replay_parity

ROOT = Path(__file__).resolve().parents[2]
FLOOR = 767  # how many UI tests are compared: raised with the list, never lowered (the SPEC's "may only rise"); 73 at item E3b, 164 at item E5a, 261 at item E5b, 290 at item E5c, 330 at item E5d, 352 at item E5e (PP12 test replaced by its opposite under decision 337: the old name goes, the new one is compared), 489 at item E5f's first part (Insert and Export typed, add_box typed, a new design replayed from its start), 589 with the shared setups typed, 676 with the tests' own setups typed and a sketch an undo takes away left by the undo itself (item E5f's end, S106 and S107), 673 with the three spike-scale timing tests' setups put back after run 943 (S112), 745 at item E21 (a save or an export passed over, a design opened, imported or handed in set up as it began), 752 at item M-R11 (the six Insert display tests and the refusal offer's, compared since E5f and E6b), 753 at item E8 (the MCP screenshot's test, compared since E8), 767 at item E13 (its fourteen window tests)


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


def test_each_group_a_replay_cannot_compare_has_its_reason_and_a_count_that_may_only_fall(session):
    # decision 347: the UI tests a replay cannot compare are counted by group, each with its reason; a count may only fall
    assert set(replay_parity.GROUPS) == {"no session", "file", "start", "untyped"}
    for why, (most, reason) in replay_parity.GROUPS.items():
        assert most >= 0 and reason.endswith(".") and len(reason.split()) >= 4, why
    most = replay_parity.GROUPS["no session"][0]
    for n in range(most):  # a whole run's group at its recorded count passes
        assert replay_parity.end(None, None, f"tests/ui/test_x.py::test_bare{n}", known=set()) == "no session"
    with pytest.raises(
        replay_parity.ParityError,
        match=rf"test_one_more cannot be compared with a replay \(no session: it has no session\.\) and makes {most + 1} UI tests of this run in that group, whose count is recorded as {most} and may only fall \(decision 347",
    ):
        replay_parity.end(None, None, "tests/ui/test_x.py::test_one_more", known=set())
    replay_parity.summary()  # the run's report holds each group with its count, its recorded count and its reason
    groups = json.loads(replay_parity.REPORT.read_text(encoding="utf-8"))["groups"]
    assert groups["no session"] == {"count": most + 1, "at most": most, "reason": "it has no session."}, groups
    assert groups["file"]["count"] == 0 and groups["file"]["at most"] == replay_parity.GROUPS["file"][0], groups


def test_a_command_that_writes_a_file_and_changes_no_design_is_passed_over_and_the_rest_compared(session, tmp_path):
    # item E21: an export between two edits and a save made outside execute (Session.save called directly) are passed
    # over; the design's path and its changed mark, which the save set and a replay that writes no file cannot, are left out
    mark = replay_parity.begin(session)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    assert session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}).ok
    assert session.execute("sketch.export_dxf", {"sketch": "Sketch1", "path": str(tmp_path / "between.dxf")}).ok
    assert session.execute("sketch.line", {"points": [{"at": [0.0, 10.0]}, {"at": [20.0, 15.0]}]}).ok
    session.save(tmp_path / "saved.jjcad")
    assert (tmp_path / "between.dxf").is_file() and session.document.path and not session.dirty
    assert replay_parity.end(session, mark, "tests/ui/test_x.py::test_exports_and_saves", known=set()) == "compared"
    assert sorted(path.name for path in tmp_path.iterdir()) == ["between.dxf", "saved.jjcad"], "the replay wrote a file"
    both = Session(session.registry)  # a save and a step pushed by hand: the step made outside execute decides the group
    mark = replay_parity.begin(both)
    both.push(AddFeature(both.document, BoxFeature("Box1", {"length": 5, "width": 5, "height": 5})))
    both.save(tmp_path / "both.jjcad")
    assert replay_parity.end(both, mark, "tests/ui/test_x.py::test_both", known=set()) == "untyped"
    assert replay_parity.not_compared == {"tests/ui/test_x.py::test_both": "untyped"}
    # the path and the mark are left out only where the record writes a file: elsewhere a forgotten mark still fails
    forgot = Session(session.registry)
    mark = replay_parity.begin(forgot)
    assert forgot.execute("parameters.set", {"name": "R", "expression": "3"}).ok
    forgot.dirty = False
    with pytest.raises(replay_parity.ParityError, match=r"they differ at: \['document/modified'\]"):
        replay_parity.end(forgot, mark, "tests/ui/test_x.py::test_forgot", known=set())


def test_a_design_opened_from_a_file_is_set_up_again_by_opening_that_file(session, tmp_path):
    # item E21: a design opened from a file before the test, and one opened during it, each start from their file
    assert session.execute("solid.box", {"length": 12}).ok
    path = session.save(tmp_path / "opened.jjcad")
    opened = Session(session.registry)
    opened.open(path)
    mark = replay_parity.begin(opened)
    assert opened.execute("solid.box", {"length": 5}).ok
    assert replay_parity.end(opened, mark, "tests/ui/test_x.py::test_opened_before", known=set()) == "compared"
    during = Session(session.registry)
    mark = replay_parity.begin(during)
    assert during.execute("parameters.set", {"name": "L", "expression": "4"}).ok  # on the design the test began with
    during.open(path)
    assert during.execute("parameters.set", {"name": "R", "expression": "3"}).ok
    assert replay_parity.end(during, mark, "tests/ui/test_x.py::test_opened_during", known=set()) == "compared"
    assert replay_parity.not_compared == {}, replay_parity.not_compared


def test_a_design_handed_in_during_the_test_starts_from_its_form_as_it_was_handed_in(session):
    # item E21: a design given to the session during the test (set_document) is set up again as it began, so a change
    # made to it afterwards with no line in the record still fails the test
    handed = Session(session.registry)
    mark = replay_parity.begin(handed)
    document = Document()
    document.parameters["W"] = {"expr": "7", "value": 7.0, "unit": "mm", "comment": ""}
    handed.set_document(document)
    assert handed.execute("parameters.set", {"name": "R", "expression": "3"}).ok
    assert replay_parity.end(handed, mark, "tests/ui/test_x.py::test_handed_in", known=set()) == "compared"
    by_hand = Session(session.registry)
    mark = replay_parity.begin(by_hand)
    by_hand.set_document(Document())
    assert by_hand.execute("parameters.set", {"name": "R", "expression": "3"}).ok
    by_hand.document.parameters["L"] = {"expr": "40", "value": 40.0, "unit": "mm", "comment": ""}  # by hand: no step, no line
    with pytest.raises(replay_parity.ParityError, match=r"Only the window has: \['document/parameters/L'\]"):
        replay_parity.end(by_hand, mark, "tests/ui/test_x.py::test_handed_in_by_hand", known=set())


def test_a_recovered_design_starts_unsaved_from_its_copy_and_a_copys_delete_is_passed_over(session):
    """Item E13: ``recovery.open``'s line is the design's first and the design begins unsaved; ``recovery.delete`` changes
    nothing of a design. Both are destructive, which a replay runs neither of."""
    from jjcad.plugins.shell import ShellPlugin

    ShellPlugin().activate(PluginContext(session.registry, "shell"))
    for _ in range(2):  # two copies left as a crash leaves them
        other = Session(session.registry)
        assert other.execute("solid.box", {"length": 5}).ok
        other.recovery.write()
        other.recovery.close(keep=True)
    kept, gone = (copy.id for copy in recovery.copies())
    session.ui = SimpleNamespace(confirm_command=lambda spec, risk, who: True)
    mark = replay_parity.begin(session)
    assert session.execute("recovery.delete", {"copy": gone}).ok and session.execute("solid.box", {"length": 7}).ok
    assert replay_parity.end(session, mark, "tests/ui/test_x.py::test_deletes", known=set()) == "compared"
    session.new_document()
    mark = replay_parity.begin(session)
    assert session.execute("recovery.open", {"copy": kept}).ok and session.dirty
    assert replay_parity.end(session, mark, "tests/ui/test_x.py::test_recovers", known=set()) == "compared"
    session.new_document()
    mark = replay_parity.begin(session)
    assert session.execute("recovery.open", {"copy": kept}).ok and session.execute("solid.box", {"length": 9}).ok
    session.dirty = False  # a mark that differs with nothing said is still found
    with pytest.raises(replay_parity.ParityError, match=r"they differ at: \['document/modified'\]"):
        replay_parity.end(session, mark, "tests/ui/test_x.py::test_forgot", known=set())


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


def test_whether_the_sketch_s_probe_finished_in_its_time_is_left_out_of_the_comparison():
    # run 992: the window's solve and the replay's differed only at sketch/solve/probe_complete, which says whether the
    # constrained probe finished inside its time budget (a slower runner, not a different design)
    window = {"sketch": {"solve": {"status": "ok", "dof": 4, "probe_complete": True}, "message": "", "tool": None}}
    replay = {"sketch": {"solve": {"status": "ok", "dof": 4, "probe_complete": False}, "message": "", "tool": None}}
    assert replay_parity.strip(window) == replay_parity.strip(replay)
    other = {"sketch": {"solve": {"status": "ok", "dof": 3, "probe_complete": True}, "message": "", "tool": None}}
    assert replay_parity.strip(window) != replay_parity.strip(other), "a solve that differs in the design still differs"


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
