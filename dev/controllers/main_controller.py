import cv2
from PyQt6.QtWidgets import QLabel, QLineEdit, QPushButton
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtCore import Qt, QObject

from devices.camera import CameraReader, FpsCalculator
from devices.led import LEDController


class MainController(QObject):
    def __init__(self, dashboard):
        super().__init__()
        self.dashboard = dashboard
        self.preview_label = self.dashboard.findChild(QLabel, "CameraPreview")
        self.fps_label = self.dashboard.findChild(QLabel, "FpsLabel")

        self.led_controller = LEDController()

        self._build_language_connections()
        self._build_led_connections()
        self._build_camera_connections()


    def _build_personal_connections(self):
        self.id_entry = self.dashboard.findChild(QLineEdit, "ID")
        self.height_entry = self.dashboard.findChild(QLineEdit, "Height")
        self.age_entry = self.dashboard.findChild(QLineEdit, "Age")
        self.weight_entry = self.dashboard.findChild(QLineEdit, "Weight")
        self.gender_combo = self.dashboard.findChild(QLineEdit, "GenderComboBox")
        self.birth_date = self.dashboard.findChild(QLineEdit, "BirthDate")
        self.session_date = self.dashboard.findChild(QLineEdit, "SessionDate")
        self.trial_id = self.dashboard.findChild(QLineEdit, "TrialID")

        self.id_entry.textChanged.connect(lambda text: print(f"ID: {text}"))
        self.height_entry.textChanged.connect(lambda text: print(f"Height: {text}"))
        self.age_entry.textChanged.connect(lambda text: print(f"Age: {text}"))
        self.weight_entry.textChanged.connect(lambda text: print(f"Weight: {text}"))
        self.gender_combo.currentTextChanged.connect(lambda text: print(f"Gender: {text}"))
        self.birth_date.dateChanged.connect(lambda date: print(f"Birth Date: {date.toString()}"))
        self.session_date.dateChanged.connect(lambda date: print(f"Session Date: {date.toString()}"))
        self.trial_id.textChanged.connect(lambda text: print(f"Trial ID: {text}"))


    def _build_language_connections(self):
        self.mandarin_btn = self.dashboard.findChild(QPushButton, "MadarinBtn")
        self.taiwanese_btn = self.dashboard.findChild(QPushButton, "TaiwaneseBtn")
        self.lang_title = self.dashboard.findChild(QLabel, "LanguageTitle")

        self.mandarin_btn.clicked.connect(lambda: self.lang_title.setText("已選擇：國語"))
        self.taiwanese_btn.clicked.connect(lambda: self.lang_title.setText("已選擇：台語"))

    def _build_led_connections(self):
        self.led_state_label = self.dashboard.findChild(QLabel, "LEDStateLabel")
        self.pretrial_btn = self.dashboard.findChild(QPushButton, "PreTrialExplain")
        self.flash3_btn = self.dashboard.findChild(QPushButton, "Flash3Times")
        self.loop_flash_btn = self.dashboard.findChild(QPushButton, "LoopFlash")
        self.pause_led_btn = self.dashboard.findChild(QPushButton, "StopLED")
        self.pretrial_btn.clicked.connect(self.wrap_led_function(self.led_controller.stop_led, "受試前講解"))
        self.flash3_btn.clicked.connect(self.wrap_led_function(self.led_controller.flash_led_3_times, "示範LED閃爍三次"))
        self.loop_flash_btn.clicked.connect(self.wrap_led_function(self.led_controller.cycle_flash, "示範LED循環閃爍"))
        self.pause_led_btn.clicked.connect(self.wrap_led_function(self.led_controller.stop_led, "停止LED示範運作"))

    def wrap_led_function(self, func, state_text):
        def wrapped():
            self.led_state_label.setText(f"LED狀態 : {state_text}")
            func()
        return wrapped

    def _build_camera_connections(self):
        self.camera_thread = CameraReader()
        self.fps_calc = FpsCalculator(interval=1.0)

        self.camera_thread.processed_frame_ready.connect(self.update_camera_preview)
        self.camera_thread.frame_ready.connect(self.fps_calc.tick)
        # self.fps_calc.fps_ready.connect(lambda fps: self.fps_label.setText(f"FPS: {fps:.1f}"))
        self.fps_calc.fps_ready.connect(self.fps_label.setText)


        self.camera_thread.start()
        

    def update_camera_preview(self, frame):
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        qt_image = QImage(rgb_image.data, w, h, ch * w, QImage.Format.Format_RGB888)
        
        pixmap = QPixmap.fromImage(qt_image).scaled(
            self.preview_label.width(), self.preview_label.height(), 
            Qt.AspectRatioMode.KeepAspectRatio, 
            Qt.TransformationMode.SmoothTransformation
        )
        self.preview_label.setPixmap(pixmap)


    def stop_all(self):
        self.camera_thread.stop()
        self.led_controller.close()