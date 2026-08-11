"""
db.py
-----
Handles the SQLite database: creating the table, inserting parsed
log events, and querying/updating data for the dashboard API.

SQLite is used because it needs zero setup (no server to install) -
the whole database lives in one file, soc.db, next to this script.
"""

import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).parent / "soc.db"

EDITABLE_FIELDS = {"event_type", "severity", "src_ip", "dst_ip", "user", "country", "status", "notes"}


def _now_str():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the events table if it doesn't exist. Also runs a small
    migration check so that if this file is ever pointed at an older
    database missing newer columns, it upgrades it automatically
    instead of silently failing."""
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            event_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            src_ip TEXT,
            dst_ip TEXT,
            user TEXT,
            country TEXT,
            status TEXT DEFAULT 'open',
            notes TEXT DEFAULT '',
            updated_at TEXT DEFAULT ''
        )
        """
    )
    existing_cols = {row["name"] for row in conn.execute("PRAGMA table_info(events)")}
    if "status" not in existing_cols:
        conn.execute("ALTER TABLE events ADD COLUMN status TEXT DEFAULT 'open'")
    if "notes" not in existing_cols:
        conn.execute("ALTER TABLE events ADD COLUMN notes TEXT DEFAULT ''")
    if "updated_at" not in existing_cols:
        conn.execute("ALTER TABLE events ADD COLUMN updated_at TEXT DEFAULT ''")
    conn.commit()
    conn.close()


def clear_events():
    conn = get_connection()
    conn.execute("DELETE FROM events")
    conn.commit()
    conn.close()


def insert_events_bulk(events):
    conn = get_connection()
    conn.executemany(
        """
        INSERT INTO events (timestamp, event_type, severity, src_ip, dst_ip, user, country)
        VALUES (:timestamp, :event_type, :severity, :src_ip, :dst_ip, :user, :country)
        """,
        events,
    )
    conn.commit()
    conn.close()


def get_events(severity=None, event_type=None, search=None, sort_by="time", limit=200):
    conn = get_connection()
    query = "SELECT * FROM events WHERE 1=1"
    params = []
    if severity:
        query += " AND severity = ?"
        params.append(severity)
    if event_type:
        query += " AND event_type = ?"
        params.append(event_type)
    if search:
        query += """ AND (
            CAST(id AS TEXT) LIKE ? OR src_ip LIKE ? OR dst_ip LIKE ?
            OR user LIKE ? OR event_type LIKE ? OR country LIKE ? OR notes LIKE ?
        )"""
        like = f"%{search}%"
        params.extend([like] * 7)

    if sort_by == "edited":
        query += " ORDER BY (updated_at = '') ASC, updated_at DESC, timestamp DESC"
    else:
        query += " ORDER BY timestamp DESC"

    query += " LIMIT ?"
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_event(event_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_related_events(src_ip, exclude_id, limit=20):
    """Other alerts from the same source IP - useful for spotting multi-stage attacks."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM events WHERE src_ip = ? AND id != ? ORDER BY timestamp DESC LIMIT ?",
        (src_ip, exclude_id, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_event(event_id, fields):
    """Edit one or more fields on a log entry (severity, IPs, notes, status, etc.).
    Automatically stamps updated_at so edited alerts can be sorted to the top."""
    updates = {k: v for k, v in fields.items() if k in EDITABLE_FIELDS}
    if not updates:
        return False
    updates["updated_at"] = _now_str()
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [event_id]
    conn = get_connection()
    conn.execute(f"UPDATE events SET {set_clause} WHERE id = ?", values)
    conn.commit()
    conn.close()
    return True


def get_stats():
    conn = get_connection()

    total = conn.execute("SELECT COUNT(*) c FROM events").fetchone()["c"]
    open_count = conn.execute("SELECT COUNT(*) c FROM events WHERE status = 'open'").fetchone()["c"]

    by_severity = conn.execute(
        "SELECT severity, COUNT(*) c FROM events GROUP BY severity"
    ).fetchall()

    by_type = conn.execute(
        "SELECT event_type, COUNT(*) c FROM events GROUP BY event_type ORDER BY c DESC"
    ).fetchall()

    top_src_ips = conn.execute(
        "SELECT src_ip, COUNT(*) c FROM events GROUP BY src_ip ORDER BY c DESC LIMIT 5"
    ).fetchall()

    top_countries = conn.execute(
        "SELECT country, COUNT(*) c FROM events GROUP BY country ORDER BY c DESC LIMIT 5"
    ).fetchall()

    timeline = conn.execute(
        """
        SELECT substr(timestamp, 1, 13) as hour, COUNT(*) c
        FROM events GROUP BY hour ORDER BY hour ASC
        """
    ).fetchall()

    conn.close()

    return {
        "total": total,
        "open": open_count,
        "by_severity": [dict(r) for r in by_severity],
        "by_type": [dict(r) for r in by_type],
        "top_src_ips": [dict(r) for r in top_src_ips],
        "top_countries": [dict(r) for r in top_countries],
        "timeline": [dict(r) for r in timeline],
    }
