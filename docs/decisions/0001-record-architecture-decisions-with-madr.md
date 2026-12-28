---
status: accepted
date: 2026-12-28
decision-makers: Suthail (EngSuthail)
consulted: Claude (AI pair programmer)
---

# Record architecture decisions with MADR

## Context and Problem Statement

By issue #19 the project had made many decisions with real trade-offs (code generation,
redirect type, caching, failure handling, testing, CI, dependency management). The reasons
lived only in chat history and memory. Six months from now, neither I nor a reviewer would
know *why* the system looks the way it does, or which choices were deliberate.

How should we capture decisions and their reasoning so they survive alongside the code?

## Decision Drivers

* Reasons must stay next to the code and be versioned with it
* Low effort: one short file per decision, not a heavyweight document
* A standard, recognisable format rather than an invented one
* Must record trade-offs and rejected options, not just the outcome

## Considered Options

* MADR (Markdown Architectural Decision Records) files in the repo
* Michael Nygard's original ADR template (Context / Decision / Consequences)
* A wiki or Google Doc outside the repo
* No formal record (rely on commit messages and PR descriptions)

## Decision Outcome

Chosen option: "MADR files in the repo", because it is a widely used standard, its
"Considered Options" and "Pros and Cons" sections force trade-offs to be written down,
and Markdown in `docs/decisions/` is reviewed and versioned through the same PR workflow
as the code ("docs as code").

### Consequences

* Good, because every significant decision has a findable, dated rationale
* Good, because new decisions go through PRs, so they get reviewed like code
* Good, because it doubles as interview preparation: each ADR is an answer to "why did you…?"
* Bad, because it costs time per decision, so only significant decisions get an ADR
* Bad, because ADRs 0002–0015 are written retrospectively and may simplify what was
  actually discussed at the time

### Confirmation

Every PR that makes a significant architectural decision adds or updates an ADR in
`docs/decisions/`. Superseded decisions are not deleted; their status changes to
"superseded by ADR-NNNN".

## Pros and Cons of the Options

### MADR

* Good, because it is a known standard (MADR 4.0.0, September 2024)
* Good, because it captures options and trade-offs explicitly
* Neutral, because the full template is long; optional sections can be dropped

### Nygard template

* Good, because it is very short and the original ADR format
* Bad, because it has no explicit place for rejected options

### Wiki / Google Doc

* Good, because it is easy to edit
* Bad, because it drifts out of sync with the code and isn't reviewed in PRs

### No formal record

* Good, because it costs nothing
* Bad, because the reasons are effectively lost

## More Information

* Idea from an industry talk in the Applied Software Architecture course (Dec 2026)
* MADR: https://adr.github.io/madr/
* Issue: (ADR issue number, added when created)