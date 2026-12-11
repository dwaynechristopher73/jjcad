"""What each test file really runs, and which of them a change can touch (chunk 6b item N2, decisions 113 and 172; item
M-R23, decisions 549 and 559 (c), Mr. Hamilton's H4).

``tools/gate_map.py`` follows imports, and every UI test builds the whole window, so a change to almost any module
reaches every UI test: about 7 minutes a code commit. This module measures instead of reading imports:

- As a pytest plugin (``-p tools.gate_reach``, on for every ``gate.py full`` and a code change's ``gate.py quick``), it
  notes which functions of ``jjcad`` each test file runs. It uses ``sys.monitoring``'s function-start event, switched
  off for a function once seen and back on at the next test file, so a test pays for a function once a file: no line
  tracing, the cost that turned a timing test red under pytest-testmon (KB B31). The recording starts before the first
  conftest is imported, so what an import runs is the session's. A job's worker (``jjcad.core.jobs``) is recorded too,
  job by job: the recorder notes each job's key, its start message's digest, and the test file that sent it as the test
  sends it (the ``jjcad.job.sent`` audit event, raised in the sending test's own thread), and a start-up module it puts
  first on the ``PYTHONPATH`` of the processes the tests start notes, in a job's worker alone, what runs under the key
  of the job it took (``jjcad.job.taken``), so one worker serving two test files credits each the functions of its own
  job, and what the worker ran before its first job to every job it took; the message itself is never changed. The
  test file that starts a worker is still kept whatever the record says, as any test that starts a process is (the
  work a job's thread does here can outlast its test file); a job its workers did not take as often as it was sent (a
  worker cancelled, killed or crashed writes nothing), with no function noted, or whose worker started a process of its
  own keeps the test files that sent it too.
- What runs while a module of the project's own runs its top-level code (an import in progress, at collection or inside
  a test, in a job's worker too) is marked ``<import>`` beside the test file (item M-R29, Mr. Hamilton's S297 (a)): such
  a module's start sees every function again, so one the file ran before is marked too. Its result (a table, a
  registration) outlives the file, as a session-wide fixture's does (``<session>``).
- A passed level's recording is a renewal, kept in ``.gate/reach-pending`` with the tree the level tested, and adopted
  into ``.gate/reach.json`` only once a commit's tree is that tree, the commit becoming the record's ``head``; it is
  discarded once no commit since the record's holds its tree and the working tree no longer does. A test file the
  level ran whole, at the full seed count, has its functions replaced; one it ran in part (a smoke node, the
  random-order test at one seed) gets the new ones added to its old ones. The full level runs every file whole.
- ``narrowed`` takes the import map's test files for a change and keeps those that ran what changed, read function by
  function from the two versions' syntax trees: a comment, a docstring or an import changes no function. A module-level
  name whose binding changed is followed to the functions that read it, in its own module and wherever it is imported
  by name or read as an attribute, and reaches the test files that ran them and the test files that name it.

What a change reaches, read from everything changed since the record's commit, not only since the last push: a function, every
test file that ran it; a new method, whatever ran its class's own ``__init__``, as it can override an old one; a new function,
nothing of its own (its callers changed, or a new test calls it). No test that ran the changed code is dropped: a sample of
the widely run functions read 1.1 minutes a commit, but let two of five planted regressions through.

The cut fails closed: what it cannot place goes to the import map, for that file. A statement outside a function or a class's
own statement that is not a plain assignment to names, a class's own statement (a field default is read without running a
method), a removed or rebound import, a module docstring (tests read them), any change in a file holding a memoised function
(a cache runs it once, so the record shows only the first files to miss; item M-R29: a function that rebinds a module-level
name by ``global`` or fills a module-level container, class or function in place counts as one; item M-R30: but not a
store the same function saves first and puts back from that save in a ``finally``, which keeps nothing past the call),
a function the record has
no entry for, or one an import or a session-wide fixture ran (item M-R29: its result outlives the file that ran it), a class
with no ``__init__`` on record (a dataclass's is generated, and an override's users are recorded under its base) or whose
``__init__`` an import or a session fixture ran, a file the record never saw, a change in the order of the statements both
versions of a module or a class hold (item M-R29, R1: a def, a class and an import too; a plain def moved, one that runs
nothing at its definition, that no other statement of its body binds, in a block or by a star import, nor a function by
``global``, and that nothing the import runs names, stays free); a file that is gone keeps, beside the map's list, every
test file the record holds for it.
A changed module-level name stays with the import map when it is read at import (in a default argument, a decorator, a class
body or a module-level statement, its own module's or another's), read by string (a string naming it, as ``getattr`` or a
``"module:name"`` table reads it), named in a tool or a test helper, read by no function the record shows a test file running
(or one an import or a session-wide fixture ran, whose result every test shares), bound to another name (an alias, as of a
class ``inspect.getmembers`` reads), a dunder name, or one of a module that reads its own names (``globals()``, ``vars()``, a
module ``__getattr__``), or read in a module holding a memoised function or a star import; and a changed top-level function
called at import (a decorator, a module-level call) stays with the import map too.
Kept whatever the record says: a test file edited since the record, and one that starts a child process, by its text or by
the record's measure of who did, out of the record's sight. With no record, or a stale one, the import map's list stands.
Nothing here is the last word: the whole suite still runs at every item's end (``gate.py full``, whose green run renews the
record) and the headless suite on every push.
The record names the version of the recorder that made it (item M-R30, S304); a cut on a record of another version says so.
A quick gate's tier leaves the reached UI test files to the item's full gate (item M-R24): what such a file runs may have
changed with the code it was left for, so the record names it (``left``) and the cut keeps it whatever its entries say,
where the import map reaches it, until a level runs it whole.

Across pytest-xdist's workers (item M-R25, decision 549 (b)) each worker records what its own tests ran, in a part of its
own beside the run's recording, and the run's main process, which runs no test, joins the parts when the run ends green
(``union``): a test file whose tests several workers ran holds every function any of them saw. Nothing is recorded, with a
line saying why, when a worker that ran a test left no part or one without a file it ran, so the older record stands. The
gate's two runs (the headless tests across workers, then the UI and the timing tests one at a time) are joined the same way
(``join``). A worker runs its tests in the suite's order (``--dist load`` hands them out in order), so the files before a
file on its worker are some of those before it in a run of one process: whatever a file ran there first (a cache filled, a
lazy import), it runs first here too, and its entry holds at least what one process notes:

    python tools/gate_reach.py holds ONE_PROCESS.json ACROSS_WORKERS.json   what the first holds that the second does not,
                                                                            file by file; exit 1 when anything is missing

The first is ``gate.py full --serial``'s, the same two runs with no worker. A test file whose tests themselves differ with
what their process ran before (``VARIES``), and a UI test file, which no worker runs, are named apart.
"""

from __future__ import annotations

import ast
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import NamedTuple

import pytest

ENV_VAR = "JJCAD_GATE_REACH"  # the file the plugin writes; unset, the plugin does nothing
# item M-R30 (S304): the version of what the recorder notes, written into the record and raised at each change to the
# recorder; 2 is M-R29's (its <import> marks and the worker's), a record with none is older or M-R29's own
RECORDER = 2
RECORD = Path(".gate") / "reach.json"
PENDING = Path(".gate") / "reach-pending"  # item M-R23: each passed level's recording, until a commit holds its tree
TOOL_ID = 3  # a sys.monitoring slot no debugger, coverage tool or profiler claims (those are 0, 1 and 2, the optimizer 5)
SESSION = "<session>"  # what ran before the first test, or in a session-wide fixture: shared by every test
# Item M-R29 (Mr. Hamilton's S297 (a)): what ran while a module's top-level code was on the stack (an import in progress,
# at collection or inside a test), noted beside the test file: its result can outlive the file, as a session's does
IMPORT = "<import>"
MARKS = frozenset({SESSION, IMPORT})  # a record's entries that are no test file
MODULE = "<module>"
CLASS_BODY = ".<class>"
NAME = "<name>."  # item M-R23: a module-level name's own statements, as "<name>.LIMIT"
ORDER = "<order>"  # item M-R23: the order of the module-level statements, a binding by its names, any other by its text
# (item M-R29: a def or a class by its name, marked when its definition runs anything, an import by its text; a class's
# own statements in their order under "<name>.<order>")
# Item M-R23 (item-check round 1, Mr. Hamilton's row 11): the jjcad code that reads a module's names by a computed name,
# each covered by a rule of follow() (a string naming the name; a class, not a name, by getmembers): a new one fails
# tests/unit/test_gate_reach.py until it is read and listed here.
NAMESPACE_READERS = {
    "jjcad/core/jobs.py": "getattr(importlib.import_module(module), name): the names are the KINDS table's \"module:function\" strings",
    "jjcad/core/plugins.py": "getattr(module, \"PLUGIN\", None) by its string; inspect.getmembers(module, inspect.isclass): classes, an alias of one sent to the import map",
}
_NAMESPACE_READ = re.compile(r"getattr\(\s*importlib\.import_module\(|getattr\(\s*module\b|getmembers\(|\bvars\(\s*(?!self\b|exc\b)[a-z_]+\s*\)|\.__dict__\b|sys\.modules\[")
_MEMOISED = re.compile(r"\blru_cache\b|\bfunctools\.cache\b|^\s*@cache\b", re.MULTILINE)
# Item M-R29 (S297 (c)): the calls that fill a container in place, read as a store into it
_FILLS = frozenset({"append", "add", "update", "setdefault", "extend", "insert", "pop", "popitem", "remove", "discard", "clear", "__setitem__"})
_CHILD_PROCESS = re.compile(r"\bsys\.executable\b|\bsubprocess\.(?:run|Popen|check_output|check_call)\b")
# Item M-R23: a job's worker, by jjcad.core.jobs' own names (tests/unit/test_gate_reach.py holds them equal)
SENT_EVENT = "jjcad.job.sent"  # raised with a job's start message in the thread that starts the job
TAKEN_EVENT = "jjcad.job.taken"  # raised with it in the worker once read
WORKERS_VAR = "JJCAD_GATE_REACH_WORKERS"  # the start-up module's settings, in the environment the tests' processes inherit
XDIST_VAR = "PYTEST_XDIST_WORKER"  # item M-R25: a pytest-xdist worker's name, which the processes its tests start inherit
XDIST_START = "exec(eval(sys.stdin.readline()))"  # execnet's start line: on the command line of a worker itself alone
SITE = "sitecustomize.py"


