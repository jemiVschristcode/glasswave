APP_STYLE = """
QWidget {
    color: #f3f5f7;
    font-family: "Inter", "Noto Sans", sans-serif;
    font-size: 13px;
}
QMainWindow { background: transparent; }
QFrame#surface {
    background: rgba(18, 24, 31, 226);
    border: 1px solid rgba(255, 255, 255, 32);
    border-radius: 28px;
}
QFrame#sidebar { background: rgba(255, 255, 255, 9); border-radius: 20px; }
QFrame#dock {
    background: rgba(36, 44, 51, 238);
    border: 1px solid rgba(255, 255, 255, 45);
    border-radius: 22px;
}
QLabel#muted { color: #a7b0b8; }
QLabel#eyebrow { color: #83f0b2; font-size: 11px; font-weight: 700; letter-spacing: 2px; }
QPushButton {
    color: #edf2f4; background: rgba(255,255,255,15);
    border: 1px solid rgba(255,255,255,24); border-radius: 12px;
    padding: 9px 14px;
}
QPushButton:hover { background: rgba(255,255,255,28); }
QPushButton#primary {
    color: #082015; background: #71edaa; border: 0;
    font-weight: 700; padding: 11px 22px; border-radius: 18px;
}
QPushButton#primary:hover { background: #92f5bd; }
QPushButton#icon { min-width: 34px; min-height: 34px; padding: 3px; border: 0; background: transparent; }
QPushButton#icon:hover { background: rgba(255,255,255,22); }
QPushButton#nav { text-align: left; border: 0; background: transparent; color: #b7c0c6; }
QPushButton#nav:hover, QPushButton#nav:checked { color: #ffffff; background: rgba(255,255,255,16); }
QLineEdit {
    background: rgba(255,255,255,12); border: 1px solid rgba(255,255,255,24);
    border-radius: 14px; padding: 9px 13px; selection-background-color: #54d991;
}
QListWidget { background: transparent; border: 0; outline: 0; }
QListWidget::item { border: 0; }
QSlider::groove:horizontal { height: 4px; background: rgba(255,255,255,45); border-radius: 2px; }
QSlider::sub-page:horizontal { background: #71edaa; border-radius: 2px; }
QSlider::handle:horizontal { width: 10px; margin: -4px 0; background: #ffffff; border-radius: 5px; }
QScrollBar:vertical { width: 7px; background: transparent; }
QScrollBar::handle:vertical { background: rgba(255,255,255,45); border-radius: 3px; }
"""
