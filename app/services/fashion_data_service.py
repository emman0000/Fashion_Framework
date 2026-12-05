"""Real historical-fashion data services backed by trained model artifacts.

The module deliberately keeps the raw source data local and returns only
catalogue-safe, aggregated records to the API.  Every demand value returned by
this module is produced by the registered LightGBM artifact; no baseline or
hand-written demand formula is used.
"""

from __future__ import annotations

import re
from collections import defaultdict
from difflib import SequenceMatcher, get_close_matches
from functools import lru_cache
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from app.services import model_service


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "hm"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "hm"
ARTICLES_FILE = RAW_DIR / "articles.csv"
CUSTOMERS_FILE = RAW_DIR / "customers.csv"
FEATURES_FILE = PROCESSED_DIR / "weekly_article_features.parquet"
FORECAST_CANDIDATE_COUNT = 5_000

MODEL_FEATURES = [
    "product_type_name",
    "product_group_name",
    "department_name",
    "index_group_name",
    "colour_group_name",
    "garment_group_name",
    "demand_current_week",
    "demand_lag_1",
    "demand_lag_2",
    "demand_lag_4",
    "demand_lag_8",
    "demand_lag_13",
    "demand_avg_4w",
    "demand_avg_8w",
    "demand_avg_13w",
    "average_price",
    "article_age_weeks",
    "week_of_year",
    "month",
]


class FashionDataUnavailableError(ValueError):
    """Raised when the required local historical-fashion data is absent."""


def _require_files() -> None:
    missing = [
        str(path.relative_to(PROJECT_ROOT))
        for path in (ARTICLES_FILE, CUSTOMERS_FILE, FEATURES_FILE)
        if not path.is_file()
    ]
    if missing:
        raise FashionDataUnavailableError(
            "Historical fashion data is not ready. Missing: " + ", ".join(missing)
        )


def _article_id(value: Any) -> str:
    """Use a stable ten-digit catalogue identifier without exposing source IDs."""

    return str(int(value)).zfill(10)


def _dataset_metadata(as_of_week: str, forecast_week: str) -> dict[str, Any]:
    return {
        "dataset_type": "historical_fashion_research",
        "as_of_week": as_of_week,
        "forecast_week": forecast_week,
        "forecast_model": "trained_article_demand_model",
    }


@lru_cache(maxsize=1)
def _forecast_frame() -> pd.DataFrame:
    """Score the most active current articles with the trained LightGBM model."""

    _require_files()
    con = duckdb.connect()
    try:
        query = """
            WITH latest_week AS (
                SELECT MAX(week_start) AS week_start
                FROM read_parquet(?)
            )
            SELECT
                f.article_id,
                f.week_start,
                f.target_week,
                f.product_type_name,
                f.product_group_name,
                f.department_name,
                f.index_group_name,
                f.colour_group_name,
                f.garment_group_name,
                f.demand_current_week,
                f.demand_lag_1,
                f.demand_lag_2,
                f.demand_lag_4,
                f.demand_lag_8,
                f.demand_lag_13,
                f.demand_avg_4w,
                f.demand_avg_8w,
                f.demand_avg_13w,
                f.average_price,
                f.article_age_weeks,
                f.week_of_year,
                f.month,
                COALESCE(a.prod_name, 'Article ' || CAST(f.article_id AS VARCHAR))
                    AS product,
                COALESCE(a.product_group_name, f.product_group_name, 'Uncategorised')
                    AS category,
                COALESCE(a.colour_group_name, f.colour_group_name, 'Unknown')
                    AS colour,
                COALESCE(a.detail_desc, '') AS description
            FROM read_parquet(?) AS f
            LEFT JOIN read_csv_auto(?) AS a
                ON CAST(f.article_id AS BIGINT) = CAST(a.article_id AS BIGINT)
            WHERE f.week_start = (SELECT week_start FROM latest_week)
            ORDER BY f.demand_current_week DESC, f.article_id
            LIMIT ?
        """
        frame = con.execute(
            query,
            [str(FEATURES_FILE), str(FEATURES_FILE), str(ARTICLES_FILE), FORECAST_CANDIDATE_COUNT],
        ).fetchdf()
    finally:
        con.close()

    if frame.empty:
        raise FashionDataUnavailableError("No latest-week article features were found.")

    response = model_service.predict(
        "hm_legacy_lightgbm",
        frame.loc[:, MODEL_FEATURES].to_dict("records"),
    )
    frame["predicted_next_week_units"] = [
        prediction["predicted_next_week_units"]
        for prediction in response["predictions"]
    ]
    frame["article_id"] = frame["article_id"].map(_article_id)
    frame["observed_current_week_units"] = frame["demand_current_week"].astype(float)
    frame["reference_price"] = frame["average_price"].astype(float)
    frame = frame.sort_values(
        ["predicted_next_week_units", "observed_current_week_units"],
        ascending=False,
        kind="stable",
    ).reset_index(drop=True)
    frame["rank"] = frame.index + 1
    return frame


