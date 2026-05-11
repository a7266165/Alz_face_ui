import os

from PyQt6.QtCore import QObject, pyqtSignal, QTimer


class SessionViewModel(QObject):
    """整個收案流程的協調者 (Orchestrator):

    持有其他 ViewModel 的 reference,負責跨 VM 的業務邏輯:
    - 錄製按鈕的統一進入點 (依語言播放語音 → LED 閃爍 → 開始錄製)
    - 「受試者講解」需要結合 Language + LED
    - 「完成」按鈕的全域清空
    - 將子 VM 的 log 訊息集中轉發給 View
    """

    # 預估的各階段時長 (毫秒)
    VOICE_PROMPT_MS = 3000  # 語音引導長度,實際整合音檔後再調整
    LED_PREROLL_MS = 2000   # LED 閃爍三次的等待時間

    # 對 View 的訊號
    log_message = pyqtSignal(str)
    error_occurred = pyqtSignal(str, str)        # (title, message)
    tutorial_requested = pyqtSignal(str)         # (language)
    recording_state_changed = pyqtSignal(str)    # idle / preparing / recording

    STATE_IDLE = "idle"
    STATE_PREPARING = "preparing"
    STATE_RECORDING = "recording"

    def __init__(self, personal_vm, language_vm, led_vm, camera_vm):
        super().__init__()
        self.personal_vm = personal_vm
        self.language_vm = language_vm
        self.led_vm = led_vm
        self.camera_vm = camera_vm

        self._state = self.STATE_IDLE
        self._preroll_timers = []  # 保留 QTimer 參考避免被 GC

        # 子 VM 的 log 統一轉到 session log
        self.led_vm.log_message.connect(self.log_message.emit)

        # 錄影狀態變化時更新 session 狀態與紀錄
        self.camera_vm.recording_status_changed.connect(self._on_camera_recording_changed)

    # ---------- 公開動作 ----------
    def toggle_recording(self):
        """錄製按鈕統一入口:依目前狀態決定下一步"""
        if self._state == self.STATE_IDLE:
            self._begin_preroll()
        elif self._state == self.STATE_PREPARING:
            self._cancel_preroll()
        elif self._state == self.STATE_RECORDING:
            self.camera_vm.stop_recording()

    def request_tutorial(self):
        """『受試前講解』入口:結合語言設定才能播放對應講解"""
        lang = self.language_vm.selected_language
        if not lang:
            self.error_occurred.emit("無法開啟講解", "請先選擇語音語言服務!")
            return
        self.log_message.emit(f"[流程] 開啟受試者講解 ({lang})")
        self.tutorial_requested.emit(lang)

    def finish(self):
        """『完成』按鈕:清空個人資料,結束本次收案"""
        self.log_message.emit("[流程] 收案完成,清空個人資料欄位")
        self.personal_vm.clear()

    # ---------- 錄製前置流程 ----------
    def _begin_preroll(self):
        # 1. 必要條件驗證
        lang = self.language_vm.selected_language
        if not lang:
            self.error_occurred.emit("無法開始錄製", "請先選擇語音語言服務!")
            return

        sid = self.personal_vm.current_subject_id
        tid = self.personal_vm.current_trial_id
        if not sid or not tid:
            self.error_occurred.emit("無法開始錄製", "請先填寫「編號」與「試次序號」!")
            return

        # 2. 組合輸出檔名
        filename = f"{sid}-{tid}.mp4"
        filepath = os.path.join(self.camera_vm.save_dir, filename)

        # 3. 進入準備狀態
        self._set_state(self.STATE_PREPARING)
        self.log_message.emit(f"[錄製] 開始流程  語言:{lang}  檔案:{filename}")
        self.log_message.emit(f"[錄製] 播放 {lang} 語音引導 ...")
        # TODO: 在此整合實際語音檔播放
        #   建議:讀取 audio/{lang}_prompt.wav 後用 QSoundEffect 播放
        #         並用其 playingChanged 訊號取代下方固定延遲

        # 4. 排程 LED 閃爍 (語音播放完之後)
        self._schedule_step(self.VOICE_PROMPT_MS, self._step_flash_led)

        # 5. 排程開始錄影 (LED 閃爍完之後)
        self._schedule_step(
            self.VOICE_PROMPT_MS + self.LED_PREROLL_MS,
            lambda: self._step_begin_record(filepath),
        )

    def _step_flash_led(self):
        if self._state != self.STATE_PREPARING:
            return  # 已被取消
        self.log_message.emit("[錄製] 觸發 LED 閃爍三次")
        self.led_vm.flash_three_times()

    def _step_begin_record(self, filepath):
        if self._state != self.STATE_PREPARING:
            return  # 已被取消
        self.log_message.emit(f"[錄製] 開始錄製 → {filepath}")
        self.camera_vm.start_recording_to(filepath)

    def _cancel_preroll(self):
        self.log_message.emit("[錄製] 已取消前置流程")
        self._clear_timers()
        self._set_state(self.STATE_IDLE)

    def _schedule_step(self, ms, fn):
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(fn)
        timer.start(ms)
        self._preroll_timers.append(timer)

    def _clear_timers(self):
        for t in self._preroll_timers:
            t.stop()
            t.deleteLater()
        self._preroll_timers = []

    # ---------- 子 VM 訊號處理 ----------
    def _on_camera_recording_changed(self, is_recording):
        if is_recording:
            self._set_state(self.STATE_RECORDING)
        else:
            if self._state == self.STATE_RECORDING:
                self.log_message.emit("[錄製] 錄製完成,影片已儲存")
            self._clear_timers()
            self._set_state(self.STATE_IDLE)

    def _set_state(self, new_state):
        if new_state != self._state:
            self._state = new_state
            self.recording_state_changed.emit(new_state)
