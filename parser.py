"""
parser.py
---------
Parses raw log lines (in the format produced by data/generate_logs.py)
into structured dictionaries ready to insert into the database.

In a real SOC, this is the piece you'd rewrite to parse actual log
formats: Windows Event Logs, Syslog, Suricata/Snort alerts, firewall
exports (CSV/JSON), etc. The rest of the app (db.py, app.py, the
dashboard) would not need to change.
"""


def parse_line(line):
    """
    Example input line:
    2026-07-06 16:37:06 | event=USB_DEVICE_CONNECTED | severity=low | src_ip=1.2.3.4 | dst_ip=5.6.7.8 | user=jdoe | country=DE
    """
    line = line.strip()
    if not line:
        return None

    parts = [p.strip() for p in line.split("|")]
    if len(parts) < 7:
        return None

    timestamp = parts[0]
    fields = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            fields[k.strip()] = v.strip()

    return {
        "timestamp": timestamp,
        "event_type": fields.get("event", "UNKNOWN"),
        "severity": fields.get("severity", "low"),
        "src_ip": fields.get("src_ip", ""),
        "dst_ip": fields.get("dst_ip", ""),
        "user": fields.get("user", ""),
        "country": fields.get("country", ""),
    }


def parse_file(path):
    events = []
    with open(path, "r") as f:
        for line in f:
            event = parse_line(line)
            if event:
                events.append(event)
    return events
