"""RAG pipeline: retrieve, rerank, and generate."""

import time
import uuid
from collections.abc import AsyncGenerator

from app.config import get_settings
from app.core.llm import RAG_SYSTEM_PROMPT, get_llm
from app.models.schemas import ChatResponse, SourceCitation
from app.services.reranker import get_reranker
from app.services.vector_store import RetrievedChunk, get_vector_store


class RAGPipeline:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.vector_store = get_vector_store()
        self.reranker = get_reranker()
        self.llm = get_llm()

    def _build_context(self, chunks: list[RetrievedChunk]) -> str:
        if not chunks:
            return "No relevant documents found in the knowledge base."
        parts = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk.document_name or chunk.document_id
            parts.append(f"[Source {i}: {source}]\n{chunk.content}")
        return "\n\n---\n\n".join(parts)

    def _chunks_to_sources(self, chunks: list[RetrievedChunk]) -> list[SourceCitation]:
        return [
            SourceCitation(
                document_id=c.document_id,
                document_name=c.document_name,
                chunk_id=c.chunk_id,
                content=c.content[:500],
                score=round(c.score, 4),
                page=c.metadata.get("page"),
                metadata={
                    k: v
                    for k, v in c.metadata.items()
                    if k not in ("document_id", "document_name")
                },
            )
            for c in chunks
        ]

    async def retrieve(
        self,
        query: str,
        collection_id: str,
        top_k: int | None = None,
    ) -> tuple[list[RetrievedChunk], float]:
        start = time.perf_counter()
        k = top_k or self.settings.top_k

        chunks = self.vector_store.search(
            collection_id=collection_id,
            query=query,
            top_k=k * 2,
            hybrid=self.settings.hybrid_search,
        )

        if self.settings.rerank_enabled and chunks:
            chunks = self.reranker.rerank(query, chunks, top_k=k)
        else:
            chunks = chunks[:k]

        elapsed = (time.perf_counter() - start) * 1000
        return chunks, elapsed

    async def chat(
        self,
        message: str,
        collection_id: str,
        history: list[dict] | None = None,
        top_k: int | None = None,
        conversation_id: str | None = None,
    ) -> ChatResponse:
        conv_id = conversation_id or str(uuid.uuid4())
        chunks, retrieval_ms = await self.retrieve(message, collection_id, top_k)
        context = self._build_context(chunks)

        messages = [{"role": "system", "content": RAG_SYSTEM_PROMPT.format(context=context)}]
        if history:
            messages.extend(history[-6:])
        messages.append({"role": "user", "content": message})

        gen_start = time.perf_counter()
        answer, tokens = await self.llm.generate(messages)
        generation_ms = (time.perf_counter() - gen_start) * 1000

        return ChatResponse(
            answer=answer,
            conversation_id=conv_id,
            sources=self._chunks_to_sources(chunks),
            model=self.llm.model_name,
            tokens_used=tokens,
            retrieval_time_ms=round(retrieval_ms, 2),
            generation_time_ms=round(generation_ms, 2),
        )

    async def chat_stream(
        self,
        message: str,
        collection_id: str,
        history: list[dict] | None = None,
        top_k: int | None = None,
    ) -> AsyncGenerator[str | dict, None]:
        chunks, retrieval_ms = await self.retrieve(message, collection_id, top_k)
        context = self._build_context(chunks)

        yield {
            "type": "metadata",
            "sources": [s.model_dump() for s in self._chunks_to_sources(chunks)],
            "retrieval_time_ms": round(retrieval_ms, 2),
            "model": self.llm.model_name,
        }

        messages = [{"role": "system", "content": RAG_SYSTEM_PROMPT.format(context=context)}]
        if history:
            messages.extend(history[-6:])
        messages.append({"role": "user", "content": message})

        async for token in self.llm.stream(messages):
            yield {"type": "token", "content": token}

        yield {"type": "done"}


_rag_pipeline: RAGPipeline | None = None


def get_rag_pipeline() -> RAGPipeline:
    global _rag_pipeline
    if _rag_pipeline is None:
        _rag_pipeline = RAGPipeline()
    return _rag_pipeline
