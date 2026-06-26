# GitHub Setup and Commit Guide for Jarvis

This guide will walk you through the steps to set up Git, link it to GitHub, and commit your entire Jarvis project.

## Prerequisites
1. **Install Git**: If you haven't already, download and install Git for Windows from [git-scm.com](https://git-scm.com/).
2. **GitHub Account**: Create an account at [github.com](https://github.com/) if you don't have one.

## Step 1: Initialize Git in your project
Open your terminal (Command Prompt or PowerShell) and navigate to your Jarvis project folder.

```bash
cd "c:\Users\user\OneDrive\Desktop\claude jarvis\jarvis"
```

Initialize an empty Git repository:
```bash
git init
```

## Step 2: Add files to Git
Add all the files in your project directory to the staging area:
```bash
git add .
```

> **Note:** Ensure your `.gitignore` file is properly set up to exclude the `venv/` folder, `__pycache__/`, and especially your `.env` file so you don't accidentally upload your sensitive API keys or large virtual environments to GitHub.

## Step 3: Create your first commit
Commit the files with a descriptive message:
```bash
git commit -m "Initial commit: Jarvis project setup with voice and STT improvements"
```

## Step 4: Create a repository on GitHub
1. Go to [github.com](https://github.com/) and log in.
2. Click the `+` icon in the top right corner and select **New repository**.
3. Name your repository (e.g., `jarvis-ai-assistant`).
4. Choose whether to make it **Public** or **Private**.
5. **Important:** Do *not* check the boxes for adding a README, .gitignore, or license (since you already have your own locally).
6. Click **Create repository**.

## Step 5: Link local repository to GitHub
On the next page, GitHub will provide you with a few commands under the heading **"…or push an existing repository from the command line"**. 

Copy and run those commands in your terminal. They will look exactly like this (replace `YOUR_USERNAME` and the repo name with your actual ones):

```bash
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/jarvis-ai-assistant.git
git push -u origin main
```

## Step 6: Verify
Refresh your GitHub repository page in your browser. You should now see all your code uploaded!

---

## Future Updates
Whenever you make new changes to your project, use these three commands to save and upload them to GitHub:

```bash
# 1. Stage all changes
git add .

# 2. Commit them with a message explaining what changed
git commit -m "Describe the changes you made"

# 3. Upload them to GitHub
git push
```
