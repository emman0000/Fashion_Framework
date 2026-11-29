from pathlib import Path
import json

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = ROOT / "data/processed/hm/weekly_article_features.parquet"
MODEL_DIR = ROOT / "models/hm"

MODEL_FILE = MODEL_DIR / "demand_model.joblib"
METRICS_FILE = MODEL_DIR / "evaluation_metrics.json"
IMPORTANCE_FILE = MODEL_DIR / "feature_importance.csv"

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
TARGET = "target_next_week"


def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.maximum(np.asarray(predicted, dtype=float), 0)
    error = predicted - actual

    return {
        "mae": round(float(np.mean(np.abs(error))), 4),
        "rmse": round(float(np.sqrt(np.mean(error ** 2))), 4),
        "wape_percent": round(
            float(np.sum(np.abs(error)) / max(np.sum(actual), 1) * 100),
            4,
        ),
        "bias_percent": round(
            float(np.sum(error) / max(np.sum(actual), 1) * 100),
            4,
        ),
    }


def train_model():
    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading feature dataset...", flush=True)
    df = pd.read_parquet(DATA_FILE)
    df["target_week"] = pd.to_datetime(df["target_week"])

    # Exclude the incomplete final week.
    last_complete_target_week = pd.Timestamp("2020-09-14")

    complete = df[
        df["target_week"] <= last_complete_target_week
    ].copy()

    validation_weeks = sorted(
        complete["target_week"].drop_duplicates()
    )[-13:]

    validation_start = validation_weeks[0]

    train = complete[
        complete["target_week"] < validation_start
    ].copy()

    valid = complete[
        complete["target_week"].isin(validation_weeks)
    ].copy()

    print(f"Training rows: {len(train):,}", flush=True)
    print(f"Validation rows: {len(valid):,}", flush=True)
    print(f"Validation start: {validation_start.date()}", flush=True)
    print(f"Validation end: {validation_weeks[-1].date()}", flush=True)

    for column in CATEGORICAL_FEATURES:
        train[column] = train[column].fillna("Unknown").astype("category")
        valid[column] = pd.Categorical(
            valid[column].fillna("Unknown"),
            categories=train[column].cat.categories,
        )

    X_train = train[FEATURES]
    y_train = train[TARGET]
    X_valid = valid[FEATURES]
    y_valid = valid[TARGET]

    print("\nTraining LightGBM...", flush=True)

    model = lgb.LGBMRegressor(
        objective="regression",
        n_estimators=600,
        learning_rate=0.05,
        num_leaves=31,
        min_child_samples=100,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=1.0,
        max_bin=127,
        n_jobs=4,
        random_state=42,
        verbosity=-1,
    )

    model.fit(
        X_train,
        y_train,
        categorical_feature=CATEGORICAL_FEATURES,
        eval_set=[(X_valid, y_valid)],
        eval_metric="rmse",
        callbacks=[
            lgb.early_stopping(50),
            lgb.log_evaluation(25),
        ],
    )

    print("\nCalculating evaluation metrics...", flush=True)

    predictions = np.maximum(model.predict(X_valid), 0)
    actual = y_valid.to_numpy()

    metrics = {
        "model": calculate_metrics(actual, predictions),
        "previous_week_baseline": calculate_metrics(
            actual, valid["demand_current_week"]
        ),
        "four_week_average_baseline": calculate_metrics(
            actual, valid["demand_avg_4w"]
        ),
        "validation": {
            "rows": int(len(valid)),
            "weeks": len(validation_weeks),
            "first_target_week": str(validation_weeks[0].date()),
            "last_target_week": str(validation_weeks[-1].date()),
            "excluded_incomplete_week": "2020-09-21",
        },
        "training": {
            "rows": int(len(train)),
            "features": FEATURES,
            "best_iteration": int(model.best_iteration_),
        },
    }

    joblib.dump(model, MODEL_FILE)

    with METRICS_FILE.open("w") as file:
        json.dump(metrics, file, indent=4)

    importance = pd.DataFrame({
        "feature": FEATURES,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False)

    importance.to_csv(IMPORTANCE_FILE, index=False)

    print("\nH&M LIGHTGBM EVALUATION")
    print("=" * 50)

    for name in [
        "model",
        "previous_week_baseline",
        "four_week_average_baseline",
    ]:
        print(f"\n{name.upper()}")
        for metric, value in metrics[name].items():
            print(f"  {metric}: {value}")

    print("\nBest iteration:", model.best_iteration_)
    print("Saved model:", MODEL_FILE)
    print("Saved metrics:", METRICS_FILE)
    print("Saved feature importance:", IMPORTANCE_FILE)

    return metrics


if __name__ == "__main__":
    train_model()
