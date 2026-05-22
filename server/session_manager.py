"""Session state manager for connected student PCs."""

from __future__ import annotations

import asyncio
import time
from typing import Any, Callable, Dict, List

import config


class SessionManager:
    """Tracks connected PCs, their status, and heartbeat timing."""

    def __init__(self) -> None:
        """Initialize the session manager state."""
        self.pcs: Dict[str, Dict[str, Any]] = {}
        runtime_config = config.get_runtime_config()
        self.session_active = False
        self.session_name = runtime_config.get(
            "session_name", config.SESSION_NAME)
        self.session_started_at = 0.0
        self.session_stopped_at = 0.0

    def start_session(self, session_name: str | None = None) -> Dict[str, Any]:
        """Mark the session as active and store the session name."""
        if session_name and session_name.strip():
            self.session_name = session_name.strip()
            config.update_runtime_config({"session_name": self.session_name})
        self.session_active = True
        self.session_started_at = time.time()
        self.session_stopped_at = 0.0
        return self.get_session_state()

    async def stop_session(self) -> Dict[str, Any]:
        """Mark the session as inactive and close all active writers."""
        self.session_active = False
        self.session_stopped_at = time.time()
        writers = []
        for entry in self.pcs.values():
            writer = entry.get("writer")
            if writer:
                writers.append(writer)
            entry["status"] = "DISCONNECTED"
            entry["writer"] = None
            entry["heartbeat_alerted"] = False
        for writer in writers:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass
        return self.get_session_state()

    def get_session_state(self) -> Dict[str, Any]:
        """Return the current session status for the dashboard."""
        return {
            "active": self.session_active,
            "session_name": self.session_name,
            "started_at": self.session_started_at,
            "stopped_at": self.session_stopped_at,
        }

    async def register_pc(
        self,
        pc_id: str,
        hostname: str,
        writer: Any,
        student_id: str | None = None,
        client_ip: str | None = None,
    ) -> Dict[str, Any]:
        """Register a new PC or replace an existing connection."""
        now = time.time()
        existing = self.pcs.get(pc_id)
        if existing:
            old_writer = existing.get("writer")
            if old_writer and old_writer is not writer:
                old_writer.close()
                await old_writer.wait_closed()

        entry = {
            "pc_id": pc_id,
            "hostname": hostname,
            "student_id": student_id or existing.get("student_id", "") if existing else (student_id or ""),
            "client_ip": client_ip or existing.get("client_ip", "") if existing else (client_ip or ""),
            "status": "CONNECTED",
            "flag_level": existing.get("flag_level", "CLEAN") if existing else "CLEAN",
            "last_heartbeat": now,
            "connected_at": now,
            "writer": writer,
            "heartbeat_alerted": False,
            "latest_screenshot_path": existing.get("latest_screenshot_path", "") if existing else "",
            "latest_screenshot_at": existing.get("latest_screenshot_at", 0.0) if existing else 0.0,
        }
        self.pcs[pc_id] = entry
        return entry

    def update_pc_identity(
        self,
        pc_id: str,
        student_id: str | None = None,
        client_ip: str | None = None,
    ) -> None:
        """Update the student identity and IP address for a PC entry."""
        entry = self.pcs.get(pc_id)
        if not entry:
            return
        if student_id:
            entry["student_id"] = student_id
        if client_ip:
            entry["client_ip"] = client_ip

    def record_screenshot(self, pc_id: str, file_path: str, timestamp: float) -> None:
        """Store the latest screenshot path for a PC entry."""
        entry = self.pcs.get(pc_id)
        if not entry:
            return
        entry["latest_screenshot_path"] = file_path
        entry["latest_screenshot_at"] = timestamp

    def update_heartbeat(self, pc_id: str, timestamp: float) -> None:
        """Update the last heartbeat timestamp for a PC."""
        entry = self.pcs.get(pc_id)
        if not entry:
            return
        entry["last_heartbeat"] = timestamp
        entry["status"] = "CONNECTED"
        entry["heartbeat_alerted"] = False

    def disconnect_pc(self, pc_id: str) -> None:
        """Mark a PC as disconnected in memory."""
        entry = self.pcs.get(pc_id)
        if entry:
            entry["status"] = "DISCONNECTED"

    def get_snapshot(self) -> List[Dict[str, Any]]:
        """Return a list of current PC states for the dashboard."""
        return [self._snapshot_entry(entry) for entry in self.pcs.values()]

    async def run_heartbeat_monitor(
        self,
        db: Any,
        alert_engine: Any,
        broadcast_fn: Callable[[Dict[str, Any]], asyncio.Future],
    ) -> None:
        """Monitor heartbeats and emit timeout events."""
        loop = asyncio.get_running_loop()
        while True:
            timeout = config.get_heartbeat_timeout()
            now = time.time()
            for pc_id, entry in list(self.pcs.items()):
                last_seen = entry.get("last_heartbeat", 0.0)
                if not last_seen:
                    continue
                if now - last_seen <= timeout:
                    continue
                if entry.get("heartbeat_alerted"):
                    continue

                entry["heartbeat_alerted"] = True
                entry["status"] = "DISCONNECTED"

                flag_level, reason = alert_engine.evaluate(
                    "HEARTBEAT_TIMEOUT", {}, pc_id)
                entry["flag_level"] = alert_engine.get_overall_flag(
                    entry.get("flag_level", "CLEAN"),
                    flag_level,
                )

                await loop.run_in_executor(
                    None,
                    db.update_pc_status,
                    pc_id,
                    entry["status"],
                    entry["flag_level"],
                )
                await loop.run_in_executor(
                    None,
                    db.insert_event,
                    pc_id,
                    "HEARTBEAT_TIMEOUT",
                    now,
                    {},
                    flag_level,
                )

                await broadcast_fn(
                    {
                        "type": "EVENT",
                        "pc_id": pc_id,
                        "event_type": "HEARTBEAT_TIMEOUT",
                        "flag_level": flag_level,
                        "reason": reason,
                        "timestamp": now,
                        "data": {},
                    }
                )
                await broadcast_fn(
                    {
                        "type": "PC_STATUS_UPDATE",
                        "pc": self._snapshot_entry(entry),
                    }
                )

            await asyncio.sleep(config.HEARTBEAT_CHECK_INTERVAL)

    def _snapshot_entry(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        """Return a copy of a PC entry suitable for JSON responses."""
        return {
            "pc_id": entry.get("pc_id"),
            "hostname": entry.get("hostname"),
            "student_id": entry.get("student_id", ""),
            "client_ip": entry.get("client_ip", ""),
            "status": entry.get("status"),
            "flag_level": entry.get("flag_level"),
            "last_heartbeat": entry.get("last_heartbeat"),
            "connected_at": entry.get("connected_at"),
            "latest_screenshot_path": entry.get("latest_screenshot_path", ""),
            "latest_screenshot_at": entry.get("latest_screenshot_at", 0.0),
            "session_active": self.session_active,
        }
