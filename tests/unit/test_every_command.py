"""Every registered command with no window (Phase 2.5 item E5f; ROADMAP's E5 test): each command's record carries an
example of valid values with the start it needs (``CommandSpec.example``), and run the typed way on a new design with
no window it ends in a result, or in a refusal with a code that says why (the 3D view or the window it needs, or that
it is one of the window's own controls), never in an exception.

The start's steps are typed commands too, each of which must succeed; ``{tmp}`` in a value is this test's folder. A
command whose needs are all there must succeed on its example: an example that is refused is a wrong example."""

from __future__ import annotations

import json
from typing import Any

import pytest

from jjcad.core.errors import INTERNAL, KERNEL
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session

WINDOW_ONLY = {"view": "needs.view", "window": "needs.window"}


def _registry() -> Registry:
    registry = Registry()
    assert len(PluginManager(registry).discover_builtin()) == 7  # the MCP add-on the seventh (item E8)
    return registry


IDS = [spec.id for spec in _registry().commands()]


@pytest.fixture(scope="module")
def registry():
    """The built-in plugins in the app's own registry, as the app has them: a design file names its features' types,
    which a load looks up there (File > Open's example)."""
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.discover_builtin()
    yield global_registry
    manager.unload_all()
    global_registry.clear()


def _filled(value: Any, tmp: str) -> Any:
    return json.loads(json.dumps(value).replace("{tmp}", tmp.replace("\\", "/")))


@pytest.mark.parametrize("command_id", IDS)
def test_every_registered_command_runs_with_no_window_to_a_result_or_a_plain_refusal(registry, command_id, tmp_path):
    spec = registry.command(command_id)
    example = spec.example
    assert isinstance(example, dict) and isinstance(example.get("params"), dict) and isinstance(example.get("start", []), list), (
        f"{command_id} carries no example of valid values with the start it needs (CommandSpec.example)"
    )
    assert spec.kind == "ui" or spec.execute is not None, f"{command_id} is an operation with no execute: it cannot run without the window"
    session = Session(registry)
    for step, values in _filled(example.get("start", []), str(tmp_path)):
        done = session.execute(step, values)
        assert done.ok, f"{command_id}'s start: {step} {values} was refused: {done.error}"
    result = session.execute(command_id, _filled(example["params"], str(tmp_path)))
    print(f"\n{command_id}: {'ok' if result.ok else result.error.code + ': ' + result.error.message}")
    if result.ok:
        return
    error = result.error
    assert error.code and error.code not in (INTERNAL, KERNEL) and error.message, f"{command_id} ended in a fault, not a refusal: {error}"
    missing = [WINDOW_ONLY[need] for need in spec.needs if need in WINDOW_ONLY]
    if spec.kind == "ui":
        assert error.code in ("command.not_executable", *missing), error
    else:
        assert missing and error.code in missing, f"{command_id}'s example was refused though all it needs is there: {error.code}: {error.message}"
