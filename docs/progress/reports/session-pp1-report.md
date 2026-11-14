# Session PP1's report: Phase 2.5's planning (2026-11-14)

Model: Fable 5.2 (`claude-fable-5-2`) at its default effort for the whole session (decision 294); its read-only subagents ran on Opus 5.5 (S2). Planning only: nothing under `jjcad/`, `tests/` or `tools/` changed. Branch `phase-2-5` from `main` @ `b1910ec`. No merge; no build item started.

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; one worktree, the main checkout; `tools/stream.py where` exit 0, "main checkout ... on main" |
| `git status` | clean at the start |
| HEAD | `b1910ec`, equal to `origin/main` after `git fetch origin` |
| Run 820 | 820 (43596480752), attempt 1, green, 2787 passed (headless 2052 in 397.93 s, ui 735 in 1560.16 s) |
| The install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: "Successfully installed jjcad-0.0.1" |
| `gate.py quick` at setup | 13 passed in 12.03 s |
| The prompt's last line and the addition's last line | both reached the session |

## The commits, their gates and their runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `dfa4fee` | Step 0: decisions 294 to 298 recorded verbatim with the edits the planner chat's file lists (S1); item PLAN added | quick: 13 passed in 10.81 s | 821 (43607329697), attempt 1, green, 2052 passed in 445.65 s, ui skipped |
| `47c7790` | Step 0: STATUS.md trimmed from 143,975 to 23,621 bytes; 440 lines moved word for word into the new `docs/status/phase-2-chunk-6b.md` (the script's check: none missing) | quick: 13 passed in 10.73 s | 822 (43608152896), attempt 1, green, 2052 passed in 274.43 s, ui skipped |
| `90b150b` | Decision 299 recorded verbatim with its five points; its sentence added to the charter's section 2 and CLAUDE.md's Fusion-first rule | quick: 13 passed in 10.12 s | 823 (43608275396), attempt 1, green, 2052 passed in 435.74 s, ui skipped |
| `047572e` | Item PLAN: the audit, the SPEC of 28 items, Dwayne's plan; Confirm rows U116 to U126; backlog rows P76 to P78; S2 to S14 | quick: 13 passed in 9.94 s; full on its tree (record `eadf466a780e`): 2805 passed in 1000.47 s | 824 (43612250075), attempt 1, green, 2052 passed in 479.14 s, ui skipped |
| the closing commit | STATUS.md's section and Next step, the hand-off note, the next prompt, PLAN's pass, this report | full on its tree before this report's copy (record `d65f57dd11b4`): 2805 passed in 1004.02 s; quick on the closing tree after this report's copy | read after the push, in the session's reply |

No red run. Step 0's third part: `gh workflow run upstream-digest.yml` once (run id 43608275088 of the upstream-digest workflow, not a tests run), its issue 3 read: `mcp` 2.3.0 is the latest (MIT, 2026-10-02); PySide6 6.12.0 unchanged; import-linter 2.16 and cadquery-ocp 8.0.1.1.0 exist beside the pins 2.15 and 7.8.1.1.post1; `pytest-split` is not on the watch list; its lessons are kernel material and touch nothing in Phase 2.5.

## Item PLAN: the plan's parts and where each is

| Part | Where | What it holds |
|---|---|---|
| (a) the audit | `docs/research/phase-2-5-audit.md`, part (a) | every Phase 2.5 feature and backlog row (P39, P57, P61, P63, P66) against today's code, each figure with its file, test or command; ROADMAP's old figures beside the new |
| (b) the world-class check | the same file, part (b), sections b.1 to b.9 | the registry, transactions, ids, permissions, errors, queries, the MCP add-on and the help layer beside Fusion, SolidWorks, Inventor, AutoCAD, Onshape, NX, Solid Edge, Creo, Rhino and FreeCAD, each quote with its page; ROADMAP's SolidCraft-born designs each checked (decision 299) |
| (c) the SPEC | `docs/specs/phase-2-5.md` | 28 items in build order, M-Q first; each with its outcome in 45 words at most (33 to 44, counted by `make_prompt.spec_text`), behaviour, quoted source, tests with what each is first seen failing on, hands-on steps, what it depends on; all 28 in `docs/progress/items.json` as todo |
| (d) the order | the SPEC's "The order and the sessions" and "ROADMAP.md: the text before and after" | six groups of five at most and a close-out; three guards on the riskiest change; rows R1 to R16, not applied (S9) |
| (e) `p25c1.py`'s steps | the SPEC's step list | fifteen steps |
| (f) Dwayne's plan | `docs/research/phase-2-5-plan.md` | 1,293 words, with decision 299's table and two open questions |

## What the audit measured (the figures that changed the plan)

| Figure | ROADMAP said | Today |
|---|---|---|
| Registered commands; with a tooltip; dialog commands; canvas-tool commands | 93; 63; 14; 48 | 126; 96; 17; 48 (re-run by the session) |
| Commands that run with no window as they stand | not stated | 12 of 126, by reading |
| Files outside `jjcad/kernel` importing OCP; import statements | 18 | 18; 135 (re-run by the session) |
| A sketch id after an undo | "ids Phase 2 already keeps" | reused: L2, undo, L2 again |
| Body ids | S49 | renumbered at each regeneration, shown by a run |
| A flip on a dimension edit | case E "seen failing first on today's solve" | case E does not fail (refused before the solve); 7 flips in 1,386 edits of a wider hunt |
| The 10 x 10 pattern of a rectangle | 2.1 s | 2,059 and 2,064 ms; the probe 475 to 485 ms against a 50 ms budget; the per-piece split does not help a pattern |
| The hosted ui job | 30 minutes then | 28 min 09 s, 27 min 19 s, 33 min 26 s on the last three; 753 UI tests collected |
| Sessions for the phase | four | 12 to 14 at 2.0 to 2.3 items a session (chunks 6 and 6b) |

## Better than Fusion (decision 290), each with its evidence

| Point | Evidence | Audit section |
|---|---|---|
| One typed command behind the window and the script | Autodesk's page: `execute`'s input "is ignored and exists for possible future use"; Onshape, AutoCAD, Rhino and Inventor run one definition both ways | b.1 |
| A script's group of commands as one undo step that fails whole | Autodesk's page: each call outside a command is its own undo entry; Inventor, AutoCAD, SolidWorks and FreeCAD group and roll back | b.2 |
| A record of commands that replays | Inventor's transcript, NX's journal; none documented for Fusion | b.2 |
| Permission classes enforced by JJ CAD itself | Autodesk's server page documents none; Onshape's scopes; the MCP specification's words on hints | b.4 |
| An error names its code, what is at fault and the fix | Onshape (code, parameters, entities), Creo and SolidWorks (the remedy); Fusion: a number and text | b.5 |
| A conflict's constraints named (built today), the redundant set to follow | SolidWorks, Creo and FreeCAD name them; Fusion's words name none | b.9 |
| An add-on manifest with its API range, licence and permissions | Fusion's manifest id "is not used"; FreeCAD's `package.xml` | the SPEC's E12 |

ROADMAP's designs that came from SolidCraft: E3's batch rule kept on Inventor's, AutoCAD's, SolidWorks' and FreeCAD's evidence; E8's shape kept on Autodesk's own servers'; E9 kept (equal to SolidWorks, Creo, FreeCAD); E10 kept as JJ CAD's own design, since no vendor publishes one.

## The three checks before PLAN passed

| Check | Result | Where shown |
|---|---|---|
| Every ROADMAP feature of Phase 2.5 has its item | 20 features and 5 backlog rows, each with its item | the SPEC's last section, first table |
| Every ROADMAP test has its item | 20 test lines, each with its item; two superseded with their reason (E10's case E, row R10; E15's fan-out, row R11) | second table |
| Every ROADMAP pass criterion has its item | 11 of 11 | third table |
| Every item names a test first seen failing | 28 of 28: each Tests list says what each test fails on first, today's code or the feature stubbed out where today's code already passes | each item's section |
| Every Fusion statement carries its quoted source | each Source line; three sources not read by this session and marked so (the AutoConstrain blog, the STEP import blog, the Autodesk University handout on flips) and one resting on the research chat's excerpt (decision 298's forum reply) | each item's section |

