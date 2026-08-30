"""Asyncio TCP server entry point for the Lab Exam Monitor teacher app."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from logging.handlers import RotatingFileHandler
from typing import Any, Dict

import config
from alert_engine import AlertEngine
from api_bridge import ApiBridge
from db import Database
from screenshot_store import ScreenshotStore
from session_manager import SessionManager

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
        log_path, maxBytes=config.LOG_MAX_BYTES, backupCount=config.LOG_BACKUP_COUNT
    )
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)


db = Database(config.DB_PATH)
alert_engine = AlertEngine()
session_manager = SessionManager()
screenshot_store = ScreenshotStore(config.SCREENSHOTS_DIR)
api_bridge = ApiBridge(db, session_manager, screenshot_store)


def snapshot_pc(entry: Dict[str, Any]) -> Dict[str, Any]:
    """Create a JSON-safe snapshot of a PC entry."""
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
    }


async def handle_client(
    reader: asyncio.StreamReader, writer: asyncio.StreamWriter
) -> None:
    """Handle a single TCP client connection."""
    pc_id: str | None = None
    peername = writer.get_extra_info("peername") or (None, None)
    client_ip = peername[0] if peername and len(peername) > 0 else ""
    loop = asyncio.get_running_loop()
    try:
        if not session_manager.session_active:
            logger.info(
                "Rejecting client %s because the session is not active", client_ip or "unknown")
            return

        while True:
            try:
                line = await reader.readline()
            except (ValueError, asyncio.LimitOverrunError):
                # A single oversized/garbled line: skip to the next newline
                # boundary rather than tearing down the whole connection.
                logger.warning(
                    "Oversized or malformed line from %s; skipping", client_ip or "unknown")
                continue
            if not line:
                break
            payload_raw = line.decode("utf-8", errors="replace").strip()
            if not payload_raw:
                continue
            try:
                payload = json.loads(payload_raw)
            except json.JSONDecodeError:
                logger.warning("Invalid JSON payload received")
                continue
            if not isinstance(payload, dict):
                logger.warning("Non-object JSON payload ignored")
                continue

            if config.AUTH_TOKEN and payload.get("token") != config.AUTH_TOKEN:
                logger.warning(
                    "Rejecting client %s: invalid or missing auth token", client_ip or "unknown")
                break

            pc_id = payload.get("pc_id")
            event_type = payload.get("type") or payload.get("event_type")
            timestamp = float(payload.get("timestamp") or time.time())
            data = payload.get("data") or {}
            student_id = payload.get("student_id") or data.get(
                "student_id") or pc_id

            if not pc_id or not event_type:
                logger.warning("Missing pc_id or event_type in payload")
                continue

            current_entry = session_manager.pcs.get(pc_id)
            if not current_entry or current_entry.get("writer") is not writer:
                hostname = data.get("hostname") or pc_id
                entry = await session_manager.register_pc(
                    pc_id,
                    hostname,
                    writer,
                    student_id=student_id,
                    client_ip=client_ip,
                )
                await loop.run_in_executor(None, db.upsert_pc, pc_id, hostname, timestamp)
                await loop.run_in_executor(
                    None, db.update_pc_identity, pc_id, student_id, client_ip
                )
                await api_bridge.enqueue_broadcast(
                    {"type": "PC_STATUS_UPDATE", "pc": snapshot_pc(entry)}
                )
            else:
                session_manager.update_pc_identity(
                    pc_id, student_id=student_id, client_ip=client_ip
                )
                await loop.run_in_executor(
                    None, db.update_pc_identity, pc_id, student_id, client_ip
                )

            if event_type == "HEARTBEAT":
                session_manager.update_heartbeat(pc_id, timestamp)
                await loop.run_in_executor(None, db.update_pc_last_seen, pc_id, timestamp)
                continue

            if event_type == "SCREENSHOT":
                trigger = data.get("trigger", "")
                image_b64 = data.get("image_b64", "")
                file_path = await loop.run_in_executor(
                    None, screenshot_store.save, pc_id, timestamp, image_b64, trigger
                )
                await loop.run_in_executor(
                    None, db.insert_screenshot, pc_id, timestamp, file_path, trigger
                )
                await loop.run_in_executor(
                    None,
                    db.insert_event,
                    pc_id,
                    event_type,
                    timestamp,
                    {"file_path": file_path, "trigger": trigger},
                    "CLEAN",
                )
                session_manager.record_screenshot(pc_id, file_path, timestamp)
                await loop.run_in_executor(
                    None,
                    db.update_pc_latest_screenshot,
                    pc_id,
                    file_path,
                    timestamp,
                )
                await api_bridge.enqueue_broadcast(
                    {
                        "type": "EVENT",
                        "pc_id": pc_id,
                        "event_type": event_type,
                        "flag_level": "CLEAN",
                        "reason": "Screenshot received",
                        "timestamp": timestamp,
                        "data": {"file_path": file_path, "trigger": trigger},
                    }
                )
                entry = session_manager.pcs.get(pc_id)
                if entry:
                    await api_bridge.enqueue_broadcast(
                        {"type": "PC_STATUS_UPDATE", "pc": snapshot_pc(entry)}
                    )
                continue

            flag_level, reason = alert_engine.evaluate(event_type, data, pc_id)
            await loop.run_in_executor(
                None, db.insert_event, pc_id, event_type, timestamp, data, flag_level
            )

            entry = session_manager.pcs.get(pc_id)
            if entry:
                overall = alert_engine.get_overall_flag(
                    entry.get("flag_level", "CLEAN"), flag_level
                )
                if overall != entry.get("flag_level"):
                    entry["flag_level"] = overall
                    await loop.run_in_executor(
                        None, db.update_pc_status, pc_id, entry.get(
                            "status"), overall
                    )
                    await api_bridge.enqueue_broadcast(
                        {"type": "PC_STATUS_UPDATE", "pc": snapshot_pc(entry)}
                    )

            await api_bridge.enqueue_broadcast(
                {
                    "type": "EVENT",
                    "pc_id": pc_id,
                    "event_type": event_type,
                    "flag_level": flag_level,
                    "reason": reason,
                    "timestamp": timestamp,
                    "data": data,
                }
            )
    except (asyncio.IncompleteReadError, ConnectionResetError, OSError) as exc:
        logger.info("Client disconnected: %s", exc)
    finally:
        if pc_id:
            session_manager.disconnect_pc(pc_id)
            entry = session_manager.pcs.get(pc_id, {})
            await loop.run_in_executor(
                None,
                db.update_pc_status,
                pc_id,
                "DISCONNECTED",
                entry.get("flag_level", "CLEAN"),
            )
            await api_bridge.enqueue_broadcast(
                {
                    "type": "PC_STATUS_UPDATE",
                    "pc": snapshot_pc({"pc_id": pc_id, **entry, "status": "DISCONNECTED"}),
                }
            )
        try:
            writer.close()
            await writer.wait_closed()
        except (ConnectionResetError, OSError):
            # Peer already gone; nothing to clean up.
            pass


async def main() -> None:
    """Start the TCP server, API bridge, and heartbeat monitor."""
    configure_logging(config.SERVER_LOG_PATH)
    await api_bridge.start()
    server = await asyncio.start_server(
        handle_client,
        config.TCP_HOST,
        config.SERVER_PORT,
        limit=config.MAX_MESSAGE_BYTES,
    )
    logger.info(
        "Agent TCP server listening on %s:%s", config.TCP_HOST, config.SERVER_PORT)
    heartbeat_task = asyncio.create_task(
        session_manager.run_heartbeat_monitor(
            db, alert_engine, api_bridge.enqueue_broadcast)
    )
    async with server:
        await asyncio.gather(server.serve_forever(), heartbeat_task)


if __name__ == "__main__":
    asyncio.run(main())
