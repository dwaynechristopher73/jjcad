# Hand-off note: build session PP3 (Phase 2.5, group 1 and the start of group 2), 2026-11-15

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 307 and S1 to S27 of `docs/status/phase-2-5-decisions.md` in force; M1 and M2.
- The session ran on Fable 5.2 (`claude-fable-5-2`). No summary of the context; the reading at the hand-off was 71 percent.
- Step 0: decisions 306 and 307 recorded with their edits (the SPEC's M-Q and E4, Confirm row U128).
- E6a passed: `jjcad/core/errors.py` (`CommandError`, `Fix`, a catalogue of 30 codes, `error_of`, `coded`, `carry`, `plain_words`); every error class coded; no kernel text on screen; API 1.19.0.
- E2 passed: ids never used twice (`Document.id_marks`), `Feature.body_ids`, saved counters, `profile:<boundary>`, `jjcad/core/handles.py`; file schema 11; API 1.20.0.
- E6a: two reviewer rounds (2 blockers, 4 majors, then a pass); E2: one round (5 majors, four fixed, one answered). Every fix test first.
- E2 moved 332 hands-on states (ids renumbered after the scripts' undos, 0 differing pixels); promoted under M2 (S27).
- After the promotion `handson_check.py --all` (2026-11-15 00:54, 57.5 min): views 700 PASS, 0 FAIL; steps 123 PASS, 1 FAIL (p2c5 step 6 named its mirror line `L1`; the script fixed, p2c5 whole: 20 steps and 270 views PASS).
- No red run (839 to 845 green). Two local full gates failed once each and were mended before any push.

## Items left

- 23 build items, in the SPEC's order: E7, E3a, E3b, E4, E1b; E5a to E5e; E5f, E6b, E8, E17, E9; E10, E11, E12, E13, E19; E14, E15; E16 in the close-out.

## Open points for Dwayne

- One for Dwayne (S26): a sketch named after its DXF or SVG layer can get that name again after an undo; left so.
- For the planner chat: E2 moved 332 hands-on states, promoted under M2 (S27); its check of the kept goldens.
- For E3a's builder: a script that undoes now sees new ids afterwards, so hands-on states may move again (S27).
- For E6b's builder: 382 general-code raise sites and 98 uncoded built-in raises, held by `tests/unit/test_errors.py`.
- For E4's builder: decision 307's two cases and their tests are in the SPEC's E4 (Confirm row U128); S21 stands.
- The planner chat's notes on E3a's and E3b's sources (open the page before leaning on a quote) and on E1a's flags were not reached.
- E6a's small-screen gate's pointer line read a move of one and two pixels; every other gate put the pointer back.
- Session marks in `.gate/sessions` are Dwayne's to delete; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E6a's round one notes: eight taken (S24). Round two's: two taken in E2's first commit (a Fix's hash; the figure's split), three answered.
- E2's notes: four taken, six answered (S26).
- The planner chat's note on errors' severity: taken, `CommandError.severity` (S23 h).

## Method changes

- M2: a hands-on view whose picture is its golden's (0 differing pixels) and whose state alone differs is read by its state, by script (`docs/progress/reports/session-pp3-state-renaming.py`); a view with a differing pixel is still opened at full size.
