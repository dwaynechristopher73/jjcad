# Build session PL27 report (chunk 6b, 2026-11-12 to 2026-11-13)

Build session PL27, the twenty-seventh of chunk 6b, on `phase-2-chunk-6b` from PL26's closing commit `aace8a1`. Model: Opus 5.5 (`claude-opus-5-5`, the session's own model ID; Dwayne's choice for this session, the planner chat's file). Step 0 recorded decisions 285 to 287 with their edits and placed three items (M-O, F24, F25). Two items passed: F15 and F20. F21, F22 and M-O are left, then F24 and F25. No red run. The context was never summarised.

Context readings (`mcp__ccd_session_mgmt__get_usage`, `percentUsed`): 15 at F15's start; 37 after F15's first commit; 49 before F15's confirming run; 54 before F20's round-one fix's full gate; 57 before its round-two fix's full gate; 62 at the hand-off. Decision 285 bound the session from its setup: F20 started at 50, under the 60 percent line; no item was started past 60 and none ran past 77. From 20 percent on no turn ended on a wait longer than 40 minutes: each hands-on run and gate chain was cut by a background timer of 35 minutes or less. No wait of over an hour passed, so decision 285 (c)'s proof is still to come.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, "Windows-11-10.0.26300-SP0", the origin on GitHub, the main checkout alone (`tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"), status clean, no stash. The `reviewer` agent type was offered and used. The prompt's last line reached the session.
- HEAD `aace8a1` level with origin, its subject "P2: chunk 6b session PL26 hand-off: ...", `git rev-parse HEAD^` the header's `b69c1e0`. HEAD's run 785 (43334844618), attempt 1, green: `python tools/run_count.py 43334844618`: "2714 passed (ui 706 in 1468.37 s, headless 2008 in 307.77 s)"; in STATUS.md's PL26 table since step 0.
- Install by `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.8 fps".
- Quick gate at setup: "quick: 13 passed in 10.0 s". No full gate at setup: `aace8a1` has its full gate on its tree but the report copy (PL26's report) and its green run 785 with the ui job.
- The planner chat's note: `.claude/settings.local.json` read `{"idleCompaction": false}`; `claude --version` on this PC's PATH read "2.1.296 (Claude Code)" (the key needs 2.1.290 or later).

## Step 0

- Decisions 285 to 287 recorded word for word in `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 287 stand."), with their edits: decision 285's context line in CLAUDE.md's hand-off rule (outside the invariants block) and `docs/prompt-template.md`; the charter's section 5 names decisions 284 and 285; `docs/testing/build-task.md` says where the switch lives; backlog rows P72 and P73 and U110's row (decision 286); items M-O, F24 and F25 with their SPEC sections, backlog P70 and P71 naming F24 and F25 (decision 287); in `4cc59e4`.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 285 to 287, three items placed, run 785's counts | `4cc59e4` | quick: 13 passed in 9.85 s | 786 (43343111752), attempt 1, green, 2008 passed in 486.53 s, ui skipped |
| F15: check boxes on the dark theme | `885ee38` | full: 2734 passed in 980.48 s; screen: 726 passed in 694.35 s | 787 (43350145859), attempt 1, green, 2008 passed in 443.77 s, ui skipped |
| F15 review: the scripts read a check box by its new look | `b49a3a5` | full: 2737 passed in 978.89 s; screen: 726 passed in 693.37 s | 788 (43353881904), attempt 1, green, 2011 passed in 358.95 s, ui skipped |
| F15: 180 hands-on goldens promoted on purpose | `53431a1` | quick: 1535 passed in 823.76 s; full: 2737 passed in 986.35 s | 789 (43363591008), attempt 1, green, 2011 passed in 466.74 s, ui skipped |
| F20: a hidden dock's height given back when a dialog closes | `1683a68` | full: 2738 passed in 983.72 s | 790 (43374399864), attempt 1, green, 2011 passed in 362.73 s, ui skipped |
| F20 review: the window's own record of a hidden dock's height | `8c40167` | full: 2738 passed in 986.26 s; screen: 727 passed in 701.71 s | 791 (43377320159), attempt 1, green, 2011 passed in 445.96 s, ui skipped |
| F20 review round two: a dock with no record, Reset layout | `54ecc1c` | full: 2739 passed in 986.35 s; screen: 728 passed in 703.17 s | 792 (43381060692), attempt 1, green, 2011 passed in 453.11 s, ui skipped |
| F20: 29 p2c6 goldens promoted on purpose | `e656be9` | full: 2739 passed in 988.3 s | 793 (43393389117), attempt 1, green, 2011 passed in 477.71 s, ui skipped |
| M5: the prompt lint's idle check reads below the header | `64d7bf7` | quick: 190 passed in 57.66 s | 794 (43395074638), attempt 1, green, 2012 passed in 472.75 s, ui skipped |

