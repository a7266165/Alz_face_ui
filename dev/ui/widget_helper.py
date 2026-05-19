from PyQt6.QtWidgets import QLabel


def create_title(text):
    lbl = QLabel(text)
    lbl.setObjectName("SectionTitle")
    return lbl
