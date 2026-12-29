"""Prometheus metrics: what we measure, defined in one place.

Prometheus visits GET /metrics every few seconds and reads these numbers ("scraping").
Counters only ever go up; Prometheus works out rates (per second) from how fast they grow.
"""
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

# Every HTTP request: how many, by route and status code -> traffic + error rate
REQUESTS = Counter(
    "http_requests_total",
    "HTTP requests handled",
    ["method", "route", "status"],
)

# How long each request took -> latency percentiles (p50, p95, p99)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Time to handle an HTTP request",
    ["method", "route"],
    # Bucket edges in seconds, dense around our SLO (p99 < 100 ms)
    buckets=(0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 1.0, 2.5),
)

# Every Redis lookup during a redirect -> cache hit ratio, and Redis failures
CACHE_LOOKUPS = Counter(
    "cache_lookups_total",
    "Redis lookups for redirects, by result",
    ["result"],  # hit | negative_hit | miss | error
)


def observe_request(method: str, route: str, status: int, seconds: float) -> None:
    REQUESTS.labels(method=method, route=route, status=str(status)).inc()
    LATENCY.labels(method=method, route=route).observe(seconds)


def render() -> tuple[bytes, str]:
    """The text page Prometheus reads, and its content type."""
    return generate_latest(), CONTENT_TYPE_LATEST