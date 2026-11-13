"""The hands-on scripts' reports and goldens (Phase 2 chunk 6 item T3, ``docs/specs/phase-2-chunk-6.md``): a chunk's
Views section lists only the FAIL and NEW-VIEW views and totals them (D4); the combined report of ``--all`` adds each
chunk's totals (D6); ``tools/handson/uia.py`` loads no pywinauto input module (it reads, never sends input); and a
hands-on view is NEW-VIEW, then PASS once promoted, then FAIL with its before, after and diff, by T2's rule, the
approved folder checked against the committed manifest. Headless: no app, no screen."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

from handson import report, views  # noqa: E402

VIEWS = [
    {"name": "p2c5.step_00_sketch", "state": "PASS", "figures": {}, "reason": ""},
    {"name": "p2c5.step_01_line", "state": "FAIL", "figures": {}, "reason": "300 pixels differ"},
    {"name": "p2c5.step_02_arc", "state": "NEW-VIEW", "figures": {}, "reason": "no approved golden"},
    {"name": "p2c5.step_03_trim", "state": "PASS", "figures": {}, "reason": ""},
]


def test_the_views_section_lists_only_the_fail_and_new_view_views_and_totals_them():
    lines = report.views_section(VIEWS)
    assert "Views: 2 PASS, 1 FAIL, 1 NEW-VIEW" in lines
    listed = [line for line in lines if line.startswith("- ")]
    assert len(listed) == 2 and "p2c5.step_01_line" in listed[0] and "[diff]" in listed[0] and "p2c5.step_02_arc" in listed[1], listed
    assert not any("step_00_sketch" in line or "step_03_trim" in line for line in lines), "a PASS view was listed"


def test_a_views_section_with_no_view_says_none_was_taken():
    """T3's second review, finding 9: a chunk stopped at its start took no view; its section does not claim a match."""
    lines = report.views_section([])
    assert "No view was taken." in lines and "Every view matches its hands-on golden." not in lines


def test_the_views_section_names_each_view_no_golden_can_hold_with_its_reason():
    """T3's first review, finding 12: a view left out of the comparison (a native file dialog) is listed, not hidden."""
    lines = report.views_section(VIEWS, not_compared={"step_12_save_dialog": "a native file dialog"})
    assert "Not compared with a golden (1): `step_12_save_dialog.png` (a native file dialog)" in lines, lines
    assert not any(line.startswith("Not compared") for line in report.views_section(VIEWS))


def test_the_combined_report_adds_each_chunk_s_totals(tmp_path):
    report.write_summary(tmp_path, "p2c4", ["PASS", "PASS", "FAIL", "NEEDS-HUMAN"], VIEWS[:2])
    first = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    report.write_summary(tmp_path, "p2c5", ["PASS", "NEEDS-HUMAN"], VIEWS[2:])
    second = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    text = report.combined([first, second], "2026-10-30 12:00")
    rows = {line.split(" | ")[0].lstrip("| "): line for line in text.splitlines() if line.startswith("| ")}
    assert rows["p2c4"].startswith("| p2c4 | 2 | 1 | 1 | 1 | 1 | 0 |"), rows["p2c4"]
    assert rows["p2c5"].startswith("| p2c5 | 1 | 0 | 1 | 1 | 0 | 1 |"), rows["p2c5"]
    assert rows["**all**"].startswith("| **all** | 3 | 1 | 2 | 2 | 1 | 1 |"), rows["**all**"]
    assert "Views: 2 PASS, 1 FAIL, 1 NEW-VIEW" in text
    shown = [line for line in text.splitlines() if line.startswith("- **")]
    assert [line.split("`")[1] for line in shown] == ["p2c5.step_01_line", "p2c5.step_02_arc"], shown


def test_the_ui_automation_packages_are_pinned_exactly_in_the_handson_extra():
    """Decision 108: pywinauto 0.6.9 with comtypes, pywin32 and six, pinned exactly in the handson extra (the runner
    never installs it)."""
    import tomllib

    extras = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]
    assert {"pywinauto==0.6.9", "comtypes==1.4.17", "pywin32==312", "six==1.17.0"} <= set(extras["handson"])
    assert not any(d.startswith(("pywinauto", "comtypes", "pywin32")) for d in extras["dev"])


def test_uia_loads_no_pywinauto_input_module():
    """The layer is read-only by construction: it imports no pywinauto module at all, since importing any loads
    ``pywinauto.mouse`` and ``pywinauto.keyboard``; checked in its source and in a fresh interpreter."""
    tree = ast.parse((REPO / "tools" / "handson" / "uia.py").read_text(encoding="utf-8"))
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not [m for m in imported if m.split(".")[0] == "pywinauto"], imported
    code = "import sys; sys.path.insert(0, r'%s'); import handson.uia; print(sorted(m for m in sys.modules if m.startswith('pywinauto')))" % (REPO / "tools")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0 and out.stdout.strip() == "[]", out.stdout + out.stderr


