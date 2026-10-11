"""Thumbnail plumbing without a viewer: the placeholder is written, a given
PNG is stored as is, and ``read_thumbnail`` gets it back."""

from __future__ import annotations

from jjcad.core import fileformat, thumbnail
from jjcad.core.document import Document


def test_placeholder_is_written_and_recognised(tmp_path, registry):
    path = fileformat.save(Document(), tmp_path / "empty.jjcad")
    png = fileformat.read_thumbnail(path)
    assert png is not None and thumbnail.is_placeholder(png)
    assert not thumbnail.is_placeholder(b"\x89PNG\r\n\x1a\nnot really")
    assert not thumbnail.is_placeholder(b"")


def test_given_thumbnail_is_stored_unchanged(tmp_path, registry):
    png = thumbnail.placeholder_png(thumbnail.THUMBNAIL_SIZE, (10, 20, 30))
    path = fileformat.save(Document(), tmp_path / "thumb.jjcad", thumbnail=png)
    assert fileformat.read_thumbnail(path) == png
    assert not thumbnail.is_placeholder(png)  # different colour from the placeholder


def test_read_thumbnail_tolerates_bad_files(tmp_path):
    assert fileformat.read_thumbnail(tmp_path / "missing.jjcad") is None
    bad = tmp_path / "bad.jjcad"
    bad.write_bytes(b"not a zip")
    assert fileformat.read_thumbnail(bad) is None
