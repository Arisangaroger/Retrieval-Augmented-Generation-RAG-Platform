import { useEffect, useState } from 'react';
import { FileText, Search as SearchIcon, Zap } from 'lucide-react';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { api } from '../services/api';
import type { Collection, SearchResult } from '../types';

export function SearchPage() {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [selectedCollection, setSelectedCollection] = useState('');
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [searchTime, setSearchTime] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  useEffect(() => {
    api.listCollections().then((res) => {
      setCollections(res.collections);
      if (res.collections.length > 0) setSelectedCollection(res.collections[0].id);
    });
  }, []);

  const handleSearch = async () => {
    if (!query.trim() || !selectedCollection) return;
    setLoading(true);
    setSearched(true);
    try {
      const res = await api.search({
        query: query.trim(),
        collection_id: selectedCollection,
        top_k: 10,
      });
      setResults(res.results);
      setSearchTime(res.search_time_ms);
    } catch {
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 h-full overflow-y-auto">
      <header className="mb-8">
        <h2 className="text-2xl font-bold text-white flex items-center gap-2">
          <SearchIcon className="w-6 h-6 text-brand-400" />
          Semantic Search
        </h2>
        <p className="text-slate-500 mt-1">
          Hybrid vector + BM25 search with cross-encoder re-ranking
        </p>
      </header>

      <Card className="mb-6">
        <div className="flex gap-4">
          <select
            value={selectedCollection}
            onChange={(e) => setSelectedCollection(e.target.value)}
            className="input-field w-56 text-sm"
          >
            {collections.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            placeholder="Search your knowledge base..."
            className="input-field flex-1"
          />
          <Button onClick={handleSearch} disabled={loading || !query.trim()}>
            <SearchIcon className="w-4 h-4" />
            {loading ? 'Searching...' : 'Search'}
          </Button>
        </div>
      </Card>

      {searchTime != null && (
        <div className="flex items-center gap-2 text-sm text-slate-500 mb-4">
          <Zap className="w-4 h-4 text-amber-400" />
          {results.length} results in {searchTime}ms
        </div>
      )}

      <div className="space-y-3">
        {results.map((r) => (
          <Card key={r.chunk_id} className="!p-4 hover:border-brand-500/30 transition-colors">
            <div className="flex items-start gap-3">
              <FileText className="w-5 h-5 text-brand-400 mt-0.5 flex-shrink-0" />
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-3 mb-2">
                  <span className="text-sm font-medium text-brand-300">{r.document_name}</span>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-slate-800 text-slate-400">
                    Score: {(r.score * 100).toFixed(1)}%
                  </span>
                </div>
                <p className="text-sm text-slate-300 leading-relaxed">{r.content}</p>
              </div>
            </div>
          </Card>
        ))}

        {searched && results.length === 0 && !loading && (
          <Card className="text-center py-12">
            <SearchIcon className="w-10 h-10 text-slate-600 mx-auto mb-3" />
            <p className="text-slate-400">No results found. Try a different query.</p>
          </Card>
        )}
      </div>
    </div>
  );
}
