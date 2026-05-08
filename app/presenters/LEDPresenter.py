from hardware.LED import ArduinoController
from UI.LED_GUI import LEDWindow
from PyQt6 import QtWidgets, QtCore, QtGui
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
import sys
import os

from ._path_utils import resource_path


class VideoPlayerDialog(QtWidgets.QDialog):
    """YouTube 風格彈出式影片播放視窗"""

    def __init__(self, video_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("受試前講解影片")
        self.resize(960, 640)
        self.setMinimumSize(640, 480)
        self.setStyleSheet("background-color: rgb(24, 24, 24);")

        self._is_fullscreen = False
        self._is_slider_pressed = False
        self._normal_geometry = None 

        self._setup_player()
        self._setup_ui()
        self._connect_signals()

        # 載入並自動播放影片
        self.media_player.setSource(QtCore.QUrl.fromLocalFile(video_path))
        self.media_player.play()

        # 控制列自動隱藏計時器（全螢幕時使用）
        self._hide_timer = QtCore.QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(3000)
        self._hide_timer.timeout.connect(self._auto_hide_controls)
        self.setMouseTracking(True)

    # ==================== 初始化 ====================

    def _setup_player(self):
        self.media_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(0.7)

    def _setup_ui(self):
        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ===== 影片顯示區域 =====
        self.video_widget = QVideoWidget()
        self.video_widget.setStyleSheet("background-color: black;")
        self.media_player.setVideoOutput(self.video_widget)
        self.video_widget.setMouseTracking(True)
        main_layout.addWidget(self.video_widget, 1)

        # ===== 底部控制列 =====
        self.controls_widget = QtWidgets.QWidget()
        self.controls_widget.setFixedHeight(90)
        self.controls_widget.setStyleSheet("background-color: rgba(24, 24, 24, 230);")
        controls_layout = QtWidgets.QVBoxLayout(self.controls_widget)
        controls_layout.setContentsMargins(12, 4, 12, 8)
        controls_layout.setSpacing(4)

        # --- 進度條（YouTube 紅色風格）---
        self.progress_slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.progress_slider.setRange(0, 1000)
        self.progress_slider.setValue(0)
        self.progress_slider.setStyleSheet(self._progress_slider_style())
        controls_layout.addWidget(self.progress_slider)

        # --- 按鈕列 ---
        btn_row = QtWidgets.QHBoxLayout()
        btn_row.setSpacing(8)

        # 播放 / 暫停
        self.btn_play_pause = QtWidgets.QPushButton("⏸")
        self.btn_play_pause.setFixedSize(40, 40)
        self.btn_play_pause.setStyleSheet(self._icon_btn_style())
        btn_row.addWidget(self.btn_play_pause)

        # 停止
        self.btn_stop = QtWidgets.QPushButton("⏹")
        self.btn_stop.setFixedSize(40, 40)
        self.btn_stop.setStyleSheet(self._icon_btn_style())
        btn_row.addWidget(self.btn_stop)

        # 時間標籤
        self.label_time = QtWidgets.QLabel("00:00 / 00:00")
        self.label_time.setStyleSheet(
            "color: rgb(255, 255, 255); font-size: 13px; font-family: Consolas, monospace; padding: 0 8px;"
        )
        btn_row.addWidget(self.label_time)

        btn_row.addStretch()

        # 音量圖示（靜音切換）
        self.btn_mute = QtWidgets.QPushButton("🔊")
        self.btn_mute.setFixedSize(40, 40)
        self.btn_mute.setStyleSheet(self._icon_btn_style())
        btn_row.addWidget(self.btn_mute)

        # 音量滑桿
        self.volume_slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(70)
        self.volume_slider.setFixedWidth(100)
        self.volume_slider.setStyleSheet(self._volume_slider_style())
        btn_row.addWidget(self.volume_slider)

        # 音量百分比
        self.label_volume = QtWidgets.QLabel("70%")
        self.label_volume.setFixedWidth(40)
        self.label_volume.setStyleSheet("color: rgb(200, 200, 200); font-size: 12px;")
        btn_row.addWidget(self.label_volume)

        # 全螢幕
        self.btn_fullscreen = QtWidgets.QPushButton("⛶")
        self.btn_fullscreen.setFixedSize(40, 40)
        self.btn_fullscreen.setStyleSheet(self._icon_btn_style())
        btn_row.addWidget(self.btn_fullscreen)

        # 關閉
        self.btn_close = QtWidgets.QPushButton("✕")
        self.btn_close.setFixedSize(40, 40)
        self.btn_close.setStyleSheet(self._icon_btn_style_red())
        btn_row.addWidget(self.btn_close)

        controls_layout.addLayout(btn_row)
        main_layout.addWidget(self.controls_widget)

    def _connect_signals(self):
        self.btn_play_pause.clicked.connect(self._toggle_play_pause)
        self.btn_stop.clicked.connect(self._stop_video)
        self.btn_mute.clicked.connect(self._toggle_mute)
        self.btn_fullscreen.clicked.connect(self._toggle_fullscreen)
        self.btn_close.clicked.connect(self.close)

        self.volume_slider.valueChanged.connect(self._on_volume_changed)

        self.progress_slider.sliderPressed.connect(self._on_slider_pressed)
        self.progress_slider.sliderReleased.connect(self._on_slider_released)
        self.progress_slider.sliderMoved.connect(self._on_slider_moved)

        self.media_player.positionChanged.connect(self._on_position_changed)
        self.media_player.durationChanged.connect(self._on_duration_changed)
        self.media_player.playbackStateChanged.connect(self._on_playback_state_changed)

    # ==================== 播放控制 ====================

    def _toggle_play_pause(self):
        if self.media_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.media_player.pause()
        else:
            self.media_player.play()

    def _stop_video(self):
        self.media_player.stop()

    def _on_playback_state_changed(self, state):
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self.btn_play_pause.setText("⏸")
        else:
            self.btn_play_pause.setText("▶")

    # ==================== 進度條 ====================

    def _on_position_changed(self, position):
        if not self._is_slider_pressed:
            duration = self.media_player.duration()
            if duration > 0:
                slider_val = int(position / duration * 1000)
                self.progress_slider.setValue(slider_val)
        self._update_time_label()

    def _on_duration_changed(self, duration):
        self._update_time_label()

    def _on_slider_pressed(self):
        self._is_slider_pressed = True

    def _on_slider_released(self):
        self._is_slider_pressed = False
        duration = self.media_player.duration()
        if duration > 0:
            position = int(self.progress_slider.value() / 1000 * duration)
            self.media_player.setPosition(position)

    def _on_slider_moved(self, value):
        duration = self.media_player.duration()
        if duration > 0:
            position = int(value / 1000 * duration)
            current_str = self._format_time(position)
            total_str = self._format_time(duration)
            self.label_time.setText(f"{current_str} / {total_str}")

    def _update_time_label(self):
        position = self.media_player.position()
        duration = self.media_player.duration()
        current_str = self._format_time(position)
        total_str = self._format_time(duration)
        self.label_time.setText(f"{current_str} / {total_str}")

    @staticmethod
    def _format_time(ms):
        total_seconds = ms // 1000
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes:02d}:{seconds:02d}"

    # ==================== 音量控制 ====================

    def _on_volume_changed(self, value):
        volume = value / 100.0
        self.audio_output.setVolume(volume)
        self.label_volume.setText(f"{value}%")
        if value == 0:
            self.btn_mute.setText("🔇")
        elif value < 50:
            self.btn_mute.setText("🔉")
        else:
            self.btn_mute.setText("🔊")

    def _toggle_mute(self):
        if self.audio_output.isMuted():
            self.audio_output.setMuted(False)
            self._on_volume_changed(self.volume_slider.value())
        else:
            self.audio_output.setMuted(True)
            self.btn_mute.setText("🔇")

    # ==================== 全螢幕 ====================

    def _toggle_fullscreen(self):
        if self._is_fullscreen:
            self._exit_fullscreen()
        else:
            self._enter_fullscreen()

    def _enter_fullscreen(self):
        self._normal_geometry = self.geometry()
        self.showFullScreen()
        self._is_fullscreen = True
        self._hide_timer.start()

    def _exit_fullscreen(self):
        self.showNormal()
        if self._normal_geometry:
            self.setGeometry(self._normal_geometry)
        self._is_fullscreen = False
        self.controls_widget.show()
        self._hide_timer.stop()

    # ==================== 控制列自動隱藏（全螢幕播放時）====================

    def mouseMoveEvent(self, event):
        if self._is_fullscreen:
            self.controls_widget.show()
            self.setCursor(QtCore.Qt.CursorShape.ArrowCursor)
            self._hide_timer.start()
        super().mouseMoveEvent(event)

    def _auto_hide_controls(self):
        if self._is_fullscreen and self.media_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.controls_widget.hide()
            self.setCursor(QtCore.Qt.CursorShape.BlankCursor)

    # ==================== 鍵盤快捷鍵 ====================

    def keyPressEvent(self, event):
        key = event.key()
        if key == QtCore.Qt.Key.Key_Space:
            self._toggle_play_pause()
        elif key == QtCore.Qt.Key.Key_Escape:
            if self._is_fullscreen:
                self._exit_fullscreen()
            else:
                self.close()
        elif key == QtCore.Qt.Key.Key_F or key == QtCore.Qt.Key.Key_F11:
            self._toggle_fullscreen()
        elif key == QtCore.Qt.Key.Key_M:
            self._toggle_mute()
        elif key == QtCore.Qt.Key.Key_Right:
            self.media_player.setPosition(self.media_player.position() + 5000)
        elif key == QtCore.Qt.Key.Key_Left:
            self.media_player.setPosition(max(0, self.media_player.position() - 5000))
        elif key == QtCore.Qt.Key.Key_Up:
            new_val = min(100, self.volume_slider.value() + 5)
            self.volume_slider.setValue(new_val)
        elif key == QtCore.Qt.Key.Key_Down:
            new_val = max(0, self.volume_slider.value() - 5)
            self.volume_slider.setValue(new_val)
        else:
            super().keyPressEvent(event)

    # ==================== 滑鼠雙擊切換全螢幕 ====================

    def mouseDoubleClickEvent(self, event):
        self._toggle_fullscreen()
        super().mouseDoubleClickEvent(event)

    # ==================== 關閉視窗 ====================

    def closeEvent(self, event):
        if self._is_fullscreen:
            self._exit_fullscreen()
        self.media_player.stop()
        self.media_player.setSource(QtCore.QUrl())
        event.accept()

    # ==================== 樣式表 ====================

    @staticmethod
    def _progress_slider_style():
        return """
            QSlider::groove:horizontal {
                height: 5px;
                background: rgb(80, 80, 80);
                border-radius: 2px;
            }
            QSlider::sub-page:horizontal {
                background: rgb(255, 0, 0);
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: rgb(255, 0, 0);
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }
            QSlider::handle:horizontal:hover {
                background: rgb(255, 50, 50);
                width: 16px;
                height: 16px;
                margin: -6px 0;
                border-radius: 8px;
            }
        """

    @staticmethod
    def _volume_slider_style():
        return """
            QSlider::groove:horizontal {
                height: 4px;
                background: rgb(80, 80, 80);
                border-radius: 2px;
            }
            QSlider::sub-page:horizontal {
                background: rgb(255, 255, 255);
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: rgb(255, 255, 255);
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }
            QSlider::handle:horizontal:hover {
                background: rgb(220, 220, 220);
            }
        """

    @staticmethod
    def _icon_btn_style():
        return """
            QPushButton {
                background-color: transparent;
                color: rgb(255, 255, 255);
                border: none;
                font-size: 18px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 30);
            }
            QPushButton:pressed {
                background-color: rgba(255, 255, 255, 50);
            }
        """

    @staticmethod
    def _icon_btn_style_red():
        return """
            QPushButton {
                background-color: transparent;
                color: rgb(255, 80, 80);
                border: none;
                font-size: 18px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: rgba(255, 80, 80, 40);
            }
            QPushButton:pressed {
                background-color: rgba(255, 80, 80, 70);
            }
        """


