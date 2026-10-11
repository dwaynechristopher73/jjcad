# JJ CAD (working name)

A Windows desktop CAD/CAM application in the class of Fusion 360 and SolidWorks, built for one user (Dwayne, Jack James LLC). It covers metal parts, leather goods patterns, and 3D-printable designs. Personal use only, not for sale.

Read `ROADMAP.md` before starting any work. It defines the phases, their tests, and the pass criteria. Work on one phase at a time.

## Stack (decided, do not substitute without asking)

| Layer | Choice |
|---|---|
| Language | Python 3.12 |
| Geometry kernel | Open CASCADE (OCCT) through the `cadquery-ocp` (OCP) bindings |
| UI | PySide6 (Qt 6 Widgets), dark theme styled after Fusion 360 |
| 3D viewport | OCCT AIS/V3d OpenGL viewer embedded in the Qt window |
| Sketch constraint solver | PlaneGCS first choice; SolveSpace `libslvs` as fallback and for assembly joints |
| 2D offsets and booleans | Clipper2 |
| Nesting | Own no-fit-polygon + genetic algorithm nester (SVGnest method, MIT code only) |
| CAM | Clipper2 for 2D, OpenCAMLib for 3D, Python post-processors |
| Mesh and 3D print | Manifold, lib3mf, PrusaSlicer/OrcaSlicer command line |
| Stress analysis | Gmsh + CalculiX |
| Project file | `.jjcad` = ZIP containing `manifest.json` (with `schema_version`), `history.json`, per-body BREP cache, thumbnail |
| Tests | pytest, pytest-qt |
| Installer and updates | Velopack (confirm at Phase 14) |

Target platform is Windows 10/11 only. Do not spend effort on macOS or Linux support.

## Architecture rules

1. **Three layers, strict direction.** `core` (document model, kernel wrappers, solver, file format) never imports from `ui`. `ui` calls `core`. Modules call both through the public API.
2. **Everything is a plugin.** Every built-in command (Extrude, Fillet, Stitch Line, and so on) is registered through the same public plugin API a third party would use. If a built-in tool needs something the API lacks, extend the API.
3. **The model is a replayable history.** A document is an ordered list of features with parameters. Regeneration replays the list. Each feature implements `execute(params, context) -> shape`, plus serialize and deserialize.
4. **Stable element names from day one.** Faces, edges, and vertices get persistent IDs derived from OCCT history maps (`BRepTools_History`, generated/modified lists). Downstream features reference those IDs, never raw indices. This cannot be retrofitted, so it lands in Phase 0 and is tested in every later phase.
5. **Validate every feature result.** Run `BRepCheck_Analyzer` after each feature. On failure, retry with adjusted tolerance, then report a clear error to the user. Never commit invalid geometry to the document.
6. **Versioned file format.** Any schema change bumps `schema_version` and adds a `migrate_vN_to_vN+1` function with a test that opens an older sample file.
7. **Versioned plugin and post-processor APIs.** Semantic versioning. Deprecate for one major version before removing.
8. **All commands are undoable** through the command pattern.
9. **Units.** Store lengths internally in millimetres. Display in inches or millimetres per document setting.
10. **Untrusted imports** (STEP, mesh files from outside) are validated and healed in a subprocess, because the OCCT checker can crash on malformed shapes.

## Repository layout

```
jjcad/
  core/        document model, features, naming, units, file format, undo
  kernel/      thin wrappers over OCP (no UI imports)
  solver/      sketch and assembly constraint solving
  ui/          main window, viewer, browser, timeline, toolbar, dialogs
  api/         public plugin API (the only thing plugins import)
  plugins/     built-in modules, one folder each (sketch, leather, solid, ...)
  companions/  launchers and file handoff for PrusaSlicer, Blender, KiCad, CalculiX
tests/
  unit/        headless kernel and model tests
  golden/      approved reference outputs (JSON, DXF, G-code)
  regen/       upstream-edit tests for stable naming
  ui/          pytest-qt smoke tests and screenshot comparisons
  data/        benchmark parts and sample files
docs/
```

## Commands

Phase 0 creates these and must keep them working:

- Install: `pip install -e .[dev]` inside a Python 3.12 virtual environment
- Run the app: `python -m jjcad`
- Run all tests: `pytest`
- Fast headless tests only: `pytest tests/unit tests/golden tests/regen`

## Working rules for Claude Code

- Before writing code for a phase, state the plan for that phase and wait for approval.
- A phase is finished only when every test listed for it in `ROADMAP.md` passes and the output of `pytest` is shown as evidence. Report failures plainly; do not mark a phase done with failing or skipped tests.
- When a phase is finished, list the hands-on checks Dwayne needs to perform, then stop.
- Do not start the next phase until Dwayne confirms the hands-on checks.
- Add tests in the same commit as the feature they cover.
- Golden files change only when the change is intended. Say so in the commit message.
- Commit small and often, one logical change per commit, with messages that name the phase (for example `P2: add tangent constraint`).
- Keep explanations to Dwayne short: what changed, what passed, what he needs to check.
- If a library in the stack table turns out not to work on Windows with Python 3.12, stop and report the options instead of swapping it silently.

## Licensing notes

- Personal use, so LGPL and GPL libraries are acceptable.
- For nesting, reuse only MIT-licensed SVGnest or legacy Deepnest code. The newer deepnest-next repository is AGPL.
- PySide6 is LGPLv3; keep it dynamically linked.
