import json
import os
from pathlib import Path
import re
import socket
import struct
import tempfile
import threading
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from locklemur import app as gui
from locklemur.decision import Sample
from locklemur.events import EventLog
from locklemur.i18n import Language
from locklemur.idle import IdleWatcher

application = QApplication.instance() or QApplication([])
SOURCE = Path(gui.__file__).parent


class FakeSession:
    def __init__(self, works=True):
        self.works, self.is_locked, self.calls = works, False, 0

    def locked(self):
        return self.is_locked

    def lock(self):
        self.calls += 1
        self.is_locked = self.works


class FakeWatcher:
    idle = True

    def stop(self):
        pass


class AppTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.settings = QSettings(str(self.folder / "s.ini"), QSettings.Format.IniFormat)
        self.settings.setValue("device/address", "AA:BB:CC:DD:EE:FF")
        self.settings.setValue("device/name", "Phone")
        patcher = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.folder / "config")})
        patcher.start()
        self.addCleanup(patcher.stop)

    def controller(self, trial, works=True):
        self.settings.setValue("trial", trial)
        c = gui.Controller(self.settings, FakeSession(works), EventLog(self.folder / "log.csv"))
        c.monitor, c.watcher = mock.Mock(), FakeWatcher()
        return c

    def walk(self, c):
        for i in range(80):
            c._on_sample(c.monitor, i / 2, Sample(True, 2 if i < 20 else -28))

    def test_trial_mode_only_logs(self):
        c = self.controller(True)
        shown = []
        c.counting.connect(shown.append)
        self.walk(c)
        self.assertEqual(c.session.calls, 0)
        self.assertEqual(shown, [])
        self.assertEqual([r["event"] for r in EventLog(c.log.path).rows], ["would_lock"])

    def test_real_mode_counts_down_and_locks_once(self):
        c = self.controller(False)
        shown = []
        c.counting.connect(shown.append)
        self.walk(c)
        self.assertEqual(c.session.calls, 1)
        self.assertEqual(sorted(set(shown)), [1, 2, 3, 4, 5])
        c._verify(-28)
        self.assertEqual(c.log.rows[-1]["event"], "locked")

    def test_failed_lock_is_reported(self):
        c = self.controller(False, works=False)
        failures = []
        c.lock_failed.connect(lambda: failures.append(1))
        c._verify(None)
        self.assertEqual((failures, c.log.rows[-1]["event"]), ([1], "lock_failed"))

    def test_samples_of_old_monitor_are_ignored(self):
        c = self.controller(False)
        for i in range(80):
            c._on_sample(object(), i / 2, Sample(True, 2))
        self.assertEqual(c.decider.state, "waiting")

    def test_window_settings_and_language(self):
        c = self.controller(True)
        lang = Language("nl")
        with mock.patch.object(c, "restart"):
            window = gui.Window(c, lang, lambda: [("AA:BB:CC:DD:EE:FF", "Phone")])
            tray = gui.Tray(c, window, lang)
            window.threshold.setValue(-15)
            window._threshold_changed()
            self.assertEqual(c.threshold(), -15)
            window.language.setCurrentIndex(window.language.findData("en"))
            window._language_changed()
            self.assertEqual(window.trial.text(), "Trial mode: only log, do not lock")
            self.assertEqual(tray.quit_action.text(), "Quit")
            window.autostart.setChecked(True)
            self.assertIn("--hidden", gui.autostart_path().read_text())
            window.autostart.setChecked(False)
            self.assertFalse(gui.autostart_path().exists())

    def test_short_times_can_be_set(self):
        c = self.controller(True)
        with mock.patch.object(c, "restart"):
            window = gui.Window(c, Language("nl"), lambda: [])
            window.hold.setValue(0)
            window.countdown.setValue(0)
            window._number_changed("hold", window.hold)
            window._number_changed("countdown", window.countdown)
        self.assertEqual((c.number("hold", 5), c.number("countdown", 5)), (1, 0))
        self.assertEqual(window.countdown.text(), "Uit, meteen vergrendelen")

    def test_every_text_is_translated(self):
        texts = json.loads((SOURCE / "locale/nl.json").read_text(encoding="utf-8"))
        code = "".join(p.read_text(encoding="utf-8") for p in SOURCE.glob("*.py"))
        used = set(re.findall(r"""\b(?:t|lang)\(["']([^"']+)["'][,)]""", code))
        used |= set(gui.EVENT_TEXTS.values()) | set(gui.STATE_TEXTS.values())
        self.assertEqual(used - set(texts), set())


class IdleTest(unittest.TestCase):
    def wait(self, watcher, value):
        deadline = time.monotonic() + 3
        while watcher.idle is not value and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertIs(watcher.idle, value)

    def test_wayland_events(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = folder.name + "/wayland"
        server = socket.socket(socket.AF_UNIX)
        self.addCleanup(server.close)
        server.bind(path)
        server.listen(1)
        step = threading.Semaphore(0)

        def event(target, opcode, body=b""):
            return struct.pack("<IHH", target, opcode, 8 + len(body)) + body

        def interface(number, name, version):
            data = name + b"\0"
            return event(2, 0, struct.pack("<II", number, len(data)) + data
                         + bytes(-len(data) % 4) + struct.pack("<I", version))

        def serve():
            client, _ = server.accept()
            with client:
                data = interface(7, b"wl_seat", 9) + interface(8, b"ext_idle_notifier_v1", 2)
                data += event(3, 0, bytes(4))
                client.sendall(data[:11])
                time.sleep(0.05)
                client.sendall(data[11:])
                for opcode in (0, 1):
                    step.acquire()
                    client.sendall(event(6, opcode))
                step.acquire()

        threading.Thread(target=serve, daemon=True).start()
        watcher = IdleWatcher(5, path)
        watcher.start()
        self.wait(watcher, False)
        step.release()
        self.wait(watcher, True)
        step.release()
        self.wait(watcher, False)
        step.release()
        self.wait(watcher, None)


if __name__ == "__main__":
    unittest.main()
