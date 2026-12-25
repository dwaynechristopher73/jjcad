"""User preferences: ``<app data>/preferences.json`` beside ``layout.json``.

Schema 1 holds the sketch preferences of the Fusion reference (section 13):
``auto_look_at_sketch`` (default on, U1) and, from Phase 2 chunk 3,
``edit_dimension_when_created`` (default on, U31: the value box opens when
a dimension is placed) and, from chunk 4, ``show_command_line`` (default
off: the View menu's Command line strip), and from chunk 6b (item N20) Grid Settings' ``grid_mode``,
``grid_major_mm`` and ``grid_subdivisions``. A key missing from the file takes its default, so
adding a key needs no schema bump. Writes are atomic (a temporary file
beside the target, then ``os.replace``), reads tolerate a missing, corrupt
or foreign-version file by falling back to the defaults (logged), so a bad
file never stops the app; a write that fails is logged and its reason kept in
``save_error`` for the dialog that asked (chunk 6b item N26's review). A run that is not the person's own (the MCP
server's, item E8d) reads the file and never writes it: ``held`` says why, and is ``save_error`` after each set. No Qt
here: ``Session.preferences`` is core.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any

from jjcad.core.logging_setup import app_data_dir

log = logging.getLogger(__name__)

PREFERENCES_FILE = "preferences.json"
SCHEMA_VERSION = 1
DEFAULTS: dict[str, Any] = {
    "auto_look_at_sketch": True,
    "edit_dimension_when_created": True,
    "show_command_line": False,  # the command line strip (chunk 4 item 13, answer 6: hidden until turned on)
    # Grid Settings (reference 2.2; chunk 6b item N20, Confirm row U101): Adaptive by default; Fixed's major spacing and subdivisions
    "grid_mode": "adaptive",
    "grid_major_mm": 10.0,
    "grid_subdivisions": 5,
    # the unit a new design starts in (chunk 6b item N26, backlog P33): Change Active Units' Set as Default writes it
    "default_design_unit": "mm",
    # the tooltip card (Phase 2.5 item E17): Fusion's one switch (decision 239, Confirm row U117) and Inventor's second
    # stage and two delays (decision 302), their defaults decision 239's (Confirm row U116)
    "show_tooltips": True,
    "tooltip_delay_s": 0.5,
    "show_second_level_tooltips": True,
    "second_level_tooltip_delay_s": 1.5,
    # the minutes between recovery copies of unsaved work (item E13, Confirm row U121): 5 is Fusion's default
    "recovery_minutes": 5,
}
TOOLTIP_DELAY_RANGE_S = (0.0, 10.0)  # what Preferences takes for either delay (S149: no Autodesk page states a range)
# "Valid values are from 5 through 120." (Autodesk's API, GeneralPreferences.automaticRecoveryBackupInterval, read 2026-11-24)
RECOVERY_RANGE_MIN = (5, 120)
# a saved value outside its range is not used (a hand-edited 1e7 overflowed the card's timer, NaN raised; S150's note)
RANGES: dict[str, tuple[float, float]] = {
    "tooltip_delay_s": TOOLTIP_DELAY_RANGE_S,
    "second_level_tooltip_delay_s": TOOLTIP_DELAY_RANGE_S,
    "recovery_minutes": RECOVERY_RANGE_MIN,
}


def outside_range(key: str, value: Any) -> bool:
    """Whether ``value`` lies outside the preference's range (NaN lies outside every range)."""
    bounds = RANGES.get(key)
    return bounds is not None and not bounds[0] <= value <= bounds[1]


def preferences_path() -> Path:
    return app_data_dir() / PREFERENCES_FILE


def write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


class Preferences:
    def __init__(self, path: Path | None = None, held: str = "") -> None:
        self.path = Path(path) if path is not None else None
        self.held = held  # why this run never writes the file (what is set holds for the run); "" where it does
        self.values: dict[str, Any] = dict(DEFAULTS)
        self.problem: str = ""  # why the saved file was not used, if it was not
        self.save_error: str = ""  # why the last write did not reach the file; "" once one does
        if self.path is not None:
            self._read()

    @classmethod
    def load(cls, held: str = "") -> Preferences:
        return cls(preferences_path(), held)

    def _read(self) -> None:
        assert self.path is not None
        if not self.path.is_file():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            self.problem = f"{self.path.name} could not be read, default preferences used ({exc})"
            log.warning(self.problem)
            return
        if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
            self.problem = f"{self.path.name} has schema {data.get('schema_version') if isinstance(data, dict) else '?'}, not {SCHEMA_VERSION}; default preferences used"
            log.warning(self.problem)
            return
        for key, default in DEFAULTS.items():
            value = data.get(key, default)
            if type(value) is not type(default):
                log.warning("Preference %s has a %s, not a %s; default kept", key, type(value).__name__, type(default).__name__)
                continue
            if outside_range(key, value):
                log.warning("Preference %s is %r, outside %g to %g; default kept", key, value, *RANGES[key])
                continue
            self.values[key] = value

    def get(self, key: str) -> Any:
        if key not in DEFAULTS:
            raise KeyError(f"Unknown preference {key!r}")
        return self.values[key]

    def set(self, key: str, value: Any) -> None:
        if key not in DEFAULTS:
            raise KeyError(f"Unknown preference {key!r}")
        if type(value) is not type(DEFAULTS[key]):
            raise TypeError(f"Preference {key} takes a {type(DEFAULTS[key]).__name__}, not {type(value).__name__}")
        self.values[key] = value
        self.save()

    def save(self) -> Path | None:
        if self.path is None:
            return None
        if self.held:
            self.save_error = self.held
            return None
        try:
            write_json_atomic(self.path, {"schema_version": SCHEMA_VERSION, **self.values})
        except OSError as exc:
            log.warning("Could not save preferences to %s: %s", self.path, exc)
            self.save_error = f"{self.path.name} could not be written ({exc.strerror or exc})"
            return None
        self.save_error = ""
        return self.path

    def to_dict(self) -> dict[str, Any]:
        return dict(self.values)
