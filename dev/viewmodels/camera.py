import os

import cv2
from PyQt6.QtCore import QObject, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap

from devices.camera import RECORD_FPS, CameraWorker, FpsCalculator, VideoRecorder


class CameraViewModel(QObject):
    """攝影機預覽與錄製的 ViewModel。

    錄製是被動的:由外部呼叫 `start_recording_to(path)` 才開始。
    """

    frame_update = pyqtSignal(QPixmap)
    fps_update = pyqtSignal(str)
    path_updated = pyqtSignal(str)
    recording_status_changed = pyqtSignal(bool)
    record_time_updated = pyqtSignal(str)
    frame_limit_auto_stopped = pyqtSignal()
    recording_failed = pyqtSignal(str)
    camera_error = pyqtSignal(str)

    # 經 signal 轉發,讓 start/stop 在 record_thread 執行 (queued connection);
    # 直接呼叫方法會在 GUI 執行緒開關 VideoWriter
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
        self.max_record_minutes = 3
        self.max_frames = RECORD_FPS * 60 * self.max_record_minutes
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

        self.recorder.frame_limit_reached.connect(self._on_frame_limit_reached)
        self.recorder.recording_failed.connect(self._on_recording_failed)
        self.worker.camera_error.connect(self.camera_error.emit)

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
        # 兜底:queued 的 stop_recording 可能被 quit() 丟棄,執行緒停止後直呼釋放 writer,
        # 否則錄影中關閉程式會留下缺 moov atom 的損毀 mp4。
        # 順序契約:wait() 先、直呼後 (recorder 從未被 deleteLater,此時無競態);
        # 不可改用 BlockingQueuedConnection (呼叫端若在 record_thread 上會死鎖)。
        self.recorder.stop_recording()
        self._started = False

    # ---------- 設定 ----------
    def set_save_directory(self, path):
        if path:
            self.save_dir = path
            self.path_updated.emit(self.save_dir)

    @property
    def box_thickness(self):
        return self.worker.box_thickness

    def set_box_thickness(self, thickness):
        """調整偵測框線粗度 (暫時性 UI 調校;當面調定後寫死固定值)。"""
        self.worker.set_box_thickness(thickness)

    # ---------- 錄製控制 ----------
    def start_recording_to(self, filepath: str):
        if self.is_recording:
            return
        self.is_recording = True
        self.worker.set_face_detection(False)
        self._start_record_signal.emit(
            filepath, *self.worker.frame_size, self.max_frames
        )
        self.record_seconds = 0
        self.record_time_updated.emit("🔴 00:00:00")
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

    def _on_recording_failed(self, message):
        """writer 開檔失敗:先上報讓流程復位,再收尾本端狀態"""
        self.recording_failed.emit(message)
        if self.is_recording:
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