What each item is:

- **F15** (S167, S168; `items.py pass`: "F15 passed: 885ee38, b49a3a5, 53431a1; full 2737 passed in 986.35 s"). `jjcad/ui/theme.py` had no check box rule (S137). A read-only subagent searched Autodesk's pages and found no words on the colours. Autodesk's support article "How to change theme in Autodesk Fusion" shows Fusion's dark Preferences, read at full size in this session: ticked boxes are white squares with a dark tick. Decision 272 puts Autodesk's pages first, so a ticked box is white with a dark tick; unticked and disabled follow the radio button (S167). The rule covers a list's check box too (Insert DXF's layers); the canvas's own copy boxes keep their look. A 5 px margin, 8 px spacing and 5 px right padding keep the Windows style's 24 px row and the words' x (the first full gate's 9 failures showed the shorter box moved every row). Tests on screen grabs, each check seen failing on a STUB of its rule: the ticked box ("white 0"), the unticked outline ("off_panel 0"), the disabled box ("white 162 against 162"), the disabled words ("lightest 216 against 216"). Four older tests follow the new look.
- **F20** (S169 to S171; "F20 passed: 1683a68, 8c40167, 54ecc1c, e656be9; full 2739 passed in 988.3 s"). Root cause by measurement (S169): a shown palette is fitted by one dock's `resizeDocks`, which Qt shares out only part of the way from the height it was hidden at; Insert DXF with no sketch showed the palette squeezed beside the dialog, it hid at 68 px, and the next sketch showed it at 228 where it would stand at 334. Now the dialog's opening records the column's hidden docks' heights and its close gives a still-hidden dock its height back while hidden. Round one's blocker: the opening read a hidden dock's widget geometry, which a give-back does not change, so a second dialog undid the fix; the window now keeps its own record (`_hidden_at`). Round two's blocker: a dock hidden with no record (from the launch, after a Reset layout) was left alone; its kept height is now read when the dialog first shows it; its major: Reset layout and a layout's load clear the records. Tests on the title bars' lines on the screen and the docks' heights, seen failing: on the code before each fix ("(218, 228) px tall ... (171, 275)"; "(132, 314) ... (165, 281)") and with each fix's line a STUB.

`git grep -n --untracked STUB -- jjcad tests tools` was empty after each stub run.

## Real-input runs

- F15: `handson_check.py --all` on `b49a3a5` (2026-11-12, no stop line): "Views: 512 PASS, 180 FAIL, 0 NEW-VIEW", no functional check failed; the recalibrated reading held ("the snap_grid box is drawn clear (seen clear)"). The confirming `--all` on `53431a1` (2026-11-13 00:06): "| **all** | 123 | 0 | 50 | 692 | 0 | 0 |", "Views: 692 PASS, 0 FAIL, 0 NEW-VIEW" (the 50 are Confirm rows, by design).
- F20: `--all --from p2c6` on `54ecc1c` (2026-11-13 02:29): p2c6 29 views FAIL on their goldens alone, no functional check failed, p2c6b 139 PASS. The confirming run (03:05): "| p2c6 | 20 | 0 | 0 | 60 | 0 | 0 |", "| p2c6b | 34 | 0 | 0 | 139 | 0 | 0 |".
- No run was stopped by the input guard; no canvas-grab fault; every full gate "no trace written" but F15's first (9 failed, every one a test written to the old look or the shorter box; none a canvas-grab test). S153's slip did not show.

