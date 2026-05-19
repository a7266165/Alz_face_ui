from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
)

from ui.widget_helper import create_title
from viewmodels import LanguageViewModel


# ============================================================
# 語音語言服務選擇
# ============================================================
class LanguagePanel(QFrame):
    SELECTED_QSS = (
        "background-color: rgb(30, 144, 255); color: white; border: 2px solid black;"
    )

    def __init__(self, viewmodel: LanguageViewModel):
        super().__init__()
        self.setObjectName("Card")
        self.viewmodel = viewmodel
        self._init_ui()
        self._bind_viewmodel()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        lang_title = create_title("選擇語音語言服務")
        lang_title.setObjectName("LanguageTitle")
        layout.addWidget(lang_title)

        btn_layout = QHBoxLayout()
        self.btn_mandarin = QPushButton("國語")
        self.btn_mandarin.setObjectName("MadarinBtn")
        self.btn_taiwanese = QPushButton("台語")
        self.btn_taiwanese.setObjectName("TaiwaneseBtn")
        btn_layout.addWidget(self.btn_mandarin)
        btn_layout.addWidget(self.btn_taiwanese)
        layout.addLayout(btn_layout)

    def _bind_viewmodel(self):
        self.btn_mandarin.clicked.connect(self.viewmodel.select_mandarin)
        self.btn_taiwanese.clicked.connect(self.viewmodel.select_taiwanese)
        self.viewmodel.language_changed.connect(self._on_language_changed)

    def _on_language_changed(self, lang):
        if lang == LanguageViewModel.MANDARIN:
            self.btn_mandarin.setStyleSheet(self.SELECTED_QSS)
            self.btn_taiwanese.setStyleSheet("")
        elif lang == LanguageViewModel.TAIWANESE:
            self.btn_taiwanese.setStyleSheet(self.SELECTED_QSS)
            self.btn_mandarin.setStyleSheet("")
