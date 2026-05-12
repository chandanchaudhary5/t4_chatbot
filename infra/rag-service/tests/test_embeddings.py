import pytest
from pytest_httpx import HTTPXMock
from app.embeddings import OllamaClient


@pytest.mark.asyncio
async def test_embed_batch_calls_ollama_api_embed(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="POST",
        url="http://ollama:11434/api/embed",
        json={"embeddings": [[0.1, 0.2], [0.3, 0.4]]},
    )
    client = OllamaClient(base_url="http://ollama:11434", embedding_model="bge-m3")
    vectors = await client.embed_batch(["hello", "world"])
    assert vectors == [[0.1, 0.2], [0.3, 0.4]]


@pytest.mark.asyncio
async def test_chat_calls_ollama_api_chat(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="POST",
        url="http://ollama:11434/api/chat",
        json={"message": {"role": "assistant", "content": "Hi there."}},
    )
    client = OllamaClient(base_url="http://ollama:11434", llm_model="llama3.2:3b")
    answer = await client.chat(system="be brief", user="hello")
    assert answer == "Hi there."


@pytest.mark.asyncio
async def test_embed_batch_raises_on_5xx(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="POST",
        url="http://ollama:11434/api/embed",
        status_code=503,
        text="model loading",
    )
    client = OllamaClient(base_url="http://ollama:11434", embedding_model="bge-m3")
    with pytest.raises(RuntimeError):
        await client.embed_batch(["x"])