def _article_record(row: pd.Series) -> dict[str, Any]:
    return {
        "product_id": str(row["article_id"]),
        "article_id": str(row["article_id"]),
        "product": str(row["product"]),
        "category": str(row["category"]),
        "colour": str(row["colour"]),
        "description": str(row["description"]),
        "reference_price": float(row["reference_price"]),
        "price_basis": "historical transaction average; currency is not supplied",
        "observed_current_week_units": float(row["observed_current_week_units"]),
        "predicted_next_week_units": float(row["predicted_next_week_units"]),
        "rank": int(row["rank"]),
    }


@lru_cache(maxsize=1)
def _catalogue_lookup() -> pd.DataFrame:
    _require_files()
    con = duckdb.connect()
    try:
        frame = con.execute(
            """
            SELECT
                article_id,
                COALESCE(prod_name, 'Article ' || CAST(article_id AS VARCHAR)) AS product,
                COALESCE(product_group_name, 'Uncategorised') AS category,
                COALESCE(colour_group_name, 'Unknown') AS colour,
                COALESCE(detail_desc, '') AS description
            FROM read_csv_auto(?)
            """,
            [str(ARTICLES_FILE)],
        ).fetchdf()
    finally:
        con.close()
    frame["article_id"] = frame["article_id"].map(_article_id)
    return frame.set_index("article_id", drop=False)


def _normalise_search_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _fuzzy_similarity(query: str, candidate: str) -> float:
    """Score misspellings against live catalogue text without fixed keywords."""

    query_words = _normalise_search_text(query).split()
    candidate_words = _normalise_search_text(candidate).split()
    if not query_words or not candidate_words:
        return 0.0
    word_score = sum(
        max(SequenceMatcher(None, word, option).ratio() for option in candidate_words)
        for word in query_words
    ) / len(query_words)
    phrase_score = SequenceMatcher(
        None, _normalise_search_text(query), _normalise_search_text(candidate)
    ).ratio()
    return 0.75 * word_score + 0.25 * phrase_score


@lru_cache(maxsize=1)
def _catalogue_search_index() -> tuple[pd.DataFrame, pd.Series, dict[str, tuple[int, ...]]]:
    """Build a vocabulary index once so typo search stays interactive."""

    catalogue = _catalogue_lookup().reset_index(drop=True).copy()
    searchable = (
        catalogue["product"].fillna("").astype(str)
        + " " + catalogue["category"].fillna("").astype(str)
        + " " + catalogue["colour"].fillna("").astype(str)
        + " " + catalogue["description"].fillna("").astype(str)
    ).map(_normalise_search_text)
    word_positions: defaultdict[str, set[int]] = defaultdict(set)
    for position, text in enumerate(searchable):
        for word in set(text.split()):
            if len(word) >= 2:
                word_positions[word].add(position)
    return catalogue, searchable, {
        word: tuple(positions) for word, positions in word_positions.items()
    }


