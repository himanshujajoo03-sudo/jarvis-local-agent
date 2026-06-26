import sys
import re
import time
import argparse
import threading
import warnings

# Suppress Whisper's 'FP16 not supported on CPU' noise
warnings.filterwarnings("ignore", message="FP16 is not supported on CPU")

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from config import USER_NAME, JARVIS_NAME
from core.router import detect_intent, dispatch
from core.brain import stream_gemma, finish_stream, clear_history
from core.memory import save_memory, recall_memory

console = Console()

# ---------------------------------------------------------------------------
# Pre-warm heavy models in background threads immediately at startup.
# This eliminates cold-start lag on the first user query.
# ---------------------------------------------------------------------------
def _prewarm_memory():
    """Trigger ChromaDB + sentence-transformers embedding model load."""
    try:
        recall_memory("warmup")
    except Exception:
        pass

def _prewarm_whisper():
    """Load Whisper model into RAM so first voice call is instant."""
    try:
        from voice.stt import _get_whisper_model
        _get_whisper_model()
    except Exception:
        pass

threading.Thread(target=_prewarm_memory, daemon=True, name="prewarm-memory").start()
threading.Thread(target=_prewarm_whisper, daemon=True, name="prewarm-whisper").start()

# Sentence boundary pattern — split on . ! ? followed by space/end
_SENTENCE_END = re.compile(r'(?<=[.!?])\s+')


# ---------------------------------------------------------------------------
# Interrupt support
# ---------------------------------------------------------------------------
_interrupt_event = threading.Event()   # set when user interrupts mid-response


def _request_interrupt():
    """
    Called by the interrupt monitor when user speech is detected while Jarvis
    is talking / processing.  Stops TTS immediately and signals the LLM stream
    to abort so the always-on loop can re-listen right away.
    """
    from voice.tts import stop as tts_stop
    _interrupt_event.set()
    tts_stop()
    console.print("\n[bold yellow][ Interrupted — listening... ][/bold yellow]")


def _speak_async(text: str, silent: bool = True):
    """Enqueue text for TTS without blocking. silent=True skips duplicate print."""
    from voice.tts import speak_async
    speak_async(text, _silent=silent)


def _stream_and_speak(prompt: str, use_voice: bool) -> str:
    """
    Stream tokens from the LLM, printing each one immediately.
    When use_voice=True, buffers by sentence and fires TTS for each
    completed sentence — so Jarvis starts speaking after the FIRST sentence,
    not after the entire response.

    Returns the full assembled reply.
    """
    full_reply = ""
    sentence_buf = ""

    # Print opening bracket of a live response line
    console.print(f"[bold green]{JARVIS_NAME}:[/bold green] ", end="")

    for token in stream_gemma(prompt):
        # Abort LLM stream immediately if interrupt was requested
        if _interrupt_event.is_set():
            break

        full_reply += token
        console.print(token, end="", highlight=False)

        if use_voice:
            sentence_buf += token
            sentences = _SENTENCE_END.split(sentence_buf)
            if len(sentences) > 1:
                for s in sentences[:-1]:
                    s = s.strip()
                    if s and not _interrupt_event.is_set():
                        _speak_async(s)
                sentence_buf = sentences[-1]

    # Speak remaining buffer only if not interrupted
    if use_voice and sentence_buf.strip() and not _interrupt_event.is_set():
        _speak_async(sentence_buf.strip())

    console.print()  # newline after streamed output
    if full_reply:
        finish_stream(full_reply)
    return full_reply


def process_input(text: str, use_voice: bool = False):
    # Bail immediately if an interrupt already arrived
    if _interrupt_event.is_set():
        return

    intent = detect_intent(text)

    if intent != "chat":
        console.print(f"[dim]Intent: {intent}[/dim]")
        skill_response = dispatch(intent, text)
        if skill_response:
            console.print(Panel(skill_response, title=JARVIS_NAME, style="cyan"))
            save_memory(text, f"[{intent} skill] {skill_response}")
            if use_voice and not _interrupt_event.is_set():
                _speak_async(skill_response, silent=False)
            return

    if _interrupt_event.is_set():
        return

    # Kick off memory recall in a background thread
    _memory_result = [None]
    def _recall():
        _memory_result[0] = recall_memory(text)
    recall_thread = threading.Thread(target=_recall, daemon=True)
    recall_thread.start()
    recall_thread.join(timeout=0.8)

    if _interrupt_event.is_set():
        return

    contextual_prompt = text
    if _memory_result[0]:
        contextual_prompt = f"Relevant past context:\n{_memory_result[0]}\n\nUser: {text}"

    response = _stream_and_speak(contextual_prompt, use_voice=use_voice)
    if response and not _interrupt_event.is_set():
        threading.Thread(target=save_memory, args=(text, response), daemon=True).start()



