# Build session PP24 report (Phase 2.5: E8 passed, E17 in progress), 2026-11-20

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start, route B under decision 318, as the prompt's header named; every request ran on it.

Usage: session claude-opus-5-5 at xhigh: 370 requests, peak context 755321 tokens, cached re-reads 164341528 tokens, output 334159 tokens; subagents claude-opus-5-5 at xhigh (2 agents): 77 requests, peak context 199430 tokens, cached re-reads 8878840 tokens, output 118014 tokens; subagents claude-opus-5-5 at high (1 agent): 18 requests, peak context 55908 tokens, cached re-reads 666871 tokens, output 9777 tokens (python tools/usage_report.py --session PP24; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\72d46720-49d0-489a-bd36-acebadeee81d.jsonl)

Context: 13 percent after setup and the Read first list (`get_usage` once, decision 340), 43 percent at E17's start, 70 percent before its review, about 78 percent at the hand-off; no summary of the context. M-R4's line (decision 366): the first request and the Read first list read 13 percent of a 1M window (130,918 tokens).

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5", exit 0; `git status -sb` clean, no stash. `git worktree list` also shows another session's scratch worktree under its own scratchpad (detached at `b1910ec`), not a stream.
- HEAD `7e6bbdb` ("P2.5: session PP23 hand-off: the second closing commit ..."), level with origin, `HEAD^` = `5f93ca2` as the prompt's header; its run 994 (44812577120), attempt 1, green: 3708 passed (headless 2943 in 761.25 s, ui 765: shard 1 255 in 545.21 s, shard 2 253 in 733.16 s, shard 3 257 in 736.66 s), written into PP23's last row at step 0.
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson,mcp]"` clean (CLAUDE.md's row; the prompt's line lagged, M23); renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 11.42s; quick gate (docs only): 13 passed in 11.82 s. No full gate at setup (the hand-off's tree had its full record, 3726 passed in 1276.69 s, and its green run).

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Step 0: decision 367, row P80, run 994's counts | `46cb67d` | quick (docs): 13 passed in 11.69 s | 995 (44825691849) green, 2943 passed in 402.23 s | recorded |
| M23 (method) | `1b932c7` | quick: 106 passed in 58.57 s | 996 (44826509040) green, 2944 passed in 752.75 s | logged |
| E8 | `138b93c`, `9d49873`, `35f86cc` (and PP23's `c1d0ba7`, `912eca0`) | quick: 223 passed in 101.22 s; quick: 224 passed in 102.51 s; full: 3729 passed in 1271.45 s; full: 3729 passed in 1272.54 s; screen: 783 passed in 795.18 s | 997 (44828100413) green, 2945 passed in 712.92 s; 998 (44828957100) green, 2946 passed in 742.79 s; 999 (44839119463) green, 2946 passed in 751.2 s | **passed** (`items.py pass E8` named the five commits and the full gate of `35f86cc`'s tree) |
| E17 | `61d0efa`, `134bfd2`, `09d3f51`, `6a56d36`, `feb1bc7` | quick: 3084 passed in 1131.8 s; quick: 3093 passed in 1364.86 s; quick: 1634 passed in 1279.62 s; full: 3738 passed in 1506.17 s; quick: 1669 passed in 1268.27 s | 1000 (44844764581) green, 2948 passed in 571.87 s; 1001 (44853250194) red, 2947 passed, 1 failed; 1002 (44861546761) green, 3720 passed; 1003 (44861580481) green, 2948 passed in 731.4 s; 1004 (44865199007) green, 2948 passed in 567.39 s | in progress: round 1 FINDINGS (1 blocker, 5 majors), S150 |

