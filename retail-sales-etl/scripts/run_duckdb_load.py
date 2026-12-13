from pathlib import Path

import duckdb
import yaml

SALES_COLUMNS = [
    "order_id",
    "order_date",
    "customer_id",
    "product_id",
    "product_name",
    "category",
    "quantity",
    "unit_price",
    "discount",
    "region",
    "store_id",
    "gross_sales",
    "net_sales",
    "discount_pct",
]


def main():
    # 1. Resolve project root.
    project_root = Path(__file__).resolve().parents[1]

    # 2. Load configuration.
    config_path = project_root / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    curated_dir = project_root / config["paths"]["curated"] / "retail_sales"

    database_path = project_root / config["paths"]["warehouse"]
    database_path.parent.mkdir(parents=True, exist_ok=True)

    # 3. Find the latest Parquet run directory.
    run_dirs = [
        path
        for path in curated_dir.glob("run_*")
        if path.is_dir() and list(path.rglob("*.parquet"))
    ]

    if not run_dirs:
        raise FileNotFoundError(
            f"No Parquet datasets found in {curated_dir}. Run Milestone 6 first."
        )

    input_dir = max(
        run_dirs,
        key=lambda path: path.stat().st_mtime,
    )

    parquet_files = list(input_dir.rglob("*.parquet"))
    parquet_glob = (input_dir / "**" / "*.parquet").as_posix()

    print(f"Parquet input: {input_dir}")
    print(f"Parquet files: {len(parquet_files)}")
    print(f"DuckDB database: {database_path}")

    # 4. Connect to persistent DuckDB database.
    connection = duckdb.connect(str(database_path))

    try:
        # 5. Load Parquet data into fact_sales.
        selected_columns = ", ".join(f'"{column}"' for column in SALES_COLUMNS)

        sql = f"""
            CREATE OR REPLACE TABLE fact_sales AS
            SELECT {selected_columns}
            FROM read_parquet(
                ?,
                hive_partitioning = true
            )
        """

        connection.execute(sql, [parquet_glob])

        # 6. Verify record count.
        record_count = connection.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]

        # 7. Inspect table schema.
        schema = connection.execute("DESCRIBE fact_sales").fetchdf()

        # 8. Calculate sales totals.
        totals = connection.execute("""
            SELECT
                SUM(gross_sales) AS gross_sales,
                SUM(discount) AS total_discount,
                SUM(net_sales) AS net_sales
            FROM fact_sales
        """).fetchone()

        print("\n--- DUCKDB LOAD SUMMARY ---")
        print(f"Loaded records: {record_count:,}")
        print("Table: fact_sales")
        print(f"Gross sales: {totals[0]:,.2f}")
        print(f"Total discount: {totals[1]:,.2f}")
        print(f"Net sales: {totals[2]:,.2f}")

        print("\n--- TABLE SCHEMA ---")
        print(schema.to_string(index=False))

        if record_count != 9880:
            raise ValueError(f"Expected 9,880 records but loaded {record_count}.")

        print("\nStatus: SUCCESS")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
