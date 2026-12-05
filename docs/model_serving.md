# Trained model serving

The backend serves trained research artifacts in `models/`. The historical
fashion LightGBM demand model and BPR recommender now power the corresponding
research-data dashboard and collection workflows. Other external benchmark
models remain separate because their data schemas do not match this product.

## Endpoints

- `GET /api/models` lists artifacts, recorded validation metrics, and serving
  readiness.
- `GET /api/models/{model_id}/schema` returns the exact feature contract.
- `POST /api/models/{model_id}/predict` accepts `{"records": [{...}]}` for
  the LightGBM, CatBoost, and XGBoost models.
- `POST /api/models/hm-bpr-recommender/recommend` accepts a known H&M
  `customer_id`, an optional article candidate set, and a result limit.

Always request the schema before sending records. The feature names and
categories are model-specific and a request with a missing or unknown value is
rejected rather than silently substituted.

## Current model boundaries

- The historical-fashion demand and BPR models use one consistent source
  dataset and are research-only, not live retail systems.
- M2 uses a synthetic inventory dataset and predicts a derived potential
  stockout target.
- M5 is a Walmart demand benchmark.
- M6 is an observational grocery price/promotion benchmark, not a causal
  fashion pricing model.
- M4 and M7 appear as `awaiting_training` until their trained artifacts are
  added to the model catalog.
