"""SQLite persistence layer for the Lab Exam Monitor server."""

from __future__ import annotations

import json
import base64
import html
import mimetypes
import os
import sqlite3
import threading
import time
from typing import Any, Dict, List


class Database:
    """SQLite wrapper for session metadata, events, and screenshots."""

    def __init__(self, db_path: str) -> None:
        """Open the database connection and initialize the schema."""
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._create_schema()

    def _create_schema(self) -> None:
        """Create required tables when they do not exist."""
        schema = """
        CREATE TABLE IF NOT EXISTS pcs (
            pc_id TEXT PRIMARY KEY,
            hostname TEXT,
            first_seen REAL,
            last_seen REAL,
            status TEXT DEFAULT 'CONNECTED',
            flag_level TEXT DEFAULT 'CLEAN'
        );

        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pc_id TEXT,
            event_type TEXT,
            timestamp REAL,
            data TEXT,
            flag_level TEXT DEFAULT 'CLEAN',
            FOREIGN KEY (pc_id) REFERENCES pcs(pc_id)
        );

        CREATE TABLE IF NOT EXISTS screenshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pc_id TEXT,
            timestamp REAL,
            file_path TEXT,
            trigger_event TEXT,
            FOREIGN KEY (pc_id) REFERENCES pcs(pc_id)
        );

        CREATE TABLE IF NOT EXISTS session_meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """
        with self._conn:
            self._conn.executescript(schema)
        self._ensure_column("pcs", "student_id TEXT")
        self._ensure_column("pcs", "client_ip TEXT")
        self._ensure_column("pcs", "latest_screenshot_path TEXT")
        self._ensure_column("pcs", "latest_screenshot_at REAL")

    def _ensure_column(self, table: str, column_definition: str) -> None:
        """Add a column to an existing table if it is missing."""
        column_name = column_definition.split()[0]
        cursor = self._conn.execute(f"PRAGMA table_info({table})")
        existing = {row[1] for row in cursor.fetchall()}
        if column_name in existing:
            return
        with self._conn:
            self._conn.execute(
                f"ALTER TABLE {table} ADD COLUMN {column_definition}")

    def upsert_pc(self, pc_id: str, hostname: str, timestamp: float) -> None:
        """Insert or update a PC record."""
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO pcs (pc_id, hostname, first_seen, last_seen, status, flag_level)
                VALUES (?, ?, ?, ?, 'CONNECTED', 'CLEAN')
                ON CONFLICT(pc_id) DO UPDATE SET
                    hostname = excluded.hostname,
                    last_seen = excluded.last_seen,
                    status = 'CONNECTED'
                """,
                (pc_id, hostname, timestamp, timestamp),
            )

    def update_pc_identity(
        self, pc_id: str, student_id: str | None = None, client_ip: str | None = None
    ) -> None:
        """Update the student identity and client IP for a PC."""
        assignments = []
        values: list[Any] = []
        if student_id is not None:
            assignments.append("student_id = ?")
            values.append(student_id)
        if client_ip is not None:
            assignments.append("client_ip = ?")
            values.append(client_ip)
        if not assignments:
            return
        values.append(pc_id)
        with self._lock, self._conn:
            self._conn.execute(
                f"UPDATE pcs SET {', '.join(assignments)} WHERE pc_id = ?",
                tuple(values),
            )

    def update_pc_latest_screenshot(
        self, pc_id: str, file_path: str, timestamp: float
    ) -> None:
        """Store the latest screenshot path and capture time for a PC."""
        with self._lock, self._conn:
            self._conn.execute(
                """
                UPDATE pcs
                SET latest_screenshot_path = ?, latest_screenshot_at = ?
                WHERE pc_id = ?
                """,
                (file_path, timestamp, pc_id),
            )

    def update_pc_status(self, pc_id: str, status: str, flag_level: str | None = None) -> None:
        """Update the status and optionally the flag level for a PC."""
        with self._lock, self._conn:
            if flag_level is None:
                self._conn.execute(
                    "UPDATE pcs SET status = ? WHERE pc_id = ?",
                    (status, pc_id),
                )
            else:
                self._conn.execute(
                    "UPDATE pcs SET status = ?, flag_level = ? WHERE pc_id = ?",
                    (status, flag_level, pc_id),
                )

    def update_pc_last_seen(self, pc_id: str, timestamp: float) -> None:
        """Update the last seen timestamp for a PC."""
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE pcs SET last_seen = ? WHERE pc_id = ?",
                (timestamp, pc_id),
            )

    def insert_event(
        self, pc_id: str, event_type: str, timestamp: float, data_dict: dict, flag_level: str
    ) -> None:
        """Insert an event row into the database."""
        payload = json.dumps(data_dict or {})
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO events (pc_id, event_type, timestamp, data, flag_level)
                VALUES (?, ?, ?, ?, ?)
                """,
                (pc_id, event_type, timestamp, payload, flag_level),
            )

    def insert_screenshot(
        self, pc_id: str, timestamp: float, file_path: str, trigger_event: str
    ) -> None:
        """Insert a screenshot row into the database."""
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO screenshots (pc_id, timestamp, file_path, trigger_event)
                VALUES (?, ?, ?, ?)
                """,
                (pc_id, timestamp, file_path, trigger_event),
            )

    def get_all_pcs(self) -> List[Dict[str, Any]]:
        """Return all PC records as dictionaries."""
        cursor = self._conn.execute("SELECT * FROM pcs")
        return [self._row_to_dict(row) for row in cursor.fetchall()]

    def get_events_for_pc(self, pc_id: str, limit: int = 200) -> List[Dict[str, Any]]:
        """Return recent events for a single PC."""
        cursor = self._conn.execute(
            """
            SELECT * FROM events
            WHERE pc_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (pc_id, limit),
        )
        results = []
        for row in cursor.fetchall():
            data = row["data"]
            parsed = json.loads(data) if data else {}
            item = self._row_to_dict(row)
            item["data"] = parsed
            results.append(item)
        return results

    def get_all_events(self, limit: int = 500) -> List[Dict[str, Any]]:
        """Return the most recent events across all PCs."""
        cursor = self._conn.execute(
            """
            SELECT * FROM events
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (limit,),
        )
        results = []
        for row in cursor.fetchall():
            data = row["data"]
            parsed = json.loads(data) if data else {}
            item = self._row_to_dict(row)
            item["data"] = parsed
            results.append(item)
        return results

    def get_screenshots_for_pc(self, pc_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Return recent screenshot records for a single PC."""
        cursor = self._conn.execute(
            """
            SELECT * FROM screenshots
            WHERE pc_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (pc_id, limit),
        )
        return [self._row_to_dict(row) for row in cursor.fetchall()]

    def export_session_json(self, output_path: str) -> None:
        """Export all session data to a JSON file."""
        pcs = self.get_all_pcs()
        student_map = {pc["pc_id"]: pc.get("student_id") for pc in pcs}
        data = {
            "pcs": pcs,
            "events": self._conn.execute("SELECT * FROM events").fetchall(),
            "screenshots": self._conn.execute("SELECT * FROM screenshots").fetchall(),
            "session_meta": self._conn.execute("SELECT * FROM session_meta").fetchall(),
        }
        events = [self._row_to_dict(row) for row in data["events"]]
        for event in events:
            raw = event.get("data")
            event["data"] = json.loads(raw) if raw else {}
            event["student_id"] = student_map.get(event.get("pc_id"))
        screenshots = [self._row_to_dict(row) for row in data["screenshots"]]
        for screenshot in screenshots:
            screenshot["student_id"] = student_map.get(screenshot.get("pc_id"))
        serializable = {
            "pcs": data["pcs"],
            "events": events,
            "screenshots": screenshots,
            "session_meta": [self._row_to_dict(row) for row in data["session_meta"]],
        }
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(serializable, handle, indent=2)

    def export_session_report(self, output_path: str, session_name: str = "") -> None:
        """Export a human-friendly HTML session report."""
        pcs = self.get_all_pcs()
        events = self.get_all_events(limit=250)
        screenshots = {pc["pc_id"]: self.get_screenshots_for_pc(pc["pc_id"], limit=1)
                       for pc in pcs}

        total_pcs = len(pcs)
        connected_pcs = sum(1 for pc in pcs if pc.get("status") == "CONNECTED")
        red_flags = sum(1 for pc in pcs if pc.get("flag_level") == "RED")
        yellow_flags = sum(1 for pc in pcs if pc.get("flag_level") == "YELLOW")

        def safe(value: Any) -> str:
            return html.escape(str(value if value is not None else ""))

        def format_time(timestamp: float | int | None) -> str:
            if not timestamp:
                return "-"
            try:
                return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(float(timestamp)))
            except Exception:
                return safe(timestamp)

        def screenshot_data_uri(file_path: str) -> str:
            if not file_path or not os.path.exists(file_path):
                return ""
            mime_type = mimetypes.guess_type(
                file_path)[0] or "application/octet-stream"
            with open(file_path, "rb") as handle:
                encoded = base64.b64encode(handle.read()).decode("ascii")
            return f"data:{mime_type};base64,{encoded}"

        summary_rows = []
        for pc in pcs:
            latest = screenshots.get(pc["pc_id"], [])
            latest_row = latest[0] if latest else {}
            latest_path = latest_row.get("file_path") or pc.get(
                "latest_screenshot_path", "")
            image_uri = screenshot_data_uri(latest_path)
            summary_rows.append(
                f"""
                <tr>
                    <td>{safe(pc.get('student_id') or 'Unassigned')}</td>
                    <td>{safe(pc.get('pc_id'))}</td>
                    <td>{safe(pc.get('client_ip') or 'Unknown')}</td>
                    <td>{safe(pc.get('status'))}</td>
                    <td><span class='pill {safe(pc.get('flag_level') or 'CLEAN').lower()}'>{safe(pc.get('flag_level') or 'CLEAN')}</span></td>
                    <td>{format_time(pc.get('last_heartbeat'))}</td>
                    <td>{format_time(pc.get('latest_screenshot_at'))}</td>
                    <td>{f"<img src='{image_uri}' alt='Latest screenshot' class='thumb' />" if image_uri else '<span class="muted">No screenshot</span>'}</td>
                </tr>
                """
            )

        student_map = {pc["pc_id"]: pc.get("student_id") for pc in pcs}
        event_rows = []
        for event in events:
            event_rows.append(
                f"""
                <tr>
                    <td>{format_time(event.get('timestamp'))}</td>
                    <td>{safe(student_map.get(event.get('pc_id')) or 'Unassigned')}</td>
                    <td>{safe(event.get('pc_id'))}</td>
                    <td>{safe(event.get('event_type'))}</td>
                    <td><span class='pill {safe(event.get('flag_level') or 'CLEAN').lower()}'>{safe(event.get('flag_level') or 'CLEAN')}</span></td>
                    <td>{safe(event.get('data'))}</td>
                </tr>
                """
            )

        report_title = session_name or "Lab Exam Monitor Session Report"
        html_content = f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{safe(report_title)}</title>
    <style>
        body {{ font-family: Segoe UI, Arial, sans-serif; margin: 0; background: #0f172a; color: #e2e8f0; }}
        .wrap {{ max-width: 1280px; margin: 0 auto; padding: 24px; }}
        .hero {{ background: linear-gradient(135deg, #111827, #0f766e); border-radius: 24px; padding: 24px; box-shadow: 0 20px 50px rgba(0,0,0,.35); }}
        .hero h1 {{ margin: 0 0 8px; font-size: 32px; }}
        .hero p {{ margin: 0; color: #cbd5e1; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin: 24px 0; }}
        .stat {{ background: #111827; border: 1px solid #1f2937; border-radius: 18px; padding: 16px; }}
        .stat .label {{ color: #94a3b8; font-size: 12px; text-transform: uppercase; letter-spacing: .08em; }}
        .stat .value {{ font-size: 28px; font-weight: 700; margin-top: 6px; }}
        table {{ width: 100%; border-collapse: collapse; background: #111827; border-radius: 18px; overflow: hidden; }}
        th, td {{ padding: 12px 14px; border-bottom: 1px solid #1f2937; vertical-align: top; text-align: left; font-size: 14px; }}
        th {{ background: #0b1120; color: #cbd5e1; font-size: 12px; text-transform: uppercase; letter-spacing: .08em; }}
        tr:hover td {{ background: rgba(255,255,255,.02); }}
        .section {{ margin-top: 28px; }}
        .section h2 {{ margin: 0 0 12px; font-size: 22px; }}
        .pill {{ display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; color: #0f172a; background: #e2e8f0; }}
        .pill.red {{ background: #fecaca; }}
        .pill.yellow {{ background: #fde68a; }}
        .pill.clean {{ background: #bbf7d0; }}
        .thumb {{ width: 160px; height: 90px; object-fit: cover; border-radius: 12px; border: 1px solid #334155; display: block; }}
        .muted {{ color: #94a3b8; }}
        .grid {{ display: grid; gap: 16px; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); }}
        .card {{ background: #111827; border: 1px solid #1f2937; border-radius: 18px; padding: 16px; }}
        .card h3 {{ margin: 0 0 8px; }}
        .small {{ color: #94a3b8; font-size: 12px; }}
        .footer {{ margin: 28px 0 0; color: #94a3b8; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="wrap">
        <div class="hero">
            <h1>{safe(report_title)}</h1>
            <p>A readable summary of the current lab exam session.</p>
        </div>

        <div class="stats">
            <div class="stat"><div class="label">Total PCs</div><div class="value">{total_pcs}</div></div>
            <div class="stat"><div class="label">Connected</div><div class="value">{connected_pcs}</div></div>
            <div class="stat"><div class="label">Red Flags</div><div class="value">{red_flags}</div></div>
            <div class="stat"><div class="label">Yellow Flags</div><div class="value">{yellow_flags}</div></div>
        </div>

        <div class="section">
            <h2>Students and Computers</h2>
            <table>
                <thead>
                    <tr>
                        <th>Student</th>
                        <th>Computer</th>
                        <th>IP Address</th>
                        <th>Status</th>
                        <th>Flag</th>
                        <th>Last Heartbeat</th>
                        <th>Latest Screenshot</th>
                        <th>Preview</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(summary_rows) if summary_rows else '<tr><td colspan="8" class="muted">No computers recorded yet.</td></tr>'}
                </tbody>
            </table>
        </div>

        <div class="section">
            <h2>Recent Events</h2>
            <table>
                <thead>
                    <tr>
                        <th>Time</th>
                        <th>Student</th>
                        <th>Computer</th>
                        <th>Event</th>
                        <th>Flag</th>
                        <th>Details</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(event_rows) if event_rows else '<tr><td colspan="6" class="muted">No events recorded yet.</td></tr>'}
                </tbody>
            </table>
        </div>

        <div class="footer">Exported at {format_time(time.time())}</div>
    </div>
</body>
</html>"""
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(html_content)

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        """Convert a sqlite3.Row into a standard dictionary."""
        return {key: row[key] for key in row.keys()}
