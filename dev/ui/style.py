STYLE_SHEET = """
    QWidget { font-family: "微軟正黑體"; font-size: 16px; color: rgb(0, 0, 0); }
    QMainWindow, QScrollArea, SinglePageDashboard { background-color: rgb(248, 249, 250); border: none; }
    QLabel { font-weight: bold; border: none; background: transparent; color: rgb(0, 0, 0); }
    QLabel#SectionTitle { font-size: 24px; margin-bottom: 5px; }
    QLabel#CameraPreview { background-color: black; color: white; border-radius: 4px; }
    QLabel#Indicator { background-color: rgb(192, 192, 192); border-radius: 10px; border: 2px solid rgb(0, 0, 0); }
    
    QLineEdit, QComboBox, QDateEdit, QTextEdit { 
        background-color: rgb(255, 255, 255); border: 1.5px solid black; border-radius: 5px; padding: 5px; color: rgb(0, 0, 0);
    }
    QTextEdit { border-radius: 10px; border: 0px; } 
    
    QPushButton { 
        background-color: rgb(255, 255, 255); color: rgb(0, 0, 0); border: 2px solid black; border-radius: 8px; 
        font-weight: bold; padding: 8px 16px; 
    }
    QPushButton:hover { background-color: rgb(174, 214, 241); }
    QPushButton:pressed { background-color: rgb(30, 144, 255); color: rgb(255, 255, 255); border: 2px dashed black; }
    QPushButton[selected="true"] { background-color: rgb(30, 144, 255); color: rgb(255, 255, 255); border: 2px solid black; }
    
    QFrame#Card { 
        background-color: rgb(214, 234, 248); border-radius: 20px; border: 2px solid rgb(0, 0, 0); 
        padding: 15px; margin-bottom: 10px;
    }
    QFrame#CameraBox { background-color: rgb(51, 51, 51); border-radius: 8px; border: none; padding: 10px; }
    QToolTip { font-size: 18px; }
    QSpinBox {
                background: white; color: black;
                border: 1.5px solid black; border-radius: 5px; padding: 5px;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                width: 24px; 
            }
            QSpinBox::up-button {
                subcontrol-position: top right;
            }
            QSpinBox::down-button {
                subcontrol-position: bottom right;
            }
            QSpinBox::up-button:hover, QSpinBox::down-button:hover { background: rgb(230,230,230); }
            QSpinBox::up-button:pressed, QSpinBox::down-button:pressed { background: rgb(200,200,200); }
"""