## Goldens promoted

- F15, `53431a1`: 180 hands-on views (p2c1 1, p2c2 12, p2c3 7, p2c4 28, p2c5 74, p2c6 19, p2c6b 39), each read at full size by ten read-only readers against its golden and words (179 PASS, 1 DOUBT read PASS here: p2c4.step_12_dialog_full_screen, whose other change is the taskbar's weather). Cause: the check box's new look, and a disabled box's dimmer words.
- F20, `e656be9`: 29 p2c6 views, read at full size by three readers (29 PASS). Cause: the idle Command panel's room given back, 10 to 139 px shorter (S152's figures).
- The 18 screen goldens pass unchanged (the canvas alone). The replaced hands-on goldens are kept in `handson_golden/.replaced/` for the planner chat's check.

## Reviewer rounds (decision 138)

- F15: one round (S168): 0 blockers, 1 major (the hands-on scripts read a check box by its old look; fixed in `b49a3a5`, `tools/handson/marks.py`, a unit test seen failing), 6 notes: four taken, one stub run added, one answered.
- F20: two rounds (S170, S171). Round one: 1 blocker (fixed in `8c40167`), 5 notes taken or answered. Round two, on the fix: 1 blocker and 1 major (fixed in `54ecc1c`), 4 notes: two taken, two answered. Decision 138 gives no third round; the p2c6 and p2c6b runs by real input checked the fix's views.

## Session-settled entries

- S167 (F15: Autodesk's screenshot; the layout kept), S168 (F15's review), S169 (F20's root cause), S170 (F20's review, round one), S171 (round two).

## Method changes

- **M5** (`64d7bf7`, decision 137): `tools/lint_prompt.py`'s 'no idle session' row read the whole prompt, its header included; make_prompt's header quotes HEAD's commit subject word for word, and `e656be9`'s reads "the idle Command panel's room given back", so the prompt made on it failed its own lint ("18 claims checked, 1 FAIL", row 8) and make_prompt exited 1. After: the row reads the body below the header; the word stays refused in the body. Test `test_a_commit_subject_the_header_quotes_is_not_an_idle_session`, seen failing first ("assert [False] == [True]"). Risk: an idle instruction in the header alone would pass; the guard: the header is make_prompt's own line, the body digest refuses a prompt edited by hand (decision 218), and the body's check is unchanged and tested. Decision 285 (Dwayne's) set the context line and switched idle summarising off; its edits were step 0's.

## Open points

- F21, F22 and M-O are left, in that order; F24 and F25 follow (decision 287).
- For the planner chat: S167 puts a ticked check box white with a dark tick where decision 272's outcome reads "the accent", by decision 272's own order (Autodesk's pages first); 209 hands-on goldens promoted on purpose (180 and 29); S167 to S171.
- A finding logged (`items.py finding`, F15): a whole-screen view masks the taskbar's clock but not its weather widget.
- Decision 285 (c): no wait of over an hour passed in this session, so its proof is still to come; `claude --version` read 2.1.296.
- F20: a dock hidden at a dialog's opening and still shown at its close keeps today's fit (S169); no flow of the app is known to leave one so.
- Carried: session marks make `tools/session_start.py` print STOP (Dwayne's to delete); the digest's first run after the merge; S66, S68, S153 open by timing.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `f20c1c137f51`, S78): "full: 2740 passed in 996.56 s", "full: goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared", "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (683, 20) before and (683, 20) after". The prompt made on `64d7bf7` (run 794 green): "make_prompt: written to ... (1107 words)", "18 claims checked, 0 FAIL".
