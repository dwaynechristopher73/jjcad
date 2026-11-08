# Build session PL9 report (chunk 6b, 2026-11-07)

Opus 5.5, on `phase-2-chunk-6b` from PL8's closing commit `e85c888` (run 639 (42412196838) green, 2382 passed). Items: F7 and F8 passed; F9 and on left to the next session, with the whole hands-on run that promotes F7's and F8's moved views as its first open point (S77; the context passed 65 percent at F8's end). Step 0 recorded decisions 232 to 247. No red run, no stop-list point, no queue row.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: main checkout on phase-2-chunk-6b; status clean, no stash; HEAD `e85c888` level with origin, `HEAD^` = `2172ab5`.
- Renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps; 3 passed in 7.94 s.
- Quick gate at setup: 13 passed in 8.93 s. No full gate at setup: HEAD's tree `2ee6fc4c930f` had its full record (2400 passed in 746.73 s) and run 639 green.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 232 to 247, M-I, F11, S70 | `99e1109` | quick (ran full): 2400 passed in 752.4 s | 640 (42422962533), attempt 1, green, 1793 passed in 414.54 s, ui skipped |
| F7: the status bar in Fusion's words, S71 | `3e6d244` | full: 2405 passed in 750.43 s; screen: 612 passed in 540.48 s | 641 (42425877732), attempt 1, green, 1793 passed in 376.37 s, ui skipped |
| F7 review: no hover id, the layout note kept, S72 | `c6e6304` | quick: 1413 passed in 678.32 s; full: 2407 passed in 751.69 s | 642 (42427828570), attempt 1, green, 1793 passed in 389.48 s, ui skipped |
| F7 review round 2: the Leave clears nothing, S73 | `ddbda9c` | full: 2409 passed in 756.25 s; the changed UI tests at 1024 x 728: 14 passed in 15.84 s | 643 (42430023073), attempt 1, green, 1794 passed in 385.23 s, ui skipped |
| F7: p2c6b step 16 framed | `68a4a1c` | full: 2409 passed in 758.53 s (the pointer moved, S76), again 2409 passed in 757.17 s (unmoved) | 644 (42431418625), attempt 1, green, 1794 passed in 385.51 s, ui skipped |
| F8: Enter with nothing picked ends Move/Copy, S74 | `4fe97d9` | full: 2410 passed in 756.68 s; screen: 616 passed in 546.15 s (the pointer moved, S76) | 645 (42433598398), attempt 1, green, 1794 passed in 239.33 s, ui skipped |
| F8 review: Move/Copy's unread value tested, S75 | `093f4cc` | full: 2411 passed in 756.95 s; screen: 617 passed in 546.62 s (the pointer moved, S76) | 646 (42436154589), attempt 1, green, 1794 passed in 408.27 s, ui skipped |
| S76: no test moves the real pointer, a guard | `38ada77` | full: 2412 passed in 758.16 s; screen: 617 passed in 547.33 s, both with the pointer unmoved | 647 (42437877929), attempt 1, green, 1795 passed in 379.64 s, ui skipped |
| M3: the report in the closing commit (decision 247) | `9e191ba` | full: 2413 passed in 758.32 s | 648 (42439065603), attempt 1, green, 1796 passed in 381.35 s, ui skipped |

`python tools/items.py pass`: "F7 passed: 3e6d244, c6e6304, ddbda9c, 68a4a1c; full 2409 passed in 757.17 s"; "F8 passed: 4fe97d9, 093f4cc; full 2412 passed in 758.16 s".

Each new test was seen failing first: F7's S-list and Saved tests on the unfixed code (the R's glyph to x 297 at the list's edge 298; "the new document's status bar still reads 'Saved f7.jjcad'"), its wording tests against a STUB of the old words ('sketch:Sketch1 selected', '1 line selected', 'Looking at F:Box1:top'), its review tests against STUBs ("a hover wrote 'F:Box1:top' on the status bar", "the bar reads '' after the launch's open", "leaving the canvas left '' on the bar", "Sketch Boxs"); F8's on the unfixed code ("Enter with nothing picked kept sketch.move") and its review's against a STUB of `MoveDialog.unread` ("Enter ended move with a value that does not read"); S76's guard against a STUB of the old call ("QTest.mouseMove moves the real pointer (decision 67): ['tests/ui/sketch/test_chunk6b_status_words.py:200']"); M3's before the change and against a STUB ("DID NOT RAISE PromptError"). `git grep -n --untracked STUB -- jjcad tests tools` was empty after each.

