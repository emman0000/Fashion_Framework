# Stockline Model Card: H&M Demand Forecasting Benchmark

**Model ID:** `hm_demand_v1`  
**Model name:** H&M Article-Level Demand Forecasting Model  
**Version:** 1.0  
**Framework:** LightGBM  
**Model type:** Gradient Boosting Regression  
**Status:** Research benchmark — not approved for production  
**Last updated:** 29 November 2026

---

## 1. Executive Summary

`hm_demand_v1` is a machine learning model developed to forecast weekly product demand using historical H&M transaction data.

The model uses product metadata, recent demand patterns, historical sales lags, rolling averages, pricing information and seasonal features to estimate next-week unit demand.

The model was developed as an initial forecasting benchmark for Stockline's AI/Agentic Fast Fashion Framework.

It successfully demonstrated that a machine learning model can outperform simple historical demand baselines on the selected validation period.

However, its accuracy, dataset limitations and lack of retailer-specific product mapping mean it is not currently suitable for operational inventory or purchasing decisions.

## 2. Intended Use

### Primary intended use

- Research into machine learning-based fashion demand forecasting.
- Benchmarking predictive performance against simple statistical baselines.
- Testing Stockline's data engineering and model inference pipeline.
- Exploring the use of product metadata and historical demand patterns.

### Out-of-scope uses

This model must not currently be used to:

- Make real-world purchasing or replenishment decisions.
- Automatically allocate inventory.
- Generate live forecasts for another retailer.
- Recommend supplier orders.
- Make financial commitments.
- Replace Stockline's existing demand forecasting functionality.

## 3. Dataset and Data Lineage

**Dataset:** H&M Personalized Fashion Recommendations (Kaggle competition dataset).

**Source period:** 20 September 2018 – 22 September 2020.

**Original transaction records:** 31,788,324.

**Unique articles in source transactions:** 104,547.

### Data pipeline

1. Raw transaction data is read using DuckDB.
2. Daily article-level demand is aggregated.
3. Daily demand is transformed into weekly article-level features.
4. Product metadata is joined to the demand records.
5. Historical demand features and prediction targets are generated.
6. The resulting dataset is used to train and evaluate LightGBM.

### Generated datasets

| Dataset | Location |
|---|---|
| Raw transactions | `data/raw/hm/` |
| Daily demand | `data/processed/hm/daily_article_demand.parquet` |
| Weekly features | `data/processed/hm/weekly_article_features.parquet` |

The processed weekly feature dataset contains approximately 7.27 million rows and 104,367 unique articles.

Raw and processed H&M data are excluded from Git version control.

### Data limitations

- The dataset represents H&M, not Stockline's target retailers.
- The dataset covers a historical period ending in September 2020.
- The data includes the COVID-19 period, which may introduce unusual demand patterns.
- Product availability and stockout information are not fully represented.
- Historical sales do not necessarily represent unconstrained customer demand.

The Kaggle competition's data-use terms must be reviewed before any commercial use or redistribution.

## 4. Model Architecture

**Algorithm:** LightGBM Regressor.

**Objective:** Regression.

**Best iteration:** 292.

**Training configuration:**

- Learning rate: 0.05
- Number of estimators: 600
- Number of leaves: 31
- Minimum child samples: 100
- Feature subsampling: 0.8
- Row subsampling: 0.8
- L1 regularisation: 0.1
- L2 regularisation: 1.0
- Random state: 42
- Number of CPU threads: 4

### Input features

**Categorical features**

- Product type
- Product group
- Department
- Index group
- Colour group
- Garment group

**Numerical features**

- Current-week demand
- Demand lag: 1 week
- Demand lag: 2 weeks
- Demand lag: 4 weeks
- Demand lag: 8 weeks
- Demand lag: 13 weeks
- Four-week rolling average
- Eight-week rolling average
- Thirteen-week rolling average
- Average selling price
- Article age in weeks
- Week of year
- Month

### Prediction output

The model produces a non-negative estimate of next-week article demand.

Predictions are continuous numerical values and may therefore contain fractions of units.

## 5. Training and Validation

**Training rows:** 5,877,378.

**Validation rows:** 1,285,025.

**Validation period:** 22 June 2020 – 14 September 2020.

The validation approach uses the final 13 complete target weeks, with earlier observations used for training.

This represents rolling one-week-ahead validation: each week's prediction can use the observed feature information available for that week.

It is not a fixed-origin 13-week forecast.

The final incomplete target week is excluded from model evaluation.

## 6. Evaluation Results

### Model performance

| Metric | LightGBM |
|---|---:|
| MAE | 1.5228 |
| RMSE | 8.9249 |
| WAPE | 51.1748% |
| Bias | +7.4778% |

### Baseline comparison

| Metric | LightGBM | Previous-week baseline | Four-week average baseline |
|---|---:|---:|---:|
| MAE | 1.5228 | 1.6290 | 2.0644 |
| RMSE | 8.9249 | 10.5848 | 11.6263 |
| WAPE | 51.1748% | 54.7435% | 69.3757% |
| Bias | +7