"""Foreground window polling hook."""

from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Optional

import psutil
import win32gui
import win32process

import config


class WindowHook:
    """Polls the active window title and process name."""

    def __init__(self) -> None:
        """Initialize the polling hook state."""

        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable[[dict], None]] = None
        self._stop_event = threading.Event()

    def start(self, callback: Callable[[dict], None]) -> None:
        """Start the polling thread."""

        self._callback = callback
        self._thread = threading.Thread(
            target=self._poll_loop,
            name="WindowHookThread",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        """Stop the polling thread."""

        self._stop_event.set()

    def _poll_loop(self) -> None:
        """Poll for foreground window changes and invoke the callback."""

        last_title = ""
        last_emit_time = 0.0

        while not self._stop_event.is_set():
            try:
                hwnd = win32gui.GetForegroundWindow()
                title = win32gui.GetWindowText(hwnd) if hwnd else ""
                process_name = ""
                if hwnd:
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    if pid:
                        try:
                            process_name = psutil.Process(pid).name()
                        except psutil.Error:
                            process_name = ""

                now = time.time()
                if (
                    title
                    and title != last_title
                    and (now - last_emit_time) >= config.WINDOW_DEBOUNCE_SECONDS
                ):
                    matched_keyword = None
                    title_lower = title.lower()
                    for keyword in config.BLACKLISTED_WINDOW_KEYWORDS:
                        if keyword.lower() in title_lower:
                            matched_keyword = keyword
                            break

                    payload = {
                        "window_title": title,
                        "process_name": process_name,
                        "is_suspicious": matched_keyword is not None,
                        "matched_keyword": matched_keyword,
                    }

                    if self._callback:
                        self._callback(payload)

                    last_title = title
                    last_emit_time = now
            except Exception as exc:
                logging.error("Window hook error: %s", exc)

            self._stop_event.wait(config.WINDOW_POLL_INTERVAL)
