"""Persistent vector storage for Stockline's fashion knowledge."""

from pathlib import Path
from typing import Any

import chromadb


APP_DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DEFAULT_DB_PATH = APP_DATA_DIR / "chroma"
DEFAULT_COLLECTION = "fashion_knowledge"


def get_collection(
    collection_name: str = DEFAULT_COLLECTION,
    persist_directory: str | Path = DEFAULT_DB_PATH,
):
    """Get or create a persistent ChromaDB collection."""
    client = chromadb.PersistentClient(path=str(persist_directory))

    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def add_documents(
    documents: list[str],
    ids: list[str],
    metadatas: list[dict[str, Any]] | None = None,
    collection_name: str = DEFAULT_COLLECTION,
) -> dict[str, Any]:
    """Embed and persist documents with their source metadata."""

    if not documents or not ids:
        raise ValueError("Documents and IDs cannot be empty.")

    if len(documents) != len(ids):
        raise ValueError("Documents and IDs must have equal lengths.")

    if any(not isinstance(doc, str) or not doc.strip() for doc in documents):
        raise ValueError("Every document must contain non-empty text.")

    if len(set(ids)) != len(ids):
        raise ValueError("Document IDs must be unique within the batch.")

    if metadatas is not None and len(metadatas) != len(documents):
        raise ValueError("Metadata and documents must have equal lengths.")

    collection = get_collection(collection_name)

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
    )

    return {
        "status": "success",
        "added": len(documents),
        "collection": collection_name,
        "total_documents": collection.count(),
    }


def search_documents(
    query: str,
    n_results: int = 5,
    collection_name: str = DEFAULT_COLLECTION,
    max_distance: float = 0.50,
    classified_only: bool = False,
) -> list[dict[str, Any]]:
    """Retrieve classified fashion documents above a relevance threshold."""

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if n_results < 1:
        raise ValueError("n_results must be at least 1.")

    if not 0 < max_distance <= 2:
        raise ValueError("max_distance must be greater than 0 and at most 2.")

    collection = get_collection(collection_name)

    if collection.count() == 0:
        return []

    query_args = {
        "query_texts": [query],
        "n_results": min(n_results, collection.count()),
        "include": ["documents", "metadatas", "distances"],
    }

    if classified_only:
        query_args["where"] = {
            "classification_status": "classified"
        }

    results = collection.query(**query_args)

    matches = []

    for index, document_id in enumerate(results["ids"][0]):
        distance = results["distances"][0][index]

        if distance > max_distance:
            continue

        matches.append({
            "id": document_id,
            "document": results["documents"][0][index],
            "metadata": results["metadatas"][0][index],
            "distance": distance,
            "relevance": round(1 - distance, 3),
        })

    return matches


def collection_count(
    collection_name: str = DEFAULT_COLLECTION,
) -> int:
    """Return the number of documents in a collection."""
    return get_collection(collection_name).count()
