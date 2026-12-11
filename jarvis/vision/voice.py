"""Voice transcription module supporting CTranslate2 / faster-whisper and global hotkey recording."""

from __future__ import annotations

import logging
import tempfile
import wave
import threading
from pathlib import Path
from typing import Callable, Optional

logger = logging.getLogger(__name__)

# Faster-Whisper / CTranslate2
try:
    from faster_whisper import WhisperModel
    FASTER_WHISPER_AVAILABLE = True
except ImportError:
    WhisperModel = None
    FASTER_WHISPER_AVAILABLE = False

# Sound Device
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    sd = None
    SOUNDDEVICE_AVAILABLE = False

# Pynput (Non-root Linux / Cross-platform hotkey listener)
try:
    from pynput import keyboard as pynput_keyboard
    PYNPUT_AVAILABLE = True
except ImportError:
    pynput_keyboard = None
    PYNPUT_AVAILABLE = False


class WhisperNPU:
    """Whisper voice transcription using faster-whisper INT8 acceleration."""

    def __init__(self, model_size: str = "base", device: str = "cpu", compute_type: str = "int8"):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.model = None
        self._init_model()

    def _init_model(self):
        if not FASTER_WHISPER_AVAILABLE:
            logger.warning("faster-whisper is not installed. Voice transcription disabled.")
            return

        try:
            logger.info("Initializing faster-whisper (%s)...", self.model_size)
            self.model = WhisperModel(self.model_size, device=self.device, compute_type=self.compute_type)
            logger.info("faster-whisper (%s) ready!", self.model_size)
        except Exception as exc:
            logger.error("Failed to initialize faster-whisper: %s", exc)

    def transcribe(self, audio_file_path: str) -> str:
        """Transcribe an audio file to text."""
        if not self.model:
            return "[Whisper unavailable]"

        try:
            segments, info = self.model.transcribe(audio_file_path, beam_size=5)
            text = " ".join([segment.text for segment in segments]).strip()
            return text or "[No speech detected]"
        except Exception as exc:
            logger.error("Transcription error: %s", exc)
            return f"[Transcription failed: {exc}]"


class VoiceRecorder:
    """Record audio from microphone to WAV file."""

    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        self.sample_rate = sample_rate
        self.channels = channels

    def record_seconds(self, seconds: int = 5) -> str:
        """Record audio for specified duration and return path to temporary WAV file."""
        if not SOUNDDEVICE_AVAILABLE:
            raise RuntimeError("sounddevice is required for voice recording.")

        logger.info("Recording for %d seconds...", seconds)
        recording = sd.rec(
            int(seconds * self.sample_rate),
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype="int16",
        )
        sd.wait()

        temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        with wave.open(temp_file.name, "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(self.sample_rate)
            wf.writeframes(recording.tobytes())

        return temp_file.name


class HotkeyVoiceListener:
    """Listen for global hotkey to record audio and trigger callback without root requirement."""

    def __init__(self, hotkey: str = "<ctrl>+<shift>+<space>", callback: Optional[Callable[[str], None]] = None):
        self.hotkey = hotkey
        self.callback = callback
        self.recorder = VoiceRecorder()
        self.whisper = WhisperNPU()

    def start(self):
        def _on_trigger():
            logger.info("Voice hotkey triggered on %s! Recording voice...", self.hotkey)
            try:
                wav_path = self.recorder.record_seconds(seconds=5)
                text = self.whisper.transcribe(wav_path)
                logger.info("Transcribed text: %s", text)
                if self.callback:
                    self.callback(text)
            except Exception as exc:
                logger.error("Error during hotkey voice capture: %s", exc)

        if PYNPUT_AVAILABLE:
            try:
                shortcut = "<ctrl>+<shift>+<space>"
                listener = pynput_keyboard.GlobalHotKeys({shortcut: _on_trigger})
                t = threading.Thread(target=listener.start, daemon=True)
                t.start()
                logger.info("Global hotkey voice listener active via pynput on [%s]", shortcut)
                return
            except Exception as exc:
                logger.warning("pynput hotkey failed: %s", exc)

        logger.warning("No non-root hotkey provider could be initialized.")
