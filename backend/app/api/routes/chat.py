import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.models.schemas import ChatRequest, ChatResponse, SearchRequest, SearchResponse, SearchResult
from app.services.ingestion import get_ingestion_service
from app.core.rag import get_rag_pipeline

router = APIRouter(tags=["Chat & Search"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    ingestion = get_ingestion_service()
    if not ingestion.get_collection(request.collection_id):
        raise HTTPException(status_code=404, detail="Collection not found")

    pipeline = get_rag_pipeline()
    history = [{"role": m.role, "content": m.content} for m in request.history]

    if request.stream:
        async def event_stream():
            async for item in pipeline.chat_stream(
                message=request.message,
                collection_id=request.collection_id,
                history=history,
                top_k=request.top_k,
            ):
                yield f"data: {json.dumps(item)}\n\n"

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
        )

    return await pipeline.chat(
        message=request.message,
        collection_id=request.collection_id,
        history=history,
        top_k=request.top_k,
        conversation_id=request.conversation_id,
    )


@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    import time

    ingestion = get_ingestion_service()
    if not ingestion.get_collection(request.collection_id):
        raise HTTPException(status_code=404, detail="Collection not found")

    pipeline = get_rag_pipeline()
    start = time.perf_counter()
    chunks, _ = await pipeline.retrieve(
        query=request.query,
        collection_id=request.collection_id,
        top_k=request.top_k,
    )
    elapsed = (time.perf_counter() - start) * 1000

    results = [
        SearchResult(
            chunk_id=c.chunk_id,
            document_id=c.document_id,
            document_name=c.document_name,
            content=c.content,
            score=round(c.score, 4),
            metadata=c.metadata,
        )
        for c in chunks
    ]

    return SearchResponse(
        results=results,
        query=request.query,
        total=len(results),
        search_time_ms=round(elapsed, 2),
    )
