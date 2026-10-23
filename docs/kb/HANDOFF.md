# KB build hand-off

**Who this is for:** the next Claude Code session on branch `kb-build`.
**Read this when:** you start a KB-build session; resume from here and skip Step 0 of the prompt.

Back to [INDEX.md](INDEX.md). This file is deleted when the KB is complete.

## State after pass 4 (2026-10-23)

| Commit | What | Actions run | Result |
|---|---|---|---|
| `9431b9a` | `tools/kb_gen.py` and `tests/unit/test_kb_gen.py` (7 tests; the fail-first evidence is in its message) | 212 (39949380798), attempt 1 | green, `1224 passed in 901.92s` |
| `07482a0` | the generator keeps the text after an empty block; `test_empty_block_keeps_the_text_after_it`, seen failing first | 213 (39951431368), attempt 1 | green, `1225 passed in 834.67s` |
| `c2bdcf6` | pass 1: `INDEX.md`, `08-fusion-parity.md`, the first hand-off | 214 (39953453944), attempt 1 | green, `1225 passed in 893.99s` |
| `b45f793` | pass 2: `02-ui-map.md`, `03-command-reference-a.md`, `03-command-reference-b.md` | 215 (39963349075), attempt 1 | green, `1225 passed in 931.65s` |
| `dbafa88` | pass 2 hand-off (this file for pass 3) | 216 (39965836015), attempt 1 | green, `1225 passed in 887.97s` |
| `cd47c78` | pass 3: `01-architecture.md`, `04-plugin-api.md`, `05-scripts-and-tools.md`, `09-testing-and-verification.md`, `10-glossary.md`; this file for pass 4 | 217 (39990416654), attempt 1 | green, `1225 passed in 908.02s` |
| `398d1e3` | `kb_gen --refs` (the `file:line` re-check aid for UPDATE.md step 5) with two tests seen failing first; the `scripts` and `test-inventory` blocks regenerated; 05 section 6 and 09 section 11 updated | 218 (40014983503), attempt 1 | green, `1227 passed in 719.90s` |
| this commit | pass 4: `06-user-manual-a.md`, `06-user-manual-b.md`, `UPDATE.md`; INDEX's rows for them and 05's mention of UPDATE turned into links; a `typed point` row in the glossary; this file for pass 5 | the run on this commit follows it | the next session checks it first: `gh run list --branch kb-build --limit 3` must show it green and its log must read `1227 passed`; if it is red, the next commit fixes it before any KB work |

