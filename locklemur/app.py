"""Tray icon, window and countdown."""
from html import escape
import math
import os
from pathlib import Path
import shutil

from PySide6.QtCore import QObject, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QMenu, QMessageBox, QPushButton, QSpinBox, QSystemTrayIcon, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)

from . import decision
from .about import AboutDialog
from .bluetooth import Monitor, paired_devices
from .events import EventLog
from .i18n import LANGUAGES, Language
from .idle import IdleWatcher
from .session import Session

ROOT = Path(__file__).resolve().parents[1]
SHOWN_EVENTS = 200
EVENT_TEXTS = {
    "locked": "Locked", "would_lock": "Would have locked", "cancelled": "Countdown cancelled",
    "weak": "Weak signal while you were working", "lock_failed": "Locking failed",
}
STATE_TEXTS = {
    decision.WAITING: "Waiting until the device is near", decision.NEAR: "Device is near",
    decision.FAR: "Device is out of reach", decision.COUNTDOWN: "Counting down",
    decision.AWAY: "Waiting until the device is near",
}
STATE_COLORS = {decision.NEAR: "#2ecc71", decision.FAR: "#f39c12", decision.COUNTDOWN: "#e74c3c"}


def application_icon():
    icon = QIcon()
    for size in (16, 22, 24, 32, 48, 64, 128, 256, 512):
        icon.addFile(str(ROOT / "icons" / f"{size}-apps-com.infodatek.locklemur.png"))
    return icon


def state_icon(color):
    pixmap = QPixmap(application_icon().pixmap(64, 64))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QColor("#ffffff"))
    painter.setBrush(QColor(color))
    side = pixmap.width() * 3 // 8
    painter.drawEllipse(pixmap.width() - side - 1, pixmap.height() - side - 1, side, side)
    painter.end()
    return QIcon(pixmap)


def autostart_path():
    config = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(config) / "autostart" / "locklemur.desktop"


def set_autostart(enabled):
    path = autostart_path()
    if not enabled:
        path.unlink(missing_ok=True)
        return
    command = shutil.which("locklemur") or str(ROOT / "locklemur.sh")
    # Percent signs start a field code in desktop entries.
    executable = '"' + command.replace("%", "%%") + '"'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[Desktop Entry]\nType=Application\nName=LockLemur\n"
                    f"Exec={executable} --hidden\nIcon={ROOT / 'icons/128-apps-com.infodatek.locklemur.png'}\n",
                    encoding="utf-8")


