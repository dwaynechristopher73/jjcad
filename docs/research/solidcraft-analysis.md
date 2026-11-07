# SolidCraft (Tangency Labs) analysis for JJ CAD

Research report, 23 Oct 2026. Source: CAD/CAM BUILD Project chat; code read from clones of `tangency-labs/solidcraft` (HEAD `edf57ce`, 2026-10-23) and `tangency-labs/solidcore` (HEAD `be88a3df`), plus a web review pass the same day. Planning input for the Phase 2 close-out planning session, alongside `native-code-architecture.md` and `capability-blueprint.md`. Nothing here changes the approved Phase 2 plan (chunks 5 and 6).

**Role statement (Dwayne, 25 Oct 2026; supersedes any softer wording below).** Autodesk Fusion 360, with every workspace and every add-on extension, is JJ CAD's target: JJ CAD is to be as good as or better than Fusion. SolidCraft is a speed-up tool only: a reference for layout and, where its licence and quality allow, for code snippets, so JJ CAD's code gets up to speed quickly. It has bugs and it lacks capabilities Fusion has. The capability-by-capability record of what Fusion has, what SolidCraft lacks and where JJ CAD stands is `fusion-vs-solidcraft-gaps.md` (25 Oct 2026), which is the parity checklist from the Phase 2 close-out on; this document keeps the code-level findings of 23 Oct.

**Bottom line: stay in Python on OCCT. SolidCraft is the best open design reference for the Fusion look, the sketcher behaviour and the one-command-layer/MCP design we already planned, but its kernel is weaker than OCCT, it has no CAM, nesting, drawings or print checks, its plugin system is a design doc, and the project is sixteen days old with its kernel work paused for a replacement that is not usable yet. Borrow its designs, use it as a second source for Fusion behaviour, and keep our code.** Every path-cited claim below was read in the clone; "unknown" means the code does not show it.

## 1. What SolidCraft is

| Fact | Finding | Source |
|---|---|---|
| Size and licence | ~476k lines of Rust in 13 crates, 437 test files, 6,081 `#[test]`; MIT OR Apache-2.0, 560 dependencies, no GPL/AGPL; forking privately is unrestricted (keep NOTICE) | `Cargo.toml:9`, `THIRD-PARTY-LICENSES.txt`, `CONTRIBUTING.md:395-398` |
| Age and pace | Repo created 7 Oct 2026 as bherbruck/SolveCraft; v0.1.0 on 9 Oct, renamed 12 Oct, moved to the org, v0.20.0 on 23 Oct: about 20 minor versions in 16 days, the save format bumped at nearly every one (older builds cannot open newer files); 50 commits by 18 authors in the last two days; issue and PR numbers past #5100; about 9.5k stars today (3.2k on 17 Oct) | star-history.com, solidcraftcad.com, `git log`, `Cargo.toml:7-10`, release notes v0.9 to v0.15 |
| Who | Anonymous org, no public members, no company or funding named; lead author GitHub user bherbruck (689 of the first 1,412 commits); the first commit lists Claude as co-author. Part of the "craft family" of agent-built clean-room clones (cadcraft, pcbcraft, craft-libs) | github.com/tangency-labs, github.com/bherbruck, botmonster.com, storytold/cadcraft #414 |
| How it is built | "Much of SolidCraft so far was written by AI coding agents (Claude) working in parallel, each owning one area, with a human setting direction"; `CLAUDE.md` is `@AGENTS.md`, a 216-line rulebook; strict no-GPL, no-commercial-data rules for agents | `CONTRIBUTING.md:338-341`, `AGENTS.md:68-72` |
| Kernel | **truck** (Apache-2.0, vendored with local patches) behind `crates/kernel`; **not** solidcore. Kernel work is paused pending the solidcore swap; the pinned issue #1597 "Kernel roadmap: slow fillets and booleans" admits truck's limits | `Cargo.toml:47-52`, `vendor/README.md`, `CONTRIBUTING.md:18-25, 366`, issue #1597 |
| solidcore | Safe-Rust port of NVIDIA's SMLib subset, v0.0.1, about a third ported: NURBS and intersections green, "no primitives, booleans or fillets" end to end; 0 of 11 SolidCraft regression cases pass; no C ABI, no pyo3 | `solidcore/README.md:34`, `plan/PROGRESS.md`, `reports/solidcraft-cases.json` |
| UI | egui 0.36 + wgpu, immediate mode, every widget custom-painted through a `ui_kit`; a guard test forbids raw egui widgets | `Cargo.toml:92-98`, `docs/ui-kit.md`, `ui_kit_guard_tests.rs` |
| Apps | desktop, web (wasm, WebGPU), `solidcraft-cli` (run/script/render/mcp/oracle/fuzz); Windows exe, MSI and portable zip for x64/x86/arm64, winget, all unsigned | `apps/`, `packaging/windows/package.ps1`, `docs/downloads.md:21` |
| Sibling repos | `fieldcraft` (pure-Rust FEA/CFD, tet/hex meshing, 170 of 176 verification quantities pass, MIT OR Apache, a week old): its mesher crates and analytic-oracle pattern are the only reusable parts, and only later. `pcbcraft` (EDA, **GPL-3.0**, "not a KiCad replacement yet", router does not avoid obstacles): licence rules it out of our core and nothing is worth lifting. `solidcraft-plugins` is empty | github.com/tangency-labs/fieldcraft, /pcbcraft, org page 2026-10-23 |

