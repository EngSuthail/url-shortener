"""Integration tests: the REAL app code against a REAL Postgres and a REAL Redis.

These catch what the fake-based tests can't: wrong SQL, schema problems,
real Redis behaviour, and the env-var config glue.

They need running Postgres + Redis, so they're skipped by default.
CI starts both as service containers and runs:  pytest -m integration
"""
import os

import psycopg
import pytest
import redis
from fastapi.testclient import TestClient
from psycopg.errors import UniqueViolation

from app.main import app

pytestmark = pytest.mark.integration  # every test in this file is an integration test

DATABASE_URL = os.environ.get("DATABASE_URL", "")
REDIS_URL = os.environ.get("REDIS_URL", "")


@pytest.fixture(scope="module")
def client():
    # scope="module": ONE app startup for the whole file, like a real running server
    # (the real DB pool can't be reopened once closed, so we don't restart it per test)
    with TestClient(app, follow_redirects=False) as c:
        yield c


@pytest.fixture(scope="module")
def pg():
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        yield conn


@pytest.fixture(scope="module")
def r():
    return redis.Redis.from_url(REDIS_URL, decode_responses=True)


def test_shorten_writes_a_real_row(client, pg):
    code = client.post("/shorten", json={"url": "https://example.com/real"}).json()["code"]
    row = pg.execute("SELECT long_url FROM links WHERE code = %s", (code,)).fetchone()
    assert row == ("https://example.com/real",)  # the INSERT in db.py really worked


def test_redirect_through_real_postgres_and_redis(client, r):
    code = client.post("/shorten", json={"url": "https://example.com/flow"}).json()["code"]

    first = client.get(f"/{code}")
    assert first.status_code == 302
    assert first.headers["x-cache"] == "MISS"  # came from the real SELECT in db.py

    assert r.get(f"url:{code}") == "https://example.com/flow"  # really stored in Redis
    assert 86_000 < r.ttl(f"url:{code}") <= 86_400

    second = client.get(f"/{code}")
    assert second.headers["x-cache"] == "HIT"
    assert second.headers["location"] == "https://example.com/flow"


def test_unknown_code_negative_cached_in_real_redis(client, r):
    assert client.get("/Zz9Zz9Z").status_code == 404
    assert r.get("url:Zz9Zz9Z") == "__none__"
    assert 0 < r.ttl("url:Zz9Zz9Z") <= 60


def test_unique_constraint_really_rejects_duplicates(pg):
    # The fake DB only *pretends* to raise this; here the real schema must do it.
    pg.execute("DELETE FROM links WHERE code = 'DupDup1'")  # so the test can be re-run
    pg.execute("INSERT INTO links (code, long_url) VALUES ('DupDup1', 'https://a.example')")
    with pytest.raises(UniqueViolation):
        pg.execute("INSERT INTO links (code, long_url) VALUES ('DupDup1', 'https://b.example')")