def message_key(message: dict) -> str:
    """A job's key: the digest of its start message, which the sender and the worker read alike (the worker reads it back
    from JSON, so its canonical JSON is the key); the start-up module computes the same, and nothing is added to the
    message."""
    import hashlib

    as_read = json.loads(json.dumps(message, default=str))  # as the worker reads it: every key a string (no mixed keys to sort)
    return hashlib.sha1(json.dumps(as_read, sort_keys=True).encode("utf-8")).hexdigest()


# The start-up module (item M-R23), written into the recorder's worker folder, first on the PYTHONPATH of every process a
# recorded test starts. It acts only in a job's worker (``python -m jjcad --job <kind>``) with the recorder's settings,
# then hands on to the next sitecustomize on the path, as if it were not there.
WORKER_SITE = r'''"""Written by tools/gate_reach.py's recorder (item M-R23): in a job's worker, what runs is noted under the key of
the job it took (its start message's digest), for the test file that sent the job; in any other process nothing is
noted. The next sitecustomize on the path runs after it."""
import os as _os
import sys as _sys


def _gate_reach_worker():
    import atexit
    import hashlib
    import json
    import time

    argv = list(getattr(_sys, "orig_argv", ()))
    if "-m" not in argv or argv[argv.index("-m") + 1 : argv.index("-m") + 3] != ["jjcad", "--job"]:
        return
    settings = json.loads(_os.environ["JJCAD_GATE_REACH_WORKERS"])
    package, strip = settings["package"], settings["strip"]
    monitoring = _sys.monitoring
    try:
        monitoring.use_tool_id(settings["tool"], "jjcad-gate-reach-worker")
    except ValueError:
        return  # the slot is taken: no record, so the job's sender is kept whatever
    jobs, spawned, early, imported, current = {}, set(), set(), set(), [None]
    roots = tuple(settings["roots"])

    def importing(frame):
        # item M-R29: a module's top-level code on the stack, the program's own (__main__) apart
        while frame is not None:
            code = frame.f_code
            if code.co_name == "<module>" and code.co_filename.startswith(roots) and frame.f_globals.get("__name__") != "__main__":
                return True
            frame = frame.f_back
        return False

    def seen(code, _offset):
        name = code.co_filename
        if code.co_name == "<module>" and name.startswith(roots):
            monitoring.restart_events()  # what an import runs is seen again, even where a job ran it before
        if name.startswith(package):
            unit = (name[strip:].replace("\\", "/"), code.co_qualname.split(".<locals>", 1)[0])
            (jobs[current[0]]["units"] if current[0] is not None else early).add(unit)
            if importing(_sys._getframe(1)):
                imported.add(unit)
        return monitoring.DISABLE

    def heard(event, args):
        try:
            if event == settings["taken"]:
                message = args[0] if args else None
                if isinstance(message, dict):
                    as_read = json.loads(json.dumps(message, default=str))
                    key = hashlib.sha1(json.dumps(as_read, sort_keys=True).encode("utf-8")).hexdigest()
                    job = jobs.setdefault(key, {"count": 0, "units": set()})
                    job["count"] += 1
                    current[0] = key
                    monitoring.restart_events()
            elif event == "subprocess.Popen" and current[0] is not None:
                spawned.add(current[0])  # a process of the worker's own is out of sight: its job's sender is kept
        except Exception:  # noqa: BLE001 - never the worker's failure: a job left uncounted keeps its sender
            pass

    def write():
        if jobs:
            path = _os.path.join(settings["folder"], f"job-{_os.getpid()}-{time.time_ns()}.json")
            with open(path + ".tmp", "w", encoding="utf-8") as stream:
                # what ran before the first job (imports, start-up) is the state every job of the worker runs on
                # (item-check round 1, the reviewer's row 4): it is each job's
                json.dump({"jobs": {k: {"count": j["count"], "units": sorted(j["units"] | early)} for k, j in jobs.items()}, "spawned": sorted(spawned), "imported": sorted(imported)}, stream)
            _os.replace(path + ".tmp", path)

    monitoring.register_callback(settings["tool"], monitoring.events.PY_START, seen)
    monitoring.set_events(settings["tool"], monitoring.events.PY_START)
    _sys.addaudithook(heard)
    atexit.register(write)


if _os.environ.get("JJCAD_GATE_REACH_WORKERS"):
    try:
        _gate_reach_worker()
    except Exception:  # noqa: BLE001 - no record: the job's sender is kept whatever
        pass
_here = _os.path.dirname(_os.path.abspath(__file__))
_rest = [p for p in _sys.path if _os.path.abspath(p or _os.curdir) != _here]
try:
    import importlib.machinery as _machinery
    import importlib.util as _util

    _spec = _machinery.PathFinder.find_spec("sitecustomize", _rest)
    if _spec is not None and _spec.loader is not None:
        _next = _util.module_from_spec(_spec)
        _sys.modules["sitecustomize"] = _next  # the name is the next one's once this module's import ends
        _spec.loader.exec_module(_next)
except Exception:  # noqa: BLE001 - as site.py does with a failing sitecustomize
    pass
'''


# ---------------------------------------------------------------------------- the recorder (a pytest plugin)
def unit_of(qualname: str) -> str:
    """The function a code object belongs to, as the syntax tree names it: an inner function or a lambda is its outer one."""
    return qualname.split(".<locals>", 1)[0]


