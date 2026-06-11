"""手動測試 LED 控制器(需連接真實 Arduino)。

從 repo 根執行:python scripts/led_manual_test.py
"""
import os
import sys


sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dev"))

from devices.led import LEDController


def main():
    controller = LEDController()
    print(f"Connected: {controller.ser.port}")
    try:
        while True:
            command = input("Enter command: ")
            if command == "1" or command == "flash_white_light_3_times":
                controller.flash_led_3_times()
            elif command == "2" or command == "LED_cycle_3_times":
                controller.cycle_flash()
            elif command == "c":
                controller.stop_led()
            elif command == "exit":
                break
            else:
                print("Invalid command. Please enter '1', '2', 'c' or 'exit'.")
    finally:
        controller.close()


if __name__ == "__main__":
    main()
