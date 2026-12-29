"""Tests for the /metrics endpoint and the numbers behind it.

Metrics are global counters that keep growing across tests, so each test reads a
value BEFORE and AFTER, and checks the difference.
"""
from prometheus_client import REGISTRY
from redis.exceptions import ConnectionError as RedisConnectionError


def value(name, **labels):
    """Current value of one metric sample (0 if it doesn't exist yet)."""
    return REGISTRY.get_sample_value(name, labels) or 0.0


def shorten(client):
    return client.post("/shorten", json={"url": "https://example.com/m"}).json()["code"]


def test_metrics_endpoint_is_served(client):
    r = client.get("/metrics")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    assert "http_requests_total" in r.text


def test_metrics_route_is_not_swallowed_by_code_route(client, fake_db):
    # "metrics" is 7 letters = a valid short code. If /{code} came first,
    # this request would hit Redis/Postgres and return 404.
    client.get("/metrics")
    assert fake_db.reads == 0


def test_redirects_are_counted_by_route_template(client):
    code = shorten(client)
    before = value("http_requests_total", method="GET", route="/{code}", status="302")
    client.get(f"/{code}")
    client.get(f"/{code}")
    after = value("http_requests_total", method="GET", route="/{code}", status="302")
    assert after - before == 2
    # The real code must never become a label value (millions of codes = millions of series)
    assert value("http_requests_total", method="GET", route=f"/{code}", status="302") == 0


def test_latency_is_recorded(client):
    code = shorten(client)
    before = value("http_request_duration_seconds_count", method="GET", route="/{code}")
    client.get(f"/{code}")
    after = value("http_request_duration_seconds_count", method="GET", route="/{code}")
    assert after - before == 1


def test_cache_hit_and_miss_are_counted(client):
    code = shorten(client)
    miss0, hit0 = value("cache_lookups_total", result="miss"), value("cache_lookups_total", result="hit")
    client.get(f"/{code}")   # first click: miss
    client.get(f"/{code}")   # second click: hit
    assert value("cache_lookups_total", result="miss") - miss0 == 1
    assert value("cache_lookups_total", result="hit") - hit0 == 1


def test_negative_hit_is_counted(client):
    before = value("cache_lookups_total", result="negative_hit")
    client.get("/zzzzzz8")   # miss -> caches "__none__"
    client.get("/zzzzzz8")   # negative hit
    assert value("cache_lookups_total", result="negative_hit") - before == 1


def test_redis_errors_are_counted(client, fake_redis, monkeypatch):
    code = shorten(client)

    async def broken(*args, **kwargs):
        raise RedisConnectionError("simulated outage")

    monkeypatch.setattr(fake_redis, "get", broken)
    before = value("cache_lookups_total", result="error")
    assert client.get(f"/{code}").status_code == 302   # still fails open
    assert value("cache_lookups_total", result="error") - before == 1


def test_unknown_paths_share_one_label(client):
    before = value("http_requests_total", method="GET", route="unmatched", status="404")
    client.get("/a/b/c")
    client.get("/x/y")
    assert value("http_requests_total", method="GET", route="unmatched", status="404") - before == 2