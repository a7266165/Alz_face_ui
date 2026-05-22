import os
import sys

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QCursor
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QLabel,
    QSpinBox,
    QToolTip,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QSlider,
)

from utils.paths import resource_path

class NoWheelDateEdit(QDateEdit):
    def wheelEvent(self, event):
        event.ignore()


class NoWheelComboBox(QComboBox):
    def wheelEvent(self, event):
        event.ignore()


class NoWheelSpinBox(QSpinBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setValue(1)
        self.setRange(1, 999)
        self.setSingleStep(1)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAccelerated(True)

    def wheelEvent(self, event):
        event.ignore()


class HoverLabel(QLabel):
    def __init__(self, text, info_text):
        super().__init__(text)
        self.info_text = info_text

    def enterEvent(self, event):
        pos = QCursor.pos()
        QToolTip.showText(pos, self.info_text, self)
        super().enterEvent(event)

    def leaveEvent(self, event):
        QToolTip.hideText()
        super().leaveEvent(event)



class TutorialPlayer(QMediaPlayer):
    """封裝影片播放控制邏輯"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.audio_output = QAudioOutput(parent)
        self.setAudioOutput(self.audio_output)

    def toggle_pause(self):
        """暫停 / 繼續切換，回傳目前是否正在播放"""
        if self.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.pause()
            return False
        else:
            self.play()
            return True

    def safe_stop(self):
        """安全停止並釋放音訊資源"""
        self.stop()
        self.audio_output.deleteLater()


class TutorialDialog(QDialog):
    """受試者講解影片視窗"""

    def __init__(self, language, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"受試者講解 ({language})")
        self.setMinimumSize(640, 480)
        self._slider_pressed = False

        self.player = TutorialPlayer(self)
        self._init_ui(language)
        self._bind_player()

    def _init_ui(self, language):
        vbox = QVBoxLayout(self)

        # 影片畫面
        self.video_widget = QVideoWidget()
        self.player.setVideoOutput(self.video_widget)
        video_path = resource_path(
            os.path.join("assets", "video", f"{language}_tutorial.mp4")
        )
        self.player.setSource(QUrl.fromLocalFile(video_path))
        vbox.addWidget(self.video_widget, stretch=1)

        # 進度條與時間
        progress_layout = QHBoxLayout()
        self.time_label = QLabel("00:00 / 00:00")
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 0)
        progress_layout.addWidget(self.slider)
        progress_layout.addWidget(self.time_label)
        vbox.addLayout(progress_layout)

        # 按鈕列
        btn_layout = QHBoxLayout()

        self.btn_pause = QPushButton("暫停")
        self.btn_pause.clicked.connect(self._on_toggle_pause)

        self.btn_fullscreen = QPushButton("全螢幕")
        self.btn_fullscreen.clicked.connect(self._on_toggle_fullscreen)

        btn_close = QPushButton("關閉")
        btn_close.clicked.connect(self._on_close)

        btn_layout.addWidget(self.btn_pause)
        btn_layout.addWidget(self.btn_fullscreen)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_close)
        vbox.addLayout(btn_layout)

    def _bind_player(self):
        # 播放器 → 進度條
        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.positionChanged.connect(self._on_position_changed)

        # 進度條拖曳 → 播放器
        self.slider.sliderPressed.connect(self._on_slider_pressed)
        self.slider.sliderReleased.connect(self._on_slider_released)
        self.slider.sliderMoved.connect(self._on_slider_moved)

    def _on_duration_changed(self, duration):
        self.slider.setRange(0, duration)
        self._update_time_label(self.player.position(), duration)

    def _on_position_changed(self, position):
        if not self._slider_pressed:
            self.slider.setValue(position)
        self._update_time_label(position, self.player.duration())

    def _on_slider_pressed(self):
        self._slider_pressed = True

    def _on_slider_released(self):
        self._slider_pressed = False
        self.player.setPosition(self.slider.value())

    def _on_slider_moved(self, position):
        self._update_time_label(position, self.player.duration())

    def _update_time_label(self, position, duration):
        self.time_label.setText(
            f"{self._format_time(position)} / {self._format_time(duration)}"
        )

    @staticmethod
    def _format_time(ms):
        s = ms // 1000
        m, s = divmod(s, 60)
        return f"{m:02d}:{s:02d}"

    def _on_toggle_pause(self):
        is_playing = self.player.toggle_pause()
        self.btn_pause.setText("暫停" if is_playing else "繼續")

    def _on_toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
            self.btn_fullscreen.setText("全螢幕")
        else:
            self.showFullScreen()
            self.btn_fullscreen.setText("還原")

    def _on_close(self):
        self.player.safe_stop()
        self.accept()

    def closeEvent(self, event):
        self.player.safe_stop()
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._on_close()
        else:
            super().keyPressEvent(event)

    def start(self):
        self.player.play()
        self.exec()