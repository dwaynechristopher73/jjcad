"""The ``.jjcad`` project file at schema ``SCHEMA_VERSION``; older files migrate through ``MIGRATIONS``.

A ``.jjcad`` file is a ZIP archive:

    manifest.json      schema_version, app version, settings
    history.json       parameters, the feature list (each feature with the ids of the bodies it makes) and the
                       counters that never go back: feature names, body ids, each sketch's id marks
    bodies/<id>.brep   BREP cache of each body (for fast open and preview)
    base/<id>.brep     each base body: a body no feature makes (an opened STEP model's, item E19)
    thumbnail.png

The history is the source of truth. BREP caches are reloaded if present but
``load()`` regenerates the history when asked, so a file is never dependent on
the cache being valid. The base bodies are no cache: no feature makes them, so
their members are their truth, recorded in the history (``base``: the file
that gave them, each body's id, label and whether the import healed it) and
read at every open; a design whose record names a body its file does not hold
is refused. Their faces are named again from the label, in the same
deterministic order as at the import (``naming.name_imported_body``).

Writing is deterministic: fixed ZIP timestamps and sorted JSON keys, so
saving an unchanged document produces a byte-identical file.

Writing is safe (item E20): ``save`` writes the whole archive to ``<name>.tmp``
beside the design, flushes it to the disk and only then gives it the design's
name in one step, so a write that fails or a process that stops at any step
leaves the old file or the new one (``tests/unit/test_save_failures.py``); a
failed save removes its temporary file. A recovery copy (``write_copy``; item
E13) is the same archive without the bodies' cache and the thumbnail (the base
bodies are in it: they are no cache), written the same way, its manifest saying
what it is a copy of.

Schema changes bump ``SCHEMA_VERSION`` and add a ``migrate_vN_to_vN+1`` entry
in ``MIGRATIONS`` (rule 6).
"""

from __future__ import annotations

import errno
import json
import logging
import os
import re
import tempfile
import zipfile
import zlib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from OCP.BRep import BRep_Builder
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape

from jjcad import __version__
from jjcad.core.document import Body, Document
from jjcad.core.errors import coded
from jjcad.core.naming import name_imported_body
from jjcad.core.thumbnail import placeholder_png

log = logging.getLogger(__name__)

# what damaged bytes raise where a design file is unpacked and parsed (``load``)
DAMAGE = (zipfile.BadZipFile, zlib.error, EOFError, json.JSONDecodeError, UnicodeDecodeError, RecursionError, NotImplementedError)
# what a value of the wrong kind or a missing key raises where the parsed history is migrated and made into a design
SHAPE = (KeyError, TypeError, AttributeError, ValueError, OverflowError, IndexError)

SCHEMA_VERSION = 13
FILE_EXTENSION = ".jjcad"
BASE_DIR = "base"  # the members that hold the base bodies
RECOVERY = "recovery"  # the manifest's key in a recovery copy: what it is a copy of (``jjcad.core.recovery``)
_ZIP_TIME = (1980, 1, 1, 0, 0, 0)


class FileFormatError(RuntimeError):
    """A design file that cannot be read or written, said in plain English."""

    code = "file.format"


# version -> function(manifest, history) -> (manifest, history) for version+1
MIGRATIONS: dict[int, Callable[[dict[str, Any], dict[str, Any]], tuple[dict[str, Any], dict[str, Any]]]] = {}


