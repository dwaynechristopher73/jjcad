# KB build hand-off

**Who this is for:** the next Claude Code session on branch `kb-build`.
**Read this when:** you start a KB-build session; resume from here and skip Step 0 of the prompt.

Back to [INDEX.md](INDEX.md). This file is deleted when the KB is complete.

## State after pass 1 (2026-10-23)

| Commit | What | Actions run | Result |
|---|---|---|---|
| `9431b9a` | `tools/kb_gen.py` and `tests/unit/test_kb_gen.py` (7 tests; the fail-first evidence is in its message) | 212 (39949380798), attempt 1 | green, `1224 passed in 901.92s` |
| `07482a0` | the generator keeps the text after an empty block (`rewrite_text` now slices by the markers' positions); `test_empty_block_keeps_the_text_after_it`, seen failing first | 213 (39951431368), attempt 1 | green, `1225 passed in 834.67s` |
| this commit | `docs/kb/INDEX.md`, `docs/kb/08-fusion-parity.md` (its `parity-table` block generated), this file | the run on this commit follows it | the next session checks it first: `gh run list --branch kb-build --limit 3` must show it green, and its log must read `1225 passed` (1217 on `main` plus the 8 generator tests); if it is red, the next commit fixes it before any KB work |

Local evidence at the hand-off: the traced full suite at the pass start (`main @ 55ad577`, before any KB file) was **1217 passed in 280.06 s**, 0 skipped, no trace written; `tests/unit/test_kb_gen.py` **8 passed**; `python tools/kb_gen.py` run twice on `docs/kb` changes nothing and `--check` reads "3 file(s) checked, every generated block is fresh". The traced full suite is run again by pass 6; a pass that changes `tools/kb_gen.py` runs `tests/unit` at least.

## The pass schedule (Dwayne's change of 2026-10-23 to the prompt's schedule)

1. Pass 1, done: `tools/kb_gen.py` + its test (one commit, fail-first evidence in the message), then `INDEX.md` skeleton + `08-fusion-parity.md` (the next commit).
2. **Pass 2, next: `02-ui-map.md` + `03-command-reference.md`.**
3. Pass 3: `01-architecture.md`, `04-plugin-api.md`, `09-testing-and-verification.md`, `10-glossary.md`, `05-scripts-and-tools.md`.
4. Pass 4: `06-user-manual-a.md` (Beginner), `06-user-manual-b.md` (Intermediate), `UPDATE.md`.
5. Pass 5: `07-tricky-code-solutions.md` (-a and -b), the `CLAUDE.md` block.
6. Pass 6: verification (the full traced suite and the staleness test, `kb_gen` run twice with no change on the second run, the app started with `python -m jjcad --sample` and ten UI-map claims spot-checked on screen with screenshots under `handson_out/kb/`, every internal link resolved), INDEX's "Last verified", this file deleted, the final report.

Everything else in the prompt stands: one commit per pass pushed alone, its run green before the next push (writing continues locally during a run); commit messages through a file (`git commit -F`); edits with the Edit tool or a Python script, never PowerShell `Get-Content`/`Set-Content`; a pass ends with this file updated, committed and pushed, the run waited for, and the report ending with the next-session prompt; app code is never changed (a defect found is reported; a Fusion feature goes to the parity backlog by name).

## The next file set: pass 2

### `02-ui-map.md`

Every menu, submenu, toolbar tab and panel, dock, dialog, context menu, marking-menu wedge, shortcut, status-bar item and command-line alias, in screen order (app bar, workspace selector, toolbar, Browser, canvas with ViewCube and navigation bar, right dock, bottom dock, status bar), each with its Fusion equivalent and a one-line description.

Generated blocks to place (all exist in `tools/kb_gen.py`; `python tools/kb_gen.py --print NAME` shows each): `app-bar`, `workspaces`, `toolbar-tabs`, `regions`, `command-dialogs`, `marking-menu`, `shortcuts`, `aliases`, `palette-options`, `feature-options`.

Hand-written from the code, with `file:line` for every claim: the Browser's right-click menu (`jjcad/plugins/shell/browser.py`, `_on_context_menu` near line 128), the timeline marker's right-click menu (`jjcad/plugins/shell/timeline.py`, `_marker_menu` near line 105), the navigation bar and its views menu (`jjcad/plugins/viewer/navbar.py`, line 52), the workspace selector's menu (`jjcad/plugins/shell/workspace_selector.py`), the ViewCube (`jjcad/plugins/viewer/viewcube.py`), the Sketch Palette's own widgets: Linetype, Look At, Feature Options (`jjcad/plugins/sketch/palette.py`), the Change Parameters table's columns (`jjcad/plugins/sketch/parameters_panel.py`), the Command panel (`jjcad/plugins/shell/command_dialogs.py`), the Text dialog's fields (`jjcad/plugins/sketch/text_tools.py`), the command-line strip (`jjcad/plugins/shell/command_line.py`), the status bar's items: the renderer name, the selection label, the DOF label, messages (`jjcad/ui/main_window.py`), the dock titles and the layout file (`jjcad/ui/layout_store.py`), the S-key search box (`jjcad/ui/command_search.py`), the value boxes (`jjcad/ui/value_box.py`), the over-constraint dialog (`jjcad/plugins/sketch/controller.py`, `DIALOG_ANSWER`). Fusion equivalents from the reference: §1 (entering a sketch, the Browser's right-click rows), §2.1 (the palette), §11 (keys), §12 (the marking menu); the Phase 1 shell is outside the reference and stays UNCONFIRMED.