@lru_cache(maxsize=128)
def search_catalogue(query: str, limit: int = 20) -> dict[str, Any]:
    """Find real catalogue articles with case-insensitive typo tolerance."""

    cleaned_query = _normalise_search_text(query)
    if len(cleaned_query) < 2:
        raise ValueError("Enter at least two characters to search the catalogue.")
    if not 1 <= limit <= 50:
        raise ValueError("Search limit must be between 1 and 50.")

    catalogue, normalised, word_positions = _catalogue_search_index()
    direct_matches = normalised.str.contains(re.escape(cleaned_query), regex=True, na=False)
    candidates = catalogue[direct_matches].copy()
    if not candidates.empty:
        candidates["search_score"] = 1.0
    else:
        matching_positions: set[int] = set()
        vocabulary = list(word_positions)
        for word in cleaned_query.split():
            close_words = get_close_matches(word, vocabulary, n=4, cutoff=0.64)
            for close_word in close_words:
                matching_positions.update(word_positions[close_word])
        # Misspellings are compared only against dynamically selected
        # vocabulary candidates, not against a fixed synonym list.
        candidates = catalogue.iloc[sorted(matching_positions)].copy()
        candidate_text = normalised.iloc[sorted(matching_positions)]
        candidates["_search_text"] = candidate_text.to_numpy()
        candidates["search_score"] = candidates["_search_text"].map(
            lambda value: _fuzzy_similarity(cleaned_query, str(value))
        )
        candidates = candidates[candidates["search_score"] >= 0.42]

    results = candidates.sort_values(
        ["search_score", "product"], ascending=[False, True]
    ).head(limit)
    return {
        "status": "success",
        "query": query,
        "result_count": int(len(results)),
        "results": [
            {
                "product_id": str(row.article_id),
                "article_id": str(row.article_id),
                "product": str(row.product),
                "category": str(row.category),
                "colour": str(row.colour),
                "description": str(row.description),
                "search_score": round(float(row.search_score), 4),
            }
            for row in results.itertuples(index=False)
        ],
        "limitations": [
            "Search matches historical catalogue text; it does not confirm live availability, sizes, or current offers."
        ],
    }


@lru_cache(maxsize=1)
def _research_profiles() -> dict[str, str]:
    """Map neutral profile labels to anonymised historical customer IDs."""

    users = pd.read_parquet(
        PROJECT_ROOT / "models" / "artifacts" / "hm" / "hm_bpr_user_map.parquet"
    )
    if users.empty:
        raise FashionDataUnavailableError("The trained recommender has no user map.")
    positions = [round(index) for index in pd.Series(range(8)).mul((len(users) - 1) / 7)]
    return {
        f"profile-{index + 1:02d}": str(users.iloc[position]["customer_id"])
        for index, position in enumerate(positions)
    }


def get_research_profiles() -> list[dict[str, str]]:
    """Return neutral labels; historical customer identifiers stay server-side."""

    return [
        {
            "profile_id": profile_id,
            "label": f"Research profile {position:02d}",
            "description": "An anonymised historical shopper profile.",
        }
        for position, profile_id in enumerate(_research_profiles(), start=1)
    ]


@lru_cache(maxsize=64)
def _profile_recommendations(
    profile_id: str,
    limit: int,
    category: str | None = None,
) -> list[dict[str, Any]]:
    profiles = _research_profiles()
    if profile_id not in profiles:
        raise ValueError("Unknown research profile.")

    catalogue = _catalogue_lookup()
    candidate_article_ids: list[str] | None = None
    if category:
        query_terms = _normalise_search_text(category).split()
        searchable = (
            catalogue["product"].fillna("").astype(str)
            + " " + catalogue["category"].fillna("").astype(str)
            + " " + catalogue["colour"].fillna("").astype(str)
        ).map(_normalise_search_text)
        matches = catalogue[
            searchable.map(lambda value: all(term in value for term in query_terms))
        ]
        # A conversational phrase such as "black denim" is not necessarily
        # a catalogue category.  If it has no compatible items in the BPR
        # universe, fall back to the unfiltered trained ranking rather than
        # returning a false "no recommendations" answer.
        if not matches.empty:
            candidate_article_ids = [
                str(int(article_id)) for article_id in matches["article_id"].tolist()
            ]
        if not candidate_article_ids:
            return []

    ranked = model_service.recommend(
        profiles[profile_id],
        limit=limit,
        candidate_article_ids=candidate_article_ids,
    )
    forecasted = _forecast_frame().set_index("article_id", drop=False)
    recommendations: list[dict[str, Any]] = []
    for item in ranked["recommendations"]:
        article_id = _article_id(item["article_id"])
        if article_id not in catalogue.index:
            continue
        article = catalogue.loc[article_id]
        forecast = forecasted.loc[article_id] if article_id in forecasted.index else None
        recommendations.append(
            {
                "product_id": article_id,
                "article_id": article_id,
                "product": str(article["product"]),
                "category": str(article["category"]),
                "colour": str(article["colour"]),
                "description": str(article["description"]),
                "reference_price": (
                    float(forecast["reference_price"]) if forecast is not None else None
                ),
                "price_basis": "historical transaction average when available",
                "predicted_next_week_units": (
                    float(forecast["predicted_next_week_units"])
                    if forecast is not None
                    else None
                ),
                "ranking_score": float(item["ranking_score"]),
            }
        )
    return recommendations