class Controller(QObject):
    """Connect measurements, decisions and the session."""
    sampled = Signal(object, float, object)
    changed = Signal()
    event_added = Signal(dict)
    counting = Signal(int)
    countdown_ended = Signal()
    lock_failed = Signal()

    def __init__(self, settings, session=None, log=None, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.session = session or Session()
        self.log = log or EventLog()
        self.decider = decision.Decider()
        self.monitor = self.watcher = None
        self.paused = False
        self.available = True
        self.sampled.connect(self._on_sample)

    @property
    def address(self):
        return self.settings.value("device/address", "")

    @property
    def trial(self):
        return self.settings.value("trial", True, type=bool)

    def number(self, key, default):
        return self.settings.value(key, default, type=int)

    def threshold(self):
        return self.number(f"threshold/{self.address.replace(':', '')}", -10)

    def set_threshold(self, value):
        self.settings.setValue(f"threshold/{self.address.replace(':', '')}", value)

    def stop(self):
        if self.decider.state == decision.COUNTDOWN:
            self.countdown_ended.emit()
        if self.monitor:
            self.monitor.stop()
        if self.watcher:
            self.watcher.stop()
        self.monitor = self.watcher = None
        self.decider.reset()

    def restart(self):
        self.stop()
        hold = self.number("hold", 5)
        self.decider = decision.Decider(self.threshold(), hold, self.number("countdown", 5))
        self.available = True
        if self.address and not self.paused:
            self.watcher = IdleWatcher(hold)
            self.watcher.start()
            monitor = Monitor(self.address, None)
            # Pass the monitor along: samples of a stopped one may still be queued.
            monitor.on_sample = lambda now, sample: self.sampled.emit(monitor, now, sample)
            self.monitor = monitor
            monitor.start()
        self.changed.emit()

    def set_paused(self, paused):
        self.paused = paused
        self.restart()

    def cancel(self):
        if self.decider.state == decision.COUNTDOWN:
            level = self.decider.level
            self.decider.cancel()
            self._add("cancelled", level)
            self.countdown_ended.emit()
            self.changed.emit()

    def _add(self, event, level):
        self.event_added.emit(self.log.add(event, level))

    def _on_sample(self, source, now, sample):
        if source is not self.monitor:
            return
        self.available = sample.available
        idle = self.watcher.idle if self.watcher else None
        action = self.decider.update(now, sample, idle, self.session.locked())
        level = self.decider.level
        if action == decision.WEAK:
            self._add("weak", level)
        elif action == decision.CANCEL:
            self._add("cancelled", level)
            self.countdown_ended.emit()
        elif action == decision.LOCK:
            self.countdown_ended.emit()
            if self.trial:
                self._add("would_lock", level)
            else:
                self.session.lock()
                QTimer.singleShot(3000, lambda: self._verify(level))
        remaining = self.decider.remaining(now)
        if remaining is not None and not self.trial:
            self.counting.emit(math.ceil(remaining))
        self.changed.emit()

    def _verify(self, level):
        if self.session.locked():
            self._add("locked", level)
        else:
            self._add("lock_failed", level)
            self.lock_failed.emit()


class CountdownWindow(QWidget):
    def __init__(self, lang, cancel):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Dialog)
        self.lang = lang
        self.setWindowTitle("LockLemur")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(12)
        self.title = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        font = self.title.font()
        font.setPointSizeF(font.pointSizeF() * 2)
        self.title.setFont(font)
        self.hint = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.button = QPushButton()
        self.button.clicked.connect(cancel)
        for widget in (self.title, self.hint, self.button):
            layout.addWidget(widget)

    def display(self, seconds):
        self.title.setText(self.lang("Locking in {} s", seconds))
        self.hint.setText(self.lang("Move the mouse or press a key to cancel."))
        self.button.setText(self.lang("Cancel"))
        if not self.isVisible():
            self.show()
            self.raise_()


