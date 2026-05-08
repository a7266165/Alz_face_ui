from PyQt6 import QtWidgets, QtCore


class LanguageDialog(QtWidgets.QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("選擇語音語言服務")
        self.setFixedSize(400, 250)
        self.setStyleSheet("background-color: rgb(248, 249, 250);")
        self.selected_language = None
        self.setWindowModality(QtCore.Qt.WindowModality.ApplicationModal)
        self.ui()

    def ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        title_label = QtWidgets.QLabel("選擇語音語言服務")
        title_label.setStyleSheet(
            "font-size: 22px; font-family: 微軟正黑體; font-weight: bold; color: rgb(0, 0, 0); border: 0px;"
        )
        title_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        btn_layout = QtWidgets.QHBoxLayout()
        btn_layout.setSpacing(30)

        btn_style = """
            QPushButton {{
                background-color: rgb(255, 255, 255);
                color: rgb(0, 0, 0);
                border: 2px solid black;
                border-radius: 12px;
                text-align: center;
                font-family: "微軟正黑體";
                font-size: 30px;
                font-weight: bold;
                padding: 15px 30px;
            }}
            QPushButton:hover {{
                background-color: rgb(174, 214, 241);
            }}
            QPushButton:pressed {{
                background-color: rgb(30, 144, 255);
                color: rgb(255, 255, 255);
                border: 2px dashed black;
            }}
        """

        self.btn_mandarin = QtWidgets.QPushButton("國語")
        self.btn_mandarin.setStyleSheet(btn_style)
        self.btn_mandarin.setMinimumHeight(70)
        self.btn_mandarin.clicked.connect(self.select_mandarin)
        btn_layout.addWidget(self.btn_mandarin)

        self.btn_taiwanese = QtWidgets.QPushButton("台語")
        self.btn_taiwanese.setStyleSheet(btn_style)
        self.btn_taiwanese.setMinimumHeight(70)
        self.btn_taiwanese.clicked.connect(self.select_taiwanese)
        btn_layout.addWidget(self.btn_taiwanese)

        layout.addLayout(btn_layout)

    def select_mandarin(self):
        self.selected_language = "國語"
        self.accept()

    def select_taiwanese(self):
        self.selected_language = "台語"
        self.accept()

    def get_selected_language(self):
        return self.selected_language

    def closeEvent(self, event):
        if self.selected_language is None:
            event.ignore()
        else:
            event.accept()
