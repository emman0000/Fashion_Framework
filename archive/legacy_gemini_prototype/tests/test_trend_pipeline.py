
from app.trend_intelligence.pipeline import run_trend_intelligence


if __name__ == "__main__":
    result = run_trend_intelligence(max_items_per_source=5)

    print("\nSTOCKLINE TREND INTELLIGENCE REPORT")
    print("=" * 55)

    print("Status:", result["status"])

    if result["status"] == "success":
        print("Articles collected:", result["collection"]["total_signals"])
        print("Sources:", result["collection"]["sources"])
        print("Storage:", result["storage"])
        print("Classification:", result["classification"])

        print("\nTOP FASHION SIGNALS")

        for trend in result["trends"][:10]:
            print(
                f"\n{trend['trend'].title()}"
                f"\nMomentum: {trend['momentum_score']}"
                f"\nConfidence: {trend['confidence']}"
                f"\nSources: {trend['source_count']}"
            )

        print("\nLimitations:")
        for limitation in result["limitations"]:
            print("-", limitation)
