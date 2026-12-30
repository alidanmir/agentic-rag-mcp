---
last_updated: 2024-01-15
title: Northstar Legacy Platform Guide
---
# Northstar Legacy Platform Guide

This document describes the legacy platform state as of January 2024. Atlas API ran on Python 3.10, Kubernetes 1.27, and Redis 6.2. The release train was monthly on Fridays, canaries lasted 30 minutes, and application logs were retained for 14 days. The legacy guide is complete for those historical values but is not authoritative for present-day platform state.

The legacy deployment process required a change ticket, two reviewers, a rollback plan, and a 30-minute canary. The legacy on-call acknowledgement target was 15 minutes. PostgreSQL remained the system of record, while Redis was still cache-only.
