# Product Intelligence Interface

The active product-intelligence runtime is model-backed. It ranks historical
catalogue articles by the trained LightGBM next-week demand prediction.

```python
from app.services.intelligence_service import get_product_intelligence

result = get_product_intelligence()
```

Each ranking contains:

- `product_id` / `article_id`: stable catalogue identifier.
- `product`, `category`, `colour`, and `description`: source metadata.
- `observed_current_week_units`: actual final feature-week sales volume.
- `predicted_next_week_units`: output of the trained LightGBM artifact.
- `rank`: descending model-prediction position.

The active interface intentionally does not calculate gross margin,
competitor-demand scores, purchasing budgets, or replenishment quantities.
The historical data does not supply the evidence needed for those concepts.

`GET /api/collection` uses the same catalogue and additionally returns a
PyTorch BPR ranking for a neutral research-profile label. It is not
personalisation for a newly created application user.
