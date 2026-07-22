from datetime import datetime

from fastapi import APIRouter

from app.config import get_settings
from app.services.ingestion import get_ingestion_service
from app.models.schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    settings = get_settings()
    ingestion = get_ingestion_service()
    collections = ingestion.list_collections()
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        llm_provider=settings.llm_provider,
        embedding_model=settings.embedding_model,
        collections_count=len(collections),
    )


@router.get("/settings")
async def get_platform_settings():
    settings = get_settings()
    return {
        "llm_provider": settings.llm_provider,
        "embedding_model": settings.embedding_model,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "top_k": settings.top_k,
        "hybrid_search": settings.hybrid_search,
        "rerank_enabled": settings.rerank_enabled,
        "supported_formats": [".pdf", ".txt", ".md", ".docx", ".html", ".json"],
    }
