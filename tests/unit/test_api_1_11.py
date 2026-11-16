"""Plugin API 1.11 (Phase 2 chunk 6 item T1): the state dump through ``jjcad.api``."""

from __future__ import annotations

import jjcad
import jjcad.api as api
from jjcad.core.registry import Registry


def test_the_version_is_1_11_and_the_state_dump_is_exported():
    assert api.API_VERSION == "1.24.0" and api.API_MAJOR == 1
    assert {"state_dump", "STATE_SCHEMA"} <= set(api.__all__)
    assert api.STATE_SCHEMA == "jjcad.state/1"
    assert "1.11.0" in api.__doc__ and "state_dump" in api.__doc__


def test_the_api_s_dump_names_the_app_and_the_api():
    dump = api.state_dump(api.Session(Registry()))
    assert dump["schema"] == api.STATE_SCHEMA
    assert dump["app"] == {"version": jjcad.__version__, "api": "1.24.0"}
    assert dump["mode"] == "model" and dump["undo"]["depth"] == 0 and dump["sketch"] is None
