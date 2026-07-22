import { useEffect, useState } from 'react';
import {
  Brain,
  CheckCircle2,
  Cpu,
  Layers,
  Search,
  Settings as SettingsIcon,
  Zap,
} from 'lucide-react';
import { Card } from '../components/Card';
import { api } from '../services/api';
import type { HealthStatus, PlatformSettings } from '../types';

export function SettingsPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [settings, setSettings] = useState<PlatformSettings | null>(null);

  useEffect(() => {
    Promise.all([api.health(), api.settings()]).then(([h, s]) => {
      setHealth(h);
      setSettings(s);
    });
  }, []);

  const features = [
    {
      icon: Search,
      title: 'Hybrid Search',
      desc: 'Combines dense vector similarity with BM25 keyword matching using reciprocal rank fusion.',
      enabled: settings?.hybrid_search,
    },
    {
      icon: Zap,
      title: 'Cross-Encoder Re-ranking',
      desc: 'Re-scores retrieved chunks with ms-marco-MiniLM for higher precision.',
      enabled: settings?.rerank_enabled,
    },
    {
      icon: Layers,
      title: 'Multi-Strategy Chunking',
      desc: 'Recursive, fixed-size, and semantic (section-aware) document splitting.',
      enabled: true,
    },
    {
      icon: Brain,
      title: 'Multi-LLM Support',
      desc: 'OpenAI, Ollama (local), or mock mode for development without API keys.',
      enabled: true,
    },
  ];

  return (
    <div className="p-6 h-full overflow-y-auto max-w-4xl">
      <header className="mb-8">
        <h2 className="text-2xl font-bold text-white flex items-center gap-2">
          <SettingsIcon className="w-6 h-6 text-brand-400" />
          Platform Settings
        </h2>
        <p className="text-slate-500 mt-1">System configuration and architecture overview</p>
      </header>

      {health && (
        <Card className="mb-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-3 h-3 rounded-full bg-emerald-400 animate-pulse" />
            <span className="font-medium text-emerald-400 capitalize">{health.status}</span>
            <span className="text-slate-500 text-sm">v{health.version}</span>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { label: 'LLM Provider', value: health.llm_provider },
              { label: 'Embedding Model', value: health.embedding_model },
              { label: 'Collections', value: health.collections_count },
              { label: 'Top-K Results', value: settings?.top_k ?? '—' },
            ].map(({ label, value }) => (
              <div key={label} className="p-3 rounded-xl bg-slate-800/50">
                <p className="text-xs text-slate-500">{label}</p>
                <p className="text-sm font-medium text-white mt-1">{value}</p>
              </div>
            ))}
          </div>
        </Card>
      )}

      <h3 className="text-sm font-medium text-slate-400 uppercase tracking-wider mb-4">
        RAG Pipeline Features
      </h3>
      <div className="grid gap-4 mb-8">
        {features.map(({ icon: Icon, title, desc, enabled }) => (
          <Card key={title} className="!p-4 flex items-start gap-4">
            <div className="w-10 h-10 rounded-xl bg-brand-600/20 border border-brand-500/30 flex items-center justify-center flex-shrink-0">
              <Icon className="w-5 h-5 text-brand-400" />
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <h4 className="font-medium text-white">{title}</h4>
                {enabled && (
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                )}
              </div>
              <p className="text-sm text-slate-500 mt-1">{desc}</p>
            </div>
          </Card>
        ))}
      </div>

      <Card>
        <div className="flex items-center gap-2 mb-4">
          <Cpu className="w-5 h-5 text-brand-400" />
          <h3 className="font-semibold text-white">Configuration</h3>
        </div>
        <p className="text-sm text-slate-400 mb-4">
          Edit <code className="text-brand-300 bg-slate-800 px-1.5 py-0.5 rounded">backend/.env</code>{' '}
          to configure LLM providers, embedding models, and retrieval parameters.
        </p>
        <div className="bg-slate-950 rounded-xl p-4 font-mono text-xs text-slate-400 space-y-1 overflow-x-auto">
          <p><span className="text-slate-500"># LLM Provider</span></p>
          <p>LLM_PROVIDER=openai <span className="text-slate-600"># openai | ollama | mock</span></p>
          <p>OPENAI_API_KEY=sk-...</p>
          <p>OLLAMA_MODEL=llama3.2</p>
          <p className="pt-2"><span className="text-slate-500"># Retrieval</span></p>
          <p>HYBRID_SEARCH=true</p>
          <p>RERANK_ENABLED=true</p>
          <p>TOP_K=5</p>
        </div>
      </Card>
    </div>
  );
}
