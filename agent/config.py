"""Configuration constants for the Lab Exam Monitor agent and watchdog services."""

import os

TEACHER_IP = "192.168.1.100"
TEACHER_PORT = 9090
PC_ID = None

# Optional pre-shared token. Must match the teacher server's LEM_AUTH_TOKEN when
# that is set. Empty string (default) disables token authentication.
AUTH_TOKEN = os.environ.get("LEM_AUTH_TOKEN", "")
HEARTBEAT_INTERVAL = 3
WINDOW_POLL_INTERVAL = 2
PROCESS_POLL_INTERVAL = 5
SCREENSHOT_INTERVAL = 30
RECONNECT_DELAY = 5
CONNECT_TIMEOUT = 10
CONNECT_POLL_INTERVAL = 1
CONNECT_WAIT_TIMEOUT = 30
CONNECT_WAIT_POLL_INTERVAL = 1
MAX_SCREENSHOT_SIZE_KB = 150
SCREENSHOT_QUALITY = 40
SCREENSHOT_MAX_WIDTH = 1280
SCREENSHOT_MAX_HEIGHT = 720

ALLOWED_PROCESSES = [
    "code.exe",
    "devenv.exe",
    "notepad++.exe",
    "python.exe",
    "pythonw.exe",
    "java.exe",
    "javac.exe",
    "gcc.exe",
    "cmd.exe",
    "powershell.exe",
    "agent.exe",
    "watchdog.exe",
    "explorer.exe",
    "taskhostw.exe",
    "svchost.exe",
    "csrss.exe",
    "winlogon.exe",
    "services.exe",
    "lsass.exe",
    "dwm.exe",
    "conhost.exe",
    "audiodg.exe",
    "sihost.exe",
    "ctfmon.exe",
    "fontdrvhost.exe",
    "SearchIndexer.exe",
    "SearchHost.exe",
    "RuntimeBroker.exe",
    "ShellExperienceHost.exe",
    "StartMenuExperienceHost.exe",
    "TextInputHost.exe",
    "SystemSettings.exe",
    "WUDFHost.exe",
]

BLACKLISTED_WINDOW_KEYWORDS = [
    "google",
    "chrome",
    "firefox",
    "edge",
    "opera",
    "whatsapp",
    "telegram",
    "discord",
    "slack",
    "facebook",
    "youtube",
    "stackoverflow",
    "github",
    "file explorer",
    "windows explorer",
    "notepad",
    "word",
    "excel",
    "powerpoint",
    "chatgpt",
    "copilot",
    "gemini",
]

BLACKLISTED_PROCESSES = [
    "chrome.exe",
    "firefox.exe",
    "msedge.exe",
    "opera.exe",
    "brave.exe",
    "whatsapp.exe",
    "telegram.exe",
    "discord.exe",
    "slack.exe",
    "teams.exe",
    "zoom.exe",
    "skype.exe",
    "wordpad.exe",
    "notepad.exe",
    "winword.exe",
    "excel.exe",
    "powerpnt.exe",
]

SERVICE_NAME_AGENT = "LabMonitorAgent"
SERVICE_DISPLAY_AGENT = "Lab Exam Monitor Agent"
SERVICE_NAME_WATCHDOG = "LabMonitorWatchdog"
SERVICE_DISPLAY_WATCHDOG = "Lab Exam Monitor Watchdog"
WATCHDOG_CHECK_INTERVAL = 2
WINDOW_DEBOUNCE_SECONDS = 1
SERVICE_LOOP_INTERVAL_MS = 1000
WATCHDOG_RESTART_DELAY = 5

AGENT_LOG_PATH = "agent.log"
WATCHDOG_LOG_PATH = "watchdog.log"
LOG_MAX_BYTES = 5 * 1024 * 1024
LOG_BACKUP_COUNT = 3
