# tracker.py
import time
import csv
import os
from datetime import datetime

# Platform-specific imports
if os.name == 'nt':  # Windows
    import win32gui
elif os.name == 'posix':
    try:
        from AppKit import NSWorkspace
    except ImportError:
        print("macOS specific modules not found. Running on a non-macOS system.")
        NSWorkspace = None

    try:
        from Xlib import display as xdisplay
        from Xlib import X
    except ImportError:
        print("Linux specific modules not found. Running on a non-Linux system.")
        xdisplay = None
        X = None


# Log file
LOG_FILE = "usage_log.csv"

# Ensure CSV has headers
def init_log():
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['app', 'start_time', 'end_time', 'duration_sec'])

def get_active_window():
    if os.name == 'nt':
        window = win32gui.GetForegroundWindow()
        return win32gui.GetWindowText(window)
    elif os.name == 'posix':
        if 'darwin' in os.uname().sysname.lower() and NSWorkspace:  # macOS
            workspace = NSWorkspace.sharedWorkspace()
            active_app = workspace.activeApplication()
            return active_app.get('NSApplicationName', 'Unknown')
        else:  # Linux (X11)
            if xdisplay:
                try:
                    d = xdisplay.Display()
                    root = d.screen().root
                    window_id = root.get_full_property(d.intern_atom('_NET_ACTIVE_WINDOW'), X.AnyPropertyType).value[0]
                    window = d.create_resource_object('window', window_id)
                    name = window.get_wm_name()
                    return name if name else "Unknown"
                except Exception:
                    return "Unknown"
            else:
                return "Unsupported POSIX"
    return "Unsupported OS"


def track_usage(interval=5):
    init_log()
    current_app = None
    start_time = None

    while True:
        active_window = get_active_window()
        current_time = datetime.now()

        if active_window != current_app:
            if current_app and start_time:
                duration = (current_time - start_time).total_seconds()
                with open(LOG_FILE, 'a', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow([current_app, start_time.isoformat(), current_time.isoformat(), duration])
            current_app = active_window
            start_time = current_time

        time.sleep(interval)
