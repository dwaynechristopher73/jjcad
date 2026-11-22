"""A saved feature records its owner, and a file whose add-on is missing opens with a placeholder (Phase 2.5 item E12;
schema 12, architecture rule 6).

``tests/data/addon_v11.jjcad`` was written by the schema 11 code (``tests/data/make_addon_v11.py``, before the bump):
Box1, Spacer1 (the feature type of the test add-on ``tests/data/addons/spacers``), Fillet1 on Spacer1's body
``Body2`` and Box2. Before item E12 a file holding a type no loaded add-on provides failed to open whole."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from jjcad.api import MissingFeature
from jjcad.core import fileformat
from jjcad.core.commands import DeleteParameter, RenameParameter, SetFeatureParams, SetParameterExpression, UndoStack
from jjcad.core.document import Document
from jjcad.core.errors import error_of
from jjcad.core.expressions import ExpressionError
from jjcad.core.plugins import PluginManager
from jjcad.core.session import Session

DATA = Path(__file__).resolve().parents[1] / "data"
SAMPLE = DATA / "addon_v11.jjcad"


def features_of(path: Path) -> list[dict]:
    with zipfile.ZipFile(path) as archive:
        return json.loads(archive.read("history.json"))["features"]


def schema_of(path: Path) -> int:
    with zipfile.ZipFile(path) as archive:
        return int(json.loads(archive.read("manifest.json"))["schema_version"])


@pytest.fixture
def spacers(registry):
    """The test add-on loaded from its folder into the global registry, beside the built-in solid plug-in."""
    manager = PluginManager(registry)
    loaded = manager.load_folder(DATA / "addons" / "spacers")
    assert loaded is not None and loaded.name == "spacers"
    yield manager
    manager.unload_all()


def test_the_sample_is_schema_11_and_holds_the_add_ons_feature():
    assert schema_of(SAMPLE) == 11 and fileformat.SCHEMA_VERSION == 12
    assert [(f["name"], f["type"], "owner" in f) for f in features_of(SAMPLE)] == [
        ("Box1", "Box", False),
        ("Spacer1", "Spacer", False),
        ("Fillet1", "Fillet", False),
        ("Box2", "Box", False),
    ]


def test_a_file_saved_with_an_unknown_feature_type_opens_with_a_placeholder_and_saves_it_back_unchanged(registry, tmp_path):
    document = fileformat.load(SAMPLE)
    assert [(f.name, f.type_name, isinstance(f, MissingFeature)) for f in document.features] == [
        ("Box1", "Box", False),
        ("Spacer1", "Spacer", True),
        ("Fillet1", "Fillet", False),
        ("Box2", "Box", False),
    ]
    placeholder = document.features[1]
    assert isinstance(placeholder, MissingFeature) and document.placeholders() == [placeholder]
    assert placeholder.needs() == "the add-on that provides the feature type Spacer", "a schema 11 file names no owner: the type it needs"
    assert sorted(document.bodies) == ["Body1", "Body3"], "the placeholder is skipped by regeneration and Fillet1 waits on its body"
    assert document.waiting == {"Fillet1": ["Spacer1"]}
    assert document.open_message == (
        "Spacer1 needs the add-on that provides the feature type Spacer, which is not loaded: it is kept as it was saved and not rebuilt, "
        "and so is Fillet1, which is built on it."
    )
    saved = fileformat.save(document, tmp_path / "back.jjcad")
    before, after = features_of(SAMPLE), features_of(saved)
    assert after[1] == before[1], "the placeholder is written back exactly as it was read"
    assert {k: v for k, v in after[2].items() if k != "owner"} == before[2], "the waiting fillet is written back unchanged but for its owner"
    assert after[0]["owner"] == after[2]["owner"] == after[3]["owner"] == {"addon": "solid", "version": "0.1.0"}
    assert schema_of(saved) == 12


def test_the_migration_opens_the_older_sample_with_its_add_on_and_every_feature_comes_back(registry, spacers, tmp_path):
    document = fileformat.load(SAMPLE)
    assert [type(f).__name__ for f in document.features] == ["BoxFeature", "SpacerFeature", "FilletFeature", "BoxFeature"]
    assert document.placeholders() == [] and document.waiting == {} and document.open_message == ""
    assert sorted(document.bodies) == ["Body1", "Body2", "Body3"]
    saved = fileformat.save(document, tmp_path / "v12.jjcad")
    assert [(f["name"], f["owner"]) for f in features_of(saved)] == [
        ("Box1", {"addon": "solid", "version": "0.1.0"}),
        ("Spacer1", {"addon": "spacers", "version": "1.0.0"}),
        ("Fillet1", {"addon": "solid", "version": "0.1.0"}),
        ("Box2", {"addon": "solid", "version": "0.1.0"}),
    ]


def test_a_feature_saved_with_its_owner_names_that_add_on_and_version_when_it_is_missing(registry, spacers, tmp_path):
    session = Session(registry)
    assert session.execute("spacers.add", {"length": 20, "width": 10, "height": 4}).ok
    path = fileformat.save(session.document, tmp_path / "spacer.jjcad")
    assert features_of(path)[0]["owner"] == {"addon": "spacers", "version": "1.0.0"}
    spacers.unload("spacers")
    document = fileformat.load(path)
    placeholder = document.features[0]
    assert isinstance(placeholder, MissingFeature) and placeholder.needs() == "the add-on spacers 1.0.0"
    assert document.open_message == "Spacer1 needs the add-on spacers 1.0.0, which is not loaded: it is kept as it was saved and not rebuilt."
    again = fileformat.save(document, tmp_path / "again.jjcad")
    assert features_of(again) == features_of(path), "saved back unchanged, its owner included"


def test_a_failure_that_names_nothing_of_a_placeholder_still_fails_the_rebuild(registry):
    """Waiting is only for a feature built on a placeholder's result: any other failure is the same refusal as before."""
    history = {
        "features": [
            {"name": "Spacer1", "type": "Spacer", "params": {"length": 1, "width": 1, "height": 1}, "suppressed": False, "bodies": ["Body1"]},
            {"name": "Box1", "type": "Box", "params": {"length": "missing_parameter", "width": 1, "height": 1}, "suppressed": False},
        ]
    }
    document = Document.deserialize(history)
    from jjcad.core.document import RegenError

    with pytest.raises(RegenError, match="Box1"):
        document.regenerate()


