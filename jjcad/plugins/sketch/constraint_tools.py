"""The Constraints panel's tools as one canvas interaction (reference 9.1,
9.2, 14.10, 14.11; API 1.6 sketch tool, API 1.7 constraint spec).

Click the tool, pick entity 1, pick entity 2 (Symmetry: then the axis);
the picks show in the selection colour while the tool collects them, the
constraint is written and the tool stays active for the next pair until
Esc (U24). No constraint tool has a key. A tool started with a valid
selection already made applies it at once (pre-select then click, as in
Fusion); Fix on a selection of several items fixes them all in one commit
(a box round everything, then Fix, chunk 2 hands-on step 8). Each pick only accepts the kinds the spec lists for that step: a
Parallel pick near a line's end takes the line, not the end. Equal and
Concentric and Collinear keep the first pick and pair every further pick
with it (``repeats_with_first``).

Refusals come from ``SketchEditor.add_constraint``: a conflicting or
collapsing constraint is refused with a message naming the constraints
involved; one that is already satisfied is refused with "Already
satisfied by the existing constraints (<the ones that already set it>),
so nothing was added" (the approved wording, chunk 2, with the names
since Phase 2.5 item E9).
"""

from __future__ import annotations

import math
from typing import Any

from jjcad.core.errors import worded_error
from jjcad.core.sketch.badges import tool_pictogram
from jjcad.core.sketch.constraints import ConstraintSpec, kind_of
from jjcad.core.sketch.hittest import PICK_PIXELS, pick_kinds
from jjcad.plugins.sketch.tools import CLICK_SLOP, SketchTool


class ConstraintTool(SketchTool):
    def __init__(self, session: Any, editor, spec: ConstraintSpec) -> None:
        super().__init__(session, editor)
        self.spec = spec
        self.tool_id = f"constraint.{spec.type}"
        self.label = spec.label
        self.picks: list[str] = []
        self.first_keeps = False
        preselected = [i for i in editor.selection if kind_of(editor.sketch, i) is not None]
        if spec.type == "fix" and len(preselected) > 1:
            # Fix on a selection of several items (a box round everything): all of them, one commit
            self._operate(preselected)
            editor.set_selection([])
        elif preselected and spec.refs_for(editor.sketch, preselected) is not None:
            self.picks = preselected
            self._apply()
        else:
            editor.set_selection([])

    def _operate(self, picks: list[str]) -> None:
        """The picks handed to the constraint's typed operation (Phase 2.5 item E5c), one execute and one undo step;
        what it said of the constraint: a refusal goes with the tool, a note on one added stays (U88, decision 57). On a
        piece past the bound it is judged by the piece's own count in a worker first (item E14, decision 481), and the
        operation runs once the answer comes."""
        from jjcad.plugins.sketch.judging import run_judged

        params = {"refs": list(picks)}
        waited = [False]
        if not run_judged(self.session, self.spec_command, params, lambda: self._invoke(params, later=waited[0])):
            waited[0] = True

    def _invoke(self, params: dict[str, Any], later: bool = False) -> None:
        """``later``: once a check's answer came, when the tool may have ended meanwhile and its words outlive it."""
        from jjcad.core.execute import CommandRefused

        try:
            result = self.session.invoke(self.spec_command, params)
        except CommandRefused as exc:
            words = worded_error(exc.error)
            self.say(words) if not later or self.editor.tool is self else self.tell(words)
            return
        message = result.get("message", "") if isinstance(result, dict) else ""
        if message:
            self.tell(message)

    @property
    def spec_command(self) -> str:
        """The command the constraint is registered under (``register_sketch_constraint``)."""
        return self.session.registry.sketch_constraint(self.spec.type).command_id

    # -- picking -----------------------------------------------------------------------------
    def _accepted_now(self) -> tuple[str, ...]:
        step = min(len(self.picks), self.spec.picks - 1)
        return self.spec.steps[step]

    def _pick(self, event) -> str | None:
        return pick_kinds(self.editor.sketch, event.xy, self.project, self._accepted_now(), PICK_PIXELS, near=self.editor.nearby())

    def move(self, event) -> bool:
        super().move(event)
        self.editor.set_hover(self._pick(event))
        self.changed()  # the pictogram follows the cursor
        return True

    def release(self, event) -> bool:
        if self.press_pos is None or math.dist(self.press_pos, event.xy) > CLICK_SLOP:
            self.press_pos = None
            return True
        self.press_pos = None
        item = self._pick(event)
        if item is None or item in self.picks:
            return True
        self.picks.append(item)
        self.editor.set_selection(list(self.picks))
        if len(self.picks) == self.spec.picks or (len(self.picks) >= self.spec.fewest and self.spec.refs_for(self.editor.sketch, self.picks) is not None):
            self._apply()
        return True

    def right_press(self, event) -> bool:
        return True

    def _apply(self) -> None:
        sketch = self.editor.sketch
        refs = self.spec.refs_for(sketch, self.picks)
        if refs is None:
            kinds = ", ".join(k or "?" for k in (kind_of(sketch, i) for i in self.picks))
            explained = self.spec.explain(sketch, self.picks) if self.spec.explain is not None and len(self.picks) == self.spec.picks else ""
            self.say(explained or f"{self.spec.label} does not apply to {kinds}; pick again")
            self.picks = []
            self.editor.set_selection([])
            return
        self._operate(self.picks)
        if self.spec.repeats_with_first:
            self.picks = [self.picks[0]]
            self.editor.set_selection(list(self.picks))
        else:
            self.picks = []
            self.editor.set_selection([])

    def cancel(self) -> None:
        self.picks = []
        self.editor.set_selection([])
        self.editor.set_hover(None)
        super().cancel()

    def accept(self) -> None:
        self.cancel()

    def preview_items(self) -> list[tuple]:
        """The tool's pictogram beside the cursor while it runs (reference 9.1: "cursor shows the tool's pictogram")."""
        name = tool_pictogram(self.spec.type)
        if not name or self.cursor_raw is None:
            return []
        return [("glyph", name, False, self.cursor_xy)]


def constraint_tool_factory(spec: ConstraintSpec):
    def factory(session, editor):
        return ConstraintTool(session, editor, spec)

    factory.__name__ = f"constraint_{spec.type}"
    return factory
