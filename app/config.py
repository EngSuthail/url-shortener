"""All settings come from environment variables (same image, different environments)."""
import os

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://shortener:shortener@localhost:5432/shortener"
)
BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000").rstrip("/")

# Redis cache (issue #3)
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
CACHE_TTL_SECONDS = int(os.environ.get("CACHE_TTL_SECONDS", 24 * 60 * 60))       # 24 h
NEGATIVE_CACHE_TTL_SECONDS = int(os.environ.get("NEGATIVE_CACHE_TTL_SECONDS", 60))  # 60 s
REDIS_TIMEOUT_SECONDS = float(os.environ.get("REDIS_TIMEOUT_SECONDS", 0.05))      # 50 ms (Redis normally answers in <1 ms)