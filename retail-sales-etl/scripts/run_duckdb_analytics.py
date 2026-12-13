from pathlib import Path

import duckdb
import yaml

QUERIES = {
    "sales_by_region": """
        SELECT
            region,
            COUNT(*) AS transactions,
            SUM(net_sales) AS net_sales,
            SUM(quantity) AS units_sold
        FROM fact_sales
        GROUP BY region
        ORDER BY net_sales DESC
    """,
    "monthly_sales": """
        SELECT
            DATE_TRUNC('month', order_date) AS sales_month,
            COUNT(*) AS transactions,
            SUM(gross_sales) AS gross_sales,
            SUM(discount) AS discount,
            SUM(net_sales) AS net_sales
        FROM fact_sales
        GROUP BY DATE_TRUNC('month', order_date)
        ORDER BY sales_month
    """,
    "top_10_products": """
        SELECT
            product_id,
            product_name,
            category,
            SUM(quantity) AS units_sold,
            SUM(net_sales) AS net_sales
        FROM fact_sales
        GROUP BY product_id, product_name, category
        ORDER BY net_sales DESC
        LIMIT 10
    """,
    "category_performance": """
        SELECT
            category,
            COUNT(*) AS transactions,
            SUM(quantity) AS units_sold,
            SUM(gross_sales) AS gross_sales,
            SUM(discount) AS total_discount,
            SUM(net_sales) AS net_sales
        FROM fact_sales
        GROUP BY category
        ORDER BY net_sales DESC
    """,
    "top_10_customers": """
        SELECT
            customer_id,
            COUNT(*) AS transactions,
            SUM(net_sales) AS net_sales
        FROM fact_sales
        GROUP BY customer_id
        ORDER BY net_sales DESC
        LIMIT 10
    """,
    "discount_analysis": """
        SELECT
            region,
            SUM(gross_sales) AS gross_sales,
            SUM(discount) AS total_discount,
            ROUND(
                100.0 * SUM(discount)
                / NULLIF(SUM(gross_sales), 0),
                2
            ) AS discount_percentage,
            SUM(net_sales) AS net_sales
        FROM fact_sales
        GROUP BY region
        ORDER BY discount_percentage DESC
    """,
}


def main():
    project_root = Path(__file__).resolve().parents[1]

    with (project_root / "config" / "config.yaml").open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    database_path = project_root / config["paths"]["warehouse"]

    if not database_path.exists():
        raise FileNotFoundError("DuckDB database not found. Run run_duckdb_load.py first.")

    output_dir = project_root / config["paths"]["processed"] / "duckdb_analytics"
    output_dir.mkdir(parents=True, exist_ok=True)

    connection = duckdb.connect(
        str(database_path),
        read_only=True,
    )

    try:
        # Check that the fact table exists and contains data.
        record_count = connection.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]

        if record_count == 0:
            raise ValueError("fact_sales contains no records.")

        print(f"Records available: {record_count:,}")

        # Overall business summary.
        overall = connection.execute("""
            SELECT
                COUNT(*) AS total_transactions,
                SUM(quantity) AS units_sold,
                SUM(gross_sales) AS gross_sales,
                SUM(discount) AS total_discount,
                SUM(net_sales) AS net_sales,
                AVG(net_sales) AS average_transaction_value
            FROM fact_sales
        """).fetchdf()

        print("\n--- OVERALL SALES PERFORMANCE ---")
        print(overall.to_string(index=False))

        # Execute and export analytical queries.
        print("\n--- ANALYTICAL QUERY RESULTS ---")

        for query_name, sql in QUERIES.items():
            result = connection.execute(sql).fetchdf()

            output_file = output_dir / f"{query_name}.csv"
            result.to_csv(output_file, index=False)

            print(f"\n{query_name.upper()}")
            print(result.to_string(index=False))
            print(f"Exported: {output_file}")

        print("\nStatus: SUCCESS")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
