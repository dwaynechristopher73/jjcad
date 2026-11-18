"""The guard on edits made outside a command's ``execute`` in the UI tests (Phase 2.5 item E5f; ``tests/untyped_steps.py``)
and the replay check's replay of a new design from its start (``tests/replay_parity.py``)."""

from __future__ import annotations

import pytest

from jjcad.api import AddFeature
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.plugins.solid.features import BoxFeature
from tests import replay_parity, untyped_steps


@pytest.fixture
def session(monkeypatch, tmp_path):
    monkeypatch.setattr(replay_parity, "compared", [])
    monkeypatch.setattr(replay_parity, "not_compared", {})
    monkeypatch.setattr(untyped_steps, "seen", {})
    monkeypatch.delenv("JJCAD_UNTYPED_STEPS", raising=False)
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch", "design", "shell"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def by_hand(session: Session) -> None:
    session.push(AddFeature(session.document, BoxFeature("Box9", {"length": 5, "width": 5, "height": 5})))


def test_an_edit_outside_execute_fails_a_test_not_on_the_list_and_is_counted_for_one_on_it(session):
    # each test has its own watch, as each UI test's fixture has its own monkeypatch
    with (
        pytest.MonkeyPatch.context() as patch,
        pytest.raises(untyped_steps.UntypedStep, match=r"t::plain made an edit outside a command's execute \(a step pushed: Add Box9\)"),
    ):
        with untyped_steps.watching("t::plain", patch, allowed=set()):
            assert session.execute("solid.box", {}).ok  # typed: watched and let through
            by_hand(session)
    with pytest.MonkeyPatch.context() as patch, pytest.raises(untyped_steps.UntypedStep, match="the design marked changed with no step"):
        with untyped_steps.watching("t::marks", patch, allowed=set()):
            session.mark_dirty()
    with pytest.MonkeyPatch.context() as patch, untyped_steps.watching("t::listed", patch, allowed={"t::listed"}) as made:
        by_hand(session)
    assert made == ["a step pushed: Add Box9"] and untyped_steps.seen == {"t::listed": made}
    with (
        pytest.MonkeyPatch.context() as patch,
        pytest.raises(untyped_steps.UntypedStep, match="is on tests/ui/untyped_steps.txt and made no edit outside execute"),
    ):
        with untyped_steps.watching("t::mended", patch, allowed={"t::mended"}):
            assert session.execute("solid.box", {}).ok
    held = session.hold("sketch.create", {"plane": "XY"})  # a held command and its quiet lines are the operation's own
    with pytest.MonkeyPatch.context() as patch, untyped_steps.watching("t::held", patch, allowed=set()):
        with held.quietly():
            assert session.execute("sketch.finish", {}).ok
        assert held.withdraw()


def test_a_new_design_whose_fixtures_typed_steps_came_before_the_test_is_replayed_from_its_start(session):
    assert session.execute("solid.box", {}).ok  # a fixture's step, before the test's body
    mark = replay_parity.begin(session)
    assert mark.from_start and not mark.why_not
    assert session.execute("solid.box", {"length": 5}).ok and session.execute("edit.undo").ok and session.execute("edit.undo").ok
    assert replay_parity.end(session, mark, "tests/ui/test_x.py::test_from_start", known=set()) == "compared"
    by_hand(session)
    untyped = replay_parity.begin(session)
    assert replay_parity.end(session, untyped, "tests/ui/test_x.py::test_untyped_start", known=set()) == "untyped"
