from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, case_sensitive=False)

    ollama_url: str = "http://ollama:11434"
    chroma_url: str = "http://chroma:8000"
    llm_model: str = "llama3.2:3b"
    embedding_model: str = "bge-m3"
    chroma_collection: str = "job_positions"
    chunk_size: int = 800
    chunk_overlap: int = 100
    retrieval_top_k: int = 5
    similarity_threshold: float = 0.45
    # "retrieval" (default): skip the LLM, return top sources with a static
    # header. Sub-second responses, no hallucination, no sentinel-parsing
    # brittleness. "llm": full English-sentence synthesis via the LLM (slow
    # on CPU; see chat_timeout).
    rag_mode: str = "retrieval"
    retrieval_header_en: str = "Here are some job postings that might match:"
    retrieval_header_fr: str = "Voici quelques offres qui pourraient correspondre :"
    support_fallback_message_en: str = "Please contact support@gov.nu.ca"
    support_fallback_message_fr: str = "Veuillez contacter support@gov.nu.ca"
    max_attachment_mb: int = 10
    log_level: str = "INFO"
    log_questions: bool = False


def get_settings() -> Settings:
    return Settings()
