# Benchmark and parity targets: what "as good as or better than Fusion" means in numbers (23 Nov 2026)

Written by an outside Claude chat (the Project "SJ Cad read only check and research", not the CAD/CAM BUILD research assistant) at Dwayne's request of 23 Nov 2026: analyse the JJ CAD build, then give it the same benchmark reference the SJ Cad build received that day, corrected for this build. Dwayne's answers before the work ran: **Fusion-first is the bar** (the charter's rule stands; SolidWorks and others only where Fusion has no tool); **files for the planner chat**, placed at his later word on the side branch `docs/benchmark-reference-2026-11`, with `main` and `phase-2-5` untouched; **carry his SJ Cad shop answers over**, each to be confirmed.

Research only: nothing here changes code, a rule, the roadmap or a decision. The planner chat puts section 7 to Dwayne and turns his answers into numbered decisions and prompts. Companions: `shop-inputs-2026-11.md`, `shop-reference-specs-2026-11.md`, `planner-brief-benchmarks-2026-11.md`.

Read for this: `main` at `b1910ec` (14 Nov 2026, the chunk 6b close-out): `CLAUDE.md`, the charter, `ROADMAP.md`, `STATUS.md`'s Next step, `docs/progress/handoff.md`, `docs/decisions/queue.md`, `capability-blueprint.md`, `kernel-challenge-suite-smlib-2026-11.md`, `fusion-parity-backlog.md`, `docs/kb/08-fusion-parity.md`, `pyproject.toml`, and the code and tests named in section 1. Not read: `fusion-sketcher-reference.md`, `test-harness-plan.md`, the chunk archives, the Project's `REVIEW-HANDOFF.md`.

A correction made the same day: the first draft was written from `main` alone and called Phase 2.5 unplanned. The working branch `phase-2-5` at `f15deb5` (23 Nov 2026) was then read for its hand-off note, its item list, the SPEC sections of the items still to do, `validate.py`, the feature list, the pins and the numbering, and sections 1, 4, 6 and 7 were corrected to it. Its other changed files (480 against `main`) were not read.

Tags: **[V]** read on the primary source on 23 Nov 2026; **[C]** checked in the repo, on `main` at `b1910ec` or on `phase-2-5` at `f15deb5` (the file is named); **[P]** the 7 Nov probe's result, quoted from `kernel-challenge-suite-smlib-2026-11.md`; **[U]** not verified (general knowledge); **[J]** no public figure exists, so the target is set here for JJ CAD and is provisional.

## Bottom line

1. **No public test scores Fusion against any other CAD program** [V]. SPECapc for Solidworks rates the workstation, needs a seat and gives relative scores. Dwayne has no Fusion install (`docs/kb/08-fusion-parity.md`) [C]. So the goal has to be measured in five layers that need no seat: kernel numbers, known-answer accuracy, public conformance files, capability rows, and speed on the RTX PC.
2. **One free source of Fusion's own output exists and the repo does not use it** [V][C]. Autodesk's Fusion 360 Gallery dataset holds 8,625 real sketch-and-extrude sequences with Fusion's resulting geometry, plus 8,251 assemblies (154,468 parts) and 32,148 joints. Replaying it is the only direct Fusion comparison JJ CAD can run (`BM-S7`, `BM-F1`). Its licence file was not read.
3. **JJ CAD has no written 3D precision promise.** Fusion's kernel family (ASM) works at 1e-5 mm inside ±100 m, as Autodesk states for Inventor [V]; the Fusion-specific figure is [U]. OCCT's base tolerance is 1e-7 mm and the probe measured 1e-12 on parts it builds [P], so the engine is ahead. The gap is on paper: the only numbers in code are `jjcad/kernel/validate.py`'s `DEFAULT_TOLERANCE = 1e-7` and its heal ladder [C].
4. **The heal ladder can accept a tolerance the size of a watch feature, without saying so** [C]. `validate()` retries `ShapeFix_Shape` at 1e-6, 1e-5 and 1e-4 mm with `SetMaxTolerance(tolerance * 100)`, so the last rung allows 0.01 mm, and it returns the healed body with no record of which rung passed. The ladder's watch-scale parts carry fillets of 0.015 to 0.02 mm [P]. Only Box and Fillet use it today, and the file is the same on `phase-2-5`; it matters from Phase 4's first feature (`BM-K4`).
5. **Standard data-quality checkers treat anything under 0.020 mm as a fault** [V] (the VDA 4955 default, as shipped in Creo ModelCheck). Watch-scale geometry sits below that, so another program may "heal" it away. JJ CAD needs its own scale-aware check and a report on export (`BM-X9`).
6. **Seven public corpora and standards are absent from the repo** [C] (a search of `ROADMAP.md`, `docs/research`, `docs/specs` and `docs/kb` finds none): CAx-IF validation properties, VDA 4955 quality checks, the Fusion 360 Gallery, the ABC dataset, ESICUP nesting instances, ISO 10791-7 and NAS 979 test pieces, and ISO 286 fits. NIST's STEP models are already planned (decision 229). Each has a home in an existing phase (section 3).
7. **Speed is gated for sketches and the viewer, not yet for solids** [C]: a sketch solve under 50 ms, 30 fps on one million triangles (55 to 61 measured), a sketch redisplay under 15 ms, and Phase 2.5's own timings (E10, E11, E14). Section 6's group P proposes the rest, to be recorded first and then locked.
8. **Three product needs in the charter have no roadmap row** [C]: watch-scale tooling (gear tooth forms, fits, tolerance stacks), casting shrink for printed patterns, and layered leather construction. Each is a scope question for Dwayne (section 7), not a gap this document may fill.

## 1. What JJ CAD has today (checked in code, not taken from the documents)

| Area | State | Where [C] |
|---|---|---|
| Phase | Phase 2 (the sketcher) closed and merged to `main`. Phase 2.5 is in build on `phase-2-5`: 26 engine items passed, E25 in progress, seven to do (M-R12, E13, E19, E22, E14, E15, E16) | `docs/progress/handoff.md` and `items.json` at `f15deb5` |
| Engine foundations | Passed on `phase-2-5`: typed commands, handles, transactions, permission classes, headless operations, error objects, the query API, the MCP add-on, the Job class with the STEP import on it, the redundant-and-conflicting diagnosis, the add-on manifest, the save that leaves nothing out | `items.json`; `docs/specs/phase-2-5.md` |
| Stack | Python 3.12, cadquery-ocp 7.8.1.1.post1 (OCCT 7.8), PySide6 6.12.0, planegcs 0.9.6, pyclipr 0.1.8, ezdxf 1.4.5; mcp 2.3.0 added on `phase-2-5` | `pyproject.toml` |
| Solid features | Two: Box and Fillet, on both branches. No extrude, revolve, boolean, shell or pattern yet | `jjcad/plugins/solid/features.py` |
| Kernel wrappers | Eight small modules: validate, shapes, topo (volume, area, centre of mass), step, step_worker, meshes, text, bspline2d; a ninth, measure, on `phase-2-5` | `jjcad/kernel/` |
| Validation | `BRepCheck_Analyzer`, then `ShapeFix_Shape` at 1e-6, 1e-5, 1e-4 mm; raises a plain error if all fail | `jjcad/kernel/validate.py` |
| STEP | Import only, in a subprocess worker. No STEP, IGES or STL writer anywhere in `jjcad/` | `jjcad/kernel/step.py`, `step_worker.py`, `jjcad/core/importers.py` |
| Naming | Persistent face, edge and vertex names carried through OCCT history | `jjcad/core/naming.py` |
| File format | `.jjcad` at schema 10 with nine migrations on `main`; schema 12 on `phase-2-5`, 13 to come with E19 | `jjcad/core/fileformat.py` |
| Sketch solver | PlaneGCS behind one backend; tests assert residuals of 1e-7 mm and 1e-9 | `jjcad/solver/planegcs_backend.py`, `tests/unit/sketch/test_solver_cases.py` |
| Parameters | Expressions with cycle detection and a plain message | `jjcad/core/parameters.py` |
| 2D exchange | DXF and SVG import and export; round trip held to 1e-6 mm | `jjcad/core/sketch/dxf*.py`, `svg*.py`; `ROADMAP.md` Phase 2 |
| Timed gates | Solve 50 ms on the PC (250 ms on the runner); one-million-triangle orbit 30 fps on a GPU (2 fps software); 400-edge sketch redisplay 15 ms on a GPU | `test_solver_cases.py`, `tests/ui/test_benchmark.py`, `tests/ui/sketch/test_sketch_timing.py` |
| Tests and items | 2,127 tests locally at Phase 2's close by `ROADMAP.md`'s count; 150 items passed on `phase-2-5`. Numbering there: decisions to 373, backlog to P84, Confirm rows to U133 | `ROADMAP.md`; `items.json`; the decisions file |
| Kernel benchmark | Planned, not built: decision 229's set, the 21-part challenge ladder, smlibpy as second opinion, the eight-point promotion bar. The probe's scripts are the seed of `tests/corpus` | `ROADMAP.md` Phase 4; `docs/research/kernel-probe-2026-11/` |

Consequence: every solid, assembly, CAM and drawing metric below is a target for a later phase. Only the rows whose State starts with `has` exist today, on `main` or on `phase-2-5`.

## 2. The bar on paper: Fusion's kernel beside JJ CAD's

| Item | Fusion | SolidWorks (reference only) | JJ CAD |
|---|---|---|---|
| Kernel | ASM, Autodesk Shape Manager [U] | Parasolid [V] | OCCT 7.8 now, 8.0.1 at Phase 4's start (decision 190) [C] |
| Linear resolution | 1e-8 m = 1e-5 mm, as Autodesk states for Inventor on ASM [V]; Fusion's own figure [U] | 1e-8 m = 1e-5 mm [V] | OCCT base 1e-7 mm [C]; no written promise |
| Angular resolution | about 1e-10 rad (ACIS heritage) [U] | 1e-11 rad [V] | OCCT 1e-12 rad [U] |
| Working envelope | ±100 m (Inventor on ASM) [V] | a 1 km box about the origin [V] | not stated. The charter's 10 x 20 ft gantry is 3,048 x 6,096 mm, so 10 m is the least it must hold |
| Sketch solver | D-Cubed; Autodesk is a named licensee [V] | D-Cubed [V] | PlaneGCS [C] |
| Blends on hard cases | commercial blend code; overflow handled in most cases [U] | the same class [V for Parasolid] | OCCT refuses any fillet or chamfer crossing a sphere's seam; one wrong shell in nine runs [P]; decision 243 guards both [C] |
| Proof without a seat | the Gallery dataset [V] | none | the ladder with exact references [C] |

## 3. Public benchmarks and corpora, and where each fits JJ CAD

| Benchmark or corpus | What it measures | Needs a Fusion seat | In the repo [C] | JJ CAD home |
|---|---|---|---|---|
| Fusion 360 Gallery, reconstruction set: 8,625 sequences, an extrude-volume file, 2.0 GB [V] | Fusion's own sketches and extrudes, replayable | no | no | `BM-S7` (after Phase 2.5's headless parity), `BM-F1` (Phase 4, after Extrude) |
| Fusion 360 Gallery, assembly set: 8,251 assemblies, 154,468 parts; joint set: 32,148 joints [V] | Fusion's own joints and assembly structure | no | no | Phase 6's planning; fields not read |
| NIST MBE PMI models (CTC, FTC, STC) [V] | STEP geometry and PMI made in commercial CAD | no | yes, decision 229 | `BM-X3` |
| CAx-IF Recommended Practice, Geometric and Assembly Validation Properties v4.6 [V] | volume, area, centroid written into the STEP file so a reader can recompute and compare | no | no | `BM-X2`, `BM-X3` |
| VDA 4955 and SASIG PDQ (ISO 10303-59) [V] | geometry quality: tiny edges, gaps, slivers, self-intersection; common default 0.020 mm | no | no | `BM-X9` |
| ABC dataset: about one million B-rep models with STEP [U] | import robustness at volume | no | no | `BM-X5` |
| ESICUP irregular nesting instances [U] | nesting yield against best-known public results | no | no | `BM-L3`, beside decision 196's nesting-engine test |
| ISO 10791-7:2020 Annex A S-piece; NAS 979 cone frustum [V] | multi-axis toolpath accuracy on a standard test piece | no | no | `BM-C4`, Phase 9 part 2 |
| ISO 286-1 and -2 [U] | limits and fits | no | no | `BM-H3`, only if section 7's D5 is yes |
| SPECapc for Solidworks [V] | the workstation, not the CAD program | yes | no | not usable; its test categories shaped group P |
| The challenge ladder and `refs.py` [P][C] | exact-answer blends, shells, tangent booleans, watch scale | no | yes | unchanged; `BM-K2` points at it |

