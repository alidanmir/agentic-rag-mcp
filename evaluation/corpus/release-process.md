---
last_updated: 2026-12-30
title: Northstar Release Process
---
# Northstar Release Process

The normal release train is Wednesday at 14:00 UTC. A release needs an approved change ticket, green unit and integration tests, an owner, and a rollback plan. Production rollout starts with a 10% canary for 15 minutes; the release manager may continue only if error rate and latency stay within the service SLO.

Feature flags are required for risky user-visible behavior and must have an owner and removal date. Schema changes follow expand-and-contract. A release is blocked when the deployment window overlaps a declared SEV1 or when the canary shows a regression.

The release controller records the commit SHA, deployment timestamp, approver, and final status. Rollback is preferred over an ad-hoc production patch unless the incident commander documents why a patch is safer.
