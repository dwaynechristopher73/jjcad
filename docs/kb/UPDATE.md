# Keeping the KB accurate: the close-out routine

**Who this is for:** the Claude Code session that closes out a chunk (and, later, the one that lands a new phase).
**Read this when:** `STATUS.md` has the chunk's close-out record and the branch is about to be merged; and whenever a commit changes a command, menu, toolbar, shortcut or command-line alias.

Back to [INDEX.md](INDEX.md). Related: [05-scripts-and-tools.md](05-scripts-and-tools.md) section 6 (the generator and its `--refs` mode), [09-testing-and-verification.md](09-testing-and-verification.md) section 11 (the KB's own test), [08-fusion-parity.md](08-fusion-parity.md) (the labels and the canonical records).

The KB describes the app **as built on `main`**. It stays accurate by three means: the generated tables are rewritten from the app by `python tools/kb_gen.py` and a test fails when a committed table is stale; the hand-written text cites code by `file:line` and those citations are re-checked whenever the cited file changes; and every behaviour carries a label (**BUILT**, **FUSION-REFERENCE §n**, **UNCONFIRMED**, **PLANNED: Phase N**, **NOT PLANNED**) that is moved when the state moves. Each file's opening paragraph says which commit its text was read at; INDEX's "Last verified" line is the KB's date.

## 1. Between close-outs: two standing rules

1. **A commit that changes commands, menus, toolbars, shortcuts or command-line aliases runs `python tools/kb_gen.py` before committing** (the block in `CLAUDE.md`). Otherwise `tests/unit/test_kb_gen.py::test_every_committed_block_is_fresh` turns the run red, and the fix is that same command plus a commit. A new command also needs its row in `FUSION_EQUIVALENTS` (`tools/kb_gen.py:76-212`), or `test_fusion_table_matches_the_registered_commands` fails: the row gives the command's Fusion equivalent and its label.
2. **A Fusion behaviour found missing goes to `docs/research/fusion-parity-backlog.md` by name**, never into the KB as if it existed; the KB links to the row. A departure, a Confirm row or a decision goes to its canonical record (`docs/PHASE2-PLAN.md`, the reference's section 15, `STATUS.md`) and the KB links to it.

## 2. The routine at a chunk close-out

Run from the repo root inside `.venv`, on the chunk's branch, after the close-out record is in `STATUS.md`. The KB refresh is its own commit (`KB: chunk N close-out`), or part of the close-out commit when it is small; either way its Actions run must be green before the merge.

1. **Regenerate the tables.** `python tools/kb_gen.py`, then `git diff docs/kb`, and read every changed block: each new row (a command, a sketch tool, a snap, a constraint, a dimension or entity type, a palette option, a region, a dialog, an alias, a shortcut, a marking-menu entry, a script, a test module) is something the hand-written text may now need to say more about. A command missing its `FUSION_EQUIVALENTS` row is caught by the test (section 1).
2. **Update the hand-written sections the chunk touched.** Use the chunk's `STATUS.md` build state and `git log --stat <base>..HEAD` to list what changed, and this table to find where it is described:

   | What the chunk changed | Where to write it |
   |---|---|
   | a control: button, menu entry, dock, dialog, context-menu entry, key, status-bar item | [02-ui-map.md](02-ui-map.md), the section for that part of the window, with its Fusion equivalent and label |
   | a command's behaviour, inputs, snaps or constraints | [03-command-reference-a.md](03-command-reference-a.md) or [03-command-reference-b.md](03-command-reference-b.md): the hand-written note before the generated block (what it does, the departures, the evidence: tests and the hands-on step) |
   | a new user task, or a task that changed | [06-user-manual-a.md](06-user-manual-a.md) (Beginner) or [06-user-manual-b.md](06-user-manual-b.md) (Intermediate): numbered steps naming the control and key, what the screen shows, the common mistake, the evidence; a feature that landed leaves its "Coming in Phase N" box and becomes a task |
   | a module, a rule, the schema, a thread or a dependency | [01-architecture.md](01-architecture.md) (its module map, schema chain and dependency table regenerate; the prose around them is hand-written) |
   | an API version | [04-plugin-api.md](04-plugin-api.md) section 2 (what the version added, with code paths) |
   | a script, spike or workflow step | [05-scripts-and-tools.md](05-scripts-and-tools.md) (the table regenerates; the sections on how to run it and its quirks are hand-written) |
   | test machinery, a new hands-on module, a new report | [09-testing-and-verification.md](09-testing-and-verification.md) (the report list in section 9.1 by path, date and totals) |
   | a new term | [10-glossary.md](10-glossary.md) |
   | a problem that took more than one commit or a red run | [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md) (the solver, the geometry, the core model) or [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md) (the UI, the tests, the tooling): one entry in the library's format (Problem, Why it is tricky, What was tried, Proven solution with the code copied by path, Proof, Pitfalls), and its line in the index page [07-tricky-code-solutions.md](07-tricky-code-solutions.md) |
   | a Fusion behaviour built, departed from, confirmed or added to the backlog | [08-fusion-parity.md](08-fusion-parity.md): its table regenerates from `FUSION_EQUIVALENTS`; the prose links to the reference, the plan's departures and the backlog rows, never copying their lists |

   A behaviour that moved state moves its label: a backlog row built goes from PLANNED to BUILT with its evidence (the row in the backlog records "built", as P17 and P18 do); a Confirm row accepted by Dwayne "as stated, not verified" stays UNCONFIRMED (it was not checked against Fusion); an "Unknown: check <path>" that the chunk settled is replaced by the fact.
3. **Add the chunk's tricky-code entries** to the proven-solutions library ([07-tricky-code-solutions.md](07-tricky-code-solutions.md) is the index; part A takes the solver, the geometry and the core model, part B the UI, the tests and the tooling; a part that passes about 1,500 lines is split again, as part B was at chunk 6b's close-out: B35 onward are in [07-tricky-code-solutions-c.md](07-tricky-code-solutions-c.md)): anything the chunk's `STATUS.md` decisions, its red or cancelled runs, its hands-on findings or its spikes record as needing more than one try.
4. **Check the parity links.** New departures and Confirm rows in `docs/PHASE2-PLAN.md`, new rows in the reference's section 15 and new backlog rows are linked from 08 and from the command's note in 03 by number (U35, departure 39, P23), not copied; a "Coming in Phase N" box in 06 names the backlog rows a user would look for, by number and a few words.
5. **Re-check the `file:line` citations** in the hand-written text. The citations were read at the commit each file's opening paragraph names (`main @ 55ad577` for every file written in passes 1 to 4). The routine:
   1. `python tools/kb_gen.py --refs <sha>` with the sha from INDEX's "Last verified" line: it asks git which files differ between that commit and the working tree and prints every `` `path:line` `` or `` `path:a-b` `` citation in the hand-written text (the generated blocks are skipped) that points into one of them, with the KB file and line it sits on and what the cited source line reads now; a bare file name such as `app.py:42-53` is matched by name, and a line past the end of the file is flagged ([05-scripts-and-tools.md](05-scripts-and-tools.md) section 6).
   2. For each line printed, open the cited source line and confirm it still says what the KB claims; fix the line numbers, or the claim, where it does not.
   3. Citations the mode cannot list, because they give the path once and the lines in prose ("`main`, lines 966-999", "lines 16-21"), are found by searching the KB for the changed file's name: `git grep -n "kb_gen.py" -- docs/kb`; citations into `STATUS.md` (and its archives under `docs/status/`), the plan and the reference are by section title, so a renamed section is found the same way with the old title.
   4. Say in the commit message how many citations were listed, how many checked and how many fixed.
   5. Set the commit each file's opening paragraph names ("read at `main @ ...`") to the new one once that file is re-checked: `git grep -n "main @" -- docs/kb` lists them.
6. **Bump INDEX's "Last verified: `main @ <sha>` (<date>)"** to the commit the KB now describes, once every step above is done for it, and copy the line it replaces into section 5 below (the verification history).
7. **Run the checks and commit.** In this order, each shown in the session's record:
   1. `python tools/kb_gen.py --check`: "N file(s) checked, every generated block is fresh".
   2. `python tools/kb_gen.py` a second time: "N file(s), nothing to change".
   3. `pytest tests/unit/test_kb_gen.py`: all passed.
   4. Every internal link resolves. The check is a few lines of Python, run from the repo root (written and run in pass 4; its output then is under the snippet):

      ```python
      import re
      from pathlib import Path

      kb = Path("docs/kb")
      link = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
      missing = 0
      for page in sorted(kb.glob("*.md")):
          for target in link.findall(page.read_text(encoding="utf-8")):
              if target.startswith(("http://", "https://")):
                  continue
              if not (page.parent / target).exists():
                  print(f"{page.name}: missing {target}")
                  missing += 1
      print(f"{missing} missing link target(s)")
      ```

      Output in pass 4 (2026-10-23): `0 missing link target(s)`.
   5. Every file under about 1,500 lines (`Get-Content docs/kb/<file> | Measure-Object -Line`); a file that passes it is split into `-a` and `-b` parts, and INDEX's row says so.
   6. The full suite, locally with the trace plugin as every local full run is made ([09-testing-and-verification.md](09-testing-and-verification.md) section 3), then the commit (its message through a file, `git commit -F`), the push, and the Actions run green before anything else is pushed.

## 3. When a later phase lands

When leather (Phase 3), the solid tools (Phase 4), export, CAM, add-ons or AI land:

1. Add the phase's files and manual levels to INDEX's reading order: a `03-command-reference-<letter>.md` part for its commands, a `06-user-manual-<letter>.md` level (Leather, CAM...) with its own "Who this is for" note, its scripts in 05, its terms in 10, and its tricky-code entries in 07.
2. Give the generator what it needs: a new kind of registration (an importer, a post-processor, a toolpath operation) gets a renderer in `tools/kb_gen.py` and a block name in `BLOCKS`, with its test in `tests/unit/test_kb_gen.py` seen failing first, in its own commit before the docs commit ([09-testing-and-verification.md](09-testing-and-verification.md) section 10). Something that cannot be introspected cleanly is explained in 07 with the approach that did work.
3. Move the phase's "Coming in Phase N" boxes in 06 into tasks, and its PLANNED labels to BUILT with evidence; the `CLAUDE.md` block and this routine do not change.
4. Add the phase's canonical records (its plan document, its reference document) to INDEX's "Where the sources are" and to section 1's rule 2 above.

## 4. The checklist to copy into the close-out record

```text
KB refresh for <chunk> at main @ <sha>:
[ ] python tools/kb_gen.py run; every changed block read (blocks: ...)
[ ] hand-written sections updated: 02 ..., 03 ..., 06 ..., 01/04/05/09/10 ...
[ ] 07 entries added: ...
[ ] parity links checked: departures ..., Confirm rows ..., backlog rows ...
[ ] python tools/kb_gen.py --refs <old sha>: N listed, N checked, N fixed; "read at" lines moved
[ ] INDEX "Last verified" bumped, the replaced line copied into UPDATE.md section 5
[ ] --check fresh; second run no change; test_kb_gen passed; 0 missing links; largest file N lines
[ ] full traced suite N passed; commit <sha>; run <number> green, "N passed"
```

## 5. Verification history

INDEX.md's "Last verified" line as it stood until 2026-10-31 (moved verbatim by the method v2 session M1 on 2026-10-31, decision 151); INDEX.md now keeps the latest verification in one line, and this section grows by one entry at each close-out (step 6 of section 2 writes INDEX's line; copy the line it replaces here).

