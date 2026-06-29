from __future__ import annotations

import ctypes
import threading
from ctypes import byref, wintypes

from PyQt6.QtCore import QObject, QPoint, pyqtSignal


class GlobalMouseMonitor(QObject):
    clicked = pyqtSignal(QPoint)
    error = pyqtSignal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._thread_id: int = 0
        self._hook_handle = None
        self._hook_proc = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread_id:
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, 0x0012, 0, 0)
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.0)
        self._thread = None
        self._thread_id = 0

    def _run(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        WH_MOUSE_LL = 14
        HC_ACTION = 0
        WM_LBUTTONDOWN = 0x0201
        WM_RBUTTONDOWN = 0x0204
        WM_MBUTTONDOWN = 0x0207
        WM_XBUTTONDOWN = 0x020B
        WM_QUIT = 0x0012

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        class MSLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [
                ("pt", POINT),
                ("mouseData", wintypes.DWORD),
                ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t),
            ]

        class MSG(ctypes.Structure):
            _fields_ = [
                ("hwnd", wintypes.HWND),
                ("message", wintypes.UINT),
                ("wParam", wintypes.WPARAM),
                ("lParam", wintypes.LPARAM),
                ("time", wintypes.DWORD),
                ("pt", POINT),
            ]

        LowLevelMouseProc = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        self._thread_id = kernel32.GetCurrentThreadId()

        def hook_proc(n_code: int, w_param: int, l_param: int) -> int:
            if n_code == HC_ACTION and w_param in {WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_MBUTTONDOWN, WM_XBUTTONDOWN}:
                try:
                    mouse_struct = ctypes.cast(l_param, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                    self.clicked.emit(QPoint(mouse_struct.pt.x, mouse_struct.pt.y))
                except Exception as error:
                    self.error.emit(f"Mouse hook callback failed: {error}")
            return user32.CallNextHookEx(self._hook_handle, n_code, w_param, l_param)

        self._hook_proc = LowLevelMouseProc(hook_proc)
        self._hook_handle = user32.SetWindowsHookExW(WH_MOUSE_LL, self._hook_proc, kernel32.GetModuleHandleW(None), 0)
        if not self._hook_handle:
            self.error.emit("Failed to install global mouse hook")
            return

        message = MSG()
        try:
            while not self._stop_event.is_set():
                result = user32.GetMessageW(byref(message), None, 0, 0)
                if result == 0:
                    break
                if result == -1:
                    raise ctypes.WinError()
                user32.TranslateMessage(byref(message))
                user32.DispatchMessageW(byref(message))
        except Exception as error:
            self.error.emit(f"Global mouse monitor failed: {error}")
        finally:
            if self._hook_handle:
                user32.UnhookWindowsHookEx(self._hook_handle)
            self._hook_handle = None
            self._hook_proc = None
            self._thread_id = 0
