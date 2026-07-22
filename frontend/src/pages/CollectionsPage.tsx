import { useCallback, useEffect, useState } from 'react';
import {
  Database,
  FileText,
  Plus,
  Trash2,
  Upload,
  X,
  CheckCircle,
  AlertCircle,
} from 'lucide-react';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { api } from '../services/api';
import type { Collection, Document } from '../types';

export function CollectionsPage() {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [selected, setSelected] = useState<Collection | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [uploading, setUploading] = useState(false);
  const [toast, setToast] = useState<{ type: 'success' | 'error'; msg: string } | null>(null);

  const loadCollections = useCallback(async () => {
    const res = await api.listCollections();
    setCollections(res.collections);
  }, []);

  const loadDocuments = useCallback(async (collectionId: string) => {
    const res = await api.listDocuments(collectionId);
    setDocuments(res.documents);
  }, []);

  useEffect(() => {
    loadCollections();
  }, [loadCollections]);

  useEffect(() => {
    if (selected) loadDocuments(selected.id);
  }, [selected, loadDocuments]);

  const showToast = (type: 'success' | 'error', msg: string) => {
    setToast({ type, msg });
    setTimeout(() => setToast(null), 4000);
  };

  const createCollection = async () => {
    if (!newName.trim()) return;
    try {
      const col = await api.createCollection({ name: newName, description: newDesc });
      setCollections((prev) => [...prev, col]);
      setSelected(col);
      setShowCreate(false);
      setNewName('');
      setNewDesc('');
      showToast('success', `Created "${col.name}"`);
    } catch (err) {
      showToast('error', err instanceof Error ? err.message : 'Failed to create');
    }
  };

  const deleteCollection = async (id: string) => {
    if (!confirm('Delete this knowledge base and all its documents?')) return;
    await api.deleteCollection(id);
    setCollections((prev) => prev.filter((c) => c.id !== id));
    if (selected?.id === id) {
      setSelected(null);
      setDocuments([]);
    }
    showToast('success', 'Knowledge base deleted');
  };

  const handleUpload = async (files: FileList | null) => {
    if (!files || !selected) return;
    setUploading(true);
    let success = 0;
    for (const file of Array.from(files)) {
      try {
        const res = await api.uploadDocument(selected.id, file);
        showToast('success', res.message);
        success++;
      } catch (err) {
        showToast('error', `${file.name}: ${err instanceof Error ? err.message : 'Failed'}`);
      }
    }
    if (success > 0) {
      await loadDocuments(selected.id);
      await loadCollections();
      const updated = (await api.listCollections()).collections.find((c) => c.id === selected.id);
      if (updated) setSelected(updated);
    }
    setUploading(false);
  };

  const deleteDocument = async (docId: string) => {
    await api.deleteDocument(docId);
    setDocuments((prev) => prev.filter((d) => d.id !== docId));
    await loadCollections();
    showToast('success', 'Document removed');
  };

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="p-6 h-full overflow-y-auto">
      {toast && (
        <div
          className={`fixed top-4 right-4 z-50 flex items-center gap-2 px-4 py-3 rounded-xl border animate-slide-up ${
            toast.type === 'success'
              ? 'bg-emerald-900/80 border-emerald-700 text-emerald-300'
              : 'bg-red-900/80 border-red-700 text-red-300'
          }`}
        >
          {toast.type === 'success' ? (
            <CheckCircle className="w-4 h-4" />
          ) : (
            <AlertCircle className="w-4 h-4" />
          )}
          {toast.msg}
        </div>
      )}

      <header className="mb-8 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Knowledge Bases</h2>
          <p className="text-slate-500 mt-1">
            Manage collections and upload documents for RAG retrieval
          </p>
        </div>
        <Button onClick={() => setShowCreate(true)}>
          <Plus className="w-4 h-4" />
          New Collection
        </Button>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-3">
          <h3 className="text-sm font-medium text-slate-400 uppercase tracking-wider">
            Collections ({collections.length})
          </h3>
          {collections.length === 0 && (
            <Card className="text-center py-8">
              <Database className="w-10 h-10 text-slate-600 mx-auto mb-3" />
              <p className="text-slate-500 text-sm">No knowledge bases yet</p>
            </Card>
          )}
          {collections.map((col) => (
            <button
              key={col.id}
              onClick={() => setSelected(col)}
              className={`w-full text-left p-4 rounded-xl border transition-all ${
                selected?.id === col.id
                  ? 'bg-brand-600/10 border-brand-500/40'
                  : 'bg-slate-900/50 border-slate-800 hover:border-slate-700'
              }`}
            >
              <div className="flex items-start justify-between">
                <div>
                  <p className="font-medium text-white">{col.name}</p>
                  {col.description && (
                    <p className="text-xs text-slate-500 mt-1 line-clamp-2">{col.description}</p>
                  )}
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    deleteCollection(col.id);
                  }}
                  className="text-slate-600 hover:text-red-400 p-1"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
              <div className="flex gap-4 mt-3 text-xs text-slate-500">
                <span>{col.document_count} docs</span>
                <span>{col.chunk_count} chunks</span>
              </div>
            </button>
          ))}
        </div>

        <div className="lg:col-span-2">
          {selected ? (
            <Card>
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h3 className="text-lg font-semibold text-white">{selected.name}</h3>
                  <p className="text-sm text-slate-500">
                    {selected.chunk_strategy} chunking · {selected.chunk_size} tokens
                  </p>
                </div>
                <label className="btn-primary cursor-pointer">
                  <Upload className="w-4 h-4" />
                  {uploading ? 'Uploading...' : 'Upload Documents'}
                  <input
                    type="file"
                    multiple
                    accept=".pdf,.txt,.md,.docx,.html,.json"
                    className="hidden"
                    disabled={uploading}
                    onChange={(e) => handleUpload(e.target.files)}
                  />
                </label>
              </div>

              <p className="text-xs text-slate-500 mb-4">
                Supported: PDF, TXT, Markdown, DOCX, HTML, JSON (max 50MB)
              </p>

              {documents.length === 0 ? (
                <div
                  className="border-2 border-dashed border-slate-700 rounded-xl p-12 text-center"
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.preventDefault();
                    handleUpload(e.dataTransfer.files);
                  }}
                >
                  <Upload className="w-10 h-10 text-slate-600 mx-auto mb-3" />
                  <p className="text-slate-400">Drop files here or click Upload</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {documents.map((doc) => (
                    <div
                      key={doc.id}
                      className="flex items-center gap-4 p-3 rounded-xl bg-slate-800/50 border border-slate-700/50"
                    >
                      <FileText className="w-5 h-5 text-brand-400 flex-shrink-0" />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-white truncate">{doc.filename}</p>
                        <p className="text-xs text-slate-500">
                          {doc.file_type.toUpperCase()} · {formatSize(doc.file_size)} ·{' '}
                          {doc.chunk_count} chunks
                        </p>
                      </div>
                      <span className="text-xs px-2 py-1 rounded-lg bg-emerald-900/30 text-emerald-400 border border-emerald-800/50">
                        {doc.status}
                      </span>
                      <button
                        onClick={() => deleteDocument(doc.id)}
                        className="text-slate-500 hover:text-red-400 p-1"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          ) : (
            <Card className="flex flex-col items-center justify-center py-16">
              <Database className="w-12 h-12 text-slate-600 mb-4" />
              <p className="text-slate-400">Select a collection to manage documents</p>
            </Card>
          )}
        </div>
      </div>

      {showCreate && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
          <Card className="w-full max-w-md animate-slide-up">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-semibold text-white">New Knowledge Base</h3>
              <button onClick={() => setShowCreate(false)} className="text-slate-500 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="text-sm text-slate-400 mb-1 block">Name</label>
                <input
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="e.g. Research Papers"
                  className="input-field"
                  autoFocus
                />
              </div>
              <div>
                <label className="text-sm text-slate-400 mb-1 block">Description</label>
                <textarea
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  placeholder="Optional description..."
                  rows={3}
                  className="input-field resize-none"
                />
              </div>
              <div className="flex gap-3 pt-2">
                <Button onClick={createCollection} disabled={!newName.trim()} className="flex-1">
                  Create
                </Button>
                <Button variant="secondary" onClick={() => setShowCreate(false)}>
                  Cancel
                </Button>
              </div>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
