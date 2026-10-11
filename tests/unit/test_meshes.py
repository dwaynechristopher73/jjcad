"""The benchmark mesh: at least one million triangles, built quickly, deterministic."""

from __future__ import annotations

import time

from jjcad.kernel.meshes import BENCHMARK_GRID, benchmark_terrain, grid_triangle_count


def test_benchmark_mesh_has_a_million_triangles():
    assert grid_triangle_count(BENCHMARK_GRID) >= 1_000_000
    started = time.perf_counter()
    mesh = benchmark_terrain()
    seconds = time.perf_counter() - started
    assert mesh.NbTriangles() == grid_triangle_count(BENCHMARK_GRID) == 1_002_528
    assert mesh.NbNodes() == BENCHMARK_GRID**2 and mesh.HasNormals()
    assert seconds < 30, seconds  # about 2 s in the dev container


def test_small_terrain_is_deterministic():
    a, b = benchmark_terrain(5), benchmark_terrain(5)
    assert a.NbTriangles() == b.NbTriangles() == 32
    for i in range(1, a.NbNodes() + 1):
        assert a.Node(i).Coord() == b.Node(i).Coord()
