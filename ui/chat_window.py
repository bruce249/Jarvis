"""
Jarvis — Floating Chat Window (PyQt6)
Frameless, translucent, always-on-top chat interface.
"""
import logging
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QScrollArea, QLabel, QSizePolicy,
    QApplication,
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QColor

from ui import styles

logger = logging.getLogger("jarvis.ui")


class MessageBubble(QLabel):
    """A single chat message bubble."""

    def __init__(self, text: str, is_user: bool, parent=None):
        super().__init__(text, parent)
        self.setWordWrap(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        if is_user:
            self.setStyleSheet(styles.user_bubble_style())
            self.setAlignment(Qt.AlignmentFlag.AlignRight)
        else:
            self.setStyleSheet(styles.assistant_bubble_style())
            self.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)


class ChatWindow(QMainWindow):
    """
    Floating chat window.

    Signals
    -------
    message_sent(str)
        Emitted when the user presses Enter or clicks Send.
    mic_clicked()
        Emitted when the microphone button is clicked.
    """

    message_sent = pyqtSignal(str)
    mic_clicked = pyqtSignal()

    WIDTH = 420
    HEIGHT = 600

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Jarvis")
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._build_ui()
        self._drag_pos = None

    # ── UI construction ────────────────────────
    def _build_ui(self):
        central = QWidget()
        central.setStyleSheet(styles.MAIN_WINDOW_STYLE.replace("QMainWindow", "QWidget"))
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(12, 10, 12, 12)
        root.setSpacing(8)

        # Title bar
        title_bar = QHBoxLayout()
        title_label = QLabel("⚡ JARVIS")
        title_label.setStyleSheet(styles.TITLE_LABEL_STYLE.replace("QLabel", ""))
        title_bar.addWidget(title_label)
        title_bar.addStretch()
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(28, 28)
        close_btn.setStyleSheet(
            "QPushButton { background: transparent; color: #888; font-size: 16px; border: none; }"
            "QPushButton:hover { color: #ff6666; }"
        )
        close_btn.clicked.connect(self.hide)
        title_bar.addWidget(close_btn)
        root.addLayout(title_bar)

        # Scroll area for messages
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setStyleSheet(styles.SCROLL_AREA_STYLE)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._messages_container = QWidget()
        self._messages_layout = QVBoxLayout(self._messages_container)
        self._messages_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._messages_layout.setContentsMargins(0, 0, 0, 0)
        self._messages_layout.setSpacing(6)
        self._scroll.setWidget(self._messages_container)
        root.addWidget(self._scroll, stretch=1)

        # Input row
        input_row = QHBoxLayout()
        input_row.setSpacing(6)

        self._input = QLineEdit()
        self._input.setPlaceholderText("Ask Jarvis …")
        self._input.setStyleSheet(styles.INPUT_STYLE)
        self._input.returnPressed.connect(self._on_send)
        input_row.addWidget(self._input, stretch=1)

        self._mic_btn = QPushButton("🎙")
        self._mic_btn.setFixedWidth(46)
        self._mic_btn.setStyleSheet(styles.MIC_BUTTON_STYLE)
        self._mic_btn.clicked.connect(lambda: self.mic_clicked.emit())
        input_row.addWidget(self._mic_btn)

        self._send_btn = QPushButton("Send")
        self._send_btn.setStyleSheet(styles.SEND_BUTTON_STYLE)
        self._send_btn.clicked.connect(self._on_send)
        input_row.addWidget(self._send_btn)

        root.addLayout(input_row)

    # ── Public API ─────────────────────────────
    def add_message(self, role: str, text: str):
        """Append a message bubble. *role* is 'user' or 'assistant'."""
        bubble = MessageBubble(text, is_user=(role == "user"))
        self._messages_layout.addWidget(bubble)
        # Scroll to bottom
        QApplication.processEvents()
        vbar = self._scroll.verticalScrollBar()
        vbar.setValue(vbar.maximum())

    def set_input_enabled(self, enabled: bool):
        """Disable input while the assistant is thinking."""
        self._input.setEnabled(enabled)
        self._send_btn.setEnabled(enabled)
        self._mic_btn.setEnabled(enabled)

    def toggle_visibility(self):
        """Show or hide the window with a position reset."""
        if self.isVisible():
            self.hide()
        else:
            # Position at bottom-right of screen
            screen = QApplication.primaryScreen().geometry()
            x = screen.width() - self.WIDTH - 24
            y = screen.height() - self.HEIGHT - 60
            self.move(x, y)
            self.show()
            self._input.setFocus()

    # ── Internal handlers ──────────────────────
    def _on_send(self):
        text = self._input.text().strip()
        if not text:
            return
        self._input.clear()
        self.message_sent.emit(text)

    # ── Draggable window ───────────────────────
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
