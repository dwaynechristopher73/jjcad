# JJ CAD: Where Python Stops and Native Code Starts

Research report, 18 Oct 2026. Source: CAD/CAM BUILD Project chat (extended research). Planning input for the roadmap update at Phase 2 close-out.

**Bottom line: keep JJ CAD's UI, document model, sketcher logic, add-on system and post-processors in Python. Hand every heavy loop to proven C++ libraries that already have Python bindings, and run the biggest engines (slicing, toolpath generation, stock simulation, scan reconstruction) as separate background processes behind one stable, swappable interface.** You will rarely write native code yourself. Your main job is to choose the right libraries and to fix the interfaces (a toolpath format, an engine contract and an add-on manifest) while you are still building the sketcher.

## TL;DR
- **Python is fine for about 80% of JJ CAD.** Severe lag comes from geometry inner loops: offsetting, toolpath math, stock simulation, slicing, mesh booleans and scan reconstruction. All of these already exist as C++ libraries with Python bindings: OpenCascade, Clipper2, OpenCAMLib, Manifold, Open3D and COLMAP. On the FreeCAD Forum, adaptive-clearing developer kreso-t profiled his pure-Python version and found clipping took only about 10% of the total time. In his test, 1 million calls took 15 s in Python and 0.9 s in C++, about 15x faster.
- **Default to C++ with nanobind bindings for native code.** Use Rust (via PyO3) only where the best library is already Rust, such as leather nesting with jagua-rs/sparrow. Use GPU code for the viewport and stock simulation, and CUDA only for scan reconstruction. Python 3.14's free-threading is officially supported, which helps with background work, but it does not replace native kernels.
- **Fix these in the core now:** a canonical toolpath format that you can edit before it becomes G-code, data-driven machine and post-processor definitions, an engine-process contract, scanner input adapters, and a versioned add-on manifest with declared permissions. Keep AGPL/GPL engines such as CuraEngine, PrusaSlicer and CAMotics out of the core process, so future add-on distribution stays unblocked.

---

## A. One-screen executive summary

**Recommended architecture:** a Python app (PySide6/Qt) owns the UI and the document. It talks to swappable engines through one in-house API. Light engines run in-process as compiled extensions; heavy ones run as worker processes. Machines, post-processors, scanners and expansion packs are plug-ins described by manifest files, not by changes to core code.

| # | Decision | Recommendation |
|---|---|---|
| 1 | Geometry kernel | OpenCascade (OCCT) via OCP/build123d. OCCT 8.0.1 shipped 30 July 2026 under LGPL-2.1 with an exception. Hide it behind a `Kernel` interface so you could swap it later. |
| 2 | Native language | C++ by default (the whole CAD/CAM ecosystem is C++), bound with nanobind. Rust only when the best library is Rust. |
| 3 | Heavy-engine isolation | Slicer, CAM generator, stock simulator and scan pipeline run as separate processes with a job queue, so the UI never freezes and a crash never kills your model. |
| 4 | Toolpath format | One internal toolpath format (moves, arcs, feeds, tool, operation ID). Preview, edit, simulation and every post-processor read it. G-code is only an output (and an import). |
| 5 | Post-processors | Fusion-style: one script per machine plus a data file (axes, limits, arc support, units), loaded at runtime. |
| 6 | Licensing firewall | Core links only permissive or LGPL libraries. AGPL/GPL tools run as separate executables you call. |
| 7 | Add-on system | Versioned manifest (id, version, API version, permissions, dependency wheels), modeled on Blender's `blender_manifest.toml`. Public API kept separate from internals. |

---

## B. Subsystem table

"Python OK?" means pure Python with no compiled help.

