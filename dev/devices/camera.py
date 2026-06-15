import time

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from utils.paths import resource_path


# 錄影輸出與偵測節流共用的幀率假設;實際擷取幀率由攝影機決定 (UI 顯示實測值)
RECORD_FPS = 30

# 中央對準框的半邊長 (px):綠色參考框與鼻尖「對準」(紅/藍) 判定共用同一基準,
# 確保視覺提示與判定邏輯一致 (框 = 2×半邊長 = 160×160)
ALIGN_BOX_HALF = 80

# BlazeFace short-range 每個偵測回傳 6 個臉部 keypoint;索引 2 為鼻尖
NOSE_TIP_INDEX = 2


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
    def __init__(self):
        base_options = python.BaseOptions(
            model_asset_path=resource_path("models/blaze_face_short_range.tflite")
        )
        options = vision.FaceDetectorOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            min_detection_confidence=0.5,
        )
        self.mediapipe_facedetector = vision.FaceDetector.create_from_options(options)

    def detect_faces(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        results = self.mediapipe_facedetector.detect(mp_image)

        h, w, _ = frame.shape
        faces = []
        if results.detections:
            for detection in results.detections:
                bbox = detection.bounding_box
                x = max(0, bbox.origin_x)
                y = max(0, bbox.origin_y)
                fw = min(bbox.width, w - x)
                fh = min(bbox.height, h - y)

                faces.append((x, y, fw, fh, self._nose_tip(detection, w, h)))

        return faces

    @staticmethod
    def _nose_tip(detection, w, h):
        """鼻尖像素座標 (x, y);keypoint 缺漏時回 None。keypoint 為正規化座標。"""
        kps = detection.keypoints
        if not kps or len(kps) <= NOSE_TIP_INDEX:
            return None
        kp = kps[NOSE_TIP_INDEX]
        return (int(kp.x * w), int(kp.y * h))

    def close(self):
        """釋放 mediapipe 偵測器資源。"""
        self.mediapipe_facedetector.close()


class VideoRecorder(QObject):
    """獨立的錄影類別

    支援單次錄製的幀數上限:
    - max_frames = 0 → 無上限
    - max_frames > 0 → 達到上限時自動關閉 writer,並發出訊號通知上層
    """

    frame_limit_reached = pyqtSignal()
    recording_failed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.writer = None
        self.is_recording = False
        self.max_frames = 0
        self.frame_count = 0

    @pyqtSlot(str, int, int, int)
    def start_recording(self, filepath, width, height, max_frames):
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self.writer = cv2.VideoWriter(filepath, fourcc, float(RECORD_FPS), (width, height))
        if not self.writer.isOpened():
            self.writer = None
            self.recording_failed.emit(f"無法建立錄影檔:\n{filepath}")
            return
        self.is_recording = True
        self.max_frames = max(0, int(max_frames))
        self.frame_count = 0

    @pyqtSlot(np.ndarray)
    def write_frame(self, frame):
        if not self.is_recording or self.writer is None:
            return
        self.writer.write(frame)
        self.frame_count += 1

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
    """相機擷取迴圈:逐幀發出原始幀與疊加偵測框的處理幀"""

    frame_ready = pyqtSignal(np.ndarray)
    processed_frame_ready = pyqtSignal(np.ndarray)
    camera_error = pyqtSignal(str)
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
        # 偵測框 (綠/紅/藍) 線粗;int 讀寫同具原子性,跨執行緒安全。
        # TODO: 當面調定後改回固定值,並移除 set_box_thickness 與面板的調整 spinbox。
        self.box_thickness = 2

    @property
    def frame_size(self):
        """轉正後的輸出 (width, height);run() 內 np.transpose 把幀旋轉了 90 度。"""
        return (self.height, self.width)

    def set_face_detection(self, enabled: bool):
        """供外部 (ViewModel) 控制是否執行臉部偵測"""
        self.face_detection_enabled = bool(enabled)
        if not self.face_detection_enabled:
            # 立即清除快取的臉部框,避免畫面殘留
            self._cached_faces = None

    def set_box_thickness(self, thickness: int):
        """供外部 (ViewModel) 即時調整偵測框線粗度 (暫時性調校用)。"""
        self.box_thickness = max(1, int(thickness))

    def run(self):
        self.running = True
        cap = cv2.VideoCapture(self.src, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        if not cap.isOpened():
            self.camera_error.emit("找不到攝影機,請確認連接後重新啟動程式")

        while self.running:
            ret, frame = cap.read()
            if ret and frame is not None:
                frame = np.transpose(frame, (1, 0, 2))
                frame = cv2.flip(frame, 1)
                self.frame_ready.emit(frame)
                self.processed_frame_ready.emit(self.process_frame(frame.copy()))
            else:
                # 攝影機缺席/讀取失敗:退避等待 stop(),不可提前 finished
                # (finished 會觸發 deleteLater 連鎖,讓後續 stop() 操作已刪物件)
                time.sleep(0.1)

        cap.release()
        self.face_detector.close()
        self.finished.emit()

    def process_frame(self, frame):
        h, w, _ = frame.shape
        cx, cy = w // 2, h // 2
        # 中央的綠色參考框輕量,維持顯示
        cv2.rectangle(
            frame,
            (cx - ALIGN_BOX_HALF, cy - ALIGN_BOX_HALF),
            (cx + ALIGN_BOX_HALF, cy + ALIGN_BOX_HALF),
            (0, 255, 0),
            self.box_thickness,
        )

        if self.face_detection_enabled:
            self._frame_index += 1
            if self._frame_index % RECORD_FPS == 1:
                self._cached_faces = self.face_detector.detect_faces(frame)

            if self._cached_faces:
                for x, y, fw, fh, nose in self._cached_faces:
                    # 以鼻尖是否落在中央綠框內決定對準 (紅) 與否 (藍)
                    aligned = (
                        nose is not None
                        and abs(nose[0] - cx) < ALIGN_BOX_HALF
                        and abs(nose[1] - cy) < ALIGN_BOX_HALF
                    )
                    box_color = (0, 0, 255) if aligned else (255, 0, 0)
                    cv2.rectangle(
                        frame, (x, y), (x + fw, y + fh), box_color, self.box_thickness
                    )
                    if nose is not None:
                        cv2.circle(frame, nose, 3, box_color, -1)
        return frame

    def stop(self):
        self.running = False
