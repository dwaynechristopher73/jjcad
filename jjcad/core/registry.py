"""Registry of feature types, commands and UI contributions.

Everything that can appear in a history, a toolbar, a dock or a menu is
registered here, always by an *owner* (a plugin name), so unloading a plugin
removes exactly what it added. Built-in tools go through this registry too
(rule 2).

The registry is UI-agnostic: it stores strings and callables only. The ``ui``
package reads it and builds Qt widgets; ``core`` never imports Qt (rule 1).
Region and dialog factories are opaque callables that the UI invokes.
"""

from __future__ import annotations

import dataclasses
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from jjcad.core import errors, schema

if TYPE_CHECKING:
    from jjcad.core.document import Feature

# The typed command record (Phase 2.5 item E1a, API 1.18). A command's permission class says what running it can
# touch (``jjcad.core.permission`` enforces the classes by who asks, item E4): ``read`` changes nothing but the view, the selection and the window's own layout;
# ``edit`` changes the open design, or JJ CAD's own preferences, in a way Undo or the same dialog takes back;
# ``destructive`` does what Undo cannot bring back (closing or replacing a design that has unsaved changes);
# ``external`` writes a file outside JJ CAD's own folder (Save, Export); ``machine`` moves a machine and is never run
# headless or through MCP (decision 198).
PERMISSIONS = ("read", "edit", "destructive", "external", "machine")
# ``operation``: the command does work of its own through one ``execute`` (set by items E3a and E5); ``ui``: it has
# none (a panel's switch, a dialog's shell, a key that acts inside a running tool).
KINDS = ("operation", "ui")
# What a command needs before it can run: an open design, a sketch being edited, a 3D view, the window.
NEEDS = ("design", "sketch", "view", "window")
# Where a command's callback gathers its values when it is started with none (item E5a, API 1.26): ``selection`` (the
# Browser's selected sketch), ``window`` (a file dialog), ``view`` (a pick on the canvas); "" when nothing collects.
COLLECTS = ("", "selection", "window", "view")
RECORD_FIELDS = (
    "params", "result", "version", "permission", "kind", "needs", "read_only", "destructive", "idempotent", "execute", "at_risk", "confirm", "collects",
    "example", "help",
)
REGISTRY_SCHEMA_NAME = "jjcad.registry/1"
# A command's help record (Phase 2.5 item E17, decision 238; API 1.33): what its owner writes. The export adds the
# command's own shortcut and the Learn-more link, the anchor of its entry on the page ``tools/kb_gen.py`` writes.
HELP_FIELDS = ("one_liner", "when_to_use", "media", "fusion_equivalent", "synonyms")
HELP_PAGE = "docs/kb/11-command-help.md"
ONE_LINER_MAX = 120  # characters: one sentence the card's first stage and the status bar show whole
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])")


def help_anchor(command_id: str) -> str:
    """The anchor of a command's entry on the Learn-more page: ``cmd-`` and its id, dots and underscores as hyphens."""
    return "cmd-" + re.sub(r"[._]", "-", command_id)


def help_link(command_id: str) -> str:
    """A command's Learn-more link: its entry on the page the KB generator writes from the help records."""
    return f"{HELP_PAGE}#{help_anchor(command_id)}"


def sentences(text: str) -> list[str]:
    """``text`` cut into its sentences, at an end mark followed by a space and a capital, a digit or an opening mark."""
    return [part for part in _SENTENCE_END.split(text.strip()) if part]