class Recorder:
    def __init__(self, root: Path, out: Path) -> None:
        self.root = str(root / "jjcad") + os.sep
        # item M-R29: the modules whose top-level code on the stack marks what runs as an import's (S297 (a)); the
        # project's own, never a library's under .venv
        self.roots = tuple(str(root / part) + os.sep for part in ("jjcad", "tests", "tools"))
        self.strip = len(str(root)) + 1
        self.out = out
        self.files: dict[str, set[tuple[str, str]]] = {SESSION: set(), IMPORT: set()}
        self.seconds: dict[str, float] = {}
        self.spawned: set[str] = set()
        self.current = self.files[SESSION]
        self.current_file = SESSION
        # item M-R23: each job's key (its start message's digest) and the test files that sent a job of it, one entry a
        # send. A job's worker is a child process like any other: the file that starts it is kept whatever the record
        # says (item-check round 1, Mr. Hamilton's rows 10 and 23: work its thread does after the file ended)
        self.sent: dict[str, list[str]] = {}
        self.workers = out.parent / f"{out.stem}.workers"
        self.stopped = False
        self._lock = threading.Lock()
        self._environ: dict[str, str | None] = {}

    def start(self) -> None:
        monitoring = sys.monitoring
        monitoring.use_tool_id(TOOL_ID, "jjcad-gate-reach")
        monitoring.register_callback(TOOL_ID, monitoring.events.PY_START, self.seen)
        monitoring.set_events(TOOL_ID, monitoring.events.PY_START)
        sys.addaudithook(self.heard)  # stays for the process, which ends with the run; stop() leaves it idle
        self.open_workers()

    def open_workers(self) -> None:
        """Item M-R23: the worker folder with the start-up module, first on the PYTHONPATH the tests' processes inherit."""
        shutil.rmtree(self.workers, ignore_errors=True)
        self.workers.mkdir(parents=True, exist_ok=True)
        (self.workers / SITE).write_text(WORKER_SITE, encoding="utf-8")
        settings = {"folder": str(self.workers), "package": self.root, "roots": list(self.roots), "strip": self.strip, "taken": TAKEN_EVENT, "tool": TOOL_ID}
        for name, value in (
            (WORKERS_VAR, json.dumps(settings)),
            ("PYTHONPATH", os.pathsep.join([str(self.workers), *filter(None, [os.environ.get("PYTHONPATH")])])),
        ):
            self._environ[name] = os.environ.get(name)
            os.environ[name] = value

    def heard(self, event: str, args) -> None:
        if self.stopped:
            return
        if event == SENT_EVENT:
            message = args[0] if args else None
            if isinstance(message, dict):
                try:
                    key = message_key(message)  # read, never changed: the worker gets the message as it was
                except Exception:  # noqa: BLE001 - never the job's failure: its sender is kept instead
                    key = None
                with self._lock:
                    if key is not None:
                        self.sent.setdefault(key, []).append(self.current_file)
                    elif self.current_file != SESSION:
                        self.spawned.add(self.current_file)
        elif event == "subprocess.Popen" and self.current_file != SESSION:
            self.spawned.add(self.current_file)

    def stop(self) -> None:
        self.current_file = SESSION  # the audit hook stays: what the run's end starts belongs to no test file
        self.stopped = True
        monitoring = sys.monitoring
        monitoring.set_events(TOOL_ID, 0)
        monitoring.register_callback(TOOL_ID, monitoring.events.PY_START, None)
        monitoring.free_tool_id(TOOL_ID)
        for name, value in self._environ.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def importing(self, frame) -> bool:
        """Item M-R29 (S297 (a)): whether a module of the project's own is running its top-level code on this stack (an
        import in progress, at collection or inside a test); the program's own ``__main__`` is no import."""
        roots = self.roots
        while frame is not None:
            code = frame.f_code
            if code.co_name == "<module>" and code.co_filename.startswith(roots) and frame.f_globals.get("__name__") != "__main__":
                return True
            frame = frame.f_back
        return False

    def seen(self, code, _offset):
        name = code.co_filename
        if code.co_name == "<module>" and name.startswith(self.roots):
            sys.monitoring.restart_events()  # what the import runs is seen again, even where this file ran it before
        if name.startswith(self.root):
            unit = (name[self.strip :].replace("\\", "/"), unit_of(code.co_qualname))
            self.current.add(unit)
            if self.importing(sys._getframe(1)):
                self.files[IMPORT].add(unit)
        return sys.monitoring.DISABLE

    def switch(self, file: str) -> None:
        self.current_file = file
        self.current = self.files.setdefault(file, set())
        sys.monitoring.restart_events()

    def gather(self) -> None:
        """Item M-R23: each worker's record credited job by job to the test files that sent a job of that key. A key is
        covered only when the workers took it as often as the tests sent it; one that is not (a worker cancelled, killed
        or crashed, which writes nothing) or whose worker started a process of its own keeps its senders whatever the
        record says, its noted functions credited all the same."""
        taken: dict[str, int] = {}
        units: dict[str, set[tuple[str, str]]] = {}
        blind: set[str] = set()
        for path in sorted(self.workers.glob("job-*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for key, job in data.get("jobs", {}).items():
                taken[key] = taken.get(key, 0) + int(job.get("count", 0))
                units.setdefault(key, set()).update((str(p), str(u)) for p, u in job.get("units", ()))
            blind.update(data.get("spawned", ()))
            self.files[IMPORT].update((str(p), str(u)) for p, u in data.get("imported", ()))  # item M-R29: an import in a job
        for key, senders in self.sent.items():
            for sender in senders:
                self.files.setdefault(sender, set()).update(units.get(key, ()))
            if taken.get(key, 0) != len(senders) or key in blind or not units.get(key):  # none noted: a worker blind to the package
                self.spawned.update(sender for sender in senders if sender != SESSION)
        shutil.rmtree(self.workers, ignore_errors=True)

    def write(self, head: str) -> None:
        functions: dict[str, list[str]] = {}
        for file, seen in self.files.items():
            for path, unit in seen:
                functions.setdefault(f"{path}::{unit}", []).append(file)
        data = {
            "head": head,
            "recorder": RECORDER,
            "date": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "seconds": self.seconds,
            "files": sorted(f for f in self.files if f not in MARKS),
            "spawned": sorted(self.spawned),
            "functions": functions,
        }
        self.out.parent.mkdir(parents=True, exist_ok=True)
        temp = self.out.with_suffix(".tmp")
        temp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(temp, self.out)


_RECORDER: list[Recorder] = []
# Item M-R25: the test files that run other examples in another process, with why (measured 2026-12-11: alone twice, the same
# functions; with the window's modules loaded first, others)
VARIES = {
    "tests/unit/sketch/test_sketch_properties.py": "Hypothesis draws its examples from the constants of every module of the project its process has loaded",
}
# A UI test file runs one at a time in both recordings, never across workers; what it lacks is what another UI test left running
# (a timer, an event filter) firing in one run and not the other (item-check round 1, Mr. Hamilton's FLAG 4)
UI_FILE = "a UI test file, run one at a time in both runs: what one lacks is another UI test's leftover firing in one run alone"


# Item M-R25: a run across pytest-xdist's workers
def xdist_worker() -> str:
    """This process's name among pytest-xdist's workers (``gw0``), "" in any other process, one a worker's test started
    included: it inherits the worker's name, never its command line."""
    return os.environ.get(XDIST_VAR, "") if XDIST_START in " ".join(getattr(sys, "orig_argv", ())) else ""


def across_workers(config) -> bool:
    """Whether this process is the main one of a run across workers (``-n``, ``--tx``), read before the first conftest too."""
    option = getattr(config, "known_args_namespace", None) or config.option
    return bool(getattr(option, "numprocesses", None) or getattr(option, "tx", None))


def parts_folder(out: Path) -> Path:
    """Where a run's workers leave their parts of the recording ``out``."""
    return out.parent / f"{out.stem}.parts"


def union(parts: list[dict]) -> dict:
    """One recording of several that ran a part of the tests each: every test file holds every function any part saw it
    run, its seconds summed; a file any part saw start a process did."""
    functions: dict[str, set[str]] = {}
    seconds: dict[str, float] = {}
    for part in parts:
        for key, files in part["functions"].items():
            functions.setdefault(key, set()).update(files)
        for file, spent in part["seconds"].items():
            seconds[file] = round(seconds.get(file, 0.0) + spent, 3)
    versions = {part.get("recorder") for part in parts}
    return {
        "head": parts[-1]["head"],
        "recorder": versions.pop() if len(versions) == 1 else None,  # parts of two recorders are of none (item M-R30)
        "date": max(part["date"] for part in parts),
        "seconds": seconds,
        "files": sorted({file for part in parts for file in part["files"]}),
        "spawned": sorted({file for part in parts for file in part["spawned"]}),
        "functions": {key: sorted(files) for key, files in functions.items()},
    }


def read_recording(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data["functions"], dict) and isinstance(data["files"], list) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def write_recording(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(temp, path)


def join(paths: list[Path]) -> list[str]:
    """A level's recordings, one a pytest run, joined into the first of them (``union``), the others removed. A run that
    left none leaves the level with none, and a line saying so; none from any run, the plugin recorded nothing: no line."""
    found = [read_recording(path) for path in paths]
    if len(paths) < 2 or not any(found):
        return []
    for path in paths[1:]:
        drop(path)
    if not all(found):
        drop(paths[0])
        return ["reach: a run of this level left no recording, so none is kept: the reach record stands as it was (item M-R25)"]
    write_recording(paths[0], union([part for part in found if part is not None]))
    return []


class Gatherer:
    """The main process of a run across workers: which worker ran which test file, and the workers' parts joined at the
    end. It runs no test, so it records nothing itself."""

    def __init__(self, out: Path) -> None:
        self.out = out
        self.ran: dict[str, set[str]] = {}
        shutil.rmtree(parts_folder(out), ignore_errors=True)

    def reported(self, report) -> None:
        worker = getattr(getattr(report, "node", None), "gateway", None)
        self.ran.setdefault(worker.id if worker is not None else "?", set()).add(report.nodeid.split("::", 1)[0])

    def finish(self, head: str) -> str:
        """The parts joined into the run's recording, "" ; or the line saying why there is none."""
        parts, missing = [], []
        for worker, files in sorted(self.ran.items()):
            part = read_recording(parts_folder(self.out) / f"{worker}.json")
            gone = files - set(part["files"]) if part is not None else files
            if part is None or gone:
                missing.append(f"worker {worker} left " + ("no part" if part is None else f"a part without {', '.join(sorted(gone))}"))
            else:
                parts.append(part)
        self.clear()
        if missing or not parts:
            return f"reach: nothing recorded: {'; '.join(missing) or 'no worker ran a test'} (item M-R25)"
        write_recording(self.out, {**union(parts), "head": head})
        return ""

    def clear(self) -> None:
        shutil.rmtree(parts_folder(self.out), ignore_errors=True)


_GATHERER: list[Gatherer] = []


def _start(config) -> None:
    path = os.environ.get(ENV_VAR)
    if not path or _RECORDER or _GATHERER:
        return
    worker = xdist_worker()
    if not worker and across_workers(config):
        _GATHERER.append(Gatherer(Path(path)))
        return
    recorder = Recorder(Path(config.rootpath), parts_folder(Path(path)) / f"{worker}.json" if worker else Path(path))
    recorder.start()
    _RECORDER.append(recorder)


@pytest.hookimpl(tryfirst=True)
def pytest_load_initial_conftests(early_config, parser, args) -> None:
    """Item M-R23: the recording starts before the first conftest is imported, so what an import runs there (a
    module-level call) is on the record as the session's, never missing (a plugin given by -p hears this hook)."""
    _start(early_config)


def pytest_configure(config) -> None:
    _start(config)  # a run that loaded the plugin too late for the hook above


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_protocol(item, nextitem) -> None:
    if _RECORDER:
        file = item.nodeid.split("::", 1)[0]
        if file != _RECORDER[0].current_file:
            _RECORDER[0].switch(file)


@pytest.hookimpl(wrapper=True)
def pytest_fixture_setup(fixturedef, request):
    """What a session-wide fixture runs belongs to every test, not to the file that happened to ask for it first."""
    if not _RECORDER or fixturedef.scope not in ("session", "package"):
        return (yield)
    recorder = _RECORDER[0]
    back = recorder.current_file
    recorder.switch(SESSION)
    try:
        return (yield)
    finally:
        recorder.switch(back)


def pytest_runtest_logreport(report) -> None:
    if _GATHERER:
        _GATHERER[0].reported(report)
    if _RECORDER:
        file = report.nodeid.split("::", 1)[0]
        _RECORDER[0].seconds[file] = round(_RECORDER[0].seconds.get(file, 0.0) + report.duration, 3)


def pytest_sessionfinish(session, exitstatus) -> None:
    if _GATHERER:  # item M-R25: every worker's own end, its part written, comes before the main process's
        gatherer = _GATHERER.pop()
        if exitstatus == 0:
            why = gatherer.finish(head_of(session.config.rootpath))
            if why:
                print(f"\n{why}", flush=True)
        else:
            gatherer.clear()
    if _RECORDER:
        recorder = _RECORDER.pop()
        recorder.stop()
        if exitstatus == 0:  # a failed or stopped run shows too little: the older record stands
            recorder.gather()
            recorder.write(head_of(session.config.rootpath))
        else:
            shutil.rmtree(recorder.workers, ignore_errors=True)


def head_of(root: Path) -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


def not_held(serial: dict, across: dict) -> dict[str, list[str]]:
    """Item M-R25's proof (Mr. Hamilton's H2) and its detector: for each test file, what the recording of a run in one
    process holds that the one across workers does not; a file the second never saw holds nothing."""
    out: dict[str, list[str]] = {}
    for key, files in serial["functions"].items():
        for file in set(files) - MARKS - set(across["functions"].get(key, ())):
            out.setdefault(file, []).append(key)
    for file in set(serial["files"]) - set(across["files"]):
        out.setdefault(file, [])
    return {file: sorted(keys) for file, keys in sorted(out.items())}


def holds(serial: Path, across: Path) -> tuple[list[str], int]:
    """``holds``: the lines, and how many test files the second recording falls short on."""
    one, many = read_recording(serial), read_recording(across)
    if one is None or many is None:
        return [f"no recording can be read at {serial if one is None else across}"], 1
    missing = not_held(one, many)
    apart = {**{file: why for file, why in VARIES.items() if file in missing}, **{file: UI_FILE for file in missing if file.startswith("tests/ui/")}}
    short = {file: keys for file, keys in missing.items() if file not in apart}
    lines = [f"{file}: {len(keys)} function(s) missing: {', '.join(keys[:5])}{' ...' if len(keys) > 5 else ''}" for file, keys in short.items()]
    lines += [f"{file}: {len(missing[file])} function(s) missing, not counted: {why}" for file, why in sorted(apart.items())]
    more = sum(len(files) for files in many["functions"].values()) - sum(len(files) for files in one["functions"].values())
    lines.append(
        f"{len(one['files'])} test file(s), {len(one['functions'])} function(s) in one process; {len(many['files'])} and {len(many['functions'])} across workers; "
        f"{len(short)} test file(s) short, {more:+d} (function, file) pair(s) in all"
    )
    return lines, len(short)


# ---------------------------------------------------------------------------- what changed, function by function
def _without_docstring(node):
    body = node.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body = body[1:]
    return body


def _dump(nodes) -> str:
    return "\n".join(ast.dump(n) for n in nodes)


def bound_names(node: ast.stmt) -> list[str] | None:
    """Item M-R23: the names a module-level statement binds, where binding them is all it does (an assignment, an
    annotated or an augmented one, to plain names or a tuple of them); None for any other statement."""
    if isinstance(node, ast.Assign):
        targets = node.targets
    elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        targets = [node.target]
    else:
        return None
    names: list[str] = []
    for target in targets:
        for item in target.elts if isinstance(target, (ast.Tuple, ast.List)) else [target]:
            if not isinstance(item, ast.Name):
                return None
            names.append(item.id)
    return names


def _deferred(tree: ast.Module) -> bool:
    """Whether the module's annotations are left unevaluated (``from __future__ import annotations``)."""
    return any(isinstance(n, ast.ImportFrom) and n.module == "__future__" and any(a.name == "annotations" for a in n.names) for n in tree.body)


def _header(node, deferred: bool) -> list:
    """What a def's own statement evaluates when it runs: its decorators, defaults and, unless deferred, annotations."""
    args = node.args
    parts = [*node.decorator_list, *args.defaults, *(d for d in args.kw_defaults if d is not None)]
    if not deferred:
        every = [*args.posonlyargs, *args.args, *args.kwonlyargs, *(a for a in (args.vararg, args.kwarg) if a is not None)]
        parts += [a.annotation for a in every if a.annotation is not None]
        parts += [node.returns] if node.returns is not None else []
    return parts


def _plain(node, deferred: bool) -> bool:
    """Item M-R29: a def whose statement runs nothing but the binding of its name: no decorator, and no default or
    evaluated annotation that reads a name (R1's "undecorated", read to cover what else runs at the definition, so a
    def moved above the binding its default reads is a move that counts)."""
    return not node.decorator_list and not any(isinstance(n, ast.Name) for part in _header(node, deferred) for n in ast.walk(part))


def _read_names(nodes) -> set[str]:
    """Every name and attribute read anywhere in ``nodes``."""
    out: set[str] = set()
    for root in nodes:
        for node in ast.walk(root):
            if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store):
                out.add(node.id)
            elif isinstance(node, ast.Attribute) and not isinstance(node.ctx, ast.Store):
                out.add(node.attr)
    return out


def read_at_import(tree: ast.Module) -> set[str]:
    """Item M-R29: the names a module reads while its import runs: in a module-level statement, a default, a decorator, an
    annotation, a base or a class body (an attribute's name too), and everything a def or a class so read reads in turn,
    by its name, as a call at import runs it (the closure over the module's own defs and classes)."""
    bodies: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bodies.setdefault(node.name, set()).update(_read_names(node.body))
    found: set[str] = set()

    def visit(node) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.update(_read_names(_header(node, False)))  # every part, deferred or not: the wider reading
            return  # the body runs when called: followed below, by the def's name
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store):
            found.add(node.id)
        elif isinstance(node, ast.Attribute) and not isinstance(node.ctx, ast.Store):
            found.add(node.attr)
        for child in ast.iter_child_nodes(node):
            visit(child)

    for statement in tree.body:
        visit(statement)
    todo = list(found)
    while todo:
        for name in bodies.get(todo.pop(), ()):
            if name not in found:
                found.add(name)
                todo.append(name)
    return found


def free_defs(source: str) -> set[str]:
    """Item M-R29 (Mr. Hamilton's R1): the defs whose place in their body is free: plain (``_plain``), the only statement
    of their body binding that name, and named by nothing the module reads at its import (``read_at_import``), each by
    its qualified name; a moved def of these changes nothing an import runs."""
    tree = ast.parse(source)
    deferred = _deferred(tree)
    read = read_at_import(tree)
    # a name some function rebinds by ``global`` has a binding the body's statements do not show (item-check round 1)
    rebound = {name for node in ast.walk(tree) if isinstance(node, ast.Global) for name in node.names}
    out: set[str] = set()

    def walk(body, prefix: str) -> None:
        bound = _bindings(body)
        for node in body:
            if (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and bound is not None
                and _plain(node, deferred)
                and bound.get(node.name) == 1
                and node.name not in read
                and node.name not in rebound
            ):
                out.add(prefix + node.name)
            elif isinstance(node, ast.ClassDef):
                walk(node.body, f"{prefix}{node.name}.")

    walk(tree.body, "")
    return out


def _bindings(body) -> dict[str, int] | None:
    """Item M-R29 (item-check round 1, rows 1 and 6): how many statements of a body bind each name, those inside its
    ``if``, ``try``, ``with``, ``for``, ``while`` and ``match`` blocks included (a def, a class, an import's every
    alias, a stored name, a loop's or a ``with``'s target, an ``except``'s name); None when a star import binds names
    no text shows."""
    bound: dict[str, int] = {}
    for node in _module_statements(body):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names = [node.name]
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            if any(alias.name == "*" for alias in node.names):
                return None
            names = [alias.asname or alias.name.split(".")[0] for alias in node.names]
        else:
            # a block's own header (a loop's target, a with's names, a test's walrus, an except's name), or a whole
            # simple statement; the statements inside a block are visited on their own
            parts = [getattr(node, field) for field in ("target", "iter", "test", "items", "subject") if getattr(node, field, None) is not None]
            parts = parts if isinstance(node, _BLOCKS) else [node]
            names = [n.id for part in parts for item in (part if isinstance(part, list) else [part]) for n in ast.walk(item)
                     if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]
            names += [h.name for h in getattr(node, "handlers", ()) if h.name]
            names += [n.name for case in getattr(node, "cases", ()) for n in ast.walk(case.pattern) if getattr(n, "name", None)]
        for name in names:
            bound[name] = bound.get(name, 0) + 1
    return bound


def units(source: str) -> dict[str, str]:
    """A module's code by unit: each function and method by its qualified name (decorators and signature included, its
    docstring left out), each class's own statements under ``<name>.<class>``, each module-level name's own statements
    under ``<name>.NAME`` (item M-R23), the rest under ``<module>``; an import or a docstring is in none of them, and a
    comment or a line's place never shows. The order of every statement of the module and of each class's body is a
    unit of its own (``<order>``, ``<name>.<order>``, item M-R29): a def or a class by its name, marked ``@`` when its
    statement runs anything (``_plain``), an import by its text, a binding by its names, any other statement by its text."""
    tree = ast.parse(source)
    deferred = _deferred(tree)
    out: dict[str, str] = {}

    def add(key: str, text: str) -> None:
        out[key] = f"{out[key]}\n{text}" if key in out else text  # a property's getter and setter share a name

    def walk(body, prefix: str, rest: str) -> None:
        loose = []
        order = []  # the body's own statements in their order (item-check round 1, Mr. Hamilton's row 1; item M-R29, R1)
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                add(prefix + node.name, _dump([*node.decorator_list, node.args, *_without_docstring(node)]))
                # a decorated def by its decorators too: a property's getter and setter share a name, not an entry
                marks = " ".join(ast.dump(d) for d in node.decorator_list)  # one line: the order is read line by line
                order.append(f"def {node.name}" if _plain(node, deferred) else f"@def {node.name} {marks}")
            elif isinstance(node, ast.ClassDef):
                add(f"{prefix}{node.name}{CLASS_BODY}", _dump([*node.decorator_list, *node.bases, *node.keywords]))
                walk(_without_docstring(node), f"{prefix}{node.name}.", f"{prefix}{node.name}{CLASS_BODY}")
                order.append(f"@class {node.name} {' '.join(ast.dump(d) for d in node.decorator_list)}" if node.decorator_list else f"class {node.name}")
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                order.append("import " + ast.dump(node))
            elif rest == MODULE and (names := bound_names(node)) is not None:
                for name in names:
                    add(NAME + name, ast.dump(node))
                order.append("=" + ",".join(names))
            else:
                loose.append(node)
                order.append("!" + ast.dump(node))
        if loose:
            add(rest, _dump(loose))
        if order:
            out[ORDER if rest == MODULE else prefix + ORDER] = "\n".join(order)

    walk(_without_docstring(tree), "", MODULE)
    return out


def reordered(old: str | None, new: str | None, free: set[str]) -> bool:
    """Item M-R29 (R1): whether the statements both versions of a body hold run in another order, a move of a free def
    (``free``: its name in that body, free in both versions) apart; a statement added, changed or removed is its own
    unit's change."""
    drop = {f"def {name}" for name in free}
    seqs = [[s for s in (text or "").split("\n") if s and s not in drop] for text in (old, new)]
    common = set(seqs[0]) & set(seqs[1])
    return [s for s in seqs[0] if s in common] != [s for s in seqs[1] if s in common]


def imports_of(tree: ast.Module) -> dict[str, str]:
    """Each name the module's top-level imports bind, and what it is bound to."""
    out: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            out.update({alias.asname or alias.name.split(".")[0]: alias.name for alias in node.names})
        elif isinstance(node, ast.ImportFrom):
            out.update({alias.asname or alias.name: f"{'.' * node.level}{node.module or ''}:{alias.name}" for alias in node.names})
    return out


def surface_changed(old: str, new: str) -> bool:
    """A removed or rebound import, or a new module docstring: what other modules and the tests read. An added name is free."""
    before, after = ast.parse(old), ast.parse(new)
    bound = imports_of(after)
    return any(bound.get(name) != target for name, target in imports_of(before).items()) or ast.get_docstring(before) != ast.get_docstring(after)


def is_alias(source: str, name: str) -> bool:
    """Item M-R23: whether a module-level statement binds ``name`` to another name (``Tool = LineTool``, ``x = a.b``):
    an alias of a class or a function, which ``inspect.getmembers`` and identity checks read with no name of their own."""
    for node in ast.parse(source).body:
        if name in (bound_names(node) or ()) and isinstance(getattr(node, "value", None), (ast.Name, ast.Attribute)):
            return True
    return False


class Change(NamedTuple):
    """One file's change: the functions that differ, the classes whose every method counts, whether something outside
    any function differs that only the import map can place, and the module-level names whose binding changed (item
    M-R23: followed to the functions that read them)."""

    functions: frozenset[str]
    classes: frozenset[str]
    module: bool
    names: frozenset[str] = frozenset()


def change_in(old: str | None, new: str | None) -> Change:
    """``old`` or ``new`` None: the file is new, so nothing older leans on it, or gone, so its callers changed too."""
    if old is None or new is None:
        return Change(frozenset(k for k in units(old) if not k.startswith("<")) if old else frozenset(), frozenset(), False)
    before, after = units(old), units(new)
    functions: set[str] = set()
    classes: set[str] = set()
    names: set[str] = set()
    module = surface_changed(old, new)
    free: set[str] | None = None
    for key in before.keys() | after.keys():
        if before.get(key) == after.get(key):
            continue
        if key == MODULE:
            module = True
        elif key == ORDER or key.endswith("." + ORDER):
            # the statements both versions hold, in their order: a reorder runs the import differently (Mr. Hamilton's
            # row 1; item M-R29, his R1: a def, a class and an import too, the module's and each class's), a plain
            # def's free move apart; a statement added, changed or removed is its own unit's change
            free = free_defs(old) & free_defs(new) if free is None else free
            prefix = key[: -len(ORDER)]
            here = {name[len(prefix) :] for name in free if name.startswith(prefix) and "." not in name[len(prefix) :]}
            module = module or reordered(before.get(key), after.get(key), here)
        elif key.startswith(NAME):
            name = key[len(NAME) :]
            if name.startswith("__") and name.endswith("__"):
                module = True  # a dunder (__all__, __version__) is read by the import system and by string
            if key not in after:
                module = True  # a removed name fails every import of it, read or not (the reviewer's major, row 3)
            names.add(name)
        elif key.endswith(CLASS_BODY):
            module = module or key in before  # a field default or a base is read without running a method
        elif key in before:
            functions.add(key)
        elif "." in key:
            classes.add(key.rsplit(".", 1)[0])  # a new method can override an inherited one
    if names and any(is_alias(text, name) for text in (old, new) for name in names):
        module = True
    if (functions or classes or names) and (memoised(old) or memoised(new)):
        module = True
    return Change(frozenset(functions), frozenset(classes), module, frozenset(names))


_BLOCKS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try, ast.TryStar, ast.Match)


