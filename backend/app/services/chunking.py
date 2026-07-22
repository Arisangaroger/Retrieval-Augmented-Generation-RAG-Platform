"""Document chunking strategies."""

import re
from abc import ABC, abstractmethod

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings


class BaseChunker(ABC):
    @abstractmethod
    def chunk(self, text: str, metadata: dict | None = None) -> list[dict]:
        pass


class RecursiveChunker(BaseChunker):
    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )

    def chunk(self, text: str, metadata: dict | None = None) -> list[dict]:
        meta = metadata or {}
        chunks = self.splitter.split_text(text)
        return [
            {
                "content": chunk,
                "metadata": {**meta, "chunk_index": i, "total_chunks": len(chunks)},
            }
            for i, chunk in enumerate(chunks)
        ]


class FixedChunker(BaseChunker):
    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk(self, text: str, metadata: dict | None = None) -> list[dict]:
        meta = metadata or {}
        chunks: list[dict] = []
        start = 0
        index = 0
        while start < len(text):
            end = start + self.chunk_size
            chunk_text = text[start:end]
            if chunk_text.strip():
                chunks.append(
                    {
                        "content": chunk_text.strip(),
                        "metadata": {**meta, "chunk_index": index},
                    }
                )
                index += 1
            start = end - self.chunk_overlap
            if start >= len(text):
                break
        for c in chunks:
            c["metadata"]["total_chunks"] = len(chunks)
        return chunks


class SemanticChunker(BaseChunker):
    """Split on paragraph/section boundaries when possible."""

    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk(self, text: str, metadata: dict | None = None) -> list[dict]:
        meta = metadata or {}
        sections = re.split(r"\n(?=#{1,3}\s|\d+\.\s)", text)
        if len(sections) <= 1:
            sections = re.split(r"\n{2,}", text)

        chunks: list[dict] = []
        buffer = ""
        for section in sections:
            section = section.strip()
            if not section:
                continue
            if len(buffer) + len(section) + 1 <= self.chunk_size:
                buffer = f"{buffer}\n\n{section}".strip() if buffer else section
            else:
                if buffer:
                    chunks.append({"content": buffer, "metadata": {**meta}})
                if len(section) > self.chunk_size:
                    fixed = FixedChunker(self.chunk_size, self.chunk_overlap)
                    sub_chunks = fixed.chunk(section, meta)
                    chunks.extend(sub_chunks)
                    buffer = ""
                else:
                    buffer = section

        if buffer:
            chunks.append({"content": buffer, "metadata": {**meta}})

        for i, c in enumerate(chunks):
            c["metadata"]["chunk_index"] = i
            c["metadata"]["total_chunks"] = len(chunks)
        return chunks


def get_chunker(
    strategy: str = "recursive",
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> BaseChunker:
    settings = get_settings()
    size = chunk_size or settings.chunk_size
    overlap = chunk_overlap or settings.chunk_overlap

    chunkers = {
        "recursive": RecursiveChunker,
        "fixed": FixedChunker,
        "semantic": SemanticChunker,
    }
    chunker_cls = chunkers.get(strategy, RecursiveChunker)
    return chunker_cls(size, overlap)
