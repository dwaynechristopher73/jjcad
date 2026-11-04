"""The hands-on views against their hands-on goldens (Phase 2 chunk 6 item T3, ``docs/specs/phase-2-chunk-6.md``, D4).

Every screenshot a hands-on script takes (``driver.Run.shot``) is compared with the approved picture of the same view,
by T2's rule (``tools/golden.py``: a pixel differs when a channel differs by more than T; the view fails past P per
cent of the window or an eight-connected cluster past A pixels), with the edit fields masked (a caret blinks). A view
is PASS, FAIL (its before, after and diff written) or NEW-VIEW (no approved golden here: its candidate written).

Where they live (open point 5, decision 108): the approved pictures in the git-ignored ``handson_golden/<chunk>/<view>.png``
and the committed manifest ``tools/handson/goldens.json`` (each golden's sha256, machine profile and approval date), so
a lost or changed folder is found (the picture missing or not the one approved: NEW-VIEW, re-approved from a fresh
run). Candidates go to the git-ignored ``golden_pending/handson/<chunk>.<view>/``; ``python tools/golden.py review
--handson`` lists them and ``promote --handson`` approves them, as for T2's goldens. The profile is the real screen
(its size and pixel ratio) and the renderer, read from the status bar.

The comparison is numpy's (a window shot is about a million pixels, which ``tools/golden.py``'s per-pixel loop would
take seconds over, 274 times in p2c5), with T, P and A taken from ``tools/golden.py`` itself, so a re-measured value
moves both rules at once; ``tests/unit/test_handson_report.py`` holds the two comparisons to the same figures. Once the
differing pixels pass P the view fails whatever its clusters, so the cluster walk is skipped then: a driver update
that shifts most pixels would otherwise walk about a million of them per view (T3's first review, finding 9).
"""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from golden import A, P, T  # tools/golden.py: tools/ is on sys.path wherever the handson package imports (S33's values)
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
STORE = REPO / "handson_golden"
PENDING = REPO / "golden_pending" / "handson"
MANIFEST = REPO / "tools" / "handson" / "goldens.json"
MATCH_KEYS = ("renderer", "screen", "device_pixel_ratio")
WINDOW_CORNER = 8  # the window's rounded corners, in pixels


@dataclass
class ViewResult:
    name: str  # <chunk>.<view>
    state: str  # PASS, FAIL or NEW-VIEW
    figures: dict = field(default_factory=dict)
    reason: str = ""

    def to_dict(self) -> dict:
        return {"name": self.name, "state": self.state, "figures": self.figures, "reason": self.reason}


