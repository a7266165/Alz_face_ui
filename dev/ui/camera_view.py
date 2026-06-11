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

from viewmodels import CameraViewModel, SessionViewModel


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

    def _choose_directory(self):
        dir_path = QFileDialog.getExistingDirectory(
            self, "選擇儲存資料夾", self.camera_vm.save_dir
        )
        if dir_path:
            self.camera_vm.set_save_directory(dir_path)

    def _on_recording_state_changed(self, state):
        if state == SessionViewModel.STATE_IDLE:
            self.btn_record.setText("開始錄影")
            self.btn_record.setStyleSheet("")
            self.time_label.setVisible(False)
        elif state == SessionViewModel.STATE_PREPARING:
            self.btn_record.setText("準備中…(點擊取消)")
            self.btn_record.setStyleSheet(
                "background-color: #ffaa00; color: white; font-weight: bold;"
            )
            self.time_label.setVisible(False)
        elif state == SessionViewModel.STATE_RECORDING:
            self.btn_record.setText("停止錄影")
            self.btn_record.setStyleSheet(
                "background-color: #ff4444; color: white; font-weight: bold;"
            )
            self.time_label.setVisible(True)

    def _on_recording_auto_stopped(self):
        QMessageBox.information(
            self,
            "錄製完成",
            f"已超過錄製時間上限 {self.camera_vm.max_frames / 30 / 60:.0f} 分鐘, 錄製自動停止.",
        )

    def _update_preview(self, pixmap):
        scaled = pixmap.scaled(
            self.preview_label.width(),
            self.preview_label.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)
