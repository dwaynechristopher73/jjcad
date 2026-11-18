"""The query API (Phase 2.5 item E7; API 1.21): four commands of class read that answer with no window, run the
typed way through ``Session.execute``: a summary of the design, a measure, a snapshot that is the state dump, and a
diff of two snapshots that lists only what changed."""

from __future__ import annotations

import json
import math

import pytest

from jjcad import api
from jjcad.api import AddFeature, CommandRefused, PluginContext, Result
from jjcad.api.sketch import Sketch
from jjcad.core import command_search, schema, state
from jjcad.core.document import Body
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.sample import sample_document
from jjcad.core.session import Session
from jjcad.core.sketch.editor import SketchEditor

QUERIES = ("query.diff", "query.measure", "query.snapshot", "query.summary")


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch", "query"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    session = Session(global_registry)
    assert session.view is None and session.ui is None, "these tests run with no window"
    yield session
    manager.unload_all()
    global_registry.clear()


def box(session, length=40.0, width=20.0, height=10.0):
    """The Phase 0 box: 40 x 20 x 10 mm with its corner at the origin."""
    session.push(AddFeature(session.document, global_registry.feature_type("Box")("Box1", {"length": length, "width": width, "height": height})))
    return session


def sketch(session):
    """Sketch1 on XY, being edited: a line L1 from the origin to (20, 0) and a circle C1 of radius 5 at its end."""
    model = Sketch({"kind": "origin", "name": "XY"})
    line = model.add_line((0.0, 0.0), (20.0, 0.0))
    circle = model.add_circle((20.0, 0.0), 5.0)
    model.add_constraint("coincident", [f"{line.id}.end", f"{circle.id}.center"])
    session.push(AddFeature(session.document, global_registry.feature_type("Sketch")("Sketch1", model.to_params())))
    editor = SketchEditor(session, session.document.features[-1])
    session.set_mode("sketch", editor)
    return editor


def box_of(item):
    return [*item["box"]["min"], *item["box"]["max"]]


def value_of(session, command_id, params=None):
    """A query's value, checked against the command's own result schema."""
    result = session.execute(command_id, params)
    assert isinstance(result, Result) and result.ok and result.error is None, result.error
    assert result.changed.to_dict() == {"added": [], "removed": [], "modified": []}, "a query changes nothing"
    spec = session.registry.command(command_id)
    assert schema.validate(result.value, spec.result) == [], f"{command_id}'s answer does not fit its result schema"
    json.dumps(result.to_dict())  # the whole answer is JSON-ready
    return result.value


def test_the_four_queries_are_read_operations_that_need_no_window_and_stay_out_of_the_search(session):
    specs = [spec for spec in session.registry.commands() if spec.owner == "query" and spec.id.startswith("query.")]  # history.list and
    assert tuple(spec.id for spec in specs) == QUERIES  # history.diff are the plugin's too (item E3b, tests/unit/test_journal.py)
    assert session.registry.validate() == []
    for spec in specs:
        assert (spec.permission, spec.kind, spec.hidden) == ("read", "operation", True), spec.id
        assert not {"view", "window", "sketch"} & set(spec.needs) and callable(spec.execute), spec.id
        assert spec.flags() == {"read_only": True, "destructive": False, "idempotent": True}
    everything = session.registry.commands()
    for typed in ("", "query", "measure", "snapshot", "summary", "inspect"):
        assert not [spec.id for spec in command_search.rank(everything, typed) if spec.owner == "query"], f"the search lists a query for {typed!r}"


