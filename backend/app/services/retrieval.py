from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from app.core.config import settings
from app.core.database import get_knowledge_collection
from app.services.embedding import get_embedding_provider, EmbeddingError


class RetrievalChunk(BaseModel):
    """Structured representation of a retrieved document chunk."""
    chunk_id: str
    title: str
    filename: str
    section: str
    chunk_index: int
    source_type: str
    content: str
    distance: Optional[float] = None
    score: Optional[float] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RetrievalResult(BaseModel):
    """Structured result of a retrieval query operation."""
    query: str
    total_retrieved: int
    top_k_requested: int
    chunks: List[RetrievalChunk]


class RetrievalService:
    """Service responsible for semantic search and chunk retrieval from ChromaDB."""

    def __init__(self, collection=None, embedding_provider=None):
        self.collection = collection
        self.embedding_provider = embedding_provider

    def _get_collection(self):
        if self.collection is None:
            return get_knowledge_collection()
        return self.collection

    def _get_embedding_provider(self):
        if self.embedding_provider is None:
            return get_embedding_provider()
        return self.embedding_provider

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        where_filter: Optional[Dict[str, Any]] = None
    ) -> RetrievalResult:
        """
        Execute semantic similarity search in ChromaDB for a natural language query.
        
        Args:
            query: The natural language search query.
            top_k: Number of relevant chunks to retrieve (defaults to settings.DEFAULT_RETRIEVAL_TOP_K).
            where_filter: Optional ChromaDB metadata filter.
            
        Returns:
            RetrievalResult containing ranked RetrievalChunk objects with complete metadata.
        """
        if not query or not query.strip():
            return RetrievalResult(
                query=query or "",
                total_retrieved=0,
                top_k_requested=top_k or settings.DEFAULT_RETRIEVAL_TOP_K,
                chunks=[]
            )

        k = top_k if (top_k is not None and top_k > 0) else settings.DEFAULT_RETRIEVAL_TOP_K
        coll = self._get_collection()
        total_docs_in_store = coll.count()

        if total_docs_in_store == 0:
            return RetrievalResult(
                query=query,
                total_retrieved=0,
                top_k_requested=k,
                chunks=[]
            )

        # Generate embedding for the search query
        provider = self._get_embedding_provider()
        query_vector = provider.embed_query(query.strip())

        # Clamp top_k to total records available
        n_results = min(k, total_docs_in_store)

        query_kwargs: Dict[str, Any] = {
            "query_embeddings": [query_vector],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"]
        }
        if where_filter:
            query_kwargs["where"] = where_filter

        results = coll.query(**query_kwargs)

        chunks: List[RetrievalChunk] = []
        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0] if results.get("distances") else []

        for i in range(len(ids)):
            meta = metas[i] if i < len(metas) and metas[i] else {}
            dist = distances[i] if i < len(distances) else None
            # Convert cosine / L2 distance to an intuitive similarity score (0.0 to 1.0)
            score = round(max(0.0, 1.0 - (dist if dist is not None else 0.0)), 4) if dist is not None else None

            filename = meta.get("filename", "unknown_source")
            title = meta.get("title", filename)
            section = meta.get("section", "General")
            chunk_idx = meta.get("chunk_index", i)
            source_type = meta.get("source_type", "unknown")

            chunks.append(
                RetrievalChunk(
                    chunk_id=ids[i],
                    title=title,
                    filename=filename,
                    section=section,
                    chunk_index=chunk_idx,
                    source_type=source_type,
                    content=docs[i] if i < len(docs) else "",
                    distance=dist,
                    score=score,
                    metadata=meta
                )
            )

        return RetrievalResult(
            query=query,
            total_retrieved=len(chunks),
            top_k_requested=k,
            chunks=chunks
        )


def retrieve_relevant_chunks(
    query: str,
    top_k: Optional[int] = None,
    collection=None
) -> List[RetrievalChunk]:
    """Helper function to directly retrieve chunks."""
    service = RetrievalService(collection=collection)
    res = service.retrieve(query=query, top_k=top_k)
    return res.chunks
