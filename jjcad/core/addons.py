"""The add-on manifest (Phase 2.5 item E12; decisions 122, 196, 237 and 238).

A third-party add-on is a folder (in JJ CAD's own ``plugins`` folder, or an installed package that names an entry
point in the ``jjcad.plugins`` group) holding an ``addon.json`` beside its Python source. The loader reads and checks
the manifest before it imports anything of the add-on (``jjcad.core.plugins``):

=============  ========================================================================================================
``id``         the add-on's name: the owner of everything it registers, saved with each feature of its types
``version``    any text (Fusion's "can be any string"), saved with each feature beside the id
``api``        the API versions it was written for, as clauses such as ``">=1.36, <2"`` (``>=``, ``>``, ``<=``, ``<``,
               ``==``, ``!=`` and a version of one to three numbers); the running ``API_VERSION`` must meet every clause
``type``       ``addon`` (the one kind of add-on this build loads)
``entry``      the file JJ CAD imports, relative to the folder (``__init__.py``); for an entry point, the package's own
``permissions`` each permission class its commands use, with the reason in a sentence: ``{"edit": "..."}``
``wheels``     the wheels it bundles, by file name in its folder; each wheel's licence is held to the run mode too
``license``    an SPDX licence expression (``MIT``, ``LGPL-3.0-or-later``, ``MIT OR GPL-3.0-only``)
``run_mode``   ``in_process`` (imported into JJ CAD: permissive or LGPL code only) or ``external`` (its own process: what
               a GPL or AGPL tool must be, decision 196)
``commands``   each command id it registers with its help record (decision 238's one-liner, when to use it, Fusion's
               command and other names); the record is the command's help, so its tooltip is a built-in's
=============  ========================================================================================================

At load a manifest is refused, with its sentence, for a field missing or of the wrong kind, an API range the running
API does not meet, a run mode the licence contradicts (an ``in_process`` add-on whose licence needs GPL or AGPL code,
or names a licence JJ CAD cannot classify), and a source file that imports any of ``jjcad`` but ``jjcad.api`` (read
with ``ast`` before the import: a contract check, not a sandbox). After ``activate`` the add-on is taken back whole for
a command its manifest does not list, a command listed and not registered, a command of a class it did not declare,
and a help record that does not read (``check_registered``).
"""

from __future__ import annotations

import ast
import json
import re
import zipfile
from dataclasses import dataclass
from email.parser import HeaderParser
from pathlib import Path, PureWindowsPath
from typing import Any

from jjcad.core.errors import coded
from jjcad.core.registry import HELP_FIELDS, PERMISSIONS

MANIFEST_NAME = "addon.json"
FIELDS = ("id", "version", "api", "type", "entry", "permissions", "wheels", "license", "run_mode", "commands", "description", "author")
REQUIRED = ("id", "version", "api", "type", "entry", "permissions", "license", "run_mode", "commands")
TYPES = ("addon",)
RUN_MODES = ("in_process", "external")
ALLOWED_IMPORT = "jjcad.api"
_ID = re.compile(r"^[a-z][a-z0-9_]*$")
_CLAUSE = re.compile(r"^\s*(>=|<=|==|!=|>|<)\s*(\d+(?:\.\d+){0,2})\s*$")

# The licences an ``in_process`` add-on may carry (decision 196: permissive, LGPL and MPL-2.0 in the process; GPL and
# AGPL only as their own process). SPDX identifiers, compared without regard to case.
PERMISSIVE = frozenset(
    name.lower()
    for name in (
        "0BSD",
        "Apache-2.0",
        "BSD-1-Clause",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "BSD-3-Clause-Clear",
        "BSL-1.0",
        "CC0-1.0",
        "HPND",
        "ISC",
        "MIT",
        "MIT-0",
        "MPL-2.0",
        "NCSA",
        "PostgreSQL",
        "PSF-2.0",
        "Python-2.0",
        "Unlicense",
        "UPL-1.0",
        "X11",
        "Zlib",
    )
)
_LGPL = re.compile(r"^lgpl-(2\.0|2\.1|3\.0)(-only|-or-later|\+)?$")
_GPL = re.compile(r"^a?gpl-(1\.0|2\.0|3\.0)(-only|-or-later|\+)?$")


