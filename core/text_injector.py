from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass(slots=True)
class InjectionResult:
    success: bool
    method: str
    message: str = ""


class TextInjector:
    def inject(self, text: str) -> InjectionResult:
        if not text:
            return InjectionResult(success=False, method="none", message="No text to inject")

        try:
            import keyboard

            keyboard.write(text, delay=0.001)
            return InjectionResult(success=True, method="keyboard")
        except Exception as keyboard_error:
            try:
                import pyautogui

                pyautogui.write(text, interval=0.001)
                return InjectionResult(success=True, method="pyautogui")
            except Exception as pyautogui_error:
                return InjectionResult(
                    success=False,
                    method="none",
                    message=f"Keyboard injection failed: {keyboard_error}; pyautogui failed: {pyautogui_error}",
                )

    def inject_in_chunks(self, text: str, chunk_size: int = 50) -> InjectionResult:
        if len(text) <= chunk_size:
            return self.inject(text)

        try:
            import keyboard

            for index in range(0, len(text), chunk_size):
                keyboard.write(text[index : index + chunk_size], delay=0.001)
                time.sleep(0.01)
            return InjectionResult(success=True, method="keyboard")
        except Exception:
            return self.inject(text)

    def inject_backspaces(self, count: int) -> InjectionResult:
        if count <= 0:
            return InjectionResult(success=True, method="none")
        try:
            import keyboard
            for _ in range(count):
                keyboard.send("backspace")
            return InjectionResult(success=True, method="keyboard")
        except Exception as keyboard_error:
            try:
                import pyautogui
                pyautogui.press("backspace", presses=count)
                return InjectionResult(success=True, method="pyautogui")
            except Exception as pyautogui_error:
                return InjectionResult(
                    success=False,
                    method="none",
                    message=f"Backspace injection failed: {keyboard_error}; pyautogui failed: {pyautogui_error}",
                )
