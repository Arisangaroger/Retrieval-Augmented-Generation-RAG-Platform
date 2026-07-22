import { useEffect, useRef, useState } from 'react';
import { Bot, Loader2, Send, Sparkles, User } from 'lucide-react';
import { Button } from '../components/Button';
import { SourcePanel } from '../components/SourcePanel';
import { api } from '../services/api';
import type { ChatMessage, Collection, SourceCitation } from '../types';

export function ChatPage() {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [selectedCollection, setSelectedCollection] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string>();
  const [activeSources, setActiveSources] = useState<SourceCitation[]>([]);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.listCollections().then((res) => {
      setCollections(res.collections);
      if (res.collections.length > 0) {
        setSelectedCollection(res.collections[0].id);
      }
    });
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || !selectedCollection || loading) return;

    const userMsg: ChatMessage = { role: 'user', content: input.trim() };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const history = messages.map((m) => ({ role: m.role, content: m.content }));
      const res = await api.chat({
        message: userMsg.content,
        collection_id: selectedCollection,
        conversation_id: conversationId,
        history,
      });

      setConversationId(res.conversation_id);
      setActiveSources(res.sources);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.answer,
          sources: res.sources,
          retrieval_time_ms: res.retrieval_time_ms,
          generation_time_ms: res.generation_time_ms,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Error: ${err instanceof Error ? err.message : 'Something went wrong'}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const suggestions = [
    'What topics are covered in the knowledge base?',
    'Summarize the main concepts from the documents',
    'What are the key findings or recommendations?',
  ];

  return (
    <div className="flex h-full">
      <div className="flex-1 flex flex-col min-w-0">
        <header className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-white flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-brand-400" />
              RAG Chat
            </h2>
            <p className="text-sm text-slate-500 mt-0.5">
              Ask questions grounded in your documents
            </p>
          </div>
          <select
            value={selectedCollection}
            onChange={(e) => {
              setSelectedCollection(e.target.value);
              setMessages([]);
              setConversationId(undefined);
            }}
            className="input-field w-64 text-sm"
          >
            {collections.length === 0 && (
              <option value="">No knowledge bases — create one first</option>
            )}
            {collections.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.document_count} docs)
              </option>
            ))}
          </select>
        </header>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-center animate-fade-in">
              <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-brand-500/20 to-purple-600/20 border border-brand-500/30 flex items-center justify-center mb-6">
                <Bot className="w-8 h-8 text-brand-400" />
              </div>
              <h3 className="text-xl font-semibold text-white mb-2">
                Start a conversation
              </h3>
              <p className="text-slate-500 max-w-md mb-8">
                Select a knowledge base and ask questions. Answers are generated
                using retrieved context with source citations.
              </p>
              <div className="flex flex-wrap gap-2 justify-center max-w-lg">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    onClick={() => setInput(s)}
                    className="px-4 py-2 text-sm bg-slate-800/80 hover:bg-slate-800 border border-slate-700 rounded-xl text-slate-300 transition-colors"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div
              key={i}
              className={`flex gap-4 animate-slide-up ${msg.role === 'user' ? 'justify-end' : ''}`}
            >
              {msg.role === 'assistant' && (
                <div className="w-8 h-8 rounded-lg bg-brand-600/20 border border-brand-500/30 flex items-center justify-center flex-shrink-0">
                  <Bot className="w-4 h-4 text-brand-400" />
                </div>
              )}
              <div
                className={`max-w-[75%] rounded-2xl px-5 py-3 ${
                  msg.role === 'user'
                    ? 'bg-brand-600 text-white'
                    : 'bg-slate-800/80 border border-slate-700 text-slate-200'
                }`}
              >
                <p className="text-sm leading-relaxed whitespace-pre-wrap">{msg.content}</p>
                {msg.role === 'assistant' && msg.retrieval_time_ms != null && (
                  <div className="mt-2 pt-2 border-t border-slate-700/50 flex gap-3 text-xs text-slate-500">
                    <span>Retrieval: {msg.retrieval_time_ms}ms</span>
                    <span>Generation: {msg.generation_time_ms}ms</span>
                    {msg.sources && msg.sources.length > 0 && (
                      <button
                        onClick={() => setActiveSources(msg.sources!)}
                        className="text-brand-400 hover:text-brand-300"
                      >
                        {msg.sources.length} sources
                      </button>
                    )}
                  </div>
                )}
              </div>
              {msg.role === 'user' && (
                <div className="w-8 h-8 rounded-lg bg-slate-700 flex items-center justify-center flex-shrink-0">
                  <User className="w-4 h-4 text-slate-300" />
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex gap-4 animate-fade-in">
              <div className="w-8 h-8 rounded-lg bg-brand-600/20 border border-brand-500/30 flex items-center justify-center">
                <Loader2 className="w-4 h-4 text-brand-400 animate-spin" />
              </div>
              <div className="bg-slate-800/80 border border-slate-700 rounded-2xl px-5 py-3">
                <p className="text-sm text-slate-400 animate-pulse-soft">
                  Retrieving context and generating answer...
                </p>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <div className="p-4 border-t border-slate-800">
          <div className="flex gap-3 max-w-4xl mx-auto">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
              placeholder={
                collections.length === 0
                  ? 'Create a knowledge base first...'
                  : 'Ask a question about your documents...'
              }
              disabled={!selectedCollection || loading}
              className="input-field flex-1"
            />
            <Button onClick={sendMessage} disabled={!input.trim() || !selectedCollection || loading}>
              <Send className="w-4 h-4" />
              Send
            </Button>
          </div>
        </div>
      </div>

      {activeSources.length > 0 && (
        <SourcePanel sources={activeSources} onClose={() => setActiveSources([])} />
      )}
    </div>
  );
}
