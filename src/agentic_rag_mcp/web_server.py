"""Tavily-backed web MCP server exposing web_search and fetch_page."""

from __future__ import annotations

import ipaddress
import socket
from datetime import UTC, datetime
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP
from tavily import TavilyClient

from .config import Settings

settings = Settings.from_env()
settings.require_tavily()
_tavily = TavilyClient(api_key=settings.tavily_api_key)
mcp = FastMCP("Web Fallback")
_REDIRECT_STATUSES = {301, 302, 303, 307, 308}


def _validate_public_url(url: str) -> str:
    parsed = urlsplit(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Only absolute HTTP and HTTPS URLs are allowed.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing embedded credentials are not allowed.")
    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(".local"):
        raise ValueError("Local network hosts are not allowed.")
    try:
        addresses = [ipaddress.ip_address(hostname)]
    except ValueError:
        try:
            addresses = [ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(hostname, None)]
        except socket.gaierror as exc:
            raise ValueError(f"Could not resolve host: {hostname}") from exc
    if not addresses or any(not address.is_global for address in addresses):
        raise ValueError("Private, loopback, link-local, and reserved network addresses are not allowed.")
    return parsed.geturl()


@mcp.tool()
def web_search(query: str, max_results: int = 5) -> dict:
    """Search the public web with Tavily and return titles, URLs, snippets, and scores."""
    cleaned_query = query.strip()
    if not cleaned_query:
        return {"query": query, "results": [], "count": 0}
    limit = max(1, min(int(max_results), 5))
    response = _tavily.search(
        query=cleaned_query,
        search_depth="basic",
        max_results=limit,
        include_raw_content=True,
    )
    results = []
    for item in response.get("results", []):
        results.append(
            {
                "title": item.get("title", "Untitled result"),
                "url": item.get("url", ""),
                "content": (item.get("raw_content") or item.get("content") or "")[:9000],
                "score": float(item.get("score") or 0.0),
                "published_date": item.get("published_date"),
            }
        )
    return {"query": cleaned_query, "results": results, "count": len(results)}


@mcp.tool()
def fetch_page(url: str) -> dict:
    """Fetch and extract readable text from one public HTTP(S) page."""
    safe_url = _validate_public_url(url)
    headers = {"User-Agent": "AgenticRAGMCP/0.1 (+https://github.com/)"}
    with httpx.Client(timeout=15.0, follow_redirects=False, headers=headers) as client:
        current_url = safe_url
        response = None
        for redirect_count in range(6):
            current_url = _validate_public_url(current_url)
            response = client.get(current_url)
            if response.status_code in _REDIRECT_STATUSES:
                location = response.headers.get("location")
                if not location:
                    raise ValueError("Redirect response is missing a Location header.")
                if redirect_count == 5:
                    raise ValueError("Page exceeded the allowed redirect limit.")
                current_url = urljoin(current_url, location)
                continue
            response.raise_for_status()
            break
        else:
            raise ValueError("Page exceeded the allowed redirect limit.")
        if response is None:
            raise RuntimeError("Page fetch did not return a response.")
    final_url = _validate_public_url(str(response.url))
    soup = BeautifulSoup(response.text, "html.parser")
    for element in soup(["script", "style", "noscript", "svg", "nav", "footer", "header"]):
        element.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else final_url
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = "\n".join(line.strip() for line in main.get_text("\n").splitlines() if line.strip())
    return {
        "title": title,
        "url": final_url,
        "content": text[:14000],
        "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "status_code": response.status_code,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
