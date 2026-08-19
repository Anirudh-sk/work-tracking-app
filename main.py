import os
import subprocess
import sys

import pystray
from PIL import Image, ImageDraw

from tracker.core import Tracker

APP_DIR = os.path.dirname(os.path.abspath(__file__))


def make_icon(color):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, 60, 60), fill=color)
    d.line((32, 12, 32, 32), fill="white", width=4)
    d.line((32, 32, 46, 40), fill="white", width=4)
    return img


ICON_ACTIVE = make_icon((30, 144, 255, 255))
ICON_PAUSED = make_icon((150, 150, 150, 255))


def format_hms(seconds: float) -> str:
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m}m"


def main():
    tracker = Tracker()
    tracker.start()

    def on_toggle_pause(icon, item):
        if tracker.is_paused():
            tracker.resume()
        else:
            tracker.pause()
        refresh(icon)

    def on_open_log(icon, item):
        excel_path = tracker.writer.path
        try:
            os.startfile(excel_path)
        except Exception:
            subprocess.Popen(["explorer", APP_DIR])

    def on_quit(icon, item):
        tracker.stop()
        icon.stop()

    def pause_label(item):
        return "Resume tracking" if tracker.is_paused() else "Pause tracking"

    def today_label(item):
        return f"Today: {format_hms(tracker.today_billable_seconds)} tracked"

    def refresh(icon):
        icon.icon = ICON_PAUSED if tracker.is_paused() else ICON_ACTIVE
        icon.update_menu()

    menu = pystray.Menu(
        pystray.MenuItem(today_label, None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(pause_label, on_toggle_pause),
        pystray.MenuItem("Open activity log", on_open_log),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", on_quit),
    )

    icon = pystray.Icon("desktop-tracker", ICON_ACTIVE, "Desktop Time Tracker", menu)
    icon.run()


if __name__ == "__main__":
    main()