Replaced on 2026-11-14 by close-out session PL31's pass (chunk 6b's close-out: the chunk's items brought into 01, 02, 03, 04, 05, 06, 08, 09 and 10 where the build sessions' own updates had left gaps; A25 to A27 and B35 to B43 added, the B entries in a new page, 07-tricky-code-solutions-c.md, part B having passed 1,500 lines; `kb_gen --refs 3294edf` listed 741 references into 404 changed files, each line citation moved by git's diff from the commit it was written at or read against today's code, and then every citation of every page read again against today's lines, since the diff carried on citations that had drifted before: S188 in `docs/status/phase-2-chunk-6b-decisions.md` has the counts): Last verified: `phase-2-chunk-6 @ 3294edf`, 2026-11-02 (chunk 6 item X10, build session M8, by [UPDATE.md](UPDATE.md)); the history of every verification since the KB was written is [UPDATE.md](UPDATE.md) section 5 (moved there by the method v2 session M1 on 2026-10-31, decision 151).

Replaced on 2026-11-02 by build session M8's pass (chunk 6 item X10; chunk 6's DXF and SVG items X1 to X11, the harness items B10 and B11 and the method v2 items brought into 01, 02, 03, 04, 05, 06, 07 (A23, A24, B32 to B34), 08, 09 and 10; `kb_gen --refs db73e28` listed 341 citations, every one checked, as the pass's commit message records): Last verified: `phase-2-chunk-6 @ db73e28`, 2026-10-30 (chunk 6 item T5, harness session C5, by [UPDATE.md](UPDATE.md)); the history of every verification since the KB was written is [UPDATE.md](UPDATE.md) section 5 (moved there by the method v2 session M1 on 2026-10-31, decision 151).

