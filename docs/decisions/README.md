# Architecture Decision Records

Significant decisions for this project, recorded with [MADR 4.0](https://adr.github.io/madr/).
One file per decision. Decisions are never deleted: when one changes, its status becomes
"superseded by ADR-NNNN". ADRs 0002–0015 are written retrospectively, keeping the original
decision dates. New decisions (0016+) are added in the same PR as the code they affect.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions-with-madr.md) | Record architecture decisions with MADR | accepted |
| [0002](0002-use-python-and-fastapi.md) | Use Python and FastAPI | accepted |
| [0003](0003-use-postgresql-as-source-of-truth.md) | PostgreSQL as source of truth, pinned to 17 | accepted |
| 0004 | Random 7-char Base62 codes + UNIQUE constraint + retry | planned |
| 0005 | 302 instead of 301 redirects | planned |
| 0006 | New short code for every request, even for the same URL | planned |
| 0007 | Redis cache-aside with 24 h TTL | planned |
| 0008 | Negative caching for 60 s | planned |
| 0009 | Fail open when Redis is unavailable | planned |
| 0010 | Redis as a pure cache: 64 MB, allkeys-lru, no persistence | planned |
| 0011 | Docker Compose; database and Redis never published | planned |
| 0012 | Testing strategy: fakes + real-service integration tests | planned |
| 0013 | CI gate: GitHub Actions + ruleset | planned |
| 0014 | Lock dependencies with pip-tools | planned |
| 0015 | Supply-chain scanning: pip-audit + Dependabot | planned |
| [0016](0016-monitor-with-prometheus-and-grafana.md) | Monitor with Prometheus and Grafana, dashboards as code | accepted |
