# JJ CAD status

## Phase completed

**Phase 0: Foundations** — merged to `main` 2026-10-11.

- Tests: **78 passed** (pytest), green in GitHub Actions on `windows-latest`, Python 3.12.
- Hands-on check passed by Dwayne on Windows: clean clone, `pip install -e ".[dev]"`, 78 tests pass, app window opens showing "Plugins loaded: solid".

## Known issues and shortcuts taken

- `cadquery-ocp` has no `7.8.1.2` release on PyPI; the dependency is pinned `>=7.8.1,<7.9` and resolves to `7.8.1.1.post1`.
- The thumbnail in a `.jjcad` file is a flat 64x64 placeholder PNG until the viewer exists (Phase 1).
- `load(path, regenerate=False)` reads the BREP cache but produces bodies without element names; naming only exists after a regeneration.
- Element naming fallback: a face no history rule explains gets an ordinal tag (`F:<feature>:f1`) and a warning is logged. No Phase 0 test hits this path; it exists so later features fail loudly rather than silently.
- Two edges that share the same pair of faces (seam edges on a cylinder, for example) are disambiguated by a `#2` suffix ordered by centroid. Fine for Phase 0 geometry; revisit when revolve and cylinder primitives land in Phase 4.
- Feature parameters are a number or the name of a document parameter. No expressions yet (Phase 2 and 4).
- A fillet on a tangent edge (plane meeting a fillet cylinder) is refused by OCCT ("no suitable edges"). This is correct kernel behaviour, not a bug, but the error text is OCCT's and will need a friendlier message when fillets get a dialog.
- Crash dialog and log directory fall back to `~/.local/share/JJCAD` on non-Windows so CI and the Linux dev container work. Windows uses `%LOCALAPPDATA%\JJCAD`.

## Decisions made that are not in CLAUDE.md

- **Element ID scheme.** `F:<feature>:<tag>` for faces, `E:<stemA>|<stemB>` for edges and `V:<stem>|<stem>|<stem>` for vertices, where a stem is a face ID without its `F:` prefix. Edges and vertices are named by the faces that meet at them. A face generated from a consumed element is tagged with that element, with `|` turned into `+` (`F:Fillet1:Box1:front+Box1:top`).
- **Box face roles** follow OCCT's `BRepPrimAPI_MakeBox`: top +Z, bottom −Z, front +X, back −X, left −Y, right +Y.
- **Naming carries through `BRepBuilderAPI_MakeShape` history** (`Modified`, `Generated`, `IsDeleted`) rather than a separate `BRepTools_History` object; sub-shapes are canonicalised to the orientation they have inside the result solid before being stored.
- **Validation retry** uses `ShapeFix_Shape` at tolerances 1e-6, 1e-5, 1e-4 before raising `InvalidGeometryError`.
- **`.jjcad` writing is deterministic** (fixed ZIP timestamps, sorted JSON keys) so an unchanged document saves byte-identically. Writes go to a `.tmp` file then `os.replace`.
- **Plugin discovery order:** built-in packages in `jjcad/plugins`, then `<app data>/plugins/<name>/__init__.py`, then pip entry points in the `jjcad.plugins` group. A plugin is a `Plugin` subclass or a module-level `PLUGIN` instance; the loader refuses a plugin whose `api_major` differs from the build's.
- **Registry ownership.** Every feature type and command is registered with the owning plugin's name; unloading a plugin removes exactly its registrations.
- **Phase 0 app shell** is a blank dark Qt window reporting version and loaded plugins. CI runs on Windows only. Crash reports are local files only; `ui` shows a dialog with the path.
- **`JJCAD_DATA_DIR`** environment variable overrides the app data directory (used by tests).

## Next step

**Phase 1: Shell and viewer.** Before any code: state the Phase 1 plan (Fusion-style layout regions, marking menu, S-key search, dark theme, OCCT viewer with navigation and picking, the pytest-qt smoke, picking and screenshot tests) and wait for Dwayne's approval.
