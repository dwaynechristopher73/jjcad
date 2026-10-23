# KB build hand-off

**Who this is for:** the next Claude Code session on branch `kb-build`.
**Read this when:** you start a KB-build session; resume from here and skip Step 0 of the prompt.

Back to [INDEX.md](INDEX.md). This file is deleted when the KB is complete.

## State after pass 3 (2026-10-23)

| Commit | What | Actions run | Result |
|---|---|---|---|
| `9431b9a` | `tools/kb_gen.py` and `tests/unit/test_kb_gen.py` (7 tests; the fail-first evidence is in its message) | 212 (39949380798), attempt 1 | green, `1224 passed in 901.92s` |
| `07482a0` | the generator keeps the text after an empty block; `test_empty_block_keeps_the_text_after_it`, seen failing first | 213 (39951431368), attempt 1 | green, `1225 passed in 834.67s` |
| `c2bdcf6` | pass 1: `INDEX.md`, `08-fusion-parity.md`, the first hand-off | 214 (39953453944), attempt 1 | green, `1225 passed in 893.99s` |
| `b45f793` | pass 2: `02-ui-map.md`, `03-command-reference-a.md`, `03-command-reference-b.md` | 215 (39963349075), attempt 1 | green, `1225 passed in 931.65s` |
| `dbafa88` | pass 2 hand-off (this file for pass 3) | 216 (39965836015), attempt 1 | green, `1225 passed in 887.97s` |
| this commit | pass 3: `01-architecture.md`, `04-plugin-api.md`, `05-scripts-and-tools.md`, `09-testing-and-verification.md`, `10-glossary.md`; INDEX's rows for them and 02 section 0's mention of 04 turned into links; this file for pass 4 | the run on this commit follows it | the next session checks it first: `gh run list --branch kb-build --limit 3` must show it green and its log must read `1225 passed`; if it is red, the next commit fixes it before any KB work |

Local evidence for pass 3 (Dwayne's PC, 2026-10-23): the traced full suite at the pass 3 start (`kb-build @ dbafa88`, `-p trace_diag`) was **1225 passed in 284.19 s**, 0 skipped, no trace written; after the five files: `pytest tests/unit/test_kb_gen.py` **8 passed**; `python tools/kb_gen.py --check` reads "11 file(s) checked, every generated block is fresh"; a second `python tools/kb_gen.py` reads "11 file(s), nothing to change"; every link target in `docs/kb/*.md` exists (checked by a scratchpad script that reads each Markdown link, a closing bracket followed by its target in parentheses, and tests the target's path); the largest file is `03-command-reference-b.md` at 677 lines. `tools/kb_gen.py` needed no change in pass 3 (every block the five files place already had a renderer).

## The pass schedule (Dwayne's change of 2026-10-23 to the prompt's schedule)

1. Pass 1, done: `tools/kb_gen.py` + its test (their own commit), then `INDEX.md` skeleton + `08-fusion-parity.md`.
2. Pass 2, done: `02-ui-map.md` + `03-command-reference-a.md` + `03-command-reference-b.md`.
3. Pass 3, done: `01-architecture.md`, `04-plugin-api.md`, `09-testing-and-verification.md`, `10-glossary.md`, `05-scripts-and-tools.md`.
4. **Pass 4, next: `06-user-manual-a.md` (Beginner), `06-user-manual-b.md` (Intermediate), `UPDATE.md`.**
5. Pass 5: `07-tricky-code-solutions.md` (-a and -b), the `CLAUDE.md` block.
6. Pass 6: verification (the full traced suite and the staleness test, `kb_gen` run twice with no change on the second run, the app started with `python -m jjcad --sample` and ten UI-map claims spot-checked on screen with screenshots under `handson_out/kb/`, every internal link resolved), INDEX's "Last verified", this file deleted, the final report.

Everything else in the prompt stands: one commit per pass pushed alone, its run green before the next push (writing continues locally during a run); a change to `tools/kb_gen.py` gets its own commit with a test seen failing first, pushed before the docs commit; commit messages through a file (`git commit -F`); edits with the Edit tool or a Python script, never PowerShell `Get-Content`/`Set-Content`; a pass ends with this file updated, committed and pushed, the run waited for, and the report ending the session (the next prompt comes from the Project review chat); app code is never changed (a defect found is reported; a Fusion feature goes to the parity backlog by name).

## What the written files look like (so the next ones match)

