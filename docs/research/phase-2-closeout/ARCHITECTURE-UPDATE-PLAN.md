# The Phase 2 close-out plan: Phase 2.5, chunk 6b and the roadmap update

Written for Dwayne by close-out session BC1 (Fable 5.1, Block C, decision 98) on 2026-11-03, on branch `phase-2-closeout` from `main` at `1cbc166` (chunk 6 merged, run 540 green, 2109 passed). It is a plan, not code: nothing in the repository changes from it until Dwayne approves each change in section 6, and the next session applies the approved ones. Where this plan and the research reports differ, section 7 says so and why; where the reports and the repository differ, the repository wins and the row says so (`block-c-inputs.md`'s own rule).

## How to read it

- Section 1 is the gap table: one row for every recommendation in the research bundle and every known gap, what the repository has today for it, and where the plan puts it.
- Section 2 answers the blueprint's four deferred checks from the repository.
- Section 3 defines Phase 2.5, "Engine foundations", in ROADMAP form, split into sessions.
- Section 4 defines chunk 6b, the sketcher's polish, and where it sits.
- Section 5 is the laser and knife lane: the dates the session plan implies against the machines' arrival, and the recommendation.
- Section 6 holds the before-and-after text of every proposed change to ROADMAP.md, CLAUDE.md, the charter and the backlog, each approvable on its own. Changes only add; a line that no longer applies is marked "Superseded 2026-11-03: see ...", never deleted.
- Section 7 lists every place this plan departs from a report and every place the reports disagree, with the recommendation.
- Section 8 holds the open questions for Dwayne (eight at most), each with its options, the recommendation first.
- Section 9 is the session's evidence: what was read, by which check, and the S-entries settled on the way.

## The terms, each explained once

| Term | What it means here |
|---|---|
| Phase, chunk, item, session | ROADMAP.md's phases are the big steps (Phase 2 is the sketcher). A chunk is one branch's worth of a phase, planned with a SPEC and closed by its hands-on script. An item is one unit of work with its own tests, five at most per session. A session is one Claude Code run with a planned hand-off. |
| Command registry | One list, inside the program, of every operation it can do (draw a line, add a dimension, export DXF), each with a name, a version and a description of its inputs. Buttons, menus, the command line, the headless path and the AI path all call the same entry. |
| JSON schema | A machine-readable description of what a command takes and returns (its fields, their types, what is required), in the JSON Schema standard. It lets a program check a call before running it and lets an AI client read what a command wants. |
| Permission class | A label on each command saying how much harm a wrong call can do: read (looks only), edit (changes the document, undoable), destructive (deletes or overwrites), external (touches files or the network outside the document), machine (moves or fires a machine). |
| Idempotent | A command that gives the same result if run twice (setting a value to 10) rather than piling up (adding 10). An AI client may safely retry an idempotent command. |
| Transaction; preview and commit | A change run as a unit: either it all lands or none of it does. Preview shows the result without committing; commit lands it as one undo step. |
| Undo group | Several commands collapsed into one step for Undo, so one AI message or one dialog's OK undoes as one. |
| Transaction log | A written record of every committed command: when, which, with what inputs, what it changed. Readable by a person and by an AI client. |
| Entity ID; handle | A permanent name for one thing in a document (a sketch line, a constraint, a face) that stays the same when the document is saved, reopened or recomputed. A handle is such an ID handed to a caller to refer to the thing later. |
| Headless | Running the program's core without its window: no Qt, no screen. Tests and the AI path run headless; the window calls the same core. |
| Headless parity | Every command the window can run, the headless path can run too, with the same result. |
| Error object | A refusal returned as data: a short code, a plain-language sentence, and the commands that would fix it, rather than a bare message string. |
| State dump | The file chunk 6's item T1 built: the document's state (every entity, constraint, dimension, the DOF count), written by the tests and the hands-on scripts to judge what the program did. In this plan "T1" to "T60" are the gap table's groups, not chunk 6's items. |
| Scope decisions S1 to S3 | The three placements Dwayne made on 2026-10-25 in `scope-blender-electronics-cloud.md`: S1 Blender as a companion over a live bridge, S2 KiCad as the engine behind a JJ CAD front door, S3 no cloud, versions on the PC through Git. Written "scope decision S1" here; this session's own S-entries (S1 to S11, section 9) are a different list. |
| The ids this plan uses | E1 to E16 are Phase 2.5's items (section 3); N1 to N30 chunk 6b's (section 4); R, C, H and K the proposed changes to ROADMAP.md, CLAUDE.md, the charter and the backlog (section 6); D the departures (section 7); Q the open questions (section 8). SolidCraft's borrow rows are written "SolidCraft B1" to "SolidCraft B12"; chunk 6's harness items "chunk 6 item B7", "chunk 6 item T1"; the decision queue's rows "queue question Q13". |
| Wheel; cp312; ABI | A wheel is a ready-built Python package for one Python version and one operating system; "cp312 win_amd64" names the wheel for CPython 3.12 on 64-bit Windows. The ABI is the binary interface a compiled wheel is built against; a "stable ABI" wheel runs on several Python versions. |
| JSON-lines; S-expression | JSON-lines is a text file with one JSON record per line (the transaction log). An S-expression is the bracketed text format KiCad's board files use. |
| Hausdorff distance; RANSAC | The Hausdorff distance is the largest gap between two shapes (how far a built part strays from its reference). RANSAC fits a simple shape (a plane, a cylinder) to scanned points while ignoring the stray ones. |
| Open3D; Manifold; OpenSubdiv | Libraries: Open3D cleans and reconstructs point clouds; Manifold does mesh booleans and repair; OpenSubdiv is Pixar's subdivision-surface library (Fusion's Form workspace does subdivision modelling). |
| Query API | Commands that only read: a summary of the document, a measurement, a snapshot of the state. The state dump is the first of them. |
| MCP (Model Context Protocol) | The open standard by which an AI model's program (Claude Desktop, Claude Code, others) talks to a tool server: it lists the server's tools, calls one, gets a result. An MCP server for JJ CAD exposes its command registry to any such client. |
| stdio and HTTP transports | The two ways an MCP client reaches a server: stdio, where the client starts the server as a child program and talks over its input and output (simplest, one PC); streamable HTTP, where the server listens on a network address and the client connects (needed when the server is a running program the client did not start, such as the open JJ CAD window). |
| Tool annotations | Flags on each MCP tool (read-only, destructive, idempotent) that let the client auto-approve safe tools and ask the user before risky ones. |
| Add-on; manifest; API version | An add-on is a plugin from any supplier. Its manifest is a small file naming it, its version, which versions of JJ CAD's public API it works with, what it is (pack, post, machine, scanner, theme) and which permissions it needs. The API version follows semantic versioning: a major change may break add-ons, a minor one adds only. |
| Worker process | A second copy of the program, without a window, that does one heavy job (a STEP import, a slice, a toolpath) while the window stays responsive, reporting progress and stopping when told. |
| Native code; nanobind; PyO3; scikit-build-core; CMake | Native code is C++ or Rust compiled to machine code for speed. nanobind connects C++ to Python; PyO3 connects Rust to Python. scikit-build-core and CMake are the build tools that compile such code into a Python package. JJ CAD stays Python and uses native code only through libraries (OCCT, Clipper2) and, for nesting, a Rust library through PyO3. |
| Licences: MIT, Apache, PSF, MPL, LGPL, GPL, AGPL, SSPL | What a library's author allows. MIT, Apache-2.0 and PSF (Python's own): use freely. MPL-2.0: use freely, changes to its own files shared back. LGPL: use freely as a separate, replaceable library. GPL: a program that includes it must itself be GPL (fine for personal use, a constraint for add-ons from others). AGPL: GPL plus the network. SSPL: a stricter licence some registries flag; not open source by the usual definition. |
| Import-linter; the layers contract | A check that the code's layers import only downward (the core never imports the window), run on every edit and in the gate (chunk 6 item B9). |
| The gate | `tools/gate.py`: the local test levels (quick, full, screen) whose pass record the push hook demands before any push (chunk 6 items B1, B2). |
| Golden image; hands-on view | A saved picture of what the screen must show; a test or a hands-on script compares its screenshot with it. A hands-on view is a golden of one step of a chunk's hands-on script. |
| Hands-on script; p2cN | `tools/handson/p2cN.py`: chunk N's checklist run by real mouse and keyboard input under the input guard, every view read (decisions 181, 186). |
| Confirm row; departure | A Confirm row is a Fusion behaviour no Autodesk source settles, built to the reading that needs the least mechanism and listed for later confirmation. A departure is a labelled place where JJ CAD knowingly differs from Fusion. |
| Backlog row (P, F, A) | A row of `docs/research/fusion-parity-backlog.md`: a Fusion behaviour not built yet (P for Phase 2 sketch rows, F for Phase 4 rows, A for Phase 14 rows). |
| S-entry; M-entry; decision; queue | An S-entry is a point a session settled itself (decision 101). An M-entry is a method change (decision 137). A decision is Dwayne's, numbered. The queue holds product-facing questions for Dwayne. |
| DOF; redundant; conflicting | Degrees of freedom: how many ways a sketch can still move. A redundant constraint adds nothing new (the sketch already obeys it); a conflicting one cannot be met with the others. |
| Orientation-preserving seed (flip) | Starting a solve from the shape the sketch had, so that changing a dimension never mirrors a triangle or arc to its other solution. |
| Oracle test | A test whose expected answer comes from a formula or a reference program, never from the program's own earlier output. |
| Action matrix | A nightly run of every operation on every face and edge of a set of designs, with the pass rate recorded and never allowed to fall. |
| Evaluation cache | Remembering a feature's result keyed by its inputs, so a timeline rollback or a preview reuses it. |
| NFP; genetic algorithm; strip and bin packing | NFP (no-fit polygon) is the shape of every position where one piece would collide with another; nesting slides pieces along it. A genetic algorithm tries many orders and keeps the best. Strip packing fills a strip of fixed width and minimum length; bin packing fits pieces into a given container (a hide with holes). |
| Kerf; lead-in; tab; cut order | Kerf is the width the beam or blade removes; the cut is offset by half of it. A lead-in is the short approach before the cut starts on the part. A tab is a bridge left uncut so a piece does not fall. Cut order is the sequence of cuts (inner holes before the outline). |
| Tangential knife; overcut; corner lift | A knife blade turned to follow the path's direction. Overcut runs the blade a little past a corner so the cut finishes; corner lift raises the blade and turns it at a sharp corner. |
| HPGL; DMPL; Ruida; GRBL and grblHAL; G-code | Plotter and cutter languages (HPGL, DMPL) that Summa-class knife cutters accept; Ruida is the controller family in most CO2 lasers, with its own file format; GRBL and grblHAL are open controller firmwares driven by G-code, the common machine language. |
| Post-processor; machine definition | A post turns a toolpath into a machine's own G-code dialect. A machine definition is a file describing the machine (axes, limits, speeds, dialect) that the post, the simulation and the limits check all read. |
| Backplot; tri-dexel | Backplot draws a toolpath (or a G-code file) on screen, step by step. Tri-dexel is a way to simulate material removal with three sets of parallel pins. |
| Ganged axes | Two motors driving one axis (a wide gantry), squared automatically at homing. |
| OCCT; OCP; PlaneGCS; Clipper2 | The geometry kernel (OCCT, Open CASCADE) and its Python bindings (OCP); the sketch solver (PlaneGCS, FreeCAD's); the 2D offset and boolean library (Clipper2). |
| Fast-forward merge; run | Moving `main` to the chunk branch's last commit with no merge commit (decision 182). A run is GitHub Actions' test run of one pushed commit, read by number and id. |

## 1. The gap table

Every recommendation of the research bundle and every known gap of `block-c-inputs.md` section 2 has a row: 473 rows in 60 groups. A group is one thing the repository was checked for; its heading paragraph gives the check's question, what the repository has today with the file lines and tests that prove it (each citation re-opened by a second, skeptical reader; its corrections are folded in), the verdict, the proposed change and the phase. The rows under it carry the recommendation (its id in the bundle, so the planner chat can trace it), its source, and the same verdict, change and phase unless the row says otherwise. Verdicts: **Covered** (the repository does it and a test or a committed rule proves it), **Differs** (the repository does something related, a part of it, or does it another way), **Missing** (nothing in the repository does it). Where the bundle and the repository differ, the repository wins and the row says so. The known gaps keep their ids KG1 to KG23; a KG id that appears under more than one source is the same gap seen from each report.

Row verdicts: 24 Covered, 241 Differs, 208 Missing. The rows themselves, one per recommendation with its source, verdict, change and phase, are in the companion file `ARCHITECTURE-UPDATE-PLAN-rows.md` beside this plan (S9: 473 rows would make this file unreadable); every row's group is below.

### 1.0 The verdicts at a glance

| Group | Topic | Verdict | Phase |
|---|---|---|---|
| T1 | Command registry: schema, version, flags, JSON export | Differs | Phase 2.5 |
| T2 | Permission classes and the machine-control firewall | Missing | Phase 2.5 |
| T3 | Transactions: preview/commit, undo groups, structured log | Differs | Phase 2.5 |
| T4 | History store: versions, timeline rollback, unlimited undo | Differs | Phase 2.5 (log); Phase 4 (timeline); Phase 12 (versions) |
| T5 | Crash recovery, autosave, confirms before overwrite | Missing | Phase 2.5 |
| T6 | Stable entity IDs, naming ladder, handles | Differs | Phase 2.5; Phase 4 (B5's ladder) |
| T7 | Query API: state dump, selectors, snapshots, measure | Differs | Phase 2.5; Phase 4 (selectors) |
| T8 | Error objects: code, message, suggested fix | Missing | Phase 2.5 |
| T9 | Headless parity of every command | Differs | Phase 2.5 |
| T10 | Workers, job queue, progress, cancel, thread marshalling | Differs | Phase 2.5 |
| T11 | Native build tooling: nanobind, scikit-build, CMake, Numba | Missing | Phase 9 or on a benchmark (Q3) |
| T12 | Engine and service interfaces registered by name | Differs | Phase 2.5 (slot); later phases (kinds) |
| T13 | Python 3.12 pin, wheel audit, free-threading | Differs | Phase 2.5 close-out |
| T14 | Charter stack table versus the libraries recommended | Covered | Phase 5 and Phase 9 planning |
| T15 | Solver stack: planegcs licence, libslvs never in-process | Differs | Phase 6 planning |
| T16 | Licensing rule: core licences, GPL/AGPL as processes | Differs | Phase 2.5 close-out (E16); the rule text applied by the nex… |
| T17 | External facts with no repository counterpart | Missing | Later packs' planning |
| T18 | Kernel interface and the OCCT 8 move | Differs | Phase 4 start (Q6) |
| T19 | Keep OCCT: truck and solidcore rejected, CLAUDE.md line | Differs | Applied by the next session |
| T20 | Phase 4 solid feature list gaps | Missing | Phase 4 |
| T21 | Phase 4 hard items: fillet ladder, oracle corpus, cache | Differs | Phase 4 |
| T22 | Construction geometry, Inspect and measure tools | Missing | Phase 4; Phase 6; Phase 10 |
| T23 | Configurations, standard-parts library, named views | Missing | Phase 4; Phase 6 |
| T24 | Assemblies Phase 6: joints, limits, motion, components | Missing | Phase 6 |
| T25 | Sheet metal and leather folding Phase 7 | Differs | Phase 3 (allowances); Phase 7 |
| T26 | 'Not Fusion: Dwayne decides' list for SolidCraft extras | Missing | Dwayne decides (R19) |
| T27 | Drawings Phase 8: GD&T frames, automation | Missing | Phase 8 |
| T28 | Surfaces Phase 10: analyses, surface fillet, checklist | Missing | Phase 10 |
| T29 | Blender bridge (Phase 12) and Form via SubD | Differs | Phase 12; Phase 10 (option) |
| T30 | KiCad electronics: Stage 1 and the 12a/b/c split | Differs | Phase 12a |
| T31 | KiCad electronics: Stages 2 and 3 (12b, 12c) | Missing | Phase 12b and 12c |
| T32 | Cloud out of scope; Git versions; offline first | Differs | Phase 12; Phase 14 |
| T33 | Nesting Phase 3: engine, hide zones, yield, quick nest | Differs | Phase 3 |
| T34 | Laser, knife, plotter: kerf, cut planner, previews | Missing | Phase 3 (thin lane); Phase 5.5 (full lane) |
| T35 | Machine connect, streaming, gantry, Phase 3.5 placement | Missing | Phase 5.5 |
| T36 | ROADMAP phase order and the missing Phase 2.5 | Differs | Applied by the next session |
| T37 | CAM: toolpath format, backplot, editing, arc fitting | Missing | Phase 5.5 (format); Phase 9 |
| T38 | CAM: machine definitions, posts, shop library, checks | Missing | Phase 5.5; Phase 9 |
| T39 | CAM: simulation, strategies, rest machining, multi-axis | Missing | Phase 9; Phase 9b |
| T40 | 3D printing Phase 5: slicer, 3MF, resin, preview | Differs | Phase 5 |
| T41 | Scan-to-part pipeline, scanner adapters, import formats | Missing | Scan pack (after Phase 5); Phase 4 (imports) |
| T42 | Add-on manifest, plugin loading, built-in import refactor | Differs | Phase 2.5; Phase 14 (manager) |
| T43 | MCP server: transport, auth, tools, scripting sandbox | Missing | Phase 2.5 (stdio, headless); Phase 3 (live app) |
| T44 | In-app assistant: panel, modes, preview-accept, context | Missing | Phase 3 to 4 |
| T45 | Vendor adapters, keys, cost caps, model-parity suite | Missing | Phase 3 planning |
| T46 | Sketch: AutoConstrain hook and fully-defined indicator | Differs | Later (add-on); Phase 2.5 (seam) |
| T47 | Sketch command parity: missing commands, stale cells | Differs | Phase 3 (P41); Phase 4 (F1 to F6); later |
| T48 | Solver behaviour: redundancy, flip, drag budget, pattern cap | Differs | Phase 2.5 |
| T49 | Chunk 6b open points: SVG hardening, S150-S166, Insert DXF | Differs | Phase 2.5 (E15); chunk 6b (N1, N8, N9, N30) |
| T50 | Method items and Phase 2 close tasks for chunk 6b | Differs | Chunk 6b-1; applied by the next session |
| T51 | Gate, hooks, nightly and import-linter already held | Differs | Phase 4 (B7) |
| T52 | Block C bundle placement, backlog rows, parity re-score | Differs | This plan; each phase's planning |
| T53 | SolidCraft as a source: ranking, re-survey, NOTICE, sha | Differs | Applied by the next session; each phase's planning |
| T54 | UX shell: search front door, fixed marking menu, tabs | Differs | Chunk 6b-2 (P26); Phase 14 |
| T55 | UX onboarding: welcome, lessons, shop defaults | Missing | Phase 14; chunk 6b-2 (P33) |
| T56 | UX controls: dialogs, disclosure, selection filter, theme | Differs | Phase 4; Phase 14 |
| T57 | Viewport performance: benchmark, frame rate, GPU limits | Differs | Phase 5.5 |
| T58 | Installer and packaging: Velopack, PyInstaller, frozen app | Missing | Phase 14 |
| T59 | Units policy: mm storage, API units, import and export | Differs | Chunk 6b (N8) |
| T60 | Simulation and generative design: Phases 11 and 13 | Missing | Phase 11; Phase 13 |

### T1. Command registry: schema, version, flags, JSON export

**Checked:** Does jjcad/core/registry.py CommandSpec (lines 24-54: id, label, callback, category, owner, icon, tooltip, shortcut, checked, enabled, hidden, repeatable, dynamic_label, within_command) carry a params or result JSON schema, a per-command version, a permission class, or read-only/destructive/idempotent flags, and does anything export the registry as JSON (Registry.commands at line 426; tools/kb_gen.py's generated command tables are the nearest)? Is Session.run/invoke (jjcad/core/session.py 80-101) over Registry.run_command (registry.py 435, free *args/**kwargs) the single path every toolbar bu…

**Repo today (Differs):** CommandSpec (registry.py:23-53) has 14 fields; none is a params/result schema, a version, a permission class or a read-only/destructive/idempotent flag; run_command (435-436) passes free args. Every control reaches Session.invoke through run_safely (12 call sites), but Session.run (session.py:80-82) is a second path six callers use, skipping the enabled check. 120 commands, all namespace.name (document 1, edit 4, file 4, help 2, parameters 1, select 1, sketch 83, solid 2, view 22); no history.* or jobs.*. Export: kb_gen Markdown only. **The second reader's corrections:** KB rule-2 row is docs/kb/01-architecture.md:434, not 431 (431 is the table header). Everything else held: 120 ids, prefix counts exact, six Session.run callers, no other callback route for commands (opener.callback at file_commands.py:94 and app.py:52 and the close checks at main_window.py:1230 are not commands). No JSON export anywhere in jjcad or tools.

**Evidence (re-opened):**
- jjcad/core/registry.py:23-53: CommandSpec's 14 fields (id, label, callback, category, owner, icon, tooltip, shortcut, checked, enabled, hidden, repeatable, dynamic_label, within_command); no schema, version, permission or read-only/destructive/idempotent fiel…
- jjcad/core/registry.py:412-436: register_command, command, has_command, commands (sorted by id or registration order), run_command(command_id, *args, **kwargs) -> callback(*args, **kwargs); no to_json or export
- jjcad/api/__init__.py:348-362: PluginContext.register_command takes the same 14 fields only; line 260 API_VERSION = "1.11.0"; 263-266 state_dump exports session state, not the registry
- jjcad/core/session.py:80-82: run -> registry.run_command(command_id, self, *args) with no availability check; 84-101: invoke checks availability, raises CommandDisabled, records repeatable, calls command_starting, opens the dialog or calls callback(self)
- jjcad/api/ui.py:42-56: run_safely -> session.invoke, CommandDisabled to the status bar, other failures to a 'Command failed' box; CommandButton wires clicks at 95 and dropdown entries at 110 through run_safely

**Proposed change:** Phase 2.5 item E1: CommandSpec gains a params schema, a version, a permission class and the read-only, destructive and idempotent flags; Registry.to_json() exports the whole registry; Session.run's six callers go through invoke's availability check; every toolbar, menu, marking-menu, S-search and command-line call is a registered command (test).

**Phase:** Phase 2.5

Rows (15, in the companion file): blueprint-1-3, blueprint-1-6, blueprint-1-16, blueprint-1-22, blueprint-1-28, blueprint-1-31, blueprint-2-1, KG1, blueprint-2-9, blueprint-2-10, blueprint-2-22, blueprint-2-33, solidcraft-26, KG1, KG1.

### T2. Permission classes and the machine-control firewall

**Checked:** Does any permission field or class (read, edit, destructive, external, machine) exist on CommandSpec or anywhere in jjcad (a grep for 'permission' over jjcad hits only the PermissionError catch at jjcad/plugins/shell/file_commands.py:194)? Does any command ask an in-app confirm before a destructive act (confirm_close, file_commands.py 39-67, is the one confirm listed in docs/kb/02-ui-map.md section 10)? Is there any machine, send or stream command, or any per-client identity or profile? Expected: Missing except the unsaved-changes confirm.

**Repo today (Missing):** No permission field or class anywhere in jjcad: grep 'permission' hits only the PermissionError catch (file_commands.py:194) and the Tabler licence. The one confirm before a destructive act is confirm_close (file_commands.py:42-67), asked before New, Open and the window close through CloseCheckSpec; no overwrite or delete confirm of JJ CAD's own. No machine, send or stream command among the 120 ids; no identity or per-client profile. block-c-inputs.md items 4 and 13 state the requirement only. **The second reader's corrections:** One miss: the unsaved-changes box is not the only in-app confirm. The over-constrained dimension question (jjcad/plugins/sketch/controller.py:459-480, QMessageBox 'Create driven' / 'Cancel', object name over_constrained) is a second confirm, listed in docs/kb/02-ui-map.md section 10. It guards a creation, not a destructive act, so the verdict stands.

**Evidence (re-opened):**
- jjcad/core/registry.py:23-53: CommandSpec has no permission or class field
- grep -i permission over jjcad/**/*.py: the single hit is jjcad/plugins/shell/file_commands.py:194 (isinstance(exc, PermissionError) -> 'The file is read-only, or another program has it open.')
- jjcad/plugins/shell/file_commands.py:42-67: confirm_close asks 'Save changes to name.jjcad?' with Save / Don't Save / Cancel (object names unsaved_changes_*); callers new_document at 71 and open_document at 84; registered as a close check at jjcad/plugins/she…
- jjcad/ui/main_window.py:1226-1233: may_close iterates registry.close_checks() (CloseCheckSpec), not a command permission
- grep -i overwrite over jjcad: no hits; grep DontConfirmOverwrite/getSaveFileName: file_commands.py:236, export_tools.py:200 and 314 use the native QFileDialog with its default overwrite prompt

**Proposed change:** Phase 2.5 item E4: a permission class on every command (read, edit, destructive, external, machine), a test that every registered command carries one, an in-app confirm for destructive and machine classes, machine refused on the headless and MCP paths with its error code.

**Phase:** Phase 2.5

Rows (8, in the companion file): blueprint-1-10, blueprint-1-19, blueprint-2-11, blueprint-2-27, blueprint-2-32, KG4, KG4, KG4.

### T3. Transactions: preview/commit, undo groups, structured log

**Checked:** Does jjcad/core/commands.py (Command.do/undo 20-27; UndoStack limit 200 at 30-34, push 36-40, last and withdraw 45-62; AddFeatures at 126 as one step) offer a preview or dry-run mode, a grouped or macro command, or a per-command record (a grep for preview, transaction, group, macro, batch, journal in that file returns nothing)? Is jjcad/core/logging_setup.py's rotating text log (1-10) the only log? Where do today's previews live (UI side: the sketch editor's DragSession, editor.py 125; the modify operations' previews, editor.py 489-878 per docs/kb/01-architecture.md 4.1)? Confirm the command-…

**Repo today (Differs):** Command.do/undo, UndoStack (limit 200, push, last, withdraw) and the per-feature commands (commands.py:20-62, 105-514); AddFeatures (126-150) and EditSketch (editor.py:62) are the only multi-change single steps. No preview, dry-run, group, macro or per-command record in commands.py. Previews live in the sketch editor: DragSession (drag.py:39, held at editor.py:125) and offset/mirror/pattern/scale/move_preview (editor.py:655-855). The only log is logging_setup's rotating text log plus crash files. Undo and explicit migrations (SCHEMA_VERSION 8) are tested; no snapshots. **The second reader's corrections:** tests/unit/test_migrations.py holds 17 tests, not 18 (grep -c '^def test_'); write_crash_report is at logging_setup.py:90-101 and install_crash_handler at 103, as the checker said; migrate() is at fileformat.py:191-206. Also unmentioned: the editor's refusal paths restore a params snapshot themselves (editor.py:935-1023), an editor-side rollback, not a command-level dry run. Verdict stands.

**Evidence (re-opened):**
- jjcad/core/commands.py:1-6: docstring (command pattern, rule 8); 20-26: Command.do/undo; 30-34: UndoStack limit 200; 36-40: push runs do, appends, trims to limit, clears redo; 50-62: last and withdraw; 105-123: AddFeature with rollback on regen failure; 126-1…
- grep -i preview/transaction/group/macro/batch/journal/dry over jjcad/core/commands.py: no hits
- jjcad/core/session.py:103-135: push, withdraw, do_undo, do_redo mark dirty and notify 'history'; no grouping
- jjcad/core/logging_setup.py:1-8: docstring (rotating log, crash-<timestamp>.txt, nothing uploaded); 62-76: setup_logging with RotatingFileHandler (maxBytes 2_000_000, backupCount 5 at 68); 90-101: write_crash_report; grep FileHandler/logging.handlers over jjc…
- jjcad/core/sketch/editor.py:62: class EditSketch; 125: self.drag: DragSession / None; 170: notify events include 'preview'; 203-214: commit docstring (the safety net); 224-236: re-solve of the read-back params, EditSketch pushed, refused on failure; 655 offse…

**Proposed change:** Phase 2.5 item E3: a preview-or-commit protocol on Command, a transaction object grouping several commands as one undo step (all or nothing through a checkpoint, generalising AddFeatures), a JSON-lines transaction log beside jjcad.log with history.list and history.diff commands.

**Phase:** Phase 2.5

Rows (11, in the companion file): blueprint-1-8, blueprint-1-18, blueprint-1-52, KG3, blueprint-2-2, blueprint-2-3, blueprint-2-34, blueprint-2-35, solidcraft-41, KG3, KG3.

### T4. History store: versions, timeline rollback, unlimited undo

**Checked:** Does the .jjcad file (jjcad/core/fileformat.py 1-18: manifest.json, history.json, bodies/*.brep, thumbnail.png) or any module store snapshots, named versions or branches? Is undo capped at 200 (commands.py 31)? What does jjcad/plugins/shell/timeline.py do today (lines 1-5: one marker per feature; rollback, reorder and suppress arrive in Phase 4, buttons disabled) and does SetSuppressed (commands.py 500) exist headless; is there any history panel or one-click restore widget? Do ROADMAP.md line 117 (Timeline: rollback, reorder, suppress, edit feature) and line 212 (Version history / Git / Hidde…

**Repo today (Differs):** The .jjcad ZIP (manifest.json, history.json, bodies/*.brep, thumbnail.png) stores no snapshots, named versions or branches. Undo is capped at 200 (commands.py:31, 39). timeline.py draws one marker per feature; its transport buttons are disabled '(Phase 4)' (38-39); Edit Sketch on right- or double-click. SetSuppressed exists headless (commands.py:500-514), API-exported and tested, with no UI caller. No history panel or one-click restore. ROADMAP 118 (Phase 4) and 212 (Git Versions panel, Phase 12) name no named versions, compare or folders. Browser, marking menu and S search exist. **The second reader's corrections:** Line slips only: STATE_SCHEMA is jjcad/core/state.py:50 (not 46) and the 200-command cap note is at line 37; the ROADMAP Timeline bullet is line 118 (the checker had it right; the topic text's 117 is Parameters table). Both jjcad/core/command_search.py (rank at 34) and jjcad/ui/command_search.py exist. No rollback or restore code beyond camera and layout restores (grep).

**Evidence (re-opened):**
- jjcad/core/fileformat.py:3-8: the four ZIP entries; 10-12: history is the source of truth; 258-265: .tmp then os.replace; grep snapshot/version history/named version/branch over jjcad: no document snapshot or version store
- jjcad/core/commands.py:31: limit: int = 200; 39: del self._undo[: -self.limit]; 500-514: SetSuppressed exists headless
- jjcad/core/state.py:37: docstring notes a push onto a full 200-command stack drops the oldest label; 50: STATE_SCHEMA = 'jjcad.state/1'
- jjcad/plugins/shell/timeline.py:1-4: docstring (rollback, reorder, suppress arrive in Phase 4; buttons disabled); 28-34: transport buttons first, previous, play, next, last; 38-39: tooltip '(Phase 4)' and setEnabled(False); 73-74: marker tooltip with ' - supp…
- grep SetSuppressed over jjcad and tests: jjcad/api/__init__.py:217 and 299 (export), jjcad/core/commands.py:500, tests/unit/test_undo.py:3 and 69; no UI caller

**Proposed change:** No in-document branching or microversion store (departure D3: Git versions, scope decision S3 of scope-blender-electronics-cloud.md, and the transaction log of E3 cover it). The 200-step undo cap becomes a preference with Phase 4's timeline item; the Versions panel stays Phase 12 (R15).

**Phase:** Phase 2.5 (log); Phase 4 (timeline); Phase 12 (versions)

Rows (6, in the companion file): blueprint-1-9, blueprint-1-23, blueprint-1-54, blueprint-1-72, solidcraft-3, solidcraft-65.

### T5. Crash recovery, autosave, confirms before overwrite

**Checked:** Does jjcad autosave or restore a document on reopen (grep autosave over jjcad is empty; jjcad/core/logging_setup.py writes crash-<timestamp>.txt only, write_crash_report at 89-95)? Which file operations confirm first (confirm_close, file_commands.py 39-67; the save-failure text 190-196)? Is there any backup copy or auto-version before an edit? ROADMAP.md line 24 has 'Logging and crash reports' only. Expected: Missing beyond crash reports and the unsaved-changes dialog.

**Repo today (Missing):** No autosave, backup copy or restore on reopen: grep autosave/auto_save/backup over jjcad hits only RotatingFileHandler's backupCount (logging_setup.py:68). logging_setup writes logs/jjcad.log (62-78) and crashes/crash-<timestamp>.txt (write_crash_report, 90-101) with versions and the open document's path; nothing reads it back. confirm_close (file_commands.py:42-67) is the only confirm; save_failure_text (190-201) explains a failed save. Save is atomic (.tmp then os.replace, fileformat.py:258-265) but keeps no previous version. ROADMAP.md:24 lists logging and crash reports only. **The second reader's corrections:** The 'palette docstring' grep hit is jjcad/plugins/sketch/__init__.py:170 ('a backup to its title bar'), not palette.py; the other matches are ezdxf's recover mode in jjcad/core/sketch/dxf.py:27-342, unrelated to document recovery. Overwrite is left to QFileDialog.getSaveFileName (file_commands.py:236; export_tools.py:200, 314) with no DontConfirmOverwrite option. Verdict stands.

**Evidence (re-opened):**
- jjcad/core/logging_setup.py:1-8: docstring; 32-59: app_data_dir, logs_dir, crashes_dir, user_plugins_dir; 62-76: setup_logging with RotatingFileHandler (backupCount=5 at 68); 90-101: write_crash_report writes crash-<stamp>.txt with versions, document path and…
- grep -i autosave/auto-save/auto_save/backup/.bak/recover over jjcad/**/*.py: logging_setup.py:68 backupCount, plugins/sketch/__init__.py:170 'a backup to its title bar', core/sketch/dxf.py recover-mode lines; nothing document-related
- jjcad/plugins/shell/file_commands.py:42-67: confirm_close; 71 and 84: its callers; 190-201: save_failure_text; 216: 'Save failed' warning; 236: QFileDialog.getSaveFileName 'Save project as'; grep overwrite over jjcad: no hits
- jjcad/core/fileformat.py:258-265: tmp = path + '.tmp', os.replace; no .bak or previous version kept
- tests/unit/test_fileformat.py: test_save_is_atomic (90) asserts no *.tmp left; no autosave or recovery test among its 7 tests

**Proposed change:** Phase 2.5 item E13: autosave to the app data folder on a timer with a restore prompt at launch, a .bak of the previous file on save, the crash report naming the autosave file; headless tests.

**Phase:** Phase 2.5

Rows (2, in the companion file): blueprint-2-28, gaps-32.

### T6. Stable entity IDs, naming ladder, handles

**Checked:** Confirm sketch ids: Sketch.new_id (jjcad/core/sketch/model.py 527-531) draws per-kind counters that never reuse a number, note_id (533-538) keeps them ahead of the document's d-numbers, next_ids is serialized (796) and restored (811); do constraints and dimensions take the same path? Confirm element names: jjcad/core/naming.py 1-24 (F:/E:/V: scheme), carry_names (138), NameMap (65), with tests/regen/test_box_fillet_naming.py (face_ids_survive_box_resize, fillet_radius_change_keeps_ids, downstream_fillet_references_survive_upstream_edit), tests/regen/test_sketch_naming.py and tests/unit/test_n…

**Repo today (Differs):** Sketch.new_id (model.py:527-531) draws per-prefix counters never reused; note_id (533-538) keeps them ahead of document d-numbers; constraints (644) and dimensions (655-659) take the same path; next_ids saved (796) and restored (811). Elements: F:/E:/V: scheme, NameMap, carry_names (naming.py:1-24, 65, 138). Save-reload-recompute tests assert the same ids (test_fileformat.py:46, test_feature.py:87, test_parameters.py:225). Feature has only name, Document no id, Body.id 'BodyN'. A missing name is a bare KeyError 'No element named' (naming.py:88-92); no alias or nearest ladder, exact flag or user warning. state_dump keys by id but returns plain dicts. **The second reader's corrections:** None of substance (name_new_body's def is naming.py:112, as the checker said). Added for the planner: a broken sketch reference is caught by Sketch._check_refs (model.py:729-737) and a broken element name is a bare KeyError from NameMap.shape_of (naming.py:88-92), wrapped as RegenError at document.py:277-280 ('<feature> (<type>): <cause>'); no alias, nearest or 'no longer exists' step anywhere.

**Evidence (re-opened):**
- jjcad/core/sketch/model.py:12: docstring 'next_ids ... per-kind counters that never reuse a number'; 527-531: new_id increments next_ids[prefix]; 533-538: note_id keeps the counter ahead of an ID allocated elsewhere; 548-593: every entity adder calls new_id;…
- jjcad/core/naming.py:1-24: docstring (F:<feature>:<tag>, E:<stem>/<stem>, V:<stem>/<stem>/<stem>; carry_names rules, ordinal fallback logged); 65-105: NameMap (assign, id_of, shape_of raising KeyError 'No element named', __contains__, ids); 113-120: name_new_…
- grep -i 'no longer exists/nearest/does not exist/alias' over jjcad/core/naming.py, jjcad/core/document.py, jjcad/kernel/*.py: only kernel/step.py:79 (a file path) and kernel/text.py:95 (OCCT font aliases); no lookup ladder
- jjcad/core/document.py:29-33: RegenError '{feature.name} ({type_name}): {cause}'; 37-41: Body(id, shape, names, created_by); 66-70: new_body names 'Body{n}'; 79-83: body() KeyError 'No body ... exists at this point in the history'; 86-126: Feature has name, p…
- grep -i uuid/handle over jjcad/core and jjcad/api: no uuid or typed handle (hits are a file handle in preferences.py and spline curvature handles)

**Proposed change:** Phase 2.5 item E2: the sketch ids' persistence held by one named test per claim (save, reload, recompute); a typed handle in state_dump and the API; the first two rungs of SolidCraft B5's ladder (exact, then 'no longer exists' surfaced as an error object); the alias and nearest-piece rungs with Phase 4's B-rep naming (R6).

**Phase:** Phase 2.5; Phase 4 (B5's ladder)

Rows (9, in the companion file): blueprint-1-7, blueprint-1-17, blueprint-1-61, KG2, blueprint-2-61, solidcraft-30, scope-18, KG2, KG2.

### T7. Query API: state dump, selectors, snapshots, measure

**Checked:** What can a non-UI caller read today: jjcad/core/state.py state_dump (schema jjcad.state/1: document features and parameters, undo labels, selection, the open sketch's entities, constraints, dimensions and solve report; lines 1-20, 132-146), jjcad.api.state_dump (api/__init__.py 263-266), the JJCAD_STATE_DUMP file written by jjcad/ui/state_writer.py, and jjcad/core/thumbnail.py (a placeholder when headless, 1-7)? Is there any mass, volume, bounding-box or measure query, a history diff, or a face or edge selector by role or originating feature (naming.py names F:Box1:top; sketch point reference…

**Repo today (Differs):** state_dump (schema jjcad.state/1: document features and parameters, undo labels, 3D selection by stable name, the open sketch's entities, constraints, dimensions, solve report, selection, message, profile count) in core, re-exported as jjcad.api.state_dump (API 1.11), kept in the JJCAD_STATE_DUMP file every 100 ms by a test-only writer. Volume, area and centre of mass exist only as kernel helpers used by tests, not in the API. No history diff, snapshot API, or face/edge selector by role or feature; Measure is Phase 4. **The second reader's corrections:** One citation misattributed: naming.py:230-236 computes an edge centre with BRepGProp.LinearProperties directly; topo.volume/area/centre_of_mass have no caller in jjcad at all (tests only). Missed: jjcad.api.sketch re-exports core.sketch.dimensions.measure (a dimension's value off the geometry), the only 'measure' in the API; jjcad/ui/handson_probe.py:109 also has a snapshot() (test-only widget rectangles). test_state_dump.py holds 11 tests, not the topic's 12.

**Evidence (re-opened):**
- jjcad/core/state.py:12-32: the jjcad.state/1 schema table (document, mode, selection, undo, sketch); no measure, diff or selector key
- jjcad/core/state.py:118-129: revision(session) value-only key; 132-144: state_dump assembles schema, app, document, mode, selection, undo, sketch; 147-150: dumps sorts keys, compact
- jjcad/api/__init__.py:260-267: API_VERSION 1.11.0; state_dump(session) wraps the core call with the API version; 270-274: __all__ exports state_dump and STATE_SCHEMA; grep 'topo' in jjcad/api empty
- jjcad/ui/state_writer.py:1-12, 28-29, 47-70: test-only writer on JJCAD_STATE_DUMP, 100 ms revision check, skipped during a drag, tmp then os.replace
- jjcad/core/thumbnail.py:1-6, 23-33: a flat placeholder PNG whenever no viewer renders

**Proposed change:** Phase 2.5 item E7: a headless query module exporting summary, measure (volume, area, bounding box, centre of mass through kernel/topo), snapshot (the state dump) and diff between two dumps; semantic selectors with Phase 4's B-rep (R6).

**Phase:** Phase 2.5; Phase 4 (selectors)

Rows (8, in the companion file): blueprint-1-15, blueprint-2-4, blueprint-2-5, blueprint-2-12, blueprint-2-17, blueprint-2-36, blueprint-2-37, buildopt-9.

### T8. Error objects: code, message, suggested fix

**Checked:** Do any of the sixteen exception classes (jjcad/core/command_line.py:34 CommandLineError, document.py:29 RegenError, expressions.py:61 ExpressionError, fileformat.py:48 FileFormatError, importers.py:54 and 58, plugins.py:33 PluginError, registry.py:341 RegistryError, session.py:39 CommandDisabled, sketch/imported.py:82 ImportFileError, sketch/model.py:46 SketchError, sketch/svg.py:213 PathDataError, kernel/step.py:36, kernel/text.py:39, kernel/validate.py:20 InvalidGeometryError, solver/backend.py:122 SolverError) carry a code, cause ids or suggested commands? RegenError wraps the cause verbat…

**Repo today (Missing):** Every exception class carries a plain-English message only; none has a code, cause ids or a suggested command (grep for code/error_code/cause_ids/suggested empty). Two carry a structured extra: RegenError.feature and .cause, StepReadError.detail (for the log). RegenError formats 'name (type): cause' verbatim and run_safely shows 'command_id: exc' in a 'Command failed' box, so an OCCT exception's text would reach the user untranslated. SketchEditor._refuse returns a SolveReport whose message is text. No Fix button exists. **The second reader's corrections:** Two exception classes beyond the sixteen exist in the UI layer: jjcad/ui/layout_store.py:49 LayoutError(ValueError) and jjcad/ui/viewer/scene.py:152 SceneError(RuntimeError) (18 in all); the grep for code/error_code/cause_ids/suggested/culprit fields over jjcad is empty for them too (only prose hits in describe.py:244, solve.py:6, 53). No 'Fix' control anywhere (grep hits are the Fix/UnFix constraint only).

**Evidence (re-opened):**
- jjcad/core/document.py:29-33: RegenError(feature, cause) formats f'{feature.name} ({feature.type_name}): {cause}', keeps .feature and .cause only; 274-280: regenerate catches any Exception and raises RegenError(feature, exc)
- jjcad/core/commands.py:113-119: AddFeature.do rolls back and re-raises the regen exception unchanged; grep 'except RegenError' in jjcad: none (kernel/step.py:104 catches InvalidGeometryError inside the worker only)
- jjcad/api/ui.py:42-56: run_safely: CommandDisabled reason to the status bar; any other exception -> QMessageBox.warning(parent, 'Command failed', f'{command_id}: {exc}'), so a wrapped OCCT message reaches the user verbatim
- jjcad/core/command_line.py:34-35 CommandLineError(ValueError) 'the message is for the user'; expressions.py:61-62 ExpressionError 'plain-English reason'; fileformat.py:48-49 FileFormatError: pass; importers.py:54-59 StepImportError/StepImportCancelled 'messag…
- jjcad/core/registry.py:64-80: CommandSpec.availability returns (bool, reason string); no code

**Proposed change:** Phase 2.5 item E6: one error base class with a code, the culprits' stable ids and suggested fix command ids; OCCT text translated in RegenError; run_safely shows the plain sentence and offers the fix; a catalogue test over every code. Invariant 4's plain-English messages are kept as they are.

**Phase:** Phase 2.5

Rows (7, in the companion file): blueprint-1-21, blueprint-1-53, blueprint-1-63, KG6, blueprint-2-38, KG6, KG6.

### T9. Headless parity of every command

**Checked:** Session.run (jjcad/core/session.py 80) runs any registered command without Qt while invoke (84-101) opens a dialog through self.ui when one is registered; tests/unit/sketch/conftest.py (1-2) builds a headless registry with the solid and sketch plugins. Which registered commands have only a dialog (register_command_dialog, api/__init__.py 428: insert_tools, insert_svg_tools, export_tools per jjcad/plugins/sketch/__init__.py 576-600) or a canvas handler (register_sketch_tool, api 528) as their entry, and does each have a core method behind it (SketchEditor trim, extend, break_at, fillet, offset…

**Repo today (Differs):** Session.run runs any command headless; invoke opens a dialog through session.ui when one is registered. Headless census of the four built-in plugins: 120 commands, 14 with a dialog, 48 with a sketch tool (canvas handler via the plugin controller), 58 callback only. The dialog commands' callbacks raise 'needs the window's Command panel' or do nothing headless, though core methods exist behind every one (SketchEditor trim, extend, break_at, fillet, offset, mirror, pattern, scale, move, insert_drawing, place_text; dxf_export, svg_export; SetDocumentUnit). No test runs every registered command headless. **The second reader's corrections:** Census reproduced headless this session (solid, sketch, shell, viewer): 120 commands, 14 with a dialog, 48 with a sketch tool, 0 with both, 58 callback only. Nuance: tests/unit/test_session.py:15-37 and tests/unit/test_api_1_5.py:103-108 do run commands headless through Session.run/invoke, but only stub commands the tests register (t.echo, t.dlg, t.fit); no test runs the built-in registered commands beyond solid.box and solid.fillet.

**Evidence (re-opened):**
- jjcad/core/session.py:80-82: run -> registry.run_command(command_id, self, ...); 84-101: invoke checks availability, then self.ui.open_command_dialog when a dialog is registered and ui is not None, else spec.callback(self)
- jjcad/api/__init__.py:428-436 register_command_dialog(command_id, factory); 528-536 register_sketch_tool(tool_id, command_id, handler_factory, repeats)
- jjcad/api/ui.py:1-6: Qt-facing half 'so headless plugins never import Qt'
- jjcad/plugins/sketch/__init__.py:446, 448, 507, 515, 521, 547, 556, 563, 578, 587, 595, 600: twelve register_command_dialog calls; jjcad/plugins/shell/__init__.py:114 help.shortcuts and 128 document.units: the other two
- jjcad/plugins/sketch/insert_tools.py:66-68: insert_dxf raises RuntimeError('Insert DXF needs the window's Command panel'); export_tools.py:40-42: export_dxf raises likewise; jjcad/plugins/shell/document_settings.py:22-24 change_units raises the same way, 27 s…

**Proposed change:** Phase 2.5 item E5: a headless path for each of the 14 dialog and 48 tool commands (keyword arguments to Session.run calling the core method) and one parametrized test that runs every registered command headless and asserts a result or a plain refusal; the state dump of a headless run compared with the GUI run in the hands-on script.

**Phase:** Phase 2.5

Rows (5, in the companion file): blueprint-1-20, KG5, blueprint-2-62, KG5, KG5.

### T10. Workers, job queue, progress, cancel, thread marshalling

**Checked:** Is the STEP import (jjcad/core/importers.py 1-26: subprocess '-m jjcad --step-worker', 30-minute limit, StepImportJob thread at 161-205 with cancel, done, wait; jjcad/kernel/step_worker.py's report.json plus bodies/<n>.brep contract, 1-18, exit codes, JJCAD_STEP_WORKER_FAULT) the only worker, polled by a QTimer with a Cancel button in the status bar (file_commands.py 128-134; docs/kb/02-ui-map.md section 8)? Is there any general job queue, progress report, QThread, QRunnable, QProgressBar, shared memory, or a mechanism that queues work from another thread onto the Qt main thread (greps empty;…

**Repo today (Differs):** The STEP import is the one worker: a subprocess ('-m jjcad --step-worker', report.json plus bodies/<n>.brep, 30-minute limit, JJCAD_STEP_WORKER_FAULT for crash/hang/slow) waited on by a threading.Thread (StepImportJob: cancel, done, wait), polled by a QTimer with a Cancel status-bar button. No QThread, QRunnable, QProgressBar, shared memory, invokeMethod or queued connection anywhere; all Qt and solving on the main thread. Preferences are JSON written atomically. Build system is setuptools only. **The second reader's corrections:** none (file_commands.py:6 says 'a status message shows progress', but the only readout is 'Reading <name>...' at line 140, no figure; _status_button is at 112-122 and cancel_import at 125-129, slightly off the cited 113-128).

**Evidence (re-opened):**
- jjcad/core/importers.py:1-26: STEP worker in a separate interpreter ('-m jjcad --step-worker'), StepImportJob on a background thread polled by the shell plugin's timer, 30-minute limit 'with no progress to watch'; 50-51 DEFAULT_TIMEOUT_S = 30*60, WORKER_FLAG;…
- jjcad/core/importers.py:161-205: StepImportJob: threading.Event cancel (172), threading.Thread 'step-import' (173), start 175, cancel 180, done 200, wait 204; no queue or progress attribute
- grep 'threading' in jjcad: only importers.py:37, 99, 172, 173; grep QThread/QRunnable/QThreadPool/QProgressBar/QProgressDialog/QSharedMemory/invokeMethod/QueuedConnection/concurrent.futures/multiprocessing/asyncio in jjcad: empty
- jjcad/kernel/step_worker.py:1-18: report.json plus bodies/<n>.brep contract, exit code 0 with ok true, ok false a clean failure, any other exit a crash; JJCAD_STEP_WORKER_FAULT crash/hang/slow; 29-30 REPORT, BODIES_DIR
- jjcad/plugins/shell/file_commands.py:1-8: STEP read by a worker process on a background thread, result through a timer on the UI thread; 112-122 _status_button; 125-129 cancel_import; 131-163 open_step: 'Reading name...', StepImportJob(path).start(), QTimer a…

**Proposed change:** Phase 2.5 item E11: StepImportJob generalised into a core Job class (start, progress, cancel, done) with one JSON message contract for workers, one host poller and a status-bar progress readout with Cancel; the STEP import moved onto it first. The native build template is deferred (Q3, D4).

**Phase:** Phase 2.5

Rows (11, in the companion file): native-9, native-33, native-65, native-67, native-83, blueprint-1-24, blueprint-1-29, blueprint-1-30, blueprint-2-6, blueprint-2-8, KG7.

### T11. Native build tooling: nanobind, scikit-build, CMake, Numba

**Checked:** Confirm no native module, binding tool or C++ source exists: pyproject.toml build-system is setuptools (1-3); greps for nanobind, scikit-build and vcpkg over jjcad and pyproject.toml are empty; the charter's stack (docs/research/jjcad-charter.md section 4) names the Rust/PyO3 rule but no C++ binding tool; Numba is not a dependency (pyproject 10-27); tools/spikes/ (29 files, for example sketch_offset.py) is where numeric prototypes live; OpenCAMLib is in the charter stack and ROADMAP.md line 184 but not in pyproject (docs/kb/01-architecture.md section 13 note). Expected: Missing; any adoption…

**Repo today (Missing):** No native module, binding tool or C++/Rust source. pyproject's build system is setuptools; runtime dependencies are cadquery-ocp, PySide6, planegcs, pyclipr, ezdxf and what it brings; the dev extras hold test and static-check tools only. Greps for nanobind, scikit-build, vcpkg, numba, cmake, pybind, cython, pyo3 across jjcad, tools and pyproject are empty; no .cpp/.c/.h/.rs/CMakeLists/.pyx files. The charter's stack allows Rust only through PyO3 and names OpenCAMLib for Phase 7 CAM; numeric prototypes live in tools/spikes (32 .py files). **The second reader's corrections:** none (tools/spikes counted this session: 33 files, 32 .py, 23 top-level .py plus canvas_grab/ and redraw_fault/, matching the checker; the topic's '29 files' is stale).

**Evidence (re-opened):**
- pyproject.toml:1-3: setuptools build system; 10-27: runtime dependencies cadquery-ocp, PySide6, planegcs, pyclipr, ezdxf, numpy, typing-extensions, pyparsing, fonttools; 30-62: dev extra holds pytest, ruff, import-linter, pyright and what they bring, hypothes…
- grep -i nanobind/scikit-build/vcpkg/numba/cmake/pybind/cython/pyo3/maturin over jjcad, tools, pyproject.toml: empty; find *.cpp *.cc *.c *.h *.hpp *.rs CMakeLists.txt *.pyx *.pyd *.dll under jjcad and tools: none
- docs/research/jjcad-charter.md:23 '## 4. Scope decisions'; 27: 'Rust only through PyO3 where the best library is Rust ... A stack change is Dwayne's decision'; 29-43 stack table (CAM: 'Clipper2 for 2D, OpenCAMLib for 3D, Python post-processors'); no C++ bindi…
- tools/spikes listing: 23 top-level .py (sketch_offset.py, sketch_trim.py, sketch_import_pieces.py, golden_capture.py, uia_names.py ...) plus canvas_grab/ and redraw_fault/; 33 files, 32 .py
- docs/kb/01-architecture.md:346-410 section 13: generated dependency table from pyproject; 'OpenCAMLib, Manifold, lib3mf, Gmsh, CalculiX and Velopack are not dependencies yet'; a library that does not work on Windows/3.12 'is reported to Dwayne, never swapped…

**Proposed change:** Not built now: a native toolchain (MSVC Build Tools, scikit-build-core, CMake, nanobind, vcpkg) is a stack and toolchain decision for Dwayne (Q3); recommended deferred to the first native need (Phase 9's CAM engine, or earlier if a measured benchmark shows Python and numpy too slow). Numeric prototypes stay numpy spikes.

**Phase:** Phase 9 or on a benchmark (Q3)

Rows (7, in the companion file): native-4, native-8, native-71, native-77, native-79, native-80, native-89.

### T12. Engine and service interfaces registered by name

**Checked:** Does any abstract service interface exist beyond jjcad/solver/backend.py's SketchSolverBackend protocol (1-16, the one swap seam)? jjcad/kernel/ wraps OCCT per module (shapes.py OpResult, topo.py, validate.py) with no Kernel interface; jjcad/core/registry.py registers commands, features, workspaces, toolbar tabs, panels, regions, command dialogs, view decorations, marking-menu items, sketch tools, constraints, dimensions, entities, snaps, tool subtypes, aliases, palette options, canvas overlays, close checks and file openers (classes at lines 24-322) but no engine extension point (toolpath, s…

**Repo today (Differs):** One abstract service seam: SketchSolverBackend (a Protocol) with create_backend(name) accepting only 'planegcs' and raising SolverError otherwise; no registration and no test with a second backend. Feature and Command are ABCs, features registered by type name. The kernel is per-module OCCT wrappers (shapes.OpResult, topo, validate) with no Kernel interface; kernel/__init__.py is a docstring. The registry's 20 spec kinds are all UI or sketch extension points; no engine slot (toolpath, slicer, nester, post, machine, renderer). The import-linter layers contract is the one architectural seam checked. **The second reader's corrections:** Two line slips: register_file_opener is at jjcad/api/__init__.py:443 (not 441) and Registry.register_feature at registry.py:389-397 (not 387). Also noted: grep for (ABC), (Protocol) and abstractmethod over jjcad finds only Command, Feature and SketchSolverBackend; Plugin (api/__init__.py:557) is a plain base class loaded by module name through PluginManager (core/plugins.py:63), a discovery seam, not an engine registry.

**Evidence (re-opened):**
- jjcad/solver/backend.py:1-7: 'behind a small protocol, so the backend can be swapped'; 144-164 class SketchSolverBackend(Protocol) with 18 methods; 167-173 create_backend(name='planegcs'): PlaneGCSBackend for 'planegcs', else SolverError('Unknown sketch solve…
- grep create_backend( in jjcad: solve.py:157, 284 call it with no name; in tests: tests/unit/sketch/cases/_make_chunk3/4/5_cases.py etc. call create_backend() with the default; no test passes a name or asserts the unknown-backend error
- jjcad/core/registry.py: spec classes at 24 CommandSpec, 82 WorkspaceSpec, 91 ToolbarTabSpec, 108 PanelSpec, 117 PanelItemSpec, 147 RegionSpec, 159 CommandDialogSpec, 168 ViewDecorationSpec, 187 MarkingMenuItemSpec, 206 SketchToolSpec, 221 SketchConstraintSpec…
- jjcad/api/__init__.py register_* on PluginContext: 345 feature, 348 command, 390 workspace, 393 toolbar_tab, 403 panel, 406 add_to_panel, 422 region, 428 command_dialog, 438 close_check, 443 file_opener, 449 marking_menu_item, 460 sketch_constraint, 468 sketc…
- jjcad/kernel listing: __init__.py (one docstring line 'jjcad.kernel'), bspline2d.py, meshes.py, shapes.py, step.py, step_worker.py, text.py, topo.py, validate.py; shapes.py:22-27 OpResult dataclass (shape, history, named_faces); no Kernel protocol

**Proposed change:** Phase 2.5 item E12 adds a named-engine slot to the registry (register_engine(kind, name, factory) with a Protocol per kind), the solver first (create_backend routed through it, a stub backend swap tested); toolpath, post, slicer and nester kinds arrive with their phases.

**Phase:** Phase 2.5 (slot); later phases (kinds)

Rows (7, in the companion file): native-1, native-2, native-5, native-6, native-31, native-32, native-63.

### T13. Python 3.12 pin, wheel audit, free-threading

**Checked:** Confirm pyproject.toml requires-python '>=3.12,<3.13' (line 9), .github/workflows/tests.yml python-version '3.12' (lines 37 and 111), every runtime dependency pinned exactly (10-27, decision 124) and no bpy; is there any written wheel audit of PySide6, OCP, planegcs, pyclipr, numpy, ezdxf, manifold3d, lib3mf and OpenCAMLib for Python 3.13 and 3.14 (none seen; docs/kb/01-architecture.md section 13 says manifold3d, lib3mf and OpenCAMLib are not dependencies yet)? Any stable-ABI or free-threading policy? Expected: the pin Covered; audit and ABI policy Missing.

**Repo today (Differs):** requires-python '>=3.12,<3.13' (pyproject.toml:9); both workflow jobs on python-version 3.12 (tests.yml:37, 111); pyright pythonVersion 3.12 (pyproject.toml:124). Runtime deps pinned exactly except PySide6>=6.7 (pyproject.toml:14; installed 6.12.0); tests hold the cadquery-ocp, ezdxf, dev and handson pins, none holds PySide6 or requires-python. No bpy. No wheel audit for 3.13/3.14, no stable-ABI or free-threading policy; only research tables recommend them. Per-library cp312 checks exist (planegcs, pyclipr, ezdxf). **The second reader's corrections:** All citations held. Precision: the KB's 'not dependencies yet' sentence is docs/kb/01-architecture.md:408, not 351-353 (those are the table's Python, cadquery-ocp and PySide6 rows). Missed: no .python-version or runtime file exists; import-linter has one layers contract only (pyproject.toml:112-118); tools/kb_gen.py:386 is the only code reading requires-python. The OCP pin test's docstring says 141 stub messages; the baseline holds 117 today.

**Evidence (re-opened):**
- pyproject.toml:9: requires-python = ">=3.12,<3.13"
- pyproject.toml:11-27: cadquery-ocp==7.8.1.1.post1, planegcs==0.9.6, pyclipr==0.1.8, ezdxf==1.4.5, numpy==2.5.4, typing-extensions, pyparsing, fonttools pinned exactly; PySide6>=6.7 at line 14 is a range; no bpy, manifold3d, lib3mf, OpenCAMLib
- pyproject.toml:124: [tool.pyright] pythonVersion = "3.12"
- .github/workflows/tests.yml:37 and :111: python-version "3.12" in both jobs; tests.yml is the only file in .github/workflows
- tests/unit/test_static_checks.py::test_cadquery_ocp_is_pinned_exactly_since_pyright_s_baseline_holds_its_stub_messages (line 260): asserts the exact OCP pin; docstring says 141 stub messages

**Proposed change:** PySide6 pinned exactly (a dependency decision, Q3 part f); a test on requires-python and the workflow's python-version; the wheel-audit table and a one-line ABI and free-threading policy written at Phase 2.5's close-out (KB section 13).

**Phase:** Phase 2.5 close-out

Rows (6, in the companion file): native-69, native-82, native-86, scope-3, buildopt-16, buildopt-24.

### T14. Charter stack table versus the libraries recommended

**Checked:** Compare the charter's stack table (docs/research/jjcad-charter.md section 4: OCCT via OCP, PySide6, PlaneGCS with libslvs fallback, Clipper2, own nester, Clipper2 plus OpenCAMLib plus Python posts for CAM, Manifold plus lib3mf plus PrusaSlicer/OrcaSlicer CLI, Gmsh plus CalculiX, Velopack) and pyproject.toml's pins (cadquery-ocp 7.8.1.1.post1, planegcs 0.9.6, pyclipr 0.1.8, ezdxf 1.4.5, numpy 2.5.4) with the libraries the reports name: which are in the stack (OCCT, Clipper2, OpenCAMLib, Manifold, PrusaSlicer CLI; ROADMAP.md line 144 names Manifold) and which are not (Open3D, COLMAP, trimesh, l…

**Repo today (Covered):** The charter's stack table (jjcad-charter.md:30-43) names OCCT via OCP, PySide6, PlaneGCS with libslvs fallback, Clipper2, own nester, Clipper2+OpenCAMLib+Python posts, Manifold+lib3mf+PrusaSlicer/OrcaSlicer CLI, Gmsh+CalculiX, Velopack; invariant 3 makes any change Dwayne's. pyproject pins OCP, planegcs, pyclipr, ezdxf (decision 159 added ezdxf). ROADMAP names Manifold (143), the slicer CLI (144), OpenCAMLib (185), SolveSpace (162). Open3D, COLMAP, trimesh, libigl, build123d, CuraEngine appear only in research reports. pyclipr is bound once, inside a private function of offset.py. **The second reader's corrections:** One citation wrong: OpenCAMLib is ROADMAP.md:184, not 185 (185 is 'Stock-removal simulation'). One miss: build123d is not only in research; ROADMAP.md:221 (Phase 14) plans 'running CadQuery and build123d scripts' as a feature, still no dependency. The pyclipr binding is also in tools/spikes/sketch_offset.py (a spike, outside jjcad). import-linter (pyproject.toml:112-118) has no contract on pyclipr or OCP placement. The topic's 'ROADMAP line 144 names Manifold' is off by one: 143.

**Evidence (re-opened):**
- docs/research/jjcad-charter.md:27: 'A stack change is Dwayne's decision'; :29-43 the stack table: OCCT via cadquery-ocp (32), PySide6 (33), PlaneGCS + libslvs fallback (35), Clipper2 (36), own nester (37), Clipper2 + OpenCAMLib + Python posts (38), Manifold,…
- CLAUDE.md:37: invariant 3, the stack is charter section 4; a stack or dependency change is Dwayne's decision
- tests/unit/test_claude_md.py::test_the_invariants_block_is_the_charters_section_8_word_for_word (line 47): the ten invariants held equal to the charter
- pyproject.toml:10-27: only cadquery-ocp, PySide6, planegcs, pyclipr, ezdxf and ezdxf's four requirements; no Manifold, OpenCAMLib, lib3mf, Open3D, COLMAP, trimesh, libigl, build123d, CuraEngine
- docs/kb/01-architecture.md:408-410: Clipper2 arrived as pyclipr==0.1.8 in chunk 5 (spike F); OpenCAMLib, Manifold, lib3mf, Gmsh, CalculiX, Velopack not dependencies yet; ezdxf added by decision 159

**Proposed change:** None for the named stack. Manifold, lib3mf, OpenCAMLib, Gmsh and CalculiX become dependency decisions at their phases' planning (H3); OpenCAMLib publishes no CPython 3.12 wheel (section 9), so Phase 9's planning decides a source build or another 3D engine.

**Phase:** Phase 5 and Phase 9 planning

Rows (7, in the companion file): native-3, native-14, native-16, native-24, native-57, blueprint-1-4, scope-11.

### T15. Solver stack: planegcs licence, libslvs never in-process

**Checked:** pyproject.toml line 16 pins planegcs==0.9.6; docs/PHASE2-PLAN.md section 2.2 (125-135) records LGPL-2.1 and slvs 3.2 (GPLv3) aborting the Python process, and line 645 the fallback of building PlaneGCS's C++; is the SSPL-1.0 metadata question or a private source copy recorded anywhere (grep SSPL over docs)? Do ROADMAP.md line 162 ('Method: SolveSpace solver for joint constraints') and the charter's stack row ('SolveSpace libslvs as fallback and for assembly joints') still contradict the spike's conclusion? Are jjcad/solver/backend.py and planegcs_backend.py the only solver modules, with no fin…

**Repo today (Differs):** planegcs==0.9.6 pinned (pyproject.toml:16) with an import-and-version test. PHASE2-PLAN 2.2 records LGPL-2.1 for planegcs and slvs 3.2 (GPLv3) aborting the process; line 645 names building PlaneGCS's C++ as the fallback. The SSPL-1.0 metadata question and a private source copy appear only in build-optimization-review.md line 44, no decision or queue row. ROADMAP 162 and the charter's solver row (line 35) still say SolveSpace/libslvs. jjcad/solver holds backend.py (Protocol) and planegcs_backend.py only; no finite-difference or other fallback. **The second reader's corrections:** One citation wrong: build-optimization-review.md's Solver row (SSPL-1.0, private copy) is line 42, not 44; line 44 is the Python row. Assemblies row at 43 held. Everything else held. Added: docs/decisions/queue.md has no row on licence, SSPL, libslvs or SolveSpace (grep empty), so the licence check is nowhere queued; the only 'infinite' hit in jjcad/solver (planegcs_backend.py:1090) is a comment, not a fallback.

**Evidence (re-opened):**
- pyproject.toml:15-16: 'Sketch constraint solver (FreeCAD's PlaneGCS); pinned, see docs/PHASE2-PLAN.md 2.2' and planegcs==0.9.6
- tests/unit/sketch/test_planegcs_import.py::test_planegcs_is_installed_at_the_pinned_version (line 11): PINNED = '0.9.6' checked against metadata.version
- docs/PHASE2-PLAN.md:129: planegcs 0.9.6 'pybind11, LGPL-2.1'; :130 slvs 3.2 'GPLv3 ... aborted the Python process ... Unusable in-process without a worker subprocess'; :131 py-slvs GPLv3 'slvs oops'; :132 python-solvespace no cp312 wheel
- docs/PHASE2-PLAN.md:151: Recommendation planegcs==0.9.6 behind jjcad/solver/backend.py; 'SolveSpace stays named in the stack table for Phase 6 ... will need a worker-process wrapper or a different binding'
- docs/PHASE2-PLAN.md:616: answer 2 'planegcs==0.9.6 pinned, SolveSpace dropped for Phase 2 / Approved'

**Proposed change:** planegcs's licence settled as LGPL-2.1-or-later (PyPI metadata, LICENSE, README; libraries.io's SSPL sidebar is its own error, section 9); a private source copy is a planner-chat task, not a build item. ROADMAP line 162 and the charter's solver row reworded for Phase 6: the FreeCAD fork of OndselSolver (LGPL-2.1, active) or libslvs in a worker process, decided at Phase 6's planning (R9, H3b).

**Phase:** Phase 6 planning

Rows (4, in the companion file): native-15, solidcraft-39, buildopt-14, buildopt-15.

### T16. Licensing rule: core licences, GPL/AGPL as processes

**Checked:** What written licensing rule exists: CLAUDE.md's Licensing notes and the charter section 4's last paragraph (personal use, LGPL and GPL acceptable, PySide6 LGPLv3 dynamically linked, nesting MIT SVGnest or legacy Deepnest only, deepnest-next AGPL excluded). Is there any rule that GPL or AGPL tools run only as separate processes (none seen; the charter still lists libslvs as fallback solver; ROADMAP.md line 144 runs the slicer by command line; jjcad/core/importers.py's subprocess is the precedent)? Is a GPL licence file for a Blender add-on planned anywhere? Expected: Differs (the written rule…

**Repo today (Differs):** The written rule is permissive toward copyleft: CLAUDE.md 88-91 and the charter line 45 say personal use, LGPL and GPL acceptable, PySide6 LGPLv3 dynamically linked, nesting MIT SVGnest or legacy Deepnest only (deepnest-next AGPL excluded). No rule says GPL/AGPL tools run only as separate processes; it exists as a research proposal (native-code lines 10, 25, 126, 153; blueprint line 24) and a Block C row to place (block-c-inputs item 9). The subprocess precedent is the STEP worker (rule 10, importers.py). No GPL licence file for a Blender add-on is planned; jjcad/companions is empty. **The second reader's corrections:** All citations held. Missed, small: docs/HANDOFF.md:28 lists the companions (PrusaSlicer or OrcaSlicer, Blender, KiCad, Gmsh + CalculiX, Git) as 'free and open source', a companion list rather than a licence rule; scope-blender-electronics-cloud.md:7's glossary states that a separate process does not inherit GPL, research only; ROADMAP.md:229 puts Fusion's T-spline Form workspace out of scope with Blender covering it. No written rule anywhere says GPL/AGPL runs only out of process.

**Evidence (re-opened):**
- CLAUDE.md:88-91: Licensing notes, 'Personal use, so LGPL and GPL libraries are acceptable; PySide6 is LGPLv3, kept dynamically linked'; nesting MIT SVGnest or legacy Deepnest only, deepnest-next AGPL
- CLAUDE.md:58: rule 10, untrusted imports validated and healed in a subprocess (safety, not licensing)
- docs/research/jjcad-charter.md:45: the same licensing sentence in section 4's last paragraph
- docs/research/phase-2-closeout/block-c-inputs.md:32: item 9 'Licensing: GPL and AGPL tools only as separate processes (native-code A6, H; libslvs aborted Python in the Phase 2 spike)', a row the plan must place
- docs/research/native-code-architecture.md:10: 'Keep AGPL/GPL engines ... out of the core process'; :25 '/ 6 / Licensing firewall / Core links only permissive or LGPL libraries. AGPL/GPL tools run as separate executables'; :126 'Licensing rule: core and API ar…

**Proposed change:** Phase 2.5 item E16 (its close-out session): the licensing rule written into CLAUDE.md's Licensing notes and the charter's section 4 (C2, H2, approved first) and held by a test that no GPL or AGPL distribution is imported into the JJ CAD process (importlib.metadata over the loaded modules, the allowed list named); GPL and AGPL engines (slicers, libslvs, KiCad, Blender, CalculiX, Gmsh) run only as separate processes; a Blender add-on carries its own GPL licence file.

**Phase:** Phase 2.5 close-out (E16); the rule text applied by the next session

Rows (7, in the companion file): native-12, native-68, native-84, blueprint-1-12, scope-13, scope-33, KG9.

### T17. External facts with no repository counterpart

**Checked:** nothing to check in the repo: scanner hardware tiers (structured-light, handheld, depth cameras and NeRF to skip), bpy's gpu.init beside a Qt context (no bpy in pyproject.toml 10-27, moot under S1), the GNU GPL FAQ's wording, T-spline repository licences and the Pixar patent, commercial and new kernels' licences (grep truck, solidcore over jjcad, tools and pyproject.toml is empty), leather CAD vendors' feature sets, Shapr3D and Plasticity ease-of-use evidence, and SolidCraft's survey state are external statements with no file, test or rule in the repository; the checker confirms Missing or no…

**Repo today (Missing):** No file, test or rule covers these externals. pyproject.toml 10-27 has no bpy and no kernel beyond cadquery-ocp; grep for truck/solidcore over jjcad, tools and pyproject is empty. The scanner tiers, gpu.init beside Qt, the GNU GPL FAQ wording, T-spline repository licences and the Pixar patent, commercial kernel licences, leather CAD vendor feature sets, Shapr3D/Plasticity evidence and SolidCraft's survey state exist only in the research reports' 'not verified' lists. ROADMAP line 93 names scan input for hides only. **The second reader's corrections:** All citations held; scope-blender-electronics-cloud.md ends at line 109, so section 5 is 104-109 (not 110). Missed, small: ROADMAP.md:229 is the one repository line touching T-splines ('Fusion's T-spline Form workspace (Blender covers organic shapes)', out of scope); ROADMAP.md:221 plans 'running CadQuery and build123d scripts' (Phase 14). Shapr3D, Plasticity, scanner tiers, leather vendors, gpu.init, the patent: no hit outside docs/research.

**Evidence (re-opened):**
- pyproject.toml:10-27: no bpy; cadquery-ocp the only kernel binding; grep -w bpy over pyproject.toml, jjcad, tools: empty
- grep -i truck/solidcore over jjcad, tools, pyproject.toml: empty
- docs/research/scope-blender-electronics-cloud.md:104-109: section 5 'Could not verify': gpu.init beside Qt (105, 'moot under S1'), GNU GPL FAQ wording (106), T-spline repository licences and Pixar patent US6859202 (109)
- docs/research/build-optimization-review.md:48-54: section 4 'Not verified': commercial kernels' licences, truck, Fornjot, Zoo (50); leather and footwear CAD feature sets (52); 3.13/3.14 wheels (54); file ends at 54
- docs/research/solidcraft-analysis.md:108-116: section 8 Risks; row 116 'Project disappears or relicenses / Everything borrowed is design ... nothing in JJ CAD links to it'

**Proposed change:** No repository change: these externals are read when their phase is planned (scanner tiers and leather CAD feature sets with the scan and leather packs, T-spline licences with Phase 10's SubD option, commercial kernels not pursued); the GPL FAQ point is settled by the licensing rule (C2).

**Phase:** Later packs' planning

Rows (11, in the companion file): native-51, native-52, native-53, blueprint-1-44, blueprint-1-45, gaps-44, scope-42, scope-43, scope-46, buildopt-20, buildopt-22.

### T18. Kernel interface and the OCCT 8 move

**Checked:** pyproject.toml lines 11-13 pin cadquery-ocp==7.8.1.1.post1 and name the OCCT 8 move as Block C's one deliberate change (decision 124, docs/status/phase-2-chunk-6-decisions.md line 94). Is there an OCP compat module (grep OCP.collections or compat over jjcad/kernel and jjcad/core: none; OCP imports sit in kernel/bspline2d, meshes, shapes, step, text, topo, validate and reach jjcad/api/__init__.py 256-258 through kernel) and any abstract Kernel interface (none; per-module wrappers, docs/kb/01-architecture.md section 6)? STEP import exists (kernel/step.py), STEP export is ROADMAP.md line 120; bo…

**Repo today (Differs):** cadquery-ocp==7.8.1.1.post1 pinned (pyproject.toml:11-13) by decision 124, held by a test, the OCCT 8 move named as Block C's one deliberate change. No OCP compat module and no abstract Kernel interface: kernel/ holds per-module wrappers (shapes, topo, validate, text, bspline2d, meshes, step, step_worker), but OCP is also imported directly in 12 core modules (sketch/*, document, fileformat, naming), 3 plugin modules, ui/viewer/scene.py (25 imports) and the solver backend. pyright's baseline holds 117 OCP 'unknown import symbol' messages across jjcad/core. STEP import exists; STEP export is ROADMAP 120; BREP cache written by core/fileformat.py directly with BRepTools. **The second reader's corrections:** All citations held; the baseline's per-file counts match exactly (117 entries). Missed: the ui list omits jjcad/ui/handson_probe.py:631-632 (two OCP imports inside a function) beside scene.py's 25; the solver's are planegcs_backend.py:439-440. The pin test's docstring says 141 OCP stub messages, the baseline holds 117 today. STEPControl_Writer appears only in tests (tests/unit/test_step.py:21,39; tests/data/make_two_boxes_step.py:15,34) to make fixtures. import-linter's one contract (pyproject.…

**Evidence (re-opened):**
- pyproject.toml:11-13: 'Pinned exactly (decision 124): pyright's baseline (tools/static_baseline.json) holds OCP's own stub messages ... the move to OCCT 8 is one deliberate change (Block C)'; cadquery-ocp==7.8.1.1.post1
- tests/unit/test_static_checks.py::test_cadquery_ocp_is_pinned_exactly_since_pyright_s_baseline_holds_its_stub_messages (line 260): the exact pin asserted; docstring '141 of pyright's baselined findings are OCP's own stub messages'
- docs/status/phase-2-chunk-6-decisions.md:94: decision 124, the exact pin in its own dependency commit, 'the move to OCCT 8 stays a Block C item, made as one deliberate change'
- tools/static_baseline.json: 319 lines, sections pyright (line 2) and ruff (268); 117 'is unknown import symbol' keys, all OCP names: profiles.py 32, regions.py 14, entity_types.py 13, curve_types.py 13, splines.py 11, offset.py 11, geometry2d.py 8, naming.py…
- jjcad/kernel/: __init__.py (docstring only), bspline2d, meshes, shapes, step, step_worker, text, topo, validate; grep 'class .*Kernel/Protocol' over kernel, core, api, solver: only solver/backend.py:94,144 (SketchSolverBackend); grep OCP.collections/compat ov…

**Proposed change:** Before the OCCT 8 move: a jjcad/kernel/ocp_compat.py that every OCP import goes through, held by an import-linter contract; the move itself (cadquery-ocp 7.8.1.1.post1 to 8.0.1.1.0, a cp312 win_amd64 wheel exists, section 9) at Phase 4's start with the golden geometry corpus run on both versions (Q6). A Kernel Protocol is not built (the per-module wrappers stay).

**Phase:** Phase 4 start (Q6)

Rows (3, in the companion file): native-7, native-85, buildopt-11.

### T19. Keep OCCT: truck and solidcore rejected, CLAUDE.md line

**Checked:** Confirm no truck, solidcore or SolidCraft dependency (grep over jjcad, tools, pyproject.toml empty; pyproject pins only cadquery-ocp for the kernel); the charter section 4 Stack bullet already reads 'Rust only through PyO3 where the best library is Rust. SolidCraft is a design reference, never a dependency', while CLAUDE.md's Invariants and Architecture rules carry no such line (grep rust, pyo3, solidcraft in CLAUDE.md). What tolerances does the kernel pass to OCCT (jjcad/kernel/validate.py DEFAULT_TOLERANCE 1e-7, RETRY_TOLERANCES 1e-6, 1e-5, 1e-4 at 15-18)? No boolean feature exists yet (jjc…

**Repo today (Differs):** No truck, solidcore or SolidCraft dependency: grep over jjcad, tools, tests, .github and pyproject.toml is empty; pyproject pins cadquery-ocp==7.8.1.1.post1 as the only kernel. The charter's Stack bullet carries the 'Rust only through PyO3 ... SolidCraft is a design reference, never a dependency' line; CLAUDE.md's Invariants and Architecture rules carry no rust, pyo3 or solidcraft word. validate.py tries BRepCheck at the shape's own tolerance then ShapeFix at 1e-6, 1e-5, 1e-4. Only Box and Fillet exist, no boolean. No SolidCraft CLI/MCP second-opinion check in tools/ or tests/; Mojo named only in native-code-architecture.md ('Skip Mojo'). **The second reader's corrections:** All citations hold. Two notes: a case-insensitive grep for 'rust' hits CLAUDE.md:58 only through 'Untrusted', so no real hit. The hint 'make the charter-equality test cover it' cannot mean the INVARIANTS block: tests/unit/test_claude_md.py:47 asserts the block equals the charter's section 8 with exactly 10 lines (len(charter) == 10), so the PyO3/SolidCraft line goes under Architecture rules or beside Invariant 3 as plain text, or the charter section 8 changes by Dwayne's decision.

**Evidence (re-opened):**
- pyproject.toml:10-27: dependencies are cadquery-ocp==7.8.1.1.post1, PySide6, planegcs, pyclipr, ezdxf and their pins; no truck, solidcore, pyo3 or SolidCraft
- docs/research/jjcad-charter.md:27: 'Rust only through PyO3 where the best library is Rust. SolidCraft is a design reference, never a dependency. A stack change is Dwayne's decision.'
- CLAUDE.md:30-58: Invariant 3 (line 37) reads 'The stack (charter section 4); a stack or dependency change is Dwayne's decision'; no rust, pyo3, solidcraft, mojo, truck or solidcore word in Invariants or Architecture rules
- docs/research/phase-2-closeout/block-c-inputs.md:37: item 14, the language decision (Dwayne 2026-10-23): Python on OCCT, Rust only through PyO3 (nesting), SolidCraft and solidcore design references, revisit only if Phase 4's oracle tests show OCCT failing; 'O…
- docs/research/solidcraft-analysis.md:46-56: section 3 table (truck weaker on fillets, shells, threads, precision) and verdict: solidcore not usable, SolidCraft drivable via solidcraft-cli / MCP / TCP 'for an optional second-opinion check later'

**Proposed change:** CLAUDE.md gains Architecture rule 11 (C1): JJ CAD stays Python on OCCT; Rust only through PyO3 where the best library is Rust (nesting); SolidCraft and solidcore are design references, never dependencies; revisited only if Phase 4's oracle tests show OCCT failing where SolidCraft passes (Dwayne, 2026-10-23).

**Phase:** Applied by the next session

Rows (10, in the companion file): native-81, solidcraft-17, solidcraft-21, solidcraft-24, solidcraft-25, solidcraft-43, KG14, solidcraft-44, solidcraft-45, KG14.

### T20. Phase 4 solid feature list gaps

**Checked:** ROADMAP.md Phase 4 Features (111-120: extrude, revolve, sweep, loft, hole, cosmetic thread, rib; fillet, chamfer, shell, draft, press-pull; patterns and mirror; combine, split body, split face; construction planes, axes, points; parameters; timeline; measure, section, mass; STEP, IGES, STL, 3MF, OBJ): which of primitives (box, cylinder, sphere, torus, coil, pipe), emboss, web, boundary fill, offset face, replace face, body scale, silhouette split, a modelled (not cosmetic) thread, the Plastic tab (rules, boss, lip, rest, snap fit) and push/pull direct edits recorded as features are absent (gr…

**Repo today (Missing):** ROADMAP Phase 4 (lines 110-120) lists extrude, revolve, sweep, loft, hole, cosmetic thread, rib; fillet, chamfer, shell, draft, press-pull; patterns, mirror; combine, split body, split face; construction geometry; parameters; timeline; measure, section, mass; STEP/IGES/STL/3MF/OBJ. Shell, draft and press-pull are in the list. Absent from ROADMAP and every spec: primitives (box, cylinder, sphere, torus, coil, pipe), emboss, web, boundary fill, offset face, replace face, body scale, silhouette split, a modelled thread and the whole Plastic tab. The gaps doc already flags each as 'not planned / not listed (add to Phase 4)'. Code: solid.box and solid.fillet only. **The second reader's corrections:** All citations hold. One nuance: solid.box already exists as Phase 0 code (jjcad/plugins/solid/features.py:9 BoxFeature, a registered command with no button), so the 'primitives' line should read: box is code without a ROADMAP line; cylinder, sphere, torus, coil, pipe are absent everywhere. The checker's two docs/specs hits (phase-2-chunk-6.md:133, 227) come from 'llvmpipe' and similar substrings, unrelated.

**Evidence (re-opened):**
- ROADMAP.md:110-120: Phase 4 Features list (extrude, revolve, sweep, loft, hole, cosmetic thread, rib; fillet, chamfer, shell, draft, press-pull; patterns, mirror; combine, split body, split face; construction planes, axes, points; parameters; timeline; measur…
- grep -niE 'emboss/boundary fill/replace face/offset face/plastic/cylinder/sphere/torus/coil/pipe/web/silhouette/primitive/thread' ROADMAP.md: only line 112 'cosmetic thread' (plus unrelated 'scale' at 175-176)
- grep -rniE over docs/specs for emboss, boundary fill, replace face, offset face, plastic, cylinder, sphere, torus, coil, pipe, silhouette, primitive: no hit
- jjcad/plugins/solid/__init__.py:1-2, 27-31: 'Phase 0 provides Box and Fillet; Phase 4 adds the rest'; only solid.box and solid.fillet registered
- jjcad/plugins/solid/features.py:9-42: BoxFeature.execute via shapes.make_box (line 18); FilletFeature (constant radius) via shapes.fillet with stable edge ids, consumed=edge_ids (line 42)

**Proposed change:** ROADMAP Phase 4's feature list gains the primitives (box exists as Phase 0 code, cylinder, sphere, torus, coil, pipe), emboss, web, boundary fill, offset face, replace face, body scale, silhouette split, a modelled thread, and a Plastic line (rules, boss, lip, rest, snap fit) (R6).

**Phase:** Phase 4

Rows (16, in the companion file): blueprint-1-13, solidcraft-7, solidcraft-19, solidcraft-20, solidcraft-40, solidcraft-57, solidcraft-61, gaps-9, gaps-10, gaps-11, gaps-12, gaps-13, gaps-14, gaps-15, gaps-16, gaps-17.

### T21. Phase 4 hard items: fillet ladder, oracle corpus, cache

**Checked:** ROADMAP.md Phase 4 'Hard items and methods' (122-125: validate every result, retry with adjusted tolerance, then fail with a clear message; a library of known-difficult cases) and Tests (127-131: 50 benchmark parts, volume, area and centre-of-mass goldens, regeneration suite, NIST STEP files): is any fillet set (variable radius, rule, G2, chordal, setback), an un-merged-boolean rule, a longer fallback ladder, decision 107's four product families (docs/research/build-method.md line 25) as the corpus, an oracle recipe.json and expected.json format or Hausdorff check, an evaluation cache in docu…

**Repo today (Differs):** Validation is built: validate.py runs BRepCheck_Analyzer, heals with ShapeFix at 1e-6, 1e-5, 1e-4 and raises a plain error, tested in test_kernel.py. ROADMAP Phase 4 names '50 benchmark parts', volume/area/centre goldens, a regeneration suite and NIST STEP files, and decision 107 names the four product families as the corpus. Nothing else exists: no fillet set beyond constant radius, no un-merged-boolean rule, no longer ladder, no recipe.json/expected.json or Hausdorff check, no evaluation cache (regenerate replays every feature), no action-matrix ratchet (nightly.py: property, random, mutation, fuzz), no corpus folder. **The second reader's corrections:** One citation wrong: tests/regen/test_box_fillet_naming.py's three tests are not 'the only regeneration-suite tests'; tests/regen/test_sketch_naming.py holds two more (test_stable_names_survive_a_coordinate_change at 20, test_names_survive_the_face_moving_under_the_sketch at 52). The stale KB citation is real: docs/kb/01-architecture.md:206 cites document.py:215-230 for regenerate, which is at 267-282. Everything else holds; verdict stands.

**Evidence (re-opened):**
- jjcad/kernel/validate.py:17, 44-53: RETRY_TOLERANCES (1e-6, 1e-5, 1e-4); BRepCheck, then ShapeFix per tolerance, then InvalidGeometryError: the whole ladder
- tests/unit/test_kernel.py::test_validate_retries_with_healing_then_fails (line 61): retry-then-fail tested
- ROADMAP.md:122-135: 'validate every result, retry with adjusted tolerance, then fail with a clear message. Maintain a library of known-difficult cases as tests'; '50 benchmark parts'; volume, area, centre-of-mass goldens; regeneration suite; NIST STEP; no cor…
- docs/research/build-method.md:25: decision 107, Phase 4's test parts (the golden geometry corpus) from buckles and hardware, holster gun forms, watch parts, leather in 3D; same at docs/status/phase-2-chunk-6-decisions.md:37
- jjcad/core/document.py:267-282: Document.regenerate runs evaluate_parameters() then every unsuppressed feature's execute(ctx) in order; no hash or cache

**Proposed change:** ROADMAP Phase 4 gains the fillet set (variable, rule, G2, chordal, setback) with a longer fallback ladder and the un-merged-boolean rule, a tests/corpus of recipe.json and expected.json per reference part with a Hausdorff check (SolidCraft B6) over decision 107's four families, an evaluation cache in regenerate (B8) and the nightly action-matrix ratchet (B7) (R6).

**Phase:** Phase 4

Rows (10, in the companion file): solidcraft-18, solidcraft-22, solidcraft-23, solidcraft-31, solidcraft-33, solidcraft-48, gaps-2, buildopt-3, buildopt-12, buildopt-13.

### T22. Construction geometry, Inspect and measure tools

**Checked:** ROADMAP.md line 116 'Construction planes, axes, and points', line 119 'Measure, section view, mass properties' and line 163 (interference) against SolidCraft's 19 construct.* and 16 inspect.* commands (docs/research/solidcraft-command-list.md 186 and 326): which analyses (zebra, draft, curvature map, continuity, accessibility, clearance, compare bodies, deviation maps, first-article checks) have no line; is there any measure tool beyond sketch dimensions (the spline curvature comb per docs/kb/03-command-reference-b.md section 9; backlog F7 Measure open); is sketch.create's plane pick (jjcad/p…

**Repo today (Missing):** ROADMAP has one line each: 'Construction planes, axes, and points' (116), 'Measure, section view, mass properties' (119), interference in Phase 6 (161-164). Phase 10 lists surface and mesh construction tools only. No analysis (zebra, draft, curvature map, continuity, accessibility, clearance, compare bodies, deviation map, first-article) appears in ROADMAP or a spec; the gaps doc marks them 'not planned (add to Phase 10)'. The only measure is the sketch dimension (core/sketch/dimensions.py measure) and the spline curvature comb; backlog F7 Measure is open. Plane logic is Create Sketch's plane pick (origin planes, flat faces). DESIGN_TABS has no Inspect tab. **The second reader's corrections:** One citation wrong: SOLID_PANELS (jjcad/plugins/shell/__init__.py:42-49) does register an Inspect panel, ('solid.inspect', 'Inspect', 3) at line 46, plus Insert and Select; docs/kb/02-ui-map.md:171 says 'Inspect panel: no buttons yet'. Fusion's Inspect is a panel on the Solid tab, so the empty panel already matches; what is missing is its contents. Also 'def measure' exists twice (dimensions.py:149, offset.py:820, both sketch values), and the specs grep has one unrelated hit (phase-2-chunk-6.md…

**Evidence (re-opened):**
- ROADMAP.md:116, 119: 'Construction planes, axes, and points'; 'Measure, section view, mass properties'
- ROADMAP.md:161-164: Phase 6 'interference check', tests 'interference volumes against golden values', pass 'interference results match'
- ROADMAP.md:198-200: Phase 10 'patch, loft, offset, trim, extend, and stitch surfaces; thicken; mesh remesh and reduce; mesh to solid': no analysis; grep zebra/curvature/continuity/accessib/clearance/deviation/inspect over ROADMAP: no hit
- jjcad/plugins/shell/__init__.py:33-40: DESIGN_TABS Solid, Surface, Mesh, Sheet Metal, Utilities (no Inspect tab); lines 42-49 SOLID_PANELS Create, Modify, Construct, Inspect (line 46), Insert, Select
- docs/kb/02-ui-map.md:169-171: 'Construct panel (solid.construct): no buttons yet'; 'Inspect panel (solid.inspect): no buttons yet'

**Proposed change:** ROADMAP Phase 4 names the construction types (offset, angled, tangent, midplane planes; axes; points) and the Inspect panel's contents (measure, section, mass, centre of mass); Phase 6 gets interference and clearance; Phase 10 the surface analyses; the Inspection pack after Phase 8 (R6, R9, R13, R18).

**Phase:** Phase 4; Phase 6; Phase 10

Rows (3, in the companion file): blueprint-2-57, solidcraft-59, solidcraft-66.

### T23. Configurations, standard-parts library, named views

**Checked:** grep ROADMAP.md for configuration, fastener, McMaster, standard part and named view (nothing); jjcad/core/parameters.py holds user parameters (version 2, 1-6) and jjcad/plugins/sketch/parameters_panel.py the Change Parameters table; jjcad/plugins/viewer/__init__.py registers view.fit, home, orbit, pan, zoom, top to iso, benchmark, fps, look_at (185-201) with no saved-camera command; jjcad/plugins/shell/browser.py lists the document, settings, origin, bodies and sketches (1-6). Expected: Missing; docs/research/fusion-vs-solidcraft-gaps.md section 9 (177) is where a configurations phase would b…

**Repo today (Missing):** ROADMAP has no configuration, fastener, McMaster, standard-part or named-view word. The code holds user parameters (parameters.py, version 2: expr, value, unit mm/deg/none, comment) and the Change Parameters table (parameters_panel.py); the viewer registers fit, home, orbit, pan, zoom, the standard views, select.clear, benchmark, fps, look_at and isolate, no saved camera; the Browser lists the document, settings, origin, bodies and sketches. The gaps doc places configurations and the fastener library 'later (blueprint P2)' and named views 'not listed (add to Phase 4 or 6b)'. **The second reader's corrections:** One citation wrong: 'grep ... save_camera jjcad: no file matches' is false. jjcad/ui/viewer/scene.py:774-782 has save_camera/restore_camera and jjcad/plugins/sketch/controller.py:573, 635 uses them, but only to return the view on Finish Sketch when Auto look at sketch is on (scene.py:25-26; editor.py:127); no user-facing named or saved view command exists, so the verdict stands. Configuration, fastener and named view greps over jjcad are empty.

**Evidence (re-opened):**
- grep -niE 'configuration/fastener/mcmaster/standard part/named view/saved view/camera' ROADMAP.md: no hit
- jjcad/core/parameters.py:1-14: Document parameters version 2, {name: {expr, value, unit mm/deg/'', comment}}; model parameters from sketch dimensions; no configuration table
- jjcad/plugins/sketch/parameters_panel.py:1-12: Change Parameters, a modeless right-dock table with Name, Unit, Expression, Value, Comments; user and model parameters only
- jjcad/plugins/viewer/__init__.py:7-12, 185-205: view.fit, home, orbit, pan, zoom, STANDARD_VIEWS, select.clear, view.benchmark, view.fps, view.look_at, view.isolate; no named or saved view command
- jjcad/ui/viewer/scene.py:25-26, 774-782: save_camera/restore_camera 'keep the view to go back to on Finish Sketch'; jjcad/plugins/sketch/controller.py:573, 634-635: saved on sketch entry, restored on finish when auto_look_at_sketch is on: internal, not a comm…

**Proposed change:** ROADMAP rows: named views in Phase 4's timeline chunk; a configurations table (rows, columns, rules, preview, activate) as Phase 4's last chunk; a standard-parts and fastener library with STEP insert in Phase 6 (R6, R9). Insert McMaster-Carr stays a backlog row (change K3).

**Phase:** Phase 4; Phase 6

Rows (5, in the companion file): solidcraft-64, gaps-30, gaps-31, gaps-33, gaps-54.

### T24. Assemblies Phase 6: joints, limits, motion, components

**Checked:** ROADMAP.md Phase 6 (160-165): features line 161 (components and occurrences; rigid, revolute, slider, cylindrical, planar, ball; as-built joints; interference check; bill of materials; exploded view), method line 162 (SolveSpace), pass criterion line 164 ('joints move only within their limits'), hands-on line 165 ('assemble a hinge and drive it'): are joint limits, drive joints, contact sets, motion study, gears, rack, cam, screw, rigid groups, URDF or the 20 component commands anywhere in the feature list or a spec? Nothing under jjcad/ (the Browser holds bodies and sketches). Expected: Miss…

**Repo today (Missing):** ROADMAP Phase 6 is five lines: components and occurrences; joints rigid, revolute, slider, cylindrical, planar, ball; as-built joints; interference check; BOM; exploded view; SolveSpace as the method; DOF tests; 'joints move only within their limits'; 'assemble a hinge and drive it'. Limits and drive appear only in the pass criterion and the hands-on line, never as features. No contact sets, motion study, gear, rack, cam, screw, rigid group, URDF, joint origin, pin-slot or any of the 20 component commands in ROADMAP or a spec; nothing under jjcad/ (the Browser holds bodies and sketches only). **The second reader's corrections:** All citations hold. One citation conflates two files: docs/research/solidcraft-analysis.md:36 is the assemblies row (components, 7 joint types, gears/rack/cam, drive, motion study, contact sets, interference, BOM, exploded views, URDF: Phase 6) and docs/research/phase-2-closeout/block-c-inputs.md:36 is item 13 ('the joint set in Phase 6'); both exist and both support the claim.

**Evidence (re-opened):**
- ROADMAP.md:160-165: Phase 6 features (components and occurrences; joints rigid, revolute, slider, cylindrical, planar, ball; as-built joints; interference check; BOM; exploded view), method SolveSpace, tests DOF per joint type, pass 'joints move only within t…
- grep -niE 'joint/limit/drive/contact set/motion/gear/rack/cam/screw/rigid group/urdf/component' ROADMAP.md: lines 161-165 plus unrelated 78, 94, 179, 218
- grep -rniE 'assembl/configuration/named view/fastener' docs/specs: only docs/specs/phase-2-chunk-6.md:193 (the state dump 'adds only the assembly'); no assembly spec
- grep -rniE 'assembl/component/configuration' jjcad --include=*.py: importers.py:23-24 (NIST test assemblies), state.py:3 ('assembles'); no joint, component or occurrence code
- jjcad/plugins/shell/browser.py:1-7: the Browser holds the document, settings, origin, bodies and sketches

**Proposed change:** ROADMAP Phase 6 gains pin-slot, joint origin, joint limits, drive, motion link, rigid group, contact sets, the component command set (create, activate, ground, insert design with links), motion study and exploded-view animation; the solver line reworded (R9).

**Phase:** Phase 6

Rows (8, in the companion file): solidcraft-8, solidcraft-49, solidcraft-62, solidcraft-63, gaps-24, gaps-25, gaps-26, gaps-27.

### T25. Sheet metal and leather folding Phase 7

**Checked:** ROADMAP.md Phase 7 (167-171): flange, bend, unfold, flat pattern with K-factor and bend tables, leather fold preview from fold lines to 3D with thickness, developable flattening, shoe-last prototype; tests flat length within 0.05 mm and fold-then-flatten within 0.1 mm. Missing against SolidCraft's 12 sheet.* commands (docs/research/solidcraft-command-list.md 210): hem, refold, perforate, rules, convert to sheet metal. Phase 3 line 86 has fold and skive-zone line roles: which phase owns the fold and edge preview and are skive and fold allowance parametric? The Sheet Metal tab exists empty (jjc…

**Repo today (Differs):** ROADMAP 167-171 plans flange, bend, unfold, flat pattern with K-factor and bend tables, leather fold preview to 3D with thickness, flattening, shoe-last prototype; tests flat length 0.05 mm, round trip 0.1 mm. Phase 3 line 88 has fold and skive-zone line roles; line 89 makes only seam and stitch allowance parametric. The Sheet Metal tab is registered empty (shell 38, test_regions 152). Hem, refold, perforate, rules, convert appear only in gaps.md rows 143-147 and blueprint 127-129; B9 names the borrow. **The second reader's corrections:** Missed: docs/research/capability-blueprint.md 60/73 places 'Fold/edge preview (skive, fold allowance)' P2 under its Phase 3 Leather, while ROADMAP 168 puts the leather fold preview in Phase 7 and ROADMAP 89 makes only seam and stitch allowance parametric; native-code-architecture.md 140 puts fold preview in a leather pack. So fold/edge-preview ownership is split across sources, not merely unstated. Command-list sheet.* ids sit at 214-225, not 210-222 (210 is the heading).

**Evidence (re-opened):**
- ROADMAP.md:167-171: Phase 7 flange, bend, unfold, flat pattern with K-factor and bend tables; leather fold preview from fold lines to 3D with material thickness; developable flattening; shoe-last prototype; tests 0.05 mm and 0.1 mm; no hem, refold, perforate,…
- ROADMAP.md:88-89: Phase 3 line roles 'cut, stitch, fold, skive zone, grain arrow, notch, punch, label'; only 'Seam and stitch allowance as a parametric offset'
- jjcad/plugins/shell/__init__.py:38: ('sheet_metal', 'Sheet Metal', 3) in DESIGN_TABS; the only sheet_metal/flange/flat_pattern/k_factor hit in jjcad, tests, tools besides tests/ui/test_regions.py:154; grep fold/unfold/hem/skive/refold/perforat over jjcad empty
- tests/ui/test_regions.py::test_toolbar_shows_design_tabs (152-159): asserts tab_ids ['solid','surface','mesh','sheet_metal','utilities'] and labels
- docs/kb/02-ui-map.md:186: 'Sheet Metal tab (sheet_metal, Design): no panels yet.'

**Proposed change:** ROADMAP Phase 7 gains hem, refold, a rules library and convert-to-sheet-metal; Phase 3 makes the fold and skive allowances parametric offsets like the seam allowance; the 3D fold preview stays Phase 7 (R5, R10; the reports' split is D21).

**Phase:** Phase 3 (allowances); Phase 7

Rows (4, in the companion file): blueprint-1-41, solidcraft-9, solidcraft-34, solidcraft-60.

### T26. 'Not Fusion: Dwayne decides' list for SolidCraft extras

**Checked:** Does a 'Not Fusion: Dwayne decides' list exist under docs/research/phase-2-closeout/ (only block-c-inputs.md is there; a grep for 'Not Fusion' hits docs/PHASE2-PLAN.md, chunk-6-dxf-svg-spec.md, fusion-parity-backlog.md, fusion-sketcher-reference.md, fusion-vs-solidcraft-gaps.md, scope-blender-electronics-cloud.md and phase-2-chunk-5.md as departure labels, not a list)? Confirm none of sketch chamfers (no sketch.chamfer id in jjcad/plugins/sketch/__init__.py), Trim Along Path (modify_tools.py has Trim, Extend, Break), Blend, Fair and Match surfaces, gear, rack, cam and screw joints, URDF expor…

**Repo today (Missing):** No such list: docs/research/phase-2-closeout/ holds only block-c-inputs.md; docs/specs has phase-2-chunk-6.md and phase-2-closeout.md (C1 only). gaps.md 46 and 359 refer to the list as a close-out deliverable; the other 'Not Fusion' hits are departure labels. No sketch chamfer id, no Trim Along Path (modify_tools has Fillet, Trim, Extend, Break), no journal in commands.py; none of the nine is in ROADMAP, specs or backlog (one false hit, P28's 'frames'). **The second reader's corrections:** Minor: the 'no hit in ROADMAP 84-231' claim is loose; ROADMAP.md:113 (Phase 4) lists a solid 'chamfer', so it holds only for sketch chamfers; docs/specs/phase-2-chunk-6.md:486 'Control Point Frame' is a false hit for frames. A 'Dwayne decides' grep over docs, ROADMAP.md and STATUS.md finds no list anywhere (only gaps.md 359 and unrelated decision text). Verdict Missing stands.

**Evidence (re-opened):**
- docs/research/phase-2-closeout/ listing: only block-c-inputs.md; its lines 19-20 name gaps.md section 20 and the scope doc as inputs, no 'Not Fusion' text
- docs/specs/ listing: phase-2-chunk-6.md and phase-2-closeout.md; phase-2-closeout.md headings 1-7 hold only item C1
- docs/research/fusion-vs-solidcraft-gaps.md:46: Sketch chamfers 'not planned (not Fusion; close-out "Not Fusion" list)'
- docs/research/fusion-vs-solidcraft-gaps.md:359: 'these go to the close-out's "Not Fusion: Dwayne decides" list, not into the plan by default' naming sketch chamfers, Trim Along Path, Blend/Fair/Match, gear/rack/cam/screw joints, URDF, perforate, frames, crash…
- docs/research/fusion-vs-solidcraft-gaps.md:22,42,113,147,175,311,423: Rounded Rectangle '(not Fusion)'; Trim Along Path 'not Fusion'; Boundary/Blend/Match/Fair 'not planned'; Perforate 'not planned'; URDF 'not planned'; crash recovery with replay 'not planned…

**Proposed change:** A 'Not Fusion: Dwayne decides' list in ROADMAP's Out-of-scope section (R19): sketch chamfers, Rounded Rectangle, Trim Along Path, Blend, Fair and Match surfaces, gear, rack, cam and screw joints, URDF export, perforate, frames and weldments, crash replay; default not planned; any row Dwayne wants becomes a backlog row.

**Phase:** Dwayne decides (R19)

Rows (9, in the companion file): gaps-35, gaps-36, gaps-37, gaps-38, gaps-39, gaps-40, gaps-41, gaps-42, gaps-58.

### T27. Drawings Phase 8: GD&T frames, automation

**Checked:** ROADMAP.md Phase 8 line 174 lists sheets and title blocks, base, projected, section and detail views, dimensions and notes, parts list, PDF and DXF export; is there any tolerance frame (GD&T or PMI) or automatic view, dimension and note placement item (none; docs/research/capability-blueprint.md Phase 6 Drawings at line 111 is where 'later' is said)? Expected: Missing; nothing to borrow from SolidCraft, which has no drawings.

**Repo today (Missing):** ROADMAP 173-177 lists sheets, title blocks, base/projected/section/detail views, dimensions, notes, parts list, PDF and DXF; no tolerance frame or automatic placement item. gaps.md 195, 199, 200 mark GD&T, Drawing Automation and PMI 'later'; the blueprint itself rates automated views P1 (114) and GD&T P2 (115). SolidCraft has no drawings (gaps 191; no drawings section in its command list). Grep of ROADMAP, specs, backlog, STATUS for GD&T, PMI, Drawing Automation: nothing. **The second reader's corrections:** none; also fusion-parity-backlog.md has no row containing 'drawing' at all (grep -i drawing empty), so the backlog does not hold these either.

**Evidence (re-opened):**
- ROADMAP.md:173-177: Phase 8 sheets and title blocks; base, projected, section, detail views; dimensions and notes; parts list; PDF and DXF; tests visible-edge counts and PDF scale; no GD&T, PMI, tolerance frame or automatic placement
- docs/research/capability-blueprint.md:111-120: Phase 6 Drawings; 114 'Automated base/projected views + dimensions / Fusion Drawing Automation ... / C (OCCT HLR) / P1'; 115 'ASME Y14.5 / ISO GD&T frames, datums / ... / P2'; 118 MBD/PMI 'P3'; 120 AI hooks 'make…
- docs/research/fusion-vs-solidcraft-gaps.md:187-200: section 10; 191 SolidCraft 'planned (M11 deferred; RFC #860 ...)', 192-200 'lacks'; 195 GD&T 'later (blueprint Phase 6 P2)'; 199 Drawing Automation 'later (blueprint Phase 6 AI hook)'; 200 PMI 'later (bluepr…
- docs/research/fusion-vs-solidcraft-gaps.md:351: gap 6 'Drawing GD&T/PMI and Drawing Automation ... tolerance frames and AI placement are "later". (SolidCraft: no drawings at all.)'
- docs/research/solidcraft-command-list.md:11-592 headings: no Drawings section (Sketch, Solid modelling, Surfaces, Construction, Sheet metal, Plastic, Components, Assembly joints, Configurations, Timeline, Inspect, Files, Documents, Edit, dotted namespaces); l…

**Proposed change:** ROADMAP Phase 8 gains a GD&T feature-control-frame and datum item (ASME Y14.5 and ISO) and automatic view and dimension placement on OCCT's hidden-line removal, each with a test and a pass criterion (R11).

**Phase:** Phase 8

Rows (3, in the companion file): solidcraft-12, gaps-18, gaps-19.

### T28. Surfaces Phase 10: analyses, surface fillet, checklist

**Checked:** ROADMAP.md Phase 10 line 199 (patch, loft, offset, trim, extend, stitch, thicken; remesh and reduce; mesh to solid for simple meshes): no zebra, draft, curvature-map or continuity analysis and no surface fillet (grep docs/specs for 'surface fillet' returns nothing); the Surface tab exists empty (jjcad/plugins/shell/__init__.py 36). Against the 19 surface.* commands (docs/research/solidcraft-command-list.md 162), which have no ROADMAP line? Expected: Missing.

**Repo today (Missing):** ROADMAP 199 plans patch, loft, offset, trim, extend, stitch, thicken; remesh, reduce, mesh to solid. No analysis (zebra, draft, curvature, continuity) and no surface fillet anywhere in ROADMAP, specs or backlog; the Surface tab is registered empty (shell 36; KB 02-ui-map 182; test_regions 152). Of SolidCraft's 19 surface.* commands, 12 lack a ROADMAP line: blend, boundary, extrude, fair, fillet, match, reverse normal, revolve, ruled, sweep, unstitch, untrim. gaps.md 98, 107-115 and 353 flag them. **The second reader's corrections:** gaps.md gap 9 ('Surface analysis and surface fillet ... Phase 10 lists construction tools only') is line 354, not 353 (353 is gap 8, assembly motion). Everything else held; the 7-with/12-without split of the 19 surface.* ids against ROADMAP 199 checks out (untrim counted as unplaced since gaps 109 plans only trim/extend).

**Evidence (re-opened):**
- ROADMAP.md:198-200: Phase 10 'patch, loft, offset, trim, extend, and stitch surfaces; thicken; mesh remesh and reduce; mesh to solid for simple meshes'; pass criterion stitched closed surfaces become valid solids; no analyses, surface fillet or checklist test
- jjcad/plugins/shell/__init__.py:36: ('surface', 'Surface', 1) in DESIGN_TABS; the only 'surface' hit in the shell plugin; grep '"surface\.' over jjcad empty
- docs/kb/02-ui-map.md:182: 'Surface tab (surface, Design): no panels yet.'
- tests/ui/test_regions.py::test_toolbar_shows_design_tabs (152-159): the tab's presence and label are the only tested surface behaviour
- docs/research/solidcraft-command-list.md:166-184: 19 surface.* ids; extend 168, loft 172, offset 174, patch 175, stitch 179, thicken 181, trim 182 match a ROADMAP 199 word; blend 166, boundary 167, extrude 169, fair 170, fillet 171 (planned #769), match 173,…

**Proposed change:** ROADMAP Phase 10 gains zebra, draft, curvature-map and continuity analyses, surface fillet, ruled, surface extrude, revolve and sweep, reverse normal, unstitch and untrim, and a surface checklist test; Blend, Fair, Match and Boundary go to the Not Fusion list (R13, R19).

**Phase:** Phase 10

Rows (4, in the companion file): solidcraft-15, solidcraft-58, gaps-28, gaps-29.

### T29. Blender bridge (Phase 12) and Form via SubD

**Checked:** ROADMAP.md Phase 12 (206-214) still describes file hand-offs (export mesh with materials, open in Blender; mesh out, mesh back in as a body) with a one-click pass criterion, line 229 keeps Fusion's T-spline Form workspace Out of scope, and Phase 10 (198-200) has no native SubD option; the charter records S1 (section 4) and docs/research/fusion-vs-solidcraft-gaps.md rows 121-123, 135, 207-209, 217-219 already read 'planned: Phase 12 ... (S1)'; jjcad/companions/__init__.py is one docstring line; no blender or bpy anywhere (grep empty; pyproject.toml 10-27); mesh import and export are ROADMAP li…

**Repo today (Differs):** Charter 24 records S1 (Blender companion with a live bridge); gaps.md 121-123, 135, 207-209, 217-219 read 'planned: Phase 12 ... (S1)', 208 naming Qt Quick 3D, Mitsuba, LuxCore. ROADMAP 206-214 still has file hand-offs with a one-click pass criterion, 229 keeps Form out of scope, Phase 10 has no SubD. scope doc 32-40 holds option (b) (optional MCP), turntables, preview render, 'for Block C to confirm'. companions is one docstring; no blender or bpy in code or pyproject. **The second reader's corrections:** none of substance; capability-blueprint.md:301 also cites the Blender MCP community (auth lesson for our own MCP), another security-only mention. The expected three-way reading (charter and gaps Covered, ROADMAP Differs, code Missing) collapses to Differs: the decision is recorded, ROADMAP 206-214 and 229 still contradict it, and no code exists.

**Evidence (re-opened):**
- ROADMAP.md:206-214: Phase 12 table; 209 'Export mesh with materials, open in Blender'; 210 'Round trip: mesh out, mesh back in as a body'; 214 'each handoff completes with one click'
- ROADMAP.md:229: Out of scope 'Fusion's T-spline Form workspace (Blender covers organic shapes)'; ROADMAP 198-200 Phase 10 has no SubD; grep subd/opensubdiv over ROADMAP, docs/specs, backlog, PHASE2-PLAN, STATUS empty
- docs/research/jjcad-charter.md:24: S1 (2026-10-25) Blender's abilities through Blender as a companion with a live bridge; no Blender inside JJ CAD
- docs/research/fusion-vs-solidcraft-gaps.md:121-123: Form rows 'planned: Phase 12 as SubD in Blender over the live bridge (decision S1 ...); native SubD on OpenSubdiv a Phase 10 option'; 123 'planned: Phase 10 (mesh and SubD to solid; S1)'
- docs/research/fusion-vs-solidcraft-gaps.md:135: mesh paint 'planned: Phase 12 (Blender sculpt over the bridge; S1)'

**Proposed change:** ROADMAP Phase 12 rewritten as the Blender bridge (an add-on giving Blender a JJ Organic workspace, a socket, send and pull, background renders and turntables, an optional MCP), native SubD on OpenSubdiv as a Phase 10 option, line 229 reworded (R15, R13).

**Phase:** Phase 12; Phase 10 (option)

Rows (13, in the companion file): native-29, gaps-8, scope-1, scope-2, scope-4, scope-5, scope-6, scope-7, scope-8, scope-9, scope-10, scope-12, scope-38.

### T30. KiCad electronics: Stage 1 and the 12a/b/c split

**Checked:** ROADMAP.md line 211 is the one KiCad row ('Import board STEP into an assembly; export enclosure outline to KiCad'), with no 12a, 12b, 12c split; the charter section 4 records S2; docs/research/fusion-vs-solidcraft-gaps.md 267-269 read 'planned: Phase 12a/12b/12c ... (S2)' with Signal Integrity not planned; grep kicad and Edge.Cuts over jjcad, tools and tests is empty (no S-expression writer; chunk 6's DXF writer jjcad/core/sketch/dxf_export.py on ezdxf is the nearest export path); STEP import exists (jjcad/kernel/step.py, jjcad/core/importers.py) and the assembly it lands in is Phase 6 (ROADM…

**Repo today (Differs):** Charter 25 records S2; gaps.md 267-269 read 'planned: Phase 12a/12b/12c ... (S2)', Signal Integrity not planned. ROADMAP 211 is still one KiCad row, no 12a/b/c split; Phase 6 assemblies at 160. No kicad, Edge.Cuts or S-expression writer in jjcad, tools or tests; the nearest export is chunk 6's ezdxf DXF writer (dxf_export.py 1-14); STEP import exists in a subprocess (step.py, importers.py). Library.io and IPC-2581 appear only in the scope doc 50, 53. block-c-inputs 35 lists the KiCad bridge pack. **The second reader's corrections:** none of substance; scope-blender-electronics-cloud.md:108 also lists Library.io and IPC-2581 as open questions ('not stated in the pages read'), the only other mention. The expected three-way reading collapses to Differs: S2 recorded in the charter and gaps.md, ROADMAP 211 still one row without 12a/b/c, no code.

**Evidence (re-opened):**
- ROADMAP.md:211: 'Electronics / KiCad / Import board STEP into an assembly; export enclosure outline to KiCad'; no 12a/12b/12c anywhere (grep \b12a\b/12b/12c over docs, ROADMAP, STATUS hits only gaps.md 268-269 and scope 80)
- ROADMAP.md:160-161: Phase 6 Assemblies (components and occurrences, joints, interference, BOM, exploded view); 214 one-click pass criterion
- docs/research/jjcad-charter.md:25: S2 (2026-10-25) electronics at Fusion level, KiCad as the engine behind a JJ CAD front door, three stages; no editors of our own
- docs/research/fusion-vs-solidcraft-gaps.md:267-269: 267 'planned: Phase 12c, KiCad as the engine behind a JJ CAD front door (... decision S2, 25 Oct 2026)'; 268 'planned: Phase 12a (outline and holes to the board file, STEP back) and 12b (live link over KiCad…
- docs/research/scope-blender-electronics-cloud.md:50,53,54,67,74-80: 50 Library.io in Fusion's set; 53 kicad-cli exports incl. IPC-2581, STEP, 'pcb render'; 54 'a thin writer of our own is the safer path'; 67 option (a); 75 Stage 1 Edge.Cuts and MountingHole_*…

**Proposed change:** ROADMAP Phase 12 splits the KiCad row into 12a (Edge.Cuts and mounting holes by a thin S-expression writer, the board STEP back, a render preview through kicad-cli), 12b and 12c, after Phase 6 (R15).

**Phase:** Phase 12a

Rows (10, in the companion file): blueprint-2-60, scope-14, scope-15, scope-16, scope-17, scope-31, scope-32, scope-39, scope-44, scope-45.

### T31. KiCad electronics: Stages 2 and 3 (12b, 12c)

**Checked:** Confirm nothing in jjcad talks to KiCad's IPC API, imports pcbnew, runs kicad-cli or any external command-line tool today (grep kicad empty; the only subprocess is the STEP worker, jjcad/core/importers.py 1-26; ROADMAP.md line 144 plans the slicer CLI); pyproject.toml has no kicad-python (a dependency decision); no out-of-sync or dirty marker in the timeline or browser beyond the session's dirty flag (jjcad/core/session.py 245-253; timeline.py 1-5); no wizard or multi-step dialog pattern beyond the right-dock command dialogs (docs/kb/02-ui-map.md section 10); no vendor-API, settings-with-keys…

**Repo today (Missing):** No code talks to KiCad: grep kicad over jjcad, tests, tools, pyproject.toml, STATUS.md, docs/decisions/queue.md and docs/kb hits only ROADMAP.md:211 (the Phase 12 companion row). The only subprocess is the STEP worker (importers.py); no QWizard, QSettings, QNetwork, socket, urllib or requests anywhere in jjcad. The session's dirty flag is the only out-of-sync state; the timeline marks only 'suppressed'. Dialogs are right-dock command dialogs. Phase 11 is stress analysis only. Stages 12a/12b/12c exist only in research records. **The second reader's corrections:** Scope doc S2 row is line 99, not 100 (100 is S3). ROADMAP.md:211 is not the sole planning-file KiCad mention: docs/HANDOFF.md:28 lists KiCad among the companions. ROADMAP.md:144 is the slicer companion link; the slicer CLI test is line 148. Verdict Missing stands: no KiCad, IPC, pcbnew, kicad-cli, wizard, settings-with-keys or network code anywhere in jjcad.

**Evidence (re-opened):**
- ROADMAP.md:211: Phase 12 Electronics row, the only KiCad line in ROADMAP; 202-204: Phase 11 is Gmsh + CalculiX stress only
- jjcad/core/importers.py:1, 34, 113: the only subprocess in jjcad is the STEP worker (sys.executable -m jjcad --step-worker, rule 10)
- jjcad/kernel/step.py:1: 'STEP reading (no UI, no subprocess logic here)'
- pyproject.toml:10-27: dependencies cadquery-ocp, PySide6, planegcs, pyclipr, ezdxf, numpy, typing-extensions, pyparsing, fonttools; no kicad-python
- jjcad/core/session.py:245-252: mark_dirty/_mark_dirty, the one dirty flag, notified as 'dirty'; no out-of-sync marker

**Proposed change:** ROADMAP Phase 12b (kicad-python over KiCad's IPC API, a dependency decision at its planning; out-of-sync markers) and 12c (the electronics browser, a device library with vendor search, a new-board wizard, one-click fab outputs, SPICE and ERC through KiCad; never the SWIG module) (R15).

**Phase:** Phase 12b and 12c

Rows (12, in the companion file): scope-19, scope-20, scope-21, scope-22, scope-23, scope-24, scope-25, scope-26, scope-27, scope-28, scope-29, scope-30.

### T32. Cloud out of scope; Git versions; offline first

**Checked:** ROADMAP.md line 212 keeps 'Version history / Git / Hidden behind a Versions panel', line 230 'Cloud collaboration (local Git versions instead)', Phase 14 line 221 lists the Windows installer and auto-update; the charter section 4 records S1 to S3; docs/research/fusion-vs-solidcraft-gaps.md 275-276 and 281 record S3; no gitpython, dulwich or sync code (grep over jjcad; pyproject.toml 10-27); nothing is uploaded anywhere (jjcad/core/logging_setup.py 1-10). Is the Phase 12 Companion links table the only place S1 to S3 land, do Phases 11, 13 and 12 (202, 216, 209) hold the local substitutes for c…

**Repo today (Differs):** The scope records are in place: scope decisions S1 to S3 in the charter (lines 24-26), gaps.md section 17 (versions planned Phase 12 Git; collaboration and cloud compute not planned), the scope doc section 4, ROADMAP line 212 (Git behind a Versions panel) and line 230 (cloud collaboration out of scope). Phases 11, 13 and 12 hold the local substitutes. No gitpython, dulwich or sync code; nothing is uploaded. ROADMAP 221 says only 'auto-update'; nothing states it optional or offline-safe. No Versions panel code. **The second reader's corrections:** none on citations. The verdict splits: cloud-out and Git-versions records are Covered (ROADMAP 212, 230; charter 26; gaps 275-276, 281; scope doc 100); the Versions panel is Missing in code; auto-update's optional and offline-safe wording is Missing at ROADMAP 221 and docs/kb/01-architecture.md:427 (an extra place that repeats 'auto-update' unqualified). Differs stands as the composite.

**Evidence (re-opened):**
- ROADMAP.md:212, 230: 'Version history / Git / Hidden behind a Versions panel'; 'Cloud collaboration (local Git versions instead)' under Out of scope, so the Phase 12 table is not the only place
- ROADMAP.md:221: 'Windows installer; auto-update; file migrations' with no optional or offline qualifier
- ROADMAP.md:202, 209, 216: Phase 11 CalculiX, Phase 12 Blender rendering, Phase 13 topology optimization: the local substitutes for cloud compute
- docs/research/jjcad-charter.md:24-26, 43: S1 to S3 recorded; 'Installer and updates / Velopack (confirm at Phase 14)'
- docs/research/fusion-vs-solidcraft-gaps.md:275-277, 281: Versions planned Phase 12 (Git behind a Versions panel); collaboration not planned (S3); 'always offline'; cloud compute not planned

**Proposed change:** The scope records stand (scope decisions S1 to S3 of scope-blender-electronics-cloud.md in the charter's section 4, ROADMAP lines 212 and 230). ROADMAP Phase 14's auto-update line reads 'optional, user-started, works offline' (R17); the Versions panel keeps its Phase 12 row with a test (R15).

**Phase:** Phase 12; Phase 14

Rows (9, in the companion file): blueprint-1-66, gaps-34, scope-34, scope-35, scope-36, scope-37, scope-40, scope-41, known-gaps-5.

### T33. Nesting Phase 3: engine, hide zones, yield, quick nest

**Checked:** ROADMAP.md Phase 3 (84-108): line 90 'hide import from photo or scan, with quality zones and defect areas', line 91 'nesting with grain and rotation limits, defect avoidance, yield and cost report', tests 98-100 (no overlaps, inside the hide, none on a defect; yield regression), pass criterion 'zero overlaps'; the charter stack row 'Own no-fit-polygon + genetic algorithm nester (SVGnest method, MIT code only)' and its licensing note (also CLAUDE.md); pyproject.toml has no spyrrow or jagua-rs; pyclipr 0.1.8 pinned. Missing from Phase 3's text: part-in-part, a quick nest distinct from the full…

**Repo today (Differs):** ROADMAP Phase 3 lists hide import with quality zones and defect areas (line 93), nesting with grain and rotation limits, defect avoidance, yield and cost report (94), tests at 100-101 and the zero-overlaps criterion (105). The charter's stack row and CLAUDE.md fix an own NFP + GA nester on MIT SVGnest code; pyproject pins pyclipr 0.1.8 and no spyrrow or jagua-rs. Part-in-part, a quick nest, cost per part and stretch zones appear nowhere in ROADMAP. The spyrrow replacement (build-opt row) differs from the stack table. **The second reader's corrections:** none on citations. Missed: docs/research/fusion-vs-solidcraft-gaps.md:253 also records 'planned: Phase 3 (leather nesting, own NFP + GA)', a third place (with the charter row and CLAUDE.md:91) the engine decision would change; and no nesting code exists in jjcad, tests or tools (git grep nest empty).

**Evidence (re-opened):**
- ROADMAP.md:93-94: hide import with quality zones and defect areas; nesting with grain and rotation limits, defect avoidance, yield and cost report
- ROADMAP.md:100-101, 105: tests 'no overlaps, all pieces inside the hide, none on a defect', 'Yield regression'; pass criterion 'Zero overlaps in nesting output'
- grep -i 'part-in-part/quick nest/cost per/stretch' ROADMAP.md: empty (grain at 88, 94; yield at 94, 101)
- docs/research/jjcad-charter.md:27, 37, 45: 'A stack change is Dwayne's decision'; Nesting row 'Own no-fit-polygon + genetic algorithm nester (SVGnest method, MIT code only)'; licensing paragraph (deepnest-next is AGPL)
- CLAUDE.md:91: the same MIT-only nesting rule

**Proposed change:** ROADMAP Phase 3 gains part-in-part, a Quick Nest distinct from the full run, cost per part in the yield report, stretch zones and the nesting-engine test at Phase 3's start, reframed by section 9's finding: sparrow and spyrrow (MIT) solve strip packing only, so a hide with defect zones needs either the own NFP and genetic nester (the stack row) or jagua-rs's bin-packing engine (MPL-2.0) with an optimizer of our own through PyO3; spyrrow serves rectangular stock (R5, H3a, D5).

**Phase:** Phase 3

Rows (9, in the companion file): native-27, native-60, blueprint-1-32, blueprint-1-33, blueprint-1-36, blueprint-1-40, solidcraft-14, KG10, KG10.

### T34. Laser, knife, plotter: kerf, cut planner, previews

**Checked:** ROADMAP.md Phase 3 line 92 (layered DXF, SVG, HPGL, tiled 1:1 PDF with calibration square, clicker-die outlines; pass criterion line 106, square within 0.25 mm) and Phase 9 line 183 (laser and knife: lead-ins, tabs, cut ordering, oscillating-knife tangent control) and 186 (posts GRBL, LinuxCNC, Marlin, laser, knife): a grep for kerf, pierce, dwell, overcut, registration, Ruida, material library and time estimate over ROADMAP.md and docs/specs returns nothing. Is the sketch offset (jjcad/core/sketch/offset.py on pyclipr) reusable for a cut-layer kerf applied in the toolpath? Is the DXF import'…

**Repo today (Missing):** ROADMAP holds Phase 3's output list (layered DXF, SVG, HPGL, tiled 1:1 PDF with calibration square, clicker-die outlines; square within 0.25 mm) and Phase 9's one laser-and-knife line plus the posts list. Kerf, pierce, overcut, registration, Ruida, material library and time estimate appear nowhere in ROADMAP or docs/specs. The sketch Offset is a Sketch-model operation (analytic lines and arcs, pyclipr only for the self-crossing union), not a toolpath transform. DXF layers map only 'Construction' and One Sketch per Layer; SVG export writes chains in entity order with no path ordering. **The second reader's corrections:** offset.py ANALYTIC is line 71, not 72; the pyclipr union is _survivors at 551-561. gaps.md Cutting row is line 252, not 249. Blueprint's layers-as-operations and material-library pattern is line 75. Otherwise every citation holds and nothing further exists: no kerf, HPGL, laser, knife, plotter, GRBL or G-code term in jjcad, tests or tools. Missing stands.

**Evidence (re-opened):**
- ROADMAP.md:95, 106, 183, 186: 'Output: layered DXF, SVG, HPGL, tiled 1:1 PDF with calibration square, clicker-die outlines'; 'Printed calibration square within 0.25 mm'; 'Laser and knife cutting: lead-ins, tabs, cut ordering, oscillating-knife tangent control…
- grep -rn -i 'kerf/pierce/dwell/overcut/registration/ruida/material library/time estimate' ROADMAP.md docs/specs: empty
- jjcad/core/sketch/offset.py:1-32, 60, 71, 551-561: analytic offset (shifted lines, concentric arcs) writing Sketch entities; ANALYTIC = ('line', 'arc'); Clipper2 via pyclipr only decides which pieces of a self-crossing offset survive
- jjcad/core/sketch/dxf.py:24-26, 130-134: layer 'Construction' comes back as construction geometry (decision 167); block layer 0 takes the reference's layer; the only import-side layer semantics
- jjcad/plugins/sketch/insert_tools.py:1-17, 58-59, 97-112: Single Sketch / One Sketch per Layer and the layer tick list; sketch_features makes one sketch per ticked layer

**Proposed change:** Two homes: the thin lane inside Phase 3's last chunk (layered DXF and SVG with the line roles as named layers and a Send-to-LightBurn companion link; HPGL and DMPL for the Summa-class knife and plotter; registration marks) and the full lane as Phase 5.5 (kerf as a cut setting in the toolpath, the cut planner with time, pierce dwell, knife overcut and corner lift, material library, Ruida and grblHAL output) (R5, R8; section 5; Q1).

**Phase:** Phase 3 (thin lane); Phase 5.5 (full lane)

Rows (15, in the companion file): native-36, native-44, blueprint-1-34, blueprint-1-35, blueprint-1-37, blueprint-1-38, blueprint-1-39, blueprint-1-42, blueprint-2-47, blueprint-2-48, blueprint-2-49, blueprint-2-53, buildopt-6, buildopt-7, buildopt-21.

### T35. Machine connect, streaming, gantry, Phase 3.5 placement

**Checked:** ROADMAP.md has no Phase 3.5 (grep count 0) and no machine-connect, sender, streamer, G-code parser, resume-from-line, LOD or ganged-axis line (Phase 9, 179-192, lists posts only); the charter section 3 item 4 names 'machine connect' and decision 106's thin lane; docs/research/phase-2-closeout/block-c-inputs.md section 3 restates decision 106 (machines due about the end of January 2027) and section 2 item 12 lists Phase 3.5 and the packs; docs/specs/phase-2-closeout.md C1 (e) asks for the lane recommendation. Where would a pack list live (ROADMAP tier 3, line 7, 'Companion programs')? Expected…

**Repo today (Missing):** ROADMAP has no Phase 3.5 (the only '3.5'-like text is '2.5D' at line 188) and no sender, streamer, G-code parser, resume-from-line, level-of-detail or ganged-axis line; Phase 9 lists posts only. Tier 3 at line 7 covers separate companion programs, not add-on packs. The charter's build order item 4 names machine connect; block-c-inputs and the C1 spec ask the plan to place Phase 3.5, the packs and the lane. A planning placement, not a repo gap. **The second reader's corrections:** block-c-inputs decision 106 is line 51 (build order 50, the Phase 2.5 gate 52), not 49-50. Blueprint Large gantry row is line 365, not 364. The checker's ROADMAP grep hit at 161 is 'exploded' matching LOD, unrelated. Phase 3.5 and machine connect live only in research docs (build-opt 5, 37; blueprint 376; charter 20; block-c 35). Missing stands.

**Evidence (re-opened):**
- ROADMAP.md:3-7: three tiers; line 7 'Companion programs: separate free tools launched from the app'
- ROADMAP.md:186, 188, 206-214: posts GRBL, LinuxCNC, Marlin, laser, knife; '2.5D' the only 2.5/3.5 match (grep -c = 1); Phase 12 companion table
- grep -i 'machine connect/sender/stream/resume/\bLOD\b/level of detail/gang' ROADMAP.md: only 129, 134 (regeneration suite), unrelated
- docs/research/jjcad-charter.md:20: build order item 4 'Laser, knife and plotter output with machine connect, and CNC (CAM)'; machines within about three months of 2026-10-29; thin lane proposal; Dwayne decides
- docs/research/phase-2-closeout/block-c-inputs.md:35, 50-51: item 12 'Phase 3.5 machine connect and streaming; the packs (...)'; build order; decision 106 with 'the end of January 2027'

**Proposed change:** ROADMAP gains a build-order section (R2) and Phase 5.5 'Laser, knife and plotter output with machine connect' after Phase 5 (R8): the sender and streamer, resume from line, the G-code parser, level of detail for huge files, the 10 x 20 ft gantry's ganged auto-squared axes (grblHAL's $8, $347 to $349, section 9); the packs table (R18).

**Phase:** Phase 5.5

Rows (8, in the companion file): native-21, native-49, blueprint-2-50, KG12, buildopt-2, buildopt-4, buildopt-8, KG12.

### T36. ROADMAP phase order and the missing Phase 2.5

**Checked:** ROADMAP.md runs Phase 2 Sketcher (57) straight to Stage B Phase 3 Leather (84), Phase 4 (110), Phase 5 (139), Phases 6-9 (160-192) and Stage D 10-14 (198-224) with no Phase 2.5 or 2.5b heading (grep count 0) and no node editor or visual scripting; the charter section 3 build order (Phase 2 close, Phase 2.5 engine foundations, leather, solids, printing, then laser, knife and CAM) and ROADMAP's three tiers (3-7) and gate rule (9); block-c-inputs.md section 3 says Phase 2.5 gates Phase 3 with blueprint 4.6's six items; docs/specs/phase-2-closeout.md lists only C1 and asks for Phase 2.5 in ROADMA…

**Repo today (Differs):** ROADMAP's three tiers (lines 3-7) and gate rule (9) stand, but its line 9 still names Dwayne's hands-on check (superseded by decisions 181 and 186). Phases run 2 (57) to 3 (84), 4 (110), 5 (139), 6-9 (160-192), 10-14 (198-224) with no Phase 2.5 or 2.5b heading, no node editor or visual scripting; the file has one commit since P0. The charter puts laser/knife/plotter with machine connect and CAM fourth; ROADMAP puts CAM at Phase 9 after assemblies, sheet metal and drawings and holds no packs. No Phase 2 chunk spec cites the blueprint. **The second reader's corrections:** block-c-inputs 'Phase 2.5 gates Phase 3' is line 52, not 49-50. Blueprint Phase 2.5 table rows run 47-54, so '43-53' cuts the eighth row. ROADMAP has one commit in total (its creation), not 'one since P0'. Missed: 'Phase 2.5' is named in 26 files (CLAUDE.md:50, STATUS.md:36/69/70/81, PHASE2-PLAN.md:580, queue.md:15 Q3, gaps.md:257) but never in ROADMAP.md. Differs stands.

**Evidence (re-opened):**
- ROADMAP.md:3-7, 9: three tiers; gate rule '... and Dwayne has completed its hands-on check'
- ROADMAP.md:57, 82-84, 110, 139, 158-192, 196-224: Phase 2, Stage B Phase 3, Phase 4, Phase 5, Stage C Phases 6-9 (CAM at 179), Stage D Phases 10-14
- grep -E '2\.5/3\.5' ROADMAP.md: only 188 '2.5D'; grep -i 'node editor/visual scripting' ROADMAP.md: empty
- git log --oneline -- ROADMAP.md: one commit, 08513d3 'P0: add project rules and phased roadmap'
- docs/research/jjcad-charter.md:16-21: build order: Phase 2 close then Phase 2.5 engine foundations; leather; full 3D solids then 3D printing (106); laser, knife and plotter with machine connect, and CAM, fourth

**Proposed change:** ROADMAP gains the build order (R2), Phase 2.5 after Phase 2 (R3), the gate rule's superseding note (R1), the packs table (R18); blueprint 2.5b is folded into Phase 2.5 and Phase 3's add-on (D8); visual scripting is a pack after Phase 4 (R18).

**Phase:** Applied by the next session

Rows (9, in the companion file): native-70, native-76, native-90, blueprint-1-1, blueprint-1-2, blueprint-2-55, blueprint-2-58, buildopt-1, known-gaps-2.

### T37. CAM: toolpath format, backplot, editing, arc fitting

**Checked:** ROADMAP.md Phase 9 (179-192): 2D ops line 182, laser and knife 183, 3D 184, simulation 185, posts 186, method 'start with 2.5D. No G-code is released unless the simulation and gouge check pass' (188), tests 'golden G-code per post' (190): is there any editable toolpath format, backplot with step-through, toolpath editing, G-code import, arc fitting with a per-machine tolerance, a preview-equals-post rule, operation templates, or a statement that CAM lives inside the .jjcad document (grep toolpath over jjcad is empty; numpy is pinned; jjcad/kernel/bspline2d.py's polyline_within is the one tole…

**Repo today (Missing):** ROADMAP.md Phase 9 (179-192) lists 2D ops, laser/knife, OpenCAMLib 3D, stock simulation, posts, the 2.5D-first method and golden G-code tests; no toolpath format, backplot, editing, G-code import, arc fitting, preview-equals-post rule, templates or CAM-in-.jjcad statement. grep toolpath/gcode/machine over jjcad is empty. CLIPPER_SCALE is a fixed module constant. bspline2d.polyline_within is the only tolerance-fitting precedent. The charter wants toolpaths seen and edited before they run; the gaps doc marks toolpath edit 'not listed'. **The second reader's corrections:** Verdict stands; three citations off. fusion-vs-solidcraft-gaps.md: the Toolpath edit 'not listed' row is line 260 (259 is Manufacturing templates); section 20 items 2-3 are lines 347-348 (344 is the intro sentence). capability-blueprint.md: 'Simulation uses the same toolpath data that gets posted' is line 360 (the CNC row; 362 is Laser). Everything else held; grep of toolpath, gcode, g-code, backplot, arc-fit, post-processor and machine over jjcad/*.py is empty.

**Evidence (re-opened):**
- ROADMAP.md:179-192: Phase 9 features 181-186, method 188 (2.5D first, no G-code without simulation and gouge check), tests 190, pass 191; no toolpath format, backplot, edit, G-code import, arc fit, templates or CAM-in-.jjcad
- jjcad/core/sketch/offset.py:67: CLIPPER_SCALE = 10**6 module constant; line 558: clipper.scaleFactor = CLIPPER_SCALE, no per-job parameter
- tools/spikes/sketch_offset.py:11-15: question 2, Clipper2 scale chosen once to keep 1e-6 mm
- jjcad/kernel/bspline2d.py:166: def polyline_within(curve, tolerance), the one tolerance-driven polyline fitting; docs/kb/01-architecture.md:248 is its module-map row
- pyproject.toml:23: numpy==2.5.4 pinned (arrived with ezdxf, decision 159, lines 20-22)

**Proposed change:** ROADMAP Phase 5.5 and Phase 9 gain one editable toolpath format inside the .jjcad document (moves with operation, tool, feed, power, knife angle and lift flags; true arcs), backplot with step-through, edit tools that re-post, G-code import into the format, arc fitting at a per-machine tolerance (off for HPGL), the preview-equals-post rule, operation templates; Clipper2's scale a per-job parameter (R8, R12).

**Phase:** Phase 5.5 (format); Phase 9

Rows (15, in the companion file): native-10, native-17, native-39, native-40, native-41, native-47, native-48, native-72, blueprint-1-11, blueprint-1-68, blueprint-2-45, blueprint-2-51, gaps-6, buildopt-5, KG11.

### T38. CAM: machine definitions, posts, shop library, checks

**Checked:** ROADMAP.md Phase 9 line 181 (setup, stock, work coordinate system, tool library) and 186 (posts GRBL, LinuxCNC, Marlin, laser, knife on a versioned post API), CLAUDE.md architecture rule 7 (versioned post-processor API) and the charter's CAM row (Python post-processors): is there any machine-definition file format (TOML or JSON with kinematics, travel, axes, arc support, feeds, dialect), a post-plus-machine package, grblHAL, FluidNC, Mach4, Masso, Klipper, Ruida or HPGL posts, a deterministic G-code check against machine limits, a tool and material wizard, or a shared materials, tools and mac…

**Repo today (Missing):** ROADMAP.md 181 names setup, stock, WCS and tool library; 186 names GRBL, LinuxCNC, Marlin, laser and knife posts on a versioned post API; CLAUDE.md rule 7 and the charter's CAM row say Python posts, versioned. No machine-definition format, post-plus-machine package, grblHAL/FluidNC/Mach4/Masso/Klipper/Ruida posts (HPGL appears only as a Phase 3 leather output, line 95), G-code limit check, tool-and-material wizard or shared library exists; grep machine over jjcad is empty; no data files. Per-machine tolerances have no home today. **The second reader's corrections:** Verdict stands; four citations off. capability-blueprint.md: machine definitions row is line 50, post package 51, Add-on manifest 52; the Shop library pack is line 377 (378 is Inspection). native-code-architecture.md: the machine and post-processor layer is line 74, not 70-72. 01-architecture.md:312 is about chunk 6 changing no schema; preferences.json and layout.json are the module-map rows 51 and 157, the app data folder line 318. Missed: ROADMAP.md has no Phase 2.5 heading (grep '2.5' finds…

**Evidence (re-opened):**
- ROADMAP.md:181: setup, stock, WCS, tool library; 186: posts GRBL, LinuxCNC, Marlin, laser, knife on a versioned post API; 95: HPGL only as a Phase 3 leather output; no 'machine' or 'Phase 2.5' line anywhere in the file
- CLAUDE.md:55: architecture rule 7, versioned plugin and post-processor APIs, deprecate one major version
- docs/research/jjcad-charter.md:38: CAM row 'Clipper2 for 2D, OpenCAMLib for 3D, Python post-processors'; line 20: laser, knife, plotter with machine connect and CNC expected within about three months (2026-10-29)
- docs/research/capability-blueprint.md:50: machine definitions with kinematics and limits (Phase 2.5 P1); 51: post as script plus bundled package; 377: Pack: Shop library (materials, tools, feeds, machine profiles)
- docs/research/native-code-architecture.md:74: machine definition (TOML/JSON: kinematics, travel, axes, units, arc support, feeds, dialect), starter posts GRBL/grblHAL/FluidNC, LinuxCNC, Mach4, Masso, Marlin/Klipper, Ruida, HPGL

**Proposed change:** ROADMAP Phase 5.5 gains the machine-definition file (TOML or JSON: kinematics, travel, axes, arc support, feeds, dialect, per-machine tolerances) and the post-plus-machine package, starter posts GRBL, grblHAL, Ruida, HPGL and DMPL; Phase 9 adds LinuxCNC, Mach4 and Masso posts (their dialect documents named in section 9), a deterministic G-code limit check and the shop library pack (R8, R12, R18; D2 moves these out of the blueprint's Phase 2.5).

**Phase:** Phase 5.5; Phase 9

Rows (9, in the companion file): native-11, native-34, native-35, native-88, blueprint-1-25, blueprint-1-26, blueprint-2-29, blueprint-2-54, blueprint-2-56.

### T39. CAM: simulation, strategies, rest machining, multi-axis

**Checked:** ROADMAP.md Phase 9 line 182 (face, contour, pocket, drill, engrave, 2D adaptive clearing), 184 (parallel and waterline finishing through OpenCAMLib), 185 (stock-removal simulation), tests 190 (gouge check, simulated removal volume): absent are slot, trace, thread, bore, circular and 2D chamfer; the 3D set (pocket, contour, ramp, horizontal, pencil, scallop, spiral, radial, morph, flat); rest machining; feature recognition; holder, shank and fixture collision; a tri-dexel or any simulation method; lathe and 4/5-axis (Phase 10, 198, is Surfaces and mesh, not lathe); a scanned mesh as CAM input.…

**Repo today (Missing):** ROADMAP.md Phase 9 names six 2D strategies (182), parallel and waterline via OpenCAMLib (184), stock-removal simulation (185), gouge check and removal-volume tests (190); Phase 10 (198-200) is surfaces and mesh. Nothing names slot, trace, thread, bore, circular, 2D chamfer, the 3D set, rest machining, feature recognition, holder/shank/fixture collision, a simulation method, lathe, 4/5-axis or scanned-mesh CAM input. OpenCAMLib is not in pyproject.toml. The gaps doc marks these rows 'not listed', 'later' or 'not planned'; SolidCraft has no CAM. **The second reader's corrections:** Verdict stands; citations off in two files. fusion-vs-solidcraft-gaps.md: rest machining 'later' is line 256 (255 is toolpath simulation), feature recognition 'not planned' is 261 (260 is toolpath edit), section 20 items 2-3 are 347-348. native-code-architecture.md: section D items 4-5 (tri-dexel, holder/shank/fixture collision) are lines 85-86, not 88-89. Lines 247, 249, 40-43 and the rest held.

**Evidence (re-opened):**
- ROADMAP.md:182: six 2D strategies; 184: parallel and waterline through OpenCAMLib; 185: stock-removal simulation; 190: gouge check and removal volume tests; 198-200: Phase 10 is surfaces and mesh, no lathe or multi-axis phase
- docs/kb/01-architecture.md:408: 'OpenCAMLib, Manifold, lib3mf, Gmsh, CalculiX and Velopack are not dependencies yet'
- pyproject.toml:10-27: runtime dependencies, no opencamlib
- docs/research/fusion-vs-solidcraft-gaps.md:247: 2D set 'slot/trace/thread/bore/circular/chamfer not listed'; 249: 3D set 'the rest not listed'; 256: rest machining 'later'; 261: feature recognition 'not planned'; 337: Manufacture (CAM) 17 rows, SolidCraft sho…
- docs/research/capability-blueprint.md:157-159: 3D finishing, rest machining, dexel stock simulation rows; 170-176: Phase 10 multi-axis and lathe rows

**Proposed change:** ROADMAP Phase 9 gains the wider 2D set (slot, trace, thread, bore, circular, 2D chamfer), the 3D set beyond parallel and waterline, rest machining, feature recognition later, tri-dexel stock simulation with holder, shank and fixture collision, mesh as CAM input; a Phase 9b for lathe and 4- and 5-axis; OpenCAMLib as a dependency decision at Phase 9's planning (R12).

**Phase:** Phase 9; Phase 9b

Rows (14, in the companion file): native-18, native-19, native-20, native-42, native-43, native-58, native-73, native-75, blueprint-2-46, solidcraft-13, gaps-3, gaps-4, gaps-5, gaps-7.

### T40. 3D printing Phase 5: slicer, 3MF, resin, preview

**Checked:** ROADMAP.md Phase 5 (139-156): 3MF and STL export with resolution settings (141), checks (142), mesh import and repair with Manifold booleans (143), companion link to PrusaSlicer or OrcaSlicer with a chosen profile (144), test 'slicer command-line run produces G-code without errors' (147), pass 'exported 3MF slices cleanly' (151): is 3MF named as the default hand-off over STL, is the slicer stated as a subprocess, is there any resin or SLA step (hollow, drains, supports), a layer or G-code preview, time and filament readouts, plates as projects, or a single 'Make it' entry shared with the lase…

**Repo today (Differs):** ROADMAP.md Phase 5 (139-154) plans 3MF and STL export with resolution settings, printability checks, mesh import/repair with Manifold booleans, a companion link to PrusaSlicer or OrcaSlicer with a profile, a slicer command-line test and '3MF slices cleanly'; the charter's row names Manifold, lib3mf and the slicer command line. No code exists (meshes.py mentions 3MF only as the benchmark's stand-in); lib3mf and manifold3d are not pinned. Nothing names 3MF as the default, resin/SLA steps, a layer or G-code preview, time/filament readouts, plates, or a 'Make it' entry. **The second reader's corrections:** Verdict stands (Phase 5 exists and plans the slicer link, Manifold and 3MF, but names no default format, subprocess, resin, preview, readouts, plates or 'Make it'). One citation off: native-code-architecture.md FDM slicing as an external engine process is line 44 (45 is resin, 46 mesh booleans), so the range is 44-46, not 45-47. 'Command line' at charter 39 and ROADMAP 148 implies a subprocess without stating it.

**Evidence (re-opened):**
- ROADMAP.md:141: 3MF and STL export with resolution settings (neither the default); 143: mesh booleans with Manifold; 144: companion link to PrusaSlicer or OrcaSlicer with a profile; 148: slicer command-line run test; 152: 'Exported 3MF slices cleanly'
- docs/research/jjcad-charter.md:39: Mesh and 3D print row 'Manifold, lib3mf, PrusaSlicer/OrcaSlicer command line'
- pyproject.toml:10-27: no lib3mf or manifold3d pinned; docs/kb/01-architecture.md:408: Manifold and lib3mf not dependencies yet
- jjcad/kernel/meshes.py:6: 3MF named only as what the benchmark terrain stands in for; grep 3mf, slicer, resin, sla over jjcad/*.py finds nothing else
- docs/research/capability-blueprint.md:140: auto-arrange, multi-plate, 3MF project; 142: resin hollowing, drains, supports; 143: 3MF export via lib3mf; 358: '3MF, not STL, as the default handoff'; 261: 'Click Make it' with time and filament

**Proposed change:** ROADMAP Phase 5 gains 3MF as the default hand-off, the slicer run as a subprocess, a resin step (hollow, drains, supports), a layer and G-code preview with time and filament readouts, plates as projects and one 'Make it' entry shared with the output lane (R7).

**Phase:** Phase 5

Rows (8, in the companion file): native-22, native-23, native-45, native-74, blueprint-1-74, blueprint-2-43, blueprint-2-44, blueprint-2-52.

### T41. Scan-to-part pipeline, scanner adapters, import formats

**Checked:** ROADMAP.md has no scan phase or pack: Phase 3 line 90 'hide import from photo or scan' and Phase 10 line 199 'mesh to solid for simple meshes' are the only related lines; jjcad/core/importers.py handles STEP only (1-26) while jjcad/kernel/step.py and step_worker.py read STEP for viewing and jjcad/core/sketch/dxf.py and svg.py read 2D files; PLY, E57, glTF, Open3D, COLMAP, Meshroom and RANSAC appear nowhere in the charter's stack (section 4) or ROADMAP (Phase 4 line 120 lists STEP, IGES, STL, 3MF, OBJ import and export; no STEP write exists today); no scan metadata or measured-error field in t…

**Repo today (Missing):** No scan phase or pack: ROADMAP.md 93 ('hide import from photo or scan') and 199 ('mesh to solid for simple meshes') are the only related lines; Phase 4 line 120 lists STEP, IGES, STL, 3MF, OBJ import and export. Today jjcad/core/importers.py reads STEP only, in a subprocess; dxf.py and svg.py read 2D files; no STEP writer exists. PLY, E57, glTF, Open3D, COLMAP, Meshroom and RANSAC appear nowhere in the charter's stack or ROADMAP. The manifest holds schema_version, app version and settings, no scan metadata or measured-error field. **The second reader's corrections:** Verdict stands; two citations off. docs/kb/01-architecture.md:288 is the table separator; the manifest fields row is line 289. native-code-architecture.md: scanner input adapters (PLY, OBJ, STL, 3MF, E57) are line 75, not 73. Everything else held; grep for opencamlib, manifold3d, lib3mf, open3d, colmap, meshroom, ransac, e57, gltf, .ply outside docs/research finds only 01-architecture.md:408 and ROADMAP.md:184.

**Evidence (re-opened):**
- ROADMAP.md:93: 'Hide import from photo or scan'; 120: Phase 4 import and export STEP, IGES, STL, 3MF, OBJ; 199: 'mesh to solid for simple meshes'; no scan phase or pack
- jjcad/core/importers.py:1-26: read_step_validated runs the STEP worker in a subprocess (rule 10), STEP only
- jjcad/kernel/step.py:1-14: STEPControl_Reader in the worker process; grep STEPControl_Writer, write_step over jjcad: empty
- jjcad/core/sketch/dxf.py:1-10: DXF read through ezdxf into an ImportedDrawing; jjcad/core/sketch/svg.py:24-31: own SVG parser on xml.etree, hostile-file refusals
- jjcad/core/fileformat.py:1-18: manifest.json holds schema_version, app version, settings; history.json, bodies, thumbnail; no scan metadata or measured-error field

**Proposed change:** A scan-to-part pack in ROADMAP's packs table (R18): adapters for PLY, OBJ, STL, 3MF and E57 with units and scale confidence, Open3D clean-up, Manifold repair, RANSAC primitive fitting, the measured error recorded in the manifest, the hide scan into the nesting container; Phase 4's import list widened to PLY and glTF (R6); Open3D and COLMAP are dependency decisions at the pack's planning.

**Phase:** Scan pack (after Phase 5); Phase 4 (imports)

Rows (10, in the companion file): native-25, native-26, native-37, native-50, native-54, native-55, native-56, native-59, native-87, solidcraft-10.

### T42. Add-on manifest, plugin loading, built-in import refactor

**Checked:** jjcad/core/plugins.py discovers built-in packages, the user folder and the jjcad.plugins entry-point group (1-11, 123-152) and checks only plugin.api_major against API_MAJOR (74-77): no manifest file, API version range, declared permissions, bundled wheels or load-time import check of a third-party plugin (decision 122, docs/status/phase-2-chunk-6-decisions.md 87; queue row Q3). jjcad/api/__init__.py is the semver'd public API (1.11.0 at 260; one-major deprecation at 196-197) and registers panels, regions and workspaces (390-428), so a bundled add-on could add a docked panel without jjcad.ui.…

**Repo today (Differs):** jjcad/core/plugins.py discovers built-ins, the user folder and the jjcad.plugins entry-point group (empty in pyproject.toml:90-91) and checks only plugin.api_major against API_MAJOR; jjcad/api/__init__.py is semver 1.11.0 with one-major deprecation and registers panels, regions and workspaces, so a bundled add-on can add a dock without jjcad.ui. No manifest, API range, permissions, bundled wheels or load-time import check (decision 122 defers it to Phase 2.5). Feature records carry type, name, suppressed, params only; an unknown type raises RegistryError, no placeholder. **The second reader's corrections:** Verdict stands; five citations off. 01-architecture.md: line 25 is blank, the 88-import-lines-in-24-files sentence is line 26; line 206 is Document.regenerate, the deserialize lookup citing stale document.py:254-256 is line 208; rule 7 is line 439 (438 is rule 6); section 16 item 3 is line 450 (449 is item 2). capability-blueprint.md: Add-on manifest is line 52 (53 is tool annotations). Missed nuance: registry.py:397 stores (feature_cls, owner), so the owner plugin is known at run time but neve…

**Evidence (re-opened):**
- jjcad/core/plugins.py:1-11: three sources (built-in, user folder, jjcad.plugins entry points); 74-77: the only version check, plugin.api_major != API_MAJOR refused; 124-152: discover_builtin, discover_user, discover_entry_points, load_all; 154-159: _try logs…
- jjcad/api/__init__.py:1-5: 'This is the only module plugins import. Built-in modules use it too'; 196-197: semver, deprecate one major version; 260-261: API_VERSION = '1.11.0', API_MAJOR = 1; 390 register_workspace, 393 register_toolbar_tab, 403 register_pane…
- pyproject.toml:90-91: [project.entry-points."jjcad.plugins"] declared with no entries (docs/kb/04-plugin-api.md:195 cites it as 91-92, stale by one)
- jjcad/core/document.py:111-117: Feature.serialize writes type, name, suppressed, params only; 297-308: Document.deserialize, 306-307 registry.feature_type(data['type']) per feature, no placeholder path
- jjcad/core/registry.py:400-406: feature_type raises RegistryError 'Unknown feature type ...; is the plugin that provides it loaded?'; 397: the registry keeps (feature_cls, owner) but the owner never reaches the file

**Proposed change:** Phase 2.5 item E12: the add-on manifest (id, version, API range, type, entry point, permissions, bundled wheels), the load-time import check of decision 122, an owner and version on feature records (a schema bump with its migration test) and a placeholder feature for an unknown type on open; the built-in plugins' direct imports measured and refactored where cheap, the rest recorded; the Add-on Manager stays Phase 14.

**Phase:** Phase 2.5; Phase 14 (manager)

Rows (12, in the companion file): native-13, native-38, native-61, native-62, native-64, blueprint-1-27, KG8, blueprint-2-39, blueprint-2-40, solidcraft-16, KG8, KG15.

### T43. MCP server: transport, auth, tools, scripting sandbox

**Checked:** A grep for mcp over jjcad is empty; no MCP SDK or HTTP client in pyproject.toml (10-27); ROADMAP.md and docs/kb/01-architecture.md have no mcp line; jjcad/core/preferences.py (schema 1, three sketch keys, 1-14 and 27-33) is the settings surface an on/off preference, a token file or a client allow-list would use; jjcad/core/importers.py's subprocess is the only pattern a sandboxed script worker could copy; ROADMAP.md line 221 plans running CadQuery and build123d scripts (the raw-exec risk to keep opt-in). The transport conflict (docs/research/capability-blueprint.md 4.2 line 292: Streamable HT…

**Repo today (Missing):** No MCP server, SDK, HTTP client or token file anywhere in jjcad, tools or tests (grep mcp over .py files hits only tools/handson/p2c6.py's 'research assistant' prose). pyproject.toml 10-27 pins nine runtime packages, none a network or MCP library. preferences.py is a schema-1 JSON file with three sketch booleans. importers.py's STEP worker (subprocess, 30-minute limit, rule 10) is the only sandboxed-worker pattern. The charter wants an MCP server (line 9); ROADMAP.md and 01-architecture.md never say mcp; ROADMAP 221 puts CadQuery/build123d scripts in Phase 14. **The second reader's corrections:** Every cited line holds. One prose slip in repo_today: grep -i mcp over *.py in jjcad, tools and tests is empty (no 'research assistant' hit in tools/handson/p2c6.py). The only mcp mentions outside docs/research are jjcad-charter.md:9; ROADMAP.md and docs/kb/01-architecture.md have none. Transport conflict (blueprint HTTP-first vs block-c item 13 stdio-first vs build-optimization 2026-07-28 spec) stands for the plan.

**Evidence (re-opened):**
- pyproject.toml:10-27: nine pinned runtime deps (cadquery-ocp, PySide6, planegcs, pyclipr, ezdxf, numpy, typing-extensions, pyparsing, fonttools); no MCP SDK, no HTTP client
- pyproject.toml:91-92: [project.entry-points."jjcad.plugins"] declared with no entries
- jjcad/core/preferences.py:1-12, 27-33: preferences.json, SCHEMA_VERSION 1, DEFAULTS of three sketch booleans; a missing key takes its default, no schema bump to add one
- jjcad/core/importers.py:1-26: read_step_validated runs kernel.step_worker via sys.executable -m jjcad --step-worker, DEFAULT_TIMEOUT_S 30 min, cancel kills the worker (rule 10)
- ROADMAP.md:220-223: Phase 14 features include 'running CadQuery and build123d scripts'; grep -i mcp over ROADMAP.md empty

**Proposed change:** Phase 2.5 item E8: a bundled MCP add-on over stdio running the core headless on a document (SolidCraft B1's 15 tools, batch all or nothing, annotations, a file allow-list, raw scripting off) on the official SDK 2.3.0 (MIT; Q3); Phase 3's bundled release adds the live-app transport (streamable HTTP at localhost, a per-session token) on the 2026-07-28 revision; long jobs by progress notifications until the SDK's Tasks extension lands (D1).

**Phase:** Phase 2.5 (stdio, headless); Phase 3 (live app)

Rows (6, in the companion file): blueprint-1-69, blueprint-2-7, blueprint-2-13, blueprint-2-14, solidcraft-11, buildopt-10.

### T44. In-app assistant: panel, modes, preview-accept, context

**Checked:** A grep for assistant over jjcad is empty and no product skills folder exists (.claude/skills/item-done is a method skill); could a bundled add-on add a docked chat panel through register_region and register_panel (jjcad/api/__init__.py 403-428) without importing jjcad.ui (api/ui.py is the Qt half)? What context can a non-UI caller read: Session.selection, workspace and sketch_selection (jjcad/core/session.py 154-187), Sketch.length_unit (model.py 516); no machine definition exists. Imported text (SVG <text>, DXF TEXT and MTEXT) is skipped and counted today (backlog P31 and P32; svg.py, dxf.py…

**Repo today (Missing):** No assistant code (grep assistant over jjcad .py empty), no product skills folder (.claude/skills holds only item-done, a method skill). A bundled add-on could dock a panel: register_region takes a slot from SLOTS (left_dock, right_dock, bottom_dock) and a factory(session, parent) returning any QWidget, through jjcad.api alone; jjcad/api/ui.py (the Qt half) imports jjcad.ui theme, icons and Region. A non-UI caller reads Session.mode, selection, workspace, sketch_selection, Sketch.length_unit, and state_dump (jjcad.state/1); no machine definition exists. SVG text and DXF TEXT/MTEXT are skipped and counted. ROADMAP Phase 3 lists nesting features only, no nest command or preview flag. **The second reader's corrections:** none. Strengthened: jjcad/ui/main_window.py _place (525-560) calls spec.factory(session, self) and wraps any QWidget in a QDockWidget with no Region isinstance check (dock_minimizes and dock_title_changed read by getattr), so a PySide6-only add-on can dock a panel through jjcad.api alone, importing jjcad.ui only if it uses jjcad.api.ui.

**Evidence (re-opened):**
- jjcad/api/__init__.py:403-404: register_panel(panel_id, label, tab, order)
- jjcad/api/__init__.py:422-426: register_region(region_id, slot, factory, label, order): 'slot is one of SLOTS; factory(session, parent) returns a widget'
- jjcad/api/__init__.py:205-258: jjcad.api imports only jjcad.core and jjcad.kernel; API_VERSION 1.11.0; state_dump re-exported from jjcad.core.state
- jjcad/core/registry.py:133-143: SLOTS = app_bar, workspace_selector, toolbar, left_dock, center, overlay_top_right, overlay_bottom, bottom_dock, right_dock
- jjcad/api/ui.py:1-5, 16-20: Qt-facing half 'import only from UI plugins'; imports jjcad.ui.theme, jjcad.ui.icons, jjcad.ui.region.Region

**Proposed change:** A bundled assistant add-on in Phase 3 to 4 (R5, R6): a right-dock panel with Ask, Do and Review modes, plan then preview transaction then Accept or Undo (on E3), clarify first, context auto-attached, imported text treated as data; product skills shipped with it (SolidCraft B11); its vendor adapters are T45's decision.

**Phase:** Phase 3 to 4

Rows (11, in the companion file): blueprint-1-43, blueprint-1-48, blueprint-1-60, blueprint-1-73, blueprint-2-15, blueprint-2-16, blueprint-2-18, blueprint-2-19, blueprint-2-31, blueprint-2-42, solidcraft-36.

### T45. Vendor adapters, keys, cost caps, model-parity suite

**Checked:** pyproject.toml dependencies (10-27) hold no AI SDK, HTTP client or keyring (grep keyring and credential over jjcad empty), so any vendor adapter or Windows Credential Manager binding is a dependency decision (invariant 3); the charter's stack table (section 4) lists no AI layer; jjcad/core/preferences.py is the settings surface for caps and per-mode model choice; a model-parity suite needing network or local models must fit tests/conftest.py's tier split (70-78: headless folders tests/unit, tests/golden, tests/regen), tools/gate.py LEVELS quick, screen, full (45) and the hosted headless job (…

**Repo today (Missing):** No AI SDK, HTTP client, keyring or credential code: pyproject.toml 10-27 pins nine runtime packages; grep keyring/credential/api_key over jjcad and tests is empty. The charter's stack table (section 4) has no AI or networking layer; a new dependency is Dwayne's (invariant 3). preferences.py is the settings surface (schema 1, three booleans, new keys need no bump). logging_setup.py writes a rotating local log and crash files, 'nothing is uploaded anywhere', with no secret-redaction. Tiers: tests/unit, tests/golden, tests/regen headless; gate LEVELS quick, screen, full; the hosted headless job installs .[dev] on windows-latest, the ui job only on hand-off commits. **The second reader's corrections:** none. grep keyring/credential/api_key over jjcad, tests, tools *.py is empty; grep for httpx, requests, anthropic, openai imports over jjcad is empty; logging_setup.py has no redact, secret or filter code.

**Evidence (re-opened):**
- pyproject.toml:10-27: runtime dependencies pinned exactly (decision 124): no AI SDK, no HTTP client, no keyring
- docs/research/jjcad-charter.md:27-42: 'A stack change is Dwayne's decision'; stack table Language through Installer, no AI or networking layer
- jjcad/core/preferences.py:1-12, 29-33: the only user-settings surface, schema 1, three booleans
- jjcad/core/logging_setup.py:1-8: rotating <app data>/logs/jjcad.log, crash files with traceback, versions and document path; 'Nothing is uploaded anywhere'; no redaction
- tests/conftest.py:71-77: is_ui_test: any module under tests/ui; headless folders tests/unit, tests/golden, tests/regen (tests/unit/test_tiers.py)

**Proposed change:** A stack decision at Phase 3's planning (H3c): which AI SDKs and a Windows Credential Manager binding, pinned exactly; then preferences keys for caps and per-mode model, a log redaction filter with a test, and a network-marked parity suite outside the headless tiers.

**Phase:** Phase 3 planning

Rows (8, in the companion file): blueprint-1-14, blueprint-2-20, blueprint-2-21, blueprint-2-23, blueprint-2-24, blueprint-2-25, blueprint-2-26, blueprint-2-30.

### T46. Sketch: AutoConstrain hook and fully-defined indicator

**Checked:** jjcad/core/sketch/solve.py SolveReport.fully_constrained and label() (61-74) put 'Fully constrained' or 'N degrees of freedom' in the status bar (docs/kb/02-ui-map.md section 8, the 'sketch' label) and jjcad/plugins/shell/browser.py (3-5) shows a padlock when fully constrained, so the indicator exists; jjcad/core/sketch/constraints.py BUILTIN_SPECS (302-327) holds 12 constraint kinds (horizontal_vertical, coincident, tangent, equal, parallel, perpendicular, fix, midpoint, concentric, collinear, curvature, symmetric; no polygon constraint command, no AutoConstrain); a grep for autoconstrain ov…

**Repo today (Differs):** The fully-defined indicator is Covered: SolveReport.fully_constrained and label() put 'Sketch1: Fully constrained' or 'N degrees of freedom' in the status bar, the Browser shows a padlock, tested in the acceptance test and chunk 1 tests. AutoConstrain is Missing: no suggestion hook in editor.py (grep suggest/infer/hook empty), BUILTIN_SPECS holds 12 constraint kinds with no polygon constraint command and no auto_constrain, no backlog row (P1-P38, F1-F7 silent), only research hits (blueprint 224, 349, 390; gaps row 40 'later'). Snap-time inference (snaps.py) writes constraints as a click lands, a different mechanism. The parameters table exists; CSV is P12. **The second reader's corrections:** Every citation holds; the verdict is a split: the fully-defined indicator is Covered (status label, padlock, two UI tests), AutoConstrain is Missing with no backlog row (grep auto.?constrain over jjcad, ROADMAP.md, the backlog and docs/kb empty; only gaps.md row 40 'later (blueprint: AI add-on)' and blueprint 224, 349, 390). No suggestion hook in editor.py.

**Evidence (re-opened):**
- jjcad/core/sketch/solve.py:41-54: SolveReport fields status, dof, conflicting, redundant, partially_redundant, degenerate, constrained, probe_complete
- jjcad/core/sketch/solve.py:60-74: fully_constrained = ok and dof == 0; label() gives 'Fully constrained', 'N degree(s) of freedom', 'Over-constrained: ...' or the degenerate message
- jjcad/plugins/shell/browser.py:3-5: Sketches folder shows a padlock when fully constrained, a quarter-circle when not
- tests/ui/sketch/test_phase2_acceptance.py::test_the_bracket_drawn_and_fully_dimensioned_in_the_window_reads_fully_constrained_with_the_padlock_in_under_50_ms (141; asserts 193-195): status label 'Sketch1: Fully constrained', locked icon differs from the free…
- tests/ui/sketch/test_sketch_chunk1.py:110, 463-471: empty sketch reads 'Sketch1: Fully constrained'; locked and free Browser icons differ; tooltips 'fully constrained' and '4 degrees'

**Proposed change:** The fully-defined indicator is built (status label, Browser padlock, two UI tests). AutoConstrain gets backlog row P39 (change K1) as an AI add-on later; Phase 2.5 item E1 leaves the seam: a command taking a proposed constraint set and applying it through editor.add_constraint with undo.

**Phase:** Later (add-on); Phase 2.5 (seam)

Rows (5, in the companion file): blueprint-1-47, blueprint-2-41, blueprint-2-63, solidcraft-5, gaps-50.

### T47. Sketch command parity: missing commands, stale cells

**Checked:** From jjcad/plugins/sketch/__init__.py's registrations (398-619) and docs/kb/03-command-reference-b.md sections 13-15, confirm which SolidCraft Sketch commands (docs/research/solidcraft-command-list.md 11-121) have no JJ CAD command: the three chamfers (no sketch.chamfer id, grep empty), conic, control-point spline and the project family (backlog P7, P8, F1, F2, F3, F6 open), and those with no row at all (Midpoint Line, Infinite Line, Blend Curve, Spun Profile, Trim Along Path, loose ends, copy, cut, paste, Rounded Rectangle, Insert Canvas and calibrate, decal, McMaster part). Confirm Insert D…

**Repo today (Differs):** The sketch plugin registers 44 command ids plus Insert DXF, Insert SVG, Export DXF, Export SVG and sketch.show_dimensions through module constants (sketch/__init__.py 576-601); items X4, X5, X7, X8 passed. No chamfer, conic, control-point spline, project family, Midpoint Line, Infinite Line, Blend Curve, Spun Profile, Trim Along Path, loose ends, copy/cut/paste, Rounded Rectangle, Polygon constraint, Centerline or AutoConstrain command. Gaps section 1 (42 rows) reads 14 open under its own rule; rows 51, 61 and 62 are stale (built by chunk 6), so 11 open today. ROADMAP Phase 4 names none of F1 to F6. **The second reader's corrections:** The count is wrong: the sketch plugin registers 85 command ids, not 44 plus five (headless PluginManager().load_all() count 85 owned by 'sketch'; docs/kb/03-command-reference-b.md section 15, generated, has 85 headings). Centerline has no command but is reachable as the palette's Linetype selector (jjcad/plugins/sketch/palette.py:4, 32; gaps row 48 built). 08-fusion-parity's chunk 6 BUILT line is 178-179. The recount (14 to 11 open) and every missing-command claim hold.

**Evidence (re-opened):**
- jjcad/plugins/sketch/__init__.py:407-631: register_command calls (56 call sites in 398-619, two in loops) yielding 85 sketch-owned ids; 576-601 Insert DXF, Insert SVG, Export DXF, Export SVG with dialogs, panels and file openers
- docs/kb/03-command-reference-b.md:159-...: section 15 'Every sketch command (generated)': 85 '#### Label (`id`)' headings, among them sketch.insert_dxf, sketch.insert_svg, sketch.export_dxf, sketch.export_svg; no chamfer, conic, control_point, project, midpoi…
- docs/progress/items.json: X4 Insert DXF passed, X5 Export DXF passed, X7 Insert SVG passed, X8 Export SVG passed (X2 document unit passed)
- docs/research/solidcraft-command-list.md:26-28, 34, 46, 112-113, 97-98, 74-75, 69, 20, 23, 78, 70, 21, 116, 120, 80-81, 50, 52, 89, 100, 24, 18-19, 66: the SolidCraft Sketch rows named (three chamfers, Conic, Polygon constraint, Control Point Spline x2, Proje…
- jjcad/core/sketch/model.py:33: LINETYPES = ('normal', 'construction', 'centerline'); jjcad/core/sketch/editor.py:339: 'a centerline goes to normal'; grep for sketch.(chamfer/conic/project/control/...) command ids over jjcad *.py empty

**Proposed change:** Backlog rows for the Fusion sketch commands JJ CAD lacks (change K3: copy, cut and paste of sketch geometry P40; Insert Canvas and calibrate P41; Insert McMaster-Carr P42; Decal P43); F1 to F6 written into ROADMAP Phase 4 (R6); the stale cells of gaps.md lines 51, 61 and 62 (Insert DXF / SVG, Sketch units in document settings (P23), Export sketch as DXF, all built by chunk 6) are the research assistant's to update (D15); SolidCraft-only commands go to the Not Fusion list (R19).

**Phase:** Phase 3 (P41); Phase 4 (F1 to F6); later

Rows (11, in the companion file): solidcraft-4, solidcraft-6, solidcraft-56, gaps-1, gaps-49, gaps-51, gaps-52, gaps-53, gaps-55, gaps-56, gaps-57.

### T48. Solver behaviour: redundancy, flip, drag budget, pattern cap

**Checked:** B2: tests/unit/sketch/test_constraints.py::test_redundant_constraint_is_refused_with_the_approved_wording (158) and the conflict test (141) show JJ CAD refuses a redundant constraint rather than keeping it flagged; SolveReport carries dof, conflicting, redundant and partially_redundant (solve.py 44-47) and planegcs_backend.py probes by dof (20-30): a Differs row to settle against Autodesk's words. B3: grep flip over jjcad/solver and jjcad/core/sketch for an existing branch guard and tools/spikes/ for the chunk 3 flip case. B4: jjcad/core/sketch/drag.py (one backend per drag, 1-6) and jjcad/pl…

**Repo today (Differs):** B2: a redundant constraint is refused with 'Already satisfied by the existing constraints, so nothing was added' (editor.py 921, 957-960), judged by dof not dropping or the id in report.redundant; nothing is kept flagged. B3: no branch guard; a flip (40 to -40) fails the solve, negative values refused by check_value_rules; the Symmetry pairing's natural/flipped choice (planegcs_backend 1253-1258) is unrelated; no spike file in tools/spikes names flip. B4: one backend per drag, the live solver on every move, no per-frame budget; test_drag_move_cost_on_a_large_sketch caps a move at 15 ms on 400 entities (faster of two). KG16: MAX_COPIED_POINTS = 800, OPEN for Phase 2.5 (decisions 38, 104, S115, A22). **The second reader's corrections:** B3 citation refuted: the chunk 3 flip spike exists, tools/spikes/sketch_dimensions.py case E (lines 22-23, 402-418: d1 40 to -40, 0, 0.001, 80 on a fixed horizontal line and a rectangle's width), and sketch_shapes.py:7 notes 'value changes (re-solved, no flip)'. The planegcs==0.9.6 pin in 01-architecture.md is at line 354 (dependency table), not in section 7; section 7's line 268 holds the 47 s OPEN note. B2, B4 and KG16 citations hold.

**Evidence (re-opened):**
- tests/unit/sketch/test_constraints.py::test_conflicting_constraint_is_refused_naming_the_culprits_and_nothing_is_added (141-155) and ::test_redundant_constraint_is_refused_with_the_approved_wording (158-166): the redundant message asserted, params unchanged,…
- jjcad/core/sketch/editor.py:921, 926-927, 956-960: REDUNDANT_MESSAGE; a constraint refused when report.dof >= before.dof or its id is in report.redundant, the snapshot restored
- jjcad/core/sketch/editor.py:1117, 1236: a dimension judged redundant the same way (id in report.redundant or no dof drop)
- jjcad/core/sketch/solve.py:43-50: SolveReport status, dof, conflicting, redundant, partially_redundant, degenerate, constrained, probe_complete
- jjcad/solver/planegcs_backend.py:22-34, 47-48: constrained flags probed by set-splitting on dof with a time budget; 'collinear twice' redundancy found by diagnose() after the solve

**Proposed change:** B2 stands as built: a redundant constraint is refused with Autodesk's approved wording (tests/unit/sketch/test_constraints.py), so SolidCraft's keep-and-flag is not copied (D7). B3 becomes Phase 2.5 item E10 (seed by loci, step from the old value, the 'would flip the sketch over' message). B4 needs no change unless a drag timing test lags. KG16 is item E14 with Q4.

**Phase:** Phase 2.5

Rows (5, in the companion file): solidcraft-27, solidcraft-28, solidcraft-29, KG16, KG16.

### T49. Chunk 6b open points: SVG hardening, S150-S166, Insert DXF

**Checked:** jjcad/core/sketch/svg.py parses with xml.etree (38), relies on expat stopping an entity bomb and fetching no external entity (26, 625-626), caps use chains at MAX_USE_DEPTH = 32 (92, 478) with no fan-out instance cap; S134, S135, S138 and S141 are at docs/status/phase-2-chunk-6-decisions.md 428, 429, 436, 439; pyproject.toml has no defusedxml (a dependency decision). S150 (454), S151 (455) and S166 (476) are recorded for chunk 6b and backlog P35 to P38 are placed in chunk 6b. KG23: S190 (506) and docs/progress/handoff.md record the Insert DXF preview question; docs/decisions/queue.md Q1-Q14 h…

**Repo today (Differs):** svg.py parses with xml.etree (38) and leaves entity bombs and external entities to expat 2.7.1 (625-629); use chains stop at MAX_USE_DEPTH 32 (92, 478), no fan-out instance cap; S134 and S135 note 5 defer hardening to Phase 2.5 (KB 01-architecture 340); no defusedxml. S150, S151, S166, P35-P38 and the Insert DXF preview question (S190, handoff.md 17) are recorded; items.json has no chunk-6b item; queue.md has no Insert DXF row. **The second reader's corrections:** Citations hold. One placement point the hint gets wrong: the repo puts the SVG hardening (use fan-out cap, expat amplification guard) in Phase 2.5, not chunk 6b: S134 note 5 and S135 note 5 say 'for Phase 2.5's import hardening', docs/kb/01-architecture.md:340 says PLANNED: Phase 2.5, handoff.md:18 and STATUS.md:36 list it under the Phase 2.5 planning. Only S150, S151, S166, P35-P38 and the Insert DXF question are chunk 6b's.

**Evidence (re-opened):**
- jjcad/core/sketch/svg.py:26-30: docstring: a file that is not XML (an entity bomb among them: expat stops it, fetches no external entity) is refused in one sentence; a use referring to itself draws nothing
- jjcad/core/sketch/svg.py:38: import xml.etree.ElementTree as ET
- jjcad/core/sketch/svg.py:92: MAX_USE_DEPTH = 32, 'a use chain this deep is taken as a loop'
- jjcad/core/sketch/svg.py:473-479: use() raises when target in self.using, holds(target, el) or depth >= MAX_USE_DEPTH; no instance count
- jjcad/core/sketch/svg.py:625-629: comment 'expat (2.7.1 here) stops an entity bomb itself and never fetches an external entity'; ET.fromstring; ParseError -> ImportFileError(NOT_SVG)

**Proposed change:** The SVG hardening is Phase 2.5 item E15 (S134 and S135 put it there: a use fan-out cap, expat's growth bounded below 8 MiB with own guards, no defusedxml, Q3 part c; S138's preview drag cost and S141's arc-centre note measured there). S150, S151 and S166 are chunk 6b items (N8, N1, N9; section 4). KG23 is the research assistant's; chunk 6b-2's conditional item N30 builds the preview only if Autodesk's words say Fusion previews.

**Phase:** Phase 2.5 (E15); chunk 6b (N1, N8, N9, N30)

Rows (3, in the companion file): KG18, KG19, KG23.

### T50. Method items and Phase 2 close tasks for chunk 6b

**Checked:** Decisions 184 to 186 are recorded at docs/status/phase-2-chunk-6-decisions.md 240-242 (commit 9b53c4e); decision 172 (203) names the quick gate's selection as chunk 6b's first method item (tools/gate.py LEVELS at 45; tools/gate_map.py); tools/make_prompt.py (1-14, 194-202) has no merge or fast-forward block (grep merge, fast-forward, 182 empty); STATUS.md line 32 records the last --all run at 2026-11-02 06:02 (views 25 PASS, 476 FAIL, S151) before X21's commits 22259e9 and f51cdc7, and docs/progress/handoff.md warns p2c1 to p2c5 views may change; tools/handson_check.py has --all and --steps (…

**Repo today (Differs):** Decisions 184-186 stand verbatim at decisions file 240-242 (commit 9b53c4e); 172 at 203. make_prompt.py has no merge or fast-forward text (header 194-202 names the closing commit only). The last --all run is 2026-11-02 06:02 (STATUS.md 32), before X21's 22259e9 and f51cdc7; handoff.md 17 expects changed views. ROADMAP.md keeps ten prose 'Hands-on check:' lines and no 'script step'; item-done step 5 and charter section 5 already run script steps.

**Evidence (re-opened):**
- docs/status/phase-2-chunk-6-decisions.md:240-242: decisions 184 (P37, P38 chunk 6b items), 185 (a session promotes test goldens and earlier chunks' views its change moves), 186 (explore pass replaced by script steps with --steps)
- docs/status/phase-2-chunk-6-decisions.md:203 decision 172: the quick gate's selection (about 7 minutes a code commit) is chunk 6b's first method item; :232 decision 181; :233 decision 182 (the checklist session fast-forwards into main on every step PASS and a…
- tools/gate.py:45: LEVELS = ("quick", "screen", "full")
- tools/gate_map.py:1-14: the file-to-test map for gate.py quick; pyproject.toml, .github/** and tests/conftest.py reach the whole suite
- tools/make_prompt.py:1-14: fields HEADER, DECISIONS, ITEMS from git, gh, the decisions file; :197-202 header says 'plus the closing commit on top of it, which carries this prompt'; grep -i 'merge/fast-forward' over tools/make_prompt.py and docs/prompt-templat…

**Proposed change:** Chunk 6b-1 (section 4): the every-chunk --all run first (N1, gap 21) with its views promoted (decision 185), then decision 172's quick-gate selection as the first method item (N2), then make_prompt's decision-182 merge block (N3); ROADMAP's 'Hands-on check:' lines gain script-step lines and the gate rule its superseding note (R1, R4).

**Phase:** Chunk 6b-1; applied by the next session

Rows (4, in the companion file): known-gaps-8, KG20, KG21, KG22.

### T51. Gate, hooks, nightly and import-linter already held

**Checked:** Confirm what B12 asks for exists: tools/gate.py (LEVELS quick, screen, full at 45; the static checks run at quick), tools/static_checks.py contract() running lint-imports (86-92) on pyproject.toml's [tool.importlinter] layers contract (109-118), tests/unit/test_static_checks.py::test_the_layers_contract_is_kept_on_today_s_tree (39) and ::test_the_real_import_linter_and_pyright_each_catch_one_violation_in_a_throwaway_project (124), tools/hooks/commit_guard.py and push_gate.py, jjcad/core/logging_setup.py write_crash_report (89), tools/handson_check.py's own screenshots. Missing: crash replay a…

**Repo today (Differs):** gate.py LEVELS (45); static_checks.contract() runs lint-imports (86-92) on pyproject's layers contract (109-118), held by test_static_checks.py 39 and 124; hooks commit_guard, push_gate, edit_guard, stream_guard, reviewer_guard; write_crash_report (logging_setup.py 89, test_logging.py 27); handson_check.py judges its own screenshots. nightly.py STEPS property, random, mutation, fuzz (64), no pass-rate ratchet; no crash replay anywhere. Element-count limits sit in tests (400 edges 15/60 ms; one million triangles 30/2 fps), not a written rule. testmon and xdist dropped (S1, S2, 112, 113), unpinned. **The second reader's corrections:** Citations hold. One staleness worth a line: docs/kb/05-scripts-and-tools.md section 8 names four hooks (push_gate, commit_guard, edit_guard, stream_guard) while tools/hooks/ holds five (reviewer_guard.py too). grep ratchet/pass rate over tools, jjcad, tests (.py): none; grep crash+replay: only the two SolidCraft research documents.

**Evidence (re-opened):**
- tools/gate.py:45: LEVELS = ("quick", "screen", "full")
- tools/static_checks.py:1-10: ruff, import-linter's layers contract and pyright with a baseline; 'check' for tools/gate.py quick, 'hook' as the PostToolUse hook; :87-92 contract() runs lint-imports --no-cache and returns the broken-contract report
- pyproject.toml:102-118: [tool.ruff]; [tool.importlinter] root_packages jjcad; contract 'Architecture rule 1: jjcad.core, jjcad.kernel and jjcad.solver never import jjcad.ui', type layers, jjcad.ui over jjcad.core : jjcad.kernel : jjcad.solver
- tests/unit/test_static_checks.py:39 test_the_layers_contract_is_kept_on_today_s_tree; :124 test_the_real_import_linter_and_pyright_each_catch_one_violation_in_a_throwaway_project; :251 test_the_hook_is_registered_in_exec_form_after_every_edit
- tools/hooks/ listing: commit_guard.py, edit_guard.py, push_gate.py, reviewer_guard.py, stream_guard.py; commit_guard.py:1-6 blocks a placeholder marker, reads -F and -m; push_gate.py:1-6 exec form, onFailure block, decision 108, blocks a push unless every che…

**Proposed change:** B12 is held already (tools/gate.py, import-linter's layers contract, the five hooks, the crash report, the scripts' own screenshots): no new gate tool. B7's pass-rate ratchet joins the nightly runs in Phase 4 (R6); crash reports replayed as regression seeds once the transaction log (E3) exists; the lag thresholds are a note for the Tests rule, not a change.

**Phase:** Phase 4 (B7)

Rows (6, in the companion file): native-91, solidcraft-32, solidcraft-37, solidcraft-54, buildopt-23, known-gaps-7.

### T52. Block C bundle placement, backlog rows, parity re-score

**Checked:** Confirm the bundle files exist with the sections cited: docs/research/native-code-architecture.md A to H (14, 30, 56, 80, 97, 117, 131, 148); capability-blueprint.md sections 2 (43, 60), 3 (218), 4.6 (334), 7 (385); solidcraft-analysis.md B1-B12 (63-74) and section 7 (100-106); solidcraft-command-list.md (38 sections, 606 lines, edf57ce); fusion-vs-solidcraft-gaps.md section 20 (317-360) with its count table (319-342); build-optimization-review.md section 3 table (37-46) and its Check column (pyproject.toml answers cadquery-ocp at 13 and planegcs at 16; docs/PHASE2-PLAN.md 130-131 the libslvs…

**Repo today (Differs):** All bundle files present at the cited lines: native-code A-H (14-148); blueprint 2 (43, 60), 3 (218), 4.6 (334), 7 (385-391); analysis B1-B12 (63-74), section 7 (100-106); command list 606 lines, 38 sections, edf57ce; gaps section 20 (321-342: 203 rows, 96 short, 167 open) and ten unplaced gaps (344-353); build-optimization section 3 table (37-46), cadquery-ocp and planegcs pinned (pyproject 13, 16), libslvs row (PHASE2-PLAN 127-133); backlog P1-P38 cells, F1-F7, A1-A2, Later phases, no 2026-release terms; planning-prompt file absent; SPEC C1 (a) defines the table. **The second reader's corrections:** Two line-range nits: gaps.md's ten unplaced gaps run 346-355 (heading 344; items 9 and 10 at 354-355), not 344-353. docs/kb/03-command-reference-a.md also has section 3 'Solid commands' (316-337: solid.box, solid.fillet), so the non-sketch commands SolidCraft's remainder could map to include those two beyond file.*, edit.*, view.*, select.clear, document.units and help.*.

**Evidence (re-opened):**
- docs/research/ listing: native-code-architecture.md, capability-blueprint.md, solidcraft-analysis.md, solidcraft-command-list.md, fusion-vs-solidcraft-gaps.md, build-optimization-review.md, fusion-parity-backlog.md, scope-blender-electronics-cloud.md, phase-2…
- docs/research/native-code-architecture.md:14, 30, 56, 80, 97, 117, 131, 148: headings A to H
- docs/research/capability-blueprint.md:43 Phase 2.5, :60 Phase 3, :218 section 3 UX principles, :334 section 4.6, :385-391 section 7 Deferred notes with four bullets
- docs/research/solidcraft-analysis.md:63-74 B1 to B12; :100-106 section 7 table Now / Phase 2 close-out planning / Phase 3-4 / Phase 6-7 / Later
- docs/research/solidcraft-command-list.md: wc -l 606; 38 '## ' sections; :3 copied unchanged from docs/features.md at edf57ce (2026-10-23), MIT OR Apache-2.0, Copyright SolidCraft contributors

**Proposed change:** Placed by this plan, not by the repository: every bundle recommendation and known gap has its row here, P2 to P38 are placed in section 4's backlog table; the 203-row gap list's re-score against Fusion's 2026 releases is the research assistant's per-phase planning step (H4).

**Phase:** This plan; each phase's planning

Rows (12, in the companion file): solidcraft-35, solidcraft-46, solidcraft-47, solidcraft-67, gaps-46, buildopt-18, known-gaps-1, known-gaps-3, known-gaps-4, known-gaps-6, KG13, KG17.

### T53. SolidCraft as a source: ranking, re-survey, NOTICE, sha

**Checked:** docs/research/phase-2-closeout/block-c-inputs.md section 3's last bullet and the charter section 2 carry the ranking (Autodesk's own words first; SolidCraft below Autodesk and above our guess), while CLAUDE.md's Fusion-first rule names Fusion and 'the proven leader' only; a grep for solidcraft over jjcad, tools and pyproject.toml is empty (no clone, code or NOTICE in the repository); the one copied text is docs/research/solidcraft-command-list.md (line 3: edf57ce, MIT OR Apache-2.0, copyright line) while fusion-vs-solidcraft-gaps.md sections 21-22 cite bbc3aa4; fusion-parity-backlog.md 'Later…

**Repo today (Differs):** The ranking is written in block-c-inputs.md 56, solidcraft-analysis.md 76 and gaps.md 421-422; charter section 2 and CLAUDE.md's Fusion-first rule name Fusion and the proven leader only. No SolidCraft code, clone or NOTICE in jjcad, tools or pyproject (grep 0); the one copy is solidcraft-command-list.md (edf57ce, MIT OR Apache-2.0, copyright) while gaps.md 395 and 413 cite bbc3aa4. Re-survey, release-notes and keep-NOTICE steps exist only as gaps.md 426-430 prose; none in build-method.md, make_prompt.py or the prompt template; no row for the Later re-checks (analysis 104). **The second reader's corrections:** One wrong line: the quote 'paths in the SolidCraft repository at bbc3aa4' is gaps.md:400, not 395 (395 is bug row 6520 FILLET); bbc3aa4 also at 417 and 424. The ranking sentence in section 22 is the 'Consequence for JJ CAD' row at 422. Everything else held.

**Evidence (re-opened):**
- docs/research/phase-2-closeout/block-c-inputs.md:56: 'Research inputs rank below Autodesk's own words for Fusion behaviour; SolidCraft ranks below Autodesk and above our own guess'
- docs/research/jjcad-charter.md:11-14 section 2: Fusion-first, the proven leader (AutoCAD, Inkscape, LightBurn, Zünd), Autodesk's own words with the source, Confirm rows; SolidCraft not named
- CLAUDE.md Fusion-first working rule (loaded this session): Fusion's behaviour or the proven leader's; no SolidCraft line
- grep -rli solidcraft jjcad tools pyproject.toml: 0 files; grep -c -i solidcraft STATUS.md: 0
- docs/research/solidcraft-command-list.md:1-3: reference copy of docs/features.md at edf57ce (2026-10-23), MIT OR Apache-2.0, Copyright SolidCraft contributors

**Proposed change:** One line under CLAUDE.md's Fusion-first rule and the charter's section 2 (C3, H4): research inputs rank below Autodesk's own words, SolidCraft below Autodesk and above our own guess; each later phase's planning re-surveys SolidCraft at a named sha, re-reads Fusion's release notes and keeps NOTICE beside any borrowed snippet.

**Phase:** Applied by the next session; each phase's planning

Rows (11, in the companion file): solidcraft-1, solidcraft-38, solidcraft-50, solidcraft-51, solidcraft-52, solidcraft-53, solidcraft-55, gaps-43, gaps-45, gaps-47, gaps-48.

### T54. UX shell: search front door, fixed marking menu, tabs

**Checked:** jjcad/core/command_search.py ranks by label, id and category only (1-9; no settings or help topics, no menu location shown); jjcad/ui/marking_menu.py places eight items by compass direction from register_marking_menu_item with a context filter (jjcad/core/registry.py MarkingMenuItemSpec 187, marking_menu_items 544): read docs/kb/02-ui-map.md section 5 to see whether Undo, Redo, OK, Cancel and Repeat keep their wedges in every context; workspaces (jjcad/plugins/shell/__init__.py 20-31: design, manufacture, drawing, simulate, the last three disabled), DESIGN_TABS (33-40) and the contextual Sket…

**Repo today (Differs):** S search ranks label, id and category only (core/command_search.py 1-9), no preferences, help topics or menu location. Marking menu: eight compass wedges, context overrides (marking_menu.py 1-18; registry.py 187-205, 544); KB 5.4 table: N Repeat, NE Fit, SE Look At, SW Isolate, NW Home fixed; E Redo and W Undo become OK and Cancel while a tool runs; S Delete becomes Finish Sketch in a sketch. Workspaces: design live, four greyed; tabs solid, surface, mesh, sheet_metal, utilities plus contextual Sketch (489); no Assemble, Inspect, Manage or View tab; no pins (P26, A2); preferences.json unindexed. **The second reader's corrections:** Two fixes. (1) grep -i 'location/menu' in jjcad/ui/command_search.py matches nothing (count 0), not 'only the docstring's filter line'; the point (no menu location shown) stands. (2) The hint 'hold the wedge table in a test' is already met: tests/ui/sketch/test_sketch_chunk1.py:366 asserts S=Finish Sketch in a sketch, W/E=Cancel/OK during a tool, S=Delete outside; tests/ui/test_marking_menu.py:253, 331; tests/unit/test_api_1_5.py:40, 62; the KB's generated wedge table is kept fresh by tests/uni…

**Evidence (re-opened):**
- jjcad/core/command_search.py:1-9: rank(): every visible command whose label, ID or category contains the text; label-start, word-start, contains, ID, category; empty query lists everything; grep preference/help/topic in core and ui command_search.py: none
- jjcad/ui/command_search.py:1-10: S opens a box over the canvas; filters by label, ID and category; Enter runs; disabled commands grey with the reason in the status bar
- docs/kb/02-ui-map.md:601-603 section 9.2: 320 px box, filters by label, ID and category, up to eight rows
- jjcad/ui/marking_menu.py:1-18: eight items by compass direction from register_marking_menu_item (API 1.5); click and gesture modes; chosen by direction, dead zone; disabled items dim
- jjcad/core/registry.py:82-87 WorkspaceSpec.enabled; :90-104 ToolbarTabSpec.context and finish_command; :187-203 MarkingMenuItemSpec(direction, command_id, context, when: a context entry overrides the default wedge); :458 toolbar_tabs(workspace, context); :544…

**Proposed change:** The search box and the marking menu stay as built (the wedge table is already held by tests). P26's panel dropdowns are chunk 6b-2; A2's pins and a search over preferences and help topics go with Phase 14's Preferences (R17); the Leather, Manufacture, Drawing and Simulate workspaces light up with their phases.

**Phase:** Chunk 6b-2 (P26); Phase 14

Rows (8, in the companion file): blueprint-1-5, blueprint-1-46, blueprint-1-49, blueprint-1-50, blueprint-1-62, blueprint-1-65, solidcraft-2, solidcraft-42.

### T55. UX onboarding: welcome, lessons, shop defaults

**Checked:** A grep for welcome, onboarding and tutorial over jjcad finds no first-run code (the one 'tutorial' hit is text in jjcad/plugins/shell/document_settings.py); the unit is per document (jjcad/core/units.py 1-6; SetDocumentUnit, commands.py 439; document_settings.py); jjcad/core/preferences.py holds three sketch keys (27-33) and no sheet, material or machine defaults; the theme is dark only (jjcad/ui/theme.py 1); Session.save writes the .jjcad with a thumbnail (session.py 217; thumbnail.py 1-7) and no welcome card or lesson content exists; push/pull and holes need Phase 4 (ROADMAP.md 110-120). Ex…

**Repo today (Missing):** No first-run, welcome, lesson or shop-default code exists: a grep of jjcad for welcome/onboarding/tutorial/first-run finds only a docstring citation (document_settings.py:3). Startup (app.py build) goes theme, plugins, session, preferences, window, optional file. preferences.json holds three sketch keys only; the unit is per document; the theme is one dark stylesheet; a save writes a thumbnail but nothing reads it back as a card. The Beginner manual starts the app from a PowerShell terminal. Default units for new designs (P33) and a Preferences dialog (A1) are open backlog rows. **The second reader's corrections:** One citation off by one: the 'Pack: Shop library' row is capability-blueprint.md:377, not 376 (section 6 heading 371, table 373-381). Missed: docs/research/fusion-vs-solidcraft-gaps.md:312 already records 'Learning panel, in-app help' as 'KB docs; assistant Ask mode later', so onboarding is listed as a gap, not unnoticed. The only startup message is the unreadable-layout fallback (layout_store.py:46, main_window.py:1026-1030), not a first-run card. Verdict stands.

**Evidence (re-opened):**
- jjcad/ui/app.py:62-93 build(): surface format, QApplication, apply_theme, crash handler, plugins, Session, Preferences.load, MainWindow, layout persistence, show, optional file or --benchmark; no welcome, lesson or first-run step
- jjcad/core/preferences.py:28-33: SCHEMA_VERSION 1, DEFAULTS of three keys auto_look_at_sketch, edit_dimension_when_created, show_command_line
- jjcad/core/units.py:1-6: every length stored in millimetres, display unit per document
- jjcad/plugins/shell/document_settings.py:1-9, 27-32: Change Active Units per document; line 3 is the one 'tutorial' hit (a citation); Set as Default deferred to P33 (line 7)
- jjcad/ui/theme.py:1: 'Dark theme styled after Fusion 360. One stylesheet, one set of colours.'

**Proposed change:** ROADMAP Phase 14 gains a welcome card (recent files, units, machines, theme, no account), shop defaults and three guided lessons (R17); the default-units preference is P33 in chunk 6b-2.

**Phase:** Phase 14; chunk 6b-2 (P33)

Rows (4, in the companion file): blueprint-1-55, blueprint-1-70, blueprint-1-71, blueprint-1-75.

### T56. UX controls: dialogs, disclosure, selection filter, theme

**Checked:** Typed values: jjcad/ui/value_box.py (1-12), jjcad/core/expressions.py (units, parameters, functions; Quantity exported by jjcad.api) and jjcad/core/command_line.py's unit-aware points (1-20) are built for the sketch; will Phase 4 manipulators reuse the evaluator? Dialogs: CommandDialogSpec (jjcad/core/registry.py 159) hosts command dialogs docked in the right column (jjcad/plugins/shell/command_dialogs.py; backlog P19) while docs/kb/02-ui-map.md section 10 lists the modal ones (unsaved changes, open and save, error boxes, over-constrained dimension, Text); is there any basic/advanced expander…

**Repo today (Differs):** Typed values are built: ValueBox (one on-canvas QLineEdit, Enter/Esc/Tab/Shift+Tab), the expression evaluator with units, parameters and functions (Quantity exported by jjcad.api) and the command line's unit-aware points, all tested. Command dialogs dock in the Command panel (CommandDialogSpec, OK/Cancel always in view, P19 built); modal boxes are the file, error and over-constraint prompts. No basic/advanced expander exists anywhere. The selection filter is API only (scene.set_selection_filter), no toolbar control (P11 open). One dark stylesheet, no light theme; no colour-blind check; shortcuts are window-wide and tested. **The second reader's corrections:** Every citation held. Missed: docs/research/fusion-vs-solidcraft-gaps.md:313 already records 'Dark/light theme, UI scale, colour-blind-safe status ... dark theme built; others later' and capability-blueprint.md:238 lists light theme and colour-blind-safe colours as a principle, so the light theme is a recorded gap. Also two UI tests exercise the filter API (tests/ui/test_selection.py:261, tests/ui/test_box_selection.py:186), still no filter bar. Nothing in expressions.py names Phase 4 manipulato…

**Evidence (re-opened):**
- jjcad/ui/value_box.py:1-21: ValueBox pre-selected text, Enter commits, Esc cancels, Tab locks typed values, Shift+Tab back, Ctrl+Z field undo; shared by dimension and create-tool boxes
- jjcad/core/expressions.py:1-27: unit suffixes mm/cm/m/in/ft/yd/mil/micron/deg/rad/grad, parameters, functions, if(); Quantity result; bare length read in the document unit (U29)
- jjcad/core/command_line.py:1-20: aliases and points x,y / @dx,dy / r<angle in the display unit, each part through the chunk 3 evaluator
- jjcad/api/__init__.py:85-86, 220-222, 255, 295: the API documents and re-exports evaluate_expression, Quantity, EXPRESSION_FUNCTIONS, Unit helpers
- tests/unit/test_expressions.py:41, 54, 67, 75: the four typed-value tests exist at the cited lines

**Proposed change:** Backlog and ROADMAP rows: a selection-filter toolbar control with P11 in Phase 4 (R6), a basic-and-advanced expander for Phase 4's dialogs (R6), a light theme with colour-blind-safe status colours in Phase 14 (R17); Phase 4's manipulators reuse the expression evaluator.

**Phase:** Phase 4; Phase 14

Rows (5, in the companion file): blueprint-1-51, blueprint-1-56, blueprint-1-57, blueprint-1-59, blueprint-1-64.

### T57. Viewport performance: benchmark, frame rate, GPU limits

**Checked:** tests/ui/test_benchmark.py loads the 1,002,528-triangle terrain through view.benchmark (1-6, 78-82), asserts count >= 1_000_000 and reports fps per renderer tier (142-146); view.fps toggles the frame-rate label (jjcad/plugins/viewer/__init__.py 200; CommandSpec.checked's comment, registry.py 31-33); the charter's viewport row (OCCT AIS/V3d viewer in the Qt window) and ROADMAP.md Phase 1 (38-55) hold the smooth-navigation criterion; no multi-million-segment toolpath benchmark exists (no toolpath code); only the STEP import runs off the main thread (docs/kb/01-architecture.md section 12). Expec…

**Repo today (Differs):** The triangle half is built and tested: view.benchmark loads the 1,002,528-triangle terrain, the test asserts count >= 1_000_000, drives orbit/zoom/pan with synthesized input twice and keeps the better pass, two renderer tiers (30 fps GPU, 2 fps software), the figure written to test-output/benchmark.txt every run; view.fps toggles the status label. No toolpath code or multi-million-segment benchmark exists (grep toolpath over jjcad and tests empty). All Qt work and solving run on the main thread; the only off-thread work is the STEP import process and its waiting thread.

**Evidence (re-opened):**
- tests/ui/test_benchmark.py:31 MIN_FPS_HARDWARE 30.0; :37 MIN_FPS_SOFTWARE 2.0; :41 PASSES 2; :78-80 test_benchmark_navigation_frame_rate asserts count >= 1_000_000; :149-150 report written to benchmark.txt; :156-157 fps >= tier and worst frame <= cap
- tests/ui/test_benchmark.py:163 test_fps_label_hidden_by_default_and_toggled_by_command; :172 test_benchmark_mesh_is_not_a_document_body_and_is_not_pickable
- jjcad/plugins/viewer/__init__.py:198-199: view.benchmark and view.fps registered, view.fps with checked=fps_visible
- jjcad/core/registry.py:33-35: CommandSpec.checked for toggles (Show Browser, Frame rate)
- jjcad/ui/viewer/widget.py:123-128 frame_count, deque, fps_visible, QTimer; :323-356 fps(), fps_text() with triangle count, set_fps_visible, show_benchmark

**Proposed change:** A toolpath-segment benchmark (multi-million segments) when the toolpath format exists (Phase 5.5, R8); a ROADMAP note that regeneration and meshing move to worker processes (E11's job class).

**Phase:** Phase 5.5

Rows (3, in the companion file): native-28, blueprint-1-58, buildopt-19.

### T58. Installer and packaging: Velopack, PyInstaller, frozen app

**Checked:** The charter's stack row reads 'Installer and updates / Velopack (confirm at Phase 14)'; ROADMAP.md Phase 14 (220-224) lists the Windows installer, auto-update and file migrations; docs/kb/01-architecture.md section 14 marks packaging PLANNED Phase 14 and names the one frozen-executable allowance (jjcad/core/importers.py 15-19, the STEP worker launch; __main__.py's --step-worker dispatch per section 3); pyproject.toml has no pyinstaller, nuitka or velopack. Expected: planned, nothing built; PyInstaller versus Nuitka is an open choice.

**Repo today (Missing):** Nothing is built: the app runs from the source tree only. The charter's stack row reads 'Installer and updates / Velopack (confirm at Phase 14)'; ROADMAP Phase 14 lists the Windows installer, auto-update and file migrations; KB 01 section 14 marks packaging PLANNED Phase 14 and says Velopack is not a dependency. The one frozen-executable allowance is the STEP worker launch (importers.py: '<app.exe> --step-worker' when sys.executable is the frozen app) dispatched in __main__.py before any Qt import. pyproject.toml names no pyinstaller, nuitka or velopack. **The second reader's corrections:** One citation off: KB 01 section 3 step 1 (the --step-worker dispatch for a frozen executable) is docs/kb/01-architecture.md:179, not 177-178 (177 is the section's lead sentence). Missed: the research inputs already lean one way: docs/research/build-optimization-review.md:45 'Velopack kept, packaged with PyInstaller --onedir' and docs/research/native-code-architecture.md:142 'PyInstaller first, Nuitka later if needed'; the choice is open only in ROADMAP and the charter. Verdict stands.

**Evidence (re-opened):**
- docs/research/jjcad-charter.md:43: '/ Installer and updates / Velopack (confirm at Phase 14) /'
- ROADMAP.md:220-223: Phase 14 public API docs, plugin template, Add-on Manager, Windows installer, auto-update, file migrations; tests API compatibility, version-1 files open
- docs/kb/01-architecture.md:427: packaging PLANNED Phase 14, Velopack to be confirmed, app runs from the source tree only, the one frozen allowance is importers.py:15-19; :408 Velopack not a dependency yet; :179 step 1 the --step-worker dispatch lets a frozen…
- jjcad/core/importers.py:15-19: worker launch sys.executable -m jjcad --step-worker, or <app.exe> --step-worker when frozen (Phase 14); :75 getattr(sys, 'frozen', False)
- jjcad/__main__.py:3-6, 16-19: --step-worker dispatched before any Qt import

**Proposed change:** ROADMAP Phase 14 names PyInstaller --onedir with Velopack as the packaging to confirm, and a smoke test that the frozen executable's --step-worker path runs (R17).

**Phase:** Phase 14

Rows (2, in the companion file): native-78, buildopt-17.

### T59. Units policy: mm storage, API units, import and export

**Checked:** jjcad/core/units.py (1-6: every length stored in millimetres; format_length 54-64 always prints the unit) and CLAUDE.md rule 9; Document.display_unit and SetDocumentUnit with pin_units (commands.py 439-499; docs/kb/01-architecture.md section 4). Do jjcad/api/__init__.py and api/sketch.py take lengths as bare millimetre floats or as Quantity (expressions.py; S150 at docs/status/phase-2-chunk-6-decisions.md 454: a bare number assigned to a parameter through the API is read in the document's unit)? Imports: jjcad/core/sketch/imported.py UNIT_MM (30) and the Insert DXF dialog's Units choice with…

**Repo today (Differs):** Millimetre storage is the rule (units.py, CLAUDE.md rule 9, parameters.py), format_length always prints the unit, SetDocumentUnit pins units into expressions so values survive a switch (tested, undo included, saved with the document). The API exports Unit helpers and Quantity but takes lengths as bare millimetre floats; S150 records the one defect: a bare number assigned to a parameter through the API in an inch document is read in the document unit (known issue for chunk 6b). Imports read the file's unit (UNIT_MM, a no-units message); DXF R2010 writes $INSUNITS, R12 cannot and the dialog says so; SVG writes mm width/height equal to the viewBox. All tested. **The second reader's corrections:** S150 is at docs/status/phase-2-chunk-6-decisions.md:454 (the checker said about 455; close enough). parameters.py's pinned writer is value_expression at 241-246 (checker 243-244). Nothing else missed; jjcad/api/sketch.py:1-30 carries no unit statement and no 'mm' text at all (grep empty).

**Evidence (re-opened):**
- jjcad/core/units.py:1-6 mm storage; :54-67 format_length always appends the unit; :73-83 parse_length takes a bare number in default_unit
- jjcad/core/commands.py:439-497 SetDocumentUnit: pin_units writes the old unit after plain numbers in user parameters and driving dimensions, regenerates, undoes on failure
- jjcad/core/parameters.py:5-9 values stored in mm/deg/plain, a bare number makes a millimetre record; :43 normalize_record 'A bare number becomes a millimetre record'; :241-246 value_expression writes 'mm' after a length in a non-mm document
- jjcad/api/__init__.py:220-222, 255, 295: re-exports Quantity, evaluate_expression, Unit, format_length, from_mm, parse_length, to_mm; jjcad/api/sketch.py:1-30 no unit statement
- docs/status/phase-2-chunk-6-decisions.md:454 S150: doc.parameters['L'] = 40 through the API in an inch document read as 40 in; known issue for chunk 6b, fix writes 'mm' after a bare number, failing test first

**Proposed change:** Millimetre storage, the unit printed on every length, $INSUNITS in R2010 DXF and millimetre width and height in SVG are built and tested. S150's defect (a bare number through the API in an inch document) is chunk 6b item N8; jjcad/api/sketch.py states that lengths are millimetre floats (E7).

**Phase:** Chunk 6b (N8)

Rows (4, in the companion file): native-46, native-66, blueprint-1-67, blueprint-2-64.

### T60. Simulation and generative design: Phases 11 and 13

**Checked:** ROADMAP.md Phase 11 (202-205: linear static and modal studies with Gmsh and CalculiX, loads, constraints and results in the app; cantilever within 5 percent) and Phase 13 (216-218: design space, loads, constraints, remove low-stress material, return a mesh body; bracket benchmark): no thermal, no nonlinear, no manufacturing-method constraints, no outcome explorer; the 'Simulation lite' pack restates Phase 11 with modal and thermal added; the charter stack row is Gmsh + CalculiX. Expected: Missing beyond the Phase 11 and 13 lines; the solver choice already made.

**Repo today (Missing):** Only the roadmap lines exist: Phase 11 (linear static and modal with Gmsh for meshing and CalculiX for solving, loads, constraints and results in the app; cantilever within 5 percent) and Phase 13 (topology optimization as the generative-design substitute: design space, loads, constraints, remove low-stress material, return a mesh body; bracket benchmark). The charter fixes the solver stack (Gmsh + CalculiX). The gaps document marks thermal, nonlinear, buckling, manufacturing constraints and an outcome explorer not planned; the blueprint's 'Pack: Simulation lite' proposes adding thermal after Phase 5. No code or dependency exists.

**Evidence (re-opened):**
- ROADMAP.md:202-204: Phase 11 Stress analysis, linear static and modal with Gmsh for meshing and CalculiX for solving, loads, constraints, results in the app; cantilever within 5 percent
- ROADMAP.md:216-218: Phase 13 Topology optimization, the substitute for generative design: design space, loads, constraints, remove low-stress material, return a mesh body; bracket benchmark passing a Phase 11 check
- docs/research/jjcad-charter.md:40: '/ Stress analysis / Gmsh + CalculiX /'
- docs/research/fusion-vs-solidcraft-gaps.md:221-231 section 13: static/modal planned Phase 11; thermal, buckling/nonlinear, injection moulding, electronics cooling 'not planned'; :233-239 section 14: manufacturing constraints not planned, Phase 13 returns a me…
- docs/research/capability-blueprint.md:380: 'Pack: Simulation lite / Linear static FEA, modal, thermal via CalculiX-class solver / After Phase 5' (table 373-381 under section 6 at 371)

**Proposed change:** ROADMAP Phase 11 gains thermal studies through the simulation-lite pack after Phase 5 (R14, R18); Phase 13 gains manufacturing constraints and an outcome list as later rows (R16); the Gmsh and CalculiX stack stands.

**Phase:** Phase 11; Phase 13

Rows (6, in the companion file): native-30, blueprint-2-59, gaps-20, gaps-21, gaps-22, gaps-23.

## 2. The blueprint's four deferred checks (section 7), answered from the repository

| Check (blueprint section 7) | Answer | The test that proves it |
|---|---|---|
| 1. Sketch entities and constraints receive stable, persistent IDs that the future command registry can reference | **Yes.** `Sketch.new_id` (`jjcad/core/sketch/model.py:527-531`) draws per-kind counters that never reuse a number; `note_id` (533-538) keeps them ahead of the document's d-numbers; constraints (644) and dimensions (655-659) take the same path; `next_ids` is saved (796) and restored (811). Faces, edges and vertices carry the `F:`/`E:`/`V:` names of `jjcad/core/naming.py`. What is not there yet: a typed handle for external callers and a lookup ladder beyond "exact" (a broken reference is a bare `KeyError` wrapped as `RegenError`); Phase 2.5 item E2 adds both (group T6). | `tests/unit/test_fileformat.py:46` (ids the same after save and reload), `tests/unit/sketch/test_feature.py:87` `test_file_round_trip_is_byte_identical_and_regenerates_the_same` (after save, reload and regeneration), `tests/unit/test_parameters.py:225` (the document's d-numbers survive save and reload; the ids after a parameter change are E2's new test), `tests/regen/test_sketch_naming.py:20, 52` (element names survive a coordinate change and the face moving under the sketch) |
| 2. Every sketch action is reachable from the headless or scripting path, so it can be exposed to MCP later without UI coupling | **In part.** `Session.run` (`jjcad/core/session.py:80-82`) runs any registered command without Qt, and the core method behind every tool exists (`SketchEditor` trim, extend, break_at, fillet, offset, mirror, pattern, scale, move, insert_drawing, place_text). But of the 120 registered commands (83 sketch), 14 open a dialog and 48 drive a canvas tool, and their command callbacks either raise "needs the window's Command panel" (`jjcad/plugins/sketch/insert_tools.py:66-68`, `export_tools.py:40-42`) or do nothing headless (`mirror_tools.py:303-304`, `text_tools.py:368-369`); only the 58 plain callbacks run headless as commands. Phase 2.5 item E5 gives each a headless path and one test over all of them (group T9). | `tests/unit/test_session.py:15-37` and `tests/unit/test_api_1_5.py:103-108` run commands headless, but only stub commands the tests register; the census (120 commands, 14 with a dialog, 48 with a sketch tool, 58 callback only) was reproduced headless by the second reader with `PluginManager().load_all()`. No test today runs every built-in command headless: that test is E5's. |
| 3. A "sketch fully defined / under-defined" indicator, and a future hook for auto-constrain suggestions | **Indicator yes, hook no.** `SolveReport.fully_constrained` and `label()` (`jjcad/core/sketch/solve.py:60-74`) put "Sketch1: Fully constrained" or "N degrees of freedom" in the status bar; the Browser shows a padlock (`jjcad/plugins/shell/browser.py:3-5`). No suggestion hook exists (no `suggest`, `infer` or `auto_constrain` in `editor.py`; no backlog row). The plan adds backlog row P39 (change K1) and leaves the seam in Phase 2.5 item E1: a command that takes a proposed constraint set and applies it through `editor.add_constraint` with undo (group T46). | `tests/ui/sketch/test_phase2_acceptance.py:141` (the bracket reads "Fully constrained" with the padlock in under 50 ms, asserts at 193-195); `tests/ui/sketch/test_sketch_chunk1.py:110, 463-471` (the empty sketch's label; the locked and free Browser icons) |
| 4. DXF and SVG export record units explicitly | **Yes.** DXF: every length is divided by the unit's millimetres and R2010 names the unit in `$INSUNITS` (`jjcad/core/sketch/dxf_export.py:6-7, 39-40, 125-129`); R12 cannot hold it and the dialog says so. SVG: the root's `width` and `height` are written in millimetres and equal the `viewBox`, so one user unit is one millimetre (`jjcad/core/sketch/svg_export.py:6-7, 182-183`). | `tests/unit/sketch/test_dxf_export.py:171` `test_the_unit_divides_every_length_and_names_itself_in_insunits` (asserts `$INSUNITS == 1` for inches at 177) and :151 (R12 gives no unit back); the SVG round-trip tests of `tests/unit/sketch/test_svg_export.py` read the file back at its millimetre size |

The Phase 2 gate itself, read from the repository for the record: every ROADMAP Phase 2 test and pass criterion is met. 179 solver cases (the floor assertion in `tests/unit/sketch/test_solver_cases.py:293-294` says 70, not the ROADMAP's 100: a test-only change for chunk 6b, item N15); conflicting and redundant constraints covered (5 and 12 cases, asserted at 273-275); the DXF export-then-import round trip within 0.000001 mm for R2010 (`tests/unit/sketch/test_dxf_export.py:133-144`; R12's spline and ellipse polylines within 0.1 mm by the SPEC's labelled exception [A11]); the offsets against golden files to a millionth of a millimetre (`tests/golden/sketch/test_offset_goldens.py:41-47`); the fully constrained bracket solved in under 50 ms (`tests/ui/sketch/test_phase2_acceptance.py:56, 141, 228`; 0.65 ms on this PC, `test-output/sketch_solve.txt`); over-constrained sketches flagged (`jjcad/core/sketch/solve.py:66-68`; `tests/unit/sketch/test_describe.py:150-178`); the bracket and card-holder hands-on check by real input as `tools/handson/p2c6.py` steps 1 and 4, both PASS (`handson_out/p2c6/REPORT.md`, finalized 2026-11-03; decision 181).

## 3. Phase 2.5: Engine foundations (ROADMAP format)

What it is for: the one shared command layer that the window, the headless path, the tests, the MCP server and the in-app assistant all call (charter section 1, "AI control by any frontier model through an in-app assistant and an MCP server on one shared command layer"), built before any leather or 3D code leans on it. It gates Phase 3 with the six items of blueprint 4.6 (E1 to E6). Where it lands in ROADMAP.md: a new "### Phase 2.5: Engine foundations" after Phase 2 (change R3). One chunk, branch `phase-2-5`, three build sessions of five items and a close-out session; its SPEC comes from the planner chat as every chunk's does.

**Features**
- E1. The command registry: every operation one typed, versioned command in `jjcad.api` with a params schema (JSON Schema), a permission class (E4) and the read-only, destructive and idempotent flags; buttons, menus, the marking menu, the S search and the command line call commands and nothing else; the registry exports as JSON. A named-engine slot (`register_engine`) for the solver first, the kinds of later phases after.
- E2. Stable entity ids as handles: the sketch and element ids Phase 2 already keeps, held by one test per claim, handed out as a typed handle in the state dump and the API; a lookup that answers "exact" or "no longer exists" as an error object (the rest of SolidCraft B5's ladder waits for Phase 4's bodies).
- E3. Transactions: every mutating command runs as preview or commit; a transaction groups several commands as one undo step, all or nothing through a checkpoint (SolidCraft B1's batch rule; one AI message, one undo step); a structured JSON-lines transaction log with `history.list` and `history.diff` commands.
- E4. Permission classes read, edit, destructive, external and machine on every command; destructive and machine confirm in JJ CAD's own window; machine is refused on the headless and MCP paths, always.
- E5. Headless parity: every command the window runs, the headless path runs with the same result, the 14 dialog commands and the 48 canvas-tool commands included.
- E6. Error objects: every refusal carries a code, its plain-language sentence (unchanged: invariant 4) and the commands that would fix it; the window shows the sentence and offers the fix.
- E7. The query API, minimal: summary, measure (volume, area, bounding box, centre of mass), snapshot (the state dump) and diff, headless; the state dump of chunk 6's T1 is its first output.
- E8. SolidCraft B1's MCP shape: a bundled MCP add-on over stdio, running the core headless on a document, with the fifteen tools (list_commands, describe_command, execute, batch, inspect_design, measure, body_topology, set_parameter, screenshot, export, new_design, open, save, crash_reports, running), tool annotations from E1's flags, a file allow-list and raw scripting off; on the official MCP Python SDK (Q3).
- E9. SolidCraft B12 and B2 recorded: the gate, the import-direction contract and the hooks shown to hold B12 (no new tool); B2's redundant-versus-conflict rule checked against chunk 2's behaviour with a DOF-before-and-after test and Autodesk's wording (a Confirm row where Autodesk is silent).
- E10. SolidCraft B3: an orientation-preserving seed, so a dimension edit never flips a triangle or arc to its mirror solution; where the new value would flip it, the solve steps from the old value and reports "the new values would flip the sketch over".
- E11. The worker-process rule: a core Job class (start, progress, cancel, done) with one JSON message contract, the STEP import moved onto it, a status-bar progress readout with a Cancel that works; the UI thread never runs heavy geometry (CLAUDE.md rule 12, change C5).
- E12. The add-on manifest format (id, version, API version range, type, entry point, declared permissions, bundled wheels), the load-time check that a third-party add-on imports only `jjcad.api` (decision 122), an owner add-on and version on every saved feature with a placeholder on open when the add-on is missing (a schema bump with its migration test); the built-in plugins' direct imports measured and refactored where cheap, the rest recorded (rule 2).
- E13. Autosave and recovery: an autosave to the app data folder on a timer, a restore prompt at launch, a `.bak` of the previous file on save, the crash report naming the autosave file.
- E14. The sketch's two costs (decisions 38, 104; S115): whether the per-piece split lifts departure 43's cap of about 800 copied points, measured; the large free piece's diagnosis bounded (Q4).
- E15. Import hardening (S134, S135, S138, S141): a `use` fan-out cap and expat's growth bounded below 8 MiB with own guards, the Insert SVG preview's drag cost measured against its 14 frames a second, the imported arc's centre drift bounded where a later step leans on it.
- E16. The licensing rule (the brief's last Phase 2.5 item; its close-out session): the rule's text in CLAUDE.md and the charter (changes C2 and H2, approved first) held by a test: no distribution whose licence is GPL or AGPL is imported into the JJ CAD process (`importlib.metadata` over the loaded modules against a named allowed list); every such engine runs as a separate process.

The order: E1 to E6 are blueprint 4.6's six gating items; E8 is SolidCraft B1, E9 B12 and B2, E10 B3; E11 the worker rule, E12 the manifest, E16 the licensing rule, as the brief orders them. E7 (the query API) sits between E6 and E8 because E8's tools `inspect_design`, `measure` and `screenshot` are E7's commands; E13 to E15 are the repository's own carried points (groups T5, T48, T49) placed with the items they lean on.

**Tests**
- E1: a test walks every toolbar button, menu action, marking-menu wedge, S-search entry and command-line alias and asserts each maps to a registry entry; every command's params schema uses only the subset the registry's own validator checks (types, required, enums, ranges; a test over the registry) and `Registry.to_json()` matches a golden export that changes only on purpose; `Session.run`'s six callers go through the availability check (a disabled command refused on every path).
- E2: one test per claim: a fully constrained bracket's entity, constraint and dimension ids are unchanged after save and reload, after a dimension change and regeneration, and after an undo and redo; a handle to a deleted entity answers "no longer exists" with its code.
- E3: a batch of three commands whose third fails leaves the document unchanged and adds no undo step; a committed batch is one undo step; the log lists every committed command with its id, arguments and the changed ids; `history.diff` between two points names exactly the changed entities.
- E4: every registered command carries one of the five classes (a test over the registry); a `machine` command executed headless or through the MCP path is refused with its code; a destructive command in the window asks first (a real-input test on the confirm box).
- E5: one parametrized test runs every registered command headless (the dialog and tool commands through keyword arguments) and asserts a result or a plain refusal, never an exception; the state dump of a headless Line and Dimension equals the window's for the same inputs.
- E6: every refusal class has a code in the catalogue (a test over the exceptions); an OCCT exception inside a feature shows as a plain sentence, not OCCT's text; a refused Fillet's error object names the fix command and the window's status bar shows the sentence.
- E7: measure of the Phase 0 box equals its analytic volume, area and centre within 1e-6; the snapshot equals the state dump; the diff of two snapshots lists the changed keys only.
- E8: the stdio server started as a subprocess with the SDK's client lists the fifteen tools with their annotations, runs `new_design`, `execute sketch.line` and `inspect_design`, and a `batch` with a failing member leaves the document as it was; a path outside the allow-list is refused.
- E9: the DOF-before-and-after test for a redundant and a conflicting constraint on chunk 2's cases, with the approved wording; B12's record is the gate's own pass records and tests (`tests/unit/test_static_checks.py:39, 124`).
- E10: the chunk 3 spike's case E (a dimension 40 to -40, 0, 0.001, 80 on a fixed line and a rectangle's width) keeps the sketch's orientation or reports the flip; seen failing first on today's solve. Fusion's behaviour on a dimension edit that would mirror the sketch is researched first (Autodesk's words), else a Confirm row built to this reading; the message's wording is the session's (decision 101 c).
- E16: a test imports every module of `jjcad` and asserts, through `importlib.metadata`, that no loaded distribution's licence is GPL or AGPL (the allowed list named in the test); seen failing first with a GPL stub distribution on the path.
- E11: a STEP import on the Job class reports progress, cancels within a second and leaves the document unchanged; the window answers a click during the import (a real-input test); a worker that crashes gives a clean error object.
- E12: a manifest with an API range outside the running major is refused with its sentence; a third-party add-on importing `jjcad.ui` is refused at load; a file saved with an unknown feature type opens with a placeholder and saves it back unchanged (the migration test opens an older sample file, rule 6).
- E13: a crash after an edit is followed by a restore prompt at the next launch that gives the edit back; a save keeps the previous file as `.bak`.
- E14: the 10 x 10 pattern of a four-line rectangle solves and diagnoses within its tier's budget on the per-piece path (a timing test, the faster of two timings); a 2,000-segment free outline's diagnosis stays under the agreed bound or the diagnosis is deferred with a message.
- E15: a crafted SVG with a thousand-fold `use` fan-out is refused in one sentence within a second; a crafted file growing a hundredfold under expat is refused below 8 MiB; the Insert SVG preview of 2,000 Beziers drags at or above 14 frames a second (a timing test).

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
- Every Phase 2 test still passes (`pytest` locally: 2127 at `1cbc166`; the hosted run 540 counts 2109 because the runner deselects 18 ui tests) and every hands-on script of chunks 1 to 6 reads PASS on the new command layer.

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

**Sessions** (five items at most each, a planned hand-off, decisions 141 and 155)

| Session | Items | What it leaves |
|---|---|---|
| Phase 2.5 session 1 | E1, E2, E3, E4, E5 | the registry, handles, transactions, permissions, headless parity: the layer itself |
| Phase 2.5 session 2 | E6, E7, E8, E9, E10 | error objects, the query API, the stdio MCP server, B12 and B2 recorded, B3 |
| Phase 2.5 session 3 | E11, E12, E13, E14, E15 | the Job class, the manifest, autosave, the sketch costs, import hardening |
| Phase 2.5 close-out | E16 (the licensing rule's test; its text is C2 and H2), the whole `p25c1.py` by real input, `handson_check.py --all` (chunks 1 to 6 on the new layer), the wheel-audit table and ABI line (group T13), the merge (decision 182) | Phase 3's planning starts |

Where this departs from the blueprint's Phase 2.5 table: its machine definitions and post packages move to Phase 5.5 and Phase 9 (D2), its immutable microversion history is not built (D3), its main-thread marshalling is part of E1 and E8 (the registry's execute runs on the main thread when the window is up, directly when headless).

## 4. Chunk 6b: the sketcher's polish

Chunk 6b was created on 2026-10-24 (correction E, `docs/PHASE2-PLAN.md`) for the small Fusion behaviours that belong to Phase 2 but to no modify tool, and decision 98 left its placement to this plan. It is the Phase 2 close, so it comes before Phase 2.5 (the charter's section 3, item 1: "Phase 2 close ..., then the Phase 2.5 engine foundations"), in two parts (S4), each on the one branch `phase-2-chunk-6b`: 6b-1 the defects, the method items and the every-chunk script run; 6b-2 the parity rows. Every UI item writes its hands-on steps into `tools/handson/p2c6b.py` and runs them at its end (decision 186); the close-out session runs the whole script and merges (decisions 181, 182).

### 4.1 Chunk 6b-1: defects, method, the every-chunk run

| Item | What | Source | Research first? |
|---|---|---|---|
| N1 | The every-chunk script run `python tools/handson_check.py --all` after X21's screen-scale change, every changed view read and promoted with its cause (decision 185), the text caret hidden before a grab (S151); first, as gap 21 asks | gaps 21, S151, decision 185 | no |
| N2 | The quick gate's test selection (about 7 minutes a code commit today) made faster and still reliable: `tools/gate_map.py`'s map measured and cut; decision 113's trigger 5; the first method item, as decision 172 asks | decision 172 | no |
| N3 | `tools/make_prompt.py` learns decision 182's merge block for a chunk's closing prompt (every step PASS and green runs, then the fast-forward, pushed by sha, `main`'s run green) | gap 20 | no |
| N4 | P37: after a refused Move/Copy the canvas still previews the move at the refused place | decision 184 | yes: Autodesk's words, else a Confirm row |
| N5 | P38 with decision 150's thirteen views: the status bar keeps a finished command's last prompt or refusal | decision 184; S67, decision 150 | yes: Autodesk's words, else a Confirm row |
| N6 | P35: Fillet on two lines that do not meet, fixed to Fusion's behaviour if Fusion lengthens or trims them | decisions 178, 180 (U79) | yes: the research assistant settles it first |
| N7 | P36: a user parameter's own unit (in, cm, m, ft, Text, No unit), a schema change with its migration test | decision 179; S175 | no (reference 10.5) |
| N8 | S150: a bare number assigned through the API to a length parameter writes "mm" in a non-millimetre document | S150, group T59 | no |
| N9 | S166: a dragged source's offset copies seated after a first solve without the links, so a long Translate reaches its full distance | S166 | no |
| N10 | Decisions 136 and 145: the toolbar row 10 px shorter after the first sketch, and Finish Sketch restoring the camera with the saved canvas's aspect (2.4 percent taller until the next resize) | decisions 136, 145; S190 | no |
| N11 | Decisions 60, 92 and 93: the no-timer message rule on the dimension value box and Change Parameters; a refusal clears when its field holds a valid value; a lone pattern copy's drag refused with a message pointing to the seed (Confirm row U77) | PHASE2-PLAN chunk 6b | no |
| N12 | Chunk 4 findings (b) and (c): the right column widening about 60 px when Change Parameters opens; a closed spline through four points turning sharply at its last fit point | PHASE2-PLAN chunk 6b | no |
| N13 | Chunk 4 finding (d), the nine cosmetics: stacked badges under the rectangles' centre, the grid through a selected profile's fill, a dimension under the ViewCube after reopening, the see-through unsaved-changes prompt, value boxes over the preview, "Comme" and "Change Paran" cut at 1366 px, the strip's field shrinking, no caption backgrounds | PHASE2-PLAN chunk 6b | no |
| N14 | The running tool's button scrolled out of the Sketch row at 1366 px (with P26's panels, N22; if 6b-1 reaches it first the row is scrolled back) | decision 145 (session C4's open point 1), with P26 | no |
| N15 | Test-only: the mirror selector test's two weak points (decision 119); Q13's three minors (decision 134); the solver-case floor raised from 70 to the ROADMAP's 100; p2c4 step 9's caption read (S82) | decisions 119, 134; section 2 | no |

Sessions: 6b-1 session 1 (N1, N2, N3, N4, N5), session 2 (N6, N7, N8, N9, N10), session 3 (N11, N12, N13, N14, N15). The `--all` run is the chunk's first item (gap 21) and the quick gate its first method item (decision 172): both hold. N4 to N6 need the research assistant's rows before their session; the planner chat sequences them after N1 to N3 so nothing waits.

### 4.2 Chunk 6b-2: the parity rows

| Item | Backlog row | Research first? |
|---|---|---|
| N16 | P1: Line's press-drag perpendicular arc (reference 5.1) | no |
| N17 | P3: the curvature comb's density and scale settings (5.8) | no |
| N18 | P4: 2-Tangent Circle accepting arcs and circles, kept as a Confirm row (5.3 UNCONFIRMED) | no |
| N19 | P5: the Midpoint snap and constraint on arcs (9.2) | no |
| N20 | P14: Grid Settings, adaptive or fixed spacing with subdivisions (2.2), with S189 note 2 (the grid's scale read along x only) | no |
| N21 | P22 and P30: a tangent circle's badges each near their own touch point; Mirror's Symmetry badges near the pairs they tie (decision 80) | yes: Fusion's badge placement |
| N22 | P26: Fusion's toolbar panels, each label opening a dropdown of all its tools, only the default icons on the row, so the Sketch tab fits 1366 x 768 (decision 44) | yes: which icons each panel shows by default |
| N23 | P27: Symmetric on two lines joined at a point on the line of symmetry accepted (Confirm row U73, decision 58) | no |
| N24 | P28: the camera a new design opens with (decision 68) | yes |
| N25 | P29: the pattern dialogs' Suppress setting (decision 73; 1366 x 768 fit, decisions 43 and 62) | yes |
| N26 | P33: Change Active Units as Fusion's whole (Centimeter, Meter, Foot; Set as Default; Preferences > Default Units) | no |
| N27 | P34: Create Sketch's plane picked in the Browser (decision 177) | yes |
| N28 | P24: Extend that meets a collinear curve merges the two (the Fusion API's words) | no (settled by the API reference) |
| N29 | P25: Offset of a convex corner between a spline and a neighbour on the outside; built only if the research settles Fusion's corner rule, else it stays refused and moves to Phase 4 | yes |
| N30 | KG23, conditional: Insert DXF previews the drawing on the canvas before OK, built only if the research assistant finds Autodesk's words that Fusion previews; else closed as a Confirm row (X4 places on OK) | yes (S190) |

Sessions: 6b-2 session 4 (N16 to N20), session 5 (N21 to N25), session 6 (N26 to N30). Then the close-out session: the whole `p2c6b.py` by real input, `handson_check.py --all`, the merge.

### 4.3 Where chunk 6b sits, and why

Before Phase 2.5, by the charter's section 3 (item 1: the Phase 2 close, then Phase 2.5) and decision 98 (Block C places chunk 6b); this is not an open question. The order also serves the work: the defects P35 to P38 are what Dwayne sees today and decisions 178, 179 and 184 say "no later than chunk 6b"; the `--all` run gives a clean baseline of every chunk's views before the command layer moves every command (Phase 2.5's regression check is those scripts); the method items N2 and N3 make Phase 2.5's sessions cheaper. The parity rows were placed in 6b by decisions 44, 58, 68, 73 and 80, and this plan keeps them there rather than open a chunk 6c. Size: 30 items (one conditional), six sessions and a close-out, about six days at the measured pace (section 5).

### 4.4 The backlog rows P2 to P38, each placed

| Row | Placement | Why |
|---|---|---|
| P1, P3, P4, P5, P14, P22, P26, P27, P28, P29, P30 | chunk 6b-2 (N16 to N25) | as decided (decisions 44, 58, 68, 73, 80; correction E) |
| P2 (G2 spline to spline), P7 (control-point spline), P8 (conic), P13 (scale sketch on first dimension) | Phase 3, chunk 1 (Q8) | pattern drafting draws with these; Phase 3's first chunk is the sketcher's last feature chunk before leather |
| P6 (arc sweep dimension), P15 (Edit Polygon), P21 (cursor tool icon) | closed as not Fusion behaviour (Q7) | the research found no Autodesk source for any of the three (P6: the dimension tool gives an arc its radius, no sweep; P15: one unreproduced report; P21: one user report) |
| P9 (Text On Path), P10 (Freeform and Paint selection), P11 (selection filters), P12 (Change Parameters' Favorites, search, CSV), P16 (self-crossing spline splits its profile) | Phase 4's sketch chunk, with F1 to F7 (Q8) | they lean on the 3D selection model and the Phase 4 dialogs |
| P17, P18, P19, P20, P23 | built | as the backlog records |
| P24 | chunk 6b-2 (N28) | the Fusion API's own words settle it |
| P25 | research, then chunk 6b-2 (N29) or Phase 4 | reference 6.5 names no corner rule |
| P31 (SVG text as a text object) | research, then Phase 3 chunk 1 | an import polish for pattern files; no Autodesk page yet |
| P32 (DXF TEXT and MTEXT as editable text, a JJ CAD addition) | Phase 3 chunk 1 | pattern files carry labels; a labelled departure Dwayne asked for |
| P33 | chunk 6b-2 (N26) | small, beside P23's dialog |
| P34 | chunk 6b-2 (N27) | as decided (decision 177), research first |
| P35, P36 | chunk 6b-1 (N6, N7) | decisions 178, 179 |
| P37, P38 | chunk 6b-1 (N4, N5) | decision 184 |
| F1 to F7 | Phase 4 (R6 writes them into its features) | as placed |
| A1, A2 | Phase 14 (R17) | as placed |

## 5. The laser and knife lane (decision 106)

Decision 106 (Dwayne, 2026-10-29): the laser, knife and plotter output lane comes after full 3D solids and 3D printing, unless this plan shows that the machines, due about three months after 2026-10-29 (about the end of January 2027), would sit unused; then a thin lane comes earlier, and Dwayne decides.

### 5.1 The measured pace

The figures the dates rest on, read on 2026-11-03:

| Measure | Figure | Where read |
|---|---|---|
| Items passed, chunk 6 (harness, method v2, DXF and SVG) | 42 items, 2026-10-29 to 2026-11-03: 10, 4, 9, 6, 7, 6 a day | `python tools/items.py metrics --offline` |
| Sessions a day (hand-off commits), 2026-10-17 to 2026-11-03 | 2 to 10 a day, 73 in 18 days (about 4 a day) | `git log --since=2026-10-17 --format="%ad %s" --date=short`, the lines naming a hand-off, counted |
| Phase 2, chunks 1 to 6 | 17 days (chunk 1 merged 2026-10-17, chunk 6 merged 2026-11-03) | STATUS.md's Phase 2 heading; `main` at `1cbc166` |
| Rework | 11 fix commits of 110 item commits (10 %) | `items.py metrics --offline` |
| Dwayne-minutes per item | 94.4 (14 answered questions, 3,965 minutes from asked to answered; about 283 minutes a question) | `items.py metrics --offline` |

Two paces are used below: the measured pace, rounded down to 6 items a day (the chunk 6 average is 7.0: 42 items in six days; the rounding is the margin for planning and research waits), and a slower pace of 4 items a day, because Phase 4's fillets and booleans on OCCT are the least predictable work ahead, and because every phase from here is planned by the planner chat with the research assistant's rows first.

### 5.2 What each phase holds and when it lands

Sizes are this plan's estimates in items (five to a session), from the ROADMAP feature lists, the backlog rows this plan places and the bundle's additions; the planner chat's SPECs replace them phase by phase. The rule the dates follow: each step takes its items divided by the pace, rounded up to whole days, plus one day for each of its chunks' close-out sessions (the script run and the merge), counted from 2026-11-05 (the day the approved changes are applied) with no days off.

| Step | Items (estimate) | Chunks | Measured pace (6 a day): done by | Slower pace (4 a day): done by |
|---|---|---|---|---|
| The planner chat puts this plan to Dwayne; the next session applies the approved changes | 1 session | | 2026-11-05 | 2026-11-05 |
| Chunk 6b, in two parts (section 4): 6b-1 the defects, the method items and the every-chunk script run; 6b-2 the parity rows; six sessions and a close-out | 30 | 1 | 2026-11-11 | 2026-11-14 |
| Phase 2.5, Engine foundations (section 3): three sessions and a close-out | 15 | 1 | 2026-11-15 | 2026-11-19 |
| Phase 3, leather patterns, with the bundle's additions (the nesting engine test, the yield report with cost, part-in-part, the fold and skive allowances, Insert Canvas, the sketch rows of Q8) and the thin output lane of 5.3 | 55 | 3 | 2026-11-28 | 2026-12-06 |
| Phase 4, full 3D solids (the ROADMAP's list, F1 to F7 and the Q8 rows, the SolidCraft oracle corpus and naming ladder, the OCCT 8 move if approved) | 90 | 4 | 2026-12-17 | 2027-01-02 |
| Phase 5, 3D printing | 20 | 1 | 2026-12-22 | 2027-01-08 |
| The output lane in full (section 6 calls it Phase 5.5): the editable toolpath format, laser, drag and tangential knife and plotter operations, kerf, lead-ins, tabs, cut order, preview with time, GRBL, grblHAL, Ruida, HPGL and DMPL output, machine connect and streaming, the ganged gantry | 30 | 1 | 2026-12-28 | 2027-01-17 |
| Phase 9 part 1, 2.5D CAM (face, contour, pocket, drill, adaptive; posts on the versioned post API) | 40 | 2 | 2027-01-06 | 2027-01-29 |

Worked: chunk 6b is 30 items at 6 a day, 5 days, plus 1 close-out day, 6 days from 2026-11-05, so 2026-11-11; at 4 a day, 8 days plus 1, 2026-11-14. Holidays are not in the table: the slower pace is the allowance for them and for Phase 4's risk together.

### 5.3 The reading and the recommendation

At either pace the full output lane lands before the end of January 2027: the machines would not sit unused if the measured order holds, and the risk is in one place, Phase 4's size. Three facts make a thin lane cheap anyway:

1. Phase 3 already outputs layered DXF, SVG and HPGL, a tiled 1:1 PDF and clicker-die outlines (ROADMAP Phase 3, Features). HPGL (and DMPL) is what Summa-class knife cutters and plotters accept, and DXF or SVG is what LightBurn imports to drive a Ruida or GRBL laser.
2. A companion link, the pattern the ROADMAP already uses for slicers (Phase 5, "send to PrusaSlicer or OrcaSlicer with a chosen profile") and for Blender and KiCad (Phase 12), fits LightBurn: one click writes the layered file with the line roles as LightBurn layers and opens it there.
3. The kerf, lead-in, tab and cut-order settings of the full lane are LightBurn's to apply meanwhile; nothing is built twice, because the full lane's toolpath format replaces the companion only when JJ CAD drives the laser itself.

**Recommendation (open question 1 in section 8):** keep decision 106's order, and make the thin lane part of Phase 3's last chunk, as three items: (1) the layered DXF and SVG written with the line roles as named layers and a one-click "Send to LightBurn" companion link; (2) HPGL and DMPL output for the knife cutter and plotter with a direct send over the machine's port where the vendor's documentation allows it, else a file; (3) the hands-on script step that cuts a card holder's outline file on each machine when it arrives (a step marked "machine not here" until then). The full lane stays where decision 106 put it, after Phase 5, as Phase 5.5 (section 6, change R2). The alternative is the research review's Phase 3.5 (the full lane before solids), which buys about four weeks of earlier machine use at the measured pace against decision 105's "3D is core": not recommended, because the thin lane gives the machines work from Phase 3's end and the full lane's dates meet the machines anyway.

## 6. The proposed changes, each with its before and after

Each change can be approved on its own; the next session applies the approved ones in one commit per file, naming the decision numbers Dwayne's approvals get (187 onward, recorded in `docs/status/phase-2-closeout-decisions.md`). Changes only add: a new section, a new row, a new sentence; a line that no longer applies is kept and marked "Superseded 2026-11-03: see <section>". Nothing is deleted. "Before" quotes the file at `9b53c4e`, this branch's step 0 commit (it added backlog rows P37 and P38, rewrote CLAUDE.md's Goldens bullet for decision 185 and amended the charter's heading and its section 5 per-item gates for decision 186; no other line quoted here changed between `1cbc166` and `9b53c4e`). For a change that only adds, "Before" quotes the line the new text follows. A change inside the charter's section 4 (H2, H3) touches invariant 3's guarded text, so the applying commit carries `Invariants: decision N` as `tools/verify_report.py` requires. Changes C5 and C6 are written by the next session with the marker "from Phase 2.5 item E11 (E12)" and bind once that item passes.

### 6.1 ROADMAP.md

**R1. The gate rule and the hands-on script steps.**
Before (line 9): `**Gate rule.** A phase starts only after the previous phase passes all of its automated tests and Dwayne has completed its hands-on check.`
After: the line kept, then: `Superseded 2026-11-03 for the hands-on check: see "Hands-on script steps" below (decisions 181, 186).` and a new paragraph: `**Hands-on script steps (decisions 181, 186).** Every chunk's hands-on checklist is written as steps of its hands-on script (tools/handson/), each UI item runs its own steps by real input at its end, and the chunk's close-out session runs the whole script and reads every view; a phase closes when every step reads PASS and its runs are green, and the close-out session fast-forwards it into main (decision 182). A step that needs the shop (a printed cube measured, a cut in leather) is a shop step: the script writes the file and checks it on screen; the shop result is recorded in STATUS.md when Dwayne has it and is not a gate.`

**R2. The build order.** Before (the lines it goes between): line 7 `3. **Companion programs**: separate free tools launched from the app with automatic file handoff, used where a dedicated program gives a better result than building our own.` and line 9 `**Gate rule.** ...`.
After, inserted between them: `## Build order (decisions 105 to 107, 2026-10-29; the lane under decision 106)` with: `An order of building, not of importance: 3D is core (decision 105). 1. Phase 2 close: chunk 6b (the sketcher's polish). 2. Phase 2.5 Engine foundations; it gates Phase 3 with its items E1 to E6. 3. Phase 3 Leather, with the thin output lane in its last chunk (Send to LightBurn, HPGL and DMPL) [pending Q1]. 4. Phase 4 Solid modeling and timeline. 5. Phase 5 3D printing. 6. Phase 5.5 Laser, knife and plotter output with machine connect. 7. Phase 9 part 1, 2.5D CAM. 8. Phases 6, 7, 8, then Phase 9 part 2, then Stage D. Packs (the Packs table) come any time after the phase they lean on. The Phase 2.5 close-out planning restates each phase's size against the machines' arrival (section 5 of the close-out plan).`

**R3. Phase 2.5.** Before (the line it follows): Phase 2's last line, `**Hands-on check:** draw and fully dimension a bracket profile and a card-holder outline.` (line 78), before the `---` and `## Stage B: First modules`.
After: a new section `### Phase 2.5: Engine foundations` holding this plan's section 3 (Features E1 to E16, Tests, Pass criteria, Hands-on script steps, Sessions), the item ids kept so the SPEC can cite them.

**R4. The "Hands-on check" lines.** Each line kept and followed by a script-steps line; Phases 10 to 14 have no such line, so their new line goes after the phase's last line.
- Phase 0, before (line 36): `**Hands-on check:** install from a clean clone using the commands in \`CLAUDE.md\`.` Phase 1, before (line 55): `**Hands-on check:** open a sample STEP part, orbit it, select faces, and confirm it feels like Fusion.` After each: `Hands-on script steps: done by hand before decision 181 (2026-10-11 and 2026-10-17); the chunk scripts chunk5 (tools/handson/chunk5.py, Phase 1 chunk 5) and p2c1 to p2c6 cover their regions since.`
- Phase 2, before (line 78): `**Hands-on check:** draw and fully dimension a bracket profile and a card-holder outline.` After: `Superseded 2026-11-03: see Hands-on script steps; done as tools/handson/p2c6.py steps 1 and 4, both PASS (STATUS.md, 2026-11-03, decision 181).`
- Phase 3, before (line 108): `**Hands-on check:** print, cut, and stitch one card holder from the output.` After: `Hands-on script steps: the card holder's pattern drafted, nested and written as DXF, SVG, HPGL and the tiled PDF, each read back and measured on screen; the shop step: Dwayne prints, cuts and stitches it (recorded, not a gate).`
- Phase 4, before (line 137): `**Hands-on check:** model a real part from the shop, change three dimensions, confirm nothing breaks.` After: `Hands-on script steps: a shop part modelled by script with three dimension changes, the timeline and the state dump read after each; the shop step: the same part by hand once.`
- Phase 5, before (line 154): `**Hands-on check:** print a 20 mm calibration cube; it measures within 0.1 mm.` After: `Hands-on script steps: the 20 mm cube exported as 3MF and sliced by the companion, the G-code's layer count read; the shop step: the printed cube measured (within 0.1 mm).`
- Phase 6, before (line 165): `**Hands-on check:** assemble a hinge and drive it.` After: `Hands-on script steps: the hinge assembled and driven by script, the joint's limit read.`
- Phase 7, before (line 171): `**Hands-on check:** compare a flattened last against a taped real last.` After: `Hands-on script steps: the flattened last compared with the taped last's scan on screen; the shop step: the taped last.`
- Phase 8, before (line 177): `**Hands-on check:** produce a shop drawing for a Phase 4 part.` After: `Hands-on script steps: the shop drawing produced and its PDF measured on screen; the shop step: the print.`
- Phase 9, before (line 192): `**Hands-on check:** air cut, then a cut in foam or scrap leather.` After: `Hands-on script steps: the air cut's G-code simulated and posted, the preview equal to the post; the shop steps: the air cut, then foam or scrap leather.`
- Phases 10 to 14: after each phase's last line, `Hands-on script steps: written with the phase's plan (decision 181).`
- Phase 5.5 (new, R8) carries its own line.

**R5. Phase 3 additions.** Before (the line each list's addition follows): Features' last bullet (line 95) `- Output: layered DXF, SVG, HPGL, tiled 1:1 PDF with calibration square, clicker-die outlines`; Tests' last bullet (line 101) `- Yield regression on a fixed hide and piece set`; Pass criteria's last bullet (line 106) `- Printed calibration square within 0.25 mm`.
After, appended to Features: `- Fold and skive allowances as parametric offsets, like the seam allowance (the 3D fold preview stays Phase 7)`, `- Nesting: part-in-part, a Quick Nest distinct from the full run, stretch zones, cost per part in the yield report; the nesting-engine test at the phase's start [a dependency decision for Dwayne at Phase 3's planning: the own NFP and genetic nester against jagua-rs's bin-packing engine (MPL-2.0) with an own optimizer through PyO3; spyrrow (MIT) for rectangular stock; section 9 of the close-out plan]`, `- The thin output lane [Q1]: layered DXF and SVG with the line roles as named layers and a one-click Send to LightBurn companion link; HPGL and DMPL for the Summa-class knife cutter and plotter, sent over the machine's port where the vendor documents it, else a file; registration marks`, `- Insert Canvas (a photo to trace, calibrated) (P41); DXF TEXT and MTEXT as editable sketch text (P32); SVG text as a text object if research settles it (P31)`, `- Control-point spline, conic curve, curvature (G2) spline to spline, the scale-on-first-dimension preference (P7, P8, P2, P13) [Q8]`, `- The bundled assistant add-on's first release (Ask mode over the query API) and the MCP add-on's live-app transport (the close-out plan's E8 and D1); product skills shipped with it`. Appended to Tests: `- The nesting-engine test: the same hide and piece set through each candidate, yield and time recorded`, `- The thin lane's files read back by LightBurn's importer (a DXF with named layers) and a HPGL parser`. Appended to Pass criteria: `- A card holder nested on a hide with one defect zone, none of its pieces on the defect`, `- The HPGL file cuts the card holder's outline on the knife when it arrives (a shop step)`.

**R6. Phase 4 additions.** Before: Features' last bullet (line 120) `- Import and export: STEP, IGES, STL, 3MF, OBJ`; Tests' last bullet (line 131) `- Import of the NIST model-based-engineering STEP test files`.
After, appended to Features: `- Primitives: cylinder, sphere, torus, coil, pipe (box exists as Phase 0 code); emboss; web; boundary fill; offset face; replace face; body scale; silhouette split; modelled thread; a Plastic line (rules, boss, lip, rest, snap fit)`, `- The fillet set: variable, rule, G2, chordal, setback, with a longer fallback ladder and the rule "fillet only un-merged boolean results"`, `- Construction geometry types: offset, angled, tangent and midplane planes; axes through edges, cylinders and two points; points; the Inspect panel's contents: measure, section, mass, centre of mass`, `- Named views; the undo depth (200 steps today) as a preference; a configurations table (rows, columns, rules, preview, activate) as the last chunk`, `- Sketch on a face, Project, Intersect, Include 3D Geometry, Slice, 3D sketch, Redefine Sketch Plane, a solid tool finishing the sketch (F1 to F7); selection filters, Select Through and Select By Boundary (P11), Freeform and Paint selection (P10), Text On Path (P9), Change Parameters' Favorites, search and CSV (P12), a self-crossing spline splitting its profile (P16) [Q8]`, `- Semantic selectors in the query API (a face by feature and role); the evaluation cache in regenerate (SolidCraft B8); the rest of the naming ladder (SolidCraft B5); a basic-and-advanced expander on the dialogs`, `- The OCCT 8 move at the phase's start, behind jjcad/kernel/ocp_compat.py, the golden geometry corpus run on both versions first [Q6]`, `- Imports widened: PLY and glTF`. Appended to Tests: `- tests/corpus: recipe.json and expected.json per reference part (volume, area, centre of mass, bounding box, face counts, Hausdorff against a reference STL), the expected values never taken from the program's own output (SolidCraft B6)`, `- The nightly action matrix: every operation on every face and edge of the corpus, the pass rate recorded and never allowed to fall (SolidCraft B7)`.

**R7. Phase 5 additions.** Before: Features' last bullet (line 144) `- Companion link: send to PrusaSlicer or OrcaSlicer with a chosen profile`; Tests' last bullet (line 148) `- Slicer command-line run produces G-code without errors`.
After, appended to Features: `- 3MF is the default hand-off; the slicer runs as a subprocess; a resin step (hollow, drains, supports); a layer and G-code preview with time and filament readouts; plates as projects; one "Make it" entry shared with the output lane`. Appended to Tests: `- Manifold and lib3mf arrive as pinned dependencies at this phase's planning (a decision for Dwayne)`.

**R8. Phase 5.5, new section.** Before (the line it follows): Phase 5's last line (line 154) `**Hands-on check:** print a 20 mm calibration cube; it measures within 0.1 mm.`, before the `---` and `## Stage C: Shop modules`.
After: `### Phase 5.5: Laser, knife and plotter output with machine connect (decision 106)` with Features: `- One editable toolpath format inside the .jjcad document: moves with operation, tool, feed, laser power, knife angle and lift flags; true arcs; shared with Phase 9`, `- Laser, drag-knife, tangential-knife and plotter operations: kerf as a cut setting applied in the toolpath, lead-ins, tabs, cut order (inner first, by priority, least travel), pierce dwell, knife overcut, corner lift and rotate, registration marks`, `- Preview with time in the viewer; the preview equals the post`, `- Machine definitions (TOML or JSON: kinematics, travel, axes, arc support, feeds, dialect, per-machine tolerances) and post-plus-machine packages; starter posts GRBL, grblHAL, Ruida (the reverse-engineered format, meerk40t's MIT writer as the reference), HPGL, DMPL`, `- Machine connect and streaming: the sender with resume from line, the G-code parser, level of detail for huge files; the 10 x 20 ft gantry's ganged auto-squared axes (grblHAL $8, $347 to $349)`, `- A material library (the shop library pack's first rows)`; Tests: `- Golden output per post on the card holder and the bracket; the preview's move list equal to the post's; a streamed file of a million moves without a stall (a timing test)`; Pass criteria: `- The same toolpath previewed, posted and streamed gives the same moves; a kerf change moves the cut and not the geometry`; `Hands-on script steps: a card holder's outline cut file written for the laser (Ruida and GRBL), the knife (HPGL, DMPL) and the plotter, each previewed with its time; the shop steps: one cut on each machine when it is here.`

**R9. Phase 6 additions.** Before (line 161): `**Features:** components and occurrences; joints (rigid, revolute, slider, cylindrical, planar, ball); as-built joints; interference check; bill of materials; exploded view.` and (line 162): `**Method:** SolveSpace solver for joint constraints. Start with rigid, revolute, and slider, then add the rest.`
After: the Features line kept and followed by `**Features (added 2026-11-03):** pin-slot joint, joint origin, joint limits, drive joints, motion link, rigid group, contact sets, the component command set (create, activate, ground, insert design with links), motion study, exploded-view animation, clearance, a standard-parts and fastener library with STEP insert (P42's home).` The Method line kept, marked `Superseded 2026-11-03 for the solver: see "Solver (2026-11-03)" in this phase.` and followed by `**Solver (2026-11-03):** decided by Dwayne at this phase's planning between the FreeCAD fork of OndselSolver (LGPL-2.1, active, last commit 2026-09-19) and SolveSpace libslvs in a worker process (it aborted the Python process in the Phase 2 spike); never in-process GPL code.`

**R10. Phase 7 additions.** Before (line 168): `**Features:** flange, bend, unfold, flat pattern with K-factor and bend tables; leather fold preview from fold lines to 3D with material thickness; flattening of developable surfaces; shoe-last flattening prototype using mesh flattening.`
After, a line under it: `**Features (added 2026-11-03):** hem, refold, a rules library, convert to sheet metal; Phase 7 owns the 3D fold and edge preview (Phase 3 has the 2D allowances).`

**R11. Phase 8 additions.** Before (line 174): `**Features:** sheets and title blocks; base, projected, section, and detail views; dimensions and notes; parts list; PDF and DXF export.` and (line 175): `**Tests:** visible-edge counts against golden values; scale check on exported PDF.`
After, lines under them: `**Features (added 2026-11-03):** GD&T feature-control frames and datums (ASME Y14.5 and ISO); automatic base and projected views with dimension placement on OCCT's hidden-line removal.` and `**Tests (added 2026-11-03):** a frame's text and symbols against a golden; the automatic views' visible-edge counts.`

**R12. Phase 9 additions.** Before: Features' last bullet (line 186) `- Post-processors: GRBL, LinuxCNC, Marlin, laser, knife, on a versioned post API`; the section's last line (line 192) `**Hands-on check:** air cut, then a cut in foam or scrap leather.`
After, appended to Features: `- The toolpath format of Phase 5.5 for milling; backplot with step-through; edit tools that re-post; G-code import into the format; arc fitting at a per-machine tolerance; the preview-equals-post rule; operation templates`, `- 2D: slot, trace, thread, bore, circular, 2D chamfer; 3D beyond parallel and waterline: scallop, pencil, steep and shallow, adaptive, horizontal; rest machining; feature recognition later`, `- Tri-dexel stock simulation with holder, shank and fixture collision; mesh as CAM input`, `- Posts: LinuxCNC, Mach4 (its G-code manual), Masso (docs.masso.com.au/supported-g-codes and cam-post-processors), Klipper; a deterministic G-code limit check against the machine definition; the shop library of materials, tools and machines`, `- OpenCAMLib as a dependency decision for Dwayne at this phase's planning: PyPI's newest wheel (2023.1.11) stops at CPython 3.11, so a source build for 3.12 or another 3D engine`. After the hands-on lines (R4), a new subsection `### Phase 9b: Lathe and 4- and 5-axis` with `**Features:** turning profile to post; a fourth axis; machine kinematics files; huge-file streaming.` and `**Pass criteria:** a turned part's G-code matches its reference.`

**R13. Phase 10 additions.** Before (line 199): `**Features:** patch, loft, offset, trim, extend, and stitch surfaces; thicken; mesh remesh and reduce; mesh to solid for simple meshes.`
After, lines under it: `**Features (added 2026-11-03):** zebra, draft, curvature-map and continuity analyses; surface fillet; ruled, surface extrude, revolve and sweep, reverse normal, unstitch, untrim; native subdivision surfaces on OpenSubdiv, a dependency decision for Dwayne at this phase's planning, taken after the Blender bridge is in use (scope decision S1, scope-blender-electronics-cloud.md).` and `**Tests:** a surface checklist test over the 19 surface commands of the SolidCraft list, each built or on the Not Fusion list.`

**R14. Phase 11 addition.** Before (line 203): `**Features:** linear static and modal studies using Gmsh for meshing and CalculiX for solving, with loads, constraints, and results shown inside the app.`
After, a line under it: `**Features (added 2026-11-03):** thermal studies, through the simulation-lite pack after Phase 5 (the Packs table).`

**R15. Phase 12 extended with the companion bridges.** Before (lines 207 to 212), the table: `| Photoreal rendering | Blender | Export mesh with materials, open in Blender |`, `| Organic sculpting | Blender | Round trip: mesh out, mesh back in as a body |`, `| Electronics | KiCad | Import board STEP into an assembly; export enclosure outline to KiCad |`, `| Version history | Git | Hidden behind a Versions panel |`.
After: the two Blender rows kept, each marked `Superseded 2026-11-03: see "The Blender bridge" below`; the KiCad row kept and marked `Superseded 2026-11-03: see "Electronics" below`; the Git row kept. Appended after the table: `**The Blender bridge (scope decision S1, scope-blender-electronics-cloud.md, 2026-10-25).** A JJ CAD add-on inside Blender giving it a "JJ Organic" workspace; a local socket; send a body as a mesh, pull the mesh back as a body; background renders and turntables; an optional MCP so an assistant can script Blender; the add-on carries its own GPL licence file; no Blender inside JJ CAD.` `**Electronics (scope decision S2, 2026-10-25), after Phase 6.** 12a: the sketch outline and holes written to .kicad_pcb by a thin S-expression writer of our own (Edge.Cuts, mounting holes), the board's STEP back into the assembly, a render preview through kicad-cli, a sketch-point to footprint map for re-sync. 12b: kicad-python over KiCad's IPC API (a dependency decision for Dwayne at its planning), Edge.Cuts live, part positions both ways, out-of-sync markers; never the old in-process pcbnew module. 12c: a JJ CAD electronics browser, a device library with vendor part search, a guided new-board wizard, one-click fab outputs through KiCad's batch jobs, SPICE and ERC through KiCad; KiCad's editors open from JJ CAD and are never re-implemented.` `**Versions (scope decision S3, 2026-10-25):** the Versions panel over the PC's Git repository, a test that a saved version restores; no sync, no cloud.`

**R16. Phase 13 additions.** Before (line 218): `**Pass criteria:** a standard bracket benchmark converges to the expected shape and passes a Phase 11 stress check.`
After, a line under it: `**Later rows (added 2026-11-03):** manufacturing constraints (overhang, minimum member, symmetry) and an outcome list to compare runs.`

**R17. Phase 14 additions.** Before (line 221): `**Features:** public API documentation; plugin template; Add-on Manager for installing, updating, and removing third-party add-ons; Windows installer; auto-update; file migrations; running CadQuery and build123d scripts.`
After, a line under it: `**Features (added 2026-11-03):** the Add-on Manager reads the manifest of Phase 2.5 (E12). Auto-update is optional, user-started and works offline (scope decision S3). Packaging: Velopack with PyInstaller --onedir or Nuitka, a dependency decision for Dwayne at this phase's planning (the research leans to PyInstaller), with a smoke test that the frozen executable's --step-worker path runs. A welcome card (recent files, units, machines, theme, no account), shop defaults and three guided lessons; the Preferences dialog (A1) with the S search extended over preferences and help topics and a "where it lives" column; Pin to Toolbar and the panels' default icons (A2, with P26); a light theme with colour-blind-safe status colours; raw scripting (CadQuery, build123d) in a sandboxed worker, off by default.`

**R18. The Packs table.** Before (the line it follows): Phase 14's last line (line 224) `**Pass criteria:** a sample third-party add-on installs, updates, and uninstalls cleanly; every older sample file opens.`, before the `---` and `## Out of scope`.
After: `### Packs (add-ons on the public API, any time after the phase they lean on)` and `| Pack | What | After |` with rows: `Shop library | materials, tools, machines, cut settings shared by Phases 5.5 and 9 | Phase 5.5`, `Inspection and measure | deviation map against a scan or a reference, first-article report, clearance | Phase 8`, `Visual scripting | a node editor over jjcad.api, each node a registered command | Phase 4`, `Simulation lite | linear static, modal and thermal through Gmsh and CalculiX in a worker | Phase 5`, `KiCad bridge | Phase 12's electronics as a pack, the front door in 12c | Phase 6`, `Scan-to-part | adapters for PLY, OBJ, STL, 3MF and E57 with units and scale confidence; Open3D clean-up, Manifold repair, RANSAC primitive fitting; the measured error recorded in the manifest; the hide scan into the nesting container; Open3D and COLMAP as dependency decisions for Dwayne at the pack's planning | Phase 5`, `Render | Blender Cycles in the background over the bridge; an in-app preview render as an option | Phase 12`.

**R19. The Not Fusion list.** Before (line 231), the last Out-of-scope bullet: `- Running existing Fusion 360 or FreeCAD add-ins (different internal APIs)`.
After, appended: `**Not Fusion: Dwayne decides.** SolidCraft has these; the SolidCraft comparison (fusion-vs-solidcraft-gaps.md, section 20) found no Fusion equivalent, unchecked against Autodesk's own pages: the research assistant confirms each before this list is final, and one that turns out to be a Fusion behaviour becomes a backlog row instead. Not planned unless Dwayne asks: sketch chamfers; Rounded Rectangle; Trim Along Path; Blend, Fair and Match surfaces; gear, rack, cam and screw joint relations (Fusion has Motion Link, placed in Phase 6 by R9); URDF export; perforate (sheet metal); frames and weldments; crash reports replayed as regression seeds.`

### 6.2 CLAUDE.md

**C1. Architecture rule 11, the language decision (Dwayne, 2026-10-23).** Before (the line it follows), rule 10: `10. **Untrusted imports** (STEP, outside mesh files) are validated and healed in a subprocess.`
After, a new line under it: `11. **Python on OCCT.** JJ CAD stays Python on OCCT; Rust only through PyO3 where the best library is Rust (nesting); SolidCraft and solidcore are design references, never dependencies; revisited only if Phase 4's oracle tests show OCCT failing where SolidCraft passes (Dwayne, 2026-10-23).`

**C2. The licensing firewall.** Before (Licensing notes): `- Personal use, so LGPL and GPL libraries are acceptable; PySide6 is LGPLv3, kept dynamically linked.`
After, a new bullet under it: `- The core and the public API are own code plus permissive or LGPL libraries; GPL and AGPL engines (slicers, SolveSpace libslvs, KiCad, Blender, Gmsh, CalculiX) run only as separate processes with a file or socket contract, never imported into the process; a Blender add-on carries its own GPL licence file (the decision Dwayne's approval of this change gets; held by Phase 2.5 item E16's test).`

**C3. The source ranking.** Before, the Fusion-first working rule's last sentence: `Every Fusion behaviour not built is on the backlog; none is dropped without Dwayne's decision.`
After, appended to the bullet: `Research inputs rank below Autodesk's own words for Fusion behaviour; SolidCraft ranks below Autodesk and above our own guess.`

**C4. The per-item script steps (decision 186).** Before, the Items working rule's last sentence: `One item at a time, five a session at most; the progress files ride with the next commit.`
After, appended to the bullet: `A UI item writes its hands-on script steps into the chunk's script as it is built and runs them by real input at its end with --steps, every view read, the verdict in items.py pass --explore (decision 186).`

**C5. Architecture rule 12, the worker rule (from Phase 2.5 item E11).** Before (the line it follows): rule 11 (C1), today rule 10.
After, a new line: `12. **Heavy work in workers.** Slicing, 3D CAM, stock simulation, nesting, scan reconstruction and large imports run in worker processes with progress and cancel on the Job class; the UI thread never runs heavy geometry (rule 10's subprocess is its first case). From Phase 2.5 item E11.`

**C6. Architecture rule 2 after Phase 2.5 (from item E12).** Before (rule 2): `2. **Everything is a plugin.** Every built-in command is registered through the same public plugin API a third party would use; built-in plugins may import core and ui directly, third-party plugins use the API only. If a built-in tool needs something the API lacks, extend the API (the refactor is revisited in Phase 2.5).`
After, appended to the line: `Phase 2.5 (item E12): a third-party add-on's imports are checked at load (decision 122); a built-in plugin's direct imports are measured and moved to the API where the move is cheap, the rest listed in docs/kb/04-plugin-api.md.`

### 6.3 The charter (`docs/research/jjcad-charter.md`)

**H1. Section 3, the build order.** Before (the line it follows), section 3's last line: `Fusion parity is filled in along the way, phase by phase, from the parity backlog and the gap list; no backlog row is dropped without Dwayne's decision.`
After, appended: `5. (2026-11-03, the Phase 2 close-out plan) The Phase 2 close is chunk 6b; Phase 2.5 gates Phase 3 with the command registry, stable handles, transactions, permission classes, headless parity and error objects; the output lane after Phase 5 is Phase 5.5, and Phase 3's last chunk carries the thin lane (Send to LightBurn, HPGL and DMPL) [Q1]; the planner chat restates each phase's size at the Phase 2.5 close-out.`

**H2. Section 4, the licensing paragraph** (invariant 3's guarded text: the applying commit carries `Invariants: decision N`). Before: `Licensing: personal use, so LGPL and GPL libraries are acceptable (PySide6 is LGPLv3, kept dynamically linked); for nesting only MIT-licensed SVGnest or legacy Deepnest code (deepnest-next is AGPL).`
After, appended: `The core and the public API are own code plus permissive or LGPL libraries; GPL and AGPL engines run only as separate processes (the decision Dwayne's approval of this change gets).`

**H3. Section 4, the stack table** (each row its own approval; invariant 3's guarded text):
- H3a Nesting. Before: `| Nesting | Own no-fit-polygon + genetic algorithm nester (SVGnest method, MIT code only) |` After: the cell kept, appended: `Superseded 2026-11-03 in part: Dwayne decides at Phase 3's planning, on a measured test, between this and jagua-rs's bin-packing engine (MPL-2.0; irregular containers with holes and quality zones) with an own optimizer through PyO3; sparrow and its wrapper spyrrow (MIT, CPython 3.12 Windows wheels) solve strip packing only, so they serve rectangular stock, not a hide, and are part of that decision.`
- H3b Solver. Before: `| Sketch constraint solver | PlaneGCS first choice; SolveSpace \`libslvs\` as fallback and for assembly joints |` After, appended: `Assembly joints (Phase 6): the FreeCAD fork of OndselSolver (LGPL-2.1, active) or libslvs in a worker process, Dwayne's decision at Phase 6's planning; libslvs never in-process (it aborted Python in the Phase 2 spike). planegcs 0.9.6's licence is LGPL-2.1-or-later (PyPI, LICENSE, README; libraries.io's SSPL sidebar is its own error).`
- H3c A new row after the Nesting row: `| AI and MCP | The official MCP Python SDK (mcp, MIT; 2.3.0 speaks the 2026-07-28 revision over stdio and streamable HTTP; its Tasks extension is not implemented yet) [Q3]; vendor SDKs and a Windows Credential Manager binding decided by Dwayne at Phase 3's planning |`
- H3d Geometry kernel. Before: `| Geometry kernel | Open CASCADE (OCCT) through the \`cadquery-ocp\` (OCP) bindings |` After, appended: `OCCT 7.8 today (cadquery-ocp 7.8.1.1.post1, decision 124); the move to OCCT 8.0.1 (LGPL-2.1 with the Open CASCADE exception; cadquery-ocp 8.0.1.1.0 has a cp312 Windows wheel) at Phase 4's start behind one compat module, the golden geometry corpus run on both versions first [Q6].`
- H3e CAM. Before: `| CAM | Clipper2 for 2D, OpenCAMLib for 3D, Python post-processors |` After, appended: `OpenCAMLib (LGPL) publishes no CPython 3.12 wheel (PyPI stops at 3.11, 2023.1.11; its releases hold C++ zips only): a source build or another 3D engine, Dwayne's decision at Phase 9's planning.`

**H4. Section 2, the source ranking.** Before (the line it follows), section 2's last bullet: `- A departure from Fusion is allowed only for a JJ CAD addition Dwayne asked for, a feature placed in a later phase (the parity backlog), or behaviour research cannot settle. Never as a workaround for a bug or a library limit. Every departure is labelled.`
After, appended: `- Research inputs rank below Autodesk's own words for Fusion behaviour; SolidCraft ranks below Autodesk and above our own guess. Each later phase's planning re-surveys SolidCraft at a named commit, re-reads Fusion's release notes for the area, and keeps NOTICE beside any borrowed snippet.`

### 6.4 The backlog (`docs/research/fusion-parity-backlog.md`)

**K1. New row P39.** Before (the row it follows): P38's row, `| P38 | The status bar keeps a finished command's last prompt ...`.
After: `| P39 | AutoConstrain: Fusion suggests constraints for a sketch and the user accepts them (Fusion core since 2025; the blueprint's "AI suggests, human picks") | the Autodesk blog "AutoConstrain for Fusion is here" (autodesk.com/products/fusion-360/blog/autoconstrain-for-fusion-is-here/, via capability-blueprint.md line 498); capability-blueprint.md sections 3 and 4.6; fusion-vs-solidcraft-gaps.md section 1 | placed: an AI add-on after Phase 4; the seam (a command taking a proposed constraint set) in Phase 2.5 item E1 |`

**K2. Status cells changed.** Each cell kept, the new status appended after `2026-11-03:`; the Before is the cell as it reads today.
- P2, P7, P8, P9, P10, P11, P12, P13, P16, P21, P24: before `open to the Phase 2 close-out audit`.
- P6: before `open to the Phase 2 close-out audit (research done: §10.1 gives an arc its radius by D, no sweep)`. P15: before `open to the Phase 2 close-out audit (research done: one unreproduced report)`.
- P25: before `open to the Phase 2 close-out audit (decision 16 of 2026-10-25: stays refused with its message until the audit researches Fusion's corner rule, which §6.5 does not name)`.
- P31: before `research, then placed by Block C (Fusion's behaviour settled from Autodesk's sources first)`. P32: before `open: a JJ CAD addition, placed by Block C`. P33: before `open: found by chunk 6 item X2, placed by Block C`.
- P34: before `research, then placed: chunk 6b (the planner chat asks the research assistant; the merge does not wait)`. P35: before `research, then placed no later than chunk 6b (the research assistant settles Fusion's behaviour; a behaviour found wrong against Fusion is fixed, not kept)`. P36: before `placed no later than chunk 6b, as P35 (decision 179, Dwayne, 2026-11-03; the merge does not wait): found by chunk 6 item X17, a schema change (a parameter's unit kept per row)`. P37, P38: before `placed: chunk 6b (decision 184)`.
After, appended:
- P2, P7, P8, P13: `2026-11-03: placed: Phase 3 chunk 1 (Q8)`.
- P6: `2026-11-03: closed, not Fusion behaviour (Q7): the Sketch Dimension tool gives an arc its radius, no sweep (reference 10.1)`. P15, P21: `2026-11-03: closed, no Autodesk source found (Q7); reopened if the research assistant finds Autodesk's page`.
- P9, P10, P11, P12, P16: `2026-11-03: placed: Phase 4's sketch chunk, with F1 to F7 (Q8)`.
- P24: `2026-11-03: placed: chunk 6b-2 (N28); the Fusion API's words settle it`. P25: `2026-11-03: research (the research assistant settles Fusion's corner rule), then chunk 6b-2 (N29) if settled, else Phase 4`.
- P31: `2026-11-03: research, then Phase 3 chunk 1`. P32: `2026-11-03: placed: Phase 3 chunk 1 (a JJ CAD addition, labelled)`. P33: `2026-11-03: placed: chunk 6b-2 (N26)`.
- P34: `2026-11-03: placed: chunk 6b-2 (N27)`. P35, P36: `2026-11-03: placed: chunk 6b-1 (N6, N7)`. P37, P38: `2026-11-03: placed: chunk 6b-1 (N4, N5)`.

**K3. New rows P40 to P43**, after P39 (K1):
`| P40 | Copy, cut and paste of sketch geometry (Fusion's Edit menu and Ctrl+C, Ctrl+X, Ctrl+V inside a sketch) | fusion-vs-solidcraft-gaps.md section 1 (the SolidCraft comparison); Autodesk's page to be cited by the research assistant | research, then Phase 3 chunk 1 |`
`| P41 | Insert Canvas: a photo placed in the sketch and calibrated to a known length, to trace a pattern | Autodesk help "Insert Canvas" (to be cited by the research assistant); gaps.md section 1 row "Insert Canvas (image) and calibrate" | placed: Phase 3 chunk 1 |`
`| P42 | Insert McMaster-Carr part (a web catalogue inside Fusion) | gaps.md section 1 | open: with Phase 6's standard-parts library; needs the vendor's web catalogue, so Dwayne decides then |`
`| P43 | Decal: an image on a face | gaps.md section 1 | open: Phase 10 (appearance), with the Render pack |`

**K4. The "Later phases" paragraph.** Before (the line it follows): `Each later phase gets its own behaviour reference before planning, written the way \`fusion-sketcher-reference.md\` was (Fusion first, then the proven leader for tools Fusion lacks, such as LightBurn for laser and Zünd/Summa for knife cutting; see \`capability-blueprint.md\`). Their gaps are added here when those references exist.`
After, appended: `Each later phase's reference also takes the SolidCraft command list's section for its area (docs/research/solidcraft-command-list.md) as a checklist and the gap list's section (docs/research/fusion-vs-solidcraft-gaps.md): each command built, placed, or on the Not Fusion list (ROADMAP.md, Out of scope).`

## 7. Where this plan departs from a report, and where the reports disagree

| # | The reports | This plan, and why |
|---|---|---|
| D1 | MCP transport: the blueprint (4.2) says localhost streamable HTTP first with a stdio shim; SolidCraft B1 and known gap 13 say stdio first, HTTP later; the build review says the 2026-07-28 revision only, long jobs through the Tasks extension | Both, in order: Phase 2.5 ships a stdio server that runs the core headless on a document (the headless-parity proof, E8); Phase 3's bundled release adds streamable HTTP hosted by the running window (a stdio child process cannot be the open window). The official SDK 2.3.0 speaks the 2026-07-28 revision over both, but its Tasks extension is not implemented (python-sdk issue 2806, section 9), so long jobs use progress notifications and the Job class's own handles until it lands. |
| D2 | The blueprint's Phase 2.5 table puts machine definitions with kinematics and limits, and posts as script plus package, in Phase 2.5 | Moved to Phase 5.5 and 9 (R8, R12): no machine exists to test against before then; Phase 2.5 keeps the `machine` permission class and the manifest type `machine` as the hooks. |
| D3 | The blueprint wants an immutable microversion history with branch and merge (Onshape) in Phase 2.5 | Not built. Scope decision S3 (scope-blender-electronics-cloud.md) puts versions on the PC's Git (the Phase 12 Versions panel), and E3's transaction log gives the audit and replay the blueprint wants from it; the 200-step undo cap becomes a preference in Phase 4. An in-document branch and merge is a second version system beside Git. |
| D4 | native-code G puts the native build template (scikit-build-core, CMake, nanobind, one tiny module proven on Windows Actions) in the Sketcher stage | Deferred to the first native need (Q3): nothing native is planned before Phase 9's engines (Phase 3's nesting is Rust through PyO3 or pure Python, Phase 4 and 5 are OCCT and external engines), and the toolchain is a stack decision. |
| D5 | The build review says jagua-rs and sparrow through spyrrow replace the own nester, "a hide is a container with holes and quality zones" | Section 9's reading of the three repositories: sparrow and spyrrow solve strip packing only (a rectangular strip, no container shape, no zones); only jagua-rs's bin-packing model takes an irregular container with holes and quality zones, and the only optimizer in its repository is a left-bottom-fill heuristic. So the Phase 3 test compares the own NFP and genetic nester with jagua-rs's engine plus an optimizer of our own in Rust (PyO3, within the stack's rule), and spyrrow serves rectangular stock. The stack row changes only in part (H3a). |
| D6 | The blueprint numbers its phases 5 Assemblies, 6 Drawings, 7 Sheet metal, 8 Mesh and 3D print, 9 CAM, 10 Multi-axis; ROADMAP.md numbers 5 3D printing, 6 Assemblies, 7 Sheet metal, 8 Drawings, 9 CAM, 10 Surfaces | ROADMAP's numbering is kept throughout; the gap rows name the blueprint's number where they quote it. Lathe and multi-axis become Phase 9b, not a renumbering. |
| D7 | SolidCraft B2 keeps a redundant constraint, flagged with the constraints that determine it | Not copied: JJ CAD refuses a redundant constraint with Autodesk's approved wording (`tests/unit/sketch/test_constraints.py:158`, chunk 2's decision), and Fusion-first ranks Autodesk above SolidCraft. E9 adds the DOF-before-and-after test B2 describes as a check, nothing visible changes. |
| D8 | The blueprint proposes a Phase 2.5b "AI and automation core" | Folded into Phase 2.5 (the registry, the query API, the stdio server) and Phase 3's bundled add-ons; a separate phase would hold nothing the two do not. |
| D9 | The build review's Phase 3.5, a full 2D production lane before solids | Superseded by decision 106 before this plan; section 5 keeps the order and recommends the thin lane inside Phase 3 (Q1). |
| D10 | SolidCraft B12 asks for a `tools/ci_gate.py` and an import-direction test | Both exist as `tools/gate.py` with import-linter's layers contract and the five hooks (group T51); no new tool. B12's crash-replay seeds and B7's pass-rate ratchet come with E3's log and Phase 4's corpus. |
| D11 | gaps.md section 20 asks for a "Not Fusion: Dwayne decides" file under docs/research/phase-2-closeout/ | Kept inside ROADMAP's Out-of-scope section (R19), so it is approved and seen where every other scope line is. |
| D12 | ROADMAP's hands-on checks print, cut, stitch and measure | Decision 181 has Claude Code run every hands-on step; a physical act cannot be scripted, so R1 names it a shop step, recorded, not a gate. Dwayne approves this reading with R1. |
| D13 | native-code's bottom line: fix the five core interfaces "while still building the sketcher" | The sketcher is closed; they are Phase 2.5 items instead (E1 in session 1, E11 and E12 in session 3), all before any Phase 3 code. |
| D14 | SolidCraft section 7 places B3 in "the Phase 2 close-out (polish item) or Phase 4" | Phase 2.5 item E10, as the prompt's order (the six gating items, then B1, B12, B2 and B3) says. |
| D15 | gaps.md lines 51, 61 and 62 (Insert DXF / SVG into a sketch, Sketch units in document settings (P23), Export sketch as DXF) still read planned or backlog for chunk 6 | Built by chunk 6 (items X4, X7, X2, X5); the research assistant updates the cells (its document, not the repo's code). |
| D16 | The blueprint's error objects and the build review want codes and fix commands | Added beside the plain sentence, never in its place: invariant 4 keeps every message plain English (E6). |
| D17 | The charter's CAM row names OpenCAMLib as if available | Its PyPI wheels stop at CPython 3.11 (section 9); the row gains the fact and Phase 9's planning decides (H3e). |
| D18 | The build review asks for OndselSolver's state | The original repository is archived (2025-03-01); the FreeCAD fork is active (last commit 2026-09-19), LGPL-2.1 (H3b). |
| D19 | Known gap 18 names defusedxml as a possible dependency | Not recommended (Q3): its last release is 0.7.1 of 2021-03-08 (PSF licence, a single dormant maintainer); own guards in E15. |
| D20 | The blueprint puts the fold and edge preview in Phase 3 (P2), ROADMAP puts the leather fold preview in Phase 7, native-code in a leather pack | Phase 3 takes the 2D allowances (fold, skive) as parametric offsets; the 3D fold preview stays Phase 7 with the bodies it needs (R5, R10). |
| D21 | The blueprint's first-ten-minutes lesson and welcome card read as Phase 2.5 UX | Phase 14 (R17), after the tools the lessons teach exist; the default-units preference comes earlier with P33 (chunk 6b-2). |

## 8. Open questions for Dwayne

Only decision 101's stop list (a stack or dependency change) and product-facing points are here; everything else is settled as an S-entry (section 9). The recommendation is first, with its one-line reason, then the alternative.

**Q1. Where does the laser and knife lane go (decision 106)?**
- Recommended: keep the order (Phase 4, Phase 5, then Phase 5.5 the full lane) and put a thin lane in Phase 3's last chunk: layered DXF and SVG with a Send-to-LightBurn companion link, HPGL and DMPL for the knife and plotter, registration marks. Reason: at either pace (the measured and the slower) the full lane lands before the end of January 2027 (section 5), and the thin lane gives the laser and knife work from Phase 3's end for about three items.
- Alternative: the full lane as Phase 3.5, before solids (the build review's order): about four weeks earlier machine use at the measured pace, against decision 105's "3D is core".

**Q2. Withdrawn.** Chunk 6b's place before Phase 2.5 was drafted here as a question and is not one: the charter's section 3 (item 1, the Phase 2 close, then Phase 2.5) already orders it and decision 98 delegates the placement to this plan; the two-part split is S4. The number is kept so the references elsewhere stay right; seven questions remain.

**Q3. Phase 2.5's dependency and toolchain decisions (invariant 3).**
- Recommended: (a) add the official MCP Python SDK `mcp` 2.3.0 (MIT) for E8; (b) no `jsonschema` package: the registry's schemas use the subset a small own validator checks (types, required, enums, ranges); (c) no `defusedxml`: own guards in E15; (d) the native toolchain (MSVC Build Tools, scikit-build-core, CMake, nanobind) deferred to the first native need; (e) a Rust toolchain only if Phase 3's nesting test picks jagua-rs; (f) PySide6 pinned exactly at the installed 6.12.0 (the one unpinned runtime dependency). Reason: one new, maintained, permissive package now; everything else waits for a measured need.
- Alternative, letter by letter: (a) the stdio server written on the JSON-RPC wire format without the SDK, or E8 deferred to Phase 3's add-on; (b) `jsonschema` added now (MIT) and the schemas checked against the JSON Schema meta-schema; (c) `defusedxml` 0.7.1 added (PSF licence, last release 2021); (d) the native toolchain installed and proven on Windows Actions in Phase 2.5, as native-code G asks; (e) the Rust toolchain installed in Phase 2.5 ahead of the nesting test; (f) PySide6 left at `>=6.7` with the installed version recorded in STATUS.md.

**Q4. The large free piece's diagnosis (S115; E14).**
- Recommended: keep planegcs 0.9.6 and bound the diagnosis in our own code: above an equation count measured by E14's spike, the per-piece diagnosis is deferred with a plain message ("this outline is large: its free ends are coloured once you dimension it") and run on demand. Reason: no dependency change, the stall goes away, the figure comes from a spike before the limit is set.
- Alternative: a private planegcs wheel exposing a sparse QR for the diagnosis (a dependency change: our own build of the FreeCAD code, kept up at every planegcs release).

**Q5. Chunk 6b's two decision-184 defects (P37, P38): Fusion's behaviour where Autodesk is silent.**
- Recommended: the research assistant looks for Autodesk's words on what the canvas shows after a refused move and what the status bar shows after a command ends; if none, both become Confirm rows built to the least mechanism (the preview returns to the held place; the status bar clears when the command ends) and chunk 6b-1 builds them so (N4, N5). Reason: decision 184 says "researched first, else a Confirm row", and the two readings need no new mechanism.
- Alternative: hold N4 and N5 until Autodesk's words are found, chunk 6b-1 running without them.

**Q6. The OCCT 8 move (the build review's Kernel row).**
- Recommended: at Phase 4's start, as its first item, behind `jjcad/kernel/ocp_compat.py` with an import-linter contract, the golden geometry corpus (decision 107's four families) run on 7.8 and 8.0.1 first; cadquery-ocp 8.0.1.1.0 (cp312 Windows wheel), fillets only on un-merged boolean results. Reason: Phases 2.5 and 3 do not need it, and Phase 4 is where every result the move could change is tested anyway.
- Alternative: in Phase 2.5 (the earlier the move, the fewer goldens it changes); or stay on 7.8 for Phase 4 and move later; or 7.9 first (cadquery-ocp 7.9.3.1.1 has a cp312 Windows wheel, section 9): two moves and two corpus runs instead of one, which is why the review and this plan skip it.

**Q7. Close P6, P15 and P21 as not Fusion behaviour?**
- Recommended: close P6 as not Fusion behaviour (reference 10.1: the Sketch Dimension tool gives an arc its radius by D, no sweep dimension), and close P15 and P21 as unsourced (one unreproduced forum report; one user report; no Autodesk page), reopened if the research assistant finds Autodesk's page. Reason: the backlog's rule is that no row is dropped without Dwayne's decision, and what no source settles is not asserted as a Fusion fact.
- Alternative: keep all three open until the research assistant finds a source either way.

**Q8. Place the open sketch rows P2, P7, P8, P13 in Phase 3 chunk 1 and P9, P10, P11, P12, P16 in Phase 4's sketch chunk (with P31, P32 in Phase 3 chunk 1)?**
- Recommended: yes. Reason: pattern drafting draws with control-point splines, conics and G2 blends, and selection filters, paint selection, text on path and the parameters table's extras lean on Phase 4's selection model and dialogs.
- Alternative: a chunk 6c for all of them before Phase 3 (about three more sessions before leather starts).

## 9. Evidence: what was read, by which check, and what was settled on the way

**Method.** This session planned only: no code, no test, no reviewer round (decision 138, docs only). The research was run as one multi-agent workflow of 36 read-only subagents (decision 142): eight readers extracted every recommendation of the eight sources (473 rows), one merged them into 60 repository-check topics, ten checkers answered each topic from the repository with file lines and test names, ten skeptics re-opened every citation and corrected 23 of them (line slips, two wrong claims: a "no file matches" for `save_camera` and a stale sketch-command count; the corrected facts are in section 1), three readers took the decisions file, the Phase 2 plan and the Phase 2 gate, and four look-ups fetched the external facts of the "check before planning" items with their sources; 976 tool calls in 57 minutes. Every citation in sections 1 and 2 was opened by two agents; none was taken from memory.

**The external facts the "check before planning" items asked for** (each with its primary source, read 2026-11-03):

| Item | Fact | Source |
|---|---|---|
| jagua-rs, sparrow, spyrrow licences | MPL-2.0; MIT; MIT (PyPI's metadata for spyrrow is empty, the repository's LICENSE.txt is MIT) | github.com/JeroenGar/jagua-rs LICENSE and README; JeroenGar/sparrow LICENSE; PaulDL-RS/spyrrow LICENSE.txt, pyproject.toml, Cargo.toml |
| What sparrow and spyrrow solve | Strip packing only: a rectangular strip of fixed height, no container shape, no zones, item holes rejected; jagua-rs's bin-packing model takes irregular containers with holes (zones of quality 0) and quality zones with a minimum quality per item; its only shipped optimizer is the left-bottom-fill heuristic `lbf` | sparrow README ("2D irregular strip packing problems"), Cargo.toml (`features = ["spp"]`); jagua-rs `jagua-rs/src/io/ext_repr.rs` ("Holes in the container shape are treated as zones with quality 0"), `probs/spp/entities/strip.rs` ("a rectangular container with fixed height and variable width") |
| spyrrow wheels | 0.9.0 (2026-03-16): cp312 win_amd64 among 90 wheels; built with maturin and pyo3 | pypi.org/pypi/spyrrow/0.9.0/json |
| planegcs licence | LGPL-2.1-or-later in PyPI's metadata, the LICENSE at v0.9.6 and the README; libraries.io's "SSPL-1.0" sidebar matches nothing in the package | pypi.org/pypi/planegcs/0.9.6/json; github.com/spookylukey/planegcs LICENSE, pyproject.toml, README |
| OCCT 8.0.1 licence; cadquery-ocp 8 wheels | LGPL-2.1 with the Open CASCADE exception 1.0 (LICENSE_LGPL_21.txt, OCCT_LGPL_EXCEPTION.txt, tag V8.0.1, 2026-07-30); cadquery-ocp 8.0.1.1.0 has `cadquery_ocp-8.0.1.1.0-cp312-cp312-win_amd64.whl` (2026-10-05), requires Python 3.11 to 3.14; the binding's own licence Apache-2.0 | github.com/Open-Cascade-SAS/OCCT at V8_0_1; pypi.org/simple/cadquery-ocp/ |
| The jump from 7.8 rather than 7.9 | The newest 7.x on PyPI with a cp312 Windows wheel is cadquery-ocp 7.9.3.1.1, so 7.9 is possible; the plan goes straight to 8.0.1 because each move is one compat-module pass and one golden-corpus run on both versions, and two moves double both (Q6 carries 7.9-first as an alternative) | pypi.org/simple/cadquery-ocp/ |
| OpenCAMLib wheels | None for CPython 3.12: PyPI's newest 2023.1.11 stops at cp311 (win32 and win_amd64); the GitHub releases hold C++ zips only; the README's "v3.9 up to v3.14" claim has nothing published behind it | pypi.org/simple/opencamlib/; api.github.com/repos/aewallin/opencamlib/releases |
| MCP Python SDK | `mcp` 2.3.0 (2026-10-02, MIT): the 2026-07-28 revision over stdio and streamable HTTP, `server/discover`, stateless requests, tool annotations (readOnlyHint, destructiveHint, idempotentHint, openWorldHint); the Tasks extension not implemented ("deferred at 2.0 ... tracked in #2806"); SSE legacy, WebSocket removed | python-sdk releases v2.0.0, v2.2.0, v2.3.0; ROADMAP.md and docs/protocol-versions.md on main; pypi.org/project/mcp/ |
| OndselSolver | Ondsel-Development/OndselSolver archived 2025-03-01 (last commit 2025-01-21), LGPL-2.1; the fork FreeCAD/OndselSolver active (last commit 2026-09-19), LGPL-2.1 | GitHub pages and API for both repositories |
| defusedxml | PSF-2.0; last release 0.7.1 on 2021-03-08, release candidates 0.8.0rc2 in 2023, main's last commit 2023-10-25 | pypi.org/project/defusedxml/; github.com/tiran/defusedxml |
| LightBurn | Drives GRBL, Smoothieware, Marlin, FluidNC, grblHAL, xTool (Core licence) and Ruida, Trocen, TopWisdom (Pro); per-layer cut settings with kerf offset, lead-in and lead-out, tabs, passes; the Cut Planner orders by layer, group or priority, inner shapes first, least travel; the Preview shows cuts and travel with a time estimate | docs.lightburnsoftware.com/2.0 (LaserID, CutSettingsEditor, LineMode, OptimizationSettings, Preview); the marketing site answered HTTP 429 |
| Ruida .rd format | No vendor document; reverse-engineered (a header and a body, the bytes scrambled by a per-model key, UDP ports 50200 and 40200); an open-source writer exists in meerk40t (MIT): `meerk40t/ruida/rdjob.py` encodes and a `save_job` command writes `.rd` files; LightBurn's own implementation is reverse-engineered from RDWorks captures | edutechwiki.unige.ch/en/Ruida; github.com/meerk40t/meerk40t; forum.lightburnsoftware.com thread 57848 |
| grblHAL | `$32` laser mode (Normal, Laser, Lathe), disabled unless the active spindle output is the laser-capable kind (PWM); ganged axes at compile time (X_GANGED, X_AUTO_SQUARE, Y the same), `$8` ganged direction invert, `$347` to `$349` dual-axis homing fail limits; all three axes may be ganged on a six-motor board | grblHAL/core settings.c and changelog; grblhal.org/docs/advanced/defaults; maintainer posts in core discussion 560 and iMXRT1062 discussion 9 |
| Summa and Zünd | Summa S Class cutters accept DM-PL, HP-GL, HP-GL/2 and Auto, DM-PL recommended; a third-party program sends over USB, serial or Ethernet directly, or Summa Cutter Control 5 sends a PLT file and runs a hot folder; Zünd cutters are driven only through Zünd Cut Center (DXF, PDF, AI imports; the .zcc format for other systems, no public specification found) | the S Class manual (Rev 011, p. 107, a mirror); summanv.freshdesk.com articles 43000568945, 43000607892, 43000233787; zund.com software pages |
| Masso and Mach4 dialects | docs.masso.com.au/supported-g-codes and docs.masso.com.au/cam-post-processors; Mach4: the vendor's "Mach4 Mill GCode Manual" PDF (2014) from machsupport.com's product manuals page (posts come from the CAM vendors) | the pages named |

**The session's commands and their outputs** are in the session report at `.gate\session-bc1-report.md` (the prompt's path; `.gate/` is git-ignored as for every session's report, and the planner chat reads it on this PC) and, for the commits, gates and runs, in STATUS.md's hand-off table: the guard; run 540 (41731851653) on `1cbc166`, 2109 passed; the two step 0 commits `89d08d8` and `9b53c4e`, quick gates 13 passed each, runs 541 (41742149834) and 542 (41742765087), 1630 passed each; the item's full gate on its commit.

**Settled on the way (S-entries, `docs/status/phase-2-closeout-decisions.md`):** S1 the side stream not used; S2 the MCP transport order (D1); S3 Phase 2.5's item order (E16 in the close-out session, E7 before E8) and sessions; S4 chunk 6b's two parts and order (before Phase 2.5 by the charter's section 3); S5 machine definitions and posts moved to Phase 5.5 and 9 (D2); S6 the Not Fusion list kept in ROADMAP (D11); S7 SolidCraft B2 as covered under Fusion-first (D7); S8 the research method (the 36-agent workflow with a skeptic per batch; the verifier's line corrections applied); S9 the gap rows in a companion file; S10 the Phase 2 gate read as met, the solver-case floor a chunk 6b test-only item; S11 shop steps named in R1 as the reading of decision 181 for physical checks, approved with R1.

**Not done here, and whose it is:** the research assistant's rows (P25's corner rule, P28, P29, P31, P34, P37, P38, P40, U78, U79, KG23's Insert DXF preview question; gaps.md's three stale cells; the 203-row re-score at each phase's planning); the planner chat's SPECs for chunk 6b and Phase 2.5 from sections 3 and 4; Dwayne's approvals; the applying session's commits.