class AddonError(RuntimeError):
    """An add-on refused at load: its sentence says why, its code which check refused it."""

    code = "plugin.manifest"


@dataclass(frozen=True)
class Manifest:
    """A checked ``addon.json``."""

    id: str
    version: str
    api: str
    type: str
    entry: str
    permissions: dict[str, str]
    wheels: tuple[str, ...]
    license: str
    run_mode: str
    commands: dict[str, dict[str, Any]]
    folder: Path


def refuse(label: str, words: str, code: str = "plugin.manifest") -> AddonError:
    return coded(AddonError(f"The add-on {label} was not loaded: {words}"), code)


# -- versions and the API range ------------------------------------------------------------------------------------
def version_tuple(text: str) -> tuple[int, int, int]:
    """``"1.36"`` as ``(1, 36, 0)``: one to three whole numbers, the missing ones nought."""
    parts = [int(part) for part in str(text).strip().split(".")] + [0, 0, 0]
    return parts[0], parts[1], parts[2]


def range_problem(spec: Any) -> str:
    """What is wrong with an API range as written, in plain words; empty when it reads."""
    if not isinstance(spec, str) or not spec.strip():
        return 'its api is not a range of API versions such as ">=1.36, <2"'
    bad = [clause.strip() for clause in spec.split(",") if not _CLAUSE.match(clause)]
    if bad:
        return f'its api {spec!r} does not read: {bad[0]!r} is not a comparison and a version such as ">=1.36"'
    return ""


def api_meets(spec: str, version: str) -> bool:
    """Whether ``version`` meets every clause of the range ``spec`` (which reads: ``range_problem`` is empty)."""
    have = version_tuple(version)
    for clause in spec.split(","):
        match = _CLAUSE.match(clause)
        assert match is not None
        op, want = match.group(1), version_tuple(match.group(2))
        ok = {">=": have >= want, ">": have > want, "<=": have <= want, "<": have < want, "==": have == want, "!=": have != want}[op]
        if not ok:
            return False
    return True


# -- licences --------------------------------------------------------------------------------------------------------
def licence_kind(spdx_id: str) -> str:
    """``permissive``, ``lgpl``, ``copyleft`` (GPL or AGPL) or ``unknown`` for one SPDX identifier."""
    name = spdx_id.strip().lower()
    if name in PERMISSIVE:
        return "permissive"
    if _LGPL.match(name):
        return "lgpl"
    if _GPL.match(name):
        return "copyleft"
    return "unknown"


def _tokens(expression: str) -> list[str]:
    return re.findall(r"\(|\)|[A-Za-z0-9.+\-:]+", expression)


def licence_problem(expression: Any) -> str:
    """What is wrong with an SPDX expression as written; empty when it reads."""
    if not isinstance(expression, str) or not expression.strip():
        return 'it names no licence (license: an SPDX expression such as "MIT")'
    try:
        _parse(_tokens(expression), expression)
    except ValueError as exc:
        return str(exc)
    return ""


def _parse(tokens: list[str], text: str) -> Any:
    """An SPDX expression as a tree: ``("or", [...])``, ``("and", [...])`` or a licence identifier (a ``WITH``
    exception kept on its licence, which it does not make less copyleft)."""
    position = 0

    def fail(words: str) -> ValueError:
        return ValueError(f"its license {text!r} is not an SPDX expression: {words}")

    def expression() -> Any:
        nonlocal position
        parts = [term()]
        while position < len(tokens) and tokens[position] == "OR":
            position += 1
            parts.append(term())
        return parts[0] if len(parts) == 1 else ("or", parts)

    def term() -> Any:
        nonlocal position
        parts = [factor()]
        while position < len(tokens) and tokens[position] == "AND":
            position += 1
            parts.append(factor())
        return parts[0] if len(parts) == 1 else ("and", parts)

    def factor() -> Any:
        nonlocal position
        if position >= len(tokens):
            raise fail("it ends where a licence is wanted")
        token = tokens[position]
        if token == "(":
            position += 1
            inner = expression()
            if position >= len(tokens) or tokens[position] != ")":
                raise fail("a bracket is not closed")
            position += 1
            return inner
        if token in (")", "AND", "OR", "WITH"):
            raise fail(f"{token!r} stands where a licence is wanted")
        position += 1
        if position < len(tokens) and tokens[position] == "WITH":
            position += 2  # the exception's identifier
            if position > len(tokens):
                raise fail("WITH names no exception")
        return token

    tree = expression()
    if position != len(tokens):
        raise fail(f"{tokens[position]!r} follows a whole expression")
    return tree