def _module_statements(body):
    """A module's statements outside any def or class, those inside its ``if``, ``try``, ``with``, ``for``, ``while``
    and ``match`` blocks included: all run at its import (a class body's the same, at the class's)."""
    for node in body:
        yield node
        if isinstance(node, _BLOCKS):
            for part in ("body", "orelse", "finalbody"):
                yield from _module_statements(getattr(node, part, ()))
            for handler in getattr(node, "handlers", ()):
                yield from _module_statements(handler.body)
            for case in getattr(node, "cases", ()):
                yield from _module_statements(case.body)


def _locals_of(node) -> set[str]:
    """The names a function binds as its own (its parameters, and what it stores but declares neither ``global`` nor
    ``nonlocal``), a def or a class inside it by its name; what is inside a def, a lambda or a class within it apart."""
    args = node.args
    own = {a.arg for a in (*args.posonlyargs, *args.args, *args.kwonlyargs, *(a for a in (args.vararg, args.kwarg) if a is not None))}
    declared: set[str] = set()
    for child in _own_nodes(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Del)):
            own.add(child.id)
        elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and child is not node:
            own.add(child.name)
        elif isinstance(child, (ast.Import, ast.ImportFrom)):
            own.update(alias.asname or alias.name.split(".")[0] for alias in child.names)
        elif isinstance(child, ast.ExceptHandler) and child.name:
            own.add(child.name)
        elif isinstance(child, (ast.Global, ast.Nonlocal)):
            declared.update(child.names)
    return own - declared


