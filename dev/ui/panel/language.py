from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
)

from ui.utils.widget_helper import create_title, set_qss_property
from viewmodels import LanguageViewModel


# ============================================================
# 語音語言服務選擇
# ============================================================
class LanguagePanel(QFrame):
    def __init__(self, viewmodel: LanguageViewModel):
        super().__init__()
        self.setObjectName("Card")
        self.viewmodel = viewmodel
        self._init_ui()
        self._bind_viewmodel()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(create_title("選擇語音語言服務"))

        btn_layout = QHBoxLayout()
        self.btn_mandarin = QPushButton("國語")
        self.btn_taiwanese = QPushButton("台語")
        btn_layout.addWidget(self.btn_mandarin)
        btn_layout.addWidget(self.btn_taiwanese)
        layout.addLayout(btn_layout)

    def _bind_viewmodel(self):
        self.btn_mandarin.clicked.connect(self.viewmodel.select_mandarin)
        self.btn_taiwanese.clicked.connect(self.viewmodel.select_taiwanese)
        self.viewmodel.language_changed.connect(self._on_language_changed)

    def _on_language_changed(self, lang):
        set_qss_property(self.btn_mandarin, "selected", lang == LanguageViewModel.MANDARIN)
        set_qss_property(self.btn_taiwanese, "selected", lang == LanguageViewModel.TAIWANESE)