def test_the_measure_of_the_phase_0_box_equals_its_analytic_volume_area_and_centre(session):
    box(session)
    value = value_of(session, "query.measure", {"handles": ["Body1"]})
    (item,) = value["items"]
    assert (item["handle"], item["kind"]) == ("Body1", "body")
    assert item["volume"] == pytest.approx(40 * 20 * 10, abs=1e-6)
    assert item["area"] == pytest.approx(2 * (40 * 20 + 40 * 10 + 20 * 10), abs=1e-6)
    assert item["centre_of_mass"] == pytest.approx([20.0, 10.0, 5.0], abs=1e-6)
    assert box_of(item) == pytest.approx([0.0, 0.0, 0.0, 40.0, 20.0, 10.0], abs=1e-12), "the box is the surfaces' own: no tolerance is added to it"
    assert value["accuracy"] == {"relative": 1e-6, "box": 1e-7} and 0.0 <= item["accuracy"]["volume"] <= 1e-6 and 0.0 <= item["accuracy"]["area"] <= 1e-6
    labels = session.undo.labels()
    assert value_of(session, "query.measure") == value, "with no handle named, every body is measured"
    assert session.undo.labels() == labels and len(labels[0]) == 1, "the measure left the undo list alone"


def test_a_face_is_measured_as_a_surface_and_a_rounded_body_within_the_accuracy_stated(session):
    session.set_document(sample_document(global_registry))  # the box with one 20 mm edge rounded at radius 2
    body, top = value_of(session, "query.measure", {"handles": ["Body1", "F:Box1:top"]})["items"]
    assert body["volume"] == pytest.approx(8000 - (4 - math.pi) * 20, rel=1e-6)
    assert box_of(body) == pytest.approx([0.0, 0.0, 0.0, 40.0, 20.0, 10.0], abs=1e-12)
    assert top["kind"] == "face" and "volume" not in top and set(top["accuracy"]) == {"area"}, "no volume was computed, so none is given an accuracy"
    assert top["area"] == pytest.approx(38 * 20, abs=1e-6) and top["centre_of_mass"] == pytest.approx([19.0, 10.0, 10.0], abs=1e-6)
    assert box_of(top) == pytest.approx([0.0, 0.0, 10.0, 38.0, 20.0, 10.0], abs=1e-12)


def test_a_measure_of_what_is_gone_or_has_no_area_is_refused_with_its_code(session):
    box(session)
    gone = session.execute("query.measure", {"handles": ["Body7"]})
    assert not gone.ok and gone.value is None
    assert (gone.error.code, gone.error.message, gone.error.ids, gone.error.params) == (
        "handle.gone",
        "Body7 is no longer in the design",
        ("Body7",),
        ("handles",),
    )
    edge = session.execute("query.measure", {"handles": ["E:Box1:front|Box1:top"]})
    assert (edge.error.code, edge.error.ids) == ("command.params.invalid", ("E:Box1:front|Box1:top",))
    assert edge.error.message == "E:Box1:front|Box1:top is an edge: a measure is taken of a body or a face."
    with pytest.raises(CommandRefused, match="Body7 is no longer in the design") as raised:
        gone.unwrap()
    assert raised.value.error == gone.error and api.error_of(raised.value) == gone.error, "the exception carries the refusal's own code"


def test_a_body_that_encloses_nothing_is_measured_as_a_surface_with_no_volume(session):
    """An opened STEP model's body can be a shell or loose faces (``jjcad/kernel/step.py``): it has an area and no
    volume, where integrating its open boundary gave a figure that moved with the origin."""
    box(session)
    face = session.document.bodies["Body1"].names.shape_of("F:Box1:top")
    session.document.bodies["Body9"] = Body("Body9", face)
    (item,) = value_of(session, "query.measure", {"handles": ["Body9"]})["items"]
    assert item["kind"] == "body" and "volume" not in item and set(item["accuracy"]) == {"area"}
    assert item["area"] == pytest.approx(40 * 20, abs=1e-6) and item["centre_of_mass"] == pytest.approx([20.0, 10.0, 10.0], abs=1e-6)
    model = value_of(session, "query.snapshot", {"model": True})["model"]["bodies"]
    assert model["Body9"]["volume"] is None and model["Body9"]["area"] == pytest.approx(800.0) and model["Body1"]["volume"] == pytest.approx(8000.0)


