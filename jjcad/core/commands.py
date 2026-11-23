"""Undoable document edits (command pattern, rule 8).

Every change to a document goes through ``UndoStack.push`` so it can be
undone and redone. Each command regenerates the document after applying or
reverting itself.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any

from jjcad.core.document import Document, Feature, RegenError
from jjcad.core.errors import carry, code_of, coded, error_of
from jjcad.core.expressions import LENGTH, TEXT, TEXT_RULE, ExpressionError, Quantity, check_name, number_text, parse, pin_units, rename_in_expression, unit_kind
from jjcad.core.parameters import ModelParameter, evaluate_parameters, make_record, not_a_number, references_to
from jjcad.core.sketch.dimensions import check_value
from jjcad.core.units import Unit

log = logging.getLogger(__name__)


class Command(ABC):
    """One undoable step. ``do`` is all or nothing: one that raises leaves the document as it was, as the undo stack's
    way back and a redo tried again rely on (decision 203)."""

    label: str = "Edit"
    provisional: bool = False  # set on a step a command has set up to work in and not kept yet: a save leaves its feature out (F19)

    @abstractmethod
    def do(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...


class UndoStack:
    def __init__(self, limit: int = 200) -> None:
        self._undo: list[Command] = []
        self._redo: list[Command] = []
        self._cleared: tuple[Command, list[Command]] | None = None  # the last step pushed and the redo list its push cleared
        self.limit = limit
        self._holds = 0  # open transactions: while one holds the list, no step is dropped for the limit

    def push(self, command: Command) -> None:
        command.do()
        self._undo.append(command)
        self._trim()
        self._cleared = (command, list(self._redo))
        self._redo.clear()

    def _take_back(self, command: Command, keep: bool) -> None:
        """Undo the last step and take it off the list, to the redo list with ``keep``. A step whose undo fails stays
        (decision 203), so what it did must stand for the next try: it is done again, and the failure goes on to the
        caller. When that fails too the design fails with the step and without it, and ``do`` has left the step undone:
        it comes off, or the next try would undo what is not there and every step under it would be out of reach."""
        undone = False
        try:
            command.undo()
            undone = True
        except Exception:
            try:
                command.do()
            except Exception:  # noqa: BLE001 - the caller hears of the failure that started this
                log.exception("%s could not be put back after its undo failed", command.label)
                undone = True
            raise
        finally:
            if undone:
                self._undo.pop()
                if keep:
                    self._redo.append(command)

    def undo(self) -> Command | None:
        if not self._undo:
            return None
        command = self._undo[-1]
        self._take_back(command, keep=True)
        return command

    @property
    def last(self) -> Command | None:
        """The last step done, or None."""
        return self._undo[-1] if self._undo else None

    def withdraw(self, command: Command) -> bool:
        """Undo ``command`` and forget it, with no redo, when it is the last step done: a step a command set up to
        work in and then did not keep (Insert SVG's sketch on a picked plane, chunk 6 item X7); when it was undone
        already and is the next redo (Ctrl+Z while that command's dialog was open, X17, DX23), the redo goes. False
        otherwise. A step withdrawn was never made: the redo list its push cleared comes back with it (Insert DXF's
        and Insert SVG's display sketch, cancelled: a pending Ctrl+Y is still there, chunk 6b item F19)."""
        if self._redo and self._redo[-1] is command:
            self._redo.pop()
        elif not self._undo or self._undo[-1] is not command:
            return False
        else:
            self._take_back(command, keep=False)
        if self._cleared is not None and self._cleared[0] is command and not self._redo:
            self._redo = self._cleared[1]
        self._cleared = None
        return True

    # -- transactions (Phase 2.5 item E3a) -----------------------------------
    def _trim(self) -> None:
        """Drop the oldest steps past the limit, unless a transaction holds the list: a mark is a place in it, and a
        step dropped from under an open mark would move every place after it (a preview's change would stay)."""
        if not self._holds:
            del self._undo[: -self.limit]

    def hold(self) -> None:
        """A transaction opens: nothing is dropped for the limit until every ``hold`` has its ``release``."""
        self._holds += 1

    def release(self) -> None:
        """A transaction closes; when the last one has, the list is cut to its limit."""
        self._holds = max(0, self._holds - 1)
        self._trim()

    def mark(self) -> tuple[int, list[Command], tuple[Command, list[Command]] | None]:
        """A checkpoint: how many steps are done, the redo list and what the last push cleared, for ``rollback``
        and ``fold``."""
        return len(self._undo), list(self._redo), self._cleared

    def since(self, mark: tuple[int, list[Command], Any]) -> list[Command]:
        """The steps done since ``mark``, oldest first."""
        return self._undo[mark[0] :]

    def rollback(self, mark: tuple[int, list[Command], Any]) -> None:
        """Undo every step done since ``mark``, the last first, and drop each; the redo list and what the last push
        cleared are as they were at the mark, so nothing shows the steps were ever made. A step whose undo fails
        stays, with every step under it (``_take_back``), and the failure goes on to the caller."""
        while len(self._undo) > mark[0]:
            self._take_back(self._undo[-1], keep=False)
        self.reset(mark)

    def reset(self, mark: tuple[int, list[Command], Any]) -> None:
        """The redo list and what the last push cleared as they were at the mark, with no step undone (the steps since
        it are off the list already)."""
        self._redo = list(mark[1])
        self._cleared = mark[2]

    def fold(self, mark: tuple[int, list[Command], Any], label: str) -> Command | None:
        """The steps done since ``mark`` become one step named ``label`` (a ``Group``), so one Undo takes them all
        back; one step alone stays itself under the label a group would have had only when ``label`` is given and
        differs. None when nothing was done since the mark."""
        steps = self._undo[mark[0] :]
        if not steps:
            return None
        step: Command = steps[0] if len(steps) == 1 and (not label or steps[0].label == label) else Group(steps, label or steps[-1].label)
        del self._undo[mark[0] :]
        self._undo.append(step)
        self._cleared = (step, list(mark[1]))
        return step

    def provisional_steps(self) -> list[Command]:
        """The steps done that a command has set up to work in and not kept yet (``Command.provisional``)."""
        return [command for command in self._undo if command.provisional]

    def redo(self) -> Command | None:
        if not self._redo:
            return None
        command = self._redo[-1]
        command.do()
        self._redo.pop()
        self._undo.append(command)
        return command

    @property
    def depth(self) -> int:
        """How many steps are done and can be undone."""
        return len(self._undo)

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo_label(self) -> str | None:
        return self._undo[-1].label if self._undo else None

    def labels(self) -> tuple[list[str], list[str]]:
        """The undo and redo stacks' labels, oldest first (the hands-on probe and tests)."""
        return [c.label for c in self._undo], [c.label for c in self._redo]

    def redo_label(self) -> str | None:
        return self._redo[-1].label if self._redo else None

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
        self._cleared = None


class Group(Command):
    """Several steps as one (a transaction's, item E3a): undone last first, done again first first. All or nothing
    as every step is (decision 203). A ``do`` that fails part way undoes the steps already done, in reverse, and the
    failure goes on. An ``undo`` that fails part way does again the step whose undo failed (as the undo stack does
    for a lone step: a failed undo may have taken half of it back) and then the steps undone before it, so the group
    stands whole; the stack's own ``do`` after a failed undo then finds nothing left to do."""

    def __init__(self, steps: list[Command], label: str) -> None:
        self.steps = list(steps)
        self.label = label
        self._stands = False  # done again by its own failed undo: the stack's next ``do`` is already carried out

    def do(self) -> None:
        if self._stands:
            self._stands = False
            return
        done: list[Command] = []
        try:
            for step in self.steps:
                step.do()
                done.append(step)
        except Exception:
            self._put_back(reversed(done), forward=False)
            raise

    def undo(self) -> None:
        undone: list[Command] = []
        try:
            for step in reversed(self.steps):
                step.undo()
                undone.append(step)
        except Exception:
            failed = self.steps[len(self.steps) - len(undone) - 1]
            self._stands = self._put_back([failed, *reversed(undone)], forward=True)
            raise

    def _put_back(self, steps: Any, forward: bool) -> bool:
        """Do (or undo) ``steps`` to mend a run that failed part way; False when one of them fails too."""
        for step in steps:
            try:
                step.do() if forward else step.undo()
            except Exception:  # noqa: BLE001 - the caller hears of the failure that started this
                log.exception("%s could not be put back after %s failed part way", step.label, self.label)
                return False
        return True


# ---------------------------------------------------------------------------
# Document commands
# ---------------------------------------------------------------------------


class AddFeature(Command):
    def __init__(self, document: Document, feature: Feature, index: int | None = None) -> None:
        self.document = document
        self.feature = feature
        self.index = index
        self.label = f"Add {feature.name}"

    def do(self) -> None:
        self.document.add_feature(self.feature, self.index)
        try:
            self.document.regenerate()
        except Exception:
            _put_back(self.document, lambda: self.document.remove_feature(self.feature))
            raise

    def undo(self) -> None:
        self.index = self.document.remove_feature(self.feature)
        self.document.regenerate()


class AddFeatures(Command):
    """Several features added as one undo step (Insert DXF's One Sketch per Layer, chunk 6 item X4)."""

    def __init__(self, document: Document, features: list[Feature], label: str) -> None:
        self.document = document
        self.features = list(features)
        self.label = label

    def do(self) -> None:
        added: list[Feature] = []
        try:
            for feature in self.features:
                self.document.add_feature(feature)
                added.append(feature)
            self.document.regenerate()
        except Exception:

            def restore() -> None:
                for feature in reversed(added):
                    self.document.remove_feature(feature)

            _put_back(self.document, restore)
            raise

    def undo(self) -> None:
        for feature in reversed(self.features):
            self.document.remove_feature(feature)
        self.document.regenerate()


class RemoveFeature(Command):
    def __init__(self, document: Document, feature: Feature) -> None:
        self.document = document
        self.feature = feature
        self.index = 0
        self.label = f"Remove {feature.name}"

    def do(self) -> None:
        self.index = self.document.remove_feature(self.feature)
        try:
            self.document.regenerate()
        except RegenError:
            _put_back(self.document, lambda: self.document.add_feature(self.feature, self.index))
            raise

    def undo(self) -> None:
        self.document.add_feature(self.feature, self.index)
        self.document.regenerate()


class SetParameter(Command):
    """Set (or create) a named document parameter to a value in database units,
    millimetres, degrees or a plain number by what the row measures (the Phase 0
    path; ``SetParameterExpression`` takes text)."""

    def __init__(self, document: Document, name: str, value: float) -> None:
        self.document = document
        self.name = name
        self.value = float(value)
        self.old: dict[str, Any] | None = None
        self.label = f"Set {name}"

    def do(self) -> None:
        doc = self.document
        old = doc.parameters.get(self.name)
        self.old = dict(old) if old is not None else None
        table = doc.parameters.copy()
        before = sketch_failures(doc)
        doc.parameters[self.name] = self.value
        _regenerate_or_refuse(doc, f"{self.name} cannot be {number_text(self.value)}", lambda: _set_table(doc, table), before)

    def undo(self) -> None:
        if self.old is None:
            del self.document.parameters[self.name]
        else:
            self.document.parameters[self.name] = self.old
        self.document.regenerate()


def _put_back(document: Document, restore: Callable[[], Any]) -> None:
    """A failed edit's change undone by ``restore`` and the document regenerated; a design that failed before the edit
    fails as it did, and the failure that brought us here is the one the caller hears of (S22)."""
    restore()
    try:
        document.regenerate()
    except RegenError:
        pass


def _set_table(document: Document, table: dict[str, dict[str, Any]]) -> None:
    """The user parameters as ``table`` holds them, each row in its place."""
    document.parameters.clear()
    document.parameters.update(table)


def _regenerate_or_refuse(document: Document, what: str, restore: Callable[[], None], before: dict[str, str] | None = None, gone: str = "", reader: str = "") -> None:
    """Regenerate after a parameter edit. A failure comes here, not before: a feature reads a parameter by name, which no
    check sees (decision 203). The edit is then put back by ``restore`` and refused in words, as is one that leaves a sketch
    unsolvable that solved before (``before``, ``sketch_failures``). A feature that found the parameter ``gone`` missing is
    named by ``reader``. A design that failed before the edit fails as it did, so an edit nothing to do with the failure
    is refused too: the regeneration cannot tell the two apart, and the words name what fails (S22). A placeholder or a
    waiting feature that names ``gone`` refuses it before the regeneration, which does not run them (item E12)."""
    readers = document.unbuilt_readers(gone) if gone else []
    if readers:
        _put_back(document, restore)
        raise coded(ExpressionError(f"{what}: {reader.format(feature=', '.join(readers))}"), "feature.parameter.unknown", params=[gone], ids=readers)
    try:
        document.regenerate()
        if before is not None:
            _check_sketches(document, before, what)
    except (ExpressionError, RegenError) as exc:
        _put_back(document, restore)
        if isinstance(exc, ExpressionError):
            raise carry(ExpressionError(str(exc)), exc) from None
        fault = error_of(exc)
        if gone and fault.code == "feature.parameter.unknown" and gone in fault.params:
            raise carry(ExpressionError(f"{what}: {reader.format(feature=exc.feature.name)}"), exc) from None
        raise carry(ExpressionError(f"{what}: {exc}"), exc) from None  # the feature's code and what is at fault stay with the refusal


def _new_errors(document: Document, trial: dict[str, dict[str, Any]], name: str) -> str | None:
    """Evaluate ``trial`` in place of the document's parameters; the error
    this change would cause (its own name first), or None."""
    _values, errors = evaluate_parameters(trial, document.model_parameters(), document.display_unit)
    if name in errors:
        return errors[name]
    for other, message in errors.items():
        if other not in document.parameter_errors:
            return message
    return None


class SetParameterExpression(Command):
    """Set (or create) a user parameter from text: a value, a unit, an
    expression over other parameters and dimensions (reference 10.4). A
    new one starts in the document's unit (backlog row P36; Autodesk's
    ``UserParameters.add``: "the current default units specified for the
    current document"). Refused, before anything changes, for a bad name,
    an expression that does not read, an unknown name, a cycle or a unit
    mismatch."""

    def __init__(self, document: Document, name: str, expr: str, unit: str | None = None, comment: str | None = None) -> None:
        self.document = document
        self.name = name
        self.expr = str(expr).strip()
        self.unit = unit
        self.comment = comment
        self.old: dict[str, Any] | None = None
        self.label = f"Set {name}"

    def do(self) -> None:
        doc = self.document
        old = doc.parameters.get(self.name)
        self.old = dict(old) if old is not None else None
        if old is None:
            check_name(self.name)
            if self.name in {m.name for m in doc.model_parameters()} | doc.dimension_ids():  # a renamed dimension keeps its d-number
                raise ExpressionError(f"A parameter named {self.name} already exists (it is a dimension)")
        unit = self.unit if self.unit is not None else (old["unit"] if old else doc.display_unit.value)
        start: Any = "" if unit == TEXT else 0.0
        if old is not None and (old["unit"] == TEXT) == (unit == TEXT):  # a Text parameter's value is its text, a number's a number
            start = old["value"]
        record = make_record(self.expr, start, unit, self.comment if self.comment is not None else (old["comment"] if old else ""))
        try:
            parse(self.expr)
        except ExpressionError:
            if unit == TEXT:
                raise ExpressionError(TEXT_RULE) from None
            raise
        trial = doc.parameters.copy()
        trial[self.name] = record
        error = _new_errors(doc, trial, self.name)
        if error:
            raise carry(ExpressionError(error), error)
        before = sketch_failures(doc)
        table = doc.parameters.copy()
        doc.parameters[self.name] = record
        _regenerate_or_refuse(doc, f"{self.name} cannot be {self.expr}", lambda: _set_table(doc, table), before)

    def undo(self) -> None:
        if self.old is None:
            del self.document.parameters[self.name]
        else:
            self.document.parameters[self.name] = self.old
        self.document.regenerate()


def sketch_failures(document: Document) -> dict[str, str]:
    """The sketches whose last regeneration could not be solved, with the reason."""
    out: dict[str, str] = {}
    for name, result in document.sketches.items():
        report = getattr(result, "report", None)
        if report is not None and report.status in ("failed", "degenerate"):
            out[name] = report.message or report.label(name)
    return out


def _check_sketches(document: Document, before: dict[str, str], what: str) -> None:
    """A parameter change that leaves a sketch unsolvable (that solved before) is refused, as is one that would turn a
    sketch over (item E10: the sketch's solve found the new values on its mirror side only)."""
    after = sketch_failures(document)
    for name, message in after.items():
        if name not in before:
            if getattr(getattr(document.sketches.get(name), "report", None), "flipped", False):
                raise coded(ExpressionError(f"{what}: the new value would flip {name} over"), "sketch.dimension.flips")
            if code_of(message) == "sketch.reach":  # a value that would put a place or a size past the reach (item E25)
                raise coded(ExpressionError(f"{what}: {message}"), "sketch.reach")
            raise ExpressionError(f"{what}: {name} cannot be solved with it: {message}")


class SetModelParameterExpression(Command):
    """Give a sketch dimension a new expression or comment from the
    Parameters table (reference 10.5), with no sketch open or with one
    open: the feature's params change and the document regenerates. Refused
    before anything changes for a driven dimension, an expression that
    does not read, an unknown name, a cycle or a unit mismatch, and after
    the regeneration when it fails or the sketch cannot be solved with the
    value, the dimension put back."""

    def __init__(self, document: Document, name: str, expr: str | None = None, comment: str | None = None) -> None:
        self.document = document
        self.name = name
        self.expr = str(expr).strip() if expr is not None else None
        self.comment = comment
        self.old: ModelParameter | None = None
        self.label = f"Set {name}"

    def _owner(self) -> tuple[Feature, ModelParameter]:
        for m in self.document.model_parameters():
            if m.name == self.name:
                feature = next(f for f in self.document.features if f.name == m.feature)
                return feature, m
        raise ExpressionError(f"There is no dimension named {self.name}")

    def do(self) -> None:
        doc = self.document
        feature, current = self._owner()
        self.old = current
        if self.expr is not None:
            if current.driven:
                raise ExpressionError(f"{self.name} is a driven dimension and shows the measured value; Toggle Driving in the sketch to set it")
            if not self.expr:
                raise ExpressionError("Type a value or an expression")
            parse(self.expr)
            trial = [ModelParameter(m.name, self.expr if m.name == self.name else m.expr, m.value, m.unit, m.driven, m.feature, m.comment) for m in doc.model_parameters()]
            _values, errors = evaluate_parameters(doc.parameters, trial, doc.display_unit)
            if self.name in errors:
                raise carry(ExpressionError(errors[self.name]), errors[self.name])
            for other, message in errors.items():
                if other not in doc.parameter_errors:
                    raise carry(ExpressionError(message), message)
            new_value = _values[self.name]
            try:
                check_value(current_type(feature, self.name), new_value)
            except ValueError as exc:  # the sketch's own error type, as the API's
                raise ExpressionError(str(exc)) from None
        before = sketch_failures(doc)
        feature.set_model_parameter(self.name, expr=self.expr, comment=self.comment)
        what = f"{self.name} cannot be {self.expr}" if self.expr is not None else f"{self.name}'s comment cannot be changed"
        _regenerate_or_refuse(doc, what, lambda: feature.set_model_parameter(self.name, value=current.value, expr=current.expr, comment=current.comment), before)

    def undo(self) -> None:
        assert self.old is not None
        feature, _current = self._owner()
        feature.set_model_parameter(self.name, value=self.old.value, expr=self.old.expr, comment=self.old.comment)
        self.document.regenerate()


def current_type(feature: Feature, name: str) -> str:
    """The dimension type behind a model parameter (for the value rule), ``distance`` when unknown."""
    for d in feature.params.get("dimensions", []):
        if d.get("id") == name:
            return str(d.get("type", "distance"))
    return "distance"


class RenameParameter(Command):
    """Rename a user parameter or a model parameter (a sketch dimension: its
    name changes, its ID stays, chunk 4 item 14); every expression that
    uses it follows (reference 10.5). A name already used by a parameter
    or a dimension, or one that cannot be used in an expression, is
    refused in plain English before anything changes, and one a feature
    reading the old name cannot take after the regeneration, all of it put
    back."""

    def __init__(self, document: Document, old_name: str, new_name: str) -> None:
        self.document = document
        self.old_name = old_name
        self.new_name = new_name.strip()
        self.rewritten: list[tuple[str, str, str]] = []  # (feature name or "", parameter name, old expression)
        self.label = f"Rename {old_name} to {self.new_name}"

    def do(self) -> None:
        doc = self.document
        table = doc.parameters.copy()
        params = [(feature, feature.params) for feature in doc.features]  # a dimension's edit replaces a feature's params, never writes into them

        def restore() -> None:
            _set_table(doc, table)
            for feature, held in params:
                feature.params = held

        self._rewrite(self.old_name, self.new_name, check=True)
        what = f"{self.old_name} cannot be renamed to {self.new_name}"
        _regenerate_or_refuse(doc, what, restore, gone=self.old_name, reader="{feature} reads it by that name")

    def undo(self) -> None:
        self._rewrite(self.new_name, self.old_name, check=False)
        self.document.regenerate()

    def _rewrite(self, old: str, new: str, check: bool) -> None:
        doc = self.document
        model = next((m for m in doc.model_parameters() if m.name == old), None)
        if old not in doc.parameters and model is None:
            raise ExpressionError(f"There is no parameter named {old}")
        if check:
            check_name(new)
            if new in doc.parameter_names():
                raise ExpressionError(f"A parameter named {new} already exists")
            if new in doc.dimension_ids() and (model is None or new != model.dimension_id):
                raise ExpressionError(f"{new} belongs to another dimension; choose another name")
        for name, record in doc.parameters.items():
            if name != old:
                record["expr"] = rename_in_expression(record["expr"], old, new)
        by_feature = {f.name: f for f in doc.features}
        for m in doc.model_parameters():
            if not m.driven and m.name != old:
                rewritten = rename_in_expression(m.expr, old, new)
                if rewritten != m.expr:
                    by_feature[m.feature].set_model_parameter(m.name, expr=rewritten)
        if model is None:
            doc.parameters[new] = doc.parameters.pop(old)
        else:
            by_feature[model.feature].set_model_parameter(old, new_name=new)


class DeleteParameter(Command):
    """Delete a user parameter; refused while any expression or feature uses it."""

    def __init__(self, document: Document, name: str) -> None:
        self.document = document
        self.name = name
        self.old: dict[str, Any] | None = None
        self.label = f"Delete {name}"

    def do(self) -> None:
        doc = self.document
        if self.name not in doc.parameters:
            raise ExpressionError(f"There is no parameter named {self.name}")
        users = references_to(self.name, doc.parameters, doc.model_parameters())
        if users:
            raise ExpressionError(f"{self.name} cannot be deleted: it is used by {', '.join(users)}")
        self.old = dict(doc.parameters[self.name])
        table = doc.parameters.copy()
        del doc.parameters[self.name]
        _regenerate_or_refuse(doc, f"{self.name} cannot be deleted", lambda: _set_table(doc, table), gone=self.name, reader="it is used by {feature}")

    def undo(self) -> None:
        assert self.old is not None
        self.document.parameters[self.name] = self.old
        self.document.regenerate()


class SetFeatureParams(Command):
    def __init__(self, document: Document, feature: Feature, params: dict[str, Any]) -> None:
        self.document = document
        self.feature = feature
        self.new = dict(params)
        self.old = dict(feature.params)
        self.label = f"Edit {feature.name}"

    def do(self) -> None:
        held = self.feature.params
        self.feature.params = {**held, **self.new}
        try:
            self.document.regenerate()
        except RegenError:
            _put_back(self.document, lambda: setattr(self.feature, "params", held))
            raise

    def undo(self) -> None:
        self.feature.params = dict(self.old)
        self.document.regenerate()


class SetDocumentUnit(Command):
    """Change Active Units (chunk 6 item X2, backlog P23; Fusion's Browser > Document Settings > Units): the
    document's display unit, which every length on screen is shown in and a plain number typed later is read in.
    The model does not change: before the switch every user parameter's and driving dimension's expression has the
    old unit written after each plain number it reads in the document unit (``pin_units``), so ``25`` typed in
    millimetres becomes ``25 mm`` and stays 25 mm in inches; an expression that does not read one is left as typed.
    Undo puts the expressions and the unit back."""

    def __init__(self, document: Document, unit: Unit) -> None:
        self.document = document
        self.new = Unit(unit)
        self.old = document.display_unit
        self.old_user: dict[str, dict[str, Any]] = {}
        self.old_features: dict[str, dict[str, Any]] = {}
        self.label = f"Change Active Units to {self.new.value}"

    def do(self) -> None:
        document = self.document
        self.old = document.display_unit
        self.old_user = {name: dict(record) for name, record in document.parameters.items()}
        self.old_features = {f.name: f.params for f in document.features}
        if self.new is not self.old:
            model = document.model_parameters()
            values, _errors = evaluate_parameters(document.parameters, model, self.old)
            units = {name: unit_kind(record.get("unit", LENGTH)) for name, record in document.parameters.items()} | {m.name: m.unit for m in model}

            def lookup(name: str) -> Quantity:
                if units[name] == TEXT:
                    raise ExpressionError(not_a_number(name))
                return Quantity(values[name], units[name])

            def pinned(expr: str, unit: str) -> str:
                try:
                    return pin_units(expr, lookup, self.old, length=unit == LENGTH)
                except ExpressionError:
                    return expr  # it does not evaluate now; it keeps its text and its error
            for name, record in document.parameters.items():
                if units[name] != TEXT:  # text holds no number to pin
                    record["expr"] = pinned(str(record["expr"]), units[name])
            by_feature = {f.name: f for f in document.features}
            for m in model:
                if not m.driven:
                    expr = pinned(m.expr, m.unit)
                    if expr != m.expr:
                        by_feature[m.feature].set_model_parameter(m.name, expr=expr)
        document.display_unit = self.new
        try:
            document.regenerate()
        except Exception:
            self.undo()  # nothing half done: the expressions and the unit as they were
            raise

    def undo(self) -> None:
        document = self.document
        for name, record in self.old_user.items():
            if name in document.parameters:
                document.parameters[name] = dict(record)
        for feature in document.features:
            if feature.name in self.old_features:
                feature.params = self.old_features[feature.name]
        document.display_unit = self.old
        document.regenerate()


class SetSuppressed(Command):
    def __init__(self, document: Document, feature: Feature, suppressed: bool) -> None:
        self.document = document
        self.feature = feature
        self.new = suppressed
        self.old = feature.suppressed
        self.label = ("Suppress " if suppressed else "Unsuppress ") + feature.name

    def do(self) -> None:
        self.feature.suppressed = self.new
        try:
            self.document.regenerate()
        except RegenError:
            _put_back(self.document, lambda: setattr(self.feature, "suppressed", self.old))
            raise

    def undo(self) -> None:
        self.feature.suppressed = self.old
        self.document.regenerate()
