
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STORE_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "trend_signals.json"
)


def load_signals() -> list[dict[str, Any]]:
    """Load previously collected trend observations."""
    if not STORE_PATH.exists():
        return []

    try:
        with STORE_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)

        return data.get("signals", [])

    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(
            f"Could not read trend store: {exc}"
        ) from exc


def save_signals(
    signals: list[dict[str, Any]],
) -> None:
    """Persist trend observations to JSON."""
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "version": "1.0",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "signals": signals,
    }

    temporary_path = STORE_PATH.with_suffix(".tmp")

    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)

    temporary_path.replace(STORE_PATH)


def add_signals(
    new_signals: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Add new observations without duplicating existing articles.

    signal_id is used as the unique article identifier.
    """
    existing = load_signals()

    existing_ids = {
        signal.get("signal_id")
        for signal in existing
    }

    added = 0
    duplicates = 0

    for signal in new_signals:
        signal_id = signal.get("signal_id")

        if not signal_id:
            duplicates += 1
            continue

        if signal_id in existing_ids:
            duplicates += 1
            continue

        existing.append(signal)
        existing_ids.add(signal_id)
        added += 1

    save_signals(existing)

    return {
        "added": added,
        "duplicates": duplicates,
        "total_stored": len(existing),
    }
