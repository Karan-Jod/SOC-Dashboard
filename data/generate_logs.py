"""
generate_logs.py
-----------------
Creates a realistic synthetic security log file (sample_logs.log)
so the dashboard has data to ingest without needing a real network feed.
Each line simulates a firewall / auth / endpoint security event.

Run this any time you want a fresh batch of sample data:
    python data/generate_logs.py
"""

import random
from datetime import datetime, timedelta, timezone

EVENT_TYPES = [
    ("FAILED_LOGIN", "high"),
    ("PORT_SCAN", "high"),
    ("MALWARE_DETECTED", "critical"),
    ("BRUTE_FORCE", "critical"),
    ("SUCCESSFUL_LOGIN", "low"),
    ("FIREWALL_BLOCK", "medium"),
    ("SUSPICIOUS_DNS", "medium"),
    ("DATA_EXFIL_ATTEMPT", "critical"),
    ("USB_DEVICE_CONNECTED", "low"),
    ("PRIVILEGE_ESCALATION", "critical"),
]

USERS = ["admin", "jdoe", "svc_backup", "root", "guest", "mchen", "svc_api", "aparker"]
COUNTRIES = ["US", "CN", "RU", "IN", "DE", "BR", "NG", "GB", "FR", "IR"]


def random_ip():
    return f"{random.randint(1,223)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"


def generate(n=500, out_path="data/sample_logs.log"):
    now = datetime.now(timezone.utc)
    lines = []
    for _ in range(n):
        event, severity = random.choice(EVENT_TYPES)
        ts = now - timedelta(minutes=random.randint(0, 60 * 24 * 3))  # last 3 days
        line = (
            f"{ts.strftime('%Y-%m-%d %H:%M:%S')} | "
            f"event={event} | severity={severity} | "
            f"src_ip={random_ip()} | dst_ip={random_ip()} | "
            f"user={random.choice(USERS)} | country={random.choice(COUNTRIES)}"
        )
        lines.append((ts, line))

    lines.sort(key=lambda x: x[0])
    with open(out_path, "w") as f:
        f.write("\n".join(l for _, l in lines) + "\n")
    print(f"Generated {n} log lines -> {out_path}")


if __name__ == "__main__":
    generate()
