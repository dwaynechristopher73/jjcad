"""``jjcad.core.schema`` (Phase 2.5 item E1a, decision 188): JJ CAD's own validator of the JSON Schema subset a
command's parameters are written in. No ``jsonschema`` package: the subset is small and the messages are plain."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from jjcad.core import schema

REPO = Path(__file__).resolve().parents[2]

LINE = {
    "type": "object",
    "properties": {
        "start": {"type": "array", "format": "point", "description": "The first end, in sketch millimetres."},
        "length": {"type": "number", "format": "length", "minimum": 0.001, "description": "The line's length in mm, above 0, or an expression."},
        "angle": {"type": "number", "format": "angle", "minimum": -360, "maximum": 360, "description": "Its angle in degrees, -360 to 360, or an expression."},
        "style": {"type": "string", "enum": ["normal", "construction"], "default": "normal", "description": "The line's kind."},
        "copies": {"type": "integer", "minimum": 1, "maximum": 100, "description": "How many, 1 to 100."},
        "weight": {"type": "number", "minimum": 0, "maximum": 10, "description": "A plain number, 0 to 10."},
        "chain": {"type": "boolean", "description": "Keep drawing from the end."},
        "onto": {"type": "string", "format": "handle", "kinds": ["point", "curve"], "description": "What the end lands on."},
        "file": {"type": "string", "format": "path", "description": "A file to read."},
        "tags": {"type": "array", "items": {"type": "string"}, "description": "Free words."},
    },
    "required": ["start", "length"],
    "additionalProperties": False,
}
GOOD = {"start": [0, 0], "length": 25.4}


def test_a_schema_of_the_subset_passes_and_the_empty_schema_is_an_object_with_no_properties():
    assert schema.check_schema(LINE) == []
    assert schema.check_schema(schema.empty()) == [] and schema.empty() == {"type": "object", "properties": {}, "additionalProperties": False}
    assert schema.validate({}, schema.empty()) == []
    assert schema.validate({"x": 1}, schema.empty()) == ["x is not a parameter here"]


@pytest.mark.parametrize(
    "broken, why",
    [
        ({"type": "string", "pattern": "^a"}, "uses 'pattern', which is outside the subset JJ CAD checks"),
        ({"type": "object", "properties": {}}, "is an object without additionalProperties false"),
        ({"type": "object", "properties": {}, "additionalProperties": True}, "is an object without additionalProperties false"),
        ({"type": "text"}, "has the unknown type 'text'"),
        ({"properties": {}}, "has no type"),
        ({"type": "array"}, "is an array without items"),
        (
            {"type": "object", "properties": {"a": {"type": "number"}}, "required": ["b"], "additionalProperties": False},
            "requires 'b', which is not one of its properties",
        ),
        ({"type": "string", "format": "length"}, "has the format 'length', which goes with the type number"),
        ({"type": "number", "format": "metres"}, "has the unknown format 'metres'"),
        ({"type": "string", "minimum": 1}, "has a minimum or maximum but is not a number"),
        ({"type": "string", "enum": []}, "has an empty enum"),
        ({"type": "string", "format": "handle"}, "is a handle that names no kinds"),
        (
            {"type": "object", "properties": {"deep": {"type": "array", "items": {"type": "number", "multipleOf": 2}}}, "additionalProperties": False},
            "deep[]: uses 'multipleOf'",
        ),
        # the ways round the subset the first review found: a keyword hidden where the check did not look
        (
            {"type": "object", "format": "schema", "properties": {"name": {"type": "string", "pattern": "^a"}}},
            "has the format 'schema', which only the registry's own export uses",
        ),
        ({"type": "string", "properties": {"name": {"type": "string", "pattern": "^a"}}}, "has properties but is not an object"),
        ({"type": "number", "items": {"type": "string", "pattern": "^a"}}, "has items but is not an array"),
        ({"type": "array", "format": "point", "items": {"type": "number", "multipleOf": 2}}, "is a point, which is two numbers and takes no items"),
        ({"type": "string", "required": ["a"]}, "has required but is not an object"),
        ({"type": "object", "properties": {}, "required": 5, "additionalProperties": False}, "has a required that is not a list of names"),
        ({"type": "number", "format": ["length"]}, "has the unknown format ['length']"),
        ({"type": "integer", "minimum": 1, "default": 0}, "has a default that does not fit it: the default must be at least 1, not 0"),
        ({"type": "number", "default": float("nan")}, "has a default that does not fit it: the default must be a number, not nan"),
    ],
)
def test_a_schema_outside_the_subset_is_named_with_its_place(broken, why):
    found = schema.check_schema(broken, "params")
    assert len(found) == 1 and found[0].startswith("params") and why in found[0], found


@pytest.mark.parametrize(
    "value, problem",
    [
        (GOOD, None),
        ({**GOOD, "length": "L / 2", "angle": "45 deg"}, None),  # a length or an angle may be an expression
        ({**GOOD, "style": "construction", "copies": 3, "chain": True, "onto": "L1.end", "file": "C:/a.dxf", "tags": ["a", "b"]}, None),
        ({"length": 5}, "start is missing"),
        ({**GOOD, "width": 2}, "width is not a parameter here"),
        ({**GOOD, "length": 0}, "length must be at least 0.001, not 0"),
        ({**GOOD, "angle": 400}, "angle must be at most 360, not 400"),
        ({**GOOD, "length": True}, "length must be a number or an expression, not True"),
        ({**GOOD, "length": ""}, "length must be a number or an expression, not ''"),
        ({**GOOD, "length": float("nan")}, "length must be a number or an expression, not nan"),
        ({**GOOD, "start": [0, 0, 0]}, "start must be a point (two numbers), not [0, 0, 0]"),
        ({**GOOD, "start": ["a", 0]}, "start must be a point (two numbers), not ['a', 0]"),
        ({**GOOD, "style": "dashed"}, "style must be one of 'normal', 'construction', not 'dashed'"),
        ({**GOOD, "copies": 2.5}, "copies must be a whole number, not 2.5"),
        ({**GOOD, "copies": 0}, "copies must be at least 1, not 0"),
        ({**GOOD, "copies": True}, "copies must be a whole number, not True"),
        ({**GOOD, "weight": 2.5}, None),
        ({**GOOD, "weight": True}, "weight must be a number, not True"),
        ({**GOOD, "weight": "2.5"}, "weight must be a number, not '2.5'"),
        ({**GOOD, "weight": float("inf")}, "weight must be a number, not inf"),
        ({**GOOD, "weight": float("-inf")}, "weight must be a number, not -inf"),
        ({**GOOD, "weight": float("nan")}, "weight must be a number, not nan"),
        ({**GOOD, "weight": 11}, "weight must be at most 10, not 11"),
        ({**GOOD, "length": float("inf")}, "length must be a number or an expression, not inf"),
        ({**GOOD, "chain": 1}, "chain must be true or false, not 1"),
        ({**GOOD, "onto": ""}, "onto must be a handle, not ''"),
        ({**GOOD, "file": 7}, "file must be a path, not 7"),
        ({**GOOD, "tags": "a"}, "tags must be a list, not 'a'"),
        ({**GOOD, "tags": ["a", 2]}, "tags[1] must be text, not 2"),
        ([1, 2], "the parameters must be an object of named values, not [1, 2]"),
    ],
)
def test_the_validators_table_of_cases(value, problem):
    found = schema.validate(value, LINE)
    assert found == ([] if problem is None else [problem])


def test_every_problem_is_reported_not_only_the_first():
    assert schema.validate({"length": -1, "width": 2}, LINE) == ["start is missing", "length must be at least 0.001, not -1", "width is not a parameter here"]


def test_a_nested_schema_is_a_value_of_the_format_schema():
    holder = {
        "type": "object",
        "properties": {"params": {"type": "object", "format": "schema", "description": "A command's parameters."}},
        "additionalProperties": False,
    }
    assert schema.check_schema(holder, own=True) == [], "the registry's own export schema may hold the format"
    assert len(schema.check_schema(holder)) == 1, "a command's parameters may not"
    assert schema.validate({"params": LINE}, holder) == []
    nested = {"type": "object", "properties": {"deep": {"type": "string", "pattern": "x"}}, "additionalProperties": False}
    assert schema.validate({"params": nested}, holder) == ["params.deep: uses 'pattern', which is outside the subset JJ CAD checks (decision 188)"], (
        "a nested problem keeps its place"
    )
    assert schema.validate({"params": {"type": "string", "pattern": "x"}}, holder) == [
        "params: uses 'pattern', which is outside the subset JJ CAD checks (decision 188)"
    ]


def test_no_module_of_jjcad_imports_jsonschema():
    """Decision 188: the core and the public API keep their own validator; the MCP SDK's ``jsonschema`` lives in the
    add-on's own process (decision 303)."""
    assert importers_of("jsonschema", REPO / "jjcad") == []


def importers_of(package: str, folder: Path) -> list[str]:
    found = []
    for path in sorted(folder.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = (
                [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom) and node.level == 0
                else []
            )
            if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                called = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
                names = [node.args[0].value] if called in ("import_module", "__import__") else names
            if any(name == package or name.startswith(package + ".") for name in names):
                found.append(path.relative_to(folder.parent).as_posix())
    return found


def test_a_planted_jsonschema_import_is_found(tmp_path):
    (tmp_path / "jjcad" / "core").mkdir(parents=True)
    (tmp_path / "jjcad" / "core" / "checks.py").write_text("def f():\n    from jsonschema import validate\n", encoding="utf-8")
    (tmp_path / "jjcad" / "core" / "other.py").write_text("import json\nimport jsonschema_like\n", encoding="utf-8")
    (tmp_path / "jjcad" / "core" / "late.py").write_text('import importlib\n\nchecker = importlib.import_module("jsonschema.validators")\n', encoding="utf-8")
    assert importers_of("jsonschema", tmp_path / "jjcad") == ["jjcad/core/checks.py", "jjcad/core/late.py"]
