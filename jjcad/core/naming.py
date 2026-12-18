"""Stable element naming.

Faces, edges and vertices of every body carry a persistent ID string.
Downstream features reference those IDs, never OCCT indices, so a body can be
regenerated with different dimensions and the references still resolve.

ID scheme (opaque to callers, but readable for debugging):

* face   ``F:<feature>:<tag>``                e.g. ``F:Box1:top``
* edge   ``E:<face stem>|<face stem>``        e.g. ``E:Box1:front|Box1:top``
* vertex ``V:<stem>|<stem>|<stem>``           e.g. ``V:Box1:front|Box1:left|Box1:top``

A face *stem* is the face ID without its ``F:`` prefix. Edges and vertices are
therefore named by the faces that meet at them, which is what survives a
dimension change. A face created by a modifying feature (a fillet face, say)
is tagged with the element it replaced, with ``|`` turned into ``+`` so the ID
stays unambiguous: ``F:Fillet1:Box1:front+Box1:top``.

When a feature runs, ``carry_names`` walks the OCCT history: faces reported
as *modified* keep their ID, faces *generated* from a consumed edge or vertex
get a new ID derived from it, untouched faces are matched by identity, and
only faces that none of those rules explain fall back to an ordinal tag
(which is logged, because it means a naming rule is missing).
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from typing import TYPE_CHECKING

from OCP.TopoDS import TopoDS_Shape

from jjcad.kernel.topo import ShapeIndex, ancestors, face_centroid, sub_shapes

if TYPE_CHECKING:
    from jjcad.kernel.shapes import OpResult

log = logging.getLogger(__name__)

FACE = "F"
EDGE = "E"
VERTEX = "V"
_PREFIX = {"face": FACE, "edge": EDGE, "vertex": VERTEX}


def face_id(feature: str, tag: str) -> str:
    return f"{FACE}:{feature}:{tag}"


def stem(element_id: str) -> str:
    """Strip the kind prefix. ``F:Box1:top`` -> ``Box1:top``."""
    return element_id.split(":", 1)[1]


def kind_of(element_id: str) -> str:
    return {FACE: "face", EDGE: "edge", VERTEX: "vertex"}[element_id.split(":", 1)[0]]


def replaced_tag(element_id: str) -> str:
    """Tag for a face generated from ``element_id``: ``E:a|b`` -> ``a+b``."""
    return stem(element_id).replace("|", "+")


class NameMap:
    """Bidirectional map between element IDs and the sub-shapes of one body."""

    def __init__(self) -> None:
        self._index = ShapeIndex()
        self._ids: list[str] = []  # position i holds the ID of map index i+1
        self._by_id: dict[str, int] = {}

    # -- assignment -------------------------------------------------------
    def assign(self, sub: TopoDS_Shape, element_id: str) -> None:
        if element_id in self._by_id:
            raise ValueError(f"Duplicate element id {element_id!r}")
        idx = self._index.add(sub)
        if idx <= len(self._ids):
            raise ValueError(f"Sub-shape already named {self._ids[idx - 1]!r}")
        self._ids.append(element_id)
        self._by_id[element_id] = idx

    def alias(self, sub: TopoDS_Shape, element_id: str) -> None:
        """A second ID for a sub-shape that is named already: both resolve
        to it through ``shape_of`` and ``in``, while ``id_of`` and ``ids``
        keep giving the first. For a curve whose two ends are one vertex (a
        spline whose ends are joined to each other, chunk 6b item F17), so a
        reference to either end's name still resolves."""
        if element_id in self._by_id:
            raise ValueError(f"Duplicate element id {element_id!r}")
        idx = self._index.index_of(sub)
        if not idx or idx > len(self._ids):
            raise ValueError(f"Cannot give {element_id!r} to a sub-shape that has no name yet")
        self._by_id[element_id] = idx

    # -- lookup -----------------------------------------------------------
    def id_of(self, sub: TopoDS_Shape) -> str | None:
        idx = self._index.index_of(sub)
        return self._ids[idx - 1] if idx else None

    def shape_of(self, element_id: str) -> TopoDS_Shape:
        try:
            return self._index._map.FindKey(self._by_id[element_id])
        except KeyError:
            raise KeyError(f"No element named {element_id!r}") from None

    def aliases(self) -> list[tuple[str, str]]:
        """Each second ID (``alias``) with the first ID of the sub-shape it resolves to, in the order given."""
        return [(element_id, self._ids[idx - 1]) for element_id, idx in self._by_id.items() if self._ids[idx - 1] != element_id]

    def __contains__(self, element_id: str) -> bool:
        return element_id in self._by_id

    def ids(self, kind: str | None = None) -> list[str]:
        if kind is None:
            return list(self._ids)
        prefix = _PREFIX[kind] + ":"
        return [i for i in self._ids if i.startswith(prefix)]

    def __len__(self) -> int:
        return len(self._ids)


# ---------------------------------------------------------------------------
# Naming a brand-new body (primitives)
# ---------------------------------------------------------------------------


