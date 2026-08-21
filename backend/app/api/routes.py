import os
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.database import get_knowledge_collection
from app.services.ingestion import (
    process_and_store_document,
    list_ingested_documents,
    delete_ingested_document,
    IngestionError
)
from app.services.embedding import get_embedding_info, EmbeddingError
from app.services.retrieval import RetrievalService, RetrievalResult
from app.services.rag import RAGPipeline, RAGResponse
from app.services.tools import ALL_TOOLS
from app.services.agent import NexusAgentService, AgentResponse

router = APIRouter()


class RetrieveRequest(BaseModel):
    query: str = Field(..., description="The natural-language search query")
    top_k: Optional[int] = Field(None, description="Number of top chunks to retrieve")
    where_filter: Optional[Dict[str, Any]] = Field(None, description="Optional metadata filter for ChromaDB")


class RagQueryRequest(BaseModel):
    query: str = Field(..., description="The user question to answer using knowledge base")
    top_k: Optional[int] = Field(None, description="Configurable top-k chunks retrieved for context")
    where_filter: Optional[Dict[str, Any]] = Field(None, description="Optional metadata filter")


class AgentChatRequest(BaseModel):
    query: str = Field(..., description="The user prompt or command for the LangGraph agent")


@router.get("/health")
async def health_check():
    """Health check endpoint to verify backend service status."""
    return {
        "status": "online",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
    }


# ==========================================
# Document Ingestion Endpoints (Phase 2)
# ==========================================

@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    Upload and ingest a document (PDF, TXT, MD) into ChromaDB.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    try:
        content = await file.read()
        result = process_and_store_document(filename=file.filename, file_bytes=content)
        return {
            "message": f"Document '{file.filename}' ingested successfully.",
            "document": result
        }
    except IngestionError as ie:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ie))
    except EmbeddingError as ee:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(ee))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during document processing: {str(e)}"
        )


@router.get("/documents")
async def get_documents() -> Dict[str, Any]:
    """
    List all ingested documents and chunk totals in ChromaDB.
    """
    try:
        docs = list_ingested_documents()
        total_chunks = sum(d["chunks_count"] for d in docs)
        return {
            "total_documents": len(docs),
            "total_chunks": total_chunks,
            "documents": docs
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch documents list: {str(e)}"
        )


@router.delete("/documents/{filename}")
async def remove_document(filename: str) -> Dict[str, Any]:
    """
    Delete an ingested document and its chunks from ChromaDB.
    """
    try:
        deleted = delete_ingested_document(filename)
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Document '{filename}' not found.")
        return {"message": f"Document '{filename}' deleted successfully."}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(e)}")


@router.post("/documents/ingest-samples")
async def ingest_sample_documents() -> Dict[str, Any]:
    """
    Convenience endpoint to load and ingest default sample documents.
    """
    sample_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../sample_docs"))
    if not os.path.exists(sample_dir):
        raise HTTPException(status_code=404, detail="Sample documents directory not found.")

    results = []
    errors = []

    for fname in os.listdir(sample_dir):
        if fname.endswith((".md", ".txt", ".pdf")):
            fpath = os.path.join(sample_dir, fname)
            try:
                with open(fpath, "rb") as f:
                    content = f.read()
                res = process_and_store_document(filename=fname, file_bytes=content)
                results.append(res)
            except Exception as e:
                errors.append({"filename": fname, "error": str(e)})

    return {
        "message": f"Ingested {len(results)} sample documents.",
        "ingested": results,
        "errors": errors
    }


# ==========================================
# RAG & Retrieval Endpoints (Phase 3)
# ==========================================

@router.get("/rag/status")
async def get_rag_status() -> Dict[str, Any]:
    """
    Report active embedding model, dimension, mode, LLM configuration, and knowledge base stats.
    """
    emb_info = get_embedding_info()
    collection = get_knowledge_collection()
    total_chunks = collection.count()

    docs = list_ingested_documents(collection=collection)
    return {
        "embedding": emb_info,
        "llm": {
            "model_name": settings.GEMINI_MODEL,
            "has_gemini_api_key": bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY != "your_gemini_api_key_here")
        },
        "knowledge_base": {
            "collection_name": "nexus_knowledge",
            "total_documents": len(docs),
            "total_chunks": total_chunks
        },
        "default_top_k": settings.DEFAULT_RETRIEVAL_TOP_K
    }


@router.post("/rag/retrieve", response_model=RetrievalResult)
async def retrieve_chunks(request: RetrieveRequest) -> RetrievalResult:
    """
    Execute standalone semantic similarity search in ChromaDB and return structured chunks.
    """
    try:
        retrieval_service = RetrievalService()
        return retrieval_service.retrieve(
            query=request.query,
            top_k=request.top_k,
            where_filter=request.where_filter
        )
    except EmbeddingError as ee:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Embedding generation failed: {str(ee)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Retrieval error: {str(e)}"
        )


@router.post("/rag/query", response_model=RAGResponse)
async def rag_query(request: RagQueryRequest) -> RAGResponse:
    """
    Execute full RAG pipeline:
    Query -> ChromaDB Similarity Search -> Context Construction -> Gemini LLM -> Grounded Answer + Citations.
    """
    try:
        pipeline = RAGPipeline()
        return pipeline.query(
            query_text=request.query,
            top_k=request.top_k,
            where_filter=request.where_filter
        )
    except EmbeddingError as ee:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Embedding error in RAG pipeline: {str(ee)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG query execution failed: {str(e)}"
        )


# ==========================================
# LangGraph Agent Endpoints (Phase 4)
# ==========================================

@router.get("/agent/tools")
async def get_agent_tools() -> Dict[str, Any]:
    """
    List all available tools registered with the LangGraph agent.
    """
    tools_list = []
    for t in ALL_TOOLS:
        tools_list.append({
            "name": t.name,
            "description": t.description.strip(),
            "args": t.args if hasattr(t, "args") else {}
        })
    return {
        "total_tools": len(tools_list),
        "tools": tools_list
    }


@router.post("/agent/chat", response_model=AgentResponse)
async def agent_chat(request: AgentChatRequest) -> AgentResponse:
    """
    Execute the LangGraph Agent pipeline with intelligent tool selection:
    document_search, calculator, order_lookup, or direct response.
    """
    try:
        agent_service = NexusAgentService()
        return agent_service.run(query=request.query)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent execution error: {str(e)}"
        )