def test_a_chain_of_features_on_a_placeholder_all_wait_and_the_words_name_each(registry):
    history = {
        "features": [
            {"name": "Spacer1", "type": "Spacer", "params": {}, "suppressed": False, "bodies": ["Body1"], "owner": {"addon": "spacers", "version": "2.1"}},
            {"name": "Fillet1", "type": "Fillet", "params": {"body": "Body1", "edges": ["E:Spacer1:front|Spacer1:top"], "radius": 1}, "suppressed": False},
            {"name": "Fillet2", "type": "Fillet", "params": {"body": "Body1", "edges": ["E:Fillet1:x"], "radius": 1}, "suppressed": False},
            {"name": "Box1", "type": "Box", "params": {"length": 5, "width": 5, "height": 5}, "suppressed": False, "bodies": ["Body2"]},
        ],
        "body_counter": 2,
    }
    document = Document.deserialize(history)
    document.regenerate()
    assert document.waiting == {"Fillet1": ["Spacer1"], "Fillet2": ["Fillet1", "Spacer1"]} and sorted(document.bodies) == ["Body2"]
    assert document.missing_words() == (
        "Spacer1 needs the add-on spacers 2.1, which is not loaded: it is kept as it was saved and not rebuilt, and so are Fillet1 and Fillet2, "
        "which are built on it."
    )


def test_a_suppressed_placeholder_saves_its_new_state_and_nothing_else(registry):
    data = {"name": "Spacer1", "type": "Spacer", "params": {"length": 1}, "bodies": ["Body1"], "owner": {"addon": "spacers", "version": "1"}}
    document = Document.deserialize({"features": [data]})
    placeholder = document.features[0]
    assert placeholder.serialize() == data, "no suppressed key written that the file did not hold"
    placeholder.suppressed = True
    assert placeholder.serialize() == {**data, "suppressed": True}


