import os
import pytest
from app.config import Settings


def test_settings_defaults(monkeypatch):
    # Wipe relevant env vars so defaults kick in.
    for k in ["OLLAMA_URL", "CHROMA_URL", "LLM_MODEL", "EMBEDDING_MODEL",
              "CHROMA_COLLECTION", "CHUNK_SIZE", "CHUNK_OVERLAP",
              "RETRIEVAL_TOP_K", "SIMILARITY_THRESHOLD",
              "SUPPORT_FALLBACK_MESSAGE_EN", "SUPPORT_FALLBACK_MESSAGE_FR",
              "MAX_ATTACHMENT_MB", "LOG_LEVEL", "LOG_QUESTIONS"]:
        monkeypatch.delenv(k, raising=False)

    s = Settings()
    assert s.ollama_url == "http://ollama:11434"
    assert s.chroma_url == "http://chroma:8000"
    assert s.llm_model == "llama3.2:3b"
    assert s.embedding_model == "bge-m3"
    assert s.chroma_collection == "job_positions"
    assert s.chunk_size == 800
    assert s.chunk_overlap == 100
    assert s.retrieval_top_k == 5
    assert s.similarity_threshold == 0.55
    assert s.support_fallback_message_en == "Please contact support@gov.nu.ca"
    assert "support@gov.nu.ca" in s.support_fallback_message_fr
    assert s.max_attachment_mb == 10
    assert s.log_level == "INFO"
    assert s.log_questions is False


def test_settings_override_from_env(monkeypatch):
    monkeypatch.setenv("OLLAMA_URL", "http://aws-ollama:11434")
    monkeypatch.setenv("CHROMA_URL", "http://aws-chroma:8000")
    monkeypatch.setenv("SIMILARITY_THRESHOLD", "0.7")
    s = Settings()
    assert s.ollama_url == "http://aws-ollama:11434"
    assert s.chroma_url == "http://aws-chroma:8000"
    assert s.similarity_threshold == 0.7
