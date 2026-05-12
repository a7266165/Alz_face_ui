from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QApplication,
)

from viewmodels import (
    PersonalViewModel, 
    LanguageViewModel, 
    LEDViewModel, 
    CameraViewModel, 
    SessionViewModel
)
from ui import PersonalPanel, LanguagePanel, LEDPanel, CameraView


# ============================================================
# 主畫面:組裝所有 VM 與 panel
# ============================================================
class SinglePageDashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(1100, 750)

        # 1. 建立所有 ViewModel
        self.personal_vm = PersonalViewModel()
        self.language_vm = LanguageViewModel()
        self.led_vm = LEDViewModel()
        self.camera_vm = CameraViewModel()
        self.session_vm = SessionViewModel(
            personal_vm=self.personal_vm,
            language_vm=self.language_vm,
            led_vm=self.led_vm,
            camera_vm=self.camera_vm,
        )

        # 2. 建立 panel 並注入對應 VM
        self.personal_panel = PersonalPanel(self.personal_vm)
        self.language_panel = LanguagePanel(self.language_vm)
        self.led_panel = LEDPanel(self.led_vm, self.session_vm)
        self.camera_view = CameraView(self.camera_vm, self.session_vm)

        # 3. 版面配置
        main_layout = QHBoxLayout(self)

        left_col_widget = QWidget()
        left_col = QVBoxLayout(left_col_widget)
        left_col_widget.setMinimumWidth(450)
        left_col.addWidget(self.personal_panel)
        left_col.addWidget(self.language_panel)
        left_col.addWidget(self.led_panel, stretch=1)

        right_col_widget = QWidget()
        right_col = QVBoxLayout(right_col_widget)
        right_col_widget.setMinimumWidth(600)
        right_col.addWidget(self.camera_view, stretch=1)

        main_layout.addWidget(left_col_widget, 4)
        main_layout.addWidget(right_col_widget, 6)

        # 4. 應用程式結束時釋放硬體資源
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self._cleanup)

    def _cleanup(self):
        try:
            self.camera_vm.stop()
        except Exception as e:
            print(f"[Dashboard] camera 停止失敗: {e}")
        try:
            self.led_vm.close()
        except Exception as e:
            print(f"[Dashboard] LED 關閉失敗: {e}")
