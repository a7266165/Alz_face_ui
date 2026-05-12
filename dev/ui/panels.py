import os
from datetime import datetime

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
    QDialog,
    QApplication,
)
from PyQt6.QtCore import Qt, QDate, QUrl
from PyQt6.QtMultimedia import QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget

from ui.custom_widgets import NoWheelComboBox, NoWheelDateEdit, NoWheelSpinBox, HoverLabel
from viewmodels.personal_viewmodel import PersonalViewModel
from viewmodels.language_viewmodel import LanguageViewModel
from viewmodels.led_viewmodel import LEDViewModel
from viewmodels.camera_viewmodel import CameraViewModel
from viewmodels.session_viewmodel import SessionViewModel


def create_title(text):
    lbl = QLabel(text)
    lbl.setObjectName("SectionTitle")
    return lbl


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

        self.id_edit = QLineEdit();      self.id_edit.setObjectName("ID")
        self.trial_edit = QLineEdit();   self.trial_edit.setObjectName("TrialID")
        self.height_edit = QLineEdit();  self.height_edit.setObjectName("Height")
        self.weight_edit = QLineEdit();  self.weight_edit.setObjectName("Weight")

        grid.addWidget(HoverLabel("研究編號 :", "受試者的唯一識別碼，由醫院方自行定義"), 0, 0);     grid.addWidget(self.id_edit, 0, 1)
        grid.addWidget(HoverLabel("試次序號 :", "當前受試者於今日收案的累計次數順序。\n(當天第幾次收案。例如：當天第二次測驗，序號即為 2。)"), 0, 2); grid.addWidget(self.trial_edit, 0, 3)
        grid.addWidget(QLabel("身高 :"), 1, 0);     grid.addWidget(self.height_edit, 1, 1)
        grid.addWidget(QLabel("體重 :"), 1, 2);     grid.addWidget(self.weight_edit, 1, 3)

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

        grid.addWidget(QLabel("性別 :"), 2, 0);     grid.addWidget(self.gender_cb, 2, 1)
        grid.addWidget(QLabel("出生日期 :"), 2, 2); grid.addWidget(self.birth_dt, 2, 3)
        grid.addWidget(QLabel("收案日期 :"), 3, 0); grid.addWidget(self.session_dt, 3, 1)
        grid.addWidget(QLabel("年齡 :"), 3, 2);     grid.addWidget(self.age_edit, 3, 3)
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
        self.viewmodel.check_duplicate(self.id_edit.text(), self.trial_edit.text(), self.session_dt.date().toString("yyyy-MM-dd"))

    def _request_save(self):
        gender = self.gender_cb.currentText() if self.gender_cb.currentIndex() != 0 else ""
        self.viewmodel.save_data({
            "編號":     self.id_edit.text().strip(),
            "試次序號": self.trial_edit.text().strip(),
            "身高":     self.height_edit.text().strip(),
            "體重":     self.weight_edit.text().strip(),
            "性別":     gender,
            "出生日期": self.birth_dt.date().toString("yyyy-MM-dd"),
            "收案日期": self.session_dt.date().toString("yyyy-MM-dd"),
            "年齡":     self.age_edit.text(),
        })

    def _on_duplicate_found(self, subject_id, trial_id, session_date):
        QMessageBox.warning(
            self, "資料重複",
            f"編號 {subject_id} 與試次序號 {trial_id} 在 {session_date} 的資料已存在!"
        )

    def _on_validation_error(self, title, message):
        QMessageBox.warning(self, title, message)
        if "編號" in message:
            self.id_edit.setFocus()
        elif "試次序號" in message:
            self.trial_edit.setFocus()

    def _on_save_succeeded(self, message):
        QMessageBox.information(self, "儲存成功", message)

    def _on_save_failed(self, message):
        QMessageBox.critical(self, "儲存失敗", message)

    def _reset_widgets(self):
        self.id_edit.clear()
        self.trial_edit.clear()
        self.height_edit.clear()
        self.weight_edit.clear()
        self.gender_cb.setCurrentIndex(0)
        self.birth_dt.setDate(QDate.currentDate())
        self.session_dt.setDate(QDate.currentDate())


