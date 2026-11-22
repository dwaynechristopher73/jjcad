"""The add-on manifest checked at load (Phase 2.5 item E12; decisions 122, 196, 237 and 238).

Each test copies the test add-on ``tests/data/addons/spacers`` (a Spacer feature, an edit command and a machine-class
stub, ``addon.json`` beside them) into a folder of its own, changes one thing and loads it the way the app loads its
``plugins`` folder (``PluginManager.discover_user``): a refused add-on is in ``manager.refused`` with its sentence and
leaves nothing registered."""

from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path

import pytest

from jjcad.api import API_VERSION
from jjcad.core import addons
from jjcad.core.addons import AddonError, in_process_blockers, licence_problem
from jjcad.core.errors import error_of
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry

SPACERS = Path(__file__).resolve().parents[1] / "data" / "addons" / "spacers"


def plant(tmp_path: Path, change=None, source: str | None = None) -> Path:
    """The test add-on copied into ``tmp_path/plugins/spacers``, its manifest changed by ``change(data)`` and its
    source replaced by ``source``; the ``plugins`` folder."""
    folder = tmp_path / "plugins" / "spacers"
    shutil.copytree(SPACERS, folder, ignore=shutil.ignore_patterns("__pycache__"))
    if change is not None:
        data = json.loads((folder / "addon.json").read_text(encoding="utf-8"))
        change(data)
        (folder / "addon.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    if source is not None:
        (folder / "__init__.py").write_text(source, encoding="utf-8")
    return folder.parent


def load(plugins: Path) -> tuple[PluginManager, Registry]:
    registry = Registry()
    manager = PluginManager(registry)
    manager.discover_user(plugins)
    return manager, registry


def refusal(plugins: Path) -> tuple[str, str]:
    """The code and the sentence the add-on is refused with, read from a direct load."""
    manager = PluginManager(Registry())
    with pytest.raises(Exception) as caught:
        manager.load_folder(plugins / "spacers")
    error = error_of(caught.value)
    return error.code, error.message


def test_the_test_add_on_loads_from_its_manifest_with_its_help_and_owner(tmp_path):
    manager, registry = load(plant(tmp_path))
    assert manager.refused == {}
    loaded = manager.loaded["spacers"]
    assert (loaded.name, loaded.version, loaded.source) == ("spacers", "1.0.0", "user") and loaded.manifest is not None
    manifest = json.loads((SPACERS / "addon.json").read_text(encoding="utf-8"))
    help_record = registry.command("spacers.add").help
    assert help_record is not None and help_record["one_liner"] == manifest["commands"]["spacers.add"]["one_liner"], (
        "the manifest's record is the command's help"
    )
    assert registry.feature_owner("Spacer") == {"addon": "spacers", "version": "1.0.0"}
    manager.unload_all()
    assert registry.owners() == set() and registry.feature_owner("Spacer") is None


def test_a_manifest_whose_api_range_excludes_the_running_major_is_refused_with_its_sentence(tmp_path):
    plugins = plant(tmp_path, lambda data: data.update(api=">=2.0, <3"))
    manager, registry = load(plugins)
    assert manager.loaded == {} and registry.owners() == set()
    words = f"The add-on spacers was not loaded: it needs API >=2.0, <3, and this JJ CAD provides API {API_VERSION}"
    assert list(manager.refused.values()) == [words]
    assert refusal(plugins) == ("plugin.api_range", words)


def test_an_api_range_that_does_not_read_is_refused(tmp_path):
    code, words = refusal(plant(tmp_path, lambda data: data.update(api="1.36 or newer")))
    assert code == "plugin.api_range" and "its api '1.36 or newer' does not read" in words


def test_a_run_mode_that_contradicts_the_licence_is_refused_with_its_sentence(tmp_path):
    code, words = refusal(plant(tmp_path, lambda data: data.update(license="GPL-3.0-or-later")))
    assert code == "plugin.license"
    assert words == (
        "The add-on spacers was not loaded: it is licensed GPL-3.0-or-later (GPL-3.0-or-later is GPL or AGPL), which may run only as "
        "its own process, never inside JJ CAD's: set run_mode to external (decision 196)"
    )


def test_an_external_add_on_of_any_licence_is_checked_and_never_imported(tmp_path):
    source = "raise SystemExit('an external add-on must never be imported')\n"
    plugins = plant(tmp_path, lambda data: data.update(license="AGPL-3.0-only", run_mode="external"), source=source)
    manager, registry = load(plugins)
    assert manager.refused == {} and manager.loaded == {} and registry.owners() == set()
    assert list(manager.external) == ["spacers"] and manager.external["spacers"].license == "AGPL-3.0-only"


@pytest.mark.parametrize(
    ("expression", "blockers"),
    [
        ("MIT", []),
        ("LGPL-3.0-or-later", []),
        ("MPL-2.0", []),
        ("MIT OR GPL-3.0-only", []),  # the user may take MIT
        ("MIT AND GPL-2.0-or-later", ["GPL-2.0-or-later"]),  # both apply
        ("(Apache-2.0 OR MIT) AND AGPL-3.0-only", ["AGPL-3.0-only"]),
        ("GPL-2.0-only WITH Classpath-exception-2.0", ["GPL-2.0-only"]),
        ("LicenseRef-Mine", ["LicenseRef-Mine"]),  # JJ CAD cannot tell it is permissive
    ],
)
def test_a_licence_expression_lets_code_into_the_process_only_when_some_way_of_meeting_it_is_permissive_or_lgpl(expression, blockers):
    assert licence_problem(expression) == ""
    assert in_process_blockers(expression) == blockers


@pytest.mark.parametrize("expression", ["", "MIT OR", "(MIT", "MIT GPL-3.0-only", "AND MIT"])
def test_a_licence_that_is_not_an_spdx_expression_is_refused(tmp_path, expression):
    code, words = refusal(plant(tmp_path, lambda data: data.update(license=expression)))
    assert code == "plugin.license" and words.startswith("The add-on spacers was not loaded: it")


def test_an_unknown_licence_in_process_is_refused_and_named(tmp_path):
    code, words = refusal(plant(tmp_path, lambda data: data.update(license="LicenseRef-Mine")))
    assert code == "plugin.license" and "cannot tell that LicenseRef-Mine is permissive or LGPL" in words


def test_a_third_party_add_on_that_imports_jjcad_ui_is_refused_at_load_before_it_runs(tmp_path):
    marker = tmp_path / "ran.txt"
    original = (SPACERS / "__init__.py").read_text(encoding="utf-8")
    source = original.replace(
        "from jjcad.api import",
        f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\nfrom jjcad.ui import theme  # noqa: F401\nfrom jjcad.api import",
        1,
    )
    plugins = plant(tmp_path, source=source)
    manager, registry = load(plugins)
    assert manager.loaded == {} and registry.owners() == set()
    assert not marker.exists(), "the source is read, never run, before the check"
    code, words = refusal(plugins)
    line = source.splitlines().index("from jjcad.ui import theme  # noqa: F401") + 1
    assert code == "plugin.import.forbidden"
    assert words == f"The add-on spacers was not loaded: it imports jjcad.ui (__init__.py, line {line}), and an add-on may import only jjcad.api (decision 122)"


def test_every_way_of_importing_jjcad_outside_the_api_is_found(tmp_path):
    folder = tmp_path / "addon"
    (folder / "inner").mkdir(parents=True)
    (folder / "inner" / "deep.py").write_text(
        "import jjcad\nfrom jjcad import core, api\nimport jjcad.api.ui\nfrom jjcad.api.sketch import EntitySpec\n"
        "import importlib\nimportlib.import_module('jjcad.kernel')\n__import__('jjcad.solver.backend')\nfrom . import sibling\n",
        encoding="utf-8",
    )
    (folder / "broken.py").write_text("def (:\n", encoding="utf-8")
    assert addons.forbidden_imports(folder) == [
        ("broken.py", 1, "(source that does not read as Python)"),
        ("inner/deep.py", 1, "jjcad"),
        ("inner/deep.py", 2, "jjcad.core"),
        ("inner/deep.py", 6, "jjcad.kernel"),
        ("inner/deep.py", 7, "jjcad.solver.backend"),
    ]


def test_a_command_of_a_class_the_manifest_does_not_declare_is_refused_and_taken_back(tmp_path):
    plugins = plant(tmp_path, lambda data: data["permissions"].pop("machine"))
    manager, registry = load(plugins)
    assert manager.loaded == {} and registry.owners() == set() and registry.commands() == []
    code, words = refusal(plugins)
    assert code == "plugin.permission.undeclared"
    assert (
        words
        == "The add-on spacers was not loaded: its command spacers.home_spindle is of class machine, which its manifest does not declare under permissions"
    )


def test_a_permission_without_its_reason_is_refused(tmp_path):
    code, words = refusal(plant(tmp_path, lambda data: data["permissions"].update(edit="  ")))
    assert code == "plugin.manifest" and "declares the permission edit with no reason" in words


def test_the_commands_and_the_manifests_list_of_them_must_agree(tmp_path):
    code, words = refusal(plant(tmp_path, lambda data: data["commands"].pop("spacers.add")))
    assert (code, words) == (
        "plugin.command.unlisted",
        "The add-on spacers was not loaded: it registers spacers.add, which its manifest does not list under commands",
    )
    extra = {"one_liner": "Does nothing at all.", "when_to_use": "Never. It is not there.", "fusion_equivalent": "", "synonyms": []}
    code, words = refusal(plant(tmp_path / "2", lambda data: data["commands"].update({"spacers.ghost": extra})))
    assert (code, words) == ("plugin.command.unlisted", "The add-on spacers was not loaded: its manifest lists spacers.ghost, which it does not register")


def test_a_help_record_in_the_manifest_is_held_to_a_built_ins_rules(tmp_path):
    code, words = refusal(plant(tmp_path, lambda data: data["commands"]["spacers.add"].update(when_to_use="Too short.")))
    assert code == "plugin.manifest" and words.endswith("spacers.add: its when-to-use has 1 sentence, not two or three")


@pytest.mark.parametrize(
    ("change", "words"),
    [
        (lambda data: data.pop("license"), "its addon.json has no license"),
        (lambda data: data.update(colour="red"), "its addon.json has colour, which is not among its fields"),
        (lambda data: data.update(id="Spacers!"), "its id 'Spacers!' is not a name of small letters"),
        (lambda data: data.update(type="script"), "its type 'script' is not one this JJ CAD loads (addon)"),
        (lambda data: data.update(run_mode="sometimes"), "its run_mode 'sometimes' is not in_process or external"),
        (lambda data: data.update(entry="../elsewhere.py"), "its entry '../elsewhere.py' is not a .py file inside its folder"),
        (
            lambda data: data["permissions"].update(fly="It flies."),
            "it declares the permission 'fly', which is not one of read, edit, destructive, external, machine",
        ),
    ],
)
def test_a_manifest_field_missing_or_wrong_is_refused_with_its_words(tmp_path, change, words):
    code, sentence = refusal(plant(tmp_path, change))
    assert code == "plugin.manifest" and words in sentence, sentence


def test_a_folder_with_no_manifest_is_refused_and_a_broken_add_on_never_stops_the_rest(tmp_path):
    plugins = plant(tmp_path)
    (plugins / "old").mkdir()
    (plugins / "old" / "__init__.py").write_text("from jjcad.api import Plugin\n", encoding="utf-8")
    (plugins / "notes").mkdir()  # neither a manifest nor a package: left alone
    manager, registry = load(plugins)
    assert list(manager.loaded) == ["spacers"]
    assert list(manager.refused) == [str(plugins / "old")]
    assert manager.refused[str(plugins / "old")].startswith("The add-on old was not loaded: its folder has no addon.json")
    manager.unload_all()


def _wheel(path: Path, metadata: str) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("helper/__init__.py", "VALUE = 7\n")
        archive.writestr("helper-1.0.dist-info/METADATA", metadata)


def test_a_bundled_wheel_is_held_to_the_run_mode_and_a_permissive_one_is_imported_from_its_archive(tmp_path):
    plugins = plant(tmp_path, lambda data: data.update(wheels=["helper-1.0-py3-none-any.whl"]))
    _wheel(plugins / "spacers" / "helper-1.0-py3-none-any.whl", "Metadata-Version: 2.4\nName: helper\nVersion: 1.0\nLicense-Expression: GPL-3.0-only\n")
    code, words = refusal(plugins)
    assert code == "plugin.license" and "its bundled helper-1.0-py3-none-any.whl is licensed GPL-3.0-only" in words
    _wheel(
        plugins / "spacers" / "helper-1.0-py3-none-any.whl",
        "Metadata-Version: 2.1\nName: helper\nVersion: 1.0\nClassifier: License :: OSI Approved :: BSD License\n",
    )
    manager, _registry = load(plugins)
    try:
        assert list(manager.loaded) == ["spacers"], manager.refused
        import helper  # type: ignore[import-not-found]  # from the wheel the add-on bundles

        assert helper.VALUE == 7
    finally:
        manager.unload_all()
        sys.modules.pop("helper", None)
        sys.path[:] = [entry for entry in sys.path if not entry.endswith(".whl")]


def test_an_entry_point_add_on_is_read_from_its_package_folder_before_it_is_imported(tmp_path, monkeypatch):
    import importlib.metadata

    package = tmp_path / "site" / "spacers_pkg"
    shutil.copytree(SPACERS, package, ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.syspath_prepend(str(tmp_path / "site"))
    point = importlib.metadata.EntryPoint(name="spacers", value="spacers_pkg", group="jjcad.plugins")
    monkeypatch.setattr(importlib.metadata, "entry_points", lambda group=None: [point] if group == "jjcad.plugins" else [])
    registry = Registry()
    manager = PluginManager(registry)
    data = json.loads((package / "addon.json").read_text(encoding="utf-8"))
    data["api"] = ">=9"
    (package / "addon.json").write_text(json.dumps(data), encoding="utf-8")
    assert manager.discover_entry_points() == [] and "spacers_pkg" not in sys.modules, "refused before the import"
    assert manager.refused["spacers"].startswith("The add-on spacers was not loaded: it needs API >=9")
    shutil.copy(SPACERS / "addon.json", package / "addon.json")
    try:
        loaded = manager.discover_entry_points()
        assert [(p.name, p.version, p.source) for p in loaded] == [("spacers", "1.0.0", "entry_point")]
    finally:
        manager.unload_all()
        sys.modules.pop("spacers_pkg", None)


def test_a_refusal_is_an_addon_error_with_its_code():
    error = addons.refuse("x", "it is not there", "plugin.api_range")
    assert isinstance(error, AddonError) and error_of(error).code == "plugin.api_range" and str(error) == "The add-on x was not loaded: it is not there"
