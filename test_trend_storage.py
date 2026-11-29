
from app.trend_intelligence.storage import (
    add_signals,
    load_signals,
)


test_signal = {
    "signal_id": "stockline_test_001",
    "source_name": "Test Publication",
    "title": "Test fashion trend article",
    "published_at": "2026-11-29T12:00:00+00:00",
    "classifications": {
        "colours": ["brown"],
        "categories": ["trousers"],
    },
}


if __name__ == "__main__":
    first_result = add_signals([test_signal])
    second_result = add_signals([test_signal])

    print("\nSTOCKLINE TREND STORAGE")
    print("=" * 50)

    print("First insertion:", first_result)
    print("Second insertion:", second_result)
    print("Stored signals:", len(load_signals()))

    assert first_result["added"] == 1
    assert second_result["duplicates"] == 1

    print("\nStorage tests passed!")
