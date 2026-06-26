import ollama
from config import OLLAMA_MODEL, SYSTEM_PROMPT

_history = []
MAX_TURNS = 20


def _prepare_messages(user_message: str) -> list:
    """Append user turn to history and return full message list."""
    global _history
    _history.append({"role": "user", "content": user_message})
    if len(_history) > MAX_TURNS * 2:
        _history = _history[-(MAX_TURNS * 2):]
    return [{"role": "system", "content": SYSTEM_PROMPT}] + _history


def ask_gemma(user_message: str) -> str:
    """Non-streaming call — returns full reply string. Use for voice/batch."""
    messages = _prepare_messages(user_message)
    try:
        response = ollama.chat(model=OLLAMA_MODEL, messages=messages)
        reply = response.message.content
        _history.append({"role": "assistant", "content": reply})
        return reply
    except Exception as e:
        return f"Error: Gemma failed — {e}"


def stream_gemma(user_message: str):
    """
    Streaming generator — yields text chunks as they arrive from Ollama.
    Caller is responsible for appending the full reply to history via
    ``finish_stream(full_text)`` once done consuming the generator.

    Usage:
        full = ""
        for chunk in stream_gemma(prompt):
            print(chunk, end="", flush=True)
            full += chunk
        finish_stream(full)
    """
    messages = _prepare_messages(user_message)
    try:
        for chunk in ollama.chat(model=OLLAMA_MODEL, messages=messages, stream=True):
            token = chunk.message.content
            if token:
                yield token
    except Exception as e:
        yield f"Error: Gemma failed — {e}"


def finish_stream(full_reply: str):
    """Call after consuming stream_gemma() to persist the assistant turn."""
    global _history
    _history.append({"role": "assistant", "content": full_reply})


def clear_history() -> str:
    global _history
    _history = []
    return "Memory cleared."


def get_history() -> list:
    return _history