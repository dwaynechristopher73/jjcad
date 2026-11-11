"""Chunk 6b item N7 (backlog row P36, decision 179; reference 10.5): a user parameter's own unit, headless. A new one
starts in the document's unit (Autodesk's ``UserParameters.add``); every unit of the list is kept through a save; a bare
number reads in the document's unit whatever the parameter's own (Autodesk's ``Parameter.expression``), and one typed in a
row of the table takes the row's own unit (item F2, decision 201); the value stays in millimetres or degrees; Text holds
quoted text joined by ``+``, follows a rename, blocks a Delete and never enters a number; a dimension removed from a row's
expression leaves the row its value by what the row measures, not by its unit's spelling."""

from __future__ import annotations

import pytest

from jjcad.core import fileformat
from jjcad.core.commands import DeleteParameter, RenameParameter, SetDocumentUnit, SetParameter, SetParameterExpression
from jjcad.core.document import Document
from jjcad.core.expressions import TEXT, ExpressionError, quote_text, text_value, unit_kind
from jjcad.core.parameters import OWN_UNITS, ModelParameter, evaluate_parameters, resolved_words, typed_number, typed_text, unit_changed
from jjcad.core.units import Unit


def document(unit: Unit = Unit.MM) -> Document:
    doc = Document()
    doc.display_unit = unit
    return doc


def put(doc: Document, name: str, expr: str, unit: str | None = None) -> dict:
    SetParameterExpression(doc, name, expr, unit=unit).do()
    return doc.parameters[name]


def test_the_unit_list_is_fusions_as_far_as_expressions_read_it_with_each_units_kind():
    assert OWN_UNITS == ("mm", "cm", "m", "in", "ft", "yd", "mil", "micron", "deg", "rad", "grad", "text", "")
    assert [unit_kind(u) for u in ("cm", "in", "micron", "rad", "grad", "deg", "text", "")] == ["mm", "mm", "mm", "deg", "deg", "deg", "text", ""]


def test_a_new_parameter_starts_in_the_documents_unit_and_keeps_its_own_when_the_document_changes():
    inch = document(Unit.INCH)
    record = put(inch, "w", "25")
    assert (record["unit"], record["value"]) == ("in", pytest.approx(635.0))
    assert put(document(), "w", "25")["unit"] == "mm"
    assert put(inch, "c", "2 cm", unit="cm")["unit"] == "cm"
    put(inch, "t", "'x' + 'y'", unit="text")
    SetDocumentUnit(inch, Unit.MM).do()
    assert (inch.parameters["w"]["unit"], inch.parameters["c"]["unit"]) == ("in", "cm")
    assert (inch.parameters["t"]["expr"], inch.parameters["t"]["value"]) == ("'x' + 'y'", "xy")
    assert inch.parameters["w"]["value"] == pytest.approx(635.0) and inch.parameters["w"]["expr"] == "25 in"  # X2's pin, unchanged


def test_a_bare_number_reads_in_the_documents_unit_whatever_the_parameters_own():
    """Autodesk, ``Parameter.expression``: "6.25" "will be interpreted based on whatever the default units are for the
    document", and "6.25 in" holds "regardless of the document units"."""
    mm = document()
    assert put(mm, "a", "25", unit="in")["value"] == pytest.approx(25.0)
    assert put(mm, "b", "2 in", unit="cm")["value"] == pytest.approx(50.8)
    assert put(document(Unit.INCH), "a", "1", unit="cm")["value"] == pytest.approx(25.4)
    assert put(mm, "s", "a + 5", unit="ft")["value"] == pytest.approx(30.0)


def test_a_bare_number_typed_in_a_numeric_row_takes_its_own_unit_and_anything_else_stays_as_typed():
    """Decision 201: the table writes the row's unit after a bare number; a No unit row has none to write."""
    assert [typed_number(text, "cm") for text in ("25", "2.5", ".5", "-3", "1e3")] == ["25 cm", "2.5 cm", ".5 cm", "-3 cm", "1e3 cm"]
    assert typed_number("45", "deg") == "45 deg" and typed_number("1", "rad") == "1 rad"
    assert typed_number("25", "") == "25"
    for text in ("25 mm", '2"', "2 * 3", "3/8", "w / 2", "PI", "sqrt(4)", "2 +", "(3", ""):
        assert typed_number(text, "cm") == text
    for text, feet in (("25", 25.0), ("-2.5", -2.5), (".5", 0.5)):
        values, errors = evaluate_parameters({"w": {"expr": typed_number(text, "ft"), "value": 0.0, "unit": "ft", "comment": ""}}, [], Unit.INCH)
        assert errors == {} and values["w"] == pytest.approx(feet * 304.8)


