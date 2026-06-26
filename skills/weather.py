import requests
import re

def run(command: str) -> str:
    city = "Amravati"
    
    # Try to extract a city name from the command
    match = re.search(r'(?:in|for|at)\s+([a-zA-Z\s]+)', command.lower())
    if match:
        extracted = match.group(1).strip()
        if extracted:
            city = extracted.replace(' ', '+')
            
    try:
        response = requests.get(f"https://wttr.in/{city}?format=3", timeout=10)
        if response.status_code == 200:
            return response.text.strip()
        else:
            return f"Failed to get weather. Status code: {response.status_code}"
    except Exception as e:
        return f"Weather service error: {e}"
