from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from PyQt6.QtCore import QObject, QTimer, pyqtSignal


@dataclass(slots=True)
class FocusTarget:
    hwnd: int
    process_id: int
    window_title: str
    control_type: str
    automation_id: str
    name: str
    bounding_rect: tuple[int, int, int, int]
    is_text_input: bool


class FocusDetector(QObject):
    focus_changed = pyqtSignal(object)

    def __init__(self, poll_interval_ms: int = 75, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._timer = QTimer(self)
        self._timer.setInterval(poll_interval_ms)
        self._timer.timeout.connect(self._poll)
        self._current_signature: tuple[int, str, str] | None = None
        self._last_target: FocusTarget | None = None

    def start(self) -> None:
        self._timer.start()
        self._poll()

    def stop(self) -> None:
        self._timer.stop()

    def current_target(self) -> FocusTarget | None:
        return self._last_target

    def _poll(self) -> None:
        target = self._resolve_focus_target()
        signature = None if target is None else (target.hwnd, target.control_type, target.name)
        if signature != self._current_signature:
            self._current_signature = signature
            self._last_target = target
            self.focus_changed.emit(target)

    def _resolve_focus_target(self) -> FocusTarget | None:
        try:
            import win32gui
            import win32process
        except Exception:
            return None

        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return None

        window_title = win32gui.GetWindowText(hwnd) or ""
        process_id = 0
        _, process_id = win32process.GetWindowThreadProcessId(hwnd)

        try:
            from comtypes.client import CreateObject
        except Exception:
            return self._fallback_target(hwnd, process_id, window_title)

        try:
            automation = CreateObject("UIAutomationClient.CUIAutomation")
            element = automation.GetFocusedElement()
            if element is None:
                return self._fallback_target(hwnd, process_id, window_title)

            control_type_id = int(getattr(element, "CurrentControlType", 0) or 0)
            control_type = self._control_type_name(control_type_id)
            name = str(getattr(element, "CurrentName", "") or "")
            automation_id = str(getattr(element, "CurrentAutomationId", "") or "")
            bounding_rect = self._read_rect(element)
            is_text_input = self._is_text_control(control_type_id, control_type, name)
            if not is_text_input:
                return None
            return FocusTarget(
                hwnd=hwnd,
                process_id=process_id,
                window_title=window_title,
                control_type=control_type,
                automation_id=automation_id,
                name=name,
                bounding_rect=bounding_rect,
                is_text_input=True,
            )
        except Exception:
            return self._fallback_target(hwnd, process_id, window_title)

    def _fallback_target(self, hwnd: int, process_id: int, window_title: str) -> FocusTarget | None:
        control_type = "Window"
        is_text_input = bool(window_title)
        if not is_text_input:
            return None
        return FocusTarget(
            hwnd=hwnd,
            process_id=process_id,
            window_title=window_title,
            control_type=control_type,
            automation_id="",
            name=window_title,
            bounding_rect=(0, 0, 0, 0),
            is_text_input=True,
        )

    def _read_rect(self, element: object) -> tuple[int, int, int, int]:
        rect = getattr(element, "CurrentBoundingRectangle", None)
        if rect is None:
            return (0, 0, 0, 0)
        left = int(getattr(rect, "left", 0) or 0)
        top = int(getattr(rect, "top", 0) or 0)
        right = int(getattr(rect, "right", 0) or 0)
        bottom = int(getattr(rect, "bottom", 0) or 0)
        return left, top, right, bottom

    def _control_type_name(self, control_type_id: int) -> str:
        mapping = {
            50004: "Edit",
            50012: "Document",
            50011: "ComboBox",
            50018: "Pane",
            50033: "ListItem",
        }
        return mapping.get(control_type_id, f"ControlType({control_type_id})")

    def _is_text_control(self, control_type_id: int, control_type: str, name: str) -> bool:
        if control_type_id in {50004, 50012, 50011}:
            return True
        lowered = f"{control_type} {name}".lower()
        return any(token in lowered for token in ("edit", "text", "document", "input", "compose", "message"))
