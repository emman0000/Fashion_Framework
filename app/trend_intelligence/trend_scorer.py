
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any


def _parse_date(value: str | None) -> datetime | None:
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc)

    except (ValueError, TypeError):
        return None


def _normalise_trend(value: str) -> str:
    return value.strip().lower().replace("_", " ")


def score_trends(
    classified_signals: list[dict[str, Any]],
    historical_signals: list[dict[str, Any]] | None = None,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """
    Calculate transparent evidence-based trend scores.

    Scores are research heuristics, not trained predictions.
    Historical growth is calculated only when comparable
    historical observations are supplied.
    """
    now = now or datetime.now(timezone.utc)

    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    now = now.astimezone(timezone.utc)

    observations = defaultdict(list)

    for signal in classified_signals:
        classifications = signal.get("classifications", {})

        for dimension, trends in classifications.items():
            for trend in trends:
                key = _normalise_trend(trend)

                observations[key].append({
                    "source": signal.get("source_name", "unknown"),
                    "signal_id": signal.get("signal_id"),
                    "published_at": _parse_date(
                        signal.get("published_at")
                    ),
                })

    historical_counts = defaultdict(int)

    for signal in historical_signals or []:
        classifications = signal.get("classifications", {})

        for trends in classifications.values():
            for trend in set(trends):
                historical_counts[_normalise_trend(trend)] += 1

    results = []

    for trend, mentions in observations.items():
        mention_count = len(mentions)

        sources = {
            mention["source"]
            for mention in mentions
        }

        valid_dates = [
            mention["published_at"]
            for mention in mentions
            if mention["published_at"] is not None
        ]

        recent_mentions = sum(
            1 for date in valid_dates
            if 0 <= (now - date).total_seconds() <= 30 * 86400
        )

        recent_ratio = (
            recent_mentions / len(valid_dates)
            if valid_dates else 0.0
        )

        source_diversity = min(len(sources) / 5, 1.0)

        frequency_score = min(mention_count / 10, 1.0) * 100

        recency_score = recent_ratio * 100

        diversity_score = source_diversity * 100

        previous_mentions = historical_counts.get(trend, 0)

        if previous_mentions:
            growth_ratio = (
                mention_count - previous_mentions
            ) / previous_mentions

            growth_score = max(
                0,
                min(100, 50 + growth_ratio * 25)
            )

            growth_status = "historical_comparison_available"

        else:
            growth_score = None
            growth_status = "insufficient_history"

        # Do not fabricate momentum when there is no baseline.
        components = [
            (frequency_score, 0.40),
            (diversity_score, 0.30),
            (recency_score, 0.30),
        ]

        momentum_score = round(
            sum(score * weight for score, weight in components),
            2,
        )

        results.append({
            "trend": trend,
            "mention_count": mention_count,
            "source_count": len(sources),
            "sources": sorted(sources),
            "recent_mention_ratio": round(recent_ratio, 3),
            "frequency_score": round(frequency_score, 2),
            "source_diversity_score": round(diversity_score, 2),
            "recency_score": round(recency_score, 2),
            "momentum_score": momentum_score,
            "historical_mention_count": previous_mentions,
            "growth_score": (
                round(growth_score, 2)
                if growth_score is not None else None
            ),
            "growth_status": growth_status,
            "confidence": round(
                min(1.0, len(sources) / 5)
                * (0.5 + 0.5 * recent_ratio),
                2,
            ),
            "score_type": "editorial_signal_heuristic_v1",
            "limitations": [
                "Editorial mentions do not establish consumer demand.",
                "Historical growth requires comparable collection periods.",
                "Scores are heuristic, not trained predictions.",
            ],
        })

    return sorted(
        results,
        key=lambda item: item["momentum_score"],
        reverse=True,
    )
