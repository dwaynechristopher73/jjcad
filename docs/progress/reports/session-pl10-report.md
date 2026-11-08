# Build session PL10 report (chunk 6b, 2026-11-08)

Opus 5.5, on `phase-2-chunk-6b` from PL9's closing commit `eb0cbf0` (run 649 (42440668642) green, 2395 passed). Items: F9 passed; F12, found on the way (decision 217 rule 1), built and reviewed, then put back and blocked on queue row Q15; F10 and on left to the next session (the context passed 60 percent at F12's whole run). Step 0 recorded decision 248. S77's whole run read and promoted. No red run, no stop-list point; one queue row (Q15).

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: main checkout on phase-2-chunk-6b; status clean, no stash; HEAD `eb0cbf0` level with origin, `HEAD^` = `9e191ba`; the reviewer agent offered.
- Run 649 (42440668642): `python tools/run_count.py 42440668642`: "2395 passed (ui 599 in 1401.54 s, headless 1796 in 387.22 s)".
- Renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps; 3 passed in 8.64 s.
- Quick gate at setup: 13 passed in 8.93 s. No full gate at setup: the closing tree's full record `6beeca169a53` (2413 passed in 758.33 s) and run 649 green.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decision 248, P60 placed, S79 | `a343c17` | quick: 13 passed in 8.89 s | 650 (42462859213), attempt 1, green, 1796 passed in 419.74 s, ui skipped |
| S77: 182 views F7 moved promoted | `915378b` | quick: 127 passed in 45.74 s | 651 (42466918401), attempt 1, green, 1796 passed in 436.77 s, ui skipped |
| p2c6b steps 16 and 17 framed from far out; F12 found, S80 | `1337f58` | quick: 139 passed in 56.6 s | 652 (42467144592), attempt 1, green, 1796 passed in 305.62 s, ui skipped |
| F9: an opened STEP model stays through a step, S81 | `c9b232b` | quick: 1969 passed in 704.79 s; full: 2417 passed in 761.54 s; screen: 619 passed in 548.65 s | 653 (42468199009), attempt 1, green, 1798 passed in 368.58 s, ui skipped |
| F9 review: the base bodies never written to, P61, S82 | `7d33bf6` | quick: 1961 passed in 704.63 s | 654 (42470887199), attempt 1, green, 1798 passed in 230.72 s, ui skipped |
| frame() back to 16 notches, S83 | `d069cb0` | quick: 1964 passed in 704.49 s | 655 (42472330656), attempt 1, green, 1798 passed in 367.7 s, ui skipped |
| F9: step 18's four views promoted | `7367482` | quick: 1978 passed in 699.72 s; full: 2417 passed in 758.92 s | 656 (42473311015), attempt 1, green, 1798 passed in 408.35 s, ui skipped |
| F12: an empty design keeps its scale, S84 | `3b31028` | quick: 729 passed in 591.23 s; full: 2419 passed in 760.67 s; screen: 621 passed in 548.0 s | 657 (42476108926), attempt 1, green, 1798 passed in 315.34 s, ui skipped |
| F12 review: a lone point, the view's place, S85 | `c8f7684` | quick: 726 passed in 587.57 s | 658 (42478864148), attempt 1, green, 1798 passed in 302.71 s, ui skipped |
| F12 put back, blocked on Q15, S86 | `d877127` | quick: 725 passed in 592.18 s | 659 (42483205949), attempt 1, green, 1798 passed in 409.62 s, ui skipped |

`python tools/items.py pass`: "F9 passed: c9b232b, 7d33bf6, 7367482; full 2417 passed in 758.92 s". `python tools/items.py block F12`: "F12 blocked on Q15; the builder moves to the next unblocked item".

Each new test was seen failing first. F9's on the unfixed code and against a STUB of `RegenContext` starting from no bodies: "Sketch1 was drawn on face F:inch_box:f4, which no longer exists"; "assert ['Body1'] == ['Body1', 'Body2']"; "assert '' == 'sketch'"; "assert 0.0 > 0.7". F9's review assertion against a STUB taking the base dict itself: "assert ['Body1', 'Body2'] == ['Body1']". F12's (now removed with its fix, S86) on the unfixed code: "assert 6103 == 20037 ± 601.11"; its review's one-point test on the void-only check (26262 to 8217 pixels) and its centre check against a STUB putting back the pan (y 161.7 to 103.7). `git grep -n --untracked STUB -- jjcad tests tools` was empty after each.

