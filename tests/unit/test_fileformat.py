import json
import zipfile

import pytest

from jjcad.core import fileformat
from jjcad.core.commands import AddFeature
from jjcad.core.document import Document
from jjcad.core.units import Unit
from jjcad.kernel import topo
from jjcad.plugins.solid.features import FilletFeature


def test_empty_document_saves_and_reloads_identically(registry, tmp_path):
    doc = Document()
    doc.display_unit = Unit.INCH
    path = fileformat.save(doc, tmp_path / "empty.jjcad")
    first = path.read_bytes()

    loaded = fileformat.load(path)
    assert loaded.serialize() == doc.serialize()
    assert loaded.display_unit == Unit.INCH
    assert loaded.created == doc.created
    assert loaded.features == []
    assert loaded.bodies == {}
    assert loaded.path == str(path)

    # Save the reloaded document again: byte-identical.
    second = fileformat.save(loaded, tmp_path / "empty2.jjcad").read_bytes()
    assert second == first


def test_file_layout(registry, tmp_path, box_doc):
    doc, _ = box_doc
    path = fileformat.save(doc, tmp_path / "box.jjcad")
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        manifest = json.loads(zf.read("manifest.json"))
        assert zf.read("thumbnail.png").startswith(b"\x89PNG")
    assert names == ["manifest.json", "history.json", "bodies/Body1.brep", "thumbnail.png"]
    assert manifest["schema_version"] == fileformat.SCHEMA_VERSION
    assert manifest["bodies"] == ["Body1"]
    assert manifest["settings"]["display_unit"] == "mm"


def test_box_with_fillet_round_trip_keeps_names_and_geometry(registry, tmp_path, box_doc):
    doc, undo = box_doc
    undo.push(AddFeature(doc, FilletFeature("Fillet1", {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": 2})))
    path = fileformat.save(doc, tmp_path / "fillet.jjcad")

    loaded = fileformat.load(path)
    assert loaded.serialize() == doc.serialize()
    assert set(loaded.bodies["Body1"].names.ids()) == set(doc.bodies["Body1"].names.ids())
    assert topo.volume(loaded.bodies["Body1"].shape) == pytest.approx(topo.volume(doc.bodies["Body1"].shape))

    # Saving the reloaded document is byte-identical to the original file.
    assert fileformat.save(loaded, tmp_path / "fillet2.jjcad").read_bytes() == path.read_bytes()


def test_load_from_brep_cache_without_regenerating(registry, tmp_path, box_doc):
    doc, _ = box_doc
    path = fileformat.save(doc, tmp_path / "box.jjcad")
    loaded = fileformat.load(path, regenerate=False)
    assert topo.volume(loaded.bodies["Body1"].shape) == pytest.approx(8000)
    assert len(loaded.bodies["Body1"].names) == 0  # cache only, no naming until regen


def test_bad_files_raise_file_format_error(registry, tmp_path):
    junk = tmp_path / "junk.jjcad"
    junk.write_bytes(b"not a zip")
    with pytest.raises(fileformat.FileFormatError, match="not a .jjcad"):
        fileformat.load(junk)

    incomplete = tmp_path / "incomplete.jjcad"
    with zipfile.ZipFile(incomplete, "w") as zf:
        zf.writestr("manifest.json", "{}")
    with pytest.raises(fileformat.FileFormatError, match="missing"):
        fileformat.load(incomplete)


def test_newer_schema_is_refused(registry, tmp_path):
    path = tmp_path / "future.jjcad"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("manifest.json", json.dumps({"schema_version": fileformat.SCHEMA_VERSION + 1}))
        zf.writestr("history.json", json.dumps({"features": [], "parameters": {}}))
    with pytest.raises(fileformat.FileFormatError, match="newer"):
        fileformat.load(path)


def test_save_is_atomic(registry, tmp_path, box_doc):
    doc, _ = box_doc
    path = fileformat.save(doc, tmp_path / "a.jjcad")
    assert not list(tmp_path.glob("*.tmp"))
    assert path.exists()
