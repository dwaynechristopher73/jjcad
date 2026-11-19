"""Chunk 6b item F14 spike: is a sketch point's marker drawn whole at every sub-pixel place?

A sketch point shows two OCCT markers at its centre: Aspect_TOM_PLUS at scale 1.5 (the vertex of its styled shape) and
Aspect_TOM_O at scale 7/3 (the free-point circle), each a 13 x 13 px point sprite of 1 px strokes (OCCT 7.8.1,
Graphic3d_MarkerImage::StandardMarker). The sprite samples its texture from gl_PointCoord with no snapping of the centre
to the pixel grid, so at some fractional centres each fragment samples on a texel edge.

This lays out a 10 x 10 grid of points whose screen positions step by a tenth of a pixel in x and in y on top of a
25 px pitch (the camera's own projection, unrounded, after the look-at animation ends), so one frame holds every
fractional place; it counts each marker's lit pixels in a 17 x 17 window, its longest row and column (the plus's bars)
and the distinct shapes, in three pictures: OCCT's dump, the widget's framebuffer and the screen. Run from the repo root
inside .venv::

    python tools/spikes/sketch_point_marker.py                  # a tenth of a pixel per point in x and in y
    python tools/spikes/sketch_point_marker.py --fine-y         # a hundredth of a pixel per point in y (--fine-x: in x)
    python tools/spikes/sketch_point_marker.py --clicked        # points made as a click makes them (a whole pixel)
    python tools/spikes/sketch_point_marker.py --bitmap         # caps.pntSpritesDisable: OCCT's glBitmap path
    python tools/spikes/sketch_point_marker.py --snap           # the pixel-snapping program on the point aspects
    (--grid keeps the sketch grid; --zoom=6 zooms the scene in first; --declarations prints OCCT's GLSL declarations)

It opens the real window, so the figures come from the app's GL path; it writes the pictures to test-output/.

Results on Dwayne's PC (NVIDIA GeForce RTX 3060 Ti, 2026-11-08, build session PL13, before the fix in scene.py):
every point at a tenth or a hundredth of a pixel in x or y, zoomed or not, grid or not: 100 of 100 markers whole (45 lit
pixels, both bars 11 px); points made as clicks make them, on the exact corner of a pixel: 35 to 45 lit, the longest row
down to 5 px (the cross bar gone), the same in all three pictures, as p2c4's views in F12's run; --bitmap: nothing drawn
(0 lit) in the app's GLSL context; --snap: the clicked points 100 of 100 whole, and the fine sweeps' pictures with and
without it pixel-identical along x, along y one marker on an exact edge moved one pixel (whole either way). After the fix
(scene.py's _sketch_point_aspect) a plain --clicked run gives 100 of 100 whole.
"""

from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path as _Path

# A build process is not Dwayne's JJ CAD: whatever it makes of JJ CAD's own data (a Session's record of commands,
# logs, crash reports) goes to the build's folder, never to %LOCALAPPDATA%\JJCAD (invariant 7; item E20, S129: a
# census run as a script filled his folder with 200 records and pushed every older one out).
os.environ.setdefault("JJCAD_DATA_DIR", str(_Path(__file__).resolve().parents[2] / ".gate" / "appdata" / "scripts"))

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if not os.path.isdir(os.path.join(REPO, "jjcad")):
    REPO = os.getcwd()
sys.path.insert(0, REPO)

SNAP_VERTEX = """
uniform vec4 occViewport;
void main()
{
  vec4 aPos = occProjectionMatrix * occWorldViewMatrix * occModelWorldMatrix * occVertex;
  vec2 aWin = (aPos.xy / aPos.w * 0.5 + 0.5) * occViewport.zw;
  float anOdd = 0.5 * mod (occPointSize, 2.0);  // an odd sprite on a pixel's centre, an even one on its corner
  aWin = floor (aWin + vec2 (0.5 - anOdd)) + vec2 (anOdd);
  aPos.xy = (aWin / occViewport.zw * 2.0 - 1.0) * aPos.w;
  gl_Position = aPos;
}
"""
SNAP_FRAGMENT = """
uniform sampler2D occSamplerPointSprite;
void main()
{
  vec4 aColor = occColor;
  aColor.a *= occTexture2D (occSamplerPointSprite, vec2 (gl_PointCoord.x, 1.0 - gl_PointCoord.y)).a;
  if (aColor.a <= 0.1) discard;
  occSetFragColor (aColor);
}
"""
PITCH = 25.0  # pixels between neighbouring points
STEP = 0.1  # the extra fraction of a pixel per column and per row
HALF = 8  # the window round each marker: 17 x 17


