"""
Jarvis — Entry Point
Launches the PyQt6 app, starts the hotkey listener, and keeps the
assistant running as a background service.
"""
import sys
import logging
import threading

from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont
from PyQt6.QtCore import QObject, pyqtSignal, Qt

from assistant import Assistant
from hotkey_listener import HotkeyListener
from ui.chat_window import ChatWindow
from voice.recorder import VoiceRecorder
from voice.transcriber import Transcriber

# ── Logging ────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(name)-22s  %(levelname)-7s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("jarvis.main")


class WorkerSignals(QObject):
    """Signals used to communicate from worker threads back to the Qt thread."""
    show_user_message = pyqtSignal(str, str)   # (role, text)
    set_input_enabled = pyqtSignal(bool)
    toggle_window = pyqtSignal()
    voice_result = pyqtSignal(str)


def _create_tray_icon() -> QPixmap:
    """Generate a simple 'J' icon pixmap for the system tray."""
    px = QPixmap(64, 64)
    px.fill(QColor(0, 0, 0, 0))
    painter = QPainter(px)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(90, 90, 255))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(0, 0, 64, 64, 14, 14)
    painter.setPen(QColor(255, 255, 255))
    painter.setFont(QFont("Segoe UI", 34, QFont.Weight.Bold))
    painter.drawText(px.rect(), Qt.AlignmentFlag.AlignCenter, "J")
    painter.end()
    return px


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)   # keep running after chat is hidden

    # ── Components ─────────────────────────────
    assistant = Assistant()
    chat_window = ChatWindow()
    recorder = VoiceRecorder()
    transcriber = Transcriber()
    signals = WorkerSignals()

    # ── Signal → UI wiring ─────────────────────
    signals.show_user_message.connect(chat_window.add_message)
    signals.set_input_enabled.connect(chat_window.set_input_enabled)
    signals.toggle_window.connect(chat_window.toggle_visibility)

    # ── Handle text from chat ──────────────────
    def on_chat_message(text: str):
        """Runs in a worker thread to avoid blocking the UI."""
        signals.show_user_message.emit("user", text)
        signals.set_input_enabled.emit(False)
        try:
            response = assistant.handle(text)
        except Exception as e:
            response = f"⚠️ Error: {e}"
            logger.exception("Assistant error")
        signals.show_user_message.emit("assistant", response)
        signals.set_input_enabled.emit(True)

    def on_chat_send(text: str):
        t = threading.Thread(target=on_chat_message, args=(text,), daemon=True)
        t.start()

    chat_window.message_sent.connect(on_chat_send)

    # ── Handle voice ───────────────────────────
    def on_voice_activate():
        """Called in a background thread by the hotkey listener."""
        # Ensure chat is visible
        signals.toggle_window.emit()
        signals.show_user_message.emit("assistant", "🎙️ Listening … speak now")
        signals.set_input_enabled.emit(False)

        audio = recorder.record()
        if audio is None:
            signals.show_user_message.emit("assistant", "No speech detected.")
            signals.set_input_enabled.emit(True)
            return

        signals.show_user_message.emit("assistant", "⏳ Transcribing …")
        text = transcriber.transcribe(audio)
        if not text.strip():
            signals.show_user_message.emit("assistant", "Could not transcribe audio.")
            signals.set_input_enabled.emit(True)
            return

        # Process the transcribed text through the assistant
        on_chat_message(text)

    # ── Handle mic button click ────────────────
    def on_mic_clicked():
        t = threading.Thread(target=on_voice_activate, daemon=True)
        t.start()

    chat_window.mic_clicked.connect(on_mic_clicked)

    # ── Hotkey listener ────────────────────────
    def on_chat_toggle():
        signals.toggle_window.emit()

    hotkeys = HotkeyListener(
        on_voice=on_voice_activate,
        on_chat_toggle=on_chat_toggle,
    )
    hotkeys.start()

    # ── System tray ────────────────────────────
    tray_icon = QSystemTrayIcon(QIcon(_create_tray_icon()), app)
    tray_menu = QMenu()
    tray_menu.addAction("Show Chat", chat_window.toggle_visibility)
    tray_menu.addSeparator()
    tray_menu.addAction("Quit", app.quit)
    tray_icon.setContextMenu(tray_menu)
    tray_icon.setToolTip("Jarvis AI Assistant")
    tray_icon.show()

    logger.info("="*50)
    logger.info("  ⚡ JARVIS is running")
    logger.info("  Voice hotkey : / + ]")
    logger.info("  Chat hotkey  : / + '")
    logger.info("="*50)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