def name_new_body(feature: str, result: OpResult) -> NameMap:
    names = NameMap()
    faces = ShapeIndex(result.shape, "face")
    for tag, face in result.named_faces.items():
        names.assign(faces.canonical(face), face_id(feature, tag))
    _name_leftover_faces(feature, result.shape, names)
    derive_edges_and_vertices(result.shape, names)
    return names


def name_imported_body(label: str, shape: TopoDS_Shape) -> NameMap:
    """Names for a body that has no history (a STEP import): faces get
    ordinal tags (``F:<label>:f1`` ...) in a deterministic geometric order,
    silently, since no naming rule can apply; edges and vertices follow."""
    names = NameMap()
    for n, face in enumerate(_by_centroid(sub_shapes(shape, "face"))):
        names.assign(face, face_id(label, f"f{n + 1}"))
    derive_edges_and_vertices(shape, names)
    return names


# ---------------------------------------------------------------------------
# Carrying names through a modifying operation
# ---------------------------------------------------------------------------


def carry_names(
    feature: str,
    old_shape: TopoDS_Shape,
    old_names: NameMap,
    result: OpResult,
    consumed: Iterable[str] = (),
) -> NameMap:
    """Build the name map for ``result`` from ``old_names`` and OCCT history.

    ``consumed`` lists the element IDs the feature took as input (for a fillet,
    its edges). Faces generated from those elements are named after them.
    """
    names = NameMap()
    new_faces = ShapeIndex(result.shape, "face")

    # 1. Old faces: modified keeps the ID; untouched and still present keeps it.
    for old_face in sub_shapes(old_shape, "face"):
        old_id = old_names.id_of(old_face)
        if old_id is None or result.is_deleted(old_face):
            continue
        targets = [f for f in result.modified(old_face) if f in new_faces]
        if not targets and old_face in new_faces:
            targets = [old_face]
        for n, target in enumerate(_by_centroid(targets)):
            if names.id_of(target) is None:
                names.assign(new_faces.canonical(target), old_id if n == 0 else f"{old_id}#{n + 1}")

    # 2. Faces generated from consumed edges and vertices, then from any other
    #    old edge/vertex the kernel reports as a generator (corner blends).
    generators = list(consumed) + [
        i for i in old_names.ids("edge") + old_names.ids("vertex") if i not in consumed
    ]
    for gen_id in generators:
        if gen_id not in old_names:
            continue
        generated = [f for f in result.generated(old_names.shape_of(gen_id)) if f in new_faces]
        for n, face in enumerate(_by_centroid(generated)):
            if names.id_of(face) is None:
                tag = replaced_tag(gen_id) + ("" if n == 0 else f"#{n + 1}")
                names.assign(new_faces.canonical(face), face_id(feature, tag))

    _name_leftover_faces(feature, result.shape, names)
    derive_edges_and_vertices(result.shape, names)
    return names


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def derive_edges_and_vertices(shape: TopoDS_Shape, names: NameMap) -> None:
    """Name every edge and vertex from the IDs of the faces that meet there."""
    for kind, prefix in (("edge", EDGE), ("vertex", VERTEX)):
        groups: dict[str, list[TopoDS_Shape]] = {}
        for sub, faces in ancestors(shape, kind, "face"):
            stems = sorted({stem(names.id_of(f) or "?") for f in faces})
            groups.setdefault(f"{prefix}:{'|'.join(stems)}", []).append(sub)
        for base_id, subs in groups.items():
            # Two edges can share the same face pair (a seam edge and its
            # opposite on a cylinder). Order them geometrically so the suffix is
            # deterministic.
            for n, sub in enumerate(_by_centroid(subs)):
                names.assign(sub, base_id if n == 0 else f"{base_id}#{n + 1}")


def _name_leftover_faces(feature: str, shape: TopoDS_Shape, names: NameMap) -> None:
    leftovers = [f for f in sub_shapes(shape, "face") if names.id_of(f) is None]
    if leftovers:
        log.warning("%s: %d face(s) without a naming rule, using ordinal tags", feature, len(leftovers))
    for n, face in enumerate(_by_centroid(leftovers)):
        names.assign(face, face_id(feature, f"f{n + 1}"))


def _by_centroid(subs: list[TopoDS_Shape]) -> list[TopoDS_Shape]:
    if len(subs) <= 1:
        return list(subs)
    return sorted(subs, key=lambda s: tuple(round(c, 6) for c in _centroid(s)))


def _centroid(sub: TopoDS_Shape) -> tuple[float, float, float]:
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_VERTEX

    kind = sub.ShapeType()
    if kind == TopAbs_VERTEX:
        from OCP.BRep import BRep_Tool
        from OCP.TopoDS import TopoDS

        p = BRep_Tool.Pnt_s(TopoDS.Vertex_s(sub))
        return (p.X(), p.Y(), p.Z())
    props = GProp_GProps()
    if kind == TopAbs_EDGE:
        BRepGProp.LinearProperties_s(sub, props)
    else:
        return face_centroid(sub)
    p = props.CentreOfMass()
    return (p.X(), p.Y(), p.Z())