class Window(QWidget):
    def __init__(self, controller, lang, devices=paired_devices):
        super().__init__()
        self.controller = controller
        self.lang = lang
        self.find_devices = devices
        self.setWindowTitle("LockLemur")
        self.resize(560, 620)
        settings = controller.settings

        self.status_box = QGroupBox()
        self.status = QLabel(wordWrap=True)
        self.signal = QLabel()
        self.warning = QLabel(wordWrap=True)
        status_layout = QVBoxLayout(self.status_box)
        for widget in (self.status, self.signal, self.warning):
            status_layout.addWidget(widget)

        self.settings_box = QGroupBox()
        self.form = QFormLayout(self.settings_box)
        self.device = QComboBox()
        self.refresh = QPushButton()
        device_row = QHBoxLayout()
        device_row.addWidget(self.device, 1)
        device_row.addWidget(self.refresh)
        self.threshold = QSpinBox(minimum=-100, maximum=20)
        self.hold = QSpinBox(minimum=1, maximum=120, value=controller.number("hold", 5))
        self.countdown = QSpinBox(minimum=0, maximum=60, value=controller.number("countdown", 5))
        self.trial = QCheckBox(checked=controller.trial)
        self.autostart = QCheckBox(checked=autostart_path().exists())
        self.language = QComboBox()
        for code, name in LANGUAGES.items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(self.language.findData(lang.code))
        self.labels = {}
        for text, field in (("Device", device_row), ("Lock below signal", self.threshold),
                            ("Wait", self.hold), ("Count down", self.countdown),
                            ("Language", self.language)):
            self.labels[text] = QLabel()
            self.form.addRow(self.labels[text], field)
        self.form.addRow(self.trial)
        self.form.addRow(self.autostart)

        self.history_box = QGroupBox()
        self.history = QTableWidget(0, 3)
        self.history.verticalHeader().hide()
        self.history.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.history.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.history.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        QVBoxLayout(self.history_box).addWidget(self.history)

        layout = QVBoxLayout(self)
        layout.addWidget(self.status_box)
        layout.addWidget(self.settings_box)
        layout.addWidget(self.history_box, 1)

        self.load_devices()
        self.retranslate()
        self.device.activated.connect(self._device_chosen)
        self.refresh.clicked.connect(self.load_devices)
        self.threshold.editingFinished.connect(self._threshold_changed)
        self.hold.editingFinished.connect(lambda: self._number_changed("hold", self.hold))
        self.countdown.editingFinished.connect(
            lambda: self._number_changed("countdown", self.countdown))
        self.trial.toggled.connect(self._trial_changed)
        self.autostart.toggled.connect(self._autostart_changed)
        self.language.activated.connect(self._language_changed)
        controller.changed.connect(self.show_status)
        controller.event_added.connect(self.add_event)
        settings.sync()

    language_changed = Signal()

    def load_devices(self):
        current = self.controller.address
        name = self.controller.settings.value("device/name", current)
        devices = self.find_devices()
        if current and current not in (address for address, _name in devices):
            devices.append((current, name))
        self.device.clear()
        self.device.addItem(self.lang("Choose a device…"), "")
        for address, label in devices:
            self.device.addItem(f"{label} ({address})", address)
            self.device.setItemData(self.device.count() - 1, label, Qt.ItemDataRole.UserRole + 1)
        self.device.setCurrentIndex(max(0, self.device.findData(current)))
        self._load_threshold()

    def _load_threshold(self):
        self.threshold.setEnabled(bool(self.controller.address))
        self.threshold.setValue(self.controller.threshold())

    def _device_chosen(self):
        address = self.device.currentData()
        if address == self.controller.address:
            return
        settings = self.controller.settings
        settings.setValue("device/address", address)
        settings.setValue("device/name", self.device.currentData(Qt.ItemDataRole.UserRole + 1) or "")
        self._load_threshold()
        self.controller.restart()

    def _threshold_changed(self):
        if self.threshold.value() != self.controller.threshold():
            self.controller.set_threshold(self.threshold.value())
            self.controller.restart()

    def _number_changed(self, key, field):
        if field.value() != self.controller.number(key, 5):
            self.controller.settings.setValue(key, field.value())
            self.controller.restart()

    def _trial_changed(self, checked):
        self.controller.settings.setValue("trial", checked)
        self.controller.restart()

    def _autostart_changed(self, checked):
        try:
            set_autostart(checked)
        except OSError as error:
            QMessageBox.warning(self, "LockLemur", self.lang("Could not change autostart: {}", error))
            self.autostart.blockSignals(True)
            self.autostart.setChecked(not checked)
            self.autostart.blockSignals(False)

    def _language_changed(self):
        self.lang.set(self.language.currentData())
        self.controller.settings.setValue("language", self.lang.code)
        self.retranslate()
        self.language_changed.emit()

    def retranslate(self):
        t = self.lang
        self.status_box.setTitle(t("Status"))
        self.settings_box.setTitle(t("Settings"))
        self.history_box.setTitle(t("History"))
        self.refresh.setText(t("Refresh"))
        for text, label in self.labels.items():
            label.setText(t(text))
        self.hold.setSuffix(t(" seconds"))
        self.countdown.setSuffix(t(" seconds"))
        self.countdown.setSpecialValueText(t("Off, lock at once"))
        self.trial.setText(t("Trial mode: only log, do not lock"))
        self.autostart.setText(t("Start at login"))
        self.device.setItemText(0, t("Choose a device…"))
        self.history.setHorizontalHeaderLabels([t("Time"), t("Event"), t("Signal")])
        self.history.setRowCount(0)
        for row in self.controller.log.rows[-SHOWN_EVENTS:]:
            self.add_event(row)
        self.show_status()

    def add_event(self, row):
        self.history.insertRow(0)
        text = self.lang(EVENT_TEXTS.get(row["event"], row["event"]))
        level = row["rssi"] or self.lang("no link")
        for column, value in enumerate((row["time"], text, level)):
            self.history.setItem(0, column, QTableWidgetItem(value))
        self.history.setRowCount(min(self.history.rowCount(), SHOWN_EVENTS))

    def show_status(self):
        controller, t = self.controller, self.lang
        text = t(status_text(controller))
        if controller.trial:
            text += f" ({t('Trial mode').lower()})"
        self.status.setText(f"<b>{escape(text)}</b>")
        level = controller.decider.level
        self.signal.setText(f"{t('Signal')}: " + (t("no link") if level is None else f"{level:.0f}"))
        unsupported = controller.watcher is not None and controller.watcher.idle is None
        self.warning.setText(t("Input cannot be detected on this desktop. "
                               "Cancel a countdown with the button.") if unsupported else "")
        self.warning.setVisible(unsupported)