# -- E12's review, round 1 ---------------------------------------------------------------------------------------------


def _design_reading_parameters() -> tuple[Document, UndoStack]:
    """Spacer1, a placeholder whose length reads L; Fillet1 on its body, waiting, whose radius reads R; Box1 built."""
    history = {
        "features": [
            {"name": "Spacer1", "type": "Spacer", "params": {"length": "L", "width": 5, "height": 5}, "bodies": ["Body1"]},
            {"name": "Fillet1", "type": "Fillet", "params": {"body": "Body1", "edges": ["E:Spacer1:front|Spacer1:top"], "radius": "R"}},
            {"name": "Box1", "type": "Box", "params": {"length": 5, "width": 5, "height": 5}, "bodies": ["Body2"]},
        ],
        "body_counter": 2,
    }
    document, undo = Document.deserialize(history), UndoStack()
    undo.push(SetParameterExpression(document, "L", "30 mm"))
    undo.push(SetParameterExpression(document, "R", "2 mm"))
    assert document.waiting == {"Fillet1": ["Spacer1"]}
    return document, undo


def test_a_parameter_a_placeholder_reads_is_not_deleted_or_renamed_under_it(registry):
    """Major 2 of E12's review: the regeneration that refuses these edits does not run a placeholder, so they were let
    through and the saved design named a parameter it no longer held, whose open would fail once the add-on was back."""
    document, undo = _design_reading_parameters()
    table = document.parameters.copy()
    with pytest.raises(ExpressionError) as caught:
        undo.push(DeleteParameter(document, "L"))
    assert str(caught.value) == "L cannot be deleted: it is used by Spacer1"
    assert error_of(caught.value).code == "feature.parameter.unknown" and error_of(caught.value).ids == ("Spacer1",)
    with pytest.raises(ExpressionError, match=r"^L cannot be renamed to Length: Spacer1 reads it by that name$"):
        undo.push(RenameParameter(document, "L", "Length"))
    assert document.parameters == table and document.features[0].params["length"] == "L"


def test_a_parameter_a_waiting_feature_reads_is_not_deleted_or_renamed_under_it(registry):
    document, undo = _design_reading_parameters()
    table = document.parameters.copy()
    with pytest.raises(ExpressionError, match=r"^R cannot be renamed to Radius: Fillet1 reads it by that name$"):
        undo.push(RenameParameter(document, "R", "Radius"))
    with pytest.raises(ExpressionError, match=r"^R cannot be deleted: it is used by Fillet1$"):
        undo.push(DeleteParameter(document, "R"))
    assert document.parameters == table and document.waiting == {"Fillet1": ["Spacer1"]}
    undo.push(SetParameterExpression(document, "Free", "1 mm"))
    undo.push(DeleteParameter(document, "Free"))  # a parameter nothing reads still goes
    assert "Free" not in document.parameters


def test_values_set_on_a_placeholder_are_saved(registry):
    """A note of E12's review: SetFeatureParams on a placeholder reported success and the save dropped the values."""
    data = {"name": "Spacer1", "type": "Spacer", "params": {"length": 1}, "bodies": ["Body1"]}
    document, undo = Document.deserialize({"features": [data]}), UndoStack()
    undo.push(SetFeatureParams(document, document.features[0], {"length": 2}))
    assert document.serialize()["features"][0] == {**data, "params": {"length": 2}}
    undo.undo()
    assert document.serialize()["features"][0] == data


# -- E12's review, round 2 ---------------------------------------------------------------------------------------------


