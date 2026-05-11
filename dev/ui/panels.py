from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout, 
    QHBoxLayout, 
    QGridLayout, 
    QLabel, 
    QLineEdit, 
    QPushButton, 
    QFrame, 
    QTextEdit,
    QFileDialog
)
from PyQt6.QtCore import Qt, QDate

from ui.custom_widgets import NoWheelComboBox, NoWheelDateEdit
from viewmodels.camera_viewmodel import CameraViewModel


def create_title(text):
    lbl = QLabel(text)
    lbl.setObjectName("SectionTitle")
    return lbl


class PersonalPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.addWidget(create_title("個人資料登記"))

        grid = QGridLayout()
        fields = [("編號 :", QLineEdit(), 0, 0, "ID"), ("試次序號 :", QLineEdit(), 0, 2, "TrialID"), 
                  ("身高 :", QLineEdit(), 1, 0, "Height"), ("體重 :", QLineEdit(), 1, 2, "Weight")]
        for lbl, wgt, r, c, obj_name in fields:
            grid.addWidget(QLabel(lbl), r, c)
            wgt.setObjectName(obj_name)
            grid.addWidget(wgt, r, c + 1)
            
        cb = NoWheelComboBox()
        cb.addItems(["請選擇", "男", "女"])
        cb.setObjectName("GenderComboBox")

        birth_dt = NoWheelDateEdit()
        birth_dt.setObjectName("BirthDate")
        birth_dt.setDate(QDate.currentDate())
        birth_dt.setCalendarPopup(True)

        session_dt = NoWheelDateEdit()
        session_dt.setObjectName("SessionDate")
        session_dt.setDate(QDate.currentDate())
        session_dt.setCalendarPopup(True)

        age_ledit = QLineEdit()
        age_ledit.setObjectName("Age")

        save_btn = QPushButton("儲存資料")
        save_btn.setObjectName("SavePersonalData")

        grid.addWidget(QLabel("性別 :"), 2, 0)
        grid.addWidget(cb, 2, 1)
        grid.addWidget(QLabel("出生日期 :"), 2, 2)
        grid.addWidget(birth_dt, 2, 3)
        grid.addWidget(QLabel("收案日期 :"), 3, 0)
        grid.addWidget(session_dt, 3, 1)
        grid.addWidget(QLabel("年齡 :"), 3, 2)
        grid.addWidget(age_ledit, 3, 3)
        grid.addWidget(save_btn, 4, 0, 1, 4)

        layout.addLayout(grid)



class LanguagePanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        lang_title = create_title("選擇語音語言服務")
        lang_title.setObjectName("LanguageTitle")
        layout.addWidget(lang_title)
        btn_layout = QHBoxLayout()

        btn_mandarin = QPushButton("國語")
        btn_mandarin.setObjectName("MadarinBtn")
        btn_taiwanese = QPushButton("台語")
        btn_taiwanese.setObjectName("TaiwaneseBtn")

        btn_layout.addWidget(btn_mandarin)
        btn_layout.addWidget(btn_taiwanese)
        
        layout.addLayout(btn_layout)


class LEDPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.addWidget(create_title("LED示範說明介面"))

        state_label = QLabel("LED狀態 :")
        state_label.setObjectName("LEDStateLabel")
        layout.addWidget(state_label)

        grid = QGridLayout()
        btns = ["受試前講解", "示範LED閃爍三次", "示範LED循環閃爍", "停止LED示範運作"]
        obj_names = ["PreTrialExplain", "Flash3Times", "LoopFlash", "StopLED"]
        for i, text in enumerate(btns):
            btn = QPushButton(text)
            btn.setObjectName(obj_names[i])
            grid.addWidget(btn, i // 2, i % 2)
        layout.addLayout(grid)
        
        layout.addWidget(QLabel("測試紀錄 :"))
        text_edit = QTextEdit()
        text_edit.setObjectName("Log")
        # text_edit.setMinimumHeight(100) 
        layout.addWidget(text_edit, stretch=1) 


class CameraView(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("獨立攝影機介面")
        self.setMinimumSize(800, 600)
        
        self.viewmodel = CameraViewModel()
        self._init_ui()
        self._bind_viewmodel()
        self.viewmodel.start()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 頂部資訊列 (FPS 與 錄影時間)
        top_info_layout = QHBoxLayout()
        self.fps_label = QLabel("FPS: 0")
        
        self.time_label = QLabel("🔴 00:00:00")
        self.time_label.setStyleSheet("color: red; font-weight: bold; font-size: 16px;")
        self.time_label.setVisible(False)  # 預設隱藏
        
        top_info_layout.addWidget(self.fps_label)
        top_info_layout.addStretch()
        top_info_layout.addWidget(self.time_label)
        layout.addLayout(top_info_layout)

        self.preview_label = QLabel("攝影機畫面預覽")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(400)
        self.preview_label.setStyleSheet("background-color: black; color: white;")
        layout.addWidget(self.preview_label, stretch=1)

        self.path_entry = QLineEdit()
        self.path_entry.setReadOnly(True)
        layout.addWidget(self.path_entry)

        btn_layout = QHBoxLayout()
        self.btn_record = QPushButton("開始錄影")
        self.btn_path = QPushButton("更改儲存資料位置")
        self.btn_finish = QPushButton("完成")
        
        btn_layout.addWidget(self.btn_record)
        btn_layout.addWidget(self.btn_path)
        btn_layout.addWidget(self.btn_finish)
        layout.addLayout(btn_layout)

    def _bind_viewmodel(self):
        self.viewmodel.fps_update.connect(self.fps_label.setText)
        self.viewmodel.frame_update.connect(self.update_preview)
        self.viewmodel.path_updated.connect(self.path_entry.setText)
        self.viewmodel.recording_status_changed.connect(self._update_record_ui)
        self.viewmodel.record_time_updated.connect(self.time_label.setText)

        self.btn_path.clicked.connect(self._choose_directory)
        self.btn_record.clicked.connect(self.viewmodel.toggle_recording)
        self.btn_finish.clicked.connect(lambda: print("TBD"))

    def _choose_directory(self):
        dir_path = QFileDialog.getExistingDirectory(self, "選擇儲存資料夾", self.viewmodel.save_dir)
        if dir_path:
            self.viewmodel.set_save_directory(dir_path)

    def _update_record_ui(self, is_recording):
        self.time_label.setVisible(is_recording)
        if is_recording:
            self.btn_record.setText("停止錄影")
            self.btn_record.setStyleSheet("background-color: #ff4444; color: white; font-weight: bold;")
        else:
            self.btn_record.setText("開始錄影")
            self.btn_record.setStyleSheet("")

    def update_preview(self, pixmap):
        scaled_pixmap = pixmap.scaled(
            self.preview_label.width(), self.preview_label.height(), 
            Qt.AspectRatioMode.KeepAspectRatio, 
            Qt.TransformationMode.SmoothTransformation
        )
        self.preview_label.setPixmap(scaled_pixmap)

    def closeEvent(self, event):
        self.viewmodel.stop()
        event.accept()


class SinglePageDashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(1100, 750) 
        
        main_layout = QHBoxLayout(self)
        
        left_col_widget = QWidget()
        left_col = QVBoxLayout(left_col_widget)
        left_col_widget.setMinimumWidth(450) 
        
        right_col_widget = QWidget()
        right_col = QVBoxLayout(right_col_widget)
        right_col_widget.setMinimumWidth(600) 
        
        left_col.addWidget(PersonalPanel())
        left_col.addWidget(LanguagePanel())
        left_col.addWidget(LEDPanel(), stretch=1) 
        
        right_col.addWidget(CameraView(), stretch=1)
        
        main_layout.addWidget(left_col_widget, 4)
        main_layout.addWidget(right_col_widget, 6)