### `03-command-reference.md`

One entry per registered command: name, where it lives in the UI, code path, inputs and value boxes, behaviour, the snaps and constraints it writes, Fusion equivalent, label.

Generated blocks to place: `commands` (98 entries, about 870 lines: split the file into `03-command-reference-a.md` and `-b.md` if it passes about 1,500 lines, using `commands/shell`, `commands/viewer`, `commands/solid` and `commands/sketch` for the four plugins), `sketch-tools` (handler class and value boxes per tool), `snaps`, `constraints`, `dimension-types`, `entity-types`, `expression-functions`.

Hand-written per tool group: what it draws, the snaps and constraints it writes, the chain endings and press-drag rules, with the test that shows it (`tests/ui/sketch/test_sketch_chunk1.py` to `test_sketch_chunk4_text.py`, `tests/unit/sketch/`) and the hands-on step (`handson_out/p2c1` to `p2c4/REPORT.md`, local, dated 2026-10-17 to 2026-10-22). Sources for the rules: `docs/PHASE2-PLAN.md` (each chunk's scope and its departures; the "Value boxes for the new tools" paragraph of chunk 4), the reference §4 to §6 and §9 to §10, `STATUS.md` (each chunk's decisions and known issues), the tool modules under `jjcad/plugins/sketch/`.

### Verification before the pass 2 commit

`python tools/kb_gen.py` (the blocks placed), `python tools/kb_gen.py --check` (fresh), `pytest tests/unit/test_kb_gen.py` (8 passed), the two files under about 1,500 lines each, every link in them resolving to a file that exists; INDEX's reading-order rows for 02 and 03 turned into links; this file updated.

## Open questions and notes

1. **Links to planned files.** INDEX and 08 name unwritten files as plain `code` text, not links, so no link dangles; each later pass turns the names into links.
2. **The 03 split.** The `commands` block alone is about 870 lines; decide the split when the hand-written text is in (the generator takes `commands/<owner>`).
3. **A stale tooltip, reported and not changed** (the prompt forbids app changes here): the palette's Show Dimensions tooltip in `jjcad/plugins/sketch/__init__.py` (the `PALETTE_OPTIONS` table) still reads "nothing to show until chunk 3"; dimensions exist since chunk 3. It shows in the generated `palette-options` block as the code has it. For Dwayne's decision at the chunk 5 planning.
4. **Code-versus-plan disagreements seen so far** (for the final report): `docs/HANDOFF.md` says API 1.3.0 and `solver/` empty (a historical record, so labelled); the chunk 4 scope paragraph of `docs/PHASE2-PLAN.md` lists a quadrant snap that answer 3 dropped (departure 4); the Phase 1 "Known issues and shortcuts" section of `STATUS.md` has rows superseded since (Delete greyed throughout Phase 1; "the only text field in the app is the shortcut list's filter").
5. **Line endings.** The generator writes LF; git's autocrlf shows "LF will be replaced by CRLF" warnings on commit, and the staleness check reads files with universal newlines, so a CRLF working copy still checks fresh.
6. **Labels on the Phase 1 commands.** The sketcher reference never covered the shell and view commands, so their rows are UNCONFIRMED by the prompt's rule; a Phase 1 behaviour reference (the backlog's "Later phases" note) would settle them.