def test_uia_reaches_only_the_reading_calls_it_was_reviewed_with():
    """T3's second and third reviews, finding 5 and 3: through comtypes and user32, a read-only layer could still act
    (a control pattern's Invoke, Toggle, SetValue or Close, SetFocus, SendInput, ShowWindow, a posted message), all past
    the input guard, and a list of forbidden names always misses one. So every attribute ``uia.py`` reaches is on this
    list of the reading calls it uses and its own names; a new one fails here until a review adds it."""
    allowed = {
        "AddProperty", "BOOL", "CUIAutomation", "CreateCacheRequest", "CreateObject", "CreatePropertyConditionEx", "CreateTrueCondition", "DWORD",
        "ElementFromHandleBuildCache", "EnumWindows", "FindAllBuildCache", "FindFirstBuildCache", "GetCachedPropertyValue", "GetElement", "GetModule",
        "GetWindowThreadProcessId", "HWND", "IUIAutomation", "IsWindowVisible", "LPARAM", "Length", "WINFUNCTYPE", "WinDLL", "byref", "client",
        "monotonic", "sleep",  # the libraries' reading calls and types
        "_control", "_scope", "add", "all", "append", "automation", "automation_id", "controls", "endswith", "find", "get", "name", "offscreen",
        "pid", "rect", "request", "startswith", "text", "toggle", "type", "value",  # its own names and plain Python
    }  # fmt: skip
    tree = ast.parse((REPO / "tools" / "handson" / "uia.py").read_text(encoding="utf-8"))
    reached = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert reached <= allowed, f"uia.py reaches a call not reviewed as reading only: {sorted(reached - allowed)}"
    # a name looked up at run time would pass the list above (T3's review of S51, finding 5); so would a new import
    dynamic = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} & {"getattr", "__getattribute__", "attrgetter", "methodcaller", "eval", "exec", "__import__"}
    assert not dynamic, f"uia.py looks names up at run time: {sorted(dynamic)}"
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imports |= {f"{n.module}:{a.name}" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
    assert imports <= {"ctypes", "time", "comtypes.client", "__future__:annotations", "ctypes:wintypes", "dataclasses:dataclass", "comtypes.gen:UIAutomationClient"}, sorted(imports)


def _image(changes: dict | None = None, size=(60, 40)) -> Image.Image:
    pixels = np.full((size[1], size[0], 3), 40, dtype=np.uint8)
    for (x, y), value in (changes or {}).items():
        pixels[y, x] = value
    return Image.fromarray(pixels)


def test_the_hands_on_comparison_follows_t2_s_rule():
    base = _image()
    assert views.compare(base, _image({(5, 5): (57, 40, 40)}))["differing"] == 1  # 17 over 16 counts
    assert views.compare(base, _image({(5, 5): (56, 40, 40)}))["differing"] == 0  # 16 does not
    scattered = {(x, y): (200, 40, 40) for x in range(0, 60, 6) for y in range(0, 40, 8)}  # 50 of 2400 pixels, 2 %
    assert not views.compare(base, _image(scattered))["ok"]
    big = _image(size=(400, 300))
    blob = {(x, y): (200, 40, 40) for x in range(10, 20) for y in range(10, 15)}  # 50 px together: 0.04 %, one cluster
    figures = views.compare(big, _image(blob, size=(400, 300)))
    assert figures["percent"] < views.P and figures["largest_cluster"] > views.A and not figures["ok"]
    assert views.compare(big, _image(blob, size=(400, 300)), masks=[(10, 10, 10, 5)])["ok"]  # masked out


def test_the_hands_on_comparison_gives_t2_s_figures_on_the_same_images():
    """T3's first review, finding 11: the hands-on rule takes T, P and A from ``tools/golden.py``, and the two
    comparisons give the same figures on the same images with a mask: a channel off by T + 1 counts, by T does not."""
    import random

    import golden

    assert (views.T, views.P, views.A) == (golden.T, golden.P, golden.A)
    width, height = 400, 300
    rng = random.Random(128)
    for block in (5, 7):  # one cluster of 25 pixels (within A) and one of 49 (over it)
        changes = {(rng.randrange(width), rng.randrange(height)): (40 + golden.T + 1, 40, 40) for _ in range(40)}
        changes.update({(rng.randrange(width), rng.randrange(height)): (40, 40 + golden.T, 40) for _ in range(20)})
        changes.update({(300 + i, 200 + j): (140, 40, 40) for i in range(block) for j in range(block)})
        before, after = _image(size=(width, height)), _image(changes, size=(width, height))
        masks = [(0, 0, 60, 60)]
        mine = views.compare(before, after, masks=masks)
        theirs = golden.compare(before.tobytes(), after.tobytes(), width, height, masks=masks)
        assert (mine["differing"], mine["largest_cluster"], mine["ok"]) == (theirs.differing, theirs.largest_cluster, theirs.ok), (block, mine, theirs.figures())
        assert mine["percent"] == round(theirs.percent, 3)


def test_a_window_shot_leaves_out_what_shows_behind_the_window_and_nothing_else():
    """N1's run: the window's top row and rounded corners show the desktop behind it, so a change of wallpaper failed 241
    views the app had not changed. A window shot leaves those pixels out; one row down still counts. ``Run.shot`` passing these
    masks is tested with the fake pyautogui, in tests/unit/test_handson_guard.py: this job has no pyautogui (run 555)."""
    size = (1350, 704)
    golden = Image.new("RGB", size, (30, 30, 30))
    behind = golden.copy()
    for x in range(size[0]):
        behind.putpixel((x, 0), (200, 120, 40))
    for x, y in ((3, 3), (1346, 3), (3, 700), (1346, 700)):
        behind.putpixel((x, y), (200, 120, 40))
    masks = views.window_edge_masks(size)
    assert views.compare(golden, behind, masks)["differing"] == 0
    inside = behind.copy()
    for x in range(size[0]):
        inside.putpixel((x, 1), (200, 120, 40))
    assert views.compare(golden, inside, masks)["differing"] == size[0] - 2 * views.WINDOW_CORNER  # all of row 1 but the two corners


def test_a_popup_s_last_column_and_a_whole_screen_shot_s_wallpaper_are_left_out_and_the_window_is_not():
    """N1's review: the View menu opens at the window's right end, so its last column and corners show the desktop, and a
    whole-screen shot's bands round the window are all wallpaper (29584 pixels of one view)."""
    menu = (151, 158)
    golden = Image.new("RGB", menu, (60, 60, 60))
    edge = golden.copy()
    for y in range(menu[1]):
        edge.putpixel((150, y), (80, 68, 56))
    assert views.compare(golden, edge, views.window_edge_masks(menu))["differing"] == 0
    screen, frame = (1366, 768), (8, 10, 1350, 704)
    golden = Image.new("RGB", screen, (0, 0, 0))
    wallpaper = Image.new("RGB", screen, (200, 120, 40))
    wallpaper.paste(golden.crop((8, 10, 1358, 714)), (8, 10))
    masks = views.outside_window_masks(screen, frame)
    assert views.compare(golden, wallpaper, masks)["differing"] == 0
    wallpaper.putpixel((700, 300), (200, 120, 40))
    assert views.compare(golden, wallpaper, masks)["differing"] == 1  # inside the window it still counts


def test_the_cluster_walk_is_skipped_once_the_percentage_fails(monkeypatch):
    """T3's first review, finding 9: a view whose differing pixels already pass P fails without the cluster walk, which
    a driver update shifting most pixels would make visit about a million pixels per view."""

    def walked(*_args):
        raise AssertionError("the cluster walk ran on a view the percentage had already failed")

    monkeypatch.setattr(views, "_largest_cluster", walked)
    base = _image(size=(200, 100))
    shifted = Image.fromarray(np.full((100, 200, 3), 80, dtype=np.uint8))  # every pixel 40 off
    figures = views.compare(base, shifted)
    assert not figures["ok"] and figures["differing"] == 20000 and figures["largest_cluster"] is None
    assert "20000 pixels differ" in views.reason(figures)


def test_promote_all_with_no_hands_on_candidate_says_so(tmp_path):
    """T3's first review, finding 13: ``promote --handson --all`` with nothing pending names the empty folder, not a
    missing --all."""
    with pytest.raises(SystemExit, match="no hands-on candidate in golden_pending/handson: nothing was promoted"):
        views.promote([], True, tmp_path / "golden_pending" / "handson", tmp_path / "store", tmp_path / "goldens.json")


def test_a_hands_on_view_is_new_view_then_passes_once_promoted_then_fails_with_its_images(tmp_path):
    store, pending, manifest = tmp_path / "handson_golden", tmp_path / "pending", tmp_path / "goldens.json"
    profile = {"renderer": "NVIDIA", "screen": [1366, 768], "device_pixel_ratio": 1.0}
    kw = {"store": store, "pending": pending, "manifest": manifest}
    first = views.check_view("p2c5", "step_00_sketch", _image(), profile, **kw)
    assert first.state == "NEW-VIEW" and (pending / "p2c5.step_00_sketch" / "after.png").is_file()
    with pytest.raises(SystemExit, match="not the one reviewed"):
        views.promote([], True, pending, store, manifest, reviewed={})
    reviewed = {"p2c5.step_00_sketch": views.sha256(pending / "p2c5.step_00_sketch" / "after.png")}
    views.record_readings({"p2c5.step_00_sketch": {"verdict": "PASS", "words": "the sketch as expected"}}, pending)  # M-G: read before a promote
    assert views.promote([], True, pending, store, manifest, reviewed=reviewed, today="2026-10-30") == ["p2c5.step_00_sketch"]
    entry = json.loads(manifest.read_text(encoding="utf-8"))["p2c5.step_00_sketch"]
    assert entry["sha256"] == views.sha256(store / "p2c5" / "step_00_sketch.png") and entry["approved"] == "2026-10-30" and entry["profile"] == profile
    assert views.check_view("p2c5", "step_00_sketch", _image(), profile, **kw).state == "PASS"
    assert not (pending / "p2c5.step_00_sketch").exists(), "a PASS left files behind"
    blob = {(x, y): (200, 40, 40) for x in range(10, 30) for y in range(10, 20)}
    failed = views.check_view("p2c5", "step_00_sketch", _image(blob), profile, **kw)
    assert failed.state == "FAIL" and "differ" in failed.reason
    assert sorted(p.name for p in (pending / "p2c5.step_00_sketch").iterdir()) == ["after.png", "before.png", "diff.png", "info.json"]
    (store / "p2c5" / "step_00_sketch.png").unlink()  # the git-ignored folder lost: found by the manifest
    lost = views.check_view("p2c5", "step_00_sketch", _image(), profile, **kw)
    assert lost.state == "NEW-VIEW" and "missing" in lost.reason, lost


def test_a_dimension_labels_verdict_is_the_states_text_and_its_glyphs_never_a_human_reading():
    """M-M (decision 217 rule 3): p2c3's steps judge a 12 px dimension text by the app's own text for it, which must be
    the expected one exactly, and by glyphs drawn in its rectangle; a value changed under the check fails it."""
    ok, words = views.label_verdict("60", "60", True, "the dimension text reads 60")
    assert ok and "60" in words
    ok, words = views.label_verdict("61", "60", True, "the dimension text reads 60")
    assert not ok and "'61'" in words and "'60'" in words
    assert not views.label_verdict("60 mm", "60", True, "d1")[0]  # exact, never a loose match
    assert not views.label_verdict("(60)", "60", True, "d1")[0] and views.label_verdict("(60)", "(60)", True, "d2")[0]
    ok, words = views.label_verdict("fx: 25.4", "fx: 25.4", False, "the text reads fx: 25.4")
    assert not ok and "no glyphs" in words
    assert not views.label_verdict("", "60", True, "d1")[0]


def test_p2c4_and_p2c5_judge_a_dimensions_text_by_the_apps_own_text_and_leave_none_to_a_human():
    """M-O (decision 217 rule 3, S164): p2c4's run class overrode p2c3's ``reads`` and still judged a 12 px dimension
    text by OCR, leaving it to a human when the OCR could not read it, and p2c5's steps use that class too. Read from
    the scripts' source, since importing them needs pyautogui, which the hosted headless job has not: neither run
    class defines its own ``reads`` (p2c3's, through ``views.label_verdict``, is the one they inherit), and no step of
    either script hands a text the OCR could not read to a human."""
    import ast

    handson = Path(__file__).resolve().parents[2] / "tools" / "handson"
    trees = {name: ast.parse((handson / f"{name}.py").read_text(encoding="utf-8")) for name in ("p2c3", "p2c4", "p2c5")}

    def run_class(name: str) -> ast.ClassDef:
        return next(node for node in trees[name].body if isinstance(node, ast.ClassDef) and node.name == "SketchRun")

    def methods(name: str) -> dict[str, ast.FunctionDef]:
        return {node.name: node for node in run_class(name).body if isinstance(node, ast.FunctionDef)}

    reads = methods("p2c3")["reads"]
    called = {node.func.id for node in ast.walk(reads) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
    assert "label_verdict" in called, "p2c3's reads no longer judges through views.label_verdict"
    assert not [n for n in ast.walk(reads) if isinstance(n, ast.Attribute) and n.attr == "human"], "p2c3's reads leaves a reading to a human"
    assert [base.id for base in run_class("p2c4").bases if isinstance(base, ast.Name)] == ["_P3Run"]  # p2c3's class
    assert [base.id for base in run_class("p2c5").bases if isinstance(base, ast.Name)] == ["_P4Run"]  # p2c4's class
    for name in ("p2c4", "p2c5"):
        assert "reads" not in methods(name), f"{name}'s run class has its own reads again: a dimension's text is judged by p2c3's, the app's own text"
        source = (handson / f"{name}.py").read_text(encoding="utf-8")
        left = [
            ast.get_source_segment(source, node)
            for node in ast.walk(trees[name])
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "human" and "OCR could not" in (ast.get_source_segment(source, node) or "")
        ]
        assert not left, f"{name} leaves a text the OCR could not read to a human: {left}"
