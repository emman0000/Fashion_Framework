
from typing import Any


WEIGHTS = {
    "demand_potential": 30,
    "profitability": 25,
    "customer_alignment": 20,
    "trend_alignment": 15,
    "competitor_positioning": 10,
}


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


def _product_attributes(product: dict[str, Any]) -> set[str]:
    text = (
        str(product.get("product", "")) + " "
        + str(product.get("category", ""))
    ).lower()

    aliases = {
        "cotton": ["cotton"],
        "linen": ["linen"],
        "trousers": ["trousers", "wide-leg"],
        "dress": ["dress"],
        "tops": ["t-shirt", "shirt"],
        "sets": ["co-ord", "set"],
    }

    return {
        attribute
        for attribute, terms in aliases.items()
        if any(term in text for term in terms)
    }


def _customer_alignment(product, customer_insights):
    attributes = _product_attributes(product)
    product_name = str(product.get("product", "")).lower()

    evidence = []
    scores = []

    for insight in customer_insights:
        preference = str(insight.get("preference", "")).lower()
        interest = str(insight.get("interest_level", "")).lower()

        score = None

        if "breathable" in preference:
            if attributes.intersection({"cotton", "linen"}):
                score = 100

        elif "comfortable everyday" in preference:
            if attributes.intersection({"cotton", "trousers", "sets"}):
                score = 80

        elif "affordable" in preference:
            price = product.get("historical_selling_price")
            if price is not None:
                score = 100 if float(price) <= 25 else (
                    60 if float(price) <= 40 else 30
                )

        elif "statement prints" in preference:
            if "print" in product_name:
                score = 100

        # Do not infer colours or other attributes absent from product data.
        if score is not None:
            if interest == "medium":
                score *= 0.6
            evidence.append(preference)
            scores.append(score)

    if not scores:
        return None, evidence

    return sum(scores) / len(scores), evidence


def _trend_alignment(product, classified_signals):
    product_attributes = _product_attributes(product)
    product_category = str(product.get("category", "")).lower()

    category_aliases = {
        "tops": {"tops"},
        "bottoms": {"trousers"},
        "dresses": {"dresses"},
        "sets": set(),
    }

    matching_signals = []
    matched_attributes = set()

    for signal in classified_signals:
        classifications = signal.get("classifications", {})
        if not isinstance(classifications, dict):
            continue

        signal_categories = {
            str(item).lower()
            for item in classifications.get("categories", [])
        }

        signal_attributes = {
            str(item).lower()
            for key, values in classifications.items()
            if key != "categories" and isinstance(values, list)
            for item in values
        }

        category_match = bool(
            signal_categories.intersection(
                category_aliases.get(product_category, set())
            )
        )

        attribute_match = product_attributes.intersection(
            signal_attributes
        )

        if category_match or attribute_match:
            matching_signals.append(signal)
            matched_attributes.update(attribute_match)

    if not matching_signals:
        return None, {
            "matching_signal_count": 0,
            "matched_attributes": [],
            "sources": [],
        }

    source_names = sorted({
        str(signal.get("source_name"))
        for signal in matching_signals
        if signal.get("source_name")
    })

    # This measures observed editorial alignment, not consumer demand.
    score = min(
        100,
        len(matching_signals) * 15
        + len(source_names) * 10
        + len(matched_attributes) * 10,
    )

    return score, {
        "matching_signal_count": len(matching_signals),
        "matched_attributes": sorted(matched_attributes),
        "sources": source_names,
    }


def _scored_trend_alignment(product, trend_data):
    """Match structured trend scores to explicit product/category terms."""
    if not isinstance(trend_data, dict):
        return None, None

    trends = trend_data.get("trends", [])
    if not isinstance(trends, list):
        return None, None

    product_terms = _product_attributes(product)
    product_text = (
        f"{product.get('product', '')} {product.get('category', '')}"
        .lower()
        .replace("_", " ")
        .replace("-", " ")
    )
    if "wide-leg" in product_text or "wide leg" in product_text:
        product_terms.add("wide leg")

    category_terms = {
        "tops": {"tops"},
        "bottoms": {"trousers", "wide leg"},
        "dresses": {"dress", "dresses"},
        "sets": {"sets"},
    }
    category = str(product.get("category", "")).strip().lower()
    product_terms.update(category_terms.get(category, set()))
    product_terms = {term.replace("_", " ").lower() for term in product_terms}

    matched = []
    for item in trends:
        if not isinstance(item, dict):
            continue
        label = str(item.get("trend") or item.get("name") or "")
        normalized_label = (
            label.strip().lower().replace("_", " ").replace("-", " ")
        )
        explicitly_named = (
            f" {normalized_label} " in f" {product_text} "
        )
        if not normalized_label or (
            normalized_label not in product_terms and not explicitly_named
        ):
            continue

        raw_score = item.get("momentum_score", item.get("relevance_score"))
        try:
            score = _clamp(float(raw_score))
        except (TypeError, ValueError):
            continue

        try:
            confidence = _clamp(float(item.get("confidence", 1.0)))
        except (TypeError, ValueError):
            confidence = 1.0

        matched.append({
            "trend": label,
            "momentum_score": score,
            "confidence": confidence,
            "source_count": item.get("source_count"),
            "sources": item.get("sources", []),
        })

    if not matched:
        return None, {
            "matching_trend_count": 0,
            "matched_trends": [],
            "matched_attributes": [],
            "sources": [],
        }

    total_confidence = sum(item["confidence"] for item in matched)
    if total_confidence:
        score = sum(
            item["momentum_score"] * item["confidence"]
            for item in matched
        ) / total_confidence
    else:
        score = sum(item["momentum_score"] for item in matched) / len(matched)

    source_names = sorted({
        str(source)
        for item in matched
        for source in (item["sources"] if isinstance(item["sources"], list) else [])
        if source
    })
    return score, {
        "matching_trend_count": len(matched),
        "matched_trends": matched,
        "matched_attributes": sorted({item["trend"] for item in matched}),
        "sources": source_names,
    }


