from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "hm"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "hm"

TRANSACTIONS_FILE = RAW_DIR / "transactions_train.csv"
ARTICLES_FILE = RAW_DIR / "articles.csv"

OUTPUT_FILE = OUTPUT_DIR / "daily_article_demand.parquet"


def ingest_hm_transactions() -> dict:
    """Aggregate H&M transactions into daily article-level demand."""

    if not TRANSACTIONS_FILE.exists():
        raise FileNotFoundError(TRANSACTIONS_FILE)

    if not ARTICLES_FILE.exists():
        raise FileNotFoundError(ARTICLES_FILE)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()

    try:
        transactions = str(TRANSACTIONS_FILE)
        articles = str(ARTICLES_FILE)
        output = str(OUTPUT_FILE)

        con.execute(f"""
            COPY (
                SELECT
                    CAST(t.t_dat AS DATE) AS date,
                    t.article_id,
                    t.sales_channel_id,
                    COUNT(*) AS units_sold,
                    SUM(t.price) AS revenue,
                    AVG(t.price) AS average_selling_price
                FROM read_csv_auto('{transactions}') AS t
                GROUP BY
                    CAST(t.t_dat AS DATE),
                    t.article_id,
                    t.sales_channel_id
            )
            TO '{output}'
            (FORMAT PARQUET, COMPRESSION ZSTD)
        """)

        article_count = con.execute(f"""
            SELECT COUNT(DISTINCT article_id)
            FROM read_parquet('{output}')
        """).fetchone()[0]

        row_count = con.execute(f"""
            SELECT COUNT(*)
            FROM read_parquet('{output}')
        """).fetchone()[0]

        date_range = con.execute(f"""
            SELECT MIN(date), MAX(date)
            FROM read_parquet('{output}')
        """).fetchone()

        return {
            "status": "success",
            "output_file": str(OUTPUT_FILE),
            "aggregated_rows": row_count,
            "unique_articles": article_count,
            "first_date": str(date_range[0]),
            "last_date": str(date_range[1]),
        }

    finally:
        con.close()


if __name__ == "__main__":
    result = ingest_hm_transactions()

    print("\nH&M DATA INGESTION")
    print("=" * 50)

    for key, value in result.items():
        print(f"{key}: {value}")
