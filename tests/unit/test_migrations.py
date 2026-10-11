"""The migration chain. Schema version 1 has no predecessors, so this test
exercises the machinery with a stand-in version 0 and a sample file, which is
the pattern every future bump must follow (rule 6)."""

import json
import zipfile

import pytest

from jjcad.core import fileformat


def _write_file(path, manifest, history):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("history.json", json.dumps(history))
    return path


def test_current_schema_needs_no_migration():
    manifest, history = fileformat.migrate({"schema_version": fileformat.SCHEMA_VERSION}, {"x": 1})
    assert manifest["schema_version"] == fileformat.SCHEMA_VERSION
    assert history == {"x": 1}


def test_missing_migration_is_an_error():
    with pytest.raises(fileformat.FileFormatError, match="No migration"):
        fileformat.migrate({"schema_version": 0}, {})


def test_migration_chain_opens_older_sample(registry, tmp_path, monkeypatch):
    # Pretend version 0 stored the feature list under "steps" with bare dicts.
    def migrate_v0_to_v1(manifest, history):
        history = dict(history)
        history["features"] = history.pop("steps", [])
        history.setdefault("parameters", {})
        return manifest, history

    monkeypatch.setitem(fileformat.MIGRATIONS, 0, migrate_v0_to_v1)
    sample = _write_file(
        tmp_path / "v0.jjcad",
        {"schema_version": 0, "settings": {"display_unit": "in"}},
        {"steps": [{"type": "Box", "name": "Box1", "params": {"length": 1, "width": 2, "height": 3}}]},
    )
    doc = fileformat.load(sample)
    assert [f.name for f in doc.features] == ["Box1"]
    assert doc.display_unit.value == "in"
    assert "Body1" in doc.bodies
