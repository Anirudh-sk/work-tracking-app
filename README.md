# Desktop Time Tracker

100% local. Nothing leaves this machine — it writes straight to `activity_log.xlsx`
in this folder. No cloud, no accounts, no network calls.

## How it works

Every 2 seconds it checks the foreground window (app + title). Consecutive samples
from the same app/category get merged into one session; when you switch app or go
idle for 3+ minutes, the finished session is appended as one row to
`activity_log.xlsx` (Date, Start, End, Duration, Application, Window Title,
Category, Billable).

Apps/sites in the blocklist (Hotstar, Netflix, YouTube, etc.) are never logged at
all — no row, no trace. Everything else is categorized by keyword rules and counted
as billable.

## Setup

```
pip install -r requirements.txt
```

## Run

Double-click `run.bat` (runs silently in the background, no console window) or:

```
python main.py
```

A tray icon appears (blue circle with a clock hand). Right-click it for:
- **Today: Xh Ym tracked** — running total, greys out when paused
- **Pause / Resume tracking**
- **Open activity log** — opens the Excel file directly
- **Quit**

## Run automatically at login

Press `Win+R`, type `shell:startup`, hit Enter. Drop a shortcut to `run.bat` in
that folder — Windows will launch it silently every time you log in.

## Configuring what counts as work

Edit `config.json`:

- `blocklist.process_contains` — exact-ish process names to fully ignore (e.g. `"Spotify.exe"`)
- `blocklist.title_contains` — window-title keywords to fully ignore (e.g. `"hotstar"`)
- `category_rules` — ordered list of `{category, match: [keywords]}`. First match wins,
  so put specific rules (e.g. `"meet.google"` → Meetings) before generic ones
  (e.g. `"chrome"` → Browsing/Research).
- `default_category` — bucket for anything that matches nothing
- `idle_threshold_seconds` — stop counting time after this many seconds with no
  keyboard/mouse input, if you've also switched away from the app you were
  tracking (default 300 = 5 min)
- `idle_threshold_same_window_seconds` — same idea but applies while you're
  still sitting in the same app (e.g. reading a long doc or AI response) —
  more generous since no input doesn't mean you're away (default 600 = 10 min)
- `min_session_seconds` — drop sessions shorter than this (default 5) so flicking
  through windows doesn't spam the log

Changes take effect on next start — restart the tray app after editing.

## Notes on meetings

The blocklist/category system can't tell a client meeting from a personal call on
the same app (e.g. Zoom). It'll log all Zoom/Teams/Meet time under the "Meetings"
category — filter/delete the non-billable ones directly in Excel, or rename the
category column per-row before invoicing.

## Dashboard

The tracker (`main.py`) just logs — it has no UI. `dashboard.py` is a separate
Streamlit app you open whenever you want to review the day: it reads the same
`activity_log.xlsx`, nothing else runs in the background for it.

```
streamlit run dashboard.py
```

or double-click `run_dashboard.bat`. Opens in your browser at `localhost:8501`,
still 100% local — Streamlit's local dev server, no external calls.

It shows, for a date range you pick:
- Total tracked / Billable / Non-billable time (big numbers up top)
- A bar chart of billable minutes per category
- A row-by-row session table where you can uncheck **Billable** for anything
  personal that slipped through the blocklist, or tick **Delete** to drop a row
  entirely (e.g. a Zoom call that wasn't for this client) — then hit **Save
  changes**, which writes straight back into `activity_log.xlsx`.

Run the tracker and dashboard independently — schedule `main.py` (via
`run.bat`) to start at login/Task Scheduler as usual, and open the dashboard
only when you want to look, e.g. end of day.

## If Excel is open while a row is being written

The app retries a few times, then queues unwritten rows in
`activity_log_pending.csv` and flushes them into the workbook automatically once
it's writable again. Nothing is lost — just close Excel periodically so it can catch up.
