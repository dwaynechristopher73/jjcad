"""Phase 2.5 item E5a: New, Open, Save, the units, the user and model parameters, a feature's removal and suppression,
Undo, Redo, and a sketch's create, edit and finish are typed operations that run with no window and give the window's
result. Each test here runs them the typed way (``Session.execute``) on a session with no window and the six built-in
plugins; the window's own tests (``tests/ui``) and the replay-parity check compare the two."""

from __future__ import annotations

import json

import pytest

from jjcad.core.fileformat import load, save
from jjcad.core.document import Document
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.plugins.shell import file_commands


@pytest.fixture(scope="module")
def registry():
    """The process's own registry, which a launch loads and a design file is read with (item E8d)."""
    global_registry.clear()
    manager = PluginManager(global_registry)
    assert len(manager.discover_builtin()) == 7  # the MCP add-on the seventh (item E8)
    yield global_registry
    manager.unload_all()
    global_registry.clear()


@pytest.fixture
def session(registry):
    return Session(registry)


def ok(result):
    assert result.ok, result.error
    return result.value


def lines(session):
    return [line for line in session.journal.lines() if "journal" not in line]


def test_parameters_set_with_a_number_leaves_the_same_value_written_in_the_rows_own_unit(session):
    """P66 (decision 274): Fusion's ``Parameter.value`` "will set/reset the expression value for this parameter"; a
    number given in database units leaves the equivalent expression in the row's own unit, not millimetres."""
    ok(session.execute("parameters.set", {"name": "w", "expression": "1 in", "unit": "in"}))
    answer = ok(session.execute("parameters.set", {"name": "w", "value": 50.8}))
    assert (answer["expression"], answer["unit"], answer["value"]) == ("2 in", "in", pytest.approx(50.8))
    assert session.document.parameters["w"]["expr"] == "2 in"
    ok(session.execute("parameters.set", {"name": "a", "value": 30.0, "unit": "deg"}))
    ok(session.execute("parameters.set", {"name": "n", "value": 5.0, "unit": ""}))
    assert (session.document.parameters["a"]["expr"], session.document.parameters["n"]["expr"]) == ("30 deg", "5")
    session.execute("document.units", {"unit": "in"}).unwrap()
    ok(session.execute("parameters.set", {"name": "fresh", "value": 25.4}))  # a new row starts in the design's unit
    assert session.document.parameters["fresh"]["expr"] == "1 in"
    both = session.execute("parameters.set", {"name": "w", "value": 1.0, "expression": "3 in"})
    assert not both.ok and both.error.code == "command.params.invalid" and both.error.params == ("expression", "value")
    text = session.execute("parameters.set", {"name": "t", "expression": "'Hi'", "unit": "text"})
    assert text.ok and not session.execute("parameters.set", {"name": "t", "value": 2.0}).ok
    # a value no nine places write exactly is written in full, so the row holds the value given (the review's note 9)
    ok(session.execute("parameters.set", {"name": "f", "value": 50.8, "unit": "ft"}))
    assert session.document.parameters["f"]["expr"] == "0.16666666666666666 ft" and session.document.parameters["f"]["value"] == pytest.approx(50.8, abs=1e-12)


