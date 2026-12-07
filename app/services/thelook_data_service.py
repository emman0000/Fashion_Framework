"""Serve unified model outputs trained on the local TheLook research dataset.

Every public function in this module reads point-in-time feature snapshots and
calls its stored trained artifact.  The previous H&M and separate-retail
services are left intact as legacy research code, but they are not imported by
the product routes once this service is wired in.
"""

from __future__ import annotations

import json
import re
from difflib import SequenceMatcher, get_close_matches
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import torch


ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "models" / "thelook"
PROCESSED_DIR = ROOT / "data" / "processed" / "thelook"
DEMAND_FEATURES = [
    "category", "brand", "department", "distribution_center_id", "retail_price",
    "demand_current_week", "demand_lag_1", "demand_lag_2", "demand_lag_4",
    "demand_avg_4w", "week_of_year", "month",
]
INVENTORY_FEATURES = [
    "category", "brand", "department", "distribution_center_id", "retail_price",
    "stock_on_hand", "demand_current_week", "demand_lag_1", "demand_avg_4w",
    "week_of_year", "month",
]


class TheLookDataUnavailableError(ValueError):
    """Raised when a required unified-data artifact is unavailable."""


def _require(*paths: Path) -> None:
    missing = [str(path.relative_to(ROOT)) for path in paths if not path.is_file()]
    if missing:
        raise TheLookDataUnavailableError("Unified TheLook artifacts are missing: " + ", ".join(missing))


@lru_cache(maxsize=1)
def _metrics() -> dict[str, Any]:
    path = MODEL_DIR / "evaluation_metrics.json"
    _require(path)
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _demand_artifact() -> dict[str, Any]:
    path = MODEL_DIR / "demand_model.joblib"
    _require(path)
    return joblib.load(path)


@lru_cache(maxsize=1)
def _inventory_artifact() -> dict[str, Any]:
    path = MODEL_DIR / "inventory_models.joblib"
    _require(path)
    return joblib.load(path)


def _model_frame(frame: pd.DataFrame, artifact: dict[str, Any]) -> pd.DataFrame:
    features = list(artifact["feature_columns"])
    categorical = set(artifact.get("categorical_columns", artifact.get("categories", {}).keys()))
    result = frame.loc[:, features].copy()
    for column in features:
        if column in categorical:
            values = result[column].fillna("Unknown").astype(str)
            # New/unseen labels become a native missing category, never a
            # made-up encoded score.
            result[column] = pd.Categorical(values.where(values.isin(artifact["categories"][column])), categories=artifact["categories"][column])
        else:
            result[column] = pd.to_numeric(result[column], errors="coerce").fillna(0.0)
    return result


def _metadata(as_of_week: str, forecast_week: str) -> dict[str, Any]:
    return {
        "dataset_type": "unified_synthetic_ecommerce_research",
        "dataset_name": "TheLook",
        "as_of_week": as_of_week,
        "forecast_week": forecast_week,
        "forecast_model": "trained_lightgbm_product_demand_model",
        "joined_entities": ["products", "orders", "customer events", "inventory units", "distribution centres"],
    }


@lru_cache(maxsize=1)
def _demand_frame() -> pd.DataFrame:
    path = PROCESSED_DIR / "latest_demand_features.parquet"
    _require(path, MODEL_DIR / "demand_model.joblib")
    frame = pd.read_parquet(path).copy()
    artifact = _demand_artifact()
    # Runtime inference is intentional: the saved snapshot supplies only
    # point-in-time inputs; prediction is made by the trained model here.
    frame["predicted_next_week_units"] = np.clip(artifact["model"].predict(_model_frame(frame, artifact)), 0, None)
    frame["observed_current_week_units"] = pd.to_numeric(frame["demand_current_week"], errors="coerce").fillna(0.0)
    frame = frame.sort_values(["predicted_next_week_units", "observed_current_week_units", "product_id"], ascending=[False, False, True], kind="stable").reset_index(drop=True)
    frame["rank"] = frame.index + 1
    return frame


