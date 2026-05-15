from PyQt6.QtWidgets import QComboBox, QDateEdit, QSpinBox, QLabel, QToolTip, QToolTip, QHBoxLayout, QPushButton
from PyQt6.QtGui import QCursor, QCursor
from PyQt6.QtCore import Qt


class NoWheelDateEdit(QDateEdit):
    def wheelEvent(self, event): event.ignore()


class NoWheelComboBox(QComboBox):
    def wheelEvent(self, event): event.ignore()


class NoWheelSpinBox(QSpinBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setValue(1)
        self.setRange(1, 999)
        self.setSingleStep(1)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAccelerated(True)

    def wheelEvent(self, event): event.ignore()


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
