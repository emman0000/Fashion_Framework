
from app.trend_intelligence.classifier import classify_signal


sample = {
    "signal_id": "test001",
    "source_name": "Test Fashion Publication",
    "title": "The Rise of Relaxed Tailoring and Chocolate Brown",
    "description": (
        "Oversized blazers, wide-leg trousers and minimalist "
        "silhouettes are appearing in new collections."
    ),
}

result = classify_signal(sample)

print("\nSTOCKLINE FASHION CLASSIFICATION")
print("=" * 50)

print("Article:", result["title"])
print("Status:", result["classification_status"])
print("Matches:", result["classification_match_count"])

for dimension, matches in result["classifications"].items():
    print(f"{dimension}: {matches}")
