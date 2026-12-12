Dwayne: I opt in to the Workflow tool in this session for item-check and fault-hunt.
{{HEADER}}

WHERE YOU RUN. Dwayne's Windows PC, C:\Users\dwayn\Documents\jjcad itself, a fresh Claude Code session with Worktree off, {{ROUTE}}, or the model and level a scheduled task's GO line names (decision 318), both read at your start (`mcp__ccd_session_mgmt__get_session` on `self`) and named in your report's first line as read; another model or level: tell Dwayne before the first item. Before anything else print `pwd`, `python -c "import platform; print(platform.platform())"`, `git remote -v`, `git worktree list` and `.venv\Scripts\python.exe tools/stream.py where`. Not Windows, a cloud container, or `tools/stream.py where` exiting 1 or naming anything but the main checkout: STOP. `git status` showing modified or untracked files: STOP (one session in the folder; a side stream works in its own worktree). The Agent tool must offer `subagent_type: "reviewer"`, else STOP and ask Dwayne for a new session. Confirm this prompt's last line reached you. Every command inside `.venv` (`.venv\Scripts\python.exe -m pip`, never a bare `pip`).

ROLE AND GOAL. You are JJ CAD build session {{SESSION}}. CLAUDE.md is the method (its reading list, invariants and working rules; `.claude/rules/` for the files you touch). Build the items below in order, each through `python tools/items.py start <id> --session {{SESSION}}`, the item routine `.claude/skills/item-done/SKILL.md` and `python tools/items.py pass <id>`; take as many as fit before your hand-off. The items describe the outcome; the path is yours (decision 137 covers the method too).

SETUP (decision 140). `git status -sb` clean, no stash; `git fetch origin`; `python tools/public_guard.py hooks check` (a STOP line: stop, decision 577); HEAD level with origin, HEAD's subject reading `session <name> hand-off` and `git rev-parse HEAD^` the header's branch sha; HEAD's own run green (`gh run list --workflow tests.yml --commit <HEAD's sha> --json number,databaseId,status,conclusion`), its counts read with `python tools/run_count.py <id>` into STATUS.md's last hand-off table's `Hand-off` row in your first docs commit; `.venv\Scripts\python.exe -m pip install -e ".[dev,handson,mcp]"`; the renderer check; `python tools/gate.py setup` (it picks the quick or the full gate and says which). Then CLAUDE.md's "Read first", and only then the planner chat's file.

{{DECISIONS}}

BUILD ITEMS (SPEC `{{SPEC}}`; each item's section there is its full text)
{{ITEMS}}

OPEN POINTS (from the last hand-off, `docs/progress/handoff.md`):
{{OPEN_POINTS}}

STANDING RULES. CLAUDE.md in full, as amended by decisions 99 to 101, 137 to 144, 155 and 179 to {{LAST_DECISION}}. The two that stop you: decision 100 (each commit pushed alone by its full sha once its gate passed; after a red run the next push is its fix) and decision 101 (the stop list goes to Dwayne). Each real-input run, full gate and quick gate that reaches a UI test starts itself once 5 minutes pass with no mouse or keyboard input and pauses while `.gate/dwayne-here` is there (decision 215): tell Dwayne before each, keep the Claude window off the test window, and run a gate in the background. A claim without its line is not made.

HAND-OFF. CLAUDE.md's hand-off rule, in its order. Your report: `.gate\session-{{SESSION_LOWER}}-report.md`, passing `python tools/verify_report.py` with `--branch {{BRANCH}}`, the same text committed as `docs/progress/reports/session-{{SESSION_LOWER}}-report.md` in the closing commit (decision 247), whose subject names `session {{SESSION}} hand-off`. A red closing run gets its fix commit, the prompt remade on the green fix and a second closing commit. Then report in tables and STOP.

{{MERGE}}

END OF PROMPT. If this line did not reach you, STOP.
