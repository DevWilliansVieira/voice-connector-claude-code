import os
import sys
import tempfile

import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wav
from faster_whisper import WhisperModel

_MODEL: WhisperModel | None = None
_MODEL_SIZE = "base"
_SAMPLE_RATE = 16000


def _get_model() -> WhisperModel:
    global _MODEL
    if _MODEL is None:
        _MODEL = WhisperModel(_MODEL_SIZE, device="cpu", compute_type="int8")
    return _MODEL


def record_audio(seconds: int = 5) -> np.ndarray:
    """Records from the default microphone and returns a float32 numpy array."""
    frames = sd.rec(
        int(seconds * _SAMPLE_RATE),
        samplerate=_SAMPLE_RATE,
        channels=1,
        dtype="float32",
    )
    sd.wait()
    return frames.flatten()


def transcribe(audio: np.ndarray, language: str = "pt") -> str:
    """Transcribes audio (float32 array at 16kHz) to text."""
    model = _get_model()
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        wav.write(tmp_path, _SAMPLE_RATE, (audio * 32767).astype(np.int16))
        segments, _ = model.transcribe(tmp_path, language=language, beam_size=5)
        return " ".join(s.text.strip() for s in segments).strip()
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def listen(seconds: int = 5, language: str = "pt") -> str:
    """Records and transcribes voice input in one call."""
    audio = record_audio(seconds)
    return transcribe(audio, language)


if __name__ == "__main__":
    print("Fale agora (5 segundos)...", file=sys.stderr)
    text = listen(5)
    print(f"Você disse: {text}")
