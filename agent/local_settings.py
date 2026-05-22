"""Local persisted settings for the student client launcher."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict


def _settings_dir() -> Path:
    """Return the per-user directory used to store launcher settings."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "LabExamMonitor"
    return Path.home() / ".lab-exam-monitor"


SETTINGS_PATH = _settings_dir() / "student_client.json"


def load_settings() -> Dict[str, Any]:
    """Load persisted launcher settings if they exist."""
    if not SETTINGS_PATH.exists():
        return {}
    try:
        with SETTINGS_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_settings(settings: Dict[str, Any]) -> None:
    """Persist launcher settings to the user profile."""
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with SETTINGS_PATH.open("w", encoding="utf-8") as handle:
        json.dump(settings, handle, indent=2)
