"""Windows-specific probes: foreground window info and system idle time."""
import ctypes

import psutil
import win32gui
import win32process


def get_active_window():
    """Returns (process_name, window_title) for the current foreground window, or (None, None)."""
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return None, None
    title = win32gui.GetWindowText(hwnd)
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        process_name = psutil.Process(pid).name()
    except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
        process_name = "Unknown"
    return process_name, title


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def get_idle_seconds() -> float:
    """Seconds since the last keyboard/mouse input, system-wide."""
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
    millis_idle = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
    return millis_idle / 1000.0
