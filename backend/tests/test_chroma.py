import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.ingestion import process_and_store_document, list_ingested_documents, delete_ingested_document

client = TestClient(app)


def test_process_and_store_document_and_list():
    sample_content = b"# Shipping Info\n\nOrders ship within 24 hours via Express."
    result = process_and_store_document("test_shipping.md", sample_content)

    assert result["filename"] == "test_shipping.md"
    assert result["status"] == "ingested"
    assert result["chunks_count"] >= 1

    docs = list_ingested_documents()
    filenames = [d["filename"] for d in docs]
    assert "test_shipping.md" in filenames

    # Cleanup
    delete_ingested_document("test_shipping.md")


def test_upload_api_valid_document():
    files = {
        "file": ("api_test_doc.txt", b"This is a test document uploaded via API.", "text/plain")
    }
    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 200
    data = response.json()
    assert "document" in data
    assert data["document"]["filename"] == "api_test_doc.txt"

    # Verify listing via GET /api/documents
    get_res = client.get("/api/documents")
    assert get_res.status_code == 200
    get_data = get_res.json()
    assert get_data["total_documents"] >= 1

    # Cleanup
    client.delete("/api/documents/api_test_doc.txt")


def test_upload_api_unsupported_file():
    files = {
        "file": ("invalid_image.png", b"fake image bytes", "image/png")
    }
    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 400
    assert "Unsupported file format" in response.json()["detail"]


def test_upload_api_empty_file():
    files = {
        "file": ("empty.txt", b"", "text/plain")
    }
    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 400
    assert "Uploaded file is empty" in response.json()["detail"]


def test_ingest_sample_documents_endpoint():
    response = client.post("/api/documents/ingest-samples")
    assert response.status_code == 200
    data = response.json()
    assert "ingested" in data
    assert len(data["ingested"]) >= 4  # Should ingest sample e-commerce docs
