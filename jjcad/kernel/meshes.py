"""Triangle meshes (no UI).

``benchmark_terrain`` builds the one-million-triangle benchmark scene: a
deterministic sinusoidal terrain over a 100 x 100 mm square as one
``Poly_Triangulation`` with normals. It stands in for a large STL or
3MF body (Phase 5 shows mesh bodies the same way) and exercises the
viewer's frame rate with a single large vertex buffer.
"""

from __future__ import annotations

import math

from OCP.gp import gp_Pnt
from OCP.Poly import Poly_Triangle, Poly_Triangulation

BENCHMARK_GRID = 709  # nodes per side: 2 * 708 * 708 = 1,002,528 triangles
BENCHMARK_SIZE = 100.0  # mm
BENCHMARK_HEIGHT = 6.0  # mm, amplitude of the terrain


def grid_triangle_count(nodes_per_side: int) -> int:
    return 2 * (nodes_per_side - 1) ** 2


def benchmark_terrain(nodes_per_side: int = BENCHMARK_GRID, size: float = BENCHMARK_SIZE) -> Poly_Triangulation:
    n = int(nodes_per_side)
    if n < 2:
        raise ValueError("A terrain needs at least 2 nodes per side")
    mesh = Poly_Triangulation(n * n, grid_triangle_count(n), False, True)
    half = size / 2.0
    step = size / (n - 1)
    sin, cos = math.sin, math.cos
    set_node = mesh.SetNode
    for j in range(n):
        y = j * step - half
        row = j * n + 1
        cy = cos(y / 9.0)
        for i in range(n):
            x = i * step - half
            set_node(row + i, gp_Pnt(x, y, BENCHMARK_HEIGHT * sin(x / 7.0) * cy))
    set_triangle = mesh.SetTriangle
    k = 1
    for j in range(n - 1):
        a = j * n + 1
        for i in range(n - 1):
            b = a + 1
            c = a + n
            d = c + 1
            set_triangle(k, Poly_Triangle(a, b, d))
            set_triangle(k + 1, Poly_Triangle(a, d, c))
            k += 2
            a += 1
    mesh.ComputeNormals()
    return mesh
