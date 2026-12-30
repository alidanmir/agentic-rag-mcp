---
last_updated: 2026-12-30
title: Northstar Service Architecture
---
# Northstar Service Architecture

Atlas API handles synchronous customer requests. Ledger Worker consumes the durable event stream and writes accounting projections. Event Gateway validates inbound events and publishes them to the stream. PostgreSQL is the system of record; Redis is a cache and must not be treated as durable storage.

Requests carry an `X-Request-ID` across Atlas API, Event Gateway, and Ledger Worker. The API gateway owns authentication and rate limiting. Database migrations use the expand-and-contract pattern: add compatible schema first, deploy readers and writers, backfill, then remove obsolete fields in a later change.

The service boundary owner approves changes to the event schema. A consumer must tolerate unknown fields so producers can add fields without breaking older consumers.
