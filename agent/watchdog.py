"""Windows Service implementation for the Lab Exam Monitor watchdog."""
from __future__ import annotations

import logging
import subprocess
import threading
import time
from logging.handlers import RotatingFileHandler

import psutil
import servicemanager
import win32event
import win32service
import win32serviceutil

from client import MonitorClient
from config import (
    LOG_BACKUP_COUNT,
    LOG_MAX_BYTES,
    PC_ID,
    SERVICE_DISPLAY_WATCHDOG,
    SERVICE_NAME_AGENT,
    SERVICE_NAME_WATCHDOG,
    TEACHER_IP,
    TEACHER_PORT,
    WATCHDOG_CHECK_INTERVAL,
    WATCHDOG_RESTART_DELAY,
    WATCHDOG_LOG_PATH,
)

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


class LabMonitorWatchdogService(win32serviceutil.ServiceFramework):
    """Windows Service that keeps the agent process alive."""

    _svc_name_ = SERVICE_NAME_WATCHDOG
    _svc_display_name_ = SERVICE_DISPLAY_WATCHDOG
    _svc_description_ = "Ensures Lab Exam Monitor Agent stays running."

    def __init__(self, args) -> None:
        """Initialize the watchdog service and stop event."""
        super().__init__(args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)

    def SvcDoRun(self) -> None:
        """Run the watchdog loop."""
        configure_logging(WATCHDOG_LOG_PATH)
        logger.info("Lab Monitor Watchdog starting")
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, ""),
        )
        client = MonitorClient(TEACHER_IP, TEACHER_PORT, PC_ID)
        connect_thread = threading.Thread(
            target=client.connect, name="WatchdogConnect", daemon=True
        )
        connect_thread.start()
        client.send_event("WATCHDOG_STARTED")

        try:
            while True:
                result = win32event.WaitForSingleObject(
                    self.hWaitStop, WATCHDOG_CHECK_INTERVAL * 1000
                )
                if result == win32event.WAIT_OBJECT_0:
                    break
                if not self._is_agent_running():
                    logger.warning("Agent process missing; attempting restart")
                    client.send_event(
                        "AGENT_KILLED_DETECTED",
                        {"action": "reporting_and_restarting"},
                    )
                    self._restart_agent_service()
                    time.sleep(WATCHDOG_RESTART_DELAY)
        except Exception as exc:
            logger.exception("Watchdog crashed: %s", exc)
        finally:
            client.disconnect()
            logger.info("Lab Monitor Watchdog stopped")

    def SvcStop(self) -> None:
        """Handle service stop requests."""
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)

    def _is_agent_running(self) -> bool:
        """Return True when agent.exe is present in the process list."""
        for process in psutil.process_iter(["name"]):
            name = (process.info.get("name") or "").lower()
            if name == "agent.exe":
                return True
        return False

    def _restart_agent_service(self) -> None:
        """Issue a service start command for the agent."""
        try:
            subprocess.Popen(
                ["sc", "start", SERVICE_NAME_AGENT],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as exc:
            logger.error("Failed to restart agent service: %s", exc)


if __name__ == "__main__":
    win32serviceutil.HandleCommandLine(LabMonitorWatchdogService)
