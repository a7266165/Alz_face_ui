from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from ui.camera_view import CameraView
from ui.language_panel import LanguagePanel
from ui.led_panel import LEDPanel
from ui.personal_panel import PersonalPanel
from ui.widget_helper import show_error
from viewmodels import (
    CameraViewModel,
    LanguageViewModel,
    LEDViewModel,
    PersonalViewModel,
    SessionViewModel,
)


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

        # session 錯誤對話框的唯一訂閱點,同一錯誤只彈一窗
        self.session_vm.error_occurred.connect(lambda t, m: show_error(self, t, m))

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
        for label, fn in (
            ("camera 停止", self.camera_vm.stop),
            ("LED 關閉", self.led_vm.close),
        ):
            try:
                fn()
            except Exception as e:
                print(f"[Dashboard] {label}失敗: {e}")
