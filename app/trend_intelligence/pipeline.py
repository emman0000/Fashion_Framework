
from __future__ import annotations

from typing import Any

from app.trend_intelligence.collectors import collect_fashion_signals
from app.trend_intelligence.classifier import classify_signals
from app.trend_intelligence.storage import add_signals, load_signals
from app.trend_intelligence.trend_scorer import score_trends


def run_trend_intelligence(
    max_items_per_source: int = 30,
) -> dict[str, Any]:
    """Run the complete Stockline trend intelligence pipeline."""

    # 1. Collect external fashion articles.
    collection = collect_fashion_signals(
        max_items_per_source=max_items_per_source
    )

    raw_signals = collection["signals"]

    if not raw_signals:
        return {
            "status": "no_data",
            "message": "No fashion signals were collected.",
            "sources": collection["sources"],
            "trends": [],
        }

    # 2. Classify fashion concepts.
    classified = classify_signals(raw_signals)

    # 3. Persist new observations.
    storage_result = add_signals(classified)

    # 4. Load all historical observations.
    historical = load_signals()

    # 5. Score current trends using the collected signals.
    trends = score_trends(
        classified_signals=classified,
        historical_signals=historical,
    )

    return {
        "status": "success",
        "collection": {
            "total_signals": len(raw_signals),
            "sources": collection["sources"],
        },
        "storage": storage_result,
        "classification": {
            "classified_signals": sum(
                1 for item in classified
                if item["classification_status"] == "classified"
            ),
            "unclassified_signals": sum(
                1 for item in classified
                if item["classification_status"] == "unclassified"
            ),
        },
        "trends": trends,
        "limitations": [
            "Editorial mentions do not prove consumer demand.",
            "Trend scores are heuristic, not trained predictions.",
            "Historical growth requires comparable time windows.",
            "Competitor and sales validation are not yet integrated.",
        ],
    }
