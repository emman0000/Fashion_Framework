"""ADK tools connecting fashion trend intelligence to RAG."""

from typing import Any

from app.trend_intelligence.pipeline import run_trend_intelligence
from app.trend_intelligence.storage import load_signals


def _signal_to_document(signal: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Convert a classified fashion signal into searchable text and metadata."""

    classifications = signal.get("classifications", {})

    if not isinstance(classifications, dict):
        classifications = {}

    classification_text = "; ".join(
        f"{key}: {', '.join(str(value) for value in values)}"
        for key, values in classifications.items()
        if isinstance(values, list) and values
    )

    document = (
        f"Source: {signal.get('source_name', 'Unknown')}\n"
        f"Title: {signal.get('title', 'Untitled fashion article')}\n"
        f"Description: {signal.get('description', '')}\n"
        f"Fashion classifications: {classification_text or 'None identified'}"
    )

    metadata = {
        "source_name": str(signal.get("source_name") or "Unknown"),
        "source_type": str(signal.get("source_type") or "unknown"),
        "published_at": str(signal.get("published_at") or "unknown"),
        "url": str(signal.get("url") or ""),
        "evidence_type": str(signal.get("evidence_type") or "editorial_mention"),
        "classification_status": str(
            signal.get("classification_status") or "unknown"
        ),
    }

    return document, metadata


def refresh_fashion_knowledge(
    max_items_per_source: int = 30,
) -> dict[str, Any]:
    """Collect, classify, score and index fashion intelligence."""

    pipeline_result = run_trend_intelligence(
        max_items_per_source=max_items_per_source
    )

    signals = load_signals()

    if not signals:
        return {
            "status": "no_data",
            "message": "No fashion signals are available to index.",
            "pipeline": pipeline_result,
        }

    documents = []
    ids = []
    metadatas = []

    for signal in signals:
        signal_id = signal.get("signal_id")

        if not signal_id:
            continue

        document, metadata = _signal_to_document(signal)
        documents.append(document)
        ids.append(str(signal_id))
        metadatas.append(metadata)

    if not documents:
        return {
            "status": "no_data",
            "message": "No valid fashion signals could be indexed.",
            "pipeline": pipeline_result,
        }

    # Import only for an explicit indexing request.  Chat must remain usable
    # when optional local Chroma dependencies are not installed.
    from app.rag.vector_store import add_documents

    vector_result = add_documents(
        documents=documents,
        ids=ids,
        metadatas=metadatas,
    )

    return {
        "status": "success",
        "pipeline_status": pipeline_result.get("status"),
        "collected": pipeline_result.get("collection", {}).get(
            "total_signals", 0
        ),
        "classified": pipeline_result.get("classification", {}).get(
            "classified_signals", 0
        ),
        "trends": pipeline_result.get("trends", []),
        "vector_store": vector_result,
        "message": "Fashion intelligence refreshed and indexed.",
    }


def search_fashion_knowledge(
    query: str,
    n_results: int = 5,
) -> dict[str, Any]:
    """Search classified fashion articles using semantic similarity."""

    if not query or not query.strip():
        return {
            "status": "error",
            "message": "Please provide a fashion research query.",
            "results": [],
        }

    try:
        from app.rag.vector_store import search_documents
    except ImportError:
        return {
            "status": "unavailable",
            "query": query,
            "result_count": 0,
            "results": [],
            "message": "Editorial semantic search is unavailable in this runtime.",
        }

    results = search_documents(
        query=query,
        n_results=n_results,
        max_distance=0.50,
        classified_only=True,
    )

    if not results:
        return {
            "status": "insufficient_relevant_evidence",
            "query": query,
            "result_count": 0,
            "results": [],
            "message": (
                "No classified articles met the relevance threshold. "
                "Do not make an editorially supported trend claim."
            ),
        }

    return {
        "status": "success",
        "query": query,
        "result_count": len(results),
        "results": results,
        "interpretation_note": (
            "Retrieved editorial articles indicate industry attention, "
            "not verified consumer demand or sales."
        ),
    }
