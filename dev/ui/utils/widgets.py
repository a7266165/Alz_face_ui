from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QLabel,
    QMessageBox,
    QSpinBox,
    QToolTip,
)


def create_title(text):
    lbl = QLabel(text)
    lbl.setObjectName("SectionTitle")
    return lbl


def show_error(parent, title, message):
    QMessageBox.warning(parent, title, message)


def set_qss_property(widget, name, value):
    """設定 QSS 動態屬性並重新拋光,讓 style.py 的 [name=value] 規則即時生效。"""
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


class _NoWheelMixin:
    """攔截滑鼠滾輪,避免捲動視窗時誤改欄位值。"""

    def wheelEvent(self, event):
        event.ignore()


class NoWheelDateEdit(_NoWheelMixin, QDateEdit):
    pass


class NoWheelComboBox(_NoWheelMixin, QComboBox):
    pass


class NoWheelSpinBox(_NoWheelMixin, QSpinBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setValue(1)
        self.setRange(1, 999)
        self.setSingleStep(1)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAccelerated(True)


class HoverLabel(QLabel):
    def __init__(self, text, info_text):
        super().__init__(text)
        self.info_text = info_text

    def enterEvent(self, event):
        pos = QCursor.pos()
        QToolTip.showText(pos, self.info_text, self)
        super().enterEvent(event)

    def leaveEvent(self, event):
        QToolTip.hideText()
        super().leaveEvent(event)
