import multiprocessing
import sys

from PyQt6.QtWidgets import QApplication, QScrollArea

from ui import STYLE_SHEET, SinglePageDashboard


if __name__ == "__main__":
    # 凍結成 exe 後,子行程(mediapipe 等相依套件可能 spawn)會重跑本進入點;
    # 無此守衛每個子行程都會再開一個視窗。必須是 __main__ 的第一件事。
    multiprocessing.freeze_support()

    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE_SHEET)

    scroll = QScrollArea()
    dashboard = SinglePageDashboard()
    scroll.setWidget(dashboard)
    scroll.setWidgetResizable(True)
    scroll.setMinimumSize(1400, 800)
    scroll.setWindowTitle("人臉收案系統")

    scroll.show()
    sys.exit(app.exec())
