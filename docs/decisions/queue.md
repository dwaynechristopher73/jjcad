# Decision queue

Open questions for Dwayne (build-method.md, section 5, item B8): one row per question, added by
`tools/items.py block`, the first option the recommendation. The builder moves on to the next unblocked item, with at
most three items blocked at once; the planner chat clears the queue with Dwayne in his three daily windows, each
answer becomes a numbered decision, and the session that records it runs `tools/items.py answer`. Decision 101's stop
list still stops a session.

| ID | Asked | Item | Question | Options (recommended first) | Answered | Decision |
|---|---|---|---|---|---|---|
| Q1 | 2026-10-29 15:00 | T1 | T1's third review (decision 117's last round, VERDICT PASS) left four minors, answered not fixed: (1) tests/ui/sketch/test_state_writer.py's same-label test ends on W = 20.0, the sample document's own starting value, so a writer that writes only once would pass it (it does fail with the event count left out: 10.0 == 20.0); (2) no test fails without the 'document' half of the writer's event count (a file reopened at the same path after it changed on disk); (3) jjcad/core/state.py's revision docstring names one exception, but a full 200-command undo stack and a same-path reopen are two more, both caught by the writer's count; (4) test_state_writer.py's module docstring no longer describes its three tests. Fix them? | (1) Fix all four in one test-and-docstring commit at the next session's step 0 (30.0 in place of 20.0 with a writes count check; a reopen test seen failing without 'document'; both docstrings), reviewed once (recommended); (2) Accept them as answered; no change |  |  |
