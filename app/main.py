import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, HttpUrl

from app import cache, db, metrics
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


app = FastAPI(title="URL Shortener", version="0.4.0", lifespan=lifespan)


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    """Time every request and count it by route and status code."""
    start = time.perf_counter()
    status = 500  # if the handler crashes, it still gets counted as an error
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        # Label with the route TEMPLATE ("/{code}"), never the real path ("/abc1234"):
        # one label value per real code would create millions of time series.
        route = request.scope.get("route")
        route_label = route.path if route else "unmatched"
        metrics.observe_request(request.method, route_label, status, time.perf_counter() - start)


class ShortenRequest(BaseModel):
    url: HttpUrl  # Pydantic rejects anything that isn't a valid http(s) URL -> 422


class ShortenResponse(BaseModel):
    code: str
    short_url: str


@app.get("/health")
def health() -> dict:
    """Liveness check used by Docker and, later, the load balancer."""
    return {"status": "ok"}


# Must be registered BEFORE "/{code}": "metrics" is 7 letters, i.e. a valid short code,
# so if "/{code}" came first it would swallow this route.
@app.get("/metrics", include_in_schema=False)
def metrics_endpoint() -> Response:
    """The page Prometheus scrapes."""
    body, content_type = metrics.render()
    return Response(content=body, media_type=content_type)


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
        metrics.CACHE_LOOKUPS.labels(result="negative_hit").inc()
        raise HTTPException(status_code=404, detail="Not found", headers={"X-Cache": "HIT"})
    if isinstance(cached, str):  # hit
        metrics.CACHE_LOOKUPS.labels(result="hit").inc()
        return RedirectResponse(url=cached, status_code=302, headers={"X-Cache": "HIT"})

    # 2) Miss (or Redis down): Postgres is the source of truth
    redis_ok = cached is not cache.UNAVAILABLE  # if GET just failed, don't wait on a SET as well
    metrics.CACHE_LOOKUPS.labels(result="miss" if redis_ok else "error").inc()
    long_url = await db.get_long_url(code)
    if long_url is None:
        if redis_ok:
            await cache.set_not_found(code)  # TTL 60 s: stops floods of random codes hitting Postgres
        raise HTTPException(status_code=404, detail="Not found", headers={"X-Cache": "MISS"})

    # 3) Fill the cache for next time (TTL 24 h), then redirect
    if redis_ok:
        await cache.set_url(code, long_url)
    return RedirectResponse(url=long_url, status_code=302, headers={"X-Cache": "MISS"})  # 302: every click reaches us