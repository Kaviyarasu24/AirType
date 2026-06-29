from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal


class HotkeyManager(QObject):
    triggered = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, hotkey: str = "ctrl+alt+space", parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.hotkey = hotkey
        self._registered = False

    def start(self) -> None:
        if self._registered:
            return
        try:
            import keyboard

            keyboard.add_hotkey(self.hotkey, self._handle_triggered)
            self._registered = True
        except Exception as error:
            self.error.emit(f"Hotkey registration failed: {error}")

    def stop(self) -> None:
        if not self._registered:
            return
        try:
            import keyboard

            keyboard.clear_all_hotkeys()
        except Exception:
            pass
        self._registered = False

    def update_hotkey(self, hotkey: str) -> None:
        self.stop()
        self.hotkey = hotkey
        self.start()

    def _handle_triggered(self) -> None:
        self.triggered.emit(self.hotkey)
