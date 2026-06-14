from PyQt6.QtCore import QObject, pyqtSignal


class LanguageViewModel(QObject):
    """語音語言服務選擇的 ViewModel"""

    MANDARIN = "國語"
    TAIWANESE = "台語"

    language_changed = pyqtSignal(str)  # 新選擇的語言

    def __init__(self):
        super().__init__()
        self._selected = None

    @property
    def selected_language(self):
        return self._selected

    def select_mandarin(self):
        self._set_language(self.MANDARIN)

    def select_taiwanese(self):
        self._set_language(self.TAIWANESE)

    def _set_language(self, lang):
        if self._selected != lang:
            self._selected = lang
            self.language_changed.emit(lang)