Each file opens with the two-line "Who this is for / Read this when" note, a "Back to INDEX" line with the related files, and a paragraph saying where its facts come from and how it is labelled. Generated blocks are placed as an empty pair of markers (`<!-- kb:generated start:NAME -->` straight above `<!-- kb:generated end:NAME -->`) and filled by `python tools/kb_gen.py`; `--list` names the blocks, `--print NAME` shows one. Every claim about the code names its file and line (read at `main @ 55ad577`; pass 6 re-checks a sample). Evidence is a test module or a hands-on step with its local report and date. A snippet is copied from the repo with its path, or written and run in the session with its output shown (04 section 5.1 is the example: a plugin run from the session's scratchpad). An unwritten file is named in plain `code` text, never linked; the file that lands turns the names into links. **Still plain today:** `07-tricky-code-solutions.md` (INDEX, 01, 05, 09, 10), `06-user-manual-a.md`, `06-user-manual-b.md` and `UPDATE.md` (INDEX, 05). The glossary (`10-glossary.md`) defines every term the manual will use; link to it rather than redefining.

## The next file set: pass 4

### `06-user-manual-a.md` (Beginner)

For Dwayne at the keyboard: every task is numbered steps naming the exact control and its key, what the screen shows after each step, and the common mistake. Sections: starting the app (the PowerShell steps from `CLAUDE.md`, Commands: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, `.venv\Scripts\Activate.ps1`, `python -m jjcad --sample`; what the window shows, `02-ui-map.md` section 0); finding your way round the window (the regions in `02-ui-map.md` sections 1 to 8); navigating the view (middle drag, Shift + middle drag, the wheel, the navigation bar's modes F2 to F4, Fit, Home, the ViewCube, the standard views Ctrl+1 to Ctrl+7: `02-ui-map.md` sections 5.1 to 5.3 and 9.1; `jjcad/ui/viewer/widget.py:16-32`); selecting (click, Ctrl + click, box left-to-right and right-to-left, Esc; `02-ui-map.md` 5.1); a first sketch (Create Sketch on the Solid tab, the plane pick, Line L with its chain endings, 2-Point Rectangle R, Center Diameter Circle C, Esc never leaving the sketch, Finish Sketch; `03-command-reference-b.md` sections 1 to 4; `STATUS.md` chunk 1 "UI" and the chunk 1 hands-on checklist, which is a tested step sequence); undo and redo; save, Save As, open, the unsaved-changes prompt, a STEP opened for viewing only (`03-command-reference-a.md` section 1; `jjcad/plugins/shell/file_commands.py`). Good step sequences already proved on screen: the hands-on checklists in `STATUS.md` (chunk 1 at "Phase 2 chunk 1 hands-on checklist", chunk 2, and the session 4g checklist) and each `handson_out/<chunk>/REPORT.md` row's Action and Expected columns (local only; cite by path and date). Unbuilt features only in a "Coming in Phase N" box.

### `06-user-manual-b.md` (Intermediate)

Constraints (picking, the context list's valid constraints, badges, Delete Coincident, the over-constraint dialog's Create driven; `03-command-reference-a.md` 4.3, `03-command-reference-b.md` 12); dimensions (D, the cursor zones, the right-click overrides before placing, driven and driving, Toggle Driven, editing a value; `03-command-reference-b.md` 11); value boxes (Tab locks, Shift+Tab, Enter, Esc; `jjcad/ui/value_box.py:1-21`; `02-ui-map.md` 9.3); expressions and parameters (`fx:`, Change Parameters, user and model parameters, renaming, the functions and units table; `03-command-reference-a.md` 4.6, `jjcad/plugins/sketch/parameters_panel.py`); every sketch tool built, one short task each with its Feature Options (`03-command-reference-b.md` sections 2 to 10; the `feature-options` and `sketch-tools` blocks); construction and centerline (X, the palette's Linetype); the Sketch Palette's options; the command line (View > Command line, aliases, `0,0`, `@x,y`, `length<angle`, Enter repeats; `02-ui-map.md` 7.1, `jjcad/core/command_line.py`, `jjcad/plugins/shell/command_line.py`). "Coming in Phase N" boxes for the modify tools (offset, trim, extend, fillet, mirror, pattern: chunks 5 and 6 of Phase 2), DXF and SVG, Extrude (Phase 4), and the backlog's sketch rows (`docs/research/fusion-parity-backlog.md`).

If either manual file passes about 1,500 lines, split it further; the -a/-b split is already planned.

### `UPDATE.md`

The routine at every chunk close-out, in numbered steps: (1) `python tools/kb_gen.py`, then `git diff docs/kb` and read every changed block (a new command needs its `FUSION_EQUIVALENTS` row in `tools/kb_gen.py`, or `tests/unit/test_kb_gen.py` fails); (2) update the hand-written sections the chunk touched (02 and 03 for new controls and commands, 06 for new tasks, 01 for new modules or rules, 04 for an API version, 05 for new scripts, 09 for new test machinery, 10 for new terms); (3) add the chunk's entries to `07-tricky-code-solutions.md` (anything that took more than one commit or a red run); (4) check the parity links (08's table regenerates; new departures, Confirm rows and backlog rows are linked, not copied); (5) re-check the `file:line` claims in the hand-written text of every file the chunk's diff touched (the simplest routine: for each `path:line` in the KB whose path is in `git diff --stat`, open the line and confirm it still says what the KB claims; say how many were checked and fixed); (6) bump INDEX's "Last verified: main @ <sha>, <date>"; (7) run `pytest tests/unit/test_kb_gen.py` and the full suite, commit (message through a file), push, wait for green. Then the later-phase rule: when leather, CAM, export, add-ons or AI land, add their files and manual levels to INDEX and to this routine. Source for what the routine must cover: the prompt's UPDATE.md paragraph and the `CLAUDE.md` block planned for pass 5.

### Verification before the pass 4 commit

`python tools/kb_gen.py` (any blocks placed), `python tools/kb_gen.py --check` (fresh), `pytest tests/unit/test_kb_gen.py` (8 passed), every file under about 1,500 lines, every link target in `docs/kb/*.md` exists (each Markdown link's target path tested; the pass 3 scratchpad script did it in a few lines of Python), INDEX's rows for 06-a, 06-b and UPDATE turned into links and 05's mention of `UPDATE.md` linked; this file updated for pass 5.

## Open questions and notes (for Dwayne and the final report)

1. **Code-versus-plan disagreements found so far** (none changed; 01 section 16 has the pass 3 ones):
   - `CLAUDE.md` rule 3 gives `execute(params, context) -> shape`; the code's `Feature.execute(self, ctx)` returns nothing and writes into `ctx.bodies` (`jjcad/core/document.py:96-98`).
   - `jjcad/core/fileformat.py:1` says "schema version 1"; `SCHEMA_VERSION` is 5 (line 43).
   - `CLAUDE.md` ("Modules call both through the public API") and `jjcad/api/__init__.py:3-5` ("Built-in modules use it too") against the built-in plugins' 88 direct import lines from `jjcad.core`, `jjcad.ui`, `jjcad.kernel` and `jjcad.solver` in 24 files (every registration still goes through `PluginContext`).
   - From pass 2: `docs/HANDOFF.md` says API 1.3.0 and `solver/` empty (historical); the chunk 4 scope paragraph of `docs/PHASE2-PLAN.md` lists a quadrant snap that answer 3 dropped (departure 4); the Phase 1 "Known issues and shortcuts" in `STATUS.md` has rows superseded since; the `ROADMAP.md` Phase 2 list's offset, trim, extend, fillet, mirror, pattern, DXF and SVG are chunks 5 and 6, not built.
   - The local `handson_out/p2c3/REPORT.md` totals (7 PASS, 0 FAIL, 14 NEEDS-HUMAN, run 2026-10-18 20:42) differ from `STATUS.md`'s chunk 3 record (8 PASS, 0 FAIL, 13 NEEDS-HUMAN); the file on disk may be a later partial rerun. Unknown which; 09 section 9.1 says so.
2. **Defects and gaps found while documenting (reported, not changed):**
   - The `handson` extra in `pyproject.toml` does not declare `numpy` or `Pillow`, which `tools/handson/driver.py:30-32` and the chunk modules import; on this PC they come only from an undeclared `matplotlib`. A clean `pip install -e ".[handson]"` would probably fail at `import numpy` (not tried in a clean environment). 05 section 2.2.
   - No test enforces architecture rule 1 (no Qt or `ui` import in `core`, `kernel`, `solver`); it holds today by a grep (01 section 1).
   - From pass 2: the palette's Show Dimensions tooltip still reads "nothing to show until chunk 3" (`jjcad/plugins/sketch/__init__.py`, `PALETTE_OPTIONS`), for Dwayne's decision at the chunk 5 planning.
3. **The previous hand-off (written for pass 3) described backlog A1 and A2** as add-on rows; they are a Preferences dialog (A1) and toolbar customization (A2), the Phase 14 rows of the backlog. 04's PLANNED box says so; the add-on manager itself is `ROADMAP.md` Phase 14 with no backlog row.
4. **Line endings.** The generator writes LF; git's autocrlf shows "LF will be replaced by CRLF" warnings on commit, and the staleness check reads files with universal newlines, so a CRLF working copy still checks fresh.
5. **Labels on the Phase 1 commands.** The sketcher reference never covered the shell and view commands, so their rows are UNCONFIRMED by the prompt's rule; a Phase 1 behaviour reference (the backlog's "Later phases" note) would settle them.
6. **Line numbers in the hand-written text** were read at `main @ 55ad577`; UPDATE.md (pass 4) must give the re-check routine (above).
7. **Sessions**: passes 1 and 2 ran in one Claude Code session; pass 3 ran in its own session (2026-10-23), opened for Remote Control and driven by the Project review chat's prompt.
