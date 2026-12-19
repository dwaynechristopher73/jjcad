# Build session PP76 report (Phase 2.5: E28 in progress, its second, third and fourth parts pushed; decisions 631 to 636), 2026-12-19

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the session's start, as the prompt's header names them (route B, decision 636); no change since.

Usage: session claude-opus-5-5 at xhigh: 348 requests, peak context 708921 tokens, cached re-reads 161257804 tokens, new input 1685222 tokens, output 299868 tokens; no subagent (python tools/usage_report.py --session 1784ffcc; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\1784ffcc-3e25-4281-953f-0b886836b44d.jsonl)

**E28 is in progress, not passed.** `python tools/items.py list` prints "E28  in-progress route B session PP75,PP76 -                        Insert at speed". Its worker, the window's use of it and the readers' rule are built and pushed; the large drawing's preview and display, File > Open and an insert into an open sketch on the worker, the rule switched on, the hands-on step, decision 635 (b)'s search and the item's checks are not.

## What was built

- **Setup** (`a3e9d6d`): decisions 631 to 636 recorded verbatim with their edits (E28 on route B in `docs/progress/items.json` and its SPEC heading, M-R36's Recover Documents row and test struck, queue row Q29 answered by decision 635 (a), STATUS.md's Next step) and run 1382's counts in PP75's closing row.
- **E28, its second part** (`8f83f29`, S353 (1) to (3)): the job kind `sketch.insert` reads, places, refuses a place past the reach, solves and builds each new sketch in a worker; the build is carried to the app in files and read back in parts on the job's own thread, then handed to its feature; the typed Insert commands take what a done job prepared for their very params and file; a regeneration that finds a sketch's params and plane as its last build left them keeps that build. Measured on this PC before it (`.gate/pp76-spikes/regen.py`): a 10,000-character insert 125.97 s headless and every later regeneration of that design 8.92 s and 7.50 s. A carried build equals the one made in the app at 300 and 2,000 characters (`.gate/pp76-spikes/carry_check.py`).
- **A job worker's hang, cured in the same commit** (S353 (3)): on Windows a read left pending on the worker's input pipe held the pipe, and numpy, which ezdxf loads, waited behind it for ever as it loaded; the DXF insert hung at its read, and any job that loaded a library part way could have. The worker now asks the pipe how much it holds (`PeekNamedPipe`) and leaves no read pending. Seen failing first: with the old read put back, "the worker hung" (running at 60 s).
- **E28, its third part** (`72a4042`, S353 (4) and (5)): OK on a drawing of 5,000 entities or more with a new sketch to make closes the dialog and runs the job, with the status bar's line "Inserting <file>: <stage> (<n>%)" and a Cancel button; the design takes no other edit meanwhile; Cancel leaves it as it was. Decision 615 (e)'s rule for what a file may draw again (a hundred times what it draws once, at least 20,000 pieces, never past 500,000, judged once the walk has counted all it draws once) is built and switched off until the insert's other paths run off the window's thread.
- **E28, its fourth part** (`386fd18`, its red run's fix `fde1f08`, S353 (4b)): a pickled drawing begins its `Spellings` again from its own layers (decision 629 (d)); the SPEC's MCP-path test, an AI inserting a DXF of 12,000 lines through `execute`, opening the sketch and reading every line back through `inspect_design`.

## Commits and gates

| Commit | Local gate |
|---|---|
| `a3e9d6d` setup: decisions 631 to 636 and their edits | quick (docs): 13 passed in 14.5 s |
| `8f83f29` E28: the worker, the carry, the hang cured | quick: 3702 passed in 357.5 s |
| `72a4042` E28: the window's job, the rule switched off | quick: 2950 passed in 365.46 s |
| `386fd18` E28: a pickled drawing's spellings, the MCP-path test | quick: 3824 passed in 1473.72 s |
| `fde1f08` fix run 1386: a drawing pickled by `vars(self)` | quick: 737 passed in 293.33 s |

`python tools/gate.py setup` chose the quick gate at the session's start: "quick: 13 passed in 14.85 s". No full gate was run on E28's commits: the item has not reached its end. The closing commit's tree has its own full gate, before the commit. Quick gates that failed and were mended before their commit: two on counted ratchets and the registry golden (the new job's catalogue codes), one on the timing table's row, one held by Dwayne's pause until its 40-minute limit, and one whose four UI tests found the Claude window in front ("Windows' foreground window ... Claude" in the trace), run again with one window of ours held in front.

## Actions runs

| Run | Commit | Result |
|---|---|---|
| 1383 (50280546429) | `a3e9d6d` | attempt 1, green, 4902 passed in 1891.29 s |
| 1384 (50412936040) | `8f83f29` | attempt 1, green, 4910 passed in 1457.27 s |
| 1385 (50417508657) | `72a4042` | attempt 1, green, 4915 passed in 2036.9 s |
| 1386 (50475396277) | `386fd18` | attempt 1, red: 4916 passed, 1 failed |
| 1387 (50478189772) | `fde1f08` | attempt 1, green, 5784 passed (headless 4917 in 1261.34 s, ui 867: shard 1 287 in 736.51 s, shard 2 289 in 628.09 s, shard 3 291 in 577.88 s) |

