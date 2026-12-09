from app.trend_intelligence.trend_scorer import score_trends


signals = [
    {
        "signal_id": "001",
        "source_name": "Vogue",
        "published_at": "2026-11-29T12:00:00+00:00",
        "classifications": {
            "categories": ["trousers"],
            "colours": ["brown"],
            "silhouettes": ["oversized"],
        },
    },
    {
        "signal_id": "002",
        "source_name": "Business of Fashion",
        "published_at": "2026-11-28T12:00:00+00:00",
        "classifications": {
            "categories": ["trousers"],
            "colours": ["brown"],
            "silhouettes": ["oversized"],
        },
    },
]


results = score_trends(signals)

print("\nSTOCKLINE TREND MOMENTUM")
print("=" * 50)

for trend in results:
    print(f"\nTrend: {trend['trend']}")
    print("Mentions:", trend["mention_count"])
    print("Sources:", trend["source_count"])
    print("Momentum:", trend["momentum_score"])
    print("Confidence:", trend["confidence"])
    print("Growth:", trend["growth_status"])