def test_a_dimension_rename_and_delete_run_through_the_parameters_operations(session):
    """The Parameters dialog's other cells: a dimension's expression (and a number for it in the design's unit), a
    comment alone, a rename that every expression follows, a delete refused while something reads the row."""
    ok(session.execute("sketch.create", {"plane": "XY"}))
    editor = session.active_sketch
    first = editor.sketch.add_line((0.0, 0.0), (40.0, 0.0)).id  # a line and its length as the Line and Dimension tools make them (E5b, E5c)
    editor.commit("Line")
    editor.add_dimension("distance", [f"{first}.start", f"{first}.end"], text_offset=(0.0, 8.0))
    ok(session.execute("sketch.finish", {}))
    ok(session.execute("parameters.set", {"name": "L", "expression": "30 mm"}))
    ok(session.execute("parameters.set", {"name": "d1", "expression": "L + 5 mm"}))
    assert ok(session.execute("parameters.set", {"name": "d1", "value": 50.8}))["expression"] == "50.8 mm"
    ok(session.execute("parameters.set", {"name": "d1", "comment": "the side"}))
    model = next(m for m in session.document.model_parameters() if m.name == "d1")
    assert (model.expr, model.comment, model.value) == ("50.8 mm", "the side", pytest.approx(50.8))
    refused = session.execute("parameters.set", {"name": "d1", "expression": "2", "unit": "in"})
    assert not refused.ok and refused.error.params == ("unit",)
    ok(session.execute("parameters.set", {"name": "d1", "expression": "L"}))
    ok(session.execute("parameters.rename", {"name": "L", "new_name": "Side"}))
    assert "Side" in session.document.parameters and next(m for m in session.document.model_parameters() if m.name == "d1").expr == "Side"
    used = session.execute("parameters.delete", {"name": "Side"})
    assert not used.ok and used.error.code == "expression.invalid" and "used by" in used.error.message
    ok(session.execute("parameters.set", {"name": "spare", "expression": "2 mm"}))
    ok(session.execute("parameters.delete", {"name": "spare"}))
    assert "spare" not in session.document.parameters


def test_a_transaction_that_sets_show_dimensions_and_then_fails_puts_it_back(session):
    """Show Dimensions changes a saved value with no undo step (Ctrl+Z still never sees it): a transaction that sets
    it and then fails, and a preview, put it back and leave the design unchanged; one that is kept keeps it."""
    ok(session.execute("sketch.create", {"plane": "XY"}))
    ok(session.execute("sketch.finish", {}))
    session.dirty = False
    feature = session.document.features[-1]

    def shown() -> bool:
        return bool(feature.params.get("options", {}).get("show_dimensions_outside", False))

    with session.transaction("Show, then fail") as step:
        ok(session.execute("sketch.show_dimensions", {"sketch": feature.name, "shown": True}))
        assert shown()
        session.execute("parameters.set", {"name": "1bad", "expression": "2"})  # a name that is no name: refused
    assert not step.ok and not shown() and not session.dirty
    preview = session.execute("sketch.show_dimensions", {"sketch": feature.name, "shown": True}, preview=True)
    assert preview.ok and not shown() and not session.dirty
    depth = session.undo.depth
    ok(session.execute("sketch.show_dimensions", {"sketch": feature.name, "shown": True}))
    assert shown() and session.dirty and session.undo.depth == depth, "kept, with no undo step of its own"
    ok(session.execute("sketch.edit", {"sketch": feature.name}))
    with session.transaction("Inside the open sketch") as step:
        ok(session.execute("sketch.show_dimensions", {"sketch": feature.name, "shown": False}))
        assert not shown() and session.active_sketch.option("show_dimensions_outside") is False
        step.fail(session.execute("parameters.set", {"name": "1bad", "expression": "2"}).error)
    assert shown() and session.active_sketch.option("show_dimensions_outside") is True


