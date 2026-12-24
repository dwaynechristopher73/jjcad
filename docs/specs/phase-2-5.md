# Phase 2.5, Engine foundations: the SPEC

What this is: the SPEC of Phase 2.5 (ROADMAP.md, "Phase 2.5: Engine foundations"; one chunk, branch `phase-2-5`), the item file `docs/progress/items.json` and `tools/make_prompt.py` point to. Its decisions file is `docs/status/phase-2-5-decisions.md`. Planning session PP1 (2026-11-14) writes it: item PLAN below is that session's own item; the design, the order, the Confirm rows and the 27 build items' sections follow it, then `p25c1.py`'s step list, ROADMAP's text before and after, and the checks. The audit and the world-class check are `docs/research/phase-2-5-audit.md`; Dwayne's plan is `docs/research/phase-2-5-plan.md`. URL prefixes in the Source lines (`FA/`, `SW/`, `SU/`, `IV/`, `AC/`, `ON/`, `RH/`, `MCP/`) are the audit's.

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

## The design the items build, in one page

Written once so that every item's section can be short. The evidence for each choice is `docs/research/phase-2-5-audit.md`, part (b), cited here as b.1 to b.9; the measured state of the code is its part (a), cited as a.1 to a.6.

- **A command is one record** in the registry: its id, version, label, a typed parameter schema, a permission class, flags, what it needs (a design, an open sketch, a view, the window), and one function `execute(ctx, params)` that does the work. A record with no work of its own (a panel's switch, a dialog's shell) is of kind `ui` and says so. Today's record is a button's callback (a.1).
- **A canvas tool or a dialog is a collector**: it gathers the parameters from clicks, snaps and typed values, shows its own cheap per-frame preview as today, and ends by calling the same `execute` through the registry. Nothing else changes the design. This is the phase's one departure in kind from Fusion's two-surface model, labelled "better than Fusion (decision 290)" (b.1).
- **Two ways in, one way through.** `Session.invoke(id)` is what a button, a key, a menu, the marking menu, the S search and an alias do: it checks availability and starts the command's collector, or executes at once when nothing needs collecting. `Session.execute(id, params, preview=False, source="user")` is the typed way: it checks the parameters against the schema, the availability, what the command needs and its permission class, runs the work in a transaction and returns a `Result` (ok, value, the ids changed, or an error object). The window, a script, the tests and the MCP server all end in `execute`.
- **A transaction** groups several executes as one undo step and fails whole; a **preview** is a transaction that is always taken back and returns what would change (b.2).
- **The record of commands** (the journal) is a JSON-lines file in JJ CAD's own folder: one line per committed step with its command, version, values, who asked and the ids it changed. It replays (b.2).
- **A handle** is a typed, saved reference to an entity; its lookup answers exact, several, suppressed, gone or not-a-handle (b.3).
- **An error object** is a code, the plain sentence, the parameter and ids at fault, and the commands that would fix it (b.5).
- **A value** is a number in database units (millimetres, degrees: architecture rule 9) or an expression string that may carry its unit, as Fusion's `ValueInput` takes a real or a string (b.1).

## The items in build order