# ============================================================
# 語音語言服務選擇
# ============================================================
class LanguagePanel(QFrame):
    SELECTED_QSS = "background-color: rgb(30, 144, 255); color: white; border: 2px solid black;"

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
        self.btn_mandarin = QPushButton("國語");   self.btn_mandarin.setObjectName("MadarinBtn")
        self.btn_taiwanese = QPushButton("台語");  self.btn_taiwanese.setObjectName("TaiwaneseBtn")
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


# ============================================================
# LED 示範說明面板
# ============================================================
class LEDPanel(QFrame):
    def __init__(self, led_vm: LEDViewModel, session_vm: SessionViewModel):
        super().__init__()
        self.setObjectName("Card")
        self.led_vm = led_vm
        self.session_vm = session_vm
        self._init_ui()
        self._bind_viewmodels()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(create_title("LED示範說明介面"))

        state_row = QHBoxLayout()
        state_label = QLabel("LED狀態 :")
        state_label.setObjectName("LEDStateLabel")
        self.status_text = QLabel("--")
        self.status_text.setStyleSheet("font-weight: bold;")
        state_row.addWidget(state_label)
        state_row.addWidget(self.status_text)
        state_row.addStretch()
        layout.addLayout(state_row)

        grid = QGridLayout()
        self.btn_tutorial = QPushButton("受試前講解");      self.btn_tutorial.setObjectName("PreTrialExplain")
        self.btn_flash3 = QPushButton("示範LED閃爍三次");   self.btn_flash3.setObjectName("Flash3Times")
        self.btn_loop = QPushButton("示範LED循環閃爍");     self.btn_loop.setObjectName("LoopFlash")
        self.btn_stop = QPushButton("停止LED示範運作");     self.btn_stop.setObjectName("StopLED")
        for i, btn in enumerate([self.btn_tutorial, self.btn_flash3, self.btn_loop, self.btn_stop]):
            grid.addWidget(btn, i // 2, i % 2)
        layout.addLayout(grid)

        layout.addWidget(QLabel("測試紀錄 :"))
        self.log_edit = QTextEdit()
        self.log_edit.setObjectName("Log")
        self.log_edit.setReadOnly(True)
        layout.addWidget(self.log_edit, stretch=1)

    def _bind_viewmodels(self):
        self.btn_tutorial.clicked.connect(self.session_vm.request_tutorial)
        self.btn_flash3.clicked.connect(self.led_vm.flash_three_times)
        self.btn_loop.clicked.connect(self.led_vm.cycle_flash)
        self.btn_stop.clicked.connect(self.led_vm.stop)

        self.led_vm.status_changed.connect(self.status_text.setText)
        self.led_vm.log_message.connect(self._append_log)
        self.session_vm.log_message.connect(self._append_log)
        self.session_vm.tutorial_requested.connect(self._show_tutorial_dialog)
        self.session_vm.error_occurred.connect(self._show_error)

    def _append_log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_edit.append(f"[{timestamp}] {message}")

    def _show_tutorial_dialog(self, language):
        dlg = QDialog(self)
        dlg.setWindowTitle(f"受試者講解 ({language})")
        dlg.setMinimumSize(640, 480)
        vbox = QVBoxLayout(dlg)

        video_widget = QVideoWidget()
        player = QMediaPlayer(dlg)
        player.setVideoOutput(video_widget)

        video_path = os.path.abspath(
            os.path.join("assets", "video", f"{language}_tutorial.mp4")
        )
        player.setSource(QUrl.fromLocalFile(video_path))
        vbox.addWidget(video_widget, stretch=1)

        btn_layout = QHBoxLayout()
        btn_close = QPushButton("關閉")
        btn_close.clicked.connect(dlg.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_close)
        vbox.addLayout(btn_layout)

        player.play()
        dlg.finished.connect(player.stop)
        dlg.exec()

    def _show_error(self, title, message):
        QMessageBox.warning(self, title, message)


# ============================================================
# 攝影機預覽與錄製
# ============================================================
class CameraView(QWidget):
    def __init__(self, camera_vm: CameraViewModel, session_vm: SessionViewModel):
        super().__init__()
        self.setWindowTitle("獨立攝影機介面")
        self.setMinimumSize(800, 600)
        self.camera_vm = camera_vm
        self.session_vm = session_vm
        self._init_ui()
        self._bind_viewmodels()
        self.camera_vm.start()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        # 頂部資訊列
        top_info_layout = QHBoxLayout()
        self.fps_label = QLabel("FPS: 0")
        self.time_label = QLabel("🔴 00:00:00")
        self.time_label.setStyleSheet("color: red; font-weight: bold; font-size: 16px;")
        self.time_label.setVisible(False)
        top_info_layout.addWidget(self.fps_label)
        top_info_layout.addStretch()
        top_info_layout.addWidget(self.time_label)
        layout.addLayout(top_info_layout)

        # 攝影機預覽
        self.preview_label = QLabel("攝影機畫面預覽")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(400)
        self.preview_label.setStyleSheet("background-color: black; color: white;")
        layout.addWidget(self.preview_label, stretch=1)

        # 儲存路徑
        self.path_entry = QLineEdit()
        self.path_entry.setReadOnly(True)
        layout.addWidget(self.path_entry)

        # NOTE: 目前停用幀數上限設定
        # 幀數上限設定 + 已錄製顯示
        # frame_row = QHBoxLayout()
        # frame_row.addWidget(QLabel("錄製幀數上限 :"))
        # self.frame_limit_input = NoWheelSpinBox()
        # self.frame_limit_input.setRange(0, 999_999)
        # self.frame_limit_input.setSingleStep(30)        # 30 fps → 一格 ≈ 1 秒
        # self.frame_limit_input.setSpecialValueText("不限制")  # 當值為 0 時顯示
        # self.frame_limit_input.setValue(1216)
        # self.frame_limit_input.setSuffix(" 幀")
        # self.frame_limit_input.setMinimumWidth(140)
        # frame_row.addWidget(self.frame_limit_input)

        # self.frame_count_label = QLabel("")
        # self.frame_count_label.setStyleSheet("color: #555;")
        # frame_row.addSpacing(15)
        # frame_row.addWidget(self.frame_count_label)
        # frame_row.addStretch()
        # layout.addLayout(frame_row)

        # 操作按鈕
        btn_layout = QHBoxLayout()
        self.btn_record = QPushButton("開始錄影")
        self.btn_path = QPushButton("更改儲存資料位置")
        self.btn_finish = QPushButton("完成")
        btn_layout.addWidget(self.btn_record)
        btn_layout.addWidget(self.btn_path)
        btn_layout.addWidget(self.btn_finish)
        layout.addLayout(btn_layout)

    def _bind_viewmodels(self):
        # CameraVM → View
        self.camera_vm.fps_update.connect(self.fps_label.setText)
        self.camera_vm.frame_update.connect(self._update_preview)
        self.camera_vm.path_updated.connect(self.path_entry.setText)
        self.camera_vm.record_time_updated.connect(self.time_label.setText)
        # self.camera_vm.frame_count_updated.connect(self._update_frame_count)
        self.camera_vm.frame_limit_auto_stopped.connect(self._on_recording_auto_stopped)

        # SessionVM → View
        self.session_vm.recording_state_changed.connect(self._on_recording_state_changed)
        self.session_vm.error_occurred.connect(self._show_error)

        # View → VM
        # self.frame_limit_input.valueChanged.connect(self.camera_vm.set_max_frames)
        self.btn_path.clicked.connect(self._choose_directory)
        self.btn_record.clicked.connect(self.session_vm.toggle_recording)
        self.btn_finish.clicked.connect(self.session_vm.finish)

    def _choose_directory(self):
        dir_path = QFileDialog.getExistingDirectory(self, "選擇儲存資料夾", self.camera_vm.save_dir)
        if dir_path:
            self.camera_vm.set_save_directory(dir_path)

    def _on_recording_state_changed(self, state):
        if state == SessionViewModel.STATE_IDLE:
            self.btn_record.setText("開始錄影")
            self.btn_record.setStyleSheet("")
            self.time_label.setVisible(False)
            # self.frame_count_label.setVisible(False)
            # self.frame_limit_input.setEnabled(True)
        elif state == SessionViewModel.STATE_PREPARING:
            self.btn_record.setText("準備中…(點擊取消)")
            self.btn_record.setStyleSheet("background-color: #ffaa00; color: white; font-weight: bold;")
            self.time_label.setVisible(False)
            # self.frame_count_label.setVisible(False)
            # self.frame_limit_input.setEnabled(False)
        elif state == SessionViewModel.STATE_RECORDING:
            self.btn_record.setText("停止錄影")
            self.btn_record.setStyleSheet("background-color: #ff4444; color: white; font-weight: bold;")
            self.time_label.setVisible(True)
            # self.frame_count_label.setVisible(True)
            # self.frame_limit_input.setEnabled(False)
    # def _update_frame_count(self, current, max_frames):
    #     if max_frames > 0:
    #         self.frame_count_label.setText(f"已錄製 {current} / {max_frames} 幀")
    #     else:
    #         self.frame_count_label.setText(f"已錄製 {current} 幀")

    def _on_recording_auto_stopped(self):
        QMessageBox.information(self, "錄製完成", f"已超過錄製時間上限 {self.camera_vm.max_frames / 30 / 60:.0f} 分鐘, 錄製自動停止.")

    def _show_error(self, title, message):
        QMessageBox.warning(self, title, message)

    def _update_preview(self, pixmap):
        scaled = pixmap.scaled(
            self.preview_label.width(), self.preview_label.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)


# ============================================================
# 主畫面:組裝所有 VM 與 panel
# ============================================================
class SinglePageDashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(1100, 750)

        # 1. 建立所有 ViewModel
        self.personal_vm = PersonalViewModel()
        self.language_vm = LanguageViewModel()
        self.led_vm = LEDViewModel()
        self.camera_vm = CameraViewModel()
        self.session_vm = SessionViewModel(
            personal_vm=self.personal_vm,
            language_vm=self.language_vm,
            led_vm=self.led_vm,
            camera_vm=self.camera_vm,
        )

        # 2. 建立 panel 並注入對應 VM
        self.personal_panel = PersonalPanel(self.personal_vm)
        self.language_panel = LanguagePanel(self.language_vm)
        self.led_panel = LEDPanel(self.led_vm, self.session_vm)
        self.camera_view = CameraView(self.camera_vm, self.session_vm)

        # 3. 版面配置
        main_layout = QHBoxLayout(self)

        left_col_widget = QWidget()
        left_col = QVBoxLayout(left_col_widget)
        left_col_widget.setMinimumWidth(450)
        left_col.addWidget(self.personal_panel)
        left_col.addWidget(self.language_panel)
        left_col.addWidget(self.led_panel, stretch=1)

        right_col_widget = QWidget()
        right_col = QVBoxLayout(right_col_widget)
        right_col_widget.setMinimumWidth(600)
        right_col.addWidget(self.camera_view, stretch=1)

        main_layout.addWidget(left_col_widget, 4)
        main_layout.addWidget(right_col_widget, 6)

        # 4. 應用程式結束時釋放硬體資源
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self._cleanup)

    def _cleanup(self):
        try:
            self.camera_vm.stop()
        except Exception as e:
            print(f"[Dashboard] camera 停止失敗: {e}")
        try:
            self.led_vm.close()
        except Exception as e:
            print(f"[Dashboard] LED 關閉失敗: {e}")
