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

With no ``plane`` the drawing goes into the sketch being edited: the job is given that sketch as it stands, written to the
job's folder in parts on the job's own thread before its worker starts (``carry.write_params``; a large one read off and sent
at once stood the window over three seconds), and the typed command takes the whole edit as made, while the sketch is still
the one it was given (``SketchEditor.take_built``).
``open_in_worker``'s job (``start_open``) makes the sketch a new design opens with. ``WORKER_FROM`` is the drawing size
from which the window uses the worker: a small drawing is inserted at once, as before, with no worker to start.
"""

from __future__ import annotations

import json
import logging
import shutil
import tempfile
import time
import weakref
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jjcad.core import collecting, jobs, state
from jjcad.core.sketch import carry, shown
from jjcad.core.sketch.hittest import Nearby
from jjcad.core.sketch.insert_job import KIND, frame_of, plane_from_frame
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.profiles import origin_plane, plane_from_params
from jjcad.core.values import angle_deg, length_mm
from jjcad.plugins.sketch.feature import SketchFeature

log = logging.getLogger(__name__)

WORKER_FROM = 5_000  # a drawing of this many entities or more is inserted by the worker (the window's own way)
TIMEOUT_S = 30 * 60
# A job's thread rests this long after each block it reads back or makes. Each block is one call of the kernel's, which
# holds Python's lock for some milliseconds; back to back, the window's thread stood in line for the lock at every
# callback of one turn of its event loop, 0.3 to 0.6 s in all (item E28).
REST_S = 0.002
SVG, DXF = "sketch.insert_svg", "sketch.insert_dxf"
OPEN_SKETCH = "open.pickle"  # the sketch being edited as the job is given it, in the job's folder
_prepared: weakref.WeakKeyDictionary[Any, Prepared] = weakref.WeakKeyDictionary()


@dataclass
class Prepared:
    """What a done job made for the typed command: its new features, each holding its build, and the words."""

    command: str
    key: str
    features: list[SketchFeature] = field(default_factory=list)
    entities: int = 0
    message: str = ""
    base: Any = None  # the params of the sketch being edited the job was given; None for new sketches
    working: list[Nearby] = field(default_factory=list)  # that sketch once more by place, for the editor's working copy
    display_unit: str | None = None  # the unit a design made by opening the file takes, where the file states one


_DEFAULTS = {  # the schema's defaults, which the session fills in before the command runs (``file_ops``)
    SVG: {"x": 0.0, "y": 0.0, "angle": 0.0, "h_flip": False, "v_flip": False, "scale": 1.0},
    DXF: {"mode": "single", "x": 0.0, "y": 0.0},
}


def _key(command: str, params: dict[str, Any]) -> str:
    """The command's params as it runs them (its defaults filled in, a number as a float): the prepared features serve
    only these. The file itself is not asked again: what goes in is the drawing the job read, whatever has become of
    its file since."""
    given = {**_DEFAULTS.get(command, {}), **{name: value for name, value in params.items() if value is not None}}
    plain = {name: float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value for name, value in given.items()}
    return json.dumps([command, plain], sort_keys=True, default=str)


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
    as the command refuses them before anything is read. The sketch being edited is named by the file it is to be in
    (``OPEN_SKETCH`` in ``out_dir``), which ``start`` has written."""
    from jjcad.plugins.sketch.file_ops import PER_LAYER, _new_sketch_plane, _open_sketch

    document = session.document
    editor = None
    if params.get("plane") is None:
        editor = _open_sketch(session, "Insert SVG" if command == SVG else "Insert DXF")
        editor.cancel_drag()
        plane, frame = dict(editor.sketch.plane), frame_of(editor.plane)
    else:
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
    if editor is not None:
        sketches[0].update(name=editor.name, into=str(Path(out_dir) / OPEN_SKETCH))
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


def rest(job: jobs.Job) -> None:
    """Between two blocks of a job's work in this process: a cancel ends it here, and the window's thread has its turn."""
    if job.cancel_requested:
        raise jobs.JobCancelled
    time.sleep(REST_S)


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
    into, base, given = None, None, None
    if params.get("plane") is None:
        into = session.active_sketch.feature
        base, given = into.params, carry.params_in_parts(session.active_sketch.sketch)

    def hand_over(job: jobs.Job) -> None:
        if given is not None:
            carry.write_params(given, Path(out_dir) / OPEN_SKETCH, lambda: rest(job))

    def read_back(job: jobs.Job, report: jobs.Report) -> Prepared:
        return _read_back(job, report, command, key, job_params, into, base)

    try:
        return session.jobs.start(KIND, job_params, timeout=TIMEOUT_S, cwd=out_dir, before=hand_over, after=read_back, cleanup=tidy)
    except BaseException:
        tidy()
        raise


