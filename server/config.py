"""Configuration constants and runtime settings for the teacher server."""

import os

# Resolve all runtime paths against this file's directory so the server always
# uses a single DB / screenshots dir / log regardless of the current working
# directory it happens to be launched from (Electron, service, shell, ...).
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Host binding: the agent-facing TCP server must be reachable across the LAN,
# but the dashboard HTTP/WebSocket bridge only serves the local Electron app and
# is bound to loopback so it is not exposed to the network.
TCP_HOST = os.environ.get("LEM_TCP_HOST", "0.0.0.0")
API_HOST = os.environ.get("LEM_API_HOST", "127.0.0.1")
# Backwards-compatible alias for the agent TCP bind host.
SERVER_HOST = TCP_HOST

SERVER_PORT = 9090
API_PORT = 9091

# Optional pre-shared token. When non-empty, agents must include a matching
# "token" field in their message envelope or the server rejects the connection.
# Empty string disables the check (default, preserves existing deployments).
AUTH_TOKEN = os.environ.get("LEM_AUTH_TOKEN", "")

# Maximum size (bytes) of a single newline-delimited JSON message. Screenshots
# are sent as base64 and can be a few hundred KB, well above asyncio's default
# 64 KB StreamReader limit, so raise it generously.
MAX_MESSAGE_BYTES = 4 * 1024 * 1024

DB_PATH = os.path.join(BASE_DIR, "exam_session.db")
SCREENSHOTS_DIR = os.path.join(BASE_DIR, "screenshots")
HEARTBEAT_TIMEOUT = 10
HEARTBEAT_CHECK_INTERVAL = 2
SESSION_NAME = "Exam Session"
SERVER_LOG_PATH = os.path.join(BASE_DIR, "server.log")
EXPORT_PREFIX = "session_export"
LOG_MAX_BYTES = 5 * 1024 * 1024
LOG_BACKUP_COUNT = 3

FLAG_SEVERITY = {
    "CLIPBOARD_COPY": "YELLOW",
    "WINDOW_SWITCH": "YELLOW",
    "PROCESS_STARTED": "YELLOW",
    "PROCESS_KILLED": "RED",
    "AGENT_KILLED_DETECTED": "RED",
    "HEARTBEAT_TIMEOUT": "RED",
    "BROWSER_OPEN": "RED",
}

RUNTIME_CONFIG = {
    "heartbeat_timeout": HEARTBEAT_TIMEOUT,
    "screenshot_interval": 30,
    "additional_window_keywords": [],
    "additional_processes": [],
    "session_name": SESSION_NAME,
}


def update_runtime_config(patch: dict) -> dict:
    """Update runtime configuration values and return the current config."""
    if not isinstance(patch, dict):
        return dict(RUNTIME_CONFIG)

    if "heartbeat_timeout" in patch:
        try:
            RUNTIME_CONFIG["heartbeat_timeout"] = int(
                patch["heartbeat_timeout"])
        except (TypeError, ValueError):
            pass

    if "screenshot_interval" in patch:
        try:
            RUNTIME_CONFIG["screenshot_interval"] = int(
                patch["screenshot_interval"])
        except (TypeError, ValueError):
            pass

    if "additional_window_keywords" in patch:
        keywords = patch["additional_window_keywords"]
        if isinstance(keywords, str):
            keywords = [item.strip()
                        for item in keywords.split(",") if item.strip()]
        if isinstance(keywords, list):
            RUNTIME_CONFIG["additional_window_keywords"] = keywords

    if "additional_processes" in patch:
        processes = patch["additional_processes"]
        if isinstance(processes, str):
            processes = [item.strip()
                         for item in processes.split(",") if item.strip()]
        if isinstance(processes, list):
            RUNTIME_CONFIG["additional_processes"] = processes

    if "session_name" in patch:
        session_name = patch["session_name"]
        if isinstance(session_name, str) and session_name.strip():
            RUNTIME_CONFIG["session_name"] = session_name.strip()

    return dict(RUNTIME_CONFIG)


def get_runtime_config() -> dict:
    """Return a shallow copy of the current runtime configuration."""
    return dict(RUNTIME_CONFIG)


def get_heartbeat_timeout() -> int:
    """Return the current heartbeat timeout setting."""
    return int(RUNTIME_CONFIG.get("heartbeat_timeout", HEARTBEAT_TIMEOUT))
