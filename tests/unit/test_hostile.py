"""The walk of item E23 (``tests/hostile.py``) finds what it is for: a command that raises on a value of the wrong
type, and one that changes the design before it refuses, each over a planted registry, judged in this process; and the
walk's asks never name a path outside the walk's folder (invariant 7)."""

from __future__ import annotations

import json
from pathlib import Path

from jjcad.api import PluginContext
import pytest

from jjcad.core.errors import coded
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from tests import hostile

LOOSE = {
    "type": "object",
    "properties": {"size": {"type": "number", "format": "length", "description": "A length in millimetres, or an expression."}},
    "required": ["size"],
    "additionalProperties": False,
}
SLY = {
    "type": "object",
    "properties": {"n": {"type": "number", "description": "Any number; a negative is refused."}},
    "required": ["n"],
    "additionalProperties": False,
}


def _sizes(ctx, values):
    return {"total": values["size"] + 1}  # a length given as an expression is text: it raises here


def _sly(ctx, values):
    ctx.session.document.parameters["Sly"] = {"expr": "1", "value": 1.0, "unit": "mm", "comment": ""}  # by hand, no step
    if values["n"] < 0:
        raise coded(ValueError("n must not be negative"), "command.params.invalid", params=("n",))
    return {}


@pytest.fixture(scope="module")
def registry():
    registry = Registry()
    manager = PluginManager(registry)
    assert len(manager.discover_builtin()) == 7  # the MCP add-on the seventh (item E8)
    yield registry
    manager.unload_all()


def planted() -> Registry:
    registry = Registry()
    ctx = PluginContext(registry, "planted")
    record = {"kind": "operation", "permission": "edit", "needs": (), "version": 1}
    ctx.register_command("planted.loose", "Loose", lambda session: None, params=LOOSE, execute=_sizes, example={"start": [], "params": {"size": 2.0}}, **record)
    ctx.register_command("planted.sly", "Sly", lambda session: None, params=SLY, execute=_sly, example={"start": [], "params": {"n": 3.0}}, **record)
    return registry


def _walk(registry: Registry, command_id: str, tmp: Path) -> list[str]:
    faults = []
    for words, params in hostile.variants(registry.command(command_id)):
        answer = hostile.judge(registry, command_id, params, str(tmp))
        if hostile.a_fault(answer):
            faults.append(f"{words}: {answer['words']}")
    return faults


def test_the_walk_finds_a_command_that_raises_on_a_value_of_the_wrong_type(tmp_path):
    faults = _walk(planted(), "planted.loose", tmp_path)
    assert any(f.startswith("size = the expression 'abc': it ended in internal.error") for f in faults), faults


def test_the_walk_finds_a_command_that_changes_the_design_before_it_refuses(tmp_path):
    faults = _walk(planted(), "planted.sly", tmp_path)
    assert any(f.startswith("n = the number -1: it was refused (command.params.invalid) and changed the state dump") for f in faults), faults


def test_the_walk_reaches_the_optional_values_nested_in_a_command(registry):
    """The review's major 2: an optional value inside an object, or one the example leaves out of an object held in a
    list, gets its hostile values too: a joint naming nothing, a typed size that does not read, a place empty or with a
    key it does not have."""
    asks = dict(hostile.variants(registry.command("sketch.line")))
    assert asks["points.0.joins = text 'Nothing99'"]["points"][0]["joins"] == "Nothing99"
    assert asks["values.length = text 'abc'"]["values"] == {"length": "abc"}
    assert asks["points.1 = an empty object"]["points"][1] == {}
    assert asks["points.1 = a key it does not have"]["points"][1]["mistyped"] == 1


def test_the_walk_names_no_path_outside_its_folder(tmp_path):
    spec = type(
        "Spec",
        (),
        {
            "id": "x.export",
            "params": {"type": "object", "properties": {"path": {"type": "string", "format": "path"}}},
            "example": {"params": {"path": "{tmp}/a.dxf"}},
        },
    )()
    paths = [params["path"] for _words, params in hostile.variants(spec) if isinstance(params, dict) and isinstance(params.get("path"), str)]
    assert len(paths) >= 7 and all(p.strip() == "" or p.startswith("{tmp}") for p in paths), paths
    asked = hostile.filled({"path": paths[0]}, str(tmp_path / "ask"))["path"]
    assert asked.startswith(str(tmp_path).replace("\\", "/") + "/ask/"), asked  # filled with the ask's own folder
    kept = json.loads(hostile.keep("x.export", "a test", {"path": "{tmp}/a.dxf"}, {"words": "w"}, tmp_path / "kept").read_text(encoding="utf-8"))
    assert kept["params"] == {"path": "{tmp}/a.dxf"}, "a kept ask keeps {tmp}, so asking it again writes only in its own folder"
