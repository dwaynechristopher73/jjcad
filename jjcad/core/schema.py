"""JJ CAD's own validator of a command's parameters (Phase 2.5 item E1a, decision 188).

A command's parameters are described in a subset of JSON Schema, small enough to check here with plain messages and
no ``jsonschema`` package: ``type`` (object, string, number, integer, boolean, array), ``properties``, ``required``,
``enum``, ``minimum``, ``maximum``, ``items``, ``description``, ``default``, and ``additionalProperties``, which is
false on every object. A value's meaning is named by JJ CAD's own ``format``:

- ``length`` and ``angle`` (type number): a number in millimetres or degrees (architecture rule 9), or an expression
  string that may carry its unit, as Fusion's ``ValueInput`` takes a real or a string;
- ``point`` (type array): two numbers, in sketch millimetres;
- ``handle`` (type string), with ``kinds``, the kinds of entity it may name;
- ``path`` (type string): a file's path;
- ``schema`` (type object): a schema of this subset itself (the registry's export holds each command's).

``check_schema`` says what in a schema is outside the subset; ``validate`` says what in a value does not fit a
schema. Both return every problem as a plain sentence, an empty list when there is none; neither raises.
"""

from __future__ import annotations

import math
from typing import Any

TYPES = ("object", "string", "number", "integer", "boolean", "array")
KEYWORDS = ("type", "properties", "required", "enum", "minimum", "maximum", "items", "description", "default", "additionalProperties", "format", "kinds")
FORMATS = {"length": "number", "angle": "number", "point": "array", "handle": "string", "path": "string", "schema": "object"}
_WORDS = {
    "string": "text",
    "number": "a number",
    "integer": "a whole number",
    "boolean": "true or false",
    "array": "a list",
    "object": "an object of named values",
}


def empty() -> dict[str, Any]:
    """The schema of a command that takes nothing: an object with no properties."""
    return {"type": "object", "properties": {}, "additionalProperties": False}


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def check_schema(schema: Any, where: str = "the schema") -> list[str]:
    """What in ``schema`` is outside the subset, each with its place (``params.radius``)."""
    if not isinstance(schema, dict):
        return [f"{where}: is not a schema (an object of keywords), but {schema!r}"]
    found = [f"{where}: uses {key!r}, which is outside the subset JJ CAD checks (decision 188)" for key in schema if key not in KEYWORDS]
    kind = schema.get("type")
    if kind is None:
        return found + [f"{where}: has no type"]
    if kind not in TYPES:
        return found + [f"{where}: has the unknown type {kind!r}"]
    fmt = schema.get("format")
    if fmt is not None and fmt not in FORMATS:
        found.append(f"{where}: has the unknown format {fmt!r}")
    elif fmt is not None and FORMATS[fmt] != kind:
        found.append(f"{where}: has the format {fmt!r}, which goes with the type {FORMATS[fmt]}")
    if fmt == "handle" and not (isinstance(schema.get("kinds"), list) and schema["kinds"] and all(isinstance(k, str) for k in schema["kinds"])):
        found.append(f"{where}: is a handle that names no kinds")
    if "kinds" in schema and fmt != "handle":
        found.append(f"{where}: names kinds but is not a handle")
    if ("minimum" in schema or "maximum" in schema) and (
        kind not in ("number", "integer") or not all(_is_number(schema[k]) for k in ("minimum", "maximum") if k in schema)
    ):
        found.append(f"{where}: has a minimum or maximum but is not a number")
    if "enum" in schema and not (isinstance(schema["enum"], list) and schema["enum"]):
        found.append(f"{where}: has an empty enum")
    if "description" in schema and not isinstance(schema["description"], str):
        found.append(f"{where}: has a description that is not text")
    if kind == "object" and fmt != "schema":
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is not False:
            found.append(f"{where}: is an object without additionalProperties false")
        if not isinstance(properties, dict):
            return found + [f"{where}: has properties that are not an object"]
        for name in schema.get("required", []):
            if name not in properties:
                found.append(f"{where}: requires {name!r}, which is not one of its properties")
        for name, child in properties.items():
            found += check_schema(child, f"{where}.{name}" if where != "the schema" else name)
    if kind == "array" and fmt != "point":
        if "items" not in schema:
            found.append(f"{where}: is an array without items")
        else:
            found += check_schema(schema["items"], f"{where}[]")
    return found


def validate(value: Any, schema: dict[str, Any], where: str = "") -> list[str]:
    """What in ``value`` does not fit ``schema``: every problem, each a plain sentence that starts with the
    parameter's name (``radius must be at least 0.001, not 0``)."""
    name = where or "the parameters"
    kind, fmt = schema.get("type"), schema.get("format")
    if fmt in ("length", "angle"):
        if not (_is_number(value) or (isinstance(value, str) and value.strip())):
            return [f"{name} must be a number or an expression, not {value!r}"]
        if isinstance(value, str):
            return []
    elif fmt == "point":
        return (
            []
            if isinstance(value, (list, tuple)) and len(value) == 2 and all(_is_number(v) for v in value)
            else [f"{name} must be a point (two numbers), not {value!r}"]
        )
    elif fmt in ("handle", "path"):
        return [] if isinstance(value, str) and value.strip() else [f"{name} must be a {fmt}, not {value!r}"]
    elif fmt == "schema":
        return [problem.replace("the schema: ", f"{where}: " if where else "") for problem in check_schema(value)]
    elif kind == "object":
        if not isinstance(value, dict):
            return [f"{name} must be {_WORDS['object']}, not {value!r}"]
        properties = schema.get("properties", {})
        prefix = f"{where}." if where else ""
        found = [f"{prefix}{key} is missing" for key in schema.get("required", []) if key not in value]
        for key, child in properties.items():
            if key in value:
                found += validate(value[key], child, f"{prefix}{key}")
        return found + [f"{prefix}{key} is not a parameter here" for key in value if key not in properties]
    elif kind == "array":
        if not isinstance(value, (list, tuple)):
            return [f"{name} must be {_WORDS['array']}, not {value!r}"]
        return [problem for i, item in enumerate(value) for problem in validate(item, schema.get("items", {}), f"{name}[{i}]")]
    elif kind == "string" and not isinstance(value, str):
        return [f"{name} must be {_WORDS['string']}, not {value!r}"]
    elif kind == "boolean" and not isinstance(value, bool):
        return [f"{name} must be {_WORDS['boolean']}, not {value!r}"]
    elif kind == "integer" and (isinstance(value, bool) or not isinstance(value, int)):
        return [f"{name} must be {_WORDS['integer']}, not {value!r}"]
    elif kind == "number" and not _is_number(value):
        return [f"{name} must be {_WORDS['number']}, not {value!r}"]
    if "enum" in schema and value not in schema["enum"]:
        return [f"{name} must be one of {', '.join(repr(v) for v in schema['enum'])}, not {value!r}"]
    if "minimum" in schema and value < schema["minimum"]:
        return [f"{name} must be at least {schema['minimum']}, not {value!r}"]
    if "maximum" in schema and value > schema["maximum"]:
        return [f"{name} must be at most {schema['maximum']}, not {value!r}"]
    return []