def start_open(session: Any, reader: str, path: str, unit: str) -> jobs.Job:
    """File > Open of a large SVG or DXF: the job that makes its one sketch on XY, read in ``unit`` where a DXF names
    none; its ``outcome`` is a ``Prepared`` whose one feature holds its build."""
    out_dir = tempfile.mkdtemp(prefix="jjcad-open-")

    def tidy() -> None:
        shutil.rmtree(out_dir, ignore_errors=True)

    plane = {"kind": "origin", "name": "XY"}
    sketches = [{"name": "Sketch1", "plane": plane, "frame": frame_of(origin_plane("XY")), "options": {}, "layers": None}]
    job_params = {"reader": reader, "file": path, "values": {"as_drawn": True}, "unit": unit, "label": "Open", "sketches": sketches, "out_dir": out_dir}

    def read_back(job: jobs.Job, report: jobs.Report) -> Prepared:
        return _read_back(job, report, "file.open", "", job_params)

    try:
        return session.jobs.start(KIND, job_params, timeout=TIMEOUT_S, cwd=out_dir, after=read_back, cleanup=tidy)
    except BaseException:
        tidy()
        raise


def _read_back(job: jobs.Job, report: jobs.Report, command: str, key: str, job_params: dict[str, Any], into: SketchFeature | None = None, base: Any = None) -> Prepared:
    """The job's part in this process (its ``after``): each build read back and handed to its new feature. ``into`` is the
    sketch being edited, whose params are ``base``: what the edit changes of it is told here too, not by the command."""
    answer = job.result or {}
    made = list(answer.get("sketches", []))
    prepared = Prepared(command, key, entities=int(answer.get("entities", 0)), message=str(answer.get("message", "")), base=base, display_unit=answer.get("display_unit"))
    # a full pass over the build's millions of new objects held the window's thread (S352 (5)); what was read lives with
    # the design, so no later full pass walks it again
    with collecting.held_off(freeze=True):
        for n, entry in enumerate(made):

            def step(fraction: float, message: str, n: int = n) -> None:
                rest(job)
                report((n + fraction) / len(made), f"{message} ({entry['name']})")

            def drawn() -> None:
                rest(job)

            result, params = carry.read_result(Path(entry["folder"]), step)
            result.shown = shown.arrays_of(result, drawn, meshed=True)
            feature = SketchFeature(str(entry["name"]), params)
            feature.hand_over(result, plane_from_frame(entry["frame"]))
            state.prepare(feature, replacing=into)
            prepared.features.append(feature)
            if base is not None:
                prepared.working.append(Nearby(Sketch.from_params(params), drawn))
    return prepared


def keep(session: Any, prepared: Prepared) -> None:
    """``prepared`` held for the typed command the window runs next with the same params, until ``drop``."""
    _prepared[session] = prepared


def drop(session: Any) -> None:
    """The window's run is over, done or refused: what was held for it serves no later one."""
    _prepared.pop(session, None)


def take(session: Any, command: str, params: dict[str, Any]) -> Prepared | None:
    """The prepared features for this run of ``command``, once: only for the very params they were made from, and
    only while the design would give the new sketches the names they were built with."""
    prepared = _prepared.pop(session, None)
    if prepared is None or prepared.command != command or prepared.key != _key(command, params):
        return None
    document = session.document
    if params.get("plane") is None:
        editor = session.active_sketch if session.mode == "sketch" else None
        stands = editor is not None and editor.feature.params is prepared.base and [f.name for f in prepared.features] == [editor.name]
        return prepared if stands else None  # else the sketch changed meanwhile: the command does the work on it as it is
    counters = document.counters()
    try:
        wanted = [name for name, _layers in names(document, command, params)]
    finally:
        document.restore_counters(counters)
    if wanted != [feature.name for feature in prepared.features]:
        log.info("%s: the design names its new sketches otherwise now; the insert is made again", command)
        return None
    return prepared