| Subsystem | Python OK? | Language / engine | Library (license) | Why | When |
|---|---|---|---|---|---|
| B-rep kernel (solids, fillets, STEP) | No | C++ via bindings | OCCT via OCP / build123d (LGPL-2.1 + exception; build123d Apache-2.0) | Decades of kernel work; nothing else open is comparable | Now (already in use) |
| Sketch constraint solver | Logic yes, solver no | C++ via bindings | planegcs (FreeCAD's solver, LGPL-2.1+). Avoid SolveSpace's solver (GPLv3) in-process | Iterative solving of hundreds of equations; must feel instant | Now (Phase 2) |
| 2D offset / polygon booleans | No | C++ (Rust port exists) | Clipper2 (Boost BSL-1.0) | Basis of every pocket, kerf, knife and nesting operation; integer-robust | Now (Phase 2) |
| 2.5D toolpaths (pocket, contour, adaptive) | Orchestration only | C++ extension or worker | Clipper2 core; ideas from FreeCAD's adaptive (C++ + Clipper) and libarea (BSD-3) | Python overhead dominated runtime in the FreeCAD adaptive profile | Phase 3 (CAM) |
| 3D toolpaths (drop-cutter, waterline) | No | C++ | OpenCAMLib (LGPL-2.1; pybind11 port under way) | Cutter-vs-triangle contact at millions of points | CAM phase |
| 4/5-axis toolpaths | No | C++ (custom) | No mature permissive open library; build on OCCT + OpenCAMLib ideas | Collision and tool-axis math are heavy | Later |
| Stock-removal simulation | No | C++ or GPU compute (tri-dexel) | Own tri-dexel engine. CAMotics (GPLv2+, 3-axis only) only as external reference | Real-time needs parallel boolean ops on millions of dexels | CAM phase |
| G-code generate / parse / stream | Generate and stream: yes. Parsing 1M+ lines: vectorize or native | Python + numpy; small C++/Rust parser later | Own code; machine profiles | Streaming is I/O-bound; parsing huge files to GPU buffers is not | CAM phase |
| FDM slicing | No | External engine process | CuraEngine CLI (AGPL-3.0) or PrusaSlicer/OrcaSlicer CLI (AGPL-3.0) | Mature; building your own is years of work | Printing phase |
| Resin (DLP/SLA) slicing | Partly (numpy rasterize) | Python + numpy/Manifold, or PrusaSlicer SLA CLI | Manifold (Apache-2.0); PrusaSlicer for supports | Per-layer image rasterization vectorizes well | Printing phase |
| Mesh booleans / repair | No | C++ | Manifold (`manifold3d`, Apache-2.0); MeshLib (commercial) alternative | Guaranteed-manifold output; sub-second unions on million-triangle meshes in 2026 benchmarks | Printing / mesh phases |
| Point clouds and surface reconstruction | No | C++ (+CUDA for photogrammetry) | Open3D (MIT), COLMAP (BSD; CUDA for dense), Meshroom/AliceVision (MPL-2.0, CUDA required) | Millions of points, GPU stereo matching | Scan pack |
| Mesh to NURBS / editable CAD | No | Commercial or semi-manual | No robust open-source auto-surfacer; quad remesh via AutoRemesher (MIT) | Unsolved in open source; even Rhino says it is not automatic reverse-engineering software | Scan pack, later |
| Leather nesting / yield | No | Rust or C++ worker | jagua-rs (MPL-2.0, holes + quality zones), sparrow (MIT) via `spyrrow`; libnest2d (LGPL-3.0) | NP-hard search; millions of collision checks per second | Leather phase |
| Real-time viewport | Python drives, GPU draws | OCCT viewer (current) | Current stack | GPU does the work; Python only uploads buffers | Done / extend |
| Photoreal rendering | No | External renderer | Blender Cycles (GPL, separate process) | Path tracing is pure GPU work | Later pack |
| Generative design / topology optimization | No | C++/GPU solver worker | Choose later | Heavy finite-element solves | Later pack |

---

## C. Architecture sketch

```
+------------------------ JJ CAD (Python process) ------------------------+
| UI (PySide6/Qt) - Viewport - Timeline/history - Commands/undo            |
| Document model (parametric features, sketches, CAM setups, units mm/in)  |
|                    v  JJ CAD Public API (versioned)                      |
| Service interfaces:  Kernel | Solver | Toolpath | Sim | Slicer | Nester  |
|                      Renderer | Scanner | Machine/Post                    |
+--------+----------------------+----------------------+-------------------+
         | in-process (fast)    | worker processes     | plug-in registry
   OCCT/OCP, planegcs,      CAM engine, stock sim,   Expansion packs,
   Clipper2, Manifold       slicer CLIs, nester,     3rd-party add-ons,
                            scan reconstruction      machine defs, scanners
```

- **Service interfaces (the swap points).** Each heavy job is an abstract interface in Python, such as `ToolpathEngine.generate(setup) -> Toolpath`. Implementations register by name, so OpenCAMLib, your own C++ engine or a future commercial engine can sit side by side and be chosen per operation.
- **In-process vs. process-separated.** In-process: anything called hundreds of times per second (solver drags, offset previews). Separate process: anything that can run for seconds or crash (slicing, 3D CAM, simulation, scan reconstruction, nesting). Data crosses as files (STEP/3MF/STL) or shared-memory numpy arrays; the UI shows progress and a cancel button.
- **Machine and post-processor layer.** A machine definition (TOML/JSON) holds kinematics, travel, axes, units, arc support, max feeds and controller dialect. A post script (Python) receives events from the toolpath format, as Fusion's posts do. Starter posts: GRBL/grblHAL/FluidNC, LinuxCNC, Mach4, Masso, Marlin/Klipper, GRBL-laser, Ruida (via exported file or vendor tool), HPGL for plotters and knives. Adding a machine means adding files, not core code.
- **Scanner input adapters.** Baseline adapter is file import (PLY, OBJ, STL, 3MF, E57). Optional adapters wrap vendor SDKs or a COLMAP/Meshroom run. Every adapter outputs a mesh or point cloud plus units and scale confidence.
- **Plug-in system.** Expansion packs (yours) and third-party add-ons use the same manifest and public API. Your packs get no private shortcuts.

---

## D. Toolpath preview + edit plan

1. **Toolpath format (Python dataclasses + numpy arrays).** Per move: type (rapid, feed, arc CW/CCW, plunge, laser on/off, knife lift/rotate, extrude), XYZ(ABC), feed, spindle/power, tool ID, operation ID. Arcs stay true arcs. Every editor and post works on this format.
2. **Backplot and step-through.** All moves in one GPU vertex buffer, coloured by move type or feed. Step-through changes how many vertices are drawn; instant even at millions of segments.
3. **Edit tools** (Python, on the format, re-posted afterwards): trim, delete, reorder operations or segments, change feeds/speeds, insert moves, change lead-ins, re-link rapids. G-code import parses into the same format, so outside G-code can be edited too.
4. **Stock-removal simulation (native).** Tri-dexel model (material stored as depth intervals along X, Y and Z rays): less memory than voxels, fast booleans. C++ (OpenMP) first, GPU later. 3-axis first, then lathe, then 4/5-axis.
5. **Collision/gouge checks.** Holder and shank vs stock and fixture via mesh distance queries in C++; gouge check compares final dexel stock with the target part.
6. **Process-specific previews.** Laser, knife, plotter: 2D with kerf/blade offset, knife-tangent arrows, pen up/down. 3D print: per layer with line width/height. Same viewer.

**Precision and huge files**
- Store mm as double internally; convert only at display and post time.
- Clipper2 is int64 internally; a 1 nm scale still covers a 6,096 mm (20 ft) table with headroom. Choose scale per job.
- Arc fitting (G2/G3) with per-machine tolerance: about 0.001 mm for watch parts, 0.01-0.05 mm for plotter/router work. Off for controllers that dislike arcs (e.g., HPGL).
- Huge files (10 x 20 ft plotter jobs, multi-million-line prints): stream to the controller line by line; parse into chunked numpy arrays with level-of-detail for display; native parser only if a 1M+ line file takes more than a few seconds.

---

## E. Scan-to-part plan

| Tier | Recommendation | Why |
|---|---|---|
| Budget / start now | Phone or DSLR photogrammetry with turntable, markers and matte scan spray, processed by COLMAP or Meshroom on an NVIDIA GPU | Cheapest; good for larger parts. Scale needs a reference. |
| High-detail (watch parts, small hardware) | Turntable blue structured-light scanner (e.g., Revopoint MINI 2 class: 0.02 mm single-frame precision, 0.05 mm accuracy, about $829) | Beats photogrammetry on tiny, shiny, featureless metal parts. Exports standard mesh formats. |
| Larger parts (engine-block patterns) | Handheld structured-light or laser-line scanner, or photogrammetry with coded targets | Coverage over detail |
| Skip for precision work | Depth cameras (RealSense/OAK-D class), NeRF/Gaussian splats | Fine for visuals; not dimensionally reliable for machining yet. Optional adapter only. |

Spec-sheet precision/accuracy numbers are per-frame marketing figures. Verify with a gauge block or known part and record the measured error in the scan metadata.

**Pipeline (each stage swappable)**
1. Acquire: file import or vendor SDK adapter; photos via COLMAP or Meshroom. Call OpenMVS (AGPL-3.0) only as an external tool.
2. Clean and reconstruct: Open3D (outlier removal, ICP alignment, Poisson reconstruction).
3. Repair and decimate: Manifold.
4. Branch: (b) 3D print - repaired mesh to slicer engine; (c) CNC direct from mesh - OpenCAMLib drop-cutter/waterline on triangles; (a) editable CAD - prismatic parts: RANSAC primitive fitting then rebuild as real OCCT features (realistic path for gears, brackets, watch cases); organic parts: quad remesh then NURBS patches, with a commercial tool (Shining3D EXModel, Power Surfacing RE, Resurf) as an alternative adapter.
5. Leather: scan a hide and convert its outline and flaw zones into the nesting container (jagua-rs supports holes and inferior-quality zones).

---

## F. Expansion-pack / add-on readiness checklist (decide now)

- Public API package (`jjcad.api`) separate from internals, semantic versioning. Add-ons import only this.
- Manifest per add-on: id, version, API min/max, type (pack/add-on/machine/post/scanner/theme), entry point, declared permissions (files, network, camera, machine-control), bundled wheels.
- Extension-point registry: commands, feature types, CAM operations, toolpath engines, posts, machine definitions, importers/exporters, scanner adapters, renderers, nesters.
- Document schema versioning: every saved feature records its owner add-on and version, with a migration hook; files open even if an add-on is missing (keep data, show a placeholder).
- Engine contract: JSON/Arrow message spec for worker processes (job, progress, cancel, result, error). Native add-ons ship a wheel or a standalone executable that speaks the contract; the executable route is safest for third-party native code.
- Units policy: core stores mm; the API always takes explicit units.
- Threading rule: the UI thread never runs heavy geometry; everything heavy goes through a job queue.
- Licensing rule: core and API are own code plus permissive/LGPL libraries only. Written down.
- Python ABI policy: pin one CPython minor version per release; native add-on wheels target it or use the stable ABI (nanobind supports it). Free-threaded stable ABI arrives in Python 3.15 (PEP 803).

---

## G. Roadmap insertion (research view)

| Stage | Add | Native work |
|---|---|---|
| Sketcher | planegcs solver; Clipper2 offsets; public API, plug-in registry, manifest format, job queue/worker skeleton, units policy; scikit-build-core + CMake + vcpkg template with one tiny nanobind module | Build tooling only |
| 2.5D CAM + posts | Toolpath format, backplot viewer, post framework (GRBL, LinuxCNC, laser, HPGL), arc fitting, G-code import, sender/streamer | Clipper2-based pocket/contour/adaptive in C++ |
| Sim + 3D CAM | Tri-dexel stock sim, collision checks, OpenCAMLib 3D finishing, toolpath editing | Sim engine (C++, GPU later) |
| Printing | Slicer adapter (CuraEngine/PrusaSlicer CLI as external process), resin slicing via Manifold, G-code preview reuse | None (external engines) |
| Multi-axis / lathe / large gantry | Lathe ops, 4th axis, machine kinematics files, huge-file streaming/LOD | 4/5-axis engine |
| Packs (any order) | Scan, leather (nesting via jagua-rs/sparrow, fold preview, clicker die), render, electronics, sculpt, generative | Mostly wrapped libraries |

**Packaging for a solo builder:** MSVC Build Tools 2022, scikit-build-core + CMake, vcpkg for C++ dependencies. PyInstaller first, Nuitka later if needed. nanobind for new bindings (faster builds, smaller binaries, lower overhead than pybind11; measure Windows build times). Prototype numeric kernels in Numba or numpy before writing C++. Skip Mojo; Rust/PyO3 only to wrap Rust libraries.

**Python trajectory:** Python 3.14 made free-threading officially supported but optional (about 5-10% single-thread penalty, 15-20% more memory, no JIT). It will make background threads cheaper but not make inner loops fast. Design for workers now; free-threading becomes a later bonus once PySide6, OCP and numpy support it.

---

## H. Top risks + mitigations

| Risk | Mitigation |
|---|---|
| UI freezes on heavy ops | No heavy geometry on the UI thread; worker processes with progress/cancel. |
| Licensing contamination (AGPL/GPL in CuraEngine, PrusaSlicer/OrcaSlicer, CAMotics, OpenMVS, SolveSpace, GPL CGAL modules) | Personal use is unaffected; GPL/AGPL duties apply on distribution. Run these only as separate executables and keep the core permissive/LGPL. Confirm with a lawyer before any public release. |
| Kernel lock-in to OCCT | `Kernel` interface plus STEP as interchange. |
| Python version churn breaking native wheels | Pin one Python per release; stable ABI where possible; separate executables for third-party native code. |
| Scan accuracy misread as CAD-accurate | Store measured scan error in metadata; verify scale with a reference artifact; prefer feature rebuilding over raw meshes for precision parts. |
| Precision at the extremes (micron watch parts vs 20 ft gantry) | Per-machine tolerances, double precision, integer-scaled Clipper2, simulation compared against target before posting. |
| Fragile/unmaintained deps (OpenCAMLib PyPI wheels only to Python 3.11; libnest2d low activity) | Vendor and build them via the CMake template; keep alternatives behind the same interface. |
| Scope explosion | Ship each module as a pack against the frozen public API; build only what you'll use this year. |

**Rough lag thresholds (rule of thumb):** pure-Python per-element loops feel instant below about 10^4-10^5 elements per interaction and lag noticeably around 10^6 (1M toolpath segments, 1M mesh triangles, a few hundred thousand polygon vertices offset repeatedly, multi-million-line G-code). Above that, use numpy vectorization (good to about 10^7 for simple array math) or native code. Profile first.

---

## Key sources
- OCCT: https://en.wikipedia.org/wiki/Open_Cascade_Technology
- planegcs: https://pypi.org/project/planegcs/
- SolveSpace library licence: https://solvespace.com/library.pl
- Clipper2: https://github.com/AngusJohnson/Clipper2
- FreeCAD adaptive profiling thread: https://forum.freecadweb.org/viewtopic.php?style=3&p=249277
- OpenCAMLib: https://github.com/aewallin/opencamlib
- Manifold vs MeshLib benchmarks: https://meshlib.io/blog/manifold-alternative-for-3d-boolean-operations/
- Tri-dexel / multi-dexel simulation: https://link.springer.com/article/10.1007/s11740-020-01003-5
- COLMAP: https://demuc.de/colmap/ ; Meshroom licences: https://meshroom-manual.readthedocs.io/en/latest/about/licenses/licenses.html
- Rhino reverse engineering note: https://wiki.mcneel.com/rhino/reverseengineering
- jagua-rs: https://github.com/JeroenGar/jagua-rs ; sparrow: https://github.com/JeroenGar/sparrow
- Revopoint MINI 2: https://www.revopoint3d.com/pages/industry-3d-scanner-mini2
- Blender extension manifest: https://developer.blender.org/docs/features/extensions/schema/1.0.0/
- nanobind: https://github.com/wjakob/nanobind
- Python 3.14 what's new: https://docs.python.org/3/whatsnew/3.14.html
- Fusion post-processor basics: https://www.ccsoftcz.com/blog/fusion-360-postprocessor-basics/
