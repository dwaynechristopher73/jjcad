"""Phase 2.5 item E16: the licensing rule's test (decision 196, CLAUDE.md's licensing firewall; decision 304).

- No GPL or AGPL distribution is imported into the JJ CAD process, seen two ways (item-check's round, S348): every
  module of ``jjcad`` imported in a process of its own, the modules it then holds; and every ``import`` written in
  ``jjcad``'s source at any depth, a function's body included (``ezdxf`` and ``pyclipr`` are imported only there),
  each named distribution with everything it requires. Each module maps to its distribution through
  ``importlib.metadata`` (or ``OWNERS`` where the metadata does not name it), and each distribution's licence is read
  from its own metadata, whole: its expression, its field and its classifiers. The GPL or the AGPL named fails it,
  the LGPL does not. The check fails closed: a module no distribution owns, or a distribution that states no licence,
  fails unless named here with its owner or with the licence read by hand (``READ_BY_HAND``). PySide6's wheels name
  the GPL beside the LGPL and are taken by their LGPL-3.0 arm (``ALLOWED``), and that holds only for the Qt modules
  Qt offers under the LGPL: every ``PySide6`` module loaded or named must be one of ``QT_LGPL``.
- Every installed distribution is pinned exactly in ``pyproject.toml`` or listed in ``docs/kb/licences.md``, every
  pin is listed there with its licence, and an installed distribution's version is its pin's and its row's.
- ``jjcad`` imports no ``pyautogui``: pyautogui's GPL helpers MouseInfo and PyMsgBox are test tooling, run in the
  hands-on driver's process and never in JJ CAD's (decision 304), neither loaded nor named in its source.

Not seen: a module named only at run time by a string (``importlib.import_module`` of a computed name).
"""

from __future__ import annotations

import ast
import functools
import json
import os
import re
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Distributions whose licence names the GPL beside the LGPL, taken by their LGPL arm (decision 196): PySide6's wheels,
# kept dynamically linked, for the Qt modules in ``QT_LGPL`` alone.
ALLOWED = {
    "pyside6": "LGPL-3.0-only, kept dynamically linked",
    "pyside6-essentials": "PySide6's own wheel, by its LGPL-3.0 arm",
    "pyside6-addons": "PySide6's own wheel, by its LGPL-3.0 arm, for the modules in QT_LGPL alone",
    "pyside6-pdf": "PySide6's own wheel, by its LGPL-3.0 arm",
    "pyside6-webengine": "PySide6's own wheel, by its LGPL-3.0 arm",
    "shiboken6": "PySide6's binding runtime, by its LGPL-3.0 arm",
}
# The Qt modules JJ CAD uses, each one Qt offers under the LGPL-3.0 (S348 (4), Qt's own pages); any other module of
# PySide6, loaded or named, fails until it is read and named here (some, Qt Charts among them, are GPL-3.0 only).
QT_LGPL = {"QtCore", "QtGui", "QtWidgets", "QtOpenGL", "QtOpenGLWidgets", "QtSvg", "support"}
# A distribution whose licence names the GPL as one arm of its own terms, taken by the other (named, read by hand).
ARMS = {
    "matplotlib": "its field names the FreeType code it bundles under FTL OR GPL-2.0-or-later: taken under the FTL",
}
# A distribution whose metadata states no licence, with the licence read by hand (its row in docs/kb/licences.md).
READ_BY_HAND = {"cadquery-ocp": "Apache-2.0, from its source at the OCP tag (PyPI states none at 7.8.1.1.post1)"}
# Top-level modules the distributions' metadata does not name, with their owner.
OWNERS = {
    "win32con": "pywin32",
    "pywin32_bootstrap": "pywin32",
    "pywin32_system32": "pywin32",
    "_win32sysloader": "pywin32",
    "shibokensupport": "shiboken6",
    "signature_bootstrap": "shiboken6",
    "__feature__": "PySide6",
    "_cffi_backend": "cffi",
    "_openssl": "cryptography",
}
# The process's own script, and Python's start-up hooks, which a run's own tooling puts on the path (the gate's reach
# recorder writes a ``sitecustomize``, tools/gate_reach.py): never a distribution's, never imported by jjcad.
NOT_A_PACKAGE = {"__main__", "__mp_main__", "sitecustomize", "usercustomize"}
# The GPL or the AGPL named, never the LGPL ("LGPL-2.1", "GNU Lesser General Public License" pass).
GPL = re.compile(r"\bA?GPL|(?<!Lesser )(?<!Library )General Public Licen[cs]e|Affero", re.IGNORECASE)
HANDS_ON_ONLY = {"pyautogui", "mouseinfo", "pymsgbox"}  # the hands-on driver's process alone (decision 304)
# The hosted runner's Python holds its own tools beside pip, installed before the project and never part of JJ CAD's
# install (run 1365): pipx and what it brings. Their versions move with the runner's image.
RUNNER_TOOLS = {"pipx", "argcomplete", "filelock", "userpath"}