def get_recommendations(
    profile_id: str = "profile-01",
    limit: int = 8,
    category: str | None = None,
) -> dict[str, Any]:
    """Run the trained BPR recommender for one anonymised research profile."""

    if not 1 <= limit <= 20:
        raise ValueError("limit must be between 1 and 20.")
    return {
        "status": "success",
        "profile_id": profile_id,
        "recommendation_model": "trained_customer_article_recommender",
        "recommendations": _profile_recommendations(
            profile_id,
            limit,
            category.strip() if category else None,
        ),
        "limitations": [
            "Recommendations are for an anonymised historical research profile, not the current application user.",
            "The dataset does not provide live availability, sizes, fit, or current offers.",
        ],
    }


def get_product_intelligence(limit: int = 50) -> dict[str, Any]:
    frame = _forecast_frame()
    visible = frame.head(limit)
    metadata = _dataset_metadata(
        str(frame.iloc[0]["week_start"].date()),
        str(frame.iloc[0]["target_week"].date()),
    )
    return {
        "status": "success",
        "dataset": metadata,
        "rankings": [_article_record(row) for _, row in visible.iterrows()],
        "opportunities": [],
        "trend_data_status": "separate_editorial_evidence",
        "limitations": [
            f"Forecasts rank {len(frame):,} active articles using the trained next-week demand model.",
            "Historical transaction data does not include live stock, supplier costs, margins, or current availability.",
        ],
    }


def get_demand_planning() -> dict[str, Any]:
    frame = _forecast_frame()
    as_of_week = str(frame.iloc[0]["week_start"].date())
    forecast_week = str(frame.iloc[0]["target_week"].date())
    top_articles = [_article_record(row) for _, row in frame.head(20).iterrows()]
    return {
        "status": "success",
        "forecast": {
            "forecast_type": "trained_article_demand_model",
            "forecast_horizon_days": 7,
            "as_of_week": as_of_week,
            "forecast_week": forecast_week,
            "articles_forecasted": len(frame),
            "total_predicted_units": round(float(frame["predicted_next_week_units"].sum()), 2),
            "total_observed_current_week_units": round(float(frame["observed_current_week_units"].sum()), 2),
            "model": "LightGBM article-demand forecaster",
        },
        "replenishment": {
            "status": "not_available",
            "product_count": len(frame),
            "total_replenishment_units": None,
            "forecast_horizon_days": 7,
            "top_demand_articles": top_articles,
            "reason": "The historical source contains sales, not inventory-on-hand or supplier replenishment data.",
        },
    }


def get_customer_collection(limit: int = 50) -> dict[str, Any]:
    frame = _forecast_frame()
    metadata = _dataset_metadata(
        str(frame.iloc[0]["week_start"].date()),
        str(frame.iloc[0]["target_week"].date()),
    )
    profile_id = next(iter(_research_profiles()))
    return {
        "status": "success",
        "dataset": metadata,
        "currency": None,
        "products": [_article_record(row) for _, row in frame.head(limit).iterrows()],
        "research_profiles": get_research_profiles(),
        "selected_research_profile": profile_id,
        "personalised_recommendations": get_recommendations(profile_id, limit=8),
        "limitations": [
            "Catalogue records and prices are historical research data, not live offers.",
            "Recommendations use an anonymised historical profile and are not personalisation for the current user.",
        ],
    }


def get_business_dashboard() -> dict[str, Any]:
    products = get_product_intelligence()
    planning = get_demand_planning()
    forecast = planning["forecast"]
    top_product = products["rankings"][0] if products["rankings"] else None
    return {
        "status": "success",
        "business": {"name": "Stockline", "currency": None, "target_season": "Historical research"},
        "dataset": products["dataset"],
        "metrics": {
            "articles_forecasted": forecast["articles_forecasted"],
            "predicted_next_week_units": forecast["total_predicted_units"],
            "observed_current_week_units": forecast["total_observed_current_week_units"],
            "forecast_horizon_days": forecast["forecast_horizon_days"],
            "forecast_week": forecast["forecast_week"],
        },
        "products": products["rankings"],
        "inventory": planning["replenishment"],
        "summary": {
            "top_product": top_product,
            "recommendation": (
                f"Review {top_product['product']} first: it has the highest trained next-week demand prediction."
                if top_product
                else "No article forecast is available."
            ),
        },
        "limitations": products["limitations"] + [
            "This is demand planning, not an inventory or purchasing recommendation.",
        ],
    }
