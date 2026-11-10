# Hand-off note: build session PL19 (chunk 6b's nineteenth session: N22 finished and passed), 2026-11-10

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 268, S1 to S124 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- Decisions 266 to 268 recorded with their edits (`5f1a487`); M-K added to the items, first among the todo ones.
- N22 passed: decision 268's Select panel (`dbb567c`, S121); the reviewer's one round PASS, four notes taken (`874b60f`, S122); the first whole runs since N22: one app fault fixed (a dialog's message line asks for its room, `d69e3f1`), one probe fault and the scripts' places and readings (`d69e3f1`, `6851b07`, S123); all 652 moved hands-on views read at full size and promoted by cause (S124), 644 replaced goldens kept in `handson_golden/.replaced` for the planner chat's check.
- The final `--all` run against the promoted goldens: 110 steps PASS, 54 NEEDS-HUMAN, 1 FAIL (p2c6b step 19's origin squares lit, S116's timing point); p2c6b whole again: 26 of 26 steps PASS, 106 views PASS.
- No red run. Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- M-K (decision 266: `tools/session_start.py`, the scheduled task's start check), then N23, N25 to N30, in `docs/progress/items.json`'s order.

## Open points for Dwayne

- For the planner chat: the Solid tab's Select panel left to Phase 4 (S121); `p2c5.step_12_reopened` and `p2c6.step_16_broken` promoted with an overlap in their reading (S124).
- For the planner chat: the 644 replaced hands-on goldens in `handson_golden/.replaced`; `step_18`'s 26 px status box unchanged since before N22 (S124).
- After the merge into `main`: `gh workflow run upstream-digest.yml` once; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing: S66 (p2c5's framing), S68 (`p2c3.step_00_sketch`), S116 (p2c6b step 19's lit origin squares, again this session).

## Minors decided

- N22's review (S122): three notes answered: the row cut below about 630 px (no screen JJ CAD runs on reaches it); `tools/spikes/uia_names.py` reads a removed probe key (a spike, not a gate); p2c4's "no tool started" checks now rest partly on Select's light (they still tell a tool from none).
- Carried notes:
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 8's 45-degree line runs off the canvas's top (judged on its part on the canvas since S123); p2c3 step 10's dragged text lands on the driven one; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8); p2c5 step 12's note expecting schema 8 (the file is 9). U85 stays for the research assistant.
  - Later method items, not reached: `--steps` on p2c4 or p2c5 clears that chunk's other views; a change to the tools the whole suite reaches runs the quick gate at the full level; the gate's record names no Pillow version (UP1's review); the full gate does not run a changed UI test at 1024 x 728 (N21).
  - For the next Pillow move: 13.0.0 deprecates `Image.getdata()` (gone in 14) at five hands-on call sites (`docs/kb/licences.md`).
  - A badge of a stack chooses its side at the canvas's edge alone, so a column right at the edge can split (S115).
  - N22's: the app bar's row still scrolls in a window under about 800 px wide (S117); the hand-written KB pages (02, 06, 07-B6, 09) still describe the scrolling row, for the chunk's close-out update; a QTest click on a family's entry opened no submenu in one whole UI run, while by real input every such pick opened its submenu in three whole runs (S120, S124): a test's quirk.

## Method changes

- None this session.
