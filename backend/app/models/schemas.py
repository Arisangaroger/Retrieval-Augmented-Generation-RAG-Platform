from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ChunkStrategy(str, Enum):
    RECURSIVE = "recursive"
    FIXED = "fixed"
    SEMANTIC = "semantic"


class LLMProvider(str, Enum):
    OPENAI = "openai"
    OLLAMA = "ollama"
    MOCK = "mock"


# --- Collection ---

class CollectionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = ""
    chunk_size: int = Field(default=512, ge=100, le=4096)
    chunk_overlap: int = Field(default=64, ge=0, le=512)
    chunk_strategy: ChunkStrategy = ChunkStrategy.RECURSIVE


class CollectionResponse(BaseModel):
    id: str
    name: str
    description: str
    document_count: int
    chunk_count: int
    chunk_size: int
    chunk_overlap: int
    chunk_strategy: str
    created_at: datetime
    updated_at: datetime


class CollectionListResponse(BaseModel):
    collections: list[CollectionResponse]
    total: int


# --- Document ---

class DocumentResponse(BaseModel):
    id: str
    collection_id: str
    filename: str
    file_type: str
    file_size: int
    chunk_count: int
    status: str
    created_at: datetime
    metadata: dict[str, Any] = {}


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
    total: int


class IngestionResult(BaseModel):
    document_id: str
    filename: str
    chunks_created: int
    status: str
    message: str


# --- Chat ---

class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    collection_id: str
    conversation_id: str | None = None
    history: list[ChatMessage] = []
    top_k: int | None = None
    stream: bool = False
    include_sources: bool = True


class SourceCitation(BaseModel):
    document_id: str
    document_name: str
    chunk_id: str
    content: str
    score: float
    page: int | None = None
    metadata: dict[str, Any] = {}


class ChatResponse(BaseModel):
    answer: str
    conversation_id: str
    sources: list[SourceCitation] = []
    model: str
    tokens_used: int | None = None
    retrieval_time_ms: float
    generation_time_ms: float


# --- Search ---

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    collection_id: str
    top_k: int = Field(default=5, ge=1, le=20)
    hybrid: bool = True


class SearchResult(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    content: str
    score: float
    metadata: dict[str, Any] = {}


class SearchResponse(BaseModel):
    results: list[SearchResult]
    query: str
    total: int
    search_time_ms: float


# --- Settings ---

class PlatformSettings(BaseModel):
    llm_provider: LLMProvider
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    top_k: int
    hybrid_search: bool
    rerank_enabled: bool


class HealthResponse(BaseModel):
    status: str
    version: str
    llm_provider: str
    embedding_model: str
    collections_count: int
