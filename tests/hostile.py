"""Every registered command meets hostile values (Phase 2.5 item E23, decision 354): the walk's shared parts.

The walk takes each command's record (``CommandSpec``: its parameters' schema and its example, with the start the
example needs) and asks the command again and again with one thing in its values made hostile (``variants``): the
values not an object at all, nothing given, a required key left out, a key it does not have, and, at each place of the
example's values, a value of the wrong type, an empty, blank or huge string, a name that names nothing, zero, a
negative, a tiny, an enormous and a non-finite number, an empty and a huge list. A path is only ever given inside the
walk's own folder (invariant 7). Each ask starts again from the example's start on a new design with no window
(``judge``), and may end two ways:

- a result: the command was done;
- a refusal with its code: a code of the catalogue that is not a fault's (``internal.error``, ``internal.kernel``)
  and a sentence, and the design as it was: its state dump, the design as a save holds it, the open sketch's working
  copy, the undo list and the changed mark all equal what they were before the ask.

Anything else is a fault: an exception that reached ``execute`` (a fault's code), a refusal that changed something,
an ask that hung (no answer within ``TIME_LIMIT``) or a process that died. The asks run in a process of their own
(``Walker``, E20's ``Reader`` with this module's server), so a hang is stopped and a crash takes only the process.
An input that showed a fault is kept under ``tests/data/fuzz/commands/`` (E20's ``keep``) and asked again by the
normal suite from then on.

Two profiles, as E20's (``JJCAD_FUZZ_PROFILE``): ``short`` in the suite, a fixed sample of each command's variants
from a fixed seed; ``deep`` for the fuzz step run by event (``tools/nightly.py --only fuzz``, decision 333): every
variant of every command.
"""

from __future__ import annotations

import copy
import json
import math
import os
import random
import sys
import tempfile
from pathlib import Path
from typing import Any

from tests import fuzzing

KIND = "commands"
fuzzing.EXTENSION.setdefault(KIND, ".json")
TMP = "{tmp}"  # the ask's own folder in a value, as the examples write it (E5f), filled when it is asked
SAMPLE = 8  # the short profile's variants asked of each command, beyond the five every command is asked
TIME_LIMIT = 30.0  # seconds one ask may take, its start included

HUGE_TEXT = "W" * 4000
STRINGS = ("", " ", "\x00", "é中‮", HUGE_TEXT, "Nothing99", "Nothing99.end", "L999.start", "1e400", "-5", "0", "abc", "1/0", "nan", "(")
NUMBERS = (0, -0.0, -1, -1e-9, 5e-324, 1e-12, 1e9, 1e15, 1e50, 1e99, 1e100, 1.5e100, 1e101, 1e308, -1e308, float("inf"), float("-inf"), float("nan"), 10**400)
INTEGERS = (0, -1, 2**31, 2**63, 10**30, -(10**30), 10**400)  # the last past any float, which JSON may hold (item E8d)
WRONG = {
    "string": (5, None, [], {}, True),
    "number": ("ten", None, [], True),
    "integer": (1.5, "3", None, True),
    "boolean": (0, "yes", None),
    "array": ("x", {}, 5, None),
    "object": ([], "x", 5, None),
}


# -- the variants ----------------------------------------------------------------------------------------------------


def filled(value: Any, tmp: str) -> Any:
    """``value`` with ``{tmp}`` made the walk's folder (E5f's example)."""
    return json.loads(json.dumps(value).replace("{tmp}", tmp.replace("\\", "/")))


def _kind(value: Any, schema: dict[str, Any] | None) -> str:
    """The type a place holds: its schema's, else its example value's."""
    if isinstance(schema, dict):
        fmt = schema.get("format")
        if fmt in ("length", "angle"):
            return "length"
        if fmt in ("handle", "path"):
            return fmt
        if schema.get("type") in WRONG:
            return schema["type"]
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "string"


def _is_path(key: str, schema: dict[str, Any] | None) -> bool:
    """A file's path by its schema's format (``sketch.drag``'s ``path`` is a list of places); by its name only where
    no schema says."""
    if isinstance(schema, dict):
        return schema.get("format") == "path"
    return key in ("path", "file")


