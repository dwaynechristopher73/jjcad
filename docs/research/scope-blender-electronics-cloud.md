# Scope decisions, 25 Oct 2026: Blender's abilities, electronics, cloud

Research document by the CAD/CAM BUILD Project review chat. Companion to `fusion-vs-solidcraft-gaps.md` (whose Form, Render, Animation, Mesh, Electronics and Collaboration rows it settles) and planning input for the Phase 2 close-out planning session (Block C). Nothing here changes the approved Phase 2 plan. Dwayne decided the three questions on 25 Oct 2026 from the options below; his decisions are in section 4 and are what Block C plans from.

**Why these three.** The gap list showed Fusion capabilities JJ CAD had put out of scope by choice: Fusion's Form workspace (organic T-spline modelling), rendering and animation (handed to Blender), the Electronics workspace (handed to KiCad as a bridge) and cloud collaboration. Dwayne's goal is JJ CAD as good as or better than Fusion, so each choice was re-examined against the facts. Every claim below has a source; "not verified" marks what the research could not settle.

**Glossary (plain words).** *bpy*: Blender's engine packaged as a Python module, no window. *Live bridge*: a small add-on inside Blender that listens on a local port so another program can send and fetch models while Blender is open. *SubD*: smooth surface from a coarse cage of faces (Catmull-Clark); Fusion's Form uses the related T-spline. *IPC API*: KiCad's official way for an outside program to drive the running KiCad editor. *kicad-cli*: KiCad's command-line tool for exports and checks without the editor. *Edge.Cuts*: the board-outline layer in KiCad. *GPL*: a licence that only binds when a program is distributed; JJ CAD is personal use, and a separate process talking over files or a socket does not inherit it anyway.

---

## 1. Blender: organic shapes, sculpting, photoreal renders, animation

### 1.1 What the research settled

