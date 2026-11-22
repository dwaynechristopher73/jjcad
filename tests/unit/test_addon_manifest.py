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
from jjcad.core.registry import HELP_FIELDS, Registry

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
    assert code == "plugin.license" and words == (
        "The add-on spacers was not loaded: it is licensed LicenseRef-Mine, and JJ CAD cannot tell that LicenseRef-Mine is permissive or LGPL, which "
        "in_process needs: name the licence by its SPDX identifier, or set run_mode to external (decision 196)"
    )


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


OLD_ADDON = (
    "from jjcad.api import Plugin\n\n\nclass Old(Plugin):\n    name = 'old'\n    version = '0.9'\n\n"
    "    def activate(self, ctx):\n        ctx.register_command('old.hello', 'Hello', lambda session: None, kind='ui', permission='read')\n"
)


def test_a_folder_with_no_manifest_loads_as_under_api_1_35_with_a_deprecation_warning_and_its_imports_checked(tmp_path, caplog):
    """Architecture rule 7 and decision 322 (E12's review, major 6): an add-on that loaded under API 1.35 without a
    manifest still loads under API 1, with a warning; decision 122's import check holds for it all the same."""
    plugins = plant(tmp_path)
    (plugins / "old").mkdir()
    (plugins / "old" / "__init__.py").write_text(OLD_ADDON, encoding="utf-8")
    (plugins / "olduser").mkdir()
    (plugins / "olduser" / "__init__.py").write_text("import jjcad.core.document\n" + OLD_ADDON.replace("'old", "'olduser"), encoding="utf-8")
    (plugins / "notes").mkdir()  # neither a manifest nor a package: left alone
    with caplog.at_level("WARNING", logger="jjcad.core.plugins"):
        manager, registry = load(plugins)
    try:
        assert sorted(manager.loaded) == ["old", "spacers"] and manager.loaded["old"].manifest is None and manager.loaded["old"].version == "0.9"
        warning = "The add-on old has no addon.json: it loads as before, without the manifest's checks, and from API 2 an add-on without one is refused (architecture rule 7)"
        assert manager.deprecated["old"] == warning and warning in [r.getMessage() for r in caplog.records]
        assert manager.refused == {
            str(
                plugins / "olduser"
            ): "The add-on olduser was not loaded: it imports jjcad.core.document (__init__.py, line 1), and an add-on may import only jjcad.api (decision 122)"
        }
        assert registry.feature_owner("Spacer") == {"addon": "spacers", "version": "1.0.0"} and registry.has_command("old.hello")
    finally:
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


# The SPDX identifiers decision 196 lets into JJ CAD's process, written out here as the rule's own list (the mutation
# step of item E12: a table entry dropped from the code is a licence refused that the rule allows).
PERMISSIVE_IDS = (
    "0BSD", "Apache-2.0", "BSD-1-Clause", "BSD-2-Clause", "BSD-3-Clause", "BSD-3-Clause-Clear", "BSL-1.0", "CC0-1.0", "HPND", "ISC",
    "MIT", "MIT-0", "MPL-2.0", "NCSA", "PostgreSQL", "PSF-2.0", "Python-2.0", "Unlicense", "UPL-1.0", "X11", "Zlib",
)  # fmt: skip


@pytest.mark.parametrize("spdx_id", PERMISSIVE_IDS)
def test_every_permissive_licence_of_the_rule_is_let_into_the_process_whatever_its_case(spdx_id):
    assert addons.licence_kind(spdx_id) == addons.licence_kind(spdx_id.lower()) == "permissive"
    assert in_process_blockers(spdx_id) == []


@pytest.mark.parametrize(
    ("spdx_id", "kind"),
    [
        ("LGPL-2.0", "lgpl"), ("LGPL-2.1-only", "lgpl"), ("LGPL-3.0-or-later", "lgpl"), ("LGPL-2.1+", "lgpl"),
        ("GPL-1.0", "copyleft"), ("GPL-2.0-only", "copyleft"), ("GPL-3.0+", "copyleft"), ("AGPL-3.0-or-later", "copyleft"),
        ("LGPL-4.0", "unknown"), ("GPL-3.0-later", "unknown"), ("EPL-2.0", "unknown"),
    ],
)  # fmt: skip
def test_the_lgpl_and_gpl_families_are_told_apart_by_their_identifiers(spdx_id, kind):
    assert addons.licence_kind(spdx_id) == kind


