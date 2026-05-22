"""Windows Service implementation for the Lab Exam Monitor student agent."""
from __future__ import annotations

import logging
import threading
import time
from logging.handlers import RotatingFileHandler

import servicemanager
import win32event
import win32service
import win32serviceutil

from client import MonitorClient
from config import (
    AGENT_LOG_PATH,
    CONNECT_WAIT_POLL_INTERVAL,
    CONNECT_WAIT_TIMEOUT,
    LOG_BACKUP_COUNT,
    LOG_MAX_BYTES,
    PC_ID,
    SERVICE_LOOP_INTERVAL_MS,
    SERVICE_DISPLAY_AGENT,
    SERVICE_NAME_AGENT,
    TEACHER_IP,
    TEACHER_PORT,
)
from hooks.clipboard_hook import ClipboardHook
from hooks.process_hook import ProcessHook
from hooks.screenshot_hook import ScreenshotHook
from hooks.window_hook import WindowHook

logger = logging.getLogger(__name__)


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


class LabMonitorAgentService(win32serviceutil.ServiceFramework):
    """Windows Service that monitors student activity during exams."""

    _svc_name_ = SERVICE_NAME_AGENT
    _svc_display_name_ = SERVICE_DISPLAY_AGENT
    _svc_description_ = "Monitors student PC activity during lab exams."

    def __init__(self, args) -> None:
        """Initialize the service and stop event."""
        super().__init__(args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self._client: MonitorClient | None = None
        self._hooks: list[object] = []

    def SvcDoRun(self) -> None:
        """Run the service main loop."""
        configure_logging(AGENT_LOG_PATH)
        logger.info("Lab Monitor Agent starting")
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, ""),
        )
        try:
            client = MonitorClient(TEACHER_IP, TEACHER_PORT, PC_ID)
            self._client = client
            connect_thread = threading.Thread(
                target=client.connect, name="MonitorConnect", daemon=True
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
                if not image_b64:
                    return
                client.send_event(
                    "SCREENSHOT",
                    {"image_b64": image_b64, "trigger": trigger},
                )

            def handle_clipboard(data: dict) -> None:
                """Forward clipboard events and capture a screenshot."""
                client.send_event("CLIPBOARD_COPY", data)
                screenshot_hook.capture_immediate(
                    handle_screenshot, trigger="CLIPBOARD_COPY"
                )

            def handle_window(data: dict) -> None:
                """Forward window switch events and capture when suspicious."""
                client.send_event("WINDOW_SWITCH", data)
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
                client.send_event(event_type, data)

            clipboard_hook.start(handle_clipboard)
            window_hook.start(handle_window)
            process_hook.start(handle_process)
            screenshot_hook.start_periodic(handle_screenshot)

            while True:
                result = win32event.WaitForSingleObject(
                    self.hWaitStop, SERVICE_LOOP_INTERVAL_MS
                )
                if result == win32event.WAIT_OBJECT_0:
                    break
        except Exception as exc:
            logger.exception("Service crashed: %s", exc)
        finally:
            self._stop_components()
            logger.info("Lab Monitor Agent stopped")

    def SvcStop(self) -> None:
        """Handle service stop requests."""
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)

    def _wait_for_connection(self, timeout: int) -> None:
        """Wait for the TCP client to connect or timeout."""
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self._client and self._client.is_connected():
                return
            time.sleep(CONNECT_WAIT_POLL_INTERVAL)

    def _stop_components(self) -> None:
        """Stop hooks and disconnect the client."""
        for hook in self._hooks:
            try:
                hook.stop()
            except Exception as exc:
                logger.error("Failed to stop hook: %s", exc)
        if self._client:
            self._client.disconnect()


if __name__ == "__main__":
    win32serviceutil.HandleCommandLine(LabMonitorAgentService)
