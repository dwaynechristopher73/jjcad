"""Phase 2.5 item E23 (decision 354): every registered command, given values its schema refuses and values at its
edges, ends in a result or a coded refusal, never an exception, and a refused command leaves the design and the undo
list as they were (``tests/hostile.py``, the walk; E20's reader runs the asks in a process of their own).

``short`` (the suite): the five asks every command gets and a fixed sample of its other variants; ``deep`` (the fuzz
step run by event, ``tools/nightly.py --only fuzz``, decision 333): every variant of every command. An ask that
showed a fault is kept under ``tests/data/fuzz/commands/`` and asked again here on every run.
"""

from __future__ import annotations

import re

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.registry import registry as global_registry
from tests import fuzzing, hostile


def _registry() -> Registry:
    registry = Registry()
    assert len(PluginManager(registry).discover_builtin()) == 7  # the MCP add-on the seventh (item E8)
    return registry


IDS = [spec.id for spec in _registry().commands()]


@pytest.fixture(scope="module")
def registry():
    """The built-in plugins in the app's own registry, as the walk's process has them."""
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.discover_builtin()
    yield global_registry
    manager.unload_all()
    global_registry.clear()


@pytest.fixture(scope="module")
def walker(tmp_path_factory):
    folder, data = tmp_path_factory.mktemp("walk"), tmp_path_factory.mktemp("walk_appdata")
    walker = hostile.Walker(folder, data)
    yield walker, folder
    walker.close()
    print(f"\nthe walk's slowest ask {walker.slowest:.2f} s (limit {walker.time_limit:g} s)")


def _folder(walker, command_id: str):
    folder = walker[1] / re.sub(r"[^a-z0-9]+", "_", command_id.lower())
    folder.mkdir(exist_ok=True)
    return folder


@pytest.mark.parametrize("command_id", IDS)
def test_every_command_given_hostile_values_ends_in_a_result_or_a_coded_refusal_that_changes_nothing(registry, walker, command_id):
    folder = _folder(walker, command_id)
    asks = hostile.sample(hostile.variants(registry.command(command_id)), command_id)
    faults, verdicts, seen = [], {}, set()
    for words, params in asks:
        answer = walker[0].ask(command_id, params, folder)
        verdicts[answer["verdict"]] = verdicts.get(answer["verdict"], 0) + 1
        if hostile.a_fault(answer):
            kept = ""
            if hostile.signature(answer) not in seen:  # the first ask that shows each fault is kept (E20's rule)
                seen.add(hostile.signature(answer))
                kept = f" (kept as {hostile.keep(command_id, words, params, answer).name})"
            faults.append(f"{words}: {answer['verdict']}: {answer.get('words', '')}{kept}")
    print(f"\n{command_id} ({fuzzing.PROFILE}): {len(asks)} asks: {verdicts}")
    assert not faults, f"{command_id} met {len(faults)} hostile ask(s) it neither did nor refused unchanged:\n  " + "\n  ".join(faults)


def test_every_ask_kept_from_a_fault_ends_in_a_result_or_a_coded_refusal_that_changes_nothing(registry, walker):
    kept = hostile.kept()
    faults = []
    for ask in kept:
        folder = _folder(walker, ask["command"])
        answer = (
            walker[0].ask(ask["command"], ask["params"], folder)
            if registry.has_command(ask["command"])
            else {"verdict": "fault", "words": "no such command now"}
        )
        if hostile.a_fault(answer):
            faults.append(f"{ask['command']}, {ask['ask']}: {answer.get('words', '')}")
    print(f"\n{len(kept)} kept ask(s) asked again")
    assert not faults, "\n  ".join(["kept asks that still fault:", *faults])
