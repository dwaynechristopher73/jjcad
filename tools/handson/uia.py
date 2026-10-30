"""Read-only UI Automation for the hands-on scripts (Phase 2 chunk 6 item T3, ``docs/specs/phase-2-chunk-6.md``): a Qt
control found by its objectName and read (its rectangle, Name, value, checked state). Nothing here sends input: every
click and key stays pyautogui through ``driver.guard_input`` at the found control's rectangle (KB B10), and this module
imports no input module, which ``tests/unit/test_handson_report.py`` holds.

What spike T3a measured (``tools/spikes/uia_names.py``, S38): Qt 6.12 gives every widget an AutomationId of its
objectName chain from ``QApplication`` down (``QApplication.MainWindow.StatusBar.status:sketch``; an unnamed widget
adds its class name) and a Name from its text (a form field's from its row label). A selector is a CheckBox whose
toggle state is its pressed state; a field's value is its text and a combo box's its current item; a command-search
row is a TreeItem named by its text. A cached walk of the main window takes about 40 ms and one find about 10 ms (a
native file dialog about 60). The objects come from ``UIAutomationCore.dll`` through comtypes, the layer pywinauto's
UIA backend is built on: importing any pywinauto module loads ``pywinauto.mouse`` and ``pywinauto.keyboard``.
"""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from dataclasses import dataclass

# UI Automation property ids (UIAutomationClient.h)
BOUNDS, CONTROL_TYPE, NAME, AUTOMATION_ID, CLASS_NAME, OFFSCREEN, VALUE, TOGGLE = 30001, 30003, 30005, 30011, 30012, 30022, 30045, 30086
SUBTREE, DESCENDANTS = 7, 4  # TreeScope_Subtree, TreeScope_Descendants
MATCH_SUBSTRING = 2  # PropertyConditionFlags_MatchSubstring (Windows 10 1809 and later)
TYPES = {
    50000: "Button", 50002: "CheckBox", 50003: "ComboBox", 50004: "Edit", 50006: "Image", 50007: "ListItem", 50008: "List",
    50009: "Menu", 50011: "MenuItem", 50013: "RadioButton", 50017: "StatusBar", 50018: "Tab", 50019: "TabItem", 50020: "Text",
    50021: "ToolBar", 50023: "Tree", 50024: "TreeItem", 50025: "Custom", 50026: "Group", 50030: "Document", 50032: "Window",
    50033: "Pane", 50037: "TitleBar",
}  # fmt: skip


@dataclass(frozen=True)
class Control:
    """One control as UI Automation reports it; ``rect`` is (x, y, width, height) in screen pixels."""

    type: str
    name: str
    automation_id: str
    rect: tuple[int, int, int, int]
    value: str
    toggle: int | None
    cls: str = ""
    offscreen: bool = False

    @property
    def checked(self) -> bool | None:
        """A check box's or a selector's pressed state; None for a control with no such state."""
        return self.toggle == 1 if self.type in ("CheckBox", "RadioButton") and self.toggle in (0, 1) else None

    @property
    def text(self) -> str:
        """What the control shows as text: an edit's or a combo box's value, else its Name."""
        return self.value if self.type in ("Edit", "ComboBox") else self.name

    @property
    def centre(self) -> tuple[int, int]:
        x, y, w, h = self.rect
        return x + w // 2, y + h // 2


def named(automation_id: str, name: str) -> bool:
    """The control's own objectName is ``name``: the chain ends with it (objectNames may hold dots, ``cmd:sketch.line``)."""
    return automation_id == name or automation_id.endswith("." + name)


def inside(automation_id: str, scope: str) -> bool:
    """The control lies inside the widget named ``scope`` (``dock:command_dialogs``), or is it."""
    return automation_id.startswith(scope + ".") or ("." + scope + ".") in automation_id or named(automation_id, scope)


