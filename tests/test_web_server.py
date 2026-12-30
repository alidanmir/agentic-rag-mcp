import os
from typing import ClassVar

import pytest

os.environ.setdefault("TAVILY_API_KEY", "test-key")

from agentic_rag_mcp import web_server


class FakeResponse:
    def __init__(self, status_code, url, headers=None, text="<html><title>Example</title><main>Hello</main></html>"):
        self.status_code = status_code
        self.url = url
        self.headers = headers or {}
        self.text = text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeClient:
    responses: ClassVar[dict[str, FakeResponse]] = {}

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def get(self, url):
        return self.responses[url]


def test_fetch_page_success(monkeypatch):
    url = "https://example.test/page"
    FakeClient.responses = {url: FakeResponse(200, url)}
    monkeypatch.setattr(web_server.httpx, "Client", FakeClient)
    monkeypatch.setattr(web_server, "_validate_public_url", lambda value: value)

    result = web_server.fetch_page(url)

    assert result["status_code"] == 200
    assert result["title"] == "Example"
    assert result["content"] == "Hello"


def test_fetch_page_follows_supported_redirect(monkeypatch):
    start = "https://example.test/start"
    final = "https://example.test/final"
    FakeClient.responses = {
        start: FakeResponse(301, start, {"location": "/final"}),
        final: FakeResponse(200, final),
    }
    monkeypatch.setattr(web_server.httpx, "Client", FakeClient)
    monkeypatch.setattr(web_server, "_validate_public_url", lambda value: value)

    result = web_server.fetch_page(start)

    assert result["url"] == final
    assert result["status_code"] == 200


def test_fetch_page_rejects_redirect_without_location(monkeypatch):
    url = "https://example.test/start"
    FakeClient.responses = {url: FakeResponse(302, url)}
    monkeypatch.setattr(web_server.httpx, "Client", FakeClient)
    monkeypatch.setattr(web_server, "_validate_public_url", lambda value: value)

    with pytest.raises(ValueError, match="missing a Location"):
        web_server.fetch_page(url)


def test_fetch_page_rejects_redirect_loop(monkeypatch):
    url = "https://example.test/loop"
    FakeClient.responses = {url: FakeResponse(307, url, {"location": url})}
    monkeypatch.setattr(web_server.httpx, "Client", FakeClient)
    monkeypatch.setattr(web_server, "_validate_public_url", lambda value: value)

    with pytest.raises(ValueError, match="redirect limit"):
        web_server.fetch_page(url)


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/secret",
        "http://127.0.0.1/secret",
        "http://169.254.169.254/latest/meta-data",
        "https://user:password@example.com/secret",
    ],
)
def test_validate_public_url_rejects_prohibited_destinations(url):
    with pytest.raises(ValueError):
        web_server._validate_public_url(url)
