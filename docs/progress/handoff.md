# Hand-off note: session M1 (method v2, Fable 5.1), 2026-10-31

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6`; step 0 finished B10 (mutmut 2.5.1 on a throwaway copy, decision 154) and recorded decisions 154 and 155.
- M-A passed: CLAUDE.md at 91 lines with the INVARIANTS block, `.claude/rules/ui-and-tests.md` and `sketch.md`, decision 151's four cuts.
- M-B passed: `verify_report.py`'s invariants guard and M-entry check, `items.py method`; the commit guard keeps the ui-job words in the subject (M2).
- M-C passed: `docs/prompt-template.md`, `tools/make_prompt.py` (this prompt is its output), the linter's 1,200-word limit, this note's five sections.
- Decisions 1 to 155, S1 to S107 and M1 to M2 in force; no red run; the canvas-grab and Redraw stop rules open.

## Items left

- M-D (the reviewer at one round; the item routine, the queue header) and M-E (the session brief hook, build-method.md section 8, the KB); then chunk 6's DXF and SVG items.

## Open points for Dwayne

- Invariant 6 was reworded in CLAUDE.md, the charter's section 8 and build-method-autonomy.md section 3 as the M1 prompt's item M-A words it ("one main session in the folder; a side stream only in a worktree docs/streams.md registers, B11"); the three documents say only a numbered decision changes an invariant, so the guard flags commit `6bd62b6` in the M1 report until a decision records the wording (S99, S102).
- Runs 442, 444, 447 and 448 ran the hosted ui job on a word in a commit body, about 17 runner minutes each (S98, S101, S103); the commit guard now refuses that (M2, decision 137).
- The nightly's mutation step passes with its survivors as notes in the progress log rather than queue rows (S96); say so if you want survivors queued.

## Minors decided

- S100 (M-A), S101, S103, S104 (M-B), S106, S107 (M-C) in `docs/status/phase-2-chunk-6-decisions.md`.

## Method changes

- M2: the ui-job words as a commit-guard rule (`tools/hooks/commit_guard.py`, commit `6561e04`).