def in_process_blockers(expression: str) -> list[str]:
    """The licences that keep code under ``expression`` out of JJ CAD's process (decision 196): none when some way
    of meeting the expression uses only permissive and LGPL licences, else the GPL, AGPL or unknown ones in the way
    (``OR`` lets the user take either, ``AND`` needs both)."""

    def blockers(node: Any) -> list[str]:
        if isinstance(node, str):
            return [] if licence_kind(node) in ("permissive", "lgpl") else [node]
        kind, parts = node
        found = [blockers(part) for part in parts]
        if kind == "or":
            return [] if any(not f for f in found) else [name for f in found for name in f]
        return [name for f in found for name in f]

    return blockers(_parse(_tokens(expression), expression))


def run_mode_problem(label: str, licence: str, run_mode: str, what: str = "it is") -> str:
    """Why ``run_mode`` contradicts ``licence``, in a sentence's words; empty when it does not."""
    if run_mode != "in_process":
        return ""
    names = in_process_blockers(licence)
    if not names:
        return ""
    copyleft = [name for name in names if licence_kind(name) == "copyleft"]
    if copyleft:
        return (
            f"{what} licensed {licence} ({', '.join(copyleft)} is GPL or AGPL), which may run only as its own process, "
            "never inside JJ CAD's: set run_mode to external (decision 196)"
        )
    return (
        f"{what} licensed {licence}, and JJ CAD cannot tell that {', '.join(names)} is permissive or LGPL, which "
        "in_process needs: name the licence by its SPDX identifier, or set run_mode to external (decision 196)"
    )


# A wheel's licence classifier read as the SPDX identifier it names, for the licences decision 196 lets into the process
# (a GNU one is told apart first); any other classifier stays a licence JJ CAD cannot classify (E12's review, major 4:
# EUPL, OSL, CDDL, EPL and MPL 1.1 are OSI-approved and copyleft).
CLASSIFIER_IDS = (
    ("MIT License", "MIT"),
    ("MIT No Attribution License", "MIT-0"),
    ("BSD License", "BSD-3-Clause"),
    ("Apache Software License", "Apache-2.0"),
    ("ISC License", "ISC"),
    ("Python Software Foundation License", "PSF-2.0"),
    ("zlib/libpng License", "Zlib"),
    ("Boost Software License 1.0", "BSL-1.0"),
    ("Mozilla Public License 2.0", "MPL-2.0"),
    ("The Unlicense", "Unlicense"),
    ("Universal Permissive License", "UPL-1.0"),
    ("CC0 1.0 Universal", "CC0-1.0"),
    ("Public Domain", "CC0-1.0"),
)


def classifier_licence(classifier: str) -> str:
    """One ``License ::`` classifier as an SPDX identifier: a GNU Lesser or Library licence as ``LGPL-3.0-only``, a
    GNU General or Affero one as ``GPL-3.0-only``, a permissive one ``CLASSIFIER_IDS`` names as its identifier, and
    any other as a ``LicenseRef-`` of its own words, which JJ CAD cannot classify."""
    if "GNU Lesser" in classifier or "GNU Library" in classifier:
        return "LGPL-3.0-only"
    if "GNU General Public" in classifier or "GNU Affero" in classifier:
        return "GPL-3.0-only"
    words = classifier.split("::")[-1].strip()
    for name, spdx_id in CLASSIFIER_IDS:
        if words.startswith(name):
            return spdx_id
    return "LicenseRef-" + (re.sub(r"[^0-9A-Za-z.]+", "-", words).strip("-") or "unnamed")