## Real-input runs

- p2c6b `--steps 11,16` on `ddbda9c`: step 11's checks ok (the label read '1 Sketch selected'); step 16 FAIL by the script: its sketch unframed, the line's clicks fell off the canvas, its first view a lone point ('1 Sketch Point selected'); fixed in `68a4a1c` (framed as step 3 is, a line checked before it is clicked).
- p2c6b `--steps 16` after the fix: every check ok.
- p2c6b `--steps 17` on `38ada77`: every check ok (the tool ended, the dialog closed, nothing moved, 'Select the objects to move' on the bar).

## Readings (decisions 47, 183, 186)

- Read at full size, each PASS: `p2c6b.step_11_selected` (Sketch1's row lit, '1 Sketch selected'; its golden differs by the label's words only, F7's change), `step_16_line_selected` ('1 Sketch Line selected'), `step_16_mixed` ('2 objects selected'), `step_16_search_list` (the 2-Point Rectangle row in view, its R whole beside the scroll bar, read enlarged sixfold), `step_17_move_open` (the Move/Copy dialog, Move Object on Select), `step_17_enter_ends` ('No active command', the line where it was).
- None promoted: each came from a lone `--steps` run (the memory "promote a step's views from the whole script"); the next session's whole run takes them with every other view F7 and F8 move (S77).

## Reviewer rounds (decision 138)

- F7, two rounds (S72, S73). Round 1 (`3e6d244`): 1 blocker (a hover wrote the element's id, F:Box1:top, on the status bar, over Create Sketch's prompt too), 1 major (a file opened at launch emptied the bad-layout note), both fixed in `c6e6304`. Notes: the S-list test's margins for a greyscale renderer (taken); the Saved test's 4 s timer lengthened (taken); an add-on's type as "Sketch <Noun>" (taken); `_counts_by_kind` deleted (taken); the fit test's longest label (answered: a permanent label sized to its text, the message shortened beside it, B15); "Reading name..." cleared by New during a STEP read (answered: the button says what it does, the read's end posts its words); open_message kept by the call order (answered). Round 2 on the blocker's fix alone: 1 major (the canvas's Leave still wrote an empty message), fixed in `ddbda9c`. Notes: `sketch_type_name`'s plural (taken, with a test); the e2e still-seen check (taken); `_window_note` kept (answered: read only while it is the bar's last message); the layout-note test copies `build`'s order (answered: `build` makes a QApplication and loads every plugin; `test_relaunch.py` runs the real launch).
- F8, one round (S75): 1 major (Move/Copy's unread value on Enter with nothing picked untested), fixed in `093f4cc` with a failing test first. Notes: the docstring (taken); `picked` required (taken); step 17's refusal check (taken); the end judged on state as the four earlier rows (answered: step 17's view shows the panel); the owed small-screen run (answered: it ran, and again on the final tree).

## Session-settled entries

S70 (step 0's placements), S71 (F7's research and build), S72 and S73 (F7's review rounds), S74 (F8), S75 (F8's review), S76 (the real pointer moved by a test of F7's, the guard), S77 (the whole run moved to the next session), S78 (the report and the closing gate), each in `docs/status/phase-2-chunk-6b-decisions.md`.

## Method changes

- M3 (decision 247, `9e191ba`): before, the report lived only at `.gate\session-<name>-report.md`; after, the same text is also committed as `docs/progress/reports/session-<name>-report.md` in the closing commit, the template's closing instructions say so and `tools/make_prompt.py` refuses a template that does not; evidence: decision 247, the test seen failing first; the guard: every generated prompt carries it, the copy byte for byte.

## Open points

- First, before F9 (S77): `python tools/handson_check.py --all`, each FAIL and NEW-VIEW read at full size and promoted with its cause.
- For the planner chat: place backlog row P60 (Fusion's default measure; decision 217 rule 2) and list it for Dwayne.
- For the planner chat: the 697 kept goldens (`python tools/golden.py kept --handson`, then `checked --handson`).
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `6beeca169a53`, S78): "full: 2413 passed in 758.33 s", goldens 18 compared, no trace written, "the real pointer at (683, 20) before and (683, 20) after". The report copy is then added under a quick gate (S78).