def test_a_number_picked_to_a_unit_of_another_kind_takes_that_unit_and_anything_else_stays():
    """U83 as amended by F2's review: the same kind keeps the expression, so the value; a number cannot stay a length in an
    angle row, so it takes the new unit, as if typed there; anything else stays, for the change to refuse."""
    assert unit_changed("45 mm", "mm", "deg") == "45 deg" and unit_changed("3 mm", "mm", "") == "3"
    assert unit_changed('-2"', "in", "rad") == "-2 rad" and unit_changed("3", "", "cm") == "3 cm" and unit_changed("25", "in", "deg") == "25 deg"
    assert unit_changed("25 in", "in", "cm") == "25 in" and unit_changed("25", "in", "cm") == "25" and unit_changed("30 deg", "deg", "rad") == "30 deg"
    for expr in ("2 * 3 mm", "w / 2", "3/8 in", "2 +"):
        assert unit_changed(expr, "mm", "deg") == expr


def test_a_parameters_value_is_stored_by_what_it_measures_and_read_by_others_so():
    doc = document()
    put(doc, "a", "2 in", unit="in")
    put(doc, "turn", "180 deg", unit="rad")
    assert doc.parameters.value("a") == pytest.approx(50.8) and doc.parameters.quantity("a").kind == "mm"
    assert doc.parameters.value("turn") == pytest.approx(180.0) and doc.parameters.quantity("turn").kind == "deg"
    assert put(doc, "double", "a * 2", unit="cm")["value"] == pytest.approx(101.6)
    assert put(doc, "half", "turn / 2", unit="deg")["value"] == pytest.approx(90.0)
    with pytest.raises(ExpressionError, match="needs a length, but the expression gives an angle"):
        put(doc, "wrong", "turn", unit="ft")
    with pytest.raises(ExpressionError, match="no unit, but its expression gives a length"):
        put(doc, "n", "2 in", unit="")
    with pytest.raises(ExpressionError, match="a length or angle unit, Text or No unit"):
        put(doc, "z", "1", unit="parsec")


def test_every_unit_of_the_list_comes_back_from_a_file_at_the_current_schema(tmp_path):
    doc = document()
    for number, unit in enumerate(OWN_UNITS):
        expr = "'hello'" if unit == TEXT else "1 rad" if unit_kind(unit) == "deg" else "3" if not unit else "4 mm"
        put(doc, f"p{number}", expr, unit=unit)
    path = fileformat.save(doc, tmp_path / "units.jjcad")
    assert fileformat.SCHEMA_VERSION == 10
    loaded = fileformat.load(path)
    assert [r["unit"] for r in loaded.parameters.values()] == list(OWN_UNITS) and dict(loaded.parameters) == dict(doc.parameters)
    assert loaded.parameters["p11"]["value"] == "hello"


def test_a_text_parameter_holds_quoted_text_joined_by_plus_and_never_enters_a_number():
    """Autodesk: "must be a valid string literal enclosed in single quotes"; an expression can join text parameters; a
    text parameter's value is read apart from a number's."""
    doc = document()
    assert put(doc, "title", "'Hello'", unit="text")["value"] == "Hello"
    assert put(doc, "line", "title + ' there'", unit="text")["value"] == "Hello there"
    put(doc, "title", "'Goodbye'")
    assert doc.parameters["line"]["value"] == "Goodbye there"  # the join follows
    assert put(doc, "quote", r"'it\'s'", unit="text")["value"] == "it's"
    put(doc, "w", "5")
    for expr, unit, words in (
        ("Hello", "text", "Hello is not a Text parameter"),
        ("Hello there", "text", "single quotes"),
        ("w", "text", "w is not a Text parameter"),
        ("3 * 4", "text", "single quotes"),
        ("title + 1", "mm", "title is a Text parameter and cannot be used in a number"),
        ("'5'", "mm", "Text in quotes cannot be used in a number"),
    ):
        with pytest.raises(ExpressionError, match=words):
            put(doc, "bad", expr, unit=unit)
    assert "bad" not in doc.parameters
    with pytest.raises(ExpressionError, match="cannot be used in a number"):
        doc.parameters.value("title")
    with pytest.raises(ExpressionError, match="depends on itself"):
        put(doc, "title", "line + 'x'")


def test_a_text_parameter_follows_a_rename_keeps_its_quoted_words_and_blocks_a_delete():
    doc = document()
    put(doc, "title", "'title'", unit="text")
    put(doc, "line", "title + ' title'", unit="text")
    RenameParameter(doc, "title", "name").do()
    assert doc.parameters["line"]["expr"] == "name + ' title'" and doc.parameters["line"]["value"] == "title title"
    with pytest.raises(ExpressionError, match="line"):
        DeleteParameter(doc, "name").do()


