def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    if overlap >= size:
        raise ValueError("overlap must be less than size")
    if not text or not text.strip():
        return []
    if len(text) <= size:
        return [text]
    step = size - overlap
    out = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunk = text[start:end]
        if chunk.strip():
            out.append(chunk)
        if end == len(text):
            break
        start += step
    return out
