from UI.Personal_GUI import PersonalWindow
from UI.LanguageDialog import LanguageDialog
from presenters._path_utils import resource_path
from PyQt6 import QtWidgets
import pandas as pd
import os
import sys

if getattr(sys, "frozen", False):
    APP_ROOT = os.path.dirname(sys.executable)
else:
    APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class PersonalPresenter:
    def __init__(self):
        self.view = PersonalWindow()
        self.default_path = os.path.join(APP_ROOT, "data")
        self.view.set_default_path(self.default_path)
        self.selected_language = None
        self.view.widgets['button_next'].clicked.connect(self._on_next_clicked)
        self.view.widgets['button_skip_led'].clicked.connect(self._on_skip_led_clicked)
        self._next_callback = None
        self._skip_led_callback = None

    def connect_next_second_button(self, callback):
        self._next_callback = callback

    def connect_skip_led_button(self, callback):
        self._skip_led_callback = callback

    def _normalize_id(self, id_str):
        """去除前導零做標準化比對，例如 '001' 和 '1' 視為相同"""
        normalized = str(id_str).strip().lstrip('0')
        return normalized if normalized else '0'

    def _validate_patient_id(self):
        """驗證編號是否為空以及是否與 CSV 中已存在的編號重複"""
        current_id = self.get_patient_id()

        if not current_id or current_id == "請輸入編號":
            QtWidgets.QMessageBox.warning(self.view, "輸入錯誤", "請先輸入編號！")
            return False

        file_full_path = self.get_save_file_path()

        if os.path.isfile(file_full_path):
            try:
                existing_df = pd.read_csv(file_full_path, encoding='utf-8-sig', dtype={'entry_ID': str})
                if 'entry_ID' in existing_df.columns:
                    normalized_existing = existing_df['entry_ID'].astype(str).apply(self._normalize_id)
                    normalized_current = self._normalize_id(current_id)
                    if normalized_current in normalized_existing.values:
                        QtWidgets.QMessageBox.warning(
                            self.view, "重複編號",
                            f"已有此筆編號: {current_id}，麻煩重新輸入"
                        )
                        return False
            except Exception as e:
                print(f"讀取 CSV 進行 ID 檢查時發生錯誤: {e}")

        return True

    def _show_language_dialog(self):
        dialog = LanguageDialog()
        result = dialog.exec()
        if result == QtWidgets.QDialog.DialogCode.Accepted:
            self.selected_language = dialog.get_selected_language()
            return self.selected_language
        return None

    def _on_next_clicked(self):
        if not self._validate_patient_id():
            return
        if not self.save_data():
            return
        language = self._show_language_dialog()
        if language is None:
            return
        if self._next_callback:
            self._next_callback()

    def _on_skip_led_clicked(self):
        if not self._validate_patient_id():
            return
        if not self.save_data():
            return
        language = self._show_language_dialog()
        if language is None:
            return
        if self._skip_led_callback:
            self._skip_led_callback()

    def get_save_file_path(self):
        save_path = self.view.save_path_text.get('save_path', self.default_path)
        return os.path.join(save_path, 'AD_patient_data.csv')

    def save_data(self):
        data = self.view.get_data()

        save_path = self.view.save_path_text.get('save_path', self.default_path)
        if not os.path.exists(save_path):
            os.makedirs(save_path)

        file_full_path = self.get_save_file_path()

        df = pd.DataFrame([data])
        try:
            if os.path.isfile(file_full_path):
                df.to_csv(file_full_path, mode='a', header=False, index=False, encoding='utf-8-sig')
            else:
                df.to_csv(file_full_path, mode='w', header=True, index=False, encoding='utf-8-sig')
            print(f"資料已成功儲存至: {file_full_path}")
            return True
        except Exception as e:
            QtWidgets.QMessageBox.critical(self.view, "存檔錯誤", f"存檔發生錯誤: {e}")
            return False

    def get_selected_language(self):
        return self.selected_language

    def get_patient_id(self):
        entry_ID = self.view.widgets.get("entry_ID")
        return entry_ID.text() if entry_ID else ""

    def show(self):
        self.view.show()

    def hide(self):
        self.view.hide()
