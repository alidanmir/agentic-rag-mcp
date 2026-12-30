from datetime import UTC, datetime

from agentic_rag_mcp.routing import (
    ToolBudget,
    freshness_score,
    is_time_sensitive,
    should_fetch_page,
    should_use_web,
)

NOW = datetime(2026, 12, 30, tzinfo=UTC)


def test_current_queries_are_time_sensitive():
    assert is_time_sensitive("What is the latest MCP SDK release?")
    assert not is_time_sensitive("Explain vector embeddings")


def test_old_document_is_stale_for_current_query():
    docs = [{"last_updated": "2026-08-01T00:00:00+00:00"}]
    assert freshness_score(docs, "What is the latest release?", now=NOW, current_info_days=30) < 0.65


def test_recent_document_is_fresh_for_general_query():
    docs = [{"last_updated": "2026-12-20T00:00:00+00:00"}]
    assert freshness_score(docs, "Explain the design", now=NOW) == 1.0


def test_missing_local_results_force_web_fallback():
    assert should_use_web({"relevance": 1, "completeness": 1, "freshness": 1}, False)


def test_weak_local_grade_triggers_web():
    grade = {"relevance": 0.8, "completeness": 0.4, "freshness": 1.0, "needs_web": False}
    assert should_use_web(grade, True)


def test_good_local_grade_stays_local():
    grade = {"relevance": 0.9, "completeness": 0.9, "freshness": 1.0, "needs_web": False}
    assert not should_use_web(grade, True)


def test_fetch_page_only_when_search_content_is_short():
    assert should_fetch_page([{"url": "https://example.com", "content": "short"}])
    assert not should_fetch_page([{"url": "https://example.com", "content": "x" * 900}])


def test_tool_budget_enforces_hard_limit():
    budget = ToolBudget(maximum=3)
    budget.consume("search_docs")
    budget.consume("web_search")
    budget.consume("fetch_page")
    assert budget.remaining == 0
    try:
        budget.consume("another_tool")
    except RuntimeError as exc:
        assert "budget exhausted" in str(exc)
    else:
        raise AssertionError("Tool budget should reject a fourth MCP call")


def test_stale_complete_evidence_triggers_web_for_freshness_only():
    stale_grade = {"relevance": 0.95, "completeness": 0.95, "freshness": 0.1, "needs_web": False}
    assert freshness_score(
        [{"last_updated": "2025-01-01T00:00:00+00:00"}],
        "What is the latest policy?",
        now=NOW,
        current_info_days=30,
    ) < 0.65
    assert should_use_web(stale_grade, True)


def test_fresh_complete_evidence_stays_local_for_same_question():
    fresh_grade = {"relevance": 0.95, "completeness": 0.95, "freshness": 1.0, "needs_web": False}
    assert freshness_score(
        [{"last_updated": "2026-12-20T00:00:00+00:00"}],
        "What is the latest policy?",
        now=NOW,
        current_info_days=30,
    ) == 1.0
    assert not should_use_web(fresh_grade, True)
