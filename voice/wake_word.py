import time
import threading
import numpy as np
import sounddevice as sd
from openwakeword.model import Model

SAMPLE_RATE = 16000
CHUNK_SIZE  = 1280   # 80ms at 16kHz — required by openwakeword
THRESHOLD   = 0.5    # detection confidence (0.0 – 1.0)

_oww_model = None


def _get_model():
    """Lazy-load the hey_jarvis model once and reuse."""
    global _oww_model
    if _oww_model is None:
        print("[Wake Word] Loading hey_jarvis model...")
        _oww_model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        print("[Wake Word] Model ready. Say 'Hey Jarvis' to activate.")
    return _oww_model


def listen_for_wake_word() -> bool:
    """
    Block until 'Hey Jarvis' is detected (one-shot).

    Closes the microphone stream BEFORE returning so that
    transcribe_audio() can open its own clean stream without conflicts.

    Returns True on detection, False on error or KeyboardInterrupt.
    """
    model = _get_model()
    print("[Wake Word] Listening for 'Hey Jarvis'...")

    try:
        detected = False
        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=CHUNK_SIZE,
        ) as stream:
            while True:
                pcm, _ = stream.read(CHUNK_SIZE)
                audio_chunk = pcm.flatten()

                scores = model.predict(audio_chunk)
                score = scores.get("hey_jarvis", None)
                if score is None and scores:
                    score = next(iter(scores.values()), 0.0)
                if score is None:
                    score = 0.0

                if score >= THRESHOLD:
                    print(f"[Wake Word] 'Hey Jarvis' detected! (confidence: {score:.2f})")
                    if hasattr(model, "reset"):
                        model.reset()
                    detected = True
                    break   # exit the with-block → stream closes automatically

        # Stream is now fully closed — safe for transcribe_audio() to open its own.
        return detected

    except KeyboardInterrupt:
        print("\n[Wake Word] Stopped.")
        return False
    except Exception as e:
        print(f"[Wake Word] Error: {e}")
        return False