def wheel_licence(wheel: Path) -> str:
    """A wheel's licence as an SPDX expression from its ``METADATA``: ``License-Expression`` (PEP 639), else a
    ``License`` field that reads as one, else its ``License ::`` classifiers (``classifier_licence``), all of them
    applying; "" when none says."""
    with zipfile.ZipFile(wheel) as archive:
        name = next((n for n in archive.namelist() if n.endswith(".dist-info/METADATA")), None)
        if name is None:
            return ""
        meta = HeaderParser().parsestr(archive.read(name).decode("utf-8", "replace"))
    expression = (meta.get("License-Expression") or "").strip()
    if expression:
        return expression
    field = (meta.get("License") or "").strip()
    if field and len(field) < 80 and not licence_problem(field):
        return field
    kinds = [classifier_licence(c) for c in meta.get_all("Classifier") or [] if c.startswith("License ::") and c.strip() != "License :: OSI Approved"]
    return " AND ".join(dict.fromkeys(kinds))


# -- the manifest ----------------------------------------------------------------------------------------------------
def _outside(entry: str) -> bool:
    """Whether a written entry path could lead out of the add-on's folder on Windows: a drive (``C:x.py``), a root
    (``/x.py``, ``\\x.py``) or a ``..`` (E12's review, major 3); ``check_before_import`` also resolves it."""
    written = PureWindowsPath(entry)
    return bool(written.drive or written.root) or ".." in written.parts


def _help_shape(record: dict[str, Any]) -> str:
    """What is wrong with the kinds of a help record's fields, in words ("" when each is of its kind): its fields are
    ``HELP_FIELDS``, each text but ``synonyms``, a list of words. ``check_registered`` then holds the words to decision
    238's rules."""
    unknown = sorted(set(record) - set(HELP_FIELDS))
    if unknown:
        return f"has {', '.join(unknown)}, which {'is' if len(unknown) == 1 else 'are'} not among its fields ({', '.join(HELP_FIELDS)})"
    words = [name for name in HELP_FIELDS if name != "synonyms" and not isinstance(record.get(name, ""), str)]
    if words:
        return f"has {', '.join(words)} that {'is' if len(words) == 1 else 'are'} not text"
    synonyms = record.get("synonyms", [])
    if not isinstance(synonyms, list) or not all(isinstance(word, str) for word in synonyms):
        return "has synonyms that are not a list of words"
    return ""


