"""Phase 2.5 item E28 (S354): ``core.collecting``, the collector kept to one thread and held off for a stretch."""

from __future__ import annotations

import gc
import threading

import pytest

from jjcad.core import collecting


@pytest.fixture(autouse=True)
def as_found(monkeypatch):
    """Each test starts with no keeper and the automatic collector on, and leaves the process as it was."""
    was = gc.isenabled()
    monkeypatch.setattr(collecting, "_keeper", None)
    gc.enable()
    yield
    (gc.enable if was else gc.disable)()


class Counted:
    """CPython's collector as ``Keeper`` reads it, its counts given and its passes recorded."""

    def __init__(self, objects: int = 1000) -> None:
        self.counts, self.limits, self.passes, self.objects, self.on = (0, 0, 0), (700, 10, 10), [], objects, False

    def get_count(self):
        return self.counts

    def get_threshold(self):
        return self.limits

    def get_objects(self):
        return range(self.objects)

    def collect(self, generation):
        self.passes.append(generation)
        return 100

    def isenabled(self):
        return self.on

    def disable(self):
        self.on = False


def test_a_look_collects_the_oldest_generation_due(monkeypatch):
    counted = Counted()
    monkeypatch.setattr(collecting, "gc", counted)
    keeper = collecting.Keeper()
    counted.counts = (700, 20, 20)
    assert keeper.look() is None, "the count is not past the limit yet"
    counted.counts = (701, 10, 0)
    assert keeper.look() == 0
    counted.counts = (701, 11, 0)
    assert keeper.look() == 1
    assert counted.passes == [0, 1]


def test_a_pass_over_everything_waits_for_a_quarter_more(monkeypatch):
    counted = Counted(objects=8_000)
    monkeypatch.setattr(collecting, "gc", counted)
    keeper = collecting.Keeper()
    counted.counts = (1_100, 11, 11)
    assert keeper.look() == 1, "nothing has been added since the last pass over everything"
    assert keeper.look() == 1, "1,000 added to 8,000"
    assert keeper.look() == 1, "2,000 added to 8,000: a quarter, not past it"
    assert keeper.look() == 2
    assert keeper.grown == 0
    assert keeper.look() == 1, "counted again from that pass"


def test_a_look_keeps_the_automatic_collector_off_and_belongs_to_one_thread():
    keeper = collecting.keep()
    assert not gc.isenabled()
    assert collecting.keep() is keeper
    gc.enable()  # a library's own pause and resume
    keeper.look()
    assert not gc.isenabled()
    refused: list[BaseException] = []

    def elsewhere() -> None:
        try:
            keeper.look()
        except AssertionError as exc:
            refused.append(exc)

    thread = threading.Thread(target=elsewhere)
    thread.start()
    thread.join()
    assert len(refused) == 1


def test_the_collector_is_held_off_until_the_last_stretch_ends():
    begun, go = threading.Event(), threading.Event()

    def other() -> None:
        with collecting.held_off():
            begun.set()
            go.wait(10)

    thread = threading.Thread(target=other)
    with collecting.held_off():
        assert not gc.isenabled()
        thread.start()
        assert begun.wait(10)
    assert not gc.isenabled(), "another stretch still holds it off"
    go.set()
    thread.join()
    assert gc.isenabled()


def test_a_keeper_collects_nothing_during_a_stretch_and_stays_the_collector_after_it():
    keeper = collecting.keep()
    with collecting.held_off(freeze=True):
        kept = [[n] for n in range(5_000)]
        assert gc.get_count()[0] > gc.get_threshold()[0]
        assert keeper.look() is None
    try:
        assert not gc.isenabled(), "the automatic collector came back with a window open"
        assert gc.get_freeze_count() >= len(kept)
    finally:
        gc.unfreeze()


def test_what_a_design_left_in_a_cycle_is_collected_once_it_is_thawed():
    """``held_off(freeze=True)`` puts everything alive then out of every pass's reach; ``thaw``, asked when a design goes,
    gives it back, and the keeper's next pass over everything takes what nothing holds any more."""
    import weakref

    class Held:
        pass

    keeper, held = collecting.keep(), Held()
    held.itself = held  # type: ignore[attr-defined]
    gone = weakref.ref(held)
    with collecting.held_off(freeze=True):
        pass
    del held
    gc.collect()
    assert gone() is not None, "a frozen cycle was collected: this test asks nothing"
    collecting.thaw()
    assert keeper.look() == 2 and gone() is None


def test_what_a_stretch_that_raised_left_is_not_frozen_and_a_design_handed_over_is_not_thawed(monkeypatch):
    """A cancelled read froze the whole process for nothing; and a large file's design, frozen as its job read it back, was
    given to a pass over all of it on the window's thread as it became the open one."""
    keeper = collecting.Keeper()
    monkeypatch.setattr(collecting, "_keeper", keeper)
    gc.unfreeze()
    try:
        with pytest.raises(ValueError), collecting.held_off(freeze=True):
            raise ValueError
        assert gc.get_freeze_count() == 0
        with collecting.held_off(freeze=True):
            pass
        frozen = gc.get_freeze_count()
        with collecting.handed_over():
            collecting.thaw()
        assert frozen and gc.get_freeze_count() >= frozen * 0.9 and not keeper.due
        collecting.thaw()
        assert gc.get_freeze_count() == 0 and keeper.due
    finally:
        gc.unfreeze()