@pytest.mark.parametrize(
    ("manifest_text", "words"),
    [
        ("{not json", "its addon.json does not read as JSON"),
        ("[1, 2]", "its addon.json is not a table of fields"),
    ],
)
def test_a_manifest_that_is_not_a_table_of_json_fields_is_refused(tmp_path, manifest_text, words):
    plugins = plant(tmp_path)
    (plugins / "spacers" / "addon.json").write_text(manifest_text, encoding="utf-8")
    code, sentence = refusal(plugins)
    assert code == "plugin.manifest" and sentence.startswith(f"The add-on spacers was not loaded: {words}")


@pytest.mark.parametrize(
    ("change", "code", "words"),
    [
        (lambda data: data.update(version=3), "plugin.manifest", "its version is not text"),
        (lambda data: data.update(version="  "), "plugin.manifest", "its version is not text"),
        (lambda data: data.update(api=""), "plugin.api_range", 'its api is not a range of API versions such as ">=1.36, <2"'),
        (lambda data: data.update(api=136), "plugin.api_range", 'its api is not a range of API versions such as ">=1.36, <2"'),
        (lambda data: data.update(permissions=["edit"]), "plugin.manifest", "its permissions are not a table of permission classes, each with its reason"),
        (lambda data: data.update(wheels="helper.whl"), "plugin.manifest", "its wheels are not a list of .whl file names in its folder"),
        (lambda data: data.update(wheels=["sub/helper.whl"]), "plugin.manifest", "its wheels are not a list of .whl file names in its folder"),
        (lambda data: data.update(commands=["spacers.add"]), "plugin.manifest", "its commands are not a table of command ids, each with its help record"),
        (lambda data: data.update(license="MIT WITH"), "plugin.license", "its license 'MIT WITH' is not an SPDX expression: WITH names no exception"),
        (lambda data: data.update(entry="missing.py"), "plugin.manifest", "its entry missing.py is not in its folder"),
        (
            lambda data: data.update(wheels=["helper-1.0-py3-none-any.whl"]),
            "plugin.manifest",
            "it bundles helper-1.0-py3-none-any.whl, which is not in its folder",
        ),
    ],
)
def test_each_field_of_the_wrong_kind_is_refused_with_its_own_sentence(tmp_path, change, code, words):
    assert refusal(plant(tmp_path, change)) == (code, f"The add-on spacers was not loaded: {words}")


@pytest.mark.parametrize(
    ("metadata", "outcome"),
    [
        ("Metadata-Version: 2.1\nName: helper\nVersion: 1.0\nClassifier: Programming Language :: Python :: 3\nClassifier: License :: OSI Approved :: GNU General Public License v3 (GPLv3)\n", "GPL-3.0-only"),
        ("Metadata-Version: 2.1\nName: helper\nVersion: 1.0\nClassifier: License :: OSI Approved :: GNU Affero General Public License v3\n", "GPL-3.0-only"),
        ("Metadata-Version: 2.1\nName: helper\nVersion: 1.0\nClassifier: License :: OSI Approved :: GNU Lesser General Public License v3 (LGPLv3)\n", ""),
        ("Metadata-Version: 2.1\nName: helper\nVersion: 1.0\nLicense: BSD-3-Clause\n", ""),
        ("Metadata-Version: 2.1\nName: helper\nVersion: 1.0\nClassifier: Programming Language :: Python :: 3\n", "names no licence"),
        (None, "names no licence"),
        ("not a zip", "does not read as a wheel"),
    ],
)  # fmt: skip
def test_a_bundled_wheels_licence_is_read_from_its_metadata(tmp_path, metadata, outcome):
    name = "helper-1.0-py3-none-any.whl"
    plugins = plant(tmp_path, lambda data: data.update(wheels=[name]))
    wheel = plugins / "spacers" / name
    if metadata == "not a zip":
        wheel.write_bytes(b"this is not an archive")
    elif metadata is None:
        with zipfile.ZipFile(wheel, "w") as archive:
            archive.writestr("helper/__init__.py", "VALUE = 7\n")  # no METADATA at all
    else:
        _wheel(wheel, metadata)
    manager = PluginManager(Registry())
    try:
        if not outcome:  # an LGPL or a permissive wheel: the add-on loads
            assert manager.load_folder(plugins / "spacers") is not None
            return
        with pytest.raises(AddonError) as caught:
            manager.load_folder(plugins / "spacers")
        assert outcome in str(caught.value)
        assert error_of(caught.value).code == ("plugin.manifest" if outcome == "does not read as a wheel" else "plugin.license")
    finally:
        manager.unload_all()
        sys.path[:] = [entry for entry in sys.path if not entry.endswith(".whl")]


