import os
import re
import io
from typing import List, Dict, Any, Tuple
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.core.database import get_knowledge_collection
from app.services.embedding import get_embedding_provider

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


class IngestionError(Exception):
    """Custom exception for document ingestion errors."""
    pass


def validate_file(filename: str, file_bytes: bytes) -> str:
    """Validate file extension and size."""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise IngestionError(
            f"Unsupported file format '{ext}'. Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if not file_bytes or len(file_bytes.strip()) == 0:
        raise IngestionError("Uploaded file is empty.")

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise IngestionError(f"File size exceeds maximum allowed limit of {MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB.")

    return ext


def extract_text_from_file(filename: str, file_bytes: bytes, ext: str) -> Tuple[str, List[Dict[str, Any]]]:
    """
    Extract text content and page/section structure from uploaded bytes.
    Returns (raw_text, section_metadata_list)
    """
    sections: List[Dict[str, Any]] = []

    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            full_text_pages = []
            for idx, page in enumerate(reader.pages):
                page_text = page.extract_text() or ""
                if page_text.strip():
                    full_text_pages.append((idx + 1, page_text.strip()))

            if not full_text_pages:
                raise IngestionError("PDF contains no extractable text.")

            raw_text = "\n\n".join(text for _, text in full_text_pages)
            for page_num, page_text in full_text_pages:
                sections.append({"section": f"Page {page_num}", "text": page_text})
            return raw_text, sections

        except Exception as e:
            if isinstance(e, IngestionError):
                raise e
            raise IngestionError(f"Failed to parse PDF file: {str(e)}")

    else:
        # TXT or Markdown
        try:
            raw_text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            try:
                raw_text = file_bytes.decode("latin-1")
            except Exception as e:
                raise IngestionError(f"Could not decode text file: {str(e)}")

        if not raw_text.strip():
            raise IngestionError("Document text content is empty.")

        # Extract Markdown/Text headings as section hints
        heading_matches = list(re.finditer(r'^(#{1,6})\s+(.+)$', raw_text, re.MULTILINE))
        if heading_matches:
            for idx, match in enumerate(heading_matches):
                title = match.group(2).strip()
                start_pos = match.start()
                end_pos = heading_matches[idx + 1].start() if idx + 1 < len(heading_matches) else len(raw_text)
                section_text = raw_text[start_pos:end_pos].strip()
                
                # If this section only contains the heading itself without body text and next section exists, skip it
                non_heading_lines = [
                    line for line in section_text.splitlines()
                    if line.strip() and not re.match(r'^#{1,6}\s+', line.strip())
                ]
                if not non_heading_lines and idx + 1 < len(heading_matches):
                    continue

                sections.append({"section": title, "text": section_text})
            
            if not sections:
                sections.append({"section": "General", "text": raw_text})
        else:
            sections.append({"section": "General", "text": raw_text})

        return raw_text, sections


def extract_document_title(filename: str, raw_text: str) -> str:
    """Extract document title from first Markdown heading or filename."""
    match = re.search(r'^(#{1,6})\s+(.+)$', raw_text, re.MULTILINE)
    if match:
        return match.group(2).strip()
    base = os.path.basename(filename)
    return os.path.splitext(base)[0].replace("_", " ").replace("-", " ").title()


def chunk_document(
    filename: str,
    raw_text: str,
    sections: List[Dict[str, Any]],
    chunk_size: int = 500,
    chunk_overlap: int = 50
) -> List[Dict[str, Any]]:
    """
    Split text into chunks retaining source, section, and index metadata.
    """
    title = extract_document_title(filename, raw_text)
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    source_type = "pdf" if ext == "pdf" else ("markdown" if ext == "md" else "txt")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""]
    )

    chunks_data: List[Dict[str, Any]] = []
    chunk_counter = 0

    for sec in sections:
        sec_name = sec["section"]
        sec_text = sec["text"]
        sub_chunks = splitter.split_text(sec_text)

        for chunk_text in sub_chunks:
            if not chunk_text.strip():
                continue
            chunk_id = f"{filename}_chunk_{chunk_counter}"
            chunks_data.append({
                "id": chunk_id,
                "text": chunk_text.strip(),
                "metadata": {
                    "filename": filename,
                    "title": title,
                    "source_type": source_type,
                    "chunk_index": chunk_counter,
                    "section": sec_name,
                }
            })
            chunk_counter += 1

    return chunks_data


def process_and_store_document(
    filename: str,
    file_bytes: bytes,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
    collection=None
) -> Dict[str, Any]:
    """
    Full document ingestion pipeline:
    Validate -> Extract -> Chunk -> Embed -> Store in ChromaDB.
    """
    ext = validate_file(filename, file_bytes)
    raw_text, sections = extract_text_from_file(filename, file_bytes, ext)
    chunks = chunk_document(filename, raw_text, sections, chunk_size, chunk_overlap)

    if not chunks:
        raise IngestionError("Document yielded zero usable text chunks after splitting.")

    # Get ChromaDB collection
    if collection is None:
        collection = get_knowledge_collection()

    # Existing chunks for this filename should be replaced/cleared first to avoid stale duplicates
    existing_records = collection.get(where={"filename": filename})
    if existing_records and existing_records.get("ids"):
        collection.delete(ids=existing_records["ids"])

    # Prepare batch insertion
    ids = [c["id"] for c in chunks]
    texts = [c["text"] for c in chunks]
    metadatas = [c["metadata"] for c in chunks]

    # Generate Embeddings using isolated service
    embedding_provider = get_embedding_provider()
    embeddings = embedding_provider.embed_documents(texts)

    # Insert into ChromaDB
    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    doc_title = chunks[0]["metadata"]["title"]
    return {
        "filename": filename,
        "title": doc_title,
        "source_type": chunks[0]["metadata"]["source_type"],
        "chunks_count": len(chunks),
        "status": "ingested"
    }


def list_ingested_documents(collection=None) -> List[Dict[str, Any]]:
    """List distinct ingested documents and their chunk counts in ChromaDB."""
    if collection is None:
        collection = get_knowledge_collection()

    results = collection.get(include=["metadatas"])
    metadatas = results.get("metadatas", [])

    doc_map: Dict[str, Dict[str, Any]] = {}
    for meta in metadatas:
        if not meta or "filename" not in meta:
            continue
        fname = meta["filename"]
        if fname not in doc_map:
            doc_map[fname] = {
                "filename": fname,
                "title": meta.get("title", fname),
                "source_type": meta.get("source_type", "unknown"),
                "chunks_count": 0
            }
        doc_map[fname]["chunks_count"] += 1

    return list(doc_map.values())


def delete_ingested_document(filename: str, collection=None) -> bool:
    """Delete all chunks for a specific document filename."""
    if collection is None:
        collection = get_knowledge_collection()

    existing = collection.get(where={"filename": filename})
    if existing and existing.get("ids"):
        collection.delete(ids=existing["ids"])
        return True
    return False
