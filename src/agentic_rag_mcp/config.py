"""Environment-backed configuration for the CLI and MCP servers."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    tavily_api_key: str
    chat_model: str
    embedding_model: str
    knowledge_dir: Path
    data_dir: Path
    chroma_dir: Path
    sqlite_path: Path
    local_top_k: int
    max_tool_calls: int
    current_info_fresh_days: int
    general_info_fresh_days: int

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        data_dir = Path(os.getenv("DATA_DIR", "./data")).expanduser().resolve()
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            tavily_api_key=os.getenv("TAVILY_API_KEY", "").strip(),
            chat_model=os.getenv("OPENAI_CHAT_MODEL", "gpt-4.1-mini").strip(),
            embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small").strip(),
            knowledge_dir=Path(os.getenv("KNOWLEDGE_DIR", "./knowledge")).expanduser().resolve(),
            data_dir=data_dir,
            chroma_dir=Path(os.getenv("CHROMA_DIR", str(data_dir / "chroma"))).expanduser().resolve(),
            sqlite_path=Path(os.getenv("SQLITE_PATH", str(data_dir / "documents.sqlite3"))).expanduser().resolve(),
            local_top_k=_bounded_int("LOCAL_TOP_K", 5, 1, 10),
            max_tool_calls=_bounded_int("MAX_TOOL_CALLS", 3, 1, 3),
            current_info_fresh_days=_bounded_int("CURRENT_INFO_FRESH_DAYS", 30, 1, 3650),
            general_info_fresh_days=_bounded_int("GENERAL_INFO_FRESH_DAYS", 365, 1, 3650),
        )

    def require_openai(self) -> None:
        if not self.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is missing. Copy .env.example to .env and add your key.")

    def require_tavily(self) -> None:
        if not self.tavily_api_key:
            raise RuntimeError("TAVILY_API_KEY is missing. Add it to .env to enable web fallback.")


def _bounded_int(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        value = default
    return max(minimum, min(maximum, value))
