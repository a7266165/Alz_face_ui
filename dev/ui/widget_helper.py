from PyQt6.QtWidgets import QLabel, QMessageBox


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
