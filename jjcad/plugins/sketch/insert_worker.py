"""Insert SVG and Insert DXF of a large drawing on the Job class (Phase 2.5 item E28; architecture rule 12).

``start(session, command, params)`` runs what the typed ``sketch.insert_svg`` or ``sketch.insert_dxf`` with these
``params`` would do before it changes the design, in a worker (``core.sketch.insert_job``): the file read, the drawing
placed on each new sketch, each sketch solved and built. The job's ``after`` reads each build back on the job's own
thread, in parts, the collector held off (its full passes over a build of some millions of objects held the window's
thread up to 250 ms, S352), and hands it to its new feature (``SketchFeature.hand_over``). Once the job is done the
window runs the typed command with the same params: ``take(session, command, params)`` gives it the prepared
features, so it builds nothing again and the regeneration keeps their builds; its one undo step and its line in the
record of commands are the typed command's own, so a replay with no window does the same work at once. A cancel ends
the worker within a second, or the reading at its next part, and nothing of the design has changed.

Only a new sketch's insert goes to a worker (``params`` with a ``plane``); a drawing inserted into the sketch being
edited is placed at once, as before. ``WORKER_FROM`` is the drawing size from which the window uses the worker: a
small drawing is inserted at once, as before, with no worker to start.
"""

from __future__ import annotations

import gc
import json
import logging
import os
import shutil
import tempfile
import weakref
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jjcad.core import jobs
from jjcad.core.sketch import carry
from jjcad.core.sketch.insert_job import KIND, frame_of, plane_from_frame
from jjcad.core.sketch.profiles import plane_from_params
from jjcad.core.values import angle_deg, length_mm
from jjcad.plugins.sketch.feature import SketchFeature

log = logging.getLogger(__name__)

WORKER_FROM = 5_000  # a drawing of this many entities or more is inserted by the worker (the window's own way)
TIMEOUT_S = 30 * 60
SVG, DXF = "sketch.insert_svg", "sketch.insert_dxf"
_prepared: weakref.WeakKeyDictionary[Any, Prepared] = weakref.WeakKeyDictionary()


@dataclass
class Prepared:
    """What a done job made for the typed command: its new features, each holding its build, and the words."""

    command: str
    key: str
    features: list[SketchFeature] = field(default_factory=list)
    entities: int = 0
    message: str = ""


_DEFAULTS = {  # the schema's defaults, which the session fills in before the command runs (``file_ops``)
    SVG: {"x": 0.0, "y": 0.0, "angle": 0.0, "h_flip": False, "v_flip": False, "scale": 1.0},
    DXF: {"mode": "single", "x": 0.0, "y": 0.0},
}


def _key(command: str, params: dict[str, Any]) -> str:
    """The command's params as it runs them (its defaults filled in, a number as a float) and its file's size and
    time: the prepared features serve only these, and only that file."""
    given = {**_DEFAULTS.get(command, {}), **{name: value for name, value in params.items() if value is not None}}
    plain = {name: float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value for name, value in given.items()}
    try:
        stat = os.stat(str(params.get("file", "")))
        stamp = [stat.st_size, stat.st_mtime_ns]
    except OSError:
        stamp = []
    return json.dumps([command, plain, stamp], sort_keys=True, default=str)


def names(document: Any, command: str, params: dict[str, Any]) -> list[tuple[str, list[str] | None]]:
    """The new sketches' names, each with the DXF layers it takes (None: every layer), as the typed command gives
    them: one sketch named as the design names its next, or for One Sketch per Layer one per layer named after it."""
    from jjcad.plugins.sketch.file_ops import PER_LAYER, unique_name

    if command == DXF and params.get("mode") == PER_LAYER:
        taken = {f.name for f in document.features}
        out = []
        for layer in params.get("layers") or []:
            name = unique_name(str(layer), taken)
            taken.add(name)
            out.append((name, [str(layer)]))
        return out
    layers = [str(layer) for layer in params["layers"]] if command == DXF and params.get("layers") is not None else None
    return [(document.next_feature_name("Sketch"), layers)]


