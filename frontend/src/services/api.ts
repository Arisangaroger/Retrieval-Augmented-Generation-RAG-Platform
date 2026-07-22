import type {
  ChatResponse,
  Collection,
  Document,
  HealthStatus,
  PlatformSettings,
  SearchResult,
} from '../types';

const API_BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  health: () => request<HealthStatus>('/health'),
  settings: () => request<PlatformSettings>('/settings'),

  listCollections: () =>
    request<{ collections: Collection[]; total: number }>('/collections'),

  createCollection: (data: {
    name: string;
    description?: string;
    chunk_size?: number;
    chunk_overlap?: number;
    chunk_strategy?: string;
  }) =>
    request<Collection>('/collections', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  deleteCollection: (id: string) =>
    request<void>(`/collections/${id}`, { method: 'DELETE' }),

  listDocuments: (collectionId: string) =>
    request<{ documents: Document[]; total: number }>(
      `/documents/collection/${collectionId}`
    ),

  uploadDocument: async (collectionId: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    const res = await fetch(`${API_BASE}/documents/upload/${collectionId}`, {
      method: 'POST',
      body: form,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || 'Upload failed');
    }
    return res.json();
  },

  deleteDocument: (id: string) =>
    request<void>(`/documents/${id}`, { method: 'DELETE' }),

  chat: (data: {
    message: string;
    collection_id: string;
    conversation_id?: string;
    history?: { role: string; content: string }[];
    top_k?: number;
  }) =>
    request<ChatResponse>('/chat', {
      method: 'POST',
      body: JSON.stringify({ ...data, stream: false, include_sources: true }),
    }),

  search: (data: { query: string; collection_id: string; top_k?: number }) =>
    request<{ results: SearchResult[]; query: string; total: number; search_time_ms: number }>(
      '/search',
      { method: 'POST', body: JSON.stringify({ ...data, hybrid: true }) }
    ),
};
