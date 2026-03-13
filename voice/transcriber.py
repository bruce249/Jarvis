"""
Jarvis — Speech-to-Text via whisper.cpp (pywhispercpp)
"""
import logging
import tempfile
import wave
import numpy as np

import config

logger = logging.getLogger("jarvis.transcriber")


class Transcriber:
    """Wraps pywhispercpp to transcribe int16 numpy audio arrays."""

    def __init__(self):
        self._model = None

    def _ensure_model(self):
        if self._model is not None:
            return
        from pywhispercpp.model import Model  # noqa: delayed import
        logger.info("Loading Whisper '%s' model …", config.WHISPER_MODEL_SIZE)
        self._model = Model(config.WHISPER_MODEL_SIZE)
        logger.info("Whisper model ready.")

    def transcribe(self, audio: np.ndarray) -> str:
        """
        Transcribe an int16 numpy array recorded at 16 kHz.
        Returns the full transcription string.
        """
        self._ensure_model()

        # pywhispercpp expects a file path — write a temporary WAV
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        try:
            with wave.open(tmp.name, "wb") as wf:
                wf.setnchannels(config.AUDIO_CHANNELS)
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(config.AUDIO_SAMPLE_RATE)
                wf.writeframes(audio.tobytes())

            segments = self._model.transcribe(tmp.name)
            text = " ".join(seg.text.strip() for seg in segments if seg.text.strip())
            logger.info("Transcription: %s", text)
            return text
        finally:
            import os
            os.unlink(tmp.name)