def plan(session: Any, command: str, params: dict[str, Any], out_dir: str) -> dict[str, Any]:
    """The job's params for the typed ``command`` with ``params`` (a new sketch's: ``plane`` given), refused in words
    as the command refuses them before anything is read."""
    from jjcad.plugins.sketch.file_ops import PER_LAYER, _new_sketch_plane

    document = session.document
    plane = _new_sketch_plane(session, str(params["plane"]))
    frame = frame_of(plane_from_params(plane, document.bodies, "The sketch"))
    values: dict[str, Any] = {"x": length_mm(document, params.get("x", 0.0), "x"), "y": length_mm(document, params.get("y", 0.0), "y")}
    if command == SVG:
        values.update(
            angle=angle_deg(document, params.get("angle", 0.0), "angle"),
            h_flip=bool(params.get("h_flip")),
            v_flip=bool(params.get("v_flip")),
            scale=float(params.get("scale", 1.0)),
        )
    else:
        values["units"] = params.get("units")
    per_layer = command == DXF and params.get("mode") == PER_LAYER
    counters = document.counters()
    try:
        sketches = [
            {"name": name, "plane": plane, "frame": frame, "options": dict(params.get("options") or {}), "layers": layers, "per_layer": per_layer}
            for name, layers in names(document, command, params)
        ]
    finally:
        document.restore_counters(counters)
    return {
        "reader": "svg" if command == SVG else "dxf",
        "file": str(params["file"]),
        "values": values,
        "unit": document.display_unit.value,
        "label": "Insert SVG" if command == SVG else "Insert DXF",
        "reach": ["scale", "x", "y"] if command == SVG else ["x", "y"],
        "sketches": sketches,
        "out_dir": out_dir,
    }


def start(session: Any, command: str, params: dict[str, Any]) -> jobs.Job:
    """The insert's job started in the session's list (``jobs.list`` names it, ``jobs.cancel`` stops it); its
    ``outcome`` is the ``Prepared`` the typed command takes once the job is done (``keep``, ``take``)."""
    out_dir = tempfile.mkdtemp(prefix="jjcad-insert-")

    def tidy() -> None:
        shutil.rmtree(out_dir, ignore_errors=True)

    try:
        job_params = plan(session, command, params, out_dir)
    except BaseException:
        tidy()
        raise
    key = _key(command, params)

    def read_back(job: jobs.Job, report: jobs.Report) -> Prepared:
        return _read_back(job, report, command, key, job_params)

    try:
        return session.jobs.start(KIND, job_params, timeout=TIMEOUT_S, cwd=out_dir, after=read_back, cleanup=tidy)
    except BaseException:
        tidy()
        raise


def _read_back(job: jobs.Job, report: jobs.Report, command: str, key: str, job_params: dict[str, Any]) -> Prepared:
    """The job's part in this process (its ``after``): each build read back and handed to its new feature."""
    answer = job.result or {}
    made = list(answer.get("sketches", []))
    prepared = Prepared(command, key, entities=int(answer.get("entities", 0)), message=str(answer.get("message", "")))
    was = gc.isenabled()
    gc.disable()  # a full pass over the build's millions of new objects held the window's thread (S352 (5))
    try:
        for n, entry in enumerate(made):

            def step(fraction: float, message: str, n: int = n) -> None:
                if job.cancel_requested:
                    raise jobs.JobCancelled
                report((n + fraction) / len(made), f"{message} ({entry['name']})")

            result, params = carry.read_result(Path(entry["folder"]), step)
            feature = SketchFeature(str(entry["name"]), params)
            feature.hand_over(result, plane_from_frame(entry["frame"]))
            prepared.features.append(feature)
    finally:
        if was:
            gc.freeze()  # what was read lives with the design: no later full pass walks it again
            gc.enable()
    return prepared


def keep(session: Any, prepared: Prepared) -> None:
    """``prepared`` held for the typed command the window runs next with the same params."""
    _prepared[session] = prepared


def take(session: Any, command: str, params: dict[str, Any]) -> Prepared | None:
    """The prepared features for this run of ``command``, once: only for the very params and file they were made
    from, and only while the design would give the new sketches the names they were built with."""
    prepared = _prepared.pop(session, None)
    if prepared is None or prepared.command != command or prepared.key != _key(command, params):
        return None
    document = session.document
    counters = document.counters()
    try:
        wanted = [name for name, _layers in names(document, command, params)]
    finally:
        document.restore_counters(counters)
    if wanted != [feature.name for feature in prepared.features]:
        log.info("%s: the design names its new sketches otherwise now; the insert is made again", command)
        return None
    return prepared
