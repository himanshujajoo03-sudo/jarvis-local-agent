"""
calendar.py — Jarvis Calendar Skill (stub)

Currently routes calendar/schedule intent to a helpful message.
A full implementation would integrate with Google Calendar API
using the google-api-python-client package already in requirements.txt.
"""

def run(command: str) -> str:
    """Stub for calendar skill. Returns guidance until full implementation."""
    cmd_lower = command.lower()

    if "schedule" in cmd_lower or "appointment" in cmd_lower or "meeting" in cmd_lower:
        return (
            "Calendar integration is not yet configured. "
            "To enable it, set up Google Calendar API credentials "
            "and place your credentials.json in the jarvis/data/ folder."
        )

    if "calendar" in cmd_lower:
        return (
            "I can see you want to check the calendar. "
            "Calendar integration is coming soon! "
            "For now, try asking me to open your browser to calendar.google.com."
        )

    return (
        "Calendar skill is not yet fully implemented. "
        "You can say: 'open calendar' to launch Google Calendar in your browser."
    )
