"""Thin adapters: the same recipe on OCCT 8.0.1 (cadquery-ocp), NVIDIA usd-brep 1.0.1 and smlibpy 0.6.2.

Every adapter offers the same calls; run.py imports exactly one of them per process.
"""
import math


def _rot_matrix(axis, ang_deg):
    x, y, z = axis
    n = math.sqrt(x * x + y * y + z * z)
    x, y, z = x / n, y / n, z / n
    a = math.radians(ang_deg)
    c, s, C = math.cos(a), math.sin(a), 1 - math.cos(a)
    return [[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
            [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
            [z * x * C - y * s, z * y * C + x * s, c + z * z * C]]


# ---------------------------------------------------------------- OCCT
class OCCT:
    name = "occt-8.0.1"

    def __init__(self):
        from OCP import BRepPrimAPI, BRepAlgoAPI, BRepFilletAPI, BRepBuilderAPI, BRepOffsetAPI, BRepCheck
        from OCP import gp, GProp, BRepGProp, TopExp, TopAbs, TopoDS, BRepAdaptor, Bnd, BRepBndLib, GC
        self.m = locals()
        self.gp = gp
        self.TopAbs = TopAbs

    def _done(self, mk, what):
        mk.Build()
        if not mk.IsDone():
            raise RuntimeError(f"{what}: IsDone() false")
        return mk.Shape()

    def sphere(self, R):
        P = self.m["BRepPrimAPI"]
        return P.BRepPrimAPI_MakeSphere(self.gp.gp_Pnt(0, 0, 0), R).Shape()

    def box(self, a, b, c):
        P = self.m["BRepPrimAPI"]
        return P.BRepPrimAPI_MakeBox(self.gp.gp_Pnt(-a / 2, -b / 2, -c / 2), a, b, c).Shape()

    def cyl_x(self, r, x0, x1):
        gp = self.gp
        ax = gp.gp_Ax2(gp.gp_Pnt(x0, 0, 0), gp.gp_Dir(1, 0, 0))
        return self.m["BRepPrimAPI"].BRepPrimAPI_MakeCylinder(ax, r, x1 - x0).Shape()

    def cyl_z(self, r, z0, z1, x=0.0, y=0.0):
        gp = self.gp
        ax = gp.gp_Ax2(gp.gp_Pnt(x, y, z0), gp.gp_Dir(0, 0, 1))
        return self.m["BRepPrimAPI"].BRepPrimAPI_MakeCylinder(ax, r, z1 - z0).Shape()

    def stadium(self, c, L, z0, z1):
        gp, GC, B = self.gp, self.m["GC"], self.m["BRepBuilderAPI"]
        P = lambda x, y: gp.gp_Pnt(x, y, z0)
        e = []
        e.append(B.BRepBuilderAPI_MakeEdge(GC.GC_MakeSegment(P(c, -L), P(c, L)).Value()).Edge())
        e.append(B.BRepBuilderAPI_MakeEdge(GC.GC_MakeArcOfCircle(P(c, L), P(0, L + c), P(-c, L)).Value()).Edge())
        e.append(B.BRepBuilderAPI_MakeEdge(GC.GC_MakeSegment(P(-c, L), P(-c, -L)).Value()).Edge())
        e.append(B.BRepBuilderAPI_MakeEdge(GC.GC_MakeArcOfCircle(P(-c, -L), P(0, -L - c), P(c, -L)).Value()).Edge())
        w = B.BRepBuilderAPI_MakeWire()
        for ed in e:
            w.Add(ed)
        f = B.BRepBuilderAPI_MakeFace(w.Wire()).Face()
        return self.m["BRepPrimAPI"].BRepPrimAPI_MakePrism(f, gp.gp_Vec(0, 0, z1 - z0)).Shape()

    def cut(self, a, b):
        return self._done(self.m["BRepAlgoAPI"].BRepAlgoAPI_Cut(a, b), "cut")

    def rotate(self, s, axis, ang):
        gp = self.gp
        t = gp.gp_Trsf()
        t.SetRotation(gp.gp_Ax1(gp.gp_Pnt(0, 0, 0), gp.gp_Dir(*axis)), math.radians(ang))
        return self.m["BRepBuilderAPI"].BRepBuilderAPI_Transform(s, t, True).Shape()

    def scale(self, s, k):
        gp = self.gp
        t = gp.gp_Trsf()
        t.SetScale(gp.gp_Pnt(0, 0, 0), k)
        return self.m["BRepBuilderAPI"].BRepBuilderAPI_Transform(s, t, True).Shape()

    def _iter(self, s, kind):
        TopExp = self.m["TopExp"]
        ex = TopExp.TopExp_Explorer(s, kind)
        seen = []
        while ex.More():
            sh = ex.Current()
            if not any(sh.IsSame(o) for o in seen):
                seen.append(sh)
            ex.Next()
        return seen

    def edge_samples(self, s):
        A, TopoDS = self.m["BRepAdaptor"], self.m["TopoDS"]
        out = []
        for e in self._iter(s, self.TopAbs.TopAbs_EDGE):
            e = TopoDS.TopoDS.Edge(e)
            c = A.BRepAdaptor_Curve(e)
            t0, t1 = c.FirstParameter(), c.LastParameter()
            pts = []
            for f in (0.0, 0.25, 0.5, 0.75, 1.0):
                p = c.Value(t0 + (t1 - t0) * f)
                pts.append((p.X(), p.Y(), p.Z()))
            out.append((e, pts))
        return out

    def fillet(self, s, edges, r):
        mk = self.m["BRepFilletAPI"].BRepFilletAPI_MakeFillet(s)
        for e in edges:
            mk.Add(r, e)
        return self._done(mk, "fillet")

    def chamfer(self, s, edges, d):
        mk = self.m["BRepFilletAPI"].BRepFilletAPI_MakeChamfer(s)
        for e in edges:
            mk.Add(d, e)
        return self._done(mk, "chamfer")

    def shell_closed(self, s, t):
        from OCP.collections import List_TopoDS_Shape as TopTools_ListOfShape
        from OCP.BRepOffset import BRepOffset_Skin
        from OCP.GeomAbs import GeomAbs_Arc
        # OCCT has no one-call closed hollow: MakeThickSolid with no faces removed returns only the
        # offset shell. Fusion's Shell with no faces selected makes a hollow body, so: offset the
        # skin inward, close it into a solid and cut it out of the original.
        mk = self.m["BRepOffsetAPI"].BRepOffsetAPI_MakeOffsetShape()
        mk.PerformByJoin(s, -t, 1e-6, BRepOffset_Skin, False, False, GeomAbs_Arc)
        inner = self._done(mk, "offset")
        shells = self._iter(inner, self.TopAbs.TopAbs_SHELL)
        if not self._iter(inner, self.TopAbs.TopAbs_SOLID):
            ms = self.m["BRepBuilderAPI"].BRepBuilderAPI_MakeSolid(self.m["TopoDS"].TopoDS.Shell(shells[0]))
            inner = self._done(ms, "make solid")
        return self.cut(s, inner)

    def measure(self, s):
        GProp, BRepGProp = self.m["GProp"], self.m["BRepGProp"]
        vp = GProp.GProp_GProps()
        BRepGProp.BRepGProp.VolumeProperties_s(s, vp, 1e-9, False, False)
        sp = GProp.GProp_GProps()
        BRepGProp.BRepGProp.SurfaceProperties_s(s, sp, 1e-9, False)
        cm = vp.CentreOfMass()
        bb = self.m["Bnd"].Bnd_Box()
        self.m["BRepBndLib"].BRepBndLib.AddOptimal_s(s, bb, False, False)
        p0, p1 = bb.CornerMin(), bb.CornerMax()
        xmin, ymin, zmin, xmax, ymax, zmax = p0.X(), p0.Y(), p0.Z(), p1.X(), p1.Y(), p1.Z()
        ana = self.m["BRepCheck"].BRepCheck_Analyzer(s)
        return {
            "volume": vp.Mass(), "area": sp.Mass(), "cx": cm.X(), "cy": cm.Y(), "cz": cm.Z(),
            "bbox": [xmin, ymin, zmin, xmax, ymax, zmax],
            "faces": len(self._iter(s, self.TopAbs.TopAbs_FACE)),
            "edges": len(self._iter(s, self.TopAbs.TopAbs_EDGE)),
            "bodies": len(self._iter(s, self.TopAbs.TopAbs_SOLID)),
            "valid": bool(ana.IsValid()),
        }


# ---------------------------------------------------------------- usd-brep (NVIDIA SMLib, raw API)
class USDBREP:
    name = "usd-brep-1.0.1"

    def __init__(self):
        import usd_brep as u
        self.u = u

    def sphere(self, R):
        return self.u.create_sphere((0, 0, 0), R)

    def box(self, a, b, c):
        return self.u.create_box((-a / 2, -b / 2, -c / 2), a, b, c)

    def cyl_z(self, r, z0, z1, x=0.0, y=0.0):
        return self.u.create_cylinder((x, y, z0), r, z1 - z0)

    def cyl_x(self, r, x0, x1):
        cz = self.u.create_cylinder((0, 0, 0), r, x1 - x0)          # along +z from 0
        cz = self.u.rotate(cz, (0, 0, 0), (0, 1, 0), 90.0)         # now along +x
        return self.u.translate(cz, (x0, 0, 0))

    def stadium(self, c, L, z0, z1):
        u = self.u
        crv = [u.create_line_segment((c, -L, 0), (c, L, 0)),
               u.create_arc((0, L, 0), c, 0.0, 180.0),
               u.create_line_segment((-c, L, 0), (-c, -L, 0)),
               u.create_arc((0, -L, 0), c, 180.0, 360.0)]
        b = u.linear_sweep(crv, (0, 0, 1), z1 - z0)
        return u.translate(b, (0, 0, z0))

    def cut(self, a, b):
        return self.u.boolean_difference(a.copy(), b.copy())

    def rotate(self, s, axis, ang):
        return self.u.rotate(s, (0, 0, 0), axis, ang)

    def scale(self, s, k):
        return self.u.scale(s, (k, k, k))

    def edge_samples(self, s):
        out = []
        for e in s.edges():
            t0, t1 = e.parameter_range()
            out.append((e, [tuple(e.point_at(t0 + (t1 - t0) * f)) for f in (0.0, 0.25, 0.5, 0.75, 1.0)]))
        return out

    def fillet(self, s, edges, r):
        return self.u.fillet_edges(s, list(edges), radius=r, xsect_type=1)

    def chamfer(self, s, edges, d):
        # the raw API has no constant-distance chamfer on chosen edges: only chamfer_fillet (all edges)
        # or a rolling-ball "linear" cross-section (xsect_type=0), whose size is a ball radius.
        return self.u.fillet_edges(s, list(edges), radius=d, xsect_type=0)

    def shell_closed(self, s, t):
        return self.u.shell_brep(s, -t, faces_to_shell=[])

    def measure(self, s):
        mp = s.mass_properties(relative_accuracy=1e-8)
        cen = mp.get("centroid", (None, None, None))
        bb = s.bounding_box(tight=True)
        return {
            "volume": s.volume(relative_accuracy=1e-8), "area": s.area(relative_accuracy=1e-8),
            "cx": cen[0], "cy": cen[1], "cz": cen[2],
            "bbox": [*bb[0], *bb[1]],
            "faces": s.face_count(), "edges": s.edge_count(),
            "bodies": None,
            "valid": bool(s.is_manifold_solid()),
            "valid_note": "is_manifold_solid only (the wheel has no AssertValid)",
            "_mp_keys": sorted(mp.keys()) if isinstance(mp, dict) else str(type(mp)),
        }


# ---------------------------------------------------------------- smlibpy (AWV Informatik, SMLib + patches)
class SMLIBPY:
    name = "smlibpy-0.6.2"

    def __init__(self):
        import smlibpy as s
        self.s = s

    def sphere(self, R):
        return self.s.Sphere(R)

    def box(self, a, b, c):
        return self.s.Box(a, b, c)

    def cyl_z(self, r, z0, z1, x=0.0, y=0.0):
        return self.s.Cylinder(r, z1 - z0).translate(x, y, (z0 + z1) / 2)

    def cyl_x(self, r, x0, x1):
        return self.s.Cylinder(r, x1 - x0).rotate(self.s.Axis.Y, 90).translate((x0 + x1) / 2, 0, 0)

    def stadium(self, c, L, z0, z1):
        sk = self.s.Slot(2 * L + 2 * c, 2 * c, rotation=90)
        return sk.extrude(z1 - z0).translate(0, 0, z0)

    def cut(self, a, b):
        return a - b

    def rotate(self, s, axis, ang):
        A = self.s.Axis(origin=(0, 0, 0), direction=axis) if hasattr(self.s, "Axis") else None
        return s.rotate(A, ang)

    def scale(self, s, k):
        return s.scale(k)

    def edge_samples(self, s):
        out = []
        for e in s.edges():
            out.append((e, [tuple(e.point_at(f)) for f in (0.0, 0.25, 0.5, 0.75, 1.0)]))
        return out

    def fillet(self, s, edges, r):
        return s.fillet(list(edges), r, propagate=True)

    def chamfer(self, s, edges, d):
        return s.chamfer(list(edges), d, propagate=True)

    def shell_closed(self, s, t):
        return s.shell(t)

    def measure(self, s):
        mp = s.mass_properties(accuracy=1e-9)
        c = mp.center if hasattr(mp, "center") else s.center()
        bb = s.bbox()
        problems = s.check(2)
        return {
            "volume": mp.volume if hasattr(mp, "volume") else s.volume,
            "area": mp.area if hasattr(mp, "area") else s.area, "cx": c.x, "cy": c.y, "cz": c.z,
            "bbox": [bb.min.x, bb.min.y, bb.min.z, bb.max.x, bb.max.y, bb.max.z],
            "faces": len(s.faces()), "edges": len(s.edges()), "bodies": len(s.solids()),
            "valid": bool(s.is_valid(strict=True)), "problems": [str(p)[:160] for p in problems[:5]],
        }


ADAPTERS = {"occt": OCCT, "usdbrep": USDBREP, "smlibpy": SMLIBPY}