_TEXT = {"type": "string"}
_FLAG = {"type": "boolean"}
# The export's own schema, in the subset the registry's validator checks (``jjcad.core.schema``).
REGISTRY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "schema": {"type": "string", "enum": [REGISTRY_SCHEMA_NAME], "description": "The export's own version."},
        "api": {"type": "string", "description": "The plugin API's version."},
        "commands": {
            "type": "array",
            "description": "Every registered command, sorted by id.",
            "items": {
                "type": "object",
                "properties": {
                    "id": {**_TEXT, "description": "The command's id, as a button, a key or a script names it."},
                    "label": {**_TEXT, "description": "Its name on screen."},
                    "category": {**_TEXT, "description": "Its menu or panel group."},
                    "owner": {**_TEXT, "description": "The plugin that registered it."},
                    "version": {"type": "integer", "minimum": 1, "description": "Raised when the parameters change."},
                    "kind": {"type": "string", "enum": list(KINDS), "description": "operation: work of its own; ui: a switch, a dialog's shell."},
                    "permission": {"type": "string", "enum": list(PERMISSIONS), "description": "What running it can touch."},
                    "read_only": {**_FLAG, "description": "It changes nothing."},
                    "destructive": {**_FLAG, "description": "Undo cannot bring back what it does."},
                    "idempotent": {**_FLAG, "description": "Running it twice leaves what running it once leaves."},
                    "needs": {"type": "array", "items": {"type": "string", "enum": list(NEEDS)}, "description": "What must be there before it runs."},
                    "params": {"type": "object", "format": "schema", "description": "Its parameters."},
                    "result": {"type": "object", "format": "schema", "description": "What it answers with; an object with no properties when it answers nothing."},
                    "shortcut": {**_TEXT, "description": "Its key, empty when it has none."},
                    "hidden": {**_FLAG, "description": "Left out of the command search."},
                    "repeatable": {**_FLAG, "description": "Repeat Last can run it again."},
                    "help": {
                        "type": "object",
                        "description": "Its help record (decision 238): what its tooltip and its Learn-more entry say.",
                        "properties": {
                            "one_liner": {**_TEXT, "description": "One sentence: what it does (the tooltip's first stage, the status bar)."},
                            "when_to_use": {**_TEXT, "description": "Two or three sentences: when to use it (the tooltip's second stage)."},
                            "shortcut": {**_TEXT, "description": "Its key, empty when it has none."},
                            "media": {**_TEXT, "description": "A picture for the second stage, a path in the package, or empty."},
                            "kb_link": {**_TEXT, "description": "Its Learn-more entry: a page of the knowledge base and the entry's anchor."},
                            "fusion_equivalent": {**_TEXT, "description": "Fusion's command it matches, empty for a JJ CAD addition."},
                            "synonyms": {"type": "array", "items": {"type": "string"}, "description": "Other words a person may search for it by."},
                        },
                        "required": ["one_liner", "when_to_use", "shortcut", "media", "kb_link", "fusion_equivalent", "synonyms"],
                        "additionalProperties": False,
                    },
                },
                "required": ["id", "label", "category", "owner", "version", "kind", "permission", "read_only", "destructive", "idempotent", "needs", "params", "result", "shortcut", "hidden", "repeatable", "help"],
                "additionalProperties": False,
            },
        },
        "errors": {
            "type": "array",
            "description": "The catalogue of error codes (item E6a), sorted by code.",
            "items": {
                "type": "object",
                "properties": {"code": {**_TEXT, "description": "The dotted code."}, "meaning": {**_TEXT, "description": "One line saying what it means."}},
                "required": ["code", "meaning"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["schema", "api", "commands", "errors"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class CommandSpec:
    id: str
    label: str
    callback: Callable[..., Any]
    category: str = "General"
    owner: str = ""
    icon: str = ""  # icon name, resolved by the UI (bundled Tabler icon name)
    tooltip: str = ""
    shortcut: str = ""  # Qt key sequence text, e.g. "Ctrl+S"; bound window-wide by the UI
    # ``checked(session) -> bool`` for a toggle (Show Browser, Frame rate):
    # a menu entry for the command shows a check mark from it (API 1.4).
    checked: Callable[..., bool] | None = None
    # ``enabled(session) -> bool | str``: True when the command applies right
    # now; False, or a plain-English reason, when it does not (the marking
    # menu greys it, the search lists it grey, a key press shows the reason
    # in the status bar) (API 1.5). ``enabled(session, params)``: a check with a
    # parameter named ``params`` also reads the values the command is started
    # with, None from a button (API 1.25).
    enabled: Callable[..., Any] | None = None
    # A hidden command lends a label and icon to a menu button but is not
    # itself listed in the command search (API 1.5).
    hidden: bool = False
    # Repeat Last re-runs the last command invoked with ``repeatable`` set;
    # Undo, Redo and Repeat Last itself are not repeatable (API 1.5).
    repeatable: bool = True
    # ``dynamic_label(session) -> str`` replaces ``label`` where the text
    # depends on state ("Repeat Fit", "Unisolate") (API 1.5).
    dynamic_label: Callable[..., str] | None = None
    # A command that acts inside the running command rather than starting
    # one (the sketch's Enter): a message shown until the next command
    # starts outlives it (decision 57, decision 77(c); API 1.10).
    within_command: bool = False
    # The typed record (Phase 2.5 item E1a; API 1.18). ``params`` and ``result`` are schemas of the subset
    # ``jjcad.core.schema`` checks (None: an object with no properties); ``version`` is a whole number from 1, raised
    # when the parameters change; ``permission`` is one of PERMISSIONS, ``kind`` one of KINDS, ``needs`` any of
    # NEEDS. A flag left None follows the class (``flags``). ``execute(ctx, params)`` is the one function that does
    # the command's work, set by items E3a and E5.
    params: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    version: int = 1
    permission: str = ""
    kind: str = ""
    needs: tuple[str, ...] = ()
    read_only: bool | None = None
    destructive: bool | None = None
    idempotent: bool | None = None
    execute: Callable[..., Any] | None = None
    # What the class asks for when the command runs (item E4; API 1.24; ``jjcad.core.permission``).
    # ``at_risk(session, params) -> str``: what this run would destroy, in a few words, or nothing; a destructive
    # command without one always destroys, and an external one that writes the file it is given says what it would
    # write over (``overwrites``, decision 307). ``confirm(session) -> bool``: the command's own question to the
    # person at the window (the unsaved-changes box); without one the window's box asks.
    at_risk: Callable[..., Any] | None = None
    confirm: Callable[..., Any] | None = None
    # Where the callback gathers the values of a command that has an ``execute`` (item E5a, API 1.26; ``COLLECTS``): a
    # command started with no values from a button, a key or the search runs its callback, the collector, which ends
    # in ``Session.invoke(id, values)``; "" when nothing collects, so it executes at once on its defaults.
    collects: str = ""
    # An example of valid values and the start it needs (item E5f, API 1.31): ``{"start": [[command id, values], ...],
    # "params": {...}}``, the start's steps typed commands run in order on a new design with no window; a path may hold
    # ``{tmp}``, a folder of the caller's. Every built-in command carries one, which the every-command test runs: with
    # no window it ends in a result or a refusal with a code, never an exception.
    example: dict[str, Any] | None = None
    # The help record (item E17, decision 238; API 1.33): ``{"one_liner": ..., "when_to_use": ..., "media": ...,
    # "fusion_equivalent": ..., "synonyms": (...)}``, given by ``describe_commands`` (``jjcad.api.help_table``). Its own
    # check is ``help_problems``, never ``record_problems``: a command with no help still runs (an add-on's), and the
    # gate holds every built-in command to one.
    help: dict[str, Any] | None = None

    def flags(self) -> dict[str, bool]:
        """The three flags as a tool host reads them: each as stated, else from the class (a ``read`` command is
        read-only and idempotent, a ``destructive`` or ``machine`` one destructive)."""
        return {
            "read_only": self.permission == "read" if self.read_only is None else self.read_only,
            "destructive": self.permission in ("destructive", "machine") if self.destructive is None else self.destructive,
            "idempotent": self.permission == "read" if self.idempotent is None else self.idempotent,
        }

    def record(self) -> dict[str, Any]:
        """The command as the registry's export holds it."""
        return {
            "id": self.id,
            "label": self.label,
            "category": self.category,
            "owner": self.owner,
            "version": self.version,
            "kind": self.kind,
            "permission": self.permission,
            **self.flags(),
            "needs": [need for need in NEEDS if need in self.needs],
            "params": self.params if self.params is not None else schema.empty(),
            "result": self.result if self.result is not None else schema.empty(),
            "shortcut": self.shortcut,
            "hidden": self.hidden,
            "repeatable": self.repeatable,
            "help": self.help_record(),
        }

    def help_record(self) -> dict[str, Any]:
        """The help record as the export holds it: the owner's words, the command's own shortcut and its Learn-more link;
        a command with none gives empty words (``help_problems`` names it)."""
        given = self.help if isinstance(self.help, dict) else {}
        return {
            "one_liner": str(given.get("one_liner", "")),
            "when_to_use": str(given.get("when_to_use", "")),
            "shortcut": self.shortcut,
            "media": str(given.get("media", "")),
            "kb_link": help_link(self.id),
            "fusion_equivalent": str(given.get("fusion_equivalent", "")),
            "synonyms": [str(word) for word in given.get("synonyms", ())],
        }

    def help_problems(self) -> list[str]:
        """What is wrong with the help record, in plain words (decision 238): none at all, a one-liner that is not one
        sentence of at most ``ONE_LINER_MAX`` characters ending in a full stop, a when-to-use that is not two or three
        sentences, a synonym that is not a word or two."""
        if self.help is None:
            return [f"{self.id}: it has no help record (decision 238: a one-liner and two or three sentences on when to use it)"]
        if not isinstance(self.help, dict):
            return [f"{self.id}: its help record is not a table of {', '.join(HELP_FIELDS)}"]
        found = [f"{self.id}: its help record has {name!r}, which is not one of {', '.join(HELP_FIELDS)}" for name in sorted(set(self.help) - set(HELP_FIELDS))]
        one = self.help.get("one_liner")
        if not isinstance(one, str) or not one.strip():
            found.append(f"{self.id}: its help record has no one-liner")
        elif len(sentences(one)) != 1 or len(one) > ONE_LINER_MAX or not one.endswith("."):
            found.append(f"{self.id}: its one-liner is not one sentence of at most {ONE_LINER_MAX} characters ending in a full stop: {one!r}")
        when = self.help.get("when_to_use")
        count = len(sentences(when)) if isinstance(when, str) else 0
        if not 2 <= count <= 3:
            found.append(f"{self.id}: its when-to-use has {count} sentence{'' if count == 1 else 's'}, not two or three")
        synonyms = self.help.get("synonyms", ())
        if not isinstance(synonyms, (list, tuple)) or not all(isinstance(word, str) and word.strip() and len(word.split()) <= 3 for word in synonyms):
            found.append(f"{self.id}: its synonyms are not a list of short words: {synonyms!r}")
        for name in ("media", "fusion_equivalent"):
            if not isinstance(self.help.get(name, ""), str):
                found.append(f"{self.id}: its help record's {name} is not text")
        return found

    def record_problems(self) -> list[str]:
        """What is wrong with the typed record, in plain words; empty when it is whole."""
        found = []
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            found.append(f"{self.id}: its version is {self.version!r}, not a whole number from 1")
        if self.kind not in KINDS:
            found.append(f"{self.id}: it has no kind ({' or '.join(KINDS)})" if not self.kind else f"{self.id}: its kind is {self.kind!r}, not {' or '.join(KINDS)}")
        if self.permission not in PERMISSIONS:
            found.append(f"{self.id}: it has no permission class ({', '.join(PERMISSIONS)})" if not self.permission else f"{self.id}: its permission class is {self.permission!r}, not one of {', '.join(PERMISSIONS)}")
        found += [f"{self.id}: it needs {need!r}, which is not one of {', '.join(NEEDS)}" for need in self.needs if need not in NEEDS]
        if self.collects not in COLLECTS:
            found.append(f"{self.id}: it collects from {self.collects!r}, which is not one of {', '.join(repr(c) for c in COLLECTS)}")
        elif self.collects and self.execute is None:
            found.append(f"{self.id}: it says where its values are collected but has no execute to hand them to")
        if self.read_only and self.permission != "read":
            found.append(f"{self.id}: it is marked read-only but its class is {self.permission or 'not set'}")
        if self.read_only is False and self.permission == "read":
            found.append(f"{self.id}: it is marked not read-only but its class is read")
        if self.read_only and self.destructive:
            found.append(f"{self.id}: it is marked both read-only and destructive")
        if self.destructive is False and self.permission in ("destructive", "machine"):
            found.append(f"{self.id}: it is marked not destructive but its class is {self.permission}")
        for name, value in (("params", self.params), ("result", self.result)):
            if value is None:
                continue
            found += [f"{self.id}: {problem}" for problem in schema.check_schema(value, name)]
            if name == "params" and isinstance(value, dict) and value.get("type") != "object":
                found.append(f"{self.id}: its params are not an object of named values")
            if name == "params" and isinstance(value, dict) and isinstance(value.get("properties"), dict):
                for key, child in value["properties"].items():
                    text = child.get("description", "") if isinstance(child, dict) else ""
                    if not text:
                        found.append(f"{self.id}: its parameter {key} has no description (a tool host may drop the range keywords, so the words carry the unit and range)")
                    elif isinstance(child, dict) and child.get("format") == "length" and not re.search(r"\bmm\b|millimetre", text):
                        found.append(f"{self.id}: its parameter {key} is a length whose description does not name its unit (mm)")
                    elif isinstance(child, dict) and child.get("format") == "angle" and not re.search(r"\bdegrees?\b", text):
                        found.append(f"{self.id}: its parameter {key} is an angle whose description does not name its unit (degrees)")
        if self.permission == "external" and self.at_risk is None and isinstance(self.params, dict) and isinstance(self.params.get("properties"), dict):
            for key, child in self.params["properties"].items():  # a file it is given: named path, or of the format path
                if key == "path" or (isinstance(child, dict) and child.get("format") == "path"):
                    found.append(f"{self.id}: it writes the file its {key} names and does not say what it would write over (at_risk=overwrites('{key}'), decision 307)")
        return found

    def class_problem(self) -> str:
        """Why the command cannot be registered for want of a class (item E4), in plain words; empty when it has one."""
        if self.permission in PERMISSIONS:
            return ""
        if not self.permission:
            return f"{self.id}: it has no permission class ({', '.join(PERMISSIONS)}), and a command cannot be registered without one"
        return f"{self.id}: its permission class is {self.permission!r}, not one of {', '.join(PERMISSIONS)}"

    def label_for(self, session: Any) -> str:
        """The label to show now: ``dynamic_label(session)`` if given, else ``label``."""
        if self.dynamic_label is not None:
            try:
                return str(self.dynamic_label(session))
            except Exception:  # noqa: BLE001 - a broken label must not break a menu
                return self.label
        return self.label

    def availability(self, session: Any, params: dict[str, Any] | None = None) -> tuple[bool, str]:
        """``(enabled, reason)`` from ``enabled(session)``; always enabled
        when no callback was given. A callback that raises counts as
        disabled, with the error as the reason. A check with a parameter named ``params`` is handed the values
        the command is started with (None from a button or a menu: API 1.25, item E1b), so Edit Sketch can say why
        the sketch it is given cannot be edited."""
        if self.enabled is None:
            return True, ""
        try:
            code = getattr(getattr(self.enabled, "__func__", self.enabled), "__code__", None)
            named = code.co_varnames[: code.co_argcount + code.co_kwonlyargcount] if code is not None else ()
            if code is not None and "params" in named[: code.co_posonlyargcount]:
                result = self.enabled(session, params)  # positional-only: handed in its place
            elif "params" in named:
                result = self.enabled(session, params=params)
            else:
                result = self.enabled(session)
        except Exception as exc:  # noqa: BLE001 - a broken check must not take the menu down
            return False, f"{self.label} cannot be checked: {exc}"
        if result is True:
            return True, ""
        if isinstance(result, str) and result:
            return False, result
        return False, f"{self.label} is not available right now"


@dataclass(frozen=True)
class WorkspaceSpec:
    id: str
    label: str
    owner: str = ""
    enabled: bool = True  # disabled workspaces are listed greyed out
    order: int = 0


@dataclass(frozen=True)
class ToolbarTabSpec:
    """A toolbar tab of a workspace. A tab with a ``context`` (API 1.6) is a
    contextual tab: it is shown alone, in place of the workspace's tabs,
    while ``Session.mode`` equals that context (the Sketch tab)."""

    id: str
    label: str
    workspace: str
    owner: str = ""
    order: int = 0
    context: str = ""
    # The command shown as a button at the right end of a contextual tab, in
    # the accent colour (Finish Sketch).
    finish_command: str = ""


@dataclass(frozen=True)
class PanelSpec:
    id: str
    label: str
    tab: str
    owner: str = ""
    order: int = 0


@dataclass(frozen=True)
class PanelItemSpec:
    """A command button in a panel. ``dropdown`` lists command IDs shown in
    a menu under an arrow beside the button (Save / Save As, as in Fusion);
    the button itself still runs ``command_id``. With ``menu_only`` the
    whole button opens the menu and ``command_id`` only lends its label
    and icon (the View menu; API 1.4).

    API 1.14 (Fusion's toolbar panels): a panel of a toolbar tab shows its
    name with a down arrow, which opens a drop-down listing every item of
    the panel in ``order``. ``on_row=False`` keeps an item off the row: it
    is reached from that drop-down alone. There an item with ``dropdown``
    is a submenu of those commands named ``group_label`` (Create >
    Rectangle > Center Rectangle), its row button plain, and
    ``separator_before`` draws a line above the item. ``lit(session) ->
    bool`` draws the item's row icon lit while it returns True (the Select
    panel's Select, lit while no tool runs, decision 268); without it an
    icon is lit while its own sketch tool runs."""

    panel: str
    command_id: str
    owner: str = ""
    order: int = 0
    dropdown: tuple[str, ...] = ()
    menu_only: bool = False
    on_row: bool = True
    group_label: str = ""
    separator_before: bool = False
    lit: Callable[..., bool] | None = None


# Slots the main window offers. A region is placed in exactly one slot.
SLOTS = (
    "app_bar",  # full-width strip at the top
    "workspace_selector",  # left end of the toolbar row
    "toolbar",  # rest of the toolbar row
    "left_dock",
    "center",  # the canvas; exactly one region
    "overlay_top_right",  # drawn over the canvas (ViewCube)
    "overlay_bottom",  # drawn over the canvas (navigation bar)
    "bottom_dock",
    "right_dock",
    "dialog",  # a window of its own over the canvas, modal while shown (Change Parameters, decision 230)
)


@dataclass(frozen=True)
class RegionSpec:
    """A UI region. ``factory(session, parent) -> widget``."""

    id: str
    slot: str
    factory: Callable[..., Any]
    label: str = ""
    owner: str = ""
    order: int = 0


@dataclass(frozen=True)
class CommandDialogSpec:
    """A right-docked command dialog. ``factory(session, parent) -> widget``."""

    command_id: str
    factory: Callable[..., Any]
    owner: str = ""


@dataclass(frozen=True)
class ViewDecorationSpec:
    """Something drawn inside the 3D view rather than as a Qt widget (the
    ViewCube, a grid, a trihedron). ``factory(session, scene) -> object``;
    the object may offer ``teardown()``. Built by the canvas when its scene
    starts, in ``order``."""

    id: str
    factory: Callable[..., Any]
    owner: str = ""
    order: int = 0


# Wedges of the marking menu, clockwise from the top.
MARKING_MENU_DIRECTIONS = ("n", "ne", "e", "se", "s", "sw", "w", "nw")
# The vertical context list drawn under the ring (API 1.6).
MARKING_MENU_LIST = "list"


@dataclass(frozen=True)
class MarkingMenuItemSpec:
    """A command in one wedge of the right-click marking menu (API 1.5), or
    in the context list under the ring (``direction`` ``"list"``, API 1.6).
    ``direction`` is one of ``MARKING_MENU_DIRECTIONS``; a later
    registration for the same wedge replaces the earlier one. ``context``
    (API 1.6) makes the entry apply only while that context is active
    (``Session.contexts()``: the mode, ``"sketch"``, plus ``"sketch_command"``
    while a sketch tool runs); a context entry overrides the default wedge."""

    direction: str
    command_id: str
    owner: str = ""
    context: str = ""
    # ``when(session) -> bool`` (API 1.7): a list entry is left out of the menu
    # when it returns False (the constraints valid for the selection only)
    when: Callable[..., bool] | None = None


@dataclass(frozen=True)
class SketchToolSpec:
    """A sketch tool (API 1.6): an interaction handler bound to a command.
    When ``command_id`` runs in sketch mode the host installs
    ``handler_factory(session, editor)`` on the canvas. ``repeats`` is the
    create-tool persistence rule (the tool stays active for the next entity
    until Esc or Enter)."""

    tool_id: str
    command_id: str
    handler_factory: Callable[..., Any]
    repeats: bool = True
    owner: str = ""


@dataclass(frozen=True)
class SketchConstraintSpec:
    """A constraint tool (API 1.7): the core ``ConstraintSpec`` (picks,
    validation, badge) under its type, with the command that runs it."""

    type: str
    spec: Any
    command_id: str
    owner: str = ""


@dataclass(frozen=True)
class SketchDimensionSpec:
    """A dimension type (API 1.8): the core ``DimensionSpec`` (its drawing,
    its anchor, its unit) under its type name."""

    type: str
    spec: Any
    owner: str = ""


@dataclass(frozen=True)
class SketchEntitySpec:
    """A sketch entity type (API 1.9): the core ``EntitySpec`` (its points,
    its solver mapping, its polyline, its edge) under its type name."""

    type: str
    spec: Any
    owner: str = ""


@dataclass(frozen=True)
class SnapSpec:
    """A snap finder (API 1.9): ``finder`` is a ``jjcad.core.sketch.snaps.SnapFinder``
    (its function, its precedence group, its order in the group)."""

    id: str
    finder: Any
    owner: str = ""


@dataclass(frozen=True)
class ToolSubtypeSpec:
    """A sketch tool's place in a sub-type group (API 1.9): the tools of one
    group ("rectangle", "circle", "arc") are the Create panel's dropdown and
    the palette's Feature Options while one of them runs (reference 2.1)."""

    tool_id: str
    group: str
    label: str
    owner: str = ""
    order: int = 0


@dataclass(frozen=True)
class CommandAliasSpec:
    """A command line alias (API 1.9): typing ``alias`` (any case) in the
    command line runs ``command_id``."""

    alias: str
    command_id: str
    owner: str = ""


@dataclass(frozen=True)
class PaletteOptionSpec:
    """A check box in the Sketch Palette (API 1.7): ``getter(session) ->
    bool`` reads it, ``setter(session, value)`` applies it; the host draws
    the boxes in ``order`` while a sketch is open."""

    id: str
    label: str
    getter: Callable[..., bool]
    setter: Callable[..., Any]
    owner: str = ""
    order: int = 0
    tooltip: str = ""


@dataclass(frozen=True)
class CanvasOverlaySpec:
    """A screen-space painter over the canvas (API 1.6):
    ``painter_factory(session, canvas) -> object`` with ``paint(painter)``
    (a ``QPainter`` on the overlay widget, logical pixels) and optional
    ``teardown()``. Painted in ``order`` whenever the canvas paints a frame."""

    id: str
    painter_factory: Callable[..., Any]
    owner: str = ""
    order: int = 0


@dataclass(frozen=True)
class CloseCheckSpec:
    """Asked before the main window closes: ``callback(session) -> bool``;
    False keeps the window open (the unsaved-changes prompt; API 1.4)."""

    callback: Callable[..., bool]
    owner: str = ""


@dataclass(frozen=True)
class FileOpenerSpec:
    """A file type File > Open also takes (API 1.11, chunk 6 item X4: a DXF opens as a new document with a sketch on
    XY): ``patterns`` are the dialog's ``*.dxf`` globs, matched case-insensitively against a path's name, and
    ``callback(session, path)`` opens it."""

    id: str
    label: str
    patterns: tuple[str, ...]
    callback: Callable[..., Any]
    owner: str = ""

    def matches(self, path: str) -> bool:
        import fnmatch
        import os

        name = os.path.basename(str(path)).lower()
        return any(fnmatch.fnmatchcase(name, pattern.lower()) for pattern in self.patterns)  # case-insensitive on any platform


class RegistryError(KeyError):
    """Something asked of the registry under a name nothing registered."""

    code = "registry.unknown"


class Registry:
    def __init__(self) -> None:
        self._features: dict[str, tuple[type[Feature], str]] = {}
        self._commands: dict[str, CommandSpec] = {}
        self._workspaces: dict[str, WorkspaceSpec] = {}
        self._tabs: dict[str, ToolbarTabSpec] = {}
        self._panels: dict[str, PanelSpec] = {}
        self._panel_items: list[PanelItemSpec] = []
        self._regions: dict[str, RegionSpec] = {}
        self._dialogs: dict[str, CommandDialogSpec] = {}
        self._decorations: dict[str, ViewDecorationSpec] = {}
        self._close_checks: list[CloseCheckSpec] = []
        self._marking_menu: dict[tuple[str, str], MarkingMenuItemSpec] = {}  # (context, direction) -> item
        self._sketch_tools: dict[str, SketchToolSpec] = {}
        self._sketch_constraints: dict[str, SketchConstraintSpec] = {}
        self._sketch_dimensions: dict[str, SketchDimensionSpec] = {}
        self._sketch_entities: dict[str, SketchEntitySpec] = {}
        self._snaps: dict[str, SnapSpec] = {}
        self._snaps_beneath: dict[str, SnapSpec] = {}  # a built-in finder an add-on's finder replaces, back when that add-on leaves
        self._tool_subtypes: dict[str, ToolSubtypeSpec] = {}
        self._command_aliases: dict[str, CommandAliasSpec] = {}  # upper-case alias -> spec
        self._palette_options: dict[str, PaletteOptionSpec] = {}
        self._overlays: dict[str, CanvasOverlaySpec] = {}
        self._file_openers: dict[str, FileOpenerSpec] = {}
        self._engines: dict[str, dict[str, tuple[Callable[[], Any], str]]] = {}  # kind -> name -> (factory, owner)
        self._owner_versions: dict[str, str] = {}  # owner -> its version, as the loader read it (item E12)
        self._listeners: list[Callable[[], None]] = []

    # -- change notification ---------------------------------------------
    def subscribe(self, callback: Callable[[], None]) -> None:
        """Called after any registration or removal, so the UI can rebuild."""
        self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[], None]) -> None:
        self._listeners = [c for c in self._listeners if c != callback]  # == so bound methods match

    def _notify(self) -> None:
        for callback in list(self._listeners):
            callback()

    @staticmethod
    def _check_owner(kind: str, key: str, existing: Any, owner: str) -> None:
        if existing is not None and existing.owner != owner:
            raise ValueError(f"{kind} {key!r} already registered by {existing.owner!r}")

    # -- features ---------------------------------------------------------
    def register_feature(self, feature_cls: type[Feature], owner: str) -> None:
        type_name = getattr(feature_cls, "type_name", None)
        if not type_name:
            raise ValueError(f"{feature_cls.__name__} has no type_name")
        if type_name in self._features and self._features[type_name][1] != owner:
            raise ValueError(
                f"Feature type {type_name!r} already registered by {self._features[type_name][1]!r}"
            )
        self._features[type_name] = (feature_cls, owner)
        self._notify()

    def feature_type(self, type_name: str) -> type[Feature]:
        try:
            return self._features[type_name][0]
        except KeyError:
            raise RegistryError(
                f"Unknown feature type {type_name!r}; is the plugin that provides it loaded?"
            ) from None

    def feature_types(self) -> list[str]:
        return sorted(self._features)

    def note_owner(self, owner: str, version: str) -> None:
        """The version of an owner the loader is loading (item E12): a manifest's for an add-on, a ``Plugin``'s own
        for a built-in. Kept until the owner leaves."""
        self._owner_versions[owner] = str(version)

    def feature_owner(self, type_name: str) -> dict[str, str] | None:
        """What a saved feature of ``type_name`` records as its owner (schema 12, item E12): ``{"addon": owner,
        "version": its version}``; None for a type nothing registered."""
        found = self._features.get(type_name)
        if found is None:
            return None
        return {"addon": found[1], "version": self._owner_versions.get(found[1], "")}

    # -- commands ---------------------------------------------------------
    def register_command(self, spec: CommandSpec) -> None:
        self._check_owner("Command", spec.id, self._commands.get(spec.id), spec.owner)
        self._commands[spec.id] = spec
        self._notify()

    def command(self, command_id: str) -> CommandSpec:
        try:
            return self._commands[command_id]
        except KeyError:
            raise RegistryError(f"Unknown command {command_id!r}") from None

    def has_command(self, command_id: str) -> bool:
        return command_id in self._commands

    def commands(self, category: str | None = None, *, registration_order: bool = False) -> list[CommandSpec]:
        """Commands sorted by ID, or in the order they were registered
        (the UI binds shortcuts in that order, so the first registration of
        a key wins)."""
        specs = list(self._commands.values())
        if not registration_order:
            specs.sort(key=lambda s: s.id)
        return [s for s in specs if category is None or s.category == category]

    def run_command(self, command_id: str, *args: Any, **kwargs: Any) -> Any:
        return self.command(command_id).callback(*args, **kwargs)

    # -- the typed record, its check and its export (Phase 2.5 item E1a; API 1.18) --
    def describe_command(self, command_id: str, owner: str, **record: Any) -> None:
        """Give a registered command its typed record (any of RECORD_FIELDS); only its owner may. No listener is
        told: the record changes nothing a toolbar or a menu shows."""
        spec = self.command(command_id)
        if spec.owner != owner:
            raise ValueError(f"Command {command_id!r} is registered by {spec.owner!r}, not {owner!r}")
        unknown = [name for name in record if name not in RECORD_FIELDS]
        if unknown:
            raise ValueError(f"Command {command_id!r}: {', '.join(unknown)} is not part of a command's record ({', '.join(RECORD_FIELDS)})")
        if "needs" in record:
            record["needs"] = tuple(record["needs"])
        if isinstance(record.get("help"), dict):  # what is wrong with it is help_problems' to say, never a refusal here
            record["help"] = {**record["help"], "synonyms": tuple(record["help"].get("synonyms", ()))}
        self._commands[command_id] = dataclasses.replace(spec, **record)

    def validate(self) -> list[str]:
        """The registry's own check of every command's typed record: what is missing or wrong, in plain words, sorted
        by command; empty when every record is whole."""
        return [problem for spec in self.commands() for problem in spec.record_problems()]

    def help_problems(self) -> list[str]:
        """Every command's help record checked (item E17, decision 238): what is missing or wrong, sorted by command;
        the gate holds the built-in commands to none (``tests/unit/test_help_records.py``)."""
        return [problem for spec in self.commands() for problem in spec.help_problems()]

    def to_json(self, api_version: str = "") -> dict[str, Any]:
        """The registry as data a script, a test or an MCP client reads: every command's record, sorted by id, and
        the catalogue of error codes (``jjcad.core.errors``, item E6a). ``jjcad.api.registry_json`` passes the API's
        version."""
        return {"schema": REGISTRY_SCHEMA_NAME, "api": api_version, "commands": [spec.record() for spec in self.commands()], "errors": errors.catalogue()}

    @staticmethod
    def check_export(data: Any) -> list[str]:
        """The export against its own schema (REGISTRY_SCHEMA), each command's parameters included."""
        return schema.validate(data, REGISTRY_SCHEMA)  # a command's params and result are checked as schemas of the subset

    @staticmethod
    def dumps(data: dict[str, Any]) -> str:
        """The export as text: keys sorted and one item a line, so the same registry gives the same bytes and a
        change shows as a plain diff."""
        return json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"

    # -- named engines (Phase 2.5 item E1a; API 1.18) ------------------------
    def register_engine(self, kind: str, name: str, factory: Callable[[], Any], owner: str = "") -> None:
        """A named engine of a kind (``sketch_solver`` / ``planegcs`` first); ``factory()`` makes one. The first
        registered of a kind is the one ``engine(kind)`` gives."""
        existing = self._engines.get(kind, {}).get(name)
        if existing is not None and existing[1] != owner:
            raise ValueError(f"Engine {kind}/{name} already registered by {existing[1]!r}")
        self._engines.setdefault(kind, {})[name] = (factory, owner)

    def engine(self, kind: str, name: str | None = None) -> Any:
        """A new engine of ``kind``: the named one, or the first registered."""
        engines = self._engines.get(kind) or {}
        if not engines or (name is not None and name not in engines):
            raise RegistryError(f"No {kind} engine{f' named {name!r}' if name else ''} is registered; is the plugin that provides it loaded?")
        return engines[name if name is not None else next(iter(engines))][0]()

    def engines(self, kind: str) -> list[str]:
        """The names registered for ``kind``, in the order they were registered."""
        return list(self._engines.get(kind, {}))

    # -- workspaces, toolbar tabs, panels ----------------------------------
    def register_workspace(self, spec: WorkspaceSpec) -> None:
        self._check_owner("Workspace", spec.id, self._workspaces.get(spec.id), spec.owner)
        self._workspaces[spec.id] = spec
        self._notify()

    def workspaces(self) -> list[WorkspaceSpec]:
        return sorted(self._workspaces.values(), key=lambda s: (s.order, s.id))

    def workspace(self, workspace_id: str) -> WorkspaceSpec:
        try:
            return self._workspaces[workspace_id]
        except KeyError:
            raise RegistryError(f"Unknown workspace {workspace_id!r}") from None

    def register_toolbar_tab(self, spec: ToolbarTabSpec) -> None:
        self._check_owner("Toolbar tab", spec.id, self._tabs.get(spec.id), spec.owner)
        self._tabs[spec.id] = spec
        self._notify()

    def toolbar_tabs(self, workspace: str | None = None, context: str | None = "") -> list[ToolbarTabSpec]:
        """Tabs of a workspace. By default only the ordinary tabs (no
        context); ``context="sketch"`` gives the contextual tabs of that mode
        and ``context=None`` every tab."""
        tabs = sorted(self._tabs.values(), key=lambda s: (s.order, s.id))
        return [
            t for t in tabs
            if (workspace is None or t.workspace == workspace) and (context is None or t.context == context)
        ]

    def register_panel(self, spec: PanelSpec) -> None:
        self._check_owner("Panel", spec.id, self._panels.get(spec.id), spec.owner)
        self._panels[spec.id] = spec
        self._notify()

    def panels(self, tab: str | None = None) -> list[PanelSpec]:
        panels = sorted(self._panels.values(), key=lambda s: (s.order, s.id))
        return [p for p in panels if tab is None or p.tab == tab]

    def add_panel_item(self, spec: PanelItemSpec) -> None:
        self._panel_items = [
            i for i in self._panel_items if not (i.panel == spec.panel and i.command_id == spec.command_id)
        ]
        self._panel_items.append(spec)
        self._notify()

    def panel_items(self, panel: str) -> list[PanelItemSpec]:
        items = [i for i in self._panel_items if i.panel == panel]
        return sorted(items, key=lambda s: (s.order, s.command_id))

    # -- regions and dialogs -----------------------------------------------
    def register_region(self, spec: RegionSpec) -> None:
        if spec.slot not in SLOTS:
            raise ValueError(f"Unknown slot {spec.slot!r}; choose one of {', '.join(SLOTS)}")
        self._check_owner("Region", spec.id, self._regions.get(spec.id), spec.owner)
        self._regions[spec.id] = spec
        self._notify()

    def regions(self, slot: str | None = None) -> list[RegionSpec]:
        regions = sorted(self._regions.values(), key=lambda s: (s.order, s.id))
        return [r for r in regions if slot is None or r.slot == slot]

    def region(self, region_id: str) -> RegionSpec:
        try:
            return self._regions[region_id]
        except KeyError:
            raise RegistryError(f"Unknown region {region_id!r}") from None

    def register_command_dialog(self, spec: CommandDialogSpec) -> None:
        self._check_owner("Command dialog", spec.command_id, self._dialogs.get(spec.command_id), spec.owner)
        self._dialogs[spec.command_id] = spec
        self._notify()

    def command_dialogs(self) -> list[CommandDialogSpec]:
        """Every registered command dialog, sorted by its command's id (API 1.18)."""
        return [self._dialogs[command_id] for command_id in sorted(self._dialogs)]

    def command_dialog(self, command_id: str) -> CommandDialogSpec | None:
        return self._dialogs.get(command_id)

    # -- view decorations (API 1.2) ----------------------------------------
    def register_view_decoration(self, spec: ViewDecorationSpec) -> None:
        self._check_owner("View decoration", spec.id, self._decorations.get(spec.id), spec.owner)
        self._decorations[spec.id] = spec
        self._notify()

    def view_decorations(self) -> list[ViewDecorationSpec]:
        return sorted(self._decorations.values(), key=lambda s: (s.order, s.id))

    # -- close checks (API 1.4) ---------------------------------------------
    def register_close_check(self, spec: CloseCheckSpec) -> None:
        self._close_checks.append(spec)
        self._notify()

    def close_checks(self) -> list[CloseCheckSpec]:
        return list(self._close_checks)

    # -- marking menu (API 1.5) ---------------------------------------------
    def register_marking_menu_item(self, spec: MarkingMenuItemSpec) -> None:
        if spec.direction not in MARKING_MENU_DIRECTIONS and spec.direction != MARKING_MENU_LIST:
            raise ValueError(
                f"Unknown marking menu direction {spec.direction!r}; choose one of {', '.join(MARKING_MENU_DIRECTIONS)} or {MARKING_MENU_LIST!r}"
            )
        if spec.direction == MARKING_MENU_LIST:
            key = (spec.context, f"{MARKING_MENU_LIST}:{spec.command_id}")
        else:
            key = (spec.context, spec.direction)
        self._marking_menu[key] = spec
        self._notify()

    def marking_menu_entries(self) -> list[MarkingMenuItemSpec]:
        """Every registered marking-menu entry of every context, in registration order (API 1.18)."""
        return list(self._marking_menu.values())

    def all_panel_items(self) -> list[PanelItemSpec]:
        """Every panel item of every panel, in registration order (API 1.18)."""
        return list(self._panel_items)

    def marking_menu_items(self, contexts: tuple[str, ...] | list[str] = ()) -> list[MarkingMenuItemSpec]:
        """The wedges in clockwise order from the top for the active
        ``contexts`` (later contexts override earlier ones, all override the
        default); empty wedges are left out."""
        wedges: dict[str, MarkingMenuItemSpec] = {}
        for context in ("", *contexts):
            for (ctx, direction), spec in self._marking_menu.items():
                if ctx == context and direction in MARKING_MENU_DIRECTIONS:
                    wedges[direction] = spec
        return [wedges[d] for d in MARKING_MENU_DIRECTIONS if d in wedges]

    def marking_menu_list(self, contexts: tuple[str, ...] | list[str] = (), session: Any = None) -> list[MarkingMenuItemSpec]:
        """The context list under the ring for the active ``contexts``, in
        registration order (API 1.6); with ``session`` an entry whose
        ``when(session)`` is False is left out (API 1.7)."""
        out = []
        for (ctx, direction), spec in self._marking_menu.items():
            if not direction.startswith(f"{MARKING_MENU_LIST}:") or not (ctx == "" or ctx in contexts):
                continue
            if session is not None and spec.when is not None:
                try:
                    if not spec.when(session):
                        continue
                except Exception:  # noqa: BLE001 - a broken check hides the entry, it does not break the menu
                    continue
            out.append(spec)
        return out

    # -- sketch constraints (API 1.7) -------------------------------------------
    def register_sketch_constraint(self, spec: SketchConstraintSpec) -> None:
        self._check_owner("Sketch constraint", spec.type, self._sketch_constraints.get(spec.type), spec.owner)
        self._sketch_constraints[spec.type] = spec
        self._notify()

    def sketch_constraint(self, type_name: str) -> SketchConstraintSpec:
        try:
            return self._sketch_constraints[type_name]
        except KeyError:
            raise KeyError(f"No sketch constraint {type_name!r} is registered") from None

    def sketch_constraints(self) -> list[SketchConstraintSpec]:
        return list(self._sketch_constraints.values())

    # -- sketch dimensions (API 1.8) -----------------------------------------------
    def register_sketch_dimension(self, spec: SketchDimensionSpec) -> None:
        self._check_owner("Sketch dimension", spec.type, self._sketch_dimensions.get(spec.type), spec.owner)
        self._sketch_dimensions[spec.type] = spec
        self._notify()

    def sketch_dimension(self, type_name: str) -> SketchDimensionSpec:
        try:
            return self._sketch_dimensions[type_name]
        except KeyError:
            raise KeyError(f"No sketch dimension type {type_name!r} is registered") from None

    def has_sketch_dimension(self, type_name: str) -> bool:
        return type_name in self._sketch_dimensions

    def sketch_dimensions(self) -> list[SketchDimensionSpec]:
        return list(self._sketch_dimensions.values())

    # -- sketch entity types (API 1.9) -------------------------------------------
    def register_sketch_entity(self, spec: SketchEntitySpec) -> None:
        if spec.spec.type != spec.type:
            raise ValueError(f"Sketch entity {spec.type!r} registered with a spec for {spec.spec.type!r}")
        self._check_owner("Sketch entity", spec.type, self._sketch_entities.get(spec.type), spec.owner)
        self._sketch_entities[spec.type] = spec
        self._notify()

    def sketch_entity(self, type_name: str) -> SketchEntitySpec:
        try:
            return self._sketch_entities[type_name]
        except KeyError:
            raise KeyError(f"No sketch entity type {type_name!r} is registered") from None

    def has_sketch_entity(self, type_name: str) -> bool:
        return type_name in self._sketch_entities

    def sketch_entities(self) -> list[SketchEntitySpec]:
        return list(self._sketch_entities.values())

    # -- snap finders (API 1.9) -------------------------------------------------
    def register_snap(self, spec: SnapSpec) -> None:
        """One finder per ID, except that an add-on's finder under a built-in's
        ID replaces the built-in (registered by the sketch plugin, rule 2)
        whichever loads first; the built-in is kept beneath it until the
        add-on leaves. Two add-ons under one ID are refused."""
        existing = self._snaps.get(spec.id)
        if existing is not None and existing.owner != spec.owner and _is_builtin_snap(existing) != _is_builtin_snap(spec):
            builtin, addon = (existing, spec) if _is_builtin_snap(existing) else (spec, existing)
            self._snaps_beneath[spec.id] = builtin
            self._snaps[spec.id] = addon
            self._notify()
            return
        self._check_owner("Snap", spec.id, existing, spec.owner)
        self._snaps[spec.id] = spec
        self._notify()

    def snaps(self) -> list[SnapSpec]:
        return list(self._snaps.values())

    # -- tool sub-types (API 1.9) -------------------------------------------------
    def register_tool_subtype(self, spec: ToolSubtypeSpec) -> None:
        self._check_owner("Tool sub-type", spec.tool_id, self._tool_subtypes.get(spec.tool_id), spec.owner)
        self._tool_subtypes[spec.tool_id] = spec
        self._notify()

    def tool_subtypes(self, group: str) -> list[ToolSubtypeSpec]:
        """The tools of one group in their order."""
        return sorted((s for s in self._tool_subtypes.values() if s.group == group), key=lambda s: (s.order, s.tool_id))

    def tool_subtype_groups(self) -> list[str]:
        """Every group that holds a tool subtype, sorted (API 1.18)."""
        return sorted({spec.group for spec in self._tool_subtypes.values()})

    def subtype_group(self, tool_id: str) -> str | None:
        spec = self._tool_subtypes.get(tool_id)
        return spec.group if spec is not None else None

    # -- command line aliases (API 1.9) ---------------------------------------------
    def register_command_alias(self, spec: CommandAliasSpec) -> None:
        key = spec.alias.upper()
        self._check_owner("Command alias", key, self._command_aliases.get(key), spec.owner)
        self._command_aliases[key] = CommandAliasSpec(key, spec.command_id, spec.owner)
        self._notify()

    def command_aliases(self) -> dict[str, str]:
        """Upper-case alias -> command ID."""
        return {key: spec.command_id for key, spec in self._command_aliases.items()}

    # -- palette options (API 1.7) -----------------------------------------------
    def register_palette_option(self, spec: PaletteOptionSpec) -> None:
        self._check_owner("Palette option", spec.id, self._palette_options.get(spec.id), spec.owner)
        self._palette_options[spec.id] = spec
        self._notify()

    def palette_option(self, option_id: str) -> PaletteOptionSpec:
        try:
            return self._palette_options[option_id]
        except KeyError:
            raise RegistryError(f"Unknown palette option {option_id!r}") from None

    def palette_options(self) -> list[PaletteOptionSpec]:
        return sorted(self._palette_options.values(), key=lambda s: (s.order, s.id))

    # -- sketch tools and canvas overlays (API 1.6) ----------------------------
    def register_sketch_tool(self, spec: SketchToolSpec) -> None:
        self._check_owner("Sketch tool", spec.tool_id, self._sketch_tools.get(spec.tool_id), spec.owner)
        self._sketch_tools[spec.tool_id] = spec
        self._notify()

    def sketch_tool(self, tool_id: str) -> SketchToolSpec:
        try:
            return self._sketch_tools[tool_id]
        except KeyError:
            raise RegistryError(f"Unknown sketch tool {tool_id!r}") from None

    def sketch_tool_for_command(self, command_id: str) -> SketchToolSpec | None:
        for spec in self._sketch_tools.values():
            if spec.command_id == command_id:
                return spec
        return None

    def sketch_tools(self) -> list[SketchToolSpec]:
        return list(self._sketch_tools.values())

    def register_canvas_overlay(self, spec: CanvasOverlaySpec) -> None:
        self._check_owner("Canvas overlay", spec.id, self._overlays.get(spec.id), spec.owner)
        self._overlays[spec.id] = spec
        self._notify()

    def canvas_overlays(self) -> list[CanvasOverlaySpec]:
        return sorted(self._overlays.values(), key=lambda s: (s.order, s.id))

    # -- file openers (API 1.11) --------------------------------------------
    def register_file_opener(self, spec: FileOpenerSpec) -> None:
        if not spec.patterns:
            raise ValueError(f"File opener {spec.id!r} names no file pattern")
        self._check_owner("File opener", spec.id, self._file_openers.get(spec.id), spec.owner)
        self._file_openers[spec.id] = spec
        self._notify()

    def file_openers(self) -> list[FileOpenerSpec]:
        return sorted(self._file_openers.values(), key=lambda s: s.id)

    def file_opener_for(self, path: str) -> FileOpenerSpec | None:
        return next((s for s in self.file_openers() if s.matches(path)), None)

    # -- ownership --------------------------------------------------------
    def unregister_owner(self, owner: str) -> None:
        self._features = {k: v for k, v in self._features.items() if v[1] != owner}
        self._owner_versions.pop(owner, None)
        for table in self._owned_tables():
            for key in [k for k, v in table.items() if v.owner == owner]:
                del table[key]
        self._panel_items = [i for i in self._panel_items if i.owner != owner]
        self._close_checks = [c for c in self._close_checks if c.owner != owner]
        self._file_openers = {k: v for k, v in self._file_openers.items() if v.owner != owner}
        self._engines = {kind: kept for kind, engines in self._engines.items() if (kept := {n: e for n, e in engines.items() if e[1] != owner})}
        for snap_id, builtin in list(self._snaps_beneath.items()):
            if builtin.owner == owner:
                del self._snaps_beneath[snap_id]
            elif snap_id not in self._snaps:  # the add-on that replaced it left: the built-in is back
                self._snaps[snap_id] = self._snaps_beneath.pop(snap_id)
        self._notify()

    def owners(self) -> set[str]:
        owners = {v[1] for v in self._features.values()}
        for table in self._owned_tables():
            owners |= {v.owner for v in table.values()}
        owners |= {i.owner for i in self._panel_items}
        owners |= {c.owner for c in self._close_checks}
        owners |= {o.owner for o in self._file_openers.values()}
        owners |= {engine[1] for engines in self._engines.values() for engine in engines.values()}
        return owners

    def _owned_tables(self) -> tuple[dict[str, Any], ...]:
        return (
            self._commands, self._workspaces, self._tabs, self._panels,
            self._regions, self._dialogs, self._decorations, self._marking_menu,
            self._sketch_tools, self._sketch_constraints, self._sketch_dimensions, self._sketch_entities, self._snaps, self._tool_subtypes, self._overlays, self._palette_options,
            self._command_aliases,
        )

    def clear(self) -> None:
        self._features.clear()
        self._owner_versions.clear()
        self._panel_items.clear()
        self._close_checks.clear()
        self._file_openers.clear()
        self._engines.clear()
        for table in self._owned_tables():
            table.clear()
        self._snaps_beneath.clear()
        self._notify()


def _is_builtin_snap(spec: SnapSpec) -> bool:
    """Whether a registration is one of the built-in finders (the core table's function under its own ID)."""
    from jjcad.core.sketch.snaps import BUILTIN_FINDERS

    return any(f.id == spec.id and f.finder is getattr(spec.finder, "finder", None) for f in BUILTIN_FINDERS)


registry = Registry()
