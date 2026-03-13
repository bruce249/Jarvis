"""
Jarvis — NVIDIA NIM Cloud Client
Uses the OpenAI-compatible API at integrate.api.nvidia.com.
"""
import logging
import time
from openai import OpenAI

import config

logger = logging.getLogger("jarvis.nvidia")


class NvidiaClient:
    """Thin wrapper around the NVIDIA NIM chat completions endpoint."""

    def __init__(self):
        self._client = OpenAI(
            base_url=config.NVIDIA_BASE_URL,
            api_key=config.NVIDIA_API_KEY,
        )
        self._default_model = config.NVIDIA_DEFAULT_MODEL

    def chat(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """
        Send a chat completion request.

        Parameters
        ----------
        messages : list[dict]
            OpenAI-format messages, e.g. [{"role": "user", "content": "..."}]
        model : str, optional
            Override the default model.
        temperature : float
            Sampling temperature.
        max_tokens : int
            Maximum tokens in the response.

        Returns
        -------
        str   The assistant's reply text.
        """
        model = model or self._default_model
        retries = 3

        for attempt in range(1, retries + 1):
            try:
                resp = self._client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                text = resp.choices[0].message.content.strip()
                logger.info("NVIDIA [%s] response (%d chars)", model, len(text))
                return text

            except Exception as e:
                wait = 2 ** attempt
                logger.warning(
                    "NVIDIA API attempt %d/%d failed: %s — retrying in %ds",
                    attempt, retries, e, wait,
                )
                if attempt == retries:
                    return f"⚠️ Cloud API error after {retries} attempts: {e}"
                time.sleep(wait)

    def quick_ask(self, question: str, system: str = "You are a helpful assistant.") -> str:
        """Convenience: single-turn question → answer."""
        return self.chat([
            {"role": "system", "content": system},
            {"role": "user", "content": question},
        ])