def test_a_taken_back_show_dimensions_leaves_an_earlier_step_on_the_same_sketch_undone(session):
    """The review's blocker 2: a put-back restores the one option on the params as the rollback left them, never a
    snapshot of the whole params, so an earlier step of the transaction on the same sketch (a dimension's value) stays
    undone; with the sketch closed, as a preview, and with it open."""
    ok(session.execute("sketch.create", {"plane": "XY"}))
    editor = session.active_sketch
    line = editor.sketch.add_line((0.0, 0.0), (40.0, 0.0)).id
    editor.commit("Line")
    editor.add_dimension("distance", [f"{line}.start", f"{line}.end"], text_offset=(0.0, 8.0))
    ok(session.execute("sketch.finish", {}))
    saved = json.dumps(session.document.serialize(), sort_keys=True)

    def steps(open_sketch: bool) -> list:
        return [
            ("parameters.set", {"name": "d1", "expression": "30 mm"}),
            ("sketch.show_dimensions", {"sketch": "Sketch1", "shown": not open_sketch}),
            ("parameters.set", {"name": "1bad", "expression": "2"}),
        ]

    assert not session.batch("Fails", steps(False)).ok
    assert json.dumps(session.document.serialize(), sort_keys=True) == saved, "d1 back at 40 mm and the option off"
    assert session.batch("Preview", steps(False)[:2], preview=True).ok
    assert json.dumps(session.document.serialize(), sort_keys=True) == saved
    ok(session.execute("sketch.edit", {"sketch": "Sketch1"}))
    ok(session.execute("sketch.show_dimensions", {"sketch": "Sketch1", "shown": True}))
    opened = json.dumps(session.document.serialize(), sort_keys=True)
    assert not session.batch("Fails open", steps(True)).ok
    assert json.dumps(session.document.serialize(), sort_keys=True) == opened and session.active_sketch.option("show_dimensions_outside") is True
    # an option set on the open sketch, then the sketch left, taken back: the sketch opened again reads the option as
    # put back, and a commit keeps it (round 2, blocker 2)
    for preview in (True, False):
        steps_left = [("sketch.show_dimensions", {"sketch": "Sketch1", "shown": False}), ("sketch.finish", {})]
        session.batch("Then leave", steps_left if preview else [*steps_left, steps(True)[2]], preview=preview)
        assert session.mode == "sketch" and session.active_sketch.option("show_dimensions_outside") is True
        session.active_sketch.commit("Keep")
        assert session.document.features[0].params["options"]["show_dimensions_outside"] is True


def test_a_taken_back_create_edit_or_finish_leaves_the_open_sketch_as_it_was(session):
    """The review's blocker 1: which sketch is open is no undo step's, so a preview or a failed batch of Create, Edit
    or Finish Sketch puts it back; the state dump, which holds the mode and the open sketch, is byte for byte as it
    was."""
    from jjcad import api

    def dump() -> str:
        return json.dumps(api.state_dump(session), sort_keys=True)

    fail = ("parameters.set", {"name": "1bad", "expression": "2"})
    ok(session.execute("sketch.create", {"plane": "XZ"}))
    ok(session.execute("sketch.finish", {}))
    for open_one in (None, "Sketch1"):  # from the model, and from inside another sketch
        if open_one:
            ok(session.execute("sketch.edit", {"sketch": open_one}))
        before = dump()
        for step in (("sketch.create", {"plane": "XY"}), ("sketch.edit", {"sketch": "Sketch1"}), ("sketch.finish", {})):
            if step[0] == "sketch.finish" and not open_one:
                continue
            assert session.execute(*step, preview=True).ok, step
            assert dump() == before, f"a preview of {step[0]} left the open sketch changed"
            assert not session.batch("Fails", [step, fail]).ok
            assert dump() == before, f"a failed batch holding {step[0]} left the open sketch changed"
    assert [f.name for f in session.document.features] == ["Sketch1"] and session.active_sketch.feature is session.document.features[0]


