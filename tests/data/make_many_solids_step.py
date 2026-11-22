"""Writes a large STEP file for the hands-on check of the import's progress (Phase 2.5 item E11, ``p25c1`` step 5):

    python tests/data/make_many_solids_step.py <out.step> [pairs]

``pairs`` spheres and boxes in a row (2,000 by default: 4,000 solids, about 39 MB), each a body the import checks, so
its read takes long enough to click the ViewCube and Cancel while it runs. The file is not kept in the repository:
the hands-on script writes it into its run's own folder, in a process of its own.
"""

from __future__ import annotations

import sys
from pathlib import Path

from OCP.BRep import BRep_Builder
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeSphere
from OCP.gp import gp_Pnt
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TopoDS import TopoDS_Compound

PAIRS = 2000


def write(path: Path, pairs: int = PAIRS) -> Path:
    compound, builder = TopoDS_Compound(), BRep_Builder()
    builder.MakeCompound(compound)
    for i in range(pairs):
        builder.Add(compound, BRepPrimAPI_MakeSphere(gp_Pnt(i * 30.0, 0, 0), 10.0).Shape())
        builder.Add(compound, BRepPrimAPI_MakeBox(gp_Pnt(i * 30.0, 40, 0), 10.0, 10.0, 10.0).Shape())
    writer = STEPControl_Writer()
    writer.Transfer(compound, STEPControl_AsIs)
    writer.Write(str(path))
    return path


if __name__ == "__main__":
    out = write(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else PAIRS)
    print(f"{out}: {out.stat().st_size} bytes")