def test_compiled_files_in_pycache_are_not_read_by_the_import_check(tmp_path):
    folder = tmp_path / "addon"
    (folder / "__pycache__").mkdir(parents=True)
    (folder / "__pycache__" / "old.py").write_text("import jjcad.ui\n", encoding="utf-8")
    (folder / "a.py").write_text("from jjcad.api import Plugin\n", encoding="utf-8")
    (folder / "z.py").write_text("import jjcad.core\n", encoding="utf-8")
    assert addons.forbidden_imports(folder) == [("z.py", 1, "jjcad.core")]


def test_an_add_on_of_an_id_already_loaded_is_refused_and_one_that_names_itself_otherwise_keeps_its_manifests_id(tmp_path, caplog):
    plugins = plant(tmp_path)
    manager = PluginManager(Registry())
    try:
        with caplog.at_level("WARNING", logger="jjcad.core.plugins"):
            assert manager.load_folder(plugins / "spacers") is not None
        assert not caplog.records, "the test add-on's Plugin calls itself spacers, as its manifest does"
        with pytest.raises(AddonError) as caught:
            manager.load_folder(plugins / "spacers")
        assert str(caught.value) == "The add-on spacers was not loaded: an add-on of that id is loaded already"
        assert error_of(caught.value).code == "plugin.load"
    finally:
        manager.unload_all()
    renamed = plant(tmp_path / "2", source=(SPACERS / "__init__.py").read_text(encoding="utf-8").replace('name = "spacers"', 'name = "gaps"'))
    manager = PluginManager(Registry())
    try:
        with caplog.at_level("WARNING", logger="jjcad.core.plugins"):
            loaded = manager.load_folder(renamed / "spacers")
        assert loaded is not None and loaded.name == "spacers" and "gaps" not in manager.loaded
        assert [r.getMessage() for r in caplog.records] == ["The add-on spacers calls itself 'gaps' in its code; its manifest's id stands"]
    finally:
        manager.unload_all()


def test_an_entry_point_of_an_external_add_on_or_of_one_loaded_already_or_of_a_lone_module_is_never_imported(tmp_path, monkeypatch):
    import importlib.metadata

    site = tmp_path / "site"
    shutil.copytree(SPACERS, site / "spacers_ext", ignore=shutil.ignore_patterns("__pycache__"))
    data = json.loads((site / "spacers_ext" / "addon.json").read_text(encoding="utf-8"))
    (site / "spacers_ext" / "addon.json").write_text(json.dumps({**data, "run_mode": "external", "license": "GPL-3.0-only"}), encoding="utf-8")
    (site / "lone_module.py").write_text("from jjcad.core import document\nraise SystemExit('never imported')\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(site))
    points = [
        importlib.metadata.EntryPoint(name="ext", value="spacers_ext", group="jjcad.plugins"),
        importlib.metadata.EntryPoint(name="ext_again", value="spacers_ext", group="jjcad.plugins"),
        importlib.metadata.EntryPoint(name="lone", value="lone_module", group="jjcad.plugins"),
    ]
    monkeypatch.setattr(importlib.metadata, "entry_points", lambda group=None: points if group == "jjcad.plugins" else [])
    manager = PluginManager(Registry())
    assert manager.discover_entry_points() == [] and list(manager.external) == ["spacers"]
    assert "spacers_ext" not in sys.modules and "lone_module" not in sys.modules
    assert manager.refused == {
        "ext_again": "The add-on spacers was not loaded: an add-on of that id is loaded already",
        "lone": "The add-on lone was not loaded: it imports jjcad.core (lone_module.py, line 1), and an add-on may import only jjcad.api (decision 122)",
    }


# -- E12's review, round 1 ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("change", "words"),
    [
        (lambda data: data["commands"]["spacers.add"].update(synonyms=None), "its help record for spacers.add has synonyms that are not a list of words"),
        (lambda data: data["commands"]["spacers.add"].update(synonyms=[3]), "its help record for spacers.add has synonyms that are not a list of words"),
        (lambda data: data["commands"]["spacers.add"].update(one_liner=5), "its help record for spacers.add has one_liner that is not text"),
        (lambda data: data["commands"]["spacers.add"].update(colour="red"), "its help record for spacers.add has colour, which is not among its fields"),
    ],
)
def test_a_help_record_of_the_wrong_kind_is_refused_before_activate_and_leaves_nothing_registered(tmp_path, change, words):
    """The blocker of E12's review: a help record whose synonyms were not a list raised a TypeError inside the registry
    after activate, which left the add-on's commands, feature type and alias registered and runnable."""
    plugins = plant(tmp_path, change)
    manager, registry = load(plugins)
    assert manager.loaded == {} and registry.owners() == set() and registry.commands() == [] and registry.command_aliases() == {}
    assert list(manager.refused.values())[0].startswith(f"The add-on spacers was not loaded: {words}")


