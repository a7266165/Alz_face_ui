from PyQt6.QtCore import QObject, pyqtSignal


class SignalHub(QObject):
    language_selected = pyqtSignal(str)   
    led_action_clicked = pyqtSignal(str)  
    camera_record_started = pyqtSignal()  
    log_updated = pyqtSignal(str)         

hub = SignalHub()



