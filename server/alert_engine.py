"""Rule-based alert evaluator for incoming events."""

from __future__ import annotations


class AlertEngine:
    """Evaluates events and determines alert severity and reasons."""

    def evaluate(self, event_type: str, data: dict, pc_id: str) -> tuple[str, str]:
        """Return the flag level and human readable reason for the event."""
        if event_type == "CLIPBOARD_COPY" and data.get("content_length", 0) > 50:
            return (
                "YELLOW",
                f"Large clipboard copy from {data.get('source_window', 'unknown')}",
            )
        if event_type == "WINDOW_SWITCH" and data.get("is_suspicious") is True:
            return (
                "YELLOW",
                f"Switched to suspicious window: {data.get('window_title', '')}",
            )
        if event_type == "PROCESS_STARTED" and data.get("is_blacklisted") is True:
            return (
                "RED",
                f"Blacklisted process started: {data.get('process_name', '')}",
            )
        if event_type == "PROCESS_KILLED":
            return ("RED", "Monitor process was terminated")
        if event_type == "AGENT_KILLED_DETECTED":
            return (
                "RED",
                "Agent process killed - watchdog detected and reported",
            )
        if event_type == "HEARTBEAT_TIMEOUT":
            return ("RED", "Heartbeat lost - agent may have been killed")
        if event_type in {"SCREENSHOT", "HEARTBEAT"}:
            return ("CLEAN", "Informational event")
        return ("CLEAN", "")

    def get_overall_flag(self, current_flag: str, new_flag: str) -> str:
        """Return the more severe flag between current and new."""
        priority = {"CLEAN": 0, "YELLOW": 1, "RED": 2}
        return new_flag if priority.get(new_flag, 0) > priority.get(current_flag, 0) else current_flag
