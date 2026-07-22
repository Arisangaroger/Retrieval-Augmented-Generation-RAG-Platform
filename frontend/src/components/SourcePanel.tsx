import { FileText, X } from 'lucide-react';
import type { SourceCitation } from '../types';

interface Props {
  sources: SourceCitation[];
  onClose?: () => void;
}

export function SourcePanel({ sources, onClose }: Props) {
  if (sources.length === 0) return null;

  return (
    <div className="w-80 border-l border-slate-800 bg-slate-950/50 flex flex-col animate-slide-up">
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        <h3 className="font-semibold text-sm text-slate-300">
          Sources ({sources.length})
        </h3>
        {onClose && (
          <button onClick={onClose} className="text-slate-500 hover:text-slate-300">
            <X className="w-4 h-4" />
          </button>
        )}
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {sources.map((source) => (
          <div
            key={source.chunk_id}
            className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 hover:border-brand-500/30 transition-colors"
          >
            <div className="flex items-start gap-2 mb-2">
              <FileText className="w-4 h-4 text-brand-400 mt-0.5 flex-shrink-0" />
              <div className="min-w-0">
                <p className="text-xs font-medium text-brand-300 truncate">
                  {source.document_name}
                </p>
                <p className="text-xs text-slate-500">
                  Score: {(source.score * 100).toFixed(1)}%
                </p>
              </div>
            </div>
            <p className="text-xs text-slate-400 line-clamp-4 leading-relaxed">
              {source.content}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