def _own_nodes(node):
    """The nodes of a function (or a lambda) outside the defs, lambdas and classes written inside it, which bind their own."""
    todo = list(ast.iter_child_nodes(node))
    while todo:
        child = todo.pop()
        yield child
        if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            todo.extend(ast.iter_child_nodes(child))


def _root_name(node) -> str | None:
    """The plain name an attribute or an item chain starts from (``CACHE`` of ``CACHE.rows[k]``), if any."""
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _stored_into(node) -> str | None:
    """The target a node stores into, as written: an item or an attribute set or deleted, or a container filled in place."""
    if isinstance(node, (ast.Subscript, ast.Attribute)) and isinstance(node.ctx, (ast.Store, ast.Del)):
        return ast.unparse(node)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in _FILLS:
        return ast.unparse(node.func.value)
    return None


def _saves(value, target: str) -> bool:
    """Whether ``value`` reads the target's value as it stands: ``<target>`` itself, or ``getattr(<root>, "<attr>",
    None)`` for a target ``<root>.<attr>`` (item-check round 1, FLAG 2: another default is what the restore puts back
    where the attribute was unset, and stays past the call)."""
    if ast.unparse(value) == target:
        return True
    if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "getattr" and len(value.args) == 3 and not value.keywords):
        return False
    attr, default = value.args[1], value.args[2]
    if not (isinstance(default, ast.Constant) and default.value is None):
        return False
    return isinstance(attr, ast.Constant) and isinstance(attr.value, str) and f"{ast.unparse(value.args[0])}.{attr.value}" == target


def _fixed_place(node) -> bool:
    """Whether a target names one place whatever runs between its store and its restore: a root name followed by
    attributes and constant keys alone (item-check round 1, FLAG 4: a key the function rebinds, or a call, makes the
    restore write another place than the store)."""
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        if isinstance(node, ast.Subscript) and not isinstance(node.slice, ast.Constant):
            return False
        node = node.value
    return isinstance(node, ast.Name)


def _binds(function, name: str) -> int:
    """How often a function binds ``name`` as its own (an inner def, lambda or class apart, which bind their own)."""
    count = 0
    for node in _own_nodes(function):
        if isinstance(node, ast.Name):
            count += node.id == name and isinstance(node.ctx, (ast.Store, ast.Del))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
            count += getattr(node, "name", None) == name
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            count += sum((alias.asname or alias.name.split(".")[0]) == name for alias in node.names)
        elif isinstance(node, ast.MatchMapping):
            count += node.rest == name
    return count


def _restored(tree: ast.Module) -> set[int]:
    """Item M-R30 (decision 565): the stores into a module-level target T that a function F saves first and puts back
    from that save in a ``finally``, which keep nothing past the call, as ``relocate.kept_pieces`` holds its split while
    a relocation runs. Each such store and its restore, by ``id``, when all hold: a statement of F's body binds a local L
    from T's value (``L = T``, or ``L = getattr(<root>, "<attr>", None)``); a later statement of F's body is the store
    ``T = <value>``, T a root name with attributes and constant keys alone, and the next is a ``try`` whose ``finally``
    begins with ``T = L``; F binds L there alone and reads it nowhere but in that restore (so the saved value goes back
    as it was), and no function within F declares it ``nonlocal``; F holds no ``global`` statement (``memoised``'s own
    rule: one makes the module a cache whatever it stores); and no other function of the module stores into T. Every
    other store, in F or elsewhere, is read as before. The ``try`` must come next, and the restore first in its
    ``finally``: a statement between the store and either could raise or return and leave T's new value past the call
    (item-check round 1, the reviewer's major and FLAG 3)."""
    functions = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))]
    storers: dict[str, set[int]] = {}
    for function in functions:
        for node in _own_nodes(function):
            target = _stored_into(node)
            if target is not None:
                storers.setdefault(target, set()).add(id(function))
    excused: set[int] = set()
    for function in functions:
        if isinstance(function, ast.Lambda):  # no statements, so no try
            continue
        body = function.body
        for at, (store, after) in enumerate(zip(body, body[1:])):
            if not (isinstance(store, ast.Assign) and len(store.targets) == 1 and isinstance(store.targets[0], (ast.Attribute, ast.Subscript))):
                continue
            if not isinstance(after, (ast.Try, ast.TryStar)) or not _fixed_place(store.targets[0]):
                continue
            target = ast.unparse(store.targets[0])
            if storers.get(target) != {id(function)}:  # another function stores into it too
                continue
            for restore in after.finalbody[:1]:  # the finally's first statement: nothing ahead of it can skip it
                if not (isinstance(restore, ast.Assign) and len(restore.targets) == 1 and isinstance(restore.value, ast.Name)):
                    continue
                if not isinstance(restore.targets[0], (ast.Attribute, ast.Subscript)) or ast.unparse(restore.targets[0]) != target:
                    continue
                saved = restore.value.id
                saving = any(
                    isinstance(line, ast.Assign) and len(line.targets) == 1 and isinstance(line.targets[0], ast.Name)
                    and line.targets[0].id == saved and _saves(line.value, target)
                    for line in body[:at]
                )
                reads = [n for n in ast.walk(function) if isinstance(n, ast.Name) and n.id == saved and isinstance(n.ctx, ast.Load)]
                declared = any(isinstance(n, ast.Nonlocal) and saved in n.names for n in ast.walk(function))
                if saving and _binds(function, saved) == 1 and reads == [restore.value] and not declared:
                    excused.update({id(store.targets[0]), id(restore.targets[0])})
    return excused


