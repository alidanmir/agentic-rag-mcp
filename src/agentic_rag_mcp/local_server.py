"""Local knowledge MCP server exposing search_docs and read_document."""

from __future__ import annotations

import sqlite3

import chromadb
from mcp.server.fastmcp import FastMCP
from openai import OpenAI

from .config import Settings
from .embeddings import embed_texts


settings = Settings.from_env()
settings.require_openai()
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.chroma_dir.mkdir(parents=True, exist_ok=True)

_openai = OpenAI(api_key=settings.openai_api_key)
_chroma = chromadb.PersistentClient(path=str(settings.chroma_dir))
_collection = _chroma.get_or_create_collection(
    name="knowledge",
    metadata={"hnsw:space": "cosine", "description": "Local Markdown and PDF knowledge base"},
)

mcp = FastMCP("Local Knowledge")


@mcp.tool()
def search_docs(query: str, top_k: int = 5) -> dict:
    """Search indexed local Markdown/PDF chunks and return scores plus source metadata."""
    cleaned_query = query.strip()
    if not cleaned_query:
        return {"query": query, "results": [], "count": 0}
    limit = max(1, min(int(top_k), 10))
    if _collection.count() == 0:
        return {"query": cleaned_query, "results": [], "count": 0}

    vector = embed_texts(_openai, [cleaned_query], settings.embedding_model)[0]
    response = _collection.query(
        query_embeddings=[vector],
        n_results=min(limit, _collection.count()),
        include=["documents", "metadatas", "distances"],
    )
    documents = response.get("documents", [[]])[0]
    metadatas = response.get("metadatas", [[]])[0]
    distances = response.get("distances", [[]])[0]
    results = []
    for text, metadata, distance in zip(documents, metadatas, distances):
        relevance = max(0.0, min(1.0, 1.0 - float(distance)))
        results.append(
            {
                "doc_id": metadata.get("doc_id", ""),
                "text": text,
                "relevance_score": round(relevance, 4),
                "source_filename": metadata.get("source_filename", "unknown"),
                "source_path": metadata.get("source_path", ""),
                "last_updated": metadata.get("last_updated", "unknown"),
                "chunk_index": metadata.get("chunk_index", -1),
            }
        )
    return {"query": cleaned_query, "results": results, "count": len(results)}


@mcp.tool()
def read_document(doc_id: str) -> dict:
    """Read the complete original document associated with a search result doc_id."""
    with sqlite3.connect(settings.sqlite_path) as db:
        db.row_factory = sqlite3.Row
        row = db.execute(
            "SELECT doc_id, source_filename, source_path, last_updated, content FROM documents WHERE doc_id = ?",
            (doc_id,),
        ).fetchone()
    if row is None:
        return {"found": False, "doc_id": doc_id, "message": "Document not found. Re-run ingestion."}
    return {"found": True, **dict(row)}


if __name__ == "__main__":
    mcp.run(transport="stdio")
