import os

from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtSignal
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput

from utils.paths import resource_path


# Windows 檔名不允許的字元;編號含這些字元時前置拒收,保錄影檔名與 CSV 鍵單一真相
INVALID_FILENAME_CHARS = '\\/:*?"<>|'


class BeepPlayer(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._player = None
        self._load_effect()

    def _load_effect(self):
        beep_path = resource_path(os.path.join("assets", "audio", "beep_mix.mp3"))
        if os.path.exists(beep_path):
            self._player = QMediaPlayer(self)
            audio_output = QAudioOutput(self)
            audio_output.setVolume(0.5)
            self._player.setAudioOutput(audio_output)
            self._player.setSource(QUrl.fromLocalFile(beep_path))

    def play(self):
        if self._player:
            self._player.setPosition(0)
            self._player.play()

    def is_loaded(self):
        return self._player is not None


class SessionViewModel(QObject):
    """整個收案流程的協調者 (Orchestrator):

    持有其他 ViewModel 的 reference,負責跨 VM 的業務邏輯:
    - 錄製按鈕的統一進入點 (依語言播放語音 → LED 閃爍 → 開始錄製)
    - 「受試者講解」需要結合 Language + LED
    - 「完成」按鈕的全域清空
    - 將子 VM 的 log 訊息集中轉發給 View
    """

    # 預估的各階段時長 (毫秒)
    VOICE_PROMPT_MS = 3000
    LED_PREROLL_MS = 4000

    # 對 View 的訊號
    log_message = pyqtSignal(str)
    error_occurred = pyqtSignal(str, str)
    tutorial_requested = pyqtSignal(str)
    recording_state_changed = pyqtSignal(str)
    frame_limit_auto_stopped = pyqtSignal()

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
        self._preroll_timers = []

        self._voice_effects = {}
        self._beep_player = BeepPlayer(self)
        self._preload_audio_files()

        # 子 VM 的 log 統一轉到 session log
        self.led_vm.log_message.connect(self.log_message.emit)

        # 錄影狀態變化
        self.camera_vm.recording_status_changed.connect(
            self._on_camera_recording_changed
        )
        self.camera_vm.frame_limit_auto_stopped.connect(
            self._on_frame_limit_auto_stopped
        )
        self.camera_vm.recording_failed.connect(self._on_recording_failed)

    def _preload_audio_files(self):
        """在應用啟動時預加載所有語言的語音引導檔案"""

        languages = [
            self.language_vm.MANDARIN,  # "國語"
            self.language_vm.TAIWANESE,  # "台語"
        ]

        for lang in languages:
            audio_path = resource_path(
                os.path.join("assets", "audio", f"開始錄影_{lang}.mp3")
            )
            try:
                if os.path.exists(audio_path):
                    voice_effect = QMediaPlayer(self)
                    audio_output = QAudioOutput(self)
                    voice_effect.setAudioOutput(audio_output)
                    voice_effect.setSource(QUrl.fromLocalFile(audio_path))
                    self._voice_effects[lang] = voice_effect
                    self.log_message.emit(f"[初始化] 已預加載 {lang} 聲音檔案")
                else:
                    self.log_message.emit(
                        f"[警告] 找不到 {lang} 聲音檔案: {audio_path}"
                    )
            except Exception as e:
                self.log_message.emit(f"[錯誤] 預加載 {lang} 失敗: {str(e)}")

    # ---------- 公開動作 ----------
    def toggle_recording(self):
        if self._state == self.STATE_IDLE:
            self._begin_preroll()
        elif self._state == self.STATE_PREPARING or self._state == self.STATE_RECORDING:
            self._cancel_preroll()

    def request_tutorial(self):
        lang = self.language_vm.selected_language
        if not lang:
            self.error_occurred.emit("無法開啟講解", "請先選擇語音語言服務!")
            return
        self.log_message.emit(f"[流程] 開啟受試者講解 ({lang})")
        self.tutorial_requested.emit(lang)

    def finish(self):
        self.log_message.emit("[流程] 收案完成,清空個人資料欄位")
        self.personal_vm.clear()
        self.camera_vm.stop_recording()
        self.led_vm.stop()
        self._clear_timers()
        self._set_state(self.STATE_IDLE)

    # ---------- 錄製前置流程 ----------
    def _begin_preroll(self):
        lang = self.language_vm.selected_language
        if not lang:
            self.error_occurred.emit("無法開始錄製", "請先選擇語音語言服務!")
            return

        sid = self.personal_vm.current_subject_id
        tid = self.personal_vm.current_trial_id
        if not sid or not tid:
            self.error_occurred.emit(
                "無法開始錄製", "請先填寫「研究編號」與「收案序號」!"
            )
            return

        if any(c in INVALID_FILENAME_CHARS for c in sid + tid):
            self.error_occurred.emit(
                "無法開始錄製",
                f"「研究編號」與「收案序號」不可包含 {INVALID_FILENAME_CHARS} 字元!",
            )
            return

        filename = f"{sid}-{tid}.mp4"
        filepath = os.path.join(self.camera_vm.save_dir, filename)

        self._set_state(self.STATE_PREPARING)
        self.log_message.emit(f"[錄製] 開始流程  語言:{lang}  檔案:{filename}")

        # 提示幀數上限設定
        if self.camera_vm.max_frames > 0:
            self.log_message.emit(
                f"[錄製] 本次幀數上限: {self.camera_vm.max_frames} 幀"
            )

        if lang in self._voice_effects:
            self._voice_effect = self._voice_effects[lang]
            self._voice_effect.setPosition(0)
            self._voice_effect.play()

        else:
            self.error_occurred.emit("聲音檔案錯誤", f"找不到 {lang} 的聲音檔案")
            self._cancel_preroll()
            return
        self.log_message.emit(f"[錄製] 播放 {lang} 語音引導 ...")

        self._schedule_step(
            self.VOICE_PROMPT_MS,
            lambda: (self._step_flash_led(), self._beep_player.play()),
        )

        self._schedule_step(
            self.VOICE_PROMPT_MS + self.LED_PREROLL_MS,
            lambda: (self._step_begin_cycle_led(), self._step_begin_record(filepath)),
        )

    def _step_flash_led(self):
        if self._state != self.STATE_PREPARING:
            return
        self.log_message.emit("[錄製] 觸發 LED 閃爍三次")
        self.led_vm.flash_three_times()

    def _step_begin_cycle_led(self):
        if self._state != self.STATE_PREPARING:
            return
        self.log_message.emit("[錄製] 觸發 LED 循環閃爍")
        self.led_vm.cycle_flash()

    def _step_begin_record(self, filepath):
        if self._state != self.STATE_PREPARING:
            return
        self.log_message.emit(f"[錄製] 開始錄製 → {filepath}")
        self.camera_vm.start_recording_to(filepath)

    def _cancel_preroll(self):
        self.log_message.emit("[錄製] 已取消前置流程")
        self.camera_vm.stop_recording()
        self.led_vm.stop()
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

    def _on_recording_failed(self, message):
        self.error_occurred.emit("錄影失敗", message)
        self._cancel_preroll()

    def _on_frame_limit_auto_stopped(self):
        self.log_message.emit(
            f"[錄製] 達到幀數上限 {self.camera_vm.max_frames} 幀,自動停止錄製"
        )
        self.frame_limit_auto_stopped.emit()

    def _set_state(self, new_state):
        if new_state != self._state:
            self._state = new_state
            self.recording_state_changed.emit(new_state)