Local evidence for pass 4 (Dwayne's PC, 2026-10-23): the traced full suite at the pass start (`kb-build @ cd47c78`, `-p trace_diag`, nobody at the PC) was **1225 passed in 289.46 s**, 0 skipped, no trace written; `tests/unit/test_kb_gen.py` **10 passed** (8 plus the two `--refs` tests, both seen failing first with `AttributeError: module 'kb_gen' has no attribute 'line_references'` / `'changed_files'`); `python tools/kb_gen.py --check` reads "14 file(s) checked, every generated block is fresh"; a second `python tools/kb_gen.py` reads "14 file(s), nothing to change"; the link check of UPDATE.md step 7.4 reads "0 missing link target(s)"; the largest file is `03-command-reference-b.md` at 517 lines (06-a 188, 06-b 321, UPDATE 75); `python tools/kb_gen.py --refs 55ad577` lists two citations into the 13 files changed since `main` (05's `tools/kb_gen.py:1-32` and UPDATE's `tools/kb_gen.py:67-178`), both checked.

## The pass schedule (Dwayne's change of 2026-10-23 to the prompt's schedule)

1. Pass 1, done: `tools/kb_gen.py` + its test (their own commit), then `INDEX.md` skeleton + `08-fusion-parity.md`.
2. Pass 2, done: `02-ui-map.md` + `03-command-reference-a.md` + `03-command-reference-b.md`.
3. Pass 3, done: `01-architecture.md`, `04-plugin-api.md`, `09-testing-and-verification.md`, `10-glossary.md`, `05-scripts-and-tools.md`.
4. Pass 4, done: `06-user-manual-a.md` (Beginner), `06-user-manual-b.md` (Intermediate), `UPDATE.md`; `kb_gen --refs` in its own commit.
5. **Pass 5, next: `07-tricky-code-solutions.md` (-a and -b), the `CLAUDE.md` block.**
6. Pass 6: verification (the full traced suite and the staleness test, `kb_gen` run twice with no change on the second run, the app started with `python -m jjcad --sample` and ten UI-map claims spot-checked on screen with screenshots under `handson_out/kb/`, every internal link resolved), INDEX's "Last verified", this file deleted, the final report.

Everything else in the prompt stands: one commit per pass pushed alone, its run green before the next push (writing continues locally during a run); a change to `tools/kb_gen.py` gets its own commit with a test seen failing first, pushed before the docs commit; commit messages through a file (`git commit -F`); edits with the Edit tool or a Python script, never PowerShell `Get-Content`/`Set-Content`; a pass ends with this file updated, committed and pushed, the run waited for, and the report ending the session (the next prompt comes from the Project review chat); app code is never changed (a defect found is reported; a Fusion feature goes to the parity backlog by name).

## What the written files look like (so the next ones match)

Each file opens with the two-line "Who this is for / Read this when" note, a "Back to INDEX" line with the related files, and a paragraph saying where its facts come from and how it is labelled. Generated blocks are placed as an empty pair of markers (`<!-- kb:generated start:NAME -->` straight above `<!-- kb:generated end:NAME -->`) and filled by `python tools/kb_gen.py`; `--list` names the blocks, `--print NAME` shows one; a block may sit in more than one file (06-b holds `feature-options`, `palette-options` and `aliases`, which 02 also holds). Every claim about the code names its file and line (read at `main @ 55ad577`; pass 6 re-checks a sample, and `python tools/kb_gen.py --refs 55ad577` lists the citations into files changed since). Evidence is a test module with its line, or a hands-on step with its local report and date. A snippet is copied from the repo with its path, or written and run in the session with its output shown (04 section 5.1 and UPDATE.md step 7.4 are the examples). An unwritten file is named in plain `code` text, never linked; the file that lands turns the names into links. **Still plain today:** `07-tricky-code-solutions.md`, in INDEX (lines 10 and 31), 01 (lines 6 and 226), 09 (lines 6 and 206), 10 (line 8) and UPDATE (the table in section 2 and step 3). The glossary defines every term the manual uses; the manual links to it rather than redefining, except for the first-use explanations the prompt asks for.

## The next file set: pass 5

### `07-tricky-code-solutions-a.md` and `-b.md`

The proven-solutions library. One entry per problem, in this order of headings: **Problem** (one line); **Why it is tricky** (the mechanism); **What was tried** (commits by sha, runs by number); **Proven solution** (the code copied with its path and lines); **Proof** (the test with its line, or the report with its path and date); **Pitfalls** (what breaks it again). Split -a/-b by subject (solver and geometry in -a; UI, tests and tooling in -b), each under about 1,500 lines, and give `07-tricky-code-solutions.md` itself a short index page linking the two parts, so the path the `CLAUDE.md` block names exists (an open question below).

Cover at least the prompt's list, each with its sources:

| Entry | Where the evidence is |
|---|---|
| tangency by angle-via-point, computed angles and degeneracy checks | `jjcad/solver/planegcs_backend.py:1-55` (the rules listed in 01 section 7); `STATUS.md`, chunk 1 build state "Solver backend" and decisions "Tangency formulation"; `tests/unit/sketch/test_solver_cases.py` and `cases/*.json` |
| DOF and redundancy diagnosis; the constrained flags by probe | `STATUS.md`, chunk 1 "Constrained flags by probe"; `tools/spikes/sketch_symmetry.py` (false redundancy); solver cases 28 and 29 |
| fixed geometry held as solver constants | `STATUS.md`, "Chunk 4 decisions (session 3d)"; `tools/spikes/sketch_fixed_constants.py:1-25` |
| selection and picking priority | `jjcad/core/sketch/hittest.py`; `STATUS.md`, chunk 2 (U23, a point before its curve); `tests/ui/sketch/test_sketch_chunk2.py:162` |
| drag and redisplay timing | `tools/spikes/sketch_drag.py`, `sketch_redisplay.py`; `STATUS.md`, "Chunk 1 spike" and the overlay decision (the benchmark halved to 29.9 fps); `tests/ui/sketch/test_sketch_timing.py` |
| text entry over the GL canvas and the text-entry guard | `jjcad/ui/shortcuts.py` (`TextEntryGuard`), `jjcad/ui/value_box.py:1-21`; `tests/ui/test_shortcuts.py:208`, `tests/ui/sketch/test_sketch_chunk3_value_box.py:247` |
| value boxes and keyboard focus | `jjcad/plugins/sketch/tools.py:39-51`; `tests/ui/sketch/test_sketch_chunk3_value_box.py:337` (the keyboard back to the canvas); `STATUS.md`, chunk 3 decisions |
| modal dialogs and the watchdog | `jjcad/plugins/sketch/controller.py:61-63` (`DIALOG_ANSWER`), `tests/ui/sketch/test_dialog_hook.py`; `STATUS.md`, "Dwayne's hands-on check of chunk 2", finding 3 (the "Command failed" dialog) |
| the 1024x728 runner screen and toolbar overflow | `jjcad/plugins/shell/panels.py:1-10`; `tests/ui/sketch/test_toolbar_overflow.py`, `test_sketch_window_fits_screen.py`; 09 section 6 |
| two-tier timing limits | `STATUS.md`, "Chunk 2 known issues", "Runner timing limits fixed" (runs 89 to 96); `tests/ui/test_benchmark.py:31-47`; 09 section 7 |
| screen-grab and real-pointer tests; the canvas-grab fault | `tools/spikes/canvas_grab/README.md`; `STATUS.md`, "Chunk 4 decisions (session 4c)", "(session 4d)", "(session 4e)"; `tests/ui/real_pointer.py`; the chunk 4 close-out's disturbed run (`STATUS.md`, "Dwayne's hands-on check of chunk 4") |
| pyautogui hands-on checks and OCR limits | 05 section 2.2 (the quirks, each with its source); `STATUS.md`, chunk 1 "Automated hands-on check" (the three runs to settle the script), session 4g fix 8 |
| schema migrations and the old-schema sample makers | 01 section 9; `tests/data/make_*.py`; `STATUS.md`, chunk 4 (the schema 4 sample note: the editable install's import hook) |
| OCCT text building and missing fonts | `jjcad/kernel/text.py`; `tools/spikes/sketch_text.py`; `tests/unit/test_kernel_text.py`; `STATUS.md`, "Chunk 4 spikes" A |
| PowerShell quoting, CRLF and commit messages through files | `docs/HANDOFF.md` (the 2026-10-11 move), `CLAUDE.md` working rules, this file's note 4 (LF/CRLF), the pass 1 to 4 commit messages (`git log`) |
| the sketch origin as a snap and join target (departure 38) | `STATUS.md`, "Chunk 4 decisions (session 4g)", fix 6; `tests/unit/sketch/test_origin.py` |
| the empty generated block that lost the text after it | `07482a0`; `tests/unit/test_kb_gen.py:90` |
| a dataclass in a module loaded from its file | `398d1e3` (its message): `LineReference` is a NamedTuple because the test's `spec_from_file_location` load has no `sys.modules` entry |

Mine `git log --stat` for anything else that took more than one commit or a red run (`STATUS.md` records every red or cancelled run with its cause; each chunk section has them).

### The `CLAUDE.md` block (one short block, word for word from the prompt)

> Knowledge base. At session start read docs/kb/INDEX.md, then only the KB file for the task at hand, and always docs/kb/07-tricky-code-solutions.md before writing code. A commit that changes commands, menus, toolbars, shortcuts or command-line aliases runs `python tools/kb_gen.py` before committing. At every chunk close-out follow docs/kb/UPDATE.md.

Place it as its own paragraph under "Working rules for Claude Code" (the only write to `CLAUDE.md` the prompt allows). Then turn every plain mention of `07-tricky-code-solutions.md` into a link (the list above), and change INDEX's "How to use this KB" box, which says 07 is "not written yet; pass 5".

### Verification before the pass 5 commit

`python tools/kb_gen.py` (any blocks placed), `python tools/kb_gen.py --check` (fresh), `pytest tests/unit/test_kb_gen.py` (10 passed), every file under about 1,500 lines, the link check (UPDATE.md step 7.4: "0 missing link target(s)"), `python tools/kb_gen.py --refs 55ad577` read; this file updated for pass 6.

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
   - From pass 4: **no control sets the document's display unit.** The Browser shows `Units: mm` (`jjcad/plugins/shell/browser.py:56`) from `Document.display_unit`, set to mm at `jjcad/core/document.py:135` and read from a file's manifest (`document.py:259-260`); `CLAUDE.md` rule 9 and `ROADMAP.md` Phase 0 say lengths display in inches or millimetres per document setting, and the model does, but nothing on screen changes it, and `docs/research/fusion-parity-backlog.md` has no row for it (Fusion: Document Settings > Units in the Browser). 06-b section 12 says so with "Unknown: check the backlog". For Dwayne: a backlog row (the KB prompt allows adding a Fusion feature by name), or a chunk 5 item.
   - From pass 4, already known: the status message after a dock is hidden ("... hidden. Show it again from the View menu.", `jjcad/ui/main_window.py:774`) is wrong for Change Parameters, which has no View entry (`STATUS.md`, session 4g, the `p2c4` rerun's finding (a)); 06-a section 3.1 and 06-b section 6.1 warn the user.
3. **The previous hand-off (written for pass 3) described backlog A1 and A2** as add-on rows; they are a Preferences dialog (A1) and toolbar customization (A2), the Phase 14 rows of the backlog. 04's PLANNED box says so; the add-on manager itself is `ROADMAP.md` Phase 14 with no backlog row.
4. **Line endings.** The generator writes LF; git's autocrlf shows "LF will be replaced by CRLF" warnings on commit, and the staleness check reads files with universal newlines, so a CRLF working copy still checks fresh.
5. **Labels on the Phase 1 commands.** The sketcher reference never covered the shell and view commands, so their rows are UNCONFIRMED by the prompt's rule; a Phase 1 behaviour reference (the backlog's "Later phases" note) would settle them.
6. **Line numbers in the hand-written text** were read at `main @ 55ad577`; UPDATE.md step 5 gives the re-check routine (`kb_gen --refs`), and `398d1e3` added the mode. The manual's citations into `tools/kb_gen.py` are the only ones into a file that changed since `main` (two, both checked in pass 4).
7. **The `CLAUDE.md` block names `docs/kb/07-tricky-code-solutions.md`** word for word, while the file set splits 07 into -a and -b. The suggestion above (a short 07 index page linking the parts) keeps the block as written; Dwayne may prefer the block to name the parts.
8. **The manual's step sequences are the tested ones**: part A section 7 is the chunk 1 hands-on checklist, part B's tasks are the chunk 2, 3 and 4 steps; a step that no test or report performs is not in the manual. The manual explains the seven terms the prompt lists at their first use and links the glossary for the rest.
9. **Sessions**: passes 1 and 2 ran in one Claude Code session; pass 3 and pass 4 each ran in their own session (2026-10-23), opened for Remote Control and driven by the Project review chat's prompt.
