"""
Jarvis — Global Hotkey Listener
Runs in a daemon thread; emits callbacks on registered key combos.
"""
import logging
import threading

import keyboard

import config

logger = logging.getLogger("jarvis.hotkeys")


class HotkeyListener:
    """
    Registers global hotkeys using the ``keyboard`` library.
    Callbacks are invoked in a background thread so the Qt event
    loop is never blocked.
    """

    def __init__(self, on_voice: callable, on_chat_toggle: callable):
        """
        Parameters
        ----------
        on_voice : callable
            Called (no args) when the voice-mode hotkey is pressed.
        on_chat_toggle : callable
            Called (no args) when the chat-window hotkey is pressed.
        """
        self._on_voice = on_voice
        self._on_chat_toggle = on_chat_toggle
        self._thread: threading.Thread | None = None

    def start(self):
        """Register hotkeys and start the listener thread."""
        keyboard.add_hotkey(config.HOTKEY_VOICE, self._handle_voice, suppress=True)
        keyboard.add_hotkey(config.HOTKEY_CHAT, self._handle_chat, suppress=True)
        logger.info(
            "Hotkeys registered: voice=%s  chat=%s",
            config.HOTKEY_VOICE,
            config.HOTKEY_CHAT,
        )

    def _handle_voice(self):
        logger.info("🎙️  Voice hotkey pressed")
        t = threading.Thread(target=self._on_voice, daemon=True)
        t.start()

    def _handle_chat(self):
        logger.info("💬  Chat hotkey pressed")
        # Must run on the Qt thread — the callback should use signal/slot
        self._on_chat_toggle()

    def stop(self):
        """Unregister all hotkeys."""
        keyboard.unhook_all()
        logger.info("Hotkeys unregistered.")
