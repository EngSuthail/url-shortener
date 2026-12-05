from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, HttpUrl

from app import db
from app.codes import generate_code, is_valid_code
from app.config import BASE_URL

MAX_CODE_ATTEMPTS = 3


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: open the DB pool (fail fast if Postgres is unreachable)
    await db.pool.open(wait=True, timeout=30)
    yield
    # Shutdown: close connections cleanly
    await db.pool.close()


app = FastAPI(title="URL Shortener", version="0.2.0", lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: HttpUrl  # Pydantic rejects anything that isn't a valid http(s) URL -> 422


class ShortenResponse(BaseModel):
    code: str
    short_url: str


@app.get("/health")
def health() -> dict:
    """Liveness check used by Docker and, later, the load balancer."""
    return {"status": "ok"}


@app.post("/shorten", status_code=201, response_model=ShortenResponse)
async def shorten(req: ShortenRequest) -> ShortenResponse:
    for _ in range(MAX_CODE_ATTEMPTS):
        code = generate_code()
        try:
            await db.insert_link(code, str(req.url))
            return ShortenResponse(code=code, short_url=f"{BASE_URL}/{code}")
        except UniqueViolation:
            continue  # code already taken (very rare) -> try a new one
    raise HTTPException(status_code=503, detail="Could not allocate a short code")


@app.get("/{code}")
async def redirect(code: str) -> RedirectResponse:
    if not is_valid_code(code):
        raise HTTPException(status_code=404, detail="Not found")
    long_url = await db.get_long_url(code)
    if long_url is None:
        raise HTTPException(status_code=404, detail="Not found")
    return RedirectResponse(url=long_url, status_code=302)  # 302: every click reaches us