class LEDPresenter:
    def __init__(self, arduino_controller=None):
        self.view = LEDWindow()
        if arduino_controller is None:
            raise ValueError("ArduinoController instance is required.")
        self.led_controller : ArduinoController = arduino_controller

        self.language = ""  # 語音語言選擇（由外部設定）

        # voice_over 資料夾路徑（presenters/voice_over）
        # self.voice_over_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_over")
        self.voice_over_dir = resource_path(os.path.join("voice_over"))

        # ====== 影片播放視窗（用於受試前講解影片播放）======
        self.video_dialog = None
        # ====== 影片播放視窗初始化結束 ======

        # ====== 音訊播放器初始化（用於示範LED閃爍三次語音播放）======
        self.flicker_3times_player = QMediaPlayer()
        self.flicker_3times_audio_output = QAudioOutput()
        self.flicker_3times_player.setAudioOutput(self.flicker_3times_audio_output)
        self.flicker_3times_audio_output.setVolume(1.0)
        # ====== 音訊播放器初始化結束 ======

        # ====== 音訊播放器初始化（用於示範LED循環閃爍語音播放）======
        self.cycle_flicker_player = QMediaPlayer()
        self.cycle_flicker_audio_output = QAudioOutput()
        self.cycle_flicker_player.setAudioOutput(self.cycle_flicker_audio_output)
        self.cycle_flicker_audio_output.setVolume(1.0)
        # ====== 音訊播放器初始化結束 ======

        # 所有語音播放器清單（用於統一停止）
        self.all_players = [
            self.flicker_3times_player,
            self.cycle_flicker_player,
        ]

        self.view.LED_start_button.clicked.connect(self.connect_LED_work)
        self.view.LED_exit_button.clicked.connect(self.connect_LED_exit)
        self.view.LED_flicker_3times_button.clicked.connect(self.connect_LED_flicker_3times)
        self.view.LED_cycle_flicker_button.clicked.connect(self.connect_LED_cycle_flicker)
        self.view.LED_stop_button.clicked.connect(self.connect_LED_stop)
        self.view.LED_pre_explanation_button.clicked.connect(self.connect_LED_pre_explanation)

    def set_language(self, language):
        """由外部（MainWindow）設定語音語言"""
        self.language = language
        print(f"[LEDPresenter] 語音語言已設定為: {self.language}")

    def _stop_all_players(self):
        """停止所有語音播放器，確保同時只有一個語音在播放"""
        for player in self.all_players:
            try:
                player.stop()
            except:
                pass

    def _close_video_dialog(self):
        """關閉影片播放視窗"""
        if self.video_dialog is not None:
            try:
                self.video_dialog.close()
            except:
                pass
            self.video_dialog = None

    def connect_LED_work(self):
        self.view.button_func['state_circle'].setFixedSize(30,30)
        self.view.button_func['state_circle'].setStyleSheet("background-color: green; border-radius: 15px; border: 2px solid rgb(0, 0, 0);")
        self.led_controller.start_led()
        self.view.test_record['record'].append("開始LED示範運作")
        

    def connect_LED_exit(self):
        self.view.button_func['state_circle'].setFixedSize(30,30)
        self.view.button_func['state_circle'].setStyleSheet("background-color: rgb(192, 192, 192); border-radius: 15px; border: 2px solid rgb(0, 0, 0);")
        self.led_controller.exit_led()

        # 停止所有正在播放的語音
        self._stop_all_players()
        # 關閉影片播放視窗
        self._close_video_dialog()

        self.view.test_record['record'].append("結束LED示範運作")

    def connect_LED_flicker_3times(self):
        self.led_controller.flash_led_3_times()
        self.view.test_record['record'].append("示範LED閃爍三次")

        # 停止所有正在播放的語音，再播放新的
        self._stop_all_players()

        # 播放示範1語音
        if self.language == "台語":
            filename = "示範1_台語.mp3"
        elif self.language == "國語":
            filename = "示範1_國語.mp3"
        else:
            filename = "示範1_國語.mp3"

        voice_file = os.path.join(self.voice_over_dir, filename)

        if os.path.exists(voice_file):
            self.flicker_3times_player.setSource(QtCore.QUrl.fromLocalFile(voice_file))
            self.flicker_3times_player.play()
            self.view.test_record['record'].append(f"播放示範LED閃爍三次語音 ({self.language})")
            print(f"播放示範LED閃爍三次語音: {voice_file}")
        else:
            self.view.test_record['record'].append(f"示範LED閃爍三次語音檔不存在: {filename}")
            print(f"語音檔案不存在: {voice_file}")

    def connect_LED_cycle_flicker(self):
        self.led_controller.cycle_flash()
        self.view.test_record['record'].append("示範LED循環閃爍")

        # 停止所有正在播放的語音，再播放新的
        self._stop_all_players()

        # 播放示範2語音
        if self.language == "台語":
            filename = "示範2_台語.mp3"
        elif self.language == "國語":
            filename = "示範2_國語.mp3"
        else:
            filename = "示範2_國語.mp3"

        voice_file = os.path.join(self.voice_over_dir, filename)

        if os.path.exists(voice_file):
            self.cycle_flicker_player.setSource(QtCore.QUrl.fromLocalFile(voice_file))
            self.cycle_flicker_player.play()
            self.view.test_record['record'].append(f"播放示範LED循環閃爍語音 ({self.language})")
            print(f"播放示範LED循環閃爍語音: {voice_file}")
        else:
            self.view.test_record['record'].append(f"示範LED循環閃爍語音檔不存在: {filename}")
            print(f"語音檔案不存在: {voice_file}")

    def connect_LED_stop(self):
        self.led_controller.stop_led()

        # 停止所有正在播放的語音
        self._stop_all_players()

        self.view.test_record['record'].append("暫停LED示範運作")

    def connect_LED_pre_explanation(self):
        """受試前講解按鈕：依照選擇的語言播放對應的 MP4 影片，彈出影片視窗"""
        # 停止所有正在播放的語音
        self._stop_all_players()
        # 關閉先前的影片視窗（若有）
        self._close_video_dialog()

        if self.language == "台語":
            filename = "阿茲海默症頭部姿態分析系統_台語.mp4"
        elif self.language == "國語":
            filename = "阿茲海默症頭部姿態分析系統_國語.mp4"
        else:
            # 預設使用國語
            filename = "阿茲海默症頭部姿態分析系統_國語.mp4"

        video_file = os.path.join(self.voice_over_dir, filename)

        if os.path.exists(video_file):
            self.video_dialog = VideoPlayerDialog(video_file, parent=self.view)
            self.video_dialog.show()
            self.view.test_record['record'].append(f"播放受試前講解影片 ({self.language})")
            print(f"播放受試前講解影片: {video_file}")
        else:
            self.view.test_record['record'].append(f"受試前講解影片檔不存在: {filename}")
            QtWidgets.QMessageBox.warning(self.view, "檔案不存在", f"找不到影片檔案:\n{filename}")
            print(f"影片檔案不存在: {video_file}")

    def connect_next_third_button(self, next_function):
        self.view.button_func['button_next'].clicked.connect(next_function)

    def connect_back_first_button(self, back_function):
        self.view.button_func['button_back'].clicked.connect(back_function)

    def closeEvent(self, event):
        # 停止所有語音播放
        self._stop_all_players()
        # 關閉影片播放視窗
        self._close_video_dialog()

        if self.led_controller.is_running:
            self.led_controller.close()
            event.accept()

    def show(self):
        self.view.show()

    def hide(self):
        # 切換視窗時停止所有語音播放
        self._stop_all_players()
        # 關閉影片播放視窗
        self._close_video_dialog()
        self.view.hide()


if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    arduino_controller = ArduinoController()
    presenter = LEDPresenter(arduino_controller)
    presenter.show()
    sys.exit(app.exec())