def _paths(example: Any) -> list[tuple[str, str]]:
    """Hostile paths, every one inside the ask's own folder (``{tmp}``, filled when it is asked): a folder that is not
    there, the folder itself, a name too long for Windows, a NUL inside it, a name with no extension and one of
    another kind."""
    suffix = Path(example).suffix if isinstance(example, str) else ""
    base = TMP
    return [
        ("a folder that is not there", f"{base}/no such folder/x{suffix}"),
        ("the folder itself", base),
        ("a name too long", f"{base}/{'n' * 300}{suffix}"),
        ("a NUL in the name", f"{base}/a\x00b{suffix}"),
        ("no extension", f"{base}/plain"),
        ("another kind of file", f"{base}/x.txt"),
        ("blank", " "),
    ]


def hostile(value: Any, schema: dict[str, Any] | None, key: str) -> list[tuple[str, Any]]:
    """The hostile values for one place, each with its words."""
    if _is_path(key, schema):
        return _paths(value)
    kind = _kind(value, schema)
    out: list[tuple[str, Any]] = []
    if kind in ("string", "handle"):
        out += [(f"text {s[:12]!r}{'...' if len(s) > 12 else ''}", s) for s in STRINGS]
        out += [(f"the wrong type {w!r}", w) for w in WRONG["string"]]
    elif kind == "length":
        out += [(f"the number {n!r}", n) for n in NUMBERS] + [
            (f"the expression {s!r}", s) for s in ("1e400", "-5", "0", "abc", "1/0", "", "0.0000005", "1e-12 mm")
        ]
        out += [(f"the wrong type {w!r}", w) for w in WRONG["number"]]
    elif kind == "number":
        out += [(f"the number {n!r}", n) for n in NUMBERS] + [(f"the wrong type {w!r}", w) for w in WRONG["number"]]
    elif kind == "integer":
        out += [(f"the whole number {n!r}", n) for n in INTEGERS] + [(f"the wrong type {w!r}", w) for w in WRONG["integer"]]
    elif kind == "boolean":
        out += [(f"the wrong type {w!r}", w) for w in WRONG["boolean"]]
    elif kind == "array":
        out += [("an empty list", [])] + [(f"the wrong type {w!r}", w) for w in WRONG["array"]]
        if isinstance(value, list) and value:
            out += [("the first item 500 times", [copy.deepcopy(value[0]) for _ in range(500)]), ("a list of nothing", [None])]
    elif kind == "object":
        out += [("an empty object", {}), ("a key it does not have", {**(value if isinstance(value, dict) else {}), "mistyped": 1})]
        out += [(f"the wrong type {w!r}", w) for w in WRONG["object"]]
    return out


MISSING = object()  # a place the example leaves out


def _places(value: Any, schema: dict[str, Any] | None, where: tuple = ()):
    """Every place of an example's values, the deepest first beneath each: (its path, its value, its schema); and,
    in every object met, each optional value the example leaves out (``MISSING``), an object's own values inside an
    object made for them (the review's major 2)."""
    if isinstance(value, dict):
        props = schema.get("properties", {}) if isinstance(schema, dict) else {}
        props = props if isinstance(props, dict) else {}
        for key in value:
            child = props.get(key)
            yield from _places(value[key], child, (*where, key))
            yield (*where, key), value[key], child
        for key, child in sorted(props.items()):
            if key not in value:
                yield (*where, key), MISSING, child
                if isinstance(child, dict) and child.get("type") == "object" and child.get("properties"):
                    yield from _places({}, child, (*where, key))
    elif isinstance(value, list):
        items = schema.get("items") if isinstance(schema, dict) else None
        for i, item in enumerate(value):
            yield from _places(item, items, (*where, i))
            yield (*where, i), item, items


def _put(params: Any, where: tuple, value: Any) -> Any:
    out = copy.deepcopy(params)
    target = out
    for step in where[:-1]:
        if isinstance(target, dict) and step not in target:
            target[step] = {}  # an object the example leaves out, made to hold one value
        target = target[step]
    target[where[-1]] = value
    return out


