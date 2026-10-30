"""The approved goldens' profiles (Phase 2 chunk 6 item T2; decision 128, Q9): ``promote`` is the only writer of
``tests/golden/screen`` (D3), so every golden PNG there has its profile JSON, every profile its PNG, and each PNG is
the picture its profile's sha256 recorded at approval. A picture copied over a golden outside ``promote`` (an
``after.png`` put there to quiet a failure) or a PNG with no profile fails here, in every headless run, every quick
gate (the smoke set) and on the runner, even when a golden test has passed against it."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

SCREEN = Path(__file__).resolve().parents[2] / "tests" / "golden" / "screen"


def test_every_golden_png_has_its_profile_and_is_the_picture_its_sha256_recorded():
    pngs = {p.stem: p for p in SCREEN.glob("*.png")}
    profiles = {p.stem: p for p in SCREEN.glob("*.json")}
    assert pngs, f"no golden PNG in {SCREEN}: the folder moved, or every golden is gone"
    no_profile = sorted(set(pngs) - set(profiles))
    assert not no_profile, f"a golden PNG with no profile JSON (not written by promote): {', '.join(no_profile)}"
    no_png = sorted(set(profiles) - set(pngs))
    assert not no_png, f"a profile JSON whose golden PNG is missing: {', '.join(no_png)}"
    changed = []
    for name, png in sorted(pngs.items()):
        recorded = json.loads(profiles[name].read_text(encoding="utf-8")).get("sha256")
        actual = hashlib.sha256(png.read_bytes()).hexdigest()
        if actual != recorded:
            changed.append(f"{name}.png (sha256 {actual[:12]}, its profile records {str(recorded)[:12]})")
    assert not changed, f"a golden that is not the picture approved (changed outside promote): {'; '.join(changed)}"
