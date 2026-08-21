import pytest
import chromadb
from fastapi.testclient import TestClient
from app.main import app
from app.services.ingestion import process_and_store_document, delete_ingested_document
from app.services.retrieval import RetrievalService, retrieve_relevant_chunks

client = TestClient(app)


def test_retrieval_empty_query():
    service = RetrievalService()
    res = service.retrieve("")
    assert res.total_retrieved == 0
    assert len(res.chunks) == 0


def test_retrieval_empty_collection():
    ephemeral = chromadb.EphemeralClient()
    empty_coll = ephemeral.create_collection("empty_coll")
    service = RetrievalService(collection=empty_coll)
    res = service.retrieve("Any search question")
    assert res.total_retrieved == 0
    assert len(res.chunks) == 0


def test_retrieval_ingested_document():
    ephemeral = chromadb.EphemeralClient()
    test_coll = ephemeral.create_collection("test_knowledge_coll")

    doc_content = b"""# Warranty Policy 2026
    
## Section 1: Standard Coverage
All Nexus electronics include a 2-year manufacturer warranty covering internal hardware defects.

## Section 2: Exclusions
Accidental drops, water immersion, and unauthorized repairs are not covered under warranty.
"""
    process_and_store_document("test_warranty.md", doc_content, collection=test_coll)

    service = RetrievalService(collection=test_coll)
    result = service.retrieve("What is covered under the warranty?", top_k=3)

    assert result.total_retrieved >= 1
    assert result.top_k_requested == 3

    # Check metadata preservation
    first_chunk = result.chunks[0]
    assert first_chunk.filename == "test_warranty.md"
    assert first_chunk.title == "Warranty Policy 2026"
    assert first_chunk.source_type == "markdown"
    assert first_chunk.chunk_index >= 0
    assert len(first_chunk.content) > 0
    assert first_chunk.score is not None

    # Test top_k limiting
    result_k1 = service.retrieve("warranty", top_k=1)
    assert len(result_k1.chunks) == 1


def test_retrieval_api_endpoint():
    doc_content = b"# Express Delivery\n\nOrders over $50 receive free standard 2-day delivery across the US."
    process_and_store_document("test_shipping_api.md", doc_content)

    try:
        res = client.post("/api/rag/retrieve", json={"query": "Express Delivery", "top_k": 2})
        assert res.status_code == 200
        data = res.json()
        assert data["query"] == "Express Delivery"
        assert data["top_k_requested"] == 2
        assert len(data["chunks"]) >= 1
        first = data["chunks"][0]
        assert "filename" in first
        assert "title" in first
        assert "section" in first
        assert "content" in first
        assert "score" in first
        assert "metadata" in first
    finally:
        delete_ingested_document("test_shipping_api.md")