def test_any_failure_after_activate_takes_the_add_on_back_whole_and_deactivates_it(tmp_path, monkeypatch):
    import jjcad.core.plugins as plugins_module

    marker = tmp_path / "deactivated.txt"
    source = (SPACERS / "__init__.py").read_text(encoding="utf-8") + (
        f"\n\nimport pathlib\n\nSpacersAddon.deactivate = lambda self, ctx: pathlib.Path({str(marker)!r}).write_text(ctx.plugin_name)\n"
    )
    plugins = plant(tmp_path, source=source)

    def broken(manifest, registry):
        raise RuntimeError("a fault inside the check")

    monkeypatch.setattr(plugins_module, "check_registered", broken)
    manager = PluginManager(Registry())
    with pytest.raises(AddonError) as caught:
        manager.load_folder(plugins / "spacers")
    assert str(caught.value) == "The add-on spacers was not loaded: its commands could not be held to its manifest (the log has the detail)"
    assert manager.registry.owners() == set() and manager.loaded == {}
    assert marker.read_text() == "spacers", "the add-on's deactivate ran before its registrations were taken"


@pytest.mark.parametrize("entry", ["/elsewhere.py", "\\elsewhere.py", "C:elsewhere.py", "C:\\elsewhere.py", "sub/../../elsewhere.py"])
def test_an_entry_that_could_lead_out_of_the_folder_on_windows_is_refused(tmp_path, entry):
    """Major 3 of E12's review: a rooted or drive-relative entry is not absolute to pathlib on Windows."""
    code, words = refusal(plant(tmp_path, lambda data: data.update(entry=entry)))
    assert (code, words) == ("plugin.manifest", f"The add-on spacers was not loaded: its entry {entry!r} is not a .py file inside its folder")


@pytest.mark.parametrize(
    ("classifier", "allowed"),
    [
        ("License :: OSI Approved :: European Union Public Licence 1.2 (EUPL 1.2)", False),
        ("License :: OSI Approved :: Eclipse Public License 2.0 (EPL-2.0)", False),
        ("License :: OSI Approved :: Mozilla Public License 1.1 (MPL 1.1)", False),
        ("License :: OSI Approved :: Common Development and Distribution License 1.0 (CDDL-1.0)", False),
        ("License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)", True),
        ("License :: OSI Approved :: Apache Software License", True),
        ("License :: Public Domain", True),
    ],
)
def test_a_wheels_classifier_lets_it_in_only_for_a_licence_the_rule_names(tmp_path, classifier, allowed):
    """Major 4 of E12's review: any other OSI-approved classifier was read as MIT, which let copyleft code in."""
    name = "helper-1.0-py3-none-any.whl"
    plugins = plant(tmp_path, lambda data: data.update(wheels=[name]))
    _wheel(plugins / "spacers" / name, f"Metadata-Version: 2.1\nName: helper\nVersion: 1.0\nClassifier: License :: OSI Approved\nClassifier: {classifier}\n")
    manager = PluginManager(Registry())
    try:
        if allowed:
            assert manager.load_folder(plugins / "spacers") is not None
        else:
            with pytest.raises(AddonError) as caught:
                manager.load_folder(plugins / "spacers")
            assert "JJ CAD cannot tell that LicenseRef-" in str(caught.value) and error_of(caught.value).code == "plugin.license"
    finally:
        manager.unload_all()
        sys.path[:] = [entry for entry in sys.path if not entry.endswith(".whl")]


def test_a_source_and_a_manifest_written_with_a_byte_order_mark_load(tmp_path):
    """Major 5 of E12's review: Notepad's "UTF-8 with BOM" and PowerShell 5.1's UTF8 write one, which Python reads."""
    plugins = plant(tmp_path)
    for name in ("__init__.py", "addon.json"):
        path = plugins / "spacers" / name
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    manager, _registry = load(plugins)
    try:
        assert manager.refused == {} and list(manager.loaded) == ["spacers"]
    finally:
        manager.unload_all()


