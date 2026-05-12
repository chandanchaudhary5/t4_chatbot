from app.prompt import build_system_prompt, build_user_prompt, is_fallback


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

    if not chunks or chunks[0]["similarity"] < settings.similarity_threshold:
        return fallback_response

    system = build_system_prompt(lang=lang)
    user = build_user_prompt(question=question, chunks=chunks)
    answer = await ollama.chat(system=system, user=user)

    if is_fallback(answer):
        return fallback_response

    # Dedupe sources by node_id; keep highest similarity per node.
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
    # Preserve original retrieval order (first seen first).
    ordered_nids = []
    for ch in chunks:
        nid = int(ch["metadata"]["node_id"])
        if nid not in ordered_nids:
            ordered_nids.append(nid)
    sources = [seen[n] for n in ordered_nids]

    return {"answer": answer, "fallback": False, "sources": sources}
