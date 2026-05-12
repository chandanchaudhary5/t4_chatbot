from app.chunking import chunk_text
from app.extract import extract_text_from_pdf_bytes
from app.schemas import IngestRequest


async def ingest_document(req: IngestRequest, store, ollama,
                          fetch_attachment, settings) -> int:
    """Index a single (node_id, lang) tuple. Returns # of chunks indexed."""
    # Step 1: clean slate for this translation.
    store.delete_by_node(node_id=req.node_id, lang=req.lang)

    chunks: list[tuple[str, dict]] = []  # (text, metadata)

    # Step 2: chunk the structured-fields + body text.
    node_chunks = chunk_text(req.fields_text, settings.chunk_size, settings.chunk_overlap)
    for i, c in enumerate(node_chunks):
        chunks.append((c, {
            "node_id": req.node_id, "lang": req.lang,
            "title": req.title, "url": req.url,
            "source_type": "node", "chunk_index": i,
            "content_hash": req.content_hash,
        }))

    # Step 3: chunk each attachment.
    max_bytes = settings.max_attachment_mb * 1024 * 1024
    for att in req.attachments:
        ct, data = await fetch_attachment(att.url)
        if data is None or len(data) > max_bytes:
            continue
        if ct == "application/pdf" or att.filename.lower().endswith(".pdf"):
            text = extract_text_from_pdf_bytes(data)
        else:
            try:
                text = data.decode("utf-8", errors="ignore")
            except Exception:
                continue
        att_chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
        for i, c in enumerate(att_chunks):
            chunks.append((c, {
                "node_id": req.node_id, "lang": req.lang,
                "title": req.title, "url": req.url,
                "source_type": "attachment", "filename": att.filename,
                "chunk_index": i, "content_hash": req.content_hash,
            }))

    if not chunks:
        return 0

    # Step 4: embed in one batch.
    docs = [c[0] for c in chunks]
    vectors = await ollama.embed_batch(docs)

    # Step 5: upsert.
    ids = []
    for c, m in chunks:
        suffix = f"{m['source_type']}:{m.get('filename', '')}:{m['chunk_index']}"
        ids.append(f"{req.node_id}:{req.lang}:{suffix}")
    store.upsert(
        ids=ids, embeddings=vectors, documents=docs,
        metadatas=[c[1] for c in chunks],
    )
    return len(chunks)