@functools.lru_cache(maxsize=4096)
def memoised(text: str) -> bool:
    """Whether a module keeps what a function computed past the call, so the record shows only the first test files to
    run it: a ``lru_cache`` or ``functools.cache``; and (item M-R29, Mr. Hamilton's S297 (c)) a function that rebinds a
    module-level name (a ``global`` statement) or stores into a module-level container, class or function it reads (an
    item or an attribute set or deleted, or a call that fills it in place: ``append``, ``setdefault``, ``update``, ...),
    an imported name included (``sys.path[:] = ...``), a name it binds as its own apart; a store the same function
    saves first and puts back from that save in a ``finally`` apart (item M-R30, ``_restored``). A module that does
    not parse counts as one."""
    if _MEMOISED.search(text):
        return True
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return True
    shared: set[str] = set()  # what the module binds at its top, in any of its module-level blocks
    for node in _module_statements(tree.body):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            shared.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            shared.update(alias.asname or alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.For, ast.AsyncFor, ast.With, ast.AsyncWith)):
            shared.update(n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store))
    excused = _restored(tree)
    for function in ast.walk(tree):
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        own = _locals_of(function)
        for node in _own_nodes(function):
            if isinstance(node, ast.Global):
                return True
            target = None
            if isinstance(node, (ast.Subscript, ast.Attribute)) and isinstance(node.ctx, (ast.Store, ast.Del)):
                target = node.value
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in _FILLS:
                target = node.func.value
            name = _root_name(target) if target is not None else None
            if name is not None and name in shared and name not in own and id(node) not in excused:
                return True
    return False


# ---------------------------------------------------------------------------- module-level names, followed (item M-R23)
class Sources:
    """The Python files of ``jjcad``, ``tools`` and ``tests`` as one version holds them: the working tree, or a commit
    (the replay), read once."""

    ROOTS = ("jjcad", "tools", "tests")

    def __init__(self, repo: Path, rev: str | None = None) -> None:
        self.repo, self.rev = repo, rev
        self._texts: dict[str, str] | None = None

    def texts(self) -> dict[str, str]:
        if self._texts is None:
            self._texts = self._read_tree() if self.rev is None else self._read_commit()
        return self._texts

    def _read_tree(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for root in self.ROOTS:
            for path in sorted((self.repo / root).rglob("*.py")):
                if "__pycache__" not in path.parts:
                    try:
                        out[path.relative_to(self.repo).as_posix()] = path.read_text(encoding="utf-8", errors="replace")
                    except OSError:
                        continue
        return out

    def _read_commit(self) -> dict[str, str]:
        listed = subprocess.run(["git", "ls-tree", "-r", "--name-only", str(self.rev), "--", *self.ROOTS], cwd=self.repo, capture_output=True, text=True)
        names = [n for n in listed.stdout.splitlines() if n.endswith(".py")]
        batch = subprocess.run(["git", "cat-file", "--batch"], cwd=self.repo, input="".join(f"{self.rev}:{n}\n" for n in names).encode(), capture_output=True)
        out, data, at = {}, batch.stdout, 0
        for name in names:
            end = data.index(b"\n", at)
            header = data[at:end].split()
            at = end + 1
            if len(header) == 3 and header[1] == b"blob":
                size = int(header[2])
                out[name] = data[at : at + size].decode("utf-8", errors="replace")
                at += size + 1
        return out


def module_of(rel: str) -> str:
    parts = list(Path(rel).with_suffix("").parts)
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _word(names) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(re.escape(n) for n in sorted(names)) + r")\b")


def _names_a_string(value: str, names) -> str | None:
    return next((n for n in names if value == n or value.endswith(("." + n, ":" + n))), None)


class Reads(NamedTuple):
    """How one module reads some names: the functions reading them (by unit), and the reads at import, by string and
    the star imports and dynamic reads that leave them to the import map, each as "<what> line N"."""

    functions: frozenset[str]
    at_import: tuple[str, ...]
    by_string: tuple[str, ...]
    blind: tuple[str, ...]
    renamed: frozenset[str] = frozenset()  # a followed name the module imports at its top under a name of its own (a re-export)


def reads(text: str, names: set[str], own: bool, calls_only: bool = False) -> Reads | None:
    """Where a module reads ``names``: its own (``own``) by their plain names, any module by the names it imports them as
    and as attributes (``x.LIMIT``). A read inside a function belongs to it (its outer function for an inner one); one in
    a default, a decorator, an annotation, a base, a class body or any module-level statement happens at import. With
    ``calls_only``, only a call at import counts (a function: what calls it later is on the record). None when the text
    does not parse."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    aliases = {name: name for name in names} if own else {}
    blind: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    blind.append(f"a star import line {node.lineno}")
                elif alias.name in names:
                    aliases[alias.asname or alias.name] = alias.name
    renamed = frozenset(  # item M-R29 (Mr. Hamilton's N4): an import in a module-level if, try or with block too
        alias.asname
        for node in _module_statements(tree.body)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
        if alias.name in names and alias.asname and alias.asname != alias.name
    )
    if own:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("globals", "vars") and not (node.func.id == "vars" and node.args):
                blind.append(f"{node.func.id}() line {node.lineno}")
        blind += [f"a module {n.name} line {n.lineno}" for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("__getattr__", "__dir__")]
    docstrings = {
        id(n.body[0].value)
        for n in ast.walk(tree)
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and n.body
        and isinstance(n.body[0], ast.Expr)
        and isinstance(n.body[0].value, ast.Constant)
    }
    functions: set[str] = set()
    at_import: list[str] = []
    by_string: list[str] = []

    def named(node) -> str | None:
        if isinstance(node, ast.Name) and node.id in aliases and not isinstance(node.ctx, ast.Store):
            return aliases[node.id]
        if isinstance(node, ast.Attribute) and node.attr in names and not isinstance(node.ctx, ast.Store):
            return node.attr
        return None

    def check(node, unit: str | None) -> None:
        if calls_only:
            name = named(node.func) if isinstance(node, ast.Call) else None
            if name and unit is None:
                at_import.append(f"{name} called line {node.lineno}")
            return
        name = named(node)
        if name:
            if unit is None:
                at_import.append(f"{name} line {node.lineno}")
            else:
                functions.add(unit)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
            hit = _names_a_string(node.value, names)
            if hit:
                by_string.append(f"{hit} as {node.value!r} line {node.lineno}")

    def visit(node, unit: str | None, prefix: str) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for part in (*node.decorator_list, node.args, *([node.returns] if node.returns else [])):
                visit(part, unit, prefix)
            if calls_only and unit is None:
                for decorator in node.decorator_list:  # a bare decorator is called at import
                    name = named(decorator)
                    if name:
                        at_import.append(f"{name} as a decorator line {decorator.lineno}")
            for statement in node.body:
                visit(statement, unit if unit is not None else prefix + node.name, prefix)
            return
        if isinstance(node, ast.ClassDef):
            for part in (*node.decorator_list, *node.bases, *node.keywords):
                visit(part, unit, prefix)
            if calls_only and unit is None:
                for decorator in node.decorator_list:
                    name = named(decorator)
                    if name:
                        at_import.append(f"{name} as a decorator line {decorator.lineno}")
            for statement in node.body:
                visit(statement, unit, prefix + node.name + "." if unit is None else prefix)
            return
        check(node, unit)
        for child in ast.iter_child_nodes(node):
            visit(child, unit, prefix)

    for statement in tree.body:
        visit(statement, None, "")
    return Reads(frozenset(functions), tuple(at_import), tuple(by_string), tuple(blind), renamed)


class Followed(NamedTuple):
    """What a file's change reaches beyond its changed functions (item M-R23): the test files, or None and why the
    import map decides; the readers and the test files naming the names, for the replay's proof."""

    files: set[str] | None
    why: str
    readers: tuple[str, ...] = ()
    tests: tuple[str, ...] = ()


