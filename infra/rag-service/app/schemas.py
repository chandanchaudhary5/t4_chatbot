from typing import Literal
from pydantic import BaseModel, Field

Lang = Literal["en", "fr"]


class IngestAttachment(BaseModel):
    file_id: int
    filename: str
    url: str


class IngestRequest(BaseModel):
    node_id: int
    lang: Lang
    title: str
    url: str
    content_hash: str
    fields_text: str
    attachments: list[IngestAttachment] = Field(default_factory=list)


class IngestResponse(BaseModel):
    node_id: int
    lang: Lang
    chunks_indexed: int


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    lang: Lang


class Source(BaseModel):
    node_id: int
    title: str
    url: str
    score: float


class QueryResponse(BaseModel):
    answer: str
    fallback: bool
    sources: list[Source] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    ollama: str
    chroma: str
