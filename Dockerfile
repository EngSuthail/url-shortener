FROM python:3.12-slim

# Don't write .pyc files; send logs straight to the terminal
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /code

# 1) Dependencies first: this layer is cached until requirements.txt changes.
#    The cache mount keeps pip's downloads on the build machine between builds, so a
#    rebuild only downloads packages that changed (saves data); it is not in the image.
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# 2) Then the app code (changes often)
COPY app ./app

# Run as a normal user, not root
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# Docker calls /health every 10s; 3 failures in a row => "unhealthy"
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]