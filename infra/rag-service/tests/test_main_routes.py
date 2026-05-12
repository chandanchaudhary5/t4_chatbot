import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient
from app.main import app, get_store, get_ollama, get_fetch_attachment


def _stub_deps(monkeypatch, *, store=None, ollama=None, fetcher=None):
    store = store or MagicMock()
    ollama = ollama or MagicMock()
    fetcher = fetcher or AsyncMock()
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_ollama] = lambda: ollama
    app.dependency_overrides[get_fetch_attachment] = lambda: fetcher
    return store, ollama, fetcher


def teardown_function(_):
    app.dependency_overrides.clear()


def test_query_route_returns_fallback_when_no_results():
    store = MagicMock(); store.query.return_value = []
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]])
    ollama.chat = AsyncMock()
    _stub_deps(None, store=store, ollama=ollama)

    client = TestClient(app)
    r = client.post("/query", json={"question": "anything?", "lang": "en"})
    assert r.status_code == 200
    body = r.json()
    assert body["fallback"] is True
    assert "support@gov.nu.ca" in body["answer"]


def test_query_route_rejects_invalid_lang():
    _stub_deps(None)
    client = TestClient(app)
    r = client.post("/query", json={"question": "q", "lang": "de"})
    assert r.status_code == 422


def test_ingest_route_returns_chunk_count():
    store = MagicMock()
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]])
    fetcher = AsyncMock()
    _stub_deps(None, store=store, ollama=ollama, fetcher=fetcher)

    client = TestClient(app)
    r = client.post("/ingest", json={
        "node_id": 1, "lang": "en", "title": "T", "url": "/u",
        "content_hash": "h", "fields_text": "short body", "attachments": [],
    })
    assert r.status_code == 200
    assert r.json()["chunks_indexed"] == 1


def test_delete_route_calls_store():
    store = MagicMock()
    _stub_deps(None, store=store)
    client = TestClient(app)
    r = client.delete("/ingest/42/fr")
    assert r.status_code == 204
    store.delete_by_node.assert_called_once_with(node_id=42, lang="fr")