def test_a_number_turned_to_text_and_back_starts_from_a_value_of_its_own_kind():
    doc = document()
    put(doc, "a", "2 in", unit="in")
    command = SetParameterExpression(doc, "a", "'x'", unit="text")
    command.do()
    assert doc.parameters["a"]["value"] == "x"
    command.undo()
    assert doc.parameters["a"]["value"] == pytest.approx(50.8) and doc.parameters["a"]["unit"] == "in"
    put(doc, "t", "'x'", unit="text")
    assert put(doc, "t", "3 mm", unit="mm")["value"] == pytest.approx(3.0)


def test_what_a_text_row_keeps_of_what_was_typed():
    """Autodesk's help: "In the Expression box, enter the text"; the API's quotes kept for what reads as an expression."""
    assert typed_text("Hello there", []) == "'Hello there'" and typed_text("it's", []) == r"'it\'s'"
    assert typed_text("'Hello'", []) == "'Hello'" and typed_text("title + ' x'", ["title"]) == "title + ' x'"
    assert typed_text("title", []) == "'title'" and typed_text("3 * 4", []) == "'3 * 4'"
    for text in ("plain", "it's", "a\\b", "'quoted'", ""):
        assert text_value(quote_text(text), lambda name: "") == text


def test_a_dimension_gone_from_a_rows_expression_leaves_the_value_by_what_the_row_measures():
    """Decision 176 on a row whose own unit is not mm: the length still gets its millimetres written in a design that is
    not in millimetres, and the message reads the length; Text keeps its text."""
    doc = document(Unit.INCH)
    doc.parameters["a"] = {"expr": "d1 * 2", "value": 50.8, "unit": "cm", "comment": ""}
    doc.parameters["t"] = {"expr": "'x' + d1", "value": "xy", "unit": "text", "comment": ""}
    resolved = doc.resolve_names({"d1"})
    assert resolved.parameters is not None
    assert resolved.parameters["a"]["expr"] == "50.8 mm" and resolved.parameters["a"]["unit"] == "cm"
    assert resolved.parameters["t"]["expr"] == "'xy'"
    assert resolved_words(resolved.dependents, Unit.INCH) == "a used d1 and now holds its value, 2 in; t used d1 and now holds its value, 'xy'"


def test_a_dimension_reads_a_user_parameter_by_what_it_measures():
    doc = document()
    doc.parameters["a"] = {"expr": "2 in", "value": 0.0, "unit": "in", "comment": ""}
    model = ModelParameter("d1", "a / 2", 1.0, "mm")
    values, errors = evaluate_parameters(doc.parameters, [model], Unit.MM)
    assert not errors and values["d1"] == pytest.approx(25.4)


def test_change_active_units_leaves_text_joined_to_other_text_and_undo_puts_everything_back():
    """N7's review, blocker 1: a Text expression that starts with another Text parameter's name reached ``math.isnan`` as a
    string, and the rows already pinned stayed rewritten with no undo step."""
    doc = document(Unit.INCH)
    put(doc, "w", "25")
    put(doc, "t", "'x'", unit="text")
    put(doc, "line", "t + ' z'", unit="text")
    put(doc, "same", "t", unit="text")
    command = SetDocumentUnit(doc, Unit.MM)
    command.do()
    assert (doc.parameters["line"]["expr"], doc.parameters["line"]["value"]) == ("t + ' z'", "x z")
    assert (doc.parameters["same"]["expr"], doc.parameters["same"]["value"]) == ("t", "x")
    assert doc.parameters["w"]["expr"] == "25 in"
    command.undo()
    assert doc.parameters["w"]["expr"] == "25" and doc.display_unit is Unit.INCH


def test_a_parameter_a_feature_reads_cannot_turn_to_text_and_nothing_changes(registry):
    """N7's review, blocker 2: a Box reads L by name, which no parameter check sees, so the regeneration failed after the
    record was written: L stayed Text, the body gone, no undo step, no message."""
    doc = Document()
    doc.parameters.update({"L": {"expr": "40", "value": 40.0, "unit": "mm", "comment": ""}, "W": 20.0, "H": 10.0})
    doc.add_feature(registry.feature_type("Box")("Box1", {"length": "L", "width": "W", "height": "H"}))
    doc.regenerate()
    before, bodies = dict(doc.parameters["L"]), set(doc.bodies)
    with pytest.raises(ExpressionError, match="L is a Text parameter and cannot be used in a number"):
        SetParameterExpression(doc, "L", "'x'", unit="text").do()
    assert doc.parameters["L"] == before and set(doc.bodies) == bodies and bodies


