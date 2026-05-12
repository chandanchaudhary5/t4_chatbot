from app.chunking import chunk_text


def test_short_text_yields_one_chunk():
    chunks = chunk_text("hello world", size=800, overlap=100)
    assert chunks == ["hello world"]


def test_long_text_splits_with_overlap():
    text = "a" * 2000
    chunks = chunk_text(text, size=800, overlap=100)
    # chunks 0..799, 700..1499, 1400..1999
    assert len(chunks) == 3
    assert len(chunks[0]) == 800
    assert chunks[0][-100:] == chunks[1][:100]


def test_strips_pure_whitespace_chunks():
    chunks = chunk_text("   \n   ", size=800, overlap=100)
    assert chunks == []


def test_overlap_zero_works():
    # Build text with distinct markers at chunk boundaries
    text = "chunk0" * 130 + "chunk1" * 70  # 1600 total chars, but with different patterns
    chunks = chunk_text(text, size=800, overlap=0)
    assert len(chunks) == 2
    assert chunks[0] != chunks[1]


def test_overlap_must_be_less_than_size():
    import pytest
    with pytest.raises(ValueError):
        chunk_text("x", size=100, overlap=100)
