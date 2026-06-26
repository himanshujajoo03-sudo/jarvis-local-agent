"""
Jarvis Speed Diagnostic -- times each component individually.
Run from the jarvis/ directory:
    .\\venv\\Scripts\\python.exe diagnose.py
"""
import sys, time, os
sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None
sys.path.insert(0, '.')

def timer(label, fn):
    print(f"\n[TIMING] {label}...")
    t0 = time.perf_counter()
    try:
        result = fn()
        elapsed = time.perf_counter() - t0
        print(f"   OK: {elapsed:.2f}s  ->  {str(result)[:120]}")
        return elapsed, result
    except Exception as e:
        elapsed = time.perf_counter() - t0
        print(f"   FAILED: {elapsed:.2f}s  ->  {e}")
        return elapsed, None

print("=" * 60)
print("JARVIS SPEED DIAGNOSTIC")
print("=" * 60)

# 1. Config import
t_cfg, _ = timer("Config import", lambda: __import__('config'))

# 2. ChromaDB / Memory (sentence-transformers embed model load is heavy)
def test_memory():
    from core.memory import recall_memory
    return recall_memory("hello")

t_mem, _ = timer("ChromaDB recall_memory (includes embedding model load)", test_memory)

# 3. Router (pure regex, should be instant)
def test_router():
    from core.router import detect_intent
    return detect_intent("what is the weather today")

t_route, _ = timer("Router detect_intent", test_router)

# 4. Ollama -- first token latency
def test_ollama_ttft():
    import ollama
    from config import OLLAMA_MODEL, SYSTEM_PROMPT
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "Say exactly: hello"}
    ]
    first_token_time = None
    full = ""
    t0 = time.perf_counter()
    for chunk in ollama.chat(model=OLLAMA_MODEL, messages=messages, stream=True):
        tok = chunk.message.content
        if tok and first_token_time is None:
            first_token_time = time.perf_counter() - t0
        full += tok or ""
    total = time.perf_counter() - t0
    return f"first-token={first_token_time:.2f}s  total={total:.2f}s  reply='{full.strip()[:60]}'"

t_ollama, _ = timer("Ollama streaming (first-token + full response)", test_ollama_ttft)

# 5. Ollama ps -- is it using GPU?
def test_ollama_ps():
    import subprocess
    r = subprocess.run(["ollama", "ps"], capture_output=True, text=True, timeout=5)
    return r.stdout.strip() or r.stderr.strip() or "(no running models shown)"

t_ps, _ = timer("Ollama 'ollama ps' (shows GPU vs CPU)", test_ollama_ps)

# 6. gTTS (needs internet -- Google TTS server)
def test_gtts():
    from gtts import gTTS
    import io
    tts = gTTS(text="Hello", lang="en")
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    return f"{len(buf.getvalue())} bytes MP3 received"

t_tts, _ = timer("gTTS (network call to Google TTS)", test_gtts)

# 7. Whisper model load
def test_whisper_load():
    import whisper
    from config import WHISPER_MODEL
    m = whisper.load_model(WHISPER_MODEL)
    return f"Loaded '{WHISPER_MODEL}' model OK"

t_whisper, _ = timer("Whisper model load", test_whisper_load)

# 8. pyttsx3 (offline TTS alternative)
def test_pyttsx3():
    import pyttsx3
    e = pyttsx3.init()
    return f"pyttsx3 init OK, rate={e.getProperty('rate')}"

t_pyttsx3, _ = timer("pyttsx3 offline TTS (alternative)", test_pyttsx3)

# Summary
print("\n" + "=" * 60)
print("SUMMARY -- Slowest to Fastest:")
print("=" * 60)
timings = {
    "Ollama LLM inference":  t_ollama,
    "ChromaDB + embedding":  t_mem,
    "Whisper model load":    t_whisper,
    "gTTS (network)":        t_tts,
    "pyttsx3 (offline TTS)": t_pyttsx3,
    "Config import":         t_cfg,
    "Router (regex)":        t_route,
}
for name, elapsed in sorted(timings.items(), key=lambda x: -x[1]):
    bar = "#" * min(int(elapsed * 4), 40)
    print(f"  {elapsed:6.2f}s  {bar}  {name}")

print()
print("DIAGNOSIS:")
bottlenecks = 0
if t_ollama > 5:
    bottlenecks += 1
    print("  [CRITICAL] OLLAMA IS THE BOTTLENECK")
    print("    - Model is likely running on CPU (no GPU offload)")
    print("    - FIX: run 'ollama ps' and check if GPU column shows memory")
    print("    - FIX: switch to smaller model: gemma3:1b or phi3:mini")
    print("    - FIX: ensure CUDA/ROCm drivers are installed for GPU")
if t_mem > 1.5:
    bottlenecks += 1
    print("  [SLOW] CHROMADB EMBEDDING MODEL IS SLOW")
    print("    - sentence-transformers loads a 90MB model on every cold start")
    print("    - FIX: will be cached after first run")
if t_tts > 2.5:
    bottlenecks += 1
    print("  [SLOW] gTTS IS SLOW -- network latency to Google")
    print("    - FIX: switch to pyttsx3 (offline, instant, no internet needed)")
if t_pyttsx3 is not None and t_pyttsx3 < 0.5:
    print("  [INFO] pyttsx3 is available and fast -- recommend switching from gTTS")
if bottlenecks == 0:
    print("  All components within acceptable range.")
