---
status: accepted
date: 2026-12-02
decision-makers: Suthail (EngSuthail)
consulted: Claude (AI pair programmer)
---

# Use Python and FastAPI for the service

## Context and Problem Statement

The URL shortener is a portfolio project for SRE/DevOps roles, to be built and deployed
in about 6–8 weeks alongside university work. The goal is real operational experience
(Docker, CI/CD, metrics, SLOs, load testing, incident drills), not mastering a language.

Which language and web framework should the service use?

## Decision Drivers

* Speed of development within a tight timeline
* The workload is I/O-bound (Postgres + Redis calls), ~40 req/s average, ~400 req/s peak
* Good libraries for Postgres (async), Redis, Prometheus metrics and testing
* Code must be easy to read and explain in interviews

## Considered Options

* Python + FastAPI
* Go (standard library net/http)

## Decision Outcome

Chosen option: "Python + FastAPI", because it is fastest to build with, its async support
fits an I/O-bound service, and it includes request validation (Pydantic) and automatic
API docs (`/docs`). Go was considered for its performance and popularity in infrastructure
work, but learning a new language would have taken time away from the SRE practices that
are the point of the project.

### Consequences

* Good, because async I/O handles many concurrent requests while waiting on Postgres/Redis
* Good, because Pydantic rejects invalid input automatically (422) with little code
* Good, because pytest + FastAPI's TestClient make the app easy to test (issue #4)
* Bad, because Python uses more CPU and memory per request than Go; at 400 req/s this is
  acceptable, and scaling out is handled with more app copies (stateless service)
* Bad, because Python's dependency tree is large and changes often (see ADR-0014: an
  unpinned transitive dependency broke the app in issue #1)

### Confirmation

Load testing in issue #9 shows whether a single Python instance meets the SLO
(p99 redirect < 100 ms) at peak load.

## Pros and Cons of the Options

### Python + FastAPI

* Good, because it is quick to write and already familiar
* Good, because of async support, validation and auto-generated docs
* Bad, because of lower raw performance than compiled languages

### Go

* Good, because of high performance, a single static binary and small Docker images
* Good, because it is widely used in infrastructure and SRE tooling
* Bad, because it was new to me; learning it would slow the project down

## More Information

* Java/Spring Boot was not formally considered at the time. In hindsight it was a viable option, since Java is my most familiar language; the likely trade-off would have been more setup and higher memory use for a small service.
* Issue #1 (skeleton, `/health`, Dockerfile) · PR #12