No reviewer round: docs only (decision 138). PLAN passed by `python tools/items.py pass PLAN --commit 047572e` on the full gate above.

## Open questions for Dwayne (two)

| # | Question | Recommended | The other options |
|---|---|---|---|
| 1 | `mcp` 2.3.0 requires `jsonschema` (MIT) and about twenty more permissive packages; decision 188 excludes `jsonschema`. Item E8 waits for the answer | allow them in a separate optional install group used only by the MCP add-on; JJ CAD's own code keeps its own validator | write an own small server with no SDK; or leave the MCP add-on to Phase 3 |
| 2 | PyAutoGUI brings MouseInfo and PyMsgBox (GPLv3+) into the hands-on driver's process, never into JJ CAD's; neither is pinned or listed | keep them, recorded as test tooling outside the app, with a test that `jjcad` never imports them (E16) | replace PyAutoGUI in the driver, at the risk of moving the 700 views |

For the planner chat, not for Dwayne: S13 (an Autodesk support sentence that bears on decision 296's evidence), S9 (rows R1 to R16 wait for approval), S8 (P76 to P78 to place).

## The S-entries (`docs/status/phase-2-5-decisions.md`)

| Entry | What was settled |
|---|---|
| S1 | how four of step 0's listed edits were made where the file left a choice |
| S2 | the subagents on Opus 5.5, the session on Fable 5.2 |
| S3 | the item ids: E1 to E16 kept, steps lettered, E17, E18, E19 and M-Q new |
| S4 | the order where it departs from ROADMAP's |
| S5 | E10's failing-first test: the hunt's five recipes in place of case E |
| S6 | E15's fan-out as a cap on drawn elements |
| S7 | Confirm rows U116 to U126 in the one register |
| S8 | backlog rows P76 to P78, their placement the planner chat's |
| S9 | ROADMAP's before-and-after text not applied |
| S10 | the three files |
| S11 | what "destructive" means |
| S12 | the session count from the measured pace |
| S13 | for the planner chat: decision 296's evidence |
| S14 | two faults found and placed in M-Q and E9 |

## What was measured, read, not measured and not read

| Kind | What |
|---|---|
| Measured by the session itself | the registry's counts, the OCP import counts, the schema and API versions, the pace per session, runs 819 to 824 by `tools/run_count.py`, the plan's and the items' word counts, STATUS.md's bytes |
| Measured by a subagent's script (its output read by the session) | the id reuse and the body renumbering, the 303 refusal sentences (a lower bound), the solver's timings (twice each, on a PC shared with other subagents: indicative), the SVG cases, the flip hunt, the 76 installed distributions' licences, the ui jobs' times |
| Read by the session | `jjcad/api/__init__.py`, `jjcad/core/session.py`, `jjcad/core/commands.py` to line 230, `jjcad/core/sketch/editor.py` lines 64 to 288, the planner chat's file whole, ROADMAP's Phase 2.5, the close-out plan's T1 to T3, the blueprint's section 4, the digest's pins and watch tables, every subagent's findings whole |
| Read by subagents (quotes through a fetch tool's extraction, not byte-checked; SolidWorks' by a script's comparison) | Autodesk's Fusion, Inventor and AutoCAD pages, SolidWorks' help, Onshape's, Rhino's, FreeCAD's source and its wiki copy, Creo's help, the MCP specification and SDK pages, PyPI's JSON |
| Not measured | the three shards' wall time; the 2,000-segment outline's diagnosis today (47 s in S115); on-screen checks of the menu tooltips and of Box from the S search (both by reading) |
| Not read | CATIA's developer documentation and NX Open's reference (behind a login); Autodesk's forums and most of autodesk.com (HTTP 403); the research notes named in the planner chat's file (Project documents, not in the repository) |

## Method changes

None.

## Minors and notes

- The plan is 1,293 words: "two pages at most" was judged by the count, not by a printed page.
- The second full gate ran on the closing tree before this report's copy; the quick gate after it.
- Context at the hand-off: 63 percent, no summary of the context. Fable's weekly usage read 72 percent at the start and 80 percent at the end.
