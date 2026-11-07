# Kernel upgrade path, upstream watch and the learn-by-play layer (7 Nov 2026)

Written by the JJ CAD research assistant (a chat in the CAD/CAM BUILD Project) at Dwayne's request of 7 Nov 2026: SolidCraft's kernel "built on top of Truck", a new open-source engine "comparable to Fusion 360's engine" coming "very soon if not already", "how we can upgrade our engine without compromising our build", staying current with software, engine and add-on upgrades across the whole build, and hover pop-ups that explain each menu and tool so a first-time CAD user "learns by play". Dwayne's stance, taken before the research ran (7 Nov, about 10:30 ET): OCCT stays primary and a second kernel is added only on measured wins; the full beginner-learning layer; the watch covers the whole stack plus open CAD references; report and decisions first, prompts after he decides.

Read: the jjcad repository at `main @ 38729a1` (4 Nov 2026): CLAUDE.md, ROADMAP.md, the charter, `pyproject.toml`, `jjcad/kernel/`, `jjcad/core/registry.py`, `jjcad/api/ui.py`, `jjcad/ui/command_search.py`, `tools/kb_gen.py`; the Project docs `solidcraft-analysis.md`, `native-code-architecture.md`, `build-optimization-review.md`, `cowork-research-brief.md`, `build-method-review-2026-11.md`; an extended web research pass (sources in section 9), whose load-bearing claims were then re-read on the primary pages and on PyPI directly. Research only: nothing here changes code or a rule by itself; the planner chat puts the decisions to Dwayne and turns his answers into prompts.

