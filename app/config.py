"""All settings come from environment variables (same image, different environments)."""
import os

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://shortener:shortener@localhost:5432/shortener"
)
BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000").rstrip("/")