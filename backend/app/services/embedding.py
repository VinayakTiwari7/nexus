import hashlib
import numpy as np
from typing import List, Dict, Any, Optional
from app.core.config import settings


class EmbeddingError(Exception):
    """Exception raised when embedding generation fails."""
    pass


class DeterministicFallbackEmbeddings:
    """Deterministic offline fallback embedding generator for testing and local development."""
    def __init__(self, dimension: int = 768):
        self.dimension = dimension
        self.is_fallback = True
        self.model_name = "deterministic-fallback-pseudo-vector"

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        embeddings = []
        for text in texts:
            # Generate deterministic pseudo-embedding vector from text hash
            sha = hashlib.sha256(text.encode('utf-8')).digest()
            np.random.seed(int.from_bytes(sha[:4], byteorder='big'))
            vec = np.random.uniform(-1.0, 1.0, self.dimension)
            # Normalize vector
            norm = np.linalg.norm(vec)
            vec = (vec / norm).tolist() if norm > 0 else vec.tolist()
            embeddings.append(vec)
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        return self.embed_documents([text])[0]


class GeminiEmbeddingProvider:
    """Google Gemini embedding provider using GoogleGenerativeAIEmbeddings."""
    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None, dimension: Optional[int] = None):
        self.model_name = model or settings.EMBEDDING_MODEL
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.dimension = dimension or settings.EMBEDDING_DIMENSION
        self.is_fallback = False

        if not self.api_key or self.api_key.strip() in ("", "your_gemini_api_key_here"):
            raise EmbeddingError(
                "GEMINI_API_KEY is not configured or is a placeholder. "
                "Real semantic embeddings require a valid Gemini API key."
            )

        try:
            from langchain_google_genai import GoogleGenerativeAIEmbeddings
            self._client = GoogleGenerativeAIEmbeddings(
                model=self.model_name,
                google_api_key=self.api_key
            )
        except Exception as e:
            raise EmbeddingError(f"Failed to initialize Google Generative AI embeddings client: {str(e)}")

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        try:
            return self._client.embed_documents(texts)
        except Exception as e:
            raise EmbeddingError(f"Gemini embedding API call failed for documents: {str(e)}")

    def embed_query(self, text: str) -> List[float]:
        try:
            return self._client.embed_query(text)
        except Exception as e:
            raise EmbeddingError(f"Gemini embedding API call failed for query: {str(e)}")


def get_embedding_provider(mode: Optional[str] = None):
    """
    Returns the appropriate embedding provider based on configuration or explicit mode.
    Modes:
      - 'gemini': Explicitly enforce Google Gemini embeddings (raises EmbeddingError if unavailable).
      - 'offline': Explicitly use DeterministicFallbackEmbeddings.
      - 'auto' / None: Use settings.EMBEDDING_MODE. If 'auto', checks if valid GEMINI_API_KEY is configured.
    """
    selected_mode = (mode or settings.EMBEDDING_MODE).lower()

    if selected_mode == "gemini":
        return GeminiEmbeddingProvider()

    if selected_mode == "offline":
        return DeterministicFallbackEmbeddings(dimension=settings.EMBEDDING_DIMENSION)

    # Mode is 'auto'
    api_key = settings.GEMINI_API_KEY
    has_valid_key = bool(api_key and api_key.strip() not in ("", "your_gemini_api_key_here"))

    if has_valid_key:
        try:
            return GeminiEmbeddingProvider()
        except EmbeddingError as e:
            # In auto mode, if key was present but initialization failed, raise clearly
            raise e

    # If no key in auto mode, use fallback for local testing
    return DeterministicFallbackEmbeddings(dimension=settings.EMBEDDING_DIMENSION)


def get_embedding_info() -> Dict[str, Any]:
    """Return runtime information about the active embedding configuration."""
    api_key = settings.GEMINI_API_KEY
    has_valid_key = bool(api_key and api_key.strip() not in ("", "your_gemini_api_key_here"))
    mode = settings.EMBEDDING_MODE.lower()

    if mode == "gemini":
        active_mode = "gemini"
        provider_name = "Google Gemini Embeddings"
        model_name = settings.EMBEDDING_MODEL
        is_fallback = False
    elif mode == "offline":
        active_mode = "offline_fallback"
        provider_name = "Deterministic Offline Fallback"
        model_name = "deterministic-fallback-pseudo-vector"
        is_fallback = True
    else:  # auto
        if has_valid_key:
            active_mode = "gemini"
            provider_name = "Google Gemini Embeddings"
            model_name = settings.EMBEDDING_MODEL
            is_fallback = False
        else:
            active_mode = "offline_fallback"
            provider_name = "Deterministic Offline Fallback"
            model_name = "deterministic-fallback-pseudo-vector"
            is_fallback = True

    return {
        "active_mode": active_mode,
        "configured_mode": settings.EMBEDDING_MODE,
        "provider": provider_name,
        "model_name": model_name,
        "dimension": settings.EMBEDDING_DIMENSION,
        "is_fallback": is_fallback,
        "has_gemini_api_key": has_valid_key
    }
