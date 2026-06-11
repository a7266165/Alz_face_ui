from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from ui.custom_widgets import (
    HoverLabel,
    NoWheelComboBox,
    NoWheelDateEdit,
    NoWheelSpinBox,
)
from ui.widget_helper import create_title, show_error
from viewmodels.personal_viewmodel import PersonalViewModel


# ============================================================
# 個人資料登記
# ============================================================
class PersonalPanel(QFrame):
    def __init__(self, viewmodel: PersonalViewModel):
        super().__init__()
        self.setObjectName("Card")
        self.viewmodel = viewmodel

        self._init_ui()
        self._bind_viewmodel()
        self.viewmodel.calculate_age(self.birth_dt.date(), self.session_dt.date())

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(create_title("個人資料登記"))

        grid = QGridLayout()

        self.id_edit = QLineEdit()
        self.id_edit.setObjectName("ID")
        self.trial_edit = NoWheelSpinBox()
        self.trial_edit.setObjectName("TrialID")
        self.height_edit = QLineEdit()
        self.height_edit.setObjectName("Height")
        self.weight_edit = QLineEdit()
        self.weight_edit.setObjectName("Weight")

        grid.addWidget(
            HoverLabel("研究編號 :", "受試者的唯一識別碼，由醫院方自行定義"), 0, 0
        )
        grid.addWidget(self.id_edit, 0, 1)
        grid.addWidget(
            HoverLabel(
                "收案序號 :",
                "受試者在當天第幾次收案\n(當天第幾次收案。例如：當天第二次收案，序號即為 2。)",
            ),
            0,
            2,
        )
        grid.addWidget(self.trial_edit, 0, 3)
        grid.addWidget(QLabel("身高 :"), 1, 0)
        grid.addWidget(self.height_edit, 1, 1)
        grid.addWidget(QLabel("體重 :"), 1, 2)
        grid.addWidget(self.weight_edit, 1, 3)

        self.gender_cb = NoWheelComboBox()
        self.gender_cb.addItems(["請選擇", "男", "女"])
        self.gender_cb.setObjectName("GenderComboBox")

        self.birth_dt = NoWheelDateEdit()
        self.birth_dt.setObjectName("BirthDate")
        self.birth_dt.setDisplayFormat("yyyy-MM-dd")
        self.birth_dt.setDate(QDate.currentDate())
        self.birth_dt.setCalendarPopup(True)

        self.session_dt = NoWheelDateEdit()
        self.session_dt.setObjectName("SessionDate")
        self.session_dt.setDisplayFormat("yyyy-MM-dd")
        self.session_dt.setDate(QDate.currentDate())
        self.session_dt.setCalendarPopup(True)

        self.age_edit = QLineEdit()
        self.age_edit.setObjectName("Age")
        self.age_edit.setReadOnly(True)

        self.save_btn = QPushButton("儲存資料")
        self.save_btn.setObjectName("SavePersonalData")

        grid.addWidget(QLabel("性別 :"), 2, 0)
        grid.addWidget(self.gender_cb, 2, 1)
        grid.addWidget(QLabel("出生日期 :"), 2, 2)
        grid.addWidget(self.birth_dt, 2, 3)
        grid.addWidget(QLabel("收案日期 :"), 3, 0)
        grid.addWidget(self.session_dt, 3, 1)
        grid.addWidget(QLabel("年齡 :"), 3, 2)
        grid.addWidget(self.age_edit, 3, 3)
        grid.addWidget(self.save_btn, 4, 0, 1, 4)

        layout.addLayout(grid)

    def _bind_viewmodel(self):
        self.viewmodel.age_calculated.connect(self.age_edit.setText)
        self.viewmodel.duplicate_found.connect(self._on_duplicate_found)
        self.viewmodel.validation_error.connect(self._on_validation_error)
        self.viewmodel.save_succeeded.connect(self._on_save_succeeded)
        self.viewmodel.save_failed.connect(self._on_save_failed)
        self.viewmodel.fields_cleared.connect(self._reset_widgets)

        self.id_edit.textChanged.connect(self.viewmodel.set_subject_id)
        self.trial_edit.textChanged.connect(self.viewmodel.set_trial_id)

        self.birth_dt.dateChanged.connect(self._request_age_update)
        self.session_dt.dateChanged.connect(self._request_age_update)
        self.id_edit.editingFinished.connect(self._request_duplicate_check)
        self.trial_edit.editingFinished.connect(self._request_duplicate_check)
        self.save_btn.clicked.connect(self._request_save)

    def _request_age_update(self):
        self.viewmodel.calculate_age(self.birth_dt.date(), self.session_dt.date())

    def _request_duplicate_check(self):
        self.viewmodel.check_duplicate(
            self.id_edit.text(),
            self.trial_edit.text(),
            self.session_dt.date().toString("yyyy-MM-dd"),
        )

    def _request_save(self):
        gender = (
            self.gender_cb.currentText() if self.gender_cb.currentIndex() != 0 else ""
        )
        self.viewmodel.save_data(
            {
                "研究編號": self.id_edit.text().strip(),
                "收案序號": self.trial_edit.text().strip(),
                "身高": self.height_edit.text().strip(),
                "體重": self.weight_edit.text().strip(),
                "性別": gender,
                "出生日期": self.birth_dt.date().toString("yyyy-MM-dd"),
                "收案日期": self.session_dt.date().toString("yyyy-MM-dd"),
                "年齡": self.age_edit.text(),
            }
        )

    def _on_duplicate_found(self, subject_id, trial_id, session_date):
        QMessageBox.warning(
            self,
            "資料重複",
            f"研究編號 {subject_id} 與收案序號 {trial_id} 在 {session_date} 的資料已存在!",
        )

    def _on_validation_error(self, title, message):
        show_error(self, title, message)
        if "研究編號" in message:
            self.id_edit.setFocus()
        elif "收案序號" in message:
            self.trial_edit.setFocus()

    def _on_save_succeeded(self, message):
        QMessageBox.information(self, "儲存成功", message)

    def _on_save_failed(self, message):
        QMessageBox.critical(self, "儲存失敗", message)

    def _reset_widgets(self):
        self.id_edit.clear()
        self.trial_edit.setValue(1)
        self.height_edit.clear()
        self.weight_edit.clear()
        self.gender_cb.setCurrentIndex(0)
        self.birth_dt.setDate(QDate.currentDate())
        self.session_dt.setDate(QDate.currentDate())
