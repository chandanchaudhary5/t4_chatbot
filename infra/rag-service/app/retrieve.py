from app.prompt import build_system_prompt, build_user_prompt, is_fallback


def _dedupe_sources(chunks: list[dict]) -> list[dict]:
    """Per node_id, keep the highest-similarity chunk; preserve retrieval order."""
    seen: dict[int, dict] = {}
    for ch in chunks:
        m = ch["metadata"]
        nid = int(m["node_id"])
        if nid not in seen or ch["similarity"] > seen[nid]["score"]:
            seen[nid] = {
                "node_id": nid,
                "title": m.get("title", ""),
                "url": m.get("url", ""),
                "score": float(ch["similarity"]),
            }
    ordered_nids: list[int] = []
    for ch in chunks:
        nid = int(ch["metadata"]["node_id"])
        if nid not in ordered_nids:
            ordered_nids.append(nid)
    return [seen[n] for n in ordered_nids]


async def answer_query(question: str, lang: str, store, ollama, settings) -> dict:
    fallback_msg = (
        settings.support_fallback_message_fr if lang == "fr"
        else settings.support_fallback_message_en
    )
    fallback_response = {
        "answer": fallback_msg,
        "fallback": True,
        "sources": [],
    }

    [qvec] = await ollama.embed_batch([question])
    chunks = store.query(
        embedding=qvec,
        top_k=settings.retrieval_top_k,
        where={"lang": lang},
    )

    # Hard threshold: completely off-topic queries get the support fallback.
    if not chunks or chunks[0]["similarity"] < settings.similarity_threshold:
        return fallback_response

    sources = _dedupe_sources(chunks)

    # Retrieval mode (default): skip the LLM. Embeddings already identified
    # the relevant jobs; return them directly with a static header. Sub-second
    # responses, no hallucination, no sentinel parsing.
    if getattr(settings, "rag_mode", "retrieval") == "retrieval":
        header = (
            settings.retrieval_header_fr if lang == "fr"
            else settings.retrieval_header_en
        )
        return {"answer": header, "fallback": False, "sources": sources}

    # LLM mode: synthesize an English/French answer over the chunks.
    system = build_system_prompt(lang=lang)
    user = build_user_prompt(question=question, chunks=chunks)
    answer = await ollama.chat(system=system, user=user)
    if is_fallback(answer):
        return fallback_response
    return {"answer": answer, "fallback": False, "sources": sources}
