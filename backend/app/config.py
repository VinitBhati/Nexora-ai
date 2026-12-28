"""Application configuration for Nexora AI backend."""
import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Must run before the Config class below, because the class reads its values only once.
# Real environment variables win over the .env file.
load_dotenv(os.path.join(BACKEND_DIR, ".env"))

# These keys were in the public repo, so anyone could use them to fake a login. Never accept them.
PUBLIC_KEYS = {
    "change-me-in-production",
    "change-me-jwt-in-production",
    "nexora-dev-jwt-secret-key-2026-32bytes",
    "nexora-dev-secret-key-2026-enterprise-32b",
}


def _secret_key(name: str) -> str:
    """Return the key from .env, or make a random one and keep it in instance/.

    The key is saved so that people stay logged in after a restart.
    """
    value = os.getenv(name, "").strip()
    if value and value not in PUBLIC_KEYS:
        return value

    path = os.path.join(BACKEND_DIR, "instance", f"{name.lower()}.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        # "x" fails if the file exists, so an existing key is never replaced.
        with open(path, "x", encoding="utf-8") as f:
            f.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


class Config:
    """Base configuration loaded from environment variables."""

    SECRET_KEY = _secret_key("SECRET_KEY")
    JWT_SECRET_KEY = _secret_key("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=12)

    # DEMO ONLY: lets anyone set a new password by typing just the email.
    # Never turn this on for a deployed app. When off, the safe email link is used.
    DEMO_PASSWORD_RESET = os.getenv("DEMO_PASSWORD_RESET", "0") == "1"

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///nexora_dev.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    REDIS_URL = os.getenv("REDIS_URL", "")
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASS = os.getenv("SMTP_PASS", "")

    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER",
        os.path.join(BACKEND_DIR, "instance", "uploads"),
    )
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
