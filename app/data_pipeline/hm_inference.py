
from pathlib import Path
import argparse

import duckdb
import joblib
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = ROOT / "data/processed/hm/weekly_article_features.parquet"
MODEL_FILE = ROOT / "models/demand_model.joblib"

CATEGORICAL_FEATURES = [
    "product_type_name",
    "product_group_name",
    "department_name",
    "index_group_name",
    "colour_group_name",
    "garment_group_name",
]

NUMERIC_FEATURES = [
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

FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES


def predict_article_demand(article_id: str) -> dict:
    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    if not MODEL_FILE.exists():
        raise FileNotFoundError(MODEL_FILE)

    model = joblib.load(MODEL_FILE)
    con = duckdb.connect()

    try:
        row = con.execute(
            """
            SELECT *
            FROM read_parquet(?)
            WHERE article_id = ?
            ORDER BY week_start DESC
            LIMIT 1
            """,
            [str(DATA_FILE), str(article_id)],
        ).fetchdf()
    finally:
        con.close()

    if row.empty:
        return {
            "status": "not_found",
            "article_id": article_id,
            "message": "Article not found in the historical fashion dataset.",
        }

    as_of_week = pd.Timestamp(row.iloc[0]["week_start"])
    target_week = pd.Timestamp(row.iloc[0]["target_week"])

    X = row[FEATURES].copy()
    trained_categories = model.booster_.pandas_categorical

    if trained_categories is None:
        raise ValueError("Model categorical metadata is missing.")

    if len(trained_categories) != len(CATEGORICAL_FEATURES):
        raise ValueError("Categorical feature schema mismatch.")

    for column, categories in zip(
        CATEGORICAL_FEATURES,
        trained_categories,
    ):
        values = X[column].fillna("Unknown")
        values = values.where(values.isin(categories), None)
        X[column] = pd.Categorical(values, categories=categories)

    prediction = max(0.0, float(model.predict(X)[0]))

    return {
        "status": "success",
        "forecast_type": "trained_article_demand_model",
        "article_id": str(article_id),
        "as_of_week": str(as_of_week.date()),
        "forecast_week": str(target_week.date()),
        "forecast_horizon_days": 7,
        "predicted_units": round(prediction, 2),
        "observed_current_week_units": float(
            row.iloc[0]["demand_current_week"]
        ),
        "model": "LightGBM article-demand forecaster",
        "model_version": "historical_fashion_demand_v1",
        "limitations": [
            "Historical fashion research data only.",
            "One article and one week per prediction.",
            "Not a live availability, inventory, or purchasing forecast.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("article_id")
    args = parser.parse_args()

    result = predict_article_demand(args.article_id)

    for key, value in result.items():
        print(f"{key}: {value}")