Tags: **[V]** verified by the research pass on the named primary source, 7 Nov 2026; **[V+]** re-checked by this chat directly the same day (PyPI's JSON, the repository clone, the page itself); **[U]** unverified, listed in section 8.

**Bottom line.** The premise needs one correction: SolidCraft's new kernel, solidcore, is not built on truck. It is a Rust port of NVIDIA's SMLib, the kernel NVIDIA open-sourced as USD BRep on 8 to 9 Oct 2026 under Apache-2.0. SolidCraft switched to it in 0.40.0-rc.1 and rc.2 on 3 Nov 2026 with "no setting to go back", 31 known-failing tests and no claim of speed or quality against the truck build [V+]. solidcore is "experimental (0.0.x)" and says Python bindings are out of scope [V+]. No open kernel has published evidence of parity with Fusion's ShapeManager; OCCT remains the broadest and most mature open kernel and the right primary. The one new fact that matters: NVIDIA's own C++ SMLib ships as `pip install usd-brep`, with a CPython 3.12 Windows wheel (1.0.1, 22 Oct 2026) [V+]. That, not solidcore, is the realistic second-opinion kernel, and it should only ever validate, never author, in a separate process, judged on our golden corpus. The repository is not kernel-independent today: 18 of the 25 files that import OCP sit outside `jjcad/kernel` [V+], so Phase 4's first item (the OCCT 8 move behind `ocp_compat.py`) is the moment to add an "OCP only inside jjcad/kernel" contract with a burn-down list. For upgrades, GitHub's own Dependabot reads this repository's PEP 621 `pyproject.toml` as it is [V+]; a weekly digest workflow covers what PyPI cannot (OCCT itself, SolidCraft, solidcore, usd-brep, FreeCAD; wheel presence; licence fields), and an eight-step adoption gate with a never-auto-merge list keeps every pin deliberate. For learning by play, the registry already holds a plain `tooltip` on every command and `kb_gen.py` already writes the command reference from the registry [V+]; the layer grows from that one record: two-stage Fusion-style tooltips (the one-liner, then "when to use it" with a picture or clip and a Learn-more link), a Show-tooltips preference (Fusion parity), then explain mode, synonyms in the S search, a beginner/expert switch and a guided card-holder lesson (labelled departures).

## 1. The corrected picture

| Thing | The premise | What it is on 7 Nov 2026 | Tag |
|---|---|---|---|
| truck | the base of SolidCraft's kernel | RICOS's Rust B-rep kernel, Apache-2.0; last crates.io releases Sept 2024 (truck-modeling 0.6.0); a boolean panic and a hang fixed only on master; its STEP reader drops Fusion-exported products; a JavaScript wrapper only, no Python | [V] ricosjp/truck issues #126, #135, #136; README |
| SolidCraft 0.30.1 | — | the stable release (2 Nov 2026), still on truck; MIT OR Apache-2.0 | [V] releases page; CONTRIBUTING.md |
| SolidCraft 0.40.0-rc.1 and rc.2 | "a new release ... very soon if not already" | both 3 Nov 2026; truck replaced by solidcore as the only kernel, "There's no setting to go back"; "We haven't measured speed or quality against 0.30.1 across designs"; 31 tests on a known-failing list (variable-radius fillets, a 2 mm shell of a box with r 1.5 rounds, a 40 mm hole touching a plate edge splitting the plate, a box STL of 124 triangles instead of 12, slower fillets); file format 49 then 50, which 0.30.1 refuses; PR #12413 moves to a newer solidcore for rc.3 | [V+] rc.1 release notes; [V] PR #12413 |
| solidcore | "built on top of Truck" | "a Rust port of NVIDIA's SMLib: a boundary-representation (B-rep) solid modeling kernel in safe Rust"; Apache-2.0 with NOTICE and ATTRIBUTION.md; in scope: NURBS maths, topology, booleans, fillets and chamfers, offset/shell, primitives, mass properties; out of scope: "upstream's OCCT translators, USD/Hydra integration and Python bindings"; "experimental (0.0.x)", "stays at 0.0.x until it is usable end to end"; STEP not mentioned; run by the tangency-labs organisation, releases to crates.io from CI on `solidcore-v<version>` tags; AI agents welcomed as contributors | [V+] README |
| USD BRep / SMLib | — | NVIDIA-Omniverse/usd-brep, Apache-2.0, v1.0.0 on 8 to 9 Oct 2026, v1.0.1 since; SMLib comes from Solid Modeling Solutions (1998), bought by NVIDIA in 2022; C++ and Python APIs; `occt_to_usd` and `usd_to_occt` converters; NVIDIA "does not currently accept external contributions" (3 commits, a code drop) | [V] repo README; DEVELOP3D; 3druck |
| `usd-brep` on PyPI | — | 1.0.1 uploaded 22 Oct 2026; `cp312 win_amd64` wheel, 17.6 MB; `requires-python >=3.12,<3.13` (exactly our Python); licence field `Apache-2.0 AND LicenseRef-TOST-1.0 AND BSD-2-Clause AND BSD-3-Clause AND MIT AND BSL-1.0` (the wheel bundles OpenUSD under Pixar's TOST licence and other permissive parts): all permissive, all allowed in-process by decision 196, but five licences to record, not one; on Windows its lib folders must be on PATH before Python starts | [V+] PyPI JSON; [V] Python API docs |
| usd-brep robustness | "comparable to Fusion 360's engine" | issue #10 (14 Oct 2026, open, no NVIDIA reply): shelling a filleted box "is not repeatable" across fresh processes: SM_ERR, a non-manifold body, or a manifold body whose volume changes between runs (16206 to 17056 mm³), most of it "reported as success"; the stable cases match OCCT to 0.01 mm³ | [V+] issue #10 |

**The lesson in SolidCraft's switch, for us.** Even with a documented kernel boundary (one crate allowed to touch the kernel, every call through a guard [V v0.14.0 README]), the swap changed face and edge counts, broke features and bumped the file format. Only the recipe (the feature history) survives a kernel change; the B-rep and its face names do not. JJ CAD already keeps the recipe as the truth (`.jjcad` = `history.json` plus a per-body BREP cache; architecture rule 3) [V+ charter]. That is the right design and must not drift.

## 2. "Comparable to Fusion's engine": where each kernel stands

Fusion runs on Autodesk ShapeManager, Autodesk's fork of ACIS 7.0 (2001) [V Wikipedia]. Comparable would mean booleans that survive messy real parts, fillets that handle curved-meets-curved and variable radius, exact threads, clean STEP both ways, year after year. No open kernel has published data showing it.

| | OCCT 8.0.1 (ours, from Phase 4) | SMLib / usd-brep | solidcore | ShapeManager (Fusion) |
|---|---|---|---|---|
| Booleans | mature; 8.0.1 fixes hangs on periodic B-splines [V OCCT notes] | commercial heritage [U]; one non-repeatable shell case [V+] | port in progress; rc.1 bugs [V+] | industrial [U] |
| Fillets | constant and variable; curved-curved weak spots [U] | constant, variable, chamfer in the Python API [V] | variable radius failing in rc.1; fix pending rc.3 [V] | full, including G2 [U] |
| Shell | yes; failures on complex parts [U] | yes; issue #10 [V+] | some shells on filleted parts fail [V+] | yes [U] |
| STEP | strong, long-used [V] | none native; through the OCCT converter [V] | not in scope [V+] | strong [U] |
| Python on Windows | `cadquery-ocp` 8.0.1.1.0 on PyPI, 5 Oct 2026, `cp312 win_amd64` wheel [V+] | `usd-brep` 1.0.1 `cp312 win_amd64` [V+] | none, "out of scope" [V+] | Fusion API only |
| Licence | LGPL-2.1 with the Open CASCADE exception [V] | Apache-2.0 plus the bundled parts above [V+] | Apache-2.0 [V+] | proprietary |
| Age | 1999 | 1998 | weeks | 2001 |

Verdict: OCCT stays primary (Dwayne's stance, confirmed by the evidence). SMLib is a credible second opinion with a real commercial past and one documented rough edge. solidcore is a promising port a few weeks old whose own release notes refuse to claim quality. The watch list keeps both. Nothing else open is close: Fornjot was archived in June 2026 ("the project is now over") [V]; Zoo's geometry engine is closed and streams from its cloud, against S3 [V]; truck is being left behind [V].

## 3. What the repository holds today (read at `main @ 38729a1`, all [V+])

| Fact | Where | Why it matters here |
|---|---|---|
| 25 `.py` files import OCP: 7 inside `jjcad/kernel`, 18 outside: `core/document.py`, `core/naming.py`, `core/fileformat.py`, `core/sketch/{regions,entity_types,splines,modify,profiles,geometry2d,offset,snaps,curve_types}.py`, `solver/planegcs_backend.py`, `ui/viewer/scene.py`, `ui/handson_probe.py`, `plugins/viewer/__init__.py`, `plugins/viewer/viewcube.py`, `plugins/sketch/controller.py` | `grep -rl "from OCP" jjcad` | the kernel is not behind a boundary yet; an OCCT major move or a second kernel touches 25 files, not one |
| One import-linter contract: the layers rule (core, kernel and solver never import ui) | `pyproject.toml`, `[tool.importlinter]` | no rule says "OCP only inside jjcad/kernel"; the `ocp_compat.py` contract decision 190 plans is the place to add it |
| The recipe is the truth: `.jjcad` = ZIP with `manifest.json`, `history.json`, a per-body BREP cache; features replay; element ids from OCCT history maps (rules 3 and 4) | charter section 4; CLAUDE.md | kernel-change-proof by design; rule 4's wording names OCCT |
| Phase 4 item 1: the OCCT 8.0.1 move behind `jjcad/kernel/ocp_compat.py` with an import-linter contract, the golden corpus run on 7.8 and 8.0.1 first (decision 190) | ROADMAP.md, Phase 4 | the natural moment for the boundary work; the wheel it needs is on PyPI today (above) |
| Phase 4 tests: `tests/corpus` with `recipe.json` and `expected.json` per part, the expected values never from the program's own output; the nightly action matrix (SolidCraft B6, B7) | ROADMAP.md, Phase 4 | the corpus is already the oracle; a second-opinion kernel reads the same files |
| CLAUDE.md rule 11: Python on OCCT; SolidCraft and solidcore design references, never dependencies; "revisited only if Phase 4's oracle tests show OCCT failing where SolidCraft passes" | CLAUDE.md | the comparator the rule names (SolidCraft) now sits on a 0.0.x kernel that changes daily; usd-brep is the steadier comparator (K1) |
| `CommandSpec` has `tooltip` and `shortcut`; `jjcad/api/ui.py` sets the Qt tooltip from `tooltip or label`; 91 `register_command` calls; 63 specs carry a `tooltip=` | `jjcad/core/registry.py`, `jjcad/api/ui.py` | the help record extends a field every command already has |
| The S-key search ranks by label, id and category; command-line aliases exist (API 1.9) | `jjcad/ui/command_search.py`, `jjcad/core/command_search.py` | Fusion's S search is parity already built; synonyms are the gap |
| `tools/kb_gen.py` rewrites the generated blocks of `docs/kb/03-command-reference-*.md` from the registry; the gate checks them | `tools/kb_gen.py` | the Learn-more pages can be generated, never hand-kept |
| Phase 2.5: E1 makes every command typed and versioned with a JSON export; E12 defines the add-on manifest (id, version, API version range, type, entry point, declared permissions, bundled wheels); E16 holds the licensing rule by a test | ROADMAP.md, Phase 2.5 | where the help record, the manifest additions and the licence record attach |
| Phase 4 carries the in-app assistant panel (decision 198); Phase 14 carries a welcome card, three guided lessons, the Preferences dialog and the S search over preferences and help topics | ROADMAP.md | the learning layer's later pieces already have homes; the question is what moves earlier |
| Every dependency pinned exactly in `pyproject.toml` (decision 124), installed with pip; no lock file | `pyproject.toml`, CLAUDE.md | Dependabot reads PEP 621 `pyproject.toml` including `optional-dependencies` natively [V+ GitHub changelog]; Renovate's lock-file strengths do not apply |

## 4. Part A: the kernel path

### 4.1 K1. A second-opinion kernel, validation only

Shape: a `kernel-oracle` worker process on rule 12's Job class (E11) that runs `usd-brep`, receives each corpus part as STEP (the recipe later), rebuilds it, and reports: built or not, valid or not, volume, area, centre of mass, bounding box, face and edge counts, time, and whether three fresh-process runs agree. It never writes a body into a document. It runs in CI on the corpus and behind a developer-only "Check with second kernel" command. Out of process because the wheel wants its lib folders on PATH before Python starts and bundles its own DLLs [V], and because issue #10 shows it can return a bad body as success [V+].

| Option | Reason | Alternative's cost |
|---|---|---|
| **A (recommended):** `usd-brep` (NVIDIA's C++ SMLib) as the validator, out of process, Phase 4 item 2, right after the OCCT 8.0.1 move is green; it never blocks item 1 | a cp312 Windows wheel exists today, a permissive licence, built-in OCCT converters; the measured path Dwayne asked for | a new dependency (invariant 3: his decision); about a week of work inside Phase 4 [U estimate] |
| B: solidcore through a PyO3 crate of our own | pure Rust, wasm, the kernel SolidCraft now uses | we would maintain a binding against a 0.0.x API whose upstream rules Python out; a Rust toolchain the stack does not yet have |
| C: no second kernel; watch only, re-checked at each phase's planning | nothing new | OCCT's failures on our parts stay unmeasured against anything |

Rule 11: option A changes the comparator from "SolidCraft" to "usd-brep, and solidcore once it has a binding". The rule's intent (revisit only on oracle evidence) stands.

### 4.2 K2. The bar for promoting any kernel from validator to author (all six, measured on the corpus)

1. Licence confirmed permissive at the exact version, every bundled part recorded.
2. A CPython 3.12 Windows x64 wheel on PyPI, or our own build green on the Windows runners.
3. Build success on the corpus at or above OCCT's, and repeatability 100 percent (three fresh processes agree).
4. Fillet coverage at or above OCCT's, including at least one curved-curved case OCCT fails.
5. STEP round trip (export, re-import, volume unchanged) on every part it builds.
6. Two active maintainers, or twelve months of regular releases.

Today: usd-brep meets 1 and 2; solidcore meets 1 only. A kernel that passes all six is added as a per-document choice at file creation, never per feature:

| A second kernel used as | Risk | Verdict |
|---|---|---|
| (a) the kernel chosen per document at creation | two full adapters; every feature built twice | later, only after K2 passes |
| (b) per-feature routing with B-rep translation | translation loses names and tolerances; errors compound down the timeline | avoid |
| (c) validation only (K1) | low; never authors geometry | now |
| (d) an out-of-process service over STEP | low; isolates DLLs and crashes | the transport for (c) |

### 4.3 K3. The kernel boundary, hardened at Phase 4 item 1

The `Kernel` interface (a sketch, not code) covers: faces from sketch profiles (wires to planar faces with holes); extrude, revolve, sweep, loft; booleans join, cut, intersect, each returning a status object, never a silent success; fillet and chamfer (constant now, variable later); shell, offset, thicken; patterns and mirror; tessellation to a neutral mesh (vertices, triangles, per-face ids, edge polylines) for the viewer; mass properties, measure, bounding box, distance; STEP and IGES in and out (STL and 3MF stay with Manifold and lib3mf outside the kernel); a validity report (valid, closed, manifold, self-intersecting); history maps ("this face came from that face") that the app, not the kernel, turns into stable names.

Across the boundary: opaque body handles; the neutral mesh; a neutral B-rep export (STEP, plus `.brep` as an OCCT-to-OCCT cache); plain millimetres; tolerances as app settings, never saved as kernel values.

Forbidden from now on, each one enough to make a second kernel impossible later: OCP `TopoDS_*` or `gp_*` types in the document model, the timeline, the file format or the command layer; kernel face indices or hash codes saved in history; `.brep` blobs as the only truth; a command calling OCP directly "just this once"; viewer selection keyed on OCCT sub-shape identity instead of neutral per-face ids.

| Option | Reason | Alternative's cost |
|---|---|---|
| **A (recommended):** Phase 4 item 1 (the OCCT 8 move) also adds an import-linter contract "OCP imports only under `jjcad/kernel`", with today's 18 outside files as a measured exception list that Phase 4's chunks burn down as each area is rebuilt (the 2D sketch files through a `kernel/geom2d` wrapper); the viewer's AIS use stays on the OCCT side of the boundary | the move already touches every OCP import; the contract then holds the gain; no second kernel can be tried without it | a longer item 1 [U estimate: two or three days more] |
| B: a Phase 2.5 item now | earlier | chunk 6b still edits the sketch files: two streams in the same files |
| C: the compat module only, as decision 190 reads | nothing new | the leak grows through Phase 3 and Phase 4; K1 then lands on 18 more files |

### 4.4 The corpus as the kernel oracle (fits ROADMAP Phase 4's tests as written)

Per part: `recipe.json`, reference values in `expected.json` from Fusion exports or analytic formulas, a reference STEP. Families: buckles and hardware, holster forms, watch parts, leather in 3D (decision 107), plus ten torture cases borrowed from the published failures above: curved-curved fillets, variable fillets, a shell on a filleted box, a hole tangent to an edge, modelled threads. Measured per kernel and per part: success; validity (own check plus an independent OCCT check of the exported STEP); accuracy (volume, area and centre within 0.01 percent, bounding box within 0.001 mm); topology counts (reported, not failed); fillet pass rate split constant, variable, curved-curved; repeatability over three fresh processes; median and 95th-percentile time; STEP round trip. Pass bar for 8.0.1 over 7.8: no part that passes on 7.8 fails on 8.0.1; accuracy and validity equal or better.

## 5. Part B: staying current across the whole stack

### 5.1 U1. Watch tooling

| Option | Reason | Alternative's cost |
|---|---|---|
| **A (recommended):** GitHub's Dependabot on `pyproject.toml` (PEP 621 and `optional-dependencies` supported [V+]), weekly, grouped, nothing auto-merged; plus one scheduled workflow `upstream-digest` (weekly, `ubuntu-latest`, about a minute) that reads GitHub releases and PyPI's JSON for a `tools/upstream_watch.toml` list of about 30 projects and keeps one issue current: new versions, "cp312 win_amd64 wheel: yes or no", a changed licence field, a changed `requires-python` | native to GitHub, no third-party app on a private repository, no lock file needed; the digest covers what PyPI cannot (OCCT itself, SolidCraft, solidcore, usd-brep, truck, FreeCAD, build123d, KiCad, Blender, the slicers) | a Linux runner for the digest (the 2026-10-31 decision kept the two test jobs on Windows; this job is not a test, so it is a question for Dwayne) |
| B: Renovate (Mend's GitHub app, or its self-hosted action) | richer grouping; a `pep621` manager | a third-party app or token on the repository; its lock-file strengths do not apply here |
| C: by hand at each phase's planning | nothing new | the planner re-reads release pages; misses between phases |

The watch list, by group: kernel (OCCT, CadQuery/OCP, usd-brep, solidcore, truck); UI (PySide6); sketch and 2D (planegcs, pyclipr/Clipper2, ezdxf); nesting (jagua-rs, sparrow, spyrrow); CAM and mesh (OpenCAMLib, manifold3d, lib3mf); AI and install (mcp, velopack); base (numpy, Pillow, pyautogui, the dev tools); references (SolidCraft, FreeCAD, build123d/CadQuery, KiCad, PrusaSlicer/OrcaSlicer, Blender).

### 5.2 U2. The adoption gate and cadence (a standing method rule)

Every upgrade, in this order: (1) a Dependabot line or the digest names it; (2) the licence re-checked against the project's LICENSE file and PyPI's field at the exact version, recorded in `docs/kb/licences.md` (aggregator labels are alerts only: planegcs reads SSPL-1.0 on libraries.io against LGPL-2.1-or-later on PyPI and in its README [V+]); (3) the wheel audit: a `cp312 win_amd64` wheel installs clean in a fresh venv on the Windows runner; (4) a canary branch `upgrade/<lib>-<ver>`; (5) a compat module for a risky library (`ocp_compat` is planned; `qt_compat`, `gcs_compat`, `clip_compat` only when a move needs one); (6) tests in tiers: unit, pytest-qt, the golden corpus for kernel libraries, the hands-on smoke run; (7) rollback: the previous pin tagged, Velopack keeping the previous release installable (Phase 14); (8) a changelog line and a KB note.

| Cadence | What |
|---|---|
| Weekly | read the digest; patch updates of low-risk libraries (ezdxf, numpy patch, mcp patch) merge after a green run |
| Monthly | minor updates of UI and 2D libraries through the full gate; a reference-project read (SolidCraft, solidcore, usd-brep, FreeCAD) noted in the KB |
| Per phase | kernel and Qt majors; K2's six criteria re-run; the charter's re-survey of SolidCraft at a named commit (section 2) |
| Never auto-merged | cadquery-ocp/OCCT, PySide6, planegcs, pyclipr/Clipper2, spyrrow, manifold3d, lib3mf, velopack, the mcp SDK's majors, any licence change |

| Option | Reason | Alternative's cost |
|---|---|---|
| **A (recommended):** the eight steps and the cadence table as a method rule (CLAUDE.md's working rules; the compat-module step only where a move needs it) | one procedure for every upgrade; the never-auto-merge list keeps invariant 3 | a method item [U estimate: two or three days with the digest workflow] |
| B: steps 2, 3, 6 and 7 only | lighter | no record of why a pin moved |
| C: as today (pins change at a phase's planning) | nothing new | upgrades arrive in bulk at phase starts |

### 5.3 U3. Harvesting from open source, and the add-on manifest

Already covered by the charter and decision 196: permissive code copied with its header and NOTICE; LGPL dynamically linked; GPL and AGPL as separate processes; SolidCraft's ideas re-implemented, with NOTICE beside any borrowed snippet; "Fusion" and "Autodesk" as plain-text references only, never their icons or logos [U trademark specifics]. Two additions worth recording: `docs/kb/licences.md` as the per-library record (U2 step 2), and usd-brep's five-part licence field if K1 lands.

E12's manifest today: id, version, API version range, type, entry point, declared permissions, bundled wheels. Blender's `blender_manifest.toml` adds an SPDX licence, platforms and a reason beside each permission [V Blender 4.2 manual].

| Option | Reason | Alternative's cost |
|---|---|---|
| **A (recommended):** E12's manifest gains four fields: `license` (SPDX), `run_mode` (`in_process` only for permissive or LGPL code, `external` for GPL tools, tied to E16's test), a reason beside each permission, and `commands` (the command ids the add-on adds, so each gets a help record) | the licensing firewall becomes checkable at load; add-ons from others declare what they bring | E12's SPEC grows by four fields |
| B: as E12 reads | nothing new | the firewall is checked by a test only, not at load |

Realistic early wraps (each licence checked at adoption [U]): spyrrow nesting (Phase 3), PrusaSlicer or OrcaSlicer command lines (Phase 5, external), KiCad's CLI (Phase 12, external), the Blender bridge (Phase 12, external).

## 6. Part C: the learn-by-play layer

### 6.1 What the leaders do

| Product | Hover help | Other aids | Tag |
|---|---|---|---|
| Fusion | a short tooltip, then an extended one with a picture or video after a pause (users report two to three seconds); Preferences has a "Show tooltips" switch | Autodesk Assistant (tech preview since 17 Mar 2026): a panel that answers questions and runs commands into the timeline; the S command search | [V Autodesk forum threads, the Fusion blog]; the stages, the delay and the preference's exact words not yet quoted from Autodesk's help (UNCONFIRMED 1) |
| AutoCAD, PowerMill | the user sets the delay between the basic and the extended tooltip | — | [V Autodesk help] |
| Blender | tooltips with the function and hotkey; "Python Tooltips" show the command; hold Alt while hovering to force a tooltip when they are off | Copy Python Command | [V Blender manual] |
| FreeCAD | Qt's What's This mode | — | [U] |
| Nielsen Norman Group | a tooltip holds nothing vital to the task; brief; reachable by keyboard as well as mouse | — | [V through summaries; the article not re-read] |

### 6.2 The JJ CAD layer, Fusion-first, labelled

| # | Piece | Fusion | Lands in (recommendation) |
|---|---|---|---|
| 1 | A help record on every command: `one_liner`, `when_to_use` (two or three sentences), `shortcut` (exists), `media` (a picture now, a clip later), `kb_link`, `fusion_equivalent`, `synonyms`; the two-stage tooltip card: stage one the one-liner and shortcut, stage two after a pause the when-to-use with the picture and a Learn-more link; a Show-tooltips preference | parity | Phase 2.5, a new item after E1 (the registry export carries the records; `kb_gen.py` writes the Learn-more pages) |
| 2 | Clips captured by the hands-on harness (a scripted use of each command, frames to a short looping WebP), with a gate check that no command lacks a record and no clip is older than its command's last UI change | departure (Fusion's media is hand-made) | Phase 3 chunk 1 |
| 3 | Synonyms in the S search ("round the corner" finds Fillet, "hollow" finds Shell), seeded from the command-line aliases | departure unless Autodesk documents synonym matching (UNCONFIRMED 2) | Phase 3 chunk 1 |
| 4 | Explain mode (Shift+F1 or a ? button): click anything for its card; Qt's `QWhatsThis` with rich text and `QWhatsThisClickedEvent` for Learn-more [V Qt docs] | departure | Phase 3 chunk 1 |
| 5 | A beginner/expert switch: beginner shows stage two sooner and step hints in the status bar; expert shows the name and shortcut only | departure (Fusion has on and off only) | Phase 3 chunk 1 |
| 6 | A guided first lesson that drives the real UI: the card holder (Phase 3's own test part); the buckle lesson in Phase 4 | Phase 14 already carries "three guided lessons"; Fusion's in-app Learning Panel not checked (UNCONFIRMED 3) | the first lesson pulled forward to Phase 3's last chunk; the other two stay in Phase 14 |
| 7 | The assistant answers "what does this do" and "how do I" from the same records, on the shared command layer | parity (Autodesk Assistant); already Phase 4 (decision 198) | no change; the records are its input |

The one rule to keep from NN/g: the tooltip teaches, but every command stays usable without it; nothing essential lives only in a tooltip.

### 6.3 Qt facts for the SPEC

`QToolTip` takes rich text (HTML, so a picture works) and word-wraps, with `showText(pos, text, widget, rect, msecDisplayTime)` [V Qt 6 docs]; it has one stage and no animation, so the two-stage card is a frameless `QFrame` of `QLabel`s with a `QMovie` for a clip, its own two timers (about 500 ms and 1.5 s until Fusion's figures are quoted), hidden on leave, click, key or focus change, kept on screen and away from the field being edited (Fusion users complain of tooltips covering inputs [V forum]). Menu items drive the same card from `QAction.hovered` [U standard Qt, held by the item's test]; `setStatusTip` puts the one-liner in the status bar. Keyboard focus shows the same card after a delay and `accessibleDescription` carries the one-liner. Clips load only when a card opens, three seconds and 300 KB or less. Styled by the dark theme's QSS; no Autodesk icons.

### 6.4 Decisions L1 to L3

| Decision | A (recommended) | B | C | Why A |
|---|---|---|---|---|
| L1 placement | piece 1 in Phase 2.5 (a new item after E1); 2 to 5 in Phase 3 chunk 1; 6 at Phase 3's end; 7 unchanged | piece 1 only now; the rest stay in Phase 14 as the roadmap has them | all of 1 to 6 in Phase 3 chunk 1 | the record rides E1's registry work once; the tools Dwayne learns first (sketch, leather) get their help as they are built |
| L2 technology | the two-stage card widget from the start, pictures first, clips in Phase 3 | plain `QToolTip` rich text now, the card later | — | Fusion's two stages cannot be matched by `QToolTip`; building it twice costs more |
| L3 first-launch mode | beginner on first launch, one click to expert, the choice remembered | expert by default | — | the stated goal is learning by play; the switch costs a click |

Effort, all [U estimates]: piece 1 two or three days; piece 2 three to five days; pieces 3 to 5 together about a week; piece 6 about a week.

## 7. Decisions for Dwayne, in the order the planner chat should put them

| # | Decision | Recommended | Alternatives |
|---|---|---|---|
| K1 | the second-opinion kernel | A: `usd-brep`, validation only, out of process, Phase 4 item 2 | B solidcore through our own PyO3 crate; C none |
| K2 | the promotion bar | A: the six criteria as written; a passing kernel becomes a per-document choice, never per feature | B without the maintainer rule; C decide later |
| K3 | the kernel boundary | A: Phase 4 item 1 adds the "OCP only under jjcad/kernel" contract with the 18-file burn-down list | B a Phase 2.5 item; C the compat module only |
| U1 | watch tooling | A: Dependabot weekly and grouped, nothing auto-merged, plus the weekly digest workflow on a Linux runner | B Renovate; C by hand |
| U2 | the adoption gate and cadence | A: the eight steps and the cadence table as a method rule | B four steps; C as today |
| U3 | the manifest | A: E12 gains `license`, `run_mode`, permission reasons, `commands` | B as E12 reads |
| L1 | learning-layer placement | A: as section 6.4 | B tooltips only now; C all in Phase 3 chunk 1 |
| L2 | tooltip technology | A: the two-stage card from the start | B `QToolTip` first |
| L3 | first-launch mode | A: beginner | B expert |

Records for the planner chat (not decisions): (1) `solidcraft-analysis.md`'s kernel section (truck-era figures: the 53.8 percent boolean fuzz, the fillet limits, faceted threads) is superseded by section 1 here: mark it "Superseded 2026-11-07", keep the text. (2) The research pass's line "PyPI's latest cadquery-ocp is 7.9.3.1.1" was stale: PyPI holds 8.0.1.1.0 (5 Oct 2026) with the cp312 Windows wheel, as decision 190 assumed. (3) usd-brep's five-part licence field (section 1) goes into the licence record if K1 lands. (4) planegcs's libraries.io label is a known metadata error, not a licence change. (5) Architecture rule 4 reads "persistent IDs from OCCT history maps": when K3 lands, "from the kernel's history maps" says the same without naming the kernel (a rule's wording: Dwayne's, through the planner chat). (6) CLAUDE.md rule 11's comparator, if K1 is taken (section 4.1).

## 8. UNCONFIRMED (the least-mechanism expectation, and how it is settled)

| # | Point | Expectation | Settled by |
|---|---|---|---|
| 1 | Fusion's tooltip stages, the delay and the preference's exact name | two stages, the second with a picture after about two seconds; Preferences > General, "Show tooltips" | the planner chat or the item's session quotes Autodesk's help before the SPEC |
| 2 | Whether Fusion's S search matches synonyms or only command names | names only; synonyms labelled a departure | Autodesk's page on the command search |
| 3 | Fusion's in-app guided tutorials (the Learning Panel) and what they drive | guided lessons exist in Fusion; ours a parity item, labelled where it differs | Autodesk's help |
| 4 | Whether usd-brep is the whole commercial SMLib or a subset (solidcore calls its port a "CAD subset") | enough of it for the validator's operations (the Python API lists them) | the validator's own corpus run |
| 5 | solidcore's STEP support, release dates and maintainer count | none; 0.0.x; about two | re-read at each phase's planning (the charter's re-survey rule) |
| 6 | Community truck-versus-solidcore timings and the 23 Oct fuzz figures on solidcore | not re-measured | ignored until measured on our corpus |
| 7 | The ShapeManager and Parasolid cells in section 2 | general knowledge | not needed for any decision |
| 8 | `QAction.hovered` and `QMovie` WebP playback on PySide6 6.12 | standard Qt behaviour | the item's own test |
| 9 | Trademark specifics for "Fusion 360" and "Autodesk" | plain-text references only; no icons or logos | not needed while the app is private |
| 10 | Every effort estimate | as given | the items' own sessions |

## 9. Sources (read 7 Nov 2026)

1. SolidCraft: releases (https://github.com/tangency-labs/solidcraft/releases), v0.40.0-rc.1 notes (https://github.com/tangency-labs/solidcraft/releases/tag/v0.40.0-rc.1, re-read), CONTRIBUTING.md, ROADMAP.md, issue #3992, PRs #12122 and #12413, the v0.14.0 README.
2. solidcore: https://github.com/tangency-labs/solidcore (README, re-read); the progress site https://tangency-labs.github.io/solidcore/.
3. NVIDIA USD BRep: https://github.com/NVIDIA-Omniverse/usd-brep; the Python API page https://nvidia-omniverse.github.io/usd-brep/latest/docs/python.html; release v1.0.1; issue #10 (re-read); PyPI's JSON for `usd-brep` (versions, wheels, licence field, re-read).
4. truck: https://github.com/ricosjp/truck, issues #126, #135, #136; crates.io `monstertruck`.
5. OCP: https://github.com/CadQuery/OCP/releases; PyPI's JSON for `cadquery-ocp` (8.0.1.1.0 uploaded 5 Oct 2026 with `cp312 win_amd64`, re-read).
6. planegcs: PyPI's JSON (0.9.6, LGPL-2.1-or-later, re-read) and https://libraries.io/pypi/planegcs.
7. Dependabot and PEP 621: https://github.blog/changelog/2022-10-24-dependabot-updates-support-for-the-python-pep-621-standard; dependabot-core PR #5661 (`optional-dependencies`), re-read.
8. Qt 6: QToolTip (https://doc.qt.io/qt-6/qtooltip.html), QWhatsThis (https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QWhatsThis.html).
9. Blender: the 4.2 manual's extensions manifest (https://docs.blender.org/manual/en/4.2/advanced/extensions/getting_started.html); the manual's Interface preferences (tooltips).
10. Autodesk: the Fusion blog, "A guide to Autodesk Assistant in Fusion" and its step-by-step guide; forum threads on the tooltip delay and the "Show tooltips" preference; the AutoCAD and PowerMill help pages on tooltip delays. Fusion's help pages on tooltips and the command search still to be quoted (section 8).
11. Background: DEVELOP3D and 3druck on SMLib's history and release; the Quaoar blog "SMLib is open-sourced: why would one care"; Wikipedia "ShapeManager" and "Solid Modeling Solutions"; fornjot.app; zoo.dev's FAQ; the OCCT V8.0.1 release notes.
12. This repository at `main @ 38729a1`: CLAUDE.md, ROADMAP.md, `docs/research/jjcad-charter.md`, `pyproject.toml`, `jjcad/kernel/`, `jjcad/core/registry.py`, `jjcad/api/ui.py`, `jjcad/ui/command_search.py`, `tools/kb_gen.py`; Project docs `solidcraft-analysis.md`, `native-code-architecture.md`, `build-optimization-review.md`, `cowork-research-brief.md`, `build-method-review-2026-11.md`.
