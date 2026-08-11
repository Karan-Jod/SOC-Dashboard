# SOC Dashboard

A working Security Operations Center (SOC) dashboard built with Flask,
SQLite, and Chart.js. Ingests security event logs, visualizes them,
and lets you click into any alert to investigate, edit, and write
findings — like a real analyst triaging a queue.

## Project structure
```
soc-dashboard/
├── app.py                    # Flask server + API routes
├── db.py                     # SQLite database layer (schema + queries)
├── parser.py                 # Turns raw log lines into structured events
├── requirements.txt
├── data/
│   ├── generate_logs.py      # Creates synthetic sample logs
│   └── sample_logs.log       # Generated sample data (500 events)
├── templates/
│   └── index.html            # Dashboard page + investigation panel
└── static/
    ├── css/style.css         # Dark SOC-style theme
    ├── js/dashboard.js       # Fetches API data, renders charts/table
    └── js/vendor/chart.umd.js # Chart.js, bundled locally (no CDN/internet needed)
```

## How to run (VS Code / Windows)

1. Open this folder in VS Code (`File > Open Folder`).
2. Open a terminal (`` Ctrl+` ``).
3. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   ```
   If activation is blocked by a script-execution error, run this once:
   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
   ```
4. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
5. Run the app:
   ```powershell
   python app.py
   ```
6. Open your browser to: **http://127.0.0.1:5000**

The database (`soc.db`) is created automatically on first run and
seeded with the sample log data — you don't need to do anything extra.

## Using the dashboard

- **Cards** at the top show live totals (total alerts, open, critical, high).
- **Charts** show alerts over time, severity breakdown, top event types, and top attacking IPs.
- **Search box** — find a specific alert by typing any part of its ID, IP address, username, event type, or notes.
- **Sort dropdown** — switch to "Recently Edited" to bring whichever alert you last investigated straight to the top of the table, instead of hunting through the full list.
- **Click any row** in the alerts table to open the investigation panel:
  - Edit any field (event type, severity, status, IPs, user, country)
  - Write investigation notes in the text box
  - See other alerts from the same source IP (useful for spotting multi-stage attacks)
  - Click **Save Changes** — this is written directly to `soc.db` and will still be there if you close the browser or restart the app
- **Refresh** reloads the latest data manually (it also auto-refreshes every 15 seconds).
- **Re-ingest Logs** wipes the database and reloads it from `data/sample_logs.log` — use this if you want to start over with a clean slate. Note this discards any edits/notes you've made.

## Why this version is more reliable than earlier drafts

A few specific things were fixed to make this version solid:

- **Chart.js is bundled locally** (`static/js/vendor/chart.umd.js`) instead of loaded from a CDN, so the dashboard works even without internet access, behind a restrictive firewall, or if a CDN is ever down.
- **Every API call checks for errors properly** — if a request fails, you'll see a red banner at the top of the dashboard explaining what went wrong, instead of it failing silently.
- **The database schema is complete from the start** (`status` and `notes` columns are part of the original table, not added later), so there's no risk of an old database file missing columns.
- **A safety migration check still runs on startup anyway** — if this database file is ever copied from an older version of the project, missing columns get added automatically instead of breaking.
- **One broken chart can't take down the whole page** — each chart renders independently, so if one fails, the table and the other charts still work.

## Every time you come back to work on it

```powershell
cd path\to\soc-dashboard
venv\Scripts\activate
python app.py
```
Then open `http://127.0.0.1:5000` again. Press `Ctrl+C` in the terminal to stop the server.

## Future extensions (good for your report)

- Replace `data/generate_logs.py` with a parser for a real log format (Linux `auth.log`, Suricata/Snort `eve.json`, Windows Event Log exports).
- Add MITRE ATT&CK technique tags to each event type.
- Add automatic alert correlation (flag when one IP triggers multiple event types in a short window).
- Add basic authentication so the dashboard isn't publicly open.
- Add a CSV/PDF export of investigated alerts for reporting.
