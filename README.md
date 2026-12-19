# url-shortener

[![CI](https://github.com/EngSuthail/url-shortener/actions/workflows/ci.yml/badge.svg)](https://github.com/EngSuthail/url-shortener/actions/workflows/ci.yml)

A small URL shortener built and run as a **Site Reliability Engineering (SRE) / DevOps practice project**.

The app itself is simple on purpose. The focus is on how it is **built, shipped, monitored, load-tested and recovered when it fails**: the work an SRE does every day.

> 🚧 **Status:** in progress. See the [roadmap](#roadmap) and [issues](../../issues) for what's done and what's next.

---

## What it does

- `POST /shorten` takes a long URL and returns a short code
- `GET /{code}` redirects to the original URL
- `GET /health` returns whether the service is up
- `GET /metrics` exposes metrics for Prometheus

## Architecture (planned)

```
            ┌──────────────┐
 Client ───►│  FastAPI app │──── cache-aside ───► Redis   (hot redirects)
            │   (Docker)   │
            └──────┬───────┘
                   │
                   ▼
               PostgreSQL     (source of truth for links)

 Prometheus ──scrapes /metrics──► Grafana dashboard + alert rule
 GitHub Actions ──test → build → deploy──► AWS EC2 (Docker Compose)
```

**Why this shape:** a URL shortener is **read-heavy** (roughly 100 redirects for every new link), so a Redis cache in front of Postgres serves most redirects from memory. The service is stateless, so more copies can be added behind a load balancer later.

## Tech stack

| Area | Tool |
|---|---|
| App | Python, FastAPI |
| Data | PostgreSQL, Redis |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions |
| Monitoring | Prometheus, Grafana |
| Load testing | k6 |
| Hosting | AWS EC2 |

## Reliability goals (SLOs)

Measured over a rolling 30-day window:

| SLO | Target |
|---|---|
| Redirect success rate | 99.9% of redirects return successfully |
| Redirect latency | p99 under 100 ms |

## Roadmap

- [ ] **Phase A: App:** skeleton + `/health`, shorten/redirect with Postgres, Redis cache, tests
- [ ] **Phase B: CI/CD:** tests run on every pull request
- [ ] **Phase C: Monitoring:** `/metrics`, Prometheus + Grafana dashboard, SLOs, alert rule
- [ ] **Phase D: Deploy & prove it:** live on AWS, load test with vs without cache, incident drill + postmortem

## Results

_Filled in as the project progresses._

| Measurement | Without cache | With cache |
|---|---|---|
| Requests/sec | TBD | TBD |
| p50 latency | TBD | TBD |
| p99 latency | TBD | TBD |

- Live demo: TBD
- Grafana dashboard screenshot: TBD
- Incident postmortem: TBD

## Run locally

_Instructions added once Phase A is complete._

## How this project is worked on

Every change follows a lightweight team workflow: **issue → branch → pull request → CI checks → merge**. Failure drills are tracked as issues labelled `incident`, each with a blameless postmortem.