def read_manifest(folder: Path, label: str | None = None) -> Manifest:
    """``folder``'s ``addon.json``, read and checked before anything of the add-on is imported; ``AddonError`` with
    its sentence when it is missing, does not read or contradicts itself."""
    folder = Path(folder)
    label = label or folder.name
    path = folder / MANIFEST_NAME
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))  # a byte-order mark, as Notepad and PowerShell 5.1 write one, is read
    except FileNotFoundError:
        raise refuse(label, f"its folder has no {MANIFEST_NAME}, which every add-on needs (its id, version, API range, licence and permissions)") from None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise refuse(label, f"its {MANIFEST_NAME} does not read as JSON ({exc})") from None
    if not isinstance(data, dict):
        raise refuse(label, f"its {MANIFEST_NAME} is not a table of fields")
    missing = [name for name in REQUIRED if name not in data]
    if missing:
        raise refuse(label, f"its {MANIFEST_NAME} has no {', '.join(missing)}")
    unknown = sorted(set(data) - set(FIELDS))
    if unknown:
        raise refuse(
            label, f"its {MANIFEST_NAME} has {', '.join(unknown)}, which {'is' if len(unknown) == 1 else 'are'} not among its fields ({', '.join(FIELDS)})"
        )
    addon_id = data["id"]
    if not isinstance(addon_id, str) or not _ID.match(addon_id):
        raise refuse(label, f"its id {addon_id!r} is not a name of small letters, digits and underscores starting with a letter")
    label = addon_id
    version = data["version"]
    if not isinstance(version, str) or not version.strip():
        raise refuse(label, "its version is not text")
    if problem := range_problem(data["api"]):
        raise refuse(label, problem, "plugin.api_range")
    if data["type"] not in TYPES:
        raise refuse(label, f"its type {data['type']!r} is not one this JJ CAD loads ({', '.join(TYPES)})")
    if data["run_mode"] not in RUN_MODES:
        raise refuse(label, f"its run_mode {data['run_mode']!r} is not {' or '.join(RUN_MODES)}")
    if problem := licence_problem(data["license"]):
        raise refuse(label, problem, "plugin.license")
    entry = data["entry"]
    if not isinstance(entry, str) or not entry.endswith(".py") or _outside(entry):
        raise refuse(label, f"its entry {entry!r} is not a .py file inside its folder")
    permissions = data["permissions"]
    if not isinstance(permissions, dict):
        raise refuse(label, "its permissions are not a table of permission classes, each with its reason")
    for permission, reason in permissions.items():
        if permission not in PERMISSIONS:
            raise refuse(label, f"it declares the permission {permission!r}, which is not one of {', '.join(PERMISSIONS)}")
        if not isinstance(reason, str) or not reason.strip():
            raise refuse(label, f"it declares the permission {permission} with no reason (a sentence saying what its commands of that class do)")
    wheels = data.get("wheels", [])
    if not isinstance(wheels, list) or not all(isinstance(w, str) and w.endswith(".whl") and Path(w).name == w for w in wheels):
        raise refuse(label, "its wheels are not a list of .whl file names in its folder")
    commands = data["commands"]
    if not isinstance(commands, dict) or not all(isinstance(record, dict) for record in commands.values()):
        raise refuse(label, "its commands are not a table of command ids, each with its help record")
    for command_id, record in commands.items():  # the kinds of each field, before any record is handed to the registry
        if problem := _help_shape(record):
            raise refuse(label, f"its help record for {command_id} {problem}")
    return Manifest(
        addon_id,
        version.strip(),
        data["api"],
        data["type"],
        entry,
        dict(permissions),
        tuple(wheels),
        data["license"].strip(),
        data["run_mode"],
        {str(k): dict(v) for k, v in commands.items()},
        folder,
    )


def check_before_import(manifest: Manifest, api_version: str) -> None:
    """The checks that need no import: the running API against the range, the licence against the run mode (the
    add-on's own and each bundled wheel's), the entry file there and, for an ``in_process`` add-on, no import of
    ``jjcad`` but ``jjcad.api`` in its source."""
    label = manifest.id
    if not api_meets(manifest.api, api_version):
        raise refuse(label, f"it needs API {manifest.api}, and this JJ CAD provides API {api_version}", "plugin.api_range")
    if problem := run_mode_problem(label, manifest.license, manifest.run_mode):
        raise refuse(label, problem, "plugin.license")
    for name in manifest.wheels:
        wheel = manifest.folder / name
        if not wheel.is_file():
            raise refuse(label, f"it bundles {name}, which is not in its folder")
        try:
            licence = wheel_licence(wheel)
        except (OSError, zipfile.BadZipFile) as exc:
            raise refuse(label, f"its bundled {name} does not read as a wheel ({exc})") from None
        if manifest.run_mode == "in_process":
            if not licence or licence_problem(licence):
                raise refuse(
                    label,
                    f"its bundled {name} names no licence JJ CAD can read, and in_process needs one that is permissive or LGPL (decision 196)",
                    "plugin.license",
                )
            if problem := run_mode_problem(label, licence, manifest.run_mode, what=f"its bundled {name} is"):
                raise refuse(label, problem, "plugin.license")
    entry = manifest.folder / manifest.entry
    if not entry.is_file():
        raise refuse(label, f"its entry {manifest.entry} is not in its folder")
    if not entry.resolve().is_relative_to(manifest.folder.resolve()):  # a link or a junction that leads out of it
        raise refuse(label, f"its entry {manifest.entry!r} is not a .py file inside its folder")
    if manifest.run_mode == "in_process":
        check_imports(label, manifest.folder)