Ids: ROADMAP's E1 to E16 are kept; where one is cut into steps it takes a letter (E1a, E1b). The three features ROADMAP left unnumbered are E17 (the help records), E18 (the kernel boundary) and E19 (the STEP model saved as a design); the ui job's shards are method item M-Q (chunk 6b's last was M-P). The order departs from ROADMAP's where a later item would otherwise be built twice (S4).

| # | Id | Title | UI item | Depends on |
|---|---|---|---|---|
| 1 | M-Q | The hosted ui job in 3 shards | no | none |
| 2 | E18 | The kernel boundary | no | none |
| 3 | E1a | The typed command record and its export | no | none |
| 4 | E6a | Error objects: the type, the catalogue, no OCCT text | messages | E1a |
| 5 | E2 | Stable ids as handles | no | E6a |
| 6 | E7 | The query API | no | E1a, E2, E6a |
| 7 | E3a | Transactions: execute, preview, commit, batches | one step | E1a, E2, E6a, E7 |
| 8 | E3b | The record of commands, history.list and history.diff | one step | E3a |
| 9 | E4 | Permission classes | yes | E3a |
| 10 | E1b | One way in, and the list of edits made outside execute | no | E3a, E3b |
| 11 | E5a | Operations: design, file and parameters | scripts rerun | E1b |
| 12 | E5b | Operations: the sketch's create tools | scripts rerun | E5a |
| 13 | E5c | Operations: constraints and dimensions | scripts rerun | E5b |
| 14 | E5d | Operations: the modify tools | scripts rerun | E5b |
| 15 | E5e | Operations: drags, grips, value boxes, the palette | scripts rerun | E5c, E5d |
| 16 | E5f | Operations: Insert and Export, the view; every command with no window | scripts rerun | E5e |
| 17 | E6b | Every refusal coded, its fix offered | yes | E6a, E5d |
| 18 | E8 | The MCP add-on over stdio | one step | E4, E5f, E7 |
| 19 | E17 | The help records and the two-stage tooltip | yes | E5f |
| 20 | E9 | Redundant and conflicting constraints | yes | E6a |
| 21 | E10 | A dimension edit never flips the sketch | yes | E6a |
| 22 | E11 | The Job class, the STEP import on it | yes | E5a, E6a |
| 23 | E12 | The add-on manifest | no | E1a, E4, E6a |
| 24 | E13 | Autosave and recovery | yes | E4, E6a |
| 25 | E19 | An opened STEP model saved as a design; the opened file's unit | yes | E2, E5a, E11 |
| 26 | E14 | The sketch's two costs | one step | E6a |
| 27 | E15 | Import hardening | one step | E6a |
| 28 | E16 | The licensing rule's test | no | E8, E12 |

**Added 2026-11-15 (decision 318): each open item's route.** Route F runs on Fable 5.2 (`claude-fable-5-2`) at its default effort, medium, raised to high for the rest of an item whose review found a blocker or two majors and to xhigh only after a second blocker on the same item; route B runs on Opus 5.5 (`claude-opus-5-5`) at xhigh; route C, on Sonnet 5.5 (`claude-sonnet-5-5`) at high, is no open item's. A session holds one route from start to hand-off. Decision 318's reason for route F: an item where a mistake can damage Dwayne's files or is hard to take back, or that every other command runs through.

- E4: route F: permission classes are enforced in `execute`; a refusal path for `machine`.
- E1b: route F: every way into a command changes; core and the whole UI's entry points.
- E5a to E5f: route B: each moves a family of commands onto typed operations in core, with a reviewer round and hands-on steps.
- E6b: route B: every refusal's code and fix, across core and plugins.
- E8: route B: a new process boundary (the MCP add-on) on the command layer.
- E17: route B: help records in the command record and a UI change.
- E9 and E10: route B: solver behaviour.
- E11: route F: the Job class and worker processes (architecture rule 12 binds once it passes).
- E12: route B: the add-on manifest and load-time import check (architecture rule 2).
- E13: route F: autosave and recovery touch Dwayne's files.
- E19: route F: the file format and an opened STEP model.
- E14: route B: sketch performance in core and solver.
- E15: route F: import hardening in a subprocess (architecture rule 10).
- E16: route B: a tests-only item, but it rides in the close-out session, and a session holds one route.
- The method items M-R1, M-R2, M-R4 and M-R6: route B (decision 318's "and the method items").

Superseded 2026-11-15 (decision 318), kept as written:

**Added 2026-11-15 (decisions 310, 312 and 314): each open item's route and effort tier.** Every open item is route A (decision 294's models); none is route C (Sonnet 5.5 at high: a session whose every item has no reviewer round under decision 138, and a KB pass). Tier 1 runs Fable 5.2 at xhigh, tier 2 at high; a session runs at its first item's tier and holds that level from start to hand-off.

- E3b: route A, tier 1: a journal every committed step writes; core and the file's own folder.
- E4: route A, tier 1: permission classes are enforced in `execute`; a refusal path for `machine`.
- E1b: route A, tier 1: every way into a command changes; core and the whole UI's entry points.
- E5a to E5f: route A, tier 2: each moves a family of commands onto typed operations in core, with a reviewer round and hands-on steps.
- E6b: route A, tier 2: every refusal's code and fix, across core and plugins.
- E8: route A, tier 2: a new process boundary (the MCP add-on) on the command layer.
- E17: route A, tier 2: help records in the command record and a UI change.
- E9 and E10: route A, tier 2: solver behaviour.
- E11: route A, tier 1: the Job class and worker processes (architecture rule 12 binds once it passes).
- E12: route A, tier 2: the add-on manifest and load-time import check (architecture rule 2).
- E13: route A, tier 1: autosave and recovery touch Dwayne's files.
- E19: route A, tier 1: the file format and an opened STEP model.
- E14: route A, tier 2: sketch performance in core and solver.
- E15: route A, tier 1: import hardening in a subprocess (architecture rule 10).
- E16: route A, tier 2: a tests-only item, but it rides in the close-out session, and a session holds one route.
- The method items M-R1 to M-R7: route A, tier 2 (decision 314's "and the method items"); their sections are under "Method items (decision 312)" below.

The method items' place in the order (decision 312; `docs/progress/items.json` holds it): M-R3, M-R7, M-R5, E3b, E4, E1b, E5a, E5b, M-R4, E5c to E15 as the table has them, M-R1, M-R2, M-R6, E16. Amended 2026-11-15 (decision 316): M-R1, M-R2 and M-R6 come first among the open items, in that order, before E4; the rest keep their order; amended 2026-11-16 (decision 326): M-R8 before M-R4; amended 2026-11-17 (decisions 330 to 332): M-R9 and M-R10 after M-R4; E20 after E5f; amended 2026-11-17 (decision 340): M-R4 after E5f and E20, before E6b; amended 2026-11-18 (decision 345): M-R4 right after E5f, before E20.

## The order and the sessions (part (d))

Sessions of five items at most (decisions 141 and 155), each a planned hand-off. The groups below are the plan; a session hands off earlier when its context line says so, and `tools/make_prompt.py` takes the next items in this order. At the measured pace (2.0 items a session in chunk 6, 2.3 in chunk 6b: `docs/progress/items.json`) the 27 build items are 12 to 14 sessions, not ROADMAP's four; the close-out is one more.

| Group | Items | What it leaves |
|---|---|---|
| 1 | M-Q, E18, E1a, E6a, E2 | the shards, the OCP boundary, the typed record with its export, error objects, ids that never move |
| 2 | E7, E3a, E3b, E4, E1b | the query commands, transactions and previews, the record of commands, permission classes, one way in with the counted list |
| 3 | E5a, E5b, E5c, E5d, E5e | every edit of a design and a sketch as a typed operation |
| 4 | E5f, E6b, E8, E17, E9 | every command with no window, fixes offered, the MCP server, the help layer, the constraint refusals |
| 5 | E10, E11, E12, E13, E19 | no flips, the Job class, the manifest, autosave, the STEP model as a design |
| 6 | E14, E15 | the sketch's costs, import hardening |
| Close-out | E16; the whole `p25c1.py` by real input; `handson_check.py --all`; the wheel-audit table and ABI line (group T13); the KB's close-out pass (`docs/kb/UPDATE.md`); the merge (decision 182) | Phase 3's planning starts |

**What every session leaves green.** Every Phase 2 test (`python tools/gate.py full`: 2,805 today) at each item's end, and all 700 hands-on views: each item that touches what a script drives reruns that chunk's script whole (create tools p2c1 and p2c4, constraints p2c2, dimensions p2c3, the modify tools p2c5, DXF and SVG p2c6, the polish p2c6b), and each session's last act before its hand-off is `python tools/handson_check.py --all` (59.7 minutes at PL31), every FAIL read. A view that moves is read and its cause named before any golden is promoted (decision 183).

**The riskiest change, cut into steps with its guard.** The change is "every edit goes through `execute`": 48 tool commands, 17 dialogs and the edits that start from no command (a.1). It is cut into seven steps, E1b then E5a to E5f, one family each, and three guards run from E1b on:

1. **The counted list** (`tests/unit/test_one_way_through.py`, written by E1b): an `ast` walk over `jjcad/` counts every call that pushes an undo step, commits a sketch or marks the design changed from outside a registered operation; the count per file is recorded in the test and may only fall. E1b records today's (20 `session.push`, 2 direct `UndoStack.push`, 2 `mark_dirty`, 82 commit-like calls, as E1b measures them); each E5 step lowers it and asserts its new figure; E5f asserts zero. A new call outside an operation fails the gate.
2. **Replay parity over the whole UI suite** (a fixture of `tests/ui`, written by E3b): at the end of every UI test the session's record of commands is replayed on a new design with no window and the two state dumps are compared (view, selection and message keys left out). A test whose record holds an untyped step is counted, not compared; the count of compared tests is printed each run and may only rise; E5f asserts every test is compared. This turns the 753 existing UI tests into 753 parity tests at no cost in new tests.
3. **Behaviour held still**: an operation wraps the function the tool calls today (`SketchEditor`'s own methods, a.2), one commit for one execute as now, so no undo step, message or pixel moves; the family's hands-on script proves it at the step's end.

A step that cannot keep a guard stops there: its family stays on the list with its count, and the session reports it; no family is half moved at a hand-off.

**The other risky changes and their guards.** E2 changes saved ids (schema 11): its migration test opens a sample written before the bump, and no hands-on golden holds a profile or body id today (`tools/handson/goldens.json`: no `profile:<n>`, no `Body<n>`, measured by PP1). E17's card must not appear in a view no tooltip showed in: the item ends on `--all`. E13's restore prompt must never meet a script or a test: both already run on a data folder of their own (`JJCAD_DATA_DIR`, `tools/handson/driver.py:608` and seven places under `tests/`), which the item checks first. E9 changes one approved sentence by adding names to it: five places in the hands-on scripts read "Already satisfied" and are reread.

## Confirm rows, departures and additions

Confirm rows number on from U116 in the project's one register, `docs/research/fusion-sketcher-reference.md` section 15 (S7). Each is built to the reading that needs the least new mechanism (charter, section 2).

| Row | For | What Autodesk's words leave open | Built to |
|---|---|---|---|
| U116 | E17 | the tooltip's stages and delays: Autodesk gives no stage count and no delay | decision 239's two stages at about 500 ms and 1.5 s, the second measured from the first's showing (AutoCAD's documented model), as defaults of two delay preferences (decision 302) |
| U117 | E17 | the switch's label and place: `areTooltipsShown` is "Gets and sets if tooltips are shown."; its dialog label rests on users' and Support posts | "Show Tooltips" on Preferences > General |
| U118 | E9 | what declining "Create a Driven dimension instead?" does | no dimension is placed (today's Cancel) |
| U119 | E9 | the message for a geometric constraint that would over-constrain, and what Fusion does with a redundant one: Autodesk's article gives the cause, not the constraint's own message | refused, the constraints involved named; a redundant one refused as "Already satisfied ..." with its names |
| U120 | E10 | what Fusion does on a dimension edit that would mirror the sketch: no help page | the side is held; the edit is refused where only the mirror solves |
| U121 | E13 | the recovery setting's label and whether it can be switched off: Autodesk's words give the default only | a preference in minutes, 5 by default, not switchable off |
| U122 | E13 | what the next launch shows after a crash: not found in Autodesk's words | the recovery list is offered at launch |
| U123 | E19 | a STEP file with several bodies: Autodesk's guide is silent | one base group holding every imported body |
| U124 | E19 | a DXF's or an SVG's own unit as the design's (decision 298 settles STEP) | the file's unit when it states one, else the default unit |
| U125 | E11 | where Fusion shows an import's progress: not read | a readout and a Cancel in the status bar |
| U126 | E4 | which commands ask first in Fusion's window: not surveyed | only what cannot be undone asks: today's unsaved-changes question and a recovery copy's delete |
| U127 | E8 | whether Fusion's desktop MCP server can be started read-only: Autodesk's page is silent (added 2026-11-14, decision 301) | built: a start option, as Autodesk's Revit and AutoCAD servers |
| U128 | E4 | what Fusion's export shows when the path names an existing file: not read (added 2026-11-14, decision 307) | the file dialog's own "replace it?" question (Windows' own save dialog) is the confirmation; off the window, refused with `permission.needs_person` unless allowed at the start |
| U129 | E5c | a dimension cancelled at the over-constraint question: whether Fusion keeps or skips its d-number; no Autodesk source found (added 2026-11-17, decision 343) | A dimension cancelled at the over-constraint question uses no d-number (decision 343; no Autodesk source found). |
| U130 | E5e | a size typed in a tool's value box under 2 pixels at the zoom: whether Fusion makes it; Autodesk's Line page says "Or specify the length and angle values, then click to place the second point" and names no smallest size or zoom (added 2026-11-17, decision 337) | A typed size is made at any zoom, never refused by the 2-pixel rule, which guards against a stray click and reads only the pointer's places; refused only when degenerate, with the operation's words (decision 337). |
| U131 | E5e | an edit started while a drag is held (X, Delete, a right-click entry, the mouse button still down): what Fusion does with the drag's motion; no Autodesk source found (added 2026-11-18, decision 344) | An edit started while a drag is held drops the drag and its motion (decision 344; no Autodesk source found). |
| U132 | E22 | what a Tangent at a spline's end that only touches a line or an arc does after a Delete Coincident: no Autodesk page found settles it (added 2026-11-19, decision 353; TG2) | The Tangent is kept where the solver has a form that holds it, else the edit that parts the ends is refused with a coded reason and its fix; in no case is a sketch left that its read-back refuses (decision 353; no Autodesk source found). |
| U133 | E20 (S133 (6)); P79 | whether Fusion makes a fillet that wraps a small arc (a circle enclosing the arc, tangent to both curves): read from no Autodesk source (added 2026-11-19, decision 359) | JJ CAD's refusal "No fillet of radius ... fits between these curves" stands until the row is settled (decision 359; no Autodesk source found). |
| U134 | E25 | what limit Fusion sets on a sketch's places and sizes (how far from its origin a point, a centre, a radius or a length may lie): read from no Autodesk source (added 2026-11-20, decision 365) | No place or size in a sketch past 1e8 mm (100 km) from its origin: a command that would make one is refused before anything changes, with its own code and a sentence naming the limit (decision 365; no Autodesk source found). |
| U135 | E26 | an inward Offset whose result is cut down (some copies vanish or cross) and an Offset of a fixed or constrained source: what Fusion does with Match Topology off is read from no Autodesk source (added 2026-11-26, decision 393) | The source never moves when an Offset is made (the copy's 'size and position ... is associated with the original geometry', SKT-SKETCH-MODIFY-TOOLS); a result cut down to the pieces that survive keeps its link and its dimension, its pieces joined where they cross, and it solves the same after a reload; nothing left is refused in words (item E26, S196; Autodesk's pages settle only the Match Topology case, parity backlog P95). |

| Departure or addition | Kind | Item |
|---|---|---|
| One typed command behind the window and the script | better than Fusion (decision 290), b.1 | E1a, E3a, E5a to E5f |
| A script's group of commands as one undo step that fails whole; a record of commands that replays | better than Fusion (decision 290), b.2 | E3a, E3b |
| Permission classes enforced by JJ CAD itself | better than Fusion (decision 290), b.4 | E4 |
| An error object with its code, what is at fault and the fix | better than Fusion (decision 290), b.5; the runnable fix is a JJ CAD addition (the blueprint's 4.1) | E6a, E6b |
| A conflict's and a redundancy's constraints named | better than Fusion (decision 290), b.9 | E9 |
| An add-on manifest that declares its API range, licence and permissions | better than Fusion (decision 290): Fusion's manifest id "is not used and can be left empty" and declares no API version (`FA/WritingDebugging_UM.htm`); FreeCAD's `package.xml` declares an SPDX licence and a version range (its `Package_Metadata` page) | E12 |
| The help record's `synonyms` | a JJ CAD addition Dwayne asked for (decision 238) | E17 |
| Tooltip delays and a second-stage switch as preferences | better than Fusion (decision 290): Inventor's `GeneralOptions`, AutoCAD's Display options | E17 |
| Unrecovered recovery copies kept across a normal close | decisions 296 and 300; a Confirm row there (its PH1) | E13 |
| Raw scripting through MCP is off | a feature placed later: backlog row P76 | E8 |
| Fusion's add-in command events for third-party commands (`commandCreated` to `destroy`, a preview kept as the result) | a feature placed later: backlog row P78 | E12 |
| The Learning Panel from a showing tooltip (Ctrl+/) | a feature placed later: backlog row P77; JJ CAD's route is the card's Learn-more link | E17 |
| Onshape's immutable history of every change | not built (ROADMAP's D3); not a Fusion behaviour | E3b |

### M-Q. The hosted ui job in 3 shards

**ITEM M-Q:** A hand-off's hosted UI tests run as three parallel jobs, each its third of `tests/ui` by recorded duration; the run is green only when all three are; `run_count.py` and `verify_report.py` add the shards up and want each one's line.

**Behaviour.** In `.github/workflows/tests.yml` the `ui` job becomes a matrix of three (`fail-fast: false`), each leg running `pytest tests/ui --splits 3 --group <n> --splitting-algorithm least_duration --durations-path tests/ui/.test_durations`, at decision 153's triggers, unchanged. `pytest-split` 0.11.0 (MIT; the latest, released 2026-02-03, `https://pypi.org/pypi/pytest-split/json`) is pinned exactly in the `dev` extra, with its row in `docs/kb/licences.md` and in `tools/upstream_watch.toml`. The durations file is made by one manual run on the runner with `--store-durations` (the runner's Mesa timings, not this PC's) and committed. A test missing from the file is given the stored average (pytest-split's `algorithms.py`), so a new test needs no edit; a unit test prints how many are missing. One job `ui-gate` (`needs: ui`, `if: always()`) fails unless every leg's result is success, because GitHub counts a skipped job as passing (`https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks`: "Successful check statuses are `success`, `skipped`, and `neutral`."). Artifacts are named per shard (`screenshots-windows-<n>`, `crash-dumps-windows-<n>`). `tools/run_count.py` prints the jobs in one fixed order whatever the log's (a.3: today the order follows the log, and `verify_report.py:60` cannot match "ui ..., headless ..."), the ui total and each shard's count; `tools/verify_report.py` accepts a sharded run only with every shard's line, and a one-job run of before this item in its old form. A test that fails only once split is a real fault (order dependence), root cause first, never a move back to one job (decision 289). The local gates are unchanged: `gate.py screen` and `full` run the whole suite on this PC.

Added 2026-11-14 (decision 306): `least_duration` stays; `duration_based_chunks` only on decision 306's two conditions (a shard passes 20 minutes, or a test fails that passes in the one-job order).

**Source.** Decisions 288 and 289. pytest-split's README: "generally `least_duration` should give more balanced groups." GitHub's workflow syntax: fail-fast "defaults to `true`". Not a Fusion behaviour.

**Tests, each with what it is first seen failing on.**
- `tests/unit/test_ci_ui_rule.py`: the workflow's ui job is a three-leg matrix with `fail-fast: false`, each leg its own group, and a gate job that needs them all. Fails first on today's single job.
- `tests/unit/test_run_count.py`: a log of a headless job and three ui shards gives the total, the ui sum and each shard's line in the fixed order, whichever job the log lists first. Fails first on run 819's log order (the fault of a.3).
- `tests/unit/test_verify_report.py`: a report's count line for a sharded run passes with every shard's count and fails with one missing or one red. Fails first on today's two-job pattern.
- A unit test that the durations file exists and names at least nine tenths of the collected UI tests, printing the missing count. Fails first with no file.

**Its evidence at the end.** A manual run (`gh workflow run tests.yml --ref phase-2-5`): three shards green, their sum the collected count less the runner's deselected goldens (735 and 18 today), each shard's wall time read from `gh run view --json jobs` beside today's 27 to 33 minutes for the one job. An M-entry (decision 137) records the rule before and after.

**Depends on.** Nothing. Not a UI item.

### E18. The kernel boundary

**ITEM E18:** An import-linter contract and a test hold "OCP is imported only under `jjcad/kernel`", with today's 18 files and 135 import statements recorded as an exception list that may only shrink; Phase 4's first item clears it (decisions 234 and 190).

**Behaviour.** A second import-linter contract (`forbidden`, external packages included) forbids `OCP` to every `jjcad` package but `jjcad.kernel`, the 18 files of a.3 ignored by name. import-linter cannot count statements, so `tests/unit/test_kernel_boundary.py` walks the tree with `ast` and holds each listed file's count (a.3's table: 135 in all): a new file outside the kernel that imports OCP, or a listed file with one statement more than recorded, fails; the list's length and total are printed each run. ROADMAP's "a listed file gaining a second OCP import site" reads as "one more than recorded", since the files hold up to 26 today. Forbidden from here on outside `jjcad/kernel`, each held by the contract or by a test named below: OCP types in the command layer (the modules E1a to E5f add import no OCP: the contract); kernel face indices or hash codes in saved history; a `.brep` as a feature's only truth (base bodies, which no feature makes, are E19's stated exception, as Fusion's base feature's "contents are not parametric", `FA/CustomFeatures_UM.htm`); viewer selection keyed on an OCCT sub-shape's identity.

**Source.** Decision 234; `docs/kb/01-architecture.md`'s Kernel interface. Not a Fusion behaviour.

**Tests.**
- The contract fails on a planted `from OCP.gp import gp_Pnt` in a new file outside the kernel (planted in a copy, as `tests/unit/test_static_checks.py` plants its cases). Fails first: no such contract.
- The `ast` test fails on one more import statement in a listed file, and asserts and prints 18 files and 135 statements. Fails first on a planted statement.
- A saved design with its `bodies/` members removed opens to the same state dump (the recipe is the truth). Seen failing with `Session.open` stubbed to read the cache.
- `history.json` of the sample design holds no OCCT hash or index key (a test over its keys). Seen failing on a planted key.

**Depends on.** Nothing. Not a UI item.

### E1a. The typed command record and its export

**ITEM E1a:** Every registered command carries a typed record (a parameter schema, a version, a permission class, flags and what it needs), checked by the registry's own validator; `python -m jjcad --export-registry` writes the registry as JSON that matches a golden.

**Behaviour.**
- `CommandSpec` gains `params` (a schema; none means an object with no properties), `result`, `version` (a whole number from 1, raised when the parameters change; a removed parameter is deprecated for one major first, architecture rule 7), `permission` (read, edit, destructive, external or machine: every one of the 126 commands is given its class here; E4 enforces them), the flags `read_only`, `destructive` and `idempotent` (from the class unless stated), `needs` (any of design, sketch, view, window), `kind` (`operation` or `ui`) and `execute` (set by E3a and E5).
- The schema is JSON Schema's subset decision 188 names: `type` (object, string, number, integer, boolean, array), `properties`, `required`, `enum`, `minimum`, `maximum`, `items`, `description`, `default`, with `additionalProperties` false on every object, and JJ CAD's own `format` names for a value's meaning: `length` and `angle` (a number in millimetres or degrees, or an expression string), `point` (two numbers in sketch millimetres), `handle` (with the kinds it takes) and `path`. `jjcad.core.schema.validate` is own code; `jjcad` imports no `jsonschema`. Every parameter's description states its unit and range, because a tool host may drop range keywords (b.1).
- `Registry.to_json()` gives `{"schema": "jjcad.registry/1", "api": ..., "commands": [...], "errors": [...]}`, sorted and stable; `python -m jjcad --export-registry [file]` writes it with no window (the app's first argument parser) and exits 0; the golden is `tests/golden/registry.json`, changed only on purpose.
- A named-engine slot: `register_engine(kind, name, factory)` and `engine(kind)`, the solver registered first as `sketch_solver` / `planegcs`.
- The registry gains public listings of its dialogs, marking-menu entries and panel items, so `tools/kb_gen.py` stops reading private fields (a.1). API 1.18.0.

**Source.** Fusion: "A command definition contains the information that defines the user-interface." (`FA/core_CommandDefinition.htm`); its `execute`'s input "is ignored and exists for possible future use" (`FA/core_CommandDefinition_execute.htm`). Labelled departure: better than Fusion (decision 290), b.1. Values: equal to Fusion's `ValueInput` (b.1).

**Tests.**
- Every command's schema uses only the subset (a test over the registry). Fails first on a planted command whose schema holds `pattern`.
- The validator's table of cases (types, required, enums, ranges, each format). Fails first with the validator stubbed to accept everything.
- `Registry.to_json()` equals the golden and passes the registry's own schema check. Fails first: no such method.
- `python -m jjcad --export-registry` in a subprocess writes that JSON and exits within ten seconds with no window. Fails first: the flag is unknown today.
- Every command carries a version, a kind, a class and what it needs (a test over the registry). Fails first on a planted command without a class.
- No module of `jjcad` imports `jsonschema`. Seen failing on a planted import.

**Depends on.** Nothing. Not a UI item; `python tools/kb_gen.py` before the commit.

### E6a. Error objects: the type, the catalogue, no OCCT text

**ITEM E6a:** A refusal is one object: a code, its plain sentence, the parameter and ids at fault, and the commands that would fix it. Every error class has a code in a catalogue, and OCCT's own text never reaches the screen.

**Behaviour.** `jjcad.core.errors`: `CommandError` (code, message, params, ids, fixes, detail), `Fix` (command, params, label), a catalogue of dotted codes (`sketch.constraint.conflict`) each with one line saying what it means, exported with the registry. Each of the 18 exception classes (a.2) carries a code; a raise site may give a finer one. `error_of(exc)` turns any exception into the object: an unknown or OCCT exception becomes `internal.kernel` with a plain sentence ("Fillet1 could not be rebuilt: the geometry kernel could not make its shape."), OCCT's text going to `detail` and the log only. `RegenError` stops copying its cause's text into its message; Export DXF's and SVG's "OCCT could not write the curve as a spline: ..." becomes a plain sentence; the two places that match on an error's text (`core/commands.py:274`, `plugins/sketch/dimension_box.py:184`) match on the code. Every existing refusal keeps its sentence word for word (invariant 4; the hands-on views show them). The number of raise sites that carry only their class's general code is printed each run and recorded: it may only fall (E6b lowers it).

**Source.** Fusion: `getLastError` "Returns the number of the specific error." with "A description of the last error in English." (`FA/core_Application_getLastError.htm`); Onshape: "Throwing a regenError with faultyParameters will highlight them in red inside the feature dialog." (`ON/library.html`). Labelled departure: better than Fusion (decision 290), b.5.

**Tests.**
- Every error class has a code in the catalogue (a test over the classes). Fails first: no class has one.
- A feature whose `execute` raises an OCCT failure carrying a marker word shows a plain sentence with no marker in the Parameters status bar and in the command's result. Fails first on today's `RegenError`, which copies it.
- An Export DXF of a curve OCCT cannot write shows a sentence with neither "OCCT" nor the exception's text. Fails first on today's label.
- `error_of` gives the four parts and survives `to_dict` and back. Fails first: no such function.

**Hands-on.** No new step; the screen gate at its end (the sentences are unchanged).

**Depends on.** E1a.

### E2. Stable ids as handles

**ITEM E2:** An id is never reused in a design's life, an undo included; body ids stay with their feature; a typed handle's lookup answers exact, suppressed, gone or not-a-handle as an error object, its answer's type ready for Phase 4's "several".

**Behaviour.**
1. Sketch ids: the counters never go back. Today an undo puts the sketch's saved counters back with its params, so the next line takes the undone line's id (a.2). A high-water mark for each sketch and prefix is kept in the design, outside the params an undo restores, and saved; a redo gives the redone entity its old id.
2. Body ids (S49): a feature that makes a body is given its ids once and they are saved with the feature (`"bodies": ["Body1"]`), the counter saved in the design; a regeneration uses them. Removing or suppressing Box1 leaves Box2's body `Body2`.
3. Feature names: the per-type counters are saved, so a deleted name does not come back after a reload.
4. Profiles: a profile's id is made from its boundary (the sorted ids of its loops' curves) in place of its place in a list; the selection uses it.
5. Schema 11 with `migrate_v10_to_v11` (bodies numbered as today's regeneration numbers them, counters from the names in use); the sample `tests/data/ids_v10.jjcad` is written before the bump.
6. `jjcad.api.Handle` (a kind and an id, with a text form equal to today's id strings, so the state dump is unchanged) and `resolve(design, handle)`, which answers a status (`exact`, `several`, `suppressed`, `gone`, `invalid`) and the entities; every status but `exact` comes with its error object. `several` is typed now and first returned in Phase 4. `selection.still_there` uses it.

**Source.** SolidWorks: a persistent reference is "consistent across rebuilds and SOLIDWORKS releases" and its lookup returns a status, Ok, Invalid, Suppressed or Deleted (`SW/IModelDocExtension~GetPersistReference3.html`, `swPersistReferencedObjectStates_e`); Inventor: "Returns a specific object, if there is a unique solution." (`IV/ReferenceKeyManager_BindKeyToObject.htm`); Fusion: `findEntityByToken` returns "an empty array in the case where there are no matches" (`FA/fusion_Design_findEntityByToken.htm`). Equal to SolidWorks and Inventor (b.3); the rest of the naming ladder waits for Phase 4's bodies, as ROADMAP has it.

**Tests** (one per claim).
- A fully constrained bracket's entity, constraint and dimension ids are unchanged after save and reload; after a dimension change and regeneration; after an undo and redo. Three tests; each passes on today's code for the bracket, so each is seen failing with the id counters stubbed to start again.
- Draw L2, undo, draw again: the new line is L3. Fails first today (it is L2).
- Remove Box1: Box2's body is still `Body2` and a selection of it is kept. Fails first today (it becomes `Body1`).
- A Fillet on Box2's body still regenerates with Box1 suppressed. Fails first today ("No body 'Body2' exists").
- Delete Box3, save, reopen: the next box is Box4. Fails first today (Box3).
- A profile's id is unchanged when an unrelated circle is drawn that changes the list's order. Fails first today (the index moves).
- A handle to a deleted entity answers `gone` with its code; to a suppressed feature's entity `suppressed`; a malformed one `invalid`. Fail first: no such lookup.
- The migration test opens `ids_v10.jjcad`.

**Depends on.** E6a. Not a UI item; the screen gate at its end.

### E7. The query API

**ITEM E7:** Four read-only commands answer with no window: a summary of the design, a measure (volume, area, bounding box, centre of mass), a snapshot that is the state dump, and a diff of two snapshots that lists only what changed.

**Behaviour.** `query.summary` (the unit, the features, bodies and sketches with each sketch's solve status and degrees of freedom, the parameters' count), `query.measure` (handles in; volume, area, a bounding box and the centre of mass out, in millimetres, with the accuracy it was computed to; the box from OCCT's exact method, through `jjcad/kernel` only), `query.snapshot` (the state dump, `jjcad.state/1`, byte for byte as today; a `model` part with the bodies is added only when asked for, so no hands-on state check moves), `query.diff` (two snapshots in; the keys added, removed and changed out, by stable id; a pure function, `jjcad.core.state.diff`). All four are class `read`.

**Source.** Fusion's `PhysicalProperties` ("The default value of 'LowCalculationAccuracy' returns results within a +/- 1% error margin.", `FA/fusion_BRepBody_getPhysicalProperties.htm`), SolidWorks' `IMassProperty2`, Onshape's `evVolume` and `evBox3d`: equal to them (b.6).

**Tests.**
- The measure of the Phase 0 box equals its analytic volume, area and centre within 1e-6. Fails first: no such command.
- The snapshot equals the state dump. Seen failing with the command stubbed to drop a key.
- The diff of two snapshots lists the changed keys only. Fails first: no diff in `jjcad/`.

**Depends on.** E1a, E2, E6a. Not a UI item.

### E3a. Transactions: execute, preview, commit, batches

**ITEM E3a:** Every mutating command runs through one `execute` as a preview or a commit; a transaction groups several commands into one undo step that fails whole; a preview leaves the design untouched and says what would change.

**Behaviour.** `Session.execute` as "The design" above sets it out. `Session.transaction(label)` marks a checkpoint on the undo stack; inner transactions fold into the outer one; on a failure every step since the checkpoint is undone in reverse and dropped, and the failure goes on as an error object; on success the steps become one step with the label. A preview is a transaction that is always taken back; its `Result` carries the ids added, removed and changed (E7's diff), and the redo list is left as it was (as `Session.withdraw` leaves it today). A command of class destructive or external inside a transaction is refused with `transaction.not_allowed`: a written file cannot be taken back. Each `Command.do` stays all or nothing (decision 203; this item takes over chunk 6b item F3's rollback at the group's level). The per-frame previews of drags and dialogs stay as they are (the sketch rule: never recompute profiles per drag frame); `preview=True` is the exact result. The first commands given an `execute` here, to carry the tests: `solid.box`, `solid.fillet` and `parameters.set`, which also mends `solid.box` and `solid.fillet` from the S search (a.1).

Added 2026-11-15 (session PP3's S27): where a hands-on script undoes and draws again, this item may move the scripts' saved states as E2 did; a state-only FAIL whose picture is within the tolerance is read by M2's script and named in the report.

**Source.** Fusion: "any creation or edits that are done within the execute event handler are automatically grouped into a single transaction."; "The next time the executePreview event is fired, Fusion automatically aborts the previous transaction" (`FA/Commands_UM.htm`): equal for one command. A script's grouping: Inventor, AutoCAD, SolidWorks (b.2); labelled departure: better than Fusion (decision 290). Not built and placed on the backlog (P78): a preview kept as the result (Fusion's `isValidResult`).

**Tests.**
- A batch of three commands whose third fails leaves the design unchanged and adds no undo step. Fails first: no transaction.
- A committed batch is one undo step. Fails first.
- A preview leaves the state dump byte-equal, keeps the redo list, and names the same changed ids as the commit that follows. Fails first.
- A nested transaction is one step; a file command inside a batch is refused with its code. Fail first.
- Box picked in the S search by real input makes a box and marks the design changed, on rendered pixels. Fails first today (by reading, a "Command failed" box).

**Hands-on.** `p25c1` step 15.

**Depends on.** E1a, E2, E6a, E7.

### E3b. The record of commands, history.list and history.diff

**ITEM E3b:** Each committed step is one JSON line in JJ CAD's own folder: its command, version, values, who asked and the ids it changed. `history.list` and `history.diff` read it, and replaying it on a new design gives the same state.

**Behaviour.** One file for each design opened in an app session, `<data folder>\journal\<stamp>-<n>.jsonl`, appended and flushed at each commit, the oldest files removed past a count the session sets; never beside or inside a design file (decision 197's rule for recovery copies). A line: `seq`, `at`, `source` (`user`, `script`, `mcp:<client>`, `assistant`), `command`, `version`, `params`, `ok`, `changed` (`added`, `removed`, `modified`), `undo_depth`, `error` (a code or null). Undo and redo are lines too. Until E5f, a step made outside `execute` is written with `"untyped": true` and its undo label, so the record is honest about what it cannot replay. `history.list` (class read) gives the steps between two points; `history.diff` gives the ids changed between two points, net of what was added and then removed. `jjcad.core.journal.replay` runs a record on a session. This item also writes the replay-parity fixture of `tests/ui` (guard 2 of the order).

Added 2026-11-15 (session PP3's S27): where a hands-on script undoes and draws again, this item may move the scripts' saved states as E2 did; a state-only FAIL whose picture is within the tolerance is read by M2's script and named in the report.

**Source.** Inventor's processor writes its arguments "for eventual replay, such as a transcript replay" (`IV/ChangeProcessor.htm`); NX: "records, edits and replays interactive NX sessions" (Siemens' fact sheet); Onshape: "Each individual change to the document creates a new document microversion." Labelled departure: better than Fusion (decision 290), b.2. Not built (ROADMAP's D3): an immutable saved history of every change.

**Tests.**
- The record lists every committed command with its id, values and the changed ids. Fails first: no record.
- `history.diff` between two points names exactly the changed entities. Fails first.
- A replay of a recorded three-command session gives an equal state dump. Fails first.
- A step made outside `execute` is marked untyped. Seen failing with the mark stubbed out.
- A save into an empty folder leaves only the design file there. Seen failing with the record's folder stubbed to the design's.

**Hands-on.** `p25c1` step 1.

**Depends on.** E3a.

### E4. Permission classes (route F)

**ITEM E4:** Every command carries one of five classes (read, edit, destructive, external, machine). A destructive command asks in JJ CAD's own window; a machine command is refused with its code on any path with no person at the window.

**Behaviour.** The classes: `read` changes neither the design nor a file; `edit` changes the design and Undo brings it back; `destructive` does what Undo cannot bring back (closing or replacing a design with unsaved changes, writing over another existing file, deleting a recovery copy); `external` writes outside the design or reaches outside JJ CAD (Save, Export, Send to JJ Control, decision 255); `machine` moves a machine (none in JJ CAD; JJ Control's registry uses it). `Session.execute` enforces them by who asks: from the window a destructive command asks first in JJ CAD's own box (today's unsaved-changes question is that box for New, Open and the window's close); from a script, the MCP server or the assistant a destructive command asks the person at the window, naming who asks, and with no window is refused with `permission.needs_person` unless the person who started that path allowed it (E8's start option); a machine command is refused off the window, always, with `permission.machine_refused`. A command cannot be registered without a class.

Amended 2026-11-16 (decision 321): in JJ CAD a machine command is refused on every path, the window included; `moves_machines` is for JJ Control.

Added 2026-11-14 (decision 307): a command's class is fixed in its record, and two cases are judged when the command runs. (a) A command that starts another (Repeat Last, the S search, a command-line alias) is judged by the class of the command it starts, at the moment it starts it. (b) Save As and the exports keep the class `external`; when the path they are given names a file that already exists and is not the open design's own file, the write is handled as `destructive`: in the window the file dialog's own "replace it?" question is that confirmation (Windows' own save dialog; Confirm row U128), and on a path with no person at the window it is refused with `permission.needs_person` unless the person who started that path allowed destructive commands (E8's start option).

**Source.** Autodesk's Fusion MCP page: "Local-only. Runs on the same machine as Fusion — no remote connections or authentication required."; Onshape's scopes separate delete from write; the MCP specification: "clients MUST consider tool annotations to be untrusted unless they come from trusted servers". Labelled departure: better than Fusion (decision 290), b.4. Confirm rows U126 and U128 (decision 307).

**Tests.**
- A command with no class cannot be registered, and every registered one carries one of the five. Fails first on a planted command.
- A machine command executed with no window, and through the MCP path, is refused with its code (a stub command in the test's own registry). Fails first: nothing refuses it.
- A destructive command with no window is refused unless allowed at the start. Fails first.
- New with unsaved changes asks first, by real input on the real box, on rendered pixels. Passes today for the existing box, so it is seen failing with the class's check stubbed out.
- Added 2026-11-14 (decision 307): a destructive command started through Repeat Last asks as it does started directly. Fails first.
- Added 2026-11-14 (decision 307): an export over another existing file with no window is refused without the start option and written with it. Fails first.

**Hands-on.** `p25c1` step 3.

**Depends on.** E3a.

### E1b. One way in, and the list of edits made outside execute (route F)

**ITEM E1b:** Every button, menu entry, key, marking-menu wedge, search row, alias, Browser and timeline action reaches a command through one checked path, and every edit still made outside `execute` is on a counted list that may only shrink.

**Behaviour.** `Session.invoke` takes parameters; the six callers of `Session.run` and the six tools that open their dialogs directly (a.1) go through it, so a disabled command is refused on every path; `Session.run` stays as a deprecated name through API major 1 (architecture rule 7) and checks availability. A command says what it needs, so a tool command with no view is refused with `needs.view` and its sentence in place of raising. `tests/unit/test_one_way_through.py` (guard 1 of the order) is written here with today's counts.

**Source.** ROADMAP's E1 test. Not a Fusion behaviour (Fusion's own controls all start command definitions: `FA/core_CommandDefinition.htm`, "This event is fired when the associated control is manipulated by the user.").

**Tests.**
- A walk over every toolbar button, menu action, marking-menu wedge, S-search row and command-line alias: each maps to a registry record. Seen failing on a planted button with no command.
- Edit Sketch from the Browser on a sketch that cannot be edited is refused with the reason. Fails first today (`Session.run` skips the check).
- The counted list fails on a planted `session.push` outside an operation and prints its counts. Fails first on the plant.
- A tool command executed with no view answers `needs.view`. Fails first today (it raises).

**Depends on.** E3a, E3b. Not a UI item; the screen gate at its end.

### E5a. Operations: design, file and parameters (route B)

**ITEM E5a:** New, Open, Save, the units, the user and model parameters, a feature's removal and suppression, Undo, Redo, and a sketch's create, edit and finish are typed operations that run with no window and give the window's result.

**Behaviour.** The operations and their parameters (a path, a unit, a name with an expression or a number, a feature's name, a plane's handle); a file dialog, the Units dialog and the Parameters dialog's cells become collectors. Show Dimensions, which changes a saved value outside undo today (a.1), becomes an operation with its own way back, so a transaction can take it back; what Ctrl+Z does in the window is unchanged. P66 (decision 274): a number given to `parameters.set` leaves the equivalent expression in the row's own unit (50.8 on an inch row reads `2 in`, not `50.8 mm`).

Added 2026-11-15 (session PP3's S27): where a hands-on script undoes and draws again, this item may move the scripts' saved states as E2 did; a state-only FAIL whose picture is within the tolerance is read by M2's script and named in the report.

**Source.** P66: Fusion's `Parameter.value`: "Setting this property will set/reset the expression value for this parameter." (`FA/fusion_Parameter_value.htm`); whether the text carries the unit is Confirm row U85. The rest: b.1.

**Tests.**
- Each operation run with no window gives the state the window's own UI test gives: the replay-parity fixture compares this family's UI tests. First seen failing as the fixture's "untyped" count for a named test of the family (`tests/ui/sketch/test_parameter_units.py`).
- `parameters.set` with 50.8 on an inch row leaves `2 in`. Fails first today (`50.8 mm`).
- A transaction that sets Show Dimensions and then fails puts it back. Fails first.
- The counted list falls to the figure the item records.

**Hands-on.** p2c1, p2c3 and p2c6b whole at its end.

**Depends on.** E1b.

### E5b. Operations: the sketch's create tools (route B)

**ITEM E5b:** Line, the rectangles, circles, arcs, ellipse, polygons, slots, spline, point and text are typed operations; each canvas tool collects its points, snaps and typed values and calls the operation, one execute for each entity as today.

**Behaviour.** A point parameter is two numbers, or a handle to a point it joins, or a curve's handle with the place on it: the tool does the snapping and inference and passes what it found, so the operation snaps to nothing and the same parameters give the same sketch anywhere. Inferred constraints and the typed values that become driving dimensions are parameters. A typed point on the command line feeds the collector, as now.

Amended 2026-11-16 (decision 327): with no `scale` given a create operation refuses only a degenerate entity; the 2-pixel rule is the window tool's, where the window passes its zoom.

Amended 2026-11-17 (decision 338): the degenerate limit is the solver's `DEGENERATE_LENGTH`.

Added 2026-11-15 (session PP3's S27): where a hands-on script undoes and draws again, this item may move the scripts' saved states as E2 did; a state-only FAIL whose picture is within the tolerance is read by M2's script and named in the report.

**Source.** b.1; the tools' behaviour is unchanged, each as `docs/research/fusion-sketcher-reference.md` sections 4 and 5 record it.

**Tests.**
- A Line and a Dimension run with no window give a state dump equal to the window's for the same inputs (ROADMAP's E5 test). Fails first: no such operation.
- One test per operation with keyword parameters asserts the entities, joints and constraints it makes. Each fails first: no such operation.
- The replay-parity fixture compares the create tools' UI tests; the counted list falls.

**Hands-on.** p2c1 and p2c4 whole at its end.

**Depends on.** E5a.

### E5c. Operations: constraints and dimensions (route B)

**ITEM E5c:** The twelve constraints, the dimension tool's kinds, a dimension's value, driven state and text place are typed operations, and one command applies a proposed set of constraints as a single undo step (the AutoConstrain seam, P39).

**Behaviour.** `sketch.constraint.<type>` with the references; `sketch.dimension` with its type, references, value and text place; `sketch.dimension.set` (the value box), `sketch.toggle_driven`, `sketch.dimension.move`. `sketch.constraints.apply` takes a list of constraints, applies them in one transaction and answers which it took and which it refused, with each refusal's error object; the AI add-on after Phase 4 calls it.

Added 2026-11-15 (session PP3's S27): where a hands-on script undoes and draws again, this item may move the scripts' saved states as E2 did; a state-only FAIL whose picture is within the tolerance is read by M2's script and named in the report.

**Source.** P39: Autodesk's blog "AutoConstrain for Fusion is here" (the backlog's row; not read by PP1). The rest: b.1; behaviour unchanged (the reference's sections 7 and 8).

**Tests.**
- `sketch.constraints.apply` with three constraints, the third conflicting, with `all_or_nothing` leaves the sketch unchanged; without it applies two as one undo step and reports the third's code. Fails first: no such command.
- One test per operation; the replay-parity fixture compares this family's UI tests; the counted list falls.

**Hands-on.** p2c2 and p2c3 whole at its end.

**Depends on.** E5b.

### E5d. Operations: the modify tools (route B)

**ITEM E5d:** Trim, Extend, Break, Fillet, Offset, Mirror, the two patterns, Scale, Move/Copy, Delete, the construction toggle, the spline's edits and the text's edit and explode are typed operations; their tools and dialogs only collect.

**Behaviour.** These are `SketchEditor` methods with plain parameters already (a.2), so each operation is thin; a dialog's OK executes, its live preview stays the editor's cheap one.

Added 2026-11-15 (session PP3's S27): where a hands-on script undoes and draws again, this item may move the scripts' saved states as E2 did; a state-only FAIL whose picture is within the tolerance is read by M2's script and named in the report.

**Source.** b.1; behaviour unchanged (the reference's section 9; chunk 5's SPEC).

**Tests.** One test per operation with no window; the replay-parity fixture compares the modify tools' UI tests; the counted list falls.

**Hands-on.** p2c5 whole at its end.

**Depends on.** E5b.

### E5e. Operations: drags, grips, value boxes, the palette (route B)

**ITEM E5e:** A drag's release, a grip's drag, a dimension's value box, the palette's Linetype and option boxes and a preference change are typed operations, so no edit of a design starts from outside a command.

**Behaviour.** `sketch.drag` takes the item, where it was let go and the path's sampled points, so a replay follows the same solves; the per-frame drag stays the editor's. The palette's saved options, changed outside undo today, become operations with their own way back, as Show Dimensions did in E5a.

Amended 2026-11-17 (decision 337): in the window a typed size is never refused by the 2-pixel rule, only when degenerate and then with words; S70's Circle case is traced and fixed here; a Confirm row records it.

Added 2026-11-15 (session PP3's S27): where a hands-on script undoes and draws again, this item may move the scripts' saved states as E2 did; a state-only FAIL whose picture is within the tolerance is read by M2's script and named in the report.

**Source.** b.1; behaviour unchanged (the reference's section 6.9).

**Tests.**
- A drag recorded from the window and replayed with no window gives the same state. Fails first: untyped today.
- An option set inside a transaction that fails is put back. Fails first.
- The counted list falls.

**Hands-on.** p2c2 and p2c6b whole at its end.

**Depends on.** E5c, E5d.

### E5f. Operations: Insert and Export, the view; every command with no window (route B)

**ITEM E5f:** Insert and Export DXF and SVG and the view commands are typed operations; every registered command then runs with no window to a result or a plain refusal, never an exception, and the counted list is empty.

**Behaviour.** The Insert dialogs hold a preview transaction open while they show (the provisional step of chunk 6b item F19 becomes it); Export is class `external`. A view command needs a view and says so. Each record carries an example of valid parameters with the starting state it needs, which the every-command test runs. From here an edit outside `execute` raises in the tests.

Added 2026-11-15 (session PP3's S27): where a hands-on script undoes and draws again, this item may move the scripts' saved states as E2 did; a state-only FAIL whose picture is within the tolerance is read by M2's script and named in the report.

**Source.** b.1. AutoCAD's engine with no window: "you will need to use the equavilent command-line version of that command" (the Core Console page): JJ CAD's every command is that version.

**Tests.**
- One parametrized test runs every registered command with no window from its example and asserts a result or a refusal with a code, never an exception (ROADMAP's E5 test). Fails first on the commands with no example.
- The counted list is zero and the replay-parity fixture compares every UI test whose record a replay can run and whose design a replay can start, the rest counted by group with its reason, each count only falling (amended 2026-11-18, decision 347). Fail first on the families not yet moved.

**Hands-on.** p2c6 whole, then `--all`.

**Depends on.** E5e.

Amended 2026-11-18 (decision 346): the item passes with only reasoned tests left on `tests/ui/untyped_steps.txt`, each with its reason in one line.

### E20. Files that fail, and properties below the window (route F)

**ITEM E20:** The DXF and SVG importers each have a fuzz test whose crashing files are kept and replayed; save and autosave leave the old file or the new one under every injected failure; a property holds over the typed create operations; the core's assertions are counted.

**E20. Files that fail, and properties below the window.** Added 2026-11-17 (decisions 332 and 333). Outcome: (a) a fuzz test for the DXF importer and one for the SVG importer (`tests/**/test_*_fuzz.py`, found by the deep fuzz step), each file that ever crashes or hangs an importer kept under the tests' data and replayed by the normal suite; an importer never raises past its own coded refusal and never hangs past its time limit. (b) Save and autosave under injected failure: the write failing, or the process stopped, at each step of the save in turn; afterwards the file on disk is the old one or the new one, never a broken one, and it opens. (c) A Hypothesis property over the typed create operations: any accepted input gives a valid entity (the solve holds, the ids are stable), any refused input changes nothing in the document. (d) A count of what `jjcad/core`, `kernel` and `solver` assert today, with a short proposal for the planner chat; nothing is added to the core in this item. Failing test first: (b)'s test with the save's safe replace stubbed to a plain write must leave a broken file; (a)'s replay test with one planted crashing file; (c) with one operation stubbed to change the document before it refuses. Guard that still holds: invariant 7 (the tests write only under the tests' temporary folders); no new dependency (`hypothesis` is pinned); the deep steps run by event (decision 333): the fuzz step when an importer changes and at each close-out. Route F: a risk to files.

### E6b. Every refusal coded, its fix offered (route B)

**ITEM E6b:** Each refusal a user can meet carries its own code and, where one exists, the command that would fix it; the status bar shows the sentence, unchanged, with the fix beside it as an offer one click runs.

**Behaviour.** Codes for the editor's refusals and the 18 refusal functions (a.2); fixes where a command mends the cause (a conflict: delete the named constraint or make the dimension driven; a Fillet whose lines do not meet: extend them; an over-constraining dimension: create it driven). In the window the offer is a small button after the sentence ("Fix: ..."); a click runs the fix as one undo step. The recorded count of general codes falls to the figure the item states. A view that shows a refusal with a fix gains the offer: each is listed, read and promoted on purpose.

Amended 2026-11-17 (decision 342): no create operation's size passes its check and then fails in the rebuild or the solve; a Line under `JOIN_TOLERANCE` is refused with its own words.

**Source.** Creo offers the remedy with the conflict: "Dim > Ref—Converts a conflicting dimension to a reference dimension." (its Sketcher constraints page); SolidWorks' SketchXpert "Generates a list of solutions." Labelled: a JJ CAD addition on a better-than-Fusion point (b.5).

**Tests.**
- A refused Fillet's error object names the fix command, and the status bar shows the sentence and the offer, by real input on rendered pixels (ROADMAP's E6 test). Fails first: no fix.
- A click on the offer runs it as one undo step. Fails first.
- Every refusal function returns a coded error (a test over them). Fails first.

**Hands-on.** `p25c1` step 4.

**Depends on.** E6a, E5d.

### E21. The replay check past files (route B)

**ITEM E21:** The replay-parity fixture compares a UI test whose record holds a file command or whose design was opened from a file: a replay passes a command that writes a file and changes no design, and starts an opened design from its file.

**E21. The replay check past files.** Added 2026-11-18 (decision 347). Outcome: the replay check (`tests/replay_parity.py`) goes past a command that writes a file and changes no design (Export DXF and SVG, a save: the path and the changed mark left out of the comparison), and sets up a design that was opened from a file by opening that file again, so the groups decision 347 counts (26 with a file command, 42 opened or imported or not a typed start, 6 calling `Session.save`) are compared; a test that still cannot be compared keeps a written reason in its group, and each group's count may only fall. The 21 tests with no session stay counted as they are. Failing test first: a unit test of the fixture over a made record holding an export between two edits (compared, and seen failing with the pass-over stubbed out), and one over a design opened from a file. Guard that still holds: a replay never writes outside the tests' temporary folders (invariant 7); no test's checks are changed to be compared (decision 346); the FLOOR only rises.

### E23. Every command meets hostile values (route B)

**ITEM E23:** Every registered command, given values its schema refuses and values at its edges, ends in a result or a coded refusal, never an exception, and a refused command leaves the design and the undo list as they were.

**E23. Every command meets hostile values.** Added 2026-11-19 (decision 354). Outcome: a property test walks the registry (`CommandSpec`'s schema and example) and gives each command wrong types, missing and extra keys, empty and huge strings, zero, negative, enormous and non-finite numbers and ids that name nothing, from the start its example needs; each call ends in a result or a refusal with its code, and after a refusal the design's state dump and the undo list equal what they were. It reuses E20's harness (`tests/fuzzing.py`, the create operations' property) and E5f's test; the deep run is a step by event (decision 333) and a short fixed sample runs in the normal suite; an input that ever raised is kept and replayed. Before building, the session's `researcher` reads `storytold/photocraft`'s `AGENTS.md` and `storytold/craft-contrib`'s RFC-0047 in their own words, each repository's LICENSE file first; designs only, no code or text copied or imported; a point no source settles is a Confirm row. Failing test first: the walk seen failing on a command made to raise on a wrong type, and on one made to change the design before refusing. Guard that still holds: no command's schema is loosened to pass; a fault the walk finds is fixed in this item, test first (decision 333).

### E8. The MCP add-on over stdio (route B)

**ITEM E8:** A bundled add-on serves JJ CAD over MCP's stdio transport on a design with no window: fifteen tools, each with all four hints set from its commands' classes, a file allow-list, raw scripting off, on the official SDK pinned exactly.

**Behaviour.** The fifteen tools: `list_commands`, `describe_command`, `execute`, `batch`, `inspect_design`, `measure`, `body_topology`, `set_parameter`, `screenshot`, `export`, `new_design`, `open`, `save`, `crash_reports`, `running`. `execute` runs a command by id through `Session.execute` with `source` naming the client; `batch` is a transaction. The SDK's low-level `Server` (it never applies a tool's schema to its arguments, b.7), so E1a's validator checks every call; a refusal goes back as a result with `isError` true carrying the error object, as structured content and as text. Every tool sets `readOnlyHint`, `destructiveHint`, `idempotentHint` and `openWorldHint` (an unset hint reads as the unsafe value); the read tools are read-only; a tool that can run a destructive command carries the host's always-ask mark as well; JJ CAD still enforces the classes (E4). With no window a destructive command is refused unless the person started the server with the option that allows it; `machine` commands are never listed and never run (decision 198). `open`, `save` and `export` take paths only inside the folders named at the start, links resolved. `screenshot` draws the design off screen through the viewer's own scene. Only MCP messages go to stdout, logging to stderr; the server ends when stdin closes. The protocol is the specification of 2026-07-28 and, through the SDK, the session form older clients use. `mcp==2.3.0` and `mcp-types==2.3.0` go in a new `mcp` extra with their tree pinned exactly and listed in `docs/kb/licences.md`; the tree holds `jsonschema`, which decision 188 excludes: the plan's question 1 for Dwayne, and this item waits for its answer. Superseded 2026-11-14 (decision 303, Dwayne): the official SDK's own dependencies (`jsonschema` and the rest of `mcp` 2.3.0's tree) are allowed in a separate optional install group, `mcp`, used only by the MCP add-on's own process. JJ CAD's own code imports none of them and keeps its own validator (decision 188's rule stands for the core and the public API). Each is pinned exactly and its licence recorded at the exact version by decision 236's step 2; one whose licence is not permissive stops the item for Dwayne. Added 2026-11-14 (decision 301): the server can be started read-only, a start option under which only the read tools are listed and any other command is refused with its code; without the option it serves the read and edit tools as above, destructive commands still refused unless allowed at the start (Confirm row U127).

**Source.** Autodesk's own servers: `invoke_fusion` "is the tool that carries out modeling, CAM, document, and export operations" (the Fusion Compute MCP tools page); AutoCAD's "Call this first, before querying, checking, or updating objects". The MCP specification: errors "SHOULD be reported inside the result object, with `isError` set to true"; "The server MUST NOT write anything to its `stdout` that is not a valid MCP message." (`MCP/basic/transports/stdio`). The shape came from SolidCraft's B1 and is kept on Autodesk's evidence (b.7). Placed later: raw scripting (P76); the live-app transport (Phase 3, decision 198). The read-only start (decision 301, the planner chat's reading of Autodesk's pages): Autodesk ships its own servers this way, Revit's Read, Write and Experimental add-ons ("Read does not modify the model.") and AutoCAD's "Read-only, with write tools in Civil 3D"; Fusion's desktop page is silent, so it is equal to Autodesk's practice and a Confirm row for Fusion (U127), not a "better than Fusion" claim.

**Tests.**
- The server started as a subprocess with the SDK's client lists the fifteen tools with their hints, runs `new_design`, `execute sketch.line` and `inspect_design` (ROADMAP's E8 test). Fails first: no server.
- A `batch` with a failing member leaves the design as it was. Fails first.
- A path outside the allow-list is refused with its code; a `machine` stub is not listed and is refused when called by name; a destructive command is refused without the start option. Fail first.
- A log call made during a tool leaves stdout holding only MCP messages. Seen failing with the log sent to stdout.
- Started read-only, the server lists only the read tools, and an edit command called by name is refused with its code (decision 301). Fails first: no such start option.

**Hands-on.** `p25c1` step 6.

**Depends on.** E4, E5f, E7.

Amended 2026-11-20 (decision 362): each command's version is shown as the registry holds it; the commands items E5b to E5f changed are read once against decision 362's rule, and one that replays an older record differently is raised, with its migration.

### E17. The help records and the two-stage tooltip (route B)

**ITEM E17:** Every command carries a help record; hovering a control shows a card in two stages (the one-liner and shortcut, then when to use it with a picture and a Learn-more link); one Preferences switch turns tooltips off.

**Behaviour.** The record (decision 238): `one_liner`, `when_to_use` (two or three sentences), `shortcut`, `media`, `kb_link`, `fusion_equivalent`, `synonyms`; in the registry's export; `tools/kb_gen.py` writes the Learn-more pages from it and the gate fails a command without one. The card (decision 239): a frameless frame in the dark theme, 300 pixels wide as Fusion's is, its picture 304 x 188 where there is one; stage one after about 500 ms, stage two about 1.5 s after stage one shows (Confirm row U116); hidden on leave, click, key and focus change; never over the field being edited; menu entries show it too (they show none today, a.1); the one-liner also in the status bar and in the control's accessible description. The switch: the preference `show_tooltips`, labelled "Show Tooltips" on Preferences > General (Confirm row U117). Nothing essential lives only in a tooltip. It is built after E5f so that the records are written once, for the commands as they then stand. Added 2026-11-14 (decision 302): three preferences beside the switch, a switch for the second stage, the delay before the first stage and the delay before the second, their defaults decision 239's (about 0.5 s and 1.5 s, Confirm row U116), so that left alone the card behaves as specified above.

**Source.** Fusion: "Gets or sets the tooltip string. This is always shown for commands."; "the tooltip will progressively display more information as the user hovers the mouse over the control."; "The width of all tooltips is limited to 300 pixels." (`FA/core_CommandDefinition_tooltip.htm`); "Gets and sets if tooltips are shown." (`FA/core_GeneralPreferences.htm`). Inventor's second level "is displayed after a delay" (`IV/ProgressiveToolTip.htm`); SolidWorks' status-bar hint (`SW/ICommandGroup~AddCommandItem2.html`). Equal to Fusion; `synonyms` a JJ CAD addition (decision 238); the Learning Panel on Ctrl+/ placed later (P77). Added 2026-11-14 (decision 302; amends "Equal to Fusion" for the delays and the second-stage switch): better than Fusion (decision 290). Autodesk's own Inventor documents all four (`GeneralOptions.ShowTooltips`, `ShowSecondLevelTooltips`, `TooltipDelay`, `SecondLevelTooltipDelay`) and AutoCAD documents the two delays and the extended-tooltip switch, where Fusion's preferences hold one switch and no delay (the planner chat's reading; each page is opened before a test or a message leans on its words). Nothing is given up: with the defaults untouched it is Fusion's behaviour.

**Tests.**
- A command without a help record fails the gate. Fails first on a planted command.
- The record is in the registry's export. Fails first.
- The card on rendered pixels with real input: stage one, then stage two, each timed; gone on leave, click, key and focus change; never over the field being edited. Fails first: no card.
- A menu entry shows the card. Fails first today.
- With the switch off no card shows. Fails first.
- With the second-stage switch off, stage one shows and stage two never does (decision 302). Fails first: no such preference.
- The first delay changed moves stage one's time to the set value (decision 302; timed as the card's own test times it). Fails first: no such preference.
- The second delay changed moves stage two's time to the set value (decision 302). Fails first: no such preference.

**Hands-on.** `p25c1` step 10; `--all` at its end, every view that caught a card read.

**Depends on.** E5f.

### E8c. The AI-parity list (route B)

**ITEM E8c:** Every registered command is either offered by the MCP add-on or named with its reason in the AI-parity list, and a test over the registry holds the two together, so a command an AI cannot reach is always a stated choice.

**Behaviour.** The charter's AI-parity rule (section 2; decisions 619 and 620): a feature is not done until an AI can do it through the MCP command layer and check its result there. Today the add-on offers 98 of the 151 registered commands (`Host.listed` in `jjcad/plugins/mcp/tools.py`, started to allow edits); the other 53 are not offered. The list is a table in `docs/kb/04-plugin-api.md`: each command the MCP path does not offer, its reason (a machine command, decision 321; a command that runs only from the window; a command that needs what this path lacks, the need named) and, where it should be reachable later, the item or phase that makes it so. No command's behaviour changes. `CLAUDE.md`'s AI-parity rule names this list.

**Source.** Decisions 321, 618, 619 and 620; the charter's section 2. Not a Fusion behaviour.

**Tests.**
- A registered command that is neither offered by the MCP add-on nor on the list fails the test. Fails first today (no list).
- A command on the list that the add-on offers fails the test; a row with no reason fails it.
- Through the MCP path (`list_commands` from the SDK's client), the commands offered are the registry's less the list's.

**Hands-on.** None.

**Depends on.** E8.

### E9. Redundant and conflicting constraints (route B)

**ITEM E9:** A redundant constraint, a conflicting one and an over-constraining dimension each leave the degrees of freedom as they were and name the constraints involved; the Perpendicular case that slips through today is refused in its own words.

**Behaviour.** (1) The defect of a.4: `add_constraint` reads its commit's answer, returns False and says "Perpendicular cannot be added: ..." when the commit refuses. (2) The redundant refusal keeps its approved words and gains the names: "Already satisfied by the existing constraints (<the constraints that already set it>), so nothing was added", from the solver's redundant set. (3) The over-constraining dimension's question takes Fusion's words. (4) SolidCraft's B12 is recorded as held by the gate, the import contract and the hooks (`tests/unit/test_static_checks.py`), no new tool.

**Source.** Fusion's dialog: title "Over-constrained sketch", "This dimension would over-constrain the sketch. Create a Driven dimension instead?"; its cause: "Adding another dimension or constraint, violates or contradicts existing constraints or dimensions." (Autodesk support, "Over-constrained sketch warning in Fusion", `https://help.autodesk.com/view/fusion360/ENU/?caas=caas%2Fsfdcarticles%2Fsfdcarticles%2FOver-constrained-sketch-warning-in-Fusion-360.html`); driven dimensions "Are automatically added when the dimension you are adding will over-constrain the sketch." (`https://help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/SKT-SKETCH-CREATE-DIMENSIONS.htm`). Confirm rows U118 and U119. Naming the constraints: better than Fusion (decision 290), b.9.

**Tests.**
- The degrees of freedom before and after a redundant and a conflicting constraint on chunk 2's cases are equal, with the wording. New; seen failing with the refusal stubbed to accept.
- Perpendicular on a free rectangle's two horizontal sides returns False, pushes nothing and says "Perpendicular cannot be added". Fails first today (it returns True with the collapse sentence).
- The redundant refusal names the constraints. Fails first today.
- The dimension question's title and text are Fusion's, on rendered pixels with the real box (`@pytest.mark.real_dialog`). Fails first on today's text.

**Hands-on.** `p25c1` step 11; p2c2 reread where "Already satisfied" shows.

**Depends on.** E6a.

### E10. A dimension edit never flips the sketch (route B)

**ITEM E10:** A dimension edit never turns a sketch into its mirror solution: the solve keeps each corner's side, steps from the old value where the direct solve would flip, and refuses in plain words where only the mirror solves.

**Behaviour.** A signature is read before and after a dimension's value changes: the turn at each joint, each arc's turn and its centre's side of its chord, a point's or a line's side of the line it is dimensioned from, a tangent circle's side, each point's side of a symmetry axis, a loop's signed area, and the sides the review added (S161): a point's side of the line through the two points it is dimensioned from, a curve's end's side on the circle it is held on; the list names the kinds of side kept and is not closed (decision 368). If a non-zero sign changed, the edit is solved again in steps from the old value to the new, each step seeded from the last; if the stepped solve keeps the signs, or changes only a sign its own steps carry continuously through nought (an angle opened past 180 degrees, an arc swept past a half turn; S159, decision 368), it is the result; if it cannot, the edit is refused: "d1 cannot be 2: the new value would flip the sketch over" (the wording the session's, decision 101 c), nothing changed. The same guard runs when a parameter's change drives a dimension. The cost is one pass over the sketch for each dimension edit.

**What today's code does (a.6).** Of 1,386 dimension edits through `SketchEditor.set_dimension_expression`, seven accepted edits flipped although the same edit in 16 steps kept every sign, and seven there-and-back edits did not restore the start; stepping removed all seven forward flips and four of the seven on the way back. Five recipes reproduce it: a triangle taken from 14.88 to 72.70 and back comes back mirrored with no message; a tangent line whose circle's radius goes from 40 to 2; a parallel line whose length goes from 61 to 610; a symmetric pair with one length taken from 20 to 800; a six-line chain with one length cut to a seventh. No flip was found in fillets, two-sides-and-angle triangles or zig-zags near 180 degrees.

**Source.** No Autodesk help page; Autodesk logs each sketch flip as a bug and names "no flipping" as the goal, and where no solution is found Fusion says "Failed to solve. Please try revising dimensions or constraints." (the planner chat's fact table, from an Autodesk University handout its research read; not read by PP1). Confirm row U120. The design came from SolidCraft's B3 and is kept as JJ CAD's own, shown by the measurements above, since no established platform publishes one (b.9).

**Tests.**
- The five recipes as solver cases: each keeps every sign or is refused with the sentence. Each fails first on today's solve (the flips above).
- The triangle there and back restores its start. Fails first today.
- An edit whose only solution is the mirror is refused, the sketch unchanged. Seen failing with the guard stubbed out.
- A timing test: the signature on the 8,000-segment import adds less than its tier's bound to a dimension edit (the faster of two timings).
- ROADMAP's case E is kept as it runs today (zero and negative values refused before the solve), not as a failing-first test.

**Hands-on.** `p25c1` step 13.

**Depends on.** E6a.

### E11. The Job class, the STEP import on it (route F)

**ITEM E11:** Heavy work runs as a Job in a worker process with one JSON message contract (start, progress, cancel, done); the STEP import is its first user, with a progress readout and a working Cancel while the window keeps answering.

**Behaviour.** `jjcad.core.jobs.Job`: an id, a kind, a state, a progress figure with its message (or none where the work gives none), a result or an error object. The worker is a subprocess (`python -m jjcad --job <kind> ...`) that writes JSON lines (`progress`, `done`, `error`); a cancel ends it within a second and leaves the design unchanged; a worker that dies gives `job.worker_crashed`. Commands `jobs.list` and `jobs.cancel`. The STEP read reports OCCT's own transfer progress, and says so plainly where a stage gives none. The status bar shows the readout and Cancel (Confirm row U125). Architecture rule 12 binds once this passes.

**Source.** CLAUDE.md's rule 12 and decision 189's group. Fusion's own display of an import's progress was not read (U125). Not a parity claim.

**Tests.**
- A STEP import on the Job class reports progress, cancels within a second and leaves the design unchanged. Fails first: no progress today.
- The window answers a ViewCube click within one second while an import runs, by real input (ROADMAP's pass criterion). Seen failing with the read stubbed onto the UI thread.
- A worker killed part way gives a clean error object. Fails first.
- The message contract, against a stand-in worker. Fails first.

**Hands-on.** `p25c1` step 5.

**Depends on.** E5a, E6a.

### E12. The add-on manifest (route B)

**ITEM E12:** An add-on's manifest is checked at load (API range, licence against run mode, permissions with reasons, commands); a third-party add-on may import only `jjcad.api`; a saved feature records its owner, and a file whose add-on is missing opens with a placeholder.

**Behaviour.** `addon.json`: id, version, API version range, type, entry point, declared permissions each with its reason, bundled wheels, `license` (an SPDX expression), `run_mode` (`in_process` only for permissive or LGPL code, `external` for GPL and AGPL tools: decisions 237 and 196), `commands` (each with its help record). An add-on with no `addon.json` loads as before with a deprecation warning, its imports checked, and is refused from API 2 (decision 370; architecture rule 7). At load: a range outside the running API, a run mode that contradicts the licence, a command whose class is not declared, or an import of `jjcad` other than `jjcad.api` (decision 122; the add-on's source is read before it is imported) refuses the add-on with its sentence. Every saved feature records its owner add-on and version (schema 12, `migrate_v11_to_v12`, the sample written before the bump); a feature whose type is unknown opens as a placeholder that names the add-on it needs, is skipped by regeneration and is saved back unchanged, where today the whole open fails (a.3). The built-in plug-ins' direct imports (a.3: 135 from `jjcad.core` in the sketch plug-in) are moved to the API where cheap and the rest listed in `docs/kb/04-plugin-api.md` (rule 2).

**Source.** Fusion's manifest: id "is not used and can be left empty"; version "can be any string" (`FA/WritingDebugging_UM.htm`); FreeCAD's `package.xml`: license "SPDX short identifier of the license(s) for this package", `freecadmin` "The minimum version of FreeCAD required". Labelled: better than Fusion (decision 290).

**Tests.**
- A manifest whose API range excludes the running major is refused with its sentence; one whose `run_mode` contradicts its `license` is refused. Fail first: no manifest is read.
- A third-party add-on that imports `jjcad.ui` is refused at load. Fails first today.
- A file saved with an unknown feature type opens with a placeholder and saves it back unchanged; the migration test opens the older sample. Fails first today (the open fails).

**Depends on.** E1a, E4, E6a. Not a UI item beyond the placeholder's row (the screen gate).

### E24. Nothing in the design is left out of the save (route B)

**ITEM E24:** A test fails when the document model, a feature or a sketch entity gains a field that the save does not write or the open does not read back, and a saved, reopened design equals the one saved for every feature and entity kind.

**E24. Nothing in the design is left out of the save.** Added 2026-11-19 (decision 356). Outcome: (a) a test reads the model's own fields (the document, each feature type, each sketch entity, constraint and dimension kind) and fails for a field that `fileformat.save` does not write or the open does not read back, unless the field is on a short list with its reason (a cache, a value made again on open); (b) for every feature and entity kind the registry holds, a design made with it, saved and reopened has the state dump of the one saved. A field found missing is fixed here with a schema version and its migration (architecture rule 6). Failing test first: (a) seen failing on a field added to a made entity and not written. Guard that still holds: the save's safe replace (E20) and its tests unchanged; no file of Dwayne's is written (invariant 7).

### E25. The model checks itself (route B)

**ITEM E25:** `Sketch.check()` and `Document.check()` say in plain words what is wrong inside a design, and are called when a design is opened, after every step of the property and deep tests, and after each commit under a switch.

**E25. The model checks itself.** Added 2026-11-19 (decision 358; option 1 of `docs/research/core-assertions.md`). Outcome: the two checks return a list of plain sentences (a reference that names nothing, an id at or over its counter, a number that is not finite, a constraint or a dimension with the wrong count of members, a feature with no body where it makes one); the open calls them after its migrations and refuses a design that fails with a coded error and its sentences, the design's file left as it was; the property tests and the deep steps call them after every step; a switch calls them after each commit, off in the user's session until its cost at 50 and 400 entities is measured and reported to the planner chat. `tools/assert_count.py`'s figures before and after go in the report. Failing test first: each sentence seen on a made design that breaks its rule; an opened file with a number that is not finite seen accepted today. Guard that still holds: a design that opened before this item still opens, or the session stops for the planner chat with the file's fault named.

Amended 2026-11-20 (decision 365): no place or size in a sketch past 1e8 mm from its origin: `Sketch.check()` says so, and a command that would make one is refused before anything changes, with its own code and a sentence naming the limit; E23's walk run again whole afterwards, the circles and arcs 1e9 mm out refused up front.

### E13. Autosave and recovery (route F)

**ITEM E13:** Recovery copies are written on a timer and the previous file's copy on each save, all in JJ CAD's own folder; after a crash the next launch offers them, and an unrecovered copy stays until opened and saved, or deleted (decisions 197 and 296).

**Behaviour.** A timer of 5 minutes by default, a preference (Confirm row U121), that runs only while a design has unsaved changes and waits while a command's dialog is open; a recovery copy is the design without its body cache, written to a temporary name and then renamed, in `<data folder>\recovery`; nothing is written beside a design file. On each save the file's previous version is kept in `<data folder>\backup`, a few for each design. Recover Documents on the File menu lists the copies with Open and Delete; a copy opened and saved becomes the design; after a crash the next launch offers the list (Confirm row U122). Don't Save removes that design's copy, as the user chose; a copy left by a crash is kept across later normal closes (decision 296). The crash report names the recovery file, and a native crash now writes one (`faulthandler`; a.3). The hands-on driver and the tests run on data folders of their own, so no prompt meets them: checked first.

**Source.** Autodesk: "Backups will happen every 5 minutes by default (although this interval can be changed in Autodesk Fusion preferences)."; "an autosave will not commence when there is an Extrude command dialog box open." (support, "How to find recovery files in Fusion"); "In the Application bar, click File > Recover Documents."; Open: "The recovered design opens in a document tab."; Delete: "The recovery file is removed from the cache." (`https://help.autodesk.com/cloudhelp/ENU/Fusion-Designs/files/ASM-RECOVER-DESIGN.htm`); "Hitting "Don't save" by default removes any auto-saved file backups." (support, "Unable to find a recovery or backup file ..."); the February 2026 notes: "Improved reliability of crash recovery files, resolving an issue where some recovered designs could fail to open after a crash." **For the planner chat (S13):** Autodesk's support article "Autosave or Recovery File is not being created in Fusion" says "Closing the application without saving a design will automatically remove any existing recovery file.", which bears on decision 296's evidence; the item is specified to decision 296 as it stands. Superseded 2026-11-14 (decision 300): decision 296 stands, its reason corrected. Autodesk's own words do say a copy is removed at a normal close, but of the design being closed without saving ("Closing the design without saving will automatically remove the existing recovery file", an Autodesk support article and the same list in an Autodesk staff forum reply, read by the planner chat as a search result), which this item builds as "Don't Save removes that design's copy". No Autodesk source says a crash's unrecovered copy of another design is removed at a later normal close, and Autodesk's Recover Documents page gives Open and Delete as the ways a copy leaves. It stays a Confirm row (U122).

**Tests.**
- An app killed after an edit is followed, at the next launch, by the recovery list, and Open gives the edit back, by real input. Fails first: no recovery.
- A save keeps the previous file's copy in JJ CAD's folder and leaves nothing new beside the design. Fails first.
- A crash's copy survives a later normal close. Fails first.
- A worker killed while a copy is written leaves the earlier copy readable. Seen failing with the rename stubbed to a direct write.
- The timer writes nothing while the design is unchanged. Seen failing with the check stubbed out.

**Hands-on.** `p25c1` step 9.

**Depends on.** E4, E6a.

### E19. An opened STEP model saved as a design; the opened file's unit (route F)

**ITEM E19:** An opened STEP model saves as a `.jjcad` design with what is made on it, its bodies kept as the design's base bodies; a design made by opening a STEP, DXF or SVG file takes the file's own unit when the file states one.

**Behaviour.** Base bodies are saved as members of their own (`base/<id>.brep`) with a record in the history (their ids from E2, their source, their labels); they are the truth for bodies no feature makes, read back on open, apart from the per-body cache, which File > Open never reads (a.3). Schema 13 with its migration and an older sample. Save on an opened STEP asks for a name and saves a design in place of refusing; the title drops "(view only)". A STEP file with several bodies gives one base group holding them all (Confirm row U123). The unit (decision 298): the STEP worker reports the file's own unit, where today it reports the unit it converted to; a DXF's `$INSUNITS` and an SVG's stated unit do the same (Confirm row U124); a file that states none, or a unit JJ CAD does not offer, takes the default unit for new designs; the geometry keeps its true size either way.

**Source.** P61: "Autodesk Fusion will automatically convert your .stp or .step file into a native Fusion format." and "After importing, the converted file behaves like a regular Fusion file." (Autodesk's blog on importing STEP files, the backlog's row; not read by PP1); "A base feature has a place in the timeline like other features, but a base feature's contents are not parametric." (`FA/CustomFeatures_UM.htm`). P63: decision 298 (an Autodesk employee, forum m-p/5873177, read by the research chat as an excerpt). SolidWorks offers both units by name: "File specified unit. Uses the unit of the imported file." (`SU/t_reading_step_iges_acis_sw.htm`).

**Tests.**
- A STEP file opened, a sketch made on its face, saved, reopened with the STEP file gone: the model and the sketch are both back (ROADMAP's test). Fails first today (Save is refused).
- An inch STEP file opens as an inch design at true size; an inch DXF likewise; a DXF with no unit takes the default unit. Fail first today (millimetres).
- An older file opens through the migration.
- A face's name on a base body is the same after save and reload. Seen failing with the members' order stubbed.

**Hands-on.** `p25c1` step 12.

**Depends on.** E2, E5a, E11.

### E22. A sketch that can be solved is solved (route F)

**ITEM E22:** A sketch whose constraints can all be met is solved, not refused, when a solve starts at a singular point, and no edit the editor accepts leaves a sketch its own read-back refuses; the two tangent cases of S118 are its first tests.

**E22. A sketch that can be solved is solved.** Added 2026-11-19 (decision 351). Outcome: (a) after a solve that fails, the backend tries again by a path the builder chooses and shows sound (another start, or PlaneGCS's other algorithms, which the backend does not use today), and takes a result only when every equation is met within the solver's tolerance, so a wrong answer is never shown as solved; S118 (a)'s case, a Tangent at ends that only touch with a dimension pulling the touching end straight out along the radius, then solves with the line grazing the arc; what a failed solve costs is measured before and after at 50 and 400 entities, the faster of two, the figures printed. (b) No edit the editor accepts leaves a sketch that its own read-back from the saved parameters refuses: S118 (b)'s case, a spline's end that only touches a line or an arc with its Tangent kept after a Delete Coincident, either holds the Tangent or refuses the edit with a coded reason and its fix. Before (b) is built, what Fusion does with that Tangent, and with (a)'s case, is read in Autodesk's own words; a point no source settles is a Confirm row and stops for the planner chat (decision 101). Failing test first: (a)'s case, seen refused today; (b)'s case, seen leaving a sketch the read-back refuses today. Guard that still holds: the commit's safety net and the read-back stay as they are; the deep random and property steps pass whole after the change (decision 333); no tolerance is loosened to make a case pass.

Amended 2026-11-19 (decision 353): the item's reason is decision 351's alone, with no claim about Fusion; (a)'s second try is the other PlaneGCS algorithms in turn from the same start, taken on `Success` only, a moved start only if they do not solve the failing test; (b) is a Confirm row built to the least mechanism, and the session does not stop for Dwayne on it.

### E26. An accepted Offset leaves a sketch that solves (route F)

**ITEM E26:** The sketch Offset fault of queue row Q22 is found at its root and fixed: an Offset the editor accepts leaves a working copy that solves, after a save and a reload as before one, or the edit is refused with a coded reason and its fix.

**E26. An accepted Offset leaves a sketch that solves.** Added 2026-11-25 (decision 393). Outcome: root cause first, stated in an S-entry before any fix. The failing example is S185's: the 16 steps in `.gate/nightly/20261124-194044-property.txt` (git-ignored, on the PC), whose last is an Offset (5 mm, the other side) of a line of a filleted, part fixed rectangle after a save and a reload; the edit is accepted and the working copy's solve reads 'failed' ("d4 (5 mm) conflicts with the Coincident constraints ..."), the same on `7faa81c` and `9bb1fe1`. Those steps become a fixed test, seen failing on the session's own tree before anything is changed. No cause is assumed: whether the fault is in what Offset writes, in what the reload reads back or in where the solve starts is shown by the evidence (decision 336's investigators if one pass does not find it). What Fusion's Offset does with a fixed or constrained source is read in Autodesk's own words before the fix; a point no source settles is a Confirm row built to the least mechanism, and the session does not stop for Dwayne on it. The fix either leaves a sketch that solves or refuses the edit with a coded reason and its fix (E6b's form); it loosens no tolerance and narrows no generator of the property test. If E22's change alone makes the example pass, the root cause is still stated and the fixed test kept.

**Tests.** The fixed test above, failing first. The deep property and random steps pass whole after the change (decision 333). E22's rule holds: no edit the editor accepts leaves a sketch its own read-back refuses.

**Depends on.** E22.

### E27. A refused constraint leaves the sketch as it was (route B)

**ITEM E27:** A constraint the solver refuses leaves the working copy exactly as it was, so the proposals after it in a batch are judged on their own; and the refusal, Delete Coincident's sentence and the closed arc's sentence each say what happened in plain words with no id.

**E27. A refused constraint leaves the sketch as it was.** Added 2026-11-26 (decision 401). (a) S193 (n2), older than E22: when `add_constraint` re-raises the solver's error for a new Tangent between curves that never met, the working copy still holds the new constraint, and `sketch.constraint.apply` without `all_or_nothing` then refuses every later proposal of its batch. Outcome: the snapshot is put back before the raise, on every path by which `add_constraint` can refuse (found by reading them all, not this one alone); after a refusal the working copy equals the one before it, entity for entity and constraint for constraint, and a batch's later proposals are taken or refused each on its own. (b) S193 (n3): that refusal shows the solver's sentence with its id in it ('K5: a line and a spline ...'); it reads in plain words, names the two curves as the user sees them and says what to do, in E6b's form (a code, a sentence, a fix). (c) The wording PP34 put to the planner chat, each sentence made exact and kept short: Delete Coincident's sentence where a touching Tangent holds the ends (S189 (5)); the refusal of an edit that would part them (S191, S192); a closed arc whose ends meet is not called a "collapse ... to nothing" (S190 (2)): it says the arc would close into a full circle. No behaviour of E22 changes; no tolerance moves. The wording is the session's under the plain-words rule (an S-entry lists each sentence before and after).

**Tests.** A batch of three proposals whose second is the refused Tangent: the first and third are applied, the second refused, and the working copy holds no trace of it; fails today (the third is refused). Each other refusing path of `add_constraint`: the working copy compared whole before and after. Each sentence read as text and on the status bar's pixels where it is shown there. Each seen failing first.

**Depends on.** E22.

### E14. The sketch's two costs (route B)

**ITEM E14:** A 10 x 10 pattern of a rectangle solves and diagnoses within its tier's budget with its copies coloured truly, and a large free outline's diagnosis is bounded: above a measured size it is deferred with a plain message and run on demand.

**Behaviour.** The audit's answer to ROADMAP's question is that the per-piece split does not lift departure 43's cap: a pattern is one piece (a.4). The item's spike measures the path that can: the seed solved and diagnosed alone and the copies placed from it, since a copy has no freedom of its own, so the copies cost no equations and take the seed's colour; if it holds on every pattern case, departure 43's cap is lifted and the departure list says so, else the cap stands with the figure. The probe's 50 ms budget is checked inside a diagnosis, not only between them (it runs 475 to 485 ms today). The large free piece: the spike finds the equation count above which a diagnosis passes its bound; above it the diagnosis is deferred, the status bar says so in one sentence and offers to count the degrees of freedom on demand (decision 189: planegcs 0.9.6 kept, no private wheel).

**Source.** Decisions 38, 104 and 189; S115. Not a Fusion behaviour (a cost).

**Tests.**
- The 10 x 10 pattern of a four-line rectangle solves and diagnoses within its tier's budget (the faster of two timings, the figure printed). Fails first today (2.06 s against the circle's 250 ms tier).
- On a constrained seed no copy is coloured free. Fails first today (all 396).
- A 2,000-segment free outline's diagnosis ends within the bound or is deferred with its message. Fails first today (47 s in S115; not re-measured by PP1).

**Hands-on.** `p25c1` step 7.

**Depends on.** E6a.

Amended 2026-11-18 (decision 349): a third cost: one typed step's cost at 50, 100, 200 and 400 entities, with and without the window, its growth explained root cause first and bounded where the command mechanism is the cause; the solve's own share reported to the planner chat with options.

Amended 2026-11-19 (decision 350): a fourth cost: a parameter change's cost at 50, 100, 200 and 400 entities, and a cheaper check than the full diagnosis only where it is shown sound (the full diagnosis's count on every case of the deep property step and of its own test); else the figure stands and is reported.

Amended 2026-11-23 (decision 372): a fifth cost: a dimension edit on a sketch that holds an 8,000-segment import (about 15 s today; E10's report), measured, its growth explained root cause first and bounded where our own code is the cause, the solver's own share reported to the planner chat with options; what lifts E10's stepped-edit timing in the full gate alone (S172), found or reported with what was tried; and `Document.check`'s cost at 8,000 segments, for the planner chat's decision on decision 358's switch.

Amended 2026-11-27 (decisions 444 and 445): a probe that did not finish never shows a settled reading (its entities never shown fixed; the status bar's one sentence and "Count them"), one test seen failing first on a budget too small to finish; fixed geometry that nothing else names makes no equations (S203 (4)'s 1.1 s), measured before and after and held to the full form; departure 43's cap stands (decision 443).

### E14b. Structural edits beside a large import (route B)

**ITEM E14b:** Every structural edit through `SketchEditor.commit` beside a large import costs the window's thread no more than the pieces it touches, the commit's safety net still proves the whole params solve, and the uncounted sentence names several pieces truly.

**Behaviour.** (Decisions 515, 516, 522 and 524, word for word where quoted.) "Every structural edit through SketchEditor.commit beside a large import (the 16 callers at 219b165) costs the window's thread no more than the pieces it touches. The root-cause step times, before the change and each the faster of two timings, the add, a delete, Toggle Driving, a Fix and a drag's end beside the 8,000-segment import. The commit safety net (decision 52) still proves that the whole params solve again: a piece is skipped only when its params are unchanged since its last proven solve, with a test that a change which breaks an untouched piece's solve is still refused." Root cause first (S223 (1): 9.1 s for one added constraint beside the 8,000-segment import, over repeated loads of the import's equations, the region split, the state's keys and the reach check; S227 (4): a new dimension's add makes one whole-sketch solve before its commit and three or four in and after it), then the piece-by-piece path the dimension edit already has (decisions 372 and 445 (a)), so a piece the change does not touch is not loaded again and keeps its freedoms, redundancy and colours. "Also time, the faster of two, a dimension's value edit that a 2,000-segment piece cannot meet; past 2 s on the window's thread, the failed piece is diagnosed in a worker with the bar's words and Cancel, test first, with a test that reaches settle's failed quick solve past the bound." "The uncounted sentence names the pieces as they are: one piece reads 'a piece of N curves'; several read 'K pieces of N curves in all'. A test seen failing first on two separate 1,001-curve pieces." `NAMING_BUDGET_S` is defined once, in `judgement.py`, and `editor.py` names that copy. Ways through (516): (a) the cure lands in `commit` itself, all callers at once, one parametrized test; (b) if the root cause shows the callers differ, E14b keeps the add and the dimension, and E14c, right after it, takes the rest with its own figures. A figure still past 2 s on the window's thread after the change comes back to the planner chat with its profile (decision 481's close-out line).

**Source.** Decisions 515, 516, 522 and 524; S223 (1), S227 (4), S228 (2); `hamilton-log-2026-11-29.md` sections 2 and 3. Not a Fusion behaviour: a hold of the window below Fusion's (decision 290).

**Tests.**
- Each of the add, a delete, Toggle Driving, a Fix and a drag's end beside the 8,000-segment import, parametrized over the callers: the window's thread loads only the touched pieces. Fails first today (every piece is loaded again).
- A change that breaks an untouched piece's solve is still refused by the commit's safety net. Seen failing with the skip stubbed to skip every piece.
- A dimension's value a 2,000-segment piece cannot meet: past 2 s, the diagnosis runs in a worker with the bar's words and Cancel; a test reaches settle's failed quick solve past the bound. Fails first today (diagnosed on the window's thread).
- Two separate 1,001-curve pieces read "2 pieces of 2,002 curves in all"; one reads "a piece of 1,001 curves". Fails first today ("a piece of 2,002 curves").
- The figures before and after, beside the 8,000-segment import and on a small sketch, each the faster of two timings, in the report.

**Hands-on.** `p25c1` step 16's views read again where the sentence's words change.

**Depends on.** E14.

Amended 2026-11-30 (decisions 533, 534 and 541): E14b passes with three routes moved: the whole-sketch passes and the value set beside the import to E14c; `relocate.settle`'s failed held solve past the bound to E14d; Change Parameters to E14e.

### M-R13. item-check: the item's lenses in parallel, verified (route B)

**ITEM M-R13:** `item-check` runs the `reviewer` and `hamilton` lenses in parallel as typed agents, sends each FAIL, FLAG, blocker or major to a typed read-only verifier (at most 3), merges one table by script, and `items.py pass` refuses an item whose check is missing, has a lens not checked, or holds a Hamilton FAIL not fixed or decided.

**Behaviour.** Decisions 535 and 537 bind word for word (in `docs/status/phase-2-5-decisions.md`), with decision 427 (a) and (b) and decision 428's guardrails 2, 4 and 5. In short: the merge is the script's, not an agent's; "a verifier never drops a FAIL from the `hamilton` lens"; every agent started is typed, with a file that binds read-only tools and a type `checker_guard.py` holds (a new `verifier` file joins `CHECKERS` with a test seen failing first and an M-entry naming decisions 433 and 435); the merged table and each lens's state go to `.gate/review/<id>-check.json`; `--sequential` names the sequential trial's two verdicts instead; the item routine calls `item-check` in place of the reviewer then the `hamilton` subagent; decision 323's further round on a blocker's fix is an `item-check` run on the fix; the effort each lens and verifier ran at is shown, and where `agent()` cannot set it, `item-check` runs only in a session whose own effort is xhigh. M-R13 also adds decision 537's line as the first line of `docs/prompt-template.md`: "Dwayne: I opt in to the Workflow tool in this session for item-check and fault-hunt.", with a test that a made prompt opens with it and a `tools/lint_prompt.py` check. Decision 537's line is each made prompt's first line and the `[From:` header its second: `tools/lint_prompt.py` (its header rows and `body_digest`, which then leaves out the first two lines), `tools/make_prompt.py`'s digest and `tools/session_start.py`'s `header()` read the header there, each held by a test seen failing first, with an M-entry; a made prompt whose first line is not decision 537's line fails lint. Each item's swarm usage is in the report (decision 428's guardrail 5). Without the opt-in, the item routine runs the sequential trial and the report says so; nobody waits for Dwayne.

**Source.** Decisions 427, 428, 432 (c), 433, 435, 474, 525 (a), 535, 537, 541 (g); S228 (3), S229; `hamilton-log-2026-11-29.md` section 8 (K5 to K9). Not a Fusion behaviour.

**Tests.**
- On E14b's final code, a stubbed `hamilton` lens returning one FAIL and a stubbed verifier disproving it: the FAIL stands and `items.py pass`, on a scratch copy of the records holding a test item in progress, refuses (E14b has passed earlier in this session). Seen failing with the drop allowed. `cmd_pass`'s refusal seen failing with it stubbed out.
- A lens stubbed to return nothing reads "not checked" and the pass is refused. Seen failing with the check stubbed out.
- The agent cap holds; a verifier's Write and its `python tools/gate.py quick` are both refused, as in S229 (3).
- A made prompt opens with decision 537's line and its header on line 2; `lint_prompt.py` fails a prompt without the line; `session_start.py` reads the header on line 2.

**Hands-on.** None (no window change).

**Depends on.** Decision 432 (b)'s dry run (S229).

### M-R14. fault-hunt: three investigators on one fault (route B)

**ITEM M-R14:** When a fault survives one root-cause pass, `fault-hunt` runs three typed read-only investigators, on Fable 5.2 where the agent file can name it, each owning one named cause and returning 15 lines or fewer; a fault that survives it stops the session at that item's last commit for a Hamilton helper's root cause.

**Behaviour.** Decisions 535 and 540 (a) bind word for word, with decision 427 (c) and decision 336. The session decides and fixes, test first. The investigators run as a new `investigator` agent file (model `claude-fable-5-2`, read-only tools as `hamilton`'s file has them), added to `checker_guard.py`'s `CHECKERS` as decision 535 sets for `verifier`, with a test seen failing first and an M-entry naming decisions 433, 435 and 540; the run record names `claude-fable-5-2` for each investigator, read by a test. Where the run record names another model, decision 540 (b) applies (decision 541 (f)).

**Source.** Decisions 336, 427 (c), 433, 435, 529, 535, 540, 541 (f); the swarm doc's S1-b; `hamilton-log-2026-11-29.md` section 8 (K10). Not a Fusion behaviour.

**Tests.**
- The trial on run 1152's fault: "The investigators read the code only at `ac9d6bb` (`git show ac9d6bb:<path>`) and the failed log saved under `.gate/` beforehand. `docs/status`, `docs/progress` and history after `ac9d6bb` are off their list. The trial passes when the merged verdict names the cause on record and fails otherwise. If the reading cannot be fenced, the report says the trial shows the mechanics (three investigators, 15 lines, the cap) and not the diagnosis."
- An investigator returning nothing reads "not checked". Seen failing with the check stubbed out.
- An investigator's Write is refused.

**Hands-on.** None.

**Depends on.** M-R13.

### E14d. Moves and scales past the bound off the window's thread (route B)

**ITEM E14d:** A Move of any type (Translate, Point to Point, Point to Position, Free Move, Rotate) or a Scale never solves or diagnoses a piece past `COUNT_LIMIT` on the window's thread: held pieces under the bound solve alone at once, and a relocation whose held pieces include one past it runs whole in the `sketch.judge` worker with the bar and Cancel.

**Behaviour.** Decisions 534 and 541 (d) bind word for word. Root cause first: the relocate path is profiled under decision 539's 10-minute cap (PP45's one timing, 17,852,334.7 ms, no profile, `.gate/pp45-relocate.log`, is where it starts; the "before" figure is the capped run's lower bound, "more than 600 s", with the profile of the part that ran, decision 541 (d)). The root cause also finds why the failed held solve past the bound takes about five hours at 2,000 segments, and bounds it where our own code is the cause (the solver's own share reported with options, decision 372's practice). The worker's own time for that relocation, the faster of two under decision 539's 40-minute limit (past it, a lower bound with the profile of the part that ran), is in the report. A worker time past that limit comes back to the planner chat with its profile, and the item does not pass until the planner chat has read it (a bar that runs for hours is below Fusion, decision 290). Where no piece holding the selection is past the bound, `settle`, `fits()` and `seat_dragged` solve only the pieces holding it; where one is, the operation, its held selection and its rounds of dropped constraints run in the worker with the bar's words and Cancel as decisions 481 and 524 (c) set them; the answer in the same words as within the bound; Cancel leaves the sketch as it was. The interactive drag's per-move solve is E14c's. U143's question gains decision 534's words; the wait is labelled a departure on U143. P100's rows 2 and 3 and the relocation part of decision 523's row 1 close with this item.

**Source.** Decisions 481, 523, 524 (c), 534, 539, 541; S215 (2), S230 (5) (c), S234; P100. Not a Fusion behaviour beyond U143: a hold of the window below Fusion's (decision 290).

**Tests.**
- Beside a free outline past the bound, one case each: a translate held short (`fits()` and `seat_dragged`), a Rotate whose dropped rounds reach the outline, and a Scale, each counted with no solve or diagnosis of the outline on the calling thread. Fails first today.
- A Move whose held pieces include the outline is judged in the worker and named as within the bound; Cancel leaves the sketch unchanged.
- The window answers input while the relocation is judged (rendered pixels, real input, invariant 4).
- The figures before (the lower bound) and after, each the faster of two, the worker's own time beside the 8,000-segment import included, in the report; a figure past 1 s on the window's thread comes back with its profile; a worker time past decision 539's limit comes back to the planner chat with its profile, and the item does not pass until the planner chat has read it.

**Hands-on.** A `p25c1` step for the Move's bar and Cancel, its views read.

**Depends on.** E14b.

### E14c. Edits and drags beside a large import, piece by piece (route F)

**ITEM E14c:** Every edit, dimension value set and drag beside a large import costs the window's thread no more than the pieces it touches and the whole-sketch checks that guard it (decision 52's read-back and each piece's content key), the transaction's change record proved equal to the whole form's.

**Behaviour.** Decisions 533 and 541 (c) bind word for word. Each whole-sketch pass S230 (5) (a) names (the region split, the reach check, `Sketch.from_params` beyond the safety net's one read-back, the edges' names, `_split`, `find_loops`) is made for the touched pieces only, or its figure (the faster of two) and its profile come back to the planner chat; the safety net's read-back and `_proof_key` stay whole, each timed and reported, neither counted as a pass; `state.entity_keys` is made for the touched pieces only where the equality test holds. A drag solves only the dragged piece (its first move 7.2 s and its end loading a free import once, S230 (5) (b), S231 (3); a drag with its end 9,401.7 ms, PP45); `_seat_again`'s whole-sketch load after an offset copy moved goes (S232 (4) (c)); a dimension's value set beside the import, inside (2,447.6 ms) and outside the sketch (2,613.4 ms), is in scope. The value set's own whole-sketch passes (the flip guard's sides' `signature`, twice 0.45 s, and the editor's reload on the history event, 0.42 s; S234 (6) (c)) join S230 (5) (a)'s list: each is made for the touched pieces only, or its figure and its profile come back. Root cause first.

**Source.** Decisions 52, 481, 515, 533, 539, 541; S230 (5) (a) and (b), S231 (3), S232 (4) (c), S234; Nielsen Norman Group, "Response Times: The 3 Important Limits" (0.1 s, 1 s). Not a Fusion behaviour: a hold of the window below Fusion's (decision 290).

**Tests.**
- The named passes counted per call, for each of the add, a delete, Toggle Driving, a Fix, a dimension's value set, a drag's first move and its end beside the 8,000-segment import, fixed and free. Fails first today.
- The transaction's `Changed` (added, removed, modified) and the untouched pieces' edge names and region keys equal those of the whole form, kept as the full form to check against as `PLACE_COPIES = False` keeps the pattern's, for each of the four edits, a dimension's value set inside and outside the sketch, and a drag's end; seen failing with one untouched member's change left out of the cure.
- An offset copy's move beside the import loads no other piece.
- The figures before and after, each the faster of two, beside the 8,000-segment import and on the small sketch alone, in the report; an edit past 1 s or a drag's move past 0.1 s on the window's thread comes back with its profile, and the item may pass with it once it and its profile are in the report.

**Hands-on.** None: a cost item, held by its counted passes and its figures.

**Depends on.** E14b, E14d.

### E14e. Change Parameters past the bound off the window's thread (route F)

**ITEM E14e:** A Change Parameters or any parameter command whose new value a sketch's piece past `COUNT_LIMIT` cannot meet never solves or diagnoses that piece on the window's thread; its refusal is in the regeneration's own words, and Cancel leaves the value and the design as they were.

**Behaviour.** Decision 541 (b) binds word for word. Root cause first; S234 (2)'s way through is judged first: the window's look before `parameters.set` finds each sketch whose dimension values would change in a piece past the bound, the worker solves those pieces (`judgement.judge`, kind "value"), and the answer is given to that sketch feature for the one regeneration that follows, which reads a given piece's result in place of solving it; a given result is used only by the regeneration it was made for and only while the piece's content key matches. A user parameter moving dimensions in several sketches is covered. U143's question gains "and Change Parameters"; the wait is labelled a departure on U143.

**Source.** Decisions 481, 524 (c), 534, 539, 540, 541; S234 (2), S236 (1). Not a Fusion behaviour beyond U143 (decision 290).

**Tests.**
- Change Parameters on a dimension's row, a value a 2,000-segment piece cannot meet: no solve or diagnosis of that piece on the calling thread (counted); the refusal in the regeneration's own words; the window answers input while it is judged (rendered pixels, real input, invariant 4); Cancel leaves the value and the design unchanged. Fails first today.
- A user parameter moving two sketches' dimensions, one piece past the bound.
- A regeneration with no given result, or with one whose content key no longer matches, solves as today. Seen failing with the key check stubbed out. Where S234 (2)'s way is taken; if the root cause shows another way, its own test that a regeneration the judged command did not prompt solves as today, seen failing first, with the way's reason in an S-entry.
- The figures before (PP45's 249,702.0 ms) and after, each the faster of two, in the report; a figure past 1 s on the window's thread comes back with its profile.

**Hands-on.** A `p25c1` step for Change Parameters' bar and Cancel, its views read.

**Depends on.** E14b, E14c.

### M-R15. A change never judges itself (route B)

**ITEM M-R15:** An item whose diff touches a checker file passes only on gates and checks run with those files as they stood at the item's base commit; `items.py pass` refuses otherwise. A changed file that acts only from a session's start (`.claude/settings.json`'s start-only keys, a new hook) has its effect shown in the next fresh session and recorded there; that showing is not the item's pass.

**Behaviour.** The checker files (Mr. Hamilton's H6 list): `.claude/agents/`, `.claude/workflows/`, `.claude/skills/item-done/`, `.claude/settings.json`, `tools/hooks/`, `tools/item_check.py`, `tools/items.py`, `tools/gate*.py`, `tools/gate_smoke.txt`, `tools/mutate_lines.py`, `tools/nightly.py`, `tools/verify_report.py`; and (Mr. Hamilton's B5) `tools/static_checks.py`, `tools/static_baseline.json`, `tools/fault_hunt.py`, `tools/line_hits.py`, `tests/conftest.py`, and `pyproject.toml`'s `[tool.ruff*]`, `[tool.importlinter*]`, `[tool.pyright]` and `[tool.pytest.ini_options]` tables. `.github/workflows/tests.yml` cannot run at its base on the runner: an item that changes it is named in its planner file first, and its report sets the old and new job steps side by side. The item's base commit is recorded at `items.py start`. How the base files are run is the builder's design, with an S-entry: no extra git worktree (invariant 6), nothing in the invariants or the hooks' refusals weakened (invariant 10). M-R15 is built first and holds for every later item of its session; its own pass is judged by the files at its own base.

**Source.** Decisions 548, 549, 553 (a); `method-plan-2026-12-02.md` P8 and revision 2; `hamilton-log-2026-12-03.md` section 1, B4 and B5; `hamilton-log-2026-12-02.md` section 2, H6 (Anthropic quoted there: "if a change can modify the check that judges it, the check is broken"). Not a Fusion behaviour.

**Tests.**
- `items.py pass`, on a scratch copy of the records holding a test item whose diff changes a stubbed agent file, refuses when the item's checks ran with the changed file, and passes when they ran with the base file. Seen failing with the refusal stubbed out.
- A test item whose checks ran in a later session with the changed file is refused. Seen failing with that refusal stubbed out.
- Each listed path is held by the check: a test over the list, seen failing with one path left out.

**Hands-on.** None.

**Depends on.** E14e.

### M-R20. The gate's own modules judged at the base (route B)

**ITEM M-R20:** When the gate judges an item at its base, the gate's modules it loads from the working tree run from the base copy while the item's tests of them run the item's code; `idle_input.py` joins M-R15's list; `verify_report.py` reads each pass's trace.

**Behaviour.** (a) The modules: `tools/gate_reach.py`, `tools/gate_durations.py`, `tools/gate_counts.py`, `tools/static_checks.py`, `tools/idle_input.py`, and any later `tools/gate*.py` the gate loads from the working tree (`gate.py` and `gate_map.py` run from the copy already). When `tools/base_judge.py gate` runs, each acts as the base's version in its judging role (the full gate's reach record, durations, the count check's measure, static checks, the per-test hold; the quick's selection, the start wait and the count comparison already run from the copy), and a test that exercises one of them runs the working tree's version. `items.py pass` takes an item that changes one of these modules only on a gate record whose stamp shows each at the base (`judge.copy`), and refuses one whose gate ran the item's version; `tools/idle_input.py` is read by the full, screen and quick levels (`gate_reads`). `tools/memory_ceiling.py`, `tools/desktop_lock.py` and `tools/spikes/canvas_grab/trace_diag.py` are judged the same way and put on M-R15's list, or the S-entry names each one left off and why. The conftests below `tests/` (S268 (6)) are named in the report for the planner chat. How the two are kept apart is the builder's design, with an S-entry: no extra git worktree (invariant 6), the judged record still of the judged tree, nothing in the invariants or the hooks' refusals weakened (invariant 10). (b) `tools/idle_input.py` is added to M-R15's list. (c) `tools/verify_report.py`, given a report, reads each item the report says passed and fails the claim when its pass trace (`judged.pass_by`) names an `items.py` other than its base's. A passed item that has a `base`, whose diff since it changes `tools/items.py`, and whose entry has no `judged.pass_by`, fails as well where its base's `items.py` writes that trace (`9f018f2` on). M-R20's own diff leaves `gate_reach.py`, `gate_durations.py`, `gate_counts.py`, `static_checks.py` and `idle_input.py` untouched, so M-R15's tool judges it as it stands; `gate.py` and `gate_map.py` may change, since they run from the copy.

**Source.** Decisions 549, 553 (a), 554 (a) and (b); PP51's hand-off note and S265 (5), S267 (7) and (8), S269 (1) and (3) in `docs/status/phase-2-5-decisions.md`; `tools/base_judge.py`'s module notes; `hamilton-log-2026-12-04.md` section 1, P1 to P5. Not a Fusion behaviour.

**Tests.**
- For a test item whose diff changes stubbed `gate_reach.py`, `gate_durations.py` and `idle_input.py`, the gate run by `base_judge.py` loads each base version's pytest plugin (shown by a marker only the base's hook writes) while the item's test of each module, in the same pytest run, runs the item's code; and the quick gate runs the base's `static_checks.py`. Seen failing before the change.
- `items.py pass`, for a test item that changes `gate_reach.py` and one that changes `idle_input.py`, refuses on a plain gate record and passes on one `base_judge.py gate` stamped with the base's copies. Seen failing before the change (today the first is refused on both records and the second passes on both).
- `verify_report.py`, given a fixture pass record whose `judged.pass_by` names a non-base `items.py`, fails that claim; given the base's, passes it; given a passed item that changed `tools/items.py` with no `judged.pass_by`, fails it. Seen failing with the read stubbed out.
- `idle_input.py` is held by M-R15's list test. Seen failing with it left out.

**Hands-on.** None.

**Depends on.** M-R15.

### M-R16. The method's baselines (route B)

**ITEM M-R16:** The figures the method changes are judged against are measured and kept: quick's cut line in `runs.jsonl`, the red runs' failing tests, `gate_reach.py 30`'s replay, the three long gaps' causes, per-agent tokens and wall time, and tokens and allowance per item.

**Behaviour.** (a) Each quick gate's reach notes (the cut line and any fallback line) go into its `runs.jsonl` entry, N and M as numbers where the cut line gives them (test first). (b) From the PC's gate logs, the failing tests of PP37 to PP49's red quick and full runs, and the share that failed in a changed or recently red test (Franklin A's U1; P3's input). (c) `python tools/gate_reach.py 30` run once, its output kept as P4's before. (d) The causes of the three long gaps: PP45's 9.5 h (decision 539), PP47's 7.3 h (the per-test hold while `.gate/dwayne-here` existed), PP49's 2026-12-01 19:24 to 12-02 03:42 ET, read from the transcript and the PC's logs. (e) Per-agent tokens and wall time for each `item-check` lens and verifier, recorded per item from this item on (`tools/usage_report.py`), the data P7 waits for. (f) Decision 551 (c)'s M3: `tokensUsed` and, where the session can read them, the weekly and Fable allowance percentages, at each item's start and pass, and `usage_report.py` split by the item's time window; M4: from the PP30 to PP50 reports' context readings, the items whose span from start to pass is under 23 points. (g) M1's own half: `get_usage`'s fields as returned (`contextWindow`, `autoCompactsAtPercent`, `percentUsed`, `tokensUsed`) at setup and at each item's start, kept raw. The figures go to one tracked file under `docs/testing/` with each figure's command and source; nothing that cannot be read is guessed: it is written "not readable" with the reason.

**Source.** Decisions 549, 551 (c), 553 (b) and (g); `method-plan-2026-12-02.md` revision 2 (H10's measurement item); `hamilton-log-2026-12-02.md` section 2, H3, H4, H5, H10, N1; `franklin-2026-12-03-autocompact-400k.md` section 9 (M1, M3, M4) and `franklin-2026-12-02-method-a-gating.md`, `-c-audit.md`, in the private records repository (its `docs/research/<name>`). Not a Fusion behaviour.

**Tests.**
- A quick gate's `runs.jsonl` entry holds its reach notes: the cut line (N and M as numbers) and any fallback line. Seen failing before the change.
- The per-item usage split gives, for a fixture transcript with two items' windows, each item's tokens and requests apart. Seen failing with the split stubbed out.

**Hands-on.** None.

**Depends on.** M-R15.

### M-R17. Waits logged and told (route B)

**ITEM M-R17:** The gate logs its start wait and every per-test hold, prints one line when their sum passes 20 minutes, and the session tells Dwayne at its next check; the waits themselves are unchanged.

**Behaviour.** Mr. Hamilton's H5 fix text word for word: "The gate logs the start wait and every per-test hold (`waited`, `held`) and prints one line when their sum passes 20 minutes. The session reads that line at its next check and tells Dwayne. The waits themselves are unchanged (invariant 7). PP49's 12-01 19:24 to 12-02 03:42 gap is read from the transcript and the PC's logs before any rule is written for it. The gain reads 'PP47's kind, 7.3 h; PP45's covered by decision 539; PP49's cause unknown'." The trigger is the sum of the start wait and every per-test hold, each timed by the gate's own clock, so a hold that `waited` does not count is counted; a gate's wall time alone is not the trigger. A UI gate already waits while `.gate/dwayne-here` exists (`tests/unit/test_gate.py:211` holds it; the report cites it). PP49's gap comes from M-R16 (d).

**Source.** Decisions 539, 549, 553 (c); `method-plan-2026-12-02.md` P5 and revision 2; `hamilton-log-2026-12-02.md` section 2, H5; `hamilton-log-2026-12-03.md` section 1, B6 and B7. Not a Fusion behaviour.

**Tests.**
- A gate whose per-test holds sum past 20 minutes (the clock injected) logs `held` and prints the line; one under 20 minutes prints none. Seen failing before the change.

**Hands-on.** None.

**Depends on.** M-R16.

### M-R18. The checkers' eval set (route B)

**ITEM M-R18:** An eval set of past faults, each a base commit and a change with the finding it must draw, is run against today's `reviewer` and `hamilton` lenses for a baseline within a token ceiling; a later change to what a checker agent reads or runs at runs it before and after, twice each, and is not taken if it stably catches fewer.

**Behaviour.** Mr. Hamilton's M1 fix text: the set is made from chunk 6b's 14 and Phase 2.5's 3 escaped defects, the five Hamilton FAILs of PP38 to PP49 and `fb87a44`'s stub: the escaped defects as `docs/progress/items.json`'s `findings` hold them (chunk 6b 14, Phase 2.5 3), each case's base commit and change found from its item's commits; the five FAILs from `franklin-2026-12-02-method-c-audit.md` section 5's table (the private records repository) and their sessions' reports. Each case holds its base commit, the change, and the class of finding it must draw. A runner starts the lenses read-only on each case as `item-check` starts them, and records caught or missed with each agent's tokens and wall time. M-R18 first runs a pilot of three cases (one escaped defect, one Hamilton FAIL, `fb87a44`'s stub), each lens's tokens and wall time recorded (M-R16 (e)). The full baseline runs in this session only if the pilot's figure scaled to the whole set stays under 10 points of the weekly allowance for all of this session's eval runs together (where the session cannot read the allowance: 100 million input tokens) and the session's context stays under decision 324's line; otherwise the item passes on the runner, its two tests and the pilot, the projection in the report, and the planner chat places the full run. The baseline run is kept in a tracked file; a run past decision 539's 40 minutes is cut into parts. Each side of a comparison is the set (or the cases the change bears on) run twice. A change is not taken when a case caught in both before-runs is missed in both after-runs. A case caught in one run of two is reported as unstable and not counted either way. The item routine names the set as the check for a change to what a lens or verifier reads, is told or runs at: `.claude/agents/`, `.claude/workflows/`, `tools/item_check.py`, `tools/fault_hunt.py`, the item routine's steps 2b, 3 and 3a, and the effort and model lines of `.claude/settings.json`. The gate tools keep their own proofs (M-R15's base-file gates, P4's replay, P2's record comparison).

**Source.** Decisions 548, 549, 553 (d); `method-plan-2026-12-02.md` revision 2 (M1); `hamilton-log-2026-12-02.md` section 2, M1, H10 (6); `hamilton-log-2026-12-03.md` section 1, B1, B3, B8, L1. Not a Fusion behaviour.

**Tests.**
- The runner scores a case caught only when the lens's table holds a finding of the case's class on the case's lines: a stubbed lens returning an empty table scores missed, one returning the finding scores caught. Seen failing with the scoring stubbed out.
- Every case's base commit and change resolve in the repository (a test over the set).

**Hands-on.** None.

**Depends on.** M-R17.

### M-R19. Model and effort as run; the window pinned (route B)

**ITEM M-R19:** A hook that never blocks records the model and effort each session and agent ran at; `hamilton.md` and `verifier.md` set `effort: xhigh`, run against M-R18's set before and after; `.claude/settings.json` pins the auto-compact window at 1M for every model.

**Behaviour.** Mr. Hamilton's H7 fix text word for word: "A one-run trial first: a SubagentStop hook writes `effort.level` and `agent_type` for a reviewer, a hamilton and a verifier that item-check starts, and the report gives the result. The hook writes to `.gate` only, exits 0 on any fault of its own and is never set to block, with a test that malformed input leaves the next tool call running. PostModelSwitch, and SessionStart's model when it is given, record the model. `hamilton.md` and `verifier.md` set `effort: xhigh`, and CLAUDE.md's Subagents line and SKILL step 2b change to match in the same commit. The claim reads 'records effort and model as run'. It says 'closes the mismatch' only after the trial matches the transcript." `tools/item_check.py`'s `FILE_EFFORT` sets reviewer, hamilton and verifier at xhigh (its line-49 comment to match), in the same commit as the two agent files and SKILL step 2b (Mr. Hamilton's B9). M-R19's comparison runs the lenses at route F's level (medium) for the before-run and at xhigh for the after-run, set through the runner's effort argument, since that is the only case the lines change; M-R19's before-run is M-R18's baseline when no checker file changed between them and the levels match. If the runner cannot set it, the lines are taken on the hook's record (the one-run trial showing `effort.level` xhigh for a hamilton and a verifier started from a session at medium) and the report says the eval comparison was not meaningful at xhigh (B2). Decision 551 (b): `"autoCompactWindow": 1000000` at the top level of `.claude/settings.json` and in `modelSettings` for `claude-opus-5-5` and `claude-fable-5-2`, beside their `effortLevel`; `autoCompactEnabled` is not set (553 (e)). The pin reaches the session after the one that commits it. Decision 557: the comparison runs Mr. Hamilton's lens only, on the fourteen cases 557 (a) names, twice at medium and twice at xhigh, the lens started at medium by the Agent or Workflow tool's per-agent effort or, where neither offers one, under Dwayne's typed `/effort medium` (557 (d)), in place of this paragraph's hook-record fallback for Mr. Hamilton's lens; the verifier's line is taken on the showing's record (a hamilton and a verifier started with no effort parameter from a session at medium); the ceiling for all of the item's eval runs is 16 points of the weekly allowance, or 260 million input tokens where it cannot be read; a workflow for the runs is part of the item.

**Source.** Decision 542 (c) as the planner chat wrote it (`planner-decisions-2026-11-29.md`, the private records repository); decisions 545 (d), 549, 550 (c), 551 (b), 553 (e); `method-plan-2026-12-02.md` P9 and revision 2; `hamilton-log-2026-12-02.md` section 2, H7; `hamilton-log-2026-12-03.md` section 1, B2, B9, L2; `franklin-2026-12-03-autocompact-400k.md` sections 0 (6) and 7; code.claude.com hooks, settings and model-config pages. Not a Fusion behaviour.

**Tests.**
- The hook, given malformed input, exits 0, writes nothing outside `.gate`, and the next tool call runs. Seen failing with an exit 2 stubbed in.
- Given a SubagentStop input naming an agent type and an effort, the hook writes both to its record. Seen failing with the write stubbed out.
- The settings test holds the top-level and per-model `autoCompactWindow` of 1000000 and no `autoCompactEnabled`. Seen failing before the change.
- A run record showing hamilton and a verifier at xhigh from a session at medium is merged by `item_check.py`, not refused. Seen failing before the change.
- M-R18's set (or the cases the change bears on, within M-R18's ceiling) run before at medium and after at xhigh, twice each, both results in the report; a case caught in both before-runs and missed in both after-runs means the effort lines are not taken. Decision 557 (c)'s ceiling stands in place of M-R18's for this item.

**Hands-on.** None.

**Depends on.** M-R18.

### M-R21. The judging fixes before the gate changes (route B)

**ITEM M-R21:** The base judge passes a whole-suite change that touches a quick-only file; the test-side files read from the working tree join M-R15's list; `time_limit.py` stops crashing its child; `verify_report.py` tells a reshaped hook command from a removal.

**Behaviour.** (a) S266 (9): where the base's own quick reads `whole_suite`, the base-judged full gate of the same tree stands for that quick, with the checks only quick runs run from the base copy inside that record and named in it: the static checks (`tools/static_checks.py` with `tools/static_baseline.json` and pyproject's ruff, import-linter and pyright tables as they stood at the base), `kb_gen --check` and `--refs`, and the 1024 x 728 rerun of changed UI test files; every other refusal in words stays. (b) `tests/ui/conftest.py`, `tests/ui/sketch/conftest.py`, `tests/ui/golden/conftest.py`, `tests/unit/sketch/conftest.py`, `tests/ui/golden.py`, `tests/ui/imagecompare.py` and `tools/kb_gen.py` join M-R15's list for their judging parts: a tolerance, a skip, a timeout, an auto-answer, the NEW-VIEW skip, `kb_gen`'s `--check` comparison and `--refs` reading. A change to a judging part is judged at the base (in M-R20's way where the file is loaded by name, held where it is read by path); an item's ordinary content in them (a new fixture, a golden helper, a new generated block) runs the item's version, so its own new tests can pass. How the two are told apart is the builder's design with an S-entry (for example a judging-part list per file held by a test, the hold applied only when the diff touches one). A file that cannot be split stays off the list: an item's diff of it is named in its report for item-check's lenses as a checker change, and the S-entry says so. `tests/conftest.py` is read the same way, or the S-entry says why not; `tools/desktop_lock.py` stays off (S270 (4)). (c) The stack sampler's crash of its child (exit 3221225477; S245 (7), S272 (3)): root cause first, then a fix commit of its own naming it; `gate_reach.py 30` runs under the limit to its end. (d) `verify_report.py`: a settings hook entry whose command still runs the same script by its path through a loader is not "removed" only where the hook can refuse nothing in either version (`onFailure` `continue` before and after); a hook whose `onFailure` is `block`, put behind a loader that exits 0 when its script is missing, fails as weakened; a removed entry, a changed script path or a hook whose refusal is gone still fails, and the `Invariants: decision N` rule is unchanged. (e) `base_judge.py`'s note says which settings a session reads at its start and which while it runs, quoting Anthropic as decision 556 (b) does. How (a) and (b) are built is the builder's design, with an S-entry: no extra git worktree (invariant 6), no hook's refusal weakened (invariant 10).

**Source.** Decisions 554 (f), 555 (b) and (c), 558 (a) and (e), 559 (a); S266 (9), S270 (4) and (5), S271 row 6, S272 (3); `hamilton-log-2026-12-04.md` section 2, N4. Not a Fusion behaviour.

**Tests.**
- A scratch item that changes `tools/static_baseline.json` and `pyproject.toml` passes on a base-judged full record holding the base's static checks, `kb_gen` checks and rerun, and is refused on one without the static checks. Seen failing with the stand-in stubbed out.
- Each added path is held by the check: the list test, seen failing with one path left out.
- A scratch item that adds a fixture to `tests/ui/conftest.py` and a block to `kb_gen.py`, each used by its own new test, passes the base judge; one that loosens `imagecompare.py`'s tolerance is refused. Seen failing with the split stubbed out.
- `time_limit.py` runs a child of the replay's kind to its end with the sampler on: seen failing before the fix. Where the crash cannot be brought on in ten tries, a test of the root cause's mechanism, seen failing before the fix, stands for it, and the tries are in the report.
- `verify_report.py` passes `f229fcd`'s reshaped command and fails a removed entry, a changed script path and `push_gate.py`'s entry put behind the same loader. Seen failing with the reshaped case stubbed to "removed".

**Hands-on.** None.

**Depends on.** M-R19.

### M-R22. The timing marker (route B)

**ITEM M-R22:** Every test that judges a wall-clock time carries a `timing` marker, and a test over the tree refuses one that reads a clock against a limit without it; the reading of the files that read a clock is kept in `docs/testing/`.

**Behaviour.** The reading covers every test file that reads `time.perf_counter`, `time.monotonic` or `time.time` (44 test files name `perf_counter` at `d28923c` and at `82f39bb`, and 53 name one of the three clocks at `82f39bb`, by `git grep -lw`; H2 and Franklin A gave 47), each test named as judging a time or not, with the reason. The marker is registered in the pytest settings. No existing test's assertion, limit or selection changes; the full gate's count on the final tree is its base's plus the tests this item adds, each named. The marker is what M-R25 runs serially after the rest.

**Source.** Decisions 549 (b), 559 (b); `hamilton-log-2026-12-02.md` section 2, H2 ("The timing marker (a reading of the 47 `perf_counter` files) is its own item first") and H10 (5). Not a Fusion behaviour.

**Tests.**
- The tree test refuses a scratch test that compares a `perf_counter` reading to a limit without the marker, and passes it with the marker. Seen failing with the check stubbed out.
- The full gate's count on the item's final tree equals its base's plus the item's added tests, named, read from `runs.jsonl`; every node id of the base's run is in the final run's.

**Hands-on.** None.

**Depends on.** M-R21.

### M-R23. The reach cut repaired (route B)

**ITEM M-R23:** Quick's reach cut follows module-level names function by function, renews the record only from a whole committed run, and credits worker processes to the test file that sent them, with a replay proof that drops no test file that ran the changed code.

**Behaviour.** Mr. Hamilton's H4 fix text word for word: "P4 starts with quick's cut line written into `runs.jsonl`. Each part goes in with a test seen failing first, and with a replay proof (`python tools/gate_reach.py 30` on the PC, before and after) that keeps every test file the old cut keeps, unless the record proves the file never ran the changed code. Five planted regressions, one per path, are caught, as M1's check was. These stay fail-closed: a name read in a default argument, a decorator, a class body or another module's module-level statement, or read by string. The renewal takes the union of a file's new and old functions, unless the quick gate ran that whole file at the full seed count. It is adopted only when a commit's tree equals the tree the quick gate tested, and is discarded otherwise. Worker recording credits each function to the test file that sent the job, proved with one worker reused across two test files." (M1 there is chunk 6b's, `docs/status/phase-2-chunk-6b-decisions.md`: five planted regressions caught by the real gate.) The cut line in `runs.jsonl` is in place (M-R16 (a)). The replay's rows where the cut keeps more test files than the import map (decision 555 (b)) are read first and explained in the S-entry. Revision 2's rule stands: any part that cannot show "no test that ran the changed code is dropped" is left out, and the report says which. Its detector of a defect let past (H10): the record comparison and the replay, run again at the two build items after it.

**Source.** Decisions 549, 559 (c); `method-plan-2026-12-02.md` P4 and revision 2; `hamilton-log-2026-12-02.md` section 2, H4 and H10; `docs/testing/method-baselines.md` (a) and (c). Not a Fusion behaviour.

**Tests.**
- One test per path of H4's five (a name followed function by function; each fail-closed kind; the union renewal; the tree-equality rule; the reused worker), each seen failing with its part stubbed out.
- The replay before and after, both under `tools/time_limit.py`, in the report: every test file the old cut kept is kept, or the record's proof that it never ran the changed code is named.

**Hands-on.** None.

**Depends on.** M-R22.

### M-R29. The cut's blind spots: order, imports, sessions, caches (route B)

**ITEM M-R29:** The reach cut reads a moved def, class or import as a module change, and sends a function run during an import, by a session fixture or through a hand-filled cache to the import map, with a replay before and after.

**Behaviour.** Mr. Hamilton's R1 fix text word for word: "`units` puts every module-level statement in ORDER, a def or a class by its name with a mark whether it is decorated, an import by its dump, and `change_in` reads a change in the order of the statements both versions hold as a module change, except a move of an undecorated def whose name no module-level statement, default argument, decorator, base or class body of its own module reads (a plain move of a function stays free)." His S297 fix text word for word: "(a) The recorder marks a function first run while a `jjcad` module's top-level code is on the stack (an import in progress, at collection or inside a test) as `<import>` beside the current test file. (b) `reach_of` sends a changed function to the import map when its record holds `<session>` or `<import>`, as `follow` does for a reader. (c) A function that rebinds a module-level name (a `global` statement) or stores into a module-level container it reads counts as memoised, as `lru_cache` does under `_MEMOISED`. (d) The replay before and after (`python tools/gate_reach.py compare <05bad55's gate_reach.py> 30` under `tools/time_limit.py`), its minutes a commit by the import map and by the cut in the report, and the recorder's own cost read on the timing-marked tests (the faster of two). ... If (d) shows the cut's gain mostly gone, that figure goes to the planner chat before M-R24 builds on the cut." N4, as `follow` is touched here: `renamed` also reads imports in module-level `if`, `try` and `with` blocks, or such an import goes to the import map.

**Source.** Decisions 549, 559 (c), 562 (a) and (e); S297, S299, M51; `hamilton-log-2026-12-07.md` section 1, R1, S297 and N4. Not a Fusion behaviour.

**Tests.**
- E1 to E3 (a def moved above the binding its default reads, two registered defs swapped, a class moved above its base) as made repositories, each file kept and the change caught, seen failing with the ORDER entries of defs, classes and imports stubbed out.
- E4 to E7 (a session fixture, a method run during an import inside the first test file, a hand-filled cache, a `global` singleton) as made repositories, each dropped file kept and the change caught, seen failing with its part stubbed out.
- The replay before and after, in the report.

**Hands-on.** None.

**Depends on.** M-R23.

### M-R30. The cache rule narrowed: a save and restore is no cache (route B)

**ITEM M-R30:** `memoised` no longer counts a store into a module-level target that the same function saves first and restores from that save in a `finally`; the reach record names its recorder's version; the replay is run again before M-R24.

**Behaviour.** In `tools/gate_reach.py`'s `memoised`, a store into a module-level target T (one root name and one attribute or subscript chain, as written) inside a function F is not counted when all hold: F binds a local L from T's value (`L = T` or `L = getattr(<root>, "<attr>", <default>)`) before the store; T is assigned L in the `finally` clause of a `try` statement that follows the store in F's body; F holds no `global` statement; and no other function of the module stores into T. Every other store, in F or elsewhere, is read as before. A function so excused that was run under `<session>` or `<import>` still goes to the import map (M-R29 (b)). The reach record gains a `recorder` field (a version number `gate_reach.py` raises at each recorder change, M-R29's marks being version 2); a quick cut on a record of another version prints one line naming both. The replay as M-R29's (d): `python tools/gate_reach.py compare <05bad55's gate_reach.py> 30` under `tools/time_limit.py`, on a recording of this item's tree, its minutes a commit by the import map and by the cut, and `bd5d4620`, `24e50a81` and `a2a1a80c` named.

**Source.** Decisions 549 and 565; S302 to S304, M52; `hamilton-log-2026-12-07.md` section 1, S297 (c). Not a Fusion behaviour.

**Tests.**
- `relocate.py`'s `kept_pieces` shape in a made module reads as no cache, seen failing with the old rule.
- Each of these still reads as a cache, each seen failing with its condition stubbed out: the restore outside a `finally`; the restore of another target or of another value; the save after the store; a second function storing into T; a `global` statement in F.
- A record of another recorder version prints its line, seen failing with the field stubbed out.
- The replay before and after, in the report, "0 test file(s) dropped without the record's proof".

**Hands-on.** None.

**Depends on.** M-R29.

### M-R31. The public-repo guard (route B)

**ITEM M-R31:** a content guard keeps private material out of every `jjcad` commit and push; a workflow test holds the workflows' rules; today's hits baselined; the workflows, the digest and the tip wording fixed; the ui job runs on an item's pass commit.

**The rules** (what never goes into a `jjcad` commit's message, file or file name; decision 566 (c)): (1) the team's records (planner files, hand-offs, openers, checker logs, research notes), and no push of `docs/team-records` or `docs/leather-kb` to `jjcad`; (2) credentials of any kind (tokens, keys, passwords, passphrases, recovery codes, `.env`, `settings.local.json`, cookies, session dumps); (3) personal contact details (email addresses other than the noreply address, `noreply@anthropic.com` (the Co-Authored-By trailer) and `example.*`, phone numbers, street addresses); (4) the home network and machines (private IP addresses and ranges, router details, MAC addresses, SSH user and host names, `sshd` and firewall settings, open ports, machine host names, hardware serials, firmware and Secure Boot dumps, disk-encryption details); (5) raw transcripts and command output from Dwayne's machines (summarised instead); (6) third-party terms and risk notes, employer matters, trading or financial details, other people's personal details; (7) Jack James's own house values and business data unless Dwayne says that part goes public; (8) a commit author other than the noreply address; (9) workflows: a top-level `permissions:` on each, never `pull_request_target`, `workflow_run`, `self-hosted` or a larger-runner label, only GitHub's own actions (`actions/*`), no secret but `GITHUB_TOKEN`. The guard holds by pattern the emails and phones of (3), the address, name and SSH shapes of (4), and rules (1), (2), (8) and (9). The rest are held by the session's own read and by the reviewer's brief, which names them. Dwayne may put words the patterns cannot hold into `.gate/public-deny.txt` (for example the second machine's user and host names); the report gives the file's line count, never its lines.

**Behaviour.** (a) A module `tools/public_guard.py` (plain regular expressions, no new dependency) reads the lines a commit adds and its file names, and the commit's message: the commit guard reads its `-F` file and `-m` texts (as it already reads them for placeholders), and the push gate reads each pushed commit's `%B`; it refuses with a plain-English line naming the file, the line and the rule: secret shapes (private-key headers; token prefixes named with their lengths: `ghp_`, `gho_`, `ghu_`, `ghs_` and `ghr_` + 36, `github_pat_`, `sk-ant-`, `AKIA` + 16, `AIza` + 35, `xox[abprs]-`, `glpat-`, `hf_` + 34; `password=` and `passphrase=` assignments); private IPv4 addresses (10/8, 172.16/12, 192.168/16 and 169.254/16, as a dotted quad with no digit or dot on either side; 127/8 and 0/8 are not refused); MAC-shaped strings, with a judged allow-list for certificate fingerprints; `DESKTOP-` host names of seven letters or digits, in any case; shell prompts of the form `user@host:~$`; `authorized_keys`, `sshd_config`, `ufw` rules and a `.ssh` folder under a user's home; email addresses outside the allow-list (the noreply address, `noreply@anthropic.com`, `example.com`, `example.invalid`, and the upstream projects' published addresses already in the tree at this item's base); phone-number shapes (with separators or a leading `+`); the paths `docs/research/team/`, `docs/research/team-out/`, `REVIEW-HANDOFF*`, `planner-file-*`, `planner-decisions*` (the PC's planner file and the records' logs), `hamilton-log-*`, `*-handoff.md` and `research-handoff*` (neither matches `docs/progress/handoff.md` or `docs/HANDOFF.md`), `secure-boot-*`, `*.env`, `*.pem`, `*.key`, `*.pfx`, `id_rsa*`, `id_dsa*`, `id_ecdsa*`, `id_ed25519*`, `settings.local.json`. Text files only, as `git grep -I` reads them; added lines read with rename detection. The guard's module and tests hold no literal that a rule matches: test inputs are built at run time from parts (`"DESKTOP" + "-AB12CD3"`), and word rules are written so their source does not match (`authorized[_]keys`). No path is exempt. (b) The commit guard (`tools/hooks/commit_guard.py`) runs it on the staged diff and the message and refuses a commit whose author email is not the noreply address; the push gate (`tools/hooks/push_gate.py`) runs it on the commits of `git rev-list <sha> --not --remotes=origin` (a chunk branch's push holds exactly one; a fast-forward of `main` holds none, since the gate's check 3 already requires every commit to be on origin), reading their added lines (rename detection on), file names, messages, and author and committer emails, and refuses a push of a ref named `docs/team-records` or `docs/leather-kb`. An error in the content check refuses, in the push gate (which already fails closed) and in the commit guard alike, naming the error, never a value. (c) Known values are refused too: the machine's host name (matched as a whole word, in any case), its IPv4 addresses outside 127.0.0.0/8 (read at run time from the machine itself), and the lines of an optional git-ignored `.gate/public-deny.txt` (each matched as a whole word, as written). The Windows user name and home folder are not known values: the repository's path `C:\Users\dwayn\Documents\jjcad` is public by decision (the steward's F6, accepted), and every report's WHERE YOU RUN line carries it. A `.ssh` folder under it stays refused by (a). None of the known values is ever written into the repository, a log or a report, and a refusal names the rule, not the value. (d) A headless unit test runs the same module on the tracked tree at HEAD with the generic patterns only (no known values in CI) and fails on any hit the baseline does not hold; it also checks that HEAD's author email is the noreply address. (e) The baseline `tools/public_baseline.json` holds today's tip hits by file, rule and a hash of the line, never the line's text; it may only shrink (a hit whose line is gone is dropped; a new hit is refused). The commit guard and the push gate refuse a commit whose diff adds an entry to `tools/public_baseline.json`. The file is written only by a command that drops entries whose line is gone. A new baseline entry, a new allow-list address or a narrowed pattern stops for the planner chat, as decision 560 (a)'s checker files do; `tools/public_guard.py` and `tools/public_baseline.json` join M-R28's judged files. (f) A workflow test reads `.github/workflows/*.yml` and holds rule (9): a top-level `permissions:` that maps `contents: read` and grants no `write` scope beyond a named list in the test (today `issues: write` in `upstream-digest.yml`), never `write-all`; any job-level `permissions:` held the same way; `on:` only `push`, `workflow_dispatch` and `schedule` (a new trigger is a planner-chat decision); no `self-hosted`; `runs-on` only `windows-latest` or `ubuntu-latest`; `uses:` only `actions/*`; no `secrets.` but `secrets.GITHUB_TOKEN`; every `actions/upload-artifact` step carries `retention-days`. (g) The bundle: `permissions: contents: read` at `tests.yml`'s top; `upstream-digest.yml`'s comment that calls the repository private corrected; `retention-days: 14` on every artifact upload that lacks it; the digest's `post()` keeps only its own issue current, matched by its number when known and by the author `github-actions[bot]`, never by title alone; the digest writes upstream links through `redirect.github.com` (or as code text) so they leave no backlink, and escapes every upstream string it prints (issue and PR titles, commit subjects, release and tag names) as data (Markdown and `@` mentions inert). (h) The ui job's `if:` in `tests.yml` also matches the commit that carries an item's pass (decision 572): the item routine names `item pass <ID>` in that commit's subject, `tools/items.py pass` prints the words to use, and the words are kept out of every other commit's message, as the hand-off words are (S79, S98). (i) At the tip, as text edits that leave the baseline smaller: decision 448 in `docs/status/phase-2-5-decisions.md` shortened to "an SSH link from the PC to a second machine, key-only, its firewall limited to the home network; the details in the private records"; decision 449 to "(a) a method item: `.claude/settings.json` denies Read, Edit and the shells the PC's SSH key folder (M32), with a test holding the rules present; (b) and (c): the SSH link's details, in the private records"; in decisions 453 and 455 the admin user's name reads "the machine's admin user"; in `docs/status/phase-2-chunk-5.md` the parenthesis that names the PC's host name reads "(the active and the pending name, read from the registry)"; the citations of branch `docs/team-records` in `docs/specs/phase-2-5.md` and `docs/testing/method-baselines.md` name the private records repository instead; in `docs/status/phase-2-5-decisions.md` one pointer line naming both records branches (`docs/team-records` and `docs/leather-kb`) as moved to the private records repository, after the decisions that cite them, never an edit of their text.

**Source.** Decisions 563, 566, 567, 572 and 573; the steward's public-repository review and his check of issue #3 (private records). GitHub's docs: "Scheduled workflows will only run on the default branch"; "By default, references generate a backlink", avoided through `redirect.github.com`. Not a Fusion behaviour.

**Tests.**
- Each rule of (a) refuses a made line or file name and lets a near miss through (a public address in a code sample, `cadquery-ocp 8.0.1.1.0`, `127.0.0.1`, a run id, an epoch second, a sha256, `"\n@pytest.fixture"`, `ghs_count`, `example.com`), each seen failing with its pattern stubbed out.
- A message holding a private address is refused, and a message with the Co-Authored-By trailer passes.
- A made report holding the WHERE YOU RUN line, the usage line's transcript path and the noreply address passes the guard with the machine's own known values loaded, seen failing with the user name put back on the list.
- The commit guard refuses a staged secret shape and a non-noreply author; the push gate refuses a push of `docs/team-records`, a pushed commit with a secret shape in an added line, one with it in its message, and one by a non-noreply author, and lets through a push of `main` to a commit already on origin whose history holds old-address commits; each seen failing with the call stubbed out.
- A known value read from a made machine record is refused, and its text appears in no output, seen failing with the reading stubbed out.
- The baseline holds today's hits and refuses a new one, and a removed line drops its entry; the baseline file holds no line text; a staged diff that adds a baseline entry is refused, seen failing with the check stubbed out.
- The workflow test fails on a made workflow with `pull_request_target`, one with no top-level `permissions:`, one with `write-all`, one with an `issue_comment` trigger, one with a third-party action, and one with an upload that has no `retention-days`, each seen failing.
- A stranger's newer open issue titled "Upstream digest" is left untouched by `post()`, seen failing with the old title match; a digest line with an upstream link leaves no backlink form and an `@name` in an upstream title or commit subject is inert, each seen failing.
- A commit subject `item pass <ID>` starts the ui job and an ordinary subject does not, read from `tests.yml`'s `if:` by the existing workflow test's method, seen failing before the change.

**Amended 2026-12-08 (decisions 576 and 577; Mr. Hamilton's round-3 FAIL, S316, and his gate of the amendment).** (j) **Git's own hooks hold the commit and the push.** A committed folder `tools/githooks/` holds `pre-commit` (the staged diff and file names through `tools/public_guard.py`; the author email the noreply address), `commit-msg` (the message file through the guard) and `pre-push` (each pushed ref and the commits of `git rev-list <sha> --not <the heads and tags git ls-remote reads at the push's URL>`, the URL git gives the hook as its second argument, a sha not in the local object store left out so its commits are read; it refuses a remote ref outside `refs/heads/`, a deletion (an all-zero local sha: Dwayne deletes on github.com, as 567 (c)), and a records name `docs/team-records` or `docs/leather-kb` on either side of a line, compared without `refs/heads/` and with case ignored); each of the three hooks loads the known values as (c) reads them. Each is a short `#!/bin/sh` shim (forward slashes, the interpreter found from the repository's root) that runs the venv's Python on a Python entry point and exits non-zero on any error (fail closed); a `.gitattributes` line `tools/githooks/** text eol=lf` keeps their line endings. The folder is set once, by this item, with `python tools/public_guard.py hooks install`, which sets `core.hooksPath` to `tools/githooks` in the repository's own configuration and prints what it set; the item's report names the run. Every later session's setup runs `python tools/public_guard.py hooks check`. It exits 1 with a STOP line naming the install command for Dwayne when `core.hooksPath` does not read `tools/githooks` or a shim differs from HEAD's. `tools/session_start.py` runs the same check as a stop, and `tools/make_prompt.py`'s SETUP names the check command. No prompt, skill, KB entry or CLAUDE.md line names a shell command holding one of (k)'s words; (k) holds for every Bash and PowerShell command, reads included, and a session reads such text with the Read and Grep tools. The judged files gain `tools/githooks/` with the guard's (M-R28). The KB entry that sets `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_NOSYSTEM` in a shell command is amended to set them in the test's own environment. The hand-off's "For Dwayne" line says the hooks run on his own commits and pushes in that folder too. (k) **The Claude hooks only refuse.** They keep their checks of the plain forms, with round 2's reader of git's global options, so `git --git-dir .git push` is read as the push it is. They refuse every other part that names git and `push`, `commit` or `send-pack`. A part *names* them when the word `git` (or a path ending in `git` or `git.exe`) and one of those words each stand as a whole word anywhere in its text, quotes, brackets and case ignored. A part is *plain* when the plain reader reads it as that git command, so its checks run. They refuse, anywhere in a command's text and with case ignored: `--no-v` (every spelling git accepts of `--no-verify`), `hookspath`, `git_config`, `-c core.`, `--config-env`, `include.path`, `includeif` and `send-pack`. Where HEAD holds `tools/githooks/`, they refuse a plain commit or push while `core.hooksPath` does not read `tools/githooks` or a shim differs from HEAD's (read by the hook's own subprocess). (l) **`gh` is read-only for a build session, by an allow-list:** a command naming `gh` as a word is refused unless each `gh` part is one of these: `gh run list`, `view`, `watch` and `download`; `gh workflow list` and `view`; `gh issue list` and `view`; `gh pr list`, `view`, `diff`, `checks` and `status`; `gh release list` and `view`; `gh repo view`; `gh search`; `gh auth status` without `--show-token`; or `gh api` with no `-X` or `--method` other than `GET` and no word starting `-f`, `-F`, `--field`, `--raw-field` or `--input`. Every other `gh` command is refused, and so is a `gh` part the reader cannot read. (m) Round 3's rows 3 and 6 (a bracketed push's closing bracket kept on the refspec) and rows 5 and 8 (`secrets.` in an expression folded across lines) are fixed; the push gate's checks 3 and 7 read the remote's heads as (j)'s `pre-push` does. (n) Every `item-check` round from this amendment on runs under `base_judge.py hold M-R31`. (o) **What stays outside both layers:** a script or program file the session writes and runs, or a tool other than Bash and PowerShell that runs commands, which itself carries a bypass. Invariant 10 forbids it. The plain-form check of (k) refuses the next visible commit or push. The tree test (d), GitHub's push protection for token shapes and the address block for rule (8) cover what reaches GitHub. **Tests, added:** a commit and a push made through a form the Claude hooks do not read (a script file that runs `git commit` and `git push`, and `$r = git push ...`) are refused by git's hooks with a secret shape staged or pushed, each seen failing with the hook folder unset; through the same hooks, a clean commit and a clean push pass, and each refusal's message carries the guard's rule name, so a shim that cannot start fails the test; the interpreter the shims run is present wherever the tests run, the runner included (how is an S-entry), and no environment variable chooses it; git's hooks refuse a non-noreply author (`pre-commit`), a message holding a private address (`commit-msg`), and a push of `docs/team-records` named on either side, a tag and a deletion (`pre-push`), each seen failing with the hook folder unset; a commit reachable only from a remote-tracking ref the remote no longer holds is read and refused, seen failing with `--remotes=origin`; each shim exits non-zero when its Python entry point raises, seen failing with the error swallowed, and holds no CR; `hooks check` and `session_start.py` stop when `core.hooksPath` is unset or another folder or a shim differs, seen failing with the check stubbed out; the install command sets the folder, and a second run changes nothing; each of `--no-veri`, `Core.HooksPath`, `--config-env=core.hookspath=`, `$env:git_config_count`, `include.path` and `git send-pack` is refused, and `git --git-dir .git push --no-veri ...` is refused, each seen failing; a plain commit and a plain push are refused while `core.hooksPath` is unset or a shim is changed, seen failing; one `gh` command from each refused family (`run rerun`, `workflow enable`, `auth token`, `issue create`, `api -X POST`, `alias set`) is refused, and `gh run list`, `gh api repos/.../actions/runs` and `gh api -X GET ...` pass, each seen failing; round 3's rows 3, 5, 6 and 8 each seen failing before their fix.

**Hands-on.** None.

**Depends on.** M-R30.

### M-R33. The move cases built on use; a pause ends on quiet minutes; the guard's three gaps (route B)

**ITEM M-R33:** the move test cases are built when a test first asks for them, not at import, so no product code runs while tests are collected; a held gate waits for the five quiet minutes when the pause file goes; and the public-repo guard's three gaps from Mr. Hamilton's gate 1 are closed.

**Behaviour.** (a) `tests/unit/sketch/cases/_make_chunk5_move_cases.py` builds its cases in a function `test_move.py` calls (or a cached fixture), and does no work at import: no `jjcad` function runs while `tests/unit/sketch/test_move.py` or any other test file is collected. The cases' content is unchanged: the same case ids, inputs and expected values. The reach recorder's import marks for the cases module read none. A survey (`python tools/gate_reach.py` on a new recording) lists any other test module whose import runs `jjcad` code, each named in an S-entry; this item moves only the move cases. The replay as M-R30's: `python tools/gate_reach.py compare <05bad55's gate_reach.py> 30` under `tools/time_limit.py`, on a recording of this item's tree, its minutes a commit by the import map and by the cut, "0 test file(s) dropped without the record's proof". (b) When `.gate/dwayne-here` is removed during a held gate, the gate waits for decision 215's five minutes with no input before its next test, as at the gate's start, and its line says so; the hold's record carries both waits.

(c) **A staged shim is checked too (G1):** `hooks_problem` (and so `hooks check`, `session_start.py`'s stop and the Claude hooks' plain-form check) compares each shim's staged copy, as well as its working-tree copy, with HEAD's, so a shim changed only in the index is refused before the commit. (d) **A push names its refspec (G3):** the push gate refuses a `git push` that names no refspec (a bare `git push` or `git push origin`), since a configured `remote.<name>.push` can make one force-push every branch unseen; every prescribed push already names one. (e) **The hooks are proven live (G4):** `hooks check` also makes git's own `commit-msg` hook run on a made message holding a private address and requires its refusal by rule name (through `git hook run commit-msg` where git is 2.36 or later, else through a made commit in a temporary repository with this folder as its hooks path), so a report's claim that commits went through git's hooks carries this check's line as its evidence.

**Source.** Decisions 215, 549, 565 and 574; S309, S312; decision 578; Mr. Hamilton's gate 1 of M-R31 (G1, G3, G4). Not a Fusion behaviour.

**Tests.**
- Importing the cases module runs no `jjcad` function, seen failing on the old module (the recorder's import marks or a patched entry point).
- The case set before and after holds the same ids and the same values (a digest of the cases compared), seen failing with one value changed.
- A held gate whose pause file goes waits for the quiet minutes before its next test, seen failing with the wait stubbed out (a made clock and input record, no real wait).
- The replay before and after, in the report.
- A shim changed in the index while its working-tree copy matches HEAD's is refused by `hooks check` and by a plain commit, seen failing with the staged compare stubbed out.
- `git push` and `git push origin` with no refspec are refused and a push naming its sha and branch passes, each seen failing.
- `hooks check` fails when git's `commit-msg` hook does not refuse the made message (a shim that exits 0), seen failing with the proof stubbed out; its line names the rule the hook refused by.

**Hands-on.** None.

**Depends on.** M-R31.

### M-R24. The item gated, each commit a bounded tier (route B)

**ITEM M-R24:** A commit's pass record comes from a bounded tier (static checks, reached headless tests, the smoke set, every changed test file with UI ones rerun at 1024 x 728, every test that failed earlier in the item); the reached UI tests run in the item's full gate.

**Behaviour.** Mr. Hamilton's H1 fix text word for word, decided by Dwayne (decision 549 (a)): "Each commit's pass record comes from: the static checks and `kb_gen --check`; the headless tests the change reaches; the smoke set; every changed test file, with a changed UI test file run again at 1024 x 728 as today; and every reached test that failed earlier in the item. The reached UI tests run in the item's full gate, unchanged. This finds a reached UI fault at the item's end, not at its commit. It is an exception to decision 328 (X1's question). While P1 holds, setup runs the full gate whenever HEAD is not a hand-off commit with a full-gate record and a green run." An item passes, and a session hands off, only on a full-gate record of its final tree (unchanged). Invariant 6's words are unchanged; the record a pushed commit carries is this tier's (549 (a)). CLAUDE.md's Setup and gate lines say so, with the M-entry. The tier is the `quick` level's new content, so `tools/hooks/push_gate.py`'s accepted levels stay as they are; a new level name is put to the planner chat first. Its detector (H10): every item-end failure in a reached UI test the tier skipped, traced to its commit and listed in the report; one such fault reverts the change (549's guard), measured over two build items. Inside the tier's "the headless tests the change reaches": a change that adds, changes or removes a file under `tests/`, or a file one of them reads as its table (`docs/testing/timing-tests.md`, `tests/rising_counts.txt`), reaches every test file in `TREE_READERS`, a list kept beside `tools/gate_smoke.txt` and judged as it is (M-R15's list): each test file that reads other test files' text, itself or through a tool it runs in its own process, read and listed with its reason, `test_timing_marker.py`, `test_kb_gen.py` and `test_no_real_pointer_moves.py` first (decision 562 (b); S298).

**Source.** Decisions 328, 549 (a), 559 (c); `method-plan-2026-12-02.md` P1 and revision 2; `hamilton-log-2026-12-02.md` section 2, H1, H10 and X1; `docs/testing/gate-time.md` lines 209 to 213. Not a Fusion behaviour.

**Tests.**
- A scratch commit's tier on a change that reaches a UI test runs that test only if it is a changed file or failed earlier in the item; seen failing with the earlier-failed rule stubbed out.
- Setup on a HEAD that is not a hand-off commit with a full-gate record and a green run asks for the full gate; seen failing with the rule stubbed out.
- `items.py pass` and the hand-off refuse without a full-gate record of the final tree (held as today; the test named).
- A test reads every test file, and every `tools/*.py` module it imports, for a walk of `tests` (`rglob`, `glob`, `iterdir`, `os.walk`, `os.scandir`) and fails on an unlisted reader. Seen failing first with run 1264's case: a new test file reading a clock with no row, the tier's selection without `test_timing_marker.py`.

**Hands-on.** None.

**Depends on.** M-R27.

### M-R28. The golden and watchdog files on the list (route B)

**ITEM M-R28:** `tools/golden.py`, `tests/ui/watchdog.py`, `tests/replay_parity.py`, `tests/untyped_steps.py` and `tests/judged_at_once.py`, `tools/timing_reading.py`, with the golden `compare_settings` values, are judged at the base under S290's rule, or held whole where a file cannot be split.

**Behaviour.** The six files join `base_judge.py`'s `JUDGING_FILES` under S290 (1)'s rule with S291 (1)'s encoding clause; a file that cannot be split is held whole with an S-entry (`tools/golden.py` is also the promotion tool, so `golden.py promote` keeps running the item's own version where only it is called). A change to `T`, `P`, `A`, `TIMEOUT_S` or a `compare_settings` value in `tests/golden/screen/*.json` is judged at the base; a value `python tools/golden.py promote` writes is not a judging change. Decision 560 (a)'s interim rule ends when this item passes. `tools/base_judge.py`'s hold of a pyproject checker table also holds the KB block `tools/kb_gen.py` renders from it, or `test_every_committed_block_is_fresh` reads that block from the judged table, whichever keeps the judged tree one consistent tree (decision 561 (a); S292; S293 (3)). `tree_now` reads the working tree as `gate.tree_id` does (a fresh `GIT_INDEX_FILE`, `git read-tree HEAD`, none on a repository with no commit, `git add -A`, `git write-tree`), and `run_gate` refuses when the tree the gate recorded (its level entry's `tree`) is not `tree_now`'s (decision 562 (c); S296). Decision 566 (e) (item M-R31's SPEC) adds `tools/public_guard.py` and `tools/public_baseline.json`, the public-repo guard the commit guard and the push gate import, and beside them `tools/githooks/` and `tools/workflow_rules.py` (decisions 576 and 577), to the files judged at the base, as `tools/verify_report.py` is; until this item passes, a diff touching them is named in its report and its item-check brief as a checker change (decision 560 (a)'s interim rule, S313). When this item touches `tree_now`, `gate.tree_id` and `tree_now` take the real index's file mode after `add -A`, still starting from a fresh `read-tree HEAD` for M-R23's reason (decision 578 (b); Mr. Hamilton's G2; S317 (4)).

**Source.** Decisions 559, 560 (a) and (b); S288 (5); `hamilton-log-2026-12-06.md` section 1, H1; decision 561; S292; S293 (3). Not a Fusion behaviour.

**Tests.**
- The list test, seen failing with one of the six files left out.
- A scratch item that loosens `T` in `tools/golden.py`, or a `compare_settings` value by hand, is refused by the base judge; one that `golden.py promote` writes passes. Seen failing with the hold stubbed out.
- A scratch item that changes the held pytest table fails `test_kb_gen` in its judged gate before the fix and passes after it. Seen failing first.
- S296's case (a same-size edit, its index entry's time set back) reads as a new tree and `run_gate` refuses, seen failing with the copied index.

**Hands-on.** None.

**Depends on.** M-R24.

Decision 584 (b): the push gate's refusal of a hand-off without a full record names the route of `CLAUDE.md`'s hand-off line (commit the hand-off, do not push it, end the turn with the failed lines and the commit's sha), with a message test.

### M-R25. Headless tests side by side (route B)

**ITEM M-R25:** pytest-xdist 3.8.0 and execnet 2.1.2 (MIT, test-only) run the headless tests across workers, timing-marked tests serially after the rest, behind a proof run; UI tests stay one at a time until C1.

**Behaviour.** Mr. Hamilton's H2 fix text word for word, decided by Dwayne (decision 549 (b)): "P2's proof, before it gates anything. On one tree, a serial full gate and an xdist full gate give the same test count, and the same failures on three planted stubs, one of them in a file whose tests are split across workers. For every test file, the xdist reach record holds every function the serial record holds, shown by a test seen failing first with a merge that keeps one worker's set. The serial-phase timing figures stay under 70 % of their limits, each the faster of two. The memory ceiling bounds the run's total. The timing marker (a reading of the 47 `perf_counter` files) is its own item first. The pin follows the upgrades rule's eight steps." Franklin A's wiring points are acceptance checks: the desktop lock, the memory ceiling, the durations file, the trace plugin and the idle-input hold each work with workers. A judged gate's workers load the base copy's modules (M-R20's hook, a marker each, S271 row 3); until that is shown, a judged run keeps `-p no:xdist`. `.github/workflows/tests.yml` is unchanged: the hosted headless run stays serial (decision 549 (a)); a change to it is named in a planner file first (M-R15). Its detector (H10): the serial and xdist reach records compared, and the count compared, at the two build items after it. Its desktop-lock wiring goes in a new module that `tests/conftest.py`'s change only imports, its tests loading the item's module, so the whole-file hold on `tests/conftest.py` (S284 (3)) does not fail them in the judged gate (decision 560 (f)).

**Source.** Decisions 549 (b), 555 (b), 559 (c); `method-plan-2026-12-02.md` P2 and revision 2; `hamilton-log-2026-12-02.md` section 2, H2 and H10; `franklin-2026-12-02-method-a-gating.md` section 4 and D2 (a); S271 row 3. Not a Fusion behaviour.

**Tests.**
- The proof run's three comparisons (count, the three stubs' failures, the reach records file by file), each in the report with its `runs.jsonl` lines.
- The reach merge: a test seen failing with a merge that keeps one worker's set.
- A judged gate's worker that loads no base module fails the level in words; seen failing with the marker check stubbed out.
- Timing-marked tests run after the rest, never beside another worker: seen failing with the marker's ordering stubbed out.

**Hands-on.** None.

**Depends on.** M-R28.

### M-R34. The rules clean-up (route B)

**ITEM M-R34:** The project's agent rules say each rule once, the stale and contradicting lines are gone, and the verifiers run only when asked; nothing the invariants, the stop list, the gates and tests, the public-repo guard or Dwayne's approvals hold is touched.

**Behaviour.** The source is the read-only audit `.gate/prompt-audit-2026-12-11.md` (made at `d0af5e2`): its "Proposed diffs", its "Contradictions and stale instructions" 1 to 11 and its check S1. Nothing in `CLAUDE.md`'s Invariants block, the charter, a hook's behaviour, the gate, a test's assertion or `tools/public_guard.py` changes.

1. **The audit's diffs, as it wrote them,** to `CLAUDE.md`, `.claude/rules/ui-and-tests.md`, `.claude/rules/sketch.md`, `docs/prompt-template.md`, `tools/make_prompt.py`, `docs/research/build-method-autonomy.md`, `docs/testing/upstream-digest.md` and `docs/testing/checker-eval.md`. Each is tried with `git apply --check` at the item's base; a hunk that no longer applies is re-made to the same intent, an S-entry each. Four corrections to them: (a) `CLAUDE.md`'s line 3 clause "(stands until the Linux conversion's merge, which rewords it: decisions 386, 387 and 392)" reads "(decision 568: the Linux conversion is cancelled)", the charter's own bracket; (b) in the new Fusion-first line, after "the evidence beside it", "; of the two, the one known to be better is preferred (decision 290)"; (c) the new Models line's last sentence reads "A fault that survives its root-cause pass, a blocker whose fix fails its further round, or a cure you judge beyond your route (one line, with the reason) is stuck: stop at that item's last commit and hand off with it named, for route F (decision 540)."; (d) the new reviewer line as point 2 words it. The cuts reach a route C session too; they remove rules a hook already holds, and route C is docs and KB work only.
2. **A docs-only or test-only item, in words, with no new pass path:** it has no reviewer round (decision 138) and Mr. Hamilton still checks it (decision 471); it passes with `--sequential "no round: docs only (decision 138)" "<his verdict>"`. `CLAUDE.md`'s reviewer line and the routine's step 3 say so.
3. **Check S1** in `tools/static_checks.py check`, so every gate runs it: a stub marker left in `jjcad`, `tools` or `tests` fails with "STUB left in `<file>:<line>`: restore the file from the copy kept before the stub (git cannot restore an untracked one), then gate again." The check's own code and its test build the marker word without writing it whole, so the rules' `git grep -n --untracked STUB -- jjcad tests tools` stays empty.
4. **In the checker files, only what is stale or contradicts a decision changes;** their other prose cuts in the audit wait for an item whose eval they can pay for.
   - `.claude/agents/reviewer.md`: its rounds sentence is brought to decision 323 (again on each blocker's fix, on the fix alone, until a round finds no blocker). No other line changes, so its item 4 keeps its dependency-pin and exec-form clauses.
   - `.claude/agents/hamilton.md`: its description reads "Mr. Hamilton, independent checker of every build item, beside the reviewer in item-check or after it, to check what the reviewer's lens skips. Read-only."; lens 7 (Linux portability) is removed (decision 568). No other line changes.
   - `.claude/agents/verifier.md`: unchanged.
   - `.claude/workflows/item-check.js`: the audit's diff as written: a verifier starts only when the run's `args` carry `verifyAll: true`; left out, none starts (amends decision 535).
   - `.claude/skills/item-done/SKILL.md`: steps 1, 2, 2a, 2c and 6 and its closing paragraph read as the audit's diff has them. Steps 2b, 3 and 3a keep the base's words but for these: step 2b names `verifyAll` (its "at most three typed `verifier` agents" holds only where it is set), and its sentence on a session below xhigh adds that an item whose diff touches a file the lenses read cannot pass by the sequential trial (`tools/base_judge.py` refuses it), so such an item is built at xhigh (decision 601); step 3's "reviewed once more" and "(one, or two on a blocker)" read as decision 323 has it, and it carries point 2's sentence; step 3a's "a two-session trial from session PP38" reads "kept by decision 471".
5. **The checkers' eval set (step 2c):** none of its 23 cases (17 escaped sketch and viewer faults, 5 Hamilton FAILs on E14, 1 stub) bears on the rounds sentence, the description or a Linux portability lens, so no case runs for them (decision 582's waiver of S324 the precedent). The `verifyAll` change is judged without the eval: a verifier removes findings and never adds one, and the set scores catches. Both are written in an M-entry naming decision 137.
6. **The session's memory file:** it copies its `MEMORY.md` to `.gate/memory-before-M-R34.md`, cuts only lines a hook refuses, and the report gives each cut line word for word with the hook's file and line, and the file's sha256 before and after.
7. `python tools/kb_gen.py`; `docs/kb/09-testing-and-verification.md` brought to the same rules; `docs/testing/upstream-digest.md`'s line that calls the repository private corrected (public since 2026-12-07).
8. **`python tools/usage_report.py --session <id> --waits`** prints each gate wait and run wait of the session with its requests and tokens.
9. **After it:** the item's diff, its base to its pass commit, goes to Mr. Hamilton's gate before the next prompt builds on it. The verifiers stay off unless, in either of the next two items, a lens finding is answered in writing as not a defect, or fixed and then found not to be one; then the planner chat sets `verifyAll` on by default again.

Confirmed by the planner chat (decision 295), as the audit's diffs already have them: the 40-minute wait rule is ended, its own end condition met (decision 285 (c)); the Models and Fusion-first rules are one line each, the decisions they cite staying the source; the superseded licensing lines are deleted and decision 196's firewall stays; the planner chat's points stay out of the build prompt and ride in the planner file. Not in this item: the audit's checks S2 to S8 (S6 is dropped by decision 598).

**Source.** Decisions 581, 596, 598 to 601 and 611; the audit named above; Mr. Hamilton's plan gate (private records); Anthropic's "Unhobbling agent harnesses". Not a Fusion behaviour.

**Tests.**
- A made tree with one marked line under `jjcad`, `tools` or `tests` fails `static_checks.py check` with its message naming the file and line, and a tree with none passes; seen failing with the check stubbed out. `git grep -n --untracked STUB -- jjcad tests tools` is empty at the pass commit.
- The workflow starts no verifier where `verifyAll` is left out and starts them where it is true, read from `item-check.js` as `tests/unit/test_item_check.py`'s workflow tests read it; seen failing before the change. A run record with no verifier merges with no refusal.
- `usage_report.py --waits` on a made transcript with two waits prints each wait's requests and tokens; seen failing with the option stubbed out.
- The Invariants block of `CLAUDE.md` is byte for byte the base's (`verify_report.py`'s guard and the test that holds it equal to the charter's).
- Every existing test that reads a phrase from `CLAUDE.md`, the rules files, the agent files, the routine or the prompt template passes; one whose phrase a diff moves is changed with a "Test changed:" line. `tools/lint_prompt.py` passes a prompt `tools/make_prompt.py` makes from the new template.

**Hands-on.** None.

**Depends on.** M-R25.

### M-R35. The checker files E15 left (route B)

**ITEM M-R35:** Check S1 runs at the full and screen gates too; the `.jjcad` and STEP readers' fuzz tests sit in files of their own that the deep fuzz step reaches; `verify_report.py` reads a report line holding a run after a sharded run's counts; a pass is refused while the newest round holds a reviewer blocker.

**Behaviour.** Decision 612 (a): check S1 (no `STUB` line left in `jjcad`, `tests` or `tools`) runs only in a code change's quick gate, so a pass or hand-off commit can reach origin without it; every gate level runs it. S340 (8): `tests/unit/test_jjcad_fuzz.py` and `tests/unit/test_step_fuzz.py` take the two readers' fuzz tests from `tests/unit/test_fuzzing.py`, each with its lines on `tools/gate_tree_readers.txt`, so `python tools/nightly.py --only fuzz` reaches them. PP69's report: `verify_report.py` fails on a line naming a second run after a run's shard counts; it reads each run on the line. A checker-file item: it is built at xhigh and passes by `item-check` held at its base (decision 601). S342: `tools/mutate_lines.py` scores a mutant that does not compile as a survivor; it scores it as not run, named in its output. Decision 629 (a): `item_check.check` refuses a pass while the newest round's rows hold a reviewer blocker; a further round on the fix replaces those rows (decision 323), and `resolve --decided` naming a decision's number is the only other way past.

**Source.** Decisions 612 (a), 613 (e), 614 (d); S340 (8); `docs/progress/reports/session-pp69-report.md`. Not a Fusion behaviour.

**Tests.**
- A full gate on a tree with a `STUB` line fails check S1; fails first today (the full gate does not run it).
- The deep fuzz step lists the `.jjcad` and STEP readers' tests; fails first today.
- A report line with a sharded run's counts and a second run is read whole; fails first today.
- A mutant that does not compile is reported as not run, never as a survivor; fails first today.
- A pass asked on a scratch record whose newest round holds a reviewer blocker is refused. Fails first today (E16 passed so).

**Hands-on.** None.

**Depends on.** E15b.

### E28. Insert at speed (route B)

**ITEM E28:** Insert SVG and Insert DXF place a large drawing without freezing the window: the work runs in a worker with progress and Cancel, a 10,000-character text drawn glyph by glyph inserts whole, and then the readers' ceiling rises to decision 615 (e)'s rule.

**Behaviour.** S344 (7) measured the Insert command's region split: 1.29 s at about 2,900 pieces, 18.91 s at 20,000, about 20 minutes at 279,649 by the curve. The split and the sketch's build run off the window's thread (architecture rule 12) with a progress line and Cancel; Cancel leaves the sketch as it was (one undo step only when it finishes). The split's cost is brought down until the 10,000-character text places in a time the item measures and states. Then the readers' 20,000-piece ceiling becomes decision 615 (e)'s rule, judged against the file's size, a padded file gaining nothing from its padding (S345 (4)). Mr. Hamilton's J6 (decision 617): a model-space drawing of rational splines costs about 1 to 1.4 s a MB, with no file-size cap; weighed with the ceiling. A drawing that crosses to or from a worker carries no `Spellings`: the read drops it when it ends (an `add` after that starts a new one), or `ImportedDrawing` rebuilds it on arrival (decision 629 (d)).

**Source.** Decisions 290, 615 (e) and 616; S344 (7), S345 (4); architecture rule 12. Fusion's Insert SVG has no documented piece limit: a Confirm row if a limit is found in Autodesk's words.

**Tests.**
- The 10,000-character glyph-by-glyph text inserts whole, the window answering throughout (frame times while it runs). Fails first today.
- Cancel during the insert leaves the sketch as it was. Fails first today.
- A file padded with a comment gets no higher ceiling than the same file without it. Fails first with the ceiling judged on raw size.
- A drawing pickled and loaded, given a new string, returns that string's own name. Fails first today.
- Through the MCP path, Insert DXF of a large drawing places it and the design read back through a read tool holds its pieces (the charter's AI parity, decisions 619 and 620).

**Hands-on.** A step of the chunk's script: Insert SVG on the large text, the progress line read, Cancel, then a whole insert.

**Depends on.** E15.

### E29. Damaged design files and three older faults (route B)

**ITEM E29:** A design file whose spline or arc is damaged is refused in words, so opening one never ends or stalls JJ CAD, and the two other faults of S358 (1) are fixed at their root cause.

**Behaviour.** (a) *The crash (first).* `f14f95eedfbc4bed.jjcad`: a spline's knot multiplicities no longer fit its poles (five of them for four knots, summing to 15, where six poles of degree 3 ask 10), and PlaneGCS reads past its arrays (`point_on_bspline`; an access violation, unsaved work lost). `document.check(built=False)`, which the open asks before anything is built, gains a rule for every `spline` and `bspline`: a whole degree from 1 to 25 (OCCT's `BSplCLib::MaxDegree`); two knots at least, each greater than the one before; as many multiplicities as knots, each 1 or more and, between the ends, none past the degree. Open: the first and the last multiplicity are each degree + 1 (on a degree 1 curve 1 is taken too: Insert DXF stores one so), and poles = their sum less degree + 1. Closed: the first and the last are equal and not past the degree; poles = the sum less the last one, and no fewer than degree + 1 less the first. A fit-point spline: two fit points at least, as many parameters as fit points, each parameter inside the knots' range, `splines.knot_index`'s rounding kept (1e-9 x max(1, abs(u))); on a closed spline below the last knot, with no rounding there. ("Their sum" is the sum of all the multiplicities.) One function in `core/sketch/splines.py` holds the rule; `Sketch.check` asks it, and `add_spline` and `add_bspline` ask it before `_bspline`, a coded error in place of the call. A degree or a multiplicity that is not a whole number is refused where it is read (`_spline_from`, `_bspline_from`). `_c_coincident` starts a point on a closed spline at the first knot where the nearest parameter is the last one. (b) *The hang.* `bef7ea1c57e4545b.jjcad`: an arc's end angle is 4294967296, and `SubEdge.points` samples every turn of it. The same check refuses an arc of more than 1,000 turns, which no drag reaches (38,000 sample points, 12 ms); an arc between one turn and that is JJ CAD's own work and opens. Then the entity fields one count or one loop is sized by are searched for the same fault, and the S-entry names each with its bound. (c) *Scale* (Q30; `test_modify_random_order.py`, seed 194772, step 45): two lines scaled about a point leave a sketch that does not solve again, and the commit safety net refuses it. Root cause first; Scale then does it, or refuses in its own words before the edit is made where Fusion would refuse too. (d) *The STEP file* (`084b68a36d715197.step`): OCCT in the import's worker reads it or never ends on it, from one try to the next (22 of 72 tries stopped at 5 s). The worker's limit and Cancel hold it as architecture rule 10 means; the product is not changed for it unless the root cause is JJ CAD's. The file is kept as `tests/data/unsteady.step`, outside `tests/data/fuzz/step/`. Its test passes on today's code and is seen failing with the worker's limit stubbed out. The fuzz takes the import's own time refusal as a refusal, and the S-entry says so. (e) *The wound arc.* A drag of an arc's end past its start stores more than one turn: its sampled line then goes round the whole circle and the kernel's edge is the other way round (1.353 turns: an edge of 0.647 of the circle). Root cause first; a solved arc and elliptical arc then stay within one turn of their other end, as `Arc.set_point` keeps them, and a stored wound arc opens as the arc its ends and its way round say.

**Source.** S358 (1); Q30, Q31; decisions 333, 586 (a), 643 and 644; Mr. Hamilton's R1 to R9 (`hamilton-log-2026-12-23.md` section 1 on the records branch). Not a Fusion behaviour but (c): Autodesk's Sketch Scale page is read before its refusal is worded.

**Tests.** Each seen failing first; one that crashes or hangs today runs its reading in a process of its own.
- The two design files join `tests/data/fuzz/jjcad/` with their fix and are refused with `file.check`, the sketch and the entity named, within a second, the open design and its unsaved change as they were.
- One damaged spline for each clause of the rule, open and closed, is refused; every spline and arc in `tests/data` and in each spline tool's own result passes it.
- 2,000 splines through random fit points (a fixed seed), open and closed, each pass the rule; seen failing with the rounding taken out.
- The start parameter of a point put on a closed spline at its seam is below the last knot, for 200 such points.
- An arc of 300 degrees, its end dragged 80 degrees on past its start, saved and opened, reads 20 degrees (about 20.1); the elliptical arc's drag past its start commits; an arc of 380 degrees in a file opens.
- The solver handed such a spline answers a coded error and the process lives.
- Seed 194772 passes (it alone fails first), and the 40 seeds after it still do.
- The STEP file under a 5 s limit, 12 tries: each ends read or refused in words.

**Hands-on.** `p25c1` gains a step: with an unsaved change, File > Open of the first file by real input shows the sentence, and the design is still there.

**Depends on.** E15, E28.

### E8d. The AI path opens and keeps a design whole (route B)

**ITEM E8d:** Through the MCP add-on a saved design opens with its bodies and sketches and is saved back as it was but for the edit; an export never replaces a design; unsaved work survives the client's leaving.

**Behaviour.** Mr. Hamilton's gate on the MCP path (decision 631; `hamilton-log-2026-12-16.md` section 1 on the records branch, rows Q1 to Q3, Q6, Q7, Q9 and Q11). (a) *Q1.* `server.start` loads the plug-ins into a registry of its own while a file is read against the process's default one, so every feature opens as a placeholder and a save writes `W = d1 * 2` as `60`. One function makes the session for both launches (the registry, the plug-ins, the preferences, the first design's unit, the crash reports), called by `app.build` and by `server.start`. `Session.open` and `open_recovered` on a session whose registry is not the one `Document.deserialize` reads answer a coded refusal that says the fault is JJ CAD's. (b) *Q2, a change to decision 307 (b) (decision 643 (c)).* Export DXF and Export SVG refuse a path that is the open design's own file (`os.path.samefile`), on every path and every start option, before anything is written: `command.params.invalid` on `path`, "Export DXF writes a drawing: part.jjcad is this design's own file. Give the drawing another name." The exemption stands for Save As alone. (c) *Q3.* The server writes the open design's recovery copy as the window's timer does (`Session.recovery.write()`): `recovery_minutes` after the design first had something unsaved, or since the last copy, looked at on the server's own loop as the window's timer does, a call or none; and in a `finally` when its input closes; at its end it leaves the copy and gives up its lock (`recovery.close(keep=True)`), so the window's next launch offers it. `running` gains the copy's time, or why there is none; a start with no folder says there that nothing can be saved. The server installs both crash reports. (d) *Q6.* The server reads the person's preferences and starts its designs in his unit; an MCP client's `app.preferences.set` holds for the server's own run and is never written to `preferences.json`, its `problem` saying so; the three rows of the AI-parity list say what is so. (e) *Q7.* `where` refuses, from its text alone, a path on a drive or a share no start folder is on, before the file system is asked. (f) *Q9.* `schema._is_number` answers no for a whole number too large for a float, and `Host.call` checks the arguments inside its `try`. (g) *Q11.* The server logs to `jjcad-mcp.log`; two servers at once (decision 589 (b)) share it, and the S-entry says so or cures it.

**Source.** Decisions 307 (b), 589, 619, 631, 643 and 644; the rows named, whose fix texts hold where this is silent, and W1 to W5 of `hamilton-log-2026-12-23.md` section 1. Not a Fusion behaviour.

**Tests.** Each seen failing first; "through the server" is the SDK's client on the server as a subprocess, as its tests run it now.
- Through the server, a design made as the window makes it (Sketch1 with `d1`, `W = d1 * 2`, Box1 of length `W`): `open` answers with an empty message and the summary reads its body and its sketch; after an edit and `save` the file holds `W` as written and an `owner` on every feature.
- `open` of a copy of `tests/data/free_outline.jjcad`, then `export` of Sketch1 to DXF: the answer reads 2 entities and the file holds one LWPOLYLINE of 1001 points and one LINE.
- Through the server, `open` of E29's two files answers `isError` with `file.check`, and the next call answers.
- The session `app.build` makes and the one `server.start` makes have the same registry, preferences and first unit.
- A session on a registry of its own refuses `open` and `open_recovered` with the code.
- `export` (DXF and SVG) to the design's own file is refused on a default and on an allow-destructive start, the file byte for byte as it was; from the window by real input, the Export dialogs given that name show the sentence and write nothing.
- Three edits, the client leaves: one copy in the recovery folder, which opens to the three; a saved design leaves none.
- On a data folder whose preferences say `in`, the first design and `new_design` answer `in`; `app.preferences.set` through the server leaves the file's bytes as they were.
- `where(r"\\203.0.113.7\share\x.jjcad", (work,))` answers "outside" with `os.path.realpath` stubbed to fail the test if that path reaches it.
- `10**400` for `solid.box`'s length: `command.params.invalid` from `Session.execute`, an `isError` result through the server; it joins `test_hostile.py`'s values.
- A server's start writes `logs/jjcad-mcp.log` and adds no line to `logs/jjcad.log`.

**Hands-on.** `p25c1` step 6 gains the other direction: the server opens a design the window saved and names its sketch and its body.

**Depends on.** E8, E12, E13, E29.

### M-R36. The tidy-up before the close-out (route B)

**ITEM M-R36:** Each open point the decisions file leaves for the planner chat before the close-out is fixed test first or answered with its reason, so the close-out starts with none open.

**Behaviour.** Decisions 613 (f), 614 (e), 615 (g), 617 (f), 629 (c), 630, 631 (d) and 640 (b). The rows, each read at its source first: S338's run id; S338 notes 14 and 15; S332 (5) and (12); S337 (3); S336 row 15; S333's item; S334 row 3; `StepImport` given a relative path (S339); the per-worker memory cap as a KB note (S342); the quick gate's tier for a change under `jjcad/kernel` reaches `test_errors`' count of raise sites (run 1354; S346 (9)); the quick gate's tier always runs `tests/unit/test_gate_reach.py`, `tests/unit/test_errors.py` and `tests/unit/test_app_data_guard.py` (runs 1386, 1390, 1392; decision 640 (b)); `bezier_spans` (Export SVG) asks the approximation with the reach floor (S346 (9)); the item routine's step 3 no longer says a reviewer blocker can be answered in writing (M61; S349 to S351); `items.py pass`'s refusal for an unstamped record names `base_judge.py record-check`, the command that works; the deep fuzz step's run time with the two readers added is measured and stated in `docs/testing/`; `make_prompt.py --no-merge` leaves the MERGE block out of a prompt that holds the last listed item while the planner chat still has items to place (decision 629 (g) asked for none and PP73's and PP74's prompts carried one). A row that is a code change is a test seen failing first; a row answered without a change is one line with its reason in the item's S-entry. A checker-file item: built at xhigh and passed by `item-check` held at its base (decision 601).

**Source.** The decisions and S-entries named; `docs/progress/reports/session-pp74-report.md`. Not a Fusion behaviour.

**Tests.**
- A change under `jjcad/kernel` brings `test_errors`' raise-site test into the quick gate's tier; fails first today.
- A change under `docs/` alone brings the three tests of decision 640 (b) into the quick gate's tier; fails first today.
- `make_prompt.py --no-merge` on a list whose last open item is in the prompt writes no MERGE block; fails first today.
- Each other code row's own test, named in the item's S-entry.

**Hands-on.** None.

**Depends on.** E28.

### M-R26. Red runs fail fast (route B)

**ITEM M-R26:** A gate runs the changed and recently red tests first and stops on a red first phase, logging that the rest was not run; a green first phase runs everything else selected.

**Behaviour.** "Recently red" as M-R16 (b) defines it (red in this PC's gate runs within the 3 days before). Mr. Hamilton's H3 fix text, the part that binds: "A run stopped after phase one logs 'phase one failed; the rest not run' in `runs.jsonl`." A stopped run's count is never read as the whole count (`verify_report.py` and `items.py` refuse it as a pass record). Phase two never drops a test the selection held. Its detector: the share of red runs that failed only in phase two, against M-R16 (b)'s twelve red runs (`docs/testing/method-baselines.md` (b)): 8 of 12 had no failure in a changed or recently red test (4 had one, 2 of them every failure); 5 of 30 failing tests (17 percent), 12 of 30 (40 percent) read the looser way. 27 and 50 percent are the first count, corrected there. Since item M-R24 (S328; added by session PP64, for the planner chat to confirm) its detector, `tools/gate_tier.py`'s `_passed`, reads a failed full or screen level whose failed tests are all named as one that every other UI test file passed in: a gate that stops on a red first phase therefore marks the files it did not run in its `.gate/runs.jsonl` line, and `_passed` reads that mark, with a test seen failing first.

**Source.** Decisions 549, 559 (c); `method-plan-2026-12-02.md` P3 and revision 2; `hamilton-log-2026-12-02.md` section 2, H3; `docs/testing/method-baselines.md` (b). Not a Fusion behaviour.

**Tests.**
- A scratch gate with a failing changed test stops after phase one and logs the line; seen failing with the stop stubbed out.
- A green phase one runs every other selected test; the count equals the selection's.
- A stopped run is refused as a pass record.

**Hands-on.** None.

**Depends on.** M-R25.

### M-R27. The records: tokens, usage, holds, effort (route B)

**ITEM M-R27:** `item_check.py record` counts tokens once per request; each item's pass writes its tokens and allowance; `items.py metrics` leaves `held` out of decision 113's mean; the record names an agent that ran below its file's effort.

**Behaviour.** (a) The token count matches the transcript's per-request figure (about half today's, 555 (b)). (b) At `items.py pass`, `usage_report.py --by-item` writes the item's row to the progress log. (c) `held` joins `waited` outside decision 113's mean (556 (c)). (d) An agent whose as-run effort (`as_run.py`'s record) is below its agent file's `effort` is named in the check's record and the report: a note, never a refusal (decision 535 unchanged; S283 rows 10 and 14). (e) `item_check.py record` keeps each round's token count beside that round's rows; a later round never replaces an earlier round's figure. (f) The item routine `.claude/skills/item-done/` carries `python tools/base_judge.py status <id>`'s ordinary-addition lines into each item-check brief and the report's item row for an item whose diff touches a file in `JUDGING_FILES` (decision 560 (d)). (g) `python tools/usage_report.py --session <id> --stages` prints the "Usage by stage" table of decision 579 (a) from the session's transcript and the progress log (setup; each item's build; each item-check round with its agents' tokens; each fix stretch; the hand-off), each row its requests, cached re-reads, new input, output and the context percent at its end, the rows adding up to the session's usage line; the hand-off report copies it.

**Source.** Decisions 535, 555 (b), 556 (c), 559 (d); S274 (3), S283; decision 579. Not a Fusion behaviour.

**Tests.**
- Each of (a) to (d) on a scratch transcript or record, each seen failing with its part stubbed out.
- Two rounds recorded for one item read back with both figures. Seen failing first.
- The item routine's brief for an item touching a listed file carries the status lines: seen failing with the step left out.
- `--stages` on a scratch transcript and log prints each stage's row and rows that add up to the session's total, seen failing with the split stubbed out.

**Hands-on.** None.

**Depends on.** M-R33.

### E15. Import hardening (route F)

**ITEM E15:** A crafted SVG or DXF cannot stall or exhaust the app: a multiplying `use` fan-out and an entity expansion are refused in one sentence within a second, and the Insert SVG preview drags at 14 frames a second or better on 2,000 Beziers.

**Behaviour.** A cap on the drawn elements a file expands to, with the count in the refusal's sentence, set from what the import handles within its time test; ROADMAP's "thousand-fold fan-out" is superseded, because a thousand copies of one path is a legitimate drawing and is read in 6 to 10 ms today (S6); the crafted case is a multiplying one (16 levels of two make 65,536 copies from 1,173 bytes, read in 0.57 s today). The same cap for a DXF's nested blocks. An own guard on expansion below expat's 8 MiB threshold (a 404-byte file gives 800,000 lines today), which leaves an Illustrator file's plain entities read; no `defusedxml` (decision 188). The preview's drag re-transforms cached polylines. The imported arc's centre is held to a stated bound where a later step leans on it (S141).

**The file-bytes kit, two more readers (decision 586 (a)).** E20's kit (`tests/fuzzing.py`) is extended to the `.jjcad` reader and to STEP through its worker, with E20's short and deep profiles and its kept-file folders (`tests/data/fuzz/jjcad/`, `tests/data/fuzz/step/`). It gains the three mutations it lacks: appended garbage; every truncation length of a file up to 1,024 bytes; a per-file time budget below the hang limit, a file over it kept as slow. Each is seen failing first. The method's source is SolidCraft's `crates/testkit`; no code is copied, so no NOTICE.

**STEP limits (decision 586 (a), the study's second row).** A STEP file past the import's cap is refused whole in one sentence, never read part-way. The import worker runs under a memory cap (`jjcad/core/jobs.py` declares `ProcessMemoryLimit` and never sets it), so a file that would exhaust memory ends in a refusal and a freed worker, never a stalled PC.

**Crash dumps (decision 614 (b)).** A crash the import contains (its worker dying in OCCT on a damaged file) leaves no dump in the run's crash-dump folder, so a dump there again means a crash nobody expected; the report names how many kept files crash OCCT. No checker file and no workflow change.

**The work counted as it is done (decision 615 (c)).** Each limit counts what its reader does while it does it: the DXF read makes no copy it throws away and copies no kind it skips; the SVG walk marks every element it reaches, once, at any depth, with an element cap beside the character cap. A cost a reader adds cannot sit outside the count; S343's rows are each a test.

**The ceiling (decisions 615 (e) and 616 (b)).** The readers' limit is a fixed 20,000 pieces, as before E15: a file's size does not raise it, so no drawing inserts slower than it did. E28 makes Insert fast and then raises it.

**Source.** S134, S135, S138 and S141 of chunk 6. Not a Fusion behaviour.

**Tests.**
- A crafted SVG whose nested `use` passes the cap is refused in one sentence within a second; a thousand copies of one path are still read. The first fails today (it is read); the second is seen failing with the cap stubbed to a hundred.
- A crafted file growing a hundredfold under expat is refused below 8 MiB. Fails first today.
- The Insert SVG preview of 2,000 Beziers drags at or above 14 frames a second (a timing test, the faster of two). Fails first: 71 ms a move in S138.
- A tiny arc of a large radius re-reads with its centre inside the bound. Fails first on S141's figure.
- The `.jjcad` and STEP readers each have a fuzz test whose faulting files are kept and replayed, as DXF's and SVG's are; each fails first with its reader left out of `EXTENSION`.
- Appended garbage, the truncation sweep and the per-file budget each find a planted fault: seen failing first with that mutation stubbed out.
- A STEP worker that passes its memory cap ends in a refusal sentence and the worker gone. Fails first today (no cap is set).
- The replay of the kept files leaves the crash-dump folder empty. Fails first today (two `python.exe` dumps a run since run 1325).
- Each of S343's rows (rows 3 to 11) is a crafted file refused in one sentence within a second. Fails first today on each row the count does not see.

**Hands-on.** `p25c1` step 8.

**Depends on.** E6a.

### E15b. The DXF reader's layer names (route B)

**ITEM E15b:** The DXF reader decides each distinct layer name once, so a long layer name on a block reference costs its length once, never at every drawn copy; a file of nested references with no cycle is refused as too large, never as holding itself.

**Behaviour.** Mr. Hamilton's gate on E15's pass (decision 617; `hamilton-log-2026-12-14.md` section 1, J1 to J5, on the records branch). J1: `_read_dxf` folds every drawn entity's layer name (`jjcad/core/sketch/dxf.py:827-829`, decision 167's construction-layer test), and a block's lines on layer 0 take the reference's layer; 19,800 lines of one MINSERT read in 0.47 s with a short name, 5.33 s with a 1,000,000-character ASCII name and 64.92 s with a non-ASCII one (2 MB), and no count measures it. Each distinct layer is folded once (a set and a dict); the casefold stays, so a name that folds to "construction" at another length still gives construction lines. Then the DXF walk and `_read_dxf` are searched for any other per-piece work on a string the file holds once, and the S-entry says none is left. J2: nested MINSERTs with no cycle overflow `drawn_by`'s product to infinity and are refused as "a block in it holds itself"; the cycle is marked where it is found (`sums.cycle`), and any other total past the most or not finite is refused as drawing more than 20,000 pieces. J3 and J5, records, in the item's first commit: `spike7.py` and `spike7.out` under `tools/spikes/e15/` with the 9.48 s run's script and output, or that figure struck from S346 (6); E15's ledger names the product commits of `6e3ed98..f926bec`.

**Source.** Decisions 167, 615 (c) and 617; Mr. Hamilton's J1 to J5. Not a Fusion behaviour.

**Tests.**
- A MINSERT of 198 places of a 100-line block on layer 0, its own layer a 200,000-character U+00C9 name (about 400 KB), is read within a second with its 19,800 lines on that layer. Fails first today (about 13 s).
- A reference on layer "CONSTRUCTION" still gives construction lines (decision 167).
- Blocks nested 40 deep, each one MINSERT of 32,767 by 32,767 of the next and no cycle, are refused as drawing more than 20,000 pieces. Fails first today (refused as holding itself); the self-holding tests unchanged.

**Hands-on.** `python tools/handson_check.py --chunk p25c1 --steps 8` by real input at the item's end, every view read (J4).

**Depends on.** E15.

### E16. The licensing rule's test (route B)

**ITEM E16:** A test proves that no GPL or AGPL distribution is imported into the JJ CAD process, every installed distribution is pinned and listed with its licence, and the hands-on driver's two GPL helpers are recorded as test tooling outside the app.

**Behaviour.** The test imports every module of `jjcad`, maps the loaded modules to their distributions through `importlib.metadata` and asserts that none is GPL or AGPL, against an allowed list named in the test (LGPL allowed: PySide6 by its LGPL arm, planegcs). The 33 installed distributions that are neither pinned nor listed (a.3) are given their rows in `docs/kb/licences.md` and pinned exactly, but for the ten that no pin requires, which are listed and not pinned: a pin would add them to every install (S348 (1); decision 629 (b), item E16b). MouseInfo and PyMsgBox (GPLv3+, required by PyAutoGUI) are imported by the hands-on driver's process, never by `jjcad`: recorded so, and held by a test that `jjcad` imports no `pyautogui` (the plan's question 2 for Dwayne). Answered 2026-11-14 (decision 304, Dwayne): the two packages stay as test tooling, run in the hands-on driver's process and never in JJ CAD's; they are recorded as such in `docs/kb/licences.md` when this item is built, and this item's test shows the JJ CAD process never loads them. The close-out session's item, as ROADMAP has it.

**Source.** Decision 196; CLAUDE.md's licensing firewall. Not a Fusion behaviour.

**Tests.**
- The import test, seen failing first with a GPL stub distribution on the path.
- Every installed distribution is pinned or listed. Fails first today (33 are not).
- `jjcad` imports no `pyautogui`. Seen failing on a planted import.

**Depends on.** E8, E12.

### E16b. The licensing test on any machine (route B)

**ITEM E16b:** The licensing test gives one verdict on the PC and on the hosted runner: on CI it reads only JJ CAD's own requirements followed through, so the runner image's own tools never enter it.

**Behaviour.** Mr. Hamilton's gate on E16's pass (decision 629; P2, P3, N1 and N3). Runs 1365 and 1367 went red on what the hosted runner's image holds beside pip, not on JJ CAD. With `GITHUB_ACTIONS` or `CI` set, the pinned-or-listed test reads as installed only `jjcad`'s own requirements with its installed extras (`dev`, `mcp`), followed through (`metadata.distribution("jjcad").requires`, then each requirement's own); with neither set it reads the whole environment as today. `RUNNER_TOOLS` goes. The page's paragraph on the runner's tools says so, and says that a row only listed is checked for its version on the PC alone. The SPEC's sentence on distributions listed and not pinned reads as the ten that no pin requires (the subagent's row 8, option (b)). In `docs/kb/licences.md`, matplotlib's row adds: "the field also lists the code it bundles, FreeType under FTL OR GPL-2.0-or-later, taken under the FTL (`tests/unit/test_licensing.py`'s `ARMS`); the FTL asks for a credit in the documentation of anything that ships it".

**Source.** Decisions 196 and 629; S348. Not a Fusion behaviour.

**Tests.**
- A stand-in distribution on the path that no `jjcad` requirement brings is named with `GITHUB_ACTIONS` and `CI` unset, and not named with `GITHUB_ACTIONS` set. Fails first today (it is named on both).

**Hands-on.** None.

**Depends on.** E16.

## Method items (decision 312)

Added 2026-11-15 by session PP5's first docs commit (decisions 312 and 315; S35). The seven method items of the model-routing proposal and of decision 315, in the order they are built: M-R3, M-R7 and M-R5 before item E3b; M-R4 once two sessions' reports carry M-R5's figures; M-R1, M-R2 and M-R6 after item E15 and before the close-out. Each is route A, tier 2. Under each heading the first paragraph is the outcome in short (the prompt's ITEM line); the paragraph after it is the planner chat's own text, word for word, with the outcome, the failing test and the guard. A method item logs its M-entry (decision 137). Amended 2026-11-15 (decision 316): M-R1, M-R2 and M-R6 are built right after session PP6. (Decision 318): the method items are route B.

### M-R3. Subagents with their own models

**ITEM M-R3:** Three read-only subagents with their own models (`reader`, `view-reader`, `researcher`) are committed, the reviewer runs at xhigh, the settings file pins Fable 5.2's effort, and CLAUDE.md's Subagents rule says which work goes to which.

**M-R3. Subagents with their own models.** Outcome: `.claude/agents/reader.md` (Haiku 5.5 at low), `view-reader.md` (Opus 5.5 at medium) and `researcher.md` (Opus 5.5 at high) exist, from the drafts in `.gate/model-routing/agents/`; `.claude/agents/reviewer.md` gains `effort: xhigh`; `.claude/settings.json`'s `modelSettings` gains the Fable line of decision 313; CLAUDE.md's Subagents rule names the three and says which work goes to which. Failing test first: the test that holds the `modelSettings` line (`tests/unit/test_session_start.py`) asks for both lines and fails on today's file; a new test reads each agent file's frontmatter and fails while a file is missing or its `model`, `effort` or `tools` line differs (no agent but the reviewer may hold a tool that edits or runs). Guard that still holds: decision 142 (they read, the session edits, commits and pushes); the reviewer's own guard hook; a wrong MATCH from `view-reader` is covered by its UNSURE rule and by the planner chat's check of every promoted view. One limit: `docs/kb/07-tricky-code-solutions.md` is still read by the session itself until M-R4 says otherwise.

### M-R7. No compaction, held by a hook

**ITEM M-R7:** A committed `PreCompact` hook refuses every compaction in the jjcad folder, manual and automatic, with a one-line reason, so a session never loses its early content to a summary; CLAUDE.md's hand-off rule names it.

**M-R7. No compaction, held by a hook.** Outcome: a `PreCompact` hook in `.claude/settings.json` (`tools/hooks/no_compact.py`) exits 2 for `manual` and `auto` with a one-line reason; CLAUDE.md's hand-off rule names it. Failing test first: a test runs the hook with a `PreCompact` input for each trigger and fails while it does not exit 2; the test that holds the settings file's hooks fails while the entry is missing. Guard that still holds: invariant 10 (a hook is added, none removed or bypassed); decision 285's lines; the reviewer reads the change before any real-input run.

### M-R5. Usage in the report

**ITEM M-R5:** `tools/usage_report.py` prints a session's requests, peak context, cached re-reads and output from this PC's transcripts, the session and its subagents apart, by model and effort; each report's first lines carry the figures and `verify_report.py` checks the line.

**M-R5. Usage in the report.** Outcome: `tools/usage_report.py` (from the draft; it reads this PC's transcripts and writes nothing outside `.gate/`) gives a session's requests, peak context, cached re-reads and output, the session and its subagents apart, by model, with the effort the transcript shows; each report's first lines carry those figures and `verify_report.py` checks the line is there. Failing test first: a small transcript fixture in `tests/data` whose totals the tool must print exactly, with a subagent's requests kept apart from the session's and a session of two effort values shown as two; `verify_report.py`'s test fails on a report without the usage line. Guard that still holds: invariant 5 (a figure carries its source: the transcript's path and the command); the tool only reads `~/.claude/projects`.

### M-R8. Where the gate's time goes (route B)

**ITEM M-R8:** The full gate, the small-screen gate and the hosted UI shards each list their 20 slowest tests with times and causes; the tests that hold most of the time are fixed without changing what they check; the gate's minutes before and after are the evidence.

**M-R8. Where the gate's time goes.** Added 2026-11-16 (decision 326). Outcome: `python tools/gate.py full` and `screen` each run once with pytest's `--durations` report kept in `.gate/` (the gate's own option or a flag it passes through), and one hosted run's UI shards and headless job with the same report in their logs; the 20 slowest tests of each listed in `docs/testing/` with their seconds, set-up against call time, and the cause of each (a fixed sleep, a window made per test where a fixture could be shared, a wait on a timeout that always runs out, a file or kernel build repeated); the cause of the jump the research note calls CI3 (43 UI tests added 530 seconds between runs 764 and 775) named or shown gone; what a code change's quick gate runs and why it takes about 15 minutes (decision 261) set out the same way. Then the fixes, largest saving first, each one keeping what its test checks: a sleep becomes a wait on the state it waited for, a repeated set-up becomes a shared fixture where the tests do not change what they share. A fix to a test that judges pixels or timing is reviewed (the reviewer's round); a test that would have to check less to run faster is left as it is and listed. Failing test first: none for the measurement; a changed test is still seen failing with its feature stubbed, as before. Evidence: the full gate's and the quick gate's seconds before and after, from `.gate/runs.jsonl`, and the hosted run's. Guard that still holds: invariant 4 (real input, pixels, no test moving the real pointer); no test dropped, skipped, marked slow or moved out of a gate; no new dependency and no change to which gate runs when: each such saving found is written up with its figure as a proposal for Dwayne, not built. M-entry for any change to `gate.py` or the workflow.

### M-R4. A lighter start (route B)

**ITEM M-R4:** The context reading after setup falls from 11 to 19 percent to under 8, shown by M-R5's figures on two sessions before and two after; the reading list's content is unchanged, only how much of it enters the session.

**M-R4. A lighter start.** Outcome: the context reading after setup falls from 11 to 19 percent to under 8, shown by M-R5's figures on two sessions before and two after. Likely means: KB look-ups through `reader` (it returns the entries and line ranges that bear on the item; the session reads those ranges), command output kept in `.gate/` with its tail read, `ROADMAP.md` by its phase's lines. Failing test first: a test over the session brief (`tools/session_brief.py`) and the Read first list that fails while the brief's text is over its new size budget; the measured before and after go in the item's evidence. Guard that still holds: the reading list's content is unchanged, only how much of it enters the session; the index of `docs/kb/07-tricky-code-solutions.md` is still read whole by the session, so a known trap is never missed because a subagent left it out; the reviewer still reads the change against the SPEC.

Amended 2026-11-16 (decision 325): passed on its own measured evidence by the session that builds it; the two following sessions' after-setup readings are read by the planner chat, and a reading of 8 percent or more reopens the item.

Amended 2026-11-17 (decision 340): measured by the repository's own share, the reading at the end of setup (before the planner file and the first docs commit) less the session's first request, under 3 percent of the window; the first request is reported beside it; built after E5f and E20.

Amended 2026-11-18 (decision 345): built right after E5f.

### M-R9. The tests are shown able to fail (route B)

**ITEM M-R9:** At an item's end, before the reviewer, mutmut runs on the lines the item changed in `jjcad/core`; each surviving mutant goes to the reviewer as a finding; every pixel-judging check carries a proof that it fails when its subject is drawn blank.

**M-R9. The tests are shown able to fail.** Added 2026-11-17 (decisions 330 and 333). Outcome: the item routine gains a step before the reviewer: for an item that changed lines in `jjcad/core`, mutmut (pinned already) runs on those changed lines only, one mutant a line, and writes the survivors to a file the reviewer's brief names as read first; each survivor ends as a test that kills it or one line saying why the mutant changes nothing (an equivalent mutant). An item that changed no core line skips the step and says so. `tools/nightly.py` gains an entry point by step (decision 333), so the item routine and a close-out call one step each. Every pixel-judging check added from here on carries its "blanked" proof (the thing it looks for drawn blank, the test seen failing), written in the tests rule of `.claude/rules/ui-and-tests.md`; decision 329's seven corrected checks are its first cases. Failing test first: a test over a small fixture module with one line no test reaches, which must list that line's mutant as a survivor, and one that an item with no core change runs nothing. Evidence: the step's minutes on this session's own changed core lines (or on E5b's, if this session changed none), reported; over about 5 minutes an item, say so with the figure: the item still passes and the budget comes to the planner chat. Guard that still holds: no gate check is removed (decision 328); no new dependency; the reviewer's one round (decisions 138 and 323). M-entry for the routine's change.

### M-R10. The tests are guarded from their builder (route B)

**ITEM M-R10:** A commit that changes an existing test's assertions together with product code says why, and the reviewer reads that report first; the reviewer's brief names the four routes of a bent test; a test that disagrees with the SPEC stops as an open point.

**M-R10. The tests are guarded from their builder.** Added 2026-11-17 (decision 331). Outcome: (a) the commit guard reports (it does not block) a commit that changes or removes an assertion in an existing test while it also changes a file under `jjcad/`, unless the commit message holds a line starting "Test changed:" with the reason; the report is kept where the item routine hands it to the reviewer as read first; a new test, a renamed fixture or a moved line raises nothing; a wrongly raised report is a fault to fix (invariant 10). (b) The reviewer's brief names the four routes: an expectation edited to fit the code, a comparison made always true, state kept to answer a test, an input special-cased. (c) CLAUDE.md's tests rule gains: "When a test and the SPEC disagree, stop and write it as an open point; bend neither." Failing test first: the guard's test over three made commits (an assertion changed with product code and no reason: reported; the same with its "Test changed:" line: not reported; a new test with product code: not reported). Guard that still holds: no test is hidden from or made read-only to the builder; the hooks are changed by the rule of invariant 10 (root cause, a failing test, an M-entry). M-entry for the guard's and the brief's change.

### M-R11. The counts that only rise (route B)

**ITEM M-R11:** One tracked file holds the number of tests by suite and of goldens; the gate fails when a count falls unless the same commit lowers the file with a line saying why, and the report check lists every lowering.

**M-R11. The counts that only rise.** Added 2026-11-19 (decision 355). Outcome: a tracked file (its place the builder's) holds the collected test count of each suite (unit, golden, regen, ui) and the count of test goldens and of hands-on goldens; the gate compares each run's counts with it and fails on a fall; a commit may lower a figure only together with a line in the file saying why, and `verify_report.py` lists each lowering since the session's base for the planner chat; a rise is written by the tool at the item's pass. The floors that exist (the replay check's `FLOOR` and groups, the untyped list, `test_one_way_through.py`, `test_errors.py`) stay as they are. Failing test first: the gate seen failing on a made tree with a test removed, and passing with the lowering line. Guard that still holds: the gate is not weakened (invariant 10); the file never raises a count by hand.

### M-R12. The mutation step on several workers (route B)

**ITEM M-R12:** The item routine's mutation step runs its mutants on several worker processes at once and gives every mutant the same verdict as the one-at-a-time run, so an item's step takes a fraction of today's time with nothing judged differently.

**M-R12. The mutation step on several workers.** Added 2026-11-22 (decision 371). Outcome: `tools/mutate_lines.py` takes the number of workers (its default measured on the RTX PC and never all its cores); each worker works in its own copy of the tree; which tests judge a mutant, the time each mutant is given and the words of a verdict are unchanged; a mutant killed only by a timing test (decision 168's kind) is judged again alone before the kill counts, so a machine under load kills nothing by itself. Proof before it is the routine's way: item E12's mutants (its base to its last commit) run one at a time and on the workers give the same killed, survived and timed-out sets, mutant for mutant; a difference is a finding, and the item does not pass until each is explained; the minutes both ways go in the report. The step still runs beside no gate and no real-input run. Failing test first: a small fixed set of mutants on a made tree gives one verdict table at one worker and at several, seen failing with the workers' copies shared. Guard that still holds: decision 363 (every mutant is run), the reviewer's reading of the survivors' file; no invariant is touched (the gate and the hooks are as they are).

### M-R1. The route is in the records (route B)

**ITEM M-R1:** Each item carries its route (B, C or F) in `items.json` and the SPEC; `items.py list` shows it; `make_prompt.py` takes items of one route and names the route, model and effort in the prompt; `lint_prompt.py` fails a prompt that mixes routes.

**M-R1. The route is in the records.** Outcome: `items.json` items and SPEC headings carry `route` (absent reads A); `items.py list` shows it; `make_prompt.py` takes items of the first open item's route only and writes the route, model and effort in the header and in WHERE YOU RUN (route A: `claude-fable-5-2`, high; route C: `claude-sonnet-5-5`, high); `lint_prompt.py` fails a prompt that mixes routes. Failing test first: a prompt made from an A item followed by a C item must hold only the A item; a hand-mixed prompt must fail the lint. Guard that still holds: the header's body digest; the lint's other 18 checks.

Amended 2026-11-15 (decision 318): the routes are B (`claude-opus-5-5`, xhigh), C (`claude-sonnet-5-5`, high) and F (`claude-fable-5-2`, medium; an item's entry may carry a raised level, high or xhigh, with the reason decision 318 names); absent reads B. `make_prompt.py` writes the route's `/model` and `/effort` lines for Dwayne in the header and the model and effort in WHERE YOU RUN, in place of 'the model decision 294 names'. Failing test first, as written, with a B item followed by an F item.

Superseded 2026-11-15 (decision 318), the ITEM line as first written: "**ITEM M-R1:** Each item carries its route in `items.json` and the SPEC; `items.py list` shows it; `make_prompt.py` takes items of one route and names the route, model and effort in the prompt; `lint_prompt.py` fails a prompt that mixes routes."

### M-R2. The start check knows the route (route B)

**ITEM M-R2:** `session_start.py --task --route` stops when the prompt's route is not the task's; the task checks the session's model and effort against the prompt's header; a session that finds its model's usage out marks it, and that route's prompts run on the other model until the reset.

**M-R2. The start check knows the route.** Outcome: `session_start.py --task --route <A or C>` stops when the prompt's route is not the task's; the task's instruction checks the session's model and effort against the prompt's header, not against a fixed name (today it accepts only `claude-opus-5-5` at xhigh, which decision 294 no longer matches); when Fable is out, a session that finds it so writes `.gate/fable-out` with the reset time and ends, and route A prompts run on Opus 5.5 at xhigh until that time passes. Failing test first: the start check's tests gain the route stop and the header-model check, each failing on today's script. Guard that still holds: stops 1 to 11; the session marks (two tasks never work together); decisions 266 and 269 (the scheduled build task is switched on only by Dwayne).

Amended 2026-11-15 (decision 318): `--route <B, C or F>`; the mark is `.gate/fable-out` or `.gate/opus-out` with the reset time; while `fable-out` stands a route F prompt runs on Opus 5.5 at xhigh if the reset is a day or more away and otherwise waits; while `opus-out` stands a route B prompt runs on Fable 5.2 at medium.

Superseded 2026-11-15 (decision 318), the ITEM line as first written: "**ITEM M-R2:** `session_start.py --task --route` stops when the prompt's route is not the task's; the task checks the session's model and effort against the prompt's header; a session that finds Fable's usage out marks it, and route A runs on Opus 5.5 until the reset."

### M-R6. The planner's check on a schedule (route B)

**ITEM M-R6:** A scheduled task `jjcad-planner-check` verifies a finished session's hand-off as the planner chat does, answers by decision 295's rule into a file for Dwayne, and the build stops three sessions past an answer he has not read.

**M-R6. The planner's check on a schedule.** Outcome: a scheduled task `jjcad-planner-check` (Opus 5.5 at high; one line and an end when there is no new hand-off) verifies a finished session's hand-off as the planner chat does, writes `.gate/planner-ok`, and works to decision 311: answers by decision 295's rule into `.gate/planner-answers.md`, and a counter that stops the build three sessions past an answer Dwayne has not marked read. Failing test first: the start check refuses a fourth session while an answer is unread, and refuses at once on a point decision 295 keeps for Dwayne. Guard that still holds: decision 101's stop list still stops the build session itself; the planner chat still checks at every message from Dwayne; the first runs are watched before the task is left alone.

Amended 2026-11-16 (decision 319): the task runs at the settings file's level for Opus 5.5, xhigh.

## The step list of `tools/handson/p25c1.py` (part (e))

Each UI item writes its steps into the script as it is built and runs them with `--steps` at its end (decision 186); the close-out session runs the whole script. Every step names its views and its state checks; a step that reads a file reads it from the script's own data folder.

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
| 20 | With an unsaved Box, File > Open of a design whose spline is damaged | the box's sentence names the sketch and the curve; the design, its star and its undo step as they were | E29 |

## ROADMAP.md: the text before and after (part (d))

Not applied by this session: the text is for Dwayne's approval, and the session after it applies it, additions only, each replaced line kept and marked "Superseded 2026-11-14" (as session AP1 applied the close-out plan's changes, S9). Applied 2026-11-14 by session PP2's first docs commit (decision 305; S15 of `docs/status/phase-2-5-decisions.md`).

| # | Where in "Phase 2.5: Engine foundations" | Before | After (added; the old line kept and marked) |
|---|---|---|---|
| R1 | the opening paragraph | "One chunk, branch `phase-2-5`, four build sessions of five items at most and a close-out session" | "One chunk, branch `phase-2-5`, 27 build items in six groups of five at most and a close-out session, 12 to 14 sessions at the measured pace (planning session PP1, 2026-11-14; SPEC `docs/specs/phase-2-5.md`, audit `docs/research/phase-2-5-audit.md`)" |
| R2 | Features, E1 | "every operation one typed, versioned command in `jjcad.api` with a params schema ..." | added: "Built as one record with one `execute` that the window's tools and dialogs call (items E1a, E1b and E5a to E5f): better than Fusion (decision 290), the audit's b.1." |
| R3 | Features, the help records | "extending the `tooltip` field 63 of the 93 registered commands carry" | "... 96 of the 126 registered commands carry (measured 2026-11-14); item E17, built after E5f" |
| R4 | Features, the kernel boundary | "with the 18 files outside it on `main @ 38729a1`" | added: "the same 18 files on `main @ b1910ec`, 135 import statements; a listed file gaining one statement more than its recorded count fails; item E18" |
| R5 | Features, E2 | "the sketch and element ids Phase 2 already keeps, held by one test per claim" | added: "and the three faults the audit found fixed first: a sketch id reused after an undo, body ids renumbered at each regeneration (S49), a feature name that returns after a reload; a profile named by its boundary; the lookup's answer typed for exact, several, suppressed, gone and not-a-handle" |
| R6 | Features, E3 | "(SolidCraft B1's batch rule; one AI message, one undo step)" | added: "kept on the evidence of Inventor's, AutoCAD's, SolidWorks' and FreeCAD's transactions (decision 299; the audit's b.2); items E3a and E3b" |
| R7 | Features, E5 | "the 14 dialog commands and the 48 canvas-tool commands included" | "the 17 dialog commands and the 48 canvas-tool commands included (measured 2026-11-14), and the edits that start from no command today (drags, value boxes, the palette): items E5a to E5f" |
| R8 | Features, E8 | "with the fifteen tools ... on the official MCP Python SDK `mcp` (MIT), pinned exactly (decision 188)" | added: "`mcp` 2.3.0 with `mcp-types` 2.3.0, the specification of 2026-07-28; the SDK requires `jsonschema` (MIT), which decision 188 excludes: Dwayne's answer first. The shape is kept on the evidence of Autodesk's own servers (decision 299; the audit's b.7)" |
| R9 | Features, E9 and E10 | "E9. SolidCraft B12 and B2 recorded ..."; "E10. SolidCraft B3: ..." | added to each: "kept under decision 299 (the audit's b.9)"; to E9: "and the Perpendicular defect the audit found"; to E10: "the audit's hunt found seven flips in 1,386 edits on today's solve" |
| R10 | Tests, E10 | "the chunk 3 spike's case E (a dimension 40 to -40, 0, 0.001, 80 ...) ... seen failing first on today's solve" | "Superseded 2026-11-14: zero and negative values are refused before the solve today, so case E does not fail. The five recipes of the audit's hunt (a triangle there and back, a tangent line, a parallel line, a symmetric pair, a six-line chain) keep every sign or are refused; each seen failing first on today's solve." |
| R11 | Tests, E15 | "a crafted SVG with a thousand-fold `use` fan-out is refused in one sentence within a second" | "Superseded 2026-11-14: a thousand copies of one path is a legitimate drawing. A crafted SVG whose nested `use` passes the cap on drawn elements is refused in one sentence within a second; a thousand copies are still read." |
| R12 | Tests, E14 | "on the per-piece path" | "Superseded 2026-11-14: a pattern is one piece, so the per-piece split does not help it; on the path E14's spike chooses (the seed solved alone, the copies placed from it)" |
| R13 | Pass criteria, the last line | "(`pytest` locally: 2127 at `1cbc166`; the hosted run 540 counts 2109 ...) and every hands-on script of chunks 1 to 6 reads PASS" | "(`python tools/gate.py full` locally: 2805 at `b1910ec`; the hosted run 820 counts 2787, 18 ui tests deselected on the runner) and every hands-on script of chunks 1 to 6 and 6b reads PASS, 700 views" |
| R14 | Hands-on script steps | steps 1 to 9 | steps 1 to 15 as this SPEC's step list |
| R15 | Sessions | the table of sessions 1 to 4 and the close-out | "Superseded 2026-11-14" above it, then this SPEC's table of groups 1 to 6 and the close-out |
| R16 | the order paragraph | "E1 to E6 are blueprint 4.6's six gating items ..." | added: "Built in the SPEC's order: error objects (E6a) and ids (E2) before transactions, because the record of commands needs both; the query commands (E7) before transactions, whose previews answer with a diff; the help records (E17) after the operations, so they are written once." |

## The checks before PLAN passes

**Every ROADMAP feature has its item.**

| ROADMAP feature | Item |
|---|---|
| E1 (the registry; the engine slot; the AutoConstrain seam) | E1a, E1b; the seam in E5c |
| The help records | E17 |
| The kernel boundary | E18 |
| E2 | E2 |
| E3 | E3a, E3b |
| E4 | E4 |
| E5 | E5a to E5f |
| E6 | E6a, E6b |
| E7 | E7 |
| E8 | E8 |
| E9 | E9 |
| E10 | E10 |
| E11 | E11 |
| E12 | E12 |
| E13 | E13 |
| E14 | E14 |
| E15 | E15 |
| An opened STEP model saved as a design | E19 |
| E16 | E16 |
| The hosted ui job in 3 shards | M-Q |
| Backlog rows P39, P57, P61, P63, P66 | E5c, E17, E19, E19, E5a |

**Every ROADMAP test has its item.**

| ROADMAP test | Item's test |
|---|---|
| E1: the walk over every control; the schema subset; the golden export; `Session.run`'s six callers | E1b (the walk, the callers); E1a (the subset, the golden) |
| The help records: the gate, the export, the card on pixels | E17 |
| The kernel boundary: the planted import, the second site, the list's length | E18 |
| E2: one test per claim; a deleted entity's handle | E2 |
| E3: the failing batch; one undo step; the log; `history.diff` | E3a (the first two); E3b (the last two) |
| E4: a class on every command; `machine` refused; the confirm box | E4 |
| E5: every command with no window; a Line and a Dimension's dump | E5f; E5b |
| E6: a code for every class; no OCCT text; the refused Fillet | E6a (the first two); E6b |
| E7: the box's measure; the snapshot; the diff | E7 |
| E8: fifteen tools; three calls; the failing batch; the allow-list | E8 |
| E9: the DOF before and after; B12's record | E9 |
| E10: case E | E10 (superseded by the five recipes, R10) |
| E16: the import test with a GPL stub | E16 |
| E11: progress, cancel, the click during the import, the crashed worker | E11 |
| E12: the API range; the run mode; the import of `jjcad.ui`; the placeholder | E12 |
| E13: the restore after a crash; the previous file's copy | E13 |
| E14: the 10 x 10 pattern; the 2,000-segment outline | E14 |
| E15: the fan-out; the growth under expat; the preview's frames | E15 (the fan-out as R11) |
| The STEP model saved as a design | E19 |

**Every ROADMAP pass criterion has its item.**

| Pass criterion | Item |
|---|---|
| Every command registered with a schema, a version, a class and the flags; `--export-registry` matches its golden | E1a, E4 |
| Every registered command runs headless and gives the window's state | E5a to E5f |
| Every mutating command runs as preview or commit; a batch is one undo step | E3a |
| No `machine` command from the headless or MCP paths | E4, E8 |
| Every refusal an error object with a code and a plain sentence; none shows OCCT's text | E6a, E6b |
| The stdio MCP server passes its fifteen-tool test | E8 |
| The STEP import on the Job class; the ViewCube click within one second | E11 |
| A manifest read and checked; a saved feature's owner; an older sample opens | E12 |
| Autosave restores an unsaved edit after a forced close | E13 |
| No GPL or AGPL distribution in the JJ CAD process | E16 |
| Every Phase 2 test still passes and every hands-on script reads PASS | every item's full gate; each session's `--all`; the close-out |

**Every item names a test first seen failing**: each section's Tests list says, for each test, what it fails on first (today's code, or the feature stubbed out where today's code already passes). **Every Fusion statement carries its quoted source**: each section's Source line; a source PP1 did not open is marked "not read by PP1" (three: the AutoConstrain blog, the STEP import blog, the Autodesk University handout on flips) and one rests on the research chat's excerpt (forum m-p/5873177, decision 298).
