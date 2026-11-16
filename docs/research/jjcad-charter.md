# JJ CAD charter (2026-10-29; roles updated by decision 110; section 5 amended and section 8 added by decisions 137 to 148, 2026-10-30; section 5's per-item gates amended by decision 186, 2026-11-03)

One page that every chat on JJ CAD follows: the planner chat and the research assistant. It says what JJ CAD is, what comes first, and how it is built. It changes only by Dwayne's decision, recorded with a decision number. Claude Code follows the repo's `CLAUDE.md`, which carries the same rules for the build sessions. Since decision 148 (2026-10-30) the charter lives in the repository at `docs/research/jjcad-charter.md`, with a copy in the Project.

## 1. What JJ CAD is
- A Windows desktop CAD/CAM app in the class of Fusion 360, for Dwayne's own use (Jack James LLC). Not for sale.
- Its work: every kind of product Dwayne makes, in 2D and in full 3D: leather goods and fashion accessories (front-pocket card holders, wallets, holsters, belts; bags and boots later), buckles and other hardware, holster gun forms, small high-detail metal and watch parts, and leather shown in 3D (thickness, folds, moulded leather). Made by 3D printing, casting, CNC milling, and cutting on CO2 laser, drag and tangential knife, plotter, plasma table (decision 222) and clicker dies, up to a 10 x 20 ft gantry the app will drive.
- **3D is core, not an extra** (decision 105): full Fusion-class solid modelling is as essential as 2D patterns.
- Also wanted: toolpaths seen and edited before they run; 3D scan to part; AI control by any frontier model through an in-app assistant and an MCP server on one shared command layer; add-ons from other suppliers, as Fusion's add-ins.

## 2. The goal and the rule that decides
- **As good as or better than Fusion 360 with all its extensions.**
- **Fusion-first.** Proven Fusion behaviour wins over JJ CAD-only ideas; for a tool Fusion lacks, the proven leader's behaviour (AutoCAD, Inkscape, LightBurn, Zünd). Every Fusion behaviour that shapes a build is checked against Autodesk's own words, with the source shown; what no source settles is a Confirm row, built to the reading that needs the least new mechanism.
- A departure from Fusion is allowed only for a JJ CAD addition Dwayne asked for, a feature placed in a later phase (the parity backlog), or behaviour research cannot settle. Never as a workaround for a bug or a library limit. A choice that is open lands on Fusion's behaviour or on one shown to be better, the evidence written beside it; a known better way is preferred, and a behaviour found below Fusion's is a defect to correct (decision 290). A question for Dwayne is answered by decision 295's rule and recorded. Every departure is labelled.
- Research inputs rank below Autodesk's own words for Fusion behaviour; SolidCraft ranks below Autodesk and above our own guess: it can shape a Confirm row's expectation but never settles Fusion behaviour (the Confirm-row rule above and invariant 8 stand). Each later phase's planning re-surveys SolidCraft at a named commit, re-reads Fusion's release notes for the area, and keeps NOTICE beside any borrowed snippet. (amended by decision 299: the comparison for world class and for a better-than-Fusion claim is Fusion, SolidWorks and the other established platforms, each in its vendor's own words; SolidCraft is a code and layout reference only, below them all)

## 3. Build order (Dwayne, 2026-10-29; an order of building, not of importance)
1. Phase 2 close (DXF/SVG, the test harness), then the Phase 2.5 engine foundations.
2. Leather patterns (2D, with printed 1:1 patterns, DXF and clicker-die outlines).
3. Full 3D solid modelling, then 3D printing (decision 106). Its test parts come from four product families: buckles and hardware, holster gun forms, watch parts, leather in 3D (decision 107).
4. Laser, knife and plotter output with machine connect, and CNC (CAM). The 3D printer, CO2 laser, CNC knife or plotter and CNC mill or router are expected within about three months (2026-10-29): the thin laser and knife output lane is Phase 3's last chunk and the full lane Phase 5.5, as item 5 and decision 187 settle (decision 219); Dwayne decides any other change.
Fusion parity is filled in along the way, phase by phase, from the parity backlog and the gap list; no backlog row is dropped without Dwayne's decision.
5. (2026-11-04, the Phase 2 close-out plan; decisions 187, 194 and 198) The Phase 2 close is chunk 6b; Phase 2.5 gates Phase 3 with the command registry, stable handles, transactions, permission classes, headless parity and error objects; the output lane after Phase 5 is Phase 5.5, then CAM part 1 (2.5D), then Assemblies, Sheet Metal and Drawings (decision 194); Phase 3's last chunk carries the thin lane (Send to LightBurn, HPGL and DMPL) (decision 187); the MCP server is a bundled add-on in Phase 3 and the in-app assistant panel is Phase 4's (decision 198); the planner chat restates each phase's size at the Phase 2.5 close-out.

## 4. Scope decisions
- **S1 (2026-10-25):** Blender's abilities (organic shapes, sculpting, photoreal renders, animation) through Blender as a companion with a live bridge; no Blender inside JJ CAD. Superseded 2026-11-16: see S1 as replaced by decision 320 below.
- **S1 as replaced by decision 320 (2026-11-16):** Blender is outside JJ CAD's scope; JJ CAD saves and opens standard files only; Blender is operated by Claude from a knowledge base kept apart from JJ CAD.
- **S2 (2026-10-25):** electronics at Fusion level, with KiCad as the engine behind a JJ CAD front door, in three stages; no schematic or PCB editors of our own.
- **S3 (2026-10-25):** no cloud; files local, versions on the PC through Git.
- **Stack:** Python 3.12, Open CASCADE through OCP, PySide6, PlaneGCS, Clipper2. Rust only through PyO3 where the best library is Rust. SolidCraft is a design reference, never a dependency. A stack change is Dwayne's decision. The table below is the stack as decided, layer by layer (held by `CLAUDE.md` until 2026-10-31, moved here verbatim by the method v2 session M1, decision 151; the versions in use are `pyproject.toml`'s pins):

