from pathlib import Path
import json
import numpy as np
import pandas as pd
import lightgbm as lgb

def predict_trends(horizon_weeks, artifact_dir=None):
    root = Path(artifact_dir) if artifact_dir else Path(__file__).resolve().parent
    meta = json.loads((root / "metadata.json").read_text())
    if horizon_weeks not in meta["horizons_weeks"]:
        raise ValueError("Unsupported forecast horizon")
    path = root / f"trend_{horizon_weeks}w.txt"
    if not path.exists():
        raise FileNotFoundError("Trained trend model unavailable")
    model = lgb.Booster(model_file=str(path))
    features = pd.read_parquet(root / "latest_trend_features.parquet")
    for c in meta["categorical_columns"]:
        features[c] = pd.Categorical(features[c], categories=meta["categorical_values"][c])
    pred = np.clip(model.predict(features[meta["feature_columns"]]),0,1)
    result = features[["week","family","signal","share"]].copy()
    result["predicted_share"] = pred
    result["change_percentage_points"] = (pred-result.share)*100
    result["forecast_week"] = result.week + pd.Timedelta(weeks=horizon_weeks)
    result["horizon_weeks"] = horizon_weeks
    result["prediction_source"] = path.name
    result["forecast_is_live"] = False
    return result.sort_values("change_percentage_points",ascending=False)
