import pytest
from pydantic import ValidationError
from app.schemas import (
    IngestRequest, IngestAttachment, QueryRequest, QueryResponse, Source,
)


def test_ingest_request_minimal_no_attachments():
    req = IngestRequest(
        node_id=1234,
        lang="en",
        title="Senior Policy Analyst",
        url="/jobs/sr-policy",
        content_hash="sha1:abc",
        fields_text="Some body text",
        attachments=[],
    )
    assert req.node_id == 1234
    assert req.attachments == []


def test_ingest_request_with_attachments():
    req = IngestRequest(
        node_id=1, lang="fr", title="T", url="/u", content_hash="h",
        fields_text="x",
        attachments=[IngestAttachment(file_id=9, filename="a.pdf", url="http://x/a.pdf")],
    )
    assert req.attachments[0].filename == "a.pdf"


def test_ingest_request_rejects_invalid_lang():
    with pytest.raises(ValidationError):
        IngestRequest(node_id=1, lang="de", title="t", url="/u",
                      content_hash="h", fields_text="x", attachments=[])


def test_query_request_validates():
    q = QueryRequest(question="When does it close?", lang="en")
    assert q.question.startswith("When")


def test_query_request_rejects_too_long_question():
    with pytest.raises(ValidationError):
        QueryRequest(question="x" * 1001, lang="en")


def test_query_response_shape():
    r = QueryResponse(
        answer="A",
        fallback=False,
        sources=[Source(node_id=1, title="T", url="/u", score=0.8)],
    )
    assert r.fallback is False
    assert r.sources[0].score == 0.8
