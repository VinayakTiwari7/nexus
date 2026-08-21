import os
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.core.config import settings

COLLECTION_NAME = "nexus_knowledge"


def get_chroma_client():
    """Create or return a persistent ChromaDB client."""
    persist_dir = os.path.abspath(settings.CHROMA_PERSIST_DIRECTORY)
    os.makedirs(persist_dir, exist_ok=True)
    return chromadb.PersistentClient(
        path=persist_dir,
        settings=ChromaSettings(anonymized_telemetry=False)
    )


def get_knowledge_collection(client=None):
    """Retrieve or create the Nexus knowledge document collection."""
    if client is None:
        client = get_chroma_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"description": "Nexus Knowledge Base Documents"}
    )
