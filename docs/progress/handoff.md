# Hand-off note: build session PL20 (chunk 6b's twentieth session: M-K), 2026-11-10

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 268, S1 to S126 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- The session ran on Fable 5.2 at medium effort (Dwayne set it with `/model` before the prompt; decision 264). No decision above 268 in the planner chat's file.
- M-K passed (decision 266): `python tools/session_start.py` prints `GO: ...` or `STOP: ...` in one line, exit 0 or 1, and changes nothing (`8313a46`, S125); the reviewer's one round PASS, four notes taken (`f39e4cd`, S126); 22 headless tests on a temporary repository with recorded `gh` output, each seen failing first.
- `docs/testing/build-task.md` holds the task's instruction, the check's ten stops, how a note says STOP, the one-ahead cap and the set-up steps; `.claude/settings.json` sets Opus 5.5's effort to xhigh by `modelSettings` (S125 (7)).
- The scheduled task is not switched on: Dwayne sets it up from the planner chat's steps. No real-input script ran this session; no golden changed.
- No red run. Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N23, then N25 to N30, in `docs/progress/items.json`'s order.

## Open points for Dwayne

- For the planner chat: `.claude/settings.json`'s `modelSettings` line is not proved on an Opus run (S125 (7)); the task's instruction ends a run that is not Opus 5.5 at xhigh, an addition to decision 266's instruction.
- For the planner chat: write `.gate/planner-ok` before the task is switched on; a missing file stops every start (S125 (5)).
- After the merge into `main`: `gh workflow run upstream-digest.yml` once; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing: S66 (p2c5's framing), S68 (`p2c3.step_00_sketch`), S116 (p2c6b step 19's lit origin squares).

## Minors decided

- M-K's review (S126): two notes answered: the instruction's model-and-effort read rests on the session tool giving `effort` in a scheduled run (first seen on the watched run); no test runs the real `gh` (the check's own command answered twice this session).
- Carried notes:
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c6 step 20 checks that its line exists, and glides to its second click as p2c6b step 23 does (the planner chat's note for PL20: no line was drawn in any run until N22, and no check noticed); p2c3 step 8's 45-degree line runs off the canvas's top (judged on its part on the canvas since S123); p2c3 step 10's dragged text lands on the driven one; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8); p2c5 step 12's note expecting schema 8 (the file is 9). U85 stays for the research assistant.
  - Later method items, not reached: `--steps` on p2c4 or p2c5 clears that chunk's other views; a change to the tools the whole suite reaches runs the quick gate at the full level; the gate's record names no Pillow version (UP1's review); the full gate does not run a changed UI test at 1024 x 728 (N21).
  - For the next Pillow move: 13.0.0 deprecates `Image.getdata()` (gone in 14) at five hands-on call sites (`docs/kb/licences.md`).
  - A badge of a stack chooses its side at the canvas's edge alone, so a column right at the edge can split (S115).
  - N22's: the app bar's row still scrolls in a window under about 800 px wide (S117); the hand-written KB pages (02, 06, 07-B6, 09) still describe the scrolling row, for the chunk's close-out update; a QTest click on a family's entry opened no submenu in one whole UI run, while by real input every such pick opened its submenu in three whole runs (S120, S124): a test's quirk.
  - `p2c5.step_12_reopened` and `p2c6.step_16_broken` stay as promoted (read by the planner chat; no decision asks a reopened view to clear the bar).

## Method changes

- None this session.
