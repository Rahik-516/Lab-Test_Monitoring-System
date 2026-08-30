"""One-shot helper to send a single test event to the local teacher server.

This utility is useful for smoke-testing the event pipeline without needing a
separate live agent service.
"""
from __future__ import annotations

import argparse
import base64
import os
import sys
import threading
import time

# Make the agent package importable before importing its modules.
ROOT = os.path.dirname(os.path.dirname(__file__))
AGENT_DIR = os.path.join(ROOT, "agent")
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

from client import MonitorClient  # noqa: E402  (import after sys.path setup)


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pc-id", default="test-pc-001",
                        help="PC id to report")
    parser.add_argument("--teacher-ip", default="127.0.0.1",
                        help="Teacher server IP")
    parser.add_argument("--teacher-port", type=int,
                        default=9090, help="Teacher server port")
    parser.add_argument(
        "--event-type", default="PROCESS_STARTED", help="Event type to send")
    parser.add_argument("--process-name", default="chrome.exe",
                        help="Process name for PROCESS_STARTED")
    parser.add_argument("--window-title", default="Google Chrome",
                        help="Window title for WINDOW_SWITCH")
    parser.add_argument("--clipboard-text", default="Sample copied text for test",
                        help="Clipboard content for CLIPBOARD_COPY")
    parser.add_argument("--screenshot-trigger",
                        default="MANUAL_TEST", help="Trigger label for SCREENSHOT")
    return parser


def build_payload(args: argparse.Namespace) -> dict:
    """Build the payload for the requested event type."""
    if args.event_type == "PROCESS_STARTED":
        return {
            "process_name": args.process_name,
            "is_blacklisted": True,
        }
    if args.event_type == "WINDOW_SWITCH":
        return {
            "window_title": args.window_title,
            "is_suspicious": True,
        }
    if args.event_type == "CLIPBOARD_COPY":
        return {
            "source_window": args.window_title,
            "content_length": len(args.clipboard_text),
            "text_hash": str(abs(hash(args.clipboard_text)))[:12],
        }
    if args.event_type == "SCREENSHOT":
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' width='1280' height='720'>"
            "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
            "<stop offset='0%' stop-color='#0f172a'/><stop offset='100%' stop-color='#0f766e'/>"
            "</linearGradient></defs>"
            "<rect width='1280' height='720' fill='url(#g)'/>"
            "<rect x='60' y='60' width='1160' height='600' rx='32' fill='rgba(255,255,255,0.08)' stroke='white' stroke-opacity='0.25'/>"
            "<text x='100' y='180' fill='white' font-size='72' font-family='Arial, sans-serif' font-weight='700'>TEST SCREENSHOT</text>"
            "<text x='100' y='260' fill='#cbd5e1' font-size='34' font-family='Arial, sans-serif'>Lab Exam Monitor local validation</text>"
            f"<text x='100' y='340' fill='#a7f3d0' font-size='28' font-family='Arial, sans-serif'>{args.screenshot_trigger}</text>"
            "</svg>"
        )
        return {
            "image_b64": base64.b64encode(svg.encode("utf-8")).decode("ascii"),
            "trigger": args.screenshot_trigger,
        }
    return {}


def main() -> int:
    """Connect to the local server and send a single test event."""
    parser = build_parser()
    args = parser.parse_args()

    client = MonitorClient(
        args.teacher_ip,
        args.teacher_port,
        args.pc_id,
        student_id="TEST-STUDENT-001",
    )
    connect_thread = threading.Thread(target=client.connect, daemon=True)
    connect_thread.start()

    if not client.wait_for_connection(10):
        print("Failed to connect to teacher server.")
        client.disconnect()
        return 1

    payload = build_payload(args)
    client.send_event(args.event_type, payload)
    print(f"Sent {args.event_type} for {args.pc_id}: {payload}")

    time.sleep(1)
    client.disconnect()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
