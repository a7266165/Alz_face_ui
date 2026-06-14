from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.utils.widgets import NoWheelSpinBox, set_qss_property
from viewmodels import CameraViewModel, SessionViewModel


# ============================================================
# 攝影機預覽與錄製
# ============================================================
class CameraPanel(QWidget):
    def __init__(self, camera_vm: CameraViewModel, session_vm: SessionViewModel):
        super().__init__()
        self.setMinimumSize(800, 600)
        self.camera_vm = camera_vm
        self.session_vm = session_vm
        self._init_ui()
        self._bind_viewmodels()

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

        # --- 暫時性: 偵測框線粗度即時調校 (供收案者當面調整);調定後移除此區塊並把粗度寫死 ---
        self.thickness_spin = NoWheelSpinBox()
        self.thickness_spin.setRange(1, 15)
        self.thickness_spin.setValue(self.camera_vm.box_thickness)
        top_info_layout.addWidget(QLabel("｜框線粗度"))
        top_info_layout.addWidget(self.thickness_spin)
        # --- 暫時性區塊結束 ---

        top_info_layout.addStretch()
        top_info_layout.addWidget(self.time_label)
        layout.addLayout(top_info_layout)

        # 攝影機預覽
        self.preview_label = QLabel("攝影機畫面預覽")
        self.preview_label.setObjectName("CameraPreview")  # 樣式見 style.py
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(400)
        layout.addWidget(self.preview_label, stretch=1)

        # 儲存路徑
        self.path_entry = QLineEdit()
        self.path_entry.setReadOnly(True)
        layout.addWidget(self.path_entry)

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
        self.camera_vm.frame_limit_auto_stopped.connect(self._on_recording_auto_stopped)
        # 啟動期攝影機缺席走預覽佔位文字,不彈 modal (錄影中失敗才由 session 彈窗)
        self.camera_vm.camera_error.connect(self.preview_label.setText)

        # SessionVM → View
        self.session_vm.recording_state_changed.connect(
            self._on_recording_state_changed
        )

        # View → VM
        self.btn_path.clicked.connect(self._choose_directory)
        self.btn_record.clicked.connect(self.session_vm.toggle_recording)
        self.btn_finish.clicked.connect(self.session_vm.finish)
        # 暫時性: 框線粗度即時調校 (調定後連同上方 spinbox 一併移除)
        self.thickness_spin.valueChanged.connect(self.camera_vm.set_box_thickness)

    def _choose_directory(self):
        dir_path = QFileDialog.getExistingDirectory(
            self, "選擇儲存資料夾", self.camera_vm.save_dir
        )
        if dir_path:
            self.camera_vm.set_save_directory(dir_path)

    BTN_RECORD_TEXTS = {
        SessionViewModel.STATE_IDLE: "開始錄影",
        SessionViewModel.STATE_PREPARING: "準備中…(點擊取消)",
        SessionViewModel.STATE_RECORDING: "停止錄影",
    }

    def _on_recording_state_changed(self, state):
        self.btn_record.setText(self.BTN_RECORD_TEXTS[state])
        # 顏色由 style.py 的 [recState] 規則決定,狀態字串即屬性值
        set_qss_property(self.btn_record, "recState", state)
        self.time_label.setVisible(state == SessionViewModel.STATE_RECORDING)

    def _on_recording_auto_stopped(self):
        QMessageBox.information(
            self,
            "錄製完成",
            f"已超過錄製時間上限 {self.camera_vm.max_record_minutes} 分鐘, 錄製自動停止.",
        )

    def _update_preview(self, pixmap):
        scaled = pixmap.scaled(
            self.preview_label.width(),
            self.preview_label.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)
