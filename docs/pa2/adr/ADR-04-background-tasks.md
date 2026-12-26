# ADR-04: Keep in-process background tasks instead of Celery and Redis

- Status: Accepted; changes decision D3 of PA1
- Date: 26 December 2026

## Context

PA1 chose a task queue. The measured detector time is far below the limit in NFR-05; the slow part is the reference lookup. CR-01 needs the hours.

## Options

| Option | For | Against |
|---|---|---|
| FastAPI background tasks + restart recovery | No new service; already works | Tasks are lost on restart unless recovered; one worker |
| Celery + Redis | Retries, several workers | Two more containers, about 10 more hours (team estimate) |
| Analysis inside the request | Simplest | Browser waits; time-outs on batches |

## Decision

Keep background tasks and add recovery: on start-up, reports still “pending” are analysed again (WP-09).

## Consequences

Limited to one server. If a batch of 20 reports takes more than 10 minutes in T-17, this decision is reopened.