def check_imports(label: str, source: Path) -> None:
    """Decision 122 at load: refuse the add-on whose source (a folder, or a lone module's file) imports any of ``jjcad``
    but ``jjcad.api``, or has a file that does not read as Python, whose imports cannot be checked."""
    found = forbidden_imports(source)
    if not found:
        return
    where, line, module = found[0]
    more = f" (and {len(found) - 1} more)" if len(found) > 1 else ""
    if module == UNREADABLE:
        words = f"its source {where} does not read as Python (line {line}), so its imports cannot be checked (decision 122)"
    else:
        words = f"it imports {module} ({where}, line {line}){more}, and an add-on may import only {ALLOWED_IMPORT} (decision 122)"
    raise refuse(label, words, "plugin.import.forbidden")


def _forbidden(module: str) -> bool:
    return (module == "jjcad" or module.startswith("jjcad.")) and module != ALLOWED_IMPORT and not module.startswith(ALLOWED_IMPORT + ".")


UNREADABLE = "(source that does not read as Python)"


def forbidden_imports(source: Path) -> list[tuple[str, int, str]]:
    """Every import of ``jjcad`` other than ``jjcad.api`` in the ``.py`` files under ``source`` (a folder; or one
    file, a lone module): ``(file, line, module)``, the file relative to the folder. ``import x``, ``from x import y``
    (``from jjcad import ui`` is ``jjcad.ui``), and ``__import__`` or ``import_module`` of a written name are read; a
    file that does not parse counts as one (``UNREADABLE``), at its error's line. The bytes are parsed, so a
    byte-order mark or a coding line is read as Python reads it (E12's review, major 5). What is not read: compiled
    files, bundled wheels' modules and a package's installed dependencies (a contract check, not a sandbox, S166)."""
    source = Path(source)
    folder = source.parent if source.is_file() else source
    found: list[tuple[str, int, str]] = []
    for path in [source] if source.is_file() else sorted(source.rglob("*.py")):
        if "__pycache__" in path.relative_to(folder).parts:
            continue
        where = path.relative_to(folder).as_posix()
        try:
            tree = ast.parse(path.read_bytes(), filename=where)
        except (SyntaxError, ValueError) as exc:
            found.append((where, int(getattr(exc, "lineno", 0) or 0), UNREADABLE))
            continue
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [f"{node.module}.{alias.name}" for alias in node.names] if node.module == "jjcad" else [node.module]
            elif isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                func = node.func
                called = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
                if called in ("__import__", "import_module"):
                    names = [node.args[0].value]
            found += [(where, int(getattr(node, "lineno", 0)), name) for name in names if _forbidden(name)]
    return sorted(found, key=lambda item: (item[0], item[1]))


def check_registered(manifest: Manifest, registry: Any) -> None:
    """After ``activate``: the add-on's commands against its manifest. Each command it registered is listed, each
    listed one is registered, each one's class is declared, and each one takes its help record from the manifest,
    which must read as a built-in's does (decision 238)."""
    label = manifest.id
    registered = {spec.id: spec for spec in registry.commands() if spec.owner == manifest.id}
    unlisted = sorted(set(registered) - set(manifest.commands))
    if unlisted:
        raise refuse(label, f"it registers {', '.join(unlisted)}, which its manifest does not list under commands", "plugin.command.unlisted")
    absent = sorted(set(manifest.commands) - set(registered))
    if absent:
        raise refuse(label, f"its manifest lists {', '.join(absent)}, which it does not register", "plugin.command.unlisted")
    for command_id, spec in sorted(registered.items()):
        if spec.permission not in manifest.permissions:
            raise refuse(
                label,
                f"its command {command_id} is of class {spec.permission}, which its manifest does not declare under permissions",
                "plugin.permission.undeclared",
            )
        registry.describe_command(command_id, manifest.id, help=manifest.commands[command_id])
        problems = registry.command(command_id).help_problems()  # the record replaces the spec (``describe_command``)
        if problems:
            raise refuse(label, f"its manifest's help record for {problems[0]}", "plugin.manifest")
