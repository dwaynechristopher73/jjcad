"""The help records (Phase 2.5 item E17, decision 238): every command carries one, the gate fails a command without
one, and the record is in the registry's export with the command's key and its Learn-more link, whose entry the KB
generator writes."""

from __future__ import annotations

import json
import math
import pkgutil
import re
from pathlib import Path

import pytest

import jjcad.plugins
from jjcad.api import PluginContext, help_table, registry_json
from jjcad.core.preferences import SCHEMA_VERSION, Preferences
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import HELP_PAGE, Registry

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def registry():
    """The built-in plugins on a registry of their own, as a launch loads them: every one of them, so a plugin that
    failed to load cannot leave its commands out of the record tests unseen (S150's note)."""
    registry = Registry()
    manager = PluginManager(registry)
    loaded = manager.discover_builtin()
    packages = sorted(info.name for info in pkgutil.iter_modules(jjcad.plugins.__path__) if info.ispkg)
    assert len(loaded) == len(packages), f"{len(loaded)} of the {len(packages)} built-in plugins loaded: {packages}"
    yield registry
    manager.unload_all()


def planted(help_rows: dict | None = None) -> Registry:
    registry = Registry()
    ctx = PluginContext(registry, "planted")
    ctx.register_command("planted.command", "Planted", lambda session: None, permission="edit", kind="operation", needs=("design",))
    if help_rows is not None:
        ctx.describe_commands(help_rows)
    return registry


def test_a_command_without_a_help_record_fails_the_gate_and_every_built_in_command_has_one(registry):
    assert registry.help_problems() == [], "a built-in command's help record is missing or wrong"
    assert planted().help_problems() == ["planted.command: it has no help record (decision 238: a one-liner and two or three sentences on when to use it)"]
    assert planted().validate() == [], "a command with no help still runs: its record is whole"
    wrong = help_table({"planted.command": ("Plants one. Then another.", "One sentence only.", "", ("a phrase far too long to be a word",))})
    assert planted(wrong).help_problems() == [
        "planted.command: its one-liner is not one sentence of at most 120 characters ending in a full stop: 'Plants one. Then another.'",
        "planted.command: its when-to-use has 1 sentence, not two or three",
        "planted.command: its synonyms are not a list of short words: ('a phrase far too long to be a word',)",
    ]
    assert planted({"planted.command": {"help": "Plants a seed."}}).help_problems() == [
        "planted.command: its help record is not a table of one_liner, when_to_use, media, fusion_equivalent, synonyms"
    ]  # the mutation step's survivors on E17's lines (registry.py:256, 260, 272)
    blank = {"planted.command": {"help": {"one_liner": " ", "when_to_use": "Use it in spring. It grows by summer.", "media": 3}}}
    assert planted(blank).help_problems() == ["planted.command: its help record has no one-liner", "planted.command: its help record's media is not text"]
    whole = help_table({"planted.command": ("Plants a seed.", "Use it in spring. It grows by summer.", "", ("sow",))})
    assert planted(whole).help_problems() == []


def test_the_help_record_is_in_the_registry_s_export_with_its_key_and_its_learn_more_entry(registry):
    export = registry_json(registry)
    assert Registry.check_export(export) == []
    records = {command["id"]: command["help"] for command in export["commands"]}
    line = records["sketch.line"]
    assert line["shortcut"] == "L" and line["kb_link"] == f"{HELP_PAGE}#cmd-sketch-line" and line["fusion_equivalent"] == "Line", line
    assert line["one_liner"] and line["when_to_use"] and "segment" in line["synonyms"], line
    assert all(set(record) == {"one_liner", "when_to_use", "shortcut", "media", "kb_link", "fusion_equivalent", "synonyms"} for record in records.values())
    page = (REPO / HELP_PAGE).read_text(encoding="utf-8")
    missing = [command_id for command_id, record in records.items() if f'<a id="{record["kb_link"].split("#")[1]}"></a>' not in page]
    assert not missing, f"the Learn-more page has no entry for {missing[:5]} (run tools/kb_gen.py)"


def test_a_key_a_when_to_use_names_is_the_command_s_own_shortcut(registry):
    """The view commands' when-to-use name their key in words written by hand (S150's note): each such key is the one
    the command is bound to, so a changed shortcut cannot leave its card naming the old one."""
    named = {}
    for command in registry_json(registry)["commands"]:
        record = command["help"]
        for key in re.findall(r"\b[Tt]he key (\S+?)(?=[\s.,;])", record["when_to_use"]):
            named[command["id"]] = key
            assert key == record["shortcut"], f"{command['id']}'s when-to-use names the key {key}, its shortcut is {record['shortcut']!r}"
    print(f"\nkeys named in a when-to-use: {len(named)} ({', '.join(f'{c} {k}' for c, k in sorted(named.items()))})")
    assert len(named) >= 7, named  # the six sides and Home at the least


def test_a_hand_edited_tooltip_delay_outside_its_range_or_not_a_number_is_not_used(tmp_path):
    """S150's note: a delay of 1e7 seconds overflowed the card's timer and NaN raised; such a value is not read."""
    path = tmp_path / "preferences.json"
    path.write_text(json.dumps({"schema_version": SCHEMA_VERSION, "tooltip_delay_s": 1e7, "second_level_tooltip_delay_s": math.nan}), encoding="utf-8")
    preferences = Preferences(path)
    assert preferences.get("tooltip_delay_s") == 0.5 and preferences.get("second_level_tooltip_delay_s") == 1.5, preferences.to_dict()
    path.write_text(json.dumps({"schema_version": SCHEMA_VERSION, "tooltip_delay_s": 10.0, "second_level_tooltip_delay_s": 0.0}), encoding="utf-8")
    preferences = Preferences(path)
    assert preferences.get("tooltip_delay_s") == 10.0 and preferences.get("second_level_tooltip_delay_s") == 0.0, "a delay at an end of its range is used"