def follow(rel: str, change: Change, record: dict, sources: Sources, wide: set[str]) -> Followed:
    """A changed module-level name, followed function by function: the test files that ran a function reading it, and
    the import map's test files whose text names it. Every way the record cannot see a read leaves the file to the
    import map (the module's docstring lists them); so does a changed top-level function called at import."""
    texts = sources.texts()
    top = {name for name in change.functions if "." not in name}
    if top:
        pattern = _word(top)
        for path, text in texts.items():
            if path.startswith("jjcad/") and path.endswith(".py") and pattern.search(text):
                found = reads(text, top, own=path == rel, calls_only=True)
                if found is None:
                    return Followed(None, f"{path} does not parse")
                if found.at_import:
                    return Followed(None, f"a changed function is called at import ({path}: {found.at_import[0]})")
    if not change.names:
        return Followed(set(), "")
    # each name followed under every name it is imported as at a module's top (a re-export: `from x import LIMIT as CAP`
    # in y, read as CAP in z), the texts read again until no new name comes (item-check round 1, Mr. Hamilton's row 2)
    names = set(change.names)
    while True:
        pattern = _word(names)
        readers: set[str] = set()
        tests: set[str] = set()
        renamed: set[str] = set()
        for path, text in texts.items():
            if not pattern.search(text):
                continue
            if path.startswith("jjcad/"):
                found = reads(text, names, own=path == rel)
                if found is None:
                    return Followed(None, f"{path} does not parse")
                for what, kind in ((found.at_import, "read at import"), (found.by_string, "read by string"), (found.blind, "read where the record cannot follow")):
                    if what:
                        return Followed(None, f"{', '.join(sorted(names))} {kind} ({path}: {what[0]})")
                if found.functions and memoised(text):
                    return Followed(None, f"{', '.join(sorted(names))} read in {path}, which holds a memoised function")
                readers.update(f"{path}::{unit}" for unit in found.functions)
                renamed |= found.renamed
            elif path.startswith("tests/") and Path(path).name.startswith("test_"):
                if path in wide:
                    tests.add(path)
            else:
                return Followed(None, f"{', '.join(sorted(names))} named in {path}, which the record does not see")
        if renamed <= names:
            break
        names |= renamed
    if not readers and not tests:
        return Followed(None, f"{', '.join(sorted(names))} read by no function or test the record sees")
    called = {key.split("::", 1)[1].rsplit(".", 1)[-1] for key in readers}
    pattern = _word(called)
    for path, text in texts.items():
        if path.startswith("jjcad/") and pattern.search(text):
            found = reads(text, called, own=True, calls_only=True)  # any function of that name, in any module: the wider reading
            if found is not None and found.at_import:
                return Followed(None, f"a reader of {', '.join(sorted(names))} is called at import ({path}: {found.at_import[0]})")
    out = set(tests)
    for key in sorted(readers):
        files = set(record["functions"].get(key, ()))
        if files & MARKS or not files:
            return Followed(None, f"{key}, a reader of {', '.join(sorted(names))}, " + ("ran in an import or a session-wide fixture" if files else "ran in no test file"))
        out |= files
    return Followed(out, "", tuple(sorted(readers)), tuple(sorted(tests)))


# ---------------------------------------------------------------------------- the renewal (item M-R23)
def pending_path(repo: Path, level: str) -> Path:
    """Where a level's recording goes while it runs: its own file under ``.gate/reach-pending``."""
    return repo / PENDING / f"{level}-{time.strftime('%Y%m%d-%H%M%S')}-{time.perf_counter_ns()}.json"


def keep(path: Path, tree: str, level: str, whole: list[str] | None, left: list[str] | None = None) -> list[str]:
    """A passed level's recording kept as a renewal of the record: the tree it tested, the test files it ran whole at the
    full seed count (None: every file, as the full level runs them) and those the change reached that it left to the
    item's full gate (item M-R24). Nothing when the run wrote no recording."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    data.update({"tree": tree, "level": level, "whole": sorted(whole) if whole is not None else None, "left": sorted(left or ()), "made": time.time()})
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(temp, path)
    return [f"{level}: its recording of what each test file ran kept for the tree {tree[:12]}, until a commit holds that tree (tools/gate_reach.py)"]


def drop(path: Path) -> None:
    """A failed level's recording, and its worker folder, removed."""
    path.unlink(missing_ok=True)
    shutil.rmtree(path.parent / f"{path.stem}.workers", ignore_errors=True)
    shutil.rmtree(parts_folder(path), ignore_errors=True)


def merged(record: dict, renewal: dict, head: str) -> dict:
    """The record renewed: a test file the renewal ran whole has its functions, seconds and child processes replaced;
    one it ran in part keeps its old ones beside the new; the others stand as they were."""
    ran = set(renewal.get("files", ()))
    whole = ran if renewal.get("whole") is None else ran & set(renewal["whole"])
    functions: dict[str, list[str]] = {}
    for key, files in record.get("functions", {}).items():
        kept = [f for f in files if f not in whole]
        if kept:
            functions[key] = kept
    for key, files in renewal.get("functions", {}).items():
        functions[key] = sorted(set(functions.get(key, ())) | set(files))
    seconds = {f: s for f, s in record.get("seconds", {}).items() if f not in whole}
    seconds.update({f: s for f, s in renewal.get("seconds", {}).items() if f in whole or f not in seconds})
    spawned = (set(record.get("spawned", ())) - whole) | set(renewal.get("spawned", ()))
    version = renewal.get("recorder")  # item M-R30: a record renewed in part is as old as its oldest part
    if record and record.get("recorder") != version:
        older = record.get("recorder")
        version = min(older, version) if isinstance(older, int) and isinstance(version, int) else None
    return {
        "head": head,
        "recorder": version,
        "date": renewal.get("date", time.strftime("%Y-%m-%dT%H:%M:%S")),
        "seconds": seconds,
        "files": sorted(set(record.get("files", ())) | ran),
        "spawned": sorted(spawned),
        "left": sorted((set(record.get("left", ())) - whole) | set(renewal.get("left", ()))),  # item M-R24: reached, and not run since
        "functions": functions,
        "renewed": [*record.get("renewed", ())[-19:], {"level": renewal.get("level"), "tree": renewal.get("tree"), "head": head}],
    }


def gate_module():
    """``tools/gate.py`` from this module's own folder (the base copy's in a gate run from one), whose reading of the
    working tree keys every renewal: one reading, its staged modes with it (item M-R28)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gate

    return gate


def working_tree(repo: Path) -> str:
    """The working tree's id as a commit of it would hold it (``tools/gate.py``'s ``tree_id``: an index of its own, read
    from HEAD with no file times, so every file is read again and a same-size edit is never taken for HEAD's file)."""
    return gate_module().tree_id(repo)


def commits_since(repo: Path, head: str | None) -> list[tuple[str, str]]:
    """(commit, tree) from HEAD back to ``head`` itself, newest first; the last 50 of HEAD's when ``head`` is None."""
    spans = [["HEAD", f"^{head}"], ["-1", head]] if head else [["-n", "50", "HEAD"]]
    out: list[tuple[str, str]] = []
    for span in spans:
        lines = subprocess.run(["git", "log", "--format=%H %T", *span], cwd=repo, capture_output=True, text=True).stdout.splitlines()
        out += [(line.split()[0], line.split()[1]) for line in lines if len(line.split()) == 2]
    return out


def adopt(repo: Path) -> list[str]:
    """Each kept renewal, oldest first: adopted where a commit since the record's (or the record's own) holds the tree it
    tested, that commit becoming the record's head; left kept while the working tree is still that tree; else
    discarded. A full level's renewal stands alone; a quick's renews an existing record."""
    folder = repo / PENDING
    if not folder.is_dir():
        return []
    notes: list[str] = []
    renewals = []
    for path in folder.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if "tree" in data:  # a recording whose level has not passed yet has none
            renewals.append((data.get("made", 0.0), path, data))
    working: str | None = None
    for _made, path, data in sorted(renewals, key=lambda item: item[0]):
        record = load(repo)
        behind = record is not None and is_behind_head(repo, record.get("head", ""))
        chain = commits_since(repo, record["head"] if behind and record is not None else None)
        match = next((sha for sha, tree in chain if tree == data["tree"]), None)
        what = f"the {data.get('level')} level's renewal of the tree {data['tree'][:12]}"
        if match is None:
            working = working or working_tree(repo)
            if working == data["tree"]:
                notes.append(f"reach: {what} waits for a commit of that tree")
                continue
            notes.append(f"reach: {what} discarded: no commit since the record's holds that tree, and the working tree no longer does")
            drop(path)
            continue
        if data.get("whole") is None:
            renewed = merged({}, data, match)
        elif record is None or not behind:
            notes.append(f"reach: {what} discarded: a quick level's recording renews a record, and there is none behind HEAD")
            drop(path)
            continue
        else:
            renewed = merged(record, data, match)
        target = repo / RECORD
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps(renewed), encoding="utf-8")
        os.replace(temp, target)
        drop(path)
        notes.append(f"reach: {what} adopted: the reach record's commit is now {match[:7]}")
    return notes