def test_a_previewed_batch_that_opens_or_leaves_a_sketch_gives_what_its_commit_gives(session):
    """The review's round 3 (decision 323), a blocker: a preview is the exact result (E3a), so a step after Create,
    Edit or Finish Sketch in a previewed batch sees open the sketch its commit would see; the preview answers ok with
    the changed ids of the commit that follows, and the very editor that was open comes back, still hearing the
    session."""
    from jjcad import api

    def dump() -> str:
        return json.dumps(api.state_dump(session), sort_keys=True)

    # A, from the model: Create, then Finish; the editor a preview opened stops hearing the session (round 4, a note)
    made = [("sketch.create", {"plane": "XY"}), ("sketch.finish", {})]
    before, listeners = dump(), len(session._listeners)
    preview = session.batch("Made", made, preview=True)
    assert preview.ok, preview.error
    assert dump() == before and session.mode == "" and len(session._listeners) == listeners
    kept = session.batch("Made", made)
    assert kept.ok and kept.changed == preview.changed and session.mode == ""
    # Edit, then Finish, from the model
    edited, before, listeners = [("sketch.edit", {"sketch": "Sketch1"}), ("sketch.finish", {})], dump(), len(session._listeners)
    preview = session.batch("Edited", edited, preview=True)
    assert preview.ok, preview.error
    assert dump() == before and len(session._listeners) == listeners
    kept = session.batch("Edited", edited)
    assert kept.ok and kept.changed == preview.changed
    # Edit Sketch on the sketch already open keeps its editor, as the window's controller does, previewed or not
    ok(session.execute("sketch.edit", {"sketch": "Sketch1"}))
    editor = session.active_sketch
    with session.transaction("Again", preview=True):
        ok(session.execute("sketch.edit", {"sketch": "Sketch1"}))
        assert session.active_sketch is editor, "a preview's Edit of the open sketch kept its editor"
    ok(session.execute("sketch.edit", {"sketch": "Sketch1"}))
    assert session.active_sketch is editor, "Edit of the open sketch kept its editor"
    ok(session.execute("sketch.finish", {}))
    # B, inside Sketch1: Finish, then delete it
    ok(session.execute("sketch.edit", {"sketch": "Sketch1"}))
    editor, before = session.active_sketch, dump()
    gone = [("sketch.finish", {}), ("feature.delete", {"name": "Sketch1"})]
    preview = session.batch("Gone", gone, preview=True)
    assert preview.ok, preview.error
    assert session.active_sketch is editor and dump() == before
    line = editor.sketch.add_line((0.0, 0.0), (40.0, 0.0)).id
    editor.commit("Line")
    session.do_undo()
    assert line not in editor.sketch.entities, "the editor put back still hears the session: an undo reaches its working copy"
    kept = session.batch("Gone", gone)
    assert kept.ok and kept.changed == preview.changed and session.mode == "" and not session.document.features


def test_a_run_on_given_values_is_not_what_repeat_last_repeats(session):
    """The review's major 3: a collector ends in ``invoke(id, values)``, which is not the person starting a command,
    so Repeat Last still repeats the command they started (a Line before Change Parameters' cell; the tool whose key
    started Create Sketch's pick); a command started with no values is remembered as before."""
    ok(session.execute("sketch.create", {"plane": "XY"}))
    ok(session.execute("sketch.finish", {}))
    session.last_command = "sketch.line"
    session.invoke("parameters.set", {"name": "w", "expression": "3 mm"})
    session.invoke("sketch.edit", {"sketch": "Sketch1"})
    session.invoke("sketch.finish", {})
    assert session.last_command == "sketch.line"
    session.invoke("solid.box")
    assert session.last_command == "solid.box"


def test_new_open_save_and_save_as_run_with_no_window(session, tmp_path):
    """The file operations with no window: Save As adds .jjcad to the path it writes; Save needs a file; New and Open
    are destructive, refused with nobody to ask while there are unsaved changes; Save As over another existing file
    is refused with nobody to ask, judged on the name with .jjcad added (decision 307 (b), S54)."""
    ok(session.execute("parameters.set", {"name": "w", "expression": "12 mm"}))
    no_file = session.execute("file.save", {})
    assert not no_file.ok and no_file.error.code == "file.no_path" and [fix.command for fix in no_file.error.fixes] == ["file.save_as"]
    refused = session.execute("file.new", {})
    assert not refused.ok and refused.error.code == "permission.needs_person", "unsaved changes, and nobody at the window"
    assert ok(session.execute("file.save_as", {"path": str(tmp_path / "part")})) == {"path": str(tmp_path / "part.jjcad"), "problem": ""}
    assert session.document.path == str(tmp_path / "part.jjcad") and not session.dirty
    assert load(tmp_path / "part.jjcad").parameters["w"]["expr"] == "12 mm"
    ok(session.execute("parameters.set", {"name": "w", "expression": "14 mm"}))
    assert ok(session.execute("file.save", {})) == {"path": str(tmp_path / "part.jjcad"), "problem": ""}
    save(Document(), tmp_path / "other.jjcad")
    over = session.execute("file.save_as", {"path": str(tmp_path / "other")})
    assert not over.ok and over.error.code == "permission.needs_person" and over.error.params == ("path",)
    assert ok(session.execute("file.new", {})) == {"unit": "mm"}
    assert session.document.parameters == {} and session.document.path is None
    opened = ok(session.execute("file.open", {"path": str(tmp_path / "part.jjcad")}))
    assert opened == {"path": str(tmp_path / "part.jjcad"), "view_only": False, "unit": "mm", "message": ""}
    assert session.document.parameters["w"]["expr"] == "14 mm"
    missing = session.execute("file.open", {"path": str(tmp_path / "gone.jjcad")})
    assert not missing.ok and missing.error.code == "file.format" and missing.error.message == "Could not open gone.jjcad: there is no such file."
    drawing = session.execute("file.open", {"path": str(tmp_path / "plan.dxf")})
    assert not drawing.ok and drawing.error.code == "file.format" and drawing.error.params == ("path",)