def text_loop():
    console.print(Panel(
        f"Hello [bold]{USER_NAME}[/bold], I am [bold cyan]{JARVIS_NAME}[/bold cyan]. "
        f"How can I assist you today?",
        style="bold blue"
    ))
    while True:
        try:
            user_input = Prompt.ask(f"\n[bold magenta]{USER_NAME}[/bold magenta]")
            user_input = user_input.strip()

            if not user_input:
                continue
            if user_input.lower() in ['quit', 'exit']:
                console.print("[yellow]Goodbye![/yellow]")
                break
            if user_input.lower() == 'clear':
                console.print(f"[yellow]{clear_history()}[/yellow]")
                continue

            process_input(user_input, use_voice=False)

        except KeyboardInterrupt:
            console.print("\n[yellow]Goodbye![/yellow]")
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")


def voice_loop():
    from voice.stt import transcribe_audio
    console.print(Panel(
        f"[bold]Voice Mode Active[/bold]\n"
        f"Press [green]Enter[/green] to start speaking.\n"
        f"Jarvis will respond as soon as it has a sentence ready.\n"
        f"Press [yellow]Ctrl+C[/yellow] to quit.",
        title=JARVIS_NAME, style="bold green"
    ))
    while True:
        try:
            input("\nPress Enter to speak...")
            console.print("[dim]Listening... (speak now)[/dim]")
            text = transcribe_audio()
            if text:
                console.print(f"[bold magenta]{USER_NAME}:[/bold magenta] {text}")
                process_input(text, use_voice=True)
            else:
                console.print("[yellow]No speech detected, try again.[/yellow]")
        except KeyboardInterrupt:
            console.print("\n[yellow]Goodbye![/yellow]")
            break
        except EOFError:
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")


# Phrases that put Jarvis back to sleep (return to wake-word mode)
_SLEEP_PHRASES = [
    "go to sleep", "sleep mode", "stop listening",
    "goodbye", "go sleep", "sleep", "stop",
]
# Phrases that quit the program entirely
_QUIT_PHRASES = ["quit", "exit", "shutdown jarvis", "shut down jarvis"]