| Fact | Finding | Source |
|---|---|---|
| Embedding Blender in JJ CAD's process | The `bpy` module has shipped only for Python 3.11 (Blender 4.2 to 5.0) and 3.13 (5.1, 5.2); **never for Python 3.12**, which JJ CAD runs. Windows wheel about 340 MB. | https://pypi.org/project/bpy/ (every release's wheels checked) |
| What `bpy` can do in-process | "equivalent to running a script in background-mode": no window, no viewport, no sculpt brushes; batch jobs only. Blender warns that other modules using the GPU can block Cycles, that Python threads crash it, and that no crash log is written. Building it is "not officially supported". | https://docs.blender.org/api/current/info_advanced_blender_as_bpy.html ; https://docs.blender.org/api/current/info_gotchas_threading.html ; https://developer.blender.org/docs/handbook/building_blender/python_module/ |
| Blender as a separate process | `blender --background --python script.py` is the standard batch path. A live link is an add-on that opens a local TCP socket inside Blender: the official Blender MCP (GPL-3, Blender 5.1+, works in background mode too), the community MCP for Blender (MIT, Blender 3.0+), and Plasticity's Blender Bridge all use this shape. | https://projects.blender.org/lab/blender_mcp ; https://github.com/ahujasid/blender-mcp ; https://doc.plasticity.xyz/blender/how-to-use |
| Round-trip formats | Built in: OBJ, STL, PLY, FBX, USD, Alembic; glTF bundled. 3MF through the `threemf-io` extension (GPL-3, Blender 4.2+, keeps Orca/Bambu/Prusa paint data). No STEP import in Blender: solids go over as meshes (Plasticity's bridge does the same, re-tessellating on demand). | https://docs.blender.org/manual/en/latest/files/import_export/index.html ; https://extensions.blender.org/add-ons/threemf-io/ |
| Licence | Blender is GPL-2+ (GPL-3-compatible). A Blender add-on is GPL and lives inside Blender; JJ CAD, a separate process, keeps its own licence. Personal use carries no obligation in any case. | https://www.blender.org/about/license/ |
| Open SubD/Form building blocks | OpenSubdiv 3.8 (Pixar, permissive licence) is the SubD reference but has **no Python bindings**; SubD-to-NURBS is a known method (Loop and Schaefer: exact bicubic patches on regular faces, approximation at star points, which is what Rhino's ToNURBS does); **no open T-spline implementation of production quality exists**, and OCCT has none (request 0033502 open since 2023, unscheduled). | https://github.com/PixarAnimationStudios/OpenSubdiv ; https://people.engr.tamu.edu/schaefer/research/acc.pdf ; https://docs.mcneel.com/rhino/9/help/en-us/commands/tonurbs.htm ; https://tracker.dev.opencascade.org/view.php?id=33502 |
| Open rendering with Python 3.12 Windows wheels | Mitsuba 3.9.1 (BSD) and LuxCoreRender 2.11.2 `pyluxcore` (Apache-2.0) both ship them; Cycles standalone has no wheel; Qt Quick 3D (already in PySide6) gives real-time PBR previews. | https://pypi.org/project/mitsuba/ ; https://pypi.org/project/pyluxcore/ ; https://doc.qt.io/qtforpython-6/examples/example_quick3d_intro.html |
| Mesh repair and sculpt primitives in Python 3.12 | libigl 2.6.3 (MPL-2.0), manifold3d 3.5.4 (Apache-2.0, in the stack), trimesh 5.2 (MIT), open3d 0.20 (MIT); pymeshlab is GPL-3. No ready sculpt-brush toolkit for Qt exists. | https://pypi.org/project/libigl/ ; https://pypi.org/project/manifold3d/ ; https://pypi.org/project/trimesh/ ; https://pypi.org/project/open3d/ |
| How others integrate Blender | Plasticity: live one-way NURBS-to-mesh bridge with IDs and groups kept. Fusion: a third-party bridge through a watch folder of STL/OBJ files. FreeCAD: import/export scripts with the same Python-version coupling problem. | https://doc.plasticity.xyz/blender/how-to-use ; https://superhivemarket.com/products/fusion-360-bridge/docs |

### 1.2 Options

| Option | What Dwayne gets | Effort | Licence | Risk | Fusion rows covered |
|---|---|---|---|---|---|
| (a) Embed `bpy` in-process | Mesh ops and renders to file from JJ CAD menus; no Blender window or brushes | Blocked: Python 3.12 has no wheel; a move to 3.11 or 3.13 is a stack change; GPU and thread sharing unproven | app GPL if ever distributed | Documented crash and GPU warnings; a crash takes JJ CAD down with no log | Render (batch), Sculpt (ops only), Form: no |
| **(b) Blender as a companion with a live bridge and a JJ CAD add-on** | Real Blender UI for SubD modelling, sculpting, rendering and animation; "Send to Blender" and "Pull from Blender" over a local socket; batch renders and mesh jobs in the background; optional MCP so Claude can script Blender | Low to medium: a small add-on (the Plasticity/MCP pattern) plus `companions/blender` (already in the repo layout) | JJ CAD untouched; the add-on is GPL inside Blender | Mesh-only round trip (no solids into Blender); Blender 5.1+ for the official MCP | Render, Sculpt, Mesh repair, Animation, Form as SubD (not T-spline) |
| (c) Native Form on OpenSubdiv + conversion to solids | In-viewport SubD box modelling with a "Finish Form" to B-rep in JJ CAD's own history | High: our own OpenSubdiv bindings, editing UI, patch conversion, star-point approximation | permissive | Long build; exact T-spline parity impossible; star-point quality is the known hard part | Form (SubD flavour); not Render or Sculpt |
| (d) A separate Blender-like program of our own | A second app to maintain | Very high | own | Years; Blender already is that program | Same as (b), much later |

### 1.3 Recommendation, accepted by Dwayne 25 Oct 2026

**(b) now; (c) later only if in-canvas Form proves to matter.** JJ CAD keeps Python 3.12 and OCCT; Blender does what it is best at in its own window; the add-on gives Blender a "JJ Organic" workspace with the right export buttons; the bridge keeps the two in step (send a body as a mesh, sculpt or SubD-model it, pull the mesh back for Phase 5 printing or Phase 10 mesh-to-solid). Photoreal renders and turntables: Blender in the background from JJ CAD's materials. A quick in-app preview render stays an option through Qt Quick 3D or Mitsuba/LuxCore wheels. Option (d), building our own Blender, is rejected: Blender is free, GPL and already the leader.

**Where it lands (for Block C to confirm):** Phase 12 "Companion links" becomes the Blender bridge proper (add-on, socket, send/pull, background jobs), not a file hand-off only; Phase 5 keeps in-app mesh repair on Manifold/trimesh/libigl; Phase 10 gets an optional "native SubD" item to be decided after the bridge is in use. The Form rows in `fusion-vs-solidcraft-gaps.md` move from "not planned" to "planned: Phase 12 via Blender; native SubD a Phase 10 option".

---

## 2. Electronics: Fusion's Electronics workspace, user-friendly

### 2.1 What the research settled

| Fact | Finding | Source |
|---|---|---|
| Fusion Electronics has | Schematic editor with ERC, library editor (symbol + footprint + 3D package, IPC calculators, Library.io), PCB editor (16 signal layers), manual and push-and-shove routing, autorouter, differential pairs, live DRC, 3D PCB push/pull with Edit In Place (move parts in the assembly, write back), SPICE (ngspice), CAM outputs (Gerber RS-274X, ODB++, Excellon, pick-and-place, BOM); no panelization; Signal Integrity as a paid extension (Ansys) | https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-OVERVIEW.htm ; https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-EDIT-IN-PLACE.htm ; https://www.autodesk.com/products/fusion-360/blog/18-things-need-to-know-fusion-360-electronics/ |
| KiCad today | 10.0.6 (Aug 2026), GPL-3, free; design variants, time-domain tuning, graphical DRC rule editor with suggested fixes, 3D PDF export, Allegro/PADS importers; ngspice built in; Freerouting (GPL) as the autorouter plugin; 3D viewer with STEP models | https://www.kicad.org/blog/2026/03/Version-10.0.0-Released/ ; https://www.kicad.org/discover/spice/ ; https://github.com/freerouting/freerouting |
| Driving KiCad from outside | **IPC API** (protobuf over a named pipe), "stable interface"; in KiCad 9/10 it drives the running PCB editor only; KiCad 11 nightlies add the schematic editor and a headless `kicad-cli api-server`. Python bindings `kicad-python` 0.8.0 on PyPI, **MIT**, Python 3.9+, out-of-process (no Python-version coupling): footprints, tracks, zones, nets, pads, stackup, place footprint from library, interactive move, import netlist, exports, design rules | https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/for-addon-developers/ ; https://pypi.org/project/kicad-python/ ; https://docs.kicad.org/kicad-python-main/board.html ; https://forum.kicad.info/t/post-v10-new-features-and-development-news/66611 |
| `kicad-cli` | Exports without the editor: Gerber, drill, DXF, GenCAD, glTF, IPC-2581, IPC-D-356, ODB++, PDF, position, **STEP** (board only or with parts, many options), STL, SVG, VRML, BREP; `pcb drc`, `pcb render` (ray-traced PNG); `sch erc`, `sch export` (BOM, netlists incl. SPICE, PDF, SVG); jobsets. No DXF import in the CLI (GUI only) | https://docs.kicad.org/9.0/en/cli/cli.html |
| File formats | Documented S-expression text for board, footprint, symbol, schematic; writable with KiCad closed. Third-party readers: kiutils (GPL-3, last release 2024), kicad-skip (LGPL, 2024), kicad-sch-api (MIT, targets KiCad 7/8): a thin writer of our own is the safer path | https://dev-docs.kicad.org/en/file-formats/ ; https://pypi.org/project/kiutils/ ; https://pypi.org/project/kicad-sch-api/ |
| The old in-process route | The SWIG `pcbnew` module is deprecated since 9.0, removal planned for 11.0, "unstable between major versions": not to be built on | https://dev-docs.kicad.org/en/apis-and-binding/pcbnew/ |
| Licence | KiCad GPL-3; libraries CC-BY-SA 4.0. A separate process driven over a socket, the CLI or files is not one program with JJ CAD, and personal use carries no GPL obligation anyway (the GNU FAQ page itself could not be fetched: not verified as a quote) | https://www.kicad.org/about/licenses/ |
| Existing mechanical-electrical bridges | FreeCAD's KiCadStepUp (AGPL): push a sketched board edge to a `.kicad_pcb`, pull it back, align STEP models, push and pull part positions; manual buttons, no live link. Onshape PCB Studio: IDF/IDX files, paid plans. Fusion: associative sketch to PCB, Edit In Place, yellow out-of-sync markers. None has an automatic two-way associative link with change markers; JJ CAD's replayable history can add that on top of KiCad | https://github.com/easyw/kicadStepUpMod ; https://cad.onshape.com/help/Content/PCBStudio/pcb_studios.htm ; https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-DERIVE-PCB.htm |
| Reusable editors | No Python/Qt schematic or PCB editor exists to reuse (pschem: PyQt4, Python 2, abandoned). Alternatives: Horizon EDA (GPL, C++/GTK, Python module), LibrePCB (GPL, Qt, CLI only), tscircuit (MIT, TypeScript, Python binding WIP), SKiDL 3.0 (MIT, Python netlists to KiCad), atopile (MIT, text language, KiCad layout), pcbcraft (GPL, "not a KiCad replacement yet"), EasyEDA and CircuitMaker (proprietary, cloud) | https://github.com/horizon-eda/horizon ; https://librepcb.org/ ; https://github.com/tscircuit/tscircuit ; https://pypi.org/project/skidl/ ; https://github.com/tangency-labs/pcbcraft |
| User-friendliness patterns to copy | One "device" = symbol + footprint + 3D + attributes (Fusion, EasyEDA Pro); vendor part to KiCad library in one step (`easyeda2kicad --lcsc_id`); part search in the editor (kicad-jlcpcb-tools, MIT); distributor APIs (Nexar, Mouser, Digi-Key); one-click fab files (Fusion; Fabrication Toolkit, PCBWay plugin; Interactive HTML BOM); KiCad 10's DRC editor with suggested fixes; KiCad 9 jobsets as a schematic-to-PCB-to-fab flow; KiCad 11's extruded 3D bodies and placeholders for parts without models | https://github.com/uPesy/easyeda2kicad.py ; https://github.com/bouni/kicad-jlcpcb-tools ; https://github.com/bennymeg/Fabrication-Toolkit ; https://nexar.com/compare-plans ; https://www.mouser.com/apihome |

### 2.2 Options

Fusion rows: S schematic, L library editor, P PCB editor, R routing, D DRC/ERC, 3D 3D PCB push/pull, Lib online libraries, SP SPICE, CAM Gerber/ODB++/drill, SI signal integrity.

| Option | What Dwayne gets | Effort | Licence | Risk | Fusion rows covered |
|---|---|---|---|---|---|
| **(a) KiCad as the engine, JJ CAD as the front door, in stages** | KiCad's mature editors for schematic, layout, routing, DRC and SPICE; JJ CAD owns the project and part browser, a device library with LCSC/Mouser/Digi-Key search and one-step imports, a new-board wizard, the associative sketch ↔ Edge.Cuts ↔ STEP link with out-of-sync markers, part moves in the assembly written back, one-click fab | Medium, spread over three stages | KiCad GPL in its own process; kicad-python MIT | API "public beta"; KiCad is a second window (wxWidgets, not embeddable); in KiCad 9/10 the API needs the editor open (KiCad 11 removes that) | S L P R D 3D Lib SP CAM; SI none (Fusion's is a paid Ansys extension) |
| (b) Bridge only (the roadmap's Phase 12 row) | Outline and holes to a board file; the board's STEP back; a render preview | Small | same | Manual re-sync; no placement from JJ CAD | 3D one way |
| (c) Our own schematic and PCB editors | Fusion's single-window feel | Very large: editors, push-and-shove router, DRC engine, Gerber writer, SPICE binding, 3D package generator, all from scratch; no Python/Qt base exists | own | Years before it matches KiCad 9 | eventually all but SI |
| (d) Code-defined boards (SKiDL, atopile, tscircuit) + KiCad layout | Text as the schematic | Small to medium | MIT + KiCad | Not Fusion-like for a non-ECAD engineer; two mental models | S as code, D, Lib partly |

### 2.3 Recommendation, accepted by Dwayne 25 Oct 2026

**(a), built in three stages that start as (b).**
- **Stage 1 (the current Phase 12 row, done properly):** the enclosure outline and mounting holes from a JJ CAD sketch written into a `.kicad_pcb` (Edge.Cuts shapes and `MountingHole_*` footprints, by our own thin S-expression writer, KiCad closed), the board's STEP back into the assembly through `kicad-cli pcb export step`, a `pcb render` preview; a sketch-point to footprint map kept for re-sync.
- **Stage 2 (live link):** `kicad-python` over the IPC API while KiCad runs: Edge.Cuts updates, part positions read and written (move a connector in the 3D model, the board follows), Fusion-style out-of-sync markers from JJ CAD's history. Re-check when KiCad 11 ships: its schematic API and headless `kicad-cli api-server` remove "KiCad must be open".
- **Stage 3 (the front door):** JJ CAD's electronics browser (projects, boards, devices), a device library with vendor part search (LCSC via `easyeda2kicad`, Nexar, Mouser, Digi-Key) that lands symbol, footprint and 3D model in one step, a guided new-board wizard (outline from the enclosure, stackup, rules), one-click fab outputs through jobsets and the fab plugins, SPICE and ERC through KiCad. KiCad's schematic and PCB editors open from JJ CAD on the right project; JJ CAD never re-implements them.
- Options (c) and (d) stay off the table; SKiDL may come later as a power-user import.

**Where it lands (for Block C to confirm):** Phase 12's KiCad row becomes an Electronics phase of its own in three stages (12a bridge, 12b live link, 12c front door), after assemblies (Phase 6) since the board lives in an assembly. The Electronics rows in `fusion-vs-solidcraft-gaps.md` move from "not planned: KiCad bridge" to "planned: Phase 12a/12b/12c on KiCad"; Signal Integrity stays not planned.

---

## 3. Cloud collaboration

| | |
|---|---|
| What Fusion's cloud does | Files live on Autodesk's servers; projects and folders online; share links for viewing and commenting; several people editing one assembly; every save a cloud version; cloud compute for render, simulation and generative design |
| What a one-person, one-PC app loses without it | Share links, co-editing, comments. Versions are kept locally (ROADMAP Phase 12: Git behind a Versions panel); cloud compute is replaced by the PC (Phase 11 CalculiX, Phase 13, Blender renders) |
| Decision (Dwayne, 25 Oct 2026) | **Local only; versions on the PC through Git.** If a copy off the PC is ever wanted, his private GitHub repository or OneDrive holds the project files; that is not a JJ CAD feature. Share links and co-editing stay out of scope. The Collaboration rows in `fusion-vs-solidcraft-gaps.md` read "not planned (decision 25 Oct 2026)" |

---

## 4. Decisions recorded (Dwayne, 25 Oct 2026)

| # | Topic | Decision |
|---|---|---|
| S1 | Blender | Blender as a companion with a live bridge and a JJ CAD add-on (option 1.2 b); native SubD on OpenSubdiv a later option (1.2 c) if in-canvas Form matters; no bpy in-process; no Blender-like program of our own |
| S2 | Electronics | KiCad as the engine, JJ CAD as the user-friendly front door, three stages (2.3); no editors of our own; code-defined boards at most a later import |
| S3 | Cloud | Local only; versions on the PC via Git; no sync feature; share links and co-editing out |

These are scope decisions, not Phase 2 work: Block C (the Phase 2 close-out planning prompt) turns them into ROADMAP phases and tests with Dwayne's approval. Nothing in chunks 5, 6 or 6b changes.

## 5. Could not verify (carried from the research)
- Whether Blender's `gpu.init()` (5.2) works inside the pip `bpy` on Windows beside a Qt OpenGL context (moot under S1).
- The GNU GPL FAQ wording on separate processes (page unreachable); the reading above follows the licence's text and Blender's and KiCad's own licence pages.
- KiCad's "Import Graphics" official page (truncated); the forum thread on DXF circles becoming cutouts stands in.
- Fusion Library.io's 2026 status and whether Fusion exports IPC-2581 (not stated in the pages read).
- Licences of the two academic T-spline repositories; Pixar patent US6859202's expiry.
