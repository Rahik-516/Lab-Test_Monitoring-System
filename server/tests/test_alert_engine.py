"""Unit tests for the rule-based AlertEngine."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alert_engine import AlertEngine  # noqa: E402


def test_large_clipboard_is_yellow():
    engine = AlertEngine()
    level, reason = engine.evaluate(
        "CLIPBOARD_COPY", {"content_length": 200, "source_window": "VS Code"}, "pc1")
    assert level == "YELLOW"
    assert "clipboard" in reason.lower()


def test_small_clipboard_is_clean():
    engine = AlertEngine()
    level, _ = engine.evaluate("CLIPBOARD_COPY", {"content_length": 10}, "pc1")
    assert level == "CLEAN"


def test_suspicious_window_is_yellow():
    engine = AlertEngine()
    level, _ = engine.evaluate(
        "WINDOW_SWITCH", {"is_suspicious": True, "window_title": "Chrome"}, "pc1")
    assert level == "YELLOW"


def test_non_suspicious_window_is_clean():
    engine = AlertEngine()
    level, _ = engine.evaluate(
        "WINDOW_SWITCH", {"is_suspicious": False}, "pc1")
    assert level == "CLEAN"


def test_blacklisted_process_is_red():
    engine = AlertEngine()
    level, _ = engine.evaluate(
        "PROCESS_STARTED", {"is_blacklisted": True, "process_name": "chrome.exe"}, "pc1")
    assert level == "RED"


def test_process_killed_and_heartbeat_timeout_are_red():
    engine = AlertEngine()
    assert engine.evaluate("PROCESS_KILLED", {}, "pc1")[0] == "RED"
    assert engine.evaluate("AGENT_KILLED_DETECTED", {}, "pc1")[0] == "RED"
    assert engine.evaluate("HEARTBEAT_TIMEOUT", {}, "pc1")[0] == "RED"


def test_informational_events_are_clean():
    engine = AlertEngine()
    assert engine.evaluate("SCREENSHOT", {}, "pc1")[0] == "CLEAN"
    assert engine.evaluate("HEARTBEAT", {}, "pc1")[0] == "CLEAN"


def test_overall_flag_takes_max_severity():
    engine = AlertEngine()
    assert engine.get_overall_flag("CLEAN", "YELLOW") == "YELLOW"
    assert engine.get_overall_flag("YELLOW", "RED") == "RED"
    # A less severe new flag never downgrades the existing one.
    assert engine.get_overall_flag("RED", "YELLOW") == "RED"
    assert engine.get_overall_flag("YELLOW", "CLEAN") == "YELLOW"
