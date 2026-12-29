"""Small CSV history of what LockLemur did or would have done."""
import csv
from datetime import datetime
import os
from pathlib import Path

FIELDS = ["time", "event", "rssi"]
KEEP = 2000


def default_path():
    state = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state"
    return Path(state) / "locklemur" / "events.csv"


class EventLog:
    def __init__(self, path=None):
        self.path = Path(path or default_path())
        self.rows = []
        try:
            with self.path.open(newline="", encoding="utf-8") as handle:
                self.rows = [r for r in csv.DictReader(handle) if r.get("time") and r.get("event")]
        except OSError:
            pass
        if len(self.rows) > KEEP:
            self.rows = self.rows[-KEEP:]
            self._write(self.rows, "w")

    def _write(self, rows, mode):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open(mode, newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, FIELDS, extrasaction="ignore")
            if handle.tell() == 0:
                writer.writeheader()
            writer.writerows(rows)

    def add(self, event, level):
        row = {"time": datetime.now().isoformat(sep=" ", timespec="seconds"), "event": event,
               "rssi": "" if level is None else f"{level:.0f}"}
        self.rows.append(row)
        try:
            self._write([row], "a")
        except OSError:
            pass
        return row
