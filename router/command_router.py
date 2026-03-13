"""
Jarvis — Command Router
Uses a local Qwen2-1.5B (via Ollama) to classify user requests.
"""
import logging
import requests

import config

logger = logging.getLogger("jarvis.router")

SYSTEM_PROMPT = """\
You are a command classifier. Given a user request, output EXACTLY ONE of these categories and nothing else:

SYSTEM_COMMAND
FILE_OPERATION
APP_CONTROL
CLOUD_QUERY
DOCUMENT_QUERY
AUTOMATION_TASK

Classification rules:
- SYSTEM_COMMAND: system settings, shutdown, restart, volume, brightness, run shell command
- FILE_OPERATION: open/create/delete/move/rename/list files or folders
- APP_CONTROL: open/close/switch applications, click UI elements, window management
- CLOUD_QUERY: questions, reasoning, research, coding, general knowledge, math, conversation
- DOCUMENT_QUERY: read/summarise/search PDFs, documents, or text files
- AUTOMATION_TASK: complex multi-step tasks requiring a plan (e.g., "organise my desktop", "set up a project")

Output ONLY the category name, nothing else.
"""


class CommandRouter:
    """Classifies user text into one of the six command categories."""

    def __init__(self):
        self._base_url = config.OLLAMA_BASE_URL
        self._model = config.ROUTER_MODEL

    def _check_ollama(self) -> bool:
        """Return True if Ollama is reachable."""
        try:
            r = requests.get(f"{self._base_url}/api/tags", timeout=3)
            return r.status_code == 200
        except requests.ConnectionError:
            return False

    def classify(self, user_text: str) -> str:
        """
        Send *user_text* to the local Qwen2 model and return a category string.
        Falls back to ``CLOUD_QUERY`` on any failure.
        """
        prompt = f"{SYSTEM_PROMPT}\n\nUser request: {user_text}\n\nCategory:"

        try:
            resp = requests.post(
                f"{self._base_url}/api/generate",
                json={
                    "model": self._model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.0,
                        "num_predict": 20,
                    },
                },
                timeout=30,
            )
            resp.raise_for_status()
            raw = resp.json().get("response", "").strip().upper()

            # Extract the first valid category from the response
            for cat in config.CATEGORIES:
                if cat in raw:
                    logger.info("Router: '%s' → %s", user_text[:60], cat)
                    return cat

            logger.warning("Router returned unrecognised output: '%s' — defaulting to CLOUD_QUERY", raw)
            return "CLOUD_QUERY"

        except Exception as e:
            logger.error("Router error: %s — defaulting to CLOUD_QUERY", e)
            return "CLOUD_QUERY"