| Layer | Choice |
|---|---|
| Language | Python 3.12 |
| Geometry kernel | Open CASCADE (OCCT) through the `cadquery-ocp` (OCP) bindings. OCCT 7.8 today (cadquery-ocp 7.8.1.1.post1, decision 124); the move to OCCT 8.0.1 (LGPL-2.1 with the Open CASCADE exception; cadquery-ocp 8.0.1.1.0 has a cp312 Windows wheel) at Phase 4's start, as its first item, behind one compat module (jjcad/kernel/ocp_compat.py, an import-linter contract), the golden geometry corpus run on 7.8 and 8.0.1 first, 7.9 skipped (decision 190). |
| UI | PySide6 (Qt 6 Widgets), dark theme styled after Fusion 360 |
| 3D viewport | OCCT AIS/V3d OpenGL viewer embedded in the Qt window |
| Sketch constraint solver | PlaneGCS first choice; SolveSpace `libslvs` as fallback and for assembly joints |
| 2D offsets and booleans | Clipper2 |
| Nesting | Own no-fit-polygon + genetic algorithm nester (SVGnest method, MIT code only). Superseded 2026-11-04 in part (decision 196): Dwayne decides at Phase 3's planning, on a measured test, between this and jagua-rs's bin-packing engine (MPL-2.0, allowed in-process; irregular containers with holes and quality zones) with an own optimizer through PyO3; sparrow and its wrapper spyrrow (MIT, CPython 3.12 Windows wheels) solve strip packing only, so they serve rectangular stock, not a hide, and are part of that decision. |
| AI and MCP | The official MCP Python SDK (mcp, MIT; 2.3.0 speaks the 2026-07-28 revision over stdio and streamable HTTP; its Tasks extension is not implemented yet), pinned exactly (decision 188); vendor SDKs and a Windows Credential Manager binding decided by Dwayne at Phase 3's planning (decision 303: the SDK's own dependency tree sits in the optional `mcp` install group, used only by the MCP add-on's process) |
| CAM | Clipper2 for 2D, OpenCAMLib for 3D, Python post-processors. OpenCAMLib (LGPL) publishes no CPython 3.12 wheel (PyPI stops at 3.11, 2023.1.11; its releases hold C++ zips only): a source build or another 3D engine, Dwayne's decision at Phase 9's planning. |
| Mesh and 3D print | Manifold, lib3mf, PrusaSlicer/OrcaSlicer command line |
| Stress analysis | Gmsh + CalculiX |
| Project file | `.jjcad` = ZIP containing `manifest.json` (with `schema_version`), `history.json`, per-body BREP cache, thumbnail |
| Tests | pytest, pytest-qt |
| Installer and updates | Velopack (confirm at Phase 14) |

  Target platform Windows 10/11 only (JJ CAD; JJ Control: decision 253); no effort on macOS or Linux. Licensing: personal use, so LGPL and GPL libraries are acceptable (PySide6 is LGPLv3, kept dynamically linked); for nesting only MIT-licensed SVGnest or legacy Deepnest code (deepnest-next is AGPL). Superseded 2026-11-04 for the licensing sentence: see the next sentence (decision 196). The licensing firewall (decision 196): the core and the public API are own code plus permissive or LGPL libraries; GPL and AGPL tools (slicers, libslvs, FEA solvers, OpenMVS, CAMotics, deepnest-next) run only as separate processes with a file or socket contract, never in-process; MPL-2.0 libraries are allowed in-process as is (jagua-rs).
