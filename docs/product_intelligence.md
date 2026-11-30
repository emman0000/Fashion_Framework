# Product Intelligence Interface

Person 2 owns the deterministic product evaluation and its integration with
fashion trend evidence. The evaluator keeps the existing market-data input and
scoring components; the trend-aware opportunity pipeline composes those results
with forecasts, customer insights and classified editorial signals.

## Commercial product rankings

```python
from app.tools.agent_tools import evaluate_and_rank_products

rankings = evaluate_and_rank_products()
```

`evaluate_products(market_data)` accepts the dictionary loaded from
`app/data/market_data.json` (or a compatible dictionary). It evaluates
historical demand, gross margins, supplier terms and any matching competitor
price and demand. `rank_products(evaluations, weights=None)` adds weighted
component scores, overall score, scoring coverage, rank and a plain-language
explanation.

Competitor matching requires a compatible category plus at least 60% overlap
between distinctive product-name terms. Generic garment and merchandising
words are ignored, and ties are resolved consistently. This supports new
product names without adding a per-product keyword table; unmatched products
keep competitor evidence unavailable rather than receiving an inferred match.

Each result includes:

- `product_id`: the source `product_id` when supplied; otherwise the product
  name, because the current sample dataset has no SKU identifier.
- `component_scores`: historical demand, gross margin and competitor demand.
- `overall_score` and `scoring_coverage_percent`.
- Commercial fields such as projected margin, target-margin status, supplier
  cost, lead time and the matched competitor product, price and demand when
  available.
- `explanation`: the strongest scored components, unavailable components and
  projected margin compared with the business target.

Missing evidence remains `null` and is excluded from the weighted average;
coverage reports how much of the configured weight was available.

## Trend-aware opportunity rankings

```python
from app.tools.opportunity_tools import analyse_commercial_opportunities

result = analyse_commercial_opportunities(horizon_days=30)
```

This ADK-compatible entry point combines the commercial rankings above with
the historical-baseline demand forecast and customer insights. It turns
classified signals from the trend store into the same structured scored-trend
shape returned by the trend scorer, then passes that `trend_data` object into
the opportunity scorer. No new articles are collected during product
evaluation.

The structured trend data contains a `trends` list. Each entry provides a
`trend` label, `momentum_score`, `sources`, `source_count` and `confidence`.
The opportunity scorer matches those labels against explicit product names
and categories, then calculates a confidence-weighted trend-alignment score.
It returns structured opportunities with component scores, evidence, rank,
scoring coverage and an explanation. `trend_count` and `trend_data_status` in
the tool response indicate whether scored trend entries were available.

Editorial trend alignment uses the trend scorer's frequency, source-diversity
and recency heuristic. The stored signal set has no collection-window metadata,
so this integration does not claim historical growth; the trend scorer marks
growth as unavailable. Editorial attention indicates industry coverage, not
consumer demand or sales. If no matching scored trend exists, the trend
component is `null` and omitted from the weighted score. Refresh the trend
pipeline separately when new signals are needed.
