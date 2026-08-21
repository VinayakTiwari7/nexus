import pytest
from app.services.ingestion import (
    validate_file,
    extract_text_from_file,
    chunk_document,
    extract_document_title,
    IngestionError
)


def test_validate_file_valid_extensions():
    assert validate_file("policy.pdf", b"Some PDF content") == ".pdf"
    assert validate_file("guide.txt", b"Some text content") == ".txt"
    assert validate_file("readme.md", b"Some markdown content") == ".md"


def test_validate_file_unsupported_extension():
    with pytest.raises(IngestionError, match="Unsupported file format"):
        validate_file("image.png", b"fake binary data")


def test_validate_file_empty_content():
    with pytest.raises(IngestionError, match="Uploaded file is empty"):
        validate_file("empty.txt", b"   ")


def test_extract_text_txt():
    content = b"Hello world! This is a simple test document."
    text, sections = extract_text_from_file("test.txt", content, ".txt")
    assert "Hello world!" in text
    assert len(sections) == 1
    assert sections[0]["section"] == "General"


def test_extract_text_markdown_sections():
    content = b"""# Refund Policy

## Section 1: Overview
Customers can request a refund within 30 days.

## Section 2: Exclusions
Digital goods cannot be refunded.
"""
    text, sections = extract_text_from_file("refund.md", content, ".md")
    assert "Refund Policy" in text
    assert len(sections) == 2
    assert sections[0]["section"] == "Section 1: Overview"
    assert sections[1]["section"] == "Section 2: Exclusions"


def test_extract_document_title():
    raw_md = "# Nexus Warranty Guide\n\nWarranty is 1 year."
    assert extract_document_title("warranty_guide.md", raw_md) == "Nexus Warranty Guide"

    raw_plain = "No markdown title present here."
    assert extract_document_title("shipping_policy_2026.txt", raw_plain) == "Shipping Policy 2026"


def test_chunk_document_metadata():
    sections = [
        {"section": "Section 1: Overview", "text": "This is a detailed overview of the refund policy for products."}
    ]
    chunks = chunk_document(
        filename="refund_policy.md",
        raw_text="This is a detailed overview of the refund policy for products.",
        sections=sections,
        chunk_size=30,
        chunk_overlap=5
    )

    assert len(chunks) > 0
    first_chunk = chunks[0]
    assert "id" in first_chunk
    assert first_chunk["id"].startswith("refund_policy.md_chunk_")
    assert first_chunk["metadata"]["filename"] == "refund_policy.md"
    assert first_chunk["metadata"]["source_type"] == "markdown"
    assert first_chunk["metadata"]["section"] == "Section 1: Overview"
    assert first_chunk["metadata"]["chunk_index"] == 0
