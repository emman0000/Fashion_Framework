# Backend Integration Contract

Stockline's frontend-facing business and customer views use one historical
fashion data path. `app.services.intelligence_service` delegates to
`app.services.fashion_data_service`, which loads the local source data and
calls the registered trained artifacts.

## Runtime data flow

```text
Historical article and transaction files
→ generated weekly article features
→ LightGBM next-week article-demand predictions
→ dashboard, product intelligence, and demand planning

Historical customer/article interactions
→ BPR embedding ranking
→ anonymised research-profile recommendations in the collection
```

The frontend never calculates demand values. It receives API payloads already
produced by the model-backed service.

## Stable interfaces

- `get_product_intelligence()` returns real catalogue articles ranked by the
  trained LightGBM next-week prediction.
- `get_inventory_intelligence(7)` returns the trained one-week demand-plan.
  It reports replenishment as unavailable because the source has no stock or
  supplier records.
- `get_customer_collection()` returns the same real catalogue plus BPR
  recommendations for an anonymised historical profile; actual customer IDs
  are not sent to the frontend.
- `get_business_dashboard(7)` combines the same forecasted article set into
  a business overview.
- `get_trend_intelligence()` remains editorial evidence; it is explicitly a
  heuristic and not a demand model.

All deterministic endpoint responses retain the existing envelope:

```json
{
  "status": "success",
  "payload": {}
}
```

Only the trained model's one-week horizon is exposed. The API rejects other
horizons instead of multiplying a forecast with a formula.

## Chat capability

The Groq Qwen business chat uses the trained demand tools for forecast and
article-ID questions. The customer chat uses the trained BPR recommender and
clearly discloses that its results are for an anonymised historical research
profile, not a new application user's purchase history.

Live chat requires `GROQ_API_KEY`. The Qwen model
credential is used for language interaction and tool orchestration; it does
not generate demand numbers itself.
