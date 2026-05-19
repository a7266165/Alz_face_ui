import csv
import os

from PyQt6.QtCore import QDate, QObject, pyqtSignal


CSV_FILE = "personal_data.csv"
CSV_HEADERS = [
    "研究編號",
    "收案序號",
    "身高",
    "體重",
    "性別",
    "出生日期",
    "收案日期",
    "年齡",
]


class PersonalViewModel(QObject):
    """個人資料登記的 ViewModel:

    - 計算年齡 (純邏輯)
    - 必填欄位驗證
    - CSV 重複查詢與寫入
    - 持續追蹤目前的編號 / 試次序號,供 SessionViewModel 取用
    """

    # 對 View 的訊號
    age_calculated = pyqtSignal(str)
    duplicate_found = pyqtSignal(str, str, str)
    validation_error = pyqtSignal(str, str)
    save_succeeded = pyqtSignal(str)
    save_failed = pyqtSignal(str)
    fields_cleared = pyqtSignal()  # 通知 View 重設 widget

    def __init__(self, csv_file=CSV_FILE):
        super().__init__()
        self.csv_file = csv_file
        # 即時狀態:由 View 透過 set_xxx 同步進來
        self.current_subject_id = ""
        self.current_trial_id = "1"

        self._create_empty_csv()  # 確保 CSV 檔存在且有標頭
        self.query_set = None

    def _validate_height_weight(self, height: str, weight: str) -> bool:
        if height != "" or weight != "":
            height_val = None
            weight_val = None

            if height and height.strip():
                height_val = float(height)
                if not (50 <= height_val <= 200):
                    self.validation_error.emit(
                        "欄位錯誤", "請輸入合理的身高 (50-200 cm)"
                    )
                    return False

            if weight and weight.strip():
                weight_val = float(weight)
                if not (10 <= weight_val <= 300):
                    self.validation_error.emit(
                        "欄位錯誤", "請輸入合理的體重 (10-300 kg)"
                    )
                    return False

            height = height_val if height_val is not None else ""
            weight = weight_val if weight_val is not None else ""
        return True

    # ---------- 即時狀態同步 (View → VM) ----------
    def set_subject_id(self, text: str):
        self.current_subject_id = (text or "").strip()

    def set_trial_id(self, text: str):
        self.current_trial_id = (text or "").strip()

    # ---------- 公開方法 ----------
    def calculate_age(self, birth_date: QDate, session_date: QDate):
        if birth_date > session_date:
            self.age_calculated.emit("")
            return
        age = session_date.year() - birth_date.year()
        if (session_date.month(), session_date.day()) < (
            birth_date.month(),
            birth_date.day(),
        ):
            age -= 1
        self.age_calculated.emit(str(age))

    def check_duplicate(self, subject_id: str, trial_id: str, session_date: str):
        subject_id = (subject_id or "").strip()
        trial_id = (trial_id or "").strip()
        session_date = (session_date or "").strip()
        if not subject_id or not trial_id:
            return
        if self._find_record(subject_id, trial_id, session_date):
            self.duplicate_found.emit(subject_id, trial_id, session_date)

    def save_data(self, data: dict):
        subject_id = data.get("研究編號", "").strip()
        trial_id = data.get("收案序號", "").strip()
        session_date = data.get("收案日期", "").strip()
        height = data.get("身高", "")
        weight = data.get("體重", "")

        if not self._validate_height_weight(height, weight):
            return

        if not subject_id:
            self.validation_error.emit("欄位未填", "請輸入「研究編號」!")
            return
        if not trial_id:
            self.validation_error.emit("欄位未填", "請輸入「收案序號」!")
            return

        if self._find_record(subject_id, trial_id, session_date):
            self.duplicate_found.emit(subject_id, trial_id, session_date)
            return

        try:
            file_exists = os.path.exists(self.csv_file)
            row = {h: data.get(h, "") for h in CSV_HEADERS}
            with open(self.csv_file, "a", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
                if not file_exists:
                    writer.writeheader()
                writer.writerow(row)
            self.save_succeeded.emit("資料已成功儲存!")
            self.query_set.add((subject_id, trial_id, session_date))
        except Exception as e:
            self.save_failed.emit(f"無法寫入檔案:\n{e}")

    def clear(self):
        """清空所有狀態並通知 View 重設 widget"""
        self.current_subject_id = ""
        self.current_trial_id = "1"
        self.fields_cleared.emit()

    # ---------- 內部 ----------
    def _find_record(self, subject_id: str, trial_id: str, session_date: str) -> bool:
        if not os.path.exists(self.csv_file):
            return False
        self._create_query_set(self.csv_file)
        if self.query_set is None:
            return False
        key = (subject_id, trial_id, session_date)
        if key in self.query_set:
            return True
        return False

    def _create_query_set(self, csv_file: str):
        if self.query_set is not None:
            return
        self.query_set = set()
        with open(csv_file, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row is None:
                    continue
                key = (row.get("編號"), row.get("試次序號"), row.get("收案日期"))
                self.query_set.add(key)

    def _create_empty_csv(self):
        if not os.path.exists(self.csv_file):
            with open(self.csv_file, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
                writer.writeheader()
