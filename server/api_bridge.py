"""HTTP and WebSocket bridge for the teacher dashboard."""

from __future__ import annotations

import asyncio
import os
import time
from typing import Any, Dict, Set

from aiohttp import web

import config
from screenshot_store import is_within_directory


@web.middleware
async def cors_middleware(request: web.Request, handler):
    """Add permissive CORS headers for the local dashboard during development."""
    if request.method == "OPTIONS":
        response = web.Response(status=204)
    else:
        response = await handler(request)

    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Max-Age"] = "86400"
    return response


class ApiBridge:
    """Exposes HTTP endpoints and broadcasts events to dashboard clients."""

    def __init__(self, db: Any, session_manager: Any, screenshot_store: Any) -> None:
        """Initialize the API bridge and its routes."""
        self.db = db
        self.session_manager = session_manager
        self.screenshot_store = screenshot_store
        self.ws_clients: Set[web.WebSocketResponse] = set()
        # Bounded so an unattended session with no live dashboard client cannot
        # grow memory without limit; oldest messages are dropped on overflow.
        self.queue: asyncio.Queue[Dict[str, Any]] = asyncio.Queue(maxsize=2000)
        self.app = web.Application(middlewares=[cors_middleware])
        self._setup_routes()
        self._broadcast_task: asyncio.Task | None = None

    def _setup_routes(self) -> None:
        """Register HTTP and WebSocket routes."""
        self.app.add_routes(
            [
                web.get("/pcs", self.handle_pcs),
                web.get("/pcs/{pc_id}/events", self.handle_pc_events),
                web.get("/pcs/{pc_id}/screenshots",
                        self.handle_pc_screenshots),
                web.get("/screenshot", self.handle_screenshot),
                web.get("/session/state", self.handle_session_state),
                web.post("/session/start", self.handle_session_start),
                web.post("/session/stop", self.handle_session_stop),
                web.post("/session/export", self.handle_export_session),
                web.get("/session/stats", self.handle_session_stats),
                web.post("/config", self.handle_config_update),
                web.get("/ws", self.handle_ws),
            ]
        )

    async def start(self) -> None:
        """Start the aiohttp server and the broadcast loop."""
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, config.API_HOST, config.API_PORT)
        await site.start()
        self._broadcast_task = asyncio.create_task(self._broadcast_loop())

    async def enqueue_broadcast(self, message: Dict[str, Any]) -> None:
        """Queue a message for broadcast to WebSocket clients.

        Non-blocking: if the queue is full (no client is draining it), the
        oldest message is dropped so the event pipeline is never stalled.
        """
        try:
            self.queue.put_nowait(message)
        except asyncio.QueueFull:
            try:
                self.queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
            try:
                self.queue.put_nowait(message)
            except asyncio.QueueFull:
                pass

    async def handle_pcs(self, request: web.Request) -> web.Response:
        """Return the current PC snapshot."""
        return web.json_response(self.session_manager.get_snapshot())

    async def handle_pc_events(self, request: web.Request) -> web.Response:
        """Return recent events for a given PC."""
        pc_id = request.match_info["pc_id"]
        loop = asyncio.get_running_loop()
        events = await loop.run_in_executor(None, self.db.get_events_for_pc, pc_id)
        return web.json_response(events)

    async def handle_pc_screenshots(self, request: web.Request) -> web.Response:
        """Return recent screenshots for a given PC."""
        pc_id = request.match_info["pc_id"]
        loop = asyncio.get_running_loop()
        screenshots = await loop.run_in_executor(
            None, self.db.get_screenshots_for_pc, pc_id
        )
        return web.json_response(screenshots)

    async def handle_session_state(self, request: web.Request) -> web.Response:
        """Return the current session active/inactive state."""
        return web.json_response(self.session_manager.get_session_state())

    async def handle_session_start(self, request: web.Request) -> web.Response:
        """Start the session and notify dashboard clients."""
        try:
            payload = await request.json()
        except Exception:
            payload = {}
        session_name = payload.get("session_name") if isinstance(
            payload, dict) else None
        state = self.session_manager.start_session(session_name)
        await self.enqueue_broadcast({"type": "SESSION_STATE_UPDATE", "session": state})
        return web.json_response({"status": "ok", "session": state})

    async def handle_session_stop(self, request: web.Request) -> web.Response:
        """Stop the session, disconnect clients, and notify dashboard clients."""
        state = await self.session_manager.stop_session()
        for pc in self.session_manager.get_snapshot():
            await self.enqueue_broadcast({"type": "PC_STATUS_UPDATE", "pc": pc})
        await self.enqueue_broadcast({"type": "SESSION_STATE_UPDATE", "session": state})
        return web.json_response({"status": "ok", "session": state})

    async def handle_screenshot(self, request: web.Request) -> web.Response:
        """Serve a screenshot image file from within the screenshots directory.

        The path is validated to stay inside ``SCREENSHOTS_DIR`` so an arbitrary
        file on the teacher machine cannot be read through this endpoint.
        """
        file_path = request.query.get("path")
        if not file_path:
            return web.json_response({"error": "not_found"}, status=404)

        if not is_within_directory(config.SCREENSHOTS_DIR, file_path):
            return web.json_response({"error": "forbidden"}, status=403)
        requested = os.path.realpath(file_path)
        if not os.path.isfile(requested):
            return web.json_response({"error": "not_found"}, status=404)
        return web.FileResponse(requested)

    async def handle_export_session(self, request: web.Request) -> web.Response:
        """Export the session data to JSON on disk."""
        try:
            payload = await request.json()
        except Exception:
            payload = {}
        export_path = payload.get("path") if isinstance(
            payload, dict) else None
        if not export_path:
            export_path = os.path.join(
                config.BASE_DIR, f"{config.EXPORT_PREFIX}_{int(time.time())}.json")
        elif not os.path.isabs(export_path):
            export_path = os.path.join(config.BASE_DIR, export_path)

        report_path = export_path.rsplit(".", 1)[0] + ".html"

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, self.db.export_session_json, export_path)
        await loop.run_in_executor(
            None,
            self.db.export_session_report,
            report_path,
            self.session_manager.session_name,
        )
        return web.json_response({"status": "ok", "path": report_path, "json_path": export_path})

    async def handle_session_stats(self, request: web.Request) -> web.Response:
        """Return session statistics for the status bar."""
        snapshot = self.session_manager.get_snapshot()
        total_pcs = len(snapshot)
        connected = sum(1 for pc in snapshot if pc.get(
            "status") == "CONNECTED")
        red_flags = sum(1 for pc in snapshot if pc.get("flag_level") == "RED")
        yellow_flags = sum(1 for pc in snapshot if pc.get(
            "flag_level") == "YELLOW")
        flagged = red_flags + yellow_flags
        return web.json_response(
            {
                "total_pcs": total_pcs,
                "connected_pcs": connected,
                "flagged_pcs": flagged,
                "red_flags": red_flags,
                "yellow_flags": yellow_flags,
            }
        )

    async def handle_config_update(self, request: web.Request) -> web.Response:
        """Update runtime configuration values."""
        try:
            payload = await request.json()
        except Exception:
            payload = {}
        updated = config.update_runtime_config(
            payload if isinstance(payload, dict) else {})
        return web.json_response({"status": "ok", "config": updated})

    async def handle_ws(self, request: web.Request) -> web.StreamResponse:
        """Accept WebSocket connections from the dashboard."""
        websocket = web.WebSocketResponse()
        await websocket.prepare(request)
        self.ws_clients.add(websocket)
        try:
            async for _ in websocket:
                pass
        finally:
            self.ws_clients.discard(websocket)
        return websocket

    async def _broadcast_loop(self) -> None:
        """Forward queued messages to all WebSocket clients."""
        while True:
            message = await self.queue.get()
            dead_clients = []
            for ws in self.ws_clients:
                if ws.closed:
                    dead_clients.append(ws)
                    continue
                try:
                    await ws.send_json(message)
                except Exception:
                    dead_clients.append(ws)
            for ws in dead_clients:
                self.ws_clients.discard(ws)
