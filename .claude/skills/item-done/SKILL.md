---
name: item-done
description: JJ CAD's per-item routine (build-method.md, section 4, item B7). Run it when a build item's code and tests are written and committed, before the item is called done.
argument-hint: <item id>
---

# Item done: the per-item gates, in order

For one item of the chunk's SPEC (`docs/specs/<chunk>.md`), started with `python tools/items.py start <id> --session <S>`. Each step's output goes into the session's report. A step that fails stops the routine: fix the cause (root cause first, a failing test first, a new commit) and run the routine again from step 1.

1. **Ready.** The item's code and tests are committed; each new test was seen failing first against a `STUB` (the commit message says what each failed on); `git grep -n STUB -- jjcad tests tools` is empty; `python tools/kb_gen.py` ran before each code commit; `python tools/gate.py quick` passed before each commit. Each commit is pushed alone by its full sha written out (`git push origin <sha>:refs/heads/<branch>`), and `gh run list --commit <sha>` shows one run for it.
2. **The full gate.** Ask Dwayne to leave the mouse and keyboard, then run `python tools/gate.py full` on the item's final tree; make no edit while it runs (the edit guard blocks one). It passes only with every test passed, no skip but the NEW-VIEW goldens it lists by name, no trace written and the pointer where it was. A failing canvas-grab test, or "Windows fatal exception: access violation", is a stop rule (`STATUS.md`, "Rules in force"): stop, root cause first.
3. **The reviewer.** Make the folder (`New-Item -ItemType Directory -Force .gate/review`; `.gate/` is git-ignored), then write the item's diff with `git diff <the commit before the item's first>..HEAD --output=.gate/review/<id>.diff -- . ":(exclude)docs/kb" ":(exclude)docs/progress"` (git writes it as UTF-8, which a PowerShell redirection would not; the generated KB tables and the progress files are left out). Then call the Agent tool with `subagent_type: "reviewer"` and a prompt naming the item id, its SPEC section, the diff file, the commits with what each test failed on, and for a product item the Fusion reference section. Every finding is fixed (a failing test first, a new commit, then this routine again from step 1, the reviewer included, on the fix) or answered in writing in the report: why it is not a defect (the session prompt's "every finding fixed or answered", S21).
4. **The small screen.** `python tools/gate.py screen` for a change to the UI: a toolbar, a menu, a dock, a panel, or any test under `tests/ui`.
5. **The explore pass**, for a UI item once T4's kit exists: about 10 minutes, inside the desktop lock; its verdict goes into step 6.
6. **Record it.** `python tools/items.py pass <id> --commit <sha> [--commit <sha> ...] --reviewer "<the verdict; each finding fixed in <sha> or answered>" [--explore "<the verdict>"]`. The progress files it writes (`docs/progress/`) ride with the session's next commit, the next item's first commit or the hand-off commit, never a commit of their own.

A question only Dwayne can answer goes to the decision queue, `python tools/items.py block <id> --question "..." --option "<the recommendation>" --option "..."`, and the builder moves to the next unblocked item. Decision 101's stop list (a scope change, a Fusion departure, a risk to his files, a stack or dependency change, Fusion behaviour no Autodesk source settles) still stops the session.