def test_a_source_file_that_does_not_read_as_python_is_named_as_such(tmp_path):
    plugins = plant(tmp_path)
    (plugins / "spacers" / "old_tool.py").write_text("print 'python two'\n", encoding="utf-8")
    code, words = refusal(plugins)
    assert (code, words) == (
        "plugin.import.forbidden",
        "The add-on spacers was not loaded: its source old_tool.py does not read as Python (line 1), so its imports cannot be checked (decision 122)",
    )


def test_a_refused_add_ons_wheels_leave_the_import_path(tmp_path):
    name = "helper-1.0-py3-none-any.whl"
    source = (SPACERS / "__init__.py").read_text(encoding="utf-8") + "\nraise RuntimeError('a fault at import')\n"
    plugins = plant(tmp_path, lambda data: data.update(wheels=[name]), source=source)
    _wheel(plugins / "spacers" / name, "Metadata-Version: 2.4\nName: helper\nVersion: 1.0\nLicense-Expression: MIT\n")
    with pytest.raises(RuntimeError):
        PluginManager(Registry()).load_folder(plugins / "spacers")
    assert str(plugins / "spacers" / name) not in sys.path


# -- E12's review, round 2 ---------------------------------------------------------------------------------------------


def test_an_entry_point_with_no_manifest_loads_as_before_once_its_package_is_read_and_one_importing_the_core_is_not(tmp_path, monkeypatch, caplog):
    """Major 2 of round 2: the entry-point half of the deprecated path had no test."""
    import importlib.metadata

    site = tmp_path / "site"
    (site / "oldpkg").mkdir(parents=True)
    (site / "oldpkg" / "__init__.py").write_text(OLD_ADDON, encoding="utf-8")
    (site / "badpkg").mkdir()
    (site / "badpkg" / "__init__.py").write_text(OLD_ADDON.replace("'old", "'bad"), encoding="utf-8")
    (site / "badpkg" / "deep.py").write_text("from jjcad.core import session\n", encoding="utf-8")
    (site / "clean_lone.py").write_text(OLD_ADDON.replace("'old", "'lone_old"), encoding="utf-8")
    monkeypatch.syspath_prepend(str(site))
    points = [
        importlib.metadata.EntryPoint(name=n, value=v, group="jjcad.plugins") for n, v in (("oldep", "oldpkg"), ("badep", "badpkg"), ("loneep", "clean_lone"))
    ]
    monkeypatch.setattr(importlib.metadata, "entry_points", lambda group=None: points if group == "jjcad.plugins" else [])
    manager = PluginManager(Registry())
    try:
        with caplog.at_level("WARNING", logger="jjcad.core.plugins"):
            loaded = manager.discover_entry_points()
        assert [(p.name, p.source, p.manifest) for p in loaded] == [("old", "entry_point", None), ("lone_old", "entry_point", None)]
        assert sorted(manager.deprecated) == ["loneep", "oldep"] and "badep" not in manager.deprecated
        assert manager.deprecated["oldep"] in [r.getMessage() for r in caplog.records]
        assert manager.refused == {
            "badep": "The add-on badep was not loaded: it imports jjcad.core (deep.py, line 1), and an add-on may import only jjcad.api (decision 122)"
        }
        assert "badpkg" not in sys.modules, "refused before anything of it was imported"
    finally:
        manager.unload_all()
        for name in ("oldpkg", "badpkg", "clean_lone"):
            sys.modules.pop(name, None)


def test_the_unclassed_refusal_and_a_failing_deactivate_still_take_the_add_on_back_whole(tmp_path, monkeypatch):
    """Notes of round 2: the unclassed command's refusal (item E4) never ran deactivate, and a deactivate that raises
    had no test."""
    import jjcad.core.plugins as plugins_module

    marker = tmp_path / "deactivated.txt"
    unclassed = (SPACERS / "__init__.py").read_text(encoding="utf-8").replace(
        'ctx.register_command_alias("HOME", "spacers.home_spindle")',
        'ctx.register_command_alias("HOME", "spacers.home_spindle")\n        ctx.register_command("spacers.bare", "Bare", lambda session: None, kind="ui")',
    ) + f"\n\nimport pathlib\n\nSpacersAddon.deactivate = lambda self, ctx: pathlib.Path({str(marker)!r}).write_text('ran')\n"
    manager = PluginManager(Registry())
    with pytest.raises(Exception, match="spacers.bare: it has no permission class"):
        manager.load_folder(plant(tmp_path / "a", source=unclassed) / "spacers")
    assert marker.read_text() == "ran" and manager.registry.owners() == set()
    raising = (SPACERS / "__init__.py").read_text(encoding="utf-8") + "\n\nSpacersAddon.deactivate = lambda self, ctx: 1 / 0\n"
    monkeypatch.setattr(plugins_module, "check_registered", lambda manifest, registry: (_ for _ in ()).throw(RuntimeError("a fault")))
    with pytest.raises(AddonError):
        manager.load_folder(plant(tmp_path / "b", source=raising) / "spacers")
    assert manager.registry.owners() == set() and manager.registry.commands() == []


