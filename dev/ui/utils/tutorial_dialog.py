import os

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from utils.paths import resource_path


class TutorialDialog(QDialog):
    """受試者講解影片視窗"""

    def __init__(self, language, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"受試者講解 ({language})")
        self.setMinimumSize(640, 480)
        self._slider_pressed = False
        self._released = False  # _on_close 與 closeEvent 可能都觸發,僅釋放一次

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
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
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            self.btn_pause.setText("繼續")
        else:
            self.player.play()
            self.btn_pause.setText("暫停")

    def _on_toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
            self.btn_fullscreen.setText("全螢幕")
        else:
            self.showFullScreen()
            self.btn_fullscreen.setText("還原")

    def _on_close(self):
        self._stop_and_release()
        self.accept()

    def closeEvent(self, event):
        self._stop_and_release()
        event.accept()

    def _stop_and_release(self):
        """完整停止並切斷播放器的輸出/來源。

        播放中關窗時,若不先 stop 並清空 source/output 就讓播放器被銷毀,
        Windows 媒體後端會在解碼管線仍運作時被拆除而卡死整個事件迴圈
        (連帶凍結主收案 UI)。需防重入:_on_close 與 closeEvent 可能都會呼叫。
        """
        if self._released:
            return
        self._released = True
        self.player.stop()
        self.player.setSource(QUrl())
        self.player.setVideoOutput(None)
        self.player.setAudioOutput(None)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._on_close()
        else:
            super().keyPressEvent(event)

    def start(self):
        self.player.play()
        self.exec()
