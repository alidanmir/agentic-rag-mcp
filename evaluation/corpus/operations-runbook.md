---
last_updated: 2026-12-30
title: Northstar Operations Runbook
---
# Northstar Operations Runbook

When an incident is detected, establish user impact and scope first. Record the start time, affected components, evidence, and incident commander. Mitigate customer impact before risky cleanup, preserve logs and deployment metadata, and communicate at least every 30 minutes during a SEV1.

For a failed deployment, stop the rollout, compare the canary metrics with the previous release, and roll back through the release controller. Do not manually delete database tables. If rollback is unsafe because of a migration, page the database owner and use the documented forward-fix procedure.

The primary on-call acknowledges a page within 10 minutes. If there is no acknowledgement, escalate to the secondary on-call, then the engineering manager. Incident records remain open until customer impact is resolved and a follow-up owner is assigned.

Backups run nightly and are retained for 35 days. Restore tests run monthly in the isolated recovery account.
