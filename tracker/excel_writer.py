import os
from datetime import datetime

from openpyxl import Workbook, load_workbook

HEADERS = ["Date", "Start Time", "End Time", "Duration (min)", "Application", "Window Title", "Category", "Billable"]


class ExcelWriter:
    def __init__(self, path: str):
        self.path = path
        if not os.path.exists(self.path):
            wb = Workbook()
            ws = wb.active
            ws.title = "Activity Log"
            ws.append(HEADERS)
            for col, width in zip("ABCDEFGH", [12, 10, 10, 14, 20, 60, 18, 10]):
                ws.column_dimensions[col].width = width
            wb.save(self.path)

    def append_session(self, start: datetime, end: datetime, process_name: str, title: str, category: str, billable: bool):
        duration_min = round((end - start).total_seconds() / 60, 2)
        row = [
            start.strftime("%Y-%m-%d"),
            start.strftime("%H:%M:%S"),
            end.strftime("%H:%M:%S"),
            duration_min,
            process_name,
            title,
            category,
            "Yes" if billable else "No",
        ]
        self._append_row_safely(row)

    def overwrite_all(self, rows):
        """Replace every data row in the sheet with `rows` (list of lists, no header).
        Used by the dashboard after edits (billable toggle / delete). Raises
        PermissionError if the file is open elsewhere — caller should surface that."""
        wb = load_workbook(self.path)
        ws = wb["Activity Log"]
        ws.delete_rows(2, ws.max_row)  # keep header
        for row in rows:
            ws.append(row)
        wb.save(self.path)

    def _append_row_safely(self, row):
        # The workbook may be open in Excel (locked for writing). Retry a few times,
        # and if it's still locked, queue the row to a sidecar CSV so nothing is lost.
        import time
        for attempt in range(3):
            try:
                wb = load_workbook(self.path)
                ws = wb["Activity Log"]
                ws.append(row)
                wb.save(self.path)
                self._flush_pending(ws, wb)
                return
            except PermissionError:
                time.sleep(1)
        self._queue_pending(row)

    def _pending_path(self):
        base, _ = os.path.splitext(self.path)
        return base + "_pending.csv"

    def _queue_pending(self, row):
        import csv
        pending = self._pending_path()
        write_header = not os.path.exists(pending)
        with open(pending, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(HEADERS)
            writer.writerow(row)

    def _flush_pending(self, ws, wb):
        import csv
        pending = self._pending_path()
        if not os.path.exists(pending):
            return
        with open(pending, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)[1:]  # skip header
        for r in rows:
            ws.append(r)
        if rows:
            wb.save(self.path)
        os.remove(pending)
