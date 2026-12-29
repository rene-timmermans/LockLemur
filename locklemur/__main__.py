import argparse
import os
import sys
import tempfile

from PySide6.QtCore import QLockFile, QStandardPaths
from PySide6.QtWidgets import QApplication, QMessageBox, QStyleFactory, QSystemTrayIcon

from . import __version__
from .app import Controller, Tray, Window, application_icon, open_settings, saved_language


def main():
    parser = argparse.ArgumentParser(
        prog="locklemur", description="Lock the computer when your phone moves out of reach")
    parser.add_argument("--hidden", action="store_true", help="start in the system tray")
    parser.add_argument("--selftest", action="store_true", help="check the installation and quit")
    parser.add_argument("--version", action="version", version=__version__)
    options = parser.parse_args()

    app = QApplication([sys.argv[0]])
    app.setApplicationName("LockLemur")
    app.setApplicationVersion(__version__)
    if QStandardPaths.locate(QStandardPaths.StandardLocation.ApplicationsLocation,
                             "LockLemur.desktop"):
        app.setDesktopFileName("LockLemur")
    if app.style().objectName().lower() == "fusion" and "Breeze" in QStyleFactory.keys():
        app.setStyle("Breeze")
    app.setWindowIcon(application_icon())

    if options.selftest:
        from .selftest import check_installation
        return check_installation(app)

    settings = open_settings()
    lang = saved_language(settings)
    runtime = os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()
    guard = QLockFile(os.path.join(runtime, "locklemur.lock"))
    guard.setStaleLockTime(0)
    if not guard.tryLock(100):
        # Two autostart entries should not show a dialog at every login.
        if not options.hidden:
            QMessageBox.information(None, "LockLemur", lang("LockLemur is already running."))
        return 0

    controller = Controller(settings)
    window = Window(controller, lang)
    tray = Tray(controller, window, lang)
    if QSystemTrayIcon.isSystemTrayAvailable() or options.hidden:
        # Closing the window leaves the app in the tray.
        app.setQuitOnLastWindowClosed(False)
    tray.show()
    controller.restart()
    if not options.hidden:
        window.show()
    result = app.exec()
    controller.stop()
    return result


if __name__ == "__main__":
    sys.exit(main())
