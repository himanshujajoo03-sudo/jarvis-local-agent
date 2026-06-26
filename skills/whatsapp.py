import re
import pywhatkit

CONTACTS = {
    # Add your contacts here: "name": "+91XXXXXXXXXX"
    "himanshu": "+91XXXXXXXXXX"
}

def run(command: str) -> str:
    command_lower = command.lower()

    target_contact = None
    target_number = None

    for name, number in CONTACTS.items():
        if name in command_lower:
            target_contact = name
            target_number = number
            break

    if not target_number:
        return f"No matching contact found in: {', '.join(CONTACTS.keys())}"

    # Extract message body from the original (case-preserved) command.
    # Priority 1: text after "saying" — e.g. "send message to Utkarsha saying Hello!"
    message = "Hello from Jarvis!"
    if "saying" in command_lower:
        idx = command_lower.index("saying") + len("saying")
        extracted = command[idx:].strip()
        if extracted:
            message = extracted
    else:
        # Priority 2: text after "to <contact_name>" — e.g. "send message to Utkarsha hello there"
        if target_contact:
            pattern = re.compile(re.escape(target_contact), re.IGNORECASE)
            after_name = pattern.split(command, maxsplit=1)
            if len(after_name) > 1:
                tail = after_name[-1].strip()
                # Strip leading filler words
                tail = re.sub(r'^[,:\s]+', '', tail).strip()
                if tail:
                    message = tail

    try:
        # Opens WhatsApp Web and sends the message instantly
        pywhatkit.sendwhatmsg_instantly(
            phone_no=target_number,
            message=message,
            wait_time=15,
            tab_close=True,
            close_time=3
        )
        return f"WhatsApp message sent to {target_contact}: '{message}'"
    except Exception as e:
        return f"WhatsApp error: {e}"
