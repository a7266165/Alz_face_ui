from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout, 
    QHBoxLayout, 
    QGridLayout, 
    QLabel, 
    QLineEdit, 
    QPushButton, 
    QFrame, 
    QTextEdit,
    QFileDialog,
    QMessageBox,
)
from PyQt6.QtCore import Qt, QDate

from ui.custom_widgets import NoWheelComboBox, NoWheelDateEdit
from viewmodels.camera_viewmodel import CameraViewModel
from viewmodels.personal_viewmodel import PersonalViewModel


def create_title(text):
    lbl = QLabel(text)
    lbl.setObjectName("SectionTitle")
    return lbl


class PersonalPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Card")
        self.viewmodel = PersonalViewModel()

        self._init_ui()
        self._bind_viewmodel()

        # 初始化時觸發一次年齡計算
        self.viewmodel.calculate_age(self.birth_dt.date(), self.session_dt.date())

    # ---------- UI ----------
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(create_title("個人資料登記"))

        grid = QGridLayout()

        # 文字輸入欄位
        self.id_edit = QLineEdit();      self.id_edit.setObjectName("ID")
        self.trial_edit = QLineEdit();   self.trial_edit.setObjectName("TrialID")
        self.height_edit = QLineEdit();  self.height_edit.setObjectName("Height")
        self.weight_edit = QLineEdit();  self.weight_edit.setObjectName("Weight")

        grid.addWidget(QLabel("編號 :"), 0, 0);     grid.addWidget(self.id_edit, 0, 1)
        grid.addWidget(QLabel("試次序號 :"), 0, 2); grid.addWidget(self.trial_edit, 0, 3)
        grid.addWidget(QLabel("身高 :"), 1, 0);     grid.addWidget(self.height_edit, 1, 1)
        grid.addWidget(QLabel("體重 :"), 1, 2);     grid.addWidget(self.weight_edit, 1, 3)

        # 性別
        self.gender_cb = NoWheelComboBox()
        self.gender_cb.addItems(["請選擇", "男", "女"])
        self.gender_cb.setObjectName("GenderComboBox")

        # 出生日期
        self.birth_dt = NoWheelDateEdit()
        self.birth_dt.setObjectName("BirthDate")
        self.birth_dt.setDisplayFormat("yyyy-MM-dd")
        self.birth_dt.setDate(QDate.currentDate())
        self.birth_dt.setCalendarPopup(True)

        # 收案日期
        self.session_dt = NoWheelDateEdit()
        self.session_dt.setObjectName("SessionDate")
        self.session_dt.setDisplayFormat("yyyy-MM-dd")
        self.session_dt.setDate(QDate.currentDate())
        self.session_dt.setCalendarPopup(True)

        # 年齡 (由 ViewModel 計算後寫入,唯讀)
        self.age_edit = QLineEdit()
        self.age_edit.setObjectName("Age")
        self.age_edit.setReadOnly(True)

        # 儲存按鈕
        self.save_btn = QPushButton("儲存資料")
        self.save_btn.setObjectName("SavePersonalData")

        grid.addWidget(QLabel("性別 :"), 2, 0);     grid.addWidget(self.gender_cb, 2, 1)
        grid.addWidget(QLabel("出生日期 :"), 2, 2); grid.addWidget(self.birth_dt, 2, 3)
        grid.addWidget(QLabel("收案日期 :"), 3, 0); grid.addWidget(self.session_dt, 3, 1)
        grid.addWidget(QLabel("年齡 :"), 3, 2);     grid.addWidget(self.age_edit, 3, 3)
        grid.addWidget(self.save_btn, 4, 0, 1, 4)

        layout.addLayout(grid)

    # ---------- ViewModel 繫結 ----------
    def _bind_viewmodel(self):
        # ViewModel → View
        self.viewmodel.age_calculated.connect(self.age_edit.setText)
        self.viewmodel.duplicate_found.connect(self._on_duplicate_found)
        self.viewmodel.validation_error.connect(self._on_validation_error)
        self.viewmodel.save_succeeded.connect(self._on_save_succeeded)
        self.viewmodel.save_failed.connect(self._on_save_failed)

        # View → ViewModel
        self.birth_dt.dateChanged.connect(self._request_age_update)
        self.session_dt.dateChanged.connect(self._request_age_update)
        self.id_edit.editingFinished.connect(self._request_duplicate_check)
        self.trial_edit.editingFinished.connect(self._request_duplicate_check)
        self.save_btn.clicked.connect(self._request_save)

    # ---------- 將 UI 狀態轉發至 ViewModel ----------
    def _request_age_update(self):
        self.viewmodel.calculate_age(self.birth_dt.date(), self.session_dt.date())

    def _request_duplicate_check(self):
        self.viewmodel.check_duplicate(self.id_edit.text(), self.trial_edit.text())

    def _request_save(self):
        gender = self.gender_cb.currentText()
        if self.gender_cb.currentIndex() == 0:  # 「請選擇」視為未填
            gender = ""

        data = {
            "編號":     self.id_edit.text().strip(),
            "試次序號": self.trial_edit.text().strip(),
            "身高":     self.height_edit.text().strip(),
            "體重":     self.weight_edit.text().strip(),
            "性別":     gender,
            "出生日期": self.birth_dt.date().toString("yyyy-MM-dd"),
            "收案日期": self.session_dt.date().toString("yyyy-MM-dd"),
            "年齡":     self.age_edit.text(),
        }
        self.viewmodel.save_data(data)

    # ---------- ViewModel 訊號的反應 ----------
    def _on_duplicate_found(self, subject_id, trial_id):
        QMessageBox.warning(
            self, "資料重複",
            f"編號 {subject_id} 與試次序號 {trial_id} 的資料已存在!"
        )

    def _on_validation_error(self, title, message):
        QMessageBox.warning(self, title, message)
        # 把游標跳到對應欄位
        if "編號" in message:
            self.id_edit.setFocus()
        elif "試次序號" in message:
            self.trial_edit.setFocus()

    def _on_save_succeeded(self, message):
        QMessageBox.information(self, "儲存成功", message)

    def _on_save_failed(self, message):
        QMessageBox.critical(self, "儲存失敗", message)

    # ---------- Public API ----------
    def clear_fields(self):
        """清空所有欄位 (供「完成」按鈕呼叫)"""
        self.id_edit.clear()
        self.trial_edit.clear()
        self.height_edit.clear()
        self.weight_edit.clear()
        self.gender_cb.setCurrentIndex(0)
        self.birth_dt.setDate(QDate.currentDate())
        self.session_dt.setDate(QDate.currentDate())
        # dateChanged 訊號會自動觸發年齡重算


class LanguagePanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        lang_title = create_title("選擇語音語言服務")
        lang_title.setObjectName("LanguageTitle")
        layout.addWidget(lang_title)
        btn_layout = QHBoxLayout()

        btn_mandarin = QPushButton("國語")
        btn_mandarin.setObjectName("MadarinBtn")
        btn_taiwanese = QPushButton("台語")
        btn_taiwanese.setObjectName("TaiwaneseBtn")

        btn_layout.addWidget(btn_mandarin)
        btn_layout.addWidget(btn_taiwanese)
        
        layout.addLayout(btn_layout)


class LEDPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.addWidget(create_title("LED示範說明介面"))

        state_label = QLabel("LED狀態 :")
        state_label.setObjectName("LEDStateLabel")
        layout.addWidget(state_label)

        grid = QGridLayout()
        btns = ["受試前講解", "示範LED閃爍三次", "示範LED循環閃爍", "停止LED示範運作"]
        obj_names = ["PreTrialExplain", "Flash3Times", "LoopFlash", "StopLED"]
        for i, text in enumerate(btns):
            btn = QPushButton(text)
            btn.setObjectName(obj_names[i])
            grid.addWidget(btn, i // 2, i % 2)
        layout.addLayout(grid)
        
        layout.addWidget(QLabel("測試紀錄 :"))
        text_edit = QTextEdit()
        text_edit.setObjectName("Log")
        layout.addWidget(text_edit, stretch=1) 


class CameraView(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("獨立攝影機介面")
        self.setMinimumSize(800, 600)
        
        self.viewmodel = CameraViewModel()
        self._init_ui()
        self._bind_viewmodel()
        self.viewmodel.start()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 頂部資訊列 (FPS 與 錄影時間)
        top_info_layout = QHBoxLayout()
        self.fps_label = QLabel("FPS: 0")
        
        self.time_label = QLabel("🔴 00:00:00")
        self.time_label.setStyleSheet("color: red; font-weight: bold; font-size: 16px;")
        self.time_label.setVisible(False)  # 預設隱藏
        
        top_info_layout.addWidget(self.fps_label)
        top_info_layout.addStretch()
        top_info_layout.addWidget(self.time_label)
        layout.addLayout(top_info_layout)

        self.preview_label = QLabel("攝影機畫面預覽")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(400)
        self.preview_label.setStyleSheet("background-color: black; color: white;")
        layout.addWidget(self.preview_label, stretch=1)

        self.path_entry = QLineEdit()
        self.path_entry.setReadOnly(True)
        layout.addWidget(self.path_entry)

        btn_layout = QHBoxLayout()
        self.btn_record = QPushButton("開始錄影")
        self.btn_path = QPushButton("更改儲存資料位置")
        self.btn_finish = QPushButton("完成")
        
        btn_layout.addWidget(self.btn_record)
        btn_layout.addWidget(self.btn_path)
        btn_layout.addWidget(self.btn_finish)
        layout.addLayout(btn_layout)

    def _bind_viewmodel(self):
        self.viewmodel.fps_update.connect(self.fps_label.setText)
        self.viewmodel.frame_update.connect(self.update_preview)
        self.viewmodel.path_updated.connect(self.path_entry.setText)
        self.viewmodel.recording_status_changed.connect(self._update_record_ui)
        self.viewmodel.record_time_updated.connect(self.time_label.setText)

        self.btn_path.clicked.connect(self._choose_directory)
        self.btn_record.clicked.connect(self.viewmodel.toggle_recording)
        self.btn_finish.clicked.connect(lambda: print("TBD"))

    def _choose_directory(self):
        dir_path = QFileDialog.getExistingDirectory(self, "選擇儲存資料夾", self.viewmodel.save_dir)
        if dir_path:
            self.viewmodel.set_save_directory(dir_path)

    def _update_record_ui(self, is_recording):
        self.time_label.setVisible(is_recording)
        if is_recording:
            self.btn_record.setText("停止錄影")
            self.btn_record.setStyleSheet("background-color: #ff4444; color: white; font-weight: bold;")
        else:
            self.btn_record.setText("開始錄影")
            self.btn_record.setStyleSheet("")

    def update_preview(self, pixmap):
        scaled_pixmap = pixmap.scaled(
            self.preview_label.width(), self.preview_label.height(), 
            Qt.AspectRatioMode.KeepAspectRatio, 
            Qt.TransformationMode.SmoothTransformation
        )
        self.preview_label.setPixmap(scaled_pixmap)

    def closeEvent(self, event):
        self.viewmodel.stop()
        event.accept()


class SinglePageDashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(1100, 750) 
        
        main_layout = QHBoxLayout(self)
        
        left_col_widget = QWidget()
        left_col = QVBoxLayout(left_col_widget)
        left_col_widget.setMinimumWidth(450) 
        
        right_col_widget = QWidget()
        right_col = QVBoxLayout(right_col_widget)
        right_col_widget.setMinimumWidth(600) 
        
        # 儲存 reference 以便讓「完成」按鈕清空個人資料欄位
        self.personal_panel = PersonalPanel()
        self.language_panel = LanguagePanel()
        self.led_panel = LEDPanel()
        self.camera_view = CameraView()

        left_col.addWidget(self.personal_panel)
        left_col.addWidget(self.language_panel)
        left_col.addWidget(self.led_panel, stretch=1) 
        
        right_col.addWidget(self.camera_view, stretch=1)
        
        main_layout.addWidget(left_col_widget, 4)
        main_layout.addWidget(right_col_widget, 6)

        # 「完成」按鈕 → 清空個人資料登記欄位
        self.camera_view.btn_finish.clicked.connect(self.personal_panel.clear_fields)