def key(chunk: str, view: str) -> str:
    return f"{chunk}.{view}"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_manifest(path: Path = MANIFEST) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def save_manifest(entries: dict, path: Path = MANIFEST) -> None:
    path.write_text(json.dumps(dict(sorted(entries.items())), indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _largest_cluster(mask: np.ndarray, stop: int) -> int:
    """The largest eight-connected cluster of True pixels, the walk ending once one passes ``stop``."""
    seen = np.zeros_like(mask)
    height, width = mask.shape
    largest = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        seen[y0, x0] = True
        stack, size = [(y0, x0)], 0
        while stack:
            y, x = stack.pop()
            size += 1
            for ny in (y - 1, y, y + 1):
                for nx in (x - 1, x, x + 1):
                    if 0 <= ny < height and 0 <= nx < width and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        largest = max(largest, size)
        if largest > stop:
            break
    return largest


def window_edge_masks(size: tuple[int, int]) -> list[tuple[int, int, int, int]]:
    """Where a shot of a window, a dialog or a popup shows what is behind it, not the app: its outer pixel ring and its
    four rounded corners (N1's run: 1086 such pixels, 0.114 % of a window shot, failed 241 views the app had not changed,
    the wallpaper behind the window being another colour from the day their goldens were approved; the View menu, which
    opens at the window's right end, failed the same way by its last column and corners)."""
    width, height = size
    corner = WINDOW_CORNER
    ring = [(0, 0, width, 1), (0, height - 1, width, 1), (0, 0, 1, height), (width - 1, 0, 1, height)]
    return ring + [(0, 0, corner, corner), (width - corner, 0, corner, corner), (0, height - corner, corner, corner), (width - corner, height - corner, corner, corner)]


def outside_window_masks(size: tuple[int, int], frame) -> list[tuple[int, int, int, int]]:
    """A whole-screen shot of ``size``: the bands round the window, whose ``frame`` is (x, y, width, height) in screen
    pixels, and the window's own edge, so the wallpaper never fails a view (N1: 28,000 such pixels failed one)."""
    width, height = size
    x, y, w, h = frame
    bands = [(0, 0, width, y), (0, y + h, width, height - y - h), (0, y, x, h), (x + w, y, width - x - w, h)]
    return [band for band in bands if band[2] > 0 and band[3] > 0] + [(x + ex, y + ey, ew, eh) for ex, ey, ew, eh in window_edge_masks((w, h))]


def compare(before: Image.Image, after: Image.Image, masks=(), threshold: int = T, percent: float = P, cluster: int = A) -> dict:
    """The figures of ``after`` against ``before``: differing pixels, their per cent, the largest cluster, ``ok``; the
    ``masks`` (x, y, width, height) are left out."""
    if before.size != after.size:
        return {
            "ok": False,
            "size_mismatch": f"the sizes differ: the golden is {before.size[0]} x {before.size[1]}, this view {after.size[0]} x {after.size[1]}",
        }
    a = np.asarray(before.convert("RGB"), dtype=np.int16)
    b = np.asarray(after.convert("RGB"), dtype=np.int16)
    differs = (np.abs(a - b) > threshold).any(axis=2)
    for x, y, w, h in masks:
        differs[max(0, y) : max(0, y + h), max(0, x) : max(0, x + w)] = False
    count = int(differs.sum())
    share = 100.0 * count / differs.size
    if share > percent:  # failed on the percentage: no cluster walk over what may be most of the view
        return {"ok": False, "differing": count, "percent": round(share, 3), "largest_cluster": None, "T": threshold, "P": percent, "A": cluster, "_mask": differs}
    largest = _largest_cluster(differs, cluster) if count else 0
    ok = largest <= cluster
    return {"ok": ok, "differing": count, "percent": round(share, 3), "largest_cluster": largest, "T": threshold, "P": percent, "A": cluster, "_mask": differs}


def reason(figures: dict) -> str:
    if figures.get("size_mismatch"):
        return figures["size_mismatch"]
    why = []
    if figures["percent"] > figures["P"]:
        why.append(f"{figures['differing']} pixels differ ({figures['percent']} % of the view, over P = {figures['P']} %)")
    if figures["largest_cluster"] is not None and figures["largest_cluster"] > figures["A"]:
        why.append(f"a cluster of {figures['largest_cluster']}+ differing pixels (over A = {figures['A']})")
    return "; ".join(why)


def diff_image(after: Image.Image, mask: np.ndarray) -> Image.Image:
    """The differing pixels in magenta over a dimmed copy of ``after``."""
    out = (np.asarray(after.convert("RGB"), dtype=np.float32) * 0.35).astype(np.uint8)
    out[mask] = (255, 0, 255)
    return Image.fromarray(out)


def profile_match(golden: dict, here: dict) -> tuple[bool, str]:
    differ = [f"{k} {golden.get(k)!r} at approval, {here.get(k)!r} here" for k in MATCH_KEYS if golden.get(k) != here.get(k)]
    return (not differ, "; ".join(differ))


def check_view(
    chunk: str, view: str, image: Image.Image, profile: dict, masks=(), store: Path = STORE, pending: Path = PENDING, manifest: Path = MANIFEST
) -> ViewResult:
    """One view against its approved picture; writes nothing for a PASS, the candidate for a NEW-VIEW, and the before,
    after and diff images for a FAIL (an earlier run's files cleared first)."""
    name = key(chunk, view)
    folder = pending / name
    if folder.is_dir():
        shutil.rmtree(folder)
    entry = load_manifest(manifest).get(name)
    approved = store / chunk / f"{view}.png"
    why_new = ""
    if entry is None:
        why_new = "no approved golden"
    elif not approved.is_file():
        why_new = f"the approved golden is missing from {store.name} (the manifest lists it): re-approve it from this run"
    elif sha256(approved) != entry.get("sha256"):
        why_new = f"the picture in {store.name} is not the one approved (its sha256 differs from the manifest's): re-approve it from this run"
    else:
        ok, why = profile_match(entry.get("profile") or {}, profile)
        if not ok:
            why_new = f"another machine profile ({why})"
    folder.mkdir(parents=True)
    if why_new:
        image.save(folder / "after.png")
        info = {"name": name, "state": "NEW-VIEW", "profile": profile, "settings": {"T": T, "P": P, "A": A}, "masks": [list(m) for m in masks], "why": why_new}
        (folder / "info.json").write_text(json.dumps(info, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        return ViewResult(name, "NEW-VIEW", {}, why_new)
    before = Image.open(approved)
    figures = compare(before, image, masks)
    mask = figures.pop("_mask", None)
    if figures["ok"]:
        shutil.rmtree(folder)
        return ViewResult(name, "PASS", figures)
    before.save(folder / "before.png")
    image.save(folder / "after.png")
    if mask is not None:
        diff_image(image, mask).save(folder / "diff.png")
    info = {"name": name, "state": "FAIL", "profile": profile, "settings": {"T": T, "P": P, "A": A}, "masks": [list(m) for m in masks], "figures": figures}
    (folder / "info.json").write_text(json.dumps(info, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return ViewResult(name, "FAIL", figures, reason(figures))


def promote(
    names: list[str], everything: bool, pending: Path = PENDING, store: Path = STORE, manifest: Path = MANIFEST, reviewed: dict | None = None, today: str = ""
) -> list[str]:
    """Each named hands-on candidate (``<chunk>.<view>``, or every one) copied to ``store/<chunk>/<view>.png`` and entered
    in the manifest with its sha256, profile and approval date; only the picture ``review`` recorded (``reviewed``)."""
    found = sorted(p.name for p in pending.glob("*") if (p / "info.json").is_file() and (p / "after.png").is_file())
    chosen = found if everything else names
    if everything and not found:
        raise SystemExit(f"no hands-on candidate in {pending.parent.name}/{pending.name}: nothing was promoted")
    if not chosen:
        raise SystemExit("promote --handson needs the names Dwayne approved, or --all: nothing was promoted")
    missing = [n for n in chosen if n not in found]
    if missing:
        raise SystemExit(f"no hands-on candidate for: {', '.join(missing)}; nothing was promoted")
    unseen = [n for n in chosen if (reviewed or {}).get(n) != sha256(pending / n / "after.png")]
    if unseen:
        raise SystemExit(f"the picture of {', '.join(unseen)} is not the one reviewed: run review --handson again and have it approved; nothing was promoted")
    entries = load_manifest(manifest)
    for name in chosen:
        chunk, view = name.split(".", 1)
        target = store / chunk / f"{view}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pending / name / "after.png", target)
        info = json.loads((pending / name / "info.json").read_text(encoding="utf-8"))
        entries[name] = {"sha256": sha256(target), "profile": info.get("profile", {}), "settings": info.get("settings", {}), "approved": today}
        shutil.rmtree(pending / name)
    save_manifest(entries, manifest)
    return chosen
