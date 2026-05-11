from PyQt6.QtWidgets import QComboBox, QDateEdit, QSpinBox


class NoWheelDateEdit(QDateEdit):
    def wheelEvent(self, event): pass


class NoWheelComboBox(QComboBox):
    def wheelEvent(self, event): pass


class NoWheelSpinBox(QSpinBox):
    def wheelEvent(self, event): pass