def test_the_snapshot_equals_the_state_dump_and_holds_the_model_only_when_asked(session):
    box(session)
    sketch(session)
    session.set_selection(["F:Box1:top"])
    dump = api.state_dump(session)
    snapshot = value_of(session, "query.snapshot")
    assert state.dumps(snapshot) == state.dumps(dump), "the snapshot is the state dump, byte for byte"
    assert set(snapshot) == {"schema", "app", "document", "mode", "selection", "undo", "sketch"} and snapshot["schema"] == "jjcad.state/1"
    assert snapshot["sketch"]["entities"]["L1"]["points"]["end"] == [20.0, 0.0] and snapshot["app"]["api"] == api.API_VERSION
    with_model = value_of(session, "query.snapshot", {"model": True})
    body = with_model.pop("model")["bodies"]["Body1"]
    assert state.dumps(with_model) == state.dumps(dump), "the model part is added beside the dump, which stays as it was"
    assert body == {
        "created_by": "Box1",
        "volume": 8000.0,
        "area": 2800.0,
        "centre_of_mass": [20.0, 10.0, 5.0],
        "box": {"min": [0.0, 0.0, 0.0], "max": [40.0, 20.0, 10.0]},
        "faces": 6,
        "edges": 12,
        "vertices": 8,
    }
    assert state.dumps(api.state_dump(session, model=True)) == state.dumps(value_of(session, "query.snapshot", {"model": True}))


def test_the_diff_of_two_snapshots_lists_only_what_changed(session):
    box(session)
    editor = sketch(session)
    before = value_of(session, "query.snapshot")
    assert value_of(session, "query.diff", {"before": before, "after": value_of(session, "query.snapshot")}) == {"added": [], "removed": [], "changed": []}
    editor.sketch.entities["L1"].start = (0.0, 5.0)
    editor.sketch.add_line((0.0, 0.0), (0.0, 30.0))
    editor.sketch.remove_constraint(next(iter(editor.sketch.constraints)))
    editor.commit("Change the sketch")
    after = value_of(session, "query.snapshot")
    diff = value_of(session, "query.diff", {"before": before, "after": after})
    assert diff["added"] == ["sketch/entities/L2", "sketch/solve/constrained/L2"]
    assert diff["removed"] == ["sketch/constraints/K1"]
    assert "sketch/entities/L1/points/start" in diff["changed"] and "sketch/entities/L1/params/start" in diff["changed"]
    assert {"undo/depth", "undo/labels", "sketch/solve/dof"} <= set(diff["changed"])
    untouched = [place for kind in diff.values() for place in kind if place.startswith(("document/features", "sketch/entities/C1", "app", "schema", "mode"))]
    assert untouched == [], "what did not change is not listed"
    back = value_of(session, "query.diff", {"before": after, "after": before})
    assert (back["added"], back["removed"], back["changed"]) == (diff["removed"], diff["added"], diff["changed"])
    refused = session.execute("query.diff", {"before": before, "after": {"schema": "other/1"}})
    assert (refused.error.code, refused.error.params) == ("command.params.invalid", ("after",))
    assert refused.error.message == "after is not a snapshot: its schema is 'other/1', not jjcad.state/1."


def test_the_diff_names_a_record_by_its_id_never_by_its_place_in_a_list():
    feature = {"name": "Box1", "type": "Box", "suppressed": False}
    before = {"document": {"features": [feature, {"name": "Fillet1", "type": "Fillet", "suppressed": False}], "parameters": []}, "selection": ["Body1"]}
    after = {
        "document": {
            "features": [{**feature, "suppressed": True}, {"name": "Sketch/1~a", "type": "Sketch", "suppressed": False}],
            "parameters": [{"name": "L", "value": 40.0}],
        },
        "selection": ["Body1", "Body2"],
    }
    assert state.diff(before, after) == {
        "added": ["document/features/Sketch~11~0a", "document/parameters/L"],
        "removed": ["document/features/Fillet1"],
        "changed": ["document/features/Box1/suppressed", "selection"],
    }
    assert state.diff(before, json.loads(json.dumps(before))) == {"added": [], "removed": [], "changed": []}
    swapped = {**before, "document": {**before["document"], "features": before["document"]["features"][::-1]}}
    assert state.diff(before, swapped) == {"added": [], "removed": [], "changed": ["document/features"]}, "the same records in another order: the list changed"
    assert state.diff({"a": 1}, {"a": 1.0, "b": None}) == {"added": ["b"], "removed": [], "changed": []}
    assert state.diff({"a": 1, "b": [0, 2]}, {"a": True, "b": [False, 2]}) == {"added": [], "removed": [], "changed": ["a", "b"]}, "true is not 1 in JSON"


