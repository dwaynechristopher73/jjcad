"""The gate's own modules judged at the base (item M-R20, decision 554 (a); item M-R15's "a change never judges itself").

``python tools/base_judge.py gate LEVEL ITEM`` runs ``gate.py`` from the base copy (``.gate/judge/<base>-<time>/tools``)
with this working tree as its repository, so ``gate.py`` and what it imports from its own folder (``gate_map.py``,
``gate_reach.py``'s selection, ``gate_counts.py``'s comparison, ``idle_input.py``'s start wait, this module) are the
base's. The processes the gate starts loaded the rest by name from the working tree: the pytest plugins
(``-p tools.gate_reach``, ``tools.gate_durations``, ``tools.idle_input``, ``trace_diag``), the count check's collection
(``-p tools.gate_counts``), the memory ceiling (``tests/conftest.py``'s ``from tools import memory_ceiling``) and the
static checks (``tools/static_checks.py`` by its path). In a gate run from a base copy, each process the gate starts
for its judging gets a start-up hook: a ``sitecustomize`` module in a folder of the copy's own, first on that process's
``PYTHONPATH``, with this run's settings in ``JJCAD_GATE_JUDGED``. Before anything else runs in that process, the hook

- takes ``JJCAD_GATE_JUDGED`` out of the process's environment, so a process it starts in turn (a test's own pytest run,
  a tool a test runs, the memory ceiling's watcher) loads the working tree's versions: the item's code;
- loads the base copy's version of each module (``MODULES`` and every ``tools/gate*.py`` the copy holds but ``gate.py``) under the name
  the gate, pytest and the conftest import it by (``tools.gate_reach``, ..., ``trace_diag``), its paths into the copy
  read as the same paths in the working tree (``rebase``: ``idle_input``'s ``.gate/dwayne-here``, the ceiling's state
  folder, the static checks' repository and baseline), and marked so pytest does not try to rewrite its asserts;
- writes a marker (``read_marker``): each module it loaded with the git blob id of the file it loaded, or the error that
  stopped it. The gate fails a level whose judged process wrote no marker or an error, and its record keeps what was
  loaded (``judged.loaded``), which ``base_judge.py`` stamps and ``items.py pass`` judges a changed module by.

The item's own tests of these modules load them from their files under names of their own (KB B14, as every test of a
tool does), so in the same pytest run they run the item's code; a test that imported one by the package name would get
the base's, which ``tests/unit/test_gate_judged.py`` refuses. The repository's own gate (``python tools/gate.py``) runs
none of this.

A pytest run across pytest-xdist's workers (item M-R25, S271 row 3) has judged workers too: each is a process of its own, which
runs the tests and so their plugins and the memory ceiling, and the hook took its settings out of the environment a worker
inherits. The gate names this module as a plugin of such a run (``HOOK_NAME``, the name the hook loads it under); as the run's
main process starts each worker, it puts the settings back for that one process, with a marker of the worker's own
(``worker_marker``), and takes them out again once the last has started. The gate reads every worker's marker beside the
run's (``tools/gate.py``'s ``judged_failure``) and fails the level where one is missing, holds an error or names other
versions than the run's own. (PYTEST_DONT_REWRITE: the hook imports this module before pytest could.)
"""

from __future__ import annotations

import hashlib
import inspect
import json
import os
import sys
from pathlib import Path

ENV_VAR = "JJCAD_GATE_JUDGED"
HOOK_NAME = "jjcad_gate_judged"  # the name SITE loads this module under, and the gate's -p name for a run across workers
BOOT_FOLDER = "judged-boot"  # in the base copy's own folder, removed with it
MARKERS = "judged-markers"
# The modules a judged process loads from the base copy besides every tools/gate_*.py, by the name each is imported by.
MODULES = {
    "tools.idle_input": "tools/idle_input.py",
    "tools.memory_ceiling": "tools/memory_ceiling.py",
    "tools.static_checks": "tools/static_checks.py",
    "trace_diag": "tools/spikes/canvas_grab/trace_diag.py",
}
SELF = "tools/gate_judged.py"
# pytest's assertion rewriter warns of a -p plugin already imported unless its docstring holds this word; the base's
# module was imported by the hook, before pytest could rewrite it (its asserts run as plain asserts, as a plugin's do).
NO_REWRITE = "PYTEST_DONT_REWRITE"

SITE = '''"""Written by tools/gate_judged.py for a gate run at an item's base (item M-R20): in a process the judged gate
started, the base copy's gate modules are loaded before anything else; in any other process it does nothing."""
import os

_settings = os.environ.pop("JJCAD_GATE_JUDGED", None)
if _settings:
    try:
        import importlib.util as _util
        import json as _json
        import sys as _sys

        _spec = _util.spec_from_file_location("jjcad_gate_judged", _json.loads(_settings)["boot"])
        _module = _util.module_from_spec(_spec)
        _sys.modules[_spec.name] = _module
        _spec.loader.exec_module(_module)
        _module.boot(_json.loads(_settings))
    except BaseException as _error:  # noqa: BLE001 - written to the marker: the gate fails the level with it
        try:
            import json as _json

            with open(_json.loads(_settings)["marker"], "w", encoding="utf-8") as _file:
                _file.write(_json.dumps({"pid": os.getpid(), "error": repr(_error)}))
        except Exception:  # noqa: BLE001 - no marker: the gate fails the level all the same
            pass
'''


