import pytest
import chromadb
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.services.ingestion import process_and_store_document, delete_ingested_document
from app.services.retrieval import RetrievalChunk, RetrievalService
from app.services.rag import (
    build_rag_context,
    format_rag_prompt,
    RAGPipeline,
    SourceCitation,
    ask_rag
)

client = TestClient(app)


def test_build_rag_context():
    chunks = [
        RetrievalChunk(
            chunk_id="doc1_0",
            title="Refund Policy",
            filename="refund_policy.md",
            section="Section 1: Overview",
            chunk_index=0,
            source_type="markdown",
            content="Returns are accepted within 30 days of purchase.",
            score=0.92
        ),
        RetrievalChunk(
            chunk_id="doc2_1",
            title="Shipping Guide",
            filename="shipping_guide.pdf",
            section="Page 2",
            chunk_index=1,
            source_type="pdf",
            content="Standard delivery takes 3 to 5 business days.",
            score=0.85
        )
    ]

    context = build_rag_context(chunks)
    assert "[Source 1]" in context
    assert "Document: Refund Policy" in context
    assert "File: refund_policy.md" in context
    assert "Section: Section 1: Overview" in context
    assert "Returns are accepted within 30 days" in context
    assert "[Source 2]" in context
    assert "Document: Shipping Guide" in context
    assert "File: shipping_guide.pdf" in context
    assert "Section: Page 2" in context


def test_format_rag_prompt():
    prompt = format_rag_prompt("Can I return an item?", "[Source 1] Content")
    assert "You are Nexus" in prompt
    assert "Prompt Injection Defense" in prompt
    assert "=== RETRIEVED KNOWLEDGE CONTEXT ===" in prompt
    assert "User Question: Can I return an item?" in prompt
    assert "Grounded Answer:" in prompt


def test_rag_pipeline_citations_preservation():
    ephemeral = chromadb.EphemeralClient()
    test_coll = ephemeral.create_collection("test_rag_pipeline_coll")

    doc_content = b"""# Return and Exchange Guide
    
## Section A: Eligibility
You may return unopened merchandise within 14 calendar days.

## Section B: Refunds
Refunds are issued to the original credit card within 5 business days.
"""
    process_and_store_document("test_return_guide.md", doc_content, collection=test_coll)

    retrieval_svc = RetrievalService(collection=test_coll)
    pipeline = RAGPipeline(retrieval_service=retrieval_svc)
    response = pipeline.query("How long do I have to return an item?", top_k=2)

    assert response.query == "How long do I have to return an item?"
    assert response.total_sources >= 1
    assert len(response.sources) >= 1

    first_source = response.sources[0]
    assert isinstance(first_source, SourceCitation)
    assert first_source.source_number == 1
    assert first_source.filename == "test_return_guide.md"
    assert first_source.title == "Return and Exchange Guide"
    assert "unopened merchandise" in first_source.snippet or "Eligibility" in first_source.section
    assert response.embedding_mode in ("gemini", "offline_fallback")
    assert response.model is not None


def test_rag_pipeline_empty_query():
    pipeline = RAGPipeline()
    response = pipeline.query("")
    assert response.no_context_found is True
    assert "Please provide a non-empty question" in response.answer


def test_rag_pipeline_empty_knowledge_base():
    ephemeral = chromadb.EphemeralClient()
    empty_coll = ephemeral.create_collection("empty_rag_coll")
    retrieval_svc = RetrievalService(collection=empty_coll)
    pipeline = RAGPipeline(retrieval_service=retrieval_svc)

    response = pipeline.query("What is the return policy?")
    assert response.no_context_found is True
    assert "do not have enough information" in response.answer
    assert response.total_sources == 0


def test_rag_status_api_endpoint():
    res = client.get("/api/rag/status")
    assert res.status_code == 200
    data = res.json()
    assert "embedding" in data
    assert "llm" in data
    assert "knowledge_base" in data
    assert data["embedding"]["dimension"] == 768
    assert data["knowledge_base"]["collection_name"] == "nexus_knowledge"
    assert "default_top_k" in data


def test_rag_query_api_endpoint():
    doc_content = b"# VIP Rewards\n\nVIP members receive 15% discount on all store items."
    process_and_store_document("test_vip_endpoint.md", doc_content)

    try:
        res = client.post("/api/rag/query", json={"query": "What discount do VIP members get?", "top_k": 2})
        assert res.status_code == 200
        data = res.json()
        assert data["query"] == "What discount do VIP members get?"
        assert "answer" in data
        assert len(data["sources"]) >= 1
        assert "filename" in data["sources"][0]
        assert "title" in data["sources"][0]
        assert "section" in data["sources"][0]
        assert "snippet" in data["sources"][0]
        assert "source_number" in data["sources"][0]
    finally:
        delete_ingested_document("test_vip_endpoint.md")
