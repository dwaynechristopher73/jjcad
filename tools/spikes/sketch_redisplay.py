"""Chunk 1 spike (docs/PHASE2-PLAN.md 2.3): what does it cost to rebuild and
redisplay a sketch's OCCT presentation on every frame, and how exact is the
pick ray meeting the sketch plane at 100, 125 and 150 percent display scale?

Run from the repo root inside .venv::

    python tools/spikes/sketch_redisplay.py            # the redisplay timing at the current scale
    python tools/spikes/sketch_redisplay.py --scales   # the pick-ray accuracy, one subprocess per scale

The figures go to STATUS.md and set the limits of the chunk 1 UI tests.
The script opens the real host window (docks hidden) with the built-in
plugins, so the numbers come from the same GL path as the app.
"""

from __future__ import annotations

import json
import math
import os
import statistics
import subprocess
import sys
from pathlib import Path as _Path

# A build process is not Dwayne's JJ CAD: whatever it makes of JJ CAD's own data (a Session's record of commands,
# logs, crash reports) goes to the build's folder, never to %LOCALAPPDATA%\JJCAD (invariant 7; item E20, S129: a
# census run as a script filled his folder with 200 records and pushed every older one out).
os.environ.setdefault("JJCAD_DATA_DIR", str(_Path(__file__).resolve().parents[2] / ".gate" / "appdata" / "scripts"))
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

EDGE_COUNTS = (50, 400)
FRAMES = 30


def build_compound(points, offset: float):
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.gp import gp_Pnt
    from OCP.TopoDS import TopoDS_Compound

    builder = BRep_Builder()
    compound = TopoDS_Compound()
    builder.MakeCompound(compound)
    for (x0, y0), (x1, y1) in points:
        builder.Add(compound, BRepBuilderAPI_MakeEdge(gp_Pnt(x0 + offset, y0, 0), gp_Pnt(x1 + offset, y1, 0)).Edge())
    return compound


def zigzag(n: int):
    pts = []
    for i in range(n):
        pts.append(((i * 2.0, (i % 2) * 10.0), ((i + 1) * 2.0, ((i + 1) % 2) * 10.0)))
    return pts


