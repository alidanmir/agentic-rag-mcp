"""OpenAI embedding helper shared by ingestion and the local MCP server."""

from __future__ import annotations

from openai import OpenAI


def embed_texts(client: OpenAI, texts: list[str], model: str) -> list[list[float]]:
    if not texts:
        return []
    response = client.embeddings.create(model=model, input=texts)
    ordered = sorted(response.data, key=lambda item: item.index)
    return [item.embedding for item in ordered]
