import os
import time

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from utils.paths import resource_path


class FpsCalculator(QObject):
    fps_ready = pyqtSignal(str)

    def __init__(self, interval=1.0):
        super().__init__()
        self.interval, self.start_time, self.frame_count = interval, time.time(), 0

    def tick(self):
        self.frame_count += 1
        curr_time = time.time()
        if (curr_time - self.start_time) >= self.interval:
            self.fps_ready.emit(
                f"FPS: {self.frame_count / (curr_time - self.start_time):.1f}"
            )
            self.start_time, self.frame_count = curr_time, 0


class FaceDetector:
    def __init__(self, backend="mediapipe"):
        self.backend = backend
        if backend == "haar":
            self.face_cascade = cv2.CascadeClassifier(
                os.path.join(
                    cv2.data.haarcascades, "haarcascade_frontalface_default.xml"
                )
            )
            self._current_face_detect = self._haar_detect
        elif backend == "mediapipe":
            base_options = python.BaseOptions(
                model_asset_path=resource_path("models/blaze_face_short_range.tflite")
            )
            options = vision.FaceDetectorOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.IMAGE,
                min_detection_confidence=0.5,
            )
            self.mediapipe_facedetector = vision.FaceDetector.create_from_options(
                options
            )
            self._current_face_detect = self._mediapipe_detect
        else:
            raise ValueError(f"Unsupported face detection backend: {backend}")

    def _mediapipe_detect(self, frame):
        if self.mediapipe_facedetector is None:
            return None

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        results = self.mediapipe_facedetector.detect(mp_image)

        faces = []
        if results.detections:
            for detection in results.detections:
                bbox = detection.bounding_box
                x, y = bbox.origin_x, bbox.origin_y
                fw, fh = bbox.width, bbox.height

                h, w, _ = frame.shape
                x = max(0, x)
                y = max(0, y)
                fw = min(fw, w - x)
                fh = min(fh, h - y)

                faces.append((x, y, fw, fh))

        return faces if len(faces) > 0 else None

    def _haar_detect(self, frame):
        if self.face_cascade.empty():
            return None
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, 1.03, 7, minSize=(100, 100))
        # detectMultiScale 回傳 numpy array，統一轉成 list of tuple
        return [tuple(f) for f in faces] if len(faces) > 0 else None

    def detect_faces(self, frame):
        return self._current_face_detect(frame)

    def close(self):
        """釋放資源，建議在程式結束前呼叫"""
        if self.backend == "mediapipe" and self.mediapipe_facedetector is not None:
            self.mediapipe_facedetector.close()


class VideoRecorder(QObject):
    """獨立的錄影類別

    支援單次錄製的幀數上限:
    - max_frames = 0 → 無上限
    - max_frames > 0 → 達到上限時自動關閉 writer,並發出訊號通知上層
    """

    frame_written = pyqtSignal(int, int)
    frame_limit_reached = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.writer = None
        self.is_recording = False
        self.max_frames = 0
        self.frame_count = 0

    @pyqtSlot(str, int, int, int)
    def start_recording(self, filepath, width, height, max_frames):
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self.writer = cv2.VideoWriter(filepath, fourcc, 30.0, (width, height))
        self.is_recording = True
        self.max_frames = max(0, int(max_frames))
        self.frame_count = 0

    @pyqtSlot(np.ndarray)
    def write_frame(self, frame):
        if not self.is_recording or self.writer is None:
            return
        self.writer.write(frame)
        self.frame_count += 1
        self.frame_written.emit(self.frame_count, self.max_frames)

        if self.max_frames > 0 and self.frame_count >= self.max_frames:
            self._release_writer()
            self.frame_limit_reached.emit()

    @pyqtSlot()
    def stop_recording(self):
        self._release_writer()

    def _release_writer(self):
        self.is_recording = False
        if self.writer:
            self.writer.release()
            self.writer = None


class CameraWorker(QObject):
    """純粹的相機擷取類別"""

    frame_ready = pyqtSignal(np.ndarray)
    processed_frame_ready = pyqtSignal(np.ndarray)
    finished = pyqtSignal()

    def __init__(self, src=0, width=1280, height=720):
        super().__init__()
        self.src, self.width, self.height = src, width, height
        self.running = False
        self.face_detector = FaceDetector()
        self._frame_index = 0
        self._cached_faces = None
        # 是否進行臉部偵測。錄影時關閉以降低 CPU 負載。
        # 旗標為 bool,Python 對單一布林讀寫具原子性,跨執行緒讀寫安全。
        self.face_detection_enabled = True

    def set_face_detection(self, enabled: bool):
        """供外部 (ViewModel) 控制是否執行臉部偵測"""
        self.face_detection_enabled = bool(enabled)
        if not self.face_detection_enabled:
            # 立即清除快取的臉部框,避免畫面殘留
            self._cached_faces = None

    def run(self):
        self.running = True
        cap = cv2.VideoCapture(self.src, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

        while self.running:
            ret, frame = cap.read()
            if ret and frame is not None:
                frame = np.transpose(frame, (1, 0, 2))
                frame = cv2.flip(frame, 1)
                self.frame_ready.emit(frame)
                self.processed_frame_ready.emit(self.process_frame(frame.copy()))

        cap.release()
        self.finished.emit()

    def process_frame(self, frame):
        h, w, _ = frame.shape
        cx, cy = w // 2, h // 2
        # 中央的綠色參考框輕量,維持顯示
        cv2.rectangle(frame, (cx - 40, cy - 40), (cx + 40, cy + 40), (0, 255, 0), 2)

        # 臉部偵測:只在啟用時才執行 (錄影中關閉以節省 CPU)
        if self.face_detection_enabled:
            self._frame_index += 1
            if self._frame_index % 30 == 1:
                self._cached_faces = self.face_detector.detect_faces(frame)

            if self._cached_faces is not None:
                for x, y, fw, fh in self._cached_faces:
                    face_cx, face_cy = x + fw // 2, y + fh // 2
                    box_color = (
                        (0, 0, 255)
                        if abs(face_cx - cx) < 40 and abs(face_cy - cy) < 40
                        else (255, 0, 0)
                    )
                    cv2.rectangle(frame, (x, y), (x + fw, y + fh), box_color, 2)
        return frame

    def stop(self):
        self.running = False