Last verified: `phase-2-chunk-6 @ db73e28`, 2026-10-30 (chunk 6 item T5, harness session C5, by [UPDATE.md](UPDATE.md): the harness brought into 01 (the state dump), 04 (API 1.11), 05 (the gate, the goldens, the hooks, the explore helper), 09 (the tiers, the gate and the goldens, the hands-on views and `--all`, the two CI jobs, decision 100's red-run rules) and 07 (B28 to B31 added); the citations into the changed files listed by `kb_gen --refs d57fd1d` and re-checked as the T5 commit's message records; the earlier verification: `phase-2-chunk-5 @ d57fd1d`, 2026-10-28 (decision 87's pass, session 8f, by [UPDATE.md](UPDATE.md): chunk 5's changes since session 6's close-out, sessions 7 to 8f and decisions 43 to 89, brought into 02, 03, 04, 05, 06, 07, 08, 09 and 10; B15, B16 and B20 extended, B26 and B27 added, the code in A17, A22, B6 and B16 copied again from the source; `kb_gen --refs d684d0c` listed 241 citations, all checked, 119 fixed, and the 82 fixes to the citations it cannot list (several spans in one, `:a-b` after a path, "lines a-b", test counts) found by searching for each changed file's name; every file's "read at" line moved to `d57fd1d`; the earlier verifications: `phase-2-chunk-5 @ d684d0c`, 2026-10-25 (on 2026-10-27 session 8c archived chunk 5's `STATUS.md` sections to `docs/status/phase-2-chunk-5.md` and `docs/status/phase-2-chunk-5-decisions.md` (decision 45) and re-pointed the KB's 33 citations into them, one more sitting in the generated scripts table, which follows `tools/handson/p2c5.py`'s docstring; the Phase 2 chunk 5 close-out: the modify tools, API 1.10, schemas 6 to 8, the entries A17 to A22 and B20 to B25); `main @ 7661c76`, 2026-10-24: the STATUS.md archive: 106 citations into `STATUS.md` re-pointed to the archives under `docs/status/`, two more sit in generated tables and wait for chunk 5; the KB's text was verified at `main @ 55ad577`, kb-build @ 5b7e93d, 2026-10-23). Pass 1 wrote this index, [08-fusion-parity.md](08-fusion-parity.md), the generator `tools/kb_gen.py` and its test; pass 2 wrote [02-ui-map.md](02-ui-map.md) and the command reference in two parts; pass 3 wrote the architecture, plugin API, scripts, testing and glossary files; pass 4 wrote the two user-manual parts and `UPDATE.md`; pass 5 wrote the proven-solutions library in two parts with its index page. Every file of the set is written; pass 6 verified the whole against the generator's checks, the code and the real screen (2026-10-23).
