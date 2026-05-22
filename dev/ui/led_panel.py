import os
from datetime import datetime

from PyQt6.QtCore import QUrl
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from ui.widget_helper import create_title
from utils.paths import resource_path
from viewmodels.led_viewmodel import LEDViewModel
from viewmodels.session_viewmodel import SessionViewModel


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
        self.btn_tutorial = QPushButton("受試前講解")
        self.btn_tutorial.setObjectName("PreTrialExplain")
        self.btn_flash3 = QPushButton("示範LED閃爍三次")
        self.btn_flash3.setObjectName("Flash3Times")
        self.btn_loop = QPushButton("示範LED循環閃爍")
        self.btn_loop.setObjectName("LoopFlash")
        self.btn_stop = QPushButton("停止LED示範運作")
        self.btn_stop.setObjectName("StopLED")
        for i, btn in enumerate(
            [self.btn_tutorial, self.btn_flash3, self.btn_loop, self.btn_stop]
        ):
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
        audio_output = QAudioOutput(dlg)
        player.setAudioOutput(audio_output)
        player.setVideoOutput(video_widget)

        video_path = resource_path(
            os.path.join("assets", "video", f"{language}_tutorial.mp4")
        )
        player.setSource(QUrl.fromLocalFile(video_path))
        vbox.addWidget(video_widget, stretch=1)

        btn_layout = QHBoxLayout()
        btn_close = QPushButton("關閉")
        
        def close_dialog():
            player.stop()          # 先停止播放
            audio_output.deleteLater()  # 排程釋放音訊
            dlg.accept()           # 再關閉視窗

        btn_close.clicked.connect(close_dialog)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_close)
        vbox.addLayout(btn_layout)


        player.play()
        dlg.finished.connect(player.stop)
        dlg.exec()

    def _show_error(self, title, message):
        QMessageBox.warning(self, title, message)
