import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB = Path(__file__).parent / "roadsense.db"


@contextmanager
def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()


with connect() as con:
    con.execute("""CREATE TABLE IF NOT EXISTS reports(
        id INTEGER PRIMARY KEY, image_path TEXT, latitude REAL, longitude REAL,
        detections_json TEXT, severity TEXT, priority_score REAL, complaint_text TEXT,
        status TEXT DEFAULT 'New', confirmations INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")


def list_reports():
    with connect() as con:
        rows = con.execute("SELECT * FROM reports ORDER BY priority_score DESC").fetchall()
    return [{**dict(r), "detections": json.loads(r["detections_json"])} for r in rows]


def add_report(a, lat, lng, text):
    with connect() as con:
        return con.execute(
            "INSERT INTO reports(image_path, latitude, longitude, detections_json, severity,"
            " priority_score, complaint_text) VALUES (?,?,?,?,?,?,?)",
            (a["image_path"], lat, lng, json.dumps(a["detections"]),
             a["severity"], a["priority_score"], text)).lastrowid


def confirm(report_id):
    with connect() as con:
        return con.execute("UPDATE reports SET confirmations = confirmations + 1 WHERE id = ?",
                           (report_id,)).rowcount


def set_status(report_id, status):
    with connect() as con:
        return con.execute("UPDATE reports SET status = ? WHERE id = ?", (status, report_id)).rowcount
