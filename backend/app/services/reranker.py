"""Cross-encoder re-ranking for improved retrieval quality."""

from app.config import get_settings
from app.services.vector_store import RetrievedChunk


class RerankerService:
    def __init__(self) -> None:
        self._model = None
        self._available = False
        self._try_load()

    def _try_load(self) -> None:
        try:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
            self._available = True
        except Exception:
            self._available = False

    def rerank(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        top_k: int | None = None,
    ) -> list[RetrievedChunk]:
        settings = get_settings()
        if not settings.rerank_enabled or not self._available or not chunks:
            return chunks[: top_k or settings.rerank_top_k]

        k = top_k or settings.rerank_top_k
        pairs = [[query, c.content] for c in chunks]
        scores = self._model.predict(pairs)

        ranked = sorted(
            zip(chunks, scores),
            key=lambda x: float(x[1]),
            reverse=True,
        )
        results: list[RetrievedChunk] = []
        for chunk, score in ranked[:k]:
            chunk.score = float(score)
            results.append(chunk)
        return results


_reranker: RerankerService | None = None


def get_reranker() -> RerankerService:
    global _reranker
    if _reranker is None:
        _reranker = RerankerService()
    return _reranker
