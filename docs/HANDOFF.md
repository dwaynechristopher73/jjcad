# JJ CAD handoff: cloud sessions to local Claude Code

> Historical record, kept as written on 2026-10-11 apart from this note. Its working rules, commands and machine details were folded into `CLAUDE.md` the same day, and every `claude/*` branch listed below has since been merged into `main`.

Written 2026-10-11. From this point the project is developed with Claude Code running locally on Dwayne's Windows PC, in this repository. The cloud build sessions and the cloud planning chat are retired.

Read `CLAUDE.md` (rules and stack), `ROADMAP.md` (phases and pass criteria), and `STATUS.md` (detailed state, decisions, known issues) alongside this file. `STATUS.md` is the detailed record; this file is the short version plus what changes now that work is local.

## Goal

A Windows desktop CAD/CAM application in the class of Fusion 360 and SolidWorks, for Dwayne's own use (Jack James LLC). It covers metal parts, leather goods patterns, and 3D-printable designs. It looks and feels like Fusion 360, is built so add-ons and upgrades can keep coming, and uses free companion programs where a dedicated tool does a better job.

## Decisions made

| Area | Decision |
|---|---|
| Use | Personal use only, Windows 10/11 only |
| Language and UI | Python 3.12, PySide6 (Qt 6 Widgets), dark Fusion-style theme |
| Geometry kernel | Open CASCADE through `cadquery-ocp` |
| 3D canvas | `QOpenGLWidget` with OCCT rendering into Qt's GL context. Not a native child window: that approach was built first and failed on Windows (overlays smeared, status bar hidden) |
| Overlays | Anything drawn over the canvas is an ordinary Qt widget |
| Architecture | Three layers (`core` never imports `ui`); every built-in command registers through the public plugin API; the document is a replayable feature history; faces, edges, and vertices have persistent IDs |
| Plugin API | Versioned, currently 1.3.0 |
| File format | `.jjcad` ZIP with `schema_version` and migration functions |
| STEP in Phase 1 | View-only, read and validated in a worker process. History-level import is Phase 4 |
| Mouse | Middle-drag pan, Shift + middle-drag orbit, wheel zoom at cursor, left click selects |
| Icons | Tabler Icons (MIT), tinted for the dark theme |
| Companions | Free and open source: PrusaSlicer or OrcaSlicer, Blender, KiCad, Gmsh + CalculiX, Git |
| Build order | Base platform first (Phases 0 to 2), then modules: leather, solids, 3D print, assemblies, sheet metal, drawings, CAM, extensions |
| Evidence | The Windows GitHub Actions run is the minimum bar. Dwayne's hands-on check on his PC is the final proof |

## What is built

| Item | State |
|---|---|
| Phase 0: foundations | Done, merged to `main`. Document model, stable naming, units, undo/redo, `.jjcad` format, plugin loader, logging |
| Phase 1 chunk 1: shell | Done. App bar, workspace selector, toolbar tabs, Browser, Command panel, Timeline, status bar, window fits the screen |
| Phase 1 chunk 2: viewer | Done. 3D canvas, ViewCube, navigation bar, picking, renderer name in the status bar |
| Phase 1 chunk 3: selection and files | Done. Face/edge/vertex selection with highlighting, Save and Save As with thumbnail, view-only STEP open, one-million-triangle benchmark |

- Tests: 217 passed on the Windows Actions runner and on Dwayne's PC, zero skips.
- Benchmark on Dwayne's PC: about 60 fps orbiting 1,002,528 triangles on the RTX 3060 Ti.
- A real SolidWorks STEP file (410 faces) opened correctly.

## What is broken or unfinished

Nothing is known to be broken. Unfinished items, all expected at this stage:

- Toolbar tabs are empty until later phases add commands.
- Timeline playback buttons are disabled until Phase 4.
- Keyboard shortcuts are declared but not bound (chunk 4).
- Window size and dock layout are not saved between runs (chunk 4).
- No box selection by left-drag and no selection-filter control yet (chunk 4 and later).
- A view-only STEP document cannot be saved (Phase 4).
- Imported bodies have element names that are not stable across re-imports (Phase 4).
- Phase 0 leftovers: bodies loaded with `regenerate=False` have no element names; fillet on a tangent edge shows OCCT's raw error text.
- Phase 1 is not merged to `main` yet.

## Next steps

1. Merge the Phase 1 work into `main` (see Branches below; it is a fast-forward).
2. Phase 1 chunk 4: marking menu, S-key command search, shortcuts from `CommandSpec`, dock layout save and restore, box selection. State the plan and wait for approval.
3. Phase 1 hands-on gate, then Phase 2 (sketcher) per `ROADMAP.md`.

## Branches

Every branch is a straight line on top of the one before it, so the newest contains all the others.

