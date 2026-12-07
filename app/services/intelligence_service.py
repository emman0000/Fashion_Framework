"""Frontend-facing intelligence composed from the unified TheLook dataset."""

from __future__ import annotations

from typing import Any

from app.services.thelook_data_service import (
    get_business_dashboard as _get_business_dashboard,
    get_customer_collection as _get_customer_collection,
    get_demand_planning,
    get_product_intelligence as _get_product_intelligence,
)
from app.services.thelook_data_service import (
    get_replenishment_intelligence as _get_replenishment_intelligence,
    get_trend_forecast,
)


def get_product_intelligence() -> dict[str, Any]:
    """Return unified product rankings ordered by trained demand predictions."""

    return _get_product_intelligence()


def get_inventory_intelligence(horizon_days: int = 7) -> dict[str, Any]:
    """Return the unified one-week model-backed demand-planning view."""

    if horizon_days != 7:
        raise ValueError(
            "Only a 7-day forecast is available from the trained demand model."
        )
    return get_demand_planning()


def get_replenishment_intelligence() -> dict[str, Any]:
    """Return stockout and demand outputs sharing the catalogue product IDs."""

    return _get_replenishment_intelligence()


def get_trend_intelligence(horizon_weeks: int = 1) -> dict[str, Any]:
    """Expose trained purchase-share trend predictions from the same dataset."""

    return get_trend_forecast(horizon_weeks=horizon_weeks)


def get_customer_collection() -> dict[str, Any]:
    """Return unified catalogue records and trained recommender results."""

    return _get_customer_collection()


def get_business_dashboard(horizon_days: int = 7) -> dict[str, Any]:
    """Return one coherent unified trained-model-backed dashboard."""

    if horizon_days != 7:
        raise ValueError(
            "Only a 7-day forecast is available from the trained demand model."
        )
    return _get_business_dashboard()
