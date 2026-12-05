"""Persistent, offline-capable vector storage for Stockline knowledge."""

import hashlib
import math
import re
from pathlib import Path
from typing import Any

import chromadb


APP_DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DEFAULT_DB_PATH = APP_DATA_DIR / "chroma"
DEFAULT_COLLECTION = "fashion_knowledge"
EMBEDDING_DIMENSIONS = 192


class LocalHashEmbedding:
    """A deterministic local embedding function with no model download.

    The previous Chroma default embedding function lazily downloads a model on
    its first request.  That made both local development and tests dependent
    on DNS availability.  This signed feature-hash embedding is intentionally
    simple, reproducible, and adequate for ranking the small editorial corpus.
    It must not be presented as a trained semantic model.
    """

    def __call__(self, input: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []

        for document in input:
            vector = [0.0] * EMBEDDING_DIMENSIONS
            terms = re.findall(r"[a-z0-9]+", document.lower())

            for term in terms:
                digest = hashlib.blake2b(
                    term.encode("utf-8"), digest_size=8
                ).digest()
                value = int.from_bytes(digest, byteorder="big")
                index = value % EMBEDDING_DIMENSIONS
                sign = 1.0 if value & 1 else -1.0
                vector[index] += sign

            magnitude = math.sqrt(sum(value * value for value in vector))
            vectors.append(
                [value / magnitude if magnitude else value for value in vector]
            )

        return vectors

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        """Provide Chroma's explicit document-embedding protocol."""

        return self(input)

    def embed_query(self, input: list[str]) -> list[list[float]]:
        """Provide Chroma's explicit query-embedding protocol."""

        return self(input)

    @staticmethod
    def is_legacy() -> bool:
        """Implement Chroma's serialisable embedding-function protocol."""

        return False

    @staticmethod
    def name() -> str:
        # Chroma persisted the previous built-in function as ``default``.
        # Keeping that compatibility name lets existing local collections be
        # reopened and migrated to the offline implementation transparently.
        return "default"

    @staticmethod
    def build_from_config(config: dict[str, Any]) -> "LocalHashEmbedding":
        """Rebuild the stateless local embedding function from Chroma config."""

        del config
        return LocalHashEmbedding()

    @staticmethod
    def validate_config(config: dict[str, Any]) -> None:
        """The local hashing implementation has no configurable parameters."""

        if config:
            raise ValueError("LocalHashEmbedding does not accept configuration.")

    @staticmethod
    def default_space() -> str:
        return "cosine"

    @staticmethod
    def supported_spaces() -> list[str]:
        return ["cosine"]

    @staticmethod
    def get_config() -> dict[str, Any]:
        return {}


def get_collection(
    collection_name: str = DEFAULT_COLLECTION,
    persist_directory: str | Path = DEFAULT_DB_PATH,
):
    """Get or create a persistent ChromaDB collection."""
    client = chromadb.PersistentClient(path=str(persist_directory))

    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
        embedding_function=LocalHashEmbedding(),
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
    query_terms = set(re.findall(r"[a-z0-9]+", query.lower()))

    for index, document_id in enumerate(results["ids"][0]):
        distance = results["distances"][0][index]
        document = results["documents"][0][index]
        document_terms = set(re.findall(r"[a-z0-9]+", document.lower()))
        shared_terms = query_terms.intersection(document_terms)

        # Hash embeddings are deliberately local rather than a downloaded
        # semantic model.  Preserve a relevant exact-term match even when its
        # cosine distance is less compact than a trained embedding's score.
        if distance > max_distance and not shared_terms:
            continue

        matches.append({
            "id": document_id,
            "document": document,
            "metadata": results["metadatas"][0][index],
            "distance": distance,
            "relevance": round(1 - distance, 3),
            "matched_terms": sorted(shared_terms),
        })

    return matches


def collection_count(
    collection_name: str = DEFAULT_COLLECTION,
) -> int:
    """Return the number of documents in a collection."""
    return get_collection(collection_name).count()