| Branch | Contains | Head |
|---|---|---|
| `main` | Phase 0 | `fac357c` |
| `claude/ecstatic-ramanujan-1vvxt5` | Phase 0 build (already in `main`) | `52a85e0` |
| `claude/peaceful-pasteur-95iikw` | Phase 1 chunk 1 | `0325376` |
| `claude/hopeful-knuth-emu1hk` | Phase 1 chunk 2 | `f2c9dd8` |
| `claude/exciting-hamilton-xadj63` | Phase 1 chunk 3 | `89074bf` |
| `claude/friendly-goldberg-v1urs2` | Chunk 3 sign-off in STATUS.md | `d805849` |
| `claude/handoff` | Everything above plus this file | newest |

Merging `claude/handoff` into `main` brings in all work. No conflicts are possible because `main` is an ancestor of it. After the merge the other `claude/*` branches can be deleted.

## What changes now that work is local

These replace the cloud-era working habits. Fold them into `CLAUDE.md`.

- Claude Code runs on Windows, so it runs `pytest` and launches the app itself. The old split (build in a Linux container, wait for the Windows Actions run, then ask Dwayne to pull and test) no longer applies.
- Run tests on the real machine first. Keep the Windows Actions run green as a second check on a clean machine.
- Dwayne still does the hands-on check at the end of each chunk. Give him a short numbered checklist with expected results.
- Work on a branch per chunk (`phase-1-chunk-4`, and so on). Merge to `main` when the chunk passes his check.
- Start a new Claude Code session for each chunk. Update `STATUS.md` before ending a session so the next one can pick up.
- Always work inside the project virtual environment (`.venv`).

## Dwayne's machine

- Repo at `C:\Users\dwayn\Documents\jjcad`, VS Code with a PowerShell terminal.
- Python 3.12.10, virtual environment in `.venv`.
- Activate in a new terminal with:
  `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` then `.venv\Scripts\Activate.ps1`
- Display about 1366 x 768 at 100% scale, two monitors.
- NVIDIA GeForce RTX 3060 Ti (8 GB) plus AMD Radeon integrated graphics. The app should report NVIDIA as its renderer.

## Commands

| Task | Command |
|---|---|
| Install | `pip install -e ".[dev]"` |
| Run all tests | `pytest` |
| Run the app | `python -m jjcad` |
| Run with the sample part | `python -m jjcad --sample` |
| Open a file at launch | `python -m jjcad <file.jjcad or .step>` |
| One-million-triangle benchmark | `python -m jjcad --benchmark` |

## File map

```
CLAUDE.md            project rules, stack, working rules
ROADMAP.md           phases 0 to 14 with tests and pass criteria
STATUS.md            detailed state, decisions, known issues, next step
HANDOFF.md           this file
pyproject.toml       dependencies and pytest settings
.github/workflows/tests.yml   Windows test run, pinned Mesa, screenshot artifacts

jjcad/
  __main__.py        entry point and launch flags (--sample, --benchmark, --step-worker)
  api/               public plugin API (the only thing plugins import); ui.py for UI registration
  core/
    document.py      feature history and regeneration
    commands.py      undoable commands
    naming.py        persistent IDs for faces, edges, vertices
    registry.py      feature, command, and UI registries
    plugins.py       plugin loader
    session.py       open document, selection, events
    selection.py     selection model
    fileformat.py    .jjcad read/write and migrations
    importers.py     STEP read through a worker process
    thumbnail.py     thumbnail for saved files
    sample.py        sample box-with-fillet document
    units.py         mm storage, inch/mm display
    logging_setup.py log file and crash reports
  kernel/
    shapes.py        box, fillet, and other OCCT wrappers
    topo.py          face/edge queries used by tests and naming
    validate.py      validity checks after each feature
    step.py, step_worker.py   STEP reading and the worker process
    meshes.py        benchmark terrain mesh
  ui/
    app.py           application start-up
    main_window.py   window, docks, screen fitting
    region.py        region base classes
    theme.py         dark theme
    icons.py         icon loading and tinting
    assets/tabler/   icon set (MIT licence file alongside)
    viewer/scene.py  Qt-free OCCT scene: display, pick, views, dump
    viewer/widget.py QOpenGLWidget canvas, mouse handling
  plugins/
    shell/           app bar, toolbar, workspace selector, browser, timeline, command panel, file commands
    viewer/          canvas registration, navigation bar, ViewCube, view commands
    solid/           box and fillet features (grows in Phase 4)
  solver/            empty until Phase 2
  companions/        empty until later phases

tests/
  unit/              headless model and kernel tests
  regen/             stable-naming tests after upstream edits
  ui/                window, viewer, picking, selection, save, STEP, benchmark, end-to-end
  golden/            reference images
  data/              sample files
```
