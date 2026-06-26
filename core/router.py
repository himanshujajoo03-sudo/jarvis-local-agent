import re
import importlib

# ---------------------------------------------------------------------------
# INTENT_MAP — ordered dict (Python 3.7+), checked top-to-bottom.
# Put more specific intents BEFORE generic ones to avoid mis-routing.
# ---------------------------------------------------------------------------
INTENT_MAP = {
    # --- File/folder operations — checked FIRST before system_control ---
    # These MUST appear before system_control to avoid "open desktop" → app launch
    "file_manager": [
        # Explicit folder-open phrases (most specific first)
        r"\bopen\s+(the\s+)?(my\s+)?(desktop|documents|downloads|pictures|music|videos)\b",
        r"\bgo\s+to\s+(the\s+)?(my\s+)?(desktop|documents|downloads|pictures|music|videos)\b",
        r"\bshow\s+(me\s+)?(my\s+)?(desktop|documents|downloads|pictures|music|videos)\b",
        r"\btake\s+me\s+to\s+(my\s+)?(desktop|documents|downloads|pictures|music|videos)\b",
        r"\bopen folder\b", r"\bopen desktop\b",
        r"\bopen downloads\b", r"\bopen documents\b",
        r"\bopen pictures\b", r"\bopen music\b", r"\bopen videos\b",
        r"\bshow files\b", r"\blist files\b", r"\blist folder\b",
        r"\bwhat'?s in\b", r"\bcontents of\b",
        r"\bopen file\b", r"\bfind file\b",
        r"\bcreate file\b", r"\bmake a file\b", r"\bnew file\b",
        r"\bread file\b",
        r"\bfolder\b",
    ],

    # --- App launch intents ---
    "system_control": [
        r"\bvolume\b", r"\bmute\b", r"\blouder\b", r"\bquieter\b",
        r"\bscreenshot\b", r"\bscreen capture\b",
        r"\bshutdown\b", r"\brestart\b", r"\breboot\b", r"\bpower off\b", r"\bturn off\b",
        r"\bcpu\b", r"\bram\b", r"\bbattery\b", r"\bdisk usage\b",
        r"\bsystem info\b", r"\bsystem status\b", r"\bpc status\b",
        # App names
        r"\bchrome\b", r"\bfirefox\b", r"\bedge\b", r"\bspotify\b",
        r"\bdiscord\b", r"\btelegram\b", r"\bwhatsapp\b",
        r"\bnotepad\b", r"\bcalculator\b", r"\bcalc\b",
        r"\bvscode\b", r"\bvisual studio\b",
        r"\bpaint\b", r"\bword\b", r"\bexcel\b", r"\bpowerpoint\b",
        r"\btask manager\b", r"\btaskmgr\b",
        r"\bpowershell\b", r"\bterminal\b", r"\bcmd\b",
        r"\blaunch\b", r"\bstart app\b",
        r"\bopen app\b",
        r"\bopen\b",   # generic "open" fallback — catches "open chrome" etc.
    ],

    # --- Weather ---
    "weather": [
        r"\bweather\b", r"\btemperature\b", r"\brain\b",
        r"\bsunny\b", r"\bforecast\b", r"\bclimate\b",
    ],

    # --- Web search ---
    "web_search": [
        r"\bsearch\b", r"\bgoogle\b", r"\blook up\b",
        r"\bfind out\b", r"\bwikipedia\b", r"\bwhat is\b",
    ],

    # --- WhatsApp messaging ---
    "whatsapp": [
        r"\bsend a message\b", r"\bsend message\b",
        r"\bwhatsapp message\b", r"\bmessage to\b",
    ],

    # --- Calendar ---
    "calendar": [
        r"\bcalendar\b", r"\bschedule\b",
        r"\bappointment\b", r"\bmeeting\b",
    ],
}



def detect_intent(message: str) -> str:
    """Detect the intent of the message using ordered regex matching."""
    message_lower = message.lower()
    for intent, patterns in INTENT_MAP.items():
        for pattern in patterns:
            if re.search(pattern, message_lower):
                return intent
    return "chat"


def dispatch(intent: str, message: str):
    """Dispatch the message to the appropriate skill module."""
    if intent == "chat":
        return None
    try:
        skill_module = importlib.import_module(f"skills.{intent}")
        if hasattr(skill_module, "run"):
            return skill_module.run(message)
        return f"Error: Skill '{intent}' has no run() function."
    except ImportError:
        return f"Skill '{intent}' is not yet implemented or could not be loaded."
    except Exception as e:
        return f"Error executing skill '{intent}': {e}"
