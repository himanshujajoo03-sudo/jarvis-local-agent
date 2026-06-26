"""
tts.py - Text-to-speech for Jarvis.

Priority:
  1. Piper (local neural TTS) - best quality, offline
  2. pyttsx3 via a SINGLE dedicated queue-worker thread (offline, instant, thread-safe)

Interrupt support:
  Call tts.stop() to immediately halt all speech and drain the queue.
  pyttsx3 uses a word-boundary callback to call engine.stop() cleanly.
"""
import os
import queue
import subprocess
import threading
from pathlib import Path
from config import DATA_DIR

PIPER_DIR   = DATA_DIR / "piper"
PIPER_EXE   = PIPER_DIR / "piper.exe"
VOICE_MODEL = DATA_DIR / "voices" / "en_US-amy-medium.onnx"

# ---------------------------------------------------------------------------
# Speaking state — is_speaking() is polled by the always-on loop to know
# when to start listening again after a response.
# ---------------------------------------------------------------------------
_pending_lock  = threading.Lock()
_pending_count = 0


def _inc_pending():
    global _pending_count
    with _pending_lock:
        _pending_count += 1


def _dec_pending():
    global _pending_count
    with _pending_lock:
        _pending_count = max(0, _pending_count - 1)


def is_speaking() -> bool:
    """True while any TTS audio is queued or actively playing."""
    with _pending_lock:
        return _pending_count > 0


# ---------------------------------------------------------------------------
# Stop / interrupt support
# ---------------------------------------------------------------------------
_stop_requested = threading.Event()        # set → pyttsx3 word callback calls engine.stop()
_current_piper_proc: subprocess.Popen | None = None  # track for terminate()


def stop():
    """
    Immediately stop all speech output.
    - Kills the Piper subprocess (if running).
    - Stops pygame playback.
    - Sets _stop_requested so the pyttsx3 word callback fires engine.stop().
    - Drains the pyttsx3 queue so nothing more is spoken.
    """
    global _pending_count

    _stop_requested.set()

    # Kill Piper subprocess
    global _current_piper_proc
    if _current_piper_proc and _current_piper_proc.poll() is None:
        try:
            _current_piper_proc.terminate()
        except Exception:
            pass
        _current_piper_proc = None

    # Stop pygame mixer
    try:
        import pygame
        if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
    except Exception:
        pass

    # Drain the pyttsx3 queue (items not yet spoken)
    drained = 0
    while True:
        try:
            _tts_queue.get_nowait()
            _tts_queue.task_done()
            drained += 1
        except queue.Empty:
            break

    with _pending_lock:
        _pending_count = max(0, _pending_count - drained)


# ---------------------------------------------------------------------------
# pyttsx3 — single dedicated worker thread + queue
# ---------------------------------------------------------------------------
_tts_queue: queue.Queue = queue.Queue()
_tts_worker_started = False
_tts_lock = threading.Lock()


def _pyttsx3_worker():
    """
    Runs forever in a daemon thread.
    The word-boundary callback checks _stop_requested and calls engine.stop()
    to interrupt mid-utterance cleanly.
    """
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", 185)
        engine.setProperty("volume", 1.0)
        # Prefer a natural-sounding voice (Zira on Windows 10/11)
        for v in engine.getProperty("voices"):
            if "zira" in v.name.lower() or "female" in v.name.lower():
                engine.setProperty("voice", v.id)
                break

        # Word-boundary callback: fires between every word.
        # This is how we interrupt pyttsx3 mid-utterance safely.
        def _on_word(name, location, length):
            if _stop_requested.is_set():
                engine.stop()   # stops runAndWait() cleanly

        engine.connect("started-word", _on_word)

        while True:
            text = _tts_queue.get()   # blocks until item available
            if text is None:          # shutdown sentinel
                break

            _stop_requested.clear()   # reset for this new utterance
            try:
                if not _stop_requested.is_set():
                    engine.say(text)
                    engine.runAndWait()
            except Exception as e:
                print(f"[TTS] pyttsx3 speak error: {e}")
            finally:
                _dec_pending()
                _tts_queue.task_done()

    except Exception as e:
        print(f"[TTS] pyttsx3 worker failed to start: {e}")


def _ensure_worker():
    """Start the pyttsx3 worker thread once."""
    global _tts_worker_started
    if not _tts_worker_started:
        with _tts_lock:
            if not _tts_worker_started:
                t = threading.Thread(target=_pyttsx3_worker, daemon=True, name="tts-worker")
                t.start()
                _tts_worker_started = True


# ---------------------------------------------------------------------------
# pygame mixer — only used when Piper is available
# ---------------------------------------------------------------------------
_mixer_initialized = False


def _init_mixer():
    global _mixer_initialized
    if not _mixer_initialized:
        try:
            import pygame
            pygame.mixer.init(frequency=22050)
            _mixer_initialized = True
        except Exception as e:
            print(f"[TTS] pygame mixer init failed: {e}")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def speak(text: str, _silent: bool = False):
    """Speak text synchronously (blocks until done or interrupted)."""
    if not text:
        return
    if not _silent:
        print(f"Jarvis: {text}")

    # --- 1. Piper ---
    if PIPER_EXE.exists() and VOICE_MODEL.exists():
        global _current_piper_proc
        _inc_pending()
        try:
            import pygame
            _init_mixer()
            wav_path = str(DATA_DIR / "temp_tts.wav")
            proc = subprocess.Popen(
                [str(PIPER_EXE), "-m", str(VOICE_MODEL), "--output_file", wav_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            _current_piper_proc = proc
            proc.communicate(input=text.encode("utf-8"))
            _current_piper_proc = None

            if os.path.exists(wav_path) and not _stop_requested.is_set():
                pygame.mixer.music.load(wav_path)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    if _stop_requested.is_set():
                        pygame.mixer.music.stop()
                        break
                    pygame.time.Clock().tick(10)
                pygame.mixer.music.unload()

            if os.path.exists(wav_path):
                try:
                    os.remove(wav_path)
                except Exception:
                    pass
        except Exception as e:
            print(f"[TTS] Piper error: {e}")
        finally:
            _dec_pending()
        return

    # --- 2. pyttsx3 (synchronous: enqueue + join) ---
    # Worker calls _dec_pending() when done — do NOT call it here too.
    _inc_pending()
    _ensure_worker()
    _tts_queue.put(text)
    _tts_queue.join()  # blocks until the worker finishes this item


def speak_async(text: str, _silent: bool = True):
    """
    Enqueue text to be spoken without blocking the caller.
    Sentences are spoken in order.
    _silent=True suppresses duplicate console print when streaming already
    displayed the text token-by-token.
    """
    if not text:
        return
    if not _silent:
        print(f"Jarvis: {text}")

    # --- 1. Piper (fire and forget thread — speak() handles pending tracking) ---
    if PIPER_EXE.exists() and VOICE_MODEL.exists():
        threading.Thread(target=speak, args=(text, True), daemon=True).start()
        return

    # --- 2. pyttsx3 queue (non-blocking) ---
    # Worker calls _dec_pending() when done.
    _inc_pending()
    _ensure_worker()
    _tts_queue.put(text)
