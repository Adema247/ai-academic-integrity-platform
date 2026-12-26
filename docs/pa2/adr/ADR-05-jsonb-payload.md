# ADR-05: Store check results as JSONB in one reports table

- Status: Accepted, implemented
- Date: 26 December 2026

## Context

Checks are still changing. Users, roles and consents need strict relations.

## Options

| Option | For | Against |
|---|---|---|
| PostgreSQL with JSONB payload | New checks need no migration; one database | Payload structure is checked only in code |
| One table per check | Strict structure | A migration for every change |
| MongoDB | Flexible | Weak relations for consent and roles |

## Decision

One `reports` table with `kind` and a JSONB `payload`; everything about people is relational.

## Consequences

The payload format is documented in `docs/backend.md` and covered by T-04 and T-08.
