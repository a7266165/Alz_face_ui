import os
import time
import cv2
from PyQt6.QtCore import QObject, pyqtSignal, QThread
from PyQt6.QtGui import QImage, QPixmap
from devices.camera import CameraWorker, VideoRecorder, FpsCalculator

class CameraViewModel(QObject):
    frame_update = pyqtSignal(QPixmap)
    fps_update = pyqtSignal(str)
    path_updated = pyqtSignal(str)
    recording_status_changed = pyqtSignal(bool)
    
    # 控制 Recorder 的訊號
    _start_record_signal = pyqtSignal(str, int, int)
    _stop_record_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        # 實例化 Model 類別
        self.worker = CameraWorker()
        self.recorder = VideoRecorder()
        self.fps_calc = FpsCalculator(interval=1.0)
        
        # 建立獨立執行緒
        self.camera_thread = QThread()
        self.record_thread = QThread()

        self.save_dir = os.getcwd()
        self.is_recording = False

        self._setup_threads()
        self._setup_connections()

    def _setup_threads(self):
        # 搬移至各自的 Thread 確保互不阻塞
        self.worker.moveToThread(self.camera_thread)
        self.recorder.moveToThread(self.record_thread)

        self.camera_thread.started.connect(self.worker.run)
        
        # 生命週期管理
        self.worker.finished.connect(self.camera_thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.camera_thread.finished.connect(self.camera_thread.deleteLater)
        self.record_thread.finished.connect(self.record_thread.deleteLater)

    def _setup_connections(self):
        # 將 Worker 產出的畫面訊號直連給 ViewModel 與 Recorder
        self.worker.processed_frame_ready.connect(self._convert_to_pixmap)
        self.worker.frame_ready.connect(self.recorder.write_frame)  # 跨執行緒安全傳遞給錄影機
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
            self._start_record_signal.emit(filepath, self.worker.height, self.worker.width) # 注意長寬方向，依據 flip/transpose 調整
        else:
            self._stop_record_signal.emit()
            
        self.recording_status_changed.emit(self.is_recording)

    def _convert_to_pixmap(self, frame):
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        self.frame_update.emit(QPixmap.fromImage(QImage(rgb_image.data, w, h, ch * w, QImage.Format.Format_RGB888)))