def test_a_new_designs_record_starts_with_new_and_replays(session, registry):
    """New's own line is the new design's first (S41 (e)); its header says the design began new, so a replay passes
    over the line and the record replays whole."""
    from jjcad.core import journal

    ok(session.execute("file.new", {}))
    ok(session.execute("parameters.set", {"name": "w", "expression": "3 mm"}))
    record = session.journal.lines()
    assert [line.get("command") for line in record[1:]] == ["file.new", "parameters.set"]
    assert journal.why_not(record, registry) == ""
    replica = Session(registry)
    assert journal.replay(replica, record).done == 1 and replica.document.parameters["w"]["expr"] == "3 mm"


def test_undo_and_redo_run_through_execute_outside_a_transaction(session):
    """Undo and Redo are typed operations; they move along the undo list, so they run outside any transaction, and
    their line in the record names the step and who asked."""
    ok(session.execute("parameters.set", {"name": "w", "expression": "3 mm"}))
    assert ok(session.execute("edit.undo", {}, source="script")) == {"label": "Set w"}
    assert "w" not in session.document.parameters
    undo_line = lines(session)[-1]
    assert (undo_line["command"], undo_line["source"], undo_line["undoes"]) == ("edit.undo", "script", 1)
    assert ok(session.execute("edit.redo", {})) == {"label": "Set w"} and "w" in session.document.parameters
    assert [line["command"] for line in lines(session)] == ["parameters.set", "edit.undo", "edit.redo"], "one line each"
    with session.transaction("Hold") as step:
        inside = session.execute("edit.undo", {})
    assert not inside.ok and inside.error.code == "transaction.not_allowed" and not step.ok
    assert "w" in session.document.parameters
    nothing = Session(session.registry).execute("edit.undo", {})
    assert not nothing.ok and nothing.error.code == "command.unavailable" and nothing.error.message == "Nothing to undo"


def test_change_active_units_and_its_default_run_with_no_window(session):
    """Change Active Units: the design's unit as one undo step; Set as Default a preference Undo never sees, which a
    preview puts back."""
    default = session.default_design_unit().value
    other = "in" if default != "in" else "cm"
    preview = session.execute("document.units", {"unit": other, "set_default": True}, preview=True)
    assert preview.ok and session.document.display_unit.value == "mm" and session.default_design_unit().value == default
    assert ok(session.execute("document.units", {"unit": "in"})) == {"unit": "in", "default": default, "problem": ""}
    assert session.undo.labels()[0][-1] == "Change Active Units to in"
    ok(session.execute("edit.undo", {}))
    assert session.document.display_unit.value == "mm"
    assert ok(session.execute("document.units", {"unit": other, "set_default": True})) == {"unit": other, "default": other, "problem": ""}
    assert session.new_document().display_unit.value == other, "kept: a new design starts in it"


def test_create_edit_and_finish_a_sketch_with_no_window(session):
    """Create Sketch on a plane given by name, then Finish and Edit Sketch, with no window: the session's mode and
    the design are what the window's give; a face that is not there is refused before anything changes."""
    assert ok(session.execute("sketch.create", {"plane": "XZ"})) == {"name": "Sketch1"}
    assert session.mode == "sketch" and session.active_sketch.name == "Sketch1"
    assert session.document.features[-1].params["plane"] == {"kind": "origin", "name": "XZ"}
    assert ok(session.execute("sketch.finish", {})) == {"name": "Sketch1"} and session.mode == ""
    assert ok(session.execute("sketch.edit", {"sketch": "Sketch1"})) == {"name": "Sketch1"} and session.mode == "sketch"
    ok(session.execute("sketch.create", {"plane": "XY"}))
    assert session.active_sketch.name == "Sketch2", "the open sketch is finished first"
    ok(session.execute("sketch.finish", {}))
    depth = session.undo.depth
    for plane, code in (("F:Box9:top", "sketch.refused"), ("YX", "handle.invalid")):
        refused = session.execute("sketch.create", {"plane": plane})
        assert not refused.ok and refused.error.code == code, refused.error
    assert session.undo.depth == depth and [f.name for f in session.document.features] == ["Sketch1", "Sketch2"]
    gone = session.execute("sketch.edit", {"sketch": "Nope"})
    assert not gone.ok and gone.error.code == "command.unavailable"


