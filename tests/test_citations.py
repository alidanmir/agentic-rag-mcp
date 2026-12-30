from agentic_rag_mcp.agent import _sanitize_citations


def test_citations_must_match_retrieved_evidence():
    evidence = [
        {
            "kind": "local",
            "source_filename": "handbook.md",
            "last_updated": "2026-12-30T00:00:00+00:00",
        },
        {"kind": "web", "title": "Example", "url": "https://example.com/page"},
    ]
    answer = (
        "Supported [Local Docs: handbook.md, last_updated=2026-12-30]. "
        "Unsupported [Local Docs: other.md, last_updated=2026-12-30]. "
        "Also unsupported [Web Search: Official Docs, https://not-retrieved.example]. "
        "Supported web [Web Search: Example, https://example.com/page]."
    )

    cleaned, citations = _sanitize_citations(answer, evidence)

    assert "other.md" not in cleaned
    assert "not-retrieved.example" not in cleaned
    assert "handbook.md" in cleaned
    assert "https://example.com/page" in cleaned
    assert citations == [
        "[Local Docs: handbook.md, last_updated=2026-12-30]",
        "[Web Search: Example, https://example.com/page]",
    ]
    assert "unsupported citation was omitted" in cleaned


def test_combined_web_citation_is_not_treated_as_one_supported_source():
    evidence = [{"kind": "web", "title": "Example", "url": "https://example.com/page"}]

    cleaned, citations = _sanitize_citations(
        "Claim [Web Search: Example, https://example.com/page; Unretrieved, https://other.example].",
        evidence,
    )

    assert "https://other.example" not in cleaned
    assert citations == []