- **JJ Control and jjshop (decisions 251 and 253):** JJ Control runs on Windows and Linux (x64 and ARM); jjshop is pure Python with no OCCT or Qt; JJ CAD stays Windows 10/11 only.
- **The second-opinion kernel (decisions 232 and 241, 2026-11-07; architecture rule 11's copy):** SMLib, through smlibpy, is a second-opinion validator only (decisions 232 and 241), never an authoring kernel; it runs out of process and joins the stack table when Phase 4's item 2 pins it.
- **The promotion bar (decisions 233 and 242, 2026-11-07):** a kernel is promoted from validator to author only on decisions 233 and 242's eight criteria, measured on decision 229's benchmark set with its kernel tier (decision 244), as a per-document choice made at file creation; adding it stays Dwayne's stack decision.

## 5. How it is built (the rules no session skips)
- Claude Code builds in a fresh Local session on `C:\Users\dwayn\Documents\jjcad` with Worktree off, one main session at a time; once the side-stream tooling exists (B11), at most one side stream works beside it in its own registered worktree, on paths it owns, never on the core, the file format or the UI shell (decisions 109, 111). Five build items or fewer per session, with a planned hand-off. Window tests run one at a time under the desktop lock.
- A plan before code; Dwayne approves it.
- Tests: every new test seen failing first; window tests drive real input and are judged on pixels; no test moves the real pointer, except the end-to-end test, which puts it back (decisions 59, 67); plain-English messages.
- The RTX PC's full local run is the main gate; GitHub's run is the clean-machine second check. Each commit pushed alone; a red run stops new pushes until its fix; merges only on green (decisions 99, 100).
- Root cause first, then the fix.
- Build sessions settle small points only when Autodesk's own words settle them, when nothing visible changes, or for a message's wording; they stop for scope, a Fusion departure, a risk to Dwayne's files, a stack change or unsettled Fusion behaviour (decision 101).
- Every item passes the per-item gates before it counts as done: the full local run, a fresh-context reviewer against the chunk SPEC, the small-screen run for UI changes and, for a UI item, its own hands-on script steps (the chunk's `tools/handson/p2cN.py`, written as the item is built) run by real input at its end with `--steps`, every view read (decision 186, 2026-11-03, in place of the short explore pass; `docs/research/build-method.md`, section 4).
- Every claim in a report is checked against GitHub, by `tools/verify_report.py` and the planner chat, before it is relayed.
- **Amended 2026-10-30 by decisions 137 to 144 (`docs/research/build-method-autonomy.md`):** a build session may change a working rule, a method tool, a hook's behaviour or the prompt's shape on evidence, never an invariant (section 8), each change an M-entry the planner chat audits and Dwayne can revert (137); the reviewer runs one round per item, a second only on a blocker's fix, minors being the builder's notes (138; decision 323: a blocker's fix is always reviewed); only decision 101's stop list and product-facing questions go to Dwayne, everything else is the builder's S-entry (139); setup is the guard, git status, the install, the renderer check and the quick gate, the full gate at each item's end and at hand-off (140); a session hands off at an item boundary past about 70 % of its context, with up to five items a prompt and no pre-splitting (141) (amended by decisions 284 and 285: no new item past a 60 percent reading, a hand-off past 77 percent inside an item, idle summarising switched off; decision 317: 70 and 85, the hook's refusal shown live in session PP6; decision 324: a hand-off past 90 percent); parallel read-only subagents are allowed, edits and commits stay in the main session (142); Opus 5.5 xhigh builds chunk items, Fable 5.2 (decision 264) runs the method v2 session, Block C and fault root-cause sessions (143) (amended by decision 294: Fable 5.2 runs every session while it is available, Opus 5.5 at xhigh otherwise); the timing in 144. (amended by decisions 310 and 313: Fable 5.2 runs at effort high, read from the session at its start and named in the report as read; a session whose every item has no reviewer round under decision 138, and a KB pass, is route C and runs on Sonnet 5.5 at high.) (decision 318: Opus 5.5 at xhigh builds every item but the SPEC's route F items, the planning sessions and a fault's root-cause session, which run on Fable 5.2 at its default effort, medium, raised to high after a blocker or two majors on the item and to xhigh only after a second blocker or a root-cause session that found no cause.)

## 6. Who does what
| Who | Does | Never does |
|---|---|---|
| Dwayne | Decides; approves plans and charter changes; merges run under decision 182 (the session that runs a chunk's hands-on checklist fast-forwards it into `main` on every step PASS and green runs) | — |
| Planner chat (CAD/CAM BUILD Project; the review chat and the plan mediator merged, decision 110) | Technical content and direction: each chunk's SPEC and every Claude Code prompt one chunk ahead, research checks against Autodesk, the decision queue with Dwayne, the audit of session-settled points and M-entries, the drift check against this charter at every chunk and phase end | Decide for Dwayne; the per-prompt and per-report checks the scripts do (`tools/lint_prompt.py`, `tools/verify_report.py`) |
| Research assistant | Research documents in the Project | Prompts; the repo |
| Claude Code | Builds, tests, reports; changes the method within the invariants, with an M-entry (decision 137) | Work outside its prompt's items; touch an invariant |
When the planner chat and a build session disagree, each says why in one line and Dwayne decides.

## 7. Where the truth lives
- The repo: `CLAUDE.md`, `ROADMAP.md`, `STATUS.md`, `docs/PHASE2-PLAN.md`, `docs/status/*-decisions.md` (decisions 1 onward), `docs/research/*` (references, the parity backlog, the gap list, `build-optimization-review.md`, `build-method.md`, `build-method-autonomy.md`, this charter), and from session B on `docs/progress/items.json`, `docs/decisions/queue.md` and `docs/specs/`.
- The Project: copies of those (they may lag `main`), `REVIEW-HANDOFF.md` (the planner chat's state and next steps), the research brief and this charter.

## 8. Invariants (decision 148, 2026-10-30; verbatim from `docs/research/build-method-autonomy.md` section 3, invariant 4 as amended by decision 147)
A build session may not change these; only Dwayne changes them, by a numbered decision. They are the fixed limit of decision 137, and the method v2 session M1 puts them in one marked block of `CLAUDE.md` that `tools/verify_report.py` checks unchanged against this section. Invariant 6 reworded for B11's side stream by the method v2 session M1 on 2026-10-31, as its prompt's item M-A words it.

1. The end goal: JJ CAD, a Windows desktop CAD/CAM program as good as or better than Fusion 360 with all its extensions, for every product family in the charter, 3D core (charter sections 1 to 3; decisions 105 to 107).
2. Fusion-first, with departures labelled and never as a workaround for a bug or a library limit (charter section 2).
3. The stack (charter section 4); a stack or dependency change is Dwayne's decision.
4. Tests: every new test seen failing first; what the user sees is tested on rendered pixels with real input on the real window; no test moves the real pointer, except the end-to-end test, which puts it back (decisions 59, 67); plain-English messages.
5. Evidence: a claim in a report carries its line (a command and its output, a run id, a sha); "passed" alone is not evidence; a rerun is not evidence.
6. Git: one main session in the folder, in a fresh Local session with Worktree off; a side stream only in a worktree `docs/streams.md` registers (B11); each commit pushed alone by sha with the gate's pass record; no force push; a merge only on a green run on the final commit; a red run stops new pushes until its fix.
7. No risk to Dwayne's files or data; the input guard stays on for every real-input run.
8. Decision 101's stop list: a scope change, a Fusion departure, a risk to his files or data, a stack or dependency change, or Fusion behaviour no Autodesk source settles stops the session and goes to Dwayne.
9. The two stop rules (the canvas-grab fault and the Redraw fault) until Dwayne closes them.
10. The committed hooks and the gate are fixed, never removed or bypassed; a hook that blocks wrongly is fixed (root cause, a failing test, an M-entry), not disabled.
