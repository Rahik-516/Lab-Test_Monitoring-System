"""GUI student client launcher with per-boot student ID prompt.

This executable is intended to be packaged as the single client-side EXE.
Each launch asks for the student ID and adds itself to the current user's
startup registry so it launches automatically after login.
"""

from __future__ import annotations

import logging
import socket
import threading
import time
from logging.handlers import RotatingFileHandler

import tkinter as tk
from tkinter import messagebox

import winreg

from client import MonitorClient
from config import (
    AGENT_LOG_PATH,
    CONNECT_WAIT_POLL_INTERVAL,
    CONNECT_WAIT_TIMEOUT,
    LOG_BACKUP_COUNT,
    LOG_MAX_BYTES,
    PC_ID,
    TEACHER_IP,
    TEACHER_PORT,
)
from hooks.clipboard_hook import ClipboardHook
from hooks.process_hook import ProcessHook
from hooks.screenshot_hook import ScreenshotHook
from hooks.window_hook import WindowHook
from local_settings import SETTINGS_PATH, load_settings, save_settings

logger = logging.getLogger(__name__)

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_VALUE_NAME = "LabExamMonitorStudentClient"


def configure_logging(log_path: str) -> None:
    """Configure logging to a rotating file and stdout."""
    root_logger = logging.getLogger()
    if root_logger.handlers:
        return
    root_logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    file_handler = RotatingFileHandler(
        log_path, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUP_COUNT
    )
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)


def install_startup(executable_path: str) -> None:
    """Register the client launcher in the current user's startup registry key."""
    try:
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH)
        winreg.SetValueEx(key, STARTUP_VALUE_NAME, 0,
                          winreg.REG_SZ, f'"{executable_path}"')
        winreg.CloseKey(key)
    except OSError as exc:
        logger.warning("Failed to configure startup launch: %s", exc)


class StudentClientController:
    """Owns the TCP client and the monitoring hooks for the student launcher."""

    def __init__(self, student_id: str) -> None:
        """Initialize the student client controller."""
        self.student_id = student_id.strip()
        self._client = MonitorClient(
            TEACHER_IP, TEACHER_PORT, PC_ID, self.student_id)
        self._hooks: list[object] = []
        self._running = threading.Event()

    def start(self) -> None:
        """Start the TCP client and monitoring hooks."""
        self._running.set()
        connect_thread = threading.Thread(
            target=self._client.connect,
            name="StudentConnect",
            daemon=True,
        )
        connect_thread.start()
        self._wait_for_connection(timeout=CONNECT_WAIT_TIMEOUT)

        clipboard_hook = ClipboardHook()
        window_hook = WindowHook()
        process_hook = ProcessHook()
        screenshot_hook = ScreenshotHook()
        self._hooks = [clipboard_hook, window_hook,
                       process_hook, screenshot_hook]

        def handle_screenshot(image_b64: str, trigger: str) -> None:
            """Send screenshot payloads to the teacher server."""
            if image_b64:
                self._client.send_event(
                    "SCREENSHOT",
                    {"image_b64": image_b64, "trigger": trigger},
                )

        def handle_clipboard(data: dict) -> None:
            """Forward clipboard events and capture a screenshot."""
            self._client.send_event("CLIPBOARD_COPY", data)
            screenshot_hook.capture_immediate(
                handle_screenshot, trigger="CLIPBOARD_COPY"
            )

        def handle_window(data: dict) -> None:
            """Forward window switch events and capture when suspicious."""
            self._client.send_event("WINDOW_SWITCH", data)
            if data.get("is_suspicious"):
                screenshot_hook.capture_immediate(
                    handle_screenshot, trigger="WINDOW_SWITCH"
                )

        def handle_process(data: dict) -> None:
            """Forward process start/kill events."""
            event_type = (
                "PROCESS_STARTED" if data.get(
                    "event") == "started" else "PROCESS_KILLED"
            )
            self._client.send_event(event_type, data)

        clipboard_hook.start(handle_clipboard)
        window_hook.start(handle_window)
        process_hook.start(handle_process)
        screenshot_hook.start_periodic(handle_screenshot)

    def stop(self) -> None:
        """Stop all hooks and disconnect the TCP client."""
        self._running.clear()
        for hook in self._hooks:
            try:
                hook.stop()
            except Exception as exc:
                logger.error("Failed to stop hook: %s", exc)
        self._client.disconnect()

    def _wait_for_connection(self, timeout: int) -> None:
        """Wait for the TCP client to connect or timeout."""
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self._client.is_connected():
                return
            time.sleep(CONNECT_WAIT_POLL_INTERVAL)


def prompt_for_student_id(root: tk.Tk, current_value: str = "") -> str:
    """Ask the user to enter their student ID."""
    root.title("Lab Exam Monitor - Student ID")
    root.geometry("420x180")
    root.resizable(False, False)

    container = tk.Frame(root, padx=16, pady=16)
    container.pack(fill="both", expand=True)

    label = tk.Label(
        container,
        text="Enter your student ID to start monitoring:",
        anchor="w",
        justify="left",
    )
    label.pack(fill="x")

    entry = tk.Entry(container, font=("Segoe UI", 12))
    entry.pack(fill="x", pady=(12, 8))
    entry.insert(0, current_value)
    entry.focus_set()

    result = {"student_id": ""}

    def submit() -> None:
        value = entry.get().strip()
        if not value:
            messagebox.showerror("Missing student ID",
                                 "Please enter a student ID.")
            return
        result["student_id"] = value
        root.quit()

    button_row = tk.Frame(container)
    button_row.pack(fill="x", pady=(8, 0))

    save_button = tk.Button(button_row, text="Start Session", command=submit)
    save_button.pack(side="right")

    root.protocol("WM_DELETE_WINDOW", submit)
    root.bind("<Return>", lambda _event: submit())
    root.mainloop()
    return result["student_id"]


def main() -> int:
    """Entry point for the student client launcher."""
    configure_logging(AGENT_LOG_PATH)
    settings = load_settings()
    settings.pop("student_id", None)

    root = tk.Tk()
    root.withdraw()

    root.deiconify()
    student_id = prompt_for_student_id(root)
    settings["teacher_ip"] = settings.get("teacher_ip", TEACHER_IP)
    settings["teacher_port"] = settings.get("teacher_port", TEACHER_PORT)
    save_settings(settings)
    install_startup(settings.get("startup_path")
                    or __import__("sys").executable)
    root.withdraw()

    controller = StudentClientController(student_id)
    controller.start()

    def on_close() -> None:
        """Stop the controller and close the hidden Tk root."""
        controller.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