def main() -> int:
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from OCP.AIS import AIS_Shape
    from OCP.Graphic3d import Graphic3d_ZLayerId_Topmost
    from OCP.Prs3d import Prs3d_LineAspect
    from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
    from OCP.Aspect import Aspect_TOL_SOLID

    from jjcad.core.commands import AddFeature
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry
    from jjcad.core.session import Session
    from jjcad.plugins.solid.features import BoxFeature
    from jjcad.ui.app import apply_theme
    from jjcad.ui.main_window import MainWindow
    from jjcad.ui.viewer import configure_surface_format

    configure_surface_format()
    app = QApplication(sys.argv)
    apply_theme(app)
    manager = PluginManager(registry)
    manager.load_all()
    session = Session(registry)
    window = MainWindow(session)
    for dock in window.docks.values():
        dock.hide()
    window.show()
    app.processEvents()
    QTest.qWaitForWindowExposed(window)
    canvas = window.region("canvas")
    assert canvas.scene is not None and canvas.scene.is_attached, canvas.error
    scene = canvas.scene
    session.push(AddFeature(session.document, BoxFeature("Box1", {"length": 100, "width": 40, "height": 10})))
    session.run("view.top")
    app.processEvents()
    out: dict = {"renderer": scene.renderer, "scale": canvas.devicePixelRatioF(), "canvas_px": list(scene.size())}

    def paint() -> float:
        """Request a frame and wait until the canvas has painted one (the
        app's real path: update(), then Qt composites), returning the wait."""
        n = canvas.frame_count
        t = time.perf_counter()
        canvas.update()
        app.processEvents()
        for _ in range(200):
            if canvas.frame_count > n:
                break
            QTest.qWait(1)
        return time.perf_counter() - t

    out["baseline_frame_ms"] = statistics.median([paint() for _ in range(10)]) * 1000

    if "--scales" not in sys.argv:
        colour = Quantity_Color(120 / 255, 170 / 255, 230 / 255, Quantity_TOC_sRGB)
        for n in EDGE_COUNTS:
            pts = zigzag(n)
            # strategy A: a new AIS_Shape per frame (Remove old, Display new)
            ais = None
            build_t, display_t, paint_t = [], [], []
            for frame in range(FRAMES):
                t0 = time.perf_counter()
                compound = build_compound(pts, frame * 0.1)
                t1 = time.perf_counter()
                if ais is not None:
                    scene.context.Remove(ais, False)
                ais = AIS_Shape(compound)
                ais.SetColor(colour)
                ais.Attributes().SetLineAspect(Prs3d_LineAspect(colour, Aspect_TOL_SOLID, 2.0))
                scene.context.Display(ais, False)
                scene.context.SetZLayer(ais, Graphic3d_ZLayerId_Topmost)
                t2 = time.perf_counter()
                paint_t.append(paint())
                build_t.append(t1 - t0)
                display_t.append(t2 - t1)
            out[f"A_new_ais_{n}"] = {"build_ms": statistics.median(build_t) * 1000, "display_ms": statistics.median(display_t) * 1000, "paint_ms": statistics.median(paint_t) * 1000, "total_ms": statistics.median([b + d + p for b, d, p in zip(build_t, display_t, paint_t)]) * 1000, "worst_ms": max(b + d + p for b, d, p in zip(build_t, display_t, paint_t)) * 1000}
            scene.context.Remove(ais, False)
            # strategy B: keep the AIS_Shape, SetShape and Redisplay
            ais = AIS_Shape(build_compound(pts, 0))
            ais.SetColor(colour)
            scene.context.Display(ais, False)
            scene.context.SetZLayer(ais, Graphic3d_ZLayerId_Topmost)
            paint()
            build_t, display_t, paint_t = [], [], []
            for frame in range(FRAMES):
                t0 = time.perf_counter()
                compound = build_compound(pts, frame * 0.1)
                t1 = time.perf_counter()
                ais.SetShape(compound)
                scene.context.Redisplay(ais, False)
                t2 = time.perf_counter()
                paint_t.append(paint())
                build_t.append(t1 - t0)
                display_t.append(t2 - t1)
            out[f"B_redisplay_{n}"] = {"build_ms": statistics.median(build_t) * 1000, "display_ms": statistics.median(display_t) * 1000, "paint_ms": statistics.median(paint_t) * 1000, "total_ms": statistics.median([b + d + p for b, d, p in zip(build_t, display_t, paint_t)]) * 1000, "worst_ms": max(b + d + p for b, d, p in zip(build_t, display_t, paint_t)) * 1000}
            scene.context.Remove(ais, False)
        # topmost layer: a line under the box (z = -5) is visible in the top view only on the topmost layer
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
        from OCP.gp import gp_Pnt

        edge = BRepBuilderAPI_MakeEdge(gp_Pnt(10, 20, -5), gp_Pnt(90, 20, -5)).Edge()
        for layer_name, layer in (("default", None), ("topmost", Graphic3d_ZLayerId_Topmost)):
            ais = AIS_Shape(edge)
            ais.SetColor(colour)
            ais.SetWidth(3.0)
            scene.context.Display(ais, False)
            if layer is not None:
                scene.context.SetZLayer(ais, layer)
            paint()
            from PySide6.QtGui import QImage

            w, h = scene.size()
            image = QImage.fromData(scene.dump(w, h), "PNG").convertToFormat(QImage.Format.Format_RGB888)
            px, py = scene.project(50, 20, -5)
            c = image.pixelColor(px, py)
            out[f"layer_{layer_name}_pixel_at_hidden_line"] = [c.red(), c.green(), c.blue()]
            scene.context.Remove(ais, False)
        paint()
    else:
        # pick-ray accuracy: known plane points -> pixel -> ray -> plane
        from jjcad.core.sketch import origin_plane

        plane = origin_plane("XY")
        errors = []
        for view in ("top", "iso"):
            session.run(f"view.{view}")
            app.processEvents()
            for (x, y) in [(0, 0), (100, 40), (50, 20), (-30, 70), (12.345, -6.789)]:
                px, py = scene.project(x, y, 0)
                logical = canvas.from_device(px, py)
                dpx, dpy = canvas.to_device(logical)  # the round trip the widget does on a mouse event
                xe, ye, ze, vx, vy, vz = scene.view.ConvertWithProj(int(dpx), int(dpy))
                hit = plane.ray_hit((xe, ye, ze), (vx, vy, vz))
                errors.append({"view": view, "point": [x, y], "hit": list(hit), "error_mm": math.dist((x, y), hit), "mm_per_px": 1.0 / max(1e-9, scene.view.Camera().Scale() / 2 / max(scene.size()[1], 1) * 0 + 1) if False else None})
        # one pixel's worth in mm at this zoom, from two neighbouring pixels on the plane
        xe, ye, ze, vx, vy, vz = scene.view.ConvertWithProj(100, 100)
        a = plane.ray_hit((xe, ye, ze), (vx, vy, vz))
        xe, ye, ze, vx, vy, vz = scene.view.ConvertWithProj(101, 100)
        b = plane.ray_hit((xe, ye, ze), (vx, vy, vz))
        out["mm_per_physical_pixel"] = math.dist(a, b)
        out["errors"] = errors
        out["max_error_mm"] = max(e["error_mm"] for e in errors)
    session.dirty = False
    window.close()
    manager.unload_all()
    print(json.dumps(out))
    return 0


def run_scales() -> None:
    for scale in ("1", "1.25", "1.5"):
        env = dict(os.environ, QT_SCALE_FACTOR=scale)
        env.pop("QT_ENABLE_HIGHDPI_SCALING", None)
        proc = subprocess.run([sys.executable, os.path.abspath(__file__), "--scales"], env=env, capture_output=True, text=True, cwd=REPO, timeout=300)
        if proc.returncode != 0:
            print(f"scale {scale}: failed\n{proc.stderr}")
            continue
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        print(f"scale {scale}: ratio {data['scale']}, canvas {data['canvas_px']} px, {data['mm_per_physical_pixel']:.4f} mm per physical pixel, max error {data['max_error_mm']:.6f} mm")
        for e in data["errors"]:
            print(f"   {e['view']:4} {e['point']} -> {['%.6f' % v for v in e['hit']]}  error {e['error_mm']:.6f} mm")


if __name__ == "__main__":
    if "--scales" in sys.argv and "QT_SCALE_FACTOR" not in os.environ:
        run_scales()
        sys.exit(0)
    sys.exit(main())
