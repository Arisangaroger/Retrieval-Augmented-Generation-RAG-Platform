from datetime import datetime

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    CollectionCreate,
    CollectionListResponse,
    CollectionResponse,
)
from app.services.ingestion import get_ingestion_service
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/collections", tags=["Collections"])


def _to_response(col: dict) -> CollectionResponse:
    return CollectionResponse(
        id=col["id"],
        name=col["name"],
        description=col.get("description", ""),
        document_count=col.get("document_count", 0),
        chunk_count=col.get("chunk_count", 0),
        chunk_size=col.get("chunk_size", 512),
        chunk_overlap=col.get("chunk_overlap", 64),
        chunk_strategy=col.get("chunk_strategy", "recursive"),
        created_at=datetime.fromisoformat(col["created_at"]),
        updated_at=datetime.fromisoformat(col["updated_at"]),
    )


@router.get("", response_model=CollectionListResponse)
async def list_collections():
    ingestion = get_ingestion_service()
    collections = ingestion.list_collections()
    return CollectionListResponse(
        collections=[_to_response(c) for c in collections],
        total=len(collections),
    )


@router.post("", response_model=CollectionResponse, status_code=201)
async def create_collection(body: CollectionCreate):
    ingestion = get_ingestion_service()
    collection = ingestion.create_collection(
        name=body.name,
        description=body.description,
        chunk_size=body.chunk_size,
        chunk_overlap=body.chunk_overlap,
        chunk_strategy=body.chunk_strategy.value,
    )
    get_vector_store().get_or_create(collection["id"])
    return _to_response(collection)


@router.get("/{collection_id}", response_model=CollectionResponse)
async def get_collection(collection_id: str):
    ingestion = get_ingestion_service()
    collection = ingestion.get_collection(collection_id)
    if not collection:
        raise HTTPException(status_code=404, detail="Collection not found")
    return _to_response(collection)


@router.delete("/{collection_id}", status_code=204)
async def delete_collection(collection_id: str):
    ingestion = get_ingestion_service()
    if not ingestion.delete_collection(collection_id):
        raise HTTPException(status_code=404, detail="Collection not found")
    get_vector_store().delete_collection(collection_id)
