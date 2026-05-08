from PyQt6 import QtWidgets, QtCore
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
import sys, cv2, numpy as np
from UI.Camera_GUI import CameraWindow
from hardware.LED import ArduinoController
from UI.Personal_GUI import PersonalWindow
import os
import time
import pandas as pd
import shutil 
from threading import Thread
from queue import Queue
from multiprocessing import Process, Queue as MPQueue
import struct
import wave
import tempfile

from ._path_utils import resource_path

if getattr(sys, "frozen", False):
    APP_ROOT = os.path.dirname(sys.executable)
else:
    APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CAMERA_TYPE_WEBCAM = "webcam"
CAMERA_TYPE_REALSENSE = "realsense"


def _generate_countdown_beeps_wav(output_path, total_duration=3.0):
    sample_rate = 44100
    total_samples = int(sample_rate * total_duration)
    samples = []

    def sine_wave(freq, duration, volume=0.5):
        """產生正弦波音訊資料"""
        n_samples = int(sample_rate * duration)
        result = []
        for i in range(n_samples):
            envelope = 1.0
            fade_len = int(sample_rate * 0.01)
            if i < fade_len:
                envelope = i / fade_len
            elif i > n_samples - fade_len:
                envelope = (n_samples - i) / fade_len
            value = volume * envelope * np.sin(2 * np.pi * freq * i / sample_rate)
            result.append(value)
        return result

    beep1 = sine_wave(800, 0.15, 0.6)
    silence1 = [0.0] * int(sample_rate * 0.85)
    samples.extend(beep1)
    samples.extend(silence1)

    beep2 = sine_wave(800, 0.15, 0.6)
    silence2 = [0.0] * int(sample_rate * 0.85)
    samples.extend(beep2)
    samples.extend(silence2)

    beep3 = sine_wave(1200, 0.4, 0.7)
    silence3 = [0.0] * (total_samples - len(samples) - len(beep3))
    if len(silence3) < 0:
        silence3 = []
    samples.extend(beep3)
    samples.extend(silence3)

    samples = samples[:total_samples]

    with wave.open(output_path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        for s in samples:
            s_clamped = max(-1.0, min(1.0, s))
            wf.writeframes(struct.pack('<h', int(s_clamped * 32767)))


class CameraPresenter:
    def __init__(self, arduino_controller=None, camera_type=CAMERA_TYPE_WEBCAM):
        super().__init__()
        self.window_camera = CameraWindow()
        self.window_personal = PersonalWindow()
        cascade_path = resource_path(os.path.join("cv2_data", "haarcascade_frontalface_default.xml"))
        if not os.path.exists(cascade_path):
            cascade_path = os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        if self.face_cascade.empty():
            print(f"Haar Cascade 載入失敗! 路徑: {cascade_path}")

        if arduino_controller is None:
            raise ValueError("ArduinoController instance is required.")
        self.led_controller : ArduinoController = arduino_controller

        self.camera_type = camera_type
        self.pipeline = None
        self.cap = None
 
        self.KNOWN_FACE_WIDTH = 0.15  
        self.FOCAL_LENGTH_EST = 900   

        if self.camera_type == CAMERA_TYPE_REALSENSE:
            import pyrealsense2 as rs
            self.rs = rs
            self.pipeline = rs.pipeline()
            config = rs.config()
            config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
            config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
            self.pipeline.start(config)
        else:
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        self.recorderType = False
        self.ocv = True
        self.fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        self.fps = 30.0
        if self.camera_type == CAMERA_TYPE_REALSENSE:
            self.video_size = (480, 640)  # 640x480 轉置後
        else:
            self.video_size = (720, 1280)  # 1280x720 轉置後 
        self.default_countdown = 41      
        self.output = None
        self.ID = ""
        self.language = ""  
        self.recording_frame_count = 0

        self.default_output_path = os.path.join(APP_ROOT, "data", "original_frames_mp4")
        self.window_camera.entry_folder_entry.setText(self.default_output_path)

        self.window_camera.record_button.clicked.connect(self.recordVideo)
        self.window_camera.save_button.clicked.connect(self.save_path)
        self.window_camera.finish_button.clicked.connect(self.finish)
        self.window_camera.cancel_button.clicked.connect(self.cancel)

        self.record_timer = QtCore.QTimer()
        self.record_timer.timeout.connect(self.update_timer_text) 
        self.countdown_seconds = self.default_countdown 

        # ====== 音訊播放器初始化 ======
        self.voice_player = QMediaPlayer()
        self.voice_audio_output = QAudioOutput()
        self.voice_player.setAudioOutput(self.voice_audio_output)
        self.voice_audio_output.setVolume(1.0)

        self.beep_player = QMediaPlayer()
        self.beep_audio_output = QAudioOutput()
        self.beep_player.setAudioOutput(self.beep_audio_output)
        self.beep_audio_output.setVolume(0.8)

        # self.voice_over_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_over")
        self.voice_over_dir = resource_path(os.path.join("voice_over"))

        self._countdown_beep_path = os.path.join(tempfile.gettempdir(), "countdown_beeps.wav")
        _generate_countdown_beeps_wav(self._countdown_beep_path)

        self.voice_player.mediaStatusChanged.connect(self._on_voice_finished)
        # ====== 音訊播放器初始化結束 ======

        self.mp_queue = MPQueue(maxsize=360)  

        self.workers = [
            Thread(target=self._produce_frames, args=(self.face_cascade,), daemon=True),
            Thread(target=self.update_frame, daemon=True) 
        ]

        for worker in self.workers:
            worker.start()

    def set_language(self, language):
        self.language = language
        print(f"語音語言已設定為: {self.language}")

    def _get_voice_filename(self):
        if self.language == "台語":
            return "開始錄影_台語.mp3"
        elif self.language == "國語":
            return "開始錄影_國語.mp3"
        else:
            return "開始錄影_國語.mp3"

    def _play_voice_audio(self):
        voice_file = os.path.join(self.voice_over_dir, self._get_voice_filename())
        if os.path.exists(voice_file):
            self.voice_player.setSource(QtCore.QUrl.fromLocalFile(voice_file))
            self.voice_player.play()
            print(f"播放語音: {voice_file}")
        else:
            print(f"語音檔案不存在: {voice_file}，直接進入 LED 閃爍階段")
            self._start_led_and_countdown_beep()

    def _on_voice_finished(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self._start_led_and_countdown_beep()

    def _start_led_and_countdown_beep(self):
        self.led_controller.start_led()
        self.led_controller.flash_led_3_times()

        if os.path.exists(self._countdown_beep_path):
            self.beep_player.setSource(QtCore.QUrl.fromLocalFile(self._countdown_beep_path))
            self.beep_player.play()
            print("播放倒數嗶聲音效")

        QtCore.QTimer.singleShot(3000, self._start_actual_recording)

    def _produce_frames(self, face_cascade):
        while self.ocv:
            try:
                if self.camera_type == CAMERA_TYPE_REALSENSE:
                    frames = self.pipeline.wait_for_frames()
                    color_frame = frames.get_color_frame()
                    depth_frame = frames.get_depth_frame()

                    if not color_frame or not depth_frame:
                        continue

                    color_image = np.asanyarray(color_frame.get_data())
                    color_image = cv2.transpose(color_image)
                    original_color_image = color_image.copy()

                    depth_image = np.asanyarray(depth_frame.get_data())
                    depth_image = cv2.transpose(depth_image)
                else:
                    ret, color_image = self.cap.read()
                    if not ret:
                        continue
                    color_image = cv2.transpose(color_image)
                    original_color_image = color_image.copy()
                    depth_image = None

                x_center, y_center = int(color_image.shape[1] / 2), int(color_image.shape[0] / 2)
                square_size = 40
                cv2.rectangle(color_image, (x_center - square_size, y_center - square_size),
                             (x_center + square_size, y_center + square_size), (0, 255, 0), 2)

                have_face = False
                if not self.recorderType:
                    gray_image = cv2.cvtColor(color_image, cv2.COLOR_BGR2GRAY)
                    faces = face_cascade.detectMultiScale(gray_image, scaleFactor=1.03, minNeighbors=7, minSize=(100, 100))

                    if len(faces) > 0:
                        max_face = max(faces, key=lambda f: f[2] * f[3])
                        (x, y, w, h) = max_face
                        x_face_c, y_face_c = int(x + w / 2), int(y + h / 2)

                        if self.camera_type == CAMERA_TYPE_REALSENSE:
                            depth_roi = depth_image[y:y + h, x:x + w] / 1000.0
                            valid_distances = depth_roi[(depth_roi > 0.1) & (depth_roi < 1.5)]
                            ave_distance = np.mean(valid_distances) if valid_distances.size > 0 else 0
                        else:
                            ave_distance = (self.KNOWN_FACE_WIDTH * self.FOCAL_LENGTH_EST) / w

                        color = (0, 0, 255)
                        # 設定有效範圍 (例如 0.35m 到 0.5m)
                        if 0.35 <= ave_distance <= 0.5:
                            if (x_center - square_size < x_face_c < x_center + square_size and
                                y_center - square_size < y_face_c < y_center + square_size):
                                color = (0, 255, 0) 
                                have_face = True

                        cv2.rectangle(color_image, (x, y), (x + w, y + h), color, 2)
                        cv2.putText(color_image, f"Distance: {ave_distance:.2f}m", (x, y - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

                self.mp_queue.put((original_color_image, color_image, depth_image, have_face), timeout=0.1)
            except Exception as e:
                print(f"[_produce_frames] {type(e).__name__}: {e}")
            time.sleep(0.01)

    def update_frame(self):
        while self.ocv:
            try:
                if not self.mp_queue.empty():
                    color_orig, color_img, _, _ = self.mp_queue.get(timeout=0.2)
                    
                    if self.recorderType and self.output is not None:
                        self.output.write(color_orig)
                        if self.recording_frame_count < 1216:
                            jpg_path = os.path.join(self.jpg_dir, f'{self.ID}_{self.recording_frame_count:04d}.jpg')
                            cv2.imwrite(jpg_path, color_orig)
                            self.recording_frame_count += 1

                    rgb_frame = cv2.cvtColor(color_img, cv2.COLOR_BGR2RGB)
                    h, w, ch = rgb_frame.shape
                    qt_img = QImage(rgb_frame.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
                    
                    QtCore.QMetaObject.invokeMethod(self.window_camera.camera_label, 
                        "setPixmap", 
                        QtCore.Qt.ConnectionType.QueuedConnection, 
                        QtCore.Q_ARG(QPixmap, QPixmap.fromImage(qt_img)))
                        
            except Exception:
                pass
            time.sleep(0.001)

    def recordVideo(self):
        if not self.recorderType:
            self.output_path = self.window_camera.entry_folder_entry.text()
            if not self.output_path or self.output_path.strip() == "":
                self.output_path = os.path.join(APP_ROOT, "data", "original_frames_mp4")
                self.window_camera.entry_folder_entry.setText(self.output_path)
            
            if not os.path.exists(self.output_path):
                os.makedirs(self.output_path)
            
            self.window_camera.record_button.setText("準備中...")
            self.window_camera.record_button.setEnabled(False)

            self._play_voice_audio()
        else:
            self.stop_recording()

    def _start_actual_recording(self):
        self.window_camera.record_button.setEnabled(True)
        video_path = os.path.join(self.output_path, f'{self.ID}.mp4')
        self.output = cv2.VideoWriter(video_path, self.fourcc, self.fps, self.video_size)
        self.recorderType = True
        self.recording_frame_count = 0
        data_dir = os.path.join(APP_ROOT, "data")
        self.jpg_dir = os.path.join(data_dir, "raw_jpg_frames", self.ID)
        if not os.path.exists(self.jpg_dir):
            os.makedirs(self.jpg_dir)
        self.led_controller.cycle_flash()
        self.countdown_seconds = self.default_countdown 
        self.record_timer.start(1000)

    def stop_recording(self):
        if self.recorderType:
            self.record_timer.stop()
            if self.output: 
                self.output.release()
                self.output = None 
            self.recorderType = False
            self.led_controller.exit_led()
            self.window_camera.record_button.setText("開始錄影")

    def update_timer_text(self):
        self.countdown_seconds -= 1
        self.window_camera.record_button.setText(f"錄影中... {self.countdown_seconds}s (點擊停止)")
        if self.countdown_seconds <= 0: self.stop_recording()

    def show(self):
        self.window_camera.closeEvent = self.closeEvent
        self.window_camera.show()

    def hide(self):
        self.window_camera.hide()

    def save_path(self):
        path = QtWidgets.QFileDialog.getExistingDirectory()
        if path: self.window_camera.entry_folder_entry.setText(path)

    def patient_ID(self, patient_ID):
        self.ID = patient_ID

    def closeEvent(self, event):
        self.cleanup_resources()
        event.accept()

    def cleanup_resources(self):
        self.ocv = False

        try:
            self.voice_player.stop()
            self.beep_player.stop()
        except:
            pass

        if hasattr(self, 'led_controller') and self.led_controller.is_running:
            self.led_controller.exit_led()
            self.led_controller.close()
        
        if self.output: 
            self.output.release()
            self.output = None
            
        try:
            if self.pipeline:
                self.pipeline.stop()
                self.pipeline = None
            if self.cap:
                self.cap.release()
                self.cap = None
        except:
            pass

        try:
            if os.path.exists(self._countdown_beep_path):
                os.remove(self._countdown_beep_path)
        except:
            pass

    def connect_back_second_button(self, back_function):
        self.window_camera.back_button.clicked.connect(back_function)

    def finish(self):
        self.window_camera.close()

    def cancel(self):
        self.stop_recording()
        self.cleanup_resources()
        
        try:
            if self.ID:
                current_video_dir = self.window_camera.entry_folder_entry.text()
                target_video_path = os.path.join(current_video_dir, f'{self.ID}.mp4')
                if os.path.exists(target_video_path):
                    os.remove(target_video_path)
                    print(f"刪除此筆影片檔: {target_video_path}")
                
                target_jpg_dir = os.path.join(APP_ROOT, "data", "raw_jpg_frames", self.ID)
                if os.path.exists(target_jpg_dir):
                    shutil.rmtree(target_jpg_dir)
                    print(f"刪除此筆JPG資料夾: {target_jpg_dir}")
        except Exception as e:
            print(f"刪除檔案時發生錯誤: {e}")

        try:
            save_path = self.window_personal.save_path_text.get('save_path', self.window_personal.default_path)
            file_full_path = os.path.join(save_path, 'AD_patient_data.csv')

            if os.path.isfile(file_full_path):
                df = pd.read_csv(file_full_path, encoding='utf-8-sig')
                if not df.empty:
                    df = df.drop(df.index[-1])
                    df.to_csv(file_full_path, index=False, encoding='utf-8-sig')
                    print(f"刪除 CSV 檔最後一筆紀錄")
        except Exception as e:
            print(f"處理 CSV 檔時發生錯誤: {e}")

        QtWidgets.QApplication.quit()

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    arduino_controller = ArduinoController()
    widget = CameraPresenter(arduino_controller)
    widget.show()
    sys.exit(app.exec())
