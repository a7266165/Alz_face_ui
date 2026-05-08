from presenters.PersonalPresenter import PersonalPresenter
from presenters.LEDPresenter import LEDPresenter
from presenters.CameraPresenter import CameraPresenter
from PyQt6 import QtWidgets
from hardware.LED import ArduinoController
import sys

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        # 個人資料 Presenter（內含語言選擇邏輯）
        self.window1 = PersonalPresenter()
        self.window1.connect_next_second_button(self.show_second_window)
        self.window1.connect_skip_led_button(self.show_third_window_directly)

        # LED Presenter
        arduino_controller = ArduinoController()
        self.window2 = LEDPresenter(arduino_controller)
        self.window2.connect_next_third_button(self.show_third_window)
        self.window2.connect_back_first_button(self.back_to_first_window)

        # Camera Presenter
        self.window3 = CameraPresenter(arduino_controller)
        self.window3.connect_back_second_button(self.back_to_second_window)

    def show(self):
        self.window1.show()
    
    def show_second_window(self):
        self.patient_ID = self.window1.get_patient_id()
        selected_language = self.window1.get_selected_language()

        self.window2.set_language(selected_language)

        self.window1.hide()
        self.window2.show()

    def show_third_window(self):
        selected_language = self.window1.get_selected_language()

        self.window3.patient_ID(self.patient_ID)
        self.window3.set_language(selected_language)

        self.window2.hide()
        self.window3.show()

    def show_third_window_directly(self):
        self.patient_ID = self.window1.get_patient_id()
        selected_language = self.window1.get_selected_language()

        self.window3.patient_ID(self.patient_ID)
        self.window3.set_language(selected_language)

        self.window1.hide()
        self.window3.show()

    def back_to_first_window(self):
        self.window2.hide()
        self.window1.show()

    def back_to_second_window(self):
        self.window3.hide()
        self.window2.show()


if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec())