**What reviewers say** (sources at section 9): Hackaday (17 Oct) calls it early but promising, with comments split between dismissal as agent slop and Fusion users who found it polished, plus worries about abandonment and a failed large-STEP test. On Show HN (13 Oct, 140 points) a SolveSpace contributor doubted fast progress on NURBS booleans and suggested wrapping OCCT instead; an ex-Fusion user called it very capable. Botmonster had a 2 mm fillet refused on the sample enclosure and judged it not ready to replace Fusion for paid work. 3D Printing Industry headlined it a "vibecoded" SolidWorks clone. The issue tracker is dominated by automated crash reports, Windows DX12 device-loss crashes, a 38 MB STEP out-of-memory, and fillet/loft/extrude/thread "operation failed" reports. Credibility as a dependency: 2 of 5 (genuinely open, real Windows binaries, honest status docs, fast bug turnaround; against that, sixteen days old, anonymous, one lead maintainer, renamed and re-homed once, kernel being replaced, format breaks every release). Abandonment risk: high. Credibility as a design reference: good, because the code is disciplined (two TODOs in the whole tree, never-panic policy, oracle tests).

## 2. Fusion parity: what SolidCraft has that JJ CAD needs

| Fusion area | SolidCraft | JJ CAD today | Source |
|---|---|---|---|
| Ribbon tabs (Model, Surface, Assemble, Insert, Inspect, Manage, View, Sheet Metal, contextual Sketch) | Present, data-driven table, per-tab accent colours, pin and drag customisation | Phase 1 shell; tabs grow per phase | `crates/ui-egui/src/workspace.rs`, `docs/ribbon-layout.md` |
| Browser, timeline (rollback, reorder, suppress, folders), ViewCube, S-key search, marking menu (opt-in), dark theme | Present | Present (Phase 1) | `browser.rs`, `timeline.rs`, `navigation_cube.rs`, `shortcut_box.rs`, `ui_kit/radial.rs` |
| Sketch tools (about 105 `sketch.*` commands: 4 rectangles, 5 circles, 3 arcs, 5 slots, 3 polygons, ellipse, conic, fit and control splines, text, project/intersect/include) | Present | Chunks 1-4 built; conic, control spline, project are backlog P7, P8, F1 | `docs/features.md:5-115` |
| Constraints (13 kinds + AutoConstrain), 15 dimension kinds, driven, expressions with units, parameters table with CSV | Present | Present through chunk 4 (CSV is backlog P12) | `crates/sketch/src/model.rs:209-381`, `crates/doc/src/params.rs` |
| Modify: trim, extend, break, offset (associative), fillet, chamfers, move/copy, scale | Present | Chunk 5 (next) | `docs/sketch-tool-panel-review.md:24-40` |
| Solid features (79 feature kinds), construction geometry (19 commands), parameters driving features | Present; fillets/shells/booleans limited (section 3) | Phase 4 | `crates/doc/src/document.rs:527-1610`, `docs/features.md:180-202` |
| Assemblies: components, 7 joint types, gears/rack/cam, drive, motion study, contact sets, interference, BOM, exploded views, URDF export | Present | Phase 6 | `docs/features.md:233-280`, `docs/assembly-properties.md` |
| Sheet metal: flange, hem, fold, unfold/refold, K-factor rules, flat pattern DXF with bend table | Present and strong | Phase 7 (also our leather fold model) | `crates/doc/src/sheet.rs`, `docs/book/src/guide/sheet-metal.md` |
| STEP AP242 (assemblies, colours), IGES, STL/OBJ/3MF/glTF, DXF in/out, SVG in | Present | Phase 2 chunk 6 (DXF/SVG), Phase 4 (STEP) | `crates/io/src/lib.rs`, `kernel/src/step_in` |
| MCP server and in-app agent chat on one command registry | Present (section 4) | Planned, Phase 2.5 | `crates/mcp`, `docs/mcp.md` |
| Drawings | **Absent** (hidden-line DXF export only) | Phase 8 | `docs/drawing-foundations.md:10-13` |
| CAM, toolpaths, G-code, simulation | **Absent**, "deferred until further notice" | Phase 9 | `ROADMAP.md:46`, `CONTRIBUTING.md:378` |
| Nesting, 3D-print checks, slicer | Absent; only launches an installed slicer | Phases 3, 5 | `crates/engine/src/slicers.rs` |
| Surfaces, T-splines, render | Partial; many "not supported yet" | Phases 10-12 | `surfaces.rs`, `ROADMAP.md` M8 |
| Plugins / add-ons | **Design doc only** (Wasm + WIT planned); the Preferences page scans `plugin.json` and runs nothing | API 1.x live since Phase 0 | `docs/plugins.md:1`, `crates/ui-egui/src/plugins.rs:1-5` |

