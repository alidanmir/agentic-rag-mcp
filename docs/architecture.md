# Architecture

```mermaid
flowchart TD
    U[User question] --> A[CLI agent]
    A -->|1. Always first| L[Local Knowledge MCP]
    L --> C[(ChromaDB)]
    L --> S[(SQLite source store)]
    L --> G[LLM evidence grader]
    G --> D{Relevant, complete, fresh?}
    D -->|Yes| F[Evidence-grounded answer]
    D -->|No| R[LLM query rewrite]
    R --> W[Web Fallback MCP]
    W --> T[Tavily search]
    W --> P[Optional page fetch]
    P --> F
    W --> F
    F --> O[Answer with source labels]
```

## Responsibilities

- **Ingestion:** reads `.md` and `.pdf` files, chunks text, creates OpenAI embeddings, and writes vectors to ChromaDB. A SQLite table stores the complete source document so `read_document(doc_id)` can return it.
- **Local Knowledge MCP:** exposes `search_docs(query, top_k)` and `read_document(doc_id)`.
- **Web Fallback MCP:** exposes `web_search(query)` and `fetch_page(url)`.
- **CLI agent:** launches both MCP servers over stdio, always calls local search first, asks the LLM to grade local evidence, rewrites the web query only when needed, and enforces a maximum of three MCP calls per turn.

## Freshness policy

For questions that explicitly ask for current/latest/recent information, the default freshness window is 30 days. For general reference questions, the default is 365 days. These are configurable in `.env`. The LLM grades freshness using the dates and the client applies an objective timestamp-based cap so the model cannot mark a clearly old source as fresh.

## Security notes

- API keys are loaded from `.env` and are not committed.
- The page fetcher accepts only HTTP(S), rejects embedded credentials, and blocks local/private/reserved IP destinations as a basic SSRF safeguard.
- This is a portfolio MVP, not a production security boundary. Production deployment should add stronger DNS-rebinding protections, domain allowlists where appropriate, rate limits, telemetry, and authentication between services.
