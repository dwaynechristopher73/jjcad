"""The routes: which model and effort build an item (Phase 2.5 item M-R1; decisions 310 and 318).

- B: Opus 5.5 (``claude-opus-5-5``) at xhigh, the everyday builder: every item that is not route F or C, and the
  method items; an item whose entry names no route reads B;
- C: Sonnet 5.5 (``claude-sonnet-5-5``) at high: a session whose every item has no reviewer round (decision 138), and a
  KB pass (decision 310);
- F: Fable 5.2 (``claude-fable-5-2``) at its default effort, medium, for the most difficult items (decision 318's list);
  an item's entry may carry a raised level, ``"effort": "high"`` or ``"xhigh"``, with its reason in ``"effort_reason"``
  (a blocker or two majors on the item; a second blocker).

An item carries its route in ``docs/progress/items.json`` (``"route": "F"``) and in its SPEC heading
(``### E4. Permission classes (route F)``; a heading with none reads B); the two agree or ``tools/make_prompt.py``
refuses. A prompt holds items of one route at one level, and its header names them for Dwayne as
``| Route F: /model claude-fable-5-2, /effort medium |``, which ``tools/lint_prompt.py`` reads (and, from item M-R2,
the start check); a header holds one such part.
Standard library only.
"""

from __future__ import annotations

import re
from typing import NamedTuple


class Route(NamedTuple):
    name: str
    model: str
    label: str
    effort: str


ROUTES = {
    "B": Route("B", "claude-opus-5-5", "Opus 5.5", "xhigh"),
    "C": Route("C", "claude-sonnet-5-5", "Sonnet 5.5", "high"),
    "F": Route("F", "claude-fable-5-2", "Fable 5.2", "medium"),
}
DEFAULT = "B"
RAISED = {"F": ("high", "xhigh")}  # decision 318: only a Fable item's level is raised, one step after a blocker or two majors
HEADING_ROUTE = re.compile(r"\(route ([A-Za-z])\)\s*$")
HEADER_ROUTE = re.compile(r"\| Route (?P<route>[A-Za-z]): /model (?P<model>[\w.-]+), /effort (?P<effort>\w+) (?=\|)")  # the closing bar is the next part's


class RouteError(ValueError):
    """An item's route or level that decision 318 does not allow; the message is the plain sentence printed."""


def item_route(item: dict) -> str:
    """The item's route, B when its entry names none."""
    route = item.get("route") or DEFAULT
    if route not in ROUTES:
        raise RouteError(f"{item.get('id', '?')} has route {route!r}: a route is B, C or F (decision 318)")
    return route


def item_effort(item: dict) -> str:
    """The level the item is built at: its route's, or the raised level its entry carries with its reason."""
    route = item_route(item)
    effort = item.get("effort")
    if not effort:
        return ROUTES[route].effort
    if effort not in RAISED.get(route, ()):
        raise RouteError(
            f"{item.get('id', '?')} carries effort {effort!r} on route {route}: a level is raised on route F only, and only to high or xhigh"
            f" (decision 318); route {route} runs at {ROUTES[route].effort} with no effort in its entry"
        )
    if not str(item.get("effort_reason") or "").strip():
        raise RouteError(f"{item.get('id', '?')}'s raised level {effort} carries no reason (decision 318: a blocker or two majors on the item)")
    return effort


def spec_route(spec: str, item_id: str) -> str | None:
    """The route an item's SPEC heading (``### <id>. ...``) names, B for a heading that names none; None with no heading."""
    for line in spec.splitlines():
        if re.match(rf"^###\s+{re.escape(item_id)}\.", line):
            found = HEADING_ROUTE.search(line)
            return found.group(1) if found else DEFAULT
    return None


def header_part(route: str, effort: str) -> str:
    """The header's words for Dwayne: the commands that set the session's model and effort before the paste."""
    return f"Route {route}: /model {ROUTES[route].model}, /effort {effort}"


def where_words(route: str, effort: str, reason: str | None = None) -> str:
    """WHERE YOU RUN's words: the route, its model and the level, raised with its reason."""
    raised = f" (raised: {reason})" if reason and effort != ROUTES[route].effort else ""
    return f"route {route} (decision 318): {ROUTES[route].label} (`{ROUTES[route].model}`) at effort {effort}{raised}"