def blob_id(data: bytes) -> str:
    """git's blob id of a file's content (CRLF read as LF, as the repository stores a text file)."""
    data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def modules(root: Path) -> dict[str, str]:
    """Each module a judged process loads from the base copy at ``root``: its import name and its path under ``root``;
    every ``tools/gate*.py`` but ``gate.py`` (the gate's own process) and this one (a later gate module is the base's too,
    as ``tools/base_judge.py``'s pattern names them), and ``MODULES`` where the copy holds them."""
    own = {SELF, "tools/gate.py"}
    found = {f"tools.{p.stem}": f"tools/{p.name}" for p in sorted((root / "tools").glob("gate*.py")) if f"tools/{p.name}" not in own}
    found.update({name: rel for name, rel in MODULES.items() if (root / rel).is_file()})
    return found


def env_for(root: Path, repo: Path, env: dict, marker: Path) -> dict:
    """``env`` for a process a gate run from the base copy at ``root`` starts: the hook's folder first on its
    ``PYTHONPATH`` and the run's settings in ``JJCAD_GATE_JUDGED``; the hook's file written if it is not there."""
    folder = root / BOOT_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    site = folder / "sitecustomize.py"
    if not site.is_file() or site.read_text(encoding="utf-8") != SITE:
        site.write_text(SITE, encoding="utf-8")
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.unlink(missing_ok=True)
    out = dict(env)
    out["PYTHONPATH"] = os.pathsep.join([str(folder), *filter(None, [env.get("PYTHONPATH")])])
    out[ENV_VAR] = json.dumps({"boot": str(root / SELF), "root": str(root), "repo": str(repo), "marker": str(marker)})
    return out


def marker_path(root: Path) -> Path:
    """A marker file of its own for each judged process (two processes of one run never share one)."""
    from datetime import datetime

    return root / MARKERS / f"{os.getpid()}-{datetime.now():%Y%m%d-%H%M%S-%f}.json"


def rebase(module, root: Path, repo: Path) -> None:
    """The module's paths into the base copy at ``root`` read as the same paths in the working tree ``repo``: its own
    names and its functions' default arguments (a default is bound when its function is made, before this runs). Its
    ``__file__`` stays the copy's, so a process it starts by its own file (the memory ceiling's watcher) is the base's."""

    def moved(value):
        if isinstance(value, Path) and value.is_absolute() and value.is_relative_to(root):
            return repo / value.relative_to(root)
        return value

    for name, value in list(vars(module).items()):
        if isinstance(value, Path):
            setattr(module, name, moved(value))
        elif inspect.isfunction(value) and value.__module__ == module.__name__:
            if value.__defaults__:
                value.__defaults__ = tuple(moved(v) for v in value.__defaults__)
            if value.__kwdefaults__:
                value.__kwdefaults__ = {k: moved(v) for k, v in value.__kwdefaults__.items()}


def load(name: str, path: Path, root: Path, repo: Path):
    """The base copy's module at ``path``, loaded under ``name`` (entered in ``sys.modules`` first, KB B14) and rebased."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"no module at {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    rebase(module, root, repo)
    module.__doc__ = (module.__doc__ or "") + f"\n\n{NO_REWRITE}: loaded from the base copy by tools/gate_judged.py (item M-R20)."
    return module


_SETTINGS: dict = {}  # this judged process's own, kept for the workers it starts (item M-R25)
_TO_START: list[str] = []  # the workers not started yet, in the order pytest-xdist starts them


def worker_marker(marker: Path, worker: str) -> Path:
    """The marker of one pytest-xdist worker (``gw0``) of the run whose marker is ``marker``."""
    return marker.with_name(f"{marker.stem}-{worker}{marker.suffix}")


def _settings_for_next() -> None:
    """``ENV_VAR`` set for the next worker to start, with its own marker; taken out when none is left."""
    if _SETTINGS and _TO_START:
        os.environ[ENV_VAR] = json.dumps({**_SETTINGS, "marker": str(worker_marker(Path(_SETTINGS["marker"]), _TO_START[0]))})
    else:
        os.environ.pop(ENV_VAR, None)


def pytest_xdist_setupnodes(config, specs) -> None:
    """pytest-xdist is about to start its workers, one after the other, each inheriting this process's environment."""
    _TO_START[:] = [spec.id for spec in specs]
    _settings_for_next()


def pytest_xdist_newgateway(gateway) -> None:
    """A worker has started (its start-up hook took its settings); one started later, in a crashed one's place, gets none:
    that run has failed already."""
    if gateway.id in _TO_START:
        _TO_START.remove(gateway.id)
    _settings_for_next()


def boot(settings: dict) -> dict[str, str]:
    """The hook's work in a judged process (``SITE`` calls it): every module ``modules`` names loaded from the base copy,
    the marker written. Returns what it loaded, by path, with each file's blob id."""
    _SETTINGS.update(settings)
    root, repo, marker = Path(settings["root"]).resolve(), Path(settings["repo"]).resolve(), Path(settings["marker"])
    loaded: dict[str, str] = {}
    for name, rel in modules(root).items():
        path = root / rel
        load(name, path, root, repo)
        loaded[rel] = blob_id(path.read_bytes())
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps({"pid": os.getpid(), "loaded": loaded}), encoding="utf-8")
    return loaded


def read_marker(marker: Path) -> tuple[dict[str, str], str]:
    """What a judged process loaded (by path, each file's blob id) and "" ; or nothing and why the level fails: no marker
    (the hook did not run in it), or the error that stopped the hook."""
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}, "it wrote no marker: its start-up hook did not run"
    except (OSError, ValueError) as exc:
        return {}, f"its marker cannot be read ({exc})"
    if data.get("error") or not isinstance(data.get("loaded"), dict):
        return {}, f"its start-up hook failed: {data.get('error') or 'no list of what it loaded'}"
    return dict(data["loaded"]), ""
