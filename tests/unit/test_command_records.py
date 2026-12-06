"""The typed command record and its export (Phase 2.5 item E1a; API 1.18): every registered command carries a
parameter schema of the subset, a version, a permission class, flags, a kind and what it needs, checked by the
registry's own validator; the registry exports as JSON that matches a golden and its own schema; ``python -m jjcad
--export-registry`` writes it with no window; a named-engine slot holds the sketch solver; the registry lists its
dialogs, marking-menu entries and panel items in public."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from jjcad import api
from jjcad.api import CommandSpec, PluginContext
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import KINDS, NEEDS, PERMISSIONS, Registry, RegistryError

REPO = Path(__file__).resolve().parents[2]
GOLDEN = REPO / "tests" / "golden" / "registry.json"
REMAKE = "if the change is meant, remake it with an empty data folder: set JJCAD_DATA_DIR to a new folder, then `python -m jjcad --export-registry tests/golden/registry.json`, and say so in the commit"


@pytest.fixture(scope="module")
def registry():
    """The six built-in plugins on a registry of their own, as a launch loads them (no user plugin)."""
    registry = Registry()
    manager = PluginManager(registry)
    assert sorted(p.plugin.name for p in manager.discover_builtin()) == ["design", "mcp", "query", "shell", "sketch", "solid", "viewer"]  # mcp: item E8
    yield registry
    manager.unload_all()


EXPORT_LIMIT_S, EXPORT_LIMIT_CI_S = 10.0, 30.0  # the SPEC's ten seconds on this PC; a hosted runner's own tier


def judged(first: float, second: float, limit: float) -> bool:
    """Whether the faster of two timings of the same work is within the limit (decision 168)."""
    return min(first, second) < limit


def test_the_exports_time_is_judged_on_the_faster_of_two_runs():
    assert judged(14.0, 1.2, 10.0) and judged(1.2, 14.0, 10.0), "one slow sample fails nothing"
    assert not judged(11.0, 12.0, 10.0) and judged(11.0, 12.0, 30.0)


def planted(**record) -> Registry:
    registry = Registry()
    ctx = PluginContext(registry, "planted")
    ctx.register_command("planted.command", "Planted", lambda session: None, **record)
    return registry


WHOLE = {"permission": "edit", "kind": "operation", "needs": ("design",)}


def test_every_built_in_command_carries_a_version_a_kind_a_class_and_what_it_needs(registry):
    assert registry.validate() == []
    specs = registry.commands()
    assert len(specs) >= 126
    for spec in specs:
        assert spec.version >= 1 and spec.kind in KINDS and spec.permission in PERMISSIONS and set(spec.needs) <= set(NEEDS), spec.id
    assert planted().validate() == [
        "planted.command: it has no kind (operation or ui)",
        "planted.command: it has no permission class (read, edit, destructive, external, machine)",
    ]
    assert planted(kind="operation", permission="edit", needs=("design", "paper"), version=0).validate() == [
        "planted.command: its version is 0, not a whole number from 1",
        "planted.command: it needs 'paper', which is not one of design, sketch, view, window",
    ]
    assert planted(kind="tool", permission="write").validate() == [
        "planted.command: its kind is 'tool', not operation or ui",
        "planted.command: its permission class is 'write', not one of read, edit, destructive, external, machine",
    ]


def test_every_commands_schema_uses_only_the_subset_and_says_its_units(registry):
    """A schema keyword outside the subset is refused by name; a parameter's description carries its unit, because
    a tool host may drop the range keywords."""
    for spec in registry.commands():
        assert api.check_schema(spec.record()["params"]) == [] and api.check_schema(spec.record()["result"]) == [], spec.id
    radius = {"type": "number", "format": "length", "minimum": 0.001, "description": "The radius in mm, above 0, or an expression."}
    assert planted(**WHOLE, params={"type": "object", "properties": {"radius": radius}, "additionalProperties": False}).validate() == []
    bad = {"type": "object", "properties": {"name": {"type": "string", "pattern": "^[a-z]+$", "description": "A name."}}, "additionalProperties": False}
    assert planted(**WHOLE, params=bad).validate() == ["planted.command: params.name: uses 'pattern', which is outside the subset JJ CAD checks (decision 188)"]
    unit = {
        "type": "object",
        "properties": {
            "radius": {**radius, "description": "The radius."},
            "turn": {"type": "number", "format": "angle", "description": "How far."},
            "n": {"type": "integer"},
        },
        "additionalProperties": False,
    }
    assert planted(**WHOLE, params=unit).validate() == [
        "planted.command: its parameter radius is a length whose description does not name its unit (mm)",
        "planted.command: its parameter turn is an angle whose description does not name its unit (degrees)",
        "planted.command: its parameter n has no description (a tool host may drop the range keywords, so the words carry the unit and range)",
    ]
    assert planted(**WHOLE, params={"type": "array", "items": {"type": "number"}}).validate() == [
        "planted.command: its params are not an object of named values"
    ]
    hidden = {"type": "object", "format": "schema", "properties": {"name": {"type": "string", "pattern": "^a", "description": "A name."}}}
    assert planted(**WHOLE, params=hidden).validate() == ["planted.command: params: has the format 'schema', which only the registry's own export uses"]
    words = {
        "type": "object",
        "properties": {"gap": {"type": "number", "format": "length", "description": "A comma-separated command."}},
        "additionalProperties": False,
    }
    assert planted(**WHOLE, params=words).validate() == ["planted.command: its parameter gap is a length whose description does not name its unit (mm)"]


def test_the_flags_follow_the_class_unless_stated(registry):
    def flags(**record):
        return CommandSpec("a.b", "A", lambda session: None, **record).flags()

    assert flags(permission="read") == {"read_only": True, "destructive": False, "idempotent": True}
    assert flags(permission="edit") == {"read_only": False, "destructive": False, "idempotent": False}
    assert flags(permission="destructive") == {"read_only": False, "destructive": True, "idempotent": False}
    assert flags(permission="machine")["destructive"] is True
    assert flags(permission="external", idempotent=True) == {"read_only": False, "destructive": False, "idempotent": True}
    assert flags(permission="read", idempotent=False)["idempotent"] is False
    assert planted(**WHOLE, read_only=True).validate() == ["planted.command: it is marked read-only but its class is edit"]
    assert planted(kind="operation", permission="destructive", destructive=False).validate() == [
        "planted.command: it is marked not destructive but its class is destructive"
    ]
    assert planted(kind="operation", permission="read", read_only=False).validate() == ["planted.command: it is marked not read-only but its class is read"]
    with pytest.raises(TypeError, match="colour is not part of a command's record"):
        planted(**WHOLE, colour="red")
    by_id = {spec.id: spec for spec in registry.commands()}
    assert by_id["file.new"].flags()["destructive"] and by_id["file.save"].flags() == {"read_only": False, "destructive": False, "idempotent": True}
    assert by_id["view.top"].flags()["read_only"] and not by_id["view.show_browser"].flags()["idempotent"]


def test_the_registrys_export_equals_its_golden_and_passes_its_own_schema_check(registry):
    data = api.registry_json(registry)
    assert Registry.check_export(data) == []
    assert data["schema"] == "jjcad.registry/1" and data["api"] == api.API_VERSION
    assert [e["code"] for e in data["errors"]] == sorted(api.ERROR_CODES), "the catalogue of error codes (item E6a), sorted"
    assert [c["id"] for c in data["commands"]] == sorted(c["id"] for c in data["commands"])
    assert Registry.dumps(data) == Registry.dumps(api.registry_json(registry)), "the same registry gives the same bytes"
    assert GOLDEN.exists(), f"{GOLDEN.relative_to(REPO).as_posix()} is missing; {REMAKE}"
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    changed = sorted({c["id"] for c in data["commands"] if c not in golden["commands"]} | {c["id"] for c in golden["commands"] if c not in data["commands"]})
    assert data == golden, f"the registry's export differs from its golden at {', '.join(changed) or 'its head'}; {REMAKE}"
    broken = json.loads(json.dumps(data))
    broken["commands"][0]["permission"] = "write"
    del broken["commands"][1]["kind"]
    broken["commands"][2]["params"] = {"type": "object", "properties": {}, "additionalProperties": True}
    assert Registry.check_export(broken) == [
        "commands[0].permission must be one of 'read', 'edit', 'destructive', 'external', 'machine', not 'write'",
        "commands[1].kind is missing",
        "commands[2].params: is an object without additionalProperties false",
    ]


@pytest.mark.timing
def test_python_m_jjcad_export_registry_writes_the_golden_with_no_window(tmp_path):
    """In a subprocess, on a data folder of its own (so no user plugin is loaded): the JSON on standard output and
    in a named file, exit 0, within ten seconds, and no QApplication made."""
    env = {**os.environ, "JJCAD_DATA_DIR": str(tmp_path / "data")}
    start = time.perf_counter()
    proc = subprocess.run([sys.executable, "-m", "jjcad", "--export-registry"], cwd=REPO, env=env, capture_output=True, timeout=60)
    first = time.perf_counter() - start
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")[-600:]
    assert proc.stdout.decode("utf-8") == GOLDEN.read_text(encoding="utf-8"), f"the written export differs from the golden; {REMAKE}"
    target = tmp_path / "registry.json"
    script = (
        "import sys\n"
        "from jjcad.__main__ import main\n"
        f"code = main(['jjcad', '--export-registry', r'{target}'])\n"
        "from PySide6.QtCore import QCoreApplication\n"
        "sys.exit(code or (3 if QCoreApplication.instance() is not None else 0))\n"
    )
    start = time.perf_counter()
    proc = subprocess.run([sys.executable, "-c", script], cwd=REPO, env=env, capture_output=True, timeout=60)
    second = time.perf_counter() - start
    assert proc.returncode == 0, "the export made a Qt application" if proc.returncode == 3 else proc.stderr.decode("utf-8", "replace")[-600:]
    # The faster of the two runs is judged (decision 168), on the headless tier's own limit on a hosted runner.
    limit = EXPORT_LIMIT_CI_S if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI") else EXPORT_LIMIT_S
    print(f"python -m jjcad --export-registry: {first:.2f} s and {second:.2f} s; the faster {min(first, second):.2f} s against {limit} s")
    assert judged(first, second, limit), f"the export took {min(first, second):.1f} s at its faster, over {limit} s"
    assert target.read_bytes() == GOLDEN.read_bytes().replace(b"\r\n", b"\n") and proc.stdout == b""


def test_a_table_gives_a_plugins_commands_their_records_and_never_outlives_a_command():
    registry = Registry()
    ctx = PluginContext(registry, "mine")
    ctx.register_command("mine.one", "One", lambda session: None)
    ctx.register_command("mine.two", "Two", lambda session: None, permission="read", kind="ui", needs=("window",))
    ctx.describe_commands({"mine.one": api.command_record("operation", "edit", "design", "sketch", version=2)})
    one, two = registry.command("mine.one"), registry.command("mine.two")
    assert (one.kind, one.permission, one.needs, one.version) == ("operation", "edit", ("design", "sketch"), 2)
    assert (two.kind, two.permission, two.needs) == ("ui", "read", ("window",)) and registry.validate() == []
    with pytest.raises(RegistryError, match="Unknown command 'mine.gone'"):
        ctx.describe_commands({"mine.gone": api.command_record("ui", "read")})
    with pytest.raises(ValueError, match="registered by 'mine', not 'other'"):
        PluginContext(registry, "other").describe_commands({"mine.one": api.command_record("ui", "read")})
    with pytest.raises(ValueError, match="colour is not part of a command's record"):
        ctx.describe_commands({"mine.one": {"colour": "red"}})


def test_the_engine_slot_holds_the_sketch_solver_first(registry):
    assert registry.engines("sketch_solver") == ["planegcs"]
    assert registry.engine("sketch_solver").name == "planegcs" and registry.engine("sketch_solver", "planegcs").name == "planegcs"
    assert registry.engine("sketch_solver") is not registry.engine("sketch_solver"), "each call makes a new engine"
    with pytest.raises(RegistryError, match="No slicer engine is registered"):
        registry.engine("slicer")
    with pytest.raises(RegistryError, match="No sketch_solver engine named 'other' is registered"):
        registry.engine("sketch_solver", "other")
    own = Registry()
    PluginContext(own, "first").register_engine("nester", "rows", lambda: "rows")
    PluginContext(own, "second").register_engine("nester", "sparrow", lambda: "sparrow")
    assert own.engines("nester") == ["rows", "sparrow"] and own.engine("nester") == "rows" and own.engine("nester", "sparrow") == "sparrow"
    with pytest.raises(ValueError, match="already registered by 'first'"):
        PluginContext(own, "second").register_engine("nester", "rows", lambda: "other")
    own.unregister_owner("first")
    assert own.engines("nester") == ["sparrow"] and own.owners() == {"second"}


def test_the_registry_lists_its_dialogs_marking_menu_entries_and_panel_items_and_kb_gen_reads_no_private_field(registry):
    dialogs = registry.command_dialogs()
    assert [d.command_id for d in dialogs] == sorted(d.command_id for d in dialogs) and len(dialogs) >= 17
    assert all(registry.command_dialog(d.command_id) is d for d in dialogs)
    entries = registry.marking_menu_entries()
    assert entries == list(registry._marking_menu.values()) and len(entries) >= 8 and all(registry.has_command(e.command_id) for e in entries)
    assert registry.all_panel_items() == registry._panel_items and registry.all_panel_items() is not registry._panel_items
    groups = registry.tool_subtype_groups()
    assert groups == sorted(groups) and groups and all(registry.tool_subtypes(group) for group in groups)
    source = (REPO / "tools" / "kb_gen.py").read_text(encoding="utf-8")
    private = [line.strip() for line in source.splitlines() if "registry._" in line.replace("registry.__name__", "") or "reg._" in line]
    assert private == [], f"tools/kb_gen.py reads the registry's private fields: {private}"


# How a read operation is called when its callback takes more than the session: {command id: the other arguments}.
READ_CALLS: dict[str, tuple] = {}


def test_no_read_operation_changes_the_design_the_undo_list_or_the_preferences(registry):
    """A command of class read changes nothing but the view, the selection and the window's own layout: every read
    operation is run with no window on the sample with a sketch (a refusal is fine: most need a view), and the saved
    form, the changed mark, the undo list and the preferences must be as they were. An operation whose callback
    takes more than the session needs its arguments in READ_CALLS, so none is skipped in silence."""
    import inspect

    from jjcad.api import AddFeature, Session
    from jjcad.api.sketch import Sketch
    from jjcad.core.sample import sample_document

    session = Session(registry)
    session.set_document(sample_document(registry))
    sketch = Sketch({"kind": "origin", "name": "XY"})
    sketch.add_line((0.0, 0.0), (20.0, 0.0))
    session.push(AddFeature(session.document, registry.feature_type("Sketch")("Sketch1", sketch.to_params())))

    def state():
        return (
            json.dumps(session.document.serialize(), sort_keys=True),
            bool(session.dirty),
            session.undo.labels(),
            dict(session.preferences.values) if hasattr(session.preferences, "values") else repr(vars(session.preferences)),
        )

    ran = []
    for spec in registry.commands():
        if spec.permission != "read" or spec.kind != "operation":
            continue
        more = [
            p
            for p in list(inspect.signature(spec.callback).parameters.values())[1:]
            if p.default is p.empty and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
        ]
        assert not more or spec.id in READ_CALLS, f"{spec.id} takes more than the session ({', '.join(p.name for p in more)}): give its arguments in READ_CALLS"
        before = state()
        try:
            spec.callback(session, *READ_CALLS.get(spec.id, ()))
        except Exception:  # noqa: BLE001 - a refusal with no view is fine; what it changed is what is judged
            pass
        assert state() == before, f"{spec.id} is classed read but changed the design, its changed mark, the undo list or the preferences"
        ran.append(spec.id)
    assert "select.clear" in ran and "view.top" in ran and len(ran) >= 14


def test_a_command_that_saves_something_is_not_classed_read(registry):
    """The two rows the first review found: Show Dimensions writes the sketch's saved ``show_dimensions_outside`` and
    marks the design changed; Grid Settings' OK writes three preferences that change what Snap to grid snaps to."""
    by_id = {spec.id: spec for spec in registry.commands()}
    assert (by_id["sketch.show_dimensions"].kind, by_id["sketch.show_dimensions"].permission, by_id["sketch.show_dimensions"].needs) == (
        "operation",
        "edit",
        ("design",),
    )
    assert (by_id["view.grid_settings"].kind, by_id["view.grid_settings"].permission) == ("ui", "edit")
    # since item E5a Create Sketch's plane is picked in the view by its collector, and the typed form needs no view
    assert by_id["sketch.create"].collects == "view" and "view" not in by_id["sketch.create"].needs and "sketch" in by_id["view.sketch_palette"].needs
