"""Lightweight file-based vector store with BM25 hybrid search."""

import json
import uuid
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

from app.config import get_settings
from app.core.embeddings import get_embedding_service


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_name: str
    content: str
    score: float
    metadata: dict


class VectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        self.store_dir = settings.data_dir / "vectors"
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.embedding_service = get_embedding_service()
        self._cache: dict[str, dict] = {}

    def _collection_path(self, collection_id: str) -> Path:
        return self.store_dir / collection_id

    def _load(self, collection_id: str) -> dict:
        if collection_id in self._cache:
            return self._cache[collection_id]

        path = self._collection_path(collection_id)
        meta_file = path / "metadata.json"
        emb_file = path / "embeddings.npy"

        if meta_file.exists() and emb_file.exists():
            with open(meta_file, encoding="utf-8") as f:
                metadata = json.load(f)
            embeddings = np.load(emb_file)
        else:
            metadata = {"chunks": []}
            embeddings = np.empty((0, get_settings().embedding_dimension))

        store = {"metadata": metadata, "embeddings": embeddings}
        self._cache[collection_id] = store
        return store

    def _save(self, collection_id: str) -> None:
        store = self._cache.get(collection_id)
        if not store:
            return
        path = self._collection_path(collection_id)
        path.mkdir(parents=True, exist_ok=True)
        with open(path / "metadata.json", "w", encoding="utf-8") as f:
            json.dump(store["metadata"], f, indent=2)
        np.save(path / "embeddings.npy", store["embeddings"])

    def get_or_create(self, collection_id: str) -> dict:
        return self._load(collection_id)

    def delete_collection(self, collection_id: str) -> None:
        self._cache.pop(collection_id, None)
        path = self._collection_path(collection_id)
        if path.exists():
            import shutil
            shutil.rmtree(path)

    def add_chunks(
        self,
        collection_id: str,
        chunks: list[dict],
        document_id: str,
    ) -> int:
        if not chunks:
            return 0

        store = self._load(collection_id)
        texts = [c["content"] for c in chunks]
        new_embeddings = np.array(self.embedding_service.embed_texts(texts))

        for i, chunk in enumerate(chunks):
            chunk_id = f"{document_id}_{i}_{uuid.uuid4().hex[:8]}"
            meta = {
                **chunk.get("metadata", {}),
                "document_id": document_id,
                "document_name": chunk.get("metadata", {}).get("document_name", ""),
                "chunk_id": chunk_id,
                "content": chunk["content"],
            }
            store["metadata"]["chunks"].append(meta)

        if store["embeddings"].size == 0:
            store["embeddings"] = new_embeddings
        else:
            store["embeddings"] = np.vstack([store["embeddings"], new_embeddings])

        self._save(collection_id)
        return len(chunks)

    def delete_document_chunks(self, collection_id: str, document_id: str) -> None:
        store = self._load(collection_id)
        chunks = store["metadata"]["chunks"]
        keep_indices = [i for i, c in enumerate(chunks) if c.get("document_id") != document_id]
        store["metadata"]["chunks"] = [chunks[i] for i in keep_indices]
        if keep_indices:
            store["embeddings"] = store["embeddings"][keep_indices]
        else:
            store["embeddings"] = np.empty((0, get_settings().embedding_dimension))
        self._save(collection_id)

    def _vector_search(
        self,
        collection_id: str,
        query: str,
        top_k: int,
    ) -> list[RetrievedChunk]:
        store = self._load(collection_id)
        chunks = store["metadata"]["chunks"]
        embeddings = store["embeddings"]

        if len(chunks) == 0:
            return []

        query_emb = np.array(self.embedding_service.embed_query(query))
        norms = np.linalg.norm(embeddings, axis=1) * np.linalg.norm(query_emb)
        similarities = np.dot(embeddings, query_emb) / (norms + 1e-10)

        top_indices = np.argsort(similarities)[::-1][:top_k]
        results: list[RetrievedChunk] = []
        for idx in top_indices:
            c = chunks[idx]
            results.append(
                RetrievedChunk(
                    chunk_id=c["chunk_id"],
                    document_id=c.get("document_id", ""),
                    document_name=c.get("document_name", ""),
                    content=c["content"],
                    score=float(similarities[idx]),
                    metadata={k: v for k, v in c.items() if k not in ("chunk_id", "content")},
                )
            )
        return results

    def _bm25_search(
        self,
        collection_id: str,
        query: str,
        top_k: int,
    ) -> list[RetrievedChunk]:
        store = self._load(collection_id)
        chunks = store["metadata"]["chunks"]
        if not chunks:
            return []

        tokenized = [c["content"].lower().split() for c in chunks]
        bm25 = BM25Okapi(tokenized)
        scores = bm25.get_scores(query.lower().split())

        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        max_score = max((s for _, s in ranked), default=1.0) or 1.0

        results: list[RetrievedChunk] = []
        for idx, score in ranked:
            if score <= 0:
                continue
            c = chunks[idx]
            results.append(
                RetrievedChunk(
                    chunk_id=c["chunk_id"],
                    document_id=c.get("document_id", ""),
                    document_name=c.get("document_name", ""),
                    content=c["content"],
                    score=score / max_score,
                    metadata={k: v for k, v in c.items() if k not in ("chunk_id", "content")},
                )
            )
        return results

    def hybrid_search(
        self,
        collection_id: str,
        query: str,
        top_k: int = 5,
        vector_weight: float = 0.7,
        bm25_weight: float = 0.3,
    ) -> list[RetrievedChunk]:
        settings = get_settings()
        fetch_k = top_k * 3

        vector_results = self._vector_search(collection_id, query, fetch_k)
        bm25_results = self._bm25_search(collection_id, query, fetch_k)

        combined: dict[str, RetrievedChunk] = {}
        scores: dict[str, float] = {}

        for r in vector_results:
            combined[r.chunk_id] = r
            scores[r.chunk_id] = scores.get(r.chunk_id, 0) + r.score * vector_weight

        for r in bm25_results:
            if r.chunk_id not in combined:
                combined[r.chunk_id] = r
            scores[r.chunk_id] = scores.get(r.chunk_id, 0) + r.score * bm25_weight

        ranked_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        results: list[RetrievedChunk] = []
        for chunk_id in ranked_ids[:top_k]:
            chunk = combined[chunk_id]
            chunk.score = scores[chunk_id]
            if chunk.score >= settings.similarity_threshold:
                results.append(chunk)
        return results

    def search(
        self,
        collection_id: str,
        query: str,
        top_k: int = 5,
        hybrid: bool = True,
    ) -> list[RetrievedChunk]:
        settings = get_settings()
        if hybrid and settings.hybrid_search:
            return self.hybrid_search(collection_id, query, top_k)
        return self._vector_search(collection_id, query, top_k)

    def get_chunk_count(self, collection_id: str) -> int:
        store = self._load(collection_id)
        return len(store["metadata"]["chunks"])


_vector_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
