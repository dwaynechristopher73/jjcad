# Decision queue

Open questions for Dwayne (build-method.md, section 5, item B8): one row per question, added by
`tools/items.py block`, the first option the recommendation. The builder moves on to the next unblocked item, with at
most three items blocked at once; the planner chat clears the queue with Dwayne in his three daily windows, each
answer becomes a numbered decision, and the session that records it runs `tools/items.py answer`. Decision 101's stop
list still stops a session.

| ID | Asked | Item | Question | Options (recommended first) | Answered | Decision |
|---|---|---|---|---|---|---|
