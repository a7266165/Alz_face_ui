from PyQt6.QtWidgets import QComboBox, QDateEdit, QSpinBox, QLabel, QToolTip, QToolTip
from PyQt6.QtGui import QCursor, QCursor, QEnterEvent


class NoWheelDateEdit(QDateEdit):
    def wheelEvent(self, event): pass


class NoWheelComboBox(QComboBox):
    def wheelEvent(self, event): pass


class NoWheelSpinBox(QSpinBox):
    def wheelEvent(self, event): pass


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
