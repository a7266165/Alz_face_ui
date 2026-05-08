from PyQt6.QtWidgets import QComboBox, QDateEdit


class NoWheelDateEdit(QDateEdit):
    def wheelEvent(self, event): pass


class NoWheelComboBox(QComboBox):
    def wheelEvent(self, event): pass