import os

import cv2
from PyQt6.QtCore import QObject, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap

from devices.camera import CameraWorker, FpsCalculator, VideoRecorder


class CameraViewModel(QObject):
    """攝影機預覽與錄製的 ViewModel:

    錄製是被動的:由外部呼叫 `start_recording_to(path)` 才開始。
    額外:
    - 支援單次錄製的幀數上限,達上限時 recorder 自行停止寫入。
    - 錄影中關閉臉部偵測以降低 CPU 負載,結束後恢復。
    """

    frame_update = pyqtSignal(QPixmap)
    fps_update = pyqtSignal(str)
    path_updated = pyqtSignal(str)
    recording_status_changed = pyqtSignal(bool)
    record_time_updated = pyqtSignal(str)
    frame_count_updated = pyqtSignal(int, int)
    frame_limit_auto_stopped = pyqtSignal()

    _start_record_signal = pyqtSignal(str, int, int, int)
    _stop_record_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.worker = CameraWorker()
        self.recorder = VideoRecorder()
        self.fps_calc = FpsCalculator(interval=1.0)

        self.camera_thread = QThread()
        self.record_thread = QThread()

        self.save_dir = os.getcwd()
        self.is_recording = False
        self.max_frames = 30 * 60 * 3  # 預設 3 小時上限 (30fps * 60s * 3m)
        self._started = False

        self.record_timer = QTimer()
        self.record_timer.timeout.connect(self._update_time)
        self.record_seconds = 0

        self._setup_threads()
        self._setup_connections()

    def _setup_threads(self):
        self.worker.moveToThread(self.camera_thread)
        self.recorder.moveToThread(self.record_thread)

        self.camera_thread.started.connect(self.worker.run)

        self.worker.finished.connect(self.camera_thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.camera_thread.finished.connect(self.camera_thread.deleteLater)
        self.record_thread.finished.connect(self.record_thread.deleteLater)

    def _setup_connections(self):
        self.worker.processed_frame_ready.connect(self._convert_to_pixmap)
        self.worker.frame_ready.connect(self.recorder.write_frame)
        self.worker.frame_ready.connect(self.fps_calc.tick)

        self.fps_calc.fps_ready.connect(self.fps_update.emit)
        self._start_record_signal.connect(self.recorder.start_recording)
        self._stop_record_signal.connect(self.recorder.stop_recording)

        self.recorder.frame_written.connect(self.frame_count_updated.emit)
        self.recorder.frame_limit_reached.connect(self._on_frame_limit_reached)

    # ---------- 生命週期 ----------
    def start(self):
        if self._started:
            return
        self._started = True
        self.camera_thread.start()
        self.record_thread.start()
        self.path_updated.emit(self.save_dir)

    def stop(self):
        if not self._started:
            return
        if self.is_recording:
            self.stop_recording()
        self.worker.stop()
        self.camera_thread.quit()
        self.record_thread.quit()
        self.camera_thread.wait()
        self.record_thread.wait()
        self._started = False

    # ---------- 設定 ----------
    def set_save_directory(self, path):
        if path:
            self.save_dir = path
            self.path_updated.emit(self.save_dir)

    def set_max_frames(self, n: int):
        self.max_frames = max(0, int(n))

    # ---------- 錄製控制 ----------
    def start_recording_to(self, filepath: str):
        if self.is_recording:
            return
        self.is_recording = True
        # 錄影期間關閉臉部偵測以節省 CPU
        self.worker.set_face_detection(False)
        self._start_record_signal.emit(
            filepath, self.worker.height, self.worker.width, self.max_frames
        )
        self.record_seconds = 0
        self.record_time_updated.emit("🔴 00:00:00")
        self.frame_count_updated.emit(0, self.max_frames)
        self.record_timer.start(1000)
        self.recording_status_changed.emit(True)

    def stop_recording(self):
        if not self.is_recording:
            return
        self._stop_record_signal.emit()
        self._finalize_recording()

    # ---------- 內部 ----------
    def _on_frame_limit_reached(self):
        """recorder 已自行停止;本端只需同步 VM 狀態,不再回送 stop 訊號"""
        if not self.is_recording:
            return
        self.frame_limit_auto_stopped.emit()
        self._finalize_recording()

    def _finalize_recording(self):
        """兩條停止路徑共用的收尾步驟"""
        self.is_recording = False
        self.record_timer.stop()
        # 恢復臉部偵測 (預覽用)
        self.worker.set_face_detection(True)
        self.recording_status_changed.emit(False)

    def _update_time(self):
        self.record_seconds += 1
        h, rem = divmod(self.record_seconds, 3600)
        m, s = divmod(rem, 60)
        self.record_time_updated.emit(f"🔴 {h:02d}:{m:02d}:{s:02d}")

    def _convert_to_pixmap(self, frame):
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        self.frame_update.emit(
            QPixmap.fromImage(
                QImage(rgb_image.data, w, h, ch * w, QImage.Format.Format_RGB888)
            )
        )
