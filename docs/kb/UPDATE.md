# Keeping the KB accurate: the close-out routine

**Who this is for:** the Claude Code session that closes out a chunk (and, later, the one that lands a new phase).
**Read this when:** `STATUS.md` has the chunk's close-out record and the branch is about to be merged; and whenever a commit changes a command, menu, toolbar, shortcut or command-line alias.

Back to [INDEX.md](INDEX.md). Related: [05-scripts-and-tools.md](05-scripts-and-tools.md) section 6 (the generator and its `--refs` mode), [09-testing-and-verification.md](09-testing-and-verification.md) section 11 (the KB's own test), [08-fusion-parity.md](08-fusion-parity.md) (the labels and the canonical records), [HANDOFF.md](HANDOFF.md) (the state between KB-build passes; deleted when the KB is complete).

The KB describes the app **as built on `main`**. It stays accurate by three means: the generated tables are rewritten from the app by `python tools/kb_gen.py` and a test fails when a committed table is stale; the hand-written text cites code by `file:line` and those citations are re-checked whenever the cited file changes; and every behaviour carries a label (**BUILT**, **FUSION-REFERENCE §n**, **UNCONFIRMED**, **PLANNED: Phase N**, **NOT PLANNED**) that is moved when the state moves. Each file's opening paragraph says which commit its text was read at; INDEX's "Last verified" line is the KB's date.

## 1. Between close-outs: two standing rules

1. **A commit that changes commands, menus, toolbars, shortcuts or command-line aliases runs `python tools/kb_gen.py` before committing** (the block in `CLAUDE.md`). Otherwise `tests/unit/test_kb_gen.py::test_every_committed_block_is_fresh` turns the run red, and the fix is that same command plus a commit. A new command also needs its row in `FUSION_EQUIVALENTS` (`tools/kb_gen.py:67-178`), or `test_fusion_table_matches_the_registered_commands` fails: the row gives the command's Fusion equivalent and its label.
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
3. **Add the chunk's tricky-code entries** to the proven-solutions library ([07-tricky-code-solutions.md](07-tricky-code-solutions.md) is the index; part A takes the solver, the geometry and the core model, part B the UI, the tests and the tooling; a part that passes about 1,500 lines is split again): anything the chunk's `STATUS.md` decisions, its red or cancelled runs, its hands-on findings or its spikes record as needing more than one try.
4. **Check the parity links.** New departures and Confirm rows in `docs/PHASE2-PLAN.md`, new rows in the reference's section 15 and new backlog rows are linked from 08 and from the command's note in 03 by number (U35, departure 39, P23), not copied; a "Coming in Phase N" box in 06 names the backlog rows a user would look for, by number and a few words.
5. **Re-check the `file:line` citations** in the hand-written text. The citations were read at the commit each file's opening paragraph names (`main @ 55ad577` for every file written in passes 1 to 4). The routine:
   1. `python tools/kb_gen.py --refs <sha>` with the sha from INDEX's "Last verified" line: it asks git which files differ between that commit and the working tree and prints every `` `path:line` `` or `` `path:a-b` `` citation in the hand-written text (the generated blocks are skipped) that points into one of them, with the KB file and line it sits on and what the cited source line reads now; a bare file name such as `app.py:42-53` is matched by name, and a line past the end of the file is flagged ([05-scripts-and-tools.md](05-scripts-and-tools.md) section 6).
   2. For each line printed, open the cited source line and confirm it still says what the KB claims; fix the line numbers, or the claim, where it does not.
   3. Citations the mode cannot list, because they give the path once and the lines in prose ("`main`, lines 966-999", "lines 16-21"), are found by searching the KB for the changed file's name: `git grep -n "kb_gen.py" -- docs/kb`; citations into `STATUS.md`, the plan and the reference are by section title, so a renamed section is found the same way with the old title.
   4. Say in the commit message how many citations were listed, how many checked and how many fixed.
   5. Set the commit each file's opening paragraph names ("read at `main @ ...`") to the new one once that file is re-checked: `git grep -n "main @" -- docs/kb` lists them.
6. **Bump INDEX's "Last verified: `main @ <sha>` (<date>)"** to the commit the KB now describes, once every step above is done for it.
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
[ ] INDEX "Last verified" bumped
[ ] --check fresh; second run no change; test_kb_gen passed; 0 missing links; largest file N lines
[ ] full traced suite N passed; commit <sha>; run <number> green, "N passed"
```