CHILD = r"""
import importlib, json, pkgutil, sys
import jjcad
failed = []
for info in pkgutil.walk_packages(jjcad.__path__, "jjcad."):
    if info.name.rsplit(".", 1)[-1] == "__main__":
        continue  # running it starts the app
    try:
        importlib.import_module(info.name)
    except Exception as exc:
        failed.append(f"{info.name}: {type(exc).__name__}: {exc}")
for name in sys.argv[1:]:
    importlib.import_module(name)
print(json.dumps({"modules": sorted(sys.modules), "failed": failed}))
"""


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def jjcad_process(path: str | None = None, also: tuple[str, ...] = ()) -> dict:
    """What a process that imports every module of ``jjcad`` (and ``also``) holds: its modules, and the modules that
    did not import."""
    env = dict(os.environ)
    if path is not None:
        env["PYTHONPATH"] = path + os.pathsep + env.get("PYTHONPATH", "")
    run = subprocess.run([sys.executable, "-c", CHILD, *also], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
    assert run.returncode == 0, f"the import of jjcad's modules failed: {run.stderr[-2000:]}"
    return json.loads(run.stdout.strip().splitlines()[-1])


@functools.cache
def jjcad_alone() -> dict:
    return jjcad_process()


def loaded(process: dict) -> tuple[set[str], set[str]]:
    """The top-level modules a process holds, and the modules of PySide6 among them."""
    modules = process["modules"]
    return {m.split(".", 1)[0] for m in modules}, {m.split(".")[1] for m in modules if m.startswith("PySide6.")}


def named(source: Path) -> tuple[set[str], set[str]]:
    """Every top-level module an ``import`` in the source under ``source`` names, at any depth (a function's body
    included), and the modules of PySide6 among them."""
    tops: set[str] = set()
    qt: set[str] = set()
    for path in sorted(source.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
                if node.module == "PySide6":
                    qt.update(alias.name for alias in node.names)
            else:
                continue
            for name in names:
                tops.add(name.split(".", 1)[0])
                if name.startswith("PySide6."):
                    qt.add(name.split(".")[1])
    return tops, qt


def licence(dist: metadata.Distribution) -> str:
    """A distribution's licence as its own metadata states it, whole: expression, field and classifiers together."""
    md = dist.metadata
    classifiers = [c for c in (md.get_all("Classifier") or []) if c.startswith("License ::")]
    return " | ".join(x for x in (md.get("License-Expression") or "", md.get("License") or "", *classifiers) if x)


def required(names: set[str]) -> set[str]:
    """``names`` and every installed distribution they require, through and through (no extra's requirement)."""
    seen: set[str] = set()
    todo = sorted(names)
    while todo:
        name = todo.pop()
        if norm(name) in {norm(s) for s in seen}:
            continue
        seen.add(name)
        for req in metadata.distribution(name).requires or []:
            if "extra ==" in req:
                continue
            want = re.match(r"[A-Za-z0-9_.\-]+", req).group(0)
            try:
                todo.append(metadata.distribution(want).metadata["Name"])
            except metadata.PackageNotFoundError:
                continue  # a requirement for another platform, not installed here
    return seen


def judged(tops: set[str], qt: set[str], closure: bool = False) -> list[str]:
    """What fails the licensing rule among the top-level modules ``tops`` and PySide6's modules ``qt``: a module no
    distribution owns, a distribution stating the GPL or the AGPL (but ``ALLOWED`` and ``ARMS``) or no licence (but
    ``READ_BY_HAND``), a Qt module not in ``QT_LGPL``; with ``closure``, each distribution's requirements too."""
    owners = metadata.packages_distributions()
    found, dists = [], set()
    for top in sorted(tops):
        if top in sys.stdlib_module_names or top == "jjcad" or top in NOT_A_PACKAGE or top.startswith("__editable__"):
            continue
        names = owners.get(top) or ([OWNERS[top]] if top in OWNERS else [])
        if not names:
            found.append(f"{top}: no distribution owns it")
        dists.update(names)
    for name in sorted(required(dists) if closure else dists, key=norm):
        key = norm(name)
        if key in ALLOWED or key == "jjcad":
            continue
        terms = licence(metadata.distribution(name))
        if not terms and key not in READ_BY_HAND:
            found.append(f"{name}: no licence stated")
        elif GPL.search(terms) and key not in ARMS:
            found.append(f"{name}: {terms[:120]}")
    found.extend(f"PySide6.{module}: not one of the Qt modules named as LGPL (QT_LGPL)" for module in sorted(qt - QT_LGPL))
    return found


def test_no_gpl_or_agpl_distribution_is_imported_into_the_jjcad_process():
    """Decision 196: the core and the public API are own code plus permissive or LGPL libraries; a GPL or AGPL tool runs
    only as a process of its own. Every module of ``jjcad`` imported, none of the distributions it loads fails the rule."""
    process = jjcad_alone()
    assert process["failed"] == [], "every module of jjcad imports"
    assert len([m for m in process["modules"] if m.startswith("jjcad.")]) > 100, "the walk reached jjcad's modules"
    assert judged(*loaded(process)) == []


def test_no_import_written_in_jjcad_brings_a_gpl_or_agpl_distribution_at_any_depth():
    """Mr. Hamilton's FAIL (item-check, run wf_718f5e59-5dd): a module imported inside a function loads only when the
    function runs (``ezdxf`` at a DXF's read, ``pyclipr`` at an offset), which the process above never does. Every
    ``import`` in ``jjcad``'s source, at any depth, names a distribution that passes, with everything it requires."""
    tops, qt = named(ROOT / "jjcad")
    assert {"ezdxf", "pyclipr", "OCP", "PySide6"} <= tops, "the walk reached the imports inside functions"
    assert judged(tops, qt, closure=True) == []


def stand_ins(folder: Path) -> None:
    """Distributions to check the check on: stating the GPL, the AGPL, the LGPL, nothing; and a module none owns."""
    for name, terms in (("gplstub", "GPL-3.0-or-later"), ("agplstub", "AGPL-3.0-only"), ("lgplstub", "LGPL-2.1-or-later"), ("barestub", "")):
        (folder / f"{name}.py").write_text("", encoding="utf-8")
        info = folder / f"{name}-1.0.dist-info"
        info.mkdir()
        stated = f"License-Expression: {terms}\n" if terms else ""
        (info / "METADATA").write_text(f"Metadata-Version: 2.4\nName: {name}\nVersion: 1.0\n{stated}", encoding="utf-8")
        (info / "top_level.txt").write_text(f"{name}\n", encoding="utf-8")
        (info / "RECORD").write_text(f"{name}.py,,\n", encoding="utf-8")
    (folder / "ownerless.py").write_text("", encoding="utf-8")


def test_the_check_names_what_fails_the_rule_on_the_path_and_passes_the_lgpl(tmp_path):
    """The check itself, on stand-ins put on the path and imported beside jjcad's modules: a distribution stating the
    GPL, one stating the AGPL, one stating no licence and a module no distribution owns are named; one stating the
    LGPL is not; and a Qt module outside ``QT_LGPL`` is named."""
    stand_ins(tmp_path)
    sys.path.insert(0, str(tmp_path))
    try:  # on this process's path too, so its metadata is read as the real distributions' is
        tops, qt = loaded(jjcad_process(str(tmp_path), ("gplstub", "agplstub", "lgplstub", "barestub", "ownerless")))
        found = judged(tops, qt | {"QtCharts"})
    finally:
        sys.path.remove(str(tmp_path))
    assert found == [
        "ownerless: no distribution owns it",
        "agplstub: AGPL-3.0-only",
        "barestub: no licence stated",
        "gplstub: GPL-3.0-or-later",
        "PySide6.QtCharts: not one of the Qt modules named as LGPL (QT_LGPL)",
    ]
    assert not GPL.search("GNU Lesser General Public Licence v2 or later (LGPLv2+)") and GPL.search("GNU General Public Licence v3")


def pins() -> dict[str, str]:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    return {norm(m.group(1)): m.group(2) for m in re.finditer(r'"([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?==([^";\s]+)"', text)}


def rows() -> dict[str, str]:
    """The licences page's rows (a name and its version) in its two parts that list distributions: the pins, and
    those installed that no pin requires."""
    found: dict[str, str] = {}
    part = ""
    for line in (ROOT / "docs" / "kb" / "licences.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            part = line
        m = re.match(r"\|\s*([A-Za-z0-9_.\-]+)\s*\|\s*([^|]+?)\s*\|", line)
        if m and m.group(1) != "Package" and part.startswith(("## The pins", "## Installed, required by no pin")):
            found[norm(m.group(1))] = m.group(2)
    return found


def test_every_installed_distribution_is_pinned_exactly_or_listed_and_every_pin_is_listed_with_its_licence():
    """Every distribution installed beside JJ CAD is pinned exactly or listed with its licence in
    ``docs/kb/licences.md`` (those no pin requires are listed, not pinned: a pin would add them to every install), every
    pin has its row there, and a pinned distribution's version installed is its pin's and its row's. A distribution only
    listed is no part of JJ CAD's install, so its version is whichever its environment holds (run 1367: the hosted
    runner's pipx brings platformdirs 4.14.9 where the local venv's row reads 4.14.0); its row's is the local one's."""
    installed = {norm(d.metadata["Name"]): d.version for d in metadata.distributions()}
    installed.pop("jjcad", None)
    for tool in RUNNER_TOOLS:
        installed.pop(tool, None)
    pinned, listed = pins(), rows()
    assert sorted(set(installed) - set(pinned) - set(listed)) == [], "installed, neither pinned nor listed"
    assert sorted(set(pinned) - set(listed)) == [], "pinned, with no row in docs/kb/licences.md"
    moved = [
        f"{name}: installed {version}, pinned {pinned.get(name)}, row {listed.get(name)}"
        for name, version in sorted(installed.items())
        if name in pinned and (pinned[name] != version or listed.get(name, version) != version)
    ]
    assert moved == [], "an installed version is not its pin's and its row's"


def test_jjcad_imports_no_pyautogui_nor_its_gpl_helpers():
    """Decision 304: MouseInfo and PyMsgBox (GPLv3+, pyautogui's) are test tooling, run in the hands-on driver's process
    (``tools/handson``) and never in JJ CAD's: a process holding every module of ``jjcad`` holds none of the three, and
    no ``import`` in ``jjcad``'s source names one, at any depth (so it holds where they are not installed)."""
    loaded_tops = {top.lower() for top in loaded(jjcad_alone())[0]}
    named_tops = {top.lower() for top in named(ROOT / "jjcad")[0]}
    assert sorted(loaded_tops & HANDS_ON_ONLY) == [] and sorted(named_tops & HANDS_ON_ONLY) == []
