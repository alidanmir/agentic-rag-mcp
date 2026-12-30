---
last_updated: 2026-12-30
title: Engineering Handbook
---
# Engineering Handbook

## Service ownership
Every service must have a named owner, a documented purpose, and a clear escalation path. The owner is responsible for operational readiness, dependency updates, and keeping the runbook current.

## Incident response
When an incident is detected, first establish user impact and scope. Record the time the issue began, the affected components, and the evidence used to identify the cause. Mitigate customer impact before attempting risky cleanup. Preserve logs and relevant deployment metadata for follow-up analysis.

## Change management
Changes should be reviewed, tested, and deployed through the normal release process. Emergency changes must still have an owner, a reason, and a retrospective review. Record the change identifier and deployment time so that incidents can be correlated with recent changes.

## Knowledge freshness
Each operational document should include a `last_updated` date in its Markdown frontmatter. Review high-impact runbooks at least every 90 days and review lower-risk reference material at least annually. A document that is old is not automatically wrong, but the agent should prefer a current source when the question depends on present-day system state.
