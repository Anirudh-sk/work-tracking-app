# Desktop Time Tracker

100% local. Nothing leaves this machine — it writes straight to `activity_log.xlsx`
in this folder. No cloud, no accounts, no network calls.

`activity_log.xlsx` is gitignored — it's your personal tracking data, not part of
the repo. The app creates it automatically (empty, with just the header row) the
first time it runs, so cloning this repo never ships anyone else's activity data,
and yours never gets committed by accident.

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

Requires Python 3.10+ on Windows (uses `pywin32` for the foreground-window and
idle-time probes, so it won't run as-is on macOS/Linux).

```
git clone <this-repo-url>
cd "Tracking app"
pip install -r requirements.txt
```

No further configuration needed to get started — `config.json` ships with sane
defaults. `activity_log.xlsx` is created automatically on first run.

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

## Reporting issues

Found a bug or have a feature request? Open a GitHub issue and include:

- What you expected vs. what happened
- Steps to reproduce
- Your `config.json` (redact anything you don't want shared — it's just
  category rules and thresholds, no personal data)
- Any relevant lines from `dash_err.log` / `dash_out.log` if the tracker or
  dashboard crashed

Don't attach your `activity_log.xlsx` — it's your personal activity history.

## Contributing

Pull requests welcome. A few ground rules:

1. Keep it 100% local — no telemetry, no network calls, no new external
   services. That's the core promise of this tool.
2. Match the existing style: small, focused modules under `tracker/`, no
   unnecessary abstractions.
3. Test your changes by actually running `main.py` and `dashboard.py` and
   watching a few sessions get logged/edited — there's no automated test
   suite yet.
4. If you touch `config.json`'s schema or `activity_log.xlsx`'s column
   layout, update this README to match.
5. Never commit `activity_log.xlsx`, `activity_log_pending.csv`, or any other
   personal tracking data — they're gitignored for a reason.

To propose a change: fork, branch, commit, open a PR describing what changed
and why.