def test_a_feature_is_deleted_and_suppressed_with_no_window(session):
    """A feature's removal and suppression: each one undo step, the design rebuilt without it."""
    ok(session.execute("solid.box", {}))
    assert list(session.document.bodies) == ["Body1"]
    assert ok(session.execute("feature.suppress", {"name": "Box1"})) == {"name": "Box1", "suppressed": True}
    assert session.document.bodies == {} and session.document.features[0].suppressed
    depth = session.undo.depth
    ok(session.execute("feature.suppress", {"name": "Box1"}))
    assert session.undo.depth == depth, "suppressed already: nothing done"
    ok(session.execute("feature.suppress", {"name": "Box1", "suppressed": False}))
    assert list(session.document.bodies) == ["Body1"]
    ok(session.execute("feature.delete", {"name": "Box1"}))
    assert session.document.features == [] and session.document.bodies == {}
    ok(session.execute("edit.undo", {}))
    assert [f.name for f in session.document.features] == ["Box1"]
    gone = session.execute("feature.delete", {"name": "Box7"})
    assert not gone.ok and gone.error.code == "handle.gone" and gone.error.params == ("name",)
    ok(session.execute("sketch.create", {"plane": "XY"}))
    open_one = session.execute("feature.delete", {"name": "Sketch1"})
    assert not open_one.ok and "being edited" in open_one.error.message


class AskingWindow:
    """A window that answers the class's question and counts it; no Qt."""

    moves_machines = False

    def __init__(self) -> None:
        self.asked: list[str] = []

    def confirm_command(self, spec, risk, who) -> bool:
        self.asked.append(risk)
        return True


def test_save_as_is_asked_about_once_the_dialog_asked_and_again_for_a_name_the_extension_changes(session, tmp_path, monkeypatch):
    """Windows' save dialog asks "replace it?" about the very name it hands back (decision 307 (b), Confirm row
    U128), so JJ CAD's box does not ask again; a name ``.jjcad`` is added to was never named in the dialog, so a file
    there is asked about once (S54, notes 4 and 6)."""
    window = AskingWindow()
    session.ui = window
    save(Document(), tmp_path / "taken.jjcad")
    chosen: list[str] = []
    monkeypatch.setattr(file_commands.QFileDialog, "getSaveFileName", staticmethod(lambda *a: (chosen[-1], "")))
    chosen.append(str(tmp_path / "taken.jjcad"))
    assert file_commands.save_document_as(session) and window.asked == []
    assert session.document.path == str(tmp_path / "taken.jjcad")
    session.document.path = None
    save(Document(), tmp_path / "plain.jjcad")
    chosen.append(str(tmp_path / "plain"))
    assert file_commands.save_document_as(session) and window.asked == ["the file plain.jjcad is already there and would be written over"]
    # the deprecated way in asks once too: run asks, and the callback's own typed run is not asked again (note 2)
    save(Document(), tmp_path / "third.jjcad")
    session.run("file.save_as", str(tmp_path / "third.jjcad"))
    assert window.asked[1:] == ["the file third.jjcad is already there and would be written over"]
    # run with no path judged nothing: the name the dialog then hands back, .jjcad added, is asked about (round 2, blocker 1)
    save(Document(), tmp_path / "fourth.jjcad")
    chosen.append(str(tmp_path / "fourth"))
    session.run("file.save_as")
    assert window.asked[2:] == ["the file fourth.jjcad is already there and would be written over"]
