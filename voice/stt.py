import time
import threading
import numpy as np
import sounddevice as sd
import whisper
from config import WHISPER_MODEL

_whisper_model = None

# ---------------------------------------------------------------------------
# Device cache — avoids sd._terminate()/_initialize() overhead on every call
# ---------------------------------------------------------------------------
_cached_device: int | None = None
_device_lock = threading.Lock()


def _query_best_input_device() -> int | None:
    """Enumerate PortAudio devices and return the best input device index."""
    try:
        devices = sd.query_devices()
        default_idx = sd.default.device[0]
        if default_idx is not None and default_idx >= 0:
            if devices[default_idx].get("max_input_channels", 0) > 0:
                return default_idx
        # Fallback: first device with input channels
        for idx, dev in enumerate(devices):
            if dev.get("max_input_channels", 0) > 0:
                return idx
    except Exception as e:
        print(f"[STT] Device query warning: {e}")
    return None


def _get_input_device() -> int | None:
    """
    Return cached input device index.
    Only re-enumerates when the cache is empty (startup or after an error).
    Avoids the 150-200 ms overhead of sd._terminate()/_initialize()
    that was being called on every recording cycle.
    """
    global _cached_device
    if _cached_device is not None:
        return _cached_device
    with _device_lock:
        if _cached_device is None:
            _cached_device = _query_best_input_device()
    return _cached_device


def _invalidate_device_cache():
    """Call when a stream error suggests the audio device changed."""
    global _cached_device
    with _device_lock:
        _cached_device = None
        # Full re-init only when we actually need it
        try:
            sd._terminate()
            sd._initialize()
        except Exception:
            pass


def _get_whisper_model():
    """Lazy-load the Whisper model once and reuse."""
    global _whisper_model
    if _whisper_model is None:
        print(f"[STT] Loading Whisper model '{WHISPER_MODEL}'...")
        _whisper_model = whisper.load_model(WHISPER_MODEL)
        print("[STT] Whisper model ready.")
    return _whisper_model


# ---------------------------------------------------------------------------
# Core recording
# ---------------------------------------------------------------------------
def listen_until_silence(
    samplerate: int = 16000,
    silence_threshold: float = 0.015,
    silence_duration: float = 1.0,    # seconds of silence → stop recording
    max_duration: float = 8.0,        # hard cap
    no_speech_timeout: float = 1.2,   # return early if NOBODY speaks within this window
    startup_delay: float = 0.0,       # optional delay before opening mic
    max_retries: int = 2,
) -> tuple[np.ndarray, bool]:
    """
    Record audio until silence or limits are hit.

    Key improvement over the previous version:
      `no_speech_timeout` — if no speech energy is detected within this window,
      return immediately instead of waiting max_duration seconds. This makes
      the always-on loop cycle in ~1.2 s when the room is quiet (vs 5 s before).

    Returns (audio_array, has_spoken).
    """
    chunk_size = 512  # ~32ms per chunk
    silence_chunks = int(silence_duration * samplerate / chunk_size)
    max_chunks     = int(max_duration     * samplerate / chunk_size)
    no_speech_cap  = int(no_speech_timeout * samplerate / chunk_size)

    if startup_delay > 0:
        time.sleep(startup_delay)

    for attempt in range(1, max_retries + 1):
        device_idx = _get_input_device()
        try:
            audio_data        = []
            silent_chunk_count = 0
            has_spoken        = False
            total_chunks      = 0

            with sd.InputStream(
                samplerate=samplerate,
                channels=1,
                dtype="float32",
                device=device_idx,
            ) as stream:
                while True:
                    chunk, _ = stream.read(chunk_size)
                    chunk = chunk.flatten()
                    audio_data.append(chunk)
                    total_chunks += 1

                    rms = np.sqrt(np.mean(chunk ** 2))

                    if rms > silence_threshold:
                        has_spoken = True
                        silent_chunk_count = 0
                    elif has_spoken:
                        silent_chunk_count += 1

                    # Speech detected → stop after silence
                    if has_spoken and silent_chunk_count >= silence_chunks:
                        break

                    # No speech at all yet → early exit (fast loop)
                    if not has_spoken and total_chunks >= no_speech_cap:
                        break

                    # Hard cap
                    if total_chunks >= max_chunks:
                        break

            return np.concatenate(audio_data), has_spoken

        except Exception as e:
            print(f"[STT] Stream error (attempt {attempt}/{max_retries}): {e}")
            _invalidate_device_cache()  # force re-enum on next call
            if attempt < max_retries:
                time.sleep(0.8)
            else:
                return np.zeros(samplerate, dtype=np.float32), False


def transcribe_audio(
    max_duration: float = 8.0,
    startup_delay: float = 0.0,
    no_speech_timeout: float = 1.2,
) -> str:
    """
    Record then transcribe.
    Skips Whisper entirely when no speech energy was detected (saves CPU in
    the always-on loop tight cycle).
    """
    audio_array, has_spoken = listen_until_silence(
        max_duration=max_duration,
        startup_delay=startup_delay,
        no_speech_timeout=no_speech_timeout,
    )
    if not has_spoken:
        return ""

    print("[STT] Processing audio...")
    try:
        model = _get_whisper_model()
        result = model.transcribe(audio_array)
        return result.get("text", "").strip()
    except Exception as e:
        print(f"[STT] Transcription error: {e}")
        return ""


# ---------------------------------------------------------------------------
# Interrupt monitor — runs during TTS/LLM processing to detect user speech
# ---------------------------------------------------------------------------
def start_interrupt_monitor(
    on_interrupt,
    energy_threshold: float = 0.04,   # higher than STT threshold to ignore speaker bleed
    sustained_ms: int = 350,          # must be this long to count as intentional speech
) -> tuple[threading.Event, threading.Thread]:
    """
    Open a lightweight background mic stream that fires on_interrupt() when
    the user starts speaking while Jarvis is processing/talking.

    The mic stream is independent of the STT stream and ONLY runs while
    this monitor is active (during processing, NOT during listening).

    Returns (stop_event, thread).
    Call stop_event.set() and thread.join() when processing is done to ensure
    the mic is fully released before the STT stream opens again.
    """
    stop_event = threading.Event()

    def _monitor():
        chunk_size = 512
        samplerate = 16000
        chunks_needed = max(1, int(sustained_ms / 1000 * samplerate / chunk_size))
        energy_count  = 0

        try:
            device = _get_input_device()
            with sd.InputStream(
                samplerate=samplerate,
                channels=1,
                dtype="float32",
                device=device,
                blocksize=chunk_size,
            ) as stream:
                while not stop_event.is_set():
                    chunk, _ = stream.read(chunk_size)
                    rms = np.sqrt(np.mean(chunk.flatten() ** 2))

                    if rms > energy_threshold:
                        energy_count += 1
                        if energy_count >= chunks_needed:
                            on_interrupt()
                            return   # single-trigger: exit after firing
                    else:
                        energy_count = 0  # must be continuous speech
        except Exception:
            pass  # interrupt monitoring is best-effort

    t = threading.Thread(target=_monitor, daemon=True, name="interrupt-monitor")
    t.start()
    return stop_event, t
