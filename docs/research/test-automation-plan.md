# JJ CAD test automation plan (decided 2026-10-26)

Read this in full before advising on JJ CAD testing. It carries the decisions, the order of work, Dwayne's setup steps and the two Claude Code prompts. Claude Code cannot read Project docs: prompts must carry what they need (they do), and this file goes into the repo at `docs/research/` with the next docs-only commit.

## 1. Decisions (Dwayne, 2026-10-26 and 2026-10-27)

| # | Decision |
|---|---|
| TA1 | No capture card now. Claude Code's built-in **computer use** (Claude Desktop, Windows) drives the real app instead. A capture card is only for testing a second PC (parked, section 10). |
| TA2 | Tests run on the **main RTX 3060 Ti PC**. Golden images are approved for that PC only; the laptop and the GitHub runner skip golden tests. |
| TA3 | All six layers are added (section 2). |
| TA4 | Golden changes: **the review chat checks each before/after/diff, Dwayne OKs them in a batch**. A test run never overwrites an approved golden. |
| TA5 | Timing (changed 2026-10-26 by decision 55): the **computer-use explore pass on chunk 5** runs after session 8's report is verified and before the merge. The harness (layers 3, 4, 5 upgrade, 6 kit) is built as **chunk 6's first session (items T1 to T5)**, before the DXF/SVG items. |
| TA6 | Token use must stay efficient: computer-use passes are **capped and targeted** (section 3). |
| TA7 | **Test cadence (2026-10-27, through the Project review chat).** No full hands-on check after each session: the full automated suite (layers 1 and 2, the random-order crash test among them) runs on every commit on GitHub and at every session start on the RTX PC, which also covers the end of the session before. **Every chunk close:** the scripted hands-on (layer 5), the capped explore pass (layer 6, 50 screenshots), the review chat, Dwayne's optional short look, then the merge. **Every phase close:** every chunk's hands-on script re-run (p2c1 onward), the 150-screenshot explore pass, Dwayne's eyeball pass and the Fusion parity audit. **Once T2's golden images exist,** the earlier chunks' scripts are re-run at every chunk close too, the session opening only FAIL and NEW-VIEW images. Reason: Dwayne's keyboard finding (F2, chunk 5) crossed chunks, and each chunk's script checks only its own tools. |

## 2. The six layers (cheapest first; push as much as possible into 1 to 4)

| # | Layer | What it checks | Tokens while running | When |
|---|---|---|---|---|
| 1 | pytest | Logic, geometry, solver numbers | None | Every push and local run |
| 2 | pytest-qt | Buttons, keys, dialogs driven by code (no real mouse) | None | Every push and local run |
| 3 | Golden images (T2) | Viewport picture compared pixel by pixel with an approved picture | None | Every local full run on the RTX PC |
| 4 | State dump (T1) | The model's numbers (entities, constraints, dimensions, degrees of freedom, selection, undo depth) checked exactly | None | Inside layers 1 to 3, 5 and 6 |
| 5 | Hands-on script (T3) | Real mouse and keyboard; pywinauto finds buttons by name, pyautogui clicks in the canvas; each screenshot goes through the golden compare | Claude opens **only FAIL and NEW-VIEW screenshots** | Each chunk close-out (this chunk's script; every earlier chunk's too once goldens exist, TA7); all chunks' scripts at each phase close-out |
| 6 | Computer-use explore pass (T4 kit) | Claude tries to break the new tools like a careful user | Capped (section 3) | Each chunk, new tools only; bigger pass at phase close-out |

## 3. Token-efficient cadence (TA6)

