import sys
import os
from PyQt6 import QtWidgets, QtCore
import pandas as pd
from UI.widget_helper import label_setup, entry_setup, combobox_setup, date_setup, button_setup

class PersonalWindow(QtWidgets.QFrame):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('個人資料')
        self.setStyleSheet("background-color: rgb(248, 249, 250);")
        self.resize(800, 600)
        self.widgets = {}
        
        self.default_path = ""
        self.save_path_text = {
            'save_path': self.default_path
        }
        
        self.ui()
        
        self.save_path_text['entry_save_path'].setText(self.default_path)

    def ui(self):
        self.main_layout = QtWidgets.QVBoxLayout(self)
        self.main_layout.setSpacing(10)
        
        content_widget = QtWidgets.QWidget()
        content_layout = QtWidgets.QVBoxLayout(content_widget)
        content_layout.setSpacing(15)
        
        grid1_box = QtWidgets.QWidget()
        grid1_box.setFixedHeight(50)
        grid1_layout = QtWidgets.QGridLayout(grid1_box)
        label_title = label_setup("個人資料登記", None)
        label_title.setStyleSheet("font-size: 24px; font-family: 微軟正黑體; font-weight: bold; color: rgb(0, 0, 0);")
        grid1_layout.addWidget(label_title, 0, 0)
        grid1_layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        
        base_info_box = QtWidgets.QWidget()
        base_info_box.setStyleSheet("background-color: rgb(214, 234, 248); border-radius: 20px; border : 2px solid black;")
        base_v_layout = QtWidgets.QVBoxLayout(base_info_box)
        
        label_base_title = label_setup("基本資料", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold; border: 0px;")
        base_v_layout.addWidget(label_base_title)

        grid_input = QtWidgets.QGridLayout()
        grid_input.setSpacing(15)
        
        grid_input.addWidget(label_setup("編號 :", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold; border: 0px;"), 0, 0)
        self.entry_ID = entry_setup("請輸入編號", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold;")
        grid_input.addWidget(self.entry_ID, 0, 1)
        self.widgets['entry_ID'] = self.entry_ID

        grid_input.addWidget(label_setup("身高 :", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold; border: 0px;"), 0, 2)
        entry_height = entry_setup("請輸入身高", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold;")
        grid_input.addWidget(entry_height, 0, 3)
        self.widgets['entry_height'] = entry_height
        
        grid_input.addWidget(label_setup("年齡 :", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold; border: 0px;"), 1, 0)
        entry_age = entry_setup("請輸入年齡", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold;")
        grid_input.addWidget(entry_age, 1, 1)
        self.widgets['entry_age'] = entry_age

        grid_input.addWidget(label_setup("體重 :", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold; border: 0px;"), 1, 2)
        entry_weight = entry_setup("請輸入體重", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold;")
        grid_input.addWidget(entry_weight, 1, 3)
        self.widgets['entry_weight'] = entry_weight

        grid_input.addWidget(label_setup("性別 :", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold; border: 0px;"), 2, 0)
        combobox_gender = combobox_setup(["請選擇性別","男", "女"], "font-size: 16px; font-family: 微軟正黑體; font-weight: bold;")
        grid_input.addWidget(combobox_gender, 2, 1)
        self.widgets['combobox_gender'] = combobox_gender

        grid_input.addWidget(label_setup("生日 :", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold; border: 0px;"), 2, 2)
        calender_birthday = date_setup(self, "font-size: 16px; font-family: 微軟正黑體; font-weight: bold;")
        grid_input.addWidget(calender_birthday, 2, 3)
        self.widgets['calender_birthday'] = calender_birthday

        grid_input.addWidget(label_setup("拍攝年份 :", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold; border: 0px;"), 3, 0)
        calender_photo_year = date_setup(self, "font-size: 16px; font-family: 微軟正黑體; font-weight: bold;")
        grid_input.addWidget(calender_photo_year, 3, 1, 1, 3)
        self.widgets['calender_photography_year'] = calender_photo_year

        base_v_layout.addLayout(grid_input)

        path_box = QtWidgets.QWidget()
        path_box.setStyleSheet("background-color: rgb(214, 234, 248); border-radius: 20px; border : 2px solid black;")
        path_v_layout = QtWidgets.QVBoxLayout(path_box)
        
        path_v_layout.addWidget(label_setup("儲存路徑:", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold; border: 0px;"))
        entry_save_path = entry_setup("", "font-size: 16px; font-family: 微軟正黑體; font-weight: bold;") 
        entry_save_path.setReadOnly(True)
        path_v_layout.addWidget(entry_save_path)
        self.save_path_text['entry_save_path'] = entry_save_path

        btn_layout_box = QtWidgets.QWidget()
        btn_layout = QtWidgets.QHBoxLayout(btn_layout_box)
        
        btn_change_path = button_setup("更改儲存資料夾位置", self.open_save_folder)
        btn_layout.addWidget(btn_change_path)

        btn_next = button_setup("下一步", lambda: None)
        btn_layout.addWidget(btn_next)
        self.widgets['button_next'] = btn_next

        btn_skip_led = button_setup("略過LED示範介面", lambda: None)
        btn_layout.addWidget(btn_skip_led)
        self.widgets['button_skip_led'] = btn_skip_led

        btn_clear = button_setup("清除", self.clear_data)
        btn_layout.addWidget(btn_clear)
        self.widgets['button_clear'] = btn_clear

        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("border: 0px;")
        
        content_layout.addWidget(grid1_box)
        content_layout.addWidget(base_info_box)
        content_layout.addWidget(path_box)
        content_layout.addWidget(btn_layout_box)
        
        scroll_area.setWidget(content_widget)
        self.main_layout.addWidget(scroll_area)

    def clear_data(self):
        for key, widget in self.widgets.items():
            if isinstance(widget, QtWidgets.QLineEdit):
                widget.clear()
            elif isinstance(widget, QtWidgets.QComboBox):
                widget.setCurrentIndex(0)
            elif isinstance(widget, QtWidgets.QDateEdit):
                widget.setDate(QtCore.QDate.currentDate())

    def get_data(self):
        data = {}
        for key, widget in self.widgets.items():
            if isinstance(widget, QtWidgets.QLineEdit):
                data[key] = widget.text()
            elif isinstance(widget, QtWidgets.QComboBox):
                data[key] = widget.currentText()
            elif isinstance(widget, QtWidgets.QDateEdit):
                data[key] = widget.date().toString('yyyy-MM-dd')
        return data
    
    def open_save_folder(self):
        folder_path = QtWidgets.QFileDialog.getExistingDirectory()
        if folder_path:
            self.save_path_text['save_path'] = folder_path
            self.save_path_text['entry_save_path'].setText(folder_path)

    def set_default_path(self, path):
        """由 Presenter 設定預設儲存路徑"""
        self.default_path = path
        self.save_path_text['save_path'] = path
        self.save_path_text['entry_save_path'].setText(path)

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    window = PersonalWindow()
    window.show()
    sys.exit(app.exec())
