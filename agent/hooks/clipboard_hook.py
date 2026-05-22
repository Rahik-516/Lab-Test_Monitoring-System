"""Clipboard monitoring hook implemented with a message-only window."""

from __future__ import annotations

import hashlib
import logging
import threading
from typing import Callable, Optional

import win32api
import win32clipboard
import win32con
import win32gui


class ClipboardHook:
    """Listens for clipboard updates and reports text copies."""

    def __init__(self) -> None:
        """Initialize internal state for the clipboard hook."""

        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable[[dict], None]] = None
        self._stop_event = threading.Event()
        self._hwnd: Optional[int] = None
        self._class_name = "LabMonitorClipboardHook"
        self._wnd_proc = None

    def start(self, callback: Callable[[dict], None]) -> None:
        """Start the clipboard listener thread."""

        self._callback = callback
        self._thread = threading.Thread(
            target=self._run_message_loop,
            name="ClipboardHookThread",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        """Stop the clipboard listener thread."""

        self._stop_event.set()
        if self._hwnd:
            try:
                win32gui.PostMessage(self._hwnd, win32con.WM_CLOSE, 0, 0)
            except Exception:
                pass

    def _run_message_loop(self) -> None:
        """Create a message-only window and pump clipboard events."""

        try:
            self._create_window()
            if self._hwnd:
                win32clipboard.AddClipboardFormatListener(self._hwnd)
            win32gui.PumpMessages()
        except Exception as exc:
            logging.error("Clipboard hook failed: %s", exc)

    def _create_window(self) -> None:
        """Register a window class and create the message-only window."""

        def wnd_proc(hwnd: int, msg: int, wparam: int, lparam: int) -> int:
            """Window procedure for clipboard notifications."""
            if msg == win32con.WM_CLIPBOARDUPDATE:
                self._handle_clipboard()
                return 0
            if msg == win32con.WM_CLOSE:
                win32gui.DestroyWindow(hwnd)
                return 0
            if msg == win32con.WM_DESTROY:
                try:
                    win32clipboard.RemoveClipboardFormatListener(hwnd)
                except Exception:
                    pass
                win32gui.PostQuitMessage(0)
                return 0
            return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

        self._wnd_proc = wnd_proc
        hinst = win32api.GetModuleHandle(None)
        wnd_class = win32gui.WNDCLASS()
        wnd_class.hInstance = hinst
        wnd_class.lpszClassName = self._class_name
        wnd_class.lpfnWndProc = self._wnd_proc

        try:
            win32gui.RegisterClass(wnd_class)
        except win32gui.error:
            pass

        self._hwnd = win32gui.CreateWindowEx(
            0,
            self._class_name,
            self._class_name,
            0,
            0,
            0,
            0,
            0,
            win32con.HWND_MESSAGE,
            0,
            hinst,
            None,
        )

    def _handle_clipboard(self) -> None:
        """Read clipboard text data and forward metadata to the callback."""

        if not self._callback:
            return

        try:
            win32clipboard.OpenClipboard()
            if not win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
                win32clipboard.CloseClipboard()
                return
            content = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
            win32clipboard.CloseClipboard()
        except Exception as exc:
            logging.error("Failed to read clipboard: %s", exc)
            try:
                win32clipboard.CloseClipboard()
            except Exception:
                pass
            return

        try:
            preview = (content or "")[:100]
            content_hash = hashlib.sha256(
                (content or "").encode("utf-8")).hexdigest()
            foreground = win32gui.GetForegroundWindow()
            title = win32gui.GetWindowText(foreground) if foreground else ""
            payload = {
                "content_hash": content_hash,
                "content_length": len(content or ""),
                "source_window": title,
                "preview": preview,
            }
            self._callback(payload)
        except Exception as exc:
            logging.error("Clipboard callback failed: %s", exc)
