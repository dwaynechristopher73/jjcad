"""Spike (item E15b, session PP73; decision 617 (a)): after E15b's fix, any other work the DXF walk does at each copy
of a block on a string the file holds once. Each case is a MINSERT of 198 places of a block of 100 entities, every
string named below 200,000 characters long (U+00C9), against the same file with that string short.

1. A block's lines on a layer of their own (not 0): each copy's layer asked for and compared with "0".
2. A block's lightweight polylines on a long layer, with a bulge: each copy exploded by ezdxf (``virtual_entities``),
   whose lines and arcs take the polyline's attributes.
3. A block's circles on a long layer under a scale that differs between X and Y: each copy made an ellipse by ezdxf.
4. A block's lines with a long linetype name (an attribute every copy carries).
5. A block holding two entities of one long unknown type, each spelled by the file: each copy counted by its name.

6. One model-space lightweight polyline of 20,000 bulged sides on a long layer: no reference, its sides exploded by
   ezdxf, each line and arc taking the polyline's attributes.

Run: ``.venv\\Scripts\\python.exe tools/spikes/e15/per_piece_strings.py <a scratch folder> [cases, e.g. 5,6]``; its
output before E15b's second fix is ``per_piece_strings.out``, after it ``per_piece_strings-after.out``.
"""

import sys
import time
from pathlib import Path

import ezdxf

from jjcad.core.sketch.dxf import read_dxf

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
LONG = "É" * 200_000


def minsert(doc, places=198, **attribs):
    ref = doc.modelspace().add_blockref("B", (0, 0), dxfattribs=attribs)
    ref.dxf.row_count, ref.dxf.column_count, ref.dxf.row_spacing, ref.dxf.column_spacing = places, 1, 2, 1
    return ref


def best(path):
    took = []
    for _ in range(2):
        began = time.perf_counter()
        drawing = read_dxf(path)
        took.append(time.perf_counter() - began)
    return min(took), drawing


def case_1(name):
    doc = ezdxf.new("R2010")
    doc.layers.add("LAYER" if name == "short" else LONG)
    block = doc.blocks.new("B")
    for i in range(100):
        block.add_line((i, 0), (i, 1), dxfattribs={"layer": "LAYER" if name == "short" else LONG})
    minsert(doc)
    return doc


def case_2(name):
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    for i in range(50):
        block.add_lwpolyline([(i, 0, 0.4), (i, 1, 0)], format="xyb", dxfattribs={"layer": "LAYER" if name == "short" else LONG})
    minsert(doc, places=99)
    return doc


def case_3(name):
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    for i in range(100):
        block.add_circle((i * 3, 0), 1, dxfattribs={"layer": "LAYER" if name == "short" else LONG})
    minsert(doc, xscale=2.0)
    return doc


def case_4(name):
    doc = ezdxf.new("R2010")
    linetype = "DASHED" if name == "short" else LONG
    doc.linetypes.add(linetype, [0.5, 0.25, -0.25])
    block = doc.blocks.new("B")
    for i in range(100):
        block.add_line((i, 0), (i, 1), dxfattribs={"linetype": linetype})
    minsert(doc)
    return doc


def case_5(name, path):
    doc = ezdxf.new("R12")
    block = doc.blocks.new("B")
    block.add_line((0, 0), (0, 1))
    minsert(doc, places=4_000)
    doc.saveas(path)
    kind = "UNKNOWNKIND" if name == "short" else "U" * 200_000
    unknown = f"  0\n{kind}\n  8\n0\n 10\n0.0\n 20\n0.0\n 30\n0.0\n"
    text = path.read_text(encoding="cp1252")
    marker = "  0\nENDBLK\n"
    at = text.index(marker, text.index("\n  2\nB\n"))
    path.write_text(text[:at] + unknown + unknown + text[at:], encoding="cp1252")
    return path


def case_6(name):
    doc = ezdxf.new("R2010")
    doc.modelspace().add_lwpolyline([(i, i % 2, 0.4) for i in range(20_000)], format="xyb", dxfattribs={"layer": "LAYER" if name == "short" else LONG})
    return doc


CASES = sys.argv[2].split(",") if len(sys.argv) > 2 else ["1", "2", "3", "4", "5", "6"]
for title, make in (
    ("1. lines on a layer of their own", case_1),
    ("2. bulged polylines on a long layer, exploded at each copy", case_2),
    ("3. circles on a long layer, made ellipses at each copy", case_3),
    ("4. lines with a long linetype", case_4),
    ("6. one model-space polyline of 20,000 bulged sides on a long layer, no reference", case_6),
):
    if title[:1] not in CASES:
        continue
    figures = []
    for name in ("short", "long"):
        path = out / f"{title[:1]}_{name}.dxf"
        make(name).saveas(path)
        took, drawing = best(path)
        figures.append(f"{name} {took * 1000:.0f} ms ({len(drawing.entities):,} entities, {path.stat().st_size:,} bytes)")
    print(f"{title}: " + "; ".join(figures))

if "5" in CASES:
    figures = []
    for name in ("short", "long"):
        path = case_5(name, out / f"5_{name}.dxf")
        took, drawing = best(path)
        figures.append(
            f"{name} {took * 1000:.0f} ms ({len(drawing.entities):,} entities, skipped {sum(drawing.skipped.values()):,}, {path.stat().st_size:,} bytes)"
        )
    print("5. two entities of one unknown kind in a block, at 4,000 places: " + "; ".join(figures))
