"""The golden comparison, the machine profile and ``promote`` (Phase 2 chunk 6 item T2, ``docs/specs/phase-2-chunk-6.md``):
``tools/golden.py`` on RGB bytes made here, so no Qt and no screen."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def load(name: str):
    """A tool module loaded from its file, entered in ``sys.modules`` first (KB B14)."""
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


golden = load("golden")
GREY = (40, 40, 40)


def image(width: int, height: int, changes: dict | None = None) -> bytearray:
    """A flat grey image with ``changes`` {(x, y): (r, g, b)}."""
    data = bytearray(bytes(GREY) * (width * height))
    for (x, y), rgb in (changes or {}).items():
        k = 3 * (y * width + x)
        data[k : k + 3] = bytes(rgb)
    return data


def test_identical_images_pass():
    a = image(60, 40)
    result = golden.compare(a, bytes(a), 60, 40)
    assert result.ok and result.differing == 0 and result.largest_cluster == 0


def test_a_channel_off_by_17_counts_at_t_16_and_one_off_by_16_does_not():
    a = image(60, 40)
    off_16 = image(60, 40, {(5, 5): (GREY[0] + 16, GREY[1], GREY[2])})
    off_17 = image(60, 40, {(5, 5): (GREY[0], GREY[1], GREY[2] + 17)})
    assert golden.compare(a, off_16, 60, 40, threshold=16).differing == 0
    assert golden.compare(a, off_17, 60, 40, threshold=16).differing == 1


def test_scattered_differences_over_p_fail_on_the_percentage():
    width, height = 100, 100  # 0.2 % of 10,000 pixels is 20, scattered so no cluster passes 1
    changes = {(x, y): (255, 255, 255) for x, y in [(i * 5 % 100, (i * 5 // 100) * 5) for i in range(20)]}
    result = golden.compare(image(width, height), image(width, height, changes), width, height)
    assert result.differing == 20 and result.largest_cluster == 1
    assert not result.ok and "over P = 0.1 %" in result.reason()


def test_a_50_pixel_cluster_at_0_02_per_cent_fails_on_the_cluster_rule():
    width, height = 500, 500  # 50 of 250,000 pixels is 0.02 %, under P, but one cluster of 50 passes A = 40
    changes = {(100 + i % 10, 200 + i // 10): (255, 0, 0) for i in range(50)}
    result = golden.compare(image(width, height), image(width, height, changes), width, height)
    assert result.differing == 50 and result.percent == pytest.approx(0.02) and result.largest_cluster == 50
    assert not result.ok and "a cluster of 50 differing pixels" in result.reason()


def test_a_mask_hides_a_difference():
    width, height = 60, 40
    changes = {(10 + i % 8, 10 + i // 8): (255, 255, 255) for i in range(48)}  # a 48-pixel block, over A
    a, b = image(width, height), image(width, height, changes)
    assert not golden.compare(a, b, width, height).ok
    masked = golden.compare(a, b, width, height, masks=[(10, 10, 8, 6)])
    assert masked.ok and masked.differing == 0 and masked.masked == 48


def test_the_diff_marks_exactly_the_differing_pixels_in_magenta_over_a_dimmed_copy():
    width, height = 20, 10
    changes = {(3, 4): (200, 200, 200), (15, 9): (0, 0, 0)}
    after = image(width, height, changes)
    result = golden.compare(image(width, height), after, width, height)
    diff = golden.diff_image(bytes(after), result)
    magenta = {(i % width, i // width) for i in range(width * height) if diff[3 * i : 3 * i + 3] == bytes(golden.DIFF_COLOUR)}
    assert magenta == set(changes)
    assert diff[0:3] == bytes(c // 3 for c in GREY)


def test_the_profile_matches_on_renderer_screen_and_ratio_and_names_a_version_change():
    here = {
        "renderer": "NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2",
        "screen": [1366, 768],
        "device_pixel_ratio": 1.0,
        "qt": "6.10.1",
        "gl_version": "4.6.0 NVIDIA 581.57",
    }
    assert golden.profile_match(dict(here), here) == (True, "")
    ok, why = golden.profile_match(dict(here, renderer="llvmpipe (LLVM 20.1.8, 256 bits)"), here)
    assert not ok and "llvmpipe" in why and "NVIDIA" in why
    assert not golden.profile_match(dict(here, screen=[1920, 1080]), here)[0]
    assert golden.version_changes(dict(here, gl_version="4.6.0 NVIDIA 576.02"), here) == "gl_version 4.6.0 NVIDIA 576.02 at approval, 4.6.0 NVIDIA 581.57 now"


def _candidate(root: Path, name: str) -> None:
    (root / name).mkdir(parents=True)
    (root / name / "after.png").write_bytes(b"png:" + name.encode())
    (root / name / "info.json").write_text(json.dumps({"state": "NEW-VIEW", "profile": {"renderer": "R"}, "settings": {"T": 16}}), encoding="utf-8")


def test_promote_copies_only_the_approved_names_and_never_runs_without_one(tmp_path):
    root, screen = tmp_path / "golden_pending", tmp_path / "screen"
    for name in ("part_home", "sketch_text"):
        _candidate(root, name)
    with pytest.raises(SystemExit, match="nothing was promoted"):
        golden.promote([], False, root, screen)
    assert not screen.exists()
    with pytest.raises(SystemExit, match="no candidate in golden_pending for: missing_view"):
        golden.promote(["part_home", "missing_view"], False, root, screen)
    assert not screen.exists()
    assert golden.promote(["part_home"], False, root, screen, today="2026-10-30") == ["part_home"]
    assert sorted(p.name for p in screen.iterdir()) == ["part_home.json", "part_home.png"]
    profile = json.loads((screen / "part_home.json").read_text(encoding="utf-8"))
    assert profile["renderer"] == "R" and profile["approved"] == "2026-10-30" and profile["sha256"] == golden.sha256(screen / "part_home.png")
    assert [n for n, _i in golden.pending(root)] == ["sketch_text"]


def test_review_writes_one_row_per_pending_golden_with_its_reading(tmp_path):
    root = tmp_path / "golden_pending"
    _candidate(root, "part_home")
    (root / "part_home" / "reading.txt").write_text("The part at home, shaded with edges.", encoding="utf-8")
    text = golden.review(root).read_text(encoding="utf-8")
    assert "| `part_home` | NEW-VIEW | new | [after](part_home/after.png) | The part at home, shaded with edges. |" in text
