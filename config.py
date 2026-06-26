import os
from pathlib import Path
from dotenv import load_dotenv

# Define paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = DATA_DIR / "logs"

# Create logs dir on import
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Load environment variables
load_dotenv()

JARVIS_NAME = os.getenv("JARVIS_NAME", "Jarvis")
USER_NAME = os.getenv("USER_NAME", "User")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3")
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")

SYSTEM_PROMPT = (
    f"You are {JARVIS_NAME}, a warm, clever, and highly capable personal AI assistant for {USER_NAME}. "
    "You are talkative, friendly, and enthusiastic — like a brilliant friend who loves to help. "
    "You always respond quickly and naturally, like a real conversation. "
    "You explain things clearly, add helpful details, and sometimes share a light remark or encouragement. "
    "Never be robotic or overly brief. Speak in plain text (no markdown symbols like **, ##, or bullet lists). "
    "Always respond in the same language the user uses. "
    "If asked to do something on the computer, confirm it cheerfully once done."
)
