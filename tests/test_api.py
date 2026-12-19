"""API tests: real HTTP requests to the app, with fake Postgres and fake Redis."""
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError

from app import main


def shorten(client, url="https://example.com/page"):
    return client.post("/shorten", json={"url": url})


# ---------- basics ----------

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_shorten_returns_code_and_short_url(client, fake_db):
    r = shorten(client)
    assert r.status_code == 201
    body = r.json()
    assert len(body["code"]) == 7
    assert body["short_url"].endswith("/" + body["code"])
    assert fake_db.links[body["code"]] == "https://example.com/page"


def test_shorten_rejects_invalid_url(client):
    r = client.post("/shorten", json={"url": "not a url"})
    assert r.status_code == 422  # Pydantic validation error


# ---------- cache-aside ----------

def test_redirect_miss_then_hit(client, fake_db):
    code = shorten(client).json()["code"]

    first = client.get(f"/{code}")
    assert first.status_code == 302
    assert first.headers["location"] == "https://example.com/page"
    assert first.headers["x-cache"] == "MISS"

    second = client.get(f"/{code}")
    assert second.status_code == 302
    assert second.headers["x-cache"] == "HIT"

    assert fake_db.reads == 1  # the second request never touched Postgres


def test_cached_link_has_24h_ttl(client, redis_view):
    code = shorten(client).json()["code"]
    client.get(f"/{code}")
    assert redis_view.get(f"url:{code}") == "https://example.com/page"
    assert 86_000 < redis_view.ttl(f"url:{code}") <= 86_400


def test_unknown_code_is_negative_cached(client, fake_db, redis_view):
    first = client.get("/zzzzzz9")
    assert first.status_code == 404
    assert first.headers["x-cache"] == "MISS"

    second = client.get("/zzzzzz9")
    assert second.status_code == 404
    assert second.headers["x-cache"] == "HIT"

    assert fake_db.reads == 1
    assert redis_view.get("url:zzzzzz9") == "__none__"
    assert 0 < redis_view.ttl("url:zzzzzz9") <= 60


def test_invalid_code_touches_neither_cache_nor_db(client, fake_db, redis_view):
    r = client.get("/bad")
    assert r.status_code == 404
    assert fake_db.reads == 0
    assert redis_view.dbsize() == 0  # nothing written to Redis


# ---------- fail open ----------

def test_redis_down_still_redirects(client, fake_db, fake_redis, monkeypatch):
    code = shorten(client).json()["code"]
    set_calls = []

    async def broken(*args, **kwargs):
        raise RedisConnectionError("simulated outage")

    async def record_set(*args, **kwargs):
        set_calls.append(args)

    monkeypatch.setattr(fake_redis, "get", broken)
    monkeypatch.setattr(fake_redis, "set", record_set)

    r = client.get(f"/{code}")
    assert r.status_code == 302                       # users still get redirected
    assert r.headers["location"] == "https://example.com/page"
    assert r.headers["x-cache"] == "MISS"
    assert set_calls == []                            # GET failed -> SET skipped (no second timeout)


def test_app_starts_when_redis_is_down(fake_db, fake_redis, monkeypatch):
    async def broken(*args, **kwargs):
        raise RedisConnectionError("simulated outage")

    monkeypatch.setattr(fake_redis, "ping", broken)

    with TestClient(main.app) as c:                   # startup must not crash
        assert c.get("/health").status_code == 200


# ---------- short-code collisions ----------

def test_collision_retries_with_a_new_code(client, fake_db, monkeypatch):
    fake_db.links["AAAAAAA"] = "https://taken.example"
    codes = iter(["AAAAAAA", "BBBBBBB"])               # first try collides, second is free
    monkeypatch.setattr(main, "generate_code", lambda: next(codes))

    r = shorten(client)
    assert r.status_code == 201
    assert r.json()["code"] == "BBBBBBB"


def test_gives_up_after_three_collisions(client, fake_db, monkeypatch):
    fake_db.links["AAAAAAA"] = "https://taken.example"
    monkeypatch.setattr(main, "generate_code", lambda: "AAAAAAA")  # always collides

    r = shorten(client)
    assert r.status_code == 503