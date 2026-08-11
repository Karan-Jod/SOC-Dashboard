"""
app.py
------
Main Flask application. Serves the dashboard page and a JSON API that
the frontend (static/js/dashboard.js) calls to load and edit data.

Routes:
    GET  /                          -> dashboard HTML page
    GET  /api/stats                 -> aggregate stats for charts
    GET  /api/events                -> filtered list of alerts
    GET  /api/events/<id>           -> full detail for one alert + related alerts (same src_ip)
    PUT  /api/events/<id>           -> edit a log entry (severity, status, notes, IPs, etc.)
    POST /api/ingest                -> re-parse data/sample_logs.log into the DB
"""

from flask import Flask, render_template, request, jsonify

import db
import parser

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/stats")
def api_stats():
    return jsonify(db.get_stats())


@app.route("/api/events")
def api_events():
    severity = request.args.get("severity") or None
    event_type = request.args.get("event_type") or None
    search = request.args.get("search") or None
    sort_by = request.args.get("sort_by", "time")
    limit = int(request.args.get("limit", 200))
    events = db.get_events(severity=severity, event_type=event_type, search=search, sort_by=sort_by, limit=limit)
    return jsonify(events)


@app.route("/api/events/<int:event_id>", methods=["GET"])
def api_event_detail(event_id):
    event = db.get_event(event_id)
    if not event:
        return jsonify({"error": "not found"}), 404
    related = db.get_related_events(event["src_ip"], event_id)
    return jsonify({"event": event, "related": related})


@app.route("/api/events/<int:event_id>", methods=["PUT"])
def api_event_update(event_id):
    if not db.get_event(event_id):
        return jsonify({"error": "not found"}), 404
    fields = request.get_json(silent=True) or {}
    db.update_event(event_id, fields)
    return jsonify({"ok": True, "event": db.get_event(event_id)})


@app.route("/api/ingest", methods=["POST"])
def api_ingest():
    """Wipes the database and re-loads it from the sample log file."""
    db.clear_events()
    events = parser.parse_file("data/sample_logs.log")
    db.insert_events_bulk(events)
    return jsonify({"ok": True, "count": len(events)})


def bootstrap():
    """Ensure the DB schema exists and seed it with sample data on first run."""
    db.init_db()
    if db.get_stats()["total"] == 0:
        events = parser.parse_file("data/sample_logs.log")
        db.insert_events_bulk(events)
        print(f"Seeded database with {len(events)} sample events.")


bootstrap()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
