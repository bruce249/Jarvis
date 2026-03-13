"""
Jarvis — Voice Recorder
Captures microphone audio with Silero VAD-based silence detection.
"""
import time
import logging
import numpy as np

import config

logger = logging.getLogger("jarvis.recorder")


class VoiceRecorder:
    """
    Records audio from the default microphone, using Silero VAD to detect
    speech boundaries.  Stops automatically after SILENCE_TIMEOUT_SEC
    seconds of continuous silence once speech has been detected.
    """

    def __init__(self):
        self._sample_rate = config.AUDIO_SAMPLE_RATE
        self._chunk = config.AUDIO_CHUNK_SAMPLES
        self._silence_timeout = config.SILENCE_TIMEOUT_SEC
        self._vad_threshold = config.VAD_THRESHOLD
        self._vad_model = None
        self._pyaudio = None

    # ── lazy init (heavy imports deferred) ─────
    def _ensure_vad(self):
        if self._vad_model is not None:
            return
        import torch  # noqa: delayed import
        logger.info("Loading Silero VAD model …")
        model, utils = torch.hub.load(
            repo_or_dir="snakers4/silero-vad",
            model="silero_vad",
            trust_repo=True,
        )
        self._vad_model = model
        self._get_speech_timestamps = utils[0]
        logger.info("Silero VAD ready.")

    def _ensure_pyaudio(self):
        if self._pyaudio is not None:
            return
        import pyaudio  # noqa
        self._pyaudio = pyaudio.PyAudio()

    # ── public API ─────────────────────────────
    def record(self) -> np.ndarray | None:
        """
        Block until the user speaks and then falls silent for
        ``SILENCE_TIMEOUT_SEC`` seconds.  Returns int16 numpy array
        or None if nothing was captured.
        """
        import torch  # noqa
        self._ensure_vad()
        self._ensure_pyaudio()

        stream = self._pyaudio.open(
            format=8,                       # paInt16
            channels=config.AUDIO_CHANNELS,
            rate=self._sample_rate,
            input=True,
            frames_per_buffer=self._chunk,
        )

        logger.info("🎙️  Listening …  (speak now)")
        frames: list[bytes] = []
        speech_detected = False
        last_speech_time = time.time()

        try:
            while True:
                data = stream.read(self._chunk, exception_on_overflow=False)
                frames.append(data)

                # Convert to float32 tensor for VAD
                audio_int16 = np.frombuffer(data, dtype=np.int16)
                audio_f32 = audio_int16.astype(np.float32) / 32768.0
                tensor = torch.from_numpy(audio_f32)

                # Run VAD
                speech_prob = self._vad_model(tensor, self._sample_rate).item()

                if speech_prob >= self._vad_threshold:
                    speech_detected = True
                    last_speech_time = time.time()

                if speech_detected:
                    silence_duration = time.time() - last_speech_time
                    if silence_duration >= self._silence_timeout:
                        logger.info(
                            "⏹️  Silence timeout (%.1fs) — stopping.",
                            silence_duration,
                        )
                        break
        finally:
            stream.stop_stream()
            stream.close()

        if not speech_detected:
            return None

        raw = b"".join(frames)
        audio = np.frombuffer(raw, dtype=np.int16)
        logger.info("Captured %d samples (%.1fs).", len(audio), len(audio) / self._sample_rate)
        return audio

    def cleanup(self):
        """Release PyAudio resources."""
        if self._pyaudio is not None:
            self._pyaudio.terminate()
            self._pyaudio = None
