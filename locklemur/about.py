"""About LockLemur, using the same layout as the other desktop apps."""
from html import escape
import platform

import PySide6
from PySide6.QtCore import Qt, qVersion
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QVBoxLayout

from . import __version__

WEBSITE = "https://github.com/rene-timmermans/LockLemur"


class AboutDialog(QDialog):
    def __init__(self, lang, parent=None):
        super().__init__(parent)
        t = lang
        self.setWindowTitle(t("About LockLemur"))
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.mascot = QLabel(alignment=Qt.AlignmentFlag.AlignTop)
        self.mascot.setPixmap(QApplication.windowIcon().pixmap(96, 96))
        top.addWidget(self.mascot)

        palette = self.palette()
        background = palette.window().color()
        muted = QColor.fromRgbF(*(0.72 * fg + 0.28 * bg for fg, bg in zip(
            palette.windowText().color().getRgbF()[:3], background.getRgbF()[:3])))
        link = "#79bfff" if background.lightness() < 128 else "#0057b8"
        components = t("Built with Python {}, Qt {} and PySide6 {}.",
                       platform.python_version(), qVersion(), PySide6.__version__)
        self.description = QLabel(
            f"<h2 style='margin:0'>LockLemur {escape(__version__)}</h2>"
            f"<p>{t('Lock the computer when your phone moves out of reach')}.</p>"
            f"<p><b>{t('Made by')}</b><br>René Timmermans<br>{t('with {}', 'Claude (Anthropic)')}</p>"
            f"<p><b>{t('License')}</b><br>"
            f"{t('Free software under the GNU General Public License, version 3 or later.')}</p>"
            f"<p><b>Website</b><br><a style='color:{link}' href='{WEBSITE}'>{WEBSITE}</a></p>"
            f"<p style='color:{muted.name()}'>{escape(components)}</p>")
        self.description.setWordWrap(True)
        self.description.setMinimumWidth(420)
        self.description.setOpenExternalLinks(True)
        self.description.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        top.addWidget(self.description, 1)
        layout.addLayout(top)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