def top_windows(pid: int) -> list[int]:
    """The visible top-level windows of process ``pid`` (the main window, a popup menu, a message box, a file dialog)."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    found: list[int] = []
    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def visit(hwnd, _lparam):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(hwnd):
            found.append(int(hwnd))
        return True

    user32.EnumWindows(proc(visit), 0)
    return found


class Uia:
    """The controls of one process's windows, read through UI Automation."""

    def __init__(self, pid: int) -> None:
        import comtypes.client

        comtypes.client.GetModule("UIAutomationCore.dll")
        from comtypes.gen import UIAutomationClient as client

        self.pid = pid
        self.automation = comtypes.client.CreateObject(client.CUIAutomation, interface=client.IUIAutomation)
        self.request = self.automation.CreateCacheRequest()
        for prop in (BOUNDS, CONTROL_TYPE, NAME, AUTOMATION_ID, CLASS_NAME, OFFSCREEN, VALUE, TOGGLE):
            self.request.AddProperty(prop)

    @staticmethod
    def _control(element) -> Control:
        def get(prop):
            try:
                return element.GetCachedPropertyValue(prop)
            except Exception:  # noqa: BLE001 - a property the control does not support
                return None

        rect = get(BOUNDS) or (0, 0, 0, 0)
        toggle = get(TOGGLE)
        return Control(
            type=TYPES.get(get(CONTROL_TYPE), str(get(CONTROL_TYPE))),
            name=get(NAME) or "",
            automation_id=get(AUTOMATION_ID) or "",
            rect=tuple(int(v) for v in rect[:4]),
            value=get(VALUE) or "",
            toggle=toggle if isinstance(toggle, int) else None,
            cls=get(CLASS_NAME) or "",
            offscreen=bool(get(OFFSCREEN)),
        )

    def _scope(self, tops: list, within: str):
        """The element of the widget named ``within`` (``dock:command_dialogs``), found by UI Automation's own search
        for an AutomationId holding ``.within``, under the main window first: a popup menu's window holds thousands of
        elements, and walking them in Python took a second (T3's first review, finding 9). None if it is nowhere."""
        condition = self.automation.CreatePropertyConditionEx(AUTOMATION_ID, "." + within, MATCH_SUBSTRING)
        mains = sorted(tops, key=lambda t: not self._control(t).automation_id.endswith("MainWindow"))
        for top in mains:
            try:
                element = top.FindFirstBuildCache(DESCENDANTS, condition, self.request)
                if element and named(self._control(element).automation_id, within):
                    return element
            except Exception:  # noqa: BLE001 - a box or a menu that closed during the search (T3's second review, finding 8)
                continue
        return None

    def controls(self, within: str | None = None) -> list[Control]:
        """Every control of the process's windows (each once), or of the widget named ``within`` and what it holds: a
        top-level window of that name (a popup menu, a message box) or a widget inside one, searched from its own
        element, so a scoped search never walks the other windows (none found: no controls)."""
        tops = []
        for hwnd in top_windows(self.pid):
            try:
                tops.append(self.automation.ElementFromHandleBuildCache(hwnd, self.request))
            except Exception:  # noqa: BLE001 - a window that closed between the listing and the read
                continue
        if within:
            own = [t for t in tops if named(self._control(t).automation_id, within)]
            if not own:
                scope = self._scope(tops, within)
                own = [scope] if scope is not None else []
            tops = own
        seen, out = set(), []
        for top in tops:
            try:
                found = top.FindAllBuildCache(SUBTREE, self.automation.CreateTrueCondition(), self.request)
            except Exception:  # noqa: BLE001 - a window that closed during the walk (T3's second review, finding 8)
                continue
            for i in range(found.Length):
                control = self._control(found.GetElement(i))
                key = (control.automation_id, control.rect, control.name)
                if key not in seen:
                    seen.add(key)
                    out.append(control)
        return out

    def all(self, name: str, within: str | None = None) -> list[Control]:
        """Every control whose objectName is ``name`` (a list's rows share their list's), inside ``within`` if given."""
        return [c for c in self.controls(within) if named(c.automation_id, name) and (within is None or inside(c.automation_id, within))]

    def find(self, name: str, within: str | None = None, text: str | None = None) -> Control | None:
        """The first control named ``name`` (inside ``within``; showing ``text``, when given) that is on the screen."""
        for control in self.all(name, within):
            if not control.offscreen and control.rect[2] > 0 and (text is None or control.text == text):
                return control
        return None

    def wait(self, name: str, within: str | None = None, text: str | None = None, timeout: float = 3.0, poll: float = 0.1) -> Control | None:
        """``find``, tried until ``timeout`` seconds pass; None if it never appears."""
        deadline = time.monotonic() + timeout
        while True:
            control = self.find(name, within, text)
            if control is not None or time.monotonic() >= deadline:
                return control
            time.sleep(poll)