def test_an_edit_in_a_design_that_already_fails_is_refused_with_the_parameters_as_they_were(registry):
    """N7's review, round 2: with a Box reading an L that is gone, the regeneration that puts things back failed too, and
    that second failure reached the crash box. The edit is refused in words; a new L mends the design."""
    doc = Document()
    doc.parameters.update({"L": 40.0, "W": 20.0, "H": 10.0})
    doc.add_feature(registry.feature_type("Box")("Box1", {"length": "L", "width": "W", "height": "H"}))
    doc.regenerate()
    del doc.parameters["L"]
    before = {name: dict(record) for name, record in doc.parameters.items()}
    with pytest.raises(ExpressionError, match="Box1"):
        put(doc, "W", "30")
    with pytest.raises(ExpressionError, match="Box1"):
        put(doc, "title", "'x'", unit="text")
    assert dict(doc.parameters) == before
    assert put(doc, "L", "40")["value"] == pytest.approx(40.0) and doc.bodies


def test_a_bare_number_assigned_through_the_api_is_a_value_in_database_units():
    """N8 (S150): Autodesk, "The real value is assumed to be in database units for whatever unit type is associated with
    the parameter", and "Fusion will create the equivalent expression to display in the dialog". In an inch design
    ``doc.parameters["L"] = 40`` was 40 inches, the bare expression read in the document's unit."""
    doc = document(Unit.INCH)
    doc.parameters["L"] = 40
    doc.regenerate()
    assert doc.parameters["L"] == {"expr": "40 mm", "value": 40.0, "unit": "mm", "comment": ""}
    put(doc, "a", "2 in", unit="in")
    doc.parameters["a"]["comment"] = "the plate"
    doc.parameters["a"] = 76.2
    doc.regenerate()
    assert doc.parameters["a"] == {"expr": "76.2 mm", "value": pytest.approx(76.2), "unit": "in", "comment": "the plate"}
    put(doc, "turn", "45 deg", unit="rad")
    doc.parameters["turn"] = 90
    doc.regenerate()
    assert (doc.parameters["turn"]["expr"], doc.parameters["turn"]["unit"], doc.parameters["turn"]["value"]) == ("90 deg", "rad", 90.0)
    put(doc, "n", "3", unit="")
    doc.parameters["n"] = 4
    doc.regenerate()
    assert (doc.parameters["n"]["expr"], doc.parameters["n"]["unit"], doc.parameters["n"]["value"]) == ("4", "", 4.0)
    put(doc, "t", "'x'", unit="text")
    with pytest.raises(ExpressionError, match="takes text in single quotes, not a number"):
        doc.parameters["t"] = 1
    assert doc.parameters["t"]["expr"] == "'x'"


def test_a_value_assigned_through_the_api_holds_through_change_active_units_and_a_save(tmp_path):
    doc = document(Unit.INCH)
    doc.parameters["L"] = 40
    doc.regenerate()
    SetDocumentUnit(doc, Unit.MM).do()
    assert doc.parameters["L"]["value"] == pytest.approx(40.0)
    SetDocumentUnit(doc, Unit.INCH).do()
    assert fileformat.load(fileformat.save(doc, tmp_path / "L.jjcad")).parameters["L"]["value"] == pytest.approx(40.0)


def test_the_sample_documents_expressions_stay_as_typed(registry):
    """The one app path through a bare number: its table reads 40, as a millimetre design typed it."""
    from jjcad.core.sample import sample_document

    doc = sample_document(registry)
    assert [(name, r["expr"], r["value"]) for name, r in doc.parameters.items()] == [("L", "40", 40.0), ("W", "20", 20.0), ("H", "10", 10.0), ("R", "2", 2.0)]


def test_a_record_given_a_value_and_no_expression_takes_the_same_equivalent_expression():
    """N8's review, major 1: the record's own door to S150, one branch above the number's: a value with no expression was
    completed with the bare number, which the next regeneration read in the document's unit."""
    doc = document(Unit.INCH)
    doc.parameters["L"] = {"value": 40}
    doc.parameters["a"] = {"value": 50.8, "unit": "in", "comment": "the plate"}
    doc.regenerate()
    assert doc.parameters["L"] == {"expr": "40 mm", "value": 40.0, "unit": "mm", "comment": ""}
    assert doc.parameters["a"] == {"expr": "50.8 mm", "value": pytest.approx(50.8), "unit": "in", "comment": "the plate"}


def test_set_parameter_keeps_a_rows_own_unit_and_comment_and_undo_puts_the_row_back():
    doc = document()
    put(doc, "a", "2 in", unit="in")
    doc.parameters["a"]["comment"] = "the plate"
    command = SetParameter(doc, "a", 76.2)
    command.do()
    assert (doc.parameters["a"]["expr"], doc.parameters["a"]["unit"], doc.parameters["a"]["comment"]) == ("76.2 mm", "in", "the plate")
    command.undo()
    assert (doc.parameters["a"]["expr"], doc.parameters["a"]["value"]) == ("2 in", pytest.approx(50.8))
