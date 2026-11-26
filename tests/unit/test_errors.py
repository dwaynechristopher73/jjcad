"""Error objects (Phase 2.5 item E6a, ``jjcad.core.errors``): a refusal is one object, every error class has a code in
the catalogue, and the geometry kernel's own text never reaches a sentence the user reads.

The raise sites are read with ``ast``, as the kernel boundary's list is (``test_kernel_boundary.py``): how many carry
only their class's general code, and how many raise a built-in exception with no code, is printed each run and held to
a recorded figure that may only fall (item E6b lowers both).
"""

from __future__ import annotations

import ast
import builtins
import json
import re
from pathlib import Path

import pytest
from OCP.Geom2dConvert import Geom2dConvert
from OCP.gp import gp_Dir
from OCP.Standard import Standard_Failure

from jjcad import api
from jjcad.core import errors
from jjcad.core.commands import SetParameter, SetParameterExpression, UndoStack
from jjcad.core.document import Document, Feature, RegenError
from jjcad.core.errors import CATALOGUE, CommandError, Fix, Worded, carry, coded, error_of, plain_words, worded
from jjcad.core.expressions import ExpressionError
from jjcad.core.registry import Registry
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.svg_export import svg_text

REPO = Path(__file__).resolve().parents[2]
PACKAGE = REPO / "jjcad"
MARKER = "ZQXMARKERWORD"  # stands for the kernel's own text: no sentence of JJ CAD holds it
BUILTIN_ERRORS = {name for name, value in vars(builtins).items() if isinstance(value, type) and issubclass(value, BaseException)}

# The raise sites of JJ CAD's own error classes that carry only their class's general code, and the raise sites of a
# built-in exception with no code (``raise ValueError("...")``), on phase-2-5 at item E6a. Neither may rise; a figure
# that falls is lowered here in the same commit.
GENERAL_SITES = 362  # 373 plain raises and nine that carry their source's code, counted as general since E6a's review; 380 since item E5a (the missing sketch and the controller's Show Dimensions given finer codes); 363 since item E6b (the modify tools' refusals and the editor's trim and extend given their own codes); 362 since item E11 (the STEP import's own sentences for a crash and a time limit carry the job's finer codes; still 362 with item E22, whose ``ends_apart`` makes the solver's two 'join them at a point first' errors and is counted as the plain raise of the solver's class it is (``GENERAL_MAKERS``))
UNCODED_SITES = 96  # 97 since item E5f (the viewer's missing view coded needs.view); 96 since item E19 (the session's refusal to save a model opened for viewing is gone: it saves)


def trees() -> list[tuple[str, ast.Module]]:
    return [(path.relative_to(REPO).as_posix(), ast.parse(path.read_text(encoding="utf-8"))) for path in sorted(PACKAGE.rglob("*.py"))]


def called(node: ast.AST) -> str:
    """The name a call calls: ``SketchError`` for ``SketchError(...)`` and for ``model.SketchError(...)``."""
    if not isinstance(node, ast.Call):
        return ""
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")


