import pytest
from unittest.mock import AsyncMock, MagicMock
from app.ingest import ingest_document
from app.schemas import IngestRequest, IngestAttachment


def _settings(**over):
    from app.config import Settings
    s = Settings()
    s.chunk_size = 50
    s.chunk_overlap = 10
    s.max_attachment_mb = 10
    for k, v in over.items():
        setattr(s, k, v)
    return s


@pytest.mark.asyncio
async def test_ingest_no_attachments_chunks_and_upserts():
    req = IngestRequest(
        node_id=1, lang="en", title="T", url="/u", content_hash="h",
        fields_text="x" * 150, attachments=[],
    )
    store = MagicMock()
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]] * 4)  # 4 chunks
    fetcher = AsyncMock()  # not used since no attachments
    n = await ingest_document(req, store=store, ollama=ollama,
                              fetch_attachment=fetcher, settings=_settings())
    store.delete_by_node.assert_called_once_with(node_id=1, lang="en")
    store.upsert.assert_called_once()
    args, kwargs = store.upsert.call_args
    assert len(kwargs["ids"]) == n


@pytest.mark.asyncio
async def test_ingest_with_pdf_attachment(monkeypatch):
    req = IngestRequest(
        node_id=2, lang="fr", title="T", url="/u", content_hash="h",
        fields_text="short body",
        attachments=[IngestAttachment(file_id=10, filename="jd.pdf",
                                       url="http://x/jd.pdf")],
    )
    store = MagicMock()
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]] * 2)
    # Fetcher returns (content_type, bytes).
    fetcher = AsyncMock(return_value=("application/pdf", b"%PDF-fake"))
    # Patch extract_text_from_pdf_bytes to skip real PDF parsing.
    from app import ingest as ing
    monkeypatch.setattr(ing, "extract_text_from_pdf_bytes",
                        lambda _: "Extracted attachment text")
    n = await ingest_document(req, store=store, ollama=ollama,
                              fetch_attachment=fetcher, settings=_settings())
    assert n == 2
    metas = store.upsert.call_args.kwargs["metadatas"]
    source_types = [m["source_type"] for m in metas]
    assert "node" in source_types and "attachment" in source_types
    assert all(m["lang"] == "fr" for m in metas)


@pytest.mark.asyncio
async def test_ingest_skips_oversize_attachment(monkeypatch):
    req = IngestRequest(
        node_id=3, lang="en", title="T", url="/u", content_hash="h",
        fields_text="body",
        attachments=[IngestAttachment(file_id=10, filename="big.pdf", url="http://x/big.pdf")],
    )
    store = MagicMock()
    ollama = MagicMock()
    ollama.embed_batch = AsyncMock(return_value=[[0.1]])
    huge = b"%PDF-" + b"x" * (11 * 1024 * 1024)  # 11 MB > 10 MB default
    fetcher = AsyncMock(return_value=("application/pdf", huge))
    from app import ingest as ing
    monkeypatch.setattr(ing, "extract_text_from_pdf_bytes", lambda _: "should not be called")
    n = await ingest_document(req, store=store, ollama=ollama,
                              fetch_attachment=fetcher, settings=_settings())
    # Only the node text was indexed; oversize PDF skipped.
    metas = store.upsert.call_args.kwargs["metadatas"]
    assert all(m["source_type"] == "node" for m in metas)