- **E8.** The blocker fix's own round on `912eca0` (decision 323): PASS, no findings, 7 notes. `p25c1` step 6 written and run by real input: the server started as a client starts it (`python -m jjcad --mcp`), driven by the SDK's own `Client` in the 2026-07-28 form, fifteen tools with their hints, the design made, read, pictured and saved; the window opened the same design. Its first run failed two framing checks that expected the window to frame as the picture does; the window's Fit keeps the navigation bar's strip clear (`Scene._keep_clear`), so the checks were rewritten to that transform and the rerun passed every check ("a strip of 58.9 px (the bar's height and its margins: 59)"; the box moved exactly, the line within 2 px). Mutation on E8's two core lines: "2 mutant(s) ... 2 killed, 0 survived ... 464.4 s (7.7 min)". The full gate's pointer line ("(-1691, -207) before and (-1693, -205) after") was Dwayne's input on the second monitor 732 s before the gate ended (GetLastInputInfo), not a test.
- **E17.** 144 help records (`jjcad/plugins/*/help.py`), API 1.33's `help_table`, `Registry.help_problems()` held by `tests/unit/test_help_records.py`, the export's `help` and the generated page `docs/kb/11-command-help.md`; the card (`jjcad/ui/help_card.py`), Preferences' General section and its four preferences; seven UI tests in `tests/ui/test_help_card.py`, every pixel check seen failing on its own line under a STUB (the commit messages quote each). `p25c1` step 10 by real input PASS after two script slips (a missing argument; a check that counted the Browser's words under the card's box), four views read. The mutation step's 1200 s budget ended it with 4 survivors (three killed by new cases in `feb1bc7`, the fourth killed in fact) and about 50 mutants not run (decision 363: E17's next session). Round 1: 1 blocker and 5 majors, recorded in S150 for E17's next session, which starts with the blocker.
- **Red run 1001** (44853250194), `134bfd2`'s: "1 failed, 2947 passed": `tests/unit/test_no_real_pointer_moves.py::test_no_test_calls_qtest_mouse_move` named five `QTest.mouseMove` calls in `tests/ui/test_help_card.py` (`gh run view 44853250194 --log-failed`). Its fix `09d3f51`, its own commit naming the run, sends the moves as events; the unpushed step 10 commit was split off and pushed after it (`6a56d36`).
- **Goldens promoted** (hands-on, all NEW-VIEW, each read at full size, PASS): `p25c1.step_06_server_picture` and `p25c1.step_06_window` (E8's new step 6), `p25c1.step_10_stage_one`, `p25c1.step_10_stage_two`, `p25c1.step_10_preferences`, `p25c1.step_10_off` (E17's new step 10). The registry's golden `tests/golden/registry.json` was remade twice on purpose (every command's `help`; `app.preferences.set`'s four new values).

## Decisions recorded

- Decision 367 verbatim in `docs/status/phase-2-5-decisions.md` ("Decisions 1 to 367 stand."), with its edit, the parity backlog's row P80 (`46cb67d`).

## Session-settled entries

- S148 (E8's round 2 and step 6), S149 (E17's choices), S150 (E17's round 1 findings, left for its next session).

## Minors decided

- E8 round 2 note 1 (Save As's temporary name unchecked): answered, a planted file symlink needs administrator rights or Developer Mode and the core's Save As is shared with the window's.
- E8 round 2 note 2 (a stream on a junction): taken, a `:` past the drive is refused.
- E8 round 2 note 3 (a case-sensitive folder): answered, rare, the comparison stays Windows' default.
- E8 round 2 note 4 (the folder's refusal words): taken, "is a start folder itself: name a file inside it".
- E8 round 2 note 5 (`work.` and `work `): taken, tested.
- E8 round 2 note 6 (the docstring's always-ask mark): taken.
- E8 round 2 note 7 (a batch's second step): taken, tested; its export-first case cannot arise (Export is refused inside a transaction).
- E17 round 1's twelve notes: listed in S150 for E17's next session to decide with its findings.

## Method changes

- M23 (`1b932c7`): before, the prompt template's SETUP and `tools/stream.py` installed `.[dev,handson]` while CLAUDE.md's Install row names `.[dev,handson,mcp]`; after, both install CLAUDE.md's groups, held by `tests/unit/test_make_prompt.py`'s `test_the_prompt_template_and_a_side_streams_venv_install_the_groups_claude_md_names` (failed first: "docs/prompt-template.md installs ['dev,handson'], CLAUDE.md's Install row ['dev,handson,mcp']").

## Open points

- For E17's next session: S150's findings test first (the blocker first, its own round), the mutants not run, the screen gate, `--all` with every card view read, the pass.
- For the planner chat: E17's Learn-more page opens from the source tree; a frozen build needs its place (Phase 14).
- For Dwayne: the scheduled task jjcad-nightly is switched on though decision 333 retired it; the session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` are his.
