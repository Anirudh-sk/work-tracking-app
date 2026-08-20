import json
import os
import threading
import time
from datetime import datetime

from .categorizer import Categorizer
from .excel_writer import ExcelWriter
from .windows_probe import get_active_window, get_idle_seconds

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class Session:
    __slots__ = ("start", "end", "process_name", "title", "category")

    def __init__(self, start, process_name, title, category):
        self.start = start
        self.end = start
        self.process_name = process_name
        self.title = title
        self.category = category


class Tracker:
    """Polls the foreground window and rolls samples up into sessions,
    flushing each finished session as one Excel row."""

    def __init__(self):
        self.config = load_config()
        self.categorizer = Categorizer(self.config)
        excel_path = self.config["excel_path"]
        if not os.path.isabs(excel_path):
            excel_path = os.path.join(os.path.dirname(CONFIG_PATH), excel_path)
        self.writer = ExcelWriter(excel_path)

        self.poll_interval = self.config["poll_interval_seconds"]
        self.min_session_seconds = self.config["min_session_seconds"]
        self.idle_threshold = self.config["idle_threshold_seconds"]
        self.idle_threshold_same_window = self.config.get(
            "idle_threshold_same_window_seconds", self.idle_threshold * 3
        )

        self._current = None  # type: Session | None
        self._was_idle = False
        self._running = threading.Event()
        self._paused = threading.Event()
        self._thread = None

        self.today_billable_seconds = 0.0
        self.today_total_seconds = 0.0
        self._today = datetime.now().date()

    # ---- lifecycle ----

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._running.set()
        self._paused.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def pause(self):
        self._paused.set()
        self._close_current()

    def resume(self):
        self._paused.clear()

    def is_paused(self):
        return self._paused.is_set()

    def stop(self):
        self._running.clear()
        self._close_current()
        if self._thread:
            self._thread.join(timeout=5)

    # ---- core loop ----

    def _loop(self):
        while self._running.is_set():
            if self._paused.is_set():
                time.sleep(self.poll_interval)
                continue

            self._roll_day_if_needed()

            process_name, title = get_active_window()

            idle = get_idle_seconds()
            # Staying in the same app while idle usually means reading, not being away
            # (a long doc, a long AI response) — give that more slack than switching
            # away/locking, which should cut the session quickly.
            same_app_as_session = self._current is not None and process_name == self._current.process_name
            effective_idle_limit = self.idle_threshold_same_window if same_app_as_session else self.idle_threshold

            if idle >= effective_idle_limit:
                if not self._was_idle:
                    self._close_current()
                    self._was_idle = True
                time.sleep(self.poll_interval)
                continue
            self._was_idle = False

            if process_name is None:
                time.sleep(self.poll_interval)
                continue

            if self.categorizer.is_blocked(process_name, title):
                self._close_current()
                time.sleep(self.poll_interval)
                continue

            category = self.categorizer.categorize(process_name, title)
            now = datetime.now()

            if self._current is None:
                self._current = Session(now, process_name, title, category)
            elif self._current.process_name == process_name and self._current.category == category:
                self._current.end = now
                self._current.title = title  # keep latest title within same session
            else:
                self._close_current()
                self._current = Session(now, process_name, title, category)

            time.sleep(self.poll_interval)

    def _close_current(self):
        s = self._current
        self._current = None
        if s is None:
            return
        end = s.end if s.end != s.start else datetime.now()
        duration = (end - s.start).total_seconds()
        if duration < self.min_session_seconds:
            return
        self.writer.append_session(s.start, end, s.process_name, s.title, s.category, billable=True)
        self.today_total_seconds += duration
        self.today_billable_seconds += duration

    def _roll_day_if_needed(self):
        today = datetime.now().date()
        if today != self._today:
            self._close_current()  # end yesterday's session at the boundary before resetting counters
            self._today = today
            self.today_billable_seconds = 0.0
            self.today_total_seconds = 0.0
