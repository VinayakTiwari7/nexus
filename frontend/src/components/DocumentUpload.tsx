import React, { useState, useEffect, useRef } from 'react';
import {
  uploadDocument,
  listDocuments,
  deleteDocument,
  ingestSampleDocuments,
  DocumentInfo,
} from '../services/api';
import {
  UploadCloud,
  FileText,
  Trash2,
  AlertCircle,
  CheckCircle,
  Database,
  FileCode,
  FileSpreadsheet,
  FolderPlus,
  RefreshCw,
  Sparkles
} from 'lucide-react';

export const DocumentUpload: React.FC = () => {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [totalChunks, setTotalChunks] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(false);
  const [uploading, setUploading] = useState<boolean>(false);
  const [ingestingSamples, setIngestingSamples] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchDocs = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listDocuments();
      setDocuments(data.documents);
      setTotalChunks(data.total_chunks);
    } catch (err: any) {
      setError(err.message || 'Failed to load knowledge documents');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocs();
  }, []);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setError(null);
    setSuccess(null);

    try {
      const res = await uploadDocument(file);
      setSuccess(`Ingested "${file.name}" into ChromaDB (${res.document.chunks_count} chunks generated).`);
      if (fileInputRef.current) fileInputRef.current.value = '';
      await fetchDocs();
    } catch (err: any) {
      setError(err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (filename: string) => {
    if (!confirm(`Are you sure you want to remove "${filename}" from ChromaDB?`)) return;

    setError(null);
    setSuccess(null);
    try {
      await deleteDocument(filename);
      setSuccess(`Removed "${filename}" from vector store.`);
      await fetchDocs();
    } catch (err: any) {
      setError(err.message || 'Failed to delete document');
    }
  };

  const handleIngestSamples = async () => {
    setIngestingSamples(true);
    setError(null);
    setSuccess(null);

    try {
      const res = await ingestSampleDocuments();
      setSuccess(`Successfully ingested ${res.ingested.length} sample e-commerce documents into ChromaDB.`);
      await fetchDocs();
    } catch (err: any) {
      setError(err.message || 'Sample document ingestion failed');
    } finally {
      setIngestingSamples(false);
    }
  };

  const getFileIcon = (sourceType: string) => {
    switch (sourceType.toLowerCase()) {
      case 'pdf':
        return <FileSpreadsheet className="w-5 h-5 text-rose-400" />;
      case 'markdown':
      case 'md':
        return <FileCode className="w-5 h-5 text-cyan-400" />;
      default:
        return <FileText className="w-5 h-5 text-indigo-400" />;
    }
  };

  return (
    <div className="w-full space-y-6">
      {/* Upload Banner & Controls */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 shadow-xl backdrop-blur-xl">
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 pb-6 border-b border-slate-800">
          <div>
            <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
              <Database className="w-5 h-5 text-brand-500" />
              ChromaDB Knowledge Ingestion
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Upload PDF, TXT, or Markdown files to parse, chunk, embed, and index into ChromaDB.
            </p>
          </div>

          <button
            onClick={handleIngestSamples}
            disabled={ingestingSamples || uploading}
            className="flex items-center gap-2 px-4 py-2 bg-indigo-600/20 hover:bg-indigo-600/30 border border-indigo-500/30 text-indigo-300 hover:text-indigo-200 rounded-xl text-xs font-semibold transition-all shadow-md disabled:opacity-50"
          >
            {ingestingSamples ? (
              <RefreshCw className="w-4 h-4 animate-spin text-indigo-400" />
            ) : (
              <Sparkles className="w-4 h-4 text-indigo-400" />
            )}
            Ingest Sample Store Docs
          </button>
        </div>

        {/* Drop Zone */}
        <div className="mt-6">
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileChange}
            accept=".pdf,.txt,.md"
            className="hidden"
            id="file-upload-input"
          />
          <label
            htmlFor="file-upload-input"
            className={`flex flex-col items-center justify-center p-8 border-2 border-dashed rounded-2xl cursor-pointer transition-all ${
              uploading
                ? 'border-brand-500/50 bg-brand-500/5'
                : 'border-slate-800 hover:border-brand-500/40 hover:bg-slate-850/40 bg-slate-950/40'
            }`}
          >
            <div className="w-12 h-12 rounded-xl bg-brand-500/10 text-brand-400 flex items-center justify-center mb-3">
              {uploading ? (
                <RefreshCw className="w-6 h-6 animate-spin text-brand-400" />
              ) : (
                <UploadCloud className="w-6 h-6" />
              )}
            </div>
            <div className="text-sm font-semibold text-slate-200">
              {uploading ? 'Processing & Embedding Document...' : 'Click or drop document to upload'}
            </div>
            <div className="text-xs text-slate-400 mt-1">
              Supports <span className="text-slate-300 font-mono">PDF, TXT, MD</span> up to 10MB
            </div>
          </label>
        </div>

        {/* Status Banners */}
        {error && (
          <div className="mt-4 p-3.5 bg-rose-500/10 border border-rose-500/20 rounded-xl flex items-center gap-3 text-rose-300 text-xs">
            <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div className="mt-4 p-3.5 bg-emerald-500/10 border border-emerald-500/20 rounded-xl flex items-center gap-3 text-emerald-300 text-xs">
            <CheckCircle className="w-4 h-4 shrink-0 text-emerald-400" />
            <span>{success}</span>
          </div>
        )}
      </div>

      {/* Ingested Documents List */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 shadow-xl backdrop-blur-xl">
        <div className="flex items-center justify-between pb-4 border-b border-slate-800">
          <div>
            <h3 className="font-bold text-slate-200 text-sm flex items-center gap-2">
              <FolderPlus className="w-4 h-4 text-brand-400" />
              Ingested Documents ({documents.length})
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Total Chunks Stored: <span className="text-brand-400 font-semibold">{totalChunks}</span>
            </p>
          </div>
          <button
            onClick={fetchDocs}
            disabled={loading}
            className="p-2 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded-lg transition-colors"
            title="Refresh list"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        <div className="mt-4 space-y-2">
          {documents.length === 0 ? (
            <div className="text-center py-8 text-xs text-slate-500">
              No documents ingested yet. Upload a document or click "Ingest Sample Store Docs".
            </div>
          ) : (
            documents.map((doc) => (
              <div
                key={doc.filename}
                className="flex items-center justify-between p-3.5 bg-slate-950/60 border border-slate-800/80 rounded-xl hover:border-slate-700 transition-all"
              >
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-slate-900 rounded-lg">
                    {getFileIcon(doc.source_type)}
                  </div>
                  <div>
                    <div className="font-semibold text-slate-200 text-xs">{doc.title}</div>
                    <div className="text-[11px] text-slate-400 font-mono mt-0.5 flex items-center gap-2">
                      <span>{doc.filename}</span>
                      <span>&bull;</span>
                      <span className="text-brand-400 font-semibold">{doc.chunks_count} chunks</span>
                    </div>
                  </div>
                </div>

                <button
                  onClick={() => handleDelete(doc.filename)}
                  className="p-2 text-slate-500 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-colors"
                  title="Remove from ChromaDB"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
