import pytest
from app.vectorstore import VectorStore


_counter = 0


def make_store() -> VectorStore:
    # Use Chroma's ephemeral in-memory client for tests.
    # Each collection needs a unique name to avoid dimension conflicts.
    global _counter
    _counter += 1
    import chromadb
    client = chromadb.EphemeralClient()
    return VectorStore(client=client, collection_name=f"job_positions_test_{_counter}")


def test_upsert_and_query_returns_inserted():
    store = make_store()
    store.upsert(
        ids=["1:en:0", "1:en:1"],
        embeddings=[[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
        documents=["chunk 0 text", "chunk 1 text"],
        metadatas=[
            {"node_id": 1, "lang": "en", "title": "Job A", "url": "/a",
             "source_type": "node", "chunk_index": 0},
            {"node_id": 1, "lang": "en", "title": "Job A", "url": "/a",
             "source_type": "node", "chunk_index": 1},
        ],
    )
    results = store.query(embedding=[0.1, 0.2, 0.3], top_k=2, where={"lang": "en"})
    assert len(results) == 2
    # cosine: identical vector should score very close to 1.0
    assert results[0]["similarity"] > 0.99


def test_delete_by_node_and_lang_removes_only_matching():
    store = make_store()
    store.upsert(
        ids=["1:en:0", "1:fr:0", "2:en:0"],
        embeddings=[[0.1, 0.0, 0.0], [0.0, 0.1, 0.0], [0.0, 0.0, 0.1]],
        documents=["a", "b", "c"],
        metadatas=[
            {"node_id": 1, "lang": "en"}, {"node_id": 1, "lang": "fr"},
            {"node_id": 2, "lang": "en"},
        ],
    )
    store.delete_by_node(node_id=1, lang="en")
    remaining = store.query(embedding=[0.1, 0.0, 0.0], top_k=10, where=None)
    docs = [r["document"] for r in remaining]
    assert "a" not in docs
    assert "b" in docs and "c" in docs


def test_query_filters_by_lang():
    store = make_store()
    store.upsert(
        ids=["1:en:0", "1:fr:0"],
        embeddings=[[0.1, 0.0], [0.1, 0.0]],
        documents=["english doc", "french doc"],
        metadatas=[{"node_id": 1, "lang": "en"}, {"node_id": 1, "lang": "fr"}],
    )
    results = store.query(embedding=[0.1, 0.0], top_k=5, where={"lang": "fr"})
    assert len(results) == 1
    assert results[0]["document"] == "french doc"
