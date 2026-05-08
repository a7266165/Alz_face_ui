import os
import time
import cv2
from PyQt6.QtCore import QObject, pyqtSignal, QThread, QTimer
from PyQt6.QtGui import QImage, QPixmap
from devices.camera import CameraWorker, VideoRecorder, FpsCalculator


class CameraViewModel(QObject):
    frame_update = pyqtSignal(QPixmap)
    fps_update = pyqtSignal(str)
    path_updated = pyqtSignal(str)
    recording_status_changed = pyqtSignal(bool)
    record_time_updated = pyqtSignal(str)  # 新增：錄影時間更新訊號
    
    _start_record_signal = pyqtSignal(str, int, int)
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
        
        # 錄影計時器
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

    def start(self):
        self.camera_thread.start()
        self.record_thread.start()
        self.path_updated.emit(self.save_dir)

    def stop(self):
        if self.is_recording: self.toggle_recording()
        self.worker.stop()
        self.camera_thread.quit()
        self.record_thread.quit()
        self.camera_thread.wait()
        self.record_thread.wait()

    def set_save_directory(self, path):
        if path:
            self.save_dir = path
            self.path_updated.emit(self.save_dir)

    def toggle_recording(self):
        self.is_recording = not self.is_recording
        if self.is_recording:
            filepath = os.path.join(self.save_dir, f"record_{time.strftime('%Y%m%d_%H%M%S')}.mp4")
            self._start_record_signal.emit(filepath, self.worker.height, self.worker.width)
            
            # 開始計時
            self.record_seconds = 0
            self.record_time_updated.emit("🔴 00:00:00")
            self.record_timer.start(1000)
        else:
            self._stop_record_signal.emit()
            self.record_timer.stop()
            
        self.recording_status_changed.emit(self.is_recording)

    def _update_time(self):
        self.record_seconds += 1
        h, rem = divmod(self.record_seconds, 3600)
        m, s = divmod(rem, 60)
        self.record_time_updated.emit(f"🔴 {h:02d}:{m:02d}:{s:02d}")

    def _convert_to_pixmap(self, frame):
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        self.frame_update.emit(QPixmap.fromImage(QImage(rgb_image.data, w, h, ch * w, QImage.Format.Format_RGB888)))