def _product_record(row: pd.Series) -> dict[str, Any]:
    return {
        "product_id": str(int(row["product_id"])),
        "article_id": str(int(row["product_id"])),  # compatibility with existing cards
        "product": str(row["name"]),
        "category": str(row["category"]),
        "colour": "Not supplied by this catalogue",
        "brand": str(row["brand"]),
        "department": str(row["department"]),
        "description": f"{row['brand']} · {row['department']} · SKU {row['sku']}",
        "reference_price": float(row["retail_price"]),
        "price_basis": "synthetic catalogue retail price; currency is not specified",
        "observed_current_week_units": float(row["observed_current_week_units"]),
        "predicted_next_week_units": float(row["predicted_next_week_units"]),
        "rank": int(row["rank"]),
    }


def _normalise(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _similarity(query: str, candidate: str) -> float:
    query_words, candidate_words = _normalise(query).split(), _normalise(candidate).split()
    if not query_words or not candidate_words:
        return 0.0
    word_score = sum(max(SequenceMatcher(None, word, option).ratio() for option in candidate_words) for word in query_words) / len(query_words)
    phrase_score = SequenceMatcher(None, _normalise(query), _normalise(candidate)).ratio()
    return 0.75 * word_score + 0.25 * phrase_score


@lru_cache(maxsize=1)
def _catalogue_index() -> tuple[pd.DataFrame, pd.Series, dict[str, tuple[int, ...]]]:
    catalogue = _demand_frame().copy()
    searchable = (catalogue["name"].fillna("") + " " + catalogue["category"].fillna("") + " " + catalogue["brand"].fillna("") + " " + catalogue["department"].fillna("")).map(_normalise)
    positions: dict[str, set[int]] = {}
    for index, text in enumerate(searchable):
        for word in set(text.split()):
            if len(word) >= 2:
                positions.setdefault(word, set()).add(index)
    return catalogue, searchable, {word: tuple(value) for word, value in positions.items()}


@lru_cache(maxsize=128)
def search_catalogue(query: str, limit: int = 20) -> dict[str, Any]:
    """Search the actual unified catalogue, including typo-tolerant matches."""

    cleaned = _normalise(query)
    if len(cleaned) < 2:
        raise ValueError("Enter at least two characters to search the catalogue.")
    catalogue, text, index = _catalogue_index()
    direct = text.str.contains(re.escape(cleaned), regex=True, na=False)
    results = catalogue[direct].copy()
    if results.empty:
        candidates: set[int] = set()
        vocabulary = list(index)
        for word in cleaned.split():
            for close in get_close_matches(word, vocabulary, n=5, cutoff=0.62):
                candidates.update(index[close])
        results = catalogue.iloc[sorted(candidates)].copy()
        if not results.empty:
            results["search_score"] = text.iloc[sorted(candidates)].map(lambda candidate: _similarity(cleaned, candidate)).to_numpy()
            results = results[results["search_score"] >= 0.40]
    else:
        results["search_score"] = 1.0
    records = []
    for _, row in results.sort_values(["search_score", "predicted_next_week_units"], ascending=False).head(limit).iterrows():
        record = _product_record(row)
        record["search_score"] = round(float(row["search_score"]), 4)
        records.append(record)
    return {"status": "success", "query": query, "result_count": len(records), "results": records, "limitations": ["Search uses the synthetic TheLook catalogue. It cannot confirm real-world availability, sizes, or current offers."]}


@lru_cache(maxsize=1)
def _recommender_bundle() -> tuple[dict[str, Any], dict[str, Any]]:
    state_path, mapping_path = MODEL_DIR / "bpr_recommender.pt", MODEL_DIR / "recommender_mappings.json"
    _require(state_path, mapping_path)
    # The artifact is created locally by the project trainer. weights_only
    # prevents arbitrary object deserialisation when loading tensor data.
    payload = torch.load(state_path, map_location="cpu", weights_only=True)
    return payload, json.loads(mapping_path.read_text(encoding="utf-8"))


def _profiles() -> dict[str, dict[str, Any]]:
    _, mapping = _recommender_bundle()
    return {f"profile-{index + 1:02d}": profile for index, profile in enumerate(mapping["profiles"])}


def get_research_profiles() -> list[dict[str, str]]:
    return [{"profile_id": profile_id, "label": f"Synthetic research profile {index:02d}", "description": "An anonymised TheLook synthetic shopper profile."} for index, profile_id in enumerate(_profiles(), start=1)]


def _candidate_product_ids(category: str | None) -> set[int] | None:
    if not category:
        return None
    terms = _normalise(category).split()
    if not terms:
        return None
    frame = _demand_frame()
    text = (frame["name"] + " " + frame["category"] + " " + frame["brand"] + " " + frame["department"]).map(_normalise)
    matches = frame[text.map(lambda value: all(term in value for term in terms))]
    return set(matches["product_id"].astype(int).tolist()) or None


def get_recommendations(profile_id: str = "profile-01", limit: int = 8, category: str | None = None) -> dict[str, Any]:
    if not 1 <= limit <= 20:
        raise ValueError("limit must be between 1 and 20.")
    profiles = _profiles()
    if profile_id not in profiles:
        raise ValueError("Unknown research profile.")
    payload, mapping = _recommender_bundle()
    user_id = int(profiles[profile_id]["user_id"])
    user_index = mapping["user_to_index"].get(str(user_id))
    if user_index is None:
        raise TheLookDataUnavailableError("The selected profile is absent from the trained recommender.")
    reverse_products = {int(index): int(product) for product, index in mapping["product_to_index"].items()}
    allowed = _candidate_product_ids(category)
    seen = {int(value) for value in mapping["user_history"].get(str(user_id), [])}
    item_indices = [index for index, product in reverse_products.items() if product not in seen and (allowed is None or product in allowed)]
    if not item_indices:
        item_indices = [index for index, product in reverse_products.items() if product not in seen]
    state = payload["state_dict"]
    item_tensor = torch.tensor(item_indices, dtype=torch.long)
    scores = torch.mv(state["product_embeddings.weight"][item_tensor], state["user_embeddings.weight"][int(user_index)])
    take = min(limit, len(item_indices))
    values, positions = torch.topk(scores, k=take)
    catalogue = _demand_frame().set_index("product_id", drop=False)
    recommendations: list[dict[str, Any]] = []
    for score, position in zip(values.tolist(), positions.tolist(), strict=True):
        product_id = reverse_products[item_indices[position]]
        if product_id not in catalogue.index:
            continue
        record = _product_record(catalogue.loc[product_id])
        record["ranking_score"] = float(score)
        recommendations.append(record)
    return {"status": "success", "profile_id": profile_id, "recommendation_model": "trained_bpr_customer_product_recommender", "recommendations": recommendations, "limitations": ["Recommendations are generated for an anonymised synthetic research profile, not the person currently using the app.", "The synthetic catalogue does not provide live availability, sizes, fit, or current offers."]}


def get_product_intelligence(limit: int = 50) -> dict[str, Any]:
    frame = _demand_frame()
    as_of = pd.Timestamp(frame.iloc[0]["week"]).date().isoformat()
    forecast = pd.Timestamp(frame.iloc[0]["forecast_week"]).date().isoformat()
    return {"status": "success", "dataset": _metadata(as_of, forecast), "rankings": [_product_record(row) for _, row in frame.head(limit).iterrows()], "opportunities": [], "trend_data_status": "trained_shared_dataset_model", "limitations": [f"Forecasts rank {len(frame):,} unified catalogue products with the trained next-week demand model.", "TheLook is synthetic research data; it is not a live retailer feed."]}


def get_demand_planning() -> dict[str, Any]:
    frame = _demand_frame()
    top = [_product_record(row) for _, row in frame.head(20).iterrows()]
    return {"status": "success", "forecast": {"forecast_type": "trained_product_demand_model", "forecast_horizon_days": 7, "as_of_week": pd.Timestamp(frame.iloc[0]["week"]).date().isoformat(), "forecast_week": pd.Timestamp(frame.iloc[0]["forecast_week"]).date().isoformat(), "articles_forecasted": int(len(frame)), "total_predicted_units": round(float(frame["predicted_next_week_units"].sum()), 2), "total_observed_current_week_units": round(float(frame["observed_current_week_units"].sum()), 2), "model": "LightGBM product-demand forecaster"}, "replenishment": {"status": "available_as_stockout_risk", "product_count": int(len(frame)), "total_replenishment_units": None, "forecast_horizon_days": 7, "top_demand_articles": top, "reason": "The same dataset also provides inventory-unit snapshots and a stockout-risk model. It has no supplier lead-time or purchase-order labels, so it cannot produce a truthful order quantity."}}


def get_customer_collection(limit: int = 50) -> dict[str, Any]:
    product_data = get_product_intelligence(limit)
    profile_id = next(iter(_profiles()))
    return {"status": "success", "dataset": product_data["dataset"], "currency": None, "products": product_data["rankings"], "research_profiles": get_research_profiles(), "selected_research_profile": profile_id, "personalised_recommendations": get_recommendations(profile_id, limit=8), "limitations": ["Catalogue records and retail prices are synthetic research data, not live offers.", "Recommendations use an anonymised synthetic profile, not the current user."]}


def get_business_dashboard() -> dict[str, Any]:
    products, planning = get_product_intelligence(), get_demand_planning()
    forecast, top = planning["forecast"], products["rankings"][0] if products["rankings"] else None
    return {"status": "success", "business": {"name": "Stockline", "currency": None, "target_season": "Synthetic research"}, "dataset": products["dataset"], "metrics": {"articles_forecasted": forecast["articles_forecasted"], "predicted_next_week_units": forecast["total_predicted_units"], "observed_current_week_units": forecast["total_observed_current_week_units"], "forecast_horizon_days": 7, "forecast_week": forecast["forecast_week"]}, "products": products["rankings"], "inventory": planning["replenishment"], "summary": {"top_product": top, "recommendation": f"Review {top['product']} first: it has the highest model-predicted next-week demand." if top else "No product forecast is available."}, "limitations": products["limitations"] + ["Inventory risk can be scored from the same product and distribution-centre dataset; supplier ordering remains unsupported."]}


def predict_product_demand(product_id: str) -> dict[str, Any]:
    try:
        numeric_id = int(product_id)
    except (TypeError, ValueError):
        return {"status": "error", "message": "A numeric product ID is required."}
    matches = _demand_frame()[lambda frame: frame["product_id"] == numeric_id]
    if matches.empty:
        return {"status": "not_found", "product_id": str(product_id), "message": "This product ID is not in the unified catalogue."}
    return {"status": "success", "model": "LightGBM product-demand forecaster", "prediction": _product_record(matches.iloc[0])}


def get_replenishment_intelligence(limit: int = 20) -> dict[str, Any]:
    path = PROCESSED_DIR / "latest_inventory_features.parquet"
    _require(path, MODEL_DIR / "inventory_models.joblib")
    frame = pd.read_parquet(path).copy()
    artifact = _inventory_artifact()
    features = _model_frame(frame, artifact)
    frame["predicted_next_7d_demand_units"] = np.clip(artifact["demand_model"].predict(features), 0, None)
    risk_model = artifact.get("risk_model")
    frame["stockout_risk_probability"] = risk_model.predict_proba(features)[:, 1] if risk_model is not None else 0.0
    ranked = frame.sort_values(["stockout_risk_probability", "predicted_next_7d_demand_units"], ascending=False).head(limit)
    records = [{"product_id": str(int(row.product_id)), "product": str(row.name), "store": f"Distribution centre {row.distribution_center_id}", "supplier": "Not supplied by dataset", "category": str(row.category), "stock_on_hand": int(row.stock_on_hand), "observed_past_7d_net_units": round(float(row.demand_current_week), 3), "predicted_next_7d_demand_units": round(float(row.predicted_next_7d_demand_units), 3), "stockout_risk_probability": round(float(row.stockout_risk_probability), 4)} for row in ranked.itertuples(index=False)]
    report = _metrics()["inventory"]
    return {"status": "success", "dataset_type": "unified_synthetic_ecommerce_research", "models": {"demand": "LightGBM next-7-day product-centre demand model", "stockout_risk": "LightGBM end-of-next-week stockout-risk model"}, "latest_snapshot_date": pd.Timestamp(frame["week"].max()).date().isoformat(), "product_store_snapshots_scored": int(len(frame)), "metrics": {"demand_7d": {"mae": report["demand_mae"]}, "stockout_risk_7d": {"roc_auc": report["stockout_auc"], "positive_rate": report["positive_rate"]}}, "top_stockout_risk": records, "limitations": ["This is the same synthetic dataset and product-ID universe as the catalogue and demand forecasts.", "Stockout labels represent end-of-next-week depletion from inventory-unit records. The dataset has no supplier lead times or purchase-order labels, so the model does not output an order quantity.", "Stockout events are very rare in this synthetic holdout; interpret the high AUC cautiously."]}


def get_trend_forecast(horizon_weeks: int = 1, limit: int = 20) -> dict[str, Any]:
    if horizon_weeks not in (1, 2, 4):
        raise ValueError("Trend forecast horizon must be 1, 2, or 4 weeks.")
    path = PROCESSED_DIR / "latest_trend_features.parquet"
    artifact_path = MODEL_DIR / f"trend_{horizon_weeks}w.joblib"
    _require(path, artifact_path)
    frame = pd.read_parquet(path).copy()
    artifact = joblib.load(artifact_path)
    frame["predicted_share"] = np.clip(artifact["model"].predict(_model_frame(frame, artifact)), 0, 1)
    frame["change_percentage_points"] = (frame["predicted_share"] - frame["share_current"]) * 100
    frame = frame.sort_values("change_percentage_points", ascending=False)
    trends = [{"trend": str(row.category), "family": "product category", "current_share_percent": round(float(row.share_current) * 100, 3), "predicted_share_percent": round(float(row.predicted_share) * 100, 3), "change_percentage_points": round(float(row.change_percentage_points), 3), "direction": "rising" if row.change_percentage_points > 0 else "declining" if row.change_percentage_points < 0 else "flat"} for row in frame.head(limit).itertuples(index=False)]
    evaluation = _metrics()["trends"][str(horizon_weeks)]
    reference = pd.Timestamp(frame.iloc[0].week)
    return {"status": "success", "dataset_type": "unified_synthetic_ecommerce_research", "model": "LightGBM category purchase-share forecaster", "prediction_target": "future_purchase_share", "reference_week": reference.date().isoformat(), "forecast_week": (reference + pd.Timedelta(days=7 * horizon_weeks)).date().isoformat(), "horizon_weeks": horizon_weeks, "forecast_is_live": False, "forecast_count": int(len(frame)), "trends": trends, "evaluation": {"mae": evaluation["mae"], "wape_percent": evaluation["mae"] * 100, "persistence_baseline_wape_percent": None, "beats_persistence_baseline": None}, "limitations": ["Trend predictions use the same TheLook purchase history as demand and inventory, but they estimate category share rather than live-world fashion trends.", "TheLook is synthetic research data, not a live market feed."]}