def test_only_the_names_an_unbuilt_features_values_read_hold_a_parameter(registry):
    """Major 1 of round 2: the search read the whole text of the values, keys and ids too, so a parameter named as a
    value's key (width), a waiting sketch's own dimension id (d1) and a name inside a longer one (L in L$1) were held."""
    document, undo = _design_reading_parameters()
    undo.push(SetParameterExpression(document, "width", "4 mm"))
    undo.push(RenameParameter(document, "width", "breadth"))  # Spacer1's key "width" reads nothing
    undo.push(DeleteParameter(document, "breadth"))
    assert "width" not in document.parameters and "breadth" not in document.parameters
    sketch_like = {"dimensions": [{"id": "d1", "name": "d1", "expr": "10 mm"}, {"id": "d2", "name": "gap", "expr": "d1 / 2 + L$1"}], "length": "L$1"}
    document.features[1].params = sketch_like  # Fillet1, waiting: values as a sketch's would be
    assert document.unbuilt_readers("d1") == ["Fillet1"], "d2's expression reads d1"
    assert document.unbuilt_readers("gap") == [] and document.unbuilt_readers("d2") == [], "a dimension's own id and name are not a read"
    assert document.unbuilt_readers("L") == ["Spacer1"], "L$1 is another name, which Fillet1 reads; Spacer1 reads L"
    assert document.unbuilt_readers("L$1") == ["Fillet1"]


# -- the mutation step's survivors (every mutant of E12's core lines, decision 363) ------------------------------------


def _spacer(name: str, body: str, **more) -> dict:
    return {"name": name, "type": "Spacer", "params": {"length": 1}, "bodies": [body], **more}


def _fillet(name: str, body: str, radius="1") -> dict:
    return {"name": name, "type": "Fillet", "params": {"body": body, "edges": ["E:x"], "radius": radius}}


def test_two_placeholders_each_name_only_what_waits_on_them_and_three_waiting_are_listed(registry):
    history = {"features": [_spacer("Spacer1", "Body1"), _fillet("Fillet1", "Body1"), _fillet("Fillet2", "Body1"), _fillet("Fillet3", "Body1"),
                            _spacer("Spacer2", "Body2"), _fillet("Fillet4", "Body2")]}  # fmt: skip
    document = Document.deserialize(history)
    document.regenerate()
    assert document.missing_words() == (
        "Spacer1 needs the add-on that provides the feature type Spacer, which is not loaded: it is kept as it was saved and not rebuilt, "
        "and so are Fillet1, Fillet2 and Fillet3, which are built on it. "
        "Spacer2 needs the add-on that provides the feature type Spacer, which is not loaded: it is kept as it was saved and not rebuilt, "
        "and so is Fillet4, which is built on it."
    )


def test_a_placeholder_saved_suppressed_opens_suppressed_and_its_type_is_its_own(registry):
    document = Document.deserialize({"features": [_spacer("Spacer1", "Body1", suppressed=True), _spacer("Spacer2", "Body2")]})
    first, second = document.features
    assert first.suppressed and not second.suppressed and first.serialize()["suppressed"] is True
    assert type(first) is type(second) and type(first).__name__ == "MissingSpacerFeature"
    assert document.waiting == {} and document.unbuilt_readers("L") == [], "waiting is a table before any rebuild"


def test_a_parameter_two_unbuilt_features_read_names_both(registry):
    document, undo = _design_reading_parameters()
    document.features[1].params = {**document.features[1].params, "radius": "L / 10"}
    with pytest.raises(ExpressionError, match=r"^L cannot be deleted: it is used by Spacer1, Fillet1$"):
        undo.push(DeleteParameter(document, "L"))


def test_the_open_message_gives_the_placeholders_words_then_the_missing_names(registry, tmp_path):
    from jjcad.core.parameters import ParameterTable

    document = Document.deserialize({"features": [_spacer("Spacer1", "Body1")]})
    document.parameters = ParameterTable()
    document.parameters["P"] = {"expr": "Q * 2", "value": 10.0, "unit": "mm", "comment": ""}
    path = fileformat.save(document, tmp_path / "both.jjcad")
    message = fileformat.load(path).open_message
    first = "Spacer1 needs the add-on that provides the feature type Spacer, which is not loaded: it is kept as it was saved and not rebuilt."
    assert message.startswith(first + " Q is not in this design"), message
