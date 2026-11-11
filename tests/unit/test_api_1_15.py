"""Plugin API 1.15 (Phase 2 chunk 6b item N26, backlog P33, decision 270): Fusion's five units and the default unit."""

from __future__ import annotations

import jjcad.api as api
from jjcad.core.registry import Registry


def test_the_version_is_1_15_and_names_the_units_and_the_default_unit():
    major, minor, _patch = (int(p) for p in api.API_VERSION.split("."))
    assert (major, minor) >= (1, 15)
    assert "1.15.0" in api.__doc__ and "default_design_unit" in api.__doc__
    assert [unit.name for unit in api.Unit] == ["MM", "INCH", "CM", "M", "FT"]
    assert api.to_mm(1.0, api.Unit.FT) == 304.8 and api.to_mm(1.0, api.Unit.CM) == 10.0 and api.to_mm(1.0, api.Unit.M) == 1000.0


def test_an_add_on_reads_the_unit_new_designs_start_in(tmp_path, monkeypatch):
    monkeypatch.setenv("JJCAD_DATA_DIR", str(tmp_path))
    session = api.Session(Registry())
    assert session.default_design_unit() is api.Unit.MM
    session.preferences.set("default_design_unit", "ft")
    assert session.default_design_unit() is api.Unit.FT
