FALLBACK_SENTINEL = "<<<SUPPORT_FALLBACK>>>"


def build_system_prompt(lang: str) -> str:
    lang_name = {"en": "English", "fr": "French"}[lang]
    return (
        "You are a helpful assistant for Nunavut government job postings. "
        "Answer ONLY using facts found in the CONTEXT section. "
        "Do not invent facts. Do not use prior knowledge. "
        f"Respond in {lang_name}. "
        f"If the answer is not in the CONTEXT, output exactly: {FALLBACK_SENTINEL}"
    )


def build_user_prompt(question: str, chunks: list[dict]) -> str:
    blocks = []
    for i, ch in enumerate(chunks, 1):
        meta = ch.get("metadata") or {}
        title = meta.get("title", "Untitled")
        url = meta.get("url", "")
        blocks.append(f"[{i}] {title} ({url})\n{ch['document']}")
    context = "\n\n".join(blocks) if blocks else "(no context)"
    return f"CONTEXT:\n{context}\n\nQUESTION: {question}"


def is_fallback(answer: str) -> bool:
    # Lenient match: small LLMs frequently emit minor format drift like
    # `<<<SUPPORT_FALLBACK >>>` (extra space) or `<< SUPPORT_FALLBACK >>`.
    # Catch any answer whose stripped uppercase form contains the core token.
    return "SUPPORT_FALLBACK" in (answer or "").upper()
