import os
import re
import time
import subprocess
import psutil
import pyautogui
from pathlib import Path
from config import DATA_DIR

# ---------------------------------------------------------------------------
# App registry: keyword -> Windows shell command
# shell=True is used so "start chrome" works via cmd's start command.
# ---------------------------------------------------------------------------
APP_MAP = {
    "chrome":      "start chrome",
    "google":      "start chrome",
    "firefox":     "start firefox",
    "edge":        "start msedge",
    "notepad":     "notepad",
    "calculator":  "calc",
    "calc":        "calc",
    "vscode":      "code",
    "code":        "code",
    "explorer":    "explorer",
    "files":       "explorer",
    "spotify":     "start spotify",
    "whatsapp":    "start whatsapp",
    "telegram":    "start telegram",
    "discord":     "start discord",
    "word":        "start winword",
    "excel":       "start excel",
    "powerpoint":  "start powerpnt",
    "paint":       "mspaint",
    "cmd":         "start cmd",
    "terminal":    "start cmd",
    "powershell":  'start powershell',
    "task manager":"taskmgr",
    "control":     "control",
    "settings":    "start ms-settings:",
    "camera":      "start microsoft.windows.camera:",
    "clock":       "start ms-clock:",
    "mail":        "start outlookmail:",
    "maps":        "start bingmaps:",
    "weather":     "start bingweather:",
}


def _run_shell(command: str) -> bool:
    """Run a shell command and return True on success."""
    try:
        subprocess.Popen(command, shell=True)
        return True
    except Exception:
        return False


KNOWN_FOLDERS_KEYWORDS = {"desktop", "documents", "downloads", "pictures", "music", "videos"}


def open_app(cmd: str) -> str:
    """Detect which app the user wants and launch it."""
    cmd_lower = cmd.lower()

    # Safety: if it looks like a folder command, redirect to file_manager
    for fk in KNOWN_FOLDERS_KEYWORDS:
        if fk in cmd_lower and not any(app in cmd_lower for app in APP_MAP):
            from skills import file_manager
            return file_manager.run(cmd)

    for keyword, shell_cmd in APP_MAP.items():
        if keyword in cmd_lower:
            if _run_shell(shell_cmd):
                app_name = keyword.title()
                # Give Windows ~0.8 s to finish reassigning audio devices
                # after launching the app (e.g. Chrome grabbing the mic).
                # Without this, the next listen_until_silence() call races
                # against PortAudio re-enumeration and gets silence.
                time.sleep(0.8)
                return f"Sure! Opening {app_name} for you right now."
            else:
                return f"Hmm, I tried to open {keyword} but something went wrong. Is it installed?"

    return (
        "I don't recognize that app. I can open: Chrome, Firefox, Edge, Notepad, "
        "Calculator, VSCode, Explorer, Spotify, WhatsApp, Discord, Word, Excel, "
        "PowerPoint, Paint, Terminal, PowerShell, Settings."
    )


def take_screenshot() -> str:
    """Take a screenshot and save it to the data directory."""
    try:
        screenshot_path = DATA_DIR / "screenshot.png"
        pyautogui.screenshot(str(screenshot_path))
        # Also open it so the user can see it immediately
        os.startfile(str(screenshot_path))
        return f"Screenshot saved and opened: {screenshot_path}"
    except Exception as e:
        return f"Screenshot error: {e}"


def control_volume(cmd: str) -> str:
    """Handle volume up / down / mute commands."""
    cmd_lower = cmd.lower()
    if "up" in cmd_lower or "increase" in cmd_lower or "louder" in cmd_lower:
        pyautogui.press("volumeup", presses=5)
        return "Volume increased."
    if "down" in cmd_lower or "decrease" in cmd_lower or "lower" in cmd_lower or "quiet" in cmd_lower:
        pyautogui.press("volumedown", presses=5)
        return "Volume decreased."
    if "mute" in cmd_lower or "silent" in cmd_lower:
        pyautogui.press("volumemute")
        return "Volume muted / unmuted."
    return "Volume command not clear. Say: 'volume up', 'volume down', or 'mute'."


def get_system_info() -> str:
    """Return CPU, RAM, battery, and disk stats."""
    try:
        cpu     = psutil.cpu_percent(interval=0.5)
        ram     = psutil.virtual_memory().percent
        battery = psutil.sensors_battery()
        disk    = psutil.disk_usage(os.path.abspath("/")).percent

        bat_pct     = f"{battery.percent:.0f}%" if battery else "N/A"
        bat_status  = "Plugged in" if battery and battery.power_plugged else "On battery"

        return (
            f"System Status:\n"
            f"  CPU:     {cpu}%\n"
            f"  RAM:     {ram}%\n"
            f"  Disk:    {disk}%\n"
            f"  Battery: {bat_pct} ({bat_status})"
        )
    except Exception as e:
        return f"Could not read system info: {e}"


def shutdown_or_restart(cmd: str) -> str:
    """Shutdown or restart Windows."""
    cmd_lower = cmd.lower()
    if "restart" in cmd_lower or "reboot" in cmd_lower:
        subprocess.Popen("shutdown /r /t 10", shell=True)
        return "Restarting in 10 seconds. Say 'cancel shutdown' to abort."
    if "shutdown" in cmd_lower or "turn off" in cmd_lower or "power off" in cmd_lower:
        subprocess.Popen("shutdown /s /t 10", shell=True)
        return "Shutting down in 10 seconds. Say 'cancel shutdown' to abort."
    if "cancel" in cmd_lower and "shutdown" in cmd_lower:
        subprocess.Popen("shutdown /a", shell=True)
        return "Shutdown cancelled."
    return "Say 'shutdown', 'restart', or 'cancel shutdown'."


def run(command: str) -> str:
    """Main entry point — route system control commands."""
    cmd_lower = command.lower()

    # Screenshot
    if "screenshot" in cmd_lower or "screen capture" in cmd_lower:
        return take_screenshot()

    # Volume
    if "volume" in cmd_lower or "mute" in cmd_lower or "louder" in cmd_lower or "quieter" in cmd_lower:
        return control_volume(command)

    # System info
    if any(w in cmd_lower for w in ["system info", "cpu", "ram", "battery", "disk usage", "system status", "pc status"]):
        return get_system_info()

    # Shutdown / restart
    if any(w in cmd_lower for w in ["shutdown", "restart", "reboot", "turn off", "power off", "cancel shutdown"]):
        return shutdown_or_restart(command)

    # App launch — "open chrome", "launch spotify", "start notepad", etc.
    if any(w in cmd_lower for w in ["open", "launch", "start", "run"]):
        return open_app(command)

    # Catch-all: if the command contains a known app name, try to open it
    # e.g. user says "whatsapp" or "chrome" without a verb
    for app_keyword in APP_MAP:
        if app_keyword in cmd_lower:
            return open_app(command)

    return (
        "System Control commands:\n"
        "- 'open chrome / notepad / calculator / spotify'\n"
        "- 'volume up / down / mute'\n"
        "- 'take a screenshot'\n"
        "- 'system info'\n"
        "- 'shutdown' / 'restart'"
    )
