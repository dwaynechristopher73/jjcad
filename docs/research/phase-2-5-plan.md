# Phase 2.5, Engine foundations: the plan for Dwayne

Planning session PP1, 2026-11-14. The detail is in `docs/specs/phase-2-5.md` (every item, its tests, the order) and `docs/research/phase-2-5-audit.md` (what the code holds today, and each comparison with its quoted source). Nothing is built until you say go.

## What Phase 2.5 is

Today a button runs code tied to the window: the 48 canvas tools' drawing logic lives in their mouse handlers. Phase 2.5 makes every action a **command**: one named operation with typed inputs (a line's two ends, a fillet's radius) that gives the same result whether a click, a script, a test or an AI asks. The window's tools then only collect the inputs. Leather, 3D, CAM, add-ons and AI control all stand on this layer.

## What is built, in order

| Group | What it leaves | Items |
|---|---|---|
| 1 | The hosted UI tests in three parallel jobs (27 to 33 minutes today in one). The geometry kernel fenced into its own folder by a test. Every command given its typed description. Errors as objects. Ids that never change or get reused | M-Q, E18, E1a, E6a, E2 |
| 2 | Measure commands. **Transactions**: several commands as one Undo step that fails whole, and a **preview** that is shown and taken back. A replayable **record of commands**. **Permission classes** | E7, E3a, E3b, E4, E1b |
| 3 | Every edit moved onto the command layer, one family of tools at a time | E5a to E5e |
| 4 | Every command runs with no window. Fixes offered beside a refusal. The **MCP server** (the standard way an AI such as Claude drives a program). Two-stage tooltips | E5f, E6b, E8, E17, E9 |
| 5 | No sketch flips. Heavy work in a background **job** with progress and Cancel. The add-on manifest. Autosave. An opened STEP model saved as a design | E10, E11, E12, E13, E19 |
| 6 and close-out | Fast large patterns. Crafted import files refused. The licensing test. Every hands-on script, then the merge | E14, E15, E16 |

**How many sessions.** 27 build items. ROADMAP said four sessions; at the pace measured in chunks 6 and 6b (2.0 to 2.3 items a session) it is 12 to 14 sessions and a close-out. Chunk 6b's 29 sessions took ten days.

**The riskiest part** is group 3: moving 48 tools and 17 dialogs. Three guards: a counted list of edits not yet moved, which may only shrink; each of the 753 UI tests replayed with no window and compared; all 700 hands-on views rerun at each session's end.

## What you will see change in the app

- **Tooltips**: hover a tool and a card shows its one-line use, then after a pause when to use it, with a Learn-more link; menus show them too; one switch in Preferences turns them off.
- **A refusal offers its fix**: the status bar's sentence, as now, with a "Fix:" button beside it where a fix exists.
- **Opening a STEP file** shows progress and a Cancel that works, and the window keeps answering. The opened model can be saved as a design. An inch file opens in inches.
- **Autosave**: a recovery copy every 5 minutes while there are unsaved changes; after a crash the next start offers it; File > Recover Documents lists the copies. Nothing is written beside your design files.
- **Sketching**: a dimension change no longer flips a shape to its mirror image (found today: 7 flips in 1,386 test edits). A redundant constraint's message names the constraints that already do the job. A 10 x 10 pattern of a rectangle stops taking 2.5 seconds.
- **Fixed on the way**: Box and Fillet picked from the S search, which by the code's reading fail today (not checked on screen).
- **Everything else looks the same.** That is the test: the same windows and the same 700 views on a new engine.

## The command layer beside Fusion and SolidWorks (decision 299)

| Part | Fusion | SolidWorks | JJ CAD will | Why |
|---|---|---|---|---|
| Commands | A button's command takes no inputs from a script; scripts use a second, separate set of calls | The same split; the newer typed calls do not cover every feature | One command serves the window and the script | Fusion's page says the input "is ignored"; AutoCAD, Rhino, Onshape and Inventor each run one definition both ways |
| Undo groups and preview | One command is one Undo step, with a preview taken back; a script cannot group steps | A script can group steps into one named Undo step | Group and preview for every caller, failing whole | Inventor, AutoCAD and SolidWorks group; needed for "one AI request, one Undo" |
| Record of commands | None documented | A macro recorder | A replayable record of every step | Inventor's and NX's own records |
| Saved references | A token; an empty answer when the entity is gone | An id with a status (ok, suppressed, deleted) | A handle with a status | Equal to SolidWorks and Inventor |
| Permissions | None on a command; its AI server leaves approval to the AI program | None found | Five classes that JJ CAD enforces itself; a machine never moves without a person | The AI standard says its own hints are not protection |
| Errors | A number and English text | A code, some with a hint | A code, the sentence, what is at fault, the fix | Onshape names what is at fault; Creo and SolidWorks offer the remedy |
| AI server | Three official servers; the local one has no sign-in | None found | A local server on a design file now, the live app in Phase 3 | Autodesk's servers have the same shape |
| Tooltips | Progressive, 300 pixels wide, one on/off switch | Small or large with a picture | Two stages, Fusion's width and switch | Equal to Fusion |

**Better than Fusion (decision 290), each with its evidence in the audit:** one command for window and script; a script's Undo group; the replayable record; permission classes enforced by the program; errors that name the fault and the fix; and, already built, a conflict's constraints named (Fusion names none; SolidWorks, Creo and FreeCAD do).

**ROADMAP's designs that came from SolidCraft** (the Undo group, the AI server's shape, the constraint and flip rules) are each kept, on the established platforms' evidence; no vendor publishes a method against flips, so that one is JJ CAD's own.

## Confirm rows (built to a stated reading, since Autodesk's words do not settle them)

Eleven, U116 to U126, listed in the SPEC. The ones you would notice: the tooltip's delays (about 0.5 s, then 1.5 s); the recovery timer (5 minutes, always on); a DXF's or SVG's own unit becoming the design's; only what Undo cannot bring back asks "are you sure".

## Open questions for you

**1. The AI server's library needs a package decision 188 ruled out.** The official library (`mcp` 2.3.0, MIT) now requires `jsonschema` (MIT) and about twenty more permissive packages.
- **(a) Recommended:** allow them in a separate optional install group used only by the AI server; JJ CAD's own code never uses `jsonschema` and keeps its own checker. Nothing else changes.
- (b) Write our own small server with no library: no new packages, but we then follow every change to the standard ourselves (it changed in July 2026).
- (c) Leave the AI server to Phase 3.

**2. Two GPL helper packages sit in the hands-on test tooling.** PyAutoGUI, which moves the mouse for the 700 views, brings MouseInfo and PyMsgBox (GPL version 3). They run in the test driver, never inside JJ CAD, and JJ CAD is for personal use.
- **(a) Recommended:** keep them, recorded as test tooling outside the app, with a test that JJ CAD itself never loads them.
- (b) Replace PyAutoGUI in the driver with our own input calls: removes them, at the risk of moving the 700 views.

**For the planner chat, not a question for you:** an Autodesk support article says closing without saving removes a recovery file, which bears on decision 296's evidence (S13).