def main() -> int:
    from PIL import Image
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry
    from jjcad.core.session import Session
    from jjcad.ui.app import apply_theme
    from jjcad.ui.main_window import MainWindow
    from jjcad.ui.viewer import configure_surface_format

    import faulthandler

    faulthandler.dump_traceback_later(120, exit=True)  # a stall prints where it is and ends the run
    bitmap = "--bitmap" in sys.argv
    configure_surface_format()
    app = QApplication(sys.argv)
    apply_theme(app)
    PluginManager(registry).load_all()
    session = Session(registry)
    window = MainWindow(session)
    window.resize(1300, 720)
    window.show()
    app.processEvents()
    QTest.qWaitForWindowExposed(window)
    canvas = window.region("canvas")
    scene = canvas.scene
    assert scene is not None and scene.is_attached, canvas.error
    if bitmap:
        scene.driver.ChangeOptions().pntSpritesDisable = True
    session.invoke("sketch.create")
    QTest.qWait(300)
    px, py = scene.origin_plane_pixel("XY")
    QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=canvas.from_device(px, py).toPoint())
    QTest.qWait(300)
    assert session.mode == "sketch", session.mode
    editor = session.active_sketch
    if "--grid" not in sys.argv:
        editor.set_option("grid", False)
    plane = editor.plane
    zoom = next((float(a.split("=", 1)[1]) for a in sys.argv if a.startswith("--zoom=")), 1.0)
    if zoom != 1.0:  # the scene's own zoom, as a wheel notch zooms (p2c4's framing)
        QTest.qWait(1500)
        scene.zoom(zoom)
        app.processEvents()

    def screen(x: float, y: float) -> tuple[float, float]:
        """A sketch point to the render target's pixels, unrounded (V3d_View.Convert rounds): the camera's projection
        to normalised device coordinates, then the viewport; y counted down from the top."""
        from OCP.gp import gp_Pnt

        w, h = scene.size()
        p = scene.view.Camera().Project(gp_Pnt(*plane.to_3d(x, y)))
        return (p.X() + 1.0) / 2.0 * w, (1.0 - p.Y()) / 2.0 * h

    # the look-at animation ends before the scale is read: the projection still for half a second
    last, still = None, 0
    for _ in range(100):
        app.processEvents()
        QTest.qWait(50)
        now = (screen(0, 0), screen(10, 0), screen(0, 10))
        still = still + 1 if now == last else 0
        last = now
        if still >= 10:
            break
    ratio = canvas.devicePixelRatioF()
    (x0, y0), (x1, y1), (x2, y2) = last
    a, b, c, d = (x1 - x0) / 10, (x2 - x0) / 10, (y1 - y0) / 10, (y2 - y0) / 10  # screen = J (x, y), J = [[a, b], [c, d]]
    det = a * d - b * c
    targets = []
    fine = next((axis for axis in ("x", "y") if f"--fine-{axis}" in sys.argv), "")
    for i in range(10):
        for j in range(10):
            sx, sy = (i - 5) * (PITCH + STEP), (j - 5) * (PITCH + STEP)
            if fine:  # a hundredth of a pixel per point along one axis, the other on the 25 px pitch
                k = i * 10 + j
                sx, sy = (i - 5) * PITCH + (k * 0.01 if fine == "x" else 0.0), (j - 5) * PITCH + (k * 0.01 if fine == "y" else 0.0)
            targets.append(((d * sx - b * sy) / det, (-c * sx + a * sy) / det))
    if "--clicked" in sys.argv:  # as a click makes a point: a whole logical pixel through the canvas's own conversion
        from PySide6.QtCore import QPointF

        base = canvas.plane_to_screen(plane, 0.0, 0.0)
        targets = [
            canvas.plane_point_under_cursor(QPointF(base.x() + (i - 5) * PITCH, base.y() + (j - 5) * PITCH), plane) for i in range(10) for j in range(10)
        ]
    for x, y in targets:
        editor.sketch.add_point((x, y), linetype="normal")
    editor.commit("Points")
    if "--snap" in sys.argv:  # a vertex shader that puts each sprite's centre on a pixel centre
        from OCP.Graphic3d import Graphic3d_ShaderObject, Graphic3d_ShaderProgram, Graphic3d_TOS_FRAGMENT, Graphic3d_TOS_VERTEX
        from OCP.TCollection import TCollection_AsciiString

        program = Graphic3d_ShaderProgram()
        vertex = (
            SNAP_VERTEX.replace("void main()", "void main() { undefined_name; }\nvoid main2()") if "--declarations" in sys.argv else SNAP_VERTEX
        )  # OCCT prints the whole source on an error
        program.AttachShader(Graphic3d_ShaderObject.CreateFromSource_s(Graphic3d_TOS_VERTEX, TCollection_AsciiString(vertex)))
        program.AttachShader(Graphic3d_ShaderObject.CreateFromSource_s(Graphic3d_TOS_FRAGMENT, TCollection_AsciiString(SNAP_FRAGMENT)))
        entry = scene._sketches[editor.name]
        for ais in [entry["points"], *entry["styles"].values()]:
            if ais is not None:
                ais.Attributes().PointAspect().Aspect().SetShaderProgram(program)
                scene.context.Redisplay(ais, False)
        scene.redraw()
    for _ in range(10):
        canvas.update()
        app.processEvents()
        QTest.qWait(60)
    w, h = scene.size()
    os.makedirs(os.path.join(REPO, "test-output"), exist_ok=True)
    tag = "_".join(a.strip("-").replace("=", "") for a in sys.argv[1:]) or "plain"
    pictures = {"dump": Image.open(io.BytesIO(scene.dump(w, h, decorations=False))).convert("RGB")}
    framebuffer = getattr(canvas, "grabFramebuffer", None)
    if callable(framebuffer):
        pictures["framebuffer"] = qimage_to_pil(framebuffer())
    g = canvas.mapToGlobal(QPoint(0, 0))
    grab = QGuiApplication.primaryScreen().grabWindow(0, g.x(), g.y(), canvas.width(), canvas.height())
    pictures["screen"] = qimage_to_pil(grab.toImage())
    centres = [screen(x, y) for x, y in targets]
    out = {
        "path": "glBitmap (pntSpritesDisable)" if bitmap else "point sprites",
        "renderer": scene.renderer,
        "ratio": ratio,
        "jacobian": [round(a, 4), round(b, 4), round(c, 4), round(d, 4)],
        "scene_px": [w, h],
        "canvas_px": [canvas.width(), canvas.height()],
    }
    for name, image in pictures.items():
        image.save(os.path.join(REPO, "test-output", f"f14_spike_{tag}_{name}.png"))
        out[name] = analyse(image, centres, 1.0 if name != "screen" else 1.0 / ratio)  # the centres are in device pixels
    print(json.dumps(out), flush=True)
    os._exit(0)  # no close: the design is unsaved and closing would ask


