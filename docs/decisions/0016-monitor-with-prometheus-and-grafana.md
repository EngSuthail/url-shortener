---
status: accepted
date: 2027-01-02
decision-makers: Suthail (EngSuthail)
consulted: Claude (AI pair programmer)
---

# Monitor with Prometheus and Grafana, with dashboards as code

## Context and Problem Statement

We have two SLOs over 30 days: 99.9% of redirects succeed, and p99 redirect latency is
under 100 ms. The app only keeps running totals in memory, which are lost on restart.

How do we keep a history of these numbers and see them during an incident?

## Decision Drivers

* Must show both SLOs, traffic and the cache hit ratio
* Monitoring must keep working when the app is down
* Must run in the same Docker Compose stack, on one small server
* The setup must be repeatable from Git

## Considered Options

* Prometheus and Grafana

This was the default choice for this project; no alternatives were formally compared.

## Decision Outcome

Chosen option: "Prometheus and Grafana".

* Prometheus pulls `/metrics` every 5 s and keeps 30 days, to match the SLO window
* Prometheus does not depend on the app in Compose, so it can record that the app is down
* The Grafana data source and dashboard are files in Git. Grafana has no data volume
* Labels use the route template (`/{code}`), never the real short code, because every label
  value creates a new time series
* Both ports are published on 127.0.0.1 only

### Consequences

* Good, because a failed scrape records `up = 0` without any help from the app
* Good, because the dashboard can be rebuilt from Git and changes are reviewed in PRs
* Bad, because dashboard changes must be made in JSON, not saved from the browser
* Bad, because counts since the last scrape are lost if the app crashes
* Bad, because percentiles are estimates within a histogram bucket
* Bad, because monitoring on the same server goes down with that server

### Confirmation

Redis was stopped under light traffic on 2027-01-02. The dashboard showed the hit ratio fall
to 0%, p99 rise from about 5 ms to about 70 ms, and no 5xx errors.

## More Information

* Issue #6
* Before deploying (issue #8): set a real Grafana password and block `/metrics` publicly