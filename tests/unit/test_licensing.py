"""Phase 2.5 item E16: the licensing rule's test (decision 196, CLAUDE.md's licensing firewall; decision 304).

- No GPL or AGPL distribution is imported into the JJ CAD process: every module of ``jjcad`` is imported in a
  process of its own, the modules it then holds are mapped to their distributions (``importlib.metadata``), and
  each distribution's licence is read from its own metadata (its licence expression, its licence field and its
  classifiers). LGPL is allowed; PySide6's wheels name the GPL beside the LGPL and are taken by their LGPL-3.0 arm,
  kept dynamically linked (``ALLOWED``).
- Every installed distribution is pinned exactly in ``pyproject.toml`` or listed in ``docs/kb/licences.md``, and
  every pin is listed there with its licence.
- ``jjcad`` imports no ``pyautogui``: pyautogui's GPL helpers MouseInfo and PyMsgBox are test tooling, run in the
  hands-on driver's process and never in JJ CAD's (decision 304).
"""

from __future__ import annotations

import functools
import json
import os
import re
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Distributions whose licence names the GPL beside the LGPL, taken by their LGPL arm (decision 196): PySide6's wheels.
ALLOWED = {
    "pyside6": "LGPL-3.0-only, kept dynamically linked",
    "pyside6-essentials": "PySide6's own wheel, by its LGPL-3.0 arm",
    "pyside6-addons": "PySide6's own wheel, by its LGPL-3.0 arm",
    "pyside6-pdf": "PySide6's own wheel, by its LGPL-3.0 arm",
    "pyside6-webengine": "PySide6's own wheel, by its LGPL-3.0 arm",
    "shiboken6": "PySide6's binding runtime, by its LGPL-3.0 arm",
}
# The GPL or the AGPL named, never the LGPL ("LGPL-2.1", "GNU Lesser General Public License" pass).
GPL = re.compile(r"\bA?GPL|(?<!Lesser )(?<!Library )General Public License|Affero", re.IGNORECASE)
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


def licence(dist: metadata.Distribution) -> str:
    """A distribution's licence as its own metadata states it: expression, field and classifiers together."""
    md = dist.metadata
    classifiers = [c for c in (md.get_all("Classifier") or []) if c.startswith("License ::")]
    return " | ".join(x for x in (md.get("License-Expression") or "", (md.get("License") or "")[:2000], *classifiers) if x)


def gpl_loaded(process: dict) -> list[str]:
    """Each GPL or AGPL distribution whose modules ``process`` holds, with its licence, but those in ``ALLOWED``."""
    owners = metadata.packages_distributions()
    tops = {module.split(".", 1)[0] for module in process["modules"]}
    found = []
    for name in sorted({dist for top in tops for dist in owners.get(top, [])}):
        if norm(name) in ALLOWED or norm(name) == "jjcad":
            continue
        terms = licence(metadata.distribution(name))
        if GPL.search(terms):
            found.append(f"{name}: {terms[:120]}")
    return found


def test_no_gpl_or_agpl_distribution_is_imported_into_the_jjcad_process():
    """Decision 196: the core and the public API are own code plus permissive or LGPL libraries; a GPL or AGPL tool runs
    only as a process of its own. Every module of ``jjcad`` imported, none of the distributions it loads is GPL or
    AGPL (PySide6's wheels by their LGPL arm)."""
    process = jjcad_alone()
    assert process["failed"] == [], "every module of jjcad imports"
    assert len([m for m in process["modules"] if m.startswith("jjcad.")]) > 100, "the walk reached jjcad's modules"
    assert gpl_loaded(process) == []


def test_the_check_finds_a_gpl_distribution_on_the_path_that_the_process_imports(tmp_path):
    """The check itself, on a stand-in: a distribution stating the GPL put on the path and imported beside jjcad's
    modules is named, and so is one stating the AGPL; one stating the LGPL is not."""
    for name, terms in (("gplstub", "GPL-3.0-or-later"), ("agplstub", "AGPL-3.0-only"), ("lgplstub", "LGPL-2.1-or-later")):
        (tmp_path / f"{name}.py").write_text("", encoding="utf-8")
        info = tmp_path / f"{name}-1.0.dist-info"
        info.mkdir()
        (info / "METADATA").write_text(f"Metadata-Version: 2.4\nName: {name}\nVersion: 1.0\nLicense-Expression: {terms}\n", encoding="utf-8")
        (info / "top_level.txt").write_text(f"{name}\n", encoding="utf-8")
        (info / "RECORD").write_text(f"{name}.py,,\n", encoding="utf-8")
    sys.path.insert(0, str(tmp_path))
    try:  # on this process's path too, so its metadata is read as the real distributions' is
        found = gpl_loaded(jjcad_process(str(tmp_path), ("gplstub", "agplstub", "lgplstub")))
    finally:
        sys.path.remove(str(tmp_path))
    assert found == ["agplstub: AGPL-3.0-only", "gplstub: GPL-3.0-or-later"]


def pins() -> dict[str, str]:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    return {norm(m.group(1)): m.group(2) for m in re.finditer(r'"([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?==([^";\s]+)"', text)}


def listed() -> set[str]:
    rows = set()
    for line in (ROOT / "docs" / "kb" / "licences.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*([A-Za-z0-9_.\-]+)\s*\|", line)
        if m and m.group(1) != "Package":
            rows.add(norm(m.group(1)))
    return rows


def test_every_installed_distribution_is_pinned_exactly_or_listed_and_every_pin_is_listed_with_its_licence():
    """Every distribution installed beside JJ CAD is pinned exactly or listed with its licence in
    ``docs/kb/licences.md`` (those no pin requires are listed, not pinned: a pin would add them to every install), and
    every pin has its row there."""
    installed = {norm(d.metadata["Name"]) for d in metadata.distributions()} - {"jjcad"} - RUNNER_TOOLS
    pinned, rows = pins(), listed()
    assert sorted(installed - set(pinned) - rows) == [], "installed, neither pinned nor listed"
    assert sorted(set(pinned) - rows) == [], "pinned, with no row in docs/kb/licences.md"


def test_jjcad_imports_no_pyautogui_nor_its_gpl_helpers():
    """Decision 304: MouseInfo and PyMsgBox (GPLv3+, pyautogui's) are test tooling, run in the hands-on driver's process
    (``tools/handson``) and never in JJ CAD's: a process holding every module of ``jjcad`` holds none of the three."""
    tops = {module.split(".", 1)[0].lower() for module in jjcad_alone()["modules"]}
    assert sorted(tops & HANDS_ON_ONLY) == []