def variants(spec: Any) -> list[tuple[str, Any]]:
    """Every hostile ask of one command, each with its words: the five every command is asked first. A path names
    the ask's own folder as ``{tmp}``, filled when it is asked (``judge``)."""
    example = spec.example if isinstance(spec.example, dict) else {}
    params = copy.deepcopy(example.get("params") or {})
    schema = spec.params if isinstance(spec.params, dict) else {"type": "object", "properties": {}}
    out: list[tuple[str, Any]] = [
        ("values that are not an object: None", None),
        ("values that are a list", []),
        ("values that are text", "x"),
        ("nothing given", {}),
        ("a key it does not have", {**params, "mistyped": 1}),
    ]
    out += [(f"without {key}", {k: v for k, v in params.items() if k != key}) for key in schema.get("required", []) if key in params]
    for where, value, child in _places(params, schema):
        name = ".".join(str(step) for step in where)
        out += [(f"{name} = {words}", _put(params, where, bad)) for words, bad in hostile(None if value is MISSING else value, child, str(where[-1]))]
    return out


def sample(asks: list[tuple[str, Any]], command_id: str, profile: str = fuzzing.PROFILE, seed: int | None = None) -> list[tuple[str, Any]]:
    """The asks a profile makes of one command: every one deep; short, the first five and a fixed sample of the rest."""
    if profile == "deep" or len(asks) <= 5 + SAMPLE:
        return asks
    rng = random.Random(f"{fuzzing.start_seed() if seed is None else seed}:{command_id}")
    return asks[:5] + rng.sample(asks[5:], SAMPLE)


# -- one ask, judged -------------------------------------------------------------------------------------------------


