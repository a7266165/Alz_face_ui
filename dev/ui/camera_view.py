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
        self.session_vm.recording_state_changed.connect(
            self._on_recording_state_changed
        )
        self.session_vm.error_occurred.connect(self._show_error)

        # View → VM
        # self.frame_limit_input.valueChanged.connect(self.camera_vm.set_max_frames)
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
            # self.frame_count_label.setVisible(False)
            # self.frame_limit_input.setEnabled(True)
        elif state == SessionViewModel.STATE_PREPARING:
            self.btn_record.setText("準備中…(點擊取消)")
            self.btn_record.setStyleSheet(
                "background-color: #ffaa00; color: white; font-weight: bold;"
            )
            self.time_label.setVisible(False)
            # self.frame_count_label.setVisible(False)
            # self.frame_limit_input.setEnabled(False)
        elif state == SessionViewModel.STATE_RECORDING:
            self.btn_record.setText("停止錄影")
            self.btn_record.setStyleSheet(
                "background-color: #ff4444; color: white; font-weight: bold;"
            )
            self.time_label.setVisible(True)
            # self.frame_count_label.setVisible(True)
            # self.frame_limit_input.setEnabled(False)

    # def _update_frame_count(self, current, max_frames):
    #     if max_frames > 0:
    #         self.frame_count_label.setText(f"已錄製 {current} / {max_frames} 幀")
    #     else:
    #         self.frame_count_label.setText(f"已錄製 {current} 幀")

    def _on_recording_auto_stopped(self):
        QMessageBox.information(
            self,
            "錄製完成",
            f"已超過錄製時間上限 {self.camera_vm.max_frames / 30 / 60:.0f} 分鐘, 錄製自動停止.",
        )

    def _show_error(self, title, message):
        QMessageBox.warning(self, title, message)

    def _update_preview(self, pixmap):
        scaled = pixmap.scaled(
            self.preview_label.width(),
            self.preview_label.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)