def status_text(controller):
    if not controller.address:
        return "Choose a paired device to start."
    if controller.paused:
        return "Paused"
    if not controller.available:
        return "Bluetooth is off"
    return STATE_TEXTS[controller.decider.state]


class Tray(QSystemTrayIcon):
    def __init__(self, controller, window, lang):
        super().__init__(application_icon())
        self.controller, self.window, self.lang = controller, window, lang
        self.icons = {state: state_icon(color) for state, color in STATE_COLORS.items()}
        self.shown_state = None
        self.countdown = CountdownWindow(lang, controller.cancel)
        self.menu = QMenu()
        self.open_action = QAction(self.menu, triggered=self.open_window)
        self.pause_action = QAction(self.menu, checkable=True)
        self.pause_action.toggled.connect(controller.set_paused)
        self.about_action = QAction(self.menu, triggered=self.about)
        self.quit_action = QAction(self.menu, triggered=QApplication.quit)
        for action in (self.open_action, self.pause_action, self.about_action):
            self.menu.addAction(action)
        self.menu.addSeparator()
        self.menu.addAction(self.quit_action)
        self.setContextMenu(self.menu)
        self.activated.connect(self._activated)
        controller.changed.connect(self.refresh)
        controller.counting.connect(self.countdown.display)
        controller.countdown_ended.connect(self.countdown.hide)
        controller.lock_failed.connect(self._lock_failed)
        window.language_changed.connect(self.retranslate)
        self.retranslate()

    def _activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_window()

    def open_window(self):
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()

    def _lock_failed(self):
        self.showMessage(self.lang("Locking failed"),
                         self.lang("The desktop did not lock the screen."),
                         QSystemTrayIcon.MessageIcon.Warning)

    def retranslate(self):
        t = self.lang
        self.open_action.setText(t("Open LockLemur"))
        self.pause_action.setText(t("Pause"))
        self.about_action.setText(t("About LockLemur"))
        self.quit_action.setText(t("Quit"))
        self.refresh()

    def refresh(self):
        text = self.lang(status_text(self.controller))
        tip = f"LockLemur: {text}"
        if self.toolTip() != tip:
            self.setToolTip(tip)
        state = self.controller.decider.state
        if state != self.shown_state:
            self.shown_state = state
            self.setIcon(self.icons.get(state) or application_icon())

    def about(self):
        AboutDialog(self.lang, self.window).exec()


def open_settings():
    return QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, "locklemur", "locklemur")


def saved_language(settings):
    return Language(settings.value("language", "nl"))