def _numbers(value: Any):
    """Every number in a design's saved form, booleans aside."""
    if isinstance(value, float):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _numbers(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _numbers(item)


def _plain(value: Any) -> str:
    return json.dumps(value, sort_keys=True, default=repr)


def snapshot(session: Any) -> dict[str, str]:
    """What a refusal must leave as it was: the state dump, the design as a save holds it, the open sketch's working
    copy, the undo list (by the steps themselves) and the changed mark."""
    from jjcad import api

    editor = session.active_sketch
    return {
        "the state dump": _plain(api.state_dump(session)),
        "the design as a save holds it": _plain(session.document.serialize()),
        "the open sketch": _plain(editor.sketch.to_params()) if editor is not None and hasattr(editor, "sketch") else "",
        "the undo list": _plain([id(step) for step in session.undo._undo] + ["|"] + [id(step) for step in session.undo._redo]),
        "the changed mark": _plain(bool(session.dirty)),
    }


def start(registry: Any, spec: Any, tmp: str) -> Any:
    """A new design with no window and the example's start run on it, each step typed and done."""
    from jjcad.core.session import Session

    session = Session(registry)
    example = spec.example if isinstance(spec.example, dict) else {}
    for step, values in filled(example.get("start") or [], tmp):
        done = session.execute(step, values)
        if not done.ok:
            raise RuntimeError(f"{spec.id}'s start: {step} {values} was refused: {done.error}")
    return session


def judge(registry: Any, command_id: str, params: Any, tmp: str) -> dict[str, Any]:
    """Ask ``command_id`` with ``params`` from its example's start, in a folder of the ask's own made inside ``tmp``
    (``{tmp}`` in the start and the values): ``done``, ``refused`` (with its code), or ``fault`` with the words saying
    what was wrong."""
    from jjcad.core.errors import CATALOGUE, INTERNAL, KERNEL

    spec = registry.command(command_id)
    here = tempfile.mkdtemp(prefix="ask", dir=tmp)
    session = start(registry, spec, here)
    params = filled(params, here)
    before = snapshot(session)
    try:
        result = session.execute(command_id, params, source="script")
    except BaseException as exc:  # noqa: BLE001 - execute must answer: anything raised is the walk's finding
        return {"verdict": "fault", "words": f"execute raised {type(exc).__name__}: {str(exc)[:300]}"}
    if result.ok:  # done: and no number the design holds is other than finite (E20's "bad", the review's note)
        bad = next((n for n in _numbers(session.document.serialize()) if not math.isfinite(n)), None)
        if bad is not None:
            return {"verdict": "fault", "words": f"it was done and the design holds the number {bad!r}"}
        editor = session.active_sketch  # and the model's own checks (item E25): the design, the open sketch's working copy
        wrong = session.document.check() + (editor.sketch.check() if editor is not None and hasattr(editor, "sketch") else [])
        return {"verdict": "done"} if not wrong else {"verdict": "fault", "words": f"it was done and the design is wrong inside: {wrong[0]}"}
    error = result.error
    code = getattr(error, "code", "")
    if code in (INTERNAL, KERNEL) or code not in CATALOGUE or not getattr(error, "message", ""):
        detail = str(getattr(error, "detail", "") or getattr(error, "message", ""))[:300]
        return {"verdict": "fault", "code": code, "words": f"it ended in {code or 'no code'}, not a refusal: {detail}"}
    after = snapshot(session)
    changed = [what for what in before if before[what] != after[what]]
    if changed:
        return {"verdict": "fault", "code": code, "words": f"it was refused ({code}) and changed {', '.join(changed)}"}
    return {"verdict": "refused", "code": code}


# -- the asks in a process of their own (E20's reader) -------------------------------------------------------------


def _serve() -> None:
    """The walk's process: one answer line for each ask line (``{"command", "params", "tmp"}`` as JSON)."""
    import logging

    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry

    logging.disable(logging.CRITICAL)  # a refused command logs; the walk asks thousands
    PluginManager(registry).discover_builtin()
    for line in sys.stdin:
        ask = json.loads(line)
        try:
            answer = judge(registry, ask["command"], ask["params"], ask["tmp"])
        except BaseException as exc:  # noqa: BLE001 - a start that failed is the walk's own fault, said as one
            answer = {"verdict": "fault", "words": f"the walk could not ask it: {type(exc).__name__}: {str(exc)[:300]}"}
        sys.stdout.write(json.dumps(answer) + "\n")
        sys.stdout.flush()


class Walker(fuzzing.Reader):
    """The asks in a process of their own, its folder the walk's, its data folder the test's (invariant 7)."""

    SERVE = "from tests.hostile import _serve; _serve()"

    def __init__(self, folder: Path, data: Path, time_limit: float = TIME_LIMIT, serve: str = SERVE) -> None:
        super().__init__(time_limit, serve)
        self.cwd, self.env = str(folder), {**os.environ, "JJCAD_DATA_DIR": str(data), "PYTHONPATH": str(fuzzing.REPO)}

    def ask(self, command_id: str, params: Any, tmp: Path) -> dict[str, Any]:
        return self.send(json.dumps({"command": command_id, "params": params, "tmp": str(tmp)}))


# -- the inputs kept -------------------------------------------------------------------------------------------------


def kept() -> list[dict[str, Any]]:
    """The asks that ever showed a fault, each as it was kept."""
    return [json.loads(path.read_text(encoding="utf-8")) for path in fuzzing.kept(KIND)]


def keep(command_id: str, words: str, params: Any, answer: dict[str, Any], folder: Path | None = None) -> Path:
    """Keep an ask that showed a fault (E20's ``keep``, named by its bytes); its folder is still ``{tmp}``, so asking
    it again writes only in that ask's own folder."""
    data = json.dumps({"command": command_id, "ask": words, "params": params, "found": answer.get("words", "")}, indent=1)
    return fuzzing.keep(KIND, data.encode("utf-8"), folder)


def signature(answer: dict[str, Any]) -> tuple[str, str, str]:
    """What tells one fault from another (E20's rule): a walk keeps the first ask that shows each."""
    return (str(answer.get("verdict")), str(answer.get("code", "")), str(answer.get("words", ""))[:80])


def a_fault(answer: dict[str, Any]) -> bool:
    return answer.get("verdict") not in ("done", "refused")
