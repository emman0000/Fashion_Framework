"""Serve trained stockout-risk and demand models for the retail inventory data."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import duckdb
import joblib
import numpy as np
import pandas as pd

from app.config import BASE_DIR


RAW_DIR = BASE_DIR / "data" / "raw" / "retail_inventory" / "Retail Transactions and Stocks Data"
ARTIFACT_PATH = BASE_DIR / "models" / "retail_inventory" / "replenishment_models.joblib"


@lru_cache(maxsize=1)
def _artifacts() -> dict[str, Any]:
    if not ARTIFACT_PATH.exists():
        raise FileNotFoundError("Trained retail replenishment artifacts are unavailable.")
    return joblib.load(ARTIFACT_PATH)


def _latest_features() -> pd.DataFrame:
    inventory_path = RAW_DIR / "retail_inventory_ml_apl.csv"
    sales_path = RAW_DIR / "retail_sales_ml_apl.csv"
    if not inventory_path.exists() or not sales_path.exists():
        raise FileNotFoundError("Retail sales and inventory source files are unavailable.")
    inventory_sql_path = inventory_path.as_posix().replace("'", "''")
    sales_sql_path = sales_path.as_posix().replace("'", "''")
    connection = duckdb.connect()
    try:
        return connection.execute(f"""
            WITH inventory AS (
                SELECT * FROM read_csv_auto('{inventory_sql_path}')
            ), sales AS (
                SELECT *, CASE WHEN "Is Return" = 1 THEN -"Qty Sold" ELSE "Qty Sold" END AS net_qty
                FROM read_csv_auto('{sales_sql_path}')
            ), latest AS (
                SELECT *, ROW_NUMBER() OVER (
                    PARTITION BY "Product No", "Store" ORDER BY "Start Date"::DATE DESC
                ) AS latest_rank
                FROM inventory
            )
            SELECT
                i."Start Date"::DATE AS snapshot_date,
                i."Product No", i."Product Description", i."Store", i."Supplier",
                i."Product Division", i."Product Category", i."Product Subcategory",
                i."Product Segment", i."Store Type", i."Sales Channel", i."Stock Status",
                i."Qty on hand", i."Stock Unit Selling Price", i."Stock Unit Cost Price",
                EXTRACT(month FROM i."Start Date"::DATE) AS month,
                EXTRACT(dow FROM i."Start Date"::DATE) AS day_of_week,
                COALESCE(p7.net_units, 0) AS past_7d_net_units,
                COALESCE(p28.net_units, 0) AS past_28d_net_units,
                COALESCE(p28.return_units, 0) AS past_28d_returns
            FROM latest i
            LEFT JOIN LATERAL (
                SELECT SUM(net_qty) AS net_units FROM sales s
                WHERE s."Product No" = i."Product No" AND s."Store" = i."Store"
                  AND s."Transaction Date"::DATE >= i."Start Date"::DATE - INTERVAL 7 DAY
                  AND s."Transaction Date"::DATE < i."Start Date"::DATE
            ) p7 ON TRUE
            LEFT JOIN LATERAL (
                SELECT SUM(net_qty) AS net_units,
                       SUM(CASE WHEN "Is Return" = 1 THEN "Qty Sold" ELSE 0 END) AS return_units
                FROM sales s
                WHERE s."Product No" = i."Product No" AND s."Store" = i."Store"
                  AND s."Transaction Date"::DATE >= i."Start Date"::DATE - INTERVAL 28 DAY
                  AND s."Transaction Date"::DATE < i."Start Date"::DATE
            ) p28 ON TRUE
            WHERE i.latest_rank = 1
        """).fetchdf()
    finally:
        connection.close()


def _model_features(frame: pd.DataFrame, artifacts: dict[str, Any]) -> pd.DataFrame:
    result = frame[artifacts["feature_columns"]].copy()
    for column in artifacts["categorical_columns"]:
        result[column] = pd.Categorical(
            result[column].fillna("Unknown").astype(str),
            categories=artifacts["categories"][column],
        )
    for column in set(artifacts["feature_columns"]) - set(artifacts["categorical_columns"]):
        result[column] = pd.to_numeric(result[column], errors="coerce").fillna(0.0)
    return result


def get_replenishment_intelligence(limit: int = 20) -> dict[str, Any]:
    """Return trained model outputs for the latest available retail snapshots."""

    artifacts = _artifacts()
    snapshots = _latest_features()
    features = _model_features(snapshots, artifacts)
    snapshots["predicted_next_7d_demand_units"] = np.clip(
        artifacts["demand_model"].predict(features), 0, None
    )
    snapshots["stockout_risk_probability"] = artifacts["risk_model"].predict_proba(features)[:, 1]
    ranked = snapshots.sort_values("stockout_risk_probability", ascending=False).head(limit)
    records = []
    for _, row in ranked.iterrows():
        records.append({
            "product_id": str(row["Product No"]),
            "product": str(row["Product Description"]),
            "store": str(row["Store"]),
            "supplier": str(row["Supplier"]),
            "category": str(row["Product Category"]),
            "stock_on_hand": int(row["Qty on hand"]),
            "observed_past_7d_net_units": round(float(row["past_7d_net_units"]), 3),
            "predicted_next_7d_demand_units": round(float(row["predicted_next_7d_demand_units"]), 3),
            "stockout_risk_probability": round(float(row["stockout_risk_probability"]), 4),
        })
    latest_date = pd.Timestamp(snapshots["snapshot_date"].max()).date().isoformat()
    return {
        "status": "success",
        "dataset_type": "separate_historical_retail_inventory_research",
        "models": {
            "demand": "LightGBM next-7-day store-product demand model",
            "stockout_risk": "LightGBM next-7-day stockout-risk model",
        },
        "latest_snapshot_date": latest_date,
        "product_store_snapshots_scored": int(len(snapshots)),
        "metrics": artifacts["metrics"],
        "top_stockout_risk": records,
        "limitations": artifacts["metrics"]["limitations"],
    }
