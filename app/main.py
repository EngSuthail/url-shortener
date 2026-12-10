from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, HttpUrl

from app import cache, db
from app.codes import generate_code, is_valid_code
from app.config import BASE_URL

MAX_CODE_ATTEMPTS = 3


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: open the DB pool (fail fast if Postgres is unreachable)
    await db.pool.open(wait=True, timeout=30)
    # Redis is optional: if it's down we still start and serve from Postgres (fail open)
    if not await cache.ping():
        cache.log.warning("Redis not reachable at startup; serving redirects from Postgres")
    yield
    # Shutdown: close connections cleanly
    await cache.close()
    await db.pool.close()


app = FastAPI(title="URL Shortener", version="0.3.0", lifespan=lifespan)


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
    # Reject junk before touching Redis or Postgres (also keeps junk keys out of the cache)
    if not is_valid_code(code):
        raise HTTPException(status_code=404, detail="Not found")

    # 1) Cache-aside: ask Redis first
    cached = await cache.get_url(code)
    if cached == cache.NOT_FOUND:  # negative hit: Postgres said "no" within the last 60 s
        raise HTTPException(status_code=404, detail="Not found", headers={"X-Cache": "HIT"})
    if isinstance(cached, str):  # hit
        return RedirectResponse(url=cached, status_code=302, headers={"X-Cache": "HIT"})

    # 2) Miss (or Redis down): Postgres is the source of truth
    redis_ok = cached is not cache.UNAVAILABLE  # if GET just failed, don't wait on a SET as well
    long_url = await db.get_long_url(code)
    if long_url is None:
        if redis_ok:
            await cache.set_not_found(code)  # TTL 60 s: stops floods of random codes hitting Postgres
        raise HTTPException(status_code=404, detail="Not found", headers={"X-Cache": "MISS"})

    # 3) Fill the cache for next time (TTL 24 h), then redirect
    if redis_ok:
        await cache.set_url(code, long_url)
    return RedirectResponse(url=long_url, status_code=302, headers={"X-Cache": "MISS"})  # 302: every click reaches us