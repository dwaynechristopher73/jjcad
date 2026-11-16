# JJ CAD Roadmap

Three tiers:

1. **Base platform** (Stage A): one program that everything else plugs into.
2. **Modules** (Stages B to D): add-ons built on the base through the public plugin API.
3. **Companion programs**: separate free tools launched from the app with automatic file handoff, used where a dedicated program gives a better result than building our own. JJ Control, a companion built by us (decision 251): the machine sender and operator screen, handed each job as a `.jjjob` package (decision 252).

## Build order (decisions 105 to 107, 2026-10-29; the lane under decision 106; decisions 187 and 194, 2026-11-04)

An order of building, not of importance: 3D is core (decision 105). 1. Phase 2 close: chunk 6b (the sketcher's polish). 2. Phase 2.5 Engine foundations; it gates Phase 3 with its items E1 to E6. 3. Phase 3 Leather, with the thin output lane in its last chunk (Send to LightBurn, HPGL and DMPL) (decision 187). 4. Phase 4 Solid modeling and timeline. 5. Phase 5 3D printing. 6. Phase 5.5 Laser, knife and plotter output with machine connect (the full output lane). 7. Phase 9 part 1: 2.5D CAM (face, contour, pocket, drill, adaptive). 8. Phases 6, 7 and 8 (Assemblies; Sheet metal and leather folding; Drawings), then Phase 9 part 2 (lathe and 4- and 5-axis), then Stage D (decision 194; the sections below keep their numbers, and Stage C's first line says where each is built). Packs (the Packs table) come any time after the phase they lean on. The Phase 2.5 close-out planning restates each phase's size against the machines' arrival (section 5 of the close-out plan). Amended 2026-11-08 (decision 256): JJ Control v0 comes with the thin lane in Phase 3's last chunk, the HPGL and DMPL sent over the machine's port moving to it; Phase 5.5 splits into 5.5a (JJ CAD's output lane) and 5.5b (JJ Control v1, machine connect).

**Gate rule.** A phase starts only after the previous phase passes all of its automated tests and Dwayne has completed its hands-on check. Superseded 2026-11-04 for the hands-on check: see "Hands-on script steps" below (decisions 181, 186).

**Hands-on script steps (decisions 181, 186, 195).** Every chunk's hands-on checklist is written as steps of its hands-on script (tools/handson/), each UI item runs its own steps by real input at its end, and the chunk's close-out session runs the whole script and reads every view; a phase closes when every step reads PASS and its runs are green, and the close-out session fast-forwards it into main (decision 182). A step that needs the shop (a printed cube measured, a cut in leather) is a shop step: the script writes the file and checks it on screen; the shop result is recorded in STATUS.md when Dwayne has it and is not a gate (decision 195).

---

## Stage A: Base platform

### Phase 0: Foundations
**Features**
- Repository layout, Python 3.12 environment, GitHub Actions running tests on Windows
- Document model: ordered feature history, parameters, regeneration
- Stable element naming (persistent IDs for faces, edges, vertices from OCCT history)
- Units (stored in mm, displayed in inches or mm)
- Undo and redo
- `.jjcad` file format, version 1
- Plugin loader and public API skeleton
- Logging and crash reports

**Tests**
- Save and reload round trip
- Plugin load, register a command, unload
- Naming: box with one edge filleted keeps the same face IDs after the box size changes

**Pass criteria**
- An empty document saves and reloads identically
- A sample plugin registers a command
- All tests green in GitHub Actions

**Hands-on check:** install from a clean clone using the commands in `CLAUDE.md`.
Hands-on script steps: done by hand before decision 181 (2026-10-11 and 2026-10-17); the chunk scripts chunk5 (tools/handson/chunk5.py, Phase 1 chunk 5) and p2c1 to p2c6 cover their regions since.

### Phase 1: Shell and viewer
**Features**
- Fusion-style layout: application bar, workspace selector, toolbar tabs with panels, browser tree, canvas, ViewCube, navigation bar, timeline strip, right-docked command dialogs
- Marking menu (right-click radial) and S-key command search
- Dark theme
- OCCT viewer with orbit, pan, zoom, fit, and face/edge/vertex selection with highlighting

**Tests**
- pytest-qt smoke test for each UI region
- Picking test: clicking a known screen position returns the expected face
- Screenshot comparison of a reference scene

**Pass criteria**
- All nine UI regions present and dockable as designed
- Smooth navigation on a one-million-triangle model
- Picking returns the correct element

**Hands-on check:** open a sample STEP part, orbit it, select faces, and confirm it feels like Fusion.
Hands-on script steps: done by hand before decision 181 (2026-10-11 and 2026-10-17); the chunk scripts chunk5 (tools/handson/chunk5.py, Phase 1 chunk 5) and p2c1 to p2c6 cover their regions since.

### Phase 2: Sketcher
**Features**
- Line, arc, circle, ellipse, spline, rectangle, polygon, slot, point, text
- Offset, trim, extend, fillet, mirror, pattern
- Constraints: coincident, horizontal, vertical, parallel, perpendicular, tangent, equal, concentric, midpoint, symmetric, fix
- Dimensions with expressions and named parameters
- Degrees-of-freedom display, over-constraint detection
- Construction geometry, sketch palette
- Object snaps and an optional AutoCAD-style command line with typed aliases
- DXF and SVG import and export

**Tests**
- At least 100 solver cases, including conflicting and redundant constraints
- DXF export then import round trip
- Offset results compared against golden files

**Pass criteria**
- A fully constrained sketch solves in under 50 ms
- Over-constrained sketches are flagged, never silently wrong
- DXF round trip matches within 0.000001 mm

**Hands-on check:** draw and fully dimension a bracket profile and a card-holder outline. Superseded 2026-11-04: see Hands-on script steps; done as tools/handson/p2c6.py steps 1 and 4, both PASS (STATUS.md, 2026-11-03, decision 181).

### Phase 2.5: Engine foundations
Added 2026-11-04 from the Phase 2 close-out plan (`docs/research/phase-2-closeout/ARCHITECTURE-UPDATE-PLAN.md`, section 3; decisions 187 to 198). What it is for: the one shared command layer that the window, the headless path, the tests, the MCP server and the in-app assistant all call (charter section 1), built before any leather or 3D code leans on it. It gates Phase 3 with the six items of blueprint 4.6 (E1 to E6). One chunk, branch `phase-2-5`, four build sessions of five items at most and a close-out session (four since decisions 234 and 238 added two items after E1); its SPEC comes from the planner chat as every chunk's does. Superseded 2026-11-14 for the sessions (decision 305): one chunk, branch `phase-2-5`, 27 build items in six groups of five at most and a close-out session, 12 to 14 sessions at the measured pace (planning session PP1, 2026-11-14; SPEC `docs/specs/phase-2-5.md`, audit `docs/research/phase-2-5-audit.md`).

**Features**
- E1. The command registry: every operation one typed, versioned command in `jjcad.api` with a params schema (JSON Schema's subset the registry's own validator checks: types, required, enums, ranges; no `jsonschema` package, decision 188), a permission class (E4) and the read-only, destructive and idempotent flags; buttons, menus, the marking menu, the S search and the command line call commands and nothing else; the registry exports as JSON. A named-engine slot (`register_engine`) for the solver first, the kinds of later phases after. The AutoConstrain seam (backlog row P39): a registered command that takes a proposed constraint set and applies it as one E3 transaction (one undo step), which the AI add-on after Phase 4 calls. Added 2026-11-14 (decision 305): built as one record with one `execute` that the window's tools and dialogs call (items E1a, E1b and E5a to E5f): better than Fusion (decision 290), the audit's b.1.
- The help records (decision 238, the learn-by-play layer's piece 1; numbered and placed by Phase 2.5's planning, right after E1, riding E1's registry export): a help record on every registered command (`one_liner`, `when_to_use` of two or three sentences, `shortcut` as today, `media` (a picture now, a clip later), `kb_link`, `fusion_equivalent`, `synonyms`), extending the `tooltip` field 63 of the 93 registered commands carry (Superseded 2026-11-14: 96 of the 126 registered commands carry it, measured 2026-11-14; item E17, built after E5f); `tools/kb_gen.py` writes the Learn-more pages from it and the gate fails a command without a record; the two-stage tooltip card (decision 239: a frameless `QFrame` of `QLabel`s in the dark theme's QSS, stage one the one-liner and shortcut, stage two after a pause the when-to-use with the picture and a Learn-more link; menu items through `QAction.hovered`, the one-liner in the status bar by `setStatusTip` and in `accessibleDescription`); a Show-tooltips preference (Fusion parity: its exact name, the two stages and the delay quoted from Autodesk's help before the item's SPEC, else a Confirm row, the timers then at about 500 ms and 1.5 s). A tooltip teaches, but every command stays usable without it; nothing essential lives only in a tooltip.
- The kernel boundary (decision 234; numbered and placed by Phase 2.5's planning, after E1 in the order; it depends on nothing in chunk 6b): an import-linter contract "OCP imports only under `jjcad/kernel`", with the 18 files outside it on `main @ 38729a1` (`core/document.py`, `core/naming.py`, `core/fileformat.py`, `core/sketch/{regions,entity_types,splines,modify,profiles,geometry2d,offset,snaps,curve_types}.py`, `solver/planegcs_backend.py`, `ui/viewer/scene.py`, `ui/handson_probe.py`, `plugins/viewer/__init__.py`, `plugins/viewer/viewcube.py`, `plugins/sketch/controller.py`) as a measured exception list that may only shrink: a new file outside `jjcad/kernel` importing OCP, or a listed file gaining a second OCP import site, fails the gate. Added 2026-11-14 (decision 305): the same 18 files on `main @ b1910ec`, 135 import statements; a listed file gaining one statement more than its recorded count fails; item E18. Forbidden from then on anywhere outside `jjcad/kernel`, held by the contract and a test: OCP `TopoDS_*` or `gp_*` types in the document model, the timeline, the file format or the command layer; kernel face indices or hash codes saved in history; `.brep` blobs as the only truth (the recipe, `history.json`, stays the truth, rule 3); a command calling OCP directly; viewer selection keyed on OCCT sub-shape identity instead of neutral per-face ids. Phase 4's first item clears the list (decision 190). The Kernel interface it guards is sketched in `docs/kb/01-architecture.md`.
- E2. Stable entity ids as handles (with S49's fault: body ids renumbered at each regeneration, so a removed Box1 drops a selected `Body2` that lives on as `Body1`, are this item's to fix): the sketch and element ids Phase 2 already keeps, held by one test per claim, handed out as a typed handle in the state dump and the API; a lookup that answers "exact" or "no longer exists" as an error object (the rest of SolidCraft B5's ladder waits for Phase 4's bodies). Added 2026-11-14 (decision 305): and the three faults the audit found fixed first: a sketch id reused after an undo, body ids renumbered at each regeneration (S49), a feature name that returns after a reload; a profile named by its boundary; the lookup's answer typed for exact, several, suppressed, gone and not-a-handle.
- E3. Transactions: every mutating command runs as preview or commit; a transaction groups several commands as one undo step, all or nothing through a checkpoint (SolidCraft B1's batch rule; one AI message, one undo step); a structured JSON-lines transaction log with `history.list` and `history.diff` commands. Takes over chunk 6b item F3's rollback (decision 203). Added 2026-11-14 (decision 305): the batch rule is kept on the evidence of Inventor's, AutoCAD's, SolidWorks' and FreeCAD's transactions (decision 299; the audit's b.2); items E3a and E3b.
- E4. Permission classes read, edit, destructive, external and machine on every command; destructive and machine confirm in JJ CAD's own window; machine is refused on the headless and MCP paths, always. JJ CAD's Send to JJ Control is `external` (decision 255); the `machine` class stays, used by JJ Control's registry for its human-only commands.
- E5. Headless parity: every command the window runs, the headless path runs with the same result, the 14 dialog commands and the 48 canvas-tool commands included. Superseded 2026-11-14: the 17 dialog commands and the 48 canvas-tool commands included (measured 2026-11-14), and the edits that start from no command today (drags, value boxes, the palette): items E5a to E5f.
- E6. Error objects: every refusal carries a code, its plain-language sentence (unchanged: invariant 4) and the commands that would fix it; the window shows the sentence and offers the fix.
- E7. The query API, minimal: summary, measure (volume, area, bounding box, centre of mass), snapshot (the state dump) and diff, headless; the state dump of chunk 6's T1 is its first output.
- E8. SolidCraft B1's MCP shape: a bundled MCP add-on over stdio, running the core headless on a document, with the fifteen tools (list_commands, describe_command, execute, batch, inspect_design, measure, body_topology, set_parameter, screenshot, export, new_design, open, save, crash_reports, running), tool annotations from E1's flags, a file allow-list and raw scripting off; on the official MCP Python SDK `mcp` (MIT), pinned exactly (decision 188). Phase 3 bundles it as the MCP add-on with the live-app transport, `machine.*` never exposed (decision 198). Added 2026-11-14 (decision 305): `mcp` 2.3.0 with `mcp-types` 2.3.0, the specification of 2026-07-28; the SDK requires `jsonschema` (MIT), which decision 188 excludes: Dwayne's answer first. The shape is kept on the evidence of Autodesk's own servers (decision 299; the audit's b.7). Dwayne's answer, 2026-11-14 (decision 303): the SDK's own dependency tree is allowed in the optional `mcp` install group, used only by the MCP add-on's own process; JJ CAD's own code imports none of it. The add-on can be started read-only (decision 301).
- E9. SolidCraft B12 and B2 recorded: the gate, the import-direction contract and the hooks shown to hold B12 (no new tool); B2's redundant-versus-conflict rule checked against chunk 2's behaviour with a DOF-before-and-after test and Autodesk's wording (a Confirm row where Autodesk is silent). Added 2026-11-14 (decision 305): kept under decision 299 (the audit's b.9); and the Perpendicular defect the audit found.
- E10. SolidCraft B3: an orientation-preserving seed, so a dimension edit never flips a triangle or arc to its mirror solution; where the new value would flip it, the solve steps from the old value and reports "the new values would flip the sketch over". Added 2026-11-14 (decision 305): kept under decision 299 (the audit's b.9); the audit's hunt found seven flips in 1,386 edits on today's solve.
- E11. The worker-process rule: a core Job class (start, progress, cancel, done) with one JSON message contract, the STEP import moved onto it, a status-bar progress readout with a Cancel that works; the UI thread never runs heavy geometry (CLAUDE.md rule 12, change C5).
- E12. The add-on manifest format (id, version, API version range, type, entry point, declared permissions, bundled wheels; and decision 237's four fields: `license`, an SPDX expression; `run_mode`, `in_process` allowed only for permissive or LGPL code and `external` required for GPL and AGPL tools, checked at load and held by E16's test (decision 196); a reason beside each declared permission; `commands`, the command ids the add-on adds, each carrying decision 238's help record), the load-time check that a third-party add-on imports only `jjcad.api` (decision 122), an owner add-on and version on every saved feature with a placeholder on open when the add-on is missing (a schema bump with its migration test); the built-in plugins' direct imports measured and refactored where cheap, the rest recorded (rule 2).
- E13. Autosave and recovery (decision 197): recovery copies on a timer and the previous file's copy on save, both kept in JJ CAD's own folder in the user profile, nothing written beside Dwayne's design files; a restore prompt at launch; the crash report naming the recovery file. Fusion's auto-save and recovery behaviour is checked against Autodesk's words first (the planner chat found no Autodesk page on 2026-11-04), else a Confirm row.
- E14. The sketch's two costs (decisions 38, 104; S115): whether the per-piece split lifts departure 43's cap of about 800 copied points, measured; the large free piece's diagnosis bounded (decision 189: planegcs 0.9.6 kept; above an equation count measured by E14's spike the per-piece diagnosis is deferred with a plain message and run on demand; no private planegcs wheel).
- E15. Import hardening (S134, S135, S138, S141): a `use` fan-out cap and expat's growth bounded below 8 MiB with own guards (no `defusedxml`, decision 188), the Insert SVG preview's drag cost measured against its 14 frames a second, the imported arc's centre drift bounded where a later step leans on it.
- An opened STEP model saved as a design (decision 250, backlog P61; a new item, numbered and placed by Phase 2.5's planning): an opened STEP model saves as a design (`.jjcad`) with what is made on it, the imported model kept as the design's base bodies (`Document.base_bodies`, chunk 6b item F9) in the file's per-body BREP cache, with a `schema_version` bump, its migration and a test that opens an older file (architecture rule 6); Save on an opened STEP then saves it as a design instead of refusing, as Fusion's converted file "behaves like a regular Fusion file" (Autodesk's blog on importing STEP files). Reason: Phase 3's patterns, a holster's among them, can be drafted on an imported model and must be saved. The base bodies' stable names follow E2's stable-ID work.
- E16. The licensing rule (the brief's last Phase 2.5 item; its close-out session): the rule's text in CLAUDE.md and the charter (changes C2 and H2, decision 196) held by a test: no distribution whose licence is GPL or AGPL is imported into the JJ CAD process (`importlib.metadata` over the loaded modules against a named allowed list); every such engine runs as a separate process.
- The hosted ui job in 3 shards (decisions 288 and 289; the phase's first method item): a matrix of three parallel jobs, each running its third of `tests/ui`, at the triggers decision 153 names (a hand-off, "fix run N", by hand), cut by `pytest-split` 0.11.0 (MIT), a test-only dependency pinned exactly in the `dev` extra with its timings file committed; a hand-off's run is green only when every shard is green; `tools/run_count.py` and `tools/verify_report.py` add up the shards' counts and want each shard's line; the artifacts named per shard; a test that fails only once split is a real fault, root cause first, never a move back to one job; a shard added when the suite grows is the builder's under decision 137 with an M-entry. Nothing built or pinned before this item.

The order: E1 to E6 are blueprint 4.6's six gating items; E8 is SolidCraft B1, E9 B12 and B2, E10 B3; E11 the worker rule, E12 the manifest, E16 the licensing rule, as the brief orders them. E7 (the query API) sits between E6 and E8 because E8's tools `inspect_design`, `measure` and `screenshot` are E7's commands; E13 to E15 are the repository's own carried points (groups T5, T48, T49) placed with the items they lean on. Added 2026-11-14 (decision 305): built in the SPEC's order: error objects (E6a) and ids (E2) before transactions, because the record of commands needs both; the query commands (E7) before transactions, whose previews answer with a diff; the help records (E17) after the operations, so they are written once.

**Tests**
- E1: a test walks every toolbar button, menu action, marking-menu wedge, S-search entry and command-line alias and asserts each maps to a registry entry; every command's params schema uses only the subset the registry's own validator checks (types, required, enums, ranges; a test over the registry) and `Registry.to_json()` matches a golden export that changes only on purpose; `Session.run`'s six callers go through the availability check (a disabled command refused on every path).
- The help records (decision 238): a command without a help record fails the gate (seen failing first on a planted command); the record is in E1's JSON export; the two-stage card on rendered pixels with real input (invariant 4): its two stages timed, hidden on leave, click, key and focus change, never over the field being edited (decision 239).
- The kernel boundary (decision 234): the contract fails on a planted OCP import outside `jjcad/kernel`, seen failing first, and on a second OCP import site in a listed file; the exception list's length asserted and printed each run.
- E2: one test per claim: a fully constrained bracket's entity, constraint and dimension ids are unchanged after save and reload, after a dimension change and regeneration, and after an undo and redo; a handle to a deleted entity answers "no longer exists" with its code.
- E3: a batch of three commands whose third fails leaves the document unchanged and adds no undo step; a committed batch is one undo step; the log lists every committed command with its id, arguments and the changed ids; `history.diff` between two points names exactly the changed entities.
- E4: every registered command carries one of the five classes (a test over the registry); a `machine` command executed headless or through the MCP path is refused with its code; a destructive command in the window asks first (a real-input test on the confirm box).
- E5: one parametrized test runs every registered command headless (the dialog and tool commands through keyword arguments) and asserts a result or a plain refusal, never an exception; the state dump of a headless Line and Dimension equals the window's for the same inputs.
- E6: every refusal class has a code in the catalogue (a test over the exceptions); an OCCT exception inside a feature shows as a plain sentence, not OCCT's text; a refused Fillet's error object names the fix command and the window's status bar shows the sentence.
- E7: measure of the Phase 0 box equals its analytic volume, area and centre within 1e-6; the snapshot equals the state dump; the diff of two snapshots lists the changed keys only.
- E8: the stdio server started as a subprocess with the SDK's client lists the fifteen tools with their annotations, runs `new_design`, `execute sketch.line` and `inspect_design`, and a `batch` with a failing member leaves the document as it was; a path outside the allow-list is refused.
- E9: the DOF-before-and-after test for a redundant and a conflicting constraint on chunk 2's cases, with the approved wording; B12's record is the gate's own pass records and tests (`tests/unit/test_static_checks.py:39, 124`).
- E10: the chunk 3 spike's case E (a dimension 40 to -40, 0, 0.001, 80 on a fixed line and a rectangle's width) keeps the sketch's orientation or reports the flip; seen failing first on today's solve. Superseded 2026-11-14: zero and negative values are refused before the solve today, so case E does not fail. The five recipes of the audit's hunt (a triangle there and back, a tangent line, a parallel line, a symmetric pair, a six-line chain) keep every sign or are refused; each seen failing first on today's solve. Fusion's behaviour on a dimension edit that would mirror the sketch is researched first (Autodesk's words), else a Confirm row built to this reading; the message's wording is the session's (decision 101 c).
- E16: a test imports every module of `jjcad` and asserts, through `importlib.metadata`, that no loaded distribution's licence is GPL or AGPL (the allowed list named in the test); seen failing first with a GPL stub distribution on the path.
- E11: a STEP import on the Job class reports progress, cancels within a second and leaves the document unchanged; the window answers a click during the import (a real-input test); a worker that crashes gives a clean error object.
- E12: a manifest with an API range outside the running major is refused with its sentence; a manifest whose `run_mode` contradicts its `license` is refused with its sentence (decision 237); a third-party add-on importing `jjcad.ui` is refused at load; a file saved with an unknown feature type opens with a placeholder and saves it back unchanged (the migration test opens an older sample file, rule 6).
- E13: a crash after an edit is followed by a restore prompt at the next launch that gives the edit back; a save keeps the previous file's copy in JJ CAD's own folder, nothing beside the design file (decision 197).
- E14: the 10 x 10 pattern of a four-line rectangle solves and diagnoses within its tier's budget on the per-piece path (a timing test, the faster of two timings); a 2,000-segment free outline's diagnosis stays under the agreed bound or the diagnosis is deferred with a message. Superseded 2026-11-14 for "on the per-piece path": a pattern is one piece, so the per-piece split does not help it; on the path E14's spike chooses (the seed solved alone, the copies placed from it).
- E15: a crafted SVG with a thousand-fold `use` fan-out is refused in one sentence within a second; a crafted file growing a hundredfold under expat is refused below 8 MiB; the Insert SVG preview of 2,000 Beziers drags at or above 14 frames a second (a timing test). Superseded 2026-11-14 for the fan-out: a thousand copies of one path is a legitimate drawing. A crafted SVG whose nested `use` passes the cap on drawn elements is refused in one sentence within a second; a thousand copies are still read.
- The STEP model saved as a design (decision 250): a STEP file opened, a sketch made on its face, saved, reopened: the model and the sketch both back; an older file opens through the migration.

**Pass criteria**
- Every command the window can run is a registered command with a schema, a version, a permission class and the three flags, and `python -m jjcad --export-registry` writes the registry as JSON that passes the registry's own schema check and matches its golden.
- Every registered command runs headless and gives the state the window gives for the same inputs.
- Every mutating command runs as preview or commit; a batch is one undo step and leaves no half-done change.
- No `machine` command can be reached from the headless or MCP paths.
- Every refusal the user can see is an error object with a code and a plain sentence; none shows OCCT's text.
- The stdio MCP server passes its fifteen-tool test with the official SDK client.
- The STEP import runs on the Job class with progress and a working Cancel; the window answers a ViewCube click within one second while the import runs.
- An add-on manifest is read and checked at load; a saved feature records its owner and version; an older sample file opens.
- Autosave restores an unsaved edit after a forced close.
- No GPL or AGPL distribution is imported into the JJ CAD process (E16's test).
- Every Phase 2 test still passes (`pytest` locally: 2127 at `1cbc166`; the hosted run 540 counts 2109 because the runner deselects 18 ui tests) and every hands-on script of chunks 1 to 6 reads PASS on the new command layer. Superseded 2026-11-14 for the counts: (`python tools/gate.py full` locally: 2805 at `b1910ec`; the hosted run 820 counts 2787, 18 ui tests deselected on the runner) and every hands-on script of chunks 1 to 6 and 6b reads PASS, 700 views.

**Hands-on script steps** (decisions 181, 186; the chunk's script `tools/handson/p25c1.py`, each UI item writing and running its own steps with `--steps`, the close-out session running the whole script)
1. The bracket drawn and dimensioned by real input; the transaction log read back and compared with the clicks (E3); the state dump compared with the same commands run headless (E5).
2. An Insert DXF with One Sketch per Layer, then one Undo: one step undoes it all (E3's batch).
3. A destructive command (New with unsaved changes) shows the confirm; a machine-class stub command run from the command line is refused with its code in the status bar (E4).
4. A refused Fillet (two lines that do not meet) shows the plain sentence and the fix suggestion in the status bar (E6).
5. Open a STEP file: the status bar shows progress and Cancel; the window answers a ViewCube click during the import; Cancel stops it (E11).
6. The MCP server over stdio: list the tools, run `new_design`, `execute sketch.line`, `inspect_design` and `screenshot`; the screenshot equals the window's view of the same document (E8).
7. A 10 x 10 pattern (792 points) solves and diagnoses within budget; the copies are not coloured free (E14).
8. A crafted SVG with a `use` fan-out is refused in one sentence (E15).
9. Close the app during an edit; the next launch offers the restore; accept it (E13).

Superseded 2026-11-14 (decision 305): steps 1 to 15 as the SPEC's step list (`docs/specs/phase-2-5.md`, "The step list of `tools/handson/p25c1.py`"), copied here:

| Step | What is done by real input | What is read | Item |
|---|---|---|---|
| 1 | The bracket is drawn and dimensioned | the record of commands, line by line against the clicks; its replay with no window gives the same state dump | E3b, E5b, E5c |
| 2 | Insert DXF with One Sketch per Layer, then one Undo | every layer's sketch gone in one step | E3a, E5f |
| 3 | New with unsaved changes; a machine-class stub command from a test add-on, by its alias | the question shows and Cancel keeps the design; the stub is refused with its code in the status bar | E4, E12 |
| 4 | Fillet on two lines that do not meet; a click on the offer | the sentence and the fix beside it; the fix done as one undo step | E6b |
| 5 | Open a large STEP file; a ViewCube click while it reads; Cancel | the readout and Cancel in the status bar; the view turns within a second; the design unchanged after Cancel | E11 |
| 6 | The MCP server over stdio: the tools listed, `new_design`, `execute sketch.line`, `inspect_design`, `screenshot` | fifteen tools; the screenshot against the window's view of the same design | E8 |
| 7 | A 10 x 10 pattern of a rectangle on a constrained seed | the solve within its budget (the time printed); no copy coloured free | E14 |
| 8 | Insert SVG of a crafted file with a multiplying `use` | refused in one sentence; the sketch unchanged | E15 |
| 9 | The app killed during an edit; the next launch; Open in the recovery list | the list offered; the edit back; nothing beside the design file | E13 |
| 10 | The pointer rested on Line; Preferences, Show Tooltips off; rested again | stage one, then stage two with its link; no card when off | E17 |
| 11 | Horizontal on a line already horizontal; Perpendicular on a rectangle's two horizontal sides | each sentence names the constraints; the degrees of freedom unchanged | E9 |
| 12 | Open an inch STEP file; a sketch on a face; Save; close; reopen | the Units row reads inches; the model and the sketch both back | E19 |
| 13 | The triangle's dimension edited from 14.88 to 72.70 and back; the tangent line's radius from 40 to 2 | the triangle on its own side at each value; the line on its own side, or the refusal's sentence | E10 |
| 14 | A line drawn, undone and drawn again; Box1 removed with Box2's body selected | the new line's id is new (the state check); the body still selected | E2 |
| 15 | Box picked in the S search | a box in the view; the title marked changed | E3a |

**Sessions** (five items at most each, a planned hand-off, decisions 141 and 155)

Superseded 2026-11-14 (decision 305): the table of sessions 1 to 4 and the close-out below is replaced by the SPEC's groups 1 to 6 and the close-out, which follow it.

| Session | Items | What it leaves |
|---|---|---|
| Phase 2.5 session 1 | E1, the help records, the kernel boundary, E2, E3 | the registry with its help records, the OCP boundary, handles, transactions |
| Phase 2.5 session 2 | E4, E5, E6, E7, E8 | permissions, headless parity, error objects, the query API, the stdio MCP server |
| Phase 2.5 session 3 | E9, E10, E11, E12, E13 | B12 and B2 recorded, B3, the Job class, the manifest, autosave |
| Phase 2.5 session 4 | E14, E15 | the sketch costs, import hardening (decisions 234 and 238 added two items after E1; Phase 2.5's planning may place them again) |
| Phase 2.5 close-out | E16 (the licensing rule's test; its text is C2 and H2), the whole `p25c1.py` by real input, `handson_check.py --all` (chunks 1 to 6 on the new layer), the wheel-audit table and ABI line (group T13), the merge (decision 182) | Phase 3's planning starts |

The groups since 2026-11-14 (the SPEC's "The order and the sessions"; a session hands off earlier when its context line says so):

| Group | Items | What it leaves |
|---|---|---|
| 1 | M-Q, E18, E1a, E6a, E2 | the shards, the OCP boundary, the typed record with its export, error objects, ids that never move |
| 2 | E7, E3a, E3b, E4, E1b | the query commands, transactions and previews, the record of commands, permission classes, one way in with the counted list |
| 3 | E5a, E5b, E5c, E5d, E5e | every edit of a design and a sketch as a typed operation |
| 4 | E5f, E6b, E8, E17, E9 | every command with no window, fixes offered, the MCP server, the help layer, the constraint refusals |
| 5 | E10, E11, E12, E13, E19 | no flips, the Job class, the manifest, autosave, the STEP model as a design |
| 6 | E14, E15 | the sketch's costs, import hardening |
| Close-out | E16; the whole `p25c1.py` by real input; `handson_check.py --all`; the wheel-audit table and ABI line (group T13); the KB's close-out pass (`docs/kb/UPDATE.md`); the merge (decision 182) | Phase 3's planning starts |

Where this departs from the blueprint's Phase 2.5 table: its machine definitions and post packages move to Phase 5.5 and Phase 9 (D2), its immutable microversion history is not built (D3), its main-thread marshalling is part of E1 and E8 (the registry's execute runs on the main thread when the window is up, directly when headless).

Dependencies and toolchains (decision 188): the official MCP Python SDK `mcp` (MIT) pinned exactly; no `jsonschema`; (amended 2026-11-14 by decision 303: the SDK's own dependency tree, `jsonschema` among it, sits in the optional `mcp` install group used only by the MCP add-on's own process; JJ CAD's own code imports none of it and keeps its own validator); no `defusedxml`; the native toolchain (MSVC Build Tools, scikit-build-core, CMake, nanobind) deferred to the first native need; a Rust toolchain only if Phase 3's nesting test picks jagua-rs; PySide6 pinned exactly at the installed version.

---

## Stage B: First modules

### Phase 3: Leather module
Port and extend the existing browser prototype (Jack James Pattern Works).

**Features**
- Pattern pieces with line roles: cut, stitch, fold, skive zone, grain arrow, notch, punch, label
- Seam and stitch allowance as a parametric offset
- Stitch holes by pricking-iron pitch, machine stitches per inch, or laser hole diameter; corner rule that lands a hole on every corner; matching hole counts on mating edges
- Parametric templates: bifold, front-pocket card holder, long/checkbook wallet, trifold, tote, OWB pancake holster, IWB single-clip holster, belt with buckle, magazine pouch
- Gun outline from key dimensions or an imported traced image
- Hide import from photo or scan, with quality zones and defect areas
- Nesting with grain and rotation limits, defect avoidance, yield and cost report
- Output: layered DXF, SVG, HPGL, tiled 1:1 PDF with calibration square, clicker-die outlines
- Fold and skive allowances as parametric offsets, like the seam allowance (the 3D fold preview stays Phase 7)
- Nesting: part-in-part, a Quick Nest distinct from the full run, stretch zones, cost per part in the yield report; the nesting-engine test at the phase's start [a dependency decision for Dwayne at Phase 3's planning: the own NFP and genetic nester against jagua-rs's bin-packing engine (MPL-2.0, allowed in-process by decision 196) with an own optimizer through PyO3; spyrrow (MIT) for rectangular stock; section 9 of the close-out plan]
- The thin output lane (decision 187): layered DXF and SVG with the line roles as named layers and a one-click Send to LightBurn companion link; HPGL and DMPL for the Summa-class knife cutter and plotter, sent over the machine's port where the vendor documents it, else a file; registration marks; the hands-on step that cuts a card holder's outline on each machine, marked "machine not here" until it arrives. Superseded 2026-11-08 for the sending over the machine's port: see the JJ Control v0 bullet below (decision 256).
- JJ Control v0 with the thin lane (decisions 251, 252 and 256): `jjshop` v0 (the HPGL and DMPL writer and reader, `.jjjob` v1), JJ Control's first window (connect to a serial port, load a package or a file, backplot, send, pause, stop) with one knife or plotter profile, and JJ CAD's Machines panel as a stub ("Send to JJ Control" by file); about one chunk of 6 to 8 items, sized at Phase 3's planning; the HPGL and DMPL sent over the machine's port are JJ Control's, Send to LightBurn and the files stay JJ CAD's; one repository, three top-level packages (`jjcad/`, `jjshop/`, `jjcontrol/`), their import-linter contracts and CLAUDE.md's layout line made when the packages are created
- Insert Canvas (a photo to trace, calibrated) (P41); DXF TEXT and MTEXT as editable sketch text (P32); SVG text as a text object if research settles it (P31)
- Control-point spline, conic curve, curvature (G2) spline to spline, the scale-on-first-dimension preference, Sketch Chamfer, Fillet between 2 parallel lines and at a point at 2 intersecting lines (P2, P7, P8, P13, P44, P46, with P31 and P32; decisions 193, 200 and 204)
- The MCP server as a bundled add-on over Phase 2.5's registry (E8) with the live-app transport (the close-out plan's D1), `machine.*` never exposed; product skills shipped with it (decision 198; the in-app assistant panel is Phase 4's)
- The learn-by-play layer's pieces 2 to 5 in the phase's first chunk (decision 238), each a labelled departure: clips captured by the hands-on harness (a scripted use of each command, frames to a short looping WebP, a gate check that no command lacks a record and no clip is older than its command's last UI change); synonyms in the S search ("round the corner" finds Fillet, "hollow" finds Shell), seeded from the command-line aliases, a Confirm row unless Autodesk documents synonym matching; explain mode (Shift+F1 or a ? button: click anything for its card, Qt's `QWhatsThis` with rich text and `QWhatsThisClickedEvent` for Learn-more); the Beginner/Expert switch (decision 240: Beginner on first launch, one click to Expert, remembered as a preference; Beginner shows stage two sooner and step hints in the status bar, Expert the name and shortcut only; a labelled departure, Fusion's tooltips being on or off only)
- Fusion's default measure in the phase's first chunk (P60, decision 248): selecting geometry shows a measurement beside the selection's count and type (a sketch line's length, a profile's or face's area, as the selection allows; Autodesk's blog of 7 May 2016, "Select and Get Simple Measurements"), with Fusion's preference to turn it off (`GeneralPreferences.isDefaultMeasureShown`), the figures from Phase 2.5's E7 query API; what Fusion shows for each other type and for several objects quoted from Autodesk's pages before the item's SPEC, else Confirm rows; the Measure tool itself stays in Phase 4
- The degree 5 fit point spline in the phase's first chunk, its first item (P74, decision 291): the fit point spline becomes a degree 5 multi-span spline, as Fusion's is (an Autodesk employee, forum m-p/9273859), through every fit point, at least rate-of-curvature continuous (G3) at an interior fit point with no handle active (an Autodesk alumnus, forum m-p/5469737), curvature continuous (G2) at a fit point whose tangent or curvature handle is active (Confirm row FS2), the same continuity round a closed spline's closing point as at any other fit point, the tangent and curvature handles working as today; the construction chosen by measurement on the same fit points (the degree 3 curve, a G3 quintic and the G4 quintic, with uniform, chord-length and centripetal spacing: the curvature comb's jumps and the overshoot between points), never below G3, the figures in its SPEC and report (corrected 2026-11-14, decision 297; the help page SKT-REF-SPLINE-DEGREE-CONTROL covers Control Point Splines only and is no longer cited here); JJ CAD's own quintic construction on OCCT's B-spline curve (no new dependency without Dwayne's decision); the solver's spline, the file format (a schema bump with its migration, and a rule Dwayne is shown before it is built for what an old design's degree 3 splines become), DXF and SVG export and import, Offset, Trim, Break, Extend, Mirror and the patterns on a spline, the curvature comb, every golden that shows a spline changed on purpose once; its own SPEC written from research first, beside P7
- The learn-by-play layer's piece 6 in the phase's last chunk, after the thin laser and knife lane (decisions 187 and 238), so the machines are never delayed: the first guided lesson driving the real UI (the card holder, this phase's own test part); Fusion's in-app guided lessons checked on Autodesk's help before its SPEC

**Tests**
- Golden DXF for each template at three sizes
- Hole-count equality on every pair of mating edges
- Nesting: no overlaps, all pieces inside the hide, none on a defect
- Yield regression on a fixed hide and piece set
- The nesting-engine test: the same hide and piece set through each candidate, yield and time recorded
- The thin lane's files read back by LightBurn's importer (a DXF with named layers) and a HPGL parser
- The degree 5 fit point spline (P74, decision 291): the curve's degree read as 5 and every fit point on it; the curvature comb of the same fit points at degree 3 and at degree 5 measured, the figures printed; the same continuity round a closed spline's closing point as at any other fit point, never below G3 (corrected 2026-11-14, decision 297); an older file's degree 3 splines opened through the migration
- The default measure (P60, decision 248): a selected sketch line's length and a profile's area read on the rendered readout by real input; the preference off hides them

**Pass criteria**
- Every template regenerates at three sizes
- Zero overlaps in nesting output
- Printed calibration square within 0.25 mm (a shop step since 2026-11-04, decision 195: the script checks the square's size in the PDF on screen; the printed square is logged when Dwayne measures it, never gating the phase's close)
- A card holder nested on a hide with one defect zone, none of its pieces on the defect
- The HPGL file cuts the card holder's outline on the knife when it arrives: a shop step (decision 195), logged when Dwayne does it, never gating the phase's close

**Hands-on check:** print, cut, and stitch one card holder from the output.
Hands-on script steps: the card holder's pattern drafted, nested and written as DXF, SVG, HPGL and the tiled PDF, each read back and measured on screen; the shop step: Dwayne prints, cuts and stitches it (recorded, not a gate; decision 195).

### Phase 4: Solid modeling and timeline
**Features**
- The first chunk's geometry benchmark set (decision 229): Dwayne's four product families, NIST's public STEP test models made in commercial CAD, hard cases (variable fillets, shells, tangent booleans, lofts and sweeps) and its kernel tier, the challenge ladder (decision 244: `docs/research/kernel-challenge-suite-smlib-2026-11.md` section 4's 21 parts and 2 procedures, G1 to G8, W1, W2, B1, B2, T1 and P0 to P5 probed, V1, H1 and A1 to add, S1 a STEP round trip of every part built and R1 three fresh processes per part per engine; expected values never from an engine: exact ones from `refs.py`, else two independent engines agreeing within 1e-6 with a fine-mesh integration as the tie-breaker; the probe in `docs/research/kernel-probe-2026-11/` the seed of `tests/corpus`, not run by the gate until this phase rewrites it as tests), run again at every phase that builds geometry (4, 7, 9, 10); a case where JJ CAD falls short of a world-class engine's published result becomes a backlog row worked until closed (own fixes from published methods first, then other open engines, a licensed engine only as Dwayne's stack decision); the research assistant's geometry-engine survey before this phase's planning
- Extrude, revolve, sweep, loft, hole, cosmetic thread, rib
- Fillet, chamfer, shell, draft, press-pull
- Rectangular, circular, and path patterns; mirror
- Combine, split body, split face
- Construction planes, axes, and points
- Parameters table with expressions; a rename that follows into a solid feature, in the phase's first chunk (P47, decision 206)
- Timeline: rollback, reorder, suppress, edit feature
- Measure, section view, mass properties
- Import and export: STEP, IGES, STL, 3MF, OBJ
- Primitives: cylinder, sphere, torus, coil, pipe (box exists as Phase 0 code); emboss; web; boundary fill; offset face; replace face; body scale; silhouette split; modelled thread; a Plastic line (rules, boss, lip, rest, snap fit)
- The fillet set: variable, rule, G2, chordal, setback, with a longer fallback ladder and the rule "fillet only un-merged boolean results"; the ladder's step 1 a seam-aware retry (decision 243): when a fillet or chamfer fails and a chosen edge is split at a periodic face's seam (sphere, cylinder, torus), the primitive is rebuilt with its seam turned away from the chosen edges (a hidden recipe value, so it replays) and the feature retried once; a chamfer's distance on a curved face is OCCT's straight-line (chord) setback until Autodesk's words settle it (Confirm row U92)
- Shell, offset and thicken checked beside BRepCheck (decision 243): the volume moves the way the operation promises (a hollow weighs less than its body) and the shell and solid counts are what it promises (a closed hollow has one more shell); a failure stops the feature with its message and is never retried until it passes. Fusion's Shell with no faces selected is offset, closed and cut (OCCT has no one-call closed hollow)
- Construction geometry types: offset, angled, tangent and midplane planes; axes through edges, cylinders and two points; points; the Inspect panel's contents: measure, section, mass, centre of mass
- Named views; the undo depth (200 steps today) as a preference; a configurations table (rows, columns, rules, preview, activate) as the last chunk
- Sketch on a face, Project, Intersect, Include 3D Geometry, Slice, 3D sketch, Redefine Sketch Plane, a solid tool finishing the sketch (F1 to F7); selection filters, Select Through and Select By Boundary (P11), Freeform and Paint selection (P10), Text On Path (P9), Change Parameters' Favorites, search and CSV (P12), a self-crossing spline splitting its profile (P16) (decision 193); the rest of Change Parameters' Unit list and of a Text parameter (P45, decision 202)
- Semantic selectors in the query API (a face by feature and role); the evaluation cache in regenerate (SolidCraft B8); the rest of the naming ladder (SolidCraft B5); a basic-and-advanced expander on the dialogs
- The OCCT 8 move at the phase's start, as its first item, behind jjcad/kernel/ocp_compat.py with an import-linter contract, the golden geometry corpus (decision 107's four families) run on 7.8 and 8.0.1 first, 7.9 skipped (decision 190); it clears decision 234's exception list as each area is rebuilt, the 2D sketch files through a `kernel/geom2d` wrapper (the viewer's AIS use stays on the OCCT side of the boundary); the probe's notes for `ocp_compat.py` on cadquery-ocp 8.0.1.1.0 (decision 243): `TopoDS.Edge_s(...)` is now `TopoDS.Edge(...)` (TopoDS became a namespace); `Bnd_Box.Get()` returns an object Python cannot read (use `CornerMin()` and `CornerMax()`); `TopTools_ListOfShape` is now `OCP.collections.List_TopoDS_Shape`; OCCT has no one-call closed hollow (`MakeThickSolid` with no faces removed returns only the inner skin)
- The second-opinion kernel as the phase's second item, right after the OCCT 8.0.1 move is green, which never waits on it (decisions 232 and 241): SMLib through `smlibpy` (MIT AND Apache-2.0 AND OFL-1.1; the exact version chosen when the item is built, through decision 236's gate, into `pyproject.toml`'s optional `oracle` group), validation only, never authoring, in a `kernel-oracle` worker process on rule 12's Job class (E11); it rebuilds each benchmark part from its recipe (the independent second opinion) and imports our exported STEP and measures and checks it with smlibpy's `check()`; it reports built or refused (with smlibpy's located reason), valid or not, volume, area, centre of mass, bounding box, face and edge counts, time, and whether three fresh-process runs agree; it never writes a body into a document; it runs on decision 229's benchmark set in CI and behind a developer-only "Check with second kernel" command; every disagreement with OCCT becomes a decision 229 gap row
- Imports widened: PLY and glTF
- The in-app assistant panel (Ask mode over the query API) on the MCP add-on's command layer (decision 198)

**Hard items and methods**
- *Fillets and shells:* validate every result, retry with adjusted tolerance, then fail with a clear message. Maintain a library of known-difficult cases as tests.
- *Stable references:* all feature inputs use persistent IDs from Phase 0.

**Tests**
- Validity check after every feature on 50 benchmark parts
- Volume, area, and centre-of-mass compared to golden values
- Regeneration suite: change an upstream dimension, confirm downstream features survive
- Import of the NIST model-based-engineering STEP test files
- tests/corpus: recipe.json and expected.json per reference part (volume, area, centre of mass, bounding box, face counts, Hausdorff against a reference STL), the expected values never taken from the program's own output (SolidCraft B6)
- The nightly action matrix: every operation on every face and edge of the corpus, the pass rate recorded and never allowed to fall (SolidCraft B7)
- The OCCT 8.0.1 move (decision 244): the challenge ladder run on the current pin and on 8.0.1; no part that passes on the current pin may fail on 8.0.1
- The second-opinion kernel (decisions 232 and 241): a corpus run reporting per part; three fresh processes compared; a disagreement with OCCT named, never hidden; a STEP import of an OCCT-built part measured and checked by smlibpy's `check()`
- The seam-aware retry (decision 243): the ladder's G5, its groove blend on the sphere's seam, built after the retry, within 1e-6 of `refs.py`'s chord value
- Shell, offset and thicken (decision 243): a planted wrong hollow (a cavity inside out, or none) stopped with its message, seen failing first
- The promotion bar (decisions 233 and 242), measured on decision 229's benchmark set with its kernel tier and re-run at each phase that builds geometry (4, 7, 9, 10): a kernel is promoted from validator to author only when all eight hold: (1) its licence confirmed permissive at the exact version, every bundled part recorded; (2) a CPython 3.12 Windows x64 wheel on PyPI, or our own build green on the Windows runners; (3) build success on the set at or above OCCT's, and repeatability 100 percent (three fresh processes agree); (4) fillet coverage at or above OCCT's, including at least one curved-curved case OCCT fails; (5) a STEP round trip (export, re-import, volume unchanged) on every part it builds; (6) two active maintainers, or twelve months of regular releases; (7) every part with an exact reference (`refs.py`) built within 1e-6 relative in volume and area, at full size and at 1:100 scale; (8) no invalid or wrong body ever returned as success on the challenge ladder. The bar is for a challenger: OCCT stays the author, guarded by decision 243

**Pass criteria**
- All 50 benchmark parts regenerate valid
- At least 95 percent of the regeneration suite survives upstream edits
- NIST STEP files import as valid solids
- The challenge ladder: every part that passes on the old OCCT pin passes on 8.0.1; the second-opinion kernel's run reports every part, each disagreement a decision 229 gap row
- A kernel promoted from validator to author only on the promotion bar's eight criteria (decisions 233 and 242), as a per-document choice made at file creation, never per feature and never by B-rep translation between kernels mid-timeline; adding it is still a stack decision of Dwayne's (invariant 3)

**Hands-on check:** model a real part from the shop, change three dimensions, confirm nothing breaks.
Hands-on script steps: a shop part modelled by script with three dimension changes, the timeline and the state dump read after each; the shop step: the same part by hand once.

### Phase 5: 3D printing
**Features**
- 3MF and STL export with resolution settings
- Checks: overhang, minimum wall thickness, small features, bed fit, volume and mass
- Mesh import and repair; mesh booleans with Manifold
- Companion link: send to PrusaSlicer or OrcaSlicer with a chosen profile
- 3MF is the default hand-off; the slicer runs as a subprocess (a GPL slicer never in-process, decision 196); a resin step (hollow, drains, supports); a layer and G-code preview with time and filament readouts; plates as projects; one "Make it" entry shared with the output lane
- A printer send (Moonraker, PrusaLink) goes through JJ Control's printer profile; the slicer's own upload stays allowed (decision 256)

**Tests**
- Known thin-wall and overhang parts are flagged
- Slicer command-line run produces G-code without errors
- Manifold and lib3mf arrive as pinned dependencies at this phase's planning (a decision for Dwayne)

**Pass criteria**
- All known-bad parts flagged
- Exported 3MF slices cleanly

**Hands-on check:** print a 20 mm calibration cube; it measures within 0.1 mm.
Hands-on script steps: the 20 mm cube exported as 3MF and sliced by the companion, the G-code's layer count read; the shop step: the printed cube measured (within 0.1 mm; decision 195: logged when Dwayne measures it, not a gate).

### Phase 5.5: Laser, knife and plotter output with machine connect (decision 106; the full output lane after Phase 5, decisions 187 and 194; split into 5.5a and 5.5b, decision 256)
Split 2026-11-08 (decision 256). **5.5a (JJ CAD):** the toolpath format, the operations, machine-definition authoring, the posts, the preview, "Make it" then Send, to JJ Control as a `.jjjob` package by file or through JJ Control's local HTTP API (decision 252). **5.5b (JJ Control v1):** grblHAL over serial and Ethernet, Ruida upload, printers, the job queue, readouts, jog, home, probe, resume from line, level of detail for huge files, alarms, the pre-job checks (decision 255), the machine library and `GET /machines`, the contract tests, the gantry's ganged auto-squared axes. The features below are 5.5a's unless they say 5.5b.
**Features**
- One editable toolpath format inside the .jjcad document: moves with operation, tool, feed, laser power, knife angle and lift flags; true arcs; shared with Phase 9
- Laser, drag-knife, tangential-knife and plotter operations: kerf as a cut setting applied in the toolpath, lead-ins, tabs, cut order (inner first, by priority, least travel), pierce dwell, knife overcut, corner lift and rotate, registration marks
- Preview with time in the viewer; the preview equals the post
- Machine definitions (TOML or JSON: kinematics, travel, axes, arc support, feeds, dialect, per-machine tolerances) and post-plus-machine packages; starter posts GRBL, grblHAL, Ruida (the reverse-engineered format, meerk40t's MIT writer as the reference), HPGL, DMPL
- Machine connect and streaming: the sender with resume from line, the G-code parser, level of detail for huge files; the 10 x 20 ft gantry's ganged auto-squared axes (grblHAL $8, $347 to $349). Superseded 2026-11-08: 5.5b's, in JJ Control (decision 256).
- A material library (the shop library pack's first rows)
- Plasma cutting as a tool kind in the 2D Profile operation (decision 222, P50): kerf, pierce height and delay, lead-in and lead-out, the small-hole feed rule, torch on and off codes, inner cuts first, THC left to the controller; grblHAL and LinuxCNC QtPlasmaC posts; a plasma table joins the machine list; bevel plasma out of scope, as in Fusion
- Laser raster engraving, a labelled non-Fusion addition with LightBurn as the leader (decision 223, P51): dither and grayscale modes, DPI, scan gap, overscan
- DXF machine export: R2000 beside chunk 6's R2010 and R12, and a spline-to-arc option with a tolerance, a golden per version; Fusion's own DXF version checked first (decision 228, P55)
- 5.5b, JJ Control v1 (decisions 252, 254, 255 and 256). The controllers its machine profiles follow (decision 254): grblHAL on an Ethernet-capable board (Teensy 4.1 class) for routers, mills, the knife, the plotter and the 10 x 20 ft gantry (Ethernet first, USB serial second); LinuxCNC with a Mesa card for plasma and anything that needs torch height or real-time control (QtPlasmaC runs the torch height); Ruida on the CO2 lasers (the whole job uploaded and run from the controller's memory); 3D printers through Moonraker or PrusaLink; Mach4, Masso, Centroid and other used machines' controllers get a file and a setup sheet. The `.jjjob` package (decision 252: a ZIP holding `job.json`, the posted file, the toolpath JSON it was posted from, a thumbnail and a setup sheet) by file or through JJ Control's local HTTP API (found by mDNS: upload a job, read the jobs, the status and the machines); an upload never starts a job (decision 255); one `.jjjob` fixture suite runs in both programs' tests; testing without machines: the grblHAL simulator over TCP, a Ruida fake on the documented UDP protocol, an HPGL loopback over a virtual serial pair

**Tests**
- Golden output per post on the card holder and the bracket; the preview's move list equal to the post's; a streamed file of a million moves without a stall (a timing test; 5.5b's, in JJ Control, decision 256)

**Pass criteria**
- The same toolpath previewed, posted and streamed gives the same moves (the preview equals the post equals JJ Control's backplot, decision 256); a kerf change moves the cut and not the geometry

Hands-on script steps: a card holder's outline cut file written for the laser (Ruida and GRBL), the knife (HPGL, DMPL) and the plotter, each previewed with its time; the shop steps: one cut on each machine when it is here (decision 195: logged when Dwayne does it, not a gate).

---

## Stage C: Shop modules

Built in decision 194's order (2026-11-04): Phase 5.5 first, then Phase 9 part 1 (2.5D CAM), then Phases 6, 7 and 8, then Phase 9 part 2; the sections keep their numbers.

### Phase 6: Assemblies
**Features:** components and occurrences; joints (rigid, revolute, slider, cylindrical, planar, ball); as-built joints; interference check; bill of materials; exploded view.
**Features (added 2026-11-04):** pin-slot joint, joint origin, joint limits, drive joints, motion link, rigid group, contact sets, the component command set (create, activate, ground, insert design with links), motion study, exploded-view animation, clearance, a standard-parts and fastener library with STEP insert (P42's home).
**Method:** SolveSpace solver for joint constraints. Start with rigid, revolute, and slider, then add the rest.
**Note for Phase 6's planning (2026-11-04):** the joints solver is not reopened now (the Method line stands); it is a stack decision for Dwayne at this phase's planning, between the FreeCAD fork of OndselSolver (LGPL-2.1, active, last commit 2026-09-19) and SolveSpace libslvs in a worker process (it aborted the Python process in the Phase 2 spike); never in-process GPL code (decision 196).
**Tests:** degrees-of-freedom count per joint type; interference volumes against golden values.
**Pass criteria:** joints move only within their limits; interference results match.
**Hands-on check:** assemble a hinge and drive it.
Hands-on script steps: the hinge assembled and driven by script, the joint's limit read.

### Phase 7: Sheet metal and leather folding
**Features:** flange, bend, unfold, flat pattern with K-factor and bend tables; leather fold preview from fold lines to 3D with material thickness; flattening of developable surfaces; shoe-last flattening prototype using mesh flattening.
**Features (added 2026-11-04):** hem, refold, a rules library, convert to sheet metal; Phase 7 owns the 3D fold and edge preview (Phase 3 has the 2D allowances).
**Tests:** flat length against the bend-allowance formula; fold then flatten returns the original outline.
**Pass criteria:** flat length within 0.05 mm of formula; fold/flatten round trip within 0.1 mm.
**Hands-on check:** compare a flattened last against a taped real last.
Hands-on script steps: the flattened last compared with the taped last's scan on screen; the shop step: the taped last.

### Phase 8: Drawings
**Features:** sheets and title blocks; base, projected, section, and detail views; dimensions and notes; parts list; PDF and DXF export.
**Features (added 2026-11-04):** GD&T feature-control frames and datums (ASME Y14.5 and ISO); automatic base and projected views with dimension placement on OCCT's hidden-line removal.
**Tests:** visible-edge counts against golden values; scale check on exported PDF.
**Tests (added 2026-11-04):** a frame's text and symbols against a golden; the automatic views' visible-edge counts.
**Pass criteria:** printed drawing measures to scale; dimensions update when the model changes.
**Hands-on check:** produce a shop drawing for a Phase 4 part.
Hands-on script steps: the shop drawing produced and its PDF measured on screen; the shop step: the print.

### Phase 9: CAM
Phase 9 part 1 is the 2.5D CAM below, built after Phase 5.5 (decision 194); part 2 is the lathe and multi-axis subsection at the end of this phase (one naming scheme for the build order and this phase, decision 194).
**Features**
- Setup, stock, work coordinate system, tool library
- 2D: face, contour, pocket, drill, engrave, 2D adaptive clearing
- Laser and knife cutting: lead-ins, tabs, cut ordering, oscillating-knife tangent control. Superseded 2026-11-04: see Phase 5.5 (decision 194).
- 3D: parallel and waterline finishing through OpenCAMLib
- Stock-removal simulation
- Post-processors: GRBL, LinuxCNC, Marlin, laser, knife, on a versioned post API. The laser and knife posts: Superseded 2026-11-04: see Phase 5.5 (decision 194).
- The toolpath format of Phase 5.5 for milling; backplot with step-through; edit tools that re-post; G-code import into the format; arc fitting at a per-machine tolerance; the preview-equals-post rule; operation templates
- JJ Control's share (decision 256): CAM, the posts and the preview stay JJ CAD's; backplot geometry lives in `jjshop`; streaming is JJ Control's; the preview equals the post equals the backplot
- 2D: slot, trace, thread, bore, circular, 2D chamfer; 3D beyond parallel and waterline: scallop, pencil, steep and shallow, adaptive, horizontal; rest machining; feature recognition later
- Tri-dexel stock simulation with holder, shank and fixture collision; mesh as CAM input
- Posts: LinuxCNC, Mach4 (its G-code manual), Masso (docs.masso.com.au/supported-g-codes and cam-post-processors), Klipper; a deterministic G-code limit check against the machine definition; the shop library of materials, tools and machines
- Part 1: Fusion's tool-library JSON as the shop library's import and export format, so vendors' libraries published for Fusion load as they are (decision 224, P52; or the Shop library pack); a Mach4 plasma post (decision 222)
- OpenCAMLib as a dependency decision for Dwayne at this phase's planning: PyPI's newest wheel (2023.1.11) stops at CPython 3.11, so a source build for 3.12 or another 3D engine

**Method:** start with 2.5D. No G-code is released unless the simulation and gouge check pass.

**Tests:** golden G-code per post; gouge check on benchmark parts; simulated removal volume against expected.
**Pass criteria:** zero gouges; G-code matches approved references.
**Hands-on check:** air cut, then a cut in foam or scrap leather.
Hands-on script steps: the air cut's G-code simulated and posted, the preview equal to the post; the shop steps: the air cut, then foam or scrap leather.

### Phase 9 part 2: Lathe and 4- and 5-axis
**Features:** turning profile to post; a fourth axis; machine kinematics files; huge-file streaming. Huge-file streaming: Superseded 2026-11-08: JJ Control's (decision 256).
**Pass criteria:** a turned part's G-code matches its reference.
Hands-on script steps: written with the part's plan (decision 181).

---

## Stage D: Extensions

### Phase 10: Surfaces and mesh
**Features:** patch, loft, offset, trim, extend, and stitch surfaces; thicken; mesh remesh and reduce; mesh to solid for simple meshes.
**Features (added 2026-11-04):** zebra, draft, curvature-map and continuity analyses; surface fillet; ruled, surface extrude, revolve and sweep, reverse normal, unstitch, untrim. No native subdivision surfaces: the Out-of-scope line on Fusion's Form workspace stands (a change there is Dwayne's).
**Features (added 2026-11-06, decision 226):** FreeCAD .FCStd and Rhino .3dm import as backlog rows for this phase's planning (P53, P54), labelled non-Fusion. Parasolid, ACIS, JT and native CAD files are not planned: STEP and IGES only (decision 225).
**Tests:** a surface checklist test over the 19 surface commands of the SolidCraft list, each built or on the Not Fusion list. (Amended 2026-11-15, decisions 299 and 308: the checklist is Fusion's Surface tab as Autodesk's help lists it, 7 Create and 13 Modify tools, each built or on the Not Fusion list; the SolidCraft list is a cross-check.)
**Pass criteria:** stitched closed surfaces become valid solids.
Hands-on script steps: written with the phase's plan (decision 181).

### Phase 11: Stress analysis
**Features:** linear static and modal studies using Gmsh for meshing and CalculiX for solving, with loads, constraints, and results shown inside the app.
**Features (added 2026-11-04):** thermal studies, through the simulation-lite pack (the Packs table: after Phase 9 part 1, no pack ahead of Phase 5.5 and CAM).
**Pass criteria:** cantilever beam deflection within 5 percent of beam theory.
Hands-on script steps: written with the phase's plan (decision 181).

### Phase 12: Companion links
| Need | Program | Handoff |
|---|---|---|
| Photoreal rendering | Blender | Export mesh with materials, open in Blender. Superseded 2026-11-04: see "The Blender bridge" below. Superseded 2026-11-16 (decision 320): Blender is outside JJ CAD's scope; render and organic shapes are done in Blender outside JJ CAD on exported files |
| Organic sculpting | Blender | Round trip: mesh out, mesh back in as a body. Superseded 2026-11-04: see "The Blender bridge" below. Superseded 2026-11-16 (decision 320): Blender is outside JJ CAD's scope; render and organic shapes are done in Blender outside JJ CAD on exported files |
| Electronics | KiCad | Import board STEP into an assembly; export enclosure outline to KiCad. Superseded 2026-11-04: see "Electronics" below |
| Version history | Git | Hidden behind a Versions panel |
| Machine control | JJ Control | The `.jjjob` package by file or local API (decision 252) |

**JJ Control (decisions 251 and 256):** a companion built by us, the machine sender and operator screen; JJ CAD's thin Machines panel (an add-on on Phase 2.5's E12 manifest) shows the machines JJ Control knows and their state, with Send to JJ Control and Open in JJ Control; JJ CAD never opens a serial port or a machine socket.

**The Blender bridge (scope decision S1, scope-blender-electronics-cloud.md, 2026-10-25).** A JJ CAD add-on inside Blender giving it a "JJ Organic" workspace; a local socket; send a body as a mesh, pull the mesh back as a body; background renders and turntables; an optional MCP so an assistant can script Blender; the add-on carries its own GPL licence file; no Blender inside JJ CAD. Superseded 2026-11-16 (decision 320): Blender is outside JJ CAD's scope; render and organic shapes are done in Blender outside JJ CAD on exported files; no bridge, no add-on inside Blender, no "JJ Organic" workspace and no GPL add-on licence file are built.

**Electronics (scope decision S2, 2026-10-25), after Phase 6.** 12a: the sketch outline and holes written to .kicad_pcb by a thin S-expression writer of our own (Edge.Cuts, mounting holes), the board's STEP back into the assembly, a render preview through kicad-cli, a sketch-point to footprint map for re-sync. 12b: kicad-python over KiCad's IPC API (a dependency decision for Dwayne at its planning), Edge.Cuts live, part positions both ways, out-of-sync markers; never the old in-process pcbnew module. 12c: a JJ CAD electronics browser, a device library with vendor part search, a guided new-board wizard, one-click fab outputs through KiCad's batch jobs, SPICE and ERC through KiCad; KiCad's editors open from JJ CAD and are never re-implemented.

**Versions (scope decision S3, 2026-10-25):** the Versions panel over the PC's Git repository, a test that a saved version restores; no sync, no cloud.

**Pass criteria:** each handoff completes with one click and the returned file loads valid.
Hands-on script steps: written with the phase's plan (decision 181).

### Phase 13: Topology optimization
The substitute for Fusion's generative design: given a design space, loads, and constraints, remove low-stress material and return a mesh body.
**Pass criteria:** a standard bracket benchmark converges to the expected shape and passes a Phase 11 stress check.
**Later rows (added 2026-11-04):** manufacturing constraints (overhang, minimum member, symmetry) and an outcome list to compare runs.
Hands-on script steps: written with the phase's plan (decision 181).

### Phase 14: Add-on kit, installer, and updates
**Features:** public API documentation; plugin template; Add-on Manager for installing, updating, and removing third-party add-ons; Windows installer; auto-update; file migrations; running CadQuery and build123d scripts.
**Features (added 2026-11-04):** the Add-on Manager reads the manifest of Phase 2.5 (E12). Packaging: Velopack with PyInstaller --onedir or Nuitka, a dependency decision for Dwayne at this phase's planning (the research leans to PyInstaller), with a smoke test that the frozen executable's --step-worker path runs. A welcome card (recent files, units, machines, theme, no account), shop defaults and the two remaining guided lessons (decision 238; the buckle lesson's phase left to Phase 4's planning); the Preferences dialog (A1) with the S search extended over preferences and help topics and a "where it lives" column, listing the Beginner/Expert mode (decision 240); Pin to Toolbar and the panels' default icons (A2, with P26); a light theme with colour-blind-safe status colours. The update policy (auto-update's defaults) and the raw-scripting defaults (CadQuery and build123d in a sandboxed worker) are left to this phase's planning, not written now.
**Features (added 2026-11-08, decision 256):** two installers (JJ CAD; JJ Control for Windows) and a Linux build of JJ Control (deb or AppImage), a Pi image later.
**Features (added 2026-11-09, decision 262):** a third-party notices file in each installer, written from `docs/kb/licences.md`, every bundled distribution's licence text and notice, a test failing on a bundled distribution with no entry.
**Tests:** API compatibility across versions; version-1 files open in the current build.
**Pass criteria:** a sample third-party add-on installs, updates, and uninstalls cleanly; every older sample file opens.
Hands-on script steps: written with the phase's plan (decision 181).

### Packs (add-ons on the public API, any time after the phase they lean on; none ahead of Phase 5.5 and CAM, Phase 9 part 1, unless Dwayne asks)

| Pack | What | After |
|---|---|---|
| Shop library | materials, tools, machines, cut settings shared by Phases 5.5 and 9 | Phase 9 part 1 (Phase 5.5 and Phase 9 part 1 carry its first rows themselves: the material library, the shop library of materials, tools and machines) |
| Inspection and measure | deviation map against a scan or a reference, first-article report, clearance | Phase 8 |
| Visual scripting | a node editor over jjcad.api, each node a registered command | Phase 9 part 1 (it leans on Phase 4) |
| Simulation lite | linear static, modal and thermal through Gmsh and CalculiX in a worker | Phase 9 part 1 (it leans on Phase 5) |
| KiCad bridge | Phase 12's electronics as a pack, the front door in 12c | Phase 6 |
| Scan-to-part | adapters for PLY, OBJ, STL, 3MF and E57 with units and scale confidence; XYZ, PTS and ASC point lists with a units and axis-order prompt (decision 217 rule 2, P56); Open3D clean-up, Manifold repair, RANSAC primitive fitting; the measured error recorded in the manifest; the hide scan into the nesting container; Open3D and COLMAP as dependency decisions for Dwayne at the pack's planning | Phase 9 part 1 (it leans on Phase 5) |
| Render | Blender Cycles in the background over the bridge; an in-app preview render as an option. Superseded 2026-11-16 (decision 320): Blender is outside JJ CAD's scope; render and organic shapes are done in Blender outside JJ CAD on exported files; the in-app preview render stays as this row has it | Phase 12 |

---

## Out of scope

- Fusion's T-spline Form workspace (Blender covers organic shapes). Superseded 2026-11-16 (decision 320): Blender is outside JJ CAD's scope; render and organic shapes are done in Blender outside JJ CAD on exported files.
- Cloud collaboration (local Git versions instead)
- Running existing Fusion 360 or FreeCAD add-ins (different internal APIs)

**Not Fusion: Dwayne decides (R19, 2026-11-04).** SolidCraft has these; the SolidCraft comparison (fusion-vs-solidcraft-gaps.md, section 20) found no Fusion equivalent, and session AP1 checked each against Autodesk's own help on 2026-11-04 (the pages in docs/status/phase-2-closeout-decisions.md, S20): a tool Autodesk documents becomes a backlog row instead, as the sketch chamfer did (Fusion's "Add chamfers to sketch geometry", SKT-ADD-CHAMFERS; backlog row P44). The research assistant confirms each row before this list is final, and a row that turns out to be a Fusion behaviour becomes a backlog row instead (decision 192). Not planned unless Dwayne asks: Rounded Rectangle; Trim Along Path; Blend, Fair and Match surfaces (Match exists only in Fusion's Form environment, out of scope above); gear, rack, cam and screw joint relations (Fusion has Motion Link, placed in Phase 6 by R9); URDF export; perforate (sheet metal); frames and weldments; crash reports replayed as regression seeds.