def migrate_v1_to_v2(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 2 (Phase 2 chunk 3): parameters become expression records
    ``{"expr", "value", "unit", "comment"}`` (a version 1 float was a
    millimetre value); sketch dimensions gain a comment and their d-numbers
    become unique across the document (a clash is renumbered, in history
    order; version 1 had no expressions, so nothing referred to them); the
    document records its dimension counter."""
    from jjcad.core.expressions import number_text

    history = dict(history)
    parameters: dict[str, Any] = {}
    for name, value in history.get("parameters", {}).items():
        if isinstance(value, dict):
            parameters[name] = {"expr": str(value.get("expr") or number_text(float(value.get("value", 0.0)))), "value": float(value.get("value", 0.0)), "unit": value.get("unit", "mm"), "comment": str(value.get("comment", ""))}
        else:
            parameters[name] = {"expr": number_text(float(value)), "value": float(value), "unit": "mm", "comment": ""}
    history["parameters"] = parameters
    used: set[int] = set()
    features = []
    for feature in history.get("features", []):
        feature = dict(feature)
        if feature.get("type") == "Sketch":
            params = dict(feature.get("params", {}))
            dimensions = []
            own = 0
            for d in params.get("dimensions", []):
                d = dict(d)
                match = re.match(r"^d(\d+)$", str(d.get("id", "")))
                n = int(match.group(1)) if match else 0
                if not match or n in used:
                    n = max(used, default=0) + 1
                    d["id"] = f"d{n}"
                used.add(n)
                own = max(own, n)
                d.setdefault("comment", "")
                dimensions.append(d)
            params["dimensions"] = dimensions
            next_ids = dict(params.get("next_ids", {}))
            if own:
                next_ids["d"] = max(int(next_ids.get("d", 0)), own)
            params["next_ids"] = next_ids
            feature["params"] = params
        features.append(feature)
    history["features"] = features
    history["dimension_counter"] = max(used, default=0)
    return manifest, history


MIGRATIONS[1] = migrate_v1_to_v2


def migrate_v2_to_v3(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 3 (Phase 2 chunk 3, Dwayne's finding 5): ``history.json`` is
    written with sorted keys, so the ``parameters`` object came back in
    alphabetical order and the table lost the creation order. Schema 3 adds
    ``parameter_order``, the names in creation order, which the reader
    follows. A version 2 file holds only the sorted order, so that is what
    the migration records."""
    history = dict(history)
    history["parameter_order"] = list(history.get("parameters", {}))
    return manifest, history


MIGRATIONS[2] = migrate_v2_to_v3


def migrate_v3_to_v4(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 4 (Phase 2 chunk 4 item 3): sketches may hold ellipses,
    fit-point splines, control-point B-splines and text; composite
    constraints (``polygon``, ``slot_arc``) and the internal ellipse axis
    constraints; the ``sweep`` dimension; and a dimension's ``name`` when it
    has been renamed. All are additions an older reader would refuse, which
    is why the version moves; a version 3 file holds none of them, so nothing
    in it changes."""
    return manifest, history


MIGRATIONS[3] = migrate_v3_to_v4


def migrate_v4_to_v5(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 5 (Phase 2 chunk 4 session 4g, fix 6): a sketch's constraints
    and dimensions may refer to the sketch origin (``origin``), the fixed
    point a click or a typed point on it joins. An older reader would refuse
    the reference, which is why the version moves; a version 4 file has none,
    and its points that lie on the origin stay joined to nothing new, so
    nothing in it changes."""
    return manifest, history


MIGRATIONS[4] = migrate_v4_to_v5


def migrate_v5_to_v6(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 6 (Phase 2 chunk 5 item 2): a sketch constraint may carry
    ``params``, a dict of settings for the chunk 5 composites (a pattern's
    counts and spacing, an offset's side), written only when not empty; and a
    sketch may hold elliptical arcs (``ellipse_arc``, what Trim and Break
    leave of an ellipse). An older reader would drop the one and refuse the
    other, which is why the version moves; a version 5 file has neither, and
    every constraint in it reads with empty ``params``, so nothing in it
    changes."""
    return manifest, history


MIGRATIONS[5] = migrate_v5_to_v6


def migrate_v6_to_v7(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 7 (Phase 2 chunk 5 item 5): a sketch dimension may refer to an
    offset link by its constraint ID (the offset distance is a ``distance``
    dimension on the link, reference 6.5), where every reference was an
    entity, a point, an axis or the origin before. An older reader refuses
    such a file as a dangling reference, which is why the version moves; a
    version 6 file has no such dimension, so nothing in it changes."""
    return manifest, history


MIGRATIONS[6] = migrate_v6_to_v7


def migrate_v7_to_v8(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 8 (Phase 2 chunk 5 item 7, decision 30 of 2026-10-25): the
    ``pattern`` constraint type (a rectangular or circular pattern's copies
    tied to their seed, its settings in the constraint's ``params``,
    reference 7). An older reader would refuse such a file by an unknown
    constraint type at its first solve rather than by its schema number,
    which is why the version moves (rule 6); a version 7 file has no
    pattern, so nothing in it changes."""
    return manifest, history


MIGRATIONS[7] = migrate_v7_to_v8


def migrate_v8_to_v9(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 9 (chunk 6b item N7, backlog row P36, decision 179): a user parameter's ``unit`` is its own unit,
    any of Fusion's the expressions read, ``text`` or ``""``, where it was ``mm``, ``deg`` or ``""``. An older reader
    would refuse the new units, which is why the version moves. A version 8 ``mm`` meant only "a length", so in a
    document not in millimetres each length takes the document's unit, as a new parameter does: 25 in an inch design
    reads 25 in, not 635 mm (S175). Its expression and its value do not change, a bare number being read in the
    document's unit either way."""
    unit = manifest.get("settings", {}).get("display_unit", "mm")
    history = dict(history)
    history["parameters"] = {name: {**record, "unit": unit} if record.get("unit", "mm") == "mm" else record for name, record in history.get("parameters", {}).items()}
    return manifest, history


MIGRATIONS[8] = migrate_v8_to_v9


def migrate_v9_to_v10(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 10 (chunk 6b item N26, backlog P33): a design's ``display_unit`` may be ``cm``, ``m`` or ``ft``,
    Fusion's other unit types, where it was ``mm`` or ``in``. An older reader would fail on the unit's name rather
    than by its schema number, which is why the version moves (rule 6); a version 9 file is in millimetres or inches
    (or, saved by this branch's build between b285054 and the bump, already in one of the three, which reads the
    same), so nothing in it changes."""
    return manifest, history


MIGRATIONS[9] = migrate_v9_to_v10


def migrate_v10_to_v11(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 11 (Phase 2.5 item E2): an id is never used twice in a design's life. The history gains
    ``feature_counter`` (the highest number given to a name of each type), ``body_counter`` and ``id_marks`` (each
    sketch's highest number by prefix), and a feature gains ``bodies``, the ids of the bodies it makes. A version 10
    file holds none of them: the name counters are read from the names in use and each sketch's marks from its own
    ``next_ids``; no feature is given a body id here, so the first regeneration gives them in the features' order
    from 1, which is how version 10 numbered them at every regeneration, and from then on they stay."""
    counters: dict[str, int] = {}
    marks: dict[str, dict[str, int]] = {}
    for feature in history.get("features", []):
        name, type_name = str(feature.get("name", "")), str(feature.get("type", ""))
        match = re.fullmatch(re.escape(type_name) + r"(\d+)", name)
        if match:
            counters[type_name] = max(counters.get(type_name, 0), int(match.group(1)))
        next_ids = (feature.get("params") or {}).get("next_ids")
        if isinstance(next_ids, dict) and next_ids:
            marks[name] = {str(prefix): int(number) for prefix, number in next_ids.items()}
    history.setdefault("feature_counter", counters)
    history.setdefault("body_counter", 0)
    history.setdefault("id_marks", marks)
    return manifest, history


MIGRATIONS[10] = migrate_v10_to_v11


def migrate_v11_to_v12(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 12 (Phase 2.5 item E12): each saved feature records its owner, ``{"addon": id, "version": version}``,
    the add-on that wrote it, so that a file whose add-on is missing opens with a placeholder naming it. A version 11
    file holds none and nothing here can know them: a feature of a type a loaded add-on provides takes that add-on as
    its owner at the next save, and a placeholder from a version 11 file names the type it needs instead. An older
    reader would take a placeholder's saved owner for nothing and fail on the type, which is why the version moves."""
    return manifest, history


MIGRATIONS[11] = migrate_v11_to_v12


def migrate_v12_to_v13(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 13 (Phase 2.5 item E19, decision 250): a design may hold base bodies, the bodies no feature makes (an
    opened STEP model's): the history gains ``base``, the groups of them by the file that gave them, and the archive
    their ``base/<id>.brep`` members. An older reader would open such a design without its model and fail on the
    sketch made on it, which is why the version moves. A version 12 file holds none (an opened STEP model could not
    be saved), so its record is empty."""
    history = dict(history)
    history.setdefault("base", [])
    return manifest, history


MIGRATIONS[12] = migrate_v12_to_v13


def migrate(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    version = int(manifest.get("schema_version", 0))
    if version > SCHEMA_VERSION:
        raise FileFormatError(
            f"File schema version {version} is newer than this build supports ({SCHEMA_VERSION})"
        )
    while version < SCHEMA_VERSION:
        try:
            step = MIGRATIONS[version]
        except KeyError:
            raise FileFormatError(f"No migration from schema version {version}") from None
        log.info("Migrating file from schema %d to %d", version, version + 1)
        manifest, history = step(manifest, history)
        version += 1
        manifest["schema_version"] = version
    return manifest, history


# ---------------------------------------------------------------------------
# save
# ---------------------------------------------------------------------------


def _write_entry(zf: zipfile.ZipFile, name: str, data: bytes) -> None:
    info = zipfile.ZipInfo(name, date_time=_ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    zf.writestr(info, data)


def _dump_json(data: dict[str, Any]) -> bytes:
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("utf-8")


def shape_to_brep(shape: TopoDS_Shape) -> bytes:
    fd, path = tempfile.mkstemp(suffix=".brep")
    os.close(fd)
    try:
        if not BRepTools.Write_s(shape, path):
            raise FileFormatError("Could not write BREP data")
        return Path(path).read_bytes()
    finally:
        os.unlink(path)


def brep_to_shape(data: bytes) -> TopoDS_Shape:
    fd, path = tempfile.mkstemp(suffix=".brep")
    os.close(fd)
    try:
        Path(path).write_bytes(data)
        shape = TopoDS_Shape()
        if not BRepTools.Read_s(shape, path, BRep_Builder()):
            raise FileFormatError("Could not read BREP data")
        return shape
    finally:
        os.unlink(path)


def _manifest(document: Document, bodies: list[str]) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "app": "jjcad",
        "app_version": __version__,
        "settings": document.settings(),
        "bodies": bodies,
    }


PICTURE_LIMIT = 4_000_000  # bytes; the window's pictures are some thousands
_PNG = b"\x89PNG\r\n\x1a\n"


def _picture_of(path: str | None) -> bytes | None:
    """The picture in the design's own file, for a save with no viewer to draw one (the MCP server's; item E8d): the
    window's last stays until the window saves again. None where the file has none that reads as one: a save never fails,
    nor grows, for its picture."""
    try:
        with zipfile.ZipFile(path or "") as zf:
            png = zf.read("thumbnail.png") if zf.getinfo("thumbnail.png").file_size <= PICTURE_LIMIT else b""
    except (*DAMAGE, KeyError, OSError):
        return None
    return png if png.startswith(_PNG) else None


def save(document: Document, path: str | os.PathLike[str], thumbnail: bytes | None = None) -> Path:
    path = Path(path)
    # Everything the file holds is made before anything is written, so a design that cannot be written out (a body
    # OCCT will not serialize) touches no file.
    # The cache holds the bodies a feature made or changed; a base body as it came is in ``base/`` already (item E19).
    cached = [body_id for body_id in sorted(document.bodies) if document.bodies[body_id] is not document.base_bodies.get(body_id)]
    entries = [("manifest.json", _dump_json(_manifest(document, cached))), ("history.json", _dump_json(document.serialize()))]
    entries += _base_entries(document)
    entries += [(f"bodies/{body_id}.brep", shape_to_brep(document.bodies[body_id].shape)) for body_id in cached]
    entries.append(("thumbnail.png", thumbnail or _picture_of(document.path) or placeholder_png()))
    _write_whole(path, entries)
    document.path = str(path)
    return path


def _base_entries(document: Document) -> list[tuple[str, bytes]]:
    """The base bodies' members (item E19), by id: a design's own truth for the bodies no feature makes. Each is the
    body's BREP as it was read, where it was kept (``Body.brep``): nothing is serialized again on the window's thread."""
    return [(f"{BASE_DIR}/{body_id}.brep", body.brep or shape_to_brep(body.shape)) for body_id, body in sorted(document.base_bodies.items())]


def write_copy(document: Document, path: str | os.PathLike[str], about: dict[str, Any]) -> Path:
    """A recovery copy of ``document`` (item E13): the design as ``save`` writes it, without the bodies' cache, which an
    open never reads, and without the thumbnail, ``about`` saying in its manifest what it is a copy of; the base
    bodies are in it, being no cache (item E19). The document's
    own path is not touched. Its history is on one line: a copy is written while the person works, and an indented
    8,000-segment sketch takes 40 ms to put into words where this takes 7."""
    path = Path(path)
    manifest = {**_manifest(document, []), RECOVERY: dict(about)}
    history = json.dumps(document.serialize(), sort_keys=True).encode("utf-8")
    _write_whole(path, [("manifest.json", _dump_json(manifest)), ("history.json", history), *_base_entries(document)])
    return path


def read_copy(path: str | os.PathLike[str]) -> dict[str, Any] | None:
    """What a recovery copy is a copy of, from its manifest; None for a file that reads as a design and is no copy. One
    that does not read raises what reading it raised (``BadZipFile``, ``KeyError``, ``ValueError``)."""
    with zipfile.ZipFile(path) as zf:
        manifest = json.loads(zf.read("manifest.json"))
    about = manifest.get(RECOVERY) if isinstance(manifest, dict) else None
    return about if isinstance(about, dict) else None


def _write_whole(path: Path, entries: list[tuple[str, bytes]]) -> None:
    """The safe replace (item E20): the archive goes whole into a temporary file beside ``path``, is flushed to the
    disk, and only then takes the name in one step, so a write that fails or a process that stops at any point leaves
    the old file or the new one, never a part of one."""
    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, "wb") as handle:
            with zipfile.ZipFile(handle, "w") as zf:
                for name, data in entries:
                    _write_entry(zf, name, data)
            handle.flush()
            os.fsync(handle.fileno())  # on the disk before it takes the name: a power cut after the replace finds it whole
        os.replace(tmp, path)
    except BaseException:
        try:
            tmp.unlink()  # a failed save leaves nothing beside the design
        except OSError:
            pass
        raise


# ---------------------------------------------------------------------------
# load
# ---------------------------------------------------------------------------


WRONG_SHOWN = 5  # the sentences a refused file's message names; the rest are counted


def _refuse_wrong(path: Path, wrong: list[str]) -> None:
    """A design that is wrong inside is not opened (item E25): a coded refusal naming what is wrong, its sentences in
    the error's detail too. The open writes nothing, so the file is as it was."""
    if not wrong:
        return
    more = f" And {len(wrong) - WRONG_SHOWN} more." if len(wrong) > WRONG_SHOWN else ""
    words = f"{path.name} was not opened: the design in it is wrong inside. {' '.join(wrong[:WRONG_SHOWN])}{more}"
    raise coded(FileFormatError(words), "file.check", detail="\n".join(wrong))


def load(path: str | os.PathLike[str], regenerate: bool = True) -> Document:
    """The design in the ``.jjcad`` file at ``path``, migrated, checked and (``regenerate``) rebuilt. It gives a
    design or refuses in words: ``FileFormatError`` for a file that is no design, is damaged or holds a design wrong
    inside, ``RegenError`` for a feature that cannot be rebuilt, and the system's own error for a file that is not
    there or cannot be read off its disk (the caller words those). The kinds of error that damaged bytes raise where
    they are unpacked and parsed (``DAMAGE``: an archive or a member that does not unpack, text that is not JSON or
    not UTF-8) are the file's fault and are told as damage, coded ``file.damaged``, with what was raised in the
    detail and the log (Phase 2.5 item E15: the fuzz of this reader, in ``tests/unit/test_jjcad_fuzz.py``, crashed it
    81 times in 7 such kinds in its first 154 files). A history that parses and does not read as a design where it
    is migrated and made into one (``SHAPE``: the deep profile met 14 kinds) is refused in a sentence that does not
    blame the file alone (``_unreadable``). An error of the rebuild after that, or any other, is JJ CAD's own fault
    and stays one."""
    return _load(Path(path), regenerate)


def _unreadable(path: Path, exc: Exception) -> FileFormatError:
    """The refusal of a file that unpacks and parses but whose history does not read as a design where it is migrated
    or made into one: a value of the wrong kind, a key not there. A design file has no check that tells a damaged
    history from a fault of JJ CAD's own in reading a good one, so the sentence claims neither alone; the log has
    the place (its traceback). The rebuild that follows is outside this: a fault there is JJ CAD's and stays one."""
    if isinstance(exc, FileFormatError):
        return exc
    log.warning("%s: the design's history does not read: %s: %s", path.name, type(exc).__name__, exc, exc_info=exc)
    words = f"{path.name} was not opened: what it holds does not read as a JJ CAD design, so it is damaged or JJ CAD has a fault in reading it, and the log says where."
    return coded(FileFormatError(words), "file.damaged", detail=f"{type(exc).__name__}: {exc}"[:500])


def _damaged(path: Path, exc: Exception) -> FileFormatError:
    log.warning("%s: the design file does not read: %s: %s", path.name, type(exc).__name__, exc, exc_info=exc)
    words = f"{path.name} was not opened: it is not a JJ CAD design file, or it is damaged."
    return coded(FileFormatError(words), "file.damaged", detail=f"{type(exc).__name__}: {exc}"[:500])


def _load(path: Path, regenerate: bool) -> Document:
    try:  # the archive's directory is read here: damage in it raises some of the kinds too (item E15's check, PP70)
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise FileFormatError(f"{path} is not a .jjcad file") from exc
    except DAMAGE as exc:  # an entry's version needed past what zipfile reads, a name flagged UTF-8 that is not
        raise _damaged(path, exc) from None
    except OSError as exc:
        if exc.errno != errno.EINVAL:
            raise  # the disk's or the system's
        raise _damaged(path, exc) from None
    with zf:
        try:
            manifest = json.loads(zf.read("manifest.json"))
            history = json.loads(zf.read("history.json"))
        except KeyError as exc:
            raise FileFormatError(f"{path} is missing {exc}") from None
        except DAMAGE as exc:  # the bytes, where they are unpacked and parsed: nowhere later (the rebuild's errors are JJ CAD's)
            raise _damaged(path, exc) from None
        except OSError as exc:
            if exc.errno != errno.EINVAL:
                raise  # the disk's or the system's
            raise _damaged(path, exc) from None  # "Invalid argument": a seek the archive's own damaged figures asked for
        try:
            manifest, history = migrate(manifest, history)
        except SHAPE as exc:
            raise _unreadable(path, exc) from None

        def base_body(source: str, body_id: str, label: str, healed: bool) -> Body:
            """A base body from its member (item E19), its faces named from its label as the import named them."""
            try:
                data = zf.read(f"{BASE_DIR}/{body_id}.brep")
            except KeyError:
                raise coded(FileFormatError(f"{path.name} was not opened: it does not hold {body_id}, a body of the model from {source}. The file is damaged or was cut short."), "file.check") from None
            except (zipfile.BadZipFile, zlib.error, OSError) as exc:  # a member whose bytes are not what the archive says
                raise coded(FileFormatError(f"{path.name} was not opened: {body_id}, a body of the model from {source}, does not read. The file is damaged."), "file.check", detail=str(exc)) from None
            try:
                shape = brep_to_shape(data)
            except FileFormatError:
                raise coded(FileFormatError(f"{path.name} was not opened: {body_id}, a body of the model from {source}, does not read. The file is damaged."), "file.check") from None
            return Body(body_id, shape, name_imported_body(label, shape), created_by=f"import:{source}", label=label, healed=healed, brep=data)

        try:
            document = Document.deserialize(history, manifest.get("settings", {}), base_body)
        except ValueError as exc:
            if getattr(exc, "code", "") != "file.check" or isinstance(exc, FileFormatError):
                raise _unreadable(path, exc) from None
            raise coded(FileFormatError(f"{path.name} was not opened: its record of the opened model's bodies does not read. The file is damaged."), "file.check") from None
        except SHAPE as exc:
            raise _unreadable(path, exc) from None
        _refuse_wrong(path, document.check(built=False))  # what the file holds, before anything is built from it (item E25)
        document.path = str(path)
        resolved = document.resolve_missing_names()  # an expression naming a dimension the file lacks (decision 176)
        if regenerate:
            document.regenerate()
            _refuse_wrong(path, document.check())  # and what the rebuild made of it: a body for every feature that makes one
        else:
            document.bodies = dict(document.base_bodies)  # as they came; the cache holds those a feature changed
            for body_id in manifest.get("bodies", []):
                try:
                    shape = brep_to_shape(zf.read(f"bodies/{body_id}.brep"))
                except KeyError:
                    continue
                document.bodies[body_id] = Body(body_id, shape)
    # a feature of an add-on that is not loaded, and what waits on it (item E12), then the names the file lacks
    document.open_message = " ".join(words for words in (document.missing_words(), resolved) if words)
    return document


def read_thumbnail(path: str | os.PathLike[str]) -> bytes | None:
    """The ``thumbnail.png`` stored in a ``.jjcad`` file, or None when absent."""
    try:
        with zipfile.ZipFile(path) as zf:
            return zf.read("thumbnail.png")
    except (zipfile.BadZipFile, KeyError, OSError):
        return None
