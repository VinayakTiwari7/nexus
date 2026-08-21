import { useState } from 'react';
import { HealthStatus } from './components/HealthStatus';
import { DocumentUpload } from './components/DocumentUpload';
import { RagChat } from './components/RagChat';
import { AgentChat } from './components/AgentChat';
import { Bot, FolderArchive, Search, Wrench } from 'lucide-react';

export default function App() {
  const [activeTab, setActiveTab] = useState<'agent' | 'rag' | 'knowledge'>('agent');

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col selection:bg-brand-500/30">
      {/* Top Header */}
      <header className="border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-600 via-indigo-600 to-purple-600 flex items-center justify-center shadow-lg shadow-brand-500/20">
              <Bot className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-bold text-lg text-slate-100 tracking-tight">Nexus</h1>
                <span className="text-[10px] uppercase font-bold tracking-widest px-2 py-0.5 rounded-full bg-brand-500/20 text-brand-300 border border-brand-500/30">
                  Phase 4
                </span>
              </div>
              <p className="text-xs text-slate-400 font-medium">LangGraph Agent & Tool Calling</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <HealthStatus />
          </div>
        </div>
      </header>

      {/* Main Content Container */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-6 py-8 flex flex-col space-y-6">
        {/* Navigation Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-4 pb-2 border-b border-slate-800/80">
          <div className="flex items-center gap-2 bg-slate-900/90 p-1.5 rounded-xl border border-slate-800">
            <button
              onClick={() => setActiveTab('agent')}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition ${
                activeTab === 'agent'
                  ? 'bg-brand-600 text-white shadow-md shadow-brand-600/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <Bot className="w-4 h-4" />
              Nexus Agent (LangGraph)
            </button>
            <button
              onClick={() => setActiveTab('rag')}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition ${
                activeTab === 'rag'
                  ? 'bg-brand-600 text-white shadow-md shadow-brand-600/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <Search className="w-4 h-4" />
              RAG Pipeline & Retrieval
            </button>
            <button
              onClick={() => setActiveTab('knowledge')}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition ${
                activeTab === 'knowledge'
                  ? 'bg-brand-600 text-white shadow-md shadow-brand-600/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <FolderArchive className="w-4 h-4" />
              Knowledge Base
            </button>
          </div>

          <div className="flex items-center gap-2 text-xs text-slate-400">
            <span className="flex items-center gap-1.5 bg-slate-900 px-3 py-1.5 rounded-lg border border-slate-800">
              <Wrench className="w-3.5 h-3.5 text-brand-400" />
              Tools: <code className="text-slate-300 font-mono">document_search</code>, <code className="text-slate-300 font-mono">calculator</code>, <code className="text-slate-300 font-mono">order_lookup</code>
            </span>
          </div>
        </div>

        {/* Tab Content */}
        {activeTab === 'agent' && (
          <div>
            <div className="mb-4">
              <h2 className="text-2xl font-bold text-slate-100 tracking-tight">
                Nexus Agent Assistant
              </h2>
              <p className="text-sm text-slate-400 mt-1">
                LangGraph-powered state workflow orchestrating document search, order tracking, and mathematical calculations.
              </p>
            </div>
            <AgentChat />
          </div>
        )}

        {activeTab === 'rag' && (
          <div>
            <div className="mb-4">
              <h2 className="text-2xl font-bold text-slate-100 tracking-tight">
                Retrieval-Augmented Generation (RAG)
              </h2>
              <p className="text-sm text-slate-400 mt-1">
                Direct ChromaDB vector search with semantic embeddings and grounded source citations.
              </p>
            </div>
            <RagChat />
          </div>
        )}

        {activeTab === 'knowledge' && (
          <div>
            <div className="mb-4">
              <h2 className="text-2xl font-bold text-slate-100 tracking-tight">
                Knowledge Base Management
              </h2>
              <p className="text-sm text-slate-400 mt-1">
                Upload PDF, Markdown, and TXT documents to be chunked, embedded, and indexed in ChromaDB.
              </p>
            </div>
            <DocumentUpload />
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800/60 py-4 text-center text-xs text-slate-500">
        Nexus AI Engineering &bull; Phase 4: LangGraph Agent & Tool Calling Architecture
      </footer>
    </div>
  );
}