## 3. Kernel: truck versus OCCT for our parts

**Superseded 2026-11-07 by docs/research/kernel-watch-learning-layer-2026-11.md section 1** (decision 232): the truck-era boolean fuzz figure, the fillet limits and the faceted threads below. The text is kept as it was.

| Need | SolidCraft (truck + own ops) | OCCT (ours) | Source |
|---|---|---|---|
| Booleans | Retry-heavy; own fuzz: 53.8% of random designs clean, 27.1% fail, 18% take over 90 s | Mature BOPAlgo | `docs/robustness.md:157-169` |
| Fillets | Constant on straight edges between planes, rolling-ball on smooth chains, variable radius on planar neighbours; curved-curved "not supported yet"; a reviewer's 2 mm fillet on the sample part was refused | Broader, with known failure cases we already plan to test | `blend.rs`, `docs/robustness.md:229-230` |
| Shell / draft | Planar-convex and planes+cylinders only; no topology-changing offset | General | `offset.rs:1-9`, `polyhedron.rs` |
| Threads | Modelled threads are **faceted** (bad for watch-scale parts) | Exact helical sweeps | `ROADMAP.md:59, 440` |
| Precision | Tolerances scale with body size; no sub-micron claims | Absolute tolerances, double precision | `body.rs:1096`, `docs/perf.md` |
| Validation | Every kernel call under a panic guard; result checked before return; 83/83 oracle cases (62 analytic, 21 built in FreeCAD) | `BRepCheck_Analyzer` after every feature (rule 5) | `lib.rs:254`, `docs/oracle.md` |
| Large files | 77 MB STEP over 300 s; a Pi-case assembly opens in 15.9 s; 38 MB STEP out of memory (issue #1784) | Measured per phase | `docs/perf.md:770`, `ROADMAP.md:643-644` |

Verdict: for watch-scale fillets, shells and threads, OCCT is the safer kernel today. SolidCraft's own team agrees the kernel is the weak point: it is being replaced, and solidcore is not ready. Calling solidcore from Python is not realistic (no bindings, no booleans). SolidCraft itself can be driven from Python through `solidcraft-cli run script.json --out part.step`, its MCP server, or the TCP control channel, which is enough for an optional second-opinion check later; it is not a kernel to build on.

## 4. What to borrow (design, not code)

| # | Borrow | Why it helps us build faster | Where it lands | Source |
|---|---|---|---|---|
| B1 | **Command registry and MCP shape**: one `CommandSpec` registry (407 commands) behind `Session::execute`; MCP exposes 15 tools (`list_commands`, `describe_command`, `execute`, `batch`, `inspect_design`, `measure`, `body_topology`, `set_parameter`, `screenshot`, `export`, `new_design`, `open`, `save`, `crash_reports`, `running`) plus two resources, instead of hundreds of tools; `batch` is all-or-nothing through a checkpoint; one chat message = one undo step; tool annotations; file access confined to an allow-list | This is the blueprint's "one shared command layer" already proven in a shipping app; copying its tool list and batch/checkpoint rule saves a design round | Phase 2.5 (gates Phase 3) | `crates/engine/src/cmd/mod.rs`, `crates/mcp/src/tools.rs:62-300`, `docs/mcp.md:153-206` |
| B2 | **Redundant-versus-conflict rule**: compare DOF before and after adding a constraint; DOF unchanged with residual over 1e-6 is a conflict (refused), residual near zero is redundant (kept, flagged with the constraints that determine it); a failed solve restores the previous geometry | Confirms our chunk 2 behaviour and gives a second source for the redundancy wording (a Confirm row) | Phase 2 close-out review | `engine/src/cmd/sketch.rs:1567-1617`, `sketch/src/redundancy.rs` |
| B3 | **Orientation-preserving seed and continuation**: place points by loci before the numeric solve and keep the mirror branch the sketch had, so a dimension edit never flips a triangle or arc; when a value edit would flip, step from the old value to the new and report "the new values would flip the sketch over" | Directly addresses the flip risk our chunk 3 spike found; PlaneGCS keeps its solver, we add the seeding and the message | Phase 2 close-out (polish item) or Phase 4 | `sketch/src/construct.rs`, `solver.rs:2150-2188` |
| B4 | **Drag budget**: status-only analysis per frame with a shared ~16 ms work budget, full solve and rebuild only at drag end | Matches our chunk 2 drag path; the budget idea is reusable if large sketches lag | Phase 2 close-out, only if timing tests show lag | `solver.rs:1403-1414`, `decompose.rs` |
| B5 | **Persistent naming ladder**: history-based names (`F2:top`, `F5:side:l4`, `F7:blend:<edge>`, pieces `F2:top#[...]`, pattern copies `name@F6.2`); lookup by exact name, then alias, then nearest piece with a warning, then recorded geometry with a "no longer exists" error; operations without history flagged `exact: false` | Our rule 4 (stable names from Phase 0) plus a documented degradation ladder and user-visible warnings | Phase 4 planning | `docs/book/src/dev/naming.md`, `crates/doc/src/lineage.rs`, `history_names.rs` |
| B6 | **Oracle tests from analytic formulas**: `recipe.json` + `expected.json` per reference part (volume, area, centre of mass, bounding box, face counts, Hausdorff against a reference STL), 62 closed-form cases and 21 built in FreeCAD as an external program; expected values are never blessed from output | A ready template for the Phase 4 "50 benchmark parts" tests | Phase 4 | `docs/oracle.md:1-19`, `tests/oracle/*/expected.json` |
| B7 | **Action matrix ratchet**: nightly run of every action on every face and edge of 104 designs, pass rate recorded and never allowed to fall | A cheap robustness net once we have bodies | Phase 4 onward | `docs/action-matrix.md:110-120` |
| B8 | **Feature evaluation cache** keyed by a hash of the feature's inputs and the incoming model state, kept across previews and undo | Makes timeline rollback and preview cheap | Phase 4 | `crates/doc/src/eval.rs:1274-1291` |
| B9 | **Sheet-metal unfold design**: K-factor rules, bend tables, unfold/refold, flat pattern DXF with bend lines | Our Phase 7 sheet metal and the leather fold preview share the maths | Phase 7 | `crates/doc/src/sheet.rs`, oracle cases 67-76 |
| B10 | **The 407-command list** (`docs/features.md`, copied as `solidcraft-command-list.md`) as a parity checklist | Seeds the parity backlog for Phases 4, 6 and 7 without new research | Phase 2 close-out (backlog audit) | `docs/features.md` |
| B11 | **Agent skills shipped with the product** (`skills/solidcraft-modeling`, `-editing`, `-checking`, `-mechanisms`), worked examples run in CI | Model for our Phase 3-4 in-app assistant and MCP docs | Phase 3-4 | `skills/README.md:36-45`, `crates/mcp/src/tests.rs` |
| B12 | **Build discipline we do not yet have**: one `xtask ci` gate before every commit; an architecture check that fails the build on a wrong-direction import (`cargo xtask layers`); crash reports with replay used as regression seeds; the agent captures its own screenshots | Our rules are in prose; theirs are enforced by code | Phase 2 close-out (a `tools/ci_gate.py` and an import-direction test) | `AGENTS.md:88-99, 111-112, 123-137` |

Also useful at review time: SolidCraft is a second source for Fusion behaviour where our reference is silent (Confirm rows). It is an interpretation, not Autodesk, so it ranks below Autodesk staff answers and above our own guess.

## 5. What to avoid

| Avoid | Why | Source |
|---|---|---|
| Dense Levenberg-Marquardt with finite-difference Jacobians per component | Fine in Rust up to 4,000 variables; far too slow in Python. Keep PlaneGCS's sparse analytic path | `solver.rs:34-47` |
| One 79-variant feature enum in a 3,588-line `document.rs` and a 7,465-line `eval.rs` | Our per-feature plugin classes are the better shape | `crates/doc/src/document.rs`, `eval.rs` |
| Whole-document undo snapshots and a file format at version 31 after two weeks with a `pending/` folder | We keep command-pattern undo and explicit schema migrations with sample files | `engine/src/lib.rs:160-167`, `crates/doc/src/format/` |
| Immediate-mode custom-painted widgets | Right for egui, wrong for Qt; we keep native widgets | `docs/ui-kit.md` |
| Building on truck or solidcore | Weaker than OCCT for our parts; kernel in transition | section 3 |

## 6. The language question: three paths

| Path | What it means | Effort to reach "cuts a wallet from a nested hide" | Risk | Speed gain |
|---|---|---|---|---|
| **A. Stay Python + borrow designs (recommended; chosen by Dwayne 2026-10-23)** | Keep Python 3.12, PySide6, OCCT, PlaneGCS, Clipper2; adopt B1-B12 in the phases listed; use SolidCraft as a behaviour reference and, optionally later, as a companion program through its CLI/MCP | Lowest: chunks 5-6 finish as planned; Phase 2.5 copies a proven command/MCP design instead of inventing one | Low: nothing we rely on changes | Medium: saves design rounds in Phase 2.5, 4, 6 and 7; no shortcut for CAM or nesting, which SolidCraft lacks |
| **B. Fork SolidCraft in Rust as the base; our modules as plugins** | Discard 28.6k lines of app code and 1,217 tests; rebuild the leather, CAM, nesting and print modules in Rust inside a codebase we do not write | Highest: CAM, nesting, drawings and print checks do not exist there; the plugin runtime does not exist; the kernel is weaker and being replaced; Dwayne's workflow (Python, pytest-qt, pyautogui hands-on checks) would be rebuilt | High: a sixteen-day-old codebase at 20 releases with the file format breaking at each; our Fusion-first review process has no leverage over upstream changes | Fast to "looks like Fusion in 3D", slow to "makes leather goods" |
| **C. Hybrid: Python UI on the SolidCraft kernel or solidcore through pyo3** | Replace OCCT with truck-based or solidcore geometry | Medium-high (1-2 weeks of bindings for a core subset) for a kernel that is weaker today and not usable (solidcore) | High | Negative |

Rust stays where `native-code-architecture.md` already put it: only when the best library is Rust (jagua-rs/sparrow nesting through PyO3). Revisit only if, in Phase 4, OCCT's fillets fail on our benchmark parts where SolidCraft's pass, which the oracle tests (B6) will show.

## 7. When each item lands

| When | Action |
|---|---|
| **Now** (no code change) | This document joins the parked Phase 2 close-out bundle with `native-code-architecture.md` and `capability-blueprint.md`; the review chat uses SolidCraft as a second source for Confirm rows from chunk 5 planning on. The KB build and chunks 5 and 6 go ahead exactly as approved; nothing pauses. |
| **Phase 2 close-out planning session** (after chunk 6 merges and the Phase 2 hands-on pass) | B1 (registry and MCP tool shape), B2, B3 and B4 as reviewed polish, B10 (backlog audit from the command list, now superseded by `fusion-vs-solidcraft-gaps.md`), B12 (CI gate and import-direction test); the three research documents merged into one ROADMAP update. Prompt: `phase2-closeout-planning-prompt.md`. |
| **Phase 3-4** | B5 naming ladder, B6 oracle tests, B7 action matrix, B8 evaluation cache, B11 agent skills |
| **Phase 6-7** | Assembly joint set and sheet-metal unfold (B9) as behaviour references |
| **Later** | Re-check solidcore when primitives, booleans and fillets are green; re-check SolidCraft's plugin runtime when it exists; re-check fieldcraft's mesher for Phase 11 |

## 8. Risks

| Risk | Mitigation |
|---|---|
| Copying SolidCraft behaviour where it departs from Fusion | Fusion-first rule stands: SolidCraft ranks below Autodesk sources; every borrowed behaviour is checked against the reference or labelled a Confirm row |
| Copying a SolidCraft pattern that is itself broken | `fusion-vs-solidcraft-gaps.md` section 21 lists its open bugs; a borrowed snippet's area is checked there first |
| SolidCraft churn invalidates a cited path | Citations carry the HEAD sha (`edf57ce`); re-clone when a borrowed design is implemented |
| Treating "they built it in two weeks" as a pace target | Eighteen parallel agents and no hands-on gate; our one-session-at-a-time, test-first, hands-on-checked process is the reason our tests mean something |
| Project disappears or relicenses | Everything borrowed is design, recorded here; nothing in JJ CAD links to it |

## 9. Key sources
- Repo and org: https://github.com/tangency-labs/solidcraft ; https://github.com/tangency-labs ; releases https://github.com/tangency-labs/solidcraft/releases
- Lead author: https://github.com/bherbruck ; star history: https://www.star-history.com/tangency-labs/solidcraft ; trending: https://trendshift.io/repositories/296178
- Hackaday, 17 Oct 2026: https://hackaday.com/2026/10/17/solidcraft-is-parametric-automation-friendly-cad-for-desktop-and-browser/
- Show HN thread mirror: https://zeli.app/story/50064840
- Botmonster review: https://botmonster.com/ai/solidcraft-is-a-fusion-360-alternative-ai-wrote-in-10-days/
- 3D Printing Industry: https://3dprintingindustry.com/news/vibecoded-clones-of-solidworks-and-autocad-released-as-open-source-255770/
- Unofficial guide with release timeline: https://solidcraftcad.com/
- Kernel roadmap issue #1597; crash issue #5189: https://github.com/tangency-labs/solidcraft/issues/5189
- Siblings: https://github.com/tangency-labs/solidcore ; https://github.com/tangency-labs/fieldcraft ; https://github.com/tangency-labs/pcbcraft
- craft family: https://github.com/storytold/cadcraft/issues/414
