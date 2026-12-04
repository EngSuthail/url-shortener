from fastapi import FastAPI

app = FastAPI(title="URL Shortener", version="0.1.0")


@app.get("/health")
def health() -> dict:
    """Liveness check used by Docker and, later, the load balancer."""
    return {"status": "ok"}