"""The golden comparison, the machine profile and ``promote`` (Phase 2 chunk 6 item T2, ``docs/specs/phase-2-chunk-6.md``):
``tools/golden.py`` on RGB bytes made here, so no Qt and no screen."""

from __future__ import annotations

import importlib.util
import inspect
import json
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def load(name: str, path: Path | None = None):
    """A tool module loaded from its file (``tools/<name>.py``, or ``path``), entered in ``sys.modules`` first (KB B14)."""
    spec = importlib.util.spec_from_file_location(name, path or REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


golden = load("golden")
GREY = (40, 40, 40)


@pytest.fixture(autouse=True)
def own_folders(tmp_path, monkeypatch):
    """Every test here on folders of its own (decision 128, Q8): ``golden.PENDING`` and ``golden.SCREEN`` point under
    ``tmp_path``, so a call that drops its folder, or a body that reads the constant over its argument, never reaches
    the real ``golden_pending`` or ``tests/golden/screen``; they are not the folders the tests pass, so such a body
    still fails the test that passed its own."""
    monkeypatch.setattr(golden, "PENDING", tmp_path / "default_pending")
    monkeypatch.setattr(golden, "SCREEN", tmp_path / "default_screen")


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
    golden.review(root)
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


def test_promote_takes_only_the_picture_that_was_reviewed(tmp_path):
    """Review finding (T2 round 1): every run rewrites a candidate's after.png, so promote refuses a picture that changed
    since ``review`` recorded it (decision 115: Dwayne approves the pictures he saw) or was never reviewed."""
    root, screen = tmp_path / "golden_pending", tmp_path / "screen"
    _candidate(root, "part_home")
    with pytest.raises(SystemExit, match="part_home is not the one reviewed"):
        golden.promote(["part_home"], False, root, screen)  # never reviewed
    golden.review(root)
    (root / "part_home" / "after.png").write_bytes(b"png:a later run's picture")
    with pytest.raises(SystemExit, match="part_home is not the one reviewed"):
        golden.promote(["part_home"], False, root, screen)
    assert not screen.exists()
    golden.review(root)
    sha = golden.reviewed_shas(root)["part_home"]
    assert golden.promote(["part_home"], False, root, screen) == ["part_home"]
    assert (screen / "part_home.png").read_bytes() == b"png:a later run's picture"
    assert golden.promoted_lines(["part_home"], screen) == [f"  tests/golden/screen/part_home.png  sha256 {sha[:12]}"]  # the column Dwayne saw


def test_promote_through_the_command_line_prints_each_golden_with_its_reviewed_sha(tmp_path, capsys, monkeypatch):
    """T2's third review (decision 125): ``main`` gives promote's lines for the commit message, one per golden with the
    sha256 column ``REVIEW.md`` showed, after the rule that golden files change only on purpose. Decision 128 (Q8): it
    runs ``tools/golden.py`` from a copy at ``tmp_path/tools``, so the module's REPO, PENDING and SCREEN lie under
    ``tmp_path`` from the moment it loads: a ``main`` whose folders are bound at load, or that drops them on the way to
    ``promote``, still acts on the test's folders, and can never promote a real candidate into the tracked goldens."""
    (tmp_path / "tools").mkdir()
    shutil.copyfile(REPO / "tools" / "golden.py", tmp_path / "tools" / "golden.py")
    monkeypatch.setitem(sys.modules, "golden_copy", None)  # restored after the test; load() enters the copy
    copy = load("golden_copy", tmp_path / "tools" / "golden.py")
    root, screen = copy.PENDING, copy.SCREEN
    assert root.is_relative_to(tmp_path) and screen.is_relative_to(tmp_path), (root, screen)
    for name in ("part_home", "sketch_text"):
        _candidate(root, name)
    copy.review()  # not through main: its contact sheet would start a Qt application in this headless process
    shas = copy.reviewed_shas()
    capsys.readouterr()
    assert copy.main(["promote", "--all"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "promoted (golden files change only when the change is intended; say so in the commit message):",
        f"  tests/golden/screen/part_home.png  sha256 {shas['part_home'][:12]}",
        f"  tests/golden/screen/sketch_text.png  sha256 {shas['sketch_text'][:12]}",
    ]
    assert sorted(p.name for p in screen.iterdir()) == ["part_home.json", "part_home.png", "sketch_text.json", "sketch_text.png"]


def test_the_folder_defaults_are_read_when_the_call_is_made():
    """Decision 128 (Q8): a function given no folder reads PENDING and SCREEN as they are when it runs (here the
    autouse fixture's), never as they were when the module loaded. Checked through the two that only read."""
    _candidate(golden.PENDING, "defaults_view")  # a name no real view has, so the real folders can never match it
    assert [name for name, _info in golden.pending()] == ["defaults_view"]
    golden.SCREEN.mkdir()
    (golden.SCREEN / "defaults_view.png").write_bytes(b"png:the test's own golden")
    sha = golden.sha256(golden.SCREEN / "defaults_view.png")
    assert golden.promoted_lines(["defaults_view"]) == [f"  tests/golden/screen/defaults_view.png  sha256 {sha[:12]}"]


def test_every_folder_argument_defaults_to_none():
    """Decision 128 (Q8): every function of ``tools/golden.py`` that takes a ``root`` or a ``screen`` folder defaults it
    to None, read at call time, so the fixture above covers the ones that write as well as those that read."""
    taking = {}
    for name, fn in vars(golden).items():
        if inspect.isfunction(fn) and fn.__module__ == golden.__name__:
            folders = {p: v.default for p, v in inspect.signature(fn).parameters.items() if p in ("root", "screen")}
            if folders:
                taking[name] = folders
    assert {"pending", "promote", "promoted_lines", "discard", "reviewed_shas", "review", "contact_sheet", "main"} <= set(taking), sorted(taking)
    bound = {name: f for name, f in taking.items() if any(d is not None and d is not inspect.Parameter.empty for d in f.values())}
    assert not bound, f"a folder default bound when the module loads: {bound}"


def test_review_shows_why_a_golden_failed_on_its_size(tmp_path):
    root = tmp_path / "golden_pending"
    (root / "part_home").mkdir(parents=True)
    (root / "part_home" / "after.png").write_bytes(b"png")
    info = {
        "state": "FAIL",
        "figures": {"differing": 0, "percent": 0.0, "largest_cluster": 0, "size_mismatch": "the sizes differ: the golden is 10 x 10, the canvas 440 x 423"},
    }
    (root / "part_home" / "info.json").write_text(json.dumps(info), encoding="utf-8")
    assert "| `part_home` | FAIL | the sizes differ: the golden is 10 x 10, the canvas 440 x 423 |" in golden.review(root).read_text(encoding="utf-8")


def test_a_golden_test_runs_only_where_its_profile_matches_and_with_no_golden_never_on_a_software_renderer():
    """D1: deselected where the renderer, the screen size or the device pixel ratio differ, with a reason naming both
    renderers; with no approved golden yet, a software renderer (the runner's llvmpipe) deselects it."""
    nvidia = {"renderer": "NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2", "screen": [1366, 768], "device_pixel_ratio": 1.0}
    assert golden.runs_here(dict(nvidia), nvidia) == (
        True,
        "this machine's renderer 'NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2', the goldens' 'NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2' ()",
    )
    ok, why = golden.runs_here(dict(nvidia), dict(nvidia, renderer="Intel(R) UHD Graphics 630"))
    assert not ok and "Intel(R) UHD Graphics 630" in why and "NVIDIA" in why
    assert not golden.runs_here(dict(nvidia), dict(nvidia, device_pixel_ratio=1.25))[0]
    assert not golden.runs_here(dict(nvidia), dict(nvidia, screen=[1024, 768]))[0]
    ok, why = golden.runs_here(None, dict(nvidia, renderer="llvmpipe (LLVM 20.1.8, 256 bits)"))
    assert not ok and "llvmpipe" in why and "software renderer" in why
    assert golden.runs_here(None, nvidia) == (True, "")


def test_review_of_the_hands_on_views_names_handson_in_its_approval_line(tmp_path):
    """T3's first review, finding 13: ``review --handson`` writes a REVIEW.md whose approval line takes ``--handson``,
    since ``promote`` without it finds no hands-on candidate."""
    root = tmp_path / "golden_pending" / "handson"
    _candidate(root, "p2c5.step_00_sketch")
    text = golden.review(root, handson=True).read_text(encoding="utf-8")
    assert "`python tools/golden.py promote --handson <name> ...`" in text and "contact_sheet_<chunk>.png" in text, text[:600]
    assert "`python tools/golden.py promote <name> ...`" in golden.review(tmp_path / "golden_pending").read_text(encoding="utf-8")


def test_review_writes_one_row_per_pending_golden_with_its_reading(tmp_path):
    root = tmp_path / "golden_pending"
    _candidate(root, "part_home")
    (root / "part_home" / "reading.txt").write_text("The part at home, shaded with edges.", encoding="utf-8")
    text = golden.review(root).read_text(encoding="utf-8")
    sha = golden.sha256(root / "part_home" / "after.png")
    assert f"| `part_home` | NEW-VIEW | new | [after](part_home/after.png) | The part at home, shaded with edges. | `{sha[:12]}` |" in text
    assert golden.reviewed_shas(root) == {"part_home": sha}
