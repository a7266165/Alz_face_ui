from PyQt6.QtWidgets import QLabel, QMessageBox


def create_title(text):
    lbl = QLabel(text)
    lbl.setObjectName("SectionTitle")
    return lbl


def show_error(parent, title, message):
    QMessageBox.warning(parent, title, message)