def test_a_package_jj_cad_cannot_read_before_importing_it_or_a_manifest_that_is_a_folder_is_refused(tmp_path, monkeypatch):
    """Notes of round 2: a package inside a zip was read as having no manifest and its imports as none; an addon.json
    that is a folder was read as no manifest."""
    import importlib.metadata

    plugins = plant(tmp_path)
    (plugins / "spacers" / "addon.json").unlink()
    (plugins / "spacers" / "addon.json").mkdir()
    code, words = refusal(plugins)
    assert code == "plugin.manifest" and words.startswith("The add-on spacers was not loaded: its addon.json does not read as JSON")
    archive = tmp_path / "zipped.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("zpkg/__init__.py", "from jjcad.core import session\n")
    monkeypatch.syspath_prepend(str(archive))
    point = importlib.metadata.EntryPoint(name="zep", value="zpkg", group="jjcad.plugins")
    monkeypatch.setattr(importlib.metadata, "entry_points", lambda group=None: [point] if group == "jjcad.plugins" else [])
    manager = PluginManager(Registry())
    assert manager.discover_entry_points() == [] and "zpkg" not in sys.modules
    assert manager.refused["zep"].startswith("The add-on zep was not loaded: its entry point names zpkg, which is neither a package folder nor a module")


def test_from_api_2_an_add_on_with_no_manifest_is_refused_and_one_that_fails_to_load_is_not_listed_as_deprecated(tmp_path, monkeypatch):
    import jjcad.core.plugins as plugins_module

    plugins = tmp_path / "plugins"
    (plugins / "old").mkdir(parents=True)
    (plugins / "old" / "__init__.py").write_text(OLD_ADDON, encoding="utf-8")
    (plugins / "gone").mkdir()
    (plugins / "gone" / "__init__.py").write_text("raise RuntimeError('a fault at import')\n", encoding="utf-8")
    manager, _registry = load(plugins)
    try:
        assert list(manager.deprecated) == ["old"] and list(manager.refused) == [str(plugins / "gone")]
    finally:
        manager.unload_all()
    monkeypatch.setattr(plugins_module, "API_MAJOR", 2)
    manager = PluginManager(Registry())
    with pytest.raises(AddonError, match="^The add-on old was not loaded: its folder has no addon.json, which every add-on needs from API 2"):
        manager.load_folder(plugins / "old")
    assert manager.deprecated == {}


# -- the mutation step's survivors (every mutant of E12's core lines, decision 363) ------------------------------------


@pytest.mark.parametrize(
    ("expression", "words"),
    [
        ("MIT OR", "it ends where a licence is wanted"),
        ("(MIT", "a bracket is not closed"),
        ("AND MIT", "'AND' stands where a licence is wanted"),
        ("MIT GPL-3.0-only", "'GPL-3.0-only' follows a whole expression"),
    ],
)
def test_an_spdx_expression_that_does_not_read_says_where(expression, words):
    assert licence_problem(expression) == f"its license {expression!r} is not an SPDX expression: {words}"


@pytest.mark.parametrize(
    ("expression", "blockers"),
    [
        ("MIT AND (Apache-2.0 OR GPL-3.0-only)", []),  # a bracket after the first token
        ("GPL-2.0-only OR GPL-3.0-only", ["GPL-2.0-only", "GPL-3.0-only"]),  # no way round both
    ],
)
def test_brackets_anywhere_and_an_or_of_two_blockers(expression, blockers):
    assert in_process_blockers(expression) == blockers


def test_the_run_mode_sentence_names_every_licence_in_the_way():
    assert addons.run_mode_problem("x", "GPL-2.0-only AND AGPL-3.0-only", "in_process").startswith(
        "it is licensed GPL-2.0-only AND AGPL-3.0-only (GPL-2.0-only, AGPL-3.0-only is GPL or AGPL)"
    )
    assert "cannot tell that LicenseRef-A, LicenseRef-B is permissive" in addons.run_mode_problem("x", "LicenseRef-A AND LicenseRef-B", "in_process")


