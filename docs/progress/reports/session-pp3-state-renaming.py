"""Reads every pending hands-on view's record: is the picture the golden's (0 differing pixels), and is the new state
the approved one under a renaming of the sketch's ids (and a profile named by its boundary)? Writes the verdicts file
for ``golden.py read --handson`` for the views where both hold, and lists every other view."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\dwayn\Documents\jjcad")
PENDING = ROOT / "golden_pending" / "handson"
OUT = Path(sys.argv[1])
TOKEN = re.compile(r"[A-Za-z]+\d+")
OLD_PROFILE = re.compile(r"^profile:\d+$")


def natural(item: str):
    match = re.fullmatch(r"([A-Za-z]+)(\d+)", item)
    return (match.group(1), int(match.group(2))) if match else (item, -1)


def tables(state):
    sketch = state.get("sketch") or {}
    return [sorted((sketch.get(name) or {}), key=natural) for name in ("entities", "constraints", "dimensions")]


def renamed(value, mapping):
    if isinstance(value, dict):
        return {mapping.get(k, k): renamed(v, mapping) for k, v in value.items()}
    if isinstance(value, list):
        return [renamed(v, mapping) for v in value]
    if isinstance(value, str):
        return TOKEN.sub(lambda m: mapping.get(m.group(0), m.group(0)), value)
    return value


def same(old, new, path=""):
    """The first place the two differ, or None; a profile named by its place equals any profile named by its boundary."""
    if isinstance(old, dict) and isinstance(new, dict):
        if set(old) != set(new):
            return f"{path}: keys {sorted(set(old) ^ set(new))[:4]}"
        return next((d for k in old if (d := same(old[k], new[k], f"{path}.{k}"))), None)
    if isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new):
            return f"{path}: {len(old)} items against {len(new)}"
        return next((d for i, (a, b) in enumerate(zip(old, new)) if (d := same(a, b, f"{path}[{i}]"))), None)
    if isinstance(old, str) and isinstance(new, str) and OLD_PROFILE.match(old) and new.startswith("profile:"):
        return None
    return None if old == new else f"{path}: {old!r} against {new!r}"


verdicts, odd, pictures, with_profile, moved = {}, [], 0, 0, 0
for folder in sorted(PENDING.iterdir()):
    if not (folder / "info.json").is_file():
        continue
    info = json.loads((folder / "info.json").read_text(encoding="utf-8"))
    figures = info["figures"]
    if not (figures.get("ok") and figures.get("differing") == 0):
        pictures += 1
        odd.append((folder.name, f"the picture differs: {figures.get('differing')} pixels, {figures.get('percent')} percent"))
        continue
    old = json.loads((folder / "before.state.json").read_text(encoding="utf-8"))
    new = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    mapping = {}
    for before, after in zip(tables(old), tables(new)):
        if len(before) != len(after):
            mapping = None
            break
        mapping.update({a: b for a, b in zip(before, after) if a != b})
    if mapping is None:
        odd.append((folder.name, "the sketch holds a different number of entities, constraints or dimensions"))
        continue
    where = same(renamed(old, mapping), new)
    if where:
        odd.append((folder.name, f"not a renaming: {where}"))
        continue
    profile = any("profile:" in line for line in figures.get("state", []))
    with_profile += profile
    moved += bool(mapping)
    pairs = ", ".join(f"{a} to {b}" for a, b in list(mapping.items())[:4]) + (f" and {len(mapping) - 4} more" if len(mapping) > 4 else "")
    words = "The picture is its golden's: 0 pixels differ. The state is the approved one"
    words += (
        f" with the sketch's ids renumbered ({pairs}), nothing else changed: since item E2 an id given once is never given again, an undo included"
        if mapping
        else ""
    )
    words += ("; " if mapping else " but that ") + "the selected profile is named by its boundary, not its place in the list (item E2)" if profile else ""
    verdicts[folder.name] = {"verdict": "PASS", "words": words + "."}
OUT.write_text(json.dumps(verdicts, indent=1), encoding="utf-8")
print(
    f"{len(verdicts)} views: the golden's picture and a pure renaming of ids ({moved} with ids renumbered, {with_profile} with a profile's name); written to {OUT}"
)
print(f"{len(odd)} other views ({pictures} with a picture that differs):")
for name, why in odd[:40]:
    print(" ", name, "|", why[:200])
by_chunk = {}
for name in verdicts:
    by_chunk[name.split(".")[0]] = by_chunk.get(name.split(".")[0], 0) + 1
print(by_chunk)
