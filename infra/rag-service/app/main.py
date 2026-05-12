import logging
from typing import Awaitable, Callable, Optional, Tuple
import httpx
from fastapi import Depends, FastAPI, HTTPException, status

from app.config import Settings, get_settings
from app.embeddings import OllamaClient
from app.ingest import ingest_document
from app.retrieve import answer_query
from app.schemas import (
    HealthResponse, IngestRequest, IngestResponse, QueryRequest, QueryResponse,
)
from app.vectorstore import VectorStore

import chromadb

log = logging.getLogger("t4_chatbot.sidecar")

app = FastAPI(title="t4_chatbot RAG sidecar", version="0.1.0")


# --- Dependency factories (overridable in tests) ----------------------------

_store_singleton: Optional[VectorStore] = None
_ollama_singleton: Optional[OllamaClient] = None


def get_store(settings: Settings = Depends(get_settings)) -> VectorStore:
    global _store_singleton
    if _store_singleton is None:
        client = chromadb.HttpClient(host=settings.chroma_url.replace("http://", "").split(":")[0],
                                     port=int(settings.chroma_url.rsplit(":", 1)[1]))
        _store_singleton = VectorStore(client=client, collection_name=settings.chroma_collection)
    return _store_singleton


def get_ollama(settings: Settings = Depends(get_settings)) -> OllamaClient:
    global _ollama_singleton
    if _ollama_singleton is None:
        _ollama_singleton = OllamaClient(
            base_url=settings.ollama_url,
            embedding_model=settings.embedding_model,
            llm_model=settings.llm_model,
        )
    return _ollama_singleton


async def _default_fetch_attachment(url: str) -> Tuple[str, Optional[bytes]]:
    try:
        async with httpx.AsyncClient(timeout=30.0) as c:
            r = await c.get(url)
            if r.status_code != 200:
                return ("", None)
            return (r.headers.get("content-type", ""), r.content)
    except Exception as exc:
        log.warning("attachment fetch failed url=%s err=%s", url, exc)
        return ("", None)


def get_fetch_attachment() -> Callable[[str], Awaitable[Tuple[str, Optional[bytes]]]]:
    return _default_fetch_attachment


# --- Routes -----------------------------------------------------------------

@app.get("/health", response_model=HealthResponse)
async def health(
    settings: Settings = Depends(get_settings),
    ollama: OllamaClient = Depends(get_ollama),
):
    ollama_ok = await ollama.health()
    chroma_ok = False
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{settings.chroma_url}/api/v1/heartbeat")
            chroma_ok = r.status_code == 200
    except Exception:
        chroma_ok = False
    return HealthResponse(
        status="ok" if ollama_ok and chroma_ok else "degraded",
        ollama="ok" if ollama_ok else "down",
        chroma="ok" if chroma_ok else "down",
    )


@app.post("/query", response_model=QueryResponse)
async def query(
    req: QueryRequest,
    settings: Settings = Depends(get_settings),
    store: VectorStore = Depends(get_store),
    ollama: OllamaClient = Depends(get_ollama),
):
    try:
        result = await answer_query(req.question, lang=req.lang,
                                    store=store, ollama=ollama, settings=settings)
    except RuntimeError as exc:
        log.error("query failed err=%s", exc)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail={"error_code": "rag_unavailable", "message": str(exc)})
    return QueryResponse(**result)


@app.post("/ingest", response_model=IngestResponse)
async def ingest(
    req: IngestRequest,
    settings: Settings = Depends(get_settings),
    store: VectorStore = Depends(get_store),
    ollama: OllamaClient = Depends(get_ollama),
    fetch_attachment = Depends(get_fetch_attachment),
):
    n = await ingest_document(req, store=store, ollama=ollama,
                              fetch_attachment=fetch_attachment, settings=settings)
    return IngestResponse(node_id=req.node_id, lang=req.lang, chunks_indexed=n)


@app.delete("/ingest/{node_id}/{lang}", status_code=204)
async def delete_doc(
    node_id: int,
    lang: str,
    store: VectorStore = Depends(get_store),
):
    if lang not in ("en", "fr"):
        raise HTTPException(status_code=422, detail="lang must be 'en' or 'fr'")
    store.delete_by_node(node_id=node_id, lang=lang)
    return None
