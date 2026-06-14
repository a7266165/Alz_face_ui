import time

import serial
import serial.tools.list_ports


# 常見 Arduino / 相容板的 USB 廠商 ID;比描述字串更穩(描述會因驅動版本而異)
# 2341/2A03 Arduino · 1A86 CH340/CH9102 · 10C4 CP210x · 0403 FTDI · 1B4F SparkFun · 239A Adafruit
ARDUINO_VIDS = {0x2341, 0x2A03, 0x1A86, 0x10C4, 0x0403, 0x1B4F, 0x239A}
ARDUINO_DESC_KEYWORDS = (
    "arduino", "ch340", "ch910", "cp210", "ftdi",
    "usb serial", "usb-serial", "silicon labs", "wch",
)


class LEDController:
    def __init__(self):
        self.ser = None
        port = self.find_arduino_port()
        self.connect_serial(port)

    def find_arduino_port(self):
        # 先比 VID(跨機器最穩),再以描述關鍵字兜底;涵蓋 CH340 以外的轉序列晶片
        ports = serial.tools.list_ports.comports()
        for port in ports:
            desc = (port.description or "").lower()
            if port.vid in ARDUINO_VIDS or any(k in desc for k in ARDUINO_DESC_KEYWORDS):
                return port.device

        detected = [f"{p.device}({p.description})" for p in ports] or ["無"]
        raise RuntimeError(
            "找不到 Arduino 序列埠。請確認 USB 已插上、且已安裝對應的 "
            "USB 轉序列驅動 (CH340 / CP210x / FTDI)。"
            f"目前偵測到的序列埠:{', '.join(detected)}"
        )

    def connect_serial(self, port):
        self.ser = serial.Serial(port, 9600, timeout=2)
        time.sleep(2)

    def send_command(self, command):
        if self.ser and self.ser.is_open:
            self.ser.write((command + "\n").encode("utf-8"))
            time.sleep(0.001)

    def flash_led_3_times(self):
        self.send_command("flash_white_light_3_times")

    def cycle_flash(self):
        self.send_command("LED_cycle_3_times")

    def stop_led(self):
        self.send_command("c")

    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
