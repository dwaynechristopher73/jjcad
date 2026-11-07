"""The golden images (Phase 2 chunk 6 item T2, ``docs/specs/phase-2-chunk-6.md``): the comparison, the machine
profile and the commands that review, promote and discard candidates.

    python tools/golden.py review                 golden_pending/REVIEW.md (one row per pending golden: FAIL or NEW-VIEW,
                                                  the figures, the images, the session's reading) and the labelled
                                                  contact sheet golden_pending/contact_sheet.png (decision 115)
    python tools/golden.py promote NAME [NAME ...] | --all
                                                  each candidate's image to tests/golden/screen/<name>.png with its
                                                  profile <name>.json; refuses to run without a name or --all
    python tools/golden.py discard NAME [NAME ...]  a candidate leaves golden_pending

A golden test (``tests/ui/golden.py``, the ``golden`` fixture) compares the canvas with ``tests/golden/screen/<name>.png``;
nothing a test does writes there: ``promote`` is the only writer, run by Dwayne or by a session quoting his words.
A failing golden writes ``golden_pending/<name>/before.png``, ``after.png``, ``diff.png`` and ``info.json``; a golden
test with no approved golden writes ``after.png`` and ``info.json`` and reports NEW-VIEW. ``golden_pending/`` is
git-ignored.

The comparison: a pixel differs when any channel differs by more than ``T``; an image fails when the differing pixels
pass ``P`` per cent of the region or any eight-connected cluster of them passes ``A`` pixels (the cluster rule catches
a missing badge that the percentage would hide). The starting values were T 16, P 0.1 % and A 40; the final values
are four times the worst difference between repeats of one view in spike T2a or the starting value, whichever is
larger (``tools/spikes/golden_capture.py``; S33 in ``docs/status/phase-2-chunk-6-decisions.md``): the worst repeat
was 0 pixels, so the final values are the starting ones. Images here are
RGB bytes, three a pixel, row after row, so this module needs no Qt and its tests run headless.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCREEN = REPO / "tests" / "golden" / "screen"
PENDING = REPO / "golden_pending"
T = 16  # a channel difference above this makes a pixel differ
P = 0.1  # per cent of the region
A = 40  # pixels in one eight-connected cluster
MATCH_KEYS = ("renderer", "screen", "device_pixel_ratio")  # a golden test runs only where these match (D1)
SOFTWARE_RENDERERS = ("llvmpipe", "softpipe", "swrast", "Microsoft Basic Render", "GDI Generic")
VERSION_KEYS = ("gl_version", "qt", "pyside6", "ocp")  # a change here still compares; a failure names it
DIFF_COLOUR = (255, 0, 255)


@dataclass
class Comparison:
    width: int
    height: int
    differing: int = 0
    largest_cluster: int = 0
    masked: int = 0
    size_mismatch: str = ""
    mask: bytearray = field(default_factory=bytearray, repr=False)  # 1 for each differing pixel, row after row
    settings: dict = field(default_factory=dict)

    @property
    def percent(self) -> float:
        return 100.0 * self.differing / max(1, self.width * self.height)

    @property
    def ok(self) -> bool:
        if self.size_mismatch:
            return False
        return self.percent <= self.settings.get("P", P) and self.largest_cluster <= self.settings.get("A", A)

    def figures(self) -> dict:
        return {
            "differing": self.differing,
            "percent": round(self.percent, 4),
            "largest_cluster": self.largest_cluster,
            "masked": self.masked,
            "size_mismatch": self.size_mismatch,
            "settings": self.settings,
            "ok": self.ok,
        }

    def reason(self) -> str:
        if self.size_mismatch:
            return self.size_mismatch
        s = self.settings
        why = []
        if self.percent > s.get("P", P):
            why.append(f"{self.differing} pixels differ ({self.percent:.3f} % of the region, over P = {s.get('P', P)} %)")
        if self.largest_cluster > s.get("A", A):
            why.append(f"a cluster of {self.largest_cluster} differing pixels (over A = {s.get('A', A)})")
        return "; ".join(why) or "within the tolerance"


def _masked_pixels(width: int, height: int, masks) -> set[int]:
    hidden: set[int] = set()
    for x, y, w, h in masks:
        for row in range(max(0, y), min(height, y + h)):
            hidden.update(range(row * width + max(0, x), row * width + min(width, x + w)))
    return hidden


def _largest_cluster(mask: bytearray, width: int, height: int) -> int:
    seen = bytearray(len(mask))
    best = 0
    for start, value in enumerate(mask):
        if not value or seen[start]:
            continue
        seen[start] = 1
        stack, size = [start], 0
        while stack:
            i = stack.pop()
            size += 1
            y, x = divmod(i, width)
            for ny in (y - 1, y, y + 1):
                if 0 <= ny < height:
                    for nx in (x - 1, x, x + 1):
                        j = ny * width + nx
                        if 0 <= nx < width and mask[j] and not seen[j]:
                            seen[j] = 1
                            stack.append(j)
        best = max(best, size)
    return best


def compare(before: bytes, after: bytes, width: int, height: int, threshold: int = T, percent: float = P, cluster: int = A, masks=()) -> Comparison:
    """Two RGB images of ``width`` x ``height`` compared by the rule above; ``masks`` are (x, y, w, h) rectangles whose
    pixels never count."""
    result = Comparison(width, height, settings={"T": threshold, "P": percent, "A": cluster, "masks": [list(m) for m in masks]})
    if len(before) != width * height * 3 or len(after) != width * height * 3:
        result.size_mismatch = f"the images differ in size ({len(before) // 3} and {len(after) // 3} pixels for {width} x {height})"
        return result
    mask = bytearray(width * height)
    hidden = _masked_pixels(width, height, masks)
    row_bytes = width * 3
    for y in range(height):
        start = y * row_bytes
        a, b = before[start : start + row_bytes], after[start : start + row_bytes]
        if a == b:
            continue
        for x in range(width):
            k = 3 * x
            if abs(a[k] - b[k]) > threshold or abs(a[k + 1] - b[k + 1]) > threshold or abs(a[k + 2] - b[k + 2]) > threshold:
                i = y * width + x
                if i in hidden:
                    result.masked += 1
                else:
                    mask[i] = 1
                    result.differing += 1
    result.mask = mask
    result.largest_cluster = _largest_cluster(mask, width, height) if result.differing else 0
    return result


def diff_image(after: bytes, comparison: Comparison) -> bytes:
    """The differing pixels in magenta over a dimmed copy of ``after``."""
    out = bytearray(len(after))
    for i in range(comparison.width * comparison.height):
        k = 3 * i
        if comparison.mask and comparison.mask[i]:
            out[k : k + 3] = bytes(DIFF_COLOUR)
        else:
            out[k], out[k + 1], out[k + 2] = after[k] // 3, after[k + 1] // 3, after[k + 2] // 3
    return bytes(out)


# ---------------------------------------------------------------------------- the machine profile
def profile_match(golden: dict, here: dict) -> tuple[bool, str]:
    """Whether a golden made on ``golden``'s machine runs on ``here``: the renderer, the screen size and the device
    pixel ratio match; the reason names what differs."""
    differ = [f"{key} {golden.get(key)!r} there, {here.get(key)!r} here" for key in MATCH_KEYS if golden.get(key) != here.get(key)]
    return (not differ, "; ".join(differ))


def runs_here(golden: dict | None, here: dict) -> tuple[bool, str]:
    """Whether a golden test runs on the machine ``here`` (D1): with an approved golden, where its profile matches;
    with none yet, on any renderer but a software one (goldens are made on a GPU). The reason names both renderers."""
    if golden is not None:
        ok, why = profile_match(golden, here)
        return ok, f"this machine's renderer {here.get('renderer')!r}, the goldens' {golden.get('renderer')!r} ({why})"
    if any(s.lower() in str(here.get("renderer", "")).lower() for s in SOFTWARE_RENDERERS):
        return False, f"this machine's renderer {here.get('renderer')!r} is a software renderer; goldens are made on a GPU"
    return True, ""


def version_changes(golden: dict, here: dict) -> str:
    """The library or driver versions that changed since the golden was approved ("" for none)."""
    return "; ".join(f"{key} {golden.get(key)} at approval, {here.get(key)} now" for key in VERSION_KEYS if golden.get(key) != here.get(key))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------- the commands
# Every folder argument defaults to None and is read from PENDING and SCREEN when the call is made, never bound when
# this module loads: a test that points them at its own folders then covers every default, so a call that drops its
# folder can never promote, write or discard into the real ones (decision 128, Q8).
def _pending_dir(root: Path | None) -> Path:
    return PENDING if root is None else root


def _screen_dir(screen: Path | None) -> Path:
    return SCREEN if screen is None else screen


def pending(root: Path | None = None) -> list[tuple[str, dict]]:
    """The candidates in ``golden_pending``: (name, info) for each folder with an ``info.json``."""
    root = _pending_dir(root)
    out = []
    for folder in sorted(p for p in root.glob("*") if p.is_dir()):
        info = folder / "info.json"
        if info.is_file():
            out.append((folder.name, json.loads(info.read_text(encoding="utf-8"))))
    return out


def promote(names: list[str], everything: bool, root: Path | None = None, screen: Path | None = None, today: str | None = None) -> list[str]:
    """Each named candidate (or every one, with ``everything``) copied to ``screen/<name>.png`` with its profile."""
    root, screen = _pending_dir(root), _screen_dir(screen)
    if not names and not everything:
        raise SystemExit("promote needs the names Dwayne approved, or --all: nothing was promoted")
    found = dict(pending(root))
    chosen = sorted(found) if everything else names
    missing = [n for n in chosen if n not in found or not (root / n / "after.png").is_file()]
    if missing:
        raise SystemExit(f"no candidate in {root.name} for: {', '.join(missing)}; nothing was promoted")
    reviewed = reviewed_shas(root)
    unseen = [n for n in chosen if reviewed.get(n) != sha256(root / n / "after.png")]
    if unseen:
        raise SystemExit(
            f"the picture of {', '.join(unseen)} is not the one reviewed (changed since `golden.py review`, or never reviewed): "
            "run review again and have it approved; nothing was promoted"
        )
    screen.mkdir(parents=True, exist_ok=True)
    done = []
    for name in chosen:
        image = screen / f"{name}.png"
        shutil.copyfile(root / name / "after.png", image)
        profile = dict(found[name].get("profile", {}))
        profile.update(compare_settings=found[name].get("settings", {}), sha256=sha256(image), approved=today or datetime.now().date().isoformat())
        (screen / f"{name}.json").write_text(json.dumps(profile, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        shutil.rmtree(root / name)
        done.append(name)
    return done


def promoted_lines(done: list[str], screen: Path | None = None) -> list[str]:
    """One line per promoted golden with the first 12 characters of its sha256, the column of the ``REVIEW.md`` Dwayne
    approved, for the commit message to quote against it."""
    screen = _screen_dir(screen)
    return [f"  tests/golden/screen/{name}.png  sha256 {sha256(screen / f'{name}.png')[:12]}" for name in done]


def discard(names: list[str], root: Path | None = None) -> list[str]:
    root = _pending_dir(root)
    gone = []
    for name in names:
        if (root / name).is_dir():
            shutil.rmtree(root / name)
            gone.append(name)
    return gone


def reviewed_shas(root: Path | None = None) -> dict:
    """Each candidate's ``after.png`` sha256 as ``review`` last saw it (``reviewed.json``): what Dwayne approves."""
    path = _pending_dir(root) / "reviewed.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def review(root: Path | None = None, handson: bool = False) -> Path:
    """``REVIEW.md``: one row per pending golden, with the session's reading from ``<name>/reading.txt`` and the sha256
    of the picture reviewed, kept in ``reviewed.json`` so ``promote`` takes only that picture. ``handson``: the hands-on
    views' candidates, whose commands take ``--handson`` (T3's first review, finding 13)."""
    root = _pending_dir(root)
    flag = " --handson" if handson else ""
    what = "hands-on view (`python tools/golden.py review --handson`, chunk 6 item T3, decision 130: approved per chunk)" if handson else "golden (`python tools/golden.py review`, chunk 6 item T2)"
    rows = [
        "# Pending golden images",
        "",
        f"One row per pending {what}. NEW-VIEW: no approved golden yet; "
        f"FAIL: the picture moved past the tolerance. Approve with `python tools/golden.py promote{flag} <name> ...` or `--all` "
        "(decision 115: Dwayne approves the batch through the planner chat). The contact sheet: "
        + ("`contact_sheet_<chunk>.png`, one per chunk." if handson else "`contact_sheet.png`."),
        "",
        "| Name | State | Figures | Images | Reading | after.png sha256 |",
        "|---|---|---|---|---|---|",
    ]
    shas = {}
    for name, info in pending(root):
        after = root / name / "after.png"
        shas[name] = sha256(after) if after.is_file() else ""
        f = info.get("figures") or {}
        if info.get("state") == "NEW-VIEW":
            figures = "new"
        elif f.get("size_mismatch"):
            figures = str(f["size_mismatch"])
        elif f.get("largest_cluster") is None and "largest_cluster" in f:  # a hands-on view failed on the percentage alone
            figures = f"{f.get('differing')} px ({f.get('percent')} %), clusters not walked"
        else:
            figures = f"{f.get('differing')} px ({f.get('percent')} %), cluster {f.get('largest_cluster')}"
        if info.get("versions"):
            figures += f"; versions changed: {info['versions']}"
        if f.get("state"):  # a hands-on view's state check (M-G): a model change the picture may not show
            figures += "; the state differs: " + "; ".join(f["state"]).replace("|", "/")
        images =" ".join(f"[{p}]({name}/{p}.png)" for p in ("before", "after", "diff") if (root / name / f"{p}.png").is_file())
        reading_file = root / name / "reading.txt"
        reading = reading_file.read_text(encoding="utf-8").strip().replace("\n", " ").replace("|", "/") if reading_file.is_file() else ""
        rows.append(f"| `{name}` | {info.get('state', '')} | {figures} | {images} | {reading} | `{shas[name][:12]}` |")
    path = root / "REVIEW.md"
    root.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    (root / "reviewed.json").write_text(json.dumps(shas, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return path


def contact_sheet(root: Path | None = None, columns: int = 3, scale: float = 0.75, names: list[str] | None = None, path: Path | None = None) -> Path:
    """Every candidate's ``after.png`` (or those named) on one sheet, each labelled with its name, drawn with Qt's
    QPainter (decision 115); written to ``path`` (``root/contact_sheet.png`` unless given)."""
    root = _pending_dir(root)
    from PySide6.QtCore import QRect, Qt
    from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])  # noqa: F841 - QPainter's text needs the application
    items = [
        (name, QImage(str(root / name / "after.png")))
        for name, _info in pending(root)
        if (root / name / "after.png").is_file() and (names is None or name in names)
    ]
    if not items:
        raise SystemExit(f"no candidate in {root}")
    cell_w = max(round(img.width() * scale) for _n, img in items)
    cell_h = max(round(img.height() * scale) for _n, img in items)
    label_h, pad = 26, 10
    rows = (len(items) + columns - 1) // columns
    sheet = QImage(columns * (cell_w + pad) + pad, rows * (cell_h + label_h + pad) + pad, QImage.Format.Format_RGB888)
    sheet.fill(QColor(255, 255, 255))
    painter = QPainter(sheet)
    font = QFont("Segoe UI", 11)
    font.setBold(True)
    painter.setFont(font)
    for n, (name, image) in enumerate(items):
        x = pad + (n % columns) * (cell_w + pad)
        y = pad + (n // columns) * (cell_h + label_h + pad)
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(QRect(x, y, cell_w, label_h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{n + 1}. {name}")
        painter.drawImage(QRect(x, y + label_h, round(image.width() * scale), round(image.height() * scale)), image)
    painter.end()
    path = path or root / "contact_sheet.png"
    if not sheet.save(str(path)):
        raise SystemExit(f"could not write {path}")
    return path


def _shown(path: Path) -> str:
    """A path relative to the repository when it is inside it, else whole."""
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def handson_main(args) -> int:
    """``--handson``: the same three commands for the hands-on views (``tools/handson/views.py``): candidates in
    ``golden_pending/handson/<chunk>.<view>``, approved pictures in the git-ignored ``handson_golden`` and their sha256,
    profile and date in the committed manifest ``tools/handson/goldens.json`` (decision 108, open point 5)."""
    sys.path.insert(0, str(REPO / "tools"))
    from handson import views

    root = views.PENDING
    if args.command == "review":
        print(f"written: {_shown(review(root, handson=True))}")
        for chunk in sorted({name.split(".", 1)[0] for name, _info in pending(root)}):
            chosen = [name for name, _info in pending(root) if name.startswith(chunk + ".")]
            print(f"written: {_shown(contact_sheet(root, columns=4, scale=0.3, names=chosen, path=root / f'contact_sheet_{chunk}.png'))}")
        return 0
    today = datetime.now().date().isoformat()
    if args.command == "promote":
        done = views.promote(args.names, args.all, root, reviewed=reviewed_shas(root), today=today)
        print(f"promoted into {views.STORE.name} ({len(done)}); commit tools/handson/goldens.json, saying the hands-on goldens changed on purpose:")
        for name in done:
            print(f"  {name}  sha256 {views.load_manifest()[name]['sha256'][:12]}")
        print(f"the goldens they replaced are kept in {views.STORE.name}/{views.KEPT} until the planner chat's check (`golden.py kept --handson`)")
        return 0
    if args.command == "read":
        verdicts = json.loads(Path(args.verdicts).read_text(encoding="utf-8"))
        done = views.record_readings(verdicts, root, today=today)
        print(f"readings recorded ({len(done)}): " + ", ".join(f"{n} {verdicts[n]['verdict'].upper()}" for n in done))
        return 0
    if args.command == "kept":
        ledger = views.kept()
        print(
            f"{sum(len(v) for v in ledger.values())} kept golden(s) of {len(ledger)} view(s) in {views.STORE.name}/{views.KEPT}, for the planner chat's check:"
        )
        for name, records in sorted(ledger.items()):
            print(f"  {name}: " + ", ".join(f"{r['file']} (replaced {r['replaced_on']})" for r in records))
        return 0
    if args.command == "checked":
        done = views.checked(args.names, args.all)
        print(f"cleared ({len(done)}): {', '.join(done)}")
        return 0
    for name in discard(args.names, root):
        print(f"discarded: {name}")
    return 0


def main(argv: list[str] | None = None, root: Path | None = None, screen: Path | None = None) -> int:
    """The command line; ``root`` and ``screen`` are the two folders, PENDING and SCREEN unless given, read when it
    runs."""
    root, screen = _pending_dir(root), _screen_dir(screen)
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("review", help="golden_pending/REVIEW.md and the contact sheet")
    p = sub.add_parser("promote", help="approved candidates into tests/golden/screen")
    p.add_argument("names", nargs="*")
    p.add_argument("--all", action="store_true")
    d = sub.add_parser("discard", help="candidates out of golden_pending")
    d.add_argument("names", nargs="+")
    rd = sub.add_parser("read", help="--handson: the session's full-size readings of hands-on candidates (decision 216)")
    rd.add_argument("--verdicts", required=True, help='a JSON file {"<chunk>.<view>": {"verdict": "PASS", "words": "..."}}')
    k = sub.add_parser("kept", help="--handson: the replaced goldens kept for the planner chat's check (decision 209)")
    c = sub.add_parser("checked", help="--handson: kept goldens cleared after the planner chat's check")
    c.add_argument("names", nargs="*")
    c.add_argument("--all", action="store_true")
    for each in (r, p, d, rd, k, c):
        each.add_argument("--handson", action="store_true", help="the hands-on views' goldens (chunk 6 item T3), <chunk>.<view>")
    args = parser.parse_args(argv)
    if args.handson:
        return handson_main(args)
    if args.command in ("read", "kept", "checked"):
        parser.error(f"{args.command} is for the hands-on views: add --handson")
    if args.command == "review":
        path = review(root)
        print(f"written: {_shown(path)}")
        if pending(root):
            print(f"written: {_shown(contact_sheet(root))}")
        return 0
    if args.command == "promote":
        done = promote(args.names, args.all, root, screen)
        print("promoted (golden files change only when the change is intended; say so in the commit message):")
        for line in promoted_lines(done, screen):
            print(line)
        return 0
    for name in discard(args.names, root):
        print(f"discarded: {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
