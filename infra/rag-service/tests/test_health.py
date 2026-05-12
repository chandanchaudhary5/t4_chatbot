import pytest
from unittest.mock import AsyncMock, MagicMock
from pytest_httpx import HTTPXMock
from fastapi.testclient import TestClient
from app.main import app, get_ollama


def teardown_function(_):
    app.dependency_overrides.clear()


def test_health_returns_ok_when_both_deps_up(httpx_mock: HTTPXMock):
    # Stub Ollama via dependency override.
    ollama = MagicMock()
    ollama.health = AsyncMock(return_value=True)
    app.dependency_overrides[get_ollama] = lambda: ollama

    # Stub Chroma heartbeat HTTP call.
    httpx_mock.add_response(
        method="GET",
        url="http://chroma:8000/api/v1/heartbeat",
        status_code=200,
        json={"nanosecond heartbeat": 1234567890},
    )

    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["ollama"] == "ok"
    assert body["chroma"] == "ok"


def test_health_returns_degraded_when_ollama_down(httpx_mock: HTTPXMock):
    ollama = MagicMock()
    ollama.health = AsyncMock(return_value=False)
    app.dependency_overrides[get_ollama] = lambda: ollama

    httpx_mock.add_response(
        method="GET",
        url="http://chroma:8000/api/v1/heartbeat",
        status_code=200,
        json={"nanosecond heartbeat": 1234567890},
    )

    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "degraded"
    assert body["ollama"] == "down"
    assert body["chroma"] == "ok"


def test_health_returns_degraded_when_chroma_down():
    ollama = MagicMock()
    ollama.health = AsyncMock(return_value=True)
    app.dependency_overrides[get_ollama] = lambda: ollama

    # No httpx_mock fixture; the Chroma call will fail naturally
    # (no network in test sandbox), exercising the exception path.
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "degraded"
    assert body["ollama"] == "ok"
    assert body["chroma"] == "down"