def _build_explanation(
    overall_score: float | None,
    coverage_percent: float,
    components: dict[str, float | None],
    evidence: dict[str, Any],
) -> str:
    """Describe a ranking using only the evidence used by the scorer."""
    if overall_score is None:
        return "No component evidence was available to calculate an overall score."

    labels = {
        "demand_potential": "forecast demand",
        "profitability": "gross-margin potential",
        "customer_alignment": "customer preference alignment",
        "trend_alignment": "editorial trend alignment",
        "competitor_positioning": "competitor demand",
    }
    scored = [
        (labels[key], value)
        for key, value in components.items()
        if value is not None
    ]
    scored.sort(key=lambda item: item[1], reverse=True)
    strongest = ", ".join(
        f"{label} ({score:.1f}/100)" for label, score in scored[:2]
    )
    missing = [labels[key] for key, value in components.items() if value is None]

    explanation = (
        f"Overall score {overall_score:.1f}/100 with "
        f"{coverage_percent:.0f}% scoring coverage. Strongest available evidence: "
        f"{strongest}."
    )
    if missing:
        explanation += " No score was available for " + ", ".join(missing) + "."

    trend_evidence = evidence.get("fashion_trends", {})
    if trend_evidence.get("matching_trend_count"):
        explanation += (
            " Trend alignment reflects "
            f"{trend_evidence['matching_trend_count']} scored editorial trend(s); "
            "editorial attention does not establish consumer demand."
        )
    elif trend_evidence.get("matching_signal_count"):
        explanation += (
            " Trend alignment reflects "
            f"{trend_evidence['matching_signal_count']} classified editorial signal(s); "
            "editorial attention does not establish consumer demand."
        )
    return explanation


def score_commercial_opportunities(
    ranked_products: list[dict[str, Any]],
    forecasts: dict[str, Any],
    customer_insights: list[dict[str, Any]],
    classified_signals: list[dict[str, Any]],
    trend_data: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Combine commercial results with structured fashion trend intelligence."""

    forecast_lookup = {
        item["product"]: item
        for item in forecasts.get("forecasts", [])
    }

    results = []

    for product in ranked_products:
        name = product["product"]
        forecast = forecast_lookup.get(name)

        historical_demand = (
            product.get("historical_units_sold", 0)
        )

        forecast_demand = (
            forecast.get("forecast_units")
            if forecast else None
        )

        demand_score = None
        if forecast_demand is not None:
            demand_score = _clamp(
                float(forecast_demand) /
                max(
                    1,
                    max(
                        item.get("forecast_units", 0)
                        for item in forecasts.get("forecasts", [])
                    ),
                ) * 100
            )

        margin_score = product.get(
            "component_scores", {}
        ).get("gross_margin")

        customer_score, customer_evidence = (
            _customer_alignment(product, customer_insights)
        )

        trend_score, trend_evidence = _scored_trend_alignment(
            product, trend_data
        )
        if trend_evidence is None:
            trend_score, trend_evidence = _trend_alignment(
                product, classified_signals
            )

        competitor_score = product.get(
            "component_scores", {}
        ).get("competitor_demand")

        components = {
            "demand_potential": demand_score,
            "profitability": margin_score,
            "customer_alignment": customer_score,
            "trend_alignment": trend_score,
            "competitor_positioning": competitor_score,
        }

        available_weight = sum(
            WEIGHTS[key]
            for key, value in components.items()
            if value is not None
        )

        overall_score = None

        if available_weight:
            overall_score = sum(
                value * WEIGHTS[key]
                for key, value in components.items()
                if value is not None
            ) / available_weight

        evidence = {
            "historical_units_sold": historical_demand,
            "forecast_units": forecast_demand,
            "projected_gross_margin_percent": product.get(
                "projected_gross_margin_percent"
            ),
            "customer_preferences": customer_evidence,
            "fashion_trends": trend_evidence,
        }
        coverage_percent = round(
            available_weight / sum(WEIGHTS.values()) * 100,
            2,
        )
        rounded_score = (
            round(overall_score, 2)
            if overall_score is not None else None
        )

        results.append({
            "product_id": product.get("product_id", name),
            "product": name,
            "category": product.get("category"),
            "overall_score": rounded_score,
            "scoring_coverage_percent": coverage_percent,
            "component_scores": {
                key: round(value, 2) if value is not None else None
                for key, value in components.items()
            },
            "evidence": evidence,
            "explanation": _build_explanation(
                rounded_score,
                coverage_percent,
                components,
                evidence,
            ),
            "limitations": [
                "Business dataset is simulated.",
                "Forecast uses a historical baseline, not trained ML.",
                "Editorial attention does not prove consumer demand.",
                "Trend matching uses explicit product-name and category rules.",
            ],
        })

    results.sort(
        key=lambda item: (
            item["overall_score"] is not None,
            item["overall_score"] or 0,
        ),
        reverse=True,
    )

    for rank, item in enumerate(results, start=1):
        item["rank"] = rank

    return results