def error_classes() -> dict[str, tuple[str, str | None]]:
    """Every exception class JJ CAD defines: its name to its file and the ``code`` its own body sets (None when it
    sets none). A class is one whose base is a built-in exception or another of these, however deep."""
    found: dict[str, tuple[str, str | None]] = {}
    classes = [(name, node) for name, tree in trees() for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
    grew = True
    while grew:
        grew = False
        for file, node in classes:
            bases = {base.attr if isinstance(base, ast.Attribute) else getattr(base, "id", "") for base in node.bases}
            if node.name in found or not bases & (BUILTIN_ERRORS | set(found)):
                continue
            code = None
            for line in node.body:
                if isinstance(line, ast.Assign) and any(getattr(t, "id", "") == "code" for t in line.targets) and isinstance(line.value, ast.Constant):
                    code = line.value.value
            found[node.name] = (file, code)
            grew = True
    return found


GENERAL_MAKERS = ("ends_apart",)  # helpers that make one of JJ CAD's errors with its class's general code alone (``jjcad.solver.backend``)


def raise_sites() -> dict[str, list[str]]:
    """Every ``raise`` of a call, sorted into ``general`` (one of JJ CAD's classes with no finer code named at the
    site: a plain raise, ``coded`` with the class's own code, or ``carry``, whose code is its source's and may be a
    general one), ``finer`` (``coded`` with a code that is not the class's own) and ``uncoded`` (a built-in
    exception with no code, ``carry`` round one included); each as ``file:line``. What it cannot see: a raise of a
    name (``raise exc``), a raise made inside a helper, a class imported under another name."""
    codes = {name: code for name, (_file, code) in error_classes().items()}
    out: dict[str, list[str]] = {"general": [], "finer": [], "uncoded": []}
    for file, tree in trees():
        for node in ast.walk(tree):
            if not isinstance(node, ast.Raise) or not isinstance(node.exc, ast.Call):
                continue
            where, name = f"{file}:{node.lineno}", called(node.exc)
            if name == "carry":
                inner = called(node.exc.args[0]) if node.exc.args else ""
                out["general" if inner in codes else "uncoded" if inner in BUILTIN_ERRORS else "finer"].append(where)
            elif name == "coded":
                inner = called(node.exc.args[0]) if node.exc.args else ""
                code = node.exc.args[1].value if len(node.exc.args) > 1 and isinstance(node.exc.args[1], ast.Constant) else None
                out["general" if inner in codes and code == codes[inner] else "finer"].append(where)
            elif name in codes or name in GENERAL_MAKERS:
                out["general"].append(where)
            elif name in BUILTIN_ERRORS:
                out["uncoded"].append(where)
    return out


def codes_given() -> set[str]:
    """Every code a ``coded(...)`` call, or a refusal function's ``said(...)`` (item E6b), names as a literal, anywhere
    in the package."""
    given = set()
    for _file, tree in trees():
        for node in ast.walk(tree):
            if called(node) in ("coded", "said") and len(node.args) > 1 and isinstance(node.args[1], ast.Constant):  # type: ignore[attr-defined]
                given.add(node.args[1].value)  # type: ignore[attr-defined]
    return given


def test_every_error_class_has_its_own_code_in_the_catalogue():
    classes = error_classes()
    print(f"\n{len(classes)} error classes: {', '.join(f'{name} {code}' for name, (_file, code) in sorted(classes.items()))}")
    assert len(classes) >= 18, sorted(classes)
    missing = sorted(f"{name} ({file})" for name, (file, code) in classes.items() if code not in CATALOGUE)
    assert not missing, f"these error classes carry no code of the catalogue: {missing}"
    codes = [code for _file, code in classes.values()]
    assert len(set(codes)) == len(codes), f"two classes share one general code: {sorted(codes)}"


def errors_api_major() -> int:
    from jjcad import api

    return api.API_MAJOR


def test_the_catalogue_is_dotted_codes_each_with_one_line_and_none_is_unused():
    for code, meaning in CATALOGUE.items():
        assert re.fullmatch(r"[a-z_]+(\.[a-z_]+)+", code), f"{code!r} is not a dotted code"
        assert meaning.endswith(".") and "\n" not in meaning and len(meaning) > 20, f"{code}: {meaning!r} is not one plain line"
    # a code is used when a class carries it, a raise site gives it, or the handles' module or the typed run's names
    # it, or the permission classes' (each builds its codes into an error object where it answers, never raised: a
    # lookup's four, a refused run's, a class's three), or the jobs' (a job's end is an error object it holds: item E11),
    # or the add-on manifest's (``addons.refuse`` builds each refusal with its code: item E12)
    named = {
        node.value
        for file, tree in trees()
        if file in ("jjcad/core/handles.py", "jjcad/core/execute.py", "jjcad/core/permission.py", "jjcad/core/jobs.py", "jjcad/core/addons.py")
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in CATALOGUE
    }
    used = {code for _file, code in error_classes().values()} | codes_given() | named | {errors.KERNEL, errors.INTERNAL}
    assert codes_given() <= set(CATALOGUE), f"given at a raise site and not in the catalogue: {sorted(codes_given() - set(CATALOGUE))}"
    # a code no longer given stays for a major version before it goes (architecture rule 7), each named here with its
    # line saying so: ``file.view_only`` since API 1.39 (item E19: an opened STEP model saves)
    deprecated = {"file.view_only"}
    assert errors_api_major() == 1 or not deprecated, "API 2 is where the deprecated codes go: take them out of the catalogue and this list"
    assert all("Deprecated since API" in CATALOGUE[code] and "removed at API 2" in CATALOGUE[code] for code in deprecated)
    assert not deprecated & used, f"listed as deprecated and still given: {sorted(deprecated & used)}"
    used |= deprecated
    assert set(CATALOGUE) == used, f"in the catalogue and given nowhere: {sorted(set(CATALOGUE) - used)}"
    assert errors.catalogue() == [{"code": code, "meaning": CATALOGUE[code]} for code in sorted(CATALOGUE)]


def test_the_raise_sites_with_only_a_general_code_or_none_are_counted_and_may_only_fall():
    sites = raise_sites()
    print(
        f"\nraise sites: {len(sites['general'])} carry only their class's general code, {len(sites['finer'])} a finer one, "
        f"{len(sites['uncoded'])} raise a built-in exception with no code"
    )
    assert len(sites["general"]) == GENERAL_SITES, (
        f"{len(sites['general'])} raise sites carry only their class's general code and {GENERAL_SITES} are recorded: a new site "
        "gives a finer code with coded(); a figure that fell is lowered in this file"
    )
    assert len(sites["uncoded"]) == UNCODED_SITES, (
        f"{len(sites['uncoded'])} raise sites raise a built-in exception with no code and {UNCODED_SITES} are recorded: a new "
        "refusal raises one of JJ CAD's classes or gives a code with coded(); a figure that fell is lowered in this file"
    )


def test_error_of_gives_the_code_the_sentence_what_is_at_fault_and_the_fix_and_survives_to_dict_and_back():
    fix = Fix("sketch.toggle_driven", {"dimension": "d2"}, "Make d2 driven")
    exc = coded(SketchError("d2 would over-constrain the sketch"), "sketch.refused", params=["value"], ids=["d2", "L1"], fixes=[fix], detail="dof -1")
    error = error_of(exc)
    assert (error.code, error.message, error.params, error.ids, error.fixes) == (
        "sketch.refused",
        "d2 would over-constrain the sketch",
        ("value",),
        ("d2", "L1"),
        (fix,),
    )
    assert error.detail == "dof -1" and error.severity == "error"
    data = json.loads(json.dumps(error.to_dict()))  # JSON-ready as it stands
    assert data == {
        "code": "sketch.refused",
        "message": "d2 would over-constrain the sketch",
        "params": ["value"],
        "ids": ["d2", "L1"],
        "fixes": [{"command": "sketch.toggle_driven", "params": {"dimension": "d2"}, "label": "Make d2 driven"}],
        "detail": "dof -1",
        "severity": "error",
    }
    assert CommandError.from_dict(data) == error
    # a class's general code, with nothing at fault named; a KeyError's sentence without its quotes
    assert error_of(SketchError("no")) == CommandError("sketch.refused", "no")
    assert error_of(coded(KeyError("No body 'Body9' exists"), "feature.body.missing", ids=["Body9"])).message == "No body 'Body9' exists"
    # a reworded refusal keeps the code and what was at fault
    kept = error_of(carry(ExpressionError("L cannot be 5: d2 would over-constrain the sketch"), exc))
    assert (kept.code, kept.ids, kept.fixes, kept.detail) == ("sketch.refused", ("d2", "L1"), (fix,), "dof -1")
    with pytest.raises(ValueError, match="not a code of the error catalogue"):
        coded(SketchError("no"), "sketch.no_such_code")
    with pytest.raises(ValueError, match="not a severity"):
        CommandError("sketch.refused", "no", severity="fatal")


def test_a_kernel_exception_and_an_unknown_one_become_plain_sentences_with_their_text_in_the_detail_only():
    with pytest.raises(Exception) as raised:  # noqa: PT011 - OCCT's own class, a direct child of Exception
        gp_Dir(0, 0, 0)
    kernel = error_of(raised.value)
    assert kernel.code == "internal.kernel" and kernel.message == "The geometry kernel could not make the shape."
    assert "zero norm" in str(raised.value) and "zero norm" in kernel.detail and "Standard_ConstructionError" in kernel.detail
    assert plain_words(raised.value) == kernel.message  # what a window that caught it shows
    unknown = error_of(IndexError(f"list index {MARKER}"))
    assert unknown.code == "internal.error" and MARKER not in unknown.message and MARKER in unknown.detail
    assert unknown.message == "JJ CAD met a fault of its own and could not finish. The log has the detail."
    assert plain_words(SketchError("L1 is fixed")) == "L1 is fixed"
    assert plain_words(KeyError("No element named 'F:9'")) == str(KeyError("No element named 'F:9'"))  # as str gave it before E6a
    # an exception of another library with a ``code`` of its own is not taken for a coded one
    assert error_of(SystemExit(2)).code == "internal.error"


class Breaks(Feature):
    """A feature the kernel fails once ``L`` passes 10, with the kernel's own text; and one that fails with a plain
    Python exception when ``L`` is under 0."""

    type_name = "Breaks"

    def execute(self, ctx) -> None:
        length = ctx.resolve("L")
        if length > 10:
            raise Standard_Failure(f"BRep_API: {MARKER} command not done")
        if length < 0:
            raise ZeroDivisionError(f"{MARKER} by zero")


def breaking_document() -> Document:
    document = Document()
    document.parameters["L"] = 5.0
    document.add_feature(Breaks("Breaks1"))
    document.regenerate()
    return document


def test_a_feature_the_kernel_fails_is_refused_in_a_plain_sentence_and_the_kernels_text_stays_in_the_detail(caplog):
    document = breaking_document()
    document.parameters["L"] = 20.0
    with pytest.raises(RegenError) as raised:
        document.regenerate()
    assert str(raised.value) == "Breaks1 could not be rebuilt: the geometry kernel could not make its shape."
    error = error_of(raised.value)
    assert (error.code, error.ids) == ("internal.kernel", ("Breaks1",)) and MARKER in error.detail and MARKER not in error.message
    assert MARKER in caplog.text  # the log keeps the kernel's own words
    document.parameters["L"] = -1.0
    with pytest.raises(RegenError) as raised:
        document.regenerate()
    assert str(raised.value) == "Breaks1 could not be rebuilt: JJ CAD met a fault of its own. The log has the detail."
    assert error_of(raised.value).code == "internal.error" and MARKER in error_of(raised.value).detail


def test_a_refused_parameter_edit_names_the_feature_in_plain_words_and_carries_its_code_in_the_commands_error():
    document = breaking_document()
    undo = UndoStack()
    with pytest.raises(ExpressionError) as raised:
        undo.push(SetParameter(document, "L", 20.0))
    assert str(raised.value) == "L cannot be 20: Breaks1 could not be rebuilt: the geometry kernel could not make its shape."
    error = error_of(raised.value)
    assert (error.code, error.ids) == ("internal.kernel", ("Breaks1",)) and MARKER in error.detail and MARKER not in error.message
    assert document.parameters["L"]["value"] == 5.0 and not undo.can_undo  # refused whole, as before


def test_a_coded_cause_keeps_its_own_words_and_its_code_through_a_regeneration():
    document = Document()
    document.add_feature(Breaks("Breaks1"))  # no parameter L
    with pytest.raises(RegenError) as raised:
        document.regenerate()
    assert str(raised.value) == "Breaks1 (Breaks): Unknown parameter 'L'"  # word for word as before E6a
    error = error_of(raised.value)
    assert (error.code, error.params, error.ids) == ("feature.parameter.unknown", ("L",), ("Breaks1",))


def test_export_svg_of_a_curve_the_kernel_cannot_write_says_so_by_the_curves_id_in_plain_words(monkeypatch):
    sketch = Sketch()
    spline = make_spline(sketch, [(0, 0), (10, 5), (20, -3), (30, 4)])

    def refuse(_curve):
        raise Standard_Failure(f"Geom2dConvert: {MARKER} conversion not done")

    monkeypatch.setattr(Geom2dConvert, "CurveToBSplineCurve_s", staticmethod(refuse))
    with pytest.raises(SketchError) as raised:
        svg_text(sketch)
    assert str(raised.value) == f"{spline.id} cannot be written: its curve could not be turned into Bezier curves"
    error = error_of(raised.value)
    assert error.code == "export.curve.unwritable" and MARKER in error.detail and "Standard_Failure" in error.detail


def test_a_window_showing_a_caught_exception_writes_the_detail_it_keeps_off_the_screen_to_the_log(caplog):
    """E6a's review, major 3: the kernel's own words, once on screen, went nowhere at the windows that never logged."""
    caplog.set_level("WARNING")
    assert plain_words(Standard_Failure(f"BRep_API: {MARKER} command not done")) == "The geometry kernel could not make the shape."
    assert f"internal.kernel: Standard_Failure: BRep_API: {MARKER} command not done" in caplog.text
    caplog.clear()
    refusal = coded(
        SketchError("S1 cannot be written: its curve could not be turned into a spline"), "export.curve.unwritable", detail=f"Standard_Failure: {MARKER}"
    )
    assert plain_words(refusal) == "S1 cannot be written: its curve could not be turned into a spline" and MARKER in caplog.text
    caplog.clear()
    assert plain_words(SketchError("L1 is fixed")) == "L1 is fixed" and caplog.text == ""  # nothing kept back, nothing logged


def test_a_refusal_kept_as_text_in_a_table_of_errors_keeps_its_code_for_the_exception_raised_from_it():
    """E6a's review, blocker 2: ``evaluate_parameters`` gives its errors as text by name, and the code was lost there."""
    text = worded(coded(ExpressionError("foo is not a parameter or dimension name"), "expression.name.unknown", params=["foo"]))
    assert (
        isinstance(text, Worded)
        and text == "foo is not a parameter or dimension name"
        and json.dumps({"d1": text}) == '{"d1": "foo is not a parameter or dimension name"}'
    )
    again = error_of(carry(SketchError(text), text))
    assert (again.code, again.params, again.message) == ("expression.name.unknown", ("foo",), "foo is not a parameter or dimension name")
    plain = worded(ValueError("no code"))
    assert error_of(carry(SketchError(plain), plain)).code == "sketch.refused"  # nothing to carry: the class's own
    # the real path: a parameter set to an unknown name, through the table of errors
    document = Document()
    with pytest.raises(ExpressionError) as raised:
        UndoStack().push(SetParameterExpression(document, "W", "foo"))
    assert str(raised.value) == "foo is not a parameter or dimension name"
    assert (error_of(raised.value).code, error_of(raised.value).params) == ("expression.name.unknown", ("foo",))


def test_a_fix_and_an_error_that_holds_one_can_be_hashed():
    fix = Fix("sketch.toggle_driven", {"dimension": "d2"}, "Make d2 driven")
    assert hash(fix) == hash(Fix("sketch.toggle_driven", {"dimension": "d2"}, "Make d2 driven"))
    assert len({CommandError("sketch.refused", "no", fixes=(fix,)), CommandError("sketch.refused", "no", fixes=(fix,))}) == 1


def test_the_registrys_export_holds_the_catalogue_sorted_by_code():
    data = api.registry_json(Registry())
    assert data["errors"] == errors.catalogue() and [row["code"] for row in data["errors"]] == sorted(CATALOGUE)
    assert Registry.check_export(data) == []
    assert dict(api.ERROR_CODES) == CATALOGUE and api.error_of is error_of and api.coded is coded
    with pytest.raises(TypeError):  # an add-on reads the catalogue and cannot add to it
        api.ERROR_CODES["addon.code"] = "An add-on's own code."  # type: ignore[index]
