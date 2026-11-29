from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed" / "hm"
DEMAND = PROCESSED / "daily_article_demand.parquet"
ARTICLES = ROOT / "data" / "raw" / "hm" / "articles.csv"
OUTPUT = PROCESSED / "weekly_article_features.parquet"


def build_weekly_features():
    if not DEMAND.exists():
        raise FileNotFoundError(DEMAND)
    if not ARTICLES.exists():
        raise FileNotFoundError(ARTICLES)

    PROCESSED.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    try:
        demand = str(DEMAND).replace("'", "''")
        articles = str(ARTICLES).replace("'", "''")
        output = str(OUTPUT).replace("'", "''")

        con.execute(f"""
            COPY (
                WITH weekly_sales AS (
                    SELECT
                        article_id,
                        CAST(date_trunc('week', date) AS DATE) AS week_start,
                        SUM(units_sold) AS units_sold,
                        SUM(revenue) AS revenue,
                        SUM(revenue) / NULLIF(SUM(units_sold), 0)
                            AS average_price
                    FROM read_parquet('{demand}')
                    GROUP BY 1, 2
                ),
                article_bounds AS (
                    SELECT article_id, MIN(week_start) AS first_week
                    FROM weekly_sales
                    GROUP BY article_id
                ),
                global_bounds AS (
                    SELECT MAX(week_start) AS last_week
                    FROM weekly_sales
                ),
                article_calendar AS (
                    SELECT
                        a.article_id,
                        CAST(g.week_start AS DATE) AS week_start
                    FROM article_bounds a
                    CROSS JOIN global_bounds b
                    CROSS JOIN LATERAL generate_series(
                        a.first_week,
                        b.last_week,
                        INTERVAL 7 DAYS
                    ) AS g(week_start)
                ),
                panel AS (
                    SELECT
                        c.article_id,
                        c.week_start,
                        COALESCE(s.units_sold, 0) AS units_sold,
                        COALESCE(s.revenue, 0) AS revenue,
                        s.average_price,
                        COALESCE(a.product_type_name, 'Unknown')
                            AS product_type_name,
                        COALESCE(a.product_group_name, 'Unknown')
                            AS product_group_name,
                        COALESCE(a.department_name, 'Unknown')
                            AS department_name,
                        COALESCE(a.index_group_name, 'Unknown')
                            AS index_group_name,
                        COALESCE(a.colour_group_name, 'Unknown')
                            AS colour_group_name,
                        COALESCE(a.garment_group_name, 'Unknown')
                            AS garment_group_name
                    FROM article_calendar c
                    LEFT JOIN weekly_sales s
                        ON c.article_id = s.article_id
                        AND c.week_start = s.week_start
                    LEFT JOIN read_csv_auto('{articles}') a
                        ON c.article_id = a.article_id
                ),
                features AS (
                    SELECT
                        *,
                        LAG(units_sold, 1, 0) OVER w AS demand_lag_1,
                        LAG(units_sold, 2, 0) OVER w AS demand_lag_2,
                        LAG(units_sold, 4, 0) OVER w AS demand_lag_4,
                        LAG(units_sold, 8, 0) OVER w AS demand_lag_8,
                        LAG(units_sold, 13, 0) OVER w AS demand_lag_13,
                        AVG(units_sold) OVER (
                            PARTITION BY article_id ORDER BY week_start
                            ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
                        ) AS demand_avg_4w,
                        AVG(units_sold) OVER (
                            PARTITION BY article_id ORDER BY week_start
                            ROWS BETWEEN 7 PRECEDING AND CURRENT ROW
                        ) AS demand_avg_8w,
                        AVG(units_sold) OVER (
                            PARTITION BY article_id ORDER BY week_start
                            ROWS BETWEEN 12 PRECEDING AND CURRENT ROW
                        ) AS demand_avg_13w,
                        LEAD(units_sold, 1) OVER w AS target_next_week,
                        DATE_DIFF(
                            'week',
                            MIN(week_start) OVER (PARTITION BY article_id),
                            week_start
                        ) AS article_age_weeks,
                        EXTRACT('week' FROM week_start) AS week_of_year,
                        EXTRACT('month' FROM week_start) AS month
                    FROM panel
                    WINDOW w AS (
                        PARTITION BY article_id ORDER BY week_start
                    )
                )
                SELECT
                    article_id,
                    week_start,
                    week_start + INTERVAL 7 DAYS AS target_week,
                    units_sold AS demand_current_week,
                    demand_lag_1,
                    demand_lag_2,
                    demand_lag_4,
                    demand_lag_8,
                    demand_lag_13,
                    demand_avg_4w,
                    demand_avg_8w,
                    demand_avg_13w,
                    COALESCE(average_price, 0) AS average_price,
                    article_age_weeks,
                    week_of_year,
                    month,
                    product_type_name,
                    product_group_name,
                    department_name,
                    index_group_name,
                    colour_group_name,
                    garment_group_name,
                    target_next_week
                FROM features
                WHERE target_next_week IS NOT NULL
            )
            TO '{output}'
            (FORMAT PARQUET, COMPRESSION ZSTD)
        """)

        return con.execute(f"""
            SELECT
                COUNT(*),
                COUNT(DISTINCT article_id),
                MIN(week_start),
                MAX(week_start),
                AVG(target_next_week),
                SUM(CASE WHEN target_next_week = 0 THEN 1 ELSE 0 END)
            FROM read_parquet('{output}')
        """).fetchone()

    finally:
        con.close()


if __name__ == "__main__":
    result = build_weekly_features()
    print("\nH&M WEEKLY FEATURE ENGINEERING")
    print("=" * 50)
    print("feature_rows:", result[0])
    print("unique_articles:", result[1])
    print("first_feature_week:", result[2])
    print("last_feature_week:", result[3])
    print("average_weekly_demand:", round(result[4], 4))
    print("zero_demand_targets:", result[5])
    print("output_file:", OUTPUT)
