export interface Collection {
  id: string;
  name: string;
  description: string;
  document_count: number;
  chunk_count: number;
  chunk_size: number;
  chunk_overlap: number;
  chunk_strategy: string;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  collection_id: string;
  filename: string;
  file_type: string;
  file_size: number;
  chunk_count: number;
  status: string;
  created_at: string;
  metadata: Record<string, unknown>;
}

export interface SourceCitation {
  document_id: string;
  document_name: string;
  chunk_id: string;
  content: string;
  score: number;
  page?: number;
  metadata?: Record<string, unknown>;
}

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system';
  content: string;
  sources?: SourceCitation[];
  retrieval_time_ms?: number;
  generation_time_ms?: number;
}

export interface ChatResponse {
  answer: string;
  conversation_id: string;
  sources: SourceCitation[];
  model: string;
  tokens_used?: number;
  retrieval_time_ms: number;
  generation_time_ms: number;
}

export interface SearchResult {
  chunk_id: string;
  document_id: string;
  document_name: string;
  content: string;
  score: number;
  metadata: Record<string, unknown>;
}

export interface PlatformSettings {
  llm_provider: string;
  embedding_model: string;
  chunk_size: number;
  chunk_overlap: number;
  top_k: number;
  hybrid_search: boolean;
  rerank_enabled: boolean;
  supported_formats: string[];
}

export interface HealthStatus {
  status: string;
  version: string;
  llm_provider: string;
  embedding_model: string;
  collections_count: number;
}
