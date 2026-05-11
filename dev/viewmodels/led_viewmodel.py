from PyQt6.QtCore import QObject, pyqtSignal, QTimer

from devices.led import LEDController


class LEDViewModel(QObject):
    """LED 控制與測試紀錄的 ViewModel:

    - 包裝 devices.led.LEDController (model 層)
    - 連線失敗時優雅降級,不讓整個程式崩潰
    - 對 View 公開狀態與紀錄訊息訊號
    """

    # 預估的 LED 動作持續時間 (毫秒),用於回復狀態
    FLASH_DURATION_MS = 2000
    CYCLE_DURATION_MS = 4500

    status_changed = pyqtSignal(str)         # LED 目前狀態文字
    log_message = pyqtSignal(str)            # 寫入測試紀錄
    tutorial_requested = pyqtSignal(str)     # 受試者講解請求 (帶語言)

    def __init__(self):
        super().__init__()
        self.controller = None
        self._status_reset_timer = QTimer(self)
        self._status_reset_timer.setSingleShot(True)
        self._status_reset_timer.timeout.connect(lambda: self._set_status("閒置"))
        self._try_connect()

    # ---------- 連線 ----------
    def _try_connect(self):
        try:
            self.controller = LEDController()
            self.log_message.emit("[LED] 已連線至 Arduino")
            self._set_status("閒置")
        except Exception as e:
            self.controller = None
            self.log_message.emit(f"[LED] 連線失敗: {e}")
            self._set_status("未連線")

    def _set_status(self, text):
        self.status_changed.emit(text)

    # ---------- 對外動作 ----------
    def flash_three_times(self):
        if not self._ensure_connected():
            return
        try:
            self.controller.flash_led_3_times()
            self._set_status("閃爍三次中")
            self.log_message.emit("[LED] 執行: 閃爍三次")
            self._status_reset_timer.start(self.FLASH_DURATION_MS)
        except Exception as e:
            self.log_message.emit(f"[LED] 執行失敗: {e}")

    def cycle_flash(self):
        if not self._ensure_connected():
            return
        try:
            self.controller.cycle_flash()
            self._set_status("循環閃爍中")
            self.log_message.emit("[LED] 執行: 循環閃爍")
            self._status_reset_timer.start(self.CYCLE_DURATION_MS)
        except Exception as e:
            self.log_message.emit(f"[LED] 執行失敗: {e}")

    def stop(self):
        if not self._ensure_connected():
            return
        try:
            self.controller.stop_led()
            self._status_reset_timer.stop()
            self._set_status("閒置")
            self.log_message.emit("[LED] 停止運作")
        except Exception as e:
            self.log_message.emit(f"[LED] 停止失敗: {e}")

    def request_tutorial(self, language):
        """請求顯示受試者講解 (實際視窗由 View 開啟)"""
        if not language:
            self.log_message.emit("[LED] 請先選擇語音語言服務")
            return
        self.log_message.emit(f"[LED] 開啟受試者講解 ({language})")
        self.tutorial_requested.emit(language)

    # ---------- 清理 ----------
    def close(self):
        if self.controller:
            try:
                self.controller.close()
                self.log_message.emit("[LED] 序列埠已關閉")
            except Exception as e:
                self.log_message.emit(f"[LED] 關閉失敗: {e}")

    # ---------- 內部 ----------
    def _ensure_connected(self):
        if self.controller is None:
            self.log_message.emit("[LED] 尚未連線,無法執行動作")
            return False
        return True
