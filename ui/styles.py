"""
Jarvis — QSS Styles for the Chat Window
Dark theme with rounded message bubbles and accent colours.
"""

MAIN_WINDOW_STYLE = """
QMainWindow {
    background-color: rgba(18, 18, 24, 245);
    border: 1px solid rgba(100, 100, 255, 0.3);
    border-radius: 16px;
}
"""

SCROLL_AREA_STYLE = """
QScrollArea {
    background: transparent;
    border: none;
}
QScrollBar:vertical {
    background: rgba(30, 30, 40, 200);
    width: 6px;
    border-radius: 3px;
}
QScrollBar::handle:vertical {
    background: rgba(100, 100, 255, 0.5);
    min-height: 30px;
    border-radius: 3px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
"""

INPUT_STYLE = """
QLineEdit {
    background-color: rgba(30, 30, 45, 220);
    color: #e0e0e0;
    border: 1px solid rgba(100, 100, 255, 0.3);
    border-radius: 12px;
    padding: 10px 14px;
    font-size: 14px;
    font-family: 'Segoe UI', 'Inter', sans-serif;
}
QLineEdit:focus {
    border: 1px solid rgba(120, 120, 255, 0.7);
}
"""

SEND_BUTTON_STYLE = """
QPushButton {
    background-color: rgba(90, 90, 255, 0.85);
    color: white;
    border: none;
    border-radius: 12px;
    padding: 10px 18px;
    font-size: 14px;
    font-weight: 600;
    font-family: 'Segoe UI', 'Inter', sans-serif;
}
QPushButton:hover {
    background-color: rgba(110, 110, 255, 0.95);
}
QPushButton:pressed {
    background-color: rgba(70, 70, 220, 0.95);
}
"""

MIC_BUTTON_STYLE = """
QPushButton {
    background-color: rgba(255, 80, 80, 0.75);
    color: white;
    border: none;
    border-radius: 12px;
    padding: 10px 14px;
    font-size: 16px;
    font-family: 'Segoe UI Emoji', 'Inter', sans-serif;
}
QPushButton:hover {
    background-color: rgba(255, 100, 100, 0.9);
}
QPushButton:pressed {
    background-color: rgba(200, 60, 60, 0.95);
}
"""

TITLE_LABEL_STYLE = """
QLabel {
    color: rgba(180, 180, 255, 0.9);
    font-size: 15px;
    font-weight: 700;
    font-family: 'Segoe UI', 'Inter', sans-serif;
    padding: 4px 0;
}
"""


def user_bubble_style() -> str:
    return (
        "background-color: rgba(80, 80, 255, 0.55);"
        "color: #f0f0f0;"
        "border-radius: 14px;"
        "padding: 10px 14px;"
        "font-size: 13px;"
        "font-family: 'Segoe UI', 'Inter', sans-serif;"
        "margin: 4px 8px 4px 60px;"
    )


def assistant_bubble_style() -> str:
    return (
        "background-color: rgba(40, 40, 55, 0.85);"
        "color: #d8d8e8;"
        "border-radius: 14px;"
        "padding: 10px 14px;"
        "font-size: 13px;"
        "font-family: 'Segoe UI', 'Inter', sans-serif;"
        "margin: 4px 60px 4px 8px;"
    )
