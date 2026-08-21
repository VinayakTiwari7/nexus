export interface HealthCheckResponse {
  status: string;
  project: string;
  version: string;
}

export interface DocumentInfo {
  filename: string;
  title: string;
  source_type: string;
  chunks_count: number;
}

export interface ListDocumentsResponse {
  total_documents: number;
  total_chunks: number;
  documents: DocumentInfo[];
}

export interface IngestionResponse {
  message: string;
  document: DocumentInfo;
}

export interface IngestedDocumentResponse {
  message: string;
  document: DocumentInfo;
}

export interface RetrievalChunk {
  chunk_id: string;
  title: string;
  filename: string;
  section: string;
  chunk_index: number;
  source_type: string;
  content: string;
  distance: number | null;
  score: number | null;
  metadata: Record<string, any>;
}

export interface RetrievalResponse {
  query: string;
  total_retrieved: number;
  top_k_requested: number;
  chunks: RetrievalChunk[];
}

export interface SourceCitation {
  source_number: number;
  filename: string;
  title: string;
  section: string;
  chunk_index: number;
  snippet: string;
  source_type: string;
  score: number | null;
}

export interface RAGResponse {
  query: string;
  answer: string;
  sources: SourceCitation[];
  total_sources: number;
  embedding_mode: string;
  model: string;
  no_context_found: boolean;
}

export interface RagStatusResponse {
  embedding: {
    active_mode: string;
    configured_mode: string;
    provider: string;
    model_name: string;
    dimension: number;
    is_fallback: boolean;
    has_gemini_api_key: boolean;
  };
  llm: {
    model_name: string;
    has_gemini_api_key: boolean;
  };
  knowledge_base: {
    collection_name: string;
    total_documents: number;
    total_chunks: number;
  };
  default_top_k: number;
}

// Phase 4: LangGraph Agent Types
export interface ToolExecutionRecord {
  tool_name: string;
  tool_input: Record<string, any>;
  tool_output: string;
}

export interface AgentResponse {
  query: string;
  answer: string;
  tool_calls_executed: ToolExecutionRecord[];
  steps_count: number;
  model: string;
  is_fallback: boolean;
}

export interface AgentToolInfo {
  name: string;
  description: string;
  args: Record<string, any>;
}

export interface ListAgentToolsResponse {
  total_tools: number;
  tools: AgentToolInfo[];
}

const API_BASE_URL = (import.meta as any).env?.VITE_API_URL || '/api';

export async function checkBackendHealth(): Promise<HealthCheckResponse> {
  const response = await fetch(`${API_BASE_URL}/health`, {
    headers: {
      'Accept': 'application/json',
    },
  });

  if (!response.ok) {
    throw new Error(`Backend health check failed: ${response.statusText}`);
  }

  return response.json();
}

export async function listDocuments(): Promise<ListDocumentsResponse> {
  const response = await fetch(`${API_BASE_URL}/documents`);
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: 'Failed to list documents' }));
    throw new Error(err.detail || 'Failed to fetch documents');
  }
  return response.json();
}

export async function uploadDocument(file: File): Promise<IngestedDocumentResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE_URL}/documents/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ detail: 'Upload failed' }));
    throw new Error(errorData.detail || 'Failed to upload document');
  }

  return response.json();
}

export async function deleteDocument(filename: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/documents/${encodeURIComponent(filename)}`, {
    method: 'DELETE',
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({ detail: 'Deletion failed' }));
    throw new Error(errData.detail || 'Failed to delete document');
  }
}

export async function ingestSampleDocuments(): Promise<{ message: string; ingested: DocumentInfo[] }> {
  const response = await fetch(`${API_BASE_URL}/documents/ingest-samples`, {
    method: 'POST',
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({ detail: 'Sample ingestion failed' }));
    throw new Error(errData.detail || 'Failed to ingest sample documents');
  }

  return response.json();
}

export async function getRagStatus(): Promise<RagStatusResponse> {
  const response = await fetch(`${API_BASE_URL}/rag/status`);
  if (!response.ok) {
    const errData = await response.json().catch(() => ({ detail: 'Failed to fetch RAG status' }));
    throw new Error(errData.detail || 'Failed to fetch RAG status');
  }
  return response.json();
}

export async function retrieveChunks(query: string, top_k?: number): Promise<RetrievalResponse> {
  const response = await fetch(`${API_BASE_URL}/rag/retrieve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, top_k }),
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({ detail: 'Retrieval failed' }));
    throw new Error(errData.detail || 'Failed to retrieve chunks');
  }

  return response.json();
}

export async function queryRag(query: string, top_k?: number): Promise<RAGResponse> {
  const response = await fetch(`${API_BASE_URL}/rag/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, top_k }),
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({ detail: 'RAG query failed' }));
    throw new Error(errData.detail || 'Failed to execute RAG query');
  }

  return response.json();
}

// Phase 4 Agent API functions
export async function chatWithAgent(query: string): Promise<AgentResponse> {
  const response = await fetch(`${API_BASE_URL}/agent/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({ detail: 'Agent execution failed' }));
    throw new Error(errData.detail || 'Failed to execute agent request');
  }

  return response.json();
}

export async function listAgentTools(): Promise<ListAgentToolsResponse> {
  const response = await fetch(`${API_BASE_URL}/agent/tools`);
  if (!response.ok) {
    const errData = await response.json().catch(() => ({ detail: 'Failed to list agent tools' }));
    throw new Error(errData.detail || 'Failed to list agent tools');
  }
  return response.json();
}
