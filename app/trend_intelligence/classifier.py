
from __future__ import annotations

import re
from typing import Any


TAXONOMY = {
    "categories": {
        "dresses": ["dress", "gown", "maxi dress", "mini dress"],
        "tops": ["top", "shirt", "blouse", "tee", "t-shirt"],
        "trousers": ["trouser", "pants", "wide-leg", "wide leg"],
        "outerwear": ["coat", "jacket", "blazer", "trench"],
        "skirts": ["skirt", "midi skirt", "mini skirt"],
        "accessories": ["bag", "handbag", "shoe", "boot", "accessory"],
    },
    "colours": {
        "red": ["red", "burgundy", "cherry red"],
        "blue": ["blue", "navy", "cobalt"],
        "brown": ["brown", "chocolate", "espresso"],
        "green": ["green", "olive", "sage"],
        "pink": ["pink", "blush", "fuchsia"],
        "neutral": ["beige", "cream", "ivory", "white", "black", "grey"],
    },
    "materials": {
        "denim": ["denim", "jeans"],
        "leather": ["leather", "suede"],
        "linen": ["linen"],
        "cotton": ["cotton"],
        "silk": ["silk", "satin"],
        "knitwear": ["knit", "knitted", "cashmere", "wool"],
    },
    "silhouettes": {
    "oversized": ["oversized", "relaxed fit", "loose fit"],
    "tailored": ["tailored", "tailoring", "structured", "suiting"],
    "fitted": ["fitted", "bodycon", "slim fit"],
    "flowing": ["flowing", "fluid", "draped"],
    "wide_leg": ["wide-leg", "wide leg"],
    "layered": ["layering", "layered", "layered look"],
},

"aesthetics": {
    "minimalist": ["minimalist", "minimalism", "understated"],
    "bohemian": ["bohemian", "boho"],
    "streetwear": ["streetwear", "street style"],
    "preppy": ["preppy", "collegiate"],
    "romantic": ["romantic", "feminine", "ruffles"],
    "quiet_luxury": ["quiet luxury", "old money"],
    "maximalist": ["maximalist", "maximalism", "bold"],
    "dandy": ["dandy", "dandyism"],
    "vintage": ["vintage", "retro", "heritage"],
    "resortwear": ["resortwear", "resort wear"],
    "avant_garde": ["avant-garde", "experimental fashion"],
    },
}


def _find_matches(text: str, taxonomy: dict) -> list[str]:
    """Find taxonomy terms explicitly mentioned in the text."""
    matches = []

    for label, keywords in taxonomy.items():
        for keyword in keywords:
            pattern = r"(?<!\w)" + re.escape(keyword) + r"(?!\w)"

            if re.search(pattern, text):
                matches.append(label)
                break

    return matches


def classify_signal(signal: dict[str, Any]) -> dict[str, Any]:
    """
    Extract fashion concepts from an editorial signal.

    Only identifies concepts explicitly mentioned in the title
    or description. It does not infer consumer demand.
    """
    title = str(signal.get("title") or "")
    description = str(signal.get("description") or "")

    combined_text = f"{title} {description}".lower()

    classifications = {
        dimension: _find_matches(combined_text, values)
        for dimension, values in TAXONOMY.items()
    }

    total_matches = sum(
        len(values) for values in classifications.values()
    )

    return {
        **signal,
        "classifications": classifications,
        "classification_match_count": total_matches,
        "classification_status": (
            "classified" if total_matches else "unclassified"
        ),
        "classification_method": "keyword_taxonomy_v1",
    }


def classify_signals(
    signals: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Classify a collection of fashion signals."""
    return [classify_signal(signal) for signal in signals]
