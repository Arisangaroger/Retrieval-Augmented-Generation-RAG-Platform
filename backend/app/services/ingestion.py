"""Document parsing and ingestion pipeline."""

import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import aiofiles
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from markdown import markdown
from pypdf import PdfReader

from app.config import get_settings
from app.services.chunking import get_chunker


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".docx", ".html", ".htm", ".json"}


class DocumentParser:
    @staticmethod
    def parse_pdf(file_path: Path) -> tuple[str, dict]:
        reader = PdfReader(str(file_path))
        pages: list[str] = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if text.strip():
                pages.append(f"[Page {i + 1}]\n{text}")
        metadata = {"page_count": len(reader.pages), "format": "pdf"}
        return "\n\n".join(pages), metadata

    @staticmethod
    def parse_txt(file_path: Path) -> tuple[str, dict]:
        text = file_path.read_text(encoding="utf-8", errors="replace")
        return text, {"format": "txt"}

    @staticmethod
    def parse_markdown(file_path: Path) -> tuple[str, dict]:
        text = file_path.read_text(encoding="utf-8", errors="replace")
        return text, {"format": "markdown"}

    @staticmethod
    def parse_docx(file_path: Path) -> tuple[str, dict]:
        doc = DocxDocument(str(file_path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs), {"format": "docx", "paragraph_count": len(paragraphs)}

    @staticmethod
    def parse_html(file_path: Path) -> tuple[str, dict]:
        html = file_path.read_text(encoding="utf-8", errors="replace")
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        return text, {"format": "html"}

    @staticmethod
    def parse_json(file_path: Path) -> tuple[str, dict]:
        data = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            texts = []
            for item in data:
                if isinstance(item, dict):
                    texts.append(json.dumps(item, indent=2))
                else:
                    texts.append(str(item))
            return "\n\n".join(texts), {"format": "json", "item_count": len(data)}
        return json.dumps(data, indent=2), {"format": "json"}

    @classmethod
    def parse(cls, file_path: Path) -> tuple[str, dict]:
        ext = file_path.suffix.lower()
        parsers = {
            ".pdf": cls.parse_pdf,
            ".txt": cls.parse_txt,
            ".md": cls.parse_markdown,
            ".docx": cls.parse_docx,
            ".html": cls.parse_html,
            ".htm": cls.parse_html,
            ".json": cls.parse_json,
        }
        parser = parsers.get(ext)
        if not parser:
            raise ValueError(f"Unsupported file type: {ext}")
        return parser(file_path)


class IngestionService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.registry_path = self.settings.data_dir / "registry.json"
        self._registry: dict | None = None

    @property
    def registry(self) -> dict:
        if self._registry is None:
            if self.registry_path.exists():
                self._registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
            else:
                self._registry = {"collections": {}, "documents": {}}
        return self._registry

    def _save_registry(self) -> None:
        self.registry_path.write_text(
            json.dumps(self._registry, indent=2, default=str), encoding="utf-8"
        )

    def create_collection(
        self,
        name: str,
        description: str = "",
        chunk_size: int = 512,
        chunk_overlap: int = 64,
        chunk_strategy: str = "recursive",
    ) -> dict:
        collection_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        collection = {
            "id": collection_id,
            "name": name,
            "description": description,
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
            "chunk_strategy": chunk_strategy,
            "document_count": 0,
            "chunk_count": 0,
            "created_at": now,
            "updated_at": now,
        }
        self.registry["collections"][collection_id] = collection
        self._save_registry()
        return collection

    def get_collection(self, collection_id: str) -> dict | None:
        return self.registry["collections"].get(collection_id)

    def list_collections(self) -> list[dict]:
        return list(self.registry["collections"].values())

    def delete_collection(self, collection_id: str) -> bool:
        if collection_id not in self.registry["collections"]:
            return False
        doc_ids = [
            d["id"]
            for d in self.registry["documents"].values()
            if d["collection_id"] == collection_id
        ]
        for doc_id in doc_ids:
            del self.registry["documents"][doc_id]
        del self.registry["collections"][collection_id]
        self._save_registry()
        return True

    def list_documents(self, collection_id: str) -> list[dict]:
        return [
            d for d in self.registry["documents"].values() if d["collection_id"] == collection_id
        ]

    def get_document(self, document_id: str) -> dict | None:
        return self.registry["documents"].get(document_id)

    async def ingest_file(
        self,
        collection_id: str,
        filename: str,
        content: bytes,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        chunk_strategy: str | None = None,
    ) -> dict:
        collection = self.get_collection(collection_id)
        if not collection:
            raise ValueError(f"Collection not found: {collection_id}")

        ext = Path(filename).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {ext}. Supported: {SUPPORTED_EXTENSIONS}")

        document_id = str(uuid.uuid4())
        upload_dir = self.settings.uploads_dir / collection_id
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = upload_dir / f"{document_id}{ext}"

        async with aiofiles.open(file_path, "wb") as f:
            await f.write(content)

        text, parse_meta = DocumentParser.parse(file_path)
        if not text.strip():
            raise ValueError("Document contains no extractable text")

        strategy = chunk_strategy or collection.get("chunk_strategy", "recursive")
        size = chunk_size or collection.get("chunk_size", 512)
        overlap = chunk_overlap or collection.get("chunk_overlap", 64)

        chunker = get_chunker(strategy, size, overlap)
        base_meta = {
            "document_id": document_id,
            "document_name": filename,
            "collection_id": collection_id,
            "file_type": ext.lstrip("."),
        }
        chunks = chunker.chunk(text, base_meta)

        now = datetime.now(timezone.utc).isoformat()
        document = {
            "id": document_id,
            "collection_id": collection_id,
            "filename": filename,
            "file_type": ext.lstrip("."),
            "file_size": len(content),
            "file_path": str(file_path),
            "chunk_count": len(chunks),
            "status": "indexed",
            "created_at": now,
            "metadata": parse_meta,
            "content_hash": hashlib.sha256(text.encode()).hexdigest()[:16],
        }
        self.registry["documents"][document_id] = document
        collection["document_count"] = collection.get("document_count", 0) + 1
        collection["chunk_count"] = collection.get("chunk_count", 0) + len(chunks)
        collection["updated_at"] = now
        self._save_registry()

        return {"document": document, "chunks": chunks}

    def delete_document(self, document_id: str) -> bool:
        doc = self.registry["documents"].get(document_id)
        if not doc:
            return False
        collection = self.registry["collections"].get(doc["collection_id"])
        if collection:
            collection["document_count"] = max(0, collection.get("document_count", 1) - 1)
            collection["chunk_count"] = max(0, collection.get("chunk_count", 0) - doc["chunk_count"])
            collection["updated_at"] = datetime.now(timezone.utc).isoformat()
        file_path = Path(doc.get("file_path", ""))
        if file_path.exists():
            file_path.unlink()
        del self.registry["documents"][document_id]
        self._save_registry()
        return True


_ingestion_service: IngestionService | None = None


def get_ingestion_service() -> IngestionService:
    global _ingestion_service
    if _ingestion_service is None:
        _ingestion_service = IngestionService()
    return _ingestion_service
