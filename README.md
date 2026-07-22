# RAG Platform — Retrieval-Augmented Generation

A production-ready **Retrieval-Augmented Generation (RAG)** platform with hybrid search, cross-encoder re-ranking, multi-format document ingestion, and a modern chat interface.

## Features

### Core RAG Pipeline
- **Document Ingestion** — PDF, TXT, Markdown, DOCX, HTML, JSON
- **Smart Chunking** — Recursive, fixed-size, and semantic (section-aware) strategies
- **Vector Embeddings** — Sentence-transformers (`all-MiniLM-L6-v2`) with persistent numpy vector store
- **Hybrid Search** — Dense vector similarity + BM25 keyword matching with score fusion
- **Cross-Encoder Re-ranking** — ms-marco-MiniLM for improved retrieval precision
- **Multi-LLM Support** — OpenAI, Ollama (local), or mock mode for development

### Web Application
- **RAG Chat** — Conversational Q&A with source citations and latency metrics
- **Knowledge Base Management** — Create collections, upload documents, drag-and-drop support
- **Semantic Search** — Direct hybrid search without LLM generation
- **Settings Dashboard** — Platform health, configuration overview

## Architecture

```
┌─────────────┐     ┌──────────────────────────────────────────────────┐
│   React UI  │────▶│              FastAPI Backend                      │
│  (Vite+TW)  │     │  ┌─────────┐  ┌──────────┐  ┌─────────────────┐  │
└─────────────┘     │  │ Ingest  │─▶│ Chunking │─▶│ Vector Store    │  │
                    │  └─────────┘  └──────────┘  │ (NumPy+BM25)    │  │
                    │                              └────────┬────────┘  │
                    │  ┌─────────┐  ┌──────────┐           │           │
                    │  │  Chat   │◀─│   RAG    │◀──────────┘           │
                    │  └─────────┘  │ Pipeline │  ┌──────────┐         │
                    │               └────┬─────┘  │ Reranker │         │
                    │                    │        └──────────┘         │
                    │               ┌────▼─────┐                        │
                    │               │   LLM    │ OpenAI / Ollama / Mock  │
                    │               └──────────┘                        │
                    └──────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- (Optional) Docker & Docker Compose
- (Optional) Ollama for local LLM inference

### 1. Backend Setup

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env  # macOS/Linux

uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

UI: http://localhost:5173

### 3. Docker (All-in-One)

```bash
docker-compose up --build
```

- Frontend: http://localhost:5173
- Backend: http://localhost:8000

## Configuration

Edit `backend/.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `mock` | `openai`, `ollama`, or `mock` |
| `OPENAI_API_KEY` | — | Required when using OpenAI |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `llama3.2` | Ollama model name |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformers model |
| `CHUNK_SIZE` | `512` | Max chunk size in characters |
| `CHUNK_OVERLAP` | `64` | Overlap between chunks |
| `TOP_K` | `5` | Number of chunks to retrieve |
| `HYBRID_SEARCH` | `true` | Enable vector + BM25 hybrid search |
| `RERANK_ENABLED` | `true` | Enable cross-encoder re-ranking |

## Usage Guide

### Step 1: Create a Knowledge Base
1. Open **Knowledge Bases** in the sidebar
2. Click **New Collection** and give it a name
3. Upload documents (PDF, TXT, MD, DOCX, HTML, JSON)

### Step 2: Chat with Your Documents
1. Go to **Chat**
2. Select your knowledge base from the dropdown
3. Ask questions — answers include source citations

### Step 3: Direct Search
Use the **Search** page for raw retrieval results without LLM generation.

## Sample Documents

Sample documents are included in `sample_documents/`:
- `introduction_to_rag.md` — RAG concepts and architecture
- `machine_learning_basics.txt` — ML fundamentals
- `ai_ethics.json` — Structured AI ethics guidelines

Upload these to a collection to try the platform immediately.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Platform health check |
| GET | `/api/settings` | Current configuration |
| GET | `/api/collections` | List knowledge bases |
| POST | `/api/collections` | Create knowledge base |
| DELETE | `/api/collections/{id}` | Delete knowledge base |
| GET | `/api/documents/collection/{id}` | List documents |
| POST | `/api/documents/upload/{id}` | Upload document |
| DELETE | `/api/documents/{id}` | Delete document |
| POST | `/api/chat` | RAG chat (with sources) |
| POST | `/api/search` | Hybrid semantic search |

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/routes/       # REST API endpoints
│   │   ├── core/             # Embeddings, LLM, RAG pipeline
│   │   ├── services/         # Ingestion, chunking, vector store, reranker
│   │   ├── models/           # Pydantic schemas
│   │   ├── config.py         # Settings management
│   │   └── main.py           # FastAPI application
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/       # UI components
│   │   ├── pages/            # Chat, Collections, Search, Settings
│   │   ├── services/         # API client
│   │   └── types/            # TypeScript interfaces
│   ├── package.json
│   └── Dockerfile
├── sample_documents/         # Demo content
├── docker-compose.yml
└── README.md
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, Python 3.11 |
| Vector DB | NumPy file-based store |
| Embeddings | sentence-transformers |
| Keyword Search | BM25 (rank-bm25) |
| Re-ranking | Cross-encoder (ms-marco-MiniLM) |
| LLM | OpenAI API / Ollama / Mock |
| Frontend | React 18, TypeScript, Vite |
| Styling | Tailwind CSS |
| Icons | Lucide React |

## License

MIT
