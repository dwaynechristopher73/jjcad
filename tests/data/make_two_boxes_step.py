"""Writes ``two_boxes.step``: two separate solids in one millimetre STEP
file, for the Isolate tests and the hands-on check of chunk 5 (one body
can be hidden while the other stays). A 40 x 20 x 10 box at the origin
and a 15 x 15 x 15 cube 20 mm beyond it along X. Run it to regenerate the
fixture (``python tests/data/make_two_boxes_step.py``)."""

from __future__ import annotations

from pathlib import Path

from OCP.BRep import BRep_Builder
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TopoDS import TopoDS_Compound

BOX = (40.0, 20.0, 10.0)
CUBE = 15.0
CUBE_ORIGIN = (60.0, 0.0, 0.0)


def build() -> TopoDS_Compound:
    compound = TopoDS_Compound()
    builder = BRep_Builder()
    builder.MakeCompound(compound)
    builder.Add(compound, BRepPrimAPI_MakeBox(*BOX).Shape())
    builder.Add(compound, BRepPrimAPI_MakeBox(gp_Pnt(*CUBE_ORIGIN), CUBE, CUBE, CUBE).Shape())
    return compound


def write(path: Path) -> Path:
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    writer = STEPControl_Writer()
    writer.Transfer(build(), STEPControl_AsIs)
    writer.Write(str(path))
    return path


if __name__ == "__main__":
    print(write(Path(__file__).with_name("two_boxes.step")))
