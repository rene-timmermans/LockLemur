"""Smoke test for installed packages. Uses no Bluetooth and never locks."""
import os
import socket
import tempfile

from PySide6.QtCore import QSettings

from . import __version__
from .about import AboutDialog
from .app import Controller, Tray, Window
from .events import EventLog
from .i18n import LANGUAGES, Language
from .session import Session


def check_installation(app):
    for name in ("AF_BLUETOOTH", "BTPROTO_HCI", "BTPROTO_L2CAP"):
        if not hasattr(socket, name):
            raise RuntimeError(f"Python was built without {name}")
    if app.windowIcon().pixmap(96, 96).isNull():
        raise RuntimeError("Missing application icon")
    # Must answer without a desktop session too.
    Session().locked()
    with tempfile.TemporaryDirectory() as folder:
        settings = QSettings(os.path.join(folder, "settings.ini"), QSettings.Format.IniFormat)
        controller = Controller(settings, log=EventLog(os.path.join(folder, "events.csv")))
        for code in LANGUAGES:
            lang = Language(code)
            if code != "en" and not lang.texts:
                raise RuntimeError(f"Missing translation: {code}")
            window = Window(controller, lang, lambda: [])
            tray = Tray(controller, window, lang)
            window.show()
            app.processEvents()
            dialog = AboutDialog(lang, window)
            if __version__ not in dialog.description.text() or dialog.mascot.pixmap().isNull():
                raise RuntimeError("Incorrect version or missing icon")
            tray.countdown.display(3)
            app.processEvents()
            tray.countdown.hide()
            dialog.close()
            window.close()
    return 0
