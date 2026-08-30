"""Unit tests for the SQLite persistence layer."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db import Database  # noqa: E402


def _make_db(tmp_path):
    return Database(str(tmp_path / "test.db"))


def test_upsert_and_fetch_pc(tmp_path):
    db = _make_db(tmp_path)
    db.upsert_pc("pc-1", "host-1", 1700000000.0)
    pcs = db.get_all_pcs()
    assert len(pcs) == 1
    assert pcs[0]["pc_id"] == "pc-1"
    assert pcs[0]["status"] == "CONNECTED"


def test_upsert_pc_is_idempotent(tmp_path):
    db = _make_db(tmp_path)
    db.upsert_pc("pc-1", "host-1", 1700000000.0)
    db.upsert_pc("pc-1", "host-1b", 1700000100.0)
    pcs = db.get_all_pcs()
    assert len(pcs) == 1
    assert pcs[0]["hostname"] == "host-1b"


def test_insert_and_read_events_roundtrips_data(tmp_path):
    db = _make_db(tmp_path)
    db.upsert_pc("pc-1", "host-1", 1700000000.0)
    db.insert_event("pc-1", "WINDOW_SWITCH", 1700000001.0,
                    {"window_title": "Chrome"}, "YELLOW")
    events = db.get_events_for_pc("pc-1")
    assert len(events) == 1
    assert events[0]["event_type"] == "WINDOW_SWITCH"
    assert events[0]["flag_level"] == "YELLOW"
    assert events[0]["data"]["window_title"] == "Chrome"


def test_update_identity_and_status(tmp_path):
    db = _make_db(tmp_path)
    db.upsert_pc("pc-1", "host-1", 1700000000.0)
    db.update_pc_identity("pc-1", student_id="STU-9", client_ip="10.0.0.5")
    db.update_pc_status("pc-1", "DISCONNECTED", "RED")
    pc = db.get_all_pcs()[0]
    assert pc["student_id"] == "STU-9"
    assert pc["client_ip"] == "10.0.0.5"
    assert pc["status"] == "DISCONNECTED"
    assert pc["flag_level"] == "RED"


def test_export_session_json_writes_file(tmp_path):
    db = _make_db(tmp_path)
    db.upsert_pc("pc-1", "host-1", 1700000000.0)
    db.insert_event("pc-1", "SCREENSHOT", 1700000002.0, {"trigger": "PERIODIC"}, "CLEAN")
    out = tmp_path / "export.json"
    db.export_session_json(str(out))
    assert out.exists()
    import json
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert "pcs" in payload and "events" in payload
    assert payload["events"][0]["data"]["trigger"] == "PERIODIC"
