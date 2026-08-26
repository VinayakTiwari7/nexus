import { useState, useEffect } from 'react';
import {
  Send,
  Sparkles,
  BookOpen,
  Search,
  Sliders,
  AlertCircle,
  Copy,
  Check,
  ChevronDown,
  ChevronUp,
  Cpu,
  Layers,
  FileText,
  ShieldCheck,
  RefreshCw
} from 'lucide-react';
import {
  queryRag,
  retrieveChunks,
  getRagStatus,
  RAGResponse,
  RetrievalResponse,
  RagStatusResponse
} from '../services/api';

const SAMPLE_QUESTIONS = [
  "What is the standard refund window?",
  "Which items are strictly non-refundable?",
  "What is covered under the warranty policy?",
  "How are return shipping fees handled?",
  "What is the processing time for refunds?"
];

export function RagChat() {
  const [query, setQuery] = useState('');
  const [topK, setTopK] = useState<number>(4);
  const [mode, setMode] = useState<'rag' | 'retrieve'>('rag');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const [ragResult, setRagResult] = useState<RAGResponse | null>(null);
  const [retrievalResult, setRetrievalResult] = useState<RetrievalResponse | null>(null);
  const [statusInfo, setStatusInfo] = useState<RagStatusResponse | null>(null);
  const [expandedSources, setExpandedSources] = useState<Record<number, boolean>>({});

  useEffect(() => {
    fetchStatus();
  }, []);

  const fetchStatus = async () => {
    try {
      const data = await getRagStatus();
      setStatusInfo(data);
    } catch (err: any) {
      console.warn("Could not fetch RAG status:", err);
    }
  };

  const handleSearch = async (overrideQuery?: string) => {
    const q = (overrideQuery !== undefined ? overrideQuery : query).trim();
    if (!q) return;

    if (overrideQuery !== undefined) {
      setQuery(q);
    }

    setLoading(true);
    setError(null);
    setCopied(false);

    try {
      if (mode === 'rag') {
        const result = await queryRag(q, topK);
        setRagResult(result);
        setRetrievalResult(null);
        // Expand all sources by default
        const initialExpand: Record<number, boolean> = {};
        result.sources.forEach(s => { initialExpand[s.source_number] = true; });
        setExpandedSources(initialExpand);
      } else {
        const result = await retrieveChunks(q, topK);
        setRetrievalResult(result);
        setRagResult(null);
      }
    } catch (err: any) {
      setError(err.message || 'Operation failed. Please verify the backend is running.');
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (!ragResult) return;
    navigator.clipboard.writeText(ragResult.answer);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const toggleSourceExpand = (num: number) => {
    setExpandedSources(prev => ({ ...prev, [num]: !prev[num] }));
  };

  return (
    <div className="space-y-6">
      {/* Status & Provider Info Banner */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
            <Cpu className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-slate-200">
                {statusInfo?.embedding.provider || "Gemini / Fallback Embeddings"}
              </span>
              <span className={`px-2 py-0.5 rounded-full text-xs font-medium border ${
                statusInfo?.embedding.is_fallback
                  ? 'bg-amber-500/10 border-amber-500/30 text-amber-300'
                  : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
              }`}>
                {statusInfo?.embedding.active_mode === 'gemini' ? 'Live Gemini (768d)' : 'Deterministic Fallback'}
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Model: <code className="text-slate-300 font-mono">{statusInfo?.embedding.model_name || "models/text-embedding-004"}</code> &bull; LLM: <code className="text-slate-300 font-mono">{statusInfo?.llm.model_name || "gemini-2.0-flash"}</code>
            </p>
          </div>
        </div>

        <div className="flex items-center gap-4 text-xs text-slate-400">
          <div className="flex items-center gap-1.5 bg-slate-800/80 px-3 py-1.5 rounded-lg border border-slate-700/60">
            <BookOpen className="w-3.5 h-3.5 text-brand-400" />
            <span>Indexed Docs: <strong className="text-slate-200">{statusInfo?.knowledge_base.total_documents ?? 0}</strong></span>
          </div>
          <div className="flex items-center gap-1.5 bg-slate-800/80 px-3 py-1.5 rounded-lg border border-slate-700/60">
            <Layers className="w-3.5 h-3.5 text-indigo-400" />
            <span>Total Chunks: <strong className="text-slate-200">{statusInfo?.knowledge_base.total_chunks ?? 0}</strong></span>
          </div>
          <button
            onClick={fetchStatus}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
            title="Refresh Status"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Query Search Card */}
      <div className="bg-slate-900/80 border border-slate-800/90 rounded-2xl p-6 shadow-xl space-y-4">
        {/* Controls Row */}
        <div className="flex flex-wrap items-center justify-between gap-4 pb-2 border-b border-slate-800/60">
          {/* Mode Switcher */}
          <div className="flex rounded-lg bg-slate-950 p-1 border border-slate-800 text-xs font-medium">
            <button
              onClick={() => setMode('rag')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md transition ${
                mode === 'rag'
                  ? 'bg-brand-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              Grounded RAG Answer
            </button>
            <button
              onClick={() => setMode('retrieve')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md transition ${
                mode === 'retrieve'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Search className="w-3.5 h-3.5" />
              ChromaDB Retrieval Debugger
            </button>
          </div>

          {/* Top-K Selector */}
          <div className="flex items-center gap-3 text-xs text-slate-300">
            <div className="flex items-center gap-1.5 text-slate-400">
              <Sliders className="w-3.5 h-3.5" />
              <span>Top-K Chunks:</span>
            </div>
            <input
              type="range"
              min="1"
              max="8"
              value={topK}
              onChange={(e) => setTopK(parseInt(e.target.value))}
              className="w-24 accent-brand-500 cursor-pointer"
            />
            <span className="font-mono font-bold text-brand-400 w-4">{topK}</span>
          </div>
        </div>

        {/* Input Form */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSearch();
          }}
          className="relative"
        >
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask a question about store policies, warranties, shipping, or support..."
            className="w-full bg-slate-950/90 border border-slate-800 rounded-xl pl-4 pr-28 py-3.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500/50 focus:border-brand-500 transition shadow-inner"
          />
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="absolute right-2 top-2 bottom-2 px-4 bg-brand-600 hover:bg-brand-500 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-semibold rounded-lg flex items-center gap-2 transition shadow-md shadow-brand-600/20"
          >
            {loading ? (
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Send className="w-3.5 h-3.5" />
            )}
            {mode === 'rag' ? 'Ask RAG' : 'Retrieve'}
          </button>
        </form>

        {/* Sample Prompt Chips */}
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <span className="text-slate-500 whitespace-nowrap">Suggested:</span>
          {SAMPLE_QUESTIONS.map((q, idx) => (
            <button
              key={idx}
              onClick={() => handleSearch(q)}
              className="px-2.5 py-1 rounded-full bg-slate-800/60 hover:bg-slate-800 text-slate-300 hover:text-white border border-slate-700/50 whitespace-nowrap transition"
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="p-4 bg-red-950/40 border border-red-800/50 rounded-xl flex items-start gap-3 text-red-300 text-sm">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5 text-red-400" />
          <div>
            <strong className="font-semibold">Error: </strong> {error}
          </div>
        </div>
      )}

      {/* RAG Answer Presentation */}
      {ragResult && (
        <div className="space-y-6 animate-fadeIn">
          {/* Answer Card */}
          <div className="bg-slate-900/90 border border-brand-500/30 rounded-2xl p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-lg bg-brand-500/20 text-brand-400 flex items-center justify-center">
                  <Sparkles className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-slate-100">Grounded Answer</h3>
                  <p className="text-xs text-slate-400">Generated from {ragResult.total_sources} retrieved chunks</p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={handleCopy}
                  className="flex items-center gap-1 px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-300 transition"
                  title="Copy answer text"
                >
                  {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copied ? "Copied" : "Copy"}</span>
                </button>
              </div>
            </div>

            {/* Answer Content */}
            <div className="text-slate-200 text-sm leading-relaxed whitespace-pre-line bg-slate-950/60 p-4 rounded-xl border border-slate-800/80 font-sans">
              {ragResult.answer}
            </div>

            {/* Citation Badges Preview */}
            {ragResult.sources.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 pt-2">
                <span className="text-xs text-slate-500 font-medium">Referenced Sources:</span>
                {ragResult.sources.map((src) => (
                  <span
                    key={src.source_number}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-slate-800 text-slate-300 text-xs border border-slate-700"
                  >
                    <FileText className="w-3 h-3 text-brand-400" />
                    <strong>[{src.source_number}]</strong> {src.title} ({src.section})
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Verified Source Citations Breakdown */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-semibold text-slate-300 flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                Application-Controlled Source Citations ({ragResult.sources.length})
              </h4>
              <span className="text-xs text-slate-500">Immutable document metadata</span>
            </div>

            <div className="space-y-3">
              {ragResult.sources.map((src) => {
                const isExpanded = expandedSources[src.source_number] ?? true;
                return (
                  <div
                    key={src.source_number}
                    className="bg-slate-900/70 border border-slate-800 rounded-xl overflow-hidden shadow-md transition hover:border-slate-700"
                  >
                    {/* Source Header */}
                    <div
                      onClick={() => toggleSourceExpand(src.source_number)}
                      className="px-4 py-3 bg-slate-850/80 flex items-center justify-between cursor-pointer select-none"
                    >
                      <div className="flex items-center gap-3">
                        <span className="w-6 h-6 rounded-full bg-brand-500/20 border border-brand-500/40 text-brand-300 text-xs font-bold flex items-center justify-center">
                          {src.source_number}
                        </span>
                        <div>
                          <span className="text-sm font-semibold text-slate-200 mr-2">{src.title}</span>
                          <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700 font-mono">
                            {src.filename}
                          </span>
                        </div>
                      </div>

                      <div className="flex items-center gap-3">
                        <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
                          {src.section}
                        </span>
                        {src.score !== null && (
                          <span className="text-xs text-emerald-400 font-mono font-medium">
                            Score: {Math.round(src.score * 100)}%
                          </span>
                        )}
                        {isExpanded ? (
                          <ChevronUp className="w-4 h-4 text-slate-400" />
                        ) : (
                          <ChevronDown className="w-4 h-4 text-slate-400" />
                        )}
                      </div>
                    </div>

                    {/* Source Excerpt */}
                    {isExpanded && (
                      <div className="p-4 bg-slate-950/50 border-t border-slate-800/80 text-xs text-slate-300 font-mono leading-relaxed">
                        <div className="text-slate-500 mb-1 text-[11px] font-sans flex items-center justify-between">
                          <span>Chunk Index: #{src.chunk_index} &bull; Type: {src.source_type}</span>
                        </div>
                        <p className="bg-slate-900 p-3 rounded-lg border border-slate-800 text-slate-200">
                          {src.snippet}
                        </p>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Direct Retrieval Debugger Results */}
      {retrievalResult && (
        <div className="space-y-4 animate-fadeIn">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-100 flex items-center gap-2">
              <Search className="w-4 h-4 text-indigo-400" />
              Retrieved Chunks from ChromaDB ({retrievalResult.total_retrieved})
            </h3>
            <span className="text-xs text-slate-400">
              Query: <em className="text-slate-200">"{retrievalResult.query}"</em>
            </span>
          </div>

          <div className="grid grid-cols-1 gap-3">
            {retrievalResult.chunks.map((chunk, idx) => (
              <div
                key={chunk.chunk_id}
                className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 shadow-sm space-y-2"
              >
                <div className="flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <span className="font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-semibold">
                      #{idx + 1}
                    </span>
                    <strong className="text-slate-200">{chunk.title}</strong>
                    <span className="text-slate-500">({chunk.filename})</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-indigo-950/60 text-indigo-300 border border-indigo-800/40">
                      {chunk.section}
                    </span>
                    {chunk.score !== null && (
                      <span className="font-mono text-emerald-400 font-bold">
                        Score: {Math.round(chunk.score * 100)}%
                      </span>
                    )}
                  </div>
                </div>

                <p className="text-xs text-slate-300 bg-slate-950/80 p-3 rounded-lg border border-slate-800/60 font-mono whitespace-pre-wrap">
                  {chunk.content}
                </p>

                <div className="text-[11px] text-slate-500 flex items-center justify-between pt-1">
                  <span>ID: <code className="text-slate-400 font-mono">{chunk.chunk_id}</code></span>
                  <span>Chunk Index: #{chunk.chunk_index} &bull; Distance: {chunk.distance?.toFixed(4) ?? 'N/A'}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
