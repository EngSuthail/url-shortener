---
status: accepted
date: 2026-12-05
decision-makers: Suthail (EngSuthail)
consulted: Claude (AI pair programmer)
---

# Use PostgreSQL as the source of truth, pinned to major version 17

## Context and Problem Statement

The service must store every short link permanently and guarantee that no two links ever
share the same short code. Estimates (Lesson 8): ~0.4 writes/s, ~40 reads/s, ~30 GB over
5 years. A cache (Redis, ADR-0007) will serve most reads, but one store must be the single
place where the truth lives.

Which database should be the source of truth, and how should its version be managed?

## Decision Drivers

* Durability: links must never be lost
* Short-code uniqueness must be enforced by the database itself, not only by app code,
  so it holds even with many app instances inserting at the same time
* The data is small and simple (one table), so one server is enough for years
* A managed version should exist for the cloud deployment (issue #8)

## Considered Options

* PostgreSQL

PostgreSQL was the default choice for this stack; no alternatives were formally compared.
The key requirement was a durable relational database with constraints. A comparable
relational database (e.g. MySQL) would likely have worked equally well for one table.

## Decision Outcome

Chosen option: "PostgreSQL", because it is durable and ACID (changes are written to the
write-ahead log before being confirmed), its UNIQUE constraint checks and inserts as one
atomic step, so two app instances can never save the same code (the collision-retry logic
in ADR-0004 relies on this), and 30 GB over 5 years fits comfortably on one server. It is
also the common choice in modern Python/cloud stacks: a mature async driver (psycopg 3),
official Docker images, and a managed service (AWS RDS).

The Docker image is pinned to `postgres:17-alpine`, because the Postgres 18 images moved
the data directory, which broke our volume mount.

### Consequences

* Good, because uniqueness is guaranteed even when inserts race each other
* Good, because the same engine is available as a managed service (AWS RDS) later
* Good, because pinning the major version means upgrades happen deliberately
* Bad, because a single primary is a write bottleneck at very high scale; irrelevant at
  0.4 writes/s, and reads scale with the cache and read replicas if needed
* Bad, because `db/init.sql` only runs on an empty volume, so future schema changes need
  migrations (e.g. Alembic)
* Bad, because it is another stateful service to run, back up (pg_dump) and monitor

### Confirmation

Integration tests (issue #5) run against a real `postgres:17-alpine` container and check
that the UNIQUE constraint rejects duplicates.

## More Information

* Issue #2 (shorten/redirect with Postgres via Compose) · PR #13
* Schema: `db/init.sql`: `links(id, code VARCHAR(7) UNIQUE, long_url, created_at)`