## Real-input runs

- `handson_check.py --all` on `a343c17` (04:10, 44.4 min, no stop line): 427 views PASS, 182 FAIL, 2 NEW-VIEW; every FAIL in F7's places; p2c6b steps 16 and 17 framed at "0.00 px a millimetre (aimed at 6.04)", no line drawn (S80).
- p2c6b `--steps 15,16,17` with a framing diagnostic: the sketch's origin and (100, 0) mm 19 and 14 px apart (S80).
- p2c6b whole on `7d33bf6`: steps 3, 4, 6 and 8 failed by 3 to 6 per cent (1337f58's 60-notch framing past the goldens' 16-notch cap) and the input guard stopped step 9 on a drag outside the app; `frame` put back (S83).
- p2c6b `--steps 18` on `d069cb0`: every check ok (the model drawn, the sketch on the top face 12.7 mm up facing +Z, the model after Finish Sketch and Ctrl+Z).
- `handson_check.py --all` on `c8f7684` (07:51, 42.5 min, no stop line): 160 PASS, 427 FAIL, 14 NEW-VIEW; p2c6 steps 14 to 20 could not start their sketches, the XY square's pick point (754, 648) under the navigation bar; F12 put back and its 441 candidates discarded (S86).

## Readings (decisions 47, 183, 186)

- S77's 182 FAIL views, measured by layout part from `golden_pending/handson` (185 changed parts, every one in the status strip or the S list's shortcut column and edge) and read at full size as 39 distinct before/after pairs, each PASS with its cause: Fusion's type names and N objects selected, no hover id, the bar emptied on another document, the S list's R whole and its lit row to the edge, a long message shortened one word sooner. Recorded with `golden.py read --handson` and promoted in `915378b`; the replaced goldens kept in `handson_golden/.replaced/`.
- p2c6b step 17's two new views (no line in them, S80) not promoted.
- p2c6b step 18's four new views read at full size PASS (the block opened view only; the sketch on its top face seen square on; Finish Sketch; Ctrl+Z with Sketches (0)) and promoted in `7367482`; the finished view's words corrected (an empty sketch draws nothing).

## Reviewer rounds (decision 138)

- F9, one round (S82): PASS, 0 blocker, 0 major. Notes: the base dict's copy tested (taken); the module docstring (taken); step 18's colour check (taken); the canvas keyboard before Ctrl+Z (taken); saving an opened STEP model with its sketches, Fusion thought to save (answered: backlog P61, decision 217 rule 2); the API history line (taken).
- F12, one round (S85): 0 blocker, 3 majors. Major 1, a lone point's bounds (fixed, a test seen failing); major 2, the pan untested (fixed, a test seen failing); major 3, an empty design's Home not returning to a home view (answered: N24's research, P28 and N24 name it). Notes: S84's stray tab and early "promoted" (taken); step 19's silent Home skip (taken); its Ctrl+N unconfirmed (answered: nothing shows a new empty design); the Ctrl+N test's figure (taken); `canvas.scene.zoom` in a setup (answered: precedent). The whole run then showed major 3 is F12's own condition: F12 put back and blocked (S86).

## Session-settled entries

S79 (step 0's placements), S80 (S77's run, the vanishing scale, F12 found), S81 (F9), S82 (F9's review), S83 (the framing change put back), S84 (F12), S85 (F12's review), S86 (F12 put back and blocked on Q15), each in `docs/status/phase-2-chunk-6b-decisions.md`.

## Method changes

None.

## Open points

- Q15 for Dwayne (F12): which view an empty design's Home returns to; recommended: N24's research first, then F12 with it.
- For the planner chat: place backlog row P61 (saving an opened STEP model with what is made on it) and list it for Dwayne; P60 placed by decision 248.
- For the planner chat: the kept hands-on goldens (`python tools/golden.py kept --handson`, then `checked --handson`): PL8's 697 and PL10's 182.
- Until F12: a whole run still loses p2c6b steps 16 and 17's line (S80).
- S66: p2c5's framing in one whole run of four. S68: `p2c3.step_00_sketch`'s origin hover by timing.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `e18739131d9e`, S78): "full: 2417 passed in 762.69 s", goldens 18 compared, no trace written, "the real pointer at (683, 20) before and (683, 20) after". The report copy is then added under a quick gate (S78).