@pytest.mark.parametrize(
    ("classifier", "spdx_id"),
    [
        ("License :: OSI Approved :: MIT License", "MIT"),
        ("License :: OSI Approved :: MIT No Attribution License (MIT-0)", "MIT-0"),
        ("License :: OSI Approved :: BSD License", "BSD-3-Clause"),
        ("License :: OSI Approved :: Apache Software License", "Apache-2.0"),
        ("License :: OSI Approved :: ISC License (ISCL)", "ISC"),
        ("License :: OSI Approved :: Python Software Foundation License", "PSF-2.0"),
        ("License :: OSI Approved :: zlib/libpng License", "Zlib"),
        ("License :: OSI Approved :: Boost Software License 1.0 (BSL-1.0)", "BSL-1.0"),
        ("License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)", "MPL-2.0"),
        ("License :: OSI Approved :: The Unlicense (Unlicense)", "Unlicense"),
        ("License :: OSI Approved :: Universal Permissive License (UPL)", "UPL-1.0"),
        ("License :: CC0 1.0 Universal (CC0 1.0) Public Domain Dedication", "CC0-1.0"),
        ("License :: Public Domain", "CC0-1.0"),
        ("License :: OSI Approved :: GNU General Public License v2 (GPLv2)", "GPL-3.0-only"),
        ("License :: OSI Approved :: GNU Lesser General Public License v2 (LGPLv2)", "LGPL-3.0-only"),
        ("License :: OSI Approved :: European Union Public Licence 1.2 (EUPL 1.2)", "LicenseRef-European-Union-Public-Licence-1.2-EUPL-1.2"),
    ],
)
def test_each_classifier_reads_as_its_identifier(classifier, spdx_id):
    assert addons.classifier_licence(classifier) == spdx_id


def test_a_wheels_licence_field_and_its_several_classifiers(tmp_path):
    wheel = tmp_path / "w.whl"
    _wheel(
        wheel,
        "Metadata-Version: 2.1\nName: w\nVersion: 1\nClassifier: License :: OSI Approved :: MIT License\nClassifier: License :: OSI Approved :: BSD License\n",
    )
    assert addons.wheel_licence(wheel) == "MIT AND BSD-3-Clause"
    long = "LicenseRef-" + "a" * 69  # 80 characters: too long to be an identifier written in the License field
    _wheel(wheel, f"Metadata-Version: 2.1\nName: w\nVersion: 1\nLicense: {long}\n")
    assert len(long) == 80 and addons.wheel_licence(wheel) == ""


def test_the_manifests_sentences_whole(tmp_path):
    """Each refusal's whole sentence where the step found one asserted only in part."""
    assert addons.forbidden_imports(tmp_path) == []
    with pytest.raises(AddonError) as caught:
        addons.read_manifest(tmp_path / "nothing", label="bare")
    assert (
        str(caught.value)
        == "The add-on bare was not loaded: its folder has no addon.json, which every add-on needs (its id, version, API range, licence and permissions)"
    )
    cases = [
        (lambda d: (d.pop("license"), d.pop("run_mode")), "its addon.json has no license, run_mode"),
        (lambda d: d.update(colour=1, size=2), "its addon.json has colour, size, which are not among its fields (" + ", ".join(addons.FIELDS) + ")"),
        (lambda d: d.update(id="Spacers!"), "its id 'Spacers!' is not a name of small letters, digits and underscores starting with a letter"),
        (lambda d: d["permissions"].update(edit=""), "it declares the permission edit with no reason (a sentence saying what its commands of that class do)"),
        (
            lambda d: d["commands"]["spacers.add"].update(colour=1, size=2),
            "its help record for spacers.add has colour, size, which are not among its fields (" + ", ".join(HELP_FIELDS) + ")",
        ),
        (lambda d: d["commands"]["spacers.add"].update(one_liner=1, media=2), "its help record for spacers.add has one_liner, media that are not text"),
        (lambda d: d["commands"].clear(), "it registers spacers.add, spacers.home_spindle, which its manifest does not list under commands"),
    ]
    for index, (change, words) in enumerate(cases):
        code, sentence = refusal(plant(tmp_path / str(index), change))
        assert sentence == f"The add-on spacers was not loaded: {words}", sentence
    extra = {"one_liner": "Does nothing at all.", "when_to_use": "Never. It is not there.", "fusion_equivalent": "", "synonyms": []}
    code, sentence = refusal(plant(tmp_path / "x", lambda d: d["commands"].update({"spacers.a": extra, "spacers.b": extra})))
    assert sentence == "The add-on spacers was not loaded: its manifest lists spacers.a, spacers.b, which it does not register"
    name = "helper-1.0-py3-none-any.whl"
    plugins = plant(tmp_path / "w", lambda d: d.update(wheels=[name]))
    (plugins / "spacers" / name).write_bytes(b"not an archive")
    assert refusal(plugins)[1].startswith(f"The add-on spacers was not loaded: its bundled {name} does not read as a wheel (")
    _wheel(plugins / "spacers" / name, "Metadata-Version: 2.1\nName: helper\nVersion: 1.0\n")
    assert refusal(plugins)[1] == (
        f"The add-on spacers was not loaded: its bundled {name} names no licence JJ CAD can read, and in_process needs one that is permissive or LGPL (decision 196)"
    )


