import os
import json
import uuid
import time
from pathlib import Path
import chromadb
from config import DATA_DIR, USER_NAME

CHROMA_DIR = DATA_DIR / "chroma_db"
PROFILE_PATH = DATA_DIR / "user_profile.json"

# Initialize ChromaDB client
client = chromadb.PersistentClient(path=str(CHROMA_DIR))

# Create or get a collection for conversation history
try:
    collection = client.get_or_create_collection(name="conversations")
except Exception as e:
    print(f"Failed to initialize ChromaDB collection: {e}")
    collection = None

def save_memory(user: str, assistant: str):
    if not collection:
        return
    
    doc_id = str(uuid.uuid4())
    document = f"User: {user}\nAssistant: {assistant}"
    metadata = {"timestamp": time.time(), "user": USER_NAME}
    
    try:
        collection.add(
            documents=[document],
            metadatas=[metadata],
            ids=[doc_id]
        )
    except Exception as e:
        print(f"Error saving memory: {e}")

def recall_memory(query: str, n: int = 3) -> str:
    """Return relevant past memories as a single string, or empty string if none."""
    if not collection:
        return ""

    try:
        # Guard: ChromaDB raises if n_results > number of stored docs
        count = collection.count()
        if count == 0:
            return ""
        safe_n = min(n, count)
        results = collection.query(
            query_texts=[query],
            n_results=safe_n
        )
        docs = results.get("documents", [[]])[0]
        if docs:
            return "\n---\n".join(docs)  # join list into a single string
    except Exception as e:
        print(f"Error recalling memory: {e}")
    return ""

def load_user_profile():
    if PROFILE_PATH.exists():
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

def save_user_profile(profile: dict):
    PROFILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(PROFILE_PATH, "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=4)