def qimage_to_pil(qimage):
    from PIL import Image
    from PySide6.QtCore import QBuffer, QIODevice

    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    qimage.save(buffer, "PNG")
    return Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGB")


def analyse(image, centres, ratio) -> dict:
    """Each marker's lit pixels in a 17 x 17 window round its centre; a whole one has the most."""
    w, h = image.size
    background = image.getpixel((5, h - 5))
    rows = []
    for sx, sy in centres:
        cx, cy = sx * ratio, sy * ratio
        lit = set()
        for dx in range(-HALF, HALF + 1):
            for dy in range(-HALF, HALF + 1):
                u, v = int(cx) + dx, int(cy) + dy
                if 0 <= u < w and 0 <= v < h and max(abs(p - q) for p, q in zip(image.getpixel((u, v)), background)) > 60:
                    lit.add((dx, dy))
        by_row = {}
        by_col = {}
        for dx, dy in lit:
            by_row[dy] = by_row.get(dy, 0) + 1
            by_col[dx] = by_col.get(dx, 0) + 1
        rows.append(
            {
                "fx": round(cx % 1, 3),
                "fy": round(cy % 1, 3),
                "lit": len(lit),
                "long_row": max(by_row.values(), default=0),
                "long_col": max(by_col.values(), default=0),
                "pattern": tuple(sorted(lit)),
            }
        )
    patterns = {}
    for r in rows:
        shape = tuple(sorted((dx - min(p[0] for p in r["pattern"]), dy - min(p[1] for p in r["pattern"])) for dx, dy in r["pattern"])) if r["pattern"] else ()
        patterns.setdefault(shape, []).append((r["fx"], r["fy"]))
    common = max(patterns.items(), key=lambda kv: len(kv[1]))[0] if patterns else ()
    others = {len(k): v for k, v in patterns.items() if k != common}
    return {
        "markers": len(rows),
        "lit_min_max": [min(r["lit"] for r in rows), max(r["lit"] for r in rows)],
        "long_row_min_max": [min(r["long_row"] for r in rows), max(r["long_row"] for r in rows)],
        "long_col_min_max": [min(r["long_col"] for r in rows), max(r["long_col"] for r in rows)],
        "fx_range": [min(r["fx"] for r in rows), max(r["fx"] for r in rows)],
        "fy_range": [min(r["fy"] for r in rows), max(r["fy"] for r in rows)],
        "shapes": len(patterns),
        "common_shape_markers": len(patterns.get(common, [])),
        "other_shapes": {str(k): sorted(v)[:12] for k, v in others.items()},
    }


if __name__ == "__main__":
    raise SystemExit(main())
