"""The kernel boundary (Phase 2.5 item E18, decision 234): OCP is imported only under ``jjcad/kernel``.

Two guards. import-linter's ``forbidden`` contract (``pyproject.toml``) fails on a new file outside the kernel that
imports OCP; it cannot count statements, so this file walks the tree with ``ast`` and holds each listed file's count.
The list is the 18 files that imported OCP outside the kernel on ``main @ b1910ec`` (135 import statements); it may
only shrink, and Phase 4's first item clears it (decision 190). Two more claims of the boundary are held here: a
design's recipe (``history.json``) is the truth, its ``bodies/`` members a cache; and the saved history holds no kernel
index or hash.
"""

from __future__ import annotations

import ast
import json
import re
import tomllib
import zipfile
from pathlib import Path

import pytest

from jjcad.core import fileformat, state
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.sample import sample_document
from jjcad.core.session import Session
from jjcad.kernel import topo

REPO = Path(__file__).resolve().parents[2]
PACKAGE = REPO / "jjcad"
KERNEL = "jjcad/kernel/"
MOST_FILES, MOST_STATEMENTS = 18, 135  # the list on main @ b1910ec: neither figure may rise

# The exception list: each file outside jjcad/kernel that imports OCP, with its OCP import statements (``import OCP...``
# and ``from OCP... import ...``, at module level or inside a function). A count that falls is lowered here; a file
# that reaches none leaves the list and its line in pyproject.toml's contract.
LISTED = {
    "jjcad/core/document.py": 1,
    "jjcad/core/fileformat.py": 3,
    "jjcad/core/naming.py": 6,
    "jjcad/core/sketch/curve_types.py": 14,
    "jjcad/core/sketch/entity_types.py": 9,
    "jjcad/core/sketch/geometry2d.py": 13,
    "jjcad/core/sketch/modify.py": 2,
    "jjcad/core/sketch/offset.py": 9,
    "jjcad/core/sketch/profiles.py": 17,
    "jjcad/core/sketch/regions.py": 13,
    "jjcad/core/sketch/snaps.py": 2,
    "jjcad/core/sketch/splines.py": 10,
    "jjcad/plugins/sketch/controller.py": 1,
    "jjcad/plugins/viewer/__init__.py": 1,
    "jjcad/plugins/viewer/viewcube.py": 4,
    "jjcad/solver/planegcs_backend.py": 2,
    "jjcad/ui/handson_probe.py": 2,
    "jjcad/ui/viewer/scene.py": 26,
}


def ocp_imports(package: Path) -> dict[str, int]:
    """The OCP import statements of every file of a package outside its ``kernel`` folder: file (as
    ``jjcad/core/x.py``) to count, files with none left out. An import made by a call counts as one too
    (``importlib.import_module("OCP.gp")``, ``__import__("OCP")``), which import-linter does not see."""

    def is_ocp(name: object) -> bool:
        return isinstance(name, str) and (name == "OCP" or name.startswith("OCP."))

    counts: dict[str, int] = {}
    for path in sorted(package.rglob("*.py")):
        name = path.relative_to(package.parent).as_posix()
        if name.startswith(f"{package.name}/kernel/"):
            continue
        found = 0
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                found += any(is_ocp(alias.name) for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                found += is_ocp(node.module)
            elif isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant):
                called = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
                found += called in ("import_module", "__import__") and is_ocp(node.args[0].value)
        if found:
            counts[name] = found
    return counts


def problems(counts: dict[str, int], listed: dict[str, int]) -> list[str]:
    """What breaks the boundary, in plain words: a file that is not on the list, a listed file with more statements
    than recorded, and a record left higher than the file's count (the list only shrinks)."""
    found = []
    for name, count in counts.items():
        if name not in listed:
            found.append(f"{name} imports OCP ({count} statement(s)) and is not on the exception list: OCP is imported only under jjcad/kernel (decision 234)")
        elif count > listed[name]:
            found.append(f"{name} holds {count} OCP import statements, {listed[name]} recorded: a listed file may not gain one")
    for name, recorded in listed.items():
        if counts.get(name, 0) < recorded:
            found.append(f"{name} holds {counts.get(name, 0)} OCP import statements, {recorded} recorded: lower its record (the list only shrinks)")
    return found


def module_of(name: str) -> str:
    return name.removesuffix(".py").removesuffix("/__init__").replace("/", ".")


