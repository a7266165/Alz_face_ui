from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from ui.panel.camera import CameraPanel
from ui.panel.language import LanguagePanel
from ui.panel.led import LEDPanel
from ui.panel.personal import PersonalPanel
from ui.utils.widget_helper import show_error
from viewmodels import (
    CameraViewModel,
    LanguageViewModel,
    LEDViewModel,
    PersonalViewModel,
    SessionViewModel,
)


class SinglePageDashboard(QWidget):
    """主畫面:組合根,建立所有 VM/panel 並統一配線與啟停。

    配線規則:
    - 子 VM 的 log 一律經 session_vm 單一漏斗轉發,View 不直接訂閱子 VM 的 log
    - session_vm.error_occurred 的唯一訂閱點在此,同一錯誤只彈一窗
    - camera 事件 (預覽/FPS/自動停止) 由 camera_vm 直連 CameraPanel
    - panel 內部的表單驗證錯誤 (需 setFocus) 留在各 panel,是明文例外
    """

    def __init__(self):
        super().__init__()
        self.setObjectName("Dashboard")  # 對應 style.py 背景規則,不再依賴類名選擇器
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
        self.camera_panel = CameraPanel(self.camera_vm, self.session_vm)

        # session 錯誤對話框的唯一訂閱點,同一錯誤只彈一窗
        self.session_vm.error_occurred.connect(lambda t, m: show_error(self, t, m))

        # 3. panel 綁定完成後才啟動 VM 副作用,否則初始化 log 無人訂閱即丟失。
        #    LED 連線含 time.sleep(2) (devices/led.py),仍在視窗顯示前的啟動路徑上 - 已知且接受。
        self.led_vm.start()
        self.session_vm.start()
        self.camera_vm.start()

        # 4. 版面配置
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
        right_col.addWidget(self.camera_panel, stretch=1)

        main_layout.addWidget(left_col_widget, 4)
        main_layout.addWidget(right_col_widget, 6)

        # 5. 應用程式結束時釋放硬體資源,與上方 start 序列對稱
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
