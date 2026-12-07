"""Train the unified Stockline models from the local TheLook dataset.

TheLook is a synthetic ecommerce research dataset.  Unlike the previous
prototype sources, these models share product, customer, order, inventory and
distribution-centre identifiers.  This script deliberately produces model
artifacts and point-in-time feature snapshots; the application reads those
artifacts at runtime and never substitutes hand-written forecast scores.

Run from the project root:
    .\\.venv\\Scripts\\python.exe scripts\\train_thelook_models.py
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import torch
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, roc_auc_score
from torch import nn


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "thelook"
OUTPUT = ROOT / "models" / "thelook"
PROCESSED = ROOT / "data" / "processed" / "thelook"
RANDOM_STATE = 42
SALES_STATUSES = {"Complete", "Shipped", "Returned"}

DEMAND_CATEGORICAL = ["category", "brand", "department", "distribution_center_id"]
DEMAND_NUMERIC = [
    "retail_price", "demand_current_week", "demand_lag_1", "demand_lag_2",
    "demand_lag_4", "demand_avg_4w", "week_of_year", "month",
]
DEMAND_FEATURES = DEMAND_CATEGORICAL + DEMAND_NUMERIC
INVENTORY_CATEGORICAL = ["category", "brand", "department", "distribution_center_id"]
INVENTORY_NUMERIC = [
    "retail_price", "stock_on_hand", "demand_current_week", "demand_lag_1",
    "demand_avg_4w", "week_of_year", "month",
]
INVENTORY_FEATURES = INVENTORY_CATEGORICAL + INVENTORY_NUMERIC
TREND_FEATURES = ["category", "share_current", "share_lag_1", "share_lag_2", "share_lag_4", "week_of_year", "month"]


def _week_start(series: pd.Series) -> pd.Series:
    dates = pd.to_datetime(series, utc=True, errors="coerce").dt.tz_localize(None)
    return (dates - pd.to_timedelta(dates.dt.day_of_week, unit="D")).dt.normalize()


def _categorical_frame(
    frame: pd.DataFrame,
    categorical_columns: list[str],
    numeric_columns: list[str],
    categories: dict[str, list[str]] | None = None,
) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    """Build a stable LightGBM matrix without inferring values at serving time."""

    result = frame[categorical_columns + numeric_columns].copy()
    resolved = categories or {}
    for column in categorical_columns:
        values = result[column].fillna("Unknown").astype(str)
        if categories is None:
            resolved[column] = sorted({*values.unique().tolist(), "Unknown"})
        values = values.where(values.isin(resolved[column]), "Unknown")
        result[column] = pd.Categorical(values, categories=resolved[column])
    for column in numeric_columns:
        result[column] = pd.to_numeric(result[column], errors="coerce").fillna(0.0)
    return result, resolved


def _load_sources() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    required = [RAW / name for name in ("products.csv", "order_items.csv", "inventory_items.csv", "events.csv")]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("TheLook files are missing: " + ", ".join(missing))

    products = pd.read_csv(
        RAW / "products.csv",
        usecols=["id", "cost", "category", "name", "brand", "retail_price", "department", "sku", "distribution_center_id"],
    ).rename(columns={"id": "product_id"})
    products["product_id"] = products["product_id"].astype(int)
    products["distribution_center_id"] = products["distribution_center_id"].fillna(-1).astype(str)
    for column in ("category", "brand", "department", "name", "sku"):
        products[column] = products[column].fillna("Unknown").astype(str)

    orders = pd.read_csv(
        RAW / "order_items.csv",
        usecols=["id", "order_id", "user_id", "product_id", "inventory_item_id", "status", "created_at", "sale_price"],
    )
    orders = orders[orders["status"].isin(SALES_STATUSES)].copy()
    orders["created_at"] = pd.to_datetime(orders["created_at"], utc=True, errors="coerce")
    orders = orders.dropna(subset=["created_at", "user_id", "product_id"])
    orders["product_id"] = orders["product_id"].astype(int)
    orders["user_id"] = orders["user_id"].astype(int)
    orders["week"] = _week_start(orders["created_at"])

    inventory = pd.read_csv(
        RAW / "inventory_items.csv",
        usecols=["id", "product_id", "created_at", "sold_at", "product_distribution_center_id"],
    ).rename(columns={"id": "inventory_item_id", "product_distribution_center_id": "distribution_center_id"})
    inventory["product_id"] = inventory["product_id"].astype(int)
    inventory["distribution_center_id"] = inventory["distribution_center_id"].fillna(-1).astype(str)
    inventory["created_at"] = pd.to_datetime(inventory["created_at"], utc=True, errors="coerce")
    inventory["sold_at"] = pd.to_datetime(inventory["sold_at"], utc=True, errors="coerce")
    events = pd.read_csv(RAW / "events.csv", usecols=["user_id", "created_at", "uri", "event_type"])
    events = events[events["event_type"].isin(["product", "cart", "purchase"])].copy()
    events["product_id"] = pd.to_numeric(events["uri"].astype(str).str.extract(r"/product/(\d+)")[0], errors="coerce")
    events["created_at"] = pd.to_datetime(events["created_at"], utc=True, errors="coerce")
    events = events.dropna(subset=["user_id", "product_id", "created_at"])[["user_id", "product_id", "created_at"]]
    events["user_id"] = events["user_id"].astype(int)
    events["product_id"] = events["product_id"].astype(int)
    events = events[events["product_id"].isin(products["product_id"])].copy()
    return products, orders, inventory, events


def _weekly_sales(products: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    weekly = (
        orders.groupby(["product_id", "week"], as_index=False)
        .agg(demand_current_week=("order_id", "size"), average_sale_price=("sale_price", "mean"))
    )
    weekly = weekly.merge(products, on="product_id", how="left", validate="many_to_one")
    weekly = weekly.sort_values(["product_id", "week"]).reset_index(drop=True)
    base = weekly.copy()
    value_columns = ["demand_current_week"]
    for lag in (1, 2, 4):
        lookup = weekly[["product_id", "week", "demand_current_week"]].copy()
        lookup["week"] = lookup["week"] + pd.Timedelta(days=7 * lag)
        lookup = lookup.rename(columns={"demand_current_week": f"demand_lag_{lag}"})
        base = base.merge(lookup, on=["product_id", "week"], how="left")
        value_columns.append(f"demand_lag_{lag}")
    base[value_columns[1:]] = base[value_columns[1:]].fillna(0.0)
    base["demand_avg_4w"] = base[["demand_current_week", "demand_lag_1", "demand_lag_2", "demand_lag_4"]].mean(axis=1)
    target = weekly[["product_id", "week", "demand_current_week"]].copy()
    target["week"] = target["week"] - pd.Timedelta(days=7)
    target = target.rename(columns={"demand_current_week": "target_demand_7d"})
    base = base.merge(target, on=["product_id", "week"], how="left")
    base["target_demand_7d"] = base["target_demand_7d"].fillna(0.0)
    base["week_of_year"] = base["week"].dt.isocalendar().week.astype(int)
    base["month"] = base["week"].dt.month.astype(int)
    return base


def _latest_demand_features(products: pd.DataFrame, weekly: pd.DataFrame) -> tuple[pd.DataFrame, pd.Timestamp]:
    latest_week = weekly["week"].max()
    result = products.copy()
    result["week"] = latest_week
    value_names = ["demand_current_week", "demand_lag_1", "demand_lag_2", "demand_lag_4"]
    for idx, column in enumerate(value_names):
        source_week = latest_week - pd.Timedelta(days=7 * idx)
        values = weekly.loc[weekly["week"] == source_week, ["product_id", "demand_current_week"]].rename(columns={"demand_current_week": column})
        result = result.merge(values, on="product_id", how="left")
    result[value_names] = result[value_names].fillna(0.0)
    result["demand_avg_4w"] = result[value_names].mean(axis=1)
    result["week_of_year"] = int(latest_week.isocalendar().week)
    result["month"] = int(latest_week.month)
    return result, latest_week


def train_demand(products: pd.DataFrame, orders: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    weekly = _weekly_sales(products, orders)
    unique_weeks = sorted(weekly["week"].unique())
    cutoff = pd.Timestamp(unique_weeks[int(len(unique_weeks) * 0.8)])
    train = weekly[weekly["week"] < cutoff].copy()
    test = weekly[weekly["week"] >= cutoff].copy()
    train_x, categories = _categorical_frame(train, DEMAND_CATEGORICAL, DEMAND_NUMERIC)
    test_x, _ = _categorical_frame(test, DEMAND_CATEGORICAL, DEMAND_NUMERIC, categories)
    model = LGBMRegressor(
        n_estimators=450, learning_rate=0.045, num_leaves=31, min_child_samples=18,
        subsample=0.85, colsample_bytree=0.9, reg_lambda=0.3, random_state=RANDOM_STATE, n_jobs=-1,
    )
    model.fit(train_x, train["target_demand_7d"])
    predicted = np.clip(model.predict(test_x), 0, None)
    baseline = test["demand_current_week"].to_numpy(dtype=float)
    metrics = {
        "training_rows": int(len(train)), "test_rows": int(len(test)), "temporal_test_start": cutoff.date().isoformat(),
        "mae": float(mean_absolute_error(test["target_demand_7d"], predicted)),
        "rmse": float(mean_squared_error(test["target_demand_7d"], predicted) ** 0.5),
        "persistence_mae": float(mean_absolute_error(test["target_demand_7d"], baseline)),
    }
    joblib.dump({"model": model, "feature_columns": DEMAND_FEATURES, "categorical_columns": DEMAND_CATEGORICAL, "categories": categories, "metrics": metrics}, OUTPUT / "demand_model.joblib")
    latest, latest_week = _latest_demand_features(products, weekly)
    latest_x, _ = _categorical_frame(latest, DEMAND_CATEGORICAL, DEMAND_NUMERIC, categories)
    latest["predicted_next_week_units"] = np.clip(model.predict(latest_x), 0, None)
    latest["observed_current_week_units"] = latest["demand_current_week"].astype(float)
    latest["forecast_week"] = latest_week + pd.Timedelta(days=7)
    latest.to_parquet(PROCESSED / "latest_demand_features.parquet", index=False)
    return weekly, metrics


class BPR(nn.Module):
    def __init__(self, users: int, products: int, dim: int = 48) -> None:
        super().__init__()
        self.user_embeddings = nn.Embedding(users, dim)
        self.product_embeddings = nn.Embedding(products, dim)
        nn.init.normal_(self.user_embeddings.weight, std=0.04)
        nn.init.normal_(self.product_embeddings.weight, std=0.04)

    def forward(self, users: torch.Tensor, positive: torch.Tensor, negative: torch.Tensor) -> torch.Tensor:
        user_vector = self.user_embeddings(users)
        difference = (user_vector * (self.product_embeddings(positive) - self.product_embeddings(negative))).sum(dim=1)
        return -torch.nn.functional.logsigmoid(difference).mean()


def train_recommender(products: pd.DataFrame, orders: pd.DataFrame, events: pd.DataFrame) -> dict[str, Any]:
    purchase_interactions = orders[["user_id", "product_id", "created_at"]]
    interactions = pd.concat([purchase_interactions, events], ignore_index=True)
    interactions = interactions.sort_values("created_at").drop_duplicates(["user_id", "product_id"], keep="last")
    user_counts = interactions["user_id"].value_counts()
    interactions = interactions[interactions["user_id"].isin(user_counts[user_counts >= 4].index)].copy()
    latest = interactions.groupby("user_id")["created_at"].idxmax()
    test = interactions.loc[latest]
    train = interactions.drop(index=latest)
    user_ids = sorted(interactions["user_id"].unique().tolist())
    product_ids = sorted(interactions["product_id"].unique().tolist())
    user_to_index = {int(value): index for index, value in enumerate(user_ids)}
    product_to_index = {int(value): index for index, value in enumerate(product_ids)}
    train_user = torch.tensor(train["user_id"].map(user_to_index).to_numpy(), dtype=torch.long)
    train_product = torch.tensor(train["product_id"].map(product_to_index).to_numpy(), dtype=torch.long)
    torch.manual_seed(RANDOM_STATE)
    model = BPR(len(user_ids), len(product_ids))
    optimiser = torch.optim.AdamW(model.parameters(), lr=0.025, weight_decay=1e-6)
    generator = torch.Generator().manual_seed(RANDOM_STATE)
    batch_size = 4096
    model.train()
    for _ in range(12):
        order = torch.randperm(len(train_user), generator=generator)
        for batch in order.split(batch_size):
            users = train_user[batch]
            positives = train_product[batch]
            negatives = torch.randint(len(product_ids), (len(batch),), generator=generator)
            loss = model(users, positives, negatives)
            optimiser.zero_grad()
            loss.backward()
            optimiser.step()
    model.eval()
    sampled = test.sample(min(500, len(test)), random_state=RANDOM_STATE)
    with torch.no_grad():
        user_tensor = torch.tensor(sampled["user_id"].map(user_to_index).to_numpy(), dtype=torch.long)
        scores = model.user_embeddings(user_tensor) @ model.product_embeddings.weight.T
        top = scores.topk(k=min(10, len(product_ids)), dim=1).indices.numpy()
    held_out = sampled["product_id"].map(product_to_index).to_numpy()
    recall_at_10 = float(np.mean([target in row for target, row in zip(held_out, top, strict=True)]))
    history = train.groupby("user_id")["product_id"].agg(lambda values: [int(value) for value in values]).to_dict()
    candidates = interactions.groupby("user_id").size().sort_values(ascending=False)
    profile_ids = [int(user_id) for user_id in candidates.head(5).index]
    profiles = [{"profile_id": f"research-profile-{index + 1}", "user_id": user_id, "label": f"Synthetic research profile {index + 1}"} for index, user_id in enumerate(profile_ids)]
    torch.save({"state_dict": model.state_dict(), "n_users": len(user_ids), "n_products": len(product_ids), "embedding_dim": 48}, OUTPUT / "bpr_recommender.pt")
    (OUTPUT / "recommender_mappings.json").write_text(json.dumps({"user_to_index": user_to_index, "product_to_index": product_to_index, "user_history": history, "profiles": profiles}), encoding="utf-8")
    return {"training_interactions": int(len(train)), "held_out_interactions": int(len(test)), "users": len(user_ids), "products": len(product_ids), "recall_at_10": recall_at_10, "interaction_sources": ["completed orders", "product views", "cart events", "purchase events"]}


def _trend_frame(weekly: pd.DataFrame) -> pd.DataFrame:
    source = weekly.groupby(["category", "week"], as_index=False).agg(units=("demand_current_week", "sum"))
    totals = source.groupby("week", as_index=False)["units"].sum().rename(columns={"units": "total_units"})
    source = source.merge(totals, on="week", how="left")
    source["share_current"] = source["units"] / source["total_units"].clip(lower=1)
    categories = sorted(source["category"].unique().tolist())
    weeks = pd.date_range(source["week"].min(), source["week"].max(), freq="7D")
    grid = pd.MultiIndex.from_product([categories, weeks], names=["category", "week"]).to_frame(index=False)
    grid = grid.merge(source[["category", "week", "share_current"]], on=["category", "week"], how="left")
    grid["share_current"] = grid["share_current"].fillna(0.0)
    for lag in (1, 2, 4):
        lookup = grid[["category", "week", "share_current"]].copy()
        lookup["week"] += pd.Timedelta(days=7 * lag)
        grid = grid.merge(lookup.rename(columns={"share_current": f"share_lag_{lag}"}), on=["category", "week"], how="left")
    grid[["share_lag_1", "share_lag_2", "share_lag_4"]] = grid[["share_lag_1", "share_lag_2", "share_lag_4"]].fillna(0.0)
    grid["week_of_year"] = grid["week"].dt.isocalendar().week.astype(int)
    grid["month"] = grid["week"].dt.month.astype(int)
    return grid


def train_trends(weekly: pd.DataFrame) -> dict[str, Any]:
    frame = _trend_frame(weekly)
    cutoff = pd.Timestamp(sorted(frame["week"].unique())[int(frame["week"].nunique() * 0.8)])
    report: dict[str, Any] = {}
    latest_records = frame[frame["week"] == frame["week"].max()].copy()
    for horizon in (1, 2, 4):
        target = frame[["category", "week", "share_current"]].copy()
        target["week"] -= pd.Timedelta(days=7 * horizon)
        prepared = frame.merge(target.rename(columns={"share_current": "target_share"}), on=["category", "week"], how="left").dropna(subset=["target_share"])
        train, test = prepared[prepared["week"] < cutoff], prepared[prepared["week"] >= cutoff]
        train_x, categories = _categorical_frame(train, ["category"], TREND_FEATURES[1:])
        test_x, _ = _categorical_frame(test, ["category"], TREND_FEATURES[1:], categories)
        model = LGBMRegressor(n_estimators=250, learning_rate=0.04, num_leaves=15, min_child_samples=10, random_state=RANDOM_STATE, n_jobs=-1)
        model.fit(train_x, train["target_share"])
        predicted = np.clip(model.predict(test_x), 0, None)
        artifact = {"model": model, "feature_columns": TREND_FEATURES, "categories": categories, "horizon_weeks": horizon}
        joblib.dump(artifact, OUTPUT / f"trend_{horizon}w.joblib")
        latest_x, _ = _categorical_frame(latest_records, ["category"], TREND_FEATURES[1:], categories)
        latest_records[f"predicted_share_{horizon}w"] = np.clip(model.predict(latest_x), 0, None)
        report[str(horizon)] = {"mae": float(mean_absolute_error(test["target_share"], predicted)), "test_rows": int(len(test))}
    latest_records.to_parquet(PROCESSED / "latest_trend_features.parquet", index=False)
    return report


def _inventory_events(inventory: pd.DataFrame) -> pd.DataFrame:
    created = inventory.dropna(subset=["created_at"])[["product_id", "distribution_center_id", "created_at"]].copy()
    created["week"] = _week_start(created.pop("created_at"))
    created["delta"] = 1
    sold = inventory.dropna(subset=["sold_at"])[["product_id", "distribution_center_id", "sold_at"]].copy()
    sold["week"] = _week_start(sold.pop("sold_at"))
    sold["delta"] = -1
    events = pd.concat([created[["product_id", "distribution_center_id", "week", "delta"]], sold[["product_id", "distribution_center_id", "week", "delta"]]], ignore_index=True)
    events = events.groupby(["product_id", "distribution_center_id", "week"], as_index=False)["delta"].sum()
    events = events.sort_values(["product_id", "distribution_center_id", "week"])
    events["stock_on_hand"] = events.groupby(["product_id", "distribution_center_id"])["delta"].cumsum().clip(lower=0)
    return events


def _state_at(points: pd.DataFrame, states: pd.DataFrame, label: str) -> pd.DataFrame:
    point = points.sort_values(["week", "product_id", "distribution_center_id"])
    state = states.sort_values(["week", "product_id", "distribution_center_id"])
    result = pd.merge_asof(point, state[["product_id", "distribution_center_id", "week", "stock_on_hand"]], on="week", by=["product_id", "distribution_center_id"], direction="backward")
    return result.rename(columns={"stock_on_hand": label})


def train_inventory(products: pd.DataFrame, weekly: pd.DataFrame, inventory: pd.DataFrame) -> dict[str, Any]:
    states = _inventory_events(inventory)
    # Snapshots are generated strictly from inventory events and the same-week demand history.
    demand_points = weekly[["product_id", "distribution_center_id", "week", "demand_current_week", "demand_lag_1", "demand_avg_4w", "category", "brand", "department", "retail_price", "target_demand_7d"]].copy()
    event_points = states[["product_id", "distribution_center_id", "week"]].copy()
    points = pd.concat([demand_points.drop(columns=["demand_current_week", "demand_lag_1", "demand_avg_4w", "category", "brand", "department", "retail_price", "target_demand_7d"]), event_points], ignore_index=True).drop_duplicates()
    frame = _state_at(points, states, "stock_on_hand").dropna(subset=["stock_on_hand"])
    frame = frame.merge(demand_points, on=["product_id", "distribution_center_id", "week"], how="left")
    frame = frame.merge(products[["product_id", "category", "brand", "department", "retail_price"]], on="product_id", how="left", suffixes=("", "_product"))
    for column in ("category", "brand", "department", "retail_price"):
        product_column = f"{column}_product"
        if product_column in frame:
            frame[column] = frame[column].fillna(frame[product_column])
            frame = frame.drop(columns=[product_column])
    for column in ("demand_current_week", "demand_lag_1", "demand_avg_4w", "target_demand_7d"):
        frame[column] = frame[column].fillna(0.0)
    future = frame[["product_id", "distribution_center_id", "week"]].copy()
    future["week"] += pd.Timedelta(days=7)
    future = _state_at(future, states, "next_stock_on_hand")
    frame["next_stock_on_hand"] = future["next_stock_on_hand"].to_numpy()
    # Only labels with a known future state are included; no future values enter the features.
    frame = frame.dropna(subset=["next_stock_on_hand"]).copy()
    frame["target_stockout_7d"] = (frame["next_stock_on_hand"] <= 0).astype(int)
    frame["week_of_year"] = frame["week"].dt.isocalendar().week.astype(int)
    frame["month"] = frame["week"].dt.month.astype(int)
    cutoff = pd.Timestamp(sorted(frame["week"].unique())[int(frame["week"].nunique() * 0.8)])
    train, test = frame[frame["week"] < cutoff], frame[frame["week"] >= cutoff]
    train_x, categories = _categorical_frame(train, INVENTORY_CATEGORICAL, INVENTORY_NUMERIC)
    test_x, _ = _categorical_frame(test, INVENTORY_CATEGORICAL, INVENTORY_NUMERIC, categories)
    demand_model = LGBMRegressor(n_estimators=350, learning_rate=0.045, num_leaves=31, min_child_samples=18, random_state=RANDOM_STATE, n_jobs=-1)
    demand_model.fit(train_x, train["target_demand_7d"])
    demand_pred = np.clip(demand_model.predict(test_x), 0, None)
    positive_rate = float(train["target_stockout_7d"].mean())
    risk_model: LGBMClassifier | None = None
    risk_scores = np.full(len(test), np.nan)
    if train["target_stockout_7d"].nunique() == 2:
        weight = max((1 - positive_rate) / max(positive_rate, 1e-6), 1.0)
        risk_model = LGBMClassifier(n_estimators=350, learning_rate=0.045, num_leaves=31, min_child_samples=18, random_state=RANDOM_STATE, n_jobs=-1, scale_pos_weight=weight)
        risk_model.fit(train_x, train["target_stockout_7d"])
        risk_scores = risk_model.predict_proba(test_x)[:, 1]
    auc = float(roc_auc_score(test["target_stockout_7d"], risk_scores)) if risk_model and test["target_stockout_7d"].nunique() == 2 else None
    metrics = {"training_rows": int(len(train)), "test_rows": int(len(test)), "temporal_test_start": cutoff.date().isoformat(), "demand_mae": float(mean_absolute_error(test["target_demand_7d"], demand_pred)), "stockout_auc": auc, "positive_rate": float(test["target_stockout_7d"].mean())}
    joblib.dump({"demand_model": demand_model, "risk_model": risk_model, "feature_columns": INVENTORY_FEATURES, "categorical_columns": INVENTORY_CATEGORICAL, "categories": categories, "metrics": metrics}, OUTPUT / "inventory_models.joblib")
    latest_week = states["week"].max()
    latest_points = states.sort_values("week").groupby(["product_id", "distribution_center_id"], as_index=False).tail(1)
    latest_points["week"] = latest_week
    latest_frame = _state_at(latest_points[["product_id", "distribution_center_id", "week"]], states, "stock_on_hand")
    latest_demand = pd.read_parquet(PROCESSED / "latest_demand_features.parquet")
    latest_frame = latest_frame.merge(latest_demand[["product_id", "demand_current_week", "demand_lag_1", "demand_avg_4w"]], on="product_id", how="left")
    # Keep the inventory snapshot's centre.  The catalogue has a default
    # distribution-centre assignment with the same column name, which is not
    # necessarily the centre where this inventory unit is held.
    latest_frame = latest_frame.merge(
        products.drop(columns=["distribution_center_id"]), on="product_id", how="left"
    )
    latest_frame["week_of_year"] = int(latest_week.isocalendar().week)
    latest_frame["month"] = int(latest_week.month)
    latest_frame[INVENTORY_NUMERIC] = latest_frame[INVENTORY_NUMERIC].fillna(0.0)
    latest_x, _ = _categorical_frame(latest_frame, INVENTORY_CATEGORICAL, INVENTORY_NUMERIC, categories)
    latest_frame["predicted_next_week_units"] = np.clip(demand_model.predict(latest_x), 0, None)
    latest_frame["stockout_risk"] = risk_model.predict_proba(latest_x)[:, 1] if risk_model else 0.0
    latest_frame.to_parquet(PROCESSED / "latest_inventory_features.parquet", index=False)
    return metrics


def main() -> None:
    random.seed(RANDOM_STATE)
    np.random.seed(RANDOM_STATE)
    torch.set_num_threads(max(1, min(8, torch.get_num_threads())))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    products, orders, inventory, events = _load_sources()
    print(f"Loaded {len(products):,} products, {len(orders):,} transacted order items, {len(events):,} product events and {len(inventory):,} inventory units.")
    weekly, demand_metrics = train_demand(products, orders)
    print("Demand model complete.")
    recommender_metrics = train_recommender(products, orders, events)
    print("Recommender complete.")
    trend_metrics = train_trends(weekly)
    print("Trend models complete.")
    inventory_metrics = train_inventory(products, weekly, inventory)
    report = {
        "dataset": "TheLook synthetic ecommerce dataset",
        "source_rows": {"products": int(len(products)), "transacted_order_items": int(len(orders)), "inventory_items": int(len(inventory))},
        "demand": demand_metrics,
        "recommender": recommender_metrics,
        "trends": trend_metrics,
        "inventory": inventory_metrics,
        "limitations": [
            "TheLook is synthetic research data, not live retailer data.",
            "It has inventory units and distribution centres but no supplier purchase orders or lead-time labels, so it cannot truthfully output an order quantity.",
        ],
    }
    (OUTPUT / "evaluation_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