Rules for a downloaded corpus: fetched by pinned version at test time, never committed, its licence read and recorded in `docs/kb/licences.md` first (the Gallery's and ABC's were not read for this document).

## 4. How this fits what JJ CAD already has

| JJ CAD already has [C] | This document adds |
|---|---|
| Decision 229's benchmark set, the ladder, expected values never from an engine | Sizes, envelope and tolerance rows around it (`BM-K1` to `K10`); nothing in it changes |
| Phase pass criteria in `ROADMAP.md` | A number where a criterion has none; new rows are marked `new` |
| The parity backlog (P1 to P84) and the Confirm register (U1 to U133), as numbered on `phase-2-5` | No backlog row. A capability Fusion ships that the roadmap lacks is raised in section 7 for the planner chat to number |
| Decision 168's timing rule and the two renderer tiers | Group P's budgets, each written to that rule |
| `capability-blueprint.md`'s feature matrices | Not repeated. This document is the measurable half |

## 5. Method rules (JJ CAD's own, restated so each metric below can be read alone)

1. Expected values never come from JJ CAD or any one engine: a closed form, or two independent engines within 1e-6 with a fine-mesh integration as tie-breaker (decision 244).
2. Every test is seen failing first, with its figure printed in plain English (invariant 4).
3. A timed metric judges the faster of two timings of the same work, prints the slowest sample, and has a tight limit on the RTX PC and a loose one on a software renderer or the hosted runner (decision 168). The PC's figure is the headline.
4. A provisional target `[J]` is recorded on its first run and then only tightened, as the nightly action matrix's pass rate "never falls".
5. Each metric's class: **Match** (Fusion does it; JJ CAD must), **Better** (a labelled JJ CAD addition, or a behaviour shown to be better, decision 290), **Gap** (not planned; stays labelled until Dwayne decides).
6. State: **has** (a test or criterion exists on `main`, or its item has passed on `phase-2-5`; where only the item's pass was read, the cell says so), **planned** (`ROADMAP.md` names it; this row adds the number), **new** (not in `ROADMAP.md`).

## 6. The metric registry

97 metrics in 11 groups; 67 of them add something `ROADMAP.md` does not hold today (a metric or a number). IDs carry the prefix `BM-` so they cannot be mistaken for backlog rows (P), Confirm rows (U), ladder parts (G, W, B, T, P, V, H, A), items or S- and M-entries.

### K: kernel accuracy

| ID | Metric and method | Baseline | JJ CAD target | Class | Home | State |
|---|---|---|---|---|---|---|
| BM-K1 | Box, cylinder, cone, sphere, torus at 0.05, 50 and 5,000 mm: volume, area, centre of mass against the closed form | no published Fusion error [J]; OCCT 8.0.1 at 1e-12 to 1e-14 on the ladder [P] | relative ≤ 1e-9 | Match | Phase 4 chunk 1 | planned; sizes and number new |
| BM-K2 | The challenge ladder, 21 parts and 2 procedures | `refs.py` | as decision 244 | Match | Phase 4 | planned; no change |
| BM-K3 | Smallest feature that survives extrude, cut, fillet, STEP out and in | ASM 1e-5 mm [V] | a 0.01 mm step survives; size error ≤ 1e-5 mm | Match | Phase 4 | new |
| BM-K4 | Tolerance after work: the largest vertex, edge and face tolerance recorded on every feature result and after 50 chained booleans; the heal rung that passed recorded | ASM 1e-5 mm [V] | ≤ 1e-5 mm unhealed; a healed body never above one tenth of its smallest feature, else refused with an error object | Match | Phase 4 item 1 or 2, on Phase 2.5's error objects (E6a, passed) | new |
| BM-K5 | Angular closure of a 360-instance circular pattern; axis direction error | 1e-11 rad Parasolid [V]; ASM [U] | ≤ 1e-10 rad | Match | Phase 4 patterns | new |
| BM-K6 | Envelope: `BM-K1` and `BM-K3` repeated 1 m, 10 m and 100 m from the origin | ASM ±100 m [V]; JJ CAD's sketch reach is 1e8 mm (decision 365) [C] | same limits to 10 m; figures reported at 100 m | Match to 10 m; Gap beyond | Phase 4 | new |
| BM-K7 | Mixed scale: ladder part W2 and a 3,048 x 6,096 mm sheet in one design, both valid | [U] | both valid; `BM-K3` holds | Match | Phase 6 | new |
| BM-K8 | Repeatability: three fresh processes per part (R1), widened to exported bytes of STEP, DXF, SVG, HPGL and G-code with the STEP header's time stamp fixed | not claimed by Fusion [J] | 100 percent identical | Better | Phase 4; Phase 5.5 | R1 planned; bytes new |
| BM-K9 | Mesh honours the chord tolerance set: largest measured chord error on a sphere, a torus and a spline face | Fusion's refinement settings [U] | ≤ the setting | Match | Phase 5 | new |
| BM-K10 | Mass properties with the inertia tensor against the closed form | Fusion Properties, no published error [U] | relative ≤ 1e-9 | Match | Phase 4 Inspect | mass planned; inertia new |
| BM-K11 | Every feature result passes `BRepCheck`; shell, offset and thicken also pass decision 243's two promise checks | n/a | 100 percent | Match | every phase | has; planned |

### S: sketcher (Phase 2 is closed; these check what exists)

| ID | Metric and method | Baseline | JJ CAD target | Class | Home | State |
|---|---|---|---|---|---|---|
| BM-S1 | Solver residual on fully constrained sketches | D-Cubed: bounded by machine resolution [V] | ≤ 1e-7 mm | Match | Phase 2 | has |
| BM-S2 | Solve time, fully constrained sketch | [J] | < 50 ms on the PC | Match | Phase 2 | has |
| BM-S3 | Drag: time per solved frame at 150, 400 and 1,000 coupled unknowns | [J] | ≤ 4, 16 and 100 ms | Match | Phase 2.5's E14 (to do), then Phase 3 | E14 times a typed step, a parameter change and a dimension edit at 50 to 400 entities; the drag frame is new |
| BM-S4 | Diagnostics: 30 seeded faults, the redundant and the conflicting constraint named exactly | Fusion's over-constraint warning [U] | 100 percent | Better | Phase 2.5's E9 (passed) | has, by the item's pass; the 30-fault count new |
| BM-S5 | Convergence from perturbed starts on 200 sketches; no branch flip during a drag | [J] | ≥ 99.5 percent; 0 flips | Match | Phase 2.5's E10 (passed) and E22 (to do) | no flip on a dimension edit: has; the convergence rate new |
| BM-S6 | Profile detection on 100 nested and crossing sketches; area against Green's theorem | [J] | 100 percent; area relative ≤ 1e-9 | Match | Phase 2 tests | extends |
| BM-S7 | Fusion sketch replay: Gallery sketches rebuilt headless; curve count, profile count and profile area against Fusion's record | Fusion's own output [V]; fields [U] | ≥ 99 percent agree | Match | any time now: the headless operations passed (E5a to E5f) | new |
| BM-S8 | DXF round trip | n/a | within 1e-6 mm | Match | Phase 2 | has |

### F: features and robustness

| ID | Metric and method | Baseline | JJ CAD target | Class | Home | State |
|---|---|---|---|---|---|---|
| BM-F1 | Fusion replay: the Gallery reconstruction set rebuilt; body count and volume against Fusion's own result for each design | Fusion's own output [V] | ≥ 99 percent valid; volume relative ≤ 1e-5 | Match | Phase 4, after Extrude | new |
| BM-F2 | Fillet and chamfer set of 40 beyond the ladder: tangent chains, three-edge corners (convex, concave, mixed), variable radius, radius above the neighbour face, seams, spline edges | commercial blends [U]; OCCT seam refusals [P] | ≥ 90 percent built after the fallback ladder; every failure an error object; 0 invalid bodies returned | Match; the rest a labelled Gap | Phase 4 | planned ("known-difficult cases"); numbers new |
| BM-F3 | Boolean set of 500 pairs: coplanar, tangent, near-coincident at 1 and 10 times tolerance, slivers | [J]; T1 [P] | ≥ 99 percent valid; 0 "success but wrong" | Match | Phase 4 | new |
| BM-F4 | Shell and offset where thickness nears the smallest concave radius, 30 cases | P4: three answers in nine runs [P] | ≥ 95 percent; a wrong hollow always stopped | Match | Phase 4 | planned (decision 243); number new |
| BM-F5 | Naming: 100 scripted upstream edits that add or remove edges under a later fillet | Fusion can rebind to the wrong face [U] | 0 silent wrong-face rebinds | Better | Phase 4 | extends "95 percent of the regeneration suite" |
| BM-F6 | Undo and redo: 1,000 random command runs; the state dump equal after undo-all then redo-all | [J] | 100 percent | Better | on Phase 2.5's transactions (E3a, E3b, passed), beside E21 and E23 | the 1,000-run figure new |
| BM-F7 | Full regenerate equals the evaluation cache's result | [J] | 100 percent | Match | Phase 4 (SolidCraft B8) | new |
| BM-F8 | Expressions drive solid features; a cycle is refused in plain words | Fusion Change Parameters [U] | 30 cases, 100 percent | Match | Phase 4 | has for sketches |
| BM-F9 | Loft and sweep validity on 20 cases with rails and twist | [U] | ≥ 95 percent; closed form within 1e-6 where one exists | Match | Phase 4 | new |
| BM-F10 | The 50 benchmark parts regenerate valid | n/a | 100 percent | Match | Phase 4 | planned |
| BM-F11 | Nightly action matrix: every operation on every face and edge of the corpus | n/a | the pass rate never falls | Match | Phase 4 | planned |

### L: leather

| ID | Metric and method | Baseline | JJ CAD target | Class | Home | State |
|---|---|---|---|---|---|---|
| BM-L1 | Stitch holes along a curved edge: spacing error, count, a hole on every corner, equal counts on mating edges | Fusion has no leather tool [U] | spacing ≤ 0.01 mm; counts exact | Better | Phase 3 | planned; number new |
| BM-L2 | Seam allowance offset on 50 outlines with tight and self-crossing cases | Fusion Offset [U] | ≤ 1e-3 mm; 0 self-intersections | Match | Phase 3 | extends the Offset tests |
| BM-L3 | Nesting yield on ESICUP instances, 60 s, fixed seed, for each engine in decision 196's test | best-known public results [U] | ≥ 95 percent of best known; same answer for the same seed | Match | Phase 3's start | new |
| BM-L4 | Hide nesting with defect zones and grain limits | n/a | 0 pieces on a defect; grain within 1 degree of its limit | Better | Phase 3 | planned; grain number new |
| BM-L5 | Template families: every template at three sizes; the belt at every size of the run (US 26 to 60 in, EU 70 to 130 cm; `shop-reference-specs-2026-11.md` section 1.2) | published maker specifications | all regenerate; one golden DXF per size | Match | Phase 3 | planned; the full run new |
| BM-L6 | 1:1 output: SVG, DXF, tiled PDF and HPGL bounds against the model | n/a | ≤ 1e-4 mm in the file | Match | Phase 3 | planned |
| BM-L7 | Mating edges and gussets: stitched lengths equal | n/a | ≤ 0.05 mm | Better | Phase 3 | new |

### X: exchange

| ID | Metric and method | Baseline | JJ CAD target | Class | Home | State |
|---|---|---|---|---|---|---|
| BM-X1 | STEP export read back by an independent reader (smlibpy) | [U] | 0 errors on 30 exports | Match | Phase 4 | planned (S1; decision 232). No writer exists today [C] |
| BM-X2 | STEP carries the CAx-IF validation properties | Recommended Practice v4.6 [V] | written; self-consistent within 1e-6; compared on import | Match | Phase 4 | new; OCCT's support for writing them [U] |
| BM-X3 | NIST CTC, FTC, STC: import valid; volume and area against the files' own validation properties | NIST [V] | 100 percent valid; within 1e-6 | Match | Phase 4 | import planned; comparison new |
| BM-X4 | Semantic PMI in AP242 | Fusion ships PMI [U] | none until Phase 8's GD&T | Gap | Phase 8 | not planned as STEP PMI |
| BM-X5 | 1,000 pinned ABC STEP files through the import worker | [U] | ≥ 99 percent valid; 0 crashes; the window never stalls | Match | Phase 4, on E11's Job class (passed) | new |
| BM-X6 | DXF structure, units and true arcs; clean in ezdxf's audit | n/a | 0 audit errors | Match | Phase 2 | has |
| BM-X7 | Export, import, export again: geometry and second-pass bytes | [J] | ≤ 1e-6 mm; bytes stable | Better | Phase 4 | has for DXF; STEP new |
| BM-X8 | STL and 3MF: chord error, watertight, units | Fusion [U] | ≤ the setting; 0 open edges | Match | Phase 5 | planned; numbers new |
| BM-X9 | Scale-aware quality check on every export: tiny edges, gaps, slivers, self-intersection; a list of features under 0.020 mm | VDA 4955 default 0.020 mm [V] | 0 faults at 0.020 mm on shop-scale parts; at one tenth of the smallest feature on watch-scale parts | Better | Phase 4 or 5 | new |
| BM-X10 | Kerf: a 50 x 30 mm plate with a 10 mm hole at 0.20 mm kerf | LightBurn's kerf offset (the blueprint) | toolpath within 1e-4 mm; geometry unchanged | Match | Phase 5.5 | planned; number new |
| BM-X11 | HPGL and DMPL: scale; knife-offset corner path | Summa-class [U] | scale exact; corner error ≤ 0.05 mm | Match | Phase 3's thin lane | planned; number new |
| BM-X12 | Native CAD files (Parasolid, ACIS, JT, others) | Fusion reads many [U] | none | Gap | decision 225 | settled |

### A: assemblies

| ID | Metric and method | Baseline | JJ CAD target | Class | Home | State |
|---|---|---|---|---|---|---|
| BM-A1 | Joint coverage against Fusion's joint list | Fusion [U] | every joint `ROADMAP.md` Phase 6 lists | Match | Phase 6 | planned |
| BM-A2 | Joint solver residual | [J] | ≤ 1e-6 mm and 1e-6 rad | Match | Phase 6 | new |
| BM-A3 | 500 instanced parts: orbit frame rate | [J]; Dwayne's SJ Cad answer of 23 Nov | ≥ 30 fps on the RTX PC | Match | Phase 6 | new; D4 |
| BM-A4 | 2,000 and 10,000 parts | Fusion handles them [U] | reported only | Gap | Phase 6 | new |
| BM-A5 | Interference volume against the closed form; tangent contact is not a clash | n/a | relative ≤ 1e-6; 0 false clashes | Match | Phase 6 | planned; numbers new |
| BM-A6 | Mass roll-up against the parallel-axis closed form | [U] | relative ≤ 1e-9 | Match | Phase 6 | new |
| BM-A7 | Parts list counts; STEP assembly round trip of names, colours and placements | [U] | exact; placement ≤ 1e-6 mm | Match | Phase 6 | new |
| BM-A8 | Motion link: a gear train's ratio end to end; joints stay inside their limits | [U] | ratio ≤ 1e-9; limits held | Match | Phase 6 | limits planned; ratio new |

### H: watch scale (only BM-H5 and H6 are in the roadmap; the rest wait on D5)

| ID | Metric and method | Baseline | JJ CAD target | Class | Home | State |
|---|---|---|---|---|---|---|
| BM-H1 | Involute flank against the analytic curve at 50 radii, module 0.05 to 10 mm | Fusion's sample gear script [U] | ≤ 1e-5 mm | Better | D5 | new |
| BM-H2 | A module 0.05 mm wheel and pinion: valid, no overlap through one mesh cycle, STEP round trip | [J] | valid; 0 overlap; volume within 1e-6 | Better | D5 | new |
| BM-H3 | ISO 286 limits for H7, g6, f7, p6 from 1 to 500 mm against the tables | [U] | exact | Match | D5 | new |
| BM-H4 | Tolerance stack: worst case and root-sum-square against the closed form | no native Fusion tool [U] | ≤ 1e-9 | Better | D5 | new |
| BM-H5 | Ladder parts W1, W2 and H1 (the M1 x 0.25 thread) | `refs.py` | as decision 244 | Match | Phase 4 | planned |
| BM-H6 | Turning for arbors, pinions and screws | Fusion turning [U] | a turned part's G-code matches its reference | Match | Phase 9 part 2 | planned |

### C: CAM

| ID | Metric and method | Baseline | JJ CAD target | Class | Home | State |
|---|---|---|---|---|---|---|
| BM-C1 | Strategy coverage against `ROADMAP.md` Phase 9's list | Fusion with its extensions [U] | every listed strategy | Match | Phase 9 | planned |
| BM-C2 | Toolpath deviation from the true surface on a sphere, a torus and a freeform face | tolerance is user-set in Fusion, commonly 0.01 mm [U] | ≤ the operation's tolerance | Match | Phase 9 | number new |
| BM-C3 | Analytic arcs posted as G2 and G3 | [U] | 100 percent | Match | Phase 9 | arc fitting planned |
| BM-C4 | Virtual cut of the NAS 979 cone frustum and the ISO 10791-7 Annex A S-piece; simulated stock against the model | standard machine-acceptance pieces [V] | deviation ≤ tolerance | Match | Phase 9 part 2 | new |
| BM-C5 | Gouge check on the benchmark parts | n/a | 0 gouges | Match | Phase 9 | planned |
| BM-C6 | Adaptive clearing: largest engagement angle on a test pocket | [U] | ≤ the set angle plus 2 degrees | Match | Phase 9 | new |
| BM-C7 | Posts: golden G-code and a back-plot of the tool tip | n/a | tip error ≤ 1e-3 mm | Match | Phase 9 | planned; number new |
| BM-C8 | Holder, shank and fixture collisions seeded into test jobs | [U] | 100 percent caught | Match | Phase 9 | planned |
| BM-C9 | Compute time: 3-axis parallel finish, 100 x 100 mm, 0.1 mm stepover | [J] | ≤ 10 s on the PC | Match | Phase 9 | new |
| BM-C10 | The preview equals the post equals JJ Control's backplot | n/a | move for move | Better | Phase 5.5 | planned (decision 256) |
| BM-C11 | Cut accuracy on the real machine | machine-dependent | a shop step, logged, never a gate (decision 195) | n/a | Phase 5.5, 9 | planned |

### P: speed and capacity (all `[J]`: record on the RTX PC first, then lock; decision 168's rule)

| ID | Metric | JJ CAD target on the PC | Class | Home | State |
|---|---|---|---|---|---|
| BM-P1 | Cold start to a usable window | record, then ≤ 3 s | Match | Phase 3's planning | new |
| BM-P2 | One feature regenerate (extrude and cut on a 100-face body) | ≤ 50 ms | Match | Phase 4 | new |
| BM-P3 | Full regenerate of a 100-feature part | ≤ 3 s | Match | Phase 4 | new |
| BM-P4 | Edit the last feature with the evaluation cache warm | ≤ 100 ms | Match | Phase 4 | new |
| BM-P5 | Fillet 50 edges on a 200-face body | ≤ 1 s | Match | Phase 4 | new |
| BM-P6 | Boolean of two bodies of about 500 faces | ≤ 500 ms | Match | Phase 4 | new |
| BM-P7 | Orbit at one million triangles | gate 30 fps; 55 to 61 measured [C]; propose ≥ 50 | Match | Phase 1 | has |
| BM-P8 | Orbit at 500 parts and five million triangles | ≥ 30 fps | Match | Phase 6 | new |
| BM-P9 | Hover highlight after the pointer stops | ≤ 16 ms | Match | Phase 4 | new for solids |
| BM-P10 | Peak memory with a 500-part assembly open | record; the limit set once the PC's RAM is on file | Match | Phase 6 | new |
| BM-P11 | STEP import of a 50 MB file; the window answers within 1 s throughout | ≤ 60 s; 1 s | Match | Phase 2.5's E11 (passed) | the 1 s answer passed with E11; 60 s new |
| BM-P12 | UI thread never blocked over 100 ms while a worker job runs | 0 blocks | Better | on E11's Job class (rule 12) | new |
| BM-P13 | Undo and redo of a solid feature | ≤ 50 ms | Match | Phase 4 | new |
| BM-P14 | Save and open of a 100-feature design; autosave never stalls input | ≤ 1 s; 0 stalls | Match | Phase 2.5's E13 (to do) for autosave; Phase 4 for the timing | new |
| BM-P15 | Interference check across 500 parts | ≤ 10 s | Match | Phase 6 | new |
| BM-P16 | Memory after 1,000 regenerate cycles | growth ≤ 1 percent | Match | Phase 4 | new |

### D: drawings, and E: platform and data safety

| ID | Metric and method | Baseline | JJ CAD target | Class | Home | State |
|---|---|---|---|---|---|---|
| BM-D1 | Hidden-line views: edge positions against the model; printed scale | [U] | ≤ 1e-4 mm; to scale | Match | Phase 8 | counts planned; number new |
| BM-D2 | GD&T frames and datums to ASME Y14.5 and ISO | Fusion drawings [U] | golden frames | Match | Phase 8 | planned |
| BM-E1 | Autosave recovery: 50 forced closes | [U] | 0 edits lost | Match | Phase 2.5's E13 (to do) | planned (its SPEC tests one forced close by real input); the count of 50 new |
| BM-E2 | Every older sample file opens through the migrations | n/a | 100 percent | Match | every schema bump | has |
| BM-E3 | Every registered command gives the same state headless as in the window | n/a | 100 percent | Better | Phase 2.5's E5a to E5f (passed) | has, by the items' pass |
| BM-E4 | No `machine` command reachable from headless or MCP | n/a | 0 | Better | Phase 2.5's E4 and E8 (passed) | has, by the items' pass |
| BM-E5 | The full test run with the network blocked; no account anywhere | Fusion needs a sign-in [U] | all green | Better | Phase 3's planning | new test of scope decision S3 |

## 7. Points for the planner chat (recommendation first)

For Dwayne (scope, a product promise, or what he sees):

| # | Question | Options, recommended first |
|---|---|---|
| D1 | Adopt this registry as the yardstick beside decision 229's set? | (1) Yes: each phase's planning copies its `new` rows into that phase's Tests, the planner chat fixing each number; (2) keep it as background only |
| D2 | A written 3D precision promise | (1) "Sizes hold to 1e-5 mm, Fusion's kernel resolution, out to 10 m; a healed body never carries a tolerance above one tenth of its smallest feature" (`BM-K3`, `K4`, `K6`); (2) leave it unstated |
| D3 | The Fusion replay (`BM-S7`, `BM-F1`) | (1) Yes, once its licence is read and recorded; sketches as soon as he likes (the headless operations have passed), extrudes in Phase 4; (2) no |
| D4 | Assembly size JJ CAD must stay smooth at | (1) 500 parts at 30 fps on the RTX PC, his SJ Cad answer of 23 Nov, with 2,000 and up reported only; (2) another figure |
| D5 | Watch-scale tooling the charter's "watch parts" family needs but the roadmap lacks: tooth-form generator, ISO 286 fits, tolerance stack | (1) A Watch pack on the public API, placed by the Packs table's rule (none ahead of Phase 9 part 1 unless he asks), its rows numbered on the backlog as non-Fusion additions; (2) inside Phase 4 and 6; (3) not wanted |
| D6 | Casting shrink for printed patterns (the charter names casting; no roadmap row) | (1) A row in Phase 5: scale by a per-alloy factor from the shop library, with a draft check; (2) leave to Body Scale by hand |
| D7 | Layered leather (two layers and a core, as his belt line uses) | (1) A row in Phase 3 beside the belt template; (2) Phase 7 with thickness and folds |
| D8 | "Industrial machinery" is SJ Cad's second vertical; JJ CAD's charter does not list it as a product family | (1) Leave the charter as it is: machinery parts are served by the general solid modeller; (2) add it as a fifth family for decision 107's test parts |

The planner chat's own calls (engineering, no decision needed): which test file holds each metric; the exact provisional numbers in group P after the first recorded run; where `BM-K4`'s tolerance record lives (the error object or the state dump); whether `BM-X5` runs nightly or per phase.

## 8. Not verified and limits

- The Fusion 360 Gallery's licence (`LICENSE.md`) and its reconstruction JSON's field list were not read; the dataset page gave counts and sizes only. ABC's and ESICUP's terms were not read.
- Fusion's own kernel tolerance, angular resolution and performance are not published in any source read; the ASM figures are Autodesk's for Inventor.
- Every `[U]` cell about Fusion's behaviour must be checked against Autodesk's own words before it shapes a build (charter section 2).
- Whether OCCT 7.8 or 8.0.1 writes CAx-IF validation properties through OCP was not tested.
- This chat did not run JJ CAD, its tests or the probe. Section 1 is a reading of the code, not a run.
- `phase-2-5` was read in part (see the header). A State of "has, by the item's pass" rests on `items.json`, not on a reading of that item's tests.
- The PC's CPU and RAM are not in the repo; group P's memory limit waits on them.
- The eleven corrections the SJ Cad planner made to that build's version of this document were about that build's code; the one that carries over is the STEP time stamp in `BM-K8`.

## 9. Sources (read 23 Nov 2026 unless marked)

| Topic | Source |
|---|---|
| Parasolid precision 1e-8, 1 km box, angular 1e-11 | Bentley MicroStation help, "Advanced Unit Settings": https://docs.bentley.com/LiveContent/web/MicroStation%20Help-v25/en/AdvancedUnitSettings.html |
| ASM tolerance 1e-8 m, ±100 m | Autodesk Inventor help, "About Model Size and Data Precision": https://help.autodesk.com/cloudhelp/2017/ENU/Inventor-Help/files/GUID-84623939-38A8-49BF-8D97-BB9DA3697056.htm |
| D-Cubed licensees and accuracy | Siemens: https://blogs.sw.siemens.com/plm-components/geometric-constraint-solving-1-introduction/ |
| SPECapc for Solidworks | https://www.spec.org/products/fairuse/specapc_for_solidworks ; https://spec.org/gwpg/publish/sw2019_rel.html |
| Fusion 360 Gallery dataset | https://www.github.com/AutodeskAILab/Fusion360GalleryDataset ; https://arxiv.org/pdf/2010.02392 |
| NIST MBE PMI test cases | https://www.nist.gov/el/systems-integration-division-73400/mbe-pmi-validation-and-conformance-testing-project |
| CAx-IF validation properties v4.6 | https://www.mbx-if.org/documents/rec_prac_gvp_v46.pdf |
| VDA 4955 defaults (0.020 mm) | PTC Creo ModelCheck: https://support.ptc.com/help/creo/creo_pma/usascii/model_analysis/modelcheck/GeomIntegrityCHECK_Configuration_Options_and_The.html |
| SASIG PDQ to ISO 10303-59 | https://committee.iso.org/standard/43436.html |
| ISO 10791-7:2020; NAS 979 | https://www.iso.org/standard/73814.html ; https://daaam.info/Downloads/Pdfs/proceedings/proceedings_2018/023.pdf |
| Parasolid blend overflow | Shapr3D, "What is B-rep": https://www.shapr3d.com/content-library/what-is-b-rep |
| OCCT fillet and boolean reports | https://dev.opencascade.org/content/filleting-and-boolean-reliability |
| JJ CAD's own records | the repo at `b1910ec`, files named in the text |
