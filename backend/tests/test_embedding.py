import pytest
import numpy as np
from app.services.embedding import (
    DeterministicFallbackEmbeddings,
    GeminiEmbeddingProvider,
    EmbeddingError,
    get_embedding_provider,
    get_embedding_info
)
from app.core.config import settings


def test_deterministic_fallback_embeddings():
    embedder = DeterministicFallbackEmbeddings(dimension=768)
    assert embedder.dimension == 768
    assert embedder.is_fallback is True
    assert embedder.model_name == "deterministic-fallback-pseudo-vector"

    # Test single query embedding
    vec = embedder.embed_query("What is the refund policy?")
    assert isinstance(vec, list)
    assert len(vec) == 768
    norm = np.linalg.norm(vec)
    assert pytest.approx(norm, 0.001) == 1.0

    # Test deterministic property
    vec2 = embedder.embed_query("What is the refund policy?")
    assert vec == vec2

    # Test document batch embedding
    texts = ["Document one", "Document two", "Document three"]
    vecs = embedder.embed_documents(texts)
    assert len(vecs) == 3
    for v in vecs:
        assert len(v) == 768
        assert pytest.approx(np.linalg.norm(v), 0.001) == 1.0


def test_gemini_embedding_provider_missing_key_raises_error():
    with pytest.raises(EmbeddingError, match="GEMINI_API_KEY is not configured or is a placeholder"):
        GeminiEmbeddingProvider(api_key=None)

    with pytest.raises(EmbeddingError, match="GEMINI_API_KEY is not configured or is a placeholder"):
        GeminiEmbeddingProvider(api_key="your_gemini_api_key_here")


def test_get_embedding_provider_explicit_modes():
    # Explicit offline mode
    offline_prov = get_embedding_provider(mode="offline")
    assert isinstance(offline_prov, DeterministicFallbackEmbeddings)
    assert offline_prov.is_fallback is True

    # Explicit gemini mode without key raises error
    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY == "your_gemini_api_key_here":
        with pytest.raises(EmbeddingError):
            get_embedding_provider(mode="gemini")


def test_get_embedding_info():
    info = get_embedding_info()
    assert "active_mode" in info
    assert "provider" in info
    assert "model_name" in info
    assert "dimension" in info
    assert info["dimension"] == 768
    assert "is_fallback" in info
    assert "has_gemini_api_key" in info
