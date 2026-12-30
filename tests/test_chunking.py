from agentic_rag_mcp.chunking import chunk_text, normalise_timestamp, split_frontmatter


def test_split_frontmatter_extracts_last_updated():
    raw = "---\nlast_updated: 2026-12-30\ntitle: Example\n---\n# Hello\nBody"
    date, body = split_frontmatter(raw)
    assert date == "2026-12-30"
    assert body.startswith("# Hello")


def test_chunk_text_returns_overlapping_nonempty_chunks():
    text = ("Paragraph one. " * 30) + "\n\n" + ("Paragraph two. " * 30)
    chunks = chunk_text(text, chunk_size=300, overlap=40)
    assert len(chunks) >= 2
    assert all(chunk.strip() for chunk in chunks)
    assert all(len(chunk) <= 300 for chunk in chunks)


def test_chunk_text_empty_input():
    assert chunk_text("  \n ") == []


def test_normalise_timestamp_adds_utc_timezone():
    assert normalise_timestamp("2026-12-30").startswith("2026-12-30T00:00:00+00:00")
