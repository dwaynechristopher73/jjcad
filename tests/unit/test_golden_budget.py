"""The golden images' repository budget (Phase 2 chunk 6 item T2): ``tests/golden/screen/`` at most 3 MB in all and
200 KB a file, so approved goldens cannot bloat the repository's history."""

from __future__ import annotations

from pathlib import Path

SCREEN = Path(__file__).resolve().parents[2] / "tests" / "golden" / "screen"
TOTAL_LIMIT = 3 * 1024 * 1024
FILE_LIMIT = 200 * 1024


def test_the_approved_goldens_stay_within_3_mb_and_200_kb_a_file():
    files = [p for p in SCREEN.rglob("*") if p.is_file()] if SCREEN.is_dir() else []
    big = [f"{p.name} ({p.stat().st_size} bytes)" for p in files if p.stat().st_size > FILE_LIMIT]
    assert not big, f"a golden file over 200 KB: {', '.join(big)}"
    total = sum(p.stat().st_size for p in files)
    assert total <= TOTAL_LIMIT, f"tests/golden/screen holds {total} bytes, over 3 MB"
