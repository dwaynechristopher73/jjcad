# Kernel challenge parts, the upstream lessons watch, and NVIDIA's SMLib up close (7 Nov 2026)

Written by the JJ CAD research assistant (a chat in the CAD/CAM BUILD Project) at Dwayne's request of 7 Nov 2026: find where SolidCraft's and solidcore's issues, fixes and team talk can be read, keep up with them, design hard test parts ("a sphere with a slot on one side, fillets and chamfers on the internal slot edges and on the other sides of the slot", and harder), then "dig into the NVIDIA geometry engine they just made open source". His answers before the work ran: a **weekly lessons digest**; a **tiered ladder of about 20 parts**; **probe now on raw OCCT, gate in Phase 4**.

Research only: nothing here changes code or a rule. The planner chat puts section 6 to Dwayne and turns his answers into prompts.

Tags: **[V]** read on the primary source 7 Nov 2026; **[P]** measured by this chat's probe (section 1), scripts in `docs/research/kernel-probe-2026-11/`; **[R]** from the extended research report of 7 Nov (its sources); **[U]** not verified.

## Bottom line

1. **OCCT 8.0.1 is the most exact engine we have, but it refuses every fillet or chamfer whose edge crosses a sphere's seam** [P]. Our sphere-groove parts failed on OCCT in the default orientation and built to 5.5e-8 of the exact answer once the groove was turned 37° off the seam. JJ CAD needs a seam-aware retry before Phase 4's parts can pass.
2. **OCCT twice reported success on a wrong result** [P]: a ball-end pocket came back invalid (caught only by BRepCheck), and the shell of the filleted pocket gave three different answers in nine fresh processes (6 right, 1 with the cavity turned inside out, 2 with no cavity at all), each reported valid.
3. **NVIDIA's SMLib built the seam blends OCCT refused, but less exactly** (about 1e-6 against OCCT's 1e-12, and 1.8e-5 at watch scale) [P]. Its raw Python wheel (`usd-brep`) returned a broken body as success three times in 19 parts.
4. **The raw `usd-brep` wheel cannot do the job decision 232 gives it**: it reads no STEP (only SMLib's own files and USD), and has no full validity check (only "is it closed") [V]. **`smlibpy`** (AWV Informatik, the company that has shipped SMLib inside ClassCAD for over 20 years) wraps the same kernel with about 65 logged memory-safety fixes, STEP and OCCT `.brep` in and out, the kernel's own validity check, and time limits. It built 13 of 19 parts and refused the other 6 with the place and the reason; it never returned a bad body [P][V].
5. **Chamfers mean three different things on a curved face**: OCCT measures a straight-line setback, raw `usd-brep` only offers a ball-chord bevel on chosen edges, and smlibpy uses its own measure [P]. Fusion's meaning must be confirmed before JJ CAD's Chamfer is built.
6. **Where to watch** [R]: everything useful is on GitHub. That means the issues and PRs of `tangency-labs/solidcraft` and `tangency-labs/solidcore`; their known-failing lists; solidcore's `plan/upstream-issues/`; usd-brep's CHANGELOG and KNOWN_ISSUES; and smlibpy's patch table (each new row is a newly found SMLib bug). Discord is the only other channel, and it needs a login.

## 1. The probe: 19 hard parts on three engines

**Set-up [P].** Python 3.12; `cadquery-ocp 8.0.1.1.0` (OCCT 8.0.1, the version decision 190 moves to); `usd-brep 1.0.1` (NVIDIA's wheel); `smlibpy 0.6.2`. Every part was built in a fresh process, three times per engine. Each run was measured for volume, area, centre of mass, bounding box, face and edge counts and validity, and compared with exact values from `refs.py`. Those values come from closed forms and 30-digit integration of the profile, never from an engine's output. One value was checked a second way (a fine grid integration agreed to 6e-7).

**The parts.** All are built on a 40 mm ball (R 20):

- **Groove (G):** a slot 8 mm wide running all the way round, with a floor at radius 12. Every blend on it is exact by Pappus's theorem.
- **Pocket (P):** a stadium-shaped slot on one side only, 24 mm long and 8 mm wide, with its floor 12 mm up.
- **B and T:** a box with every edge rounded (B), and a plate with a Ø40 hole touching its edge (T).

| Part | What it tests | OCCT 8.0.1 | usd-brep 1.0.1 (raw SMLib) | smlibpy 0.6.2 (patched SMLib) |
|---|---|---|---|---|
| G1 groove | sphere and plane trims, seam, poles | exact (4e-12) | 7.5e-8 | 7.5e-8 |
| G2 + floor fillets r1.5 (concave) | rolling ball, plane and cylinder | exact (3e-12) | 7.5e-8 | 7.5e-8 |
| G3 + rim fillets r2 (sphere meets wall) | rolling ball across the sphere's seam | **refused** (fillet not done) | 1.1e-6 | 1.1e-6 |
| G4 + rim chamfers 1.5 | chamfer on a curved face | **refused** | built; ball-chord meaning (1e-8) | built; its own meaning (section 1.1) |
| G5 floor fillets + rim fillet one side + rim chamfer other side | mixed chain | **refused** | 5.4e-7 (ball-chord) | built (own chamfer) |
| G6 = G5, groove turned 37° off the seam | seam and pole moved | **5.5e-8** (straight-line chamfer) | 7.9e-7 | built (own chamfer) |
| G7 floor fillets r = half-width (floor consumed) | topology change | **refused** | 7.3e-8 | 7.3e-8 |
| G8 floor fillets r = half-width − 0.001 | sliver floor | exact (3e-12) | 7.3e-8 | 7.3e-8 |
| W1 = G5 at 1:100 (ball 0.4 mm, fillets 0.015–0.02 mm) | watch scale | **refused** (seam) | 7.5e-6 | built (own chamfer) |
| W2 = G6 at 1:100 | watch scale, seam moved | **5.7e-8** | **1.8e-5** | built, warns of 2e-5 face gaps |
| B1 box 40×30×20, all 12 edges r3 | three-round corners | exact (1e-14) | 2e-11 | exact |
| B2 = B1 hollowed 1.5 inward | shell of a filleted body | exact (3e-14) | 2.2e-6 | exact (1e-15) |
| T1 plate, Ø40 hole touching its edge | tangent boolean | exact | **broken body returned as success** | refused: "touches tangentially, move the tool" |
| P0 pocket | plane, cylinder and sphere trims | all three agree to 8e-10 | ″ | ″ |
| P1 + floor fillets r1.5, rim fillets r1 | fillet chains with tangent joins | built | built (5.9e-7 from OCCT) | refused at the line-to-arc join (located) |
| P2 + rim chamfer 1 instead | chamfer where the face angle changes | built (straight-line) | built (ball-chord) | refused: angle runs 101.5–126.9° |
| P3 ball-end pocket, floor fillet r = half-width | consumed floor | **built but invalid** (BRepCheck false) | refused (SM_ERR 1001) | refused (located) |
| P4 = P1 hollowed 1.5 (thicker than the r1 rims) | shell after fillet | **3 answers in 9 runs** (below) | **broken body returned as success** | refused (at P1's fillet) |
| P5 = P1 on a ball turned 90° | seam and pole moved | same as P1 to 1e-9 | **broken body returned as success** | refused (at P1's fillet) |

Numbers are the relative volume error against the exact value; area errors are of the same size. Every engine gave identical numbers on its three runs of every part except OCCT's P4.

**OCCT's P4 over nine fresh processes [P]:** 6 runs gave 7,347.6 mm³, the right hollow. 1 run gave 57,250.4 mm³ (the cavity turned inside out, volume added instead of removed). 2 runs gave 32,299.0 mm³, the un-hollowed body, with the shell silently doing nothing. All nine passed BRepCheck. All nine are detectable by two cheap checks: a hollow must weigh less than the body it came from, and must have one more shell.

**Scorecard [P]:**

| | Built right | Refused cleanly | Returned a bad body as success | Non-repeatable |
|---|---|---|---|---|
| OCCT 8.0.1 | 12 | 5 (seam ×4, consumed floor) | 1 (P3, caught by BRepCheck) | 1 (P4) |
| usd-brep 1.0.1 | 15 | 1 | 3 (T1, P4, P5) | 0 |
| smlibpy 0.6.2 | 13 | 6 | 0 | 0 |

### 1.1 What each finding means for JJ CAD

- **Seams [P].** OCCT puts a seam edge on every sphere, cylinder and torus face. A blend whose edge is cut by a seam failed every time here, as FreeCAD #5665 reports [R]. Turning the groove off the seam fixed all of it. So JJ CAD's kernel layer needs a retry: when a fillet or chamfer fails and a chosen edge is split at a periodic face's seam, rebuild with that primitive's seam turned away from the chosen edges (a hidden recipe value, so it replays), then retry once. This belongs in Phase 4's fillet fallback ladder as step 1. Users never see seams in Fusion, so it is parity, not a departure.
- **Silent success [P].** The rule "BRepCheck after every feature" (rule 5) caught P3 but not P4. It needs two more checks after every shell and offset: the volume moves the right way, and the shell and solid counts are what the operation promises. A failure stops the feature with a message. It is never retried until it passes.
- **Watch scale [P].** OCCT kept its accuracy at 1:100 (6e-8). SMLib's accuracy fell 15- to 20-fold and smlibpy warned of face gaps, because SMLib works to an absolute tolerance of 1e-5 (its smallest fillet is 8e-5 [V]). For watch parts, OCCT stays the author. Any SMLib check at watch scale must model in micrometres (scaled up 1000×) or be read with a looser bar.
- **Chamfer meaning [P].** OCCT matched the straight-line ("chord") setback to 3.6e-8 (G4 turned off the seam) and 5.5e-8 (G6). Raw usd-brep matched a rolling-ball chord to 1e-8: its `fillet_edges(xsect_type=0)` is a ball-chord bevel, and its only constant-distance chamfer, `chamfer_fillet`, does every edge at once [V]. smlibpy matched neither: on the 101.5° rim its 1.5 mm behaved like 1.59 mm both sides, and it refuses chamfers where the angle between the faces changes. Fusion's own meaning on a curved face is **unconfirmed**. It needs a Confirm row quoting Autodesk before JJ CAD's Chamfer item, and until then OCCT's straight-line setback stands.
- **OCP 8.0.1 API breaks met while writing the probe [P]** (for decision 190's `ocp_compat.py`):
  - `TopoDS.Edge_s(...)` is now `TopoDS.Edge(...)` (TopoDS became a namespace).
  - `Bnd_Box.Get()` returns an object Python cannot read, so use `CornerMin()`/`CornerMax()`.
  - `TopTools_ListOfShape` is now `OCP.collections.List_TopoDS_Shape`.
  - Not a break, but worth knowing: OCCT has no one-call closed hollow. `MakeThickSolid` with no faces removed returns only the inner skin, so Fusion's "Shell with no faces selected" must be offset, closed and cut.

## 2. NVIDIA's engine (USD BRep / SMLib), up close

| Question | Answer | Tag |
|---|---|---|
| What it is | SMLib, a NURBS B-rep kernel from Solid Modeling Solutions (built on the NLib NURBS library), bought by NVIDIA in May 2022, released 8–9 Oct 2026 as "USD BRep" under Apache-2.0 | [V] repo; DEVELOP3D |
| Track record | AWV Informatik's ClassCAD has run on SMLib for 20+ years | [V] DEVELOP3D |
| Layers | `SMLib` (C++ kernel), `SM_API` (C-style API), `SM_API_USD` (USD import/export), `SmPyLib` (pybind11 → `_omni_solid`, shipped as `usd_brep`) | [V] AGENTS.md |
| Python API (1.0.1) | primitives; booleans (incl. non-manifold, CSG trees, imprint); fillets (circular, ball-chord, **G2/G3 blends**, variable radius, per-edge radius, bevelled corners, fillet removal, preview); shell/offset; sweeps, skins, draft and taper extrude; intersections; healing, stitching; mass properties; tessellation; mesh booleans | [V] stubs |
| Files the wheel reads | SMLib `.smb`/`.smp` and USD `BrepArray` only: **no STEP, IGES or OCCT `.brep`**. The `occt_to_usd`/`usd_to_occt` converters are C++ tools built from source, not in the wheel. IGES code sits deep in NLib, not exposed | [V] stubs, tools READMEs |
| Validity checking in the wheel | `is_manifold_solid()` only. The full check (`AssertValid`) ships as a source-built tool | [V] stubs, README |
| Packaging | wheels for CPython 3.12 only: Linux x86_64/aarch64 (~91 MB) and Windows (17.6 MB). Bundles OpenUSD 25.11 and TBB. On Windows it cannot share a process with PyPI `usd-core` 26.8 | [V] PyPI; KNOWN_ISSUES |
| Governance | 4 commits, all release drops by a bot (8 Oct initial and 0.2.0, 9 Oct 1.0.0, 22 Oct 1.0.1). "Not accepting contributions"; issues welcome. 1.8k stars, 259 forks, 18 open issues, 2 open PRs, no Discussions | [V] git log, repo page |
| 1.0.1's fixes | 59 listed fixes in two weeks. Among them: memory written after it was freed in booleans; shell crashes and run-to-run differences (#10, #21); fillet radius minimum set at 8× tolerance; volume accuracy that missed its target (#19); USD export defects | [V] CHANGELOG |
| Still known broken | the healer reports success when it failed; shell can return a non-solid; `stitch_brep_with_face` crashes on every input; inside-out triangles next to fillets; sliver triangles at sphere poles for some chord heights; `usd_to_occt` output fails BRepCheck (spheres, cylinders, cones, tori "unorientable") | [V] KNOWN_ISSUES |
| What NVIDIA is after | B-rep in OpenUSD: the AOUSD "UsdSolid" proposal (OpenUSD-proposals #108/#109, May 2026, Draft); DEVELOP3D reads it as a pipeline and data-translation play, not a CAD product | [V] proposals/README; DEVELOP3D |
| Worth borrowing | `.agents/` holds operation guides, error-code meanings and debugging "skills" for each API area. They are a good reference when JJ CAD writes its own kernel-layer error messages | [V] repo |

**The ecosystem that grew in four weeks:**

| Project | What it is | Why it matters to us | Tag |
|---|---|---|---|
| **smlibpy** (awv-informatik/smlibpy) | build123d-style Python CAD on SMLib by AWV Informatik AG. MIT AND Apache-2.0 AND OFL-1.1. 0.6.2 released 28 Oct, 19 releases since 12 Oct. Windows wheels for Python 3.10–3.15, numpy its only dependency | Reads and writes **STEP** (exact) and OCCT `.brep`, reads IGES; `check()` runs the kernel's full validity check; **about 65 logged kernel fixes over roughly 30 replaced SMLib files**, most found with AddressSanitizer; time limits inside the kernel's loops; about 1,000 tests; G2/G3 fillets, mitred and set-back corners, draft analysis, sheet-metal unfold, drawings, an MCP server, a WebAssembly build. Built by agents (CLAUDE.md → AGENTS.md), like SolidCraft | [V] PyPI, repo |
| **solidcore** (tangency-labs) | Rust port of SMLib (pinned to usd-brep 1.0.0, c9c5979), 0.0.x, no Python | SolidCraft's kernel since 0.40.0-rc.1; rc.3 is on hold behind 111 regressions | [R] |
| **tangency-labs/smlib** | a C++ fork carrying fixes (smlib@9ddf4a8, smlib#86) | a second source of SMLib fixes to watch | [R] |

## 3. What this changes in decisions 232 and 233

**Decision 232** (the second-opinion kernel) has the oracle receive each part as STEP. The raw wheel cannot read STEP or OCCT's `.brep`, and cannot run the full validity check. As decided, the oracle would need our own STEP-to-SMLib bridge, which is weeks of work. It would still return broken bodies as success, as it did 3 times in 19 parts. Two better ways, both keeping "validation only, out of process":

- **A (recommended):** drive SMLib through **smlibpy**, pinned exactly, in the optional `oracle` group, as decision 232's worker. The worker does two jobs:
  1. It rebuilds every benchmark part **from its recipe** (an independent build, the real second opinion).
  2. It imports our exported STEP to measure and check it.
  smlibpy refuses rather than lies, and its kernel fixes and time limits suit an unattended CI job. Its licence (MIT AND Apache-2.0 AND OFL-1.1, all permissive) is recorded under decision 236. The risks are its age (four weeks, 0.x API changes) and a single company behind it. The pin, the adapter and "never authors" contain them.
- **B:** keep raw `usd-brep`, recipe rebuilds only (no STEP), with our own checks added (closed, mass properties succeed, volume sign). This is weaker checking and needs more adapter code.
- **C:** raw `usd-brep` plus our own STEP bridge. This is the most work and gives the least gain.

**Decision 233** (the promotion bar) has no accuracy criterion, and today's probe shows why it needs one. Add **(7)** exact parts within 1e-6 relative at full size and at 1:100 scale, and **(8)** no invalid body ever returned as success on the challenge ladder. On today's evidence SMLib passes the curved-face half of (4) (it built the seam blends OCCT refused) and fails (7) at watch scale. OCCT stays the author.

## 4. The challenge ladder: 21 parts and 2 procedures, in four tiers

Expected values are never taken from an engine. Exact ones come from `refs.py` (closed forms; Pappus by 30-digit integration). Where no closed form exists, the reference is two independent engines agreeing within 1e-6, plus a fine-mesh integration as the tie-breaker.

| Tier | Part | Tests | Reference | Probed today |
|---|---|---|---|---|
| 1 Baseline | G1, B1, T1, P0 | trims, three-round corners, tangent boolean, pocket | exact / exact / exact / two engines | yes |
| 2 One blend | G2, G3, G4, G8, B2 | concave and convex rolling ball, curved-face chamfer, sliver floor, hollow after fillet | exact (Pappus, closed form) | yes |
| 3 Mixed, turned, small | G5, G6, W2, P1, P5 | mixed chains, seam and pole moved, watch scale, pocket chains | exact for G/W; two engines for P | yes |
| 3 | V1 floor fillet r1→3 along a straight edge | variable radius | approximate formula + two engines | to add |
| 3 | H1 M1×0.25 thread, 5 turns | watch-scale helical sweep | Pappus for a helical sweep | to add |
| 3 | A1 pyramid apex, four equal rounds | four-round vertex (solidcore #2340) | two engines + mesh | to add |
| 4 Brutal | G7, P2, P3, P4 | consumed floor, chamfer with a varying angle, ball-end pocket, shell thicker than the rounds | exact (G7) / two engines | yes |
| Procedure | S1 STEP round trip of every part built | export, re-import, volume unchanged (decision 233 (5)) | the part's own reference | to add |
| Procedure | R1 three fresh processes per part per engine | repeatability | identical numbers | yes |

Each part's family maps onto the products in decision 107:
- the groove is a crown or bezel groove on a watch case;
- the pocket is a buckle slot or a clip pocket;
- B2 and P4 are the hollow shells of holster forms;
- W2 and H1 are watch-scale parts.

The ladder joins **decision 229's benchmark set** as its kernel tier, runs on OCCT 7.8 and 8.0.1 at Phase 4 item 1 (no part that passes on 7.8 may fail on 8.0.1), and is the set decision 233's bar is measured on.

## 5. The weekly lessons digest (Dwayne's choice)

This is the same `upstream-digest` workflow as decision 235 (built as M-I), with a **lessons** section added. No new workflow is needed.

- **Reads** (GitHub's API with the workflow's own token; public repos only):
  - SolidCraft issues labelled `area:kernel` or `kernel-perf`, plus titles starting FILLET, CHAMFER, SHELL, DRAFT, THREAD or STEP;
  - PRs whose titles mention solidcore (the pin moves, with their before-and-after tables);
  - commits touching `tests/KNOWN_FAILING*`, solidcore's `plan/upstream-issues/` and `known_failing.json`, usd-brep's `CHANGELOG.md` and `KNOWN_ISSUES.md`, and smlibpy's `third_party/patches/README.md`;
  - releases of all four [R][V].
- **Writes:** one row per matching item in `docs/kb/kernel-lessons.md`: the problem, the link, the ladder part that covers it (or "none"), and JJ CAD's status. A failure class with no ladder part becomes a proposed new part in the weekly issue. A proposal goes to the planner chat; nothing is added on its own.
- **Not read:** SolidCraft's Discord (it needs a login and a bot in their server).
- **Why weekly holds up:** SolidCraft merges about 850 PRs a week [R]. Filtering by label, title and file path keeps the digest to the kernel items.

## 6. Decisions for the planner chat to put to Dwayne (recommendation first)

| # | Question | Recommended | Alternatives |
|---|---|---|---|
| N1 | How the second-opinion kernel is driven (amends 232; a dependency, invariant 3) | **smlibpy, pinned exactly, in the `oracle` group: recipe rebuilds plus STEP import, out of process** (section 3, A) | B raw usd-brep, recipes only; C raw usd-brep with our own STEP bridge |
| N2 | Promotion bar (amends 233) | **Add (7) accuracy at full size and 1:100, and (8) never a bad body returned as success on the ladder** | Leave the six as they are |
| N3 | OCCT guards (Phase 4 kernel layer) | **Seam-aware retry as fallback step 1; volume and shell-count checks after every shell and offset, a failure stopping the feature; a Confirm row for Fusion's chamfer distance on curved faces, OCCT's straight-line setback until then** | Only the seam retry; or nothing until Phase 4 planning |
| N4 | The ladder | **The 21 parts and 2 procedures join decision 229's set as its kernel tier; the probe scripts go to `docs/research/kernel-probe-2026-11/` as the seed of `tests/corpus`, with expected values from `refs.py`** | Sphere parts only; or design only, scripts later |
| N5 | The lessons digest | **Inside M-I (decision 235): a lessons section and `docs/kb/kernel-lessons.md`; new failure classes proposed as ladder parts** | A separate workflow; or the monthly read only (decision 236) |

The OCP 8 API breaks in section 1.1 are facts for decision 190's item, not a decision.

## 7. Not verified and limits

- The usd-brep issue list was not read issue by issue: GitHub blocked this session's reads of issue pages and the API. The 18 open issues are counted from the repo page, and their content comes from the research report [R].
- What smlibpy's chamfer length measures on a curved face is unknown. Its docs say "the setback measured along both adjacent faces".
- The cause of OCCT's P4 variation was not traced. The probe made Fusion's "hollow" as offset, close, cut (section 1.1), so the fault is in OCCT's offset or its boolean.
- SMLib's 7.5e-8 on the plain groove, and 1.1e-6 on the rim fillets, look like its surfaces and intersection curves being approximated. Not traced.
- The probe ran on Linux. The Windows wheels were not run; usd-brep's Windows wheel is 17.6 MB against Linux's 91 MB, a gap not explained [U].
- smlibpy's P1 refusal (at the join between a straight rim and an arc rim) may depend on how the edges are chosen. Picking the whole tangent chain gave the same refusal.

## 8. Sources

- NVIDIA-Omniverse/usd-brep: README, CHANGELOG (1.0.1, 21 Oct 2026), KNOWN_ISSUES, AGENTS.md, `.agents/operations/fillets.md`, `tools/occt_to_usd/README.md`, `proposals/README.md`, git log (cloned 7 Nov 2026); PyPI `usd-brep` JSON; the repo page (stars, issues)
- awv-informatik/smlibpy: README, `third_party/patches/README.md`, tests (cloned 7 Nov 2026); PyPI `smlibpy` JSON; smlibpy.classcad.ch
- DEVELOP3D, "Nvidia launches USD BRep geometry kernel for solid modelling"; Fabbaloo, 19 Oct 2026
- The extended research report of 7 Nov 2026 (SolidCraft and solidcore access map, issue table, OCCT lessons and suite sources: FreeCAD #5665, build123d #1462/#1469, taucad #243, OCCT PRs #1624/#1625)
- This chat's probe: `docs/research/kernel-probe-2026-11/` (`refs.py`, `kernels.py`, `run.py`, `probe.py`, `analyze.py`, `summary.txt`)
