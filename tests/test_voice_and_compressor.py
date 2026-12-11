import pytest
from jarvis.memory.compressor import HistoryCompressor
from jarvis.vision.voice import WhisperNPU, VoiceRecorder


def test_history_compressor_fallback():
    compressor = HistoryCompressor()
    history = [
        {"role": "user", "content": "Hello Jarvis, how are you doing today?"},
        {"role": "assistant", "content": "I am operating normally and ready to help."},
    ]
    compressed = compressor.compress_history(history)
    assert len(compressed) == 2
    assert compressed[0]["role"] == "user"


def test_whisper_npu_initialization():
    npu = WhisperNPU(model_size="base")
    res = npu.transcribe("nonexistent.wav")
    assert isinstance(res, str)