def test_two_forbidden_imports_are_counted_and_sorted_by_file_then_line(tmp_path):
    plugins = plant(tmp_path)
    (plugins / "spacers" / "a_late.py").write_text("\n\nimport jjcad.ui\n", encoding="utf-8")
    (plugins / "spacers" / "z_early.py").write_text("import jjcad.core\n", encoding="utf-8")
    assert addons.forbidden_imports(plugins / "spacers") == [("a_late.py", 3, "jjcad.ui"), ("z_early.py", 1, "jjcad.core")]
    assert refusal(plugins)[1] == (
        "The add-on spacers was not loaded: it imports jjcad.ui (a_late.py, line 3) (and 1 more), and an add-on may import only jjcad.api (decision 122)"
    )


def test_a_manifest_is_not_changed_after_it_is_read(tmp_path):
    import dataclasses

    manifest = addons.read_manifest(SPACERS)
    with pytest.raises(dataclasses.FrozenInstanceError):
        manifest.id = "other"  # type: ignore[misc]


def test_the_loaders_sources_and_module_names_and_a_folder_that_is_not_there(tmp_path):
    plugins = plant(tmp_path)
    manager = PluginManager(Registry())
    try:
        loaded = manager.load_path(plugins / "spacers" / "__init__.py")
        assert loaded is not None and loaded.source == "user" and loaded.module.__name__ == "jjcad_user_plugin_spacers"
        manager.unload("spacers")
        loaded = manager.load_folder(plugins / "spacers")
        assert loaded is not None and loaded.source == "user"
        manager.unload("spacers")
        module = sys.modules["jjcad_user_plugin_spacers"]
        assert manager.load_module(module).source == "module"
    finally:
        manager.unload_all()
    with pytest.raises(AddonError) as caught:
        manager.load_folder(tmp_path / "missing")
    assert str(caught.value) == "The add-on missing was not loaded: its source is neither a folder nor a file JJ CAD can read before importing it"


def test_a_dotted_entry_point_is_read_from_its_top_package_without_importing_it(tmp_path, monkeypatch):
    import importlib.metadata

    site, marker = tmp_path / "site", tmp_path / "imported.txt"
    (site / "deppkg").mkdir(parents=True)
    (site / "deppkg" / "__init__.py").write_text(f"import pathlib\npathlib.Path({str(marker)!r}).write_text('imported')\n", encoding="utf-8")
    (site / "deppkg" / "sub.py").write_text("from jjcad.core import session\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(site))
    point = importlib.metadata.EntryPoint(name="dotted", value="deppkg.sub", group="jjcad.plugins")
    monkeypatch.setattr(importlib.metadata, "entry_points", lambda group=None: [point] if group == "jjcad.plugins" else [])
    manager = PluginManager(Registry())
    assert manager.discover_entry_points() == [] and not marker.exists() and "deppkg" not in sys.modules
    assert (
        manager.refused["dotted"]
        == "The add-on dotted was not loaded: it imports jjcad.core (sub.py, line 1), and an add-on may import only jjcad.api (decision 122)"
    )


def test_an_entry_reached_through_a_junction_out_of_the_folder_is_refused(tmp_path):
    import _winapi

    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "entry.py").write_text((SPACERS / "__init__.py").read_text(encoding="utf-8"), encoding="utf-8")
    plugins = plant(tmp_path, lambda d: d.update(entry="linked/entry.py"))
    _winapi.CreateJunction(str(outside), str(plugins / "spacers" / "linked"))
    code, words = refusal(plugins)
    assert (code, words) == ("plugin.manifest", "The add-on spacers was not loaded: its entry 'linked/entry.py' is not a .py file inside its folder")
