"""Frontend-facing intelligence composed from real historical fashion data."""

from __future__ import annotations

from typing import Any

from app.services.fashion_data_service import (
    get_business_dashboard as _get_business_dashboard,
    get_customer_collection as _get_customer_collection,
    get_demand_planning,
    get_product_intelligence as _get_product_intelligence,
)
from app.services.replenishment_model_service import (
    get_replenishment_intelligence as _get_replenishment_intelligence,
)
from app.services.trend_model_service import get_trend_forecast


def get_product_intelligence() -> dict[str, Any]:
    """Return real article rankings ordered by trained demand predictions."""

    return _get_product_intelligence()


def get_inventory_intelligence(horizon_days: int = 7) -> dict[str, Any]:
    """Return the one-week model-backed demand-planning view.

    The historical dataset does not contain stock-on-hand, so the response
    deliberately reports replenishment as unavailable rather than inventing it.
    """

    if horizon_days != 7:
        raise ValueError(
            "Only a 7-day forecast is available from the trained demand model."
        )
    return get_demand_planning()


def get_replenishment_intelligence() -> dict[str, Any]:
    """Return separate retail-dataset stockout and demand model outputs."""

    return _get_replenishment_intelligence()


def get_trend_intelligence(horizon_weeks: int = 1) -> dict[str, Any]:
    """Expose trained historical purchase-share trend predictions."""

    return get_trend_forecast(horizon_weeks=horizon_weeks)


def get_customer_collection() -> dict[str, Any]:
    """Return real catalogue records and trained recommender results."""

    return _get_customer_collection()


def get_business_dashboard(horizon_days: int = 7) -> dict[str, Any]:
    """Return one coherent trained-model-backed demand dashboard."""

    if horizon_days != 7:
        raise ValueError(
            "Only a 7-day forecast is available from the trained demand model."
        )
    return _get_business_dashboard()
