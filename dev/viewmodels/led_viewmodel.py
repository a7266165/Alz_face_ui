from PyQt6.QtCore import QObject, QTimer, pyqtSignal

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

    status_changed = pyqtSignal(str)  # LED 目前狀態文字
    log_message = pyqtSignal(str)  # 寫入測試紀錄

    def __init__(self):
        super().__init__()
        self.controller = None
        self._status_reset_timer = QTimer(self)
        self._status_reset_timer.setSingleShot(True)
        self._status_reset_timer.timeout.connect(lambda: self._set_status("閒置"))

    # ---------- 連線 ----------
    def start(self):
        """嘗試連線 Arduino;由組合根在 panel 綁定後呼叫,連線 log 才有人聽見。"""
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
        self._run_action(
            lambda: self.controller.flash_led_3_times(),
            "閃爍三次中",
            "[LED] 執行: 閃爍三次",
            fail_log="[LED] 執行失敗",
            timer_fn=lambda: self._status_reset_timer.start(self.FLASH_DURATION_MS),
        )

    def cycle_flash(self):
        self._run_action(
            lambda: self.controller.cycle_flash(),
            "循環閃爍中",
            "[LED] 執行: 循環閃爍",
            fail_log="[LED] 執行失敗",
            timer_fn=lambda: self._status_reset_timer.start(self.CYCLE_DURATION_MS),
        )

    def stop(self):
        self._run_action(
            lambda: self.controller.stop_led(),
            "閒置",
            "[LED] 停止運作",
            fail_log="[LED] 停止失敗",
            timer_fn=self._status_reset_timer.stop,
        )

    def _run_action(self, action_fn, status_text, success_log, *, fail_log, timer_fn=None):
        """三動作共用骨架:檢查連線 → 執行 → 調整計時器 → 更新狀態與紀錄;失敗則記錄。

        action_fn 以 lambda 延遲對 self.controller 取值,確保未連線時先被守衛擋下、不觸發 AttributeError。
        """
        if not self._ensure_connected():
            return
        try:
            action_fn()
            if timer_fn is not None:
                timer_fn()
            self._set_status(status_text)
            self.log_message.emit(success_log)
        except Exception as e:
            self.log_message.emit(f"{fail_log}: {e}")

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
