from datetime import datetime

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models.schemas import DocumentListResponse, DocumentResponse, IngestionResult
from app.services.ingestion import SUPPORTED_EXTENSIONS, get_ingestion_service
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/documents", tags=["Documents"])


def _to_response(doc: dict) -> DocumentResponse:
    return DocumentResponse(
        id=doc["id"],
        collection_id=doc["collection_id"],
        filename=doc["filename"],
        file_type=doc["file_type"],
        file_size=doc["file_size"],
        chunk_count=doc["chunk_count"],
        status=doc["status"],
        created_at=datetime.fromisoformat(doc["created_at"]),
        metadata=doc.get("metadata", {}),
    )


@router.get("/collection/{collection_id}", response_model=DocumentListResponse)
async def list_documents(collection_id: str):
    ingestion = get_ingestion_service()
    if not ingestion.get_collection(collection_id):
        raise HTTPException(status_code=404, detail="Collection not found")
    docs = ingestion.list_documents(collection_id)
    return DocumentListResponse(
        documents=[_to_response(d) for d in docs],
        total=len(docs),
    )


@router.post("/upload/{collection_id}", response_model=IngestionResult)
async def upload_document(
    collection_id: str,
    file: UploadFile = File(...),
):
    ingestion = get_ingestion_service()
    if not ingestion.get_collection(collection_id):
        raise HTTPException(status_code=404, detail="Collection not found")

    filename = file.filename or "unnamed"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported: {sorted(SUPPORTED_EXTENSIONS)}",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file")

    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 50MB)")

    try:
        result = await ingestion.ingest_file(collection_id, filename, content)
        chunks_added = get_vector_store().add_chunks(
            collection_id,
            result["chunks"],
            result["document"]["id"],
        )
        doc = result["document"]
        return IngestionResult(
            document_id=doc["id"],
            filename=filename,
            chunks_created=chunks_added,
            status="success",
            message=f"Successfully indexed {chunks_added} chunks from {filename}",
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {e}")


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str):
    ingestion = get_ingestion_service()
    doc = ingestion.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    get_vector_store().delete_document_chunks(doc["collection_id"], document_id)
    ingestion.delete_document(document_id)
