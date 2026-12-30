---
last_updated: 2026-12-30
title: Northstar Engineering Policy
---
# Northstar Engineering Policy

## Service ownership
Every production service has one named owner and one backup owner. Owners maintain the runbook, dependency inventory, operational readiness review, and escalation path.

## Change management
Normal changes require peer review, an automated test result, a change ticket, and a rollback plan. Emergency changes require an incident commander, a reason, an approval from the on-call engineering manager, and a retrospective within two business days.

## Incident severity
SEV1 means broad customer impact or a critical data-integrity risk. SEV2 means material degradation with a workaround. SEV3 means limited internal or low-impact degradation. The incident commander may raise severity when scope is uncertain.

## Access and data handling
Production access is reviewed quarterly. Customer exports are classified Confidential, must use approved encrypted storage, and must be deleted within 30 days unless a legal hold applies.
