# Hand-off note: build session PL12 (chunk 6b's twelfth session: F12, N24), 2026-11-08

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 250, S1 to S96 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- F12 and N24 passed (decision 249): an empty design's Home and a new design show the default home view, the launch view, the same each time; Fit with nothing to frame leaves the view (S95).
- F12's whole hands-on run and its reruns: no failed check in any chunk after four script fits (p2c3 step 10, p2c5 step 0, p2c6 step 8, p2c6b step 19); 487 views read and promoted, p2c6b steps 16 and 17 pass again (S96).
- F13 and F14 found by the reading (decision 217 rule 1), placed after N24: the Parameters dialog's driven row under Automatic Compute; a point's marker without its cross bar. Their 8 views read FAIL, not promoted.
- M-H was begun and set aside for F13 and F14; nothing of it is committed.
- Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- F13, F14, then M-H, M-I, N16 to N23 and N25 to N30, `tools/make_prompt.py` taking them in file order.

## Open points for Dwayne

- PL11's 3 kept hands-on goldens stay kept: `golden.py checked --handson` deletes the kept copies, and this session's permission check refused it. Run it, or allow it for the next session.
- For the planner chat: the 487 hands-on goldens F12's whole run replaced (`python tools/golden.py kept --handson`).
- F13's and F14's views (`p2c3.step_05_width_row`; p2c4 steps 5, 8 and 11) stay FAIL until their items.
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing.

## Minors decided

- F12's reviewer notes taken in `2615d65` or answered in the report, one line each (S95).
- M-H, for its builder: the gate's 30-second countdown and the hands-on 5-second one become one check, Windows' last-input time (`GetLastInputInfo`) waited on until 300 s quiet, `.gate/dwayne-here` holding it; the hands-on input guard calls the same pause before every input, pointer moves too. The prompt linter lets "idle-input" through, not "idle" alone (S56).
- Carried notes:
  - Body IDs are numbered at each regeneration (S49): ROADMAP's Phase 2.5 E2 carries it.
  - `badges.py` reads a direction over one millimetre, so a badge below a pixel a millimetre is offset the wrong way: for N21 (S54).
  - After a value box's refusal is answered the bar stays empty while the tool waits (S50, S51).
  - `p2c6.frame` stops at the first wheel notch inside 0.8 of its aim, or at 16 notches short of it (S55, S83): with decision 209's `frame` work, N22.
  - Text, Edit Text and the Insert dialogs keep their messages until OK or Cancel (S40). Where two fields do not read, the words stay the first's until all read (S46).
  - Older, carried: for N22 the Sketch row's scroll bar hides its panel names; a copy's side is judged for one-to-one links in a Translate only (S35, S36); a row goes to the bottom on a rename and on a delete's undo; the Browser's sketch row goes unlit after a step that keeps it (S49).
  - For a later script pass: p2c3 step 2's `FAIL:` line inside a NEEDS-HUMAN step; p2c3 step 8's new line; the Length box's caret in `p2c3.step_07_boxes` and `step_07_padlock` (S4); `p2c5.step_13_distance_d` (S8); p2c5 step 12's note expecting schema 8 (the file is 9). U85 stays for the research assistant.
  - Later method items, not reached: a commit of `tools/handson/goldens.json` alone runs about 140 tests in the quick gate; `--steps` on p2c4 or p2c5 clears that chunk's other views; a quick gate that reaches `jjcad/ui/viewer` runs about 740 tests in 10 minutes.

## Method changes

- None this session.
