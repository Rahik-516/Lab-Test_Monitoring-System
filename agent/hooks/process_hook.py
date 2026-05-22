"""Process monitoring hook for detecting new and killed processes."""

from __future__ import annotations

import logging
import threading
from typing import Callable, Dict, Optional, Set

import psutil

import config


class ProcessHook:
    """Scans running processes and reports deltas."""

    def __init__(self) -> None:
        """Initialize the process hook state."""

        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable[[dict], None]] = None
        self._stop_event = threading.Event()
        self._previous_names: Set[str] = set()

    def start(self, callback: Callable[[dict], None]) -> None:
        """Start the process scanning thread."""

        self._callback = callback
        self._thread = threading.Thread(
            target=self._scan_loop,
            name="ProcessHookThread",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        """Stop the process scanning thread."""

        self._stop_event.set()

    def _scan_loop(self) -> None:
        """Scan processes and report newly started or killed ones."""

        while not self._stop_event.is_set():
            try:
                name_map: Dict[str, int] = {}
                display_map: Dict[str, str] = {}
                current_names: Set[str] = set()
                blacklisted = {name.lower()
                               for name in config.BLACKLISTED_PROCESSES}
                for proc in psutil.process_iter(["name", "pid", "status"]):
                    name = proc.info.get("name") or ""
                    pid = proc.info.get("pid") or 0
                    if name:
                        normalized = name.lower()
                        current_names.add(normalized)
                        if normalized not in name_map:
                            name_map[normalized] = pid
                            display_map[normalized] = name

                if not self._previous_names:
                    self._previous_names = current_names
                    self._stop_event.wait(config.PROCESS_POLL_INTERVAL)
                    continue

                new_processes = current_names - self._previous_names
                for name in new_processes:
                    if name in blacklisted:
                        payload = {
                            "process_name": display_map.get(name, name),
                            "pid": name_map.get(name, 0),
                            "event": "started",
                            "is_blacklisted": True,
                        }
                        if self._callback:
                            self._callback(payload)

                disappeared = self._previous_names - current_names
                for name in disappeared:
                    if name in {"agent.exe", "watchdog.exe"}:
                        payload = {
                            "process_name": name,
                            "event": "killed",
                            "is_blacklisted": False,
                        }
                        if self._callback:
                            self._callback(payload)

                self._previous_names = current_names
            except Exception as exc:
                logging.error("Process hook error: %s", exc)

            self._stop_event.wait(config.PROCESS_POLL_INTERVAL)
