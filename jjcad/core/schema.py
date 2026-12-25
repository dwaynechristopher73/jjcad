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
- ``data`` (type object; item E7): a JSON object whose keys are not fixed here, because they are ids (the state dump
  holds a sketch's entities by id); its ``description`` names the document that says what it holds.

One more format, ``schema`` (type object: a value that is itself a schema of this subset), is the registry's own, for
its export (``REGISTRY_SCHEMA``); a command's parameters may not use it, since it would hide what is inside from the
check (``check_schema(..., own=True)`` allows it).

``check_schema`` says what in a schema is outside the subset; ``validate`` says what in a value does not fit a
schema. Both return every problem as a plain sentence, an empty list when there is none; neither raises.
"""

from __future__ import annotations

import math
from typing import Any

TYPES = ("object", "string", "number", "integer", "boolean", "array")
KEYWORDS = ("type", "properties", "required", "enum", "minimum", "maximum", "items", "description", "default", "additionalProperties", "format", "kinds")
FORMATS = {"length": "number", "angle": "number", "point": "array", "handle": "string", "path": "string", "schema": "object", "data": "object"}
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
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # a whole number past the largest float (10**400, which JSON may hold): no size of anything
        return False


SAID = 200  # the most characters of a value a refusal quotes


def _said(value: Any) -> str:
    """A value as a refusal quotes it, cut where it runs on. A whole number of thousands of digits is one Python will
    not write out at all (``sys.set_int_max_str_digits``)."""
    try:
        text = repr(value)
    except ValueError:
        return "a value with a number too long to write out"
    return text if len(text) <= SAID else f"{text[:SAID]}..."


def check_schema(schema: Any, where: str = "the schema", own: bool = False) -> list[str]:
    """What in ``schema`` is outside the subset, each with its place (``params.radius``). ``own`` allows the format
    ``schema``, which only the registry's own export schema uses."""
    if not isinstance(schema, dict):
        return [f"{where}: is not a schema (an object of keywords), but {schema!r}"]
    found = [f"{where}: uses {key!r}, which is outside the subset JJ CAD checks (decision 188)" for key in schema if key not in KEYWORDS]
    kind = schema.get("type")
    if kind is None:
        return found + [f"{where}: has no type"]
    if not isinstance(kind, str) or kind not in TYPES:
        return found + [f"{where}: has the unknown type {kind!r}"]
    fmt = schema.get("format")
    if fmt is not None and (not isinstance(fmt, str) or fmt not in FORMATS):
        found.append(f"{where}: has the unknown format {fmt!r}")
        fmt = None
    elif fmt == "schema" and not own:
        return found + [f"{where}: has the format 'schema', which only the registry's own export uses"]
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
    for key in ("properties", "required", "additionalProperties"):
        if key in schema and kind != "object":
            found.append(f"{where}: has {key} but is not an object")
    if "items" in schema and kind != "array":
        found.append(f"{where}: has items but is not an array")
    if fmt == "data" and any(key in schema for key in ("properties", "required", "additionalProperties")):
        found.append(f"{where}: is data, whose keys are not fixed, and takes no properties")
    elif fmt == "data" and not schema.get("description"):
        found.append(f"{where}: is data with no description naming what it holds")
    if kind == "object" and fmt not in ("schema", "data"):
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        if schema.get("additionalProperties") is not False:
            found.append(f"{where}: is an object without additionalProperties false")
        if not isinstance(properties, dict):
            return found + [f"{where}: has properties that are not an object"]
        if not (isinstance(required, list) and all(isinstance(name, str) for name in required)):
            found.append(f"{where}: has a required that is not a list of names")
            required = []
        for name in required:
            if name not in properties:
                found.append(f"{where}: requires {name!r}, which is not one of its properties")
        for name, child in properties.items():
            found += check_schema(child, f"{where}.{name}" if where != "the schema" else name, own)
    if kind == "array" and fmt == "point" and "items" in schema:
        found.append(f"{where}: is a point, which is two numbers and takes no items")
    elif kind == "array" and fmt != "point":
        if "items" not in schema:
            found.append(f"{where}: is an array without items")
        else:
            found += check_schema(schema["items"], f"{where}[]", own)
    if "default" in schema and not found:
        misfit = validate(schema["default"], {key: value for key, value in schema.items() if key != "default"}, "the default")
        found += [f"{where}: has a default that does not fit it: {problem}" for problem in misfit]
    return found


def validate(value: Any, schema: dict[str, Any], where: str = "") -> list[str]:
    """What in ``value`` does not fit ``schema``: every problem, each a plain sentence that starts with the
    parameter's name (``radius must be at least 0.001, not 0``)."""
    name = where or "the parameters"
    kind, fmt = schema.get("type"), schema.get("format")
    if fmt in ("length", "angle"):
        if not (_is_number(value) or (isinstance(value, str) and value.strip())):
            return [f"{name} must be a number or an expression, not {_said(value)}"]
        if isinstance(value, str):
            return []
    elif fmt == "point":
        return (
            []
            if isinstance(value, (list, tuple)) and len(value) == 2 and all(_is_number(v) for v in value)
            else [f"{name} must be a point (two numbers), not {_said(value)}"]
        )
    elif fmt in ("handle", "path"):
        # a NUL names no file and no entity, and the file system refuses it (item E23)
        return [] if isinstance(value, str) and value.strip() and "\x00" not in value else [f"{name} must be a {fmt}, not {_said(value)}"]
    elif fmt == "schema":
        return check_schema(value, where or "the schema")
    elif fmt == "data":
        return [] if isinstance(value, dict) else [f"{name} must be {_WORDS['object']}, not {_said(value)}"]
    elif kind == "object":
        if not isinstance(value, dict):
            return [f"{name} must be {_WORDS['object']}, not {_said(value)}"]
        properties = schema.get("properties", {})
        prefix = f"{where}." if where else ""
        found = [f"{prefix}{key} is missing" for key in schema.get("required", []) if key not in value]
        for key, child in properties.items():
            if key in value:
                found += validate(value[key], child, f"{prefix}{key}")
        return found + [f"{prefix}{key} is not a parameter here" for key in value if key not in properties]
    elif kind == "array":
        if not isinstance(value, (list, tuple)):
            return [f"{name} must be {_WORDS['array']}, not {_said(value)}"]
        return [problem for i, item in enumerate(value) for problem in validate(item, schema.get("items", {}), f"{name}[{i}]")]
    elif kind == "string" and not isinstance(value, str):
        return [f"{name} must be {_WORDS['string']}, not {_said(value)}"]
    elif kind == "boolean" and not isinstance(value, bool):
        return [f"{name} must be {_WORDS['boolean']}, not {_said(value)}"]
    elif kind == "integer" and (isinstance(value, bool) or not isinstance(value, int)):
        return [f"{name} must be {_WORDS['integer']}, not {_said(value)}"]
    elif kind == "number" and not _is_number(value):
        return [f"{name} must be {_WORDS['number']}, not {_said(value)}"]
    if "enum" in schema and value not in schema["enum"]:
        return [f"{name} must be one of {', '.join(repr(v) for v in schema['enum'])}, not {_said(value)}"]
    if "minimum" in schema and value < schema["minimum"]:
        return [f"{name} must be at least {schema['minimum']}, not {_said(value)}"]
    if "maximum" in schema and value > schema["maximum"]:
        return [f"{name} must be at most {schema['maximum']}, not {_said(value)}"]
    return []