def always_on_loop() -> bool:
    """
    Phase 2: Always-on listening — entered after 'Hey Jarvis' is detected.

    Continuously listens for speech. Only acts on sentences that begin
    with 'Jarvis' (case-insensitive), stripping that word before dispatching.
    Pauses the microphone while Jarvis is speaking to prevent TTS feedback.

    Returns
    -------
    True  → caller should loop back to Phase 1 (wake-word mode / sleep)
    False → caller should exit the program entirely
    """
    import time
    from voice.stt import transcribe_audio
    from voice.tts import is_speaking

    console.print(Panel(
        f"[bold]Always-On Mode Active[/bold]\n"
        f"Just say [bold cyan]'Jarvis'[/bold cyan] followed by your command anytime.\n"
        f"Say [bold yellow]'Jarvis, stop'[/bold yellow] or [bold yellow]'Jarvis, go to sleep'[/bold yellow] to deactivate.\n"
        f"Press [yellow]Ctrl+C[/yellow] to quit.",
        title=JARVIS_NAME, style="bold green"
    ))

    # First response after wake word
    _speak_async("Yes, I'm here. Just say Jarvis followed by your command.", silent=False)

    while True:
        try:
            from voice.tts import is_speaking
            from voice.stt import transcribe_audio, start_interrupt_monitor

            # ----------------------------------------------------------------
            # Wait for TTS to finish + tiny buffer so mic doesn't capture
            # Jarvis's own voice as input.
            # ----------------------------------------------------------------
            while is_speaking():
                time.sleep(0.05)
            time.sleep(0.12)

            # ----------------------------------------------------------------
            # Fast always-on transcription:
            #   no_speech_timeout=1.2s → loop cycles in ~1.2 s when quiet
            #   (was 5 s before — this is the main speed fix)
            #   has_spoken=False → Whisper is skipped entirely (saves CPU)
            # ----------------------------------------------------------------
            text = transcribe_audio(
                max_duration=8.0,
                startup_delay=0.0,
                no_speech_timeout=1.2,
            )

            if not text:
                continue

            text_stripped = text.strip()
            text_lower    = text_stripped.lower()

            console.print(f"[dim][heard] {text_stripped}[/dim]")

            # ----------------------------------------------------------------
            # Only act on utterances that begin with "Jarvis"
            # ----------------------------------------------------------------
            if not re.match(r'^jarvis[\s,.:!?]', text_lower) and \
               not text_lower.startswith("jarvis"):
                continue

            command = re.sub(
                r'^jarvis[\s,.:!?]*', '', text_stripped, flags=re.IGNORECASE
            ).strip()

            if not command:
                _speak_async("Yes? How can I help?", silent=False)
                continue

            command_lower = command.lower()

            # --- Sleep / deactivate ---
            if any(phrase in command_lower for phrase in _SLEEP_PHRASES):
                _speak_async("Going to sleep. Say Hey Jarvis to wake me up again.", silent=False)
                return True

            # --- Full quit ---
            if any(phrase in command_lower for phrase in _QUIT_PHRASES):
                _speak_async("Goodbye!", silent=False)
                return False

            # --- Normal command ---
            console.print(f"[bold magenta]{USER_NAME}:[/bold magenta] {command}")

            # ----------------------------------------------------------------
            # Start interrupt monitor BEFORE processing so the user can
            # say 'Jarvis' to stop the response mid-stream.
            # The monitor opens its own mic stream only during processing;
            # we join() it before re-opening the STT stream to avoid conflict.
            # ----------------------------------------------------------------
            _interrupt_event.clear()
            interrupt_stop, interrupt_thread = start_interrupt_monitor(_request_interrupt)

            try:
                process_input(command, use_voice=True)
            finally:
                # Always stop the monitor and wait for its mic to close
                interrupt_stop.set()
                interrupt_thread.join(timeout=1.5)

            # ----------------------------------------------------------------
            # If interrupted: drain any leftover TTS, say "Yes?", re-listen
            # ----------------------------------------------------------------
            if _interrupt_event.is_set():
                _interrupt_event.clear()
                time.sleep(0.3)   # let interrupt monitor mic fully close
                _speak_async("Yes?", silent=False)
                # Wait for "Yes?" to finish before we open the mic
                while is_speaking():
                    time.sleep(0.05)
                time.sleep(0.12)
                # Fall through to top of loop → immediate re-listen

        except KeyboardInterrupt:
            return False
        except Exception as e:
            console.print(f"[red]Error in always-on loop: {e}[/red]")


def wake_loop():
    """
    Two-phase voice loop:
      Phase 1 — Wait for 'Hey Jarvis' (wake word, detected ONCE).
      Phase 2 — always_on_loop(): listen continuously for 'Jarvis <command>'.
      Say 'Jarvis, stop' → back to Phase 1.
      Say 'Jarvis, quit' or Ctrl+C → exit.
    """
    from voice.wake_word import listen_for_wake_word

    console.print(Panel(
        "Wake word mode active.\n"
        "Say [bold]'Hey Jarvis'[/bold] to activate.\n"
        "Once active, say [bold cyan]'Jarvis'[/bold cyan] before every command.",
        title=JARVIS_NAME, style="bold cyan"
    ))

    try:
        while True:
            # ------ Phase 1: wait for the wake word (one-shot) ------
            console.print("[dim]Waiting for 'Hey Jarvis'...[/dim]")
            detected = listen_for_wake_word()

            if not detected:
                # KeyboardInterrupt or unrecoverable error
                break

            # Brief acknowledgement before entering always-on mode
            _speak_async("Yes?", silent=False)

            # ------ Phase 2: always-on listening ------
            should_continue = always_on_loop()

            if not should_continue:
                # User said quit / Ctrl+C
                break

            # User said "go to sleep" → loop back to Phase 1
            console.print(Panel(
                "Back to wake word mode.\nSay [bold]'Hey Jarvis'[/bold] to activate.",
                title=JARVIS_NAME, style="bold cyan"
            ))

    except KeyboardInterrupt:
        pass

    console.print("[yellow]Goodbye![/yellow]")


def main():
    parser = argparse.ArgumentParser(description="Jarvis AI Assistant")
    parser.add_argument("--voice", action="store_true", help="Run in push-to-talk voice mode")
    parser.add_argument("--wake", action="store_true", help="Run in always-on wake word mode")
    args = parser.parse_args()

    if args.wake:
        wake_loop()
    elif args.voice:
        voice_loop()
    else:
        text_loop()


if __name__ == "__main__":
    main()
