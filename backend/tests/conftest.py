"""Runs before all tests, so a developer's own .env can never affect them.

An empty value here wins over .env: no real AI calls and no real emails.
"""
import os

for name in ("GROQ_API_KEY", "GEMINI_API_KEY", "SMTP_HOST", "DEMO_PASSWORD_RESET"):
    os.environ[name] = ""
os.environ["SECRET_KEY"] = "only-for-tests-" + "s" * 32
os.environ["JWT_SECRET_KEY"] = "only-for-tests-" + "j" * 32