Run 1386 was red on one test, `tests/unit/test_gate_reach.py::test_jjcad_reads_a_module_s_names_by_a_computed_name_only_where_the_list_says`, read with `gh run view 50475396277 --log-failed`: it lists each place jjcad reads a module's names by a computed name and flags any `.__dict__`, and `ImportedDrawing`'s pickling (`386fd18`) read the drawing's own. `fde1f08`, the next push, reads it through `vars(self)`, which the test leaves out as an object's own. The local quick gate had passed because `tools/gate_tree_readers.txt` leaves that test file out. No cancelled or startup-failed run.

## The item's checks

- **Fail first.** Each new test was seen failing on a stub of what it holds, marked `STUB`, the file restored from a copy kept first and `git grep -n --untracked STUB -- jjcad tests tools` empty afterwards (`.gate/pp76-failfirst-1.log` to `-5.log`). Against the window tests' stub (the dialog inserting at once, as before) both failed ("FF" in pytest's line) and the process then crashed at the session's end (0xC0000005) before pytest's summary.
- **In the window** (`tests/ui/sketch/test_insert_large.py`, the event loop's longest wait per phase, printed and judged by none yet): at 600 characters (16,779 curves) the job 97 ms, the preview 808 ms, the insert taken in and shown 1,458 ms; at 2,000 (55,929 curves) the job 134 ms, the preview 2,196 ms, the insert taken in and shown 4,762 ms.
- **Not done, E28 not having reached its end:** no reviewer round, no check by Mr. Hamilton, no item-check (the Workflow tool was not used), no mutation, property or random step, no hands-on step, no full gate on the item's tree. The mutation step on E28's lines is owed at the item's end.

## Settled entries and method changes

- S353 (E28): what was measured, what was built and its figures, the worker's hang and its cure, the session's calls (the dialog closes at OK and the progress goes to the status bar, as the STEP import's does; a drawing of 5,000 entities or more goes to the worker; the collector held off while a build is read back, and what it read frozen after), the rule built and switched off and why, the crash left for the next session, what is not built, and the idle time.
- No method change.

## Minors decided

- None: E28 has had no review round.

## For the planner chat

- E28 goes on from `fde1f08` (route B, decision 636): the large drawing's preview and display off the window's thread, File > Open of an SVG or a DXF and an insert into the open sketch on the worker, then the rule switched on with the SPEC's 10,000-character window test and its frame times, the hands-on step, decision 635 (b)'s search, the spikes of PP75 and PP76 under `tools/spikes/e28/` or their figures struck, and the item routine's checks on the whole of it, the mutation step included.
- The quick gate's list of tree-reading tests leaves `tests/unit/test_gate_reach.py` out on purpose, so a new read of a module's names in `jjcad` shows only at a full gate or on the hosted run (run 1386); whether that stays so is the planner chat's.
- A crash to find before the rule is switched on (S353 (6)): with the dialogs' hand-over to the worker stubbed off, the window test process died with an access violation at the test session's end, after both window tests had failed, at 600 and at 2,000 characters.
- The session stood idle about 11.5 hours on 2026-12-18 (06:25 to about 18:00): a probe of the hung worker read its error output to its end, which never came; the app had moved it to the background, and the session waited for its notice (S353 (8)). Every probe now runs under `tools/time_limit.py` and reads a child's output to a file (a note in the session memory).
- Outside E28's line, as before (S352 (9), (4)): editing inside a sketch that holds a large insert, and opening a saved design that holds one, stay slow; a face of thousands of holes costs their square in rule 5's check.
- For Dwayne, as before: mutmut 3.x's leftovers in the venv; PyMsgBox's, PyScreeze's and pytweening's licence files; the worktree record at `b1910ec` (S204); the candidates pending (decision 536 (b)).

## Usage by stage

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 40 (40, 0) | 5939018 | 137649 | 14298 | 18 % |
| E28: build | 302 (302, 0) | 151088479 | 1540992 | 281540 | 70 % |
| the hand-off | 6 (6, 0) | 4230307 | 6581 | 4030 | 71 % |
| all stages | 348 (348, 0) | 161257804 | 1685222 | 299868 | |
Read up to the request of 2026-12-19 11:12Z; the stages add up to the session's usage line (python tools/usage_report.py --session 1784ffcc --stages --name PP76).

## Hand-off

The closing commit carries STATUS.md's hand-off section and Next step, `docs/progress/handoff.md`, S353, the next prompt (`python tools/make_prompt.py --session PP77 --max-items 1` on the pushed, green HEAD `fde1f08`: E28 alone, decision 629 (g)) and this report as `docs/progress/reports/session-pp76-report.md`; `python tools/gate.py full` is run on its tree before the commit, its figures and the commit's run read at the next session's setup.
