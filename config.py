"""Application configuration. Secrets come from environment variables, never from source code."""
import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
ON_VERCEL = bool(os.environ.get("VERCEL"))


class Config:
    # On Vercel the filesystem is read-only except /tmp, so the SQLite file lives there.
    DATABASE = os.environ.get("DATABASE_PATH") or (
        "/tmp/career_expert.db" if ON_VERCEL else os.path.join(BASE_DIR, "database", "career_expert.db"))
    REPORTS_DIR = "/tmp/reports" if ON_VERCEL else os.path.join(BASE_DIR, "reports")
    # Set SECRET_KEY in production. A random key is generated otherwise (sessions reset on restart).
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    # Set ADMIN_PASSWORD in production. If it is missing the admin area stays disabled (no default password).
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = 1024 * 1024
