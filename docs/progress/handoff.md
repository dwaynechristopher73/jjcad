# Hand-off note: session M1 (method v2, Fable 5.1), 2026-10-31

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6`; step 0 finished B10 (mutmut 2.5.1 on a throwaway copy, decision 154) and recorded decisions 154 and 155.
- M-A passed: CLAUDE.md at 91 lines with the INVARIANTS block, `.claude/rules/ui-and-tests.md` and `sketch.md`, decision 151's four cuts.
- M-B passed: `verify_report.py`'s invariants guard and M-entry check, `items.py method`; the commit guard keeps the ui-job words in the subject (M2).
- M-C in progress: `docs/prompt-template.md`, `tools/make_prompt.py`, the linter's 1,200-word limit.

## Items left

- M-C (if not passed by the hand-off), M-D (the reviewer at one round), M-E (the session brief); then chunk 6's DXF and SVG items.

## Open points for Dwayne

- Invariant 6 was reworded in CLAUDE.md, the charter's section 8 and build-method-autonomy.md section 3 as the M1 prompt's item M-A words it; the three documents say only a numbered decision changes an invariant, so the guard flags commit `6bd62b6` until a decision records the wording (S99, S102).
- Runs 442, 444, 447 and 448 ran the hosted ui job on a word in a commit body (S98, S101, S103); the commit guard now refuses that (M2).

## Minors decided

- S100, S101, S103, S104 in `docs/status/phase-2-chunk-6-decisions.md`.

## Method changes

- M2: the ui-job words as a commit-guard rule.
