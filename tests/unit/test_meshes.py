"""The benchmark mesh: at least one million triangles, built quickly, deterministic."""

from __future__ import annotations

import time

import pytest

from jjcad.kernel.meshes import BENCHMARK_GRID, benchmark_terrain, grid_triangle_count


@pytest.mark.timing
def test_benchmark_mesh_has_a_million_triangles():
    assert grid_triangle_count(BENCHMARK_GRID) >= 1_000_000
    timings = []
    for _attempt in range(2):  # built twice, the faster judged (decision 168)
        started = time.perf_counter()
        mesh = benchmark_terrain()
        timings.append(time.perf_counter() - started)
    seconds = min(timings)
    print(f"benchmark mesh built in {seconds:.2f} s, the faster of 2 (the slower {max(timings):.2f} s; limit 30 s)")
    assert mesh.NbTriangles() == grid_triangle_count(BENCHMARK_GRID) == 1_002_528
    assert mesh.NbNodes() == BENCHMARK_GRID**2 and mesh.HasNormals()
    assert seconds < 30, seconds  # about 2 s in the dev container


def test_small_terrain_is_deterministic():
    a, b = benchmark_terrain(5), benchmark_terrain(5)
    assert a.NbTriangles() == b.NbTriangles() == 32
    for i in range(1, a.NbNodes() + 1):
        assert a.Node(i).Coord() == b.Node(i).Coord()
