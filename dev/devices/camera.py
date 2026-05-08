import os
import time

import cv2
import numpy as np

from PyQt6.QtCore import QObject, QThread, pyqtSignal


class FpsCalculator(QObject):
    fps_ready = pyqtSignal(str)

    def __init__(self, interval=3.0):
        super().__init__()
        self.interval = interval
        self.start_time = time.time()
        self.frame_count = 0

    def tick(self):
        self.frame_count += 1
        curr_time = time.time()
        elapsed_time = curr_time - self.start_time

        if elapsed_time >= self.interval:
            fps = self.frame_count / elapsed_time
            self.fps_ready.emit(str(f"FPS: {fps:.1f}"))
            self.start_time = curr_time
            self.frame_count = 0


class CameraReader(QThread):
    frame_ready = pyqtSignal(np.ndarray)
    processed_frame_ready = pyqtSignal(np.ndarray)

    def __init__(self, src=0, width=1280, height=720):
        super().__init__()
        self.src = src
        self.width = width
        self.height = height
        self.running = True
        self.face_detector = FaceDetector()
        self._detect_interval = 30
        self._frame_index = 0
        self._cached_faces = None

    def run(self):
        cap = cv2.VideoCapture(self.src, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        while self.running:
            ret, frame = cap.read() 
            if ret and frame is not None:
                frame = np.transpose(frame, (1, 0, 2))
                frame = cv2.flip(frame, 1)
                self.frame_ready.emit(frame)
                self.processed_frame_ready.emit(self.process_frame(frame.copy()))
        cap.release()

    def process_frame(self, frame):
        h, w, _ = frame.shape
        center_x, center_y = w // 2, h // 2
        square_size = 80
        top_left = (center_x - square_size // 2, center_y - square_size // 2)
        bottom_right = (center_x + square_size // 2, center_y + square_size // 2)
        cv2.rectangle(frame, top_left, bottom_right,(0, 255, 0), 2)

        self._frame_index += 1
        if self._frame_index % self._detect_interval == 1:
            self._cached_faces = self.face_detector.detect_faces(frame)

        faces = self._cached_faces
        if faces is not None:
            for (x, y, w, h) in faces:
                if x < center_x < x + w and y < center_y < y + h:
                    box_color = (0, 0, 255)
                else:
                    box_color = (255, 0, 0)
                cv2.rectangle(frame, (x, y), (x + w, y + h), box_color, 2)

        return frame

    def stop(self):
        self.running = False
        self.wait()


class FaceDetector():
    def __init__(self):
        cascade_path = os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

    def detect_faces(self, frame):
        if self.face_cascade.empty():
            return None
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.03, minNeighbors=7, minSize=(100, 100))
        return faces if len(faces) > 0 else None

