# Apply session AP1: its inputs (the planner chat, 2026-11-04)

What this is: the inputs of close-out session AP1, which applies the Phase 2 close-out plan (`ARCHITECTURE-UPDATE-PLAN.md`, item C1) as Dwayne approved it. The planner chat placed this file untracked in the main checkout on 2026-11-04; AP1's step 0 commits it. Section 1 holds Dwayne's decisions 187 to 198 verbatim; section 2 says which of the plan's 33 changes (its section 6) apply as written and which apply with a decision or a correction; section 3 adds one correction the plan does not make; section 4 is the check run on the final tree.

## 1. Decisions 187 to 198 (Dwayne, 2026-11-04, about 03:15 to 03:30 ET, all as recommended)

Recorded verbatim in `docs/status/phase-2-closeout-decisions.md`, under a heading `#### Decisions 187 to 198 (Dwayne, 2026-11-04): the close-out plan's questions and changes`, after BC1's S-entries (after S11), each line beginning with its number, a full stop and a space, as below (the invariants guard of `tools/verify_report.py` and `tools/make_prompt.py` read that form).

187. (Plan Q1, the laser and knife lane, decision 106) Decision 106's order kept; a thin lane in Phase 3's last chunk (layered DXF and SVG with the line roles as named layers and a one-click Send to LightBurn companion link; HPGL and DMPL for the knife cutter and plotter, a direct send where the vendor's documentation allows, else a file; registration marks; the hands-on step that cuts a card holder's outline on each machine, marked "machine not here" until it arrives); the full lane as Phase 5.5 after 3D printing.
188. (Plan Q3, Phase 2.5's dependencies, invariant 3) Add the official MCP Python SDK `mcp` (MIT) for E8, pinned exactly; no `jsonschema` (the registry's schemas use the subset a small own validator checks); no `defusedxml` (own guards in E15); the native toolchain (MSVC Build Tools, scikit-build-core, CMake, nanobind) deferred to the first native need; a Rust toolchain only if Phase 3's nesting test picks jagua-rs; PySide6 pinned exactly at the installed version.
189. (Plan Q4, S115, E14) planegcs 0.9.6 kept; above an equation count measured by E14's spike the per-piece diagnosis is deferred with a plain message and run on demand; no private planegcs wheel.
190. (Plan Q6, the OCCT 8 move) At Phase 4's start, as its first item, behind `jjcad/kernel/ocp_compat.py` with an import-linter contract, the golden geometry corpus (decision 107's four families) run on 7.8 and 8.0.1 first; 7.9 skipped.
191. (Plan Q5, P37 and P38) The research assistant looks for Autodesk's words first; if none, each becomes a Confirm row built to the least mechanism (the preview returns to the held place; the status bar clears when the command ends), built in chunk 6b-1 (N4, N5) either way.
192. (Plan Q7) P6, P15 and P21 stay open (the plan's recommendation to close them not taken: our own reference and a missing page are not Autodesk saying no); the research assistant settles each; K2's status cells say so.
193. (Plan Q8) P2, P7, P8, P13 (with P31, P32) in Phase 3 chunk 1; P9, P10, P11, P12, P16 in Phase 4's sketch chunk; no chunk 6c.
194. (Plan R2) After 3D printing: the full output lane (Phase 5.5), then CAM part 1 (2.5D: face, contour, pocket, drill, adaptive), then Assemblies, Sheet Metal and Drawings (charter section 3 item 4); the ROADMAP's phase order changed so, its naming one scheme (R2's and R12's "part 1/part 2" against "9b" made one).
195. (Plan R1) Physical shop checks (a printed test cube, a cut square and the like) become shop steps: logged when Dwayne does them, never gating a phase's close (decision 181's consequence); R5's Phase 3 shop criterion and ROADMAP line 106 made consistent with it.
196. (Plan C2, H2, H3a) The licensing firewall: GPL and AGPL tools (slicers, libslvs, FEA solvers, OpenMVS, CAMotics, deepnest-next) only as separate processes, never in-process; MPL-2.0 libraries allowed in-process as is (jagua-rs); CLAUDE.md's licensing notes and the charter's licensing paragraph amended to say so (the old "nesting only MIT" and "GPL acceptable" lines marked superseded, not left contradicting). A stack-policy change by Dwayne.
197. (Plan R3, E13, auto-save) Recovery copies kept in JJ CAD's own folder (the user profile), nothing written beside Dwayne's design files; Fusion's auto-save and recovery behaviour checked against Autodesk's words first (this chat found no Autodesk page on 2026-11-04: the help search gave only forum threads), else a Confirm row.
198. (Plan R5, blueprint 4.6) The MCP server as a bundled add-on in Phase 3 (over Phase 2.5's registry; `machine.*` never exposed); the in-app assistant panel in Phase 4.

## 2. The plan's 33 changes (its section 6): how each applies

Every change is additive, as the plan's section 6 says: new sections and rows; a line or cell that no longer applies is kept and marked "Superseded 2026-11-04: see <section or decision>"; nothing is deleted. Where a change's "after" text disagrees with a decision above or a correction below, the decision or correction wins and an S-entry names the difference. A read-only subagent checked all 33 on 2026-11-04 against the files at `6399281`: 29 "before" texts match the files exactly, and no change touches CLAUDE.md's Invariants block or the charter's section 8.

**As written (16):** R1, R4, R6, R7, R8, R10, R11, R14, R15, R16, C1, C4, C5, C6, H1, K4.

**With the decision or correction named (17):**

| Change | Applies with |
|---|---|
| R2 | Decision 194: the phase order after 3D printing is Phase 5.5 (the full output lane), then CAM part 1 (2.5D), then Assemblies, Sheet Metal and Drawings; ROADMAP's naming made one scheme (R2's and R12's "part 1/part 2" against "9b"). |
| R3 | Decision 197: recovery copies in JJ CAD's own folder in the user profile, nothing written beside Dwayne's design files; Fusion's auto-save and recovery from Autodesk's words, else a Confirm row. The Phase 2.5 text agrees with decisions 188 and 189. |
| R5 | Decisions 195 (the Phase 3 shop criterion is a shop step, logged when Dwayne does it, never gating the phase's close; ROADMAP line 106 made consistent), 198 (the MCP server as a bundled add-on in Phase 3, over Phase 2.5's registry, `machine.*` never exposed; the in-app assistant panel in Phase 4), 187 (the thin lane in Phase 3's last chunk) and 193 (P2, P7, P8, P13, with P31 and P32, in Phase 3 chunk 1). |
| R9 | The joints solver is not reopened now: the change becomes a note for Phase 6's planning (a stack decision then). |
| R12 | Phase 9's laser and knife lines kept and marked superseded by Phase 5.5; the naming as decision 194 makes it. |
| R13 | No native SubD: ROADMAP's out-of-scope line on Fusion's Form workspace stands (a change there is Dwayne's). |
| R17 | The update policy and the raw-scripting defaults are left to Phase 14's planning, not written now. |
| R18 | No pack placed ahead of Phase 5.5 and CAM unless Dwayne asks. |
| R19 | The sketch chamfer is removed from the "Not Fusion" list: Fusion has it (help.autodesk.com, `SKT-ADD-CHAMFERS`). Every other row of the list is checked against Autodesk's help for its workspace before it lands; a row whose tool Autodesk documents moves out as the chamfer does; each check named in the S-entry with its page. |
| C2 | Decision 196: the licensing firewall; the old "GPL acceptable" and "nesting only MIT" lines kept and marked superseded. |
| C3 | The source ranking reads that SolidCraft can shape a Confirm row's expectation but never settles Fusion behaviour (charter section 2's Confirm-row rule and invariant 8 stand; invariant 2's text unchanged). |
| H2 | Decision 196. Its claim that the charter's licensing paragraph (line 45) is guarded text is corrected: `tools/verify_report.py` guards section 8 and section 4's `- **Stack` bullet and table rows, not that paragraph. |
| H3 | H3a by decision 196 (the stack table's rows for GPL and AGPL tools as separate processes, MPL-2.0 in-process, jagua-rs); H3b (OndselSolver) is not applied, left to Phase 6. The rows are invariant 3's guarded text: the commit's message carries the line `Invariants: decision 196`. |
| H4 | As C3. |
| K1 | P39 names E1's AutoConstrain seam (the Phase 2.5 item and where in the code it lands), or the claim is dropped. |
| K2 | Statuses in the backlog's own words; "dropped (Dwayne's decision)" nowhere (he dropped none); P6, P15 and P21 stay open, their cells saying the research assistant settles each (decision 192); placements as decision 193. |
| K3 | P42 and P43 in the right tables; P43's phase matching R18 as applied. |

## 3. One correction the plan does not make (the planner chat, 2026-11-04)

`docs/research/build-method.md` still gives Dwayne the hands-on checks: section 3's Dwayne row ("hands-on checks, approvals") and section 4's "Per chunk" row ("Dwayne's hands-on"), against decisions 181, 183 and 186. Each cell keeps its words, with "Superseded 2026-11-04: Dwayne does no hand check and approves no golden batch; the chunk's close-out session runs and reads its scripted checklist and merges (decisions 181 to 183, 186)" appended. One commit of its own, an S-entry.

## 4. The check on the final tree

A short Python script kept under `.gate\` (not committed), run on the final tree, its output whole in the report:
- for each of the five files (ROADMAP.md, CLAUDE.md, the charter, the backlog, build-method.md): the headings at `6399281` and at HEAD, their counts, and any heading gone (none may be);
- ROADMAP.md's phases in order, at `6399281` and at HEAD;
- the backlog's P rows at `6399281` and at HEAD: none gone, P39 to P43 new;
- for each of the 33 changes: its "after" text found at HEAD (or the corrected text section 2 names), and its "before" text still present or marked "Superseded 2026-11-04";
- CLAUDE.md's Invariants block and the charter's section 8 byte-identical to `6399281`'s.

## 5. Left for later (not this session)

- PySide6 is still `>=6.7` in `pyproject.toml`, the one unpinned runtime dependency; decision 188 pins it exactly at the installed version (6.12.0 by the plan's Q3), but no item of the plan does it. The planner chat puts it in chunk 6b-1's method items. No `pyproject.toml` change in AP1.
- Chunk 6b's build order (the plan's section 4) goes to Dwayne from the planner chat after the merge; its SPEC and items are written then.
