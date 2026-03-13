"""
Jarvis — State Manager
Thread-safe singleton that tracks system state for contextual command resolution.
"""
import threading
from collections import deque
from pathlib import Path


class StateManager:
    """Maintains a shared state object across the assistant's lifetime."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialised = False
            return cls._instance

    def __init__(self):
        if self._initialised:
            return
        self._initialised = True
        self._state_lock = threading.Lock()
        self._state = {
            "active_application": "",
            "visible_ui_elements": [],
            "current_directory": str(Path.home()),
            "recent_commands": deque(maxlen=20),
            "conversation_history": [],
        }

    # ── Getters ────────────────────────────────
    def get(self, key: str):
        """Return the value for *key*, or the full state dict if key is None."""
        with self._state_lock:
            if key is None:
                return dict(self._state)
            return self._state.get(key)

    @property
    def active_application(self) -> str:
        return self.get("active_application")

    @property
    def current_directory(self) -> str:
        return self.get("current_directory")

    @property
    def recent_commands(self) -> list:
        with self._state_lock:
            return list(self._state["recent_commands"])

    @property
    def conversation_history(self) -> list:
        with self._state_lock:
            return list(self._state["conversation_history"])

    # ── Setters ────────────────────────────────
    def update(self, **kwargs):
        """Update one or more state keys."""
        with self._state_lock:
            for k, v in kwargs.items():
                if k in self._state:
                    self._state[k] = v

    def add_command(self, command: str):
        """Append a command to the recent-commands ring buffer."""
        with self._state_lock:
            self._state["recent_commands"].append(command)

    def add_message(self, role: str, content: str):
        """Append a message to conversation history."""
        with self._state_lock:
            self._state["conversation_history"].append(
                {"role": role, "content": content}
            )

    def clear_conversation(self):
        """Reset conversation history."""
        with self._state_lock:
            self._state["conversation_history"].clear()

    def get_recent_files(self) -> list:
        """Return visible_ui_elements (used for contextual 'the second file')."""
        with self._state_lock:
            return list(self._state["visible_ui_elements"])
