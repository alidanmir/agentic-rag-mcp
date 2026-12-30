"""Small, dependency-free text and timestamp helpers used by ingestion and tests."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path


_FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_DATE_LINE = re.compile(r"^last_updated\s*:\s*['\"]?([^'\"\n]+)['\"]?\s*$", re.IGNORECASE | re.MULTILINE)


def split_frontmatter(text: str) -> tuple[str | None, str]:
    """Return an optional last_updated value and the Markdown body."""
    match = _FRONTMATTER.match(text)
    if not match:
        return None, text
    metadata = match.group(1)
    date_match = _DATE_LINE.search(metadata)
    value = date_match.group(1).strip() if date_match else None
    return value, text[match.end() :]


def normalise_timestamp(value: str | None, fallback: datetime | None = None) -> str:
    """Convert an ISO-like timestamp to UTC ISO-8601; use fallback when absent/invalid."""
    parsed: datetime | None = None
    if value:
        candidate = value.strip().replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(candidate)
        except ValueError:
            for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
                try:
                    parsed = datetime.strptime(value.strip(), fmt)
                    break
                except ValueError:
                    continue
    if parsed is None:
        parsed = fallback or datetime.now(timezone.utc)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")


def file_last_updated(path: Path, frontmatter_value: str | None = None) -> str:
    stat_time = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return normalise_timestamp(frontmatter_value, fallback=stat_time)


def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 180) -> list[str]:
    """Split text into overlapping chunks, preferring paragraph/sentence boundaries."""
    cleaned = re.sub(r"\r\n?", "\n", text).strip()
    if not cleaned:
        return []
    if chunk_size < 100:
        raise ValueError("chunk_size must be at least 100 characters")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size")

    chunks: list[str] = []
    start = 0
    length = len(cleaned)
    while start < length:
        hard_end = min(start + chunk_size, length)
        end = hard_end
        if hard_end < length:
            search_start = start + int(chunk_size * 0.55)
            boundaries = [
                cleaned.rfind("\n\n", search_start, hard_end),
                cleaned.rfind("\n", search_start, hard_end),
                cleaned.rfind(". ", search_start, hard_end),
            ]
            boundary = max(boundaries)
            if boundary > start:
                end = boundary + (2 if cleaned[boundary : boundary + 2] == ". " else 0)
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= length:
            break
        next_start = max(start + 1, end - overlap)
        start = next_start
    return chunks
