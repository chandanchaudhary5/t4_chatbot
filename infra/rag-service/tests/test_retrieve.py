import pytest
from unittest.mock import AsyncMock, MagicMock
from app.retrieve import answer_query
from app.prompt import FALLBACK_SENTINEL


def _settings(**overrides):
    from app.config import Settings
    base = dict(
        retrieval_top_k=5, similarity_threshold=0.55,
        support_fallback_message_en="EN_FALLBACK",
        support_fallback_message_fr="FR_FALLBACK",
    )
    base.update(overrides)
    s = Settings()
    for k, v in base.items():
        setattr(s, k, v)
    return s


@pytest.mark.asyncio
async def test_no_results_returns_fallback():
    store = MagicMock()
    store.query.return_value = []
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1, 0.2]])
    ollama.chat = AsyncMock()
    resp = await answer_query("any?", lang="en", store=store, ollama=ollama, settings=_settings())
    assert resp["fallback"] is True
    assert resp["answer"] == "EN_FALLBACK"
    assert resp["sources"] == []
    ollama.chat.assert_not_called()


@pytest.mark.asyncio
async def test_below_threshold_returns_fallback():
    store = MagicMock()
    store.query.return_value = [
        {"document": "x", "metadata": {"node_id": 1, "title": "T", "url": "/u"},
         "similarity": 0.30, "id": "1:en:0"},
    ]
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]])
    ollama.chat = AsyncMock()
    resp = await answer_query("q", lang="en", store=store, ollama=ollama, settings=_settings())
    assert resp["fallback"] is True
    ollama.chat.assert_not_called()


@pytest.mark.asyncio
async def test_good_results_calls_llm_and_returns_answer():
    store = MagicMock()
    store.query.return_value = [
        {"document": "Closes June 1", "metadata": {"node_id": 1, "title": "T", "url": "/u"},
         "similarity": 0.80, "id": "1:en:0"},
    ]
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]])
    ollama.chat = AsyncMock(return_value="It closes June 1.")
    resp = await answer_query("when?", lang="en", store=store, ollama=ollama, settings=_settings())
    assert resp["fallback"] is False
    assert resp["answer"] == "It closes June 1."
    assert resp["sources"][0]["node_id"] == 1
    assert resp["sources"][0]["score"] == pytest.approx(0.80)


@pytest.mark.asyncio
async def test_sentinel_in_llm_response_becomes_fallback():
    store = MagicMock()
    store.query.return_value = [
        {"document": "irrelevant", "metadata": {"node_id": 1, "title": "T", "url": "/u"},
         "similarity": 0.65, "id": "1:en:0"},
    ]
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]])
    ollama.chat = AsyncMock(return_value=FALLBACK_SENTINEL)
    resp = await answer_query("q", lang="en", store=store, ollama=ollama, settings=_settings())
    assert resp["fallback"] is True
    assert resp["answer"] == "EN_FALLBACK"


@pytest.mark.asyncio
async def test_french_fallback_message_used_on_fr_lang():
    store = MagicMock()
    store.query.return_value = []
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]])
    ollama.chat = AsyncMock()
    resp = await answer_query("q", lang="fr", store=store, ollama=ollama, settings=_settings())
    assert resp["answer"] == "FR_FALLBACK"


@pytest.mark.asyncio
async def test_sources_deduplicate_per_node():
    store = MagicMock()
    store.query.return_value = [
        {"document": "a", "metadata": {"node_id": 1, "title": "T", "url": "/u"},
         "similarity": 0.90, "id": "1:en:0"},
        {"document": "b", "metadata": {"node_id": 1, "title": "T", "url": "/u"},
         "similarity": 0.80, "id": "1:en:1"},
        {"document": "c", "metadata": {"node_id": 2, "title": "T2", "url": "/u2"},
         "similarity": 0.70, "id": "2:en:0"},
    ]
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]])
    ollama.chat = AsyncMock(return_value="ok")
    resp = await answer_query("q", lang="en", store=store, ollama=ollama, settings=_settings())
    nids = [s["node_id"] for s in resp["sources"]]
    assert nids == [1, 2]
    # First occurrence wins; highest similarity per node kept.
    assert resp["sources"][0]["score"] == pytest.approx(0.90)
