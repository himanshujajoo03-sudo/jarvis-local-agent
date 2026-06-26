# Jarvis AI Assistant 🤖

A local, fully-offline personal AI assistant powered by [Ollama](https://ollama.com/) (Gemma LLM), OpenAI Whisper (speech-to-text), and Piper/pyttsx3 (text-to-speech). Jarvis runs entirely on your machine — no cloud API keys required.

---

## ✨ Features

- 💬 **Text mode** — type commands in the terminal
- 🎙️ **Push-to-talk voice mode** — press Enter, speak, get a response
- 🔊 **Always-on wake word mode** — say "Hey Jarvis" to activate
- 🧠 **Long-term memory** — ChromaDB vector database remembers your conversations
- 🔀 **Intent routing** — automatically dispatches to the right skill
- ⚡ **Streaming responses** — see tokens appear in real-time, TTS begins after the first sentence

### Built-in Skills

| Skill | Example |
|---|---|
| General Chat | "What is the capital of France?" |
| Web Search | "Search for Python tutorials" |
| Weather | "What's the weather in London?" |
| System Control | "Take a screenshot", "Volume up", "Open Chrome" |
| File Manager | "List files in Downloads", "Read report.txt" |
| WhatsApp | "Send a WhatsApp message to [contact] saying hello" |
| Google Calendar | "What's on my calendar today?" |

---

## 🏗️ Prerequisites

### 1. Python 3.10+

```bash
python --version
```

### 2. Ollama

Install from [ollama.com](https://ollama.com/) and pull your model:

```bash
# Fast (1B parameters, ~800 MB RAM)
ollama pull gemma3:1b

# Better quality (4B parameters, ~3 GB RAM)
ollama pull gemma3:4b
```

Keep Ollama running in the background before starting Jarvis.

### 3. (Optional) Piper TTS — for best voice quality

Download [Piper](https://github.com/rhasspy/piper/releases) and an English voice model:

```
data/
├── piper/
│   └── piper.exe         ← Piper binary
└── voices/
    └── en_US-amy-medium.onnx   ← Voice model
```

If Piper is not present, Jarvis automatically falls back to pyttsx3 (offline, built-in Windows voices).

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/jarvis.git
cd jarvis
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your preferences:

```env
JARVIS_NAME=Jarvis
USER_NAME=YourName
OLLAMA_MODEL=gemma3:1b
WHISPER_MODEL=tiny
```

### 5. Run Ollama

```bash
ollama pull gemma3:1b
# Ollama runs as a background service automatically
```

### 6. Start Jarvis

**Text mode (default):**
```bash
python main.py
```

**Push-to-talk voice mode:**
```bash
python main.py --voice
```

**Always-on wake word mode** ("Hey Jarvis"):
```bash
python main.py --wake
```

---

## 🔧 Diagnostics

Run the built-in speed diagnostic to identify bottlenecks:

```bash
python diagnose.py
```

This times each component (Ollama, ChromaDB, Whisper, TTS) and prints a ranked summary with fix suggestions.

---

## 📁 Project Structure

```
jarvis/
├── main.py              # Entry point — text / voice / wake-word loops
├── config.py            # Config loader (reads .env)
├── diagnose.py          # Speed diagnostic tool
├── requirements.txt     # Python dependencies
├── .env.example         # Template for .env configuration
├── core/
│   ├── brain.py         # Ollama LLM wrapper (streaming)
│   ├── memory.py        # ChromaDB long-term memory
│   └── router.py        # Intent detection + skill dispatcher
├── skills/
│   ├── calendar.py      # Google Calendar
│   ├── file_manager.py  # File system operations
│   ├── system_control.py # Volume, screenshots, app launch
│   ├── weather.py       # Weather via wttr.in
│   ├── web_search.py    # DuckDuckGo search
│   └── whatsapp.py      # WhatsApp Web messaging
├── voice/
│   ├── stt.py           # Whisper STT + interrupt monitor
│   ├── tts.py           # Piper + pyttsx3 TTS pipeline
│   └── wake_word.py     # openwakeword "Hey Jarvis" detection
└── data/
    └── logs/            # Runtime logs (empty by default)
```

---

## 🧩 How It Works

```
User Input (text or voice)
        ↓
   Intent Router (regex matching)
        ↓
   ┌────────────┬──────────────────┐
   ↓            ↓                  ↓
Skill Module  Ollama LLM        ChromaDB
(direct)    (with memory        (recall past
             context)           conversations)
   └────────────┴──────────────────┘
                ↓
         Response → TTS (if voice mode)
```

---

## 🔒 Privacy & Security

- **100% local** — Ollama runs models on your hardware
- **No API keys required** for core features (weather uses wttr.in, search uses DuckDuckGo)
- **`.env` is never committed** — personal config stays on your machine
- **ChromaDB is gitignored** — your conversation history stays private

---

## 📦 Dependencies

See [requirements.txt](requirements.txt) for the full list. Key packages:

| Package | Purpose |
|---|---|
| `ollama` | Ollama Python SDK |
| `openai-whisper` | Speech recognition |
| `chromadb` | Vector database for memory |
| `sentence-transformers` | Embeddings for memory recall |
| `openwakeword` | "Hey Jarvis" wake word detection |
| `sounddevice` | Audio recording |
| `pyttsx3` | Offline TTS fallback |
| `rich` | Terminal UI |
| `python-dotenv` | Environment variable loading |

---

## 📝 License

MIT License — see [LICENSE](LICENSE) for details.
