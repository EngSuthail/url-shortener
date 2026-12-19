"""Shared test setup ("fixtures").

These tests need NO Docker, Postgres or Redis:
- Postgres is replaced by a Python dict (FakeDB).
- Redis is replaced by fakeredis, an in-memory copy of Redis that supports GET/SET/TTL,
  so our real app/cache.py code still runs.
"""
import fakeredis
import pytest
from fastapi.testclient import TestClient
from psycopg.errors import UniqueViolation

from app import cache, db
from app.main import app


class FakeDB:
    """Stands in for app/db.py: same two functions, data kept in a dict."""

    def __init__(self):
        self.links: dict[str, str] = {}
        self.reads = 0  # how many times the "database" was asked -> proves cache hits skip it

    async def insert_link(self, code: str, long_url: str) -> None:
        if code in self.links:
            raise UniqueViolation("duplicate code")  # same error the real UNIQUE constraint raises
        self.links[code] = long_url

    async def get_long_url(self, code: str) -> str | None:
        self.reads += 1
        return self.links.get(code)


@pytest.fixture
def fake_db(monkeypatch):
    fake = FakeDB()
    # monkeypatch = swap a real function for a fake one during this test only, then put it back
    monkeypatch.setattr(db, "insert_link", fake.insert_link)
    monkeypatch.setattr(db, "get_long_url", fake.get_long_url)

    async def no_op(*args, **kwargs):
        return None

    monkeypatch.setattr(db.pool, "open", no_op)   # startup must not try to reach real Postgres
    monkeypatch.setattr(db.pool, "close", no_op)
    return fake


@pytest.fixture
def fake_redis(monkeypatch):
    """The async fake Redis client the APP uses (patch it to simulate outages)."""
    server = fakeredis.FakeServer()  # one shared in-memory "Redis server"
    app_client = fakeredis.FakeAsyncRedis(server=server, decode_responses=True)
    monkeypatch.setattr(cache, "client", app_client)
    app_client.test_view = fakeredis.FakeRedis(server=server, decode_responses=True)
    return app_client


@pytest.fixture
def redis_view(fake_redis):
    """A plain (non-async) client on the same fake server, so tests can check
    what the app stored: redis_view.get(...), redis_view.ttl(...)."""
    return fake_redis.test_view


@pytest.fixture
def client(fake_db, fake_redis):
    # follow_redirects=False: we want to SEE the 302, not follow it to example.com
    # "with" runs the app's startup/shutdown (lifespan), like the real server does
    with TestClient(app, follow_redirects=False) as c:
        yield c