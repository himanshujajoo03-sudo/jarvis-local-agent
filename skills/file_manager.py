import os
import re
import subprocess
from pathlib import Path

USER_HOME = Path.home()

# Known folders mapping (keyword -> path)
KNOWN_FOLDERS = {
    "desktop":   USER_HOME / "Desktop",
    "documents": USER_HOME / "Documents",
    "downloads": USER_HOME / "Downloads",
    "pictures":  USER_HOME / "Pictures",
    "music":     USER_HOME / "Music",
    "videos":    USER_HOME / "Videos",
}

# Folders we allow file search inside
SEARCH_DIRS = list(KNOWN_FOLDERS.values())


def _open_path(path: Path) -> str:
    """Open any file or folder on Windows using os.startfile."""
    try:
        os.startfile(str(path))
        return f"Done! I've opened {path.name} for you."
    except Exception as e:
        return f"Hmm, I couldn't open '{path}': {e}"


def open_folder(cmd: str) -> str:
    """Open a known folder by name — handles casual phrases like 'show me my downloads'."""
    cmd_lower = cmd.lower()
    for keyword, folder_path in KNOWN_FOLDERS.items():
        if keyword in cmd_lower:
            if folder_path.exists():
                return _open_path(folder_path)
            else:
                return f"The {keyword} folder doesn't seem to exist at '{folder_path}'. That's unusual!"
    return "Which folder would you like me to open? I know: Desktop, Documents, Downloads, Pictures, Music, or Videos."



def open_file(cmd: str) -> str:
    """Search SEARCH_DIRS for a file mentioned in the command and open it."""
    cmd_lower = cmd.lower()

    # Strip common filler words to extract the target filename
    noise = r"\b(open|file|the|a|please|jarvis|for me|and|in|on|from)\b"
    cleaned = re.sub(noise, "", cmd_lower).strip()
    # Use remaining words as search terms
    search_terms = [w for w in cleaned.split() if len(w) > 1]

    if not search_terms:
        return "Please specify a filename to open."

    matches = []
    for directory in SEARCH_DIRS:
        if not directory.exists():
            continue
        try:
            for item in directory.iterdir():
                item_lower = item.name.lower()
                # Match if ANY search term appears in the filename
                if any(term in item_lower for term in search_terms):
                    matches.append(item)
        except PermissionError:
            continue

    if not matches:
        return f"No file matching '{' '.join(search_terms)}' found in Desktop, Documents, or Downloads."
    if len(matches) == 1:
        return _open_path(matches[0])
    # Multiple matches — open the best one (shortest name = most specific)
    best = min(matches, key=lambda p: len(p.name))
    return _open_path(best)


def list_files(cmd: str) -> str:
    """List files inside a known folder."""
    cmd_lower = cmd.lower()
    target = None
    for keyword, folder_path in KNOWN_FOLDERS.items():
        if keyword in cmd_lower:
            target = folder_path
            break
    if not target:
        # Default to Desktop
        target = KNOWN_FOLDERS["desktop"]

    if not target.exists():
        return f"Folder '{target}' does not exist."

    try:
        items = sorted(target.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        if not items:
            return f"'{target.name}' is empty."
        names = [f"[DIR] {p.name}" if p.is_dir() else p.name for p in items[:40]]
        return f"Contents of {target.name} ({len(items)} items):\n" + "\n".join(names)
    except PermissionError:
        return f"Permission denied to read '{target}'."


def create_file(cmd: str) -> str:
    """Create a text file in a known folder."""
    cmd_lower = cmd.lower()
    target = None
    for keyword, folder_path in KNOWN_FOLDERS.items():
        if keyword in cmd_lower:
            target = folder_path
            break
    if not target:
        target = KNOWN_FOLDERS["desktop"]

    # Extract filename: word after "create" or "make" or "new"
    match = re.search(r"\b(?:create|make|new)\s+(?:file\s+)?([^\s]+)", cmd_lower)
    if not match:
        return "Specify a filename. Example: 'create notes.txt on desktop'."

    filename = match.group(1)
    if "." not in filename:
        filename += ".txt"

    path = target / filename
    try:
        path.write_text("Created by Jarvis.\n", encoding="utf-8")
        return f"Created '{filename}' in {target.name}."
    except Exception as e:
        return f"Could not create file: {e}"


def run(command: str) -> str:
    """Main entry point — route file manager commands."""
    cmd_lower = command.lower()

    # --- List files ---
    if any(w in cmd_lower for w in ["list", "show files", "what's in", "whats in", "contents of"]):
        return list_files(command)

    # --- Create file ---
    if any(w in cmd_lower for w in ["create", "make a file", "new file"]):
        return create_file(command)

    # --- Read file contents ---
    if "read" in cmd_lower:
        return open_file(command)

    # --- Folder open: check if any known folder keyword is in the command ---
    # This handles: "open desktop", "go to my downloads", "show me the pictures folder", etc.
    for keyword in KNOWN_FOLDERS:
        if keyword in cmd_lower:
            return open_folder(command)

    # --- Open a specific file ---
    if "open" in cmd_lower or "launch" in cmd_lower or "folder" in cmd_lower:
        return open_file(command)

    return (
        "I can help with files and folders! Try saying:\n"
        "- 'open downloads' or 'show me my desktop'\n"
        "- 'list files on desktop'\n"
        "- 'open notes.txt'\n"
        "- 'create report.txt in documents'"
    )
