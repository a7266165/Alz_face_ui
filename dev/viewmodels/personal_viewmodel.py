import os
import csv

from PyQt6.QtCore import QObject, pyqtSignal, QDate


CSV_FILE = "personal_data.csv"
CSV_HEADERS = ["編號", "試次序號", "身高", "體重", "性別", "出生日期", "收案日期", "年齡"]


class PersonalViewModel(QObject):
    """個人資料登記的 ViewModel:
    
    - 計算年齡 (純邏輯)
    - 必填欄位驗證
    - CSV 重複查詢與寫入
    
    所有對外溝通透過下列訊號完成,不直接操作 UI。
    """

    # ViewModel → View 訊號
    age_calculated   = pyqtSignal(str)        # 計算結果 (年齡字串)
    duplicate_found  = pyqtSignal(str, str)   # (subject_id, trial_id)
    validation_error = pyqtSignal(str, str)   # (title, message)
    save_succeeded   = pyqtSignal(str)        # success message
    save_failed      = pyqtSignal(str)        # error message

    def __init__(self, csv_file=CSV_FILE):
        super().__init__()
        self.csv_file = csv_file

    # ---------- 公開方法 (View → ViewModel) ----------

    def calculate_age(self, birth_date: QDate, session_date: QDate):
        """根據出生日期與收案日期計算年齡,以訊號回傳結果"""
        if birth_date > session_date:
            self.age_calculated.emit("")
            return

        age = session_date.year() - birth_date.year()
        # 若收案日期當年生日尚未到,年齡減 1
        if (session_date.month(), session_date.day()) < (birth_date.month(), birth_date.day()):
            age -= 1
        self.age_calculated.emit(str(age))

    def check_duplicate(self, subject_id: str, trial_id: str):
        """檢查 (編號, 試次序號) 是否已存在,若是則發出 duplicate_found 訊號"""
        subject_id = subject_id.strip()
        trial_id = trial_id.strip()
        if not subject_id or not trial_id:
            return
        if self._find_record(subject_id, trial_id):
            self.duplicate_found.emit(subject_id, trial_id)

    def save_data(self, data: dict):
        """驗證 → 重複檢查 → 寫入 CSV,所有結果以訊號回報"""
        subject_id = data.get("編號", "").strip()
        trial_id = data.get("試次序號", "").strip()

        # 1. 必填驗證
        if not subject_id:
            self.validation_error.emit("欄位未填", "請輸入「編號」!")
            return
        if not trial_id:
            self.validation_error.emit("欄位未填", "請輸入「試次序號」!")
            return

        # 2. 重複檢查
        if self._find_record(subject_id, trial_id):
            self.duplicate_found.emit(subject_id, trial_id)
            return

        # 3. 寫入 CSV
        try:
            file_exists = os.path.exists(self.csv_file)
            row = {h: data.get(h, "") for h in CSV_HEADERS}
            with open(self.csv_file, "a", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
                if not file_exists:
                    writer.writeheader()
                writer.writerow(row)
            self.save_succeeded.emit("資料已成功儲存!")
        except Exception as e:
            self.save_failed.emit(f"無法寫入檔案:\n{e}")

    # ---------- 內部方法 ----------

    def _find_record(self, subject_id: str, trial_id: str) -> bool:
        """在 CSV 中查詢是否已有相同 (編號, 試次序號) 的紀錄"""
        if not os.path.exists(self.csv_file):
            return False
        try:
            with open(self.csv_file, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("編號") == subject_id and row.get("試次序號") == trial_id:
                        return True
        except Exception as e:
            print(f"[PersonalViewModel] 讀取 CSV 失敗: {e}")
        return False