"""Deterministic guardrails that complement the LLM's retrieval grading."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

_CURRENT_TERMS = re.compile(
    r"\b(current|currently|latest|newest|today|now|recent|this week|this month|202[5-9]|2030)\b",
    re.IGNORECASE,
)


def is_time_sensitive(query: str) -> bool:
    return bool(_CURRENT_TERMS.search(query))


def freshness_score(
    documents: list[dict[str, Any]],
    query: str,
    now: datetime | None = None,
    current_info_days: int = 30,
    general_info_days: int = 365,
) -> float:
    """Return a timestamp-based freshness score in [0, 1]. Missing dates score poorly."""
    if not documents:
        return 0.0
    current_time = now or datetime.now(UTC)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=UTC)
    threshold = current_info_days if is_time_sensitive(query) else general_info_days
    scores: list[float] = []
    for document in documents:
        value = document.get("last_updated")
        if not value or value == "unknown":
            scores.append(0.2)
            continue
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))  # noqa: FURB162 - support Z on Python 3.11
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=UTC)
            age_days = max(0.0, (current_time - parsed.astimezone(UTC)).total_seconds() / 86400)
        except (TypeError, ValueError):
            scores.append(0.2)
            continue
        if age_days <= threshold:
            scores.append(1.0)
        elif age_days <= threshold * 2:
            scores.append(0.65)
        elif age_days <= threshold * 4:
            scores.append(0.35)
        else:
            scores.append(0.1)
    return round(max(scores), 3)


def should_use_web(grade: dict[str, Any], has_local_results: bool) -> bool:
    if not has_local_results:
        return True
    return bool(
        grade.get("needs_web", False)
        or grade.get("relevance", 0.0) < 0.60
        or grade.get("completeness", 0.0) < 0.65
        or grade.get("freshness", 0.0) < 0.65
    )


def should_fetch_page(results: list[dict[str, Any]]) -> bool:
    if not results:
        return False
    first = results[0]
    content = str(first.get("content", "")).strip()
    return bool(first.get("url")) and len(content) < 700


@dataclass
class ToolBudget:
    """Hard client-side limit for MCP calls in a single user turn."""

    maximum: int
    calls: list[str] = field(default_factory=list)

    def consume(self, tool_name: str) -> None:
        if len(self.calls) >= self.maximum:
            raise RuntimeError(f"MCP tool-call budget exhausted ({self.maximum} calls).")
        self.calls.append(tool_name)

    @property
    def remaining(self) -> int:
        return self.maximum - len(self.calls)