# ---------------------------------------------------------------------------- narrowing the import map's list
def load(repo: Path, path: Path | None = None) -> dict | None:
    try:
        return json.loads((path or repo / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def starts_a_child_process(path: Path) -> bool:
    try:
        return bool(_CHILD_PROCESS.search(path.read_text(encoding="utf-8", errors="replace")))
    except OSError:
        return True


def read_at(repo: Path, base: str, rel: str) -> str | None:
    proc = subprocess.run(["git", "show", f"{base}:{rel}"], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.stdout if proc.returncode == 0 else None


def reach_of(path: str, change: Change, record: dict) -> set[str] | None:
    """The test files that ran what changed in ``path``; None when the record cannot place it, so the import map decides:
    a function no test file ran, or (item M-R29, Mr. Hamilton's S297 (b)) one an import or a session-wide fixture ran,
    whose result outlives the test file that happened to run it, as ``follow`` reads a reader."""
    in_file = {key: files for key, files in record["functions"].items() if key.startswith(f"{path}::")}
    if not in_file or change.module:
        return None
    out: set[str] = set()
    for key in [f"{path}::{name}" for name in change.functions] + [f"{path}::{name}.__init__" for name in change.classes]:
        files = set(in_file.get(key, ()))  # a new method: every user of its class ran the class's own __init__
        if not files or files & MARKS:
            return None
        out |= files
    return out


def edited_since(repo: Path, head: str) -> set[str]:
    """Every file that differs from the record's commit, untracked ones included, read from an index of its own made
    from HEAD with no file times (``working_tree``'s), so a same-size edit is never taken for the old file (item-check
    round 1, the reviewer's note 17: git's diff against the real index trusts a file's time and size)."""
    return set(gate_module().changed_files(repo, head))


def is_behind_head(repo: Path, head: str) -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", head, "HEAD"], cwd=repo, capture_output=True).returncode == 0


def narrowed(repo: Path, base: str, changed: list[str], select, record: dict | None = None, read_new=None, sources: Sources | None = None,
             explain: dict | None = None, dropped: list | None = None) -> tuple[list[str] | None, list[str]]:
    """The import map's test files for ``changed``, cut to those the record shows running what changed, and the notes.
    ``read_new`` gives a file's new text for a past commit (the replay, with ``sources`` at that commit), else the
    working tree is read, the kept renewals are adopted first (item M-R23), and the change is everything since the
    record's commit: a call added before the last push is what the record does not know. ``explain`` gets, by file,
    what each changed file's names were followed to (the replay's proof)."""
    adopted: list[str] = []
    if record is None and read_new is None:
        adopted = adopt(repo)
    record = load(repo) if record is None else record
    if record is None:
        return select(repo, changed), ["quick: no reach record yet (.gate/reach.json, written by a green gate.py full): the import map's list stands", *adopted]
    if not is_behind_head(repo, record.get("head", "")):
        return select(repo, changed), [f"quick: the reach record's commit {record.get('head', '?')[:7]} is not behind HEAD: the import map's list stands", *adopted]
    edited: set[str] = set()
    if read_new is None:
        edited = edited_since(repo, record["head"])
        base = record["head"]
        changed = sorted(set(changed) | edited)
    wide = select(repo, changed)
    if wide is None:
        return None, adopted
    wide_set = set(wide)
    sources = sources or Sources(repo)
    known = set(record["files"])
    kept: set[str] = set()
    code = [p for p in changed if p.startswith("jjcad/") and p.endswith(".py")]
    others = [p for p in changed if p not in code]
    if others:
        kept.update(select(repo, others) or [])
    unknown: list[str] = []
    reasons: list[str] = []
    for rel in code:
        path = repo / rel
        try:
            new = read_new(rel) if read_new else (path.read_text(encoding="utf-8") if path.is_file() else None)
            change = change_in(read_at(repo, base, rel), new)
        except SyntaxError:
            change = Change(frozenset(), frozenset(), True)
        reached = reach_of(rel, change, record)
        if reached is not None:
            followed = follow(rel, change, record, sources, wide_set)
            if explain is not None:
                explain[rel] = {"names": sorted(change.names), "readers": list(followed.readers), "tests": list(followed.tests), "why": followed.why}
            if followed.files is None:
                reasons.append(f"quick: {rel}: {followed.why}: the import map decides")
                reached = None
            else:
                reached |= followed.files
        if reached is None:
            unknown.append(rel)
            kept.update(select(repo, [rel]) or [])
            kept.update(f for key, files in record["functions"].items() if key.startswith(f"{rel}::") for f in files if f not in MARKS)
        else:
            kept.update(reached)
    if code:
        spawned = set(record.get("spawned", ()))
        kept.update(t for t in wide_set if t not in known)  # newer than the record
        kept.update(t for t in wide_set if t in spawned or starts_a_child_process(repo / t))  # a child process is out of its sight
        kept.update(wide_set & set(record.get("left", ())))  # item M-R24: its entries are older than the record's commit
    out = sorted(t for t in kept if (repo / t).is_file())
    if dropped is not None:  # the import map's files the cut left out, for the run's log (Mr. Hamilton's row 5: a defect let past traced)
        dropped.extend(sorted(wide_set - set(out)))
    seconds = record.get("seconds", {})
    notes = [
        f"quick: the reach record of {record.get('head', '?')[:7]} cuts the import map's {len(wide)} test file(s) to {len(out)} "
        f"(about {sum(seconds.get(t, 0.0) for t in out) / 60:.1f} of {sum(seconds.get(t, 0.0) for t in wide) / 60:.1f} min)"
    ]
    if record.get("recorder") != RECORDER:  # item M-R30 (S304): an older record lacks what a later recorder marks
        notes.append(
            f"quick: the reach record of {record.get('head', '?')[:7]} was made by recorder version {record.get('recorder') or 'none named'}, "
            f"this gate_reach.py's recorder is version {RECORDER}: the cut reads it as it stands"
        )
    if unknown:
        notes.append(f"quick: the import map decides for {', '.join(unknown)} (a change the record cannot place)")
    return out, notes + reasons + adopted


# ---------------------------------------------------------------------------- the measure
def _replayed(repo: Path, last: int):
    """The last commits that changed code in ``jjcad``: each sha, its changed code files, and its version's reader."""
    shas = subprocess.run(["git", "log", f"-{last}", "--no-merges", "--format=%h", "--", "jjcad"], cwd=repo, capture_output=True, text=True).stdout.split()
    for sha in shas:
        changed = [
            p
            for p in subprocess.run(["git", "diff-tree", "--no-commit-id", "--name-only", "-r", sha], cwd=repo, capture_output=True, text=True).stdout.split()
            if p.startswith("jjcad/") and p.endswith(".py")
        ]
        if changed:

            def read_new(rel: str, sha: str = sha) -> str | None:
                return read_at(repo, sha, rel)

            yield sha, changed, read_new


def replay(repo: Path, last: int, record_path: Path | None = None) -> list[str]:
    """The last commits that changed code in ``jjcad``, each as a quick gate would have read it: the import map's files and
    minutes against the cut's, by the record's own timings (today's import graph, so an estimate; N2's before and after)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from gate_map import ImportMap, reachable

    record = load(repo, record_path)
    if record is None:
        raise SystemExit("no reach record: run gate.py full first")
    imports = ImportMap(repo)
    seconds = record["seconds"]
    lines = ["| Commit | Changed in jjcad | Import map | The cut |", "|---|---|---|---|"]
    before = after = 0.0
    for sha, changed, read_new in _replayed(repo, last):
        kept, _notes = narrowed(repo, f"{sha}^", changed, lambda r, c: reachable(r, c, imports), record, read_new, Sources(repo, sha))
        wide = reachable(repo, changed, imports) or []
        a, b = sum(seconds.get(t, 0.0) for t in wide) / 60, sum(seconds.get(t, 0.0) for t in kept or []) / 60
        before, after = before + a, after + b
        lines.append(f"| {sha} | {len(changed)} | {len(wide)} files, {a:.1f} min | {len(kept or [])} files, {b:.1f} min |")
    count = max(1, len(lines) - 2)
    lines.append(f"mean of {count}: {before / count:.1f} min by the import map, {after / count:.1f} min by the cut")
    return lines


def compare(repo: Path, old_module: Path, last: int, record_path: Path | None = None) -> tuple[list[str], int]:
    """Item M-R23's replay proof: each of the last commits cut by an older ``gate_reach.py`` (``old_module``) and by this
    one on the same record. Every test file the older cut keeps is kept, or the record proves it never ran the changed
    code: it ran none of the functions reading the changed names and its text names none of them. The lines, and the
    count of files dropped without that proof (0 to pass)."""
    import importlib.util

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from gate_map import ImportMap, reachable

    spec = importlib.util.spec_from_file_location("gate_reach_older", old_module)
    assert spec is not None and spec.loader is not None
    older = importlib.util.module_from_spec(spec)
    sys.modules["gate_reach_older"] = older
    spec.loader.exec_module(older)
    record = load(repo, record_path)
    if record is None:
        raise SystemExit("no reach record: run gate.py full first")
    imports = ImportMap(repo)
    seconds = record["seconds"]
    lines = ["| Commit | Import map | The older cut | This cut | Dropped | Added |", "|---|---|---|---|---|---|"]
    unproved = 0
    proofs: list[str] = []
    for sha, changed, read_new in _replayed(repo, last):
        select = lambda r, c: reachable(r, c, imports)  # noqa: E731
        explain: dict = {}
        old_kept = set(older.narrowed(repo, f"{sha}^", changed, select, record, read_new)[0] or [])
        new_kept = set(narrowed(repo, f"{sha}^", changed, select, record, read_new, Sources(repo, sha), explain)[0] or [])
        wide = reachable(repo, changed, imports) or []
        dropped, added = sorted(old_kept - new_kept), sorted(new_kept - old_kept)
        for test in dropped:
            readers = {r for info in explain.values() for r in info["readers"]}
            names = {n for info in explain.values() for n in info["names"]}
            ran = sorted(r for r in readers if test in record["functions"].get(r, ()))
            text = (repo / test).read_text(encoding="utf-8", errors="replace") if (repo / test).is_file() else ""
            named = sorted(n for n in names if names and _word([n]).search(text))
            proved = bool(names) and not ran and not named
            unproved += 0 if proved else 1
            proofs.append(
                f"- {sha} drops {test}: "
                + (f"it ran none of {len(readers)} reader(s) of {', '.join(sorted(names))} ({', '.join(sorted(readers)) or 'none'}) and names none of them"
                   if proved else f"NOT PROVED (ran {ran}, names {named})")
            )
        minutes = lambda files: sum(seconds.get(t, 0.0) for t in files) / 60  # noqa: E731
        lines.append(
            f"| {sha} | {len(wide)} files, {minutes(wide):.1f} min | {len(old_kept)} files, {minutes(old_kept):.1f} min | "
            f"{len(new_kept)} files, {minutes(new_kept):.1f} min | {len(dropped)} | {len(added)} |"
        )
    return [*lines, *proofs, f"{unproved} test file(s) dropped without the record's proof"], unproved


def main(argv: list[str]) -> int:
    repo = Path(__file__).resolve().parents[1]
    record = None
    if "--record" in argv:
        at = argv.index("--record")
        record, argv = Path(argv[at + 1]), argv[:at] + argv[at + 2 :]
    if argv and argv[0] == "compare":
        lines, unproved = compare(repo, Path(argv[1]), int(argv[2]) if len(argv) > 2 else 30, record)
        print("\n".join(lines))
        return 1 if unproved else 0
    if argv and argv[0] == "holds" and len(argv) == 3:
        lines, short = holds(Path(argv[1]), Path(argv[2]))
        print("\n".join(lines))
        return 1 if short else 0
    print("\n".join(replay(repo, int(argv[0]) if argv else 30, record)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
