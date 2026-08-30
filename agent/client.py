"""TCP client used by the student agent to send events to the teacher server."""

from __future__ import annotations

import json
import logging
import socket
import threading
import time
from collections import deque
from typing import Deque, Optional

from config import (
    AUTH_TOKEN,
    CONNECT_POLL_INTERVAL,
    CONNECT_TIMEOUT,
    CONNECT_WAIT_POLL_INTERVAL,
    HEARTBEAT_INTERVAL,
    RECONNECT_DELAY,
)

logger = logging.getLogger(__name__)


class MonitorClient:
    """Manages a persistent TCP connection and event buffering for the agent."""

    def __init__(
        self,
        teacher_ip: str,
        teacher_port: int,
        pc_id: str | None,
        student_id: str | None = None,
    ) -> None:
        """Initialize the client with connection settings and background keepalive."""

        self.teacher_ip = teacher_ip
        self.teacher_port = teacher_port
        self.pc_id = pc_id or socket.gethostname()
        self.student_id = student_id or ""
        self.hostname = socket.gethostname()
        self._socket: Optional[socket.socket] = None
        self._connected = False
        self._buffer: Deque[str] = deque(maxlen=100)
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._keepalive_thread = threading.Thread(
            target=self._keepalive_loop,
            name="MonitorClientKeepalive",
            daemon=True,
        )
        self._keepalive_thread.start()

    def connect(self) -> None:
        """Continuously attempts to connect to the teacher server."""

        while not self._stop_event.is_set():
            if self._connected:
                self._stop_event.wait(CONNECT_POLL_INTERVAL)
                continue

            try:
                sock = socket.create_connection(
                    (self.teacher_ip, self.teacher_port), timeout=CONNECT_TIMEOUT
                )
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                with self._lock:
                    self._socket = sock
                    self._connected = True
                logger.info(
                    "Connected to teacher server at %s:%s",
                    self.teacher_ip,
                    self.teacher_port,
                )
                self._flush_buffer()
            except OSError as exc:
                logger.warning("Connection attempt failed: %s", exc)
                self._stop_event.wait(RECONNECT_DELAY)

    def wait_for_connection(self, timeout: float) -> bool:
        """Wait for an active connection or return False after the timeout."""

        deadline = time.time() + timeout
        while time.time() < deadline and not self._stop_event.is_set():
            if self._connected:
                return True
            time.sleep(CONNECT_WAIT_POLL_INTERVAL)
        return self._connected

    def send_event(self, event_type: str, data: Optional[dict] = None) -> None:
        """Send an event to the server or buffer it when disconnected."""

        payload = {
            "type": event_type,
            "pc_id": self.pc_id,
            "student_id": self.student_id,
            "hostname": self.hostname,
            "timestamp": time.time(),
            "data": data or {},
        }
        if AUTH_TOKEN:
            payload["token"] = AUTH_TOKEN
        serialized = json.dumps(payload, separators=(",", ":")) + "\n"

        if not self._connected or self._socket is None:
            with self._lock:
                self._buffer.append(serialized)
            return

        with self._lock:
            if not self._connected or self._socket is None:
                self._buffer.append(serialized)
                return
            try:
                self._socket.sendall(serialized.encode("utf-8"))
            except (BrokenPipeError, ConnectionResetError, OSError) as exc:
                logger.error("Send failed: %s", exc)
                self._buffer.append(serialized)
                self._mark_disconnected()

    def disconnect(self) -> None:
        """Close the socket and stop background activity."""

        self._stop_event.set()
        self._mark_disconnected()

    def _mark_disconnected(self) -> None:
        """Mark the connection as closed and release socket resources."""

        with self._lock:
            if self._socket:
                try:
                    self._socket.close()
                except OSError:
                    pass
            self._socket = None
            self._connected = False

    def _flush_buffer(self) -> None:
        """Flush buffered events after a successful reconnection."""

        if not self._connected or self._socket is None:
            return

        with self._lock:
            while self._buffer and self._connected and self._socket:
                serialized = self._buffer.popleft()
                try:
                    self._socket.sendall(serialized.encode("utf-8"))
                except (BrokenPipeError, ConnectionResetError, OSError) as exc:
                    logger.error("Buffer flush failed: %s", exc)
                    self._buffer.appendleft(serialized)
                    self._mark_disconnected()
                    break

    def _keepalive_loop(self) -> None:
        """Send heartbeat events on a fixed interval."""

        while not self._stop_event.is_set():
            try:
                self.send_event("HEARTBEAT")
            except Exception as exc:
                logger.error("Heartbeat send failed: %s", exc)
            self._stop_event.wait(HEARTBEAT_INTERVAL)

    def is_connected(self) -> bool:
        """Return True when the socket is connected."""

        return self._connected
