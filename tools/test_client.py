"""Simple test client to exercise the MonitorClient against the teacher server.

Run this script to send a few events (heartbeat, window switch, clipboard) and
keep the client running to demonstrate heartbeats and buffering.
"""
import os
import sys
import threading
import time
import base64

# Ensure the agent folder is on sys.path before importing its modules so its
# local `config` module can be imported as a top-level module.
ROOT = os.path.dirname(os.path.dirname(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
AGENT_DIR = os.path.join(ROOT, "agent")
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

from client import MonitorClient  # noqa: E402  (import after sys.path setup)


def main():
    client = MonitorClient(
        "127.0.0.1", 9090, pc_id="test-pc-001", student_id="TEST-STUDENT-001"
    )
    # Start the connect loop in a background thread (same pattern as the service)
    t = threading.Thread(target=client.connect,
                         name="TestClientConnect", daemon=True)
    t.start()
    # Wait a short time for the background connect attempts
    connected = client.wait_for_connection(5.0)
    print(f"Connected: {connected}")

    # Send a window switch event
    client.send_event("WINDOW_SWITCH", {"window_title": "Test - Browser"})
    # Send a clipboard copy event
    client.send_event("CLIPBOARD_COPY", {
                      "source_window": "Test - Editor", "text_hash": "abc123"})

    # Send a visible screenshot payload so the dashboard screenshot viewer has something to render.
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='1280' height='720'>"
        "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
        "<stop offset='0%' stop-color='#111827'/><stop offset='100%' stop-color='#7c3aed'/>"
        "</linearGradient></defs>"
        "<rect width='1280' height='720' fill='url(#g)'/>"
        "<circle cx='1040' cy='160' r='92' fill='rgba(255,255,255,0.18)'/>"
        "<rect x='80' y='80' width='1120' height='560' rx='28' fill='rgba(0,0,0,0.18)' stroke='white' stroke-opacity='0.22'/>"
        "<text x='120' y='190' fill='white' font-size='78' font-family='Arial, sans-serif' font-weight='700'>LOCAL TEST SCREENSHOT</text>"
        "<text x='120' y='280' fill='#e0f2fe' font-size='34' font-family='Arial, sans-serif'>Lab Exam Monitor validation</text>"
        "<text x='120' y='360' fill='#d8b4fe' font-size='30' font-family='Arial, sans-serif'>This is a visible screenshot placeholder.</text>"
        "<text x='120' y='430' fill='#a7f3d0' font-size='26' font-family='Arial, sans-serif'>If you can read this, screenshots are working.</text>"
        "</svg>"
    )
    svg_b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    client.send_event(
        "SCREENSHOT", {"image_b64": svg_b64, "trigger": "MANUAL_TEST"})

    print("Sent test events; client will keep running and emitting heartbeats.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping test client")
        client.disconnect()


if __name__ == "__main__":
    main()
