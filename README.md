# Agentic RAG + Web Fallback (MCP)

A small, runnable portfolio MVP that answers questions from a local Markdown/PDF knowledge base first, grades the retrieved evidence, and searches the public web only when local evidence is missing, incomplete, weak, or stale.

**Stack:** Python · FastMCP · ChromaDB · SQLite · OpenAI · Tavily · Pytest

## What makes it agentic?

The agent does more than run a fixed RAG pipeline:

1. It **always calls local `search_docs` first**.
2. An LLM grades local evidence for relevance, completeness, and freshness. Freshness is checked against each document's `last_updated` timestamp; deterministic timestamp scoring caps the model's freshness score.
3. If a good chunk needs context, the agent can call `read_document` to inspect the complete source.
4. If local evidence is missing, weak, incomplete, or outdated, the LLM rewrites the question into a focused web query and calls `web_search`.
5. It calls `fetch_page` only when the search result does not contain enough usable text.
6. A hard client-side budget limits every turn to **three MCP tool calls maximum**.
7. Answers label claims as `[Local Docs: ...]` or `[Web Search: ...]`.

The routing is deliberately explicit and testable. The model grades evidence and rewrites queries; Python enforces call order, thresholds, and the tool budget.

## Architecture

See [`docs/architecture.md`](docs/architecture.md) for the architecture diagram and design notes.

```text
agentic-rag-mcp/
├── src/agentic_rag_mcp/
│   ├── agent.py          # local-first agent, LLM grading, routing, budget
│   ├── cli.py            # launches/connects both MCP servers
│   ├── config.py         # environment configuration
│   ├── chunking.py       # Markdown frontmatter, timestamps, chunking
│   ├── embeddings.py     # OpenAI embeddings
│   ├── ingest.py         # .md/.pdf ingestion -> Chroma + SQLite
│   ├── local_server.py   # search_docs + read_document
│   ├── routing.py        # deterministic freshness and fallback rules
│   └── web_server.py     # web_search + fetch_page
├── knowledge/            # sample Markdown knowledge documents
├── tests/                # offline unit tests
├── docs/architecture.md
├── .env.example
└── pyproject.toml
```

## Requirements

- Python 3.11 or newer
- An OpenAI API key (embeddings, grading, query rewriting, final answer)
- A Tavily API key (web fallback)
- `uv` recommended for environment and dependency management

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/alidanmir/agentic-rag-mcp.git
cd agentic-rag-mcp
```

If you downloaded the project archive instead, unzip it and `cd` into the extracted folder.

### 2. Create the environment and install dependencies

```bash
uv sync --extra dev
```

Or with pip:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### 3. Configure API keys

```bash
cp .env.example .env
```

Open `.env` and set:

```dotenv
OPENAI_API_KEY=your_openai_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Do not commit `.env`. The `.gitignore` already excludes it.

### 4. Add documents

Put `.md` and `.pdf` files inside `knowledge/` (subfolders are supported). Markdown files can include an optional frontmatter date:

```markdown
---
last_updated: 2026-12-30
title: My Runbook
---
# My Runbook
Your document content...
```

If `last_updated` is absent, ingestion uses the file's modification timestamp.

Two sample Markdown documents and one small PDF are already in `knowledge/` so you can test both ingestion paths immediately.

### 5. Ingest the knowledge base

```bash
uv run rag-ingest
```

This creates local runtime files under `data/`:

- `data/chroma/` — persistent vector index
- `data/documents.sqlite3` — complete source text and document metadata

These files are intentionally git-ignored.

### 6. Ask a question

One-shot mode:

```bash
uv run agentic-rag "What is the incident response process?"
```

Interactive mode:

```bash
uv run agentic-rag
```

Type `exit` to stop.

## Example questions

Try a local-answer question:

```text
What does the engineering handbook say to do first during an incident?
```

Try a fallback question that is not in the local documents:

```text
What are the latest changes in the Model Context Protocol Python SDK?
```

The second question should be graded against the local documents, rewritten for web search, and routed to Tavily because the sample knowledge base does not contain current SDK release information.

## MCP tools

| Server | Tool | Purpose |
|---|---|---|
| Local Knowledge | `search_docs(query, top_k)` | Search chunks and return text, relevance score, filename, timestamp, and `doc_id` |
| Local Knowledge | `read_document(doc_id)` | Read the full original document for a search result |
| Web Fallback | `web_search(query)` | Search the public web using Tavily |
| Web Fallback | `fetch_page(url)` | Extract readable text from a public web page |

Both servers use stdio transport and are launched by the CLI. You can also run them independently for MCP Inspector testing:

```bash
uv run python -m agentic_rag_mcp.local_server
uv run python -m agentic_rag_mcp.web_server
```

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_CHAT_MODEL` | `gpt-4.1-mini` | Evidence grading, query rewriting, final response |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Document and query embeddings |
| `LOCAL_TOP_K` | `5` | Maximum local chunks returned |
| `MAX_TOOL_CALLS` | `3` | Hard maximum MCP calls per user turn (cannot exceed 3) |
| `CURRENT_INFO_FRESH_DAYS` | `30` | Freshness window for current/latest questions |
| `GENERAL_INFO_FRESH_DAYS` | `365` | Freshness window for general questions |
| `KNOWLEDGE_DIR` | `./knowledge` | Source document directory |
| `DATA_DIR` | `./data` | Runtime data directory |

## Tests

The unit tests do not require API keys or network access:

```bash
uv run pytest
```

The tests cover chunking, frontmatter dates, freshness decisions, and local-to-web routing thresholds. End-to-end tests require valid API keys and are intentionally not part of the default offline test suite.

## Limitations and next improvements

This MVP uses one LLM grading call and explicit Python routing rather than a general-purpose multi-agent framework. That keeps the control flow inspectable and makes the three-call budget enforceable. It is not a production RAG service: add evaluation datasets, reranking, observability, authentication, rate limiting, robust SSRF/DNS-rebinding defenses, and deployment hardening before exposing it to untrusted users.

## License

MIT. See [`LICENSE`](LICENSE).
