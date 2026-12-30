"""CLI entry point that launches both MCP servers and connects the agent."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from contextlib import AsyncExitStack

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .agent import run_agent
from .config import Settings


async def _connect_servers(settings: Settings, question: str) -> None:
    env = os.environ.copy()
    env["OPENAI_API_KEY"] = settings.openai_api_key
    env["TAVILY_API_KEY"] = settings.tavily_api_key
    local_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "agentic_rag_mcp.local_server"],
        env=env,
    )
    web_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "agentic_rag_mcp.web_server"],
        env=env,
    )

    async with AsyncExitStack() as stack:
        local_read, local_write = await stack.enter_async_context(stdio_client(local_params))
        local_session = await stack.enter_async_context(ClientSession(local_read, local_write))
        await local_session.initialize()

        web_read, web_write = await stack.enter_async_context(stdio_client(web_params))
        web_session = await stack.enter_async_context(ClientSession(web_read, web_write))
        await web_session.initialize()

        outcome = await run_agent(question, local_session, web_session, settings)

    print("\n" + outcome.answer)
    print("\n--- Run trace ---")
    print(f"Route: {outcome.route}")
    print(
        "Local evidence grade: "
        f"relevance={outcome.grade.get('relevance', 0):.2f}, "
        f"completeness={outcome.grade.get('completeness', 0):.2f}, "
        f"freshness={outcome.grade.get('freshness', 0):.2f}"
    )
    print(f"MCP calls ({len(outcome.tool_calls)}/{settings.max_tool_calls}): " + " -> ".join(outcome.tool_calls))


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Ask the local-first Agentic RAG + Web Fallback agent.")
    parser.add_argument("question", nargs="*", help="Question to ask; omit to enter interactive mode")
    args = parser.parse_args()
    settings = Settings.from_env()
    try:
        settings.require_openai()
        settings.require_tavily()
        if args.question:
            asyncio.run(_connect_servers(settings, " ".join(args.question)))
            return
        print("Agentic RAG + MCP. Type 'exit' to quit.\n")
        while True:
            try:
                question = input("You> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if question.lower() in {"exit", "quit"}:
                break
            if not question:
                continue
            try:
                asyncio.run(_connect_servers(settings, question))
            except Exception as exc:  # noqa: BLE001 - keep the interactive CLI alive after a failed turn
                print(f"\nError: {exc}\n", file=sys.stderr)
    except Exception as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