def test_the_summary_names_the_features_the_bodies_and_each_sketchs_solve(session):
    box(session)
    session.document.parameters["L"] = 40
    editor = sketch(session)
    summary = value_of(session, "query.summary")
    assert summary["unit"] == "mm" and summary["modified"] is True and summary["path"] == "" and summary["view_only"] is False
    assert summary["features"] == [{"name": "Box1", "type": "Box", "suppressed": False}, {"name": "Sketch1", "type": "Sketch", "suppressed": False}]
    assert summary["bodies"] == [{"id": "Body1", "created_by": "Box1"}] and summary["parameters"] == {"user": 1, "model": 0}
    report = session.document.sketches["Sketch1"].report
    assert (
        summary["sketches"]
        == [{"name": "Sketch1", "status": "ok", "dof": report.dof, "fully_constrained": False, "entities": 2, "constraints": 1, "dimensions": 0, "profiles": 1}]
        and report.dof > 0
    )
    editor.leave()
    session.set_mode("")
    session.document.features[-1].suppressed = True
    session.document.regenerate()
    assert value_of(session, "query.summary")["sketches"] == [{"name": "Sketch1", "status": "suppressed"}]


def planted(session, **record):
    """A command of the test's own on the session's registry: ``execute`` answers the values it was given."""
    ctx = PluginContext(session.registry, "planted")
    ctx.register_command("planted.echo", "Echo", lambda session: None, enabled=record.pop("enabled", None), kind="operation", permission="read", **record)
    return session


ECHO = {
    "type": "object",
    "additionalProperties": False,
    "required": ["radius"],
    "properties": {
        "radius": {"type": "number", "format": "length", "minimum": 0.001, "description": "The radius in mm."},
        "count": {"type": "integer", "default": 3, "description": "How many."},
    },
}


def test_execute_checks_the_values_what_the_command_needs_and_answers_a_result_never_an_exception(session, caplog):
    unknown = session.execute("no.such.command")
    assert (unknown.ok, unknown.error.code, unknown.error.message) == (False, "registry.unknown", "There is no command 'no.such.command'.")
    PluginContext(session.registry, "planted").register_command("planted.button", "Button", lambda session: None, kind="ui", permission="read")
    untyped = session.execute("planted.button", {"length": 1})
    assert (untyped.error.code, untyped.error.message) == ("command.not_executable", "Button is one of the window's own controls: it runs from the window only, and has nothing to run without it.")

    planted(
        session,
        params=ECHO,
        execute=lambda ctx, params: {"got": params, "source": ctx.source, "preview": ctx.preview, "same": ctx.document is session.document},
    )
    good = session.execute("planted.echo", {"radius": 2.5}, source="mcp:claude")
    assert good.ok and good.value == {"got": {"radius": 2.5, "count": 3}, "source": "mcp:claude", "preview": False, "same": True}, (
        "a stated default is filled in"
    )
    bad = session.execute("planted.echo", {"radius": 0, "sides": 4})
    assert bad.error.code == "command.params.invalid" and bad.error.params == ("radius", "sides")
    assert bad.error.message == "Echo: radius must be at least 0.001, not 0; sides is not a parameter here."
    missing = session.execute("planted.echo", None)
    assert (missing.error.params, missing.error.message) == (("radius",), "Echo: radius is missing.")
    assert session.execute("planted.echo", {"radius": 1}, source="someone").error.code == "command.params.invalid"

    session.registry.describe_command("planted.echo", "planted", execute=lambda ctx, params: 1 / 0, params=None)
    fault = session.execute("planted.echo")
    assert (fault.error.code, fault.error.message) == ("internal.error", "JJ CAD met a fault of its own and could not finish. The log has the detail.")
    assert fault.error.detail == "ZeroDivisionError: division by zero", "what a command raises comes back as its error object"
    logged = [record for record in caplog.records if record.name == "jjcad.core.execute" and record.exc_info]
    assert len(logged) == 1 and logged[0].getMessage() == "The command planted.echo failed" and logged[0].exc_info[0] is ZeroDivisionError, (
        "the sentence says the log has the detail, so the log has the traceback"
    )

    shared = {
        "type": "object",
        "additionalProperties": False,
        "properties": {"names": {"type": "array", "items": {"type": "string"}, "default": [], "description": "Names."}},
    }
    session.registry.describe_command("planted.echo", "planted", execute=lambda ctx, params: params["names"].append("x") or len(params["names"]), params=shared)
    assert [session.execute("planted.echo").value for _ in range(2)] == [1, 1], "a command that changes its values does not change the schema's default"


