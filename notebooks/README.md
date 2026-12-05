# Colab training notebooks

These notebooks are designed for a Colab GPU runtime. Each prompts for a
locally held `kaggle.json`, uses it only in the temporary Colab environment,
downloads data directly from Kaggle, and packages only derived model artifacts.

Run order:

1. `01_hm_gpu_models_colab.ipynb` — H&M demand, research demand-lapse proxy,
   and customer/article BPR recommender.
2. `02_m5_gpu_demand_benchmark_colab.ipynb` — non-fashion retail demand
   benchmark used only to compare forecasting engineering approaches.
3. `03_retailrocket_gpu_recommender_colab.ipynb` — event-based recommender
   benchmark with views, cart adds and transactions.
4. `04_hm_visual_fashion_gpu_colab.ipynb` — H&M product-image classifier.
5. `05_complete_journey_price_promo_gpu_colab.ipynb` — price/promotion
   response benchmark; requires the supplied Complete Journey ZIP in Drive.
6. `06_fashionpedia_visual_attributes_gpu_colab.ipynb` — requires both
   Fashionpedia image ZIP and annotation JSON in Drive.
7. `07_stockline_inventory_risk_gpu_template.ipynb` — requires real
   Stockline inventory history; public proxy data is insufficient.
8. `08_editorial_trend_classifier_gpu_template.ipynb` — requires human-labelled
   editorial text and intentionally does not use Google Trends.

The Fashionpedia/DeepFashion2 visual classifier, trend-to-demand model and
price/promotion model deliberately are not included yet: they require the
Fashionpedia, Google Trends and Complete Journey inputs that the user will
provide separately.

Never package, commit, or upload source Kaggle competition data to this
repository. Review and comply with every source licence before use.
