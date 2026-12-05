# Historical Fashion Data Workflow

Stockline's dashboard, product intelligence, demand-planning view and
research-profile recommendations use one consistent historical fashion dataset
and two trained artifacts:

- LightGBM ranks active articles by predicted next-week demand.
- BPR ranks catalogue articles for an anonymised historical shopper profile.

The data is research data, not a live retail feed. It contains transaction
history and article metadata, but no true inventory-on-hand, supplier, margin,
or current-availability information.

## Required local files

Keep these files outside source control under `data/raw/hm/`:

```text
articles.csv
customers.csv
transactions_train.csv
```

The generated model features are stored at:

```text
data/processed/hm/daily_article_demand.parquet
data/processed/hm/weekly_article_features.parquet
```

Those paths are ignored by `.gitignore` because they contain licensed source
data or generated derivatives.

## Download with Kaggle credentials

Place `kaggle.json` in a local directory such as `Downloads`; never commit it.
From the repository root in PowerShell:

```powershell
$env:KAGGLE_CONFIG_DIR = "$env:USERPROFILE\Downloads"
New-Item -ItemType Directory -Force -Path data/raw/hm
python -m kaggle competitions download -c h-and-m-personalized-fashion-recommendations -f articles.csv -p data/raw/hm
python -m kaggle competitions download -c h-and-m-personalized-fashion-recommendations -f customers.csv -p data/raw/hm
python -m kaggle competitions download -c h-and-m-personalized-fashion-recommendations -f transactions_train.csv -p data/raw/hm
Expand-Archive data/raw/hm/articles.csv.zip data/raw/hm -Force
Expand-Archive data/raw/hm/customers.csv.zip data/raw/hm -Force
Expand-Archive data/raw/hm/transactions_train.csv.zip data/raw/hm -Force
```

Review the Kaggle competition licence before using or redistributing the raw
data or derived artifacts.

## Build the model-ready data

```powershell
.\.venv\Scripts\python.exe -m app.data_pipeline.hm_ingestion
.\.venv\Scripts\python.exe -m app.data_pipeline.hm_features
```

The second command creates the weekly article rows containing the exact 19
features required by the trained LightGBM demand model.

## Runtime behavior

`GET /api/dashboard`, `GET /api/products`, and `GET /api/inventory` use the
trained one-week demand forecast. `GET /api/collection` also returns BPR
recommendations for a neutral research-profile label. The real source customer
IDs remain server-side.

The app exposes demand planning only. It explicitly does not infer inventory,
replenishment, supplier orders, margins, or live product availability from
transaction data alone.
