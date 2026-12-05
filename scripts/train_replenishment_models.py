"""Train inventory-risk models from the retail sales and stock dataset.

The training targets are observed future seven-day demand and observed
stockout in the next seven days.  They are deliberately not synthetic order
quantities: this dataset has no purchase-order or supplier-lead-time labels.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, roc_auc_score


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "retail_inventory" / "Retail Transactions and Stocks Data"
OUTPUT_DIR = ROOT / "models" / "retail_inventory"
MODEL_PATH = OUTPUT_DIR / "replenishment_models.joblib"
METRICS_PATH = OUTPUT_DIR / "evaluation_metrics.json"

CATEGORICAL_COLUMNS = [
    "Supplier",
    "Product Division",
    "Product Category",
    "Product Subcategory",
    "Product Segment",
    "Store",
    "Store Type",
    "Sales Channel",
    "Stock Status",
]
NUMERIC_COLUMNS = [
    "Qty on hand",
    "Stock Unit Selling Price",
    "Stock Unit Cost Price",
    "past_7d_net_units",
    "past_28d_net_units",
    "past_28d_returns",
    "month",
    "day_of_week",
]
FEATURE_COLUMNS = CATEGORICAL_COLUMNS + NUMERIC_COLUMNS


def _build_training_frame() -> pd.DataFrame:
    """Build point-in-time records without using future sales as features."""

    inventory_path = RAW_DIR / "retail_inventory_ml_apl.csv"
    sales_path = RAW_DIR / "retail_sales_ml_apl.csv"
    if not inventory_path.exists() or not sales_path.exists():
        raise FileNotFoundError("Retail sales and inventory CSV files are required.")

    connection = duckdb.connect()
    inventory_sql_path = inventory_path.as_posix().replace("'", "''")
    sales_sql_path = sales_path.as_posix().replace("'", "''")
    connection.execute(
        "CREATE VIEW inventory AS SELECT *, row_number() OVER () AS snapshot_id "
        f"FROM read_csv_auto('{inventory_sql_path}')"
    )
    connection.execute(
        "CREATE VIEW sales AS SELECT *, "
        "CASE WHEN \"Is Return\" = 1 THEN -\"Qty Sold\" ELSE \"Qty Sold\" END AS net_qty "
        f"FROM read_csv_auto('{sales_sql_path}')"
    )
    query = """
        SELECT
            i.snapshot_id,
            i."Start Date"::DATE AS snapshot_date,
            i."Qty on hand" AS "Qty on hand",
            i."Stock Unit Selling Price" AS "Stock Unit Selling Price",
            i."Stock Unit Cost Price" AS "Stock Unit Cost Price",
            i."Supplier", i."Product Division", i."Product Category",
            i."Product Subcategory", i."Product Segment", i."Store",
            i."Store Type", i."Sales Channel", i."Stock Status",
            EXTRACT(month FROM i."Start Date"::DATE) AS month,
            EXTRACT(dow FROM i."Start Date"::DATE) AS day_of_week,
            COALESCE(p7.net_units, 0) AS past_7d_net_units,
            COALESCE(p28.net_units, 0) AS past_28d_net_units,
            COALESCE(p28.return_units, 0) AS past_28d_returns,
            GREATEST(COALESCE(future.net_units, 0), 0) AS target_demand_7d,
            CASE WHEN COALESCE(future_stock.minimum_qty, i."Qty on hand") <= 0 THEN 1 ELSE 0 END AS target_stockout_7d
        FROM inventory i
        LEFT JOIN LATERAL (
            SELECT SUM(net_qty) AS net_units
            FROM sales s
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
        LEFT JOIN LATERAL (
            SELECT SUM(net_qty) AS net_units
            FROM sales s
            WHERE s."Product No" = i."Product No" AND s."Store" = i."Store"
              AND s."Transaction Date"::DATE >= i."Start Date"::DATE
              AND s."Transaction Date"::DATE < i."Start Date"::DATE + INTERVAL 7 DAY
        ) future ON TRUE
        LEFT JOIN LATERAL (
            SELECT MIN("Qty on hand") AS minimum_qty
            FROM inventory later
            WHERE later."Product No" = i."Product No" AND later."Store" = i."Store"
              AND later."Start Date"::DATE > i."Start Date"::DATE
              AND later."Start Date"::DATE <= i."Start Date"::DATE + INTERVAL 7 DAY
        ) future_stock ON TRUE
    """
    frame = connection.execute(query).fetchdf()
    connection.close()
    frame["snapshot_date"] = pd.to_datetime(frame["snapshot_date"])
    return frame


def _features(frame: pd.DataFrame, categories: dict[str, list[str]] | None = None) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    result = frame[FEATURE_COLUMNS].copy()
    resolved_categories: dict[str, list[str]] = categories or {}
    for column in CATEGORICAL_COLUMNS:
        if categories is None:
            resolved_categories[column] = sorted(result[column].fillna("Unknown").astype(str).unique().tolist())
        result[column] = pd.Categorical(result[column].fillna("Unknown").astype(str), categories=resolved_categories[column])
    for column in NUMERIC_COLUMNS:
        result[column] = pd.to_numeric(result[column], errors="coerce").fillna(0.0)
    return result, resolved_categories


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    frame = _build_training_frame().sort_values("snapshot_date").reset_index(drop=True)
    unique_dates = sorted(frame["snapshot_date"].unique())
    cutoff = pd.Timestamp(unique_dates[int(len(unique_dates) * 0.8)])
    train_frame = frame[frame["snapshot_date"] < cutoff].copy()
    test_frame = frame[frame["snapshot_date"] >= cutoff].copy()
    train_x, categories = _features(train_frame)
    test_x, _ = _features(test_frame, categories)

    demand_model = LGBMRegressor(
        n_estimators=400, learning_rate=0.05, num_leaves=31,
        subsample=0.85, colsample_bytree=0.85, random_state=42, n_jobs=-1,
    )
    risk_model = LGBMClassifier(
        n_estimators=400, learning_rate=0.05, num_leaves=31,
        subsample=0.85, colsample_bytree=0.85, random_state=42, n_jobs=-1,
        class_weight="balanced",
    )
    demand_model.fit(train_x, train_frame["target_demand_7d"])
    risk_model.fit(train_x, train_frame["target_stockout_7d"])

    demand_predictions = np.clip(demand_model.predict(test_x), 0, None)
    risk_probabilities = risk_model.predict_proba(test_x)[:, 1]
    metrics = {
        "dataset": "Retail Transactions and Stocks Data",
        "training_rows": int(len(train_frame)),
        "test_rows": int(len(test_frame)),
        "temporal_test_start": cutoff.date().isoformat(),
        "demand_7d": {
            "mae": float(mean_absolute_error(test_frame["target_demand_7d"], demand_predictions)),
            "rmse": float(mean_squared_error(test_frame["target_demand_7d"], demand_predictions) ** 0.5),
        },
        "stockout_risk_7d": {
            "roc_auc": float(roc_auc_score(test_frame["target_stockout_7d"], risk_probabilities)),
            "positive_rate": float(test_frame["target_stockout_7d"].mean()),
        },
        "limitations": [
            "The dataset has no purchase-order or supplier lead-time labels, so the model does not output an order quantity.",
            "Predictions apply only to this retail dataset's product and store identifiers, not the historical fashion catalogue.",
        ],
    }
    joblib.dump({
        "demand_model": demand_model,
        "risk_model": risk_model,
        "feature_columns": FEATURE_COLUMNS,
        "categorical_columns": CATEGORICAL_COLUMNS,
        "categories": categories,
        "metrics": metrics,
    }, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
