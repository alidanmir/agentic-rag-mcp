---
last_updated: 2026-12-30
title: Retrieval and Evidence Policy
---
# Retrieval and Evidence Policy

## Local-first retrieval
The assistant must query the local knowledge base before it searches the public web. Local documents are the preferred source for internal policies, architecture decisions, and organization-specific procedures.

## Evidence grading
Retrieved passages are graded on three dimensions. Relevance measures whether the passage directly addresses the question. Completeness measures whether the passage contains enough detail to answer all important parts. Freshness measures whether the `last_updated` timestamp is appropriate for the time sensitivity of the question.

## Web fallback
The assistant may use web search only when local evidence is missing, weak, incomplete, or stale. Before searching, it should rewrite the original question into a focused query that preserves important entities and time constraints. Web evidence must be cited separately from local evidence.

## Tool budget
A single user turn may invoke at most three MCP tools. A typical path is local search, web search, and optionally one page fetch. If a full local document is needed, the agent may read it and then use the remaining budget for web search. The client enforces the limit rather than relying on the model to obey it.
