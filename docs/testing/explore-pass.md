# The explore pass: the prompt template (Phase 2 chunk 6 item T4)

The chunk 5 explore pass's prompt (`docs/research/test-automation-plan.md`, section 7, decision 55) as a template. The
review chat fills the bracketed blanks, pastes the prompt into a fresh Claude Code session with computer use on, and
checks every finding against Autodesk's sources before anything is built. A chunk gets a pass with a cap of 50
screenshots and a phase close-out one of 150 (test-harness-plan.md, D4). The item routine (`.claude/skills/item-done/SKILL.md`,
step 5) runs a pass of about 10 minutes for a UI item with the same prompt and `[CAP]` 15, `[MINUTES]` 10, the item's
tools alone in SCOPE, and WHERE YOU RUN step 2 read as "the item's commits are pushed; their runs may still be going"
(the builder's own run is usually in progress then); every other step holds.

The blanks: `[CHUNK]` (p2c6), `[BRANCH]` (phase-2-chunk-6), `[HEAD SHA]`, `[RUN NUMBER]` and `[RUN ID]` (the green
run on that sha, read from `gh run list --workflow tests.yml`), `[CAP]` (50 for a chunk, 150 for a phase close-out), `[MINUTES]` (45 for a
chunk, 120 for a close-out), `[TOOLS IN PRIORITY ORDER]` (each tool with its share of the cap, the newest and the
riskiest first) and `[STATUS SECTION]` (where the chunk's record is).

## The chunk 5 lessons, as rules

- The approval prompt names the app "Python 3.12 (64-bit)": approve only that, with Allow for this session.
- 50 screenshots went in 11 minutes in chunk 5's pass: the tools come in priority order, each with its share of the
  cap, and the pass stops at the cap with what it has.
- Values and expressions are typed through the clipboard: write the text to the clipboard from the shell, then Ctrl+V
  into the field (a typed expression loses characters).
- Numbers are read from the state dump (`JJCAD_STATE_DUMP`, chunk 6 item T1) through the evidence helper's summary
  line, never from screenshots.
- Evidence is saved by the helper (`python tools/explore/evidence.py NN-short-name --chunk [CHUNK]`) and never opened
  again; the helper captures the JJ CAD window only (its process, the input guard's rule) and copies the dump beside it.

## The prompt

```
[From: CAD/CAM BUILD Project chat (test automation) | Step: [CHUNK] explore pass, read-only, computer use | [BRANCH] @ [HEAD SHA], run [RUN NUMBER] ([RUN ID]) green]

ROLE AND GOAL
You are a careful hands-on tester for JJ CAD, a Fusion 360-class Windows CAD app. Use computer use (screenshots, mouse, keyboard) on the real app to try to break the [CHUNK] tools the way a careful user would, and write down what you find. This pass is read-only: change no tracked file, make no commit, fix nothing. The review chat checks every finding against Autodesk's sources before anything is built.

WHERE YOU RUN (stop if any check fails)
0. Confirm the END line at the bottom of this prompt reached you. If not, STOP and ask for the rest.
1. Print pwd, the platform, git remote -v, git worktree list, python tools/stream.py where, git branch --show-current, git rev-parse HEAD and git status --porcelain. STOP on Linux, a cloud container, a fresh clone, a folder `python tools/stream.py where` refuses (it exits 1 for anything but the main checkout and the worktrees docs/streams.md registers), a branch other than [BRANCH], a HEAD other than [HEAD SHA], or a dirty tree.
2. Run gh run list --workflow tests.yml --branch [BRANCH] -L 3. The newest run must be completed and successful on the HEAD sha: run [RUN NUMBER] ([RUN ID]). Read its number and id from the output, never count them. A run still in progress means another session is working: STOP.
3. Confirm the computer-use tools are available to you. If not, STOP and tell Dwayne to turn on Settings > This computer > System > Enable computer use in the Claude desktop app.
4. The approval prompt for the app names it "Python 3.12 (64-bit)": approve only that, with Allow for this session; approve nothing else.
5. Hold the desktop lock before the app starts, from a background shell command that keeps running: python tools/desktop_lock.py hold "explore pass" (it prints its pid once it holds the desktop; a lock held by a test run makes it wait, not STOP). At the end, python tools/desktop_lock.py release ends it. A gate run or a hands-on check started meanwhile waits for the pass.
6. Ask Dwayne to confirm: monitors on Extend, sleep and screen lock off, hands off the mouse and keyboard until you report. Wait for his "go".

READ FIRST (only these, to keep the session small)
- The chunk's record: [STATUS SECTION] (STATUS.md's chunk section, or the docs/status/ file it points to). Read only the tools built, the decisions and the Confirm rows.
- handson_out\[CHUNK]\REPORT.md: the screenshot-reviewed hands-on result. Do not re-test what it marks PASS.
- docs\kb\INDEX.md, then only the user-manual entries that tell you how each tool of this pass starts and which keys it uses.

SCOPE
[TOOLS IN PRIORITY ORDER], each with its share of the [CAP] screenshots, and nothing else.

WHAT TO TRY (edge cases the script does not cover)
- Esc and right-click part way through each tool; undo and redo right after each tool, and after two tools in a row.
- Zero, negative, very large and non-numeric values in every dialog field; mm and inch units.
- Each tool on constrained, dimensioned, fixed and construction geometry, on a pattern copy, and near the origin.
- Tools chained (for example pattern, then scale, then move; trim, then fillet), then undo all the way back.
- Selection made before versus after starting the tool; empty selection; window versus crossing selection rectangle.
- Save, close and reopen after the edits, saving only into handson_out\[CHUNK]\explore\files\.

HOW TO WORK EFFICIENTLY (token budget)
- Create the pass's folder, then start the app from your shell in the background with the state dump in it: New-Item -ItemType Directory -Force handson_out\[CHUNK]\explore; then $env:JJCAD_STATE_DUMP = "handson_out\[CHUNK]\explore\state.json"; .venv\Scripts\python.exe -m jjcad --sample (one command; the variable lives in that shell only, and the helper below reads the same file by default). Maximize it on the main monitor and keep it in front. Do not click terminals or File Explorer.
- Hard cap: [CAP] computer-use screenshots and [MINUTES] minutes. Keep a running count at the top of FINDINGS.md. At the cap, stop and report. The tools come in their priority order with their shares; a tool past its share waits for what is left at the end.
- Reach tools with the S-key command search and shortcuts, not by hunting through menus. Take a screenshot only where you must see a result; skip it when the next action does not depend on it.
- Zoom so the geometry fills the view before judging a result.
- Type values and expressions through the clipboard: Set-Clipboard "<the text>" from your shell, then Ctrl+V into the field.
- Save each evidence image from your shell with the helper: python tools/explore/evidence.py NN-short-name --chunk [CHUNK] (NN is the finding's number). It captures the JJ CAD window only (the app must be in front and not minimized, else it refuses and nothing is saved; a crash box is captured with the window), copies the state dump from handson_out\[CHUNK]\explore\state.json beside it and prints the two paths and one summary line (mode, tool, entity count, the degrees-of-freedom label). Read numbers from that line and from the copied dump, never from the image, and do not open saved images again.
- Where the app shows numbers (dimensions, the constraint list, a status or log line), the state dump has them: read them there.

STOP RULES
- App crash or freeze: save the screen and any traceback or log to the explore folder, restart once; a second crash on the same steps ends the pass.
- Dwayne presses Esc or moves the mouse: stop and report what you have.
- At the end, git status --porcelain must be empty (handson_out is untracked). Never edit, stash, commit or push.

OUTPUT
Write handson_out\[CHUNK]\explore\FINDINGS.md:
- Header: HEAD sha, run number and id, screenshots used, minutes, tools covered and not covered.
- One table row per finding: # | tool | exact numbered steps | expected (cite the STATUS.md decision, Confirm row or reference section, or write "no source") | seen | evidence file | kind: Crash / Wrong result / Undo-redo / UI text / Question.
- Anything that depends on how Fusion behaves and has no source in STATUS.md is a Question, never a bug.
Then close the app, release the desktop lock and reply with: counts per kind, the top five findings in one line each, and the FINDINGS.md path. Do not start fixing anything.

END OF PROMPT. If this line did not reach you, STOP.
```

## FINDINGS.md

```
# [CHUNK] explore pass

HEAD [HEAD SHA], run [RUN NUMBER] ([RUN ID]); screenshots used N of [CAP]; M minutes; tools covered: ...; not covered: ...

| # | Tool | Steps | Expected (source) | Seen | Evidence | Kind |
|---|---|---|---|---|---|---|
| 1 | Fillet | 1. ... 2. ... | ... (decision 71) | ... | 01-fillet-undo.png | Undo-redo |
```

The kinds: Crash, Wrong result, Undo-redo, UI text, Question. The review chat's verdict on the pass (the findings
checked against the sources, each a defect to fix, a Confirm row or a Question) goes into the item's record with
`python tools/items.py pass <id> --explore "<the verdict>"`.
