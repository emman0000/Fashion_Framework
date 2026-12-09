
from app.trend_intelligence.collectors import collect_fashion_signals


if __name__ == "__main__":
    result = collect_fashion_signals(max_items_per_source=5)

    print("\nSTOCKLINE TREND COLLECTION")
    print("=" * 50)
    print("Status:", result["status"])
    print("Total signals:", result["total_signals"])

    for source, details in result["sources"].items():
        print(f"\n{source}: {details}")

    for signal in result["signals"][:5]:
        print("\nArticle:", signal["title"])
        print("Source:", signal["source_name"])
        print("Published:", signal["published_at"])
        print("URL:", signal["url"])
