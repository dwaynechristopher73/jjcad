# Hand-off note: build session PL14 (chunk 6b's fourteenth session: M-H, M-I), 2026-11-09

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 258, S1 to S102 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- Step 0 recorded decision 258 (Mesa stays off this PC; the hosted ui job is the Mesa check) and Confirm row U97's two Autodesk quotations (it stands as built).
- M-H passed: `gate.py full` and `screen` and the hands-on scripts start only once 5 minutes pass with no mouse or keyboard input (`tools/idle_input.py`, GetLastInputInfo) and pause for `.gate/dwayne-here` or input from outside the run; `--no-countdown` is gone (S101).
- M-I passed: the weekly `upstream-digest` workflow (first run after the merge into `main`), `tools/upstream_digest.py`, the run readers reading the `tests` workflow alone, CLAUDE.md's Upgrades rule, `docs/kb/licences.md` and `kernel-lessons.md` (S102).
- No red run. Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N16 to N23 and N25 to N30, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- For the planner chat: Pillow 12.3.0 has 59 OSV advisories (published from 2026-10-21) and 13.0.0 is out; a pin move under decision 236.
- For the planner chat, licences (`docs/kb/licences.md`): the cadquery-ocp wheel ships no OCCT notice, the PySide6 wheels only a Qt-Commercial licence file, and pywin32's PyPI field disagrees with its parts.
- After the merge into `main`: dispatch the digest once (`gh workflow run upstream-digest.yml`) and read its issue.
- For the planner chat: the quick gate's UI tests run with no idle-input wait (S101), relevant once decision 215's scheduled task runs sessions.
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing.

## Minors decided

- M-H's review notes (rounds 1 and 2) and M-I's (rounds 1 and 2) taken in their commits or answered in S101 and S102, one line each in the report.
- Carried notes:
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - `badges.py` reads a direction over one millimetre, so a badge below a pixel a millimetre is offset the wrong way: for N21 (S54).
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim, or at 16 notches short of it (S55, S83): with decision 209's `frame` work, N22.
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8); p2c5 step 12's note expecting schema 8 (the file is 9). U85 stays for the research assistant.
  - Later method items, not reached: a commit of `tools/handson/goldens.json` alone runs about 140 tests in the quick gate; `--steps` on p2c4 or p2c5 clears that chunk's other views; a quick gate that reaches `jjcad/ui/viewer` runs about 1,340 tests in 11 minutes; a change to the tools the whole suite reaches runs the quick gate at the full level (13 minutes).

## Method changes

- None this session (M-H and M-I are method items built to their decisions; no M-entry).
