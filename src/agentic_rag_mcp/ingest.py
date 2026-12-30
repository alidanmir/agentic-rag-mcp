"""Ingest Markdown and PDF files into ChromaDB and a small SQLite document store."""

from __future__ import annotations

import hashlib
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import chromadb
from openai import OpenAI
from pypdf import PdfReader

from .chunking import chunk_text, file_last_updated, split_frontmatter
from .config import Settings
from .embeddings import embed_texts


SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    source_filename TEXT NOT NULL,
    source_path TEXT NOT NULL,
    last_updated TEXT NOT NULL,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    ingested_at TEXT NOT NULL
)
"""


def _read_markdown(path: Path) -> tuple[str, str | None]:
    raw = path.read_text(encoding="utf-8")
    frontmatter_date, body = split_frontmatter(raw)
    return body.strip(), frontmatter_date


def _read_pdf(path: Path) -> tuple[str, str | None]:
    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages).strip(), None


def read_source(path: Path) -> tuple[str, str | None]:
    suffix = path.suffix.lower()
    if suffix == ".md":
        return _read_markdown(path)
    if suffix == ".pdf":
        return _read_pdf(path)
    raise ValueError(f"Unsupported file type: {path.suffix}")


def stable_doc_id(relative_path: str) -> str:
    return hashlib.sha256(relative_path.encode("utf-8")).hexdigest()[:24]


def ingest_documents(settings: Settings, knowledge_dir: Path | None = None) -> dict[str, int]:
    settings.require_openai()
    root = (knowledge_dir or settings.knowledge_dir).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Knowledge directory does not exist: {root}")
    paths = sorted(path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in {".md", ".pdf"})
    if not paths:
        print(f"No .md or .pdf files found under {root}")
        return {"documents": 0, "chunks": 0}

    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)
    settings.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    openai_client = OpenAI(api_key=settings.openai_api_key)
    chroma = chromadb.PersistentClient(path=str(settings.chroma_dir))
    collection = chroma.get_or_create_collection(
        name="knowledge",
        metadata={"hnsw:space": "cosine", "description": "Local Markdown and PDF knowledge base"},
    )

    totals = {"documents": 0, "chunks": 0}
    with sqlite3.connect(settings.sqlite_path) as db:
        db.execute(SCHEMA)
        for path in paths:
            relative_path = path.relative_to(root).as_posix()
            doc_id = stable_doc_id(relative_path)
            content, frontmatter_date = read_source(path)
            if not content:
                print(f"Skipping empty document: {relative_path}")
                continue
            last_updated = file_last_updated(path, frontmatter_date)
            content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
            chunks = chunk_text(content)
            if not chunks:
                continue

            # Remove the previous chunks for this source before writing its current version.
            collection.delete(where={"doc_id": doc_id})
            for offset in range(0, len(chunks), 64):
                batch = chunks[offset : offset + 64]
                vectors = embed_texts(openai_client, batch, settings.embedding_model)
                ids = [
                    hashlib.sha256(f"{doc_id}:{offset + index}:{content_hash}".encode()).hexdigest()[:32]
                    for index in range(len(batch))
                ]
                metadatas = [
                    {
                        "doc_id": doc_id,
                        "source_filename": path.name,
                        "source_path": relative_path,
                        "last_updated": last_updated,
                        "chunk_index": offset + index,
                        "content_hash": content_hash,
                    }
                    for index in range(len(batch))
                ]
                collection.upsert(ids=ids, documents=batch, embeddings=vectors, metadatas=metadatas)

            db.execute(
                """INSERT OR REPLACE INTO documents
                   (doc_id, source_filename, source_path, last_updated, content, content_hash, ingested_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    doc_id,
                    path.name,
                    relative_path,
                    last_updated,
                    content,
                    content_hash,
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )
            totals["documents"] += 1
            totals["chunks"] += len(chunks)
            print(f"Indexed {relative_path}: {len(chunks)} chunk(s), updated {last_updated}")
        db.commit()
    return totals


def main() -> None:
    try:
        result = ingest_documents(Settings.from_env())
    except Exception as exc:
        print(f"Ingestion failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    print(f"\nDone. Indexed {result['documents']} document(s) and {result['chunks']} chunk(s).")


if __name__ == "__main__":
    main()