def test_no_file_outside_the_kernel_imports_ocp_beyond_the_exception_list():
    counts = ocp_imports(PACKAGE)
    print(
        f"the kernel boundary's exception list: {len(counts)} files, {sum(counts.values())} OCP import statements (at most {MOST_FILES} and {MOST_STATEMENTS})"
    )
    assert not problems(counts, LISTED), "\n".join(problems(counts, LISTED))
    assert (len(LISTED), sum(LISTED.values())) == (MOST_FILES, MOST_STATEMENTS), "the two ceilings are lowered in the edit that shrinks the list, never raised"
    assert MOST_FILES <= 18 and MOST_STATEMENTS <= 135, "the exception list grew past what main @ b1910ec held"
    assert (len(counts), sum(counts.values())) == (len(LISTED), sum(LISTED.values()))


def test_the_quick_gate_runs_the_count_and_the_lists_on_every_code_change():
    """One more OCP import in a listed file reaches no test of its own (to the quick gate's reach cut a new import is
    no change, and this file runs no sketch or viewer function), so the count and the contract's list are in its
    smoke set; a new file is the contract's, which the quick gate's static checks run."""
    smoke = [line.strip() for line in (REPO / "tools" / "gate_smoke.txt").read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    for test in (
        test_no_file_outside_the_kernel_imports_ocp_beyond_the_exception_list,
        test_the_contract_forbids_ocp_to_all_of_jjcad_and_ignores_the_kernel_and_the_listed_files_alone,
    ):
        assert f"tests/unit/test_kernel_boundary.py::{test.__name__}" in smoke, f"{test.__name__} is not in tools/gate_smoke.txt"


def test_a_new_file_outside_the_kernel_and_one_more_statement_in_a_listed_file_each_fail(tmp_path):
    """Planted in a copy: a new panel that imports OCP, a listed file with one statement more, and a kernel file,
    which may import what it likes."""
    package = tmp_path / "jjcad"
    for folder in ("core", "kernel", "ui"):
        (package / folder).mkdir(parents=True)
    (package / "core" / "document.py").write_text(
        (PACKAGE / "core" / "document.py").read_text(encoding="utf-8") + "\n\ndef planted():\n    from OCP.Bnd import Bnd_Box\n", encoding="utf-8"
    )
    (package / "ui" / "new_panel.py").write_text("from OCP.gp import gp_Pnt\n", encoding="utf-8")
    (package / "kernel" / "shapes.py").write_text("import OCP\nfrom OCP.gp import gp_Pnt\n", encoding="utf-8")
    # an import made by a call counts as a statement too; a logger named "OCP" is not one
    (package / "ui" / "loader.py").write_text(
        'import importlib\nimport logging\n\ngp = importlib.import_module("OCP.gp")\nwhole = __import__("OCP")\nlog = logging.getLogger("OCP")\n',
        encoding="utf-8",
    )
    counts = ocp_imports(package)
    assert counts == {"jjcad/core/document.py": 2, "jjcad/ui/loader.py": 2, "jjcad/ui/new_panel.py": 1}
    found = problems(counts, {"jjcad/core/document.py": 1})
    assert found == [
        "jjcad/core/document.py holds 2 OCP import statements, 1 recorded: a listed file may not gain one",
        "jjcad/ui/loader.py imports OCP (2 statement(s)) and is not on the exception list: OCP is imported only under jjcad/kernel (decision 234)",
        "jjcad/ui/new_panel.py imports OCP (1 statement(s)) and is not on the exception list: OCP is imported only under jjcad/kernel (decision 234)",
    ]
    assert problems({"jjcad/core/document.py": 1}, {"jjcad/core/document.py": 1, "jjcad/core/naming.py": 6}) == [
        "jjcad/core/naming.py holds 0 OCP import statements, 6 recorded: lower its record (the list only shrinks)"
    ]


def test_the_contract_forbids_ocp_to_all_of_jjcad_and_ignores_the_kernel_and_the_listed_files_alone():
    """The contract and this file's list are one list: a file that leaves one leaves the other (import-linter itself
    fails on an ignored import that matches nothing)."""
    linter = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["importlinter"]
    assert linter.get("include_external_packages") is True, "OCP is an external package: the contract cannot see it otherwise"
    contracts = [c for c in linter["contracts"] if c["type"] == "forbidden"]
    assert len(contracts) == 1, "no forbidden contract holds the kernel boundary"
    contract = contracts[0]
    assert contract["source_modules"] == ["jjcad"] and contract["forbidden_modules"] == ["OCP"]
    assert sorted(contract["ignore_imports"]) == sorted(["jjcad.kernel.** -> OCP"] + [f"{module_of(name)} -> OCP" for name in LISTED])


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def opened(session, path: Path) -> tuple[dict, dict]:
    """A design as it opens: its state dump and what its bodies are (ids, element names, volume)."""
    document = session.open(path)
    bodies = {body_id: (sorted(body.names.ids()), round(topo.volume(body.shape), 9)) for body_id, body in document.bodies.items()}
    return state.state_dump(session), bodies


def test_a_design_saved_without_its_body_cache_opens_to_the_same_state(session, tmp_path):
    """The recipe is the truth (architecture rule 3): the ``bodies/`` members are a cache for a fast open and a
    preview, so a file without them opens to the same features, parameters and bodies."""
    whole = fileformat.save(sample_document(global_registry), tmp_path / "sample.jjcad")
    bare = tmp_path / "bare.jjcad"
    with zipfile.ZipFile(whole) as source, zipfile.ZipFile(bare, "w") as target:
        members = source.namelist()
        assert any(name.startswith("bodies/") for name in members), "the sample saves no body cache: nothing to remove"
        for name in members:
            if not name.startswith("bodies/"):
                target.writestr(name, source.read(name))
    whole_state, whole_bodies = opened(session, whole)
    bare_state, bare_bodies = opened(session, bare)
    assert whole_bodies and list(whole_bodies) == ["Body1"], whole_bodies
    assert "F:Fillet1:Box1:front+Box1:top" in whole_bodies["Body1"][0], "the opened sample's body carries no element names: it was not regenerated"
    assert bare_bodies == whole_bodies, "the design without its body cache opened to other bodies"
    whole_state["document"]["path"] = bare_state["document"]["path"] = ""
    assert bare_state == whole_state


# A saved reference names what it means (``E:Box1:front|Box1:top``): never the kernel's own identity for a sub-shape,
# which changes at every regeneration.
KERNEL_KEY = re.compile(r"hash|tshape|shape_id|(^|_)index(_|$)|(^|_)indices(_|$)|occt|ocp", re.IGNORECASE)
KERNEL_REFERENCE = re.compile(r"^[FEV]:#?\d+$")  # a bare number where a name belongs; "F:Box1:top#2" is a name (naming.py)


def kernel_identities(node, where: str = "history") -> list[str]:
    """The keys and element references of a saved history that carry a kernel index or hash, each with its place."""
    found = []
    if isinstance(node, dict):
        for key, value in node.items():
            if KERNEL_KEY.search(str(key)):
                found.append(f"{where}: the key {key!r}")
            found += kernel_identities(value, f"{where}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            found += kernel_identities(value, f"{where}[{i}]")
    elif isinstance(node, str) and KERNEL_REFERENCE.search(node):
        found.append(f"{where}: the reference {node!r}")
    return found


def test_the_sample_designs_saved_history_holds_no_kernel_index_or_hash(session, tmp_path):
    path = fileformat.save(sample_document(global_registry), tmp_path / "sample.jjcad")
    with zipfile.ZipFile(path) as zf:
        history = json.loads(zf.read("history.json"))
    assert history["features"][1]["params"]["edges"] == ["E:Box1:front|Box1:top"], "the sample's fillet names its edge by the faces it lies between"
    assert kernel_identities(history) == []
    assert kernel_identities({"faces": ["F:Box1:top#2", "E:Box1:front|Box1:top#3"]}) == [], (
        "a split face's or a twin edge's #n suffix is part of its name (naming.py)"
    )
    planted = json.loads(json.dumps(history))
    planted["features"][1]["params"]["edge_hash"] = 1234567
    planted["features"][1]["params"]["edges"] = ["E:7"]
    planted["features"][0]["face_indices"] = [0, 3]
    assert kernel_identities(planted) == [
        "history.features[0]: the key 'face_indices'",
        "history.features[1].params.edges[0]: the reference 'E:7'",
        "history.features[1].params: the key 'edge_hash'",
    ]
