# Block C inputs: the Phase 2 close-out planning

Written 2026-11-03 by the CAD/CAM BUILD Project planner chat for session BC1 (Block C, decision 98). It lists what the plan must place. It does not replace the sources it names. Where this file and the repo differ, the repo wins: say so in the plan.

## 1. Decisions 184 to 186 (Dwayne, 2026-11-03, all as recommended)

Step 0 records these verbatim after decision 183 in `docs/status/phase-2-chunk-6-decisions.md`:

184. (Two defects in session M13's promoted p2c6 views) Chunk 6b items, each with Fusion's behaviour researched first (Autodesk's words, else a Confirm row): (1) after a refused Move/Copy (`step_18_refused`: Y Distance 10 refused, "This line cannot move that way: its constraints hold it where it is") the canvas still previews the line and its manipulator 10 mm up, at the refused place; (2) the status bar keeps a finished command's last prompt ("Click where the dimension text goes" beside the Command panel's "No active command": `step_04_constrained`, `step_18_dimensioned`, `step_19_dimensions`). Backlog rows P37 and P38 until chunk 6b takes them; the merge stands.
185. (Amends decisions 130 and 183) A session also promotes, on decision 183's terms, the test goldens its change makes (`python tools/golden.py promote`) and the earlier chunks' hands-on views a change of its moves (an `--all` run's), naming each one's cause in its report; the planner chat checks each afterwards and puts a doubtful one to Dwayne. CLAUDE.md's Goldens rule says so.
186. (The per-item explore pass: charter section 5, build-method section 4, the item-done routine's step 5) Replaced by script steps: each UI item writes its hands-on script steps (the chunk's `tools/handson/p2cN.py`) as it is built and runs them by real input at its end with `--steps`, every view read (decision 47), the verdict in `items.py pass --explore`; the chunk's close-out runs the whole script (decision 181). The charter's section 5, build-method section 4 and the item-done routine say so. The phase-close explore pass (build-method section 4's "per phase" row) is unchanged.

## 2. What the gap table must place (each a row)

The bundle, one row per recommendation:
- `native-code-architecture.md`, sections A to H;
- `capability-blueprint.md`, sections 1 to 7 (section 2: Phase 2.5 and Phase 3 only; sections 3, 4.6 and 7 in full);
- `solidcraft-analysis.md`, B1 to B12, with `solidcraft-command-list.md` as the command checklist;
- `fusion-vs-solidcraft-gaps.md`, the parity checklist, with every section 20 gap not yet placed;
- `scope-blender-electronics-cloud.md` (decisions S1 to S3);
- `build-optimization-review.md`, section 3: every row, with its "check before planning" item answered (a source quoted) or made an open question.

Known gaps, carried from the 2026-10-23 draft prompt and since. Check each against the repo first, because some are already built (import-linter holds rule 1, B9):
1. The command registry: one typed, versioned command per operation in `jjcad.api`, with a JSON schema, a permission class and an idempotent flag; UI buttons call commands; the registry exportable as JSON (blueprint 4.1; SolidCraft B1).
2. Stable entity IDs that survive save, load and recompute: what Phase 2's sketch entities, constraints and dimensions already have (blueprint section 7).
3. Transactions: preview or commit on every mutating command, undo groups, a structured log (blueprint 4.1; B1's all-or-nothing batch).
4. Permission classes read, edit, destructive, external and machine; machine always human-confirmed in JJ CAD's own UI and never exposed to an AI path (blueprint 4.5).
5. Headless parity: every command the GUI runs, the headless path runs (blueprint section 7).
6. Error objects: a code, a plain-language message and suggested fix commands.
7. Heavy work (slicing, 3D CAM, stock simulation, nesting, scan reconstruction) in worker processes with progress and cancel (architecture rule 10 is the start); a native build template (scikit-build-core, CMake, nanobind) proven in Windows Actions (native-code C, F, G).
8. The add-on manifest format (API version range, declared permissions) fixed now, the Add-on Manager later (Phase 14); the MCP server and the assistant as bundled add-ons on it from Phase 3 (native-code F; blueprint 4.6).
9. Licensing: GPL and AGPL tools only as separate processes (native-code A6, H; libslvs aborted Python in the Phase 2 spike).
10. Phase 3 nesting: jagua-rs and sparrow through `spyrrow` (build-optimization-review section 3) against our own NFP and genetic search: a measured test at Phase 3's start, not a decision now. Phase 3 also needs kerf as a cut setting applied in the toolpath, a cut-order planner, tangential-knife overcut and corner lift, a yield report and the hide-scan adapter.
11. Phase 9 (CAM): one editable toolpath format, backplot with step-through, toolpath editing, G-code import into that format, machine-definition files and posts (Mach4, Masso, HPGL, Ruida), per-machine arc-fit tolerance, streaming of very large files, tri-dexel stock simulation, ganged axes for the 10 x 20 ft gantry; lathe and 4/5-axis later.
12. New proposals to place: Phase 3.5 machine connect and streaming; the packs (shop library, inspection, visual scripting, simulation lite, the KiCad bridge, scan-to-part).
13. From SolidCraft: the MCP tool shape over the same registry (B1, stdio first, HTTP later, against the blueprint's HTTP-first and build-optimization-review's MCP row); B12's gate and import-direction test (check what `tools/gate.py` and import-linter already hold); B2 checked against chunk 2's behaviour; B3 as a polish item; B5 to B8 in Phase 4; the joint set in Phase 6; B9 in Phase 7; B11 in Phases 3 and 4.
14. The language decision (Dwayne, 2026-10-23): JJ CAD stays Python on OCCT; Rust only through PyO3 where the best library is Rust (nesting); SolidCraft and solidcore are design references, not dependencies; revisit only if Phase 4's oracle tests show OCCT failing where SolidCraft passes. One line under CLAUDE.md's stack.
15. Architecture rule 1 and 2's open points: the built-in plugins' direct imports (the Phase 2.5 refactor), decision 122's third-party import check at plugin load.
16. The sketch pattern cap (decisions 38 and 104); the large-free-piece diagnosis cost (S115; a `planegcs` change is a dependency decision, so an open question).
17. The parity backlog P2 to P38: each row placed (P24, P25 and the audit rows; P31 to P36; P35 and P36 no later than chunk 6b, decisions 178 and 179; P37 and P38 in chunk 6b, decision 184).
18. The SVG import hardening: S134, S135, S138 note 8, S141 note 2 (a `use` fan-out cap, expat's entity guard, maybe `defusedxml`, which is a dependency decision).
19. S150, S151 and S166 (a source dragged along by its joint leaves its offset copy behind, so a long Translate can stop short).
20. Method items for chunk 6b: decision 172 (the quick gate's selection) as its first; `tools/make_prompt.py` learning decision 182's merge block for a chunk's closing prompt.
21. The Phase 2 close's every-chunk script run (TA7, D6: `python tools/handson_check.py --all`): not run since X21 changed the screen-scale measurement every tool uses, so chunks 1 to 5 views may change (now the session's to promote, decision 185). Place it before or as chunk 6b's first item.
22. Decisions 181 and 186: every chunk's checklist written as hands-on script steps from its plan on, each UI item running its own steps at its end; ROADMAP's "Hands-on check" lines become script steps.
23. M13's open point: whether Fusion's Insert DXF previews its curves before OK (no source in the DXF spec settles it; the research assistant's).

## 3. Decisions that bind the plan

- Build order (decisions 105 to 107, charter section 3): Phase 2 close, Phase 2.5 engine foundations, Phase 3 leather patterns, then full 3D solids, then 3D printing, then laser, knife and plotter output and CAM. 3D is core, equal to 2D (105).
- Decision 106: the laser and knife lane comes after solids and 3D printing unless the plan shows the machines, due about three months after 2026-10-29 (the end of January 2027), would sit unused; then a thin lane earlier.
- Phase 2.5 gates Phase 3 with the six items of blueprint 4.6 (gaps 1 to 6).
- Fusion-first (charter section 2): a departure only for an addition Dwayne asked for, a later-phase backlog row, or a Confirm row; never as a workaround for a bug or a library limit.
- The stack (charter section 4) and every dependency change are Dwayne's decision.
- The method: decisions 137 to 144 (`build-method-autonomy.md`), 155, 157, 180 to 186; sessions of five items at most with a planned hand-off.
- Research inputs rank below Autodesk's own words for Fusion behaviour; SolidCraft ranks below Autodesk and above our own guess.