@pytest.mark.parametrize(
    "record, words",
    [
        (
            {"needs": ("viewer",)},
            "Echo cannot be run: its record is not whole (planted.echo: it needs 'viewer', which is not one of design, sketch, view, window).",
        ),
        ({"params": {"type": "object", "properties": {"n": {"type": "whole"}}}}, None),
    ],
)
def test_a_command_whose_record_is_not_whole_is_refused_never_raised(session, record, words):
    planted(session, execute=lambda ctx, params: 1, **record)
    refused = session.execute("planted.echo", {"n": 1} if "params" in record else None)
    assert (refused.ok, refused.error.code) == (False, "command.record.invalid")
    assert refused.error.message == words if words else refused.error.message.startswith("Echo cannot be run: its record is not whole (planted.echo: ")


@pytest.mark.parametrize(
    "need, code, words",
    [
        ("view", "needs.view", "Echo needs the 3D view, and there is none."),
        ("window", "needs.window", "Echo needs JJ CAD's window, and there is none."),
        ("sketch", "needs.sketch", "Echo needs a sketch being edited."),
    ],
)
def test_a_command_that_needs_what_is_not_there_is_refused_with_its_code(session, need, code, words):
    ran = []
    planted(session, needs=(need,), execute=lambda ctx, params: ran.append(1), enabled=lambda session: "Not now")
    refused = session.execute("planted.echo")  # what is missing is said before "Not now": the finer code
    assert (refused.ok, refused.error.code, refused.error.message, ran) == (False, code, words, [])


def test_a_command_that_does_not_apply_right_now_is_refused_with_its_reason(session):
    ran = []
    ctx = PluginContext(session.registry, "planted")
    ctx.register_command(
        "planted.echo",
        "Echo",
        lambda session: None,
        enabled=lambda session: "Nothing is selected",
        kind="operation",
        permission="read",
        execute=lambda ctx, params: ran.append(1),
    )
    disabled = session.execute("planted.echo")
    assert (disabled.error.code, disabled.error.message, ran) == ("command.unavailable", "Nothing is selected", [])


def test_a_schema_may_hold_data_whose_keys_are_ids():
    data = {"type": "object", "format": "data", "description": "A state dump."}
    assert schema.check_schema(data) == [] and schema.validate({"L1": {"x": 1}}, data) == []
    assert schema.validate([1], data, "before") == ["before must be an object of named values, not [1]"]
    assert schema.check_schema({"type": "object", "format": "data"}) == ["the schema: is data with no description naming what it holds"]
    assert schema.check_schema({**data, "properties": {}}) == ["the schema: is data, whose keys are not fixed, and takes no properties"]
    assert schema.check_schema({"type": "string", "format": "data", "description": "A state dump."}) == [
        "the schema: has the format 'data', which goes with the type object"
    ]
