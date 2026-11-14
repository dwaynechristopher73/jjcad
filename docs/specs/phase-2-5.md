# Phase 2.5, Engine foundations: the SPEC

What this is: the SPEC of Phase 2.5 (ROADMAP.md, "Phase 2.5: Engine foundations"; one chunk, branch `phase-2-5`), the item file `docs/progress/items.json` and `tools/make_prompt.py` point to. Its decisions file is `docs/status/phase-2-5-decisions.md`. Planning session PP1 (2026-11-14) writes it: item PLAN below is that session's own item; the build items' sections follow once PLAN's audit and world-class check are done.

### PLAN. Phase 2.5's plan

**ITEM PLAN:** Phase 2.5's plan, docs only: the audit of what the code holds today, the world-class check against Fusion's command model and SolidCraft, this SPEC's build items in order, the sessions, `p25c1.py`'s step list and Dwayne's two-page plan.

The planner chat's prompt for session PP1 (2026-11-14) sets it out in six parts.

- (a) The audit, first: for every Phase 2.5 feature in ROADMAP.md (E1 to E16, the help records, the kernel boundary, the STEP model saved as a design, the hosted ui job in 3 shards) and every backlog row placed in Phase 2.5, what the code holds today, each figure measured on this tree with the file, test or command that shows it.
- (b) The world-class check: for the registry, transactions, permissions, error objects, the query API, the MCP add-on and the help layer, the planned design compared with Fusion's own command model (Autodesk's API pages, quoted) and, by decision 299 (which replaces the prompt's "SolidCraft at a commit you name" here), with SolidWorks' API and whichever of Inventor, AutoCAD, Onshape, NX, Solid Edge, CATIA, Creo, Rhino and FreeCAD bear on the part, each in its vendor's own words with its link, a source not opened marked "not read"; ROADMAP's designs that came from SolidCraft (E3's batch rule, E8's MCP shape, E9, E10) are each checked against those platforms and kept where one does the same or nothing better is shown; a design shown better is planned and labelled "better than Fusion (decision 290)"; where ROADMAP's design would later cost 3D, CAM, the add-ons or AI control, the fix is planned.
- (c) This SPEC: one section per item, each with an id and in build order, the ui job's 3 shards first (decisions 288 and 289); a first paragraph of 45 words at most stating the outcome; then the behaviour, its Fusion source quoted (or a Confirm row numbered from U116, or a labelled departure with its kind), each test with what it is first seen failing on, a UI item's hands-on steps, and what it depends on. Every item is added to `items.json` as todo.
- (d) The order: sessions of five items at most, each leaving every Phase 2 test and all 700 hands-on views green; the riskiest changes cut into steps with their guard named; ROADMAP's Phase 2.5 text and sessions table given before-and-after text, additions only, a replaced line marked "Superseded <date>".
- (e) The step list of `tools/handson/p25c1.py`.
- (f) `docs/research/phase-2-5-plan.md`, for Dwayne: plain words and tables, two pages at most; with one short table (decision 299): each part of the command layer, what Fusion does, what SolidWorks does, what JJ CAD will do, and why.

Its checks before it passes, shown in the session's report: every ROADMAP feature, test and pass criterion of Phase 2.5 has its item; every item names a failing-first test; every Fusion statement carries its quoted source. No reviewer round: docs only (decision 138). Nothing under `jjcad/`, `tests/` or `tools/` changes.
