import sys

from PyQt6.QtWidgets import QApplication, QScrollArea

from ui.panels import SinglePageDashboard
from ui.style import STYLE_SHEET
from controllers.main_controller import MainController



if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE_SHEET)
    
    scroll = QScrollArea()
    dashboard = SinglePageDashboard()
    scroll.setWidget(dashboard)
    scroll.setWidgetResizable(True)
    scroll.setMinimumSize(1100, 900) 
    scroll.setWindowTitle("人臉收案系統")
    controller = MainController(dashboard)
    app.aboutToQuit.connect(controller.stop_all)

    scroll.show()
    sys.exit(app.exec())