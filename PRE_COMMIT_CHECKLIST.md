# Pre-Commit Security & Best Practices Checklist

Before you push your Jarvis AI assistant to GitHub (especially if you are making the repository public), please review this checklist. AI projects often handle sensitive data, API keys, and personal databases, so it's critical to secure them properly.

## 1. Security Threats & Risks to Avoid
- **Hardcoded Secrets:** **NEVER** write API keys, passwords, or tokens directly into your `.py` files. Always read them from environment variables (e.g., `os.getenv("MY_API_KEY")`).
- **Accidental `.env` Commits:** We have already added `.env` to your `.gitignore`, but double-check that you never run `git add -f .env`. If you accidentally commit an `.env` file containing real API keys, the keys will be permanently visible in the Git history, even if you delete the file later.
- **Personal Conversation Data:** Your `chroma_db/` folder contains your personal memory and conversation history with Jarvis. We've set it to be ignored, which is crucial so your personal conversations are not made public.
- **Local AI Models:** Folders like `data/piper/` or `data/voices/` contain large, heavy binaries. Committing these will bloat your repository and might violate GitHub's file size limits.

## 2. Standard Best Practices
- **Provide a `.env.example` file:** Create a dummy file named `.env.example` that shows what variables are needed without exposing your real ones. 
  *Example:*
  ```
  JARVIS_NAME=Jarvis
  USER_NAME=YourName
  OLLAMA_MODEL=gemma3
  ```
- **Update `requirements.txt`:** Ensure your `requirements.txt` is up-to-date so others (or you on another machine) can easily install dependencies. You can update it by running:
  ```bash
  pip freeze > requirements.txt
  ```
- **Clean Up Code:** Remove any unnecessary `print()` statements, especially those that might output sensitive information, file paths, or system details.
- **README Documentation:** Ensure your `README.md` clearly explains what the project does, what prerequisites are needed (like installing Ollama or Piper), and how to run it.

## 3. What to do if you make a mistake?
If you ever accidentally commit an API key or your `.env` file to GitHub:
1. **Immediately revoke the key** from the service provider's dashboard (e.g., OpenAI, Groq, etc.).
2. **Do not just delete the file and commit again.** The key will still exist in the repository's commit history and can be found by bots that scrape GitHub for leaked keys. Revoking the key immediately is the only 100% safe option.

## 4. Final Review
Before running `git commit`, it is a good habit to run:
```bash
git status
```
Look at the list of files under "Changes to be committed". If you see `.env`, `chroma_db/`, or any other sensitive files in that list, **stop**, remove them using `git reset HEAD <file>`, and fix your `.gitignore`.
