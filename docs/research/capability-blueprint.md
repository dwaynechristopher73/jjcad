# JJ CAD Capability Blueprint

Research report, 20 Oct 2026. Source: CAD/CAM BUILD Project chat (extended research). Companion to docs/research/native-code-architecture.md. Planning input for Phase 2.5 and later; nothing here changes Phase 2.

**Bottom line:** JJ CAD can reach world-class for one engineer's real work if it copies four proven patterns and refuses the rest: Fusion's single-environment design-to-CAM flow, Onshape's git-like immutable history, LightBurn/Bambu-style "preview exactly what the machine will do" handoffs, and the MCP-server pattern now shipped by McNeel and Autodesk, all sitting on one typed, undo-safe command layer that must be locked in during Phase 2.5, before any leather or 3D code is written.

## TL;DR
- **The single most important decision is the shared command layer:** every user action, assistant action and outside-agent action goes through the same typed, versioned, undo-safe `jjcad.api` commands with stable entity IDs and dry-run/preview. Autodesk now exposes Fusion to agents through three MCP servers (desktop, data, cloud compute) and McNeel ships an official Rhino MCP; JJ CAD should match that by design, not retrofit it.
- **Most best-in-class features are buildable on open libraries** (OCCT/build123d, Clipper2, Manifold, OpenCAMLib, PrusaSlicer CLI as a subprocess, NFP nesting); a few are not (Parasolid-grade fillets/G2 surfacing, iMachining-class CAM, production FEA/CFD). Target "good and predictable" there and route to external tools.
- **UX should follow learn-by-doing patterns:** command search (Fusion's S key), a fixed-position marking menu, in-canvas drag-or-type dimensions, a visible timeline with rollback, plain-language errors with a suggested fix, and machine previews that show the true output (kerf, toolpath, layers) before anything is sent.

---

## 1. Executive summary: the 10 decisions that matter most

| # | Decision | Recommended position | Why it matters | When to decide |
|---|---|---|---|---|
| 1 | One command layer for UI, scripts, assistant, MCP | Every operation is a typed command in `jjcad.api` (name, version, JSON-schema params, result, undo record). UI buttons call commands; nothing bypasses them. | AI control, macros, tests and undo all come for free. Autodesk's cloud MCP exposes 7,000+ endpoints behind a single execute tool: the command surface *is* the AI surface. | **Before Phase 2.5 closes** |
| 2 | Stable entity identity | Deterministic, persistent IDs for documents, features, sketches, bodies, and a topological-naming map (generated/modified/deleted history) for faces/edges. | Agents and parametric edits fail without it. FreeCAD 1.0 built a history map of how faces, edges and vertices evolve (Realthunder's mitigation algorithm); its docs still say it mitigates, not fixes, the problem. | **Phase 2.5 (schema), Phase 4 (B-rep)** |
| 3 | Transactions + dry-run | Every mutating command can run as `preview` (no commit) or `commit`; groups of commands form one undo step; all of it is logged. | Lets the AI propose, the user see, and only then commit; also enables replay/debug. | **Phase 2.5** |
| 4 | Immutable history store | Onshape-style microversions: every committed transaction is an immutable snapshot; named versions and branches on top. | Onshape describes its design as inspired by git, with microversions as commits and workspaces as branches, powering branching, merging, compare and restore. A personal app gets safe experimentation and AI rollback. | Phase 2.5 design, Phase 4 build |
| 5 | Machine-control firewall | Anything that moves a machine (stream, jog, start laser/spindle) is a separate permission class that always needs a human click in JJ CAD's own UI; no AI path can call it unattended. | MCP annotations are hints that clients must treat as untrusted; safety must be enforced in JJ CAD itself. | **Phase 2.5 (machine definitions)** |
| 6 | One editable toolpath format (already decided) | Keep the native-code-architecture decision; add "preview = exactly what is posted" as a rule (kerf, lead-ins, tabs applied in the toolpath, not the geometry). | LightBurn's kerf offset changes only the machine code and Preview, not the art. | Phase 2.5 |
| 7 | Licensing firewall usage | AGPL tools (PrusaSlicer/OrcaSlicer/Bambu engines, deepnest-next) run only as separate processes via files/CLI; LGPL libs (OCCT, OpenCAMLib, FreeCAD code) may link. | PrusaSlicer is AGPL-3.0 with a complete CLI; subprocess use keeps JJ CAD's license free. | Phase 2.5 policy |
| 8 | Direct editing alongside history | Timeline-based parametric modeling plus push/pull direct edits recorded as features. | Shapr3D and Plasticity win on ease by avoiding fights with a history tree; SolidWorks/Fusion win on design intent. Doing both is the Fusion/Solid Edge synchronous lesson. | Phase 4 |
| 9 | Vendor-agnostic AI with BYO keys | One internal tool-calling schema mapped to Anthropic, OpenAI-compatible (covers Ollama/LM Studio/xAI-style endpoints), and Gemini adapters. | McNeel's Rhino MCP supports Claude, Copilot, Codex, Gemini and local LLMs; don't bet on one vendor. | Phase 2.5 (schema), add-on later |
| 10 | Geometry feedback for agents | Agents get JSON scene summaries, mass/volume/bounding-box queries, rendered snapshots, and semantic selectors ("top face of Pad2"), not raw kernel handles. | Zoo's Zookeeper uses visual snapshots plus mass, centre-of-mass, area and volume tools; Li et al. (arXiv 2603.11831) found LLMs reach only about 21% F1 selecting faces through raw CadQuery selectors. | Phase 2.5 (query API), grows each phase |

**Must be decided before Phase 2.5/3 starts:**
1. Command schema format (JSON-schema per command, semantic versioning, deprecation rule).
2. Entity ID scheme and how IDs survive save/load and recompute.
3. Transaction/undo model with `preview` vs `commit`, and a structured transaction log.
4. Permission classes: `read`, `edit` (undoable), `destructive` (delete/overwrite files), `external` (network/AI cost), `machine` (physical motion, human-only).
5. Headless mode must run every command the GUI can (already exists; extend it to be the MCP backend).
6. Error objects: every failure returns code + plain-language message + suggested fix command(s).

---

## 2. Per-phase sections

**How to read the tables:** Feasibility: **L** = open library exists, **C** = custom build on open libraries, **X** = realistically needs a commercial engine or external tool. Priority: **P1** must-have for that phase, **P2** should-have, **P3** later/optional. Phase numbering after Phase 9 is inferred from the roadmap summary; phase planners should map to their own numbers.

### Phase 2.5: Engine foundations

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| Typed command API with single execute entry | Autodesk Fusion Compute MCP | 7,000+ endpoints behind one execute tool; same surface for humans and agents | C | P1 |
| Immutable microversion history, branch/merge | Onshape | Every edit captured; git-style branches; restore anything | C | P1 |
| Background job queue with progress/cancel | Fusion (cloud toolpath gen), PrusaSlicer (background slicing) | Long jobs never freeze UI | C (Qt + worker processes) | P1 |
| Machine definitions with kinematics + limits | Fusion Manufacture | One machine file drives posts, simulation, travel limits | C | P1 |
| Post-processor as script + bundled package | Fusion `.cps` (JavaScript) / `.cpsz` packages | Huge library of editable posts; a package bundles post + machine | C (Python posts) | P1 |
| Add-on manifest, versioned API dependency | Rhino Yak / Blender extensions | Install, update and roll back add-ons safely | C | P1 |
| Tool annotations on every command (read-only/destructive/idempotent) | MCP spec; faust-machines Fusion MCP | Lets clients auto-approve safe tools and prompt for risky ones | L (MCP SDK) | P1 |
| Main-thread marshalling for external calls | Fusion MCP community servers (TCP to add-in to main-thread event) | Kernel/UI objects must only be touched on one thread | C | P1 |

**UX patterns:** progress bars with honest time estimates and a Cancel that works; every job has a "show me what happened" log entry; settings stored as human-readable files.

**AI hooks:** command registry export (JSON schema) auto-generates MCP tool list and assistant tool list; transaction log readable by agents (`history.list`, `history.diff`); `jobs.status/wait/cancel` commands.

### Phase 3: Leather (pattern drafting, nesting/yield, fold preview, clicker dies, laser/knife/plot export)

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| True-shape nesting with part-in-part, rotation | Deepnest / SVGNest (open), SigmaNEST/Lantek (commercial) | No-fit-polygon + genetic search packs irregular parts; part-in-part fills holes | C (NFP on Clipper2; deepnest-next is AGPL: subprocess only or reimplement) | P1 |
| Hide/defect-aware nesting (grain, flaws, zones) | Industrial leather nesting suites (Lectra/Teseo class) | Real hides have scars and stretch zones | C | P2 |
| Kerf offset as cut-layer setting, not geometry | LightBurn | Art stays clean; offset applied only to machine code and Preview | C (Clipper2) | P1 |
| Cut planner (order, inside-first, direction) + time estimate | LightBurn | Inner cuts before outer prevents parts shifting | C | P1 |
| Quick nest for simple layouts | LightBurn 2.1 Quick Nest | One-click "good enough" nest before a full optimization | C | P2 |
| Pierce dwell / cut-through mode | LightBurn (Ruida/GRBL) | Clean piercing of thick material | C | P2 |
| Tangential knife: overcut, corner lift/rotate | Zünd Cut Center / Summa GoSign | Sharp corners in leather need lift-rotate-plunge | C | P1 |
| Pen/plot output (HPGL), registration marks | Silhouette Studio / Cricut / Summa | Print-and-cut alignment; pen marking for stitch lines | C | P2 |
| Yield report (% used, cost per part) | Industrial nesting suites | Leather is expensive; yield is the business metric | C | P1 |
| Fold/edge preview (skive, fold allowance) | No great general product: differentiator | Shows finished edges before cutting | C | P2 |

**UX patterns:** layers = operations (LightBurn's colour-per-layer model is the most-praised laser UX); material library that remembers power/speed per material; a Preview button that shows the exact path with travel moves and time.

**AI hooks:** `nest.run(parts, sheet, constraints, preview=True)`; "explain my yield" (assistant reads the nest report); "convert this photo/scan of an old pattern into a clean outline" (vision suggests outline, user accepts); `machine.send` is human-only.

### Phase 4: 3D solid modeling

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| Feature timeline with rollback marker, edit-in-place | Fusion / SolidWorks | Design intent visible; drag marker to go back in time | C (build123d/OCCT) | P1 |
| Push/pull direct editing recorded in history | Shapr3D, Solid Edge synchronous, Fusion Press-Pull | Lowest learning curve; G2 users score Shapr3D push/pull 9.4 | C (OCCT local ops; less robust than Parasolid) | P1 |
| Robust topological naming | Onshape/SolidWorks (proprietary); FreeCAD 1.0 (open, history map) | Prevents downstream breaks after edits | C (hard; follow FreeCAD's documented approach) | P1 |
| Configurations / variants table | SolidWorks, Onshape | One part, many sizes, driven by a table | C | P2 |
| Multibody part design | Fusion, SolidWorks | Design several bodies in context, then split into parts | C | P1 |
| Fillets/chamfers that just work, variable radius | Parasolid-based tools (SolidWorks, NX, Plasticity) | Fillet failures are the #1 frustration in OCCT-based CAD | X for parity; C for good | P1 |
| Measure / mass properties | All majors | Engineers check numbers constantly | L (OCCT GProp) | P1 |
| Health check / feature error with suggested fix | Fusion timeline warnings; SolidWorks "What's Wrong" | Shows which feature broke and why | C | P1 |

**UX patterns:** in-canvas manipulator arrows with type-in distance (Fusion/Shapr3D); selection filters (face/edge/body/component) always visible; transparent preview of result while dragging; red/yellow timeline icons with a one-line cause.

**AI hooks:** `feature.create/edit/suppress`, `param.set` ("make the wall 3 mm and all holes M5 clearance"); semantic face selectors from `scene.query` ("faces created by Extrude3", "largest planar face"); assistant explains failed features from the error object; text-to-part generates a feature sequence (not a mesh) and runs in preview first.

### Phase 5: Assemblies

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| Joints by picking snap points (rigid, revolute, slider, etc.) | Fusion Joints | One joint = position + motion; fewer mates than SolidWorks | C (3D solver, e.g. OndselSolver used by FreeCAD Assembly) | P1 |
| Motion study / drive joints | Fusion, SolidWorks Motion | See mechanism move; check limits | C | P2 |
| Interference + clearance check | SolidWorks, Inventor | Catches collisions before build | L (OCCT booleans/distance) | P1 |
| BOM with custom properties, export CSV | SolidWorks, Onshape | Direct path to purchasing | C | P1 |
| Standard parts library (fasteners) | SolidWorks Toolbox, McMaster integration | Saves hours | C (+ STEP downloads) | P2 |
| Exploded views | All majors | Needed for drawings and instructions | C | P2 |

**UX patterns:** components in the browser with visibility eyeballs; isolate and ground one click; joint previews animate before commit.

**AI hooks:** `assembly.add_joint` with semantic references; "check interference and list fixes"; BOM questions answered from structured data.

### Phase 6: Drawings

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| Automated base/projected views + dimensions | Fusion Drawing Automation (incl. AI fastener detection) | Minutes of setup to one click | C (OCCT HLR) | P1 |
| ASME Y14.5 / ISO GD&T frames, datums | SolidWorks, Creo, NX | Standards-compliant documentation | C | P2 |
| Associativity (model change updates drawing) | All majors | Prevents stale drawings | C | P1 |
| Title block templates, sheet sizes, PDF/DXF export | All majors | Shop-floor output | C | P1 |
| Model-based definition (PMI on 3D) | Onshape MBD, Creo, NX | Skip drawings for in-house parts | C (STEP AP242 PMI export is hard) | P3 |

**AI hooks:** "make a drawing of this part with all critical dims" (view + dim commands in preview); review drawing for missing dimensions vs model.

### Phase 7: Sheet metal

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| Flange/contour flange/hem/relief with rules (K-factor, bend tables) | SolidWorks, Inventor, Fusion sheet-metal rules | Correct flat sizes from shop-specific rules | C | P1 |
| Flat pattern + DXF export with bend lines | Fusion | Direct to laser/plasma | C | P1 |
| Convert solid to sheet metal | SolidWorks, Onshape | Fixes imported parts | C | P2 |
| Feed flat patterns into JJ CAD nesting | JJ CAD advantage (reuse Phase 3) | One nester for leather, sheet and wood | C | P1 |

**AI hooks:** "unfold and nest these 12 parts on 4x8 sheet, 3 mm kerf"; rule checking (minimum flange vs thickness).

### Phase 8: Mesh and 3D print

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| Robust mesh booleans | Manifold (used by OpenSCAD, Blender) | Guaranteed manifold output; SDF level-set support | L | P1 |
| Mesh repair (holes, flips, self-intersections) | Netfabb / Meshmixer / PrusaSlicer auto-repair | Imported STLs are often broken | L/C | P1 |
| Auto-orient, auto-arrange, multi-plate, 3MF project | Bambu Studio / OrcaSlicer | One-click print-ready plate; projects store everything | L via subprocess (AGPL engines) | P1 |
| Slicing (FDM) with full profiles | PrusaSlicer / OrcaSlicer / Bambu Studio | Mature, printer profiles exist | L via CLI subprocess | P1 |
| Resin: hollowing, drain holes, supports, exposure profiles | Chitubox / Lychee / PrusaSlicer SLA | Resin parts fail without these | L (PrusaSlicer SLA via CLI) / C | P2 |
| 3MF export with colours/materials/modifiers | PrusaSlicer, Bambu Studio | Lossless handoff to slicer | L (lib3mf) | P1 |
| Mesh to B-rep (planar/prismatic fitting) | Fusion mesh tools, QuickSurface | Edit scanned/printed parts parametrically | C (hard) | P3 |

**UX patterns:** "Send to slicer" button with JJ CAD-chosen defaults; printability warnings (thin walls, overhangs) coloured on the model before export.

**AI hooks:** "orient for strength along X", "add 0.2 mm clearance for press fit", G-code review (time, filament, warnings).

### Phase 9: CAM (2.5D/3D toolpaths, preview, simulation, posts)

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| Adaptive/constant-engagement roughing | Fusion Adaptive, SolidCAM iMachining (vendor claims up to 70% shorter cycle times), FreeCAD Adaptive | Constant tool load: faster, longer tool life | C (FreeCAD's Adaptive shows it is doable on Clipper) | P1 |
| 2.5D: face, pocket, contour, drill, chamfer, thread | Fusion, Carbide Create, VCarve | Covers most router/mill work | C (Clipper2) | P1 |
| V-carve / prism / inlay | Vectric VCarve/Aspire | Signs, inlays | C | P2 |
| 3D finishing: parallel, scallop, waterline, pencil | Fusion, PowerMill, hyperMILL | Surface quality | L partial (OpenCAMLib, LGPL) + C | P2 |
| Rest machining | Fusion, Mastercam | Clears only what earlier tools left | C (stock model) | P2 |
| Stock simulation + gouge/collision check | Vericut, Fusion simulation, Vectric preview | Catch crashes on screen, not on the machine | C (dexel) | P1 |
| Tool library + feeds/speeds calculator | Fusion tool libraries, iMachining Technology Wizard | Beginners don't know chip load | C | P1 |
| Templates ("my plywood profile cut") | Fusion CAM templates | Repeatable setups in one click | C | P1 |
| Post-processors (editable scripts) | Fusion `.cps`, FreeCAD Python posts | Every machine needs its dialect | C (Python posts; version the post API: FreeCAD custom posts broke 1.1 to 1.2) | P1 |

**UX patterns:** Vectric-style material + tool + preview wizard; toolpath colour by operation; simulation scrubber with time; red = gouge, yellow = rapid near stock.

**AI hooks:** "set up CAM for this part on my router: 1/4 in endmill, 18 mm ply, tabs" (operations in preview); G-code review (feeds above machine limits, rapids below stock top, missing tool changes); explain post-processor errors.

### Phase 10: Multi-axis and lathe

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| 3+2 indexed, 4th-axis wrapping | Fusion, Vectric (rotary) | Big value for moderate effort | C | P2 |
| Simultaneous 4/5-axis | hyperMILL, PowerMill, Mastercam | Industrial-grade | X for parity | P3 |
| Turning (face, profile, groove, thread) | Fusion turning, Esprit | Lathes are common in shops | C | P2 |
| Mill-turn synchronization | Esprit, NX CAM | Complex | X | P3 |
| Probing cycles (WCS set, inspection) | Fusion probing, Renishaw | Faster setups | C (post-driven) | P3 |

### Phase 11: Rendering

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| Drag-drop materials + HDRI, real-time path tracing | KeyShot | Fastest to good image | L (Blender Cycles via subprocess, or a GPU renderer) | P2 |
| In-app render that matches CAD appearances | Fusion Render | No export step | C | P2 |
| AI rendering from model + prompt | Fusion Autodesk Assistant | Concept images in seconds | L (external image models via API) | P3 |

### Phase 12: Electronics

**Recommendation:** scope Phase 12 to a KiCad bridge only (board outline/components import via KiCad, IDF, STEP). Don't build an ECAD editor; KiCad is excellent, free, and has its own MCP projects.

### Phase 13: Sculpt and generative

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| SubD/T-spline form modeling to solid | Fusion Form, Rhino SubD | Organic shapes for products | C (OCCT lacks T-splines; SubD to NURBS approximation) | P3 |
| Mesh sculpting | Blender | Best free sculpt tool | L (bridge to Blender) | P3 |
| Implicit/lattice (gyroid, TPMS, graded) | nTop | Lightweight printed parts | L/C (SDF + Manifold level sets) | P2 |
| Topology optimization | Fusion Generative, nTop | Weight savings | C (open FEA + SIMP) | P3 |
| Visual node scripting | Grasshopper | Parametric without code | C (node editor over `jjcad.api`) | P2 |

### Phase 14: Add-on manager

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| One-click install/update/rollback, version pinning | Rhino Package Manager (Yak), Blender extensions | Low-risk extension | C | P1 |
| Permissions per add-on (file, network, machine) | Browser extension model | Same firewall as AI | C | P1 |
| MCP server packaged as add-on | Rhino-MCP-Platform via Yak; Fusion MCP toggle in Preferences | Users turn AI access on deliberately | C | P1 |

### Packs (scan-to-part, leather, render, etc.)

| Feature | Best product | Why | Feasibility | Priority |
|---|---|---|---|---|
| Scan to region segmentation to features | Geomagic Design X | Gold standard for reverse engineering | X for parity; C basic | P3 |
| Quick primitive fitting on mesh | QuickSurface, Mesh2Surface | 80% of value, fraction of cost | C | P2 |
| Deviation colour map (scan vs CAD) | Geomagic Control / Design X | Inspection | L (distance queries) | P2 |

---

## 3. UX principles, anti-patterns, and the first ten minutes

### Evidence highlights
- **Shapr3D:** G2 reviewers give it 9.5 ease-of-use vs Solid Edge 8.5, and 9.4 for push/pull; Shapr3D's "proficient in days" claim is vendor marketing, read as directional.
- **Plasticity:** "CAD for artists" on Parasolid with Blender-like key bindings, context-sensitive widgets and pop-up panels; it deliberately drops history, parametric sketches and dimensions.
- **Fusion:** the S-key Toolbox searches every command; the marking menu keeps Undo, Redo, Cancel/OK and Repeat always in the same place so muscle memory forms.
- **AutoConstrain (Fusion):** the AI offers several alternative constraint sets, a "Generate More" button, and a fully editable result: a model for "AI suggests, human picks".
- **Onshape:** AI Advisor answers help questions with sources and, per PTC, has no access to user data: a trust pattern worth copying for the help-chat mode.

### JJ CAD UX principles
1. **Search is the front door.** One key (S) finds any command, setting or help topic, and shows where it lives in the menus.
2. **Same place, every time.** Undo/Redo/OK/Cancel/Repeat fixed in the marking menu; never moved by context.
3. **Drag or type, always.** Every manipulator accepts typed values and expressions with units ("25mm+2", "1 in").
4. **Show the result before committing.** Live preview for features, toolpaths, nests, kerf, slicing.
5. **Errors say what, why, and what to do.** Every error has a Fix button wired to suggested commands.
6. **History is safe.** Unlimited undo, visible timeline, named versions, one-click restore.
7. **Defaults from the shop, not the textbook.** Units, sheet sizes, materials and machines set once in onboarding.
8. **Progressive disclosure.** Basic options visible; advanced in an expander; never a 40-field dialog.
9. **Selection is explicit.** Visible filter bar (face/edge/body/component/sketch); hover highlight; selection count.
10. **Fast feels correct.** Viewport at 60 fps on navigation; heavy work in workers with progress; never freeze.
11. **Readable for everyone.** Dark and light themes, scalable UI, keyboard-only paths, colour-blind-safe status colours.
12. **AI is a colleague, not an autopilot.** It proposes in preview; the user accepts; machine actions are human-only.

### Top anti-patterns to avoid
| Anti-pattern | Seen in | JJ CAD rule |
|---|---|---|
| Fragile history that breaks downstream on edit | Pre-1.0 FreeCAD (topological naming); all history CAD to some degree | Stable naming map + datum-based defaults + clear break messages |
| Workbench/mode maze | FreeCAD workbenches, Fusion workspaces for new users | One environment; context ribbons appear automatically |
| Cryptic kernel errors ("BRep_API: command not done") | OCCT-based tools | Translate every kernel error to plain words + fix |
| Modal dialogs that hide the model | Older CAD | Docked, non-blocking panels |
| Settings scattered and unexplained | CAM tools generally | One settings search; inline explanations |
| Cloud-only, login walls, forced updates | Fusion/Onshape criticisms | Local-first, offline always |
| Unit confusion | Mixed inch/mm imports | Units shown on every field; import asks once |
| Silent machine-output differences | Tools where preview differs from posted code | Preview generated from the same toolpath data that is posted |
| AI that runs raw scripts unsupervised | Blender's official experimental MCP runs AI-generated Python without safeguards | No raw-exec tool by default; typed commands only; sandboxed script mode opt-in |

### First ten minutes (target experience)
| Minute | What happens |
|---|---|
| 0-1 | Welcome: pick units (mm/in), your machines (3D printer / router / laser / knife, optional), theme. No account. |
| 1-3 | Guided "make a bracket": sketch a rectangle by dragging, type 80 x 40, push/pull to 5 mm, add two holes with the S-key search. Each step highlights the control used. |
| 3-5 | Change a dimension in the timeline; watch the part update. Undo, then restore from history panel. |
| 5-7 | Ask the assistant: "make the holes M5 clearance and add 2 mm fillets"; see preview, click Accept. |
| 7-9 | Click **Make it**: choose 3D print (sends to slicer, shows time/filament) or Laser (shows nested, kerf-offset preview and job time). |
| 9-10 | Save; the welcome card offers three next lessons based on chosen machines. |

---

## 4. AI-native architecture

### 4.1 One shared layer (extend `jjcad.api`, don't replace it)

```
 GUI buttons ------+
 Scripts/nodes ----+
 In-app assistant -+--> jjcad.api command bus --> Transaction manager --> Document + history store
 MCP server -------+    (typed, versioned,        (preview / commit,      (microversions, IDs,
                         permission-tagged)        undo groups, log)       topo-naming map)
                               |
                               +--> Query API (scene JSON, measure, snapshot, diff), read-only
```

**Extend the existing API with:**
| Addition | What it is | Why |
|---|---|---|
| Command registry + JSON schema export | Each command: name, version, params schema, result schema, permission class, idempotent flag, human description | Auto-generates MCP tools and assistant tool definitions; one source of truth |
| `preview=True` on every mutating command | Runs, returns diff + snapshot, does not commit | AI proposes safely |
| Transaction groups | `with api.transaction("Make bracket"):` is one undo step | Multi-step AI plans undo in one click |
| Structured transaction log | JSON lines: who (user/assistant/MCP client), command, params, result, IDs touched | Debugging, replay, audit |
| Semantic selectors | `"Extrude3.end_face"`, `"largest_planar_face(body=B1)"`, `"edges_created_by(Fillet2)"` | LLMs are poor at raw B-rep selection |
| Query API | `scene.summary()`, `entity.get(id)`, `measure.*`, `mass_properties`, `view.snapshot(angles)`, `history.diff(a,b)` | Agents can check their own work |
| Error objects | `{code, message, cause_ids, suggestions:[commands]}` | "Explain and fix" for humans and agents |
| Jobs API | `jobs.start/status/wait/cancel` | Long CAM/slicing/nesting runs |

### 4.2 MCP server design
| Aspect | Design | Precedent |
|---|---|---|
| Transport | Local Streamable HTTP on 127.0.0.1 (plus stdio shim); off by default, enabled in Preferences | Fusion desktop MCP under Preferences > General > API; Rhino MCP on a localhost port |
| Threading | MCP thread to queue to Qt main thread executes command, result back | Community Fusion MCP: TCP to add-in to CustomEvent on main thread |
| Tools | Grouped namespaces (`doc.*`, `sketch.*`, `feature.*`, `cam.*`, `nest.*`, `export.*`, `query.*`, `jobs.*`) generated from the registry; plus one `execute(command, params)` for breadth | Fusion Compute MCP's single execute tool |
| Annotations | Every tool sets title, readOnlyHint, destructiveHint, idempotentHint, openWorldHint explicitly | Spec defaults treat unannotated tools as destructive |
| Confirmation | Destructive tools use MCP elicitation **and** an in-app confirm; `machine.*` tools are not exposed at all | Annotations are untrusted hints, so enforce in-app |
| Resources | `jjcad://doc/summary`, `jjcad://doc/history`, `jjcad://snapshot/{view}`, STEP/3MF exports | Rhino MCP lets assistants see what's in your files |
| Auth | Per-session token file in user profile; localhost only; optional allow-list of clients | Blender MCP community server uses a token file |
| Raw scripting | Off by default; opt-in script sandbox in a worker process with no file/network access beyond the doc | Avoid Blender official MCP's unsandboxed Python risk |

### 4.3 In-app assistant design
| Element | Design |
|---|---|
| Panel | Docked chat with three modes: **Ask** (help, no doc access), **Do** (tools enabled, preview-first), **Review** (reads G-code/drawings/nests and comments) |
| Plan, preview, accept | Assistant shows a numbered plan, runs it as one preview transaction, shows before/after snapshot + changed params; user clicks Accept/Undo |
| Self-check loop | After preview, assistant calls `query.*` and `view.snapshot` to verify (feeding execution errors back raised code success from 53% to 85% in the Text-to-CadQuery study, arXiv 2505.06507) |
| Clarify first | If dimensions/material are missing, ask before building (ProCAD, arXiv 2602.03045, cut invalid outputs from 4.8% to 0.9%) |
| Context | Auto-attach current selection, active workspace, units, machine; never the whole file unless asked |
| Cost/latency controls | Per-vendor monthly cap, per-request token estimate, small model for chat and big model for plans, cached scene summaries |
| Offline | Ollama / LM Studio through OpenAI-compatible endpoint; feature set auto-reduced if model lacks tool calling |

### 4.4 Vendor abstraction
| Layer | Approach |
|---|---|
| Internal tool schema | JSON-schema from the command registry (single source) |
| Adapters | Anthropic SDK (tool use), OpenAI-compatible Chat/Responses (covers OpenAI, xAI-style, Ollama, LM Studio), Google Gemini (function declarations) |
| Parity tests | Headless test suite runs the same 20 scripted tasks on each configured model; report pass rate |
| Keys | Windows Credential Manager storage; never in project files or logs |
| Model choice | User picks per mode; defaults to best available; no hard dependency on any vendor |

### 4.5 Guardrails
| Risk | Guardrail |
|---|---|
| AI moves a machine | `machine.*` commands not exposed to any AI path; streaming requires a physical-presence confirm in JJ CAD UI |
| AI destroys work | All edits undoable; destructive file ops need confirm; auto-version before every AI transaction |
| Bad G-code | Assistant and a deterministic checker review against machine definition (travel limits, max feed/rpm, Z below stock) before post is saved |
| Runaway cost | Spend caps, per-turn token limit, visible meter |
| Prompt injection via imported files | Treat file text/metadata as data; never execute instructions from file content |
| Untrusted MCP clients | Localhost + token; per-client permission profile |

### 4.6 Core-early vs add-on-later
| Item | When | Why |
|---|---|---|
| Command registry + schemas + versioning | **Core, Phase 2.5** | Everything else depends on it |
| Deterministic entity IDs | **Core, Phase 2.5** | Cannot be retrofitted cleanly |
| Preview/commit transactions + undo groups | **Core, Phase 2.5** | Safety model |
| Transaction log | **Core, Phase 2.5** | Audit, replay, AI context |
| Permission classes incl. `machine` | **Core, Phase 2.5** | Machine definitions land here |
| Headless parity (all commands) | **Core, Phase 2.5** | MCP backend + tests |
| Query API (summary, measure, snapshot) | Core, Phase 2.5 minimal, grows per phase | Agents verify their own work |
| Semantic selectors | Core, Phase 4 | Needs B-rep |
| Error objects with suggestions | Core, Phase 2.5 | UX and AI share it |
| MCP server | Add-on (bundled), first release Phase 3 | Thin wrapper over registry |
| In-app assistant panel | Add-on (bundled), Phase 3-4 | Uses same registry |
| Vendor adapters, local models | Add-on | Swappable |
| AutoConstrain-style suggestion models | Add-on, later | Optional ML |
| Text-to-part / CAM-from-description templates | Add-on, Phase 4/9 | Prompt libraries over commands |

---

## 5. Production output chain

| Chain | Steps in JJ CAD | Best handoff to copy | JJ CAD rule |
|---|---|---|---|
| FDM print | Model to mesh (OCCT tessellation, tolerance per part) to 3MF with plates/colours to slicer CLI (Prusa/Orca) in subprocess to G-code/3MF to send (OctoPrint/Moonraker/vendor) | Bambu Studio: auto-orient, auto-arrange, multi-plate, send-to-printer (its network plugin is non-free; keep optional) | 3MF, not STL, as the default handoff |
| Resin | Model to hollow/drain to supports to PrusaSlicer SLA CLI or export to Chitubox/Lychee | Lychee/Chitubox support editing | Export clean 3MF/STL; don't rebuild resin slicers |
| CNC mill/router | Model to setup (stock, WCS) to operations to simulate to post (Python, versioned API) to G-code to stream (GRBL/grblHAL/FluidNC/LinuxCNC) | Fusion single-environment design-to-CAM; Vectric preview | Simulation uses the same toolpath data that gets posted |
| Lathe | Model to turning profile to ops to simulate to post | Fusion turning | Phase 10 |
| Laser | 2D to nest to kerf offset in toolpath to cut order to Ruida (.rd) or GRBL G-code | LightBurn: layers-as-operations, Preview with time, kerf in code only | Native Ruida later; GRBL first |
| Knife/drag/tangential | 2D to nest to overcut, corner lift/rotate to HPGL/vendor format | Zünd/Summa suites | Tangential settings per tool in machine definition |
| Pen plotter | 2D to path order optimization to HPGL or SVG to plotter | Inkscape/AxiDraw-class tools | Pen = tool in machine definition |
| Large gantry (up to 10 x 20 ft) | Same CAM chain + machine definition with dual-motor axis, soft limits, tiled/segmented jobs, work-offset per zone | FluidNC (up to two motors per axis with auto-squaring), grblHAL (ganged + auto-square), LinuxCNC tandem joints | Machine definition models ganged axes and checks job fits envelope; streamer supports resume-from-line |

**What to copy from each leader:** Fusion: no export between design and CAM, templates. Bambu Studio: print-ready in one click, plates as projects. LightBurn: layer/material library, exact preview, kerf as cut setting. Vectric: beginner-friendly tool + material wizard and 3D preview.

---

## 6. New phase/pack proposals

| Proposal | What | Slot | Why |
|---|---|---|---|
| **Phase 2.5b: AI and automation core** | Command registry export, preview transactions, query API, error objects, MCP skeleton (read-only first) | Inside/just after Phase 2.5 | Locks in AI-readiness before leather work |
| **Phase 3.5: Machine connect and streaming** | GRBL/grblHAL/FluidNC sender, Ruida upload, job resume, camera alignment (LightBurn-style) | After Phase 3 | Leather needs to cut; gantry needs reliable streaming |
| **Pack: Shop library** | Materials (leather, ply, acrylic), tools, feeds/speeds, machine profiles, shared across laser/CNC/print | Starts Phase 3, grows Phase 9 | One source of process data |
| **Pack: Inspection and measure** | Deviation maps, caliper-style measure, first-article checks | After Phase 8 | Engineer value; reuses mesh tools |
| **Pack: Visual scripting** | Grasshopper-style node editor over `jjcad.api` | After Phase 4 | Parametric families without code |
| **Pack: Simulation lite** | Linear static FEA, modal, thermal via CalculiX-class solver | After Phase 5 | Sanity checks, not certification |
| **Pack: KiCad bridge** | Replace most of Phase 12 | Phase 12 | Don't rebuild ECAD |

---

## 7. Deferred notes for Phase 2 close-out review (isolated)

Observations only; they do not change Phase 2's frozen plan.
- Confirm sketch entities and constraints receive stable, persistent IDs that the future command registry can reference.
- Confirm every sketch action is reachable from the headless/scripting path, so it can be exposed to MCP later without UI coupling.
- Consider a "sketch fully defined / under-defined" indicator and a future hook for auto-constrain suggestions (Fusion AutoConstrain pattern), to be implemented after Phase 2.
- Confirm DXF/SVG export records units explicitly.

---

## 8. Appendix: feature matrices by domain

Legend: ● strong / best-in-class, ◐ present, ○ weak/absent, — not applicable.

### A. Parametric and direct modeling
| Feature | Fusion | SolidWorks | Onshape | Inventor | NX | Creo | FreeCAD | Shapr3D | Plasticity | Solid Edge | BricsCAD | Rhino/GH | Alibre | Best | Feas. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| History timeline | ● | ● | ● | ● | ● | ● | ◐ | ◐ | ○ | ● | ◐ | ◐ (GH) | ◐ | SolidWorks/Fusion | C |
| Direct editing | ● | ◐ | ◐ | ◐ | ● | ◐ | ○ | ● | ● | ● (synchronous) | ● | ● | ◐ | Shapr3D / Solid Edge | C |
| Configurations | ◐ | ● | ● | ● (iParts) | ● | ● | ◐ | ○ | ○ | ◐ | ◐ | ● (GH) | ◐ | SolidWorks/Onshape | C |
| Multibody | ● | ● | ● | ◐ | ● | ◐ | ◐ | ● | ● | ◐ | ● | ● | ◐ | Fusion | C |
| Fillet robustness | ● | ● | ● | ● | ● | ● | ◐ | ● | ● | ● | ● | ◐ | ● | Parasolid tools | X/C |
| Topo-naming stability | ● | ● | ● | ● | ● | ● | ◐ (1.0 mitigation) | — | — | ● | ◐ | — | ◐ | Onshape | C |

### B. Surfacing
| Feature | Rhino | Plasticity | NX | Creo | Fusion | SolidWorks | Best | Feas. |
|---|---|---|---|---|---|---|---|---|
| NURBS freeform | ● | ● (xNURBS) | ● | ● | ◐ | ◐ | Rhino | C |
| G2 continuity / curvature analysis | ● | ● | ● | ● | ◐ | ◐ | NX/Rhino | C (OCCT fill/blend; quality limits) |
| SubD/T-splines | ● | ○ | ◐ | ◐ | ● | ○ | Fusion Form/Rhino SubD | C |
| Visual scripting | ● (Grasshopper) | ○ | ◐ | ○ | ○ | ○ | Grasshopper | C |

### C. Assemblies, drawings, sheet metal, simulation
| Feature | Best | Notes | Feas. |
|---|---|---|---|
| Joints/mates | Fusion joints | Fewer, richer joints | C |
| Interference | SolidWorks/Inventor | Batch report | L |
| BOM | Onshape/SolidWorks | Live, property-driven | C |
| Auto drawings | Fusion Drawing Automation | AI fastener detection | C |
| GD&T ASME Y14.5/ISO | Creo/NX | Full semantic PMI | C |
| MBD/PMI | Onshape MBD, Creo | STEP AP242 PMI export | C (hard) |
| Sheet metal rules + flat DXF | Fusion/SolidWorks | Rule tables, bend lines | C |
| Linear FEA | SolidWorks Simulation | Accessible | C (CalculiX-class) |
| CFD | Ansys/SimScale | Specialist | X (link out) |
| Topology optimization | Fusion Generative, nTop | Cloud compute | C (basic SIMP) |
| Lattice/implicit | nTop | Field-driven | C (SDF + Manifold) |

### D. CAM
| Feature | Fusion | Mastercam | SolidCAM | HSMWorks | hyperMILL | PowerMill | Esprit | FreeCAD CAM | Kiri:Moto | Carbide Create | Vectric | Best | Feas. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Adaptive roughing | ● | ● (Dynamic) | ● (iMachining) | ● | ● | ● | ● | ◐ | ◐ | ○ | ○ | SolidCAM iMachining | C |
| 2.5D ops | ● | ● | ● | ● | ● | ◐ | ● | ● | ◐ | ● | ● | Fusion | C |
| V-carve/inlay | ◐ | ◐ | ○ | ○ | ○ | ○ | ○ | ◐ | ○ | ● | ● | Vectric | C |
| 3D finishing | ● | ● | ● | ● | ● | ● | ● | ◐ | ◐ | ○ | ● | PowerMill/hyperMILL | L+C |
| Rest machining | ● | ● | ● | ● | ● | ● | ● | ○ | ○ | ○ | ◐ | Mastercam | C |
| 5-axis simultaneous | ● | ● | ● | ● | ● | ● | ● | ○ | ○ | ○ | ○ | hyperMILL | X |
| Turning/mill-turn | ● | ● | ● | ○ | ◐ | ○ | ● | ◐ | ◐ (lathe) | ○ | ○ | Esprit | C/X |
| Simulation | ● | ● | ● | ● | ● | ● | ● | ◐ | ◐ | ◐ | ● | Vericut-class | C |
| Feeds/speeds wizard | ◐ | ◐ | ● | ◐ | ◐ | ◐ | ◐ | ○ | ○ | ◐ | ◐ | iMachining Wizard | C |
| Editable posts | ● (.cps JS) | ● | ● | ● | ● | ● | ● | ● (Python) | ◐ | ◐ | ● | Fusion | C |

### E. Laser / knife / plotter
| Feature | LightBurn | Silhouette Studio | Cricut DS | Summa GoSign | Zünd Cut Center | Easel | Best | Feas. |
|---|---|---|---|---|---|---|---|---|
| Kerf offset per layer | ● | ○ | ○ | ◐ | ● | ○ | LightBurn | C |
| Nesting | ◐ (Quick Nest) | ◐ | ◐ | ● | ● | ○ | Zünd/industrial | C |
| Cut order planner | ● | ◐ | ◐ | ● | ● | ○ | LightBurn | C |
| Tangential knife control | — | ○ | ○ | ● | ● | — | Zünd | C |
| Print-and-cut registration | ● (camera) | ● | ● | ● | ● | ○ | Silhouette/Cricut | C |
| Controller breadth | ● (Ruida, GRBL, etc.) | ○ | ○ | ◐ | ◐ | ◐ | LightBurn | C |

### F. Slicers / print prep
| Feature | PrusaSlicer | OrcaSlicer | Bambu Studio | Cura | Chitubox/Lychee | Meshmixer/Netfabb | Best | Feas. |
|---|---|---|---|---|---|---|---|---|
| CLI/headless | ● | ◐ | ◐ | ◐ | ○ | ○ | PrusaSlicer | L (subprocess) |
| Auto-orient/arrange | ● | ● | ● | ● | ● | ◐ | Bambu/Orca | L |
| Multi-plate projects | ◐ | ● | ● | ○ | ○ | — | Bambu Studio | L |
| Supports (FDM tree/organic) | ● | ● | ● | ● | — | ◐ | Orca/Prusa | L |
| Resin supports/hollow | ● (SLA) | — | — | — | ● | ◐ | Lychee | L/C |
| Mesh repair | ◐ | ◐ | ◐ | ◐ | ◐ | ● | Netfabb | L |
| License | AGPL-3.0 | AGPL-3.0 | AGPL-3.0 | LGPL | Proprietary | Proprietary | — | Subprocess only for AGPL |

### G. Reverse engineering and rendering
| Feature | Geomagic Design X | QuickSurface | Rhino+Mesh2Surface | Fusion mesh | KeyShot | Fusion Render | Blender Cycles | Best | Feas. |
|---|---|---|---|---|---|---|---|---|---|
| Region segmentation | ● | ● | ◐ | ◐ | — | — | — | Design X | C |
| Primitive fitting | ● | ● | ● | ◐ | — | — | — | QuickSurface | C |
| Deviation map | ● | ● | ◐ | ○ | — | — | — | Design X | L |
| Photoreal speed/ease | — | — | — | — | ● | ◐ | ◐ | KeyShot | L (Cycles subprocess) |

### H. AI capabilities across products (October 2026)
| Product | AI feature | Pattern to copy |
|---|---|---|
| Autodesk Fusion | Autodesk Assistant with prompt-to-API access to almost all Fusion functionality; AutoConstrain; Drawing Automation; three MCP servers (desktop, data, cloud Compute in public beta from Sept 2026) | Registry-wide execute tool; parallel agent sessions |
| McNeel Rhino | Official free Rhino MCP Platform for Rhino 8 and 9; works with Claude, Copilot, Codex, Gemini, local LLMs; can build Grasshopper definitions | Vendor-neutral, localhost, package-managed |
| Blender | Community MCP (very popular) and official experimental MCP for 5.1+ | Lesson: don't ship unsandboxed exec |
| Zoo.dev | Zookeeper (Jan 2026): every GUI action and AI action compiles to readable KCL; snapshot and mass/volume tools | Text-readable model representation; self-verification |
| Onshape | AI Advisor (help chat, no user-data access); AI agents, drawings, rendering announced as upcoming | Separate help from act modes |
| Research | Text2CAD-Bench (arXiv 2605.18430, 2026): execution rates fall sharply once sweep, loft and shell operations are involved; CadQuery code beats command sequences | Generate code/commands, verify by execution, build incrementally |

---

## 9. Key sources
- Autodesk Fusion Compute MCP: https://www.autodesk.com/products/fusion-360/blog/fusion-compute-mcp/
- Autodesk Fusion MCP overview: https://help.autodesk.com/view/fusion360/ENU/?guid=FMCP-OVERVIEW
- McNeel Rhino MCP: https://github.com/mcneel/RhinoMCP/tree/main/ ; https://mcneel.github.io/RhinoAI/
- Onshape branch/merge and document management: https://www.onshape.com/en/features/branch-merge-cad
- Fusion post-processor overview and packaged posts: https://help.autodesk.com/view/fusion360/ENU/?guid=MFG-POST-PROCESSING-OVERVIEW ; https://cam.autodesk.com/packagedposts
- Community Fusion MCP server: https://github.com/faust-machines/fusion360-mcp-server
- MCP tool annotations: https://aident.ai/blog/mcp-tool-annotations-explained
- LightBurn kerf offset and 2.1 release: https://docs.lightburnsoftware.com/2.0/Guides/Test-KerfOffset/ ; https://lightburnsoftware.com/blogs/news/lightburn-2-1-quick-nest-enhanced-camera-support-undo-history-and-more
- Deepnest: https://github.com/Jack000/Deepnest/blob/master/main/readme.md
- FreeCAD 1.0 topological naming: https://freecad.github.io/Website/download/releases/1-0/ ; https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Topological_naming_problem.md
- Fusion AutoConstrain: https://www.autodesk.com/products/fusion-360/blog/autoconstrain-for-fusion-is-here/
- Onshape AI Advisor: https://www.engineering.com/ai-advisor-is-now-live-in-onshape/
- Shapr3D vs Solid Edge (G2): https://www.g2.com/compare/designcenter-solid-edge-vs-shapr3d
- Plasticity: https://digitalproduction.com/2023/10/04/plasticity-3d-cad-for-artists/
- Manifold: https://github.com/elalish/manifold
- OpenCAMLib: https://opencamlib.readthedocs.io/
- SolidCAM iMachining claim: https://www.mmsonline.com/articles/how-to-reduce-cycle-times-by-70-and-more-on-your-existing-cncs-and-dramatically-improve-tool-life-too
- Bambu Studio / OrcaSlicer: https://github.com/bambulab/BambuStudio ; https://deepwiki.com/SoftFever/OrcaSlicer/3.4-part-plate-management
- FluidNC / grblHAL ganged axes: https://github.com/makerbase-mks/FluidNC ; https://www.grbl.org/single-post/it-s-hip-to-be-auto-square
- Zoo Zookeeper: https://zoo.dev/research/zookeeper
- Blender MCP security notes: https://windowsforum.com/news/blender-mcp-server-on-windows-claude-ai-setup-animation-tips-and-security-risks.446210/
- FreeCAD post-processor breakage 1.1 to 1.2: https://github.com/FreeCAD/FreeCAD/issues/26006