A computer-use screenshot is downscaled before Claude sees it (to roughly 1,400 px wide) and costs about 1,500 to 1,600 image tokens (Anthropic's formula: one token per 28 x 28 px patch). Free-running exploration for an hour can take hundreds of screenshots, so the passes are capped:

| Pass | Cap | Image tokens (approx.) | When |
|---|---|---|---|
| Targeted chunk pass | 50 screenshots, 45 min, new tools only, skips what the script already PASSed | ~80k | Every chunk, after the scripted report, before Dwayne's check |
| Phase close-out pass | 150 screenshots, 2 h, whole phase | ~240k | Once per phase |
| Scripted hands-on (layer 5) | Claude opens only FAIL / NEW-VIEW images | Small after the first approval | Every chunk; all chunks' scripts at each phase close (TA7) |

Other savings built into the prompts: tools reached by the S-key search and shortcuts (not menu hunting); a screenshot only where a result must be seen; evidence saved to disk by the shell and never re-opened; numbers read from the app (later from the T1 state dump) instead of guessed from pixels.

## 4. Order of work

Changed 2026-10-26 08:30 ET by decision 55: chunk 5 went through Dwayne's hands-on check (F1 to F5) and sessions 7, 7b, 7c and 8 fix and re-check it first, so the explore pass moves after session 8.

1. **Now:** sessions 7b, 7c, then 8 (p2c5 rebuilt to decision 47, STATUS.md archived). Dwayne does the one-time setup (section 5) at any time.
2. **Session 8 reports:** the review chat verifies it (job 6) and reviews `handson_out\p2c5\REPORT.md` and its screenshots (job 3).
3. **Prompt A** (section 7) in a fresh Local session: chunk 5 explore pass. Read-only. Output `handson_out\p2c5\explore\FINDINGS.md`.
4. **Review chat:** checks each finding (Autodesk sources for anything about Fusion behaviour); confirmed defects go to one fix prompt, root cause first.
5. Dwayne's look, then the merge prompt (decision 49).
6. **Prompt B** (section 8): the review chat fills its blanks from the merged `main`, then Dwayne runs it in a fresh Local session. Plan only, T1 to T5.
7. Review chat checks the plan (job 7), Dwayne approves, the build session runs T1 to T5, then chunk 6's DXF/SVG items follow on the same branch. PHASE2-PLAN.md gets the new session row.
8. From chunk 6 on, every chunk closes with: layers 1 to 4 green, layer 5 scripted report (this chunk's script, and every earlier chunk's once goldens exist, TA7), layer 6 targeted pass, review chat, Dwayne's short check.
9. Every phase closes with (TA7): every chunk's hands-on script re-run, the 150-screenshot explore pass, Dwayne's eyeball pass and the Fusion parity audit, before the phase's merge and the next phase's planning.

## 5. One-time setup on the RTX PC (Dwayne)

| Step | Do | Expect |
|---|---|---|
| 1 | Claude desktop app: Help > Check for Updates, restart the app | Latest version |
| 2 | Settings > This computer > System > Computer use > turn on **Enable computer use** | Toggle on. On Windows it works at once, no other permissions |
| 3 | Same page, **Denied apps**: add your web browser, File Explorer and trading apps | Claude can never touch them |
| 4 | Windows Settings > System > Power: screen and sleep to **Never** while plugged in | The PC stays awake during runs |
| 5 | Turn off any screen-saver lock | A locked screen gives black screenshots |
| 6 | Leave display scaling and resolution as they are | Goldens record them; a change makes the golden tests skip, not fail |

## 6. Before each computer-use pass (about 2 minutes at the PC)

1. Monitors on **Extend** (Win+P), JJ CAD will open on the main monitor.
2. Paste the prompt from the **desktop app** (long phone pastes get cut) into a **fresh Local session** started on `C:\Users\dwayn\Documents\jjcad`, **Worktree switch off**.
3. Stay for the app prompt: approve **only** the JJ CAD window (Python) with **Allow for this session**; Deny anything else.
4. Say "go", then hands off the mouse and keyboard. **Esc** stops Claude at any time. Only one session can use the computer at a time, so no other Claude Code session runs during the pass.

## 7. Prompt A: chunk 5 explore pass (ready to paste after session 8's report is verified, decision 55; check `main` is still `8dbc62a` before handing it over)

Note for chunk 6 planning: decision 47 (the session opens every screenshot) holds for chunk 5. Once T2's golden images exist, ask Dwayne whether the session opens only FAIL and NEW-VIEW images (TA6) from chunk 6 on.

```
[From: CAD/CAM BUILD Project chat (test automation) | Step: chunk 5 explore pass, read-only, computer use | main @ 8dbc62a | phase-2-chunk-5 @ HEAD read in step 0]

ROLE AND GOAL
You are a careful hands-on tester for JJ CAD, a Fusion 360-class Windows CAD app. Use computer use (screenshots, mouse, keyboard) on the real app to try to break the chunk 5 modify tools the way a careful user would, and write down what you find. This pass is read-only: change no tracked file, make no commit, fix nothing. The review chat checks every finding against Autodesk's sources before anything is built.

WHERE YOU RUN (stop if any check fails)
0. Confirm the END line at the bottom of this prompt reached you. If not, STOP and ask for the rest.
1. Print pwd, the platform, git remote -v, git worktree list, git branch --show-current, git rev-parse HEAD and git status --porcelain. STOP on Linux, a cloud container, a fresh clone, a git worktree (git worktree list must show one entry), a branch other than phase-2-chunk-5, or a dirty tree.
2. Run gh run list --branch phase-2-chunk-5 -L 3. The newest run must be completed and successful on the HEAD sha. Read its number and id from the output, never count them. A run still in progress means another session is working: STOP.
3. Confirm the computer-use tools are available to you. If not, STOP and tell Dwayne to turn on Settings > This computer > System > Enable computer use in the Claude desktop app.
4. Ask Dwayne to confirm: monitors on Extend, sleep and screen lock off, hands off the mouse and keyboard until you report. Wait for his "go".

READ FIRST (only these, to keep the session small)
- Chunk 5's record: STATUS.md's chunk 5 section, or the docs/status/ file it points to after session 8's archive. Read only the tools built, the decisions and the Confirm rows.
- handson_out\p2c5\REPORT.md: session 8's screenshot-reviewed hands-on result. Do not re-test what it marks PASS.
- docs\kb\INDEX.md, then only the user-manual entries that tell you how each chunk 5 tool starts and which keys it uses.

SCOPE
Every tool STATUS.md lists as built in chunk 5, and nothing else.

WHAT TO TRY (edge cases the script does not cover)
- Esc and right-click part way through each tool; undo and redo right after each tool, and after two tools in a row.
- Zero, negative, very large and non-numeric values in every dialog field; mm and inch units.
- Each tool on constrained, dimensioned, fixed and construction geometry, on a pattern copy, and near the origin.
- Tools chained (for example pattern, then scale, then move; trim, then fillet), then undo all the way back.
- Selection made before versus after starting the tool; empty selection; window versus crossing selection rectangle.
- Save, close and reopen after the edits, saving only into handson_out\p2c5\explore\files\.

HOW TO WORK EFFICIENTLY (token budget)
- Start the app from your shell in the background: .venv\Scripts\python.exe -m jjcad --sample. Maximize it on the main monitor. Do not click terminals or File Explorer.
- Hard cap: 50 computer-use screenshots and 45 minutes. Keep a running count at the top of FINDINGS.md. At the cap, stop and report.
- Reach tools with the S-key command search and shortcuts, not by hunting through menus. Take a screenshot only where you must see a result; skip it when the next action does not depend on it.
- Zoom so the geometry fills the view before judging a result.
- Save each evidence image from your shell with the same screenshot helper the p2c5 script uses, to handson_out\p2c5\explore\NN-short-name.png. Do not open saved images again.
- Where the app shows numbers (dimensions, the constraint list, a status or log line), read them there instead of judging from pixels.

STOP RULES
- App crash or freeze: save the screen and any traceback or log to the explore folder, restart once; a second crash on the same steps ends the pass.
- Dwayne presses Esc or moves the mouse: stop and report what you have.
- At the end, git status --porcelain must be empty (handson_out is untracked). Never edit, stash, commit or push.

OUTPUT
Write handson_out\p2c5\explore\FINDINGS.md:
- Header: HEAD sha, run number and id, screenshots used, minutes, tools covered and not covered.
- One table row per finding: # | tool | exact numbered steps | expected (cite the STATUS.md decision, Confirm row or reference section, or write "no source") | seen | evidence file | kind: Crash / Wrong result / Undo-redo / UI text / Question.
- Anything that depends on how Fusion behaves and has no source in STATUS.md is a Question, never a bug.
Then close the app and reply with: counts per kind, the top five findings in one line each, and the FINDINGS.md path. Do not start fixing anything.

END OF PROMPT. If this line did not reach you, STOP.
```

## 8. Prompt B: chunk 6 session 0, test harness, PLAN ONLY (the review chat fills the five blanks after chunk 5 merges)

Blanks: `[MAIN_SHA]`, `[RUN_N]`, `[RUN_ID]`, `[COUNT]`, `[SECONDS]`, all read from GitHub after the chunk 5 merge.

```
[From: CAD/CAM BUILD Project chat (test automation) | Step: chunk 6 session 0, test harness T1 to T5, PLAN ONLY | main @ [MAIN_SHA], run [RUN_N] ([RUN_ID]) green, [COUNT] passed]

ROLE AND GOAL
Plan, do not build, five test-harness items (T1 to T5) that make most of Dwayne's hands-on checking automatic and keep Claude's token use low. They become the first build session of chunk 6, before the DXF/SVG items. Output: one plan file, committed docs-only, then stop for Dwayne's approval.

WHERE YOU RUN (stop if any check fails)
0. Confirm the END line at the bottom of this prompt reached you. If not, STOP and ask for the rest.
1. Print pwd, the platform, git remote -v and git worktree list. STOP on Linux, a cloud container, a fresh clone or a git worktree (one entry only).

SETUP
- Clean tree, no stash, on main, HEAD = [MAIN_SHA]. gh run list -L 3: run [RUN_N] ([RUN_ID]) green on that sha; read "[COUNT] passed" and the seconds ([SECONDS]) from its log with gh run view --log and grep -a "passed". Numbers and ids come from gh run list, never counted.
- Create branch phase-2-chunk-6 from [MAIN_SHA]. If it already exists, STOP and report its sha.
- Plan only: no pip install, no baseline pytest run, no code or test edits.
- CLAUDE.md's Knowledge base rule: read docs/kb/INDEX.md, the KB testing pages and the 07 tricky-code index, plus STATUS.md's notes on the canvas-grab fault and the Redraw fault, before planning.

DECISIONS ALREADY MADE (do not reopen; report any conflict as an open point)
D1 Tests run on Dwayne's main RTX 3060 Ti PC. Golden images are approved for that machine only; the GitHub runner and the laptop (Intel UHD 630) skip golden tests.
D2 Layers, cheapest first: (1) pytest logic, (2) pytest-qt UI driven by code, (3) golden images, (4) state dump checked as numbers, (5) real-mouse hands-on script, (6) computer-use explore pass. Push as much checking as possible into 1 to 4.
D3 A test run never overwrites an approved golden. Candidates and before/after/diff images go to a pending folder; the review chat checks them; Dwayne approves in a batch; one command promotes the approved ones.
D4 Token budget: the hands-on script compares its screenshots with goldens and lists only FAIL and NEW-VIEW images for Claude to open. Computer-use passes are capped at 50 screenshots per chunk (new tools only) and 150 at a phase close-out.
D5 No capture card.
D6 Cadence (TA7): the full automated suite on every commit and at every session start; every chunk close runs its own hands-on script, and every earlier chunk's once goldens exist; every phase close re-runs every chunk's hands-on script (p2c1 onward).

ITEMS TO PLAN
T1 State dump: one call that writes the live model state as JSON (sketch entities with ids and coordinates, constraints, dimensions and expressions, degrees-of-freedom status, selection, undo depth, units). First check what the API (1.10) already exposes and reuse it; add only what is missing. Tests, the hands-on script and the explore pass use it to check numbers instead of pixels.
T2 Golden-image harness: a pytest marker and fixture that captures the viewport at a fixed size and view, compares with a stated tolerance (per-pixel threshold and percent of pixels), writes before/after/diff on failure, and skips unless the machine profile matches (GPU name, display scaling and resolution stored with each golden). Choose the capture method after reading the canvas-grab fault notes; if it touches that fault, plan a spike with a stop rule. State a repo size budget for golden PNGs. Name the first 10 to 20 goldens worth having (Phase 1 and 2 views and the chunk 5 tools).
T3 Hands-on script upgrade: pywinauto (UI Automation) finds menus, buttons and dialog fields by name; pyautogui stays for clicks inside the 3D canvas. List the accessibleName/objectName additions this needs. Each step's screenshot goes through T2's compare; REPORT.md marks PASS / FAIL / NEW-VIEW and lists only FAIL and NEW-VIEW images. Add a way to run every chunk's script in one go (p2c1 onward) with one combined report, for D6's re-runs. Fix `tools/handson/p2c4.py` (line 1926 at `271b77b`), which OCRs the Command panel's top for a dialog's name: since decision 62 the name is in the dock's title bar, so it finds it by name (decision 69).
T4 Explore-pass kit: docs/testing/explore-pass.md (the prompt template with scope, budget, efficiency rules and the FINDINGS.md table used in the chunk 5 pass) and a small evidence-screenshot helper. No product code.
T5 Close-out: KB pages (testing section, 07 tricky-code entries), CLAUDE.md testing rule, STATUS.md, a PHASE2-PLAN.md row for this session.

THE PLAN STATES, FOR EACH ITEM
Files touched; the fail-first evidence for each new test (stub method from the standing rules); how it behaves at JJCAD_TEST_SCREEN=1024x728; runner behaviour (golden tests skipped there; no new test moves the real pointer); time added to the local full run; risks and stop rules; Fusion departures (expected none, this is test tooling). Also the PowerShell commands Dwayne runs by hand, in plain words, to (a) run the golden tests, (b) review and approve pending goldens, (c) run the hands-on script, one chunk or all of them.

STANDING RULES (unchanged)
Fusion-first; five build items or fewer per session with a planned hand-off; commits pushed alone by sha (git push origin <sha>:refs/heads/<branch>), green before the next push; run numbers and ids from gh run list; no tracked-file edits while a local full run goes; kb_gen before any commit touching code, tests or the workflow; commit messages written through a file and checked for placeholders; edits with the Edit tool or Python (CRLF kept), never PowerShell Get-Content/Set-Content; both stop rules (canvas-grab fault, Redraw fault); a question the plan cannot answer is an open point, never decided by you.

OUTPUT
Write docs/research/test-harness-plan.md (T1 to T5 as above, open points, Confirm rows if any). Commit it alone, push by sha, wait for its run, then report: branch sha, run number and id, result and the "N passed" line from the log, and the plan's open points. Then STOP for Dwayne's approval. Build nothing.

END OF PROMPT. If this line did not reach you, STOP.
```

Prompt-optimizer pass on A and B (2026-10-26): fixes applied: #2 specificity (caps, scope, file paths), #4 role, #8 literal scope (chunk 5 tools only; T1 to T5 only), #13 action intent (read-only; plan only), #14 verification (evidence files, run number and log line), #15 one emphasis style only. Checks #9 to #12 not applicable or already met. 2026-10-27: TA7 added to Prompt B (D6, T3's run-all, the run-all command), by the Project review chat. Later on 2026-10-27: T3 gains the `p2c4` dialog-name fix (decision 69).

## 9. Review chat duties added

- Before Prompt A: verify session 8 as usual and that no session is live; Prompt A needs no blanks.
- After Prompt A: read FINDINGS.md and stage the evidence images (device tools); confirm or refute each finding; anything about Fusion behaviour checked against Autodesk's own words with the source shown; merge confirmed findings into Dwayne's chunk 5 do/expect table; fixes go out as one prompt, root cause first, failing test first.
- Before Prompt B: fill the five blanks from GitHub after the chunk 5 merge; add this doc to the repo's `docs/research/` with the next docs-only commit; place T1 to T5 as chunk 6's first session in PHASE2-PLAN.md.
- After T2 lands: review every pending golden (before/after/diff), then ask Dwayne for one batch OK.
- At every phase close-out (TA7): put the re-run of every chunk's hands-on script and the 150-screenshot pass into the close-out prompt, and review their reports before the phase merges.

## 10. Parked: capture-card rig (layer 7)

Only for testing a **second** machine (for example the PC that will drive the CNC plotter or laser). Parts: an HDMI capture card for the eyes, plus a USB device that acts as mouse and keyboard (PiKVM, or a Raspberry Pi Pico as a USB HID) for the hands. Revisit when a second machine exists.

## 11. Opener for a new session

"You are my JJ CAD test-automation and review assistant in the CAD/CAM BUILD Project. Before you answer anything: 1. read the Project docs jjcad/docs/research/test-automation-plan.md and jjcad/REVIEW-HANDOFF.md in full and follow them; 2. read your memory for this Project and my account preferences; 3. verify the state yourself (GitHub repo dwaynechristopher73/jjcad read-only: main and phase-2-chunk-5 shas, the latest Actions runs with their 'N passed', whether session 8 has reported and whether a session is live). Then reply with only: (a) where the project stands in 5 short lines; (b) which step of the test-automation order of work is next; (c) anything in the docs that doesn't match what you found."

## Sources

- Computer use in Claude Code Desktop (Windows toggle, app tiers, denied apps): https://code.claude.com/docs/en/desktop#let-claude-use-your-computer
- Computer use (one session at a time, screenshots downscaled, most-precise-tool-first order): https://code.claude.com/docs/en/computer-use
- Image token cost (28 x 28 px patches): https://platform.claude.com/docs/en/build-with-claude/vision
