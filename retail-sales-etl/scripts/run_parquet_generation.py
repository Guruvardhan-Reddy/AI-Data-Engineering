import json
import statistics
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import yaml

REQUIRED_COLUMNS = [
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


def benchmark_read(read_function, repetitions=3):
    """Return median read time and the last loaded DataFrame."""
    durations = []
    result = None

    for _ in range(repetitions):
        start = time.perf_counter()
        result = read_function()
        durations.append(time.perf_counter() - start)

    return round(statistics.median(durations), 6), result


def main():
    # 1. Resolve project root and load configuration.
    project_root = Path(__file__).resolve().parents[1]

    config_path = project_root / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    processed_dir = project_root / config["paths"]["processed"]
    curated_dir = project_root / config["paths"]["curated"]

    # 2. Find the latest clean CSV.
    clean_files = list(processed_dir.glob("clean_sales_*.csv"))

    if not clean_files:
        raise FileNotFoundError("No clean_sales CSV found. Run Milestone 5 first.")

    input_file = max(
        clean_files,
        key=lambda path: path.stat().st_mtime,
    )

    print(f"Input file: {input_file.name}")

    # 3. Read source CSV.
    csv_df = pd.read_csv(
        input_file,
        encoding="utf-8",
        low_memory=False,
        parse_dates=["order_date"],
    )

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in csv_df.columns]

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    if csv_df.empty:
        raise ValueError("Source CSV contains no records.")

    if csv_df["order_date"].isna().any():
        raise ValueError("Invalid dates found in source CSV.")

    # 4. Create partition columns.
    parquet_df = csv_df.copy()

    parquet_df["order_year"] = parquet_df["order_date"].dt.year.astype("int64")

    parquet_df["order_month"] = parquet_df["order_date"].dt.month.astype("int64")

    # 5. Create a unique output directory for this run.
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")

    output_dir = curated_dir / "retail_sales" / f"run_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 6. Write partitioned Parquet dataset.
    parquet_df.to_parquet(
        output_dir,
        engine="pyarrow",
        compression="snappy",
        index=False,
        partition_cols=["order_year", "order_month"],
    )

    print(f"Parquet dataset created: {output_dir}")

    # 7. Discover generated Parquet files.
    parquet_files = list(output_dir.rglob("*.parquet"))

    if not parquet_files:
        raise RuntimeError("No Parquet files were generated.")

    # 8. Read the complete Parquet dataset.
    parquet_read_seconds, parquet_result = benchmark_read(
        lambda: pd.read_parquet(output_dir, engine="pyarrow")
    )

    # 9. Verify record counts and business totals.
    if len(csv_df) != len(parquet_result):
        raise ValueError("Record count mismatch between CSV and Parquet.")

    for column in ["gross_sales", "net_sales", "discount"]:
        csv_total = float(csv_df[column].sum())
        parquet_total = float(parquet_result[column].sum())

        if abs(csv_total - parquet_total) > 0.01:
            raise ValueError(
                f"Aggregate mismatch for {column}: CSV={csv_total}, Parquet={parquet_total}"
            )

    # 10. Verify original business columns are preserved.
    for column in REQUIRED_COLUMNS:
        if column not in parquet_result.columns:
            raise ValueError(f"Missing column in Parquet dataset: {column}")

    # 11. Benchmark CSV vs Parquet.
    csv_full_seconds, _ = benchmark_read(
        lambda: pd.read_csv(
            input_file,
            parse_dates=["order_date"],
            low_memory=False,
        )
    )

    csv_net_seconds, csv_net_df = benchmark_read(
        lambda: pd.read_csv(
            input_file,
            usecols=["net_sales"],
        )
    )

    parquet_net_seconds, parquet_net_df = benchmark_read(
        lambda: pd.read_parquet(
            output_dir,
            columns=["net_sales"],
            engine="pyarrow",
        )
    )

    if len(csv_net_df) != len(parquet_net_df):
        raise ValueError("Selected-column read record counts differ.")

    # 12. Calculate storage sizes.
    csv_size_bytes = input_file.stat().st_size

    parquet_size_bytes = sum(file.stat().st_size for file in parquet_files)

    size_reduction_pct = (1 - parquet_size_bytes / csv_size_bytes) * 100 if csv_size_bytes else 0

    # 13. Count partition directories.
    partition_dirs = [
        path
        for path in output_dir.rglob("*")
        if path.is_dir() and path.name.startswith("order_month=")
    ]

    # 14. Inspect one Parquet file's metadata.
    parquet_metadata = pq.ParquetFile(parquet_files[0]).metadata

    report = {
        "pipeline": config.get("pipeline", {}).get("name"),
        "input_file": input_file.name,
        "parquet_output_directory": str(output_dir.relative_to(project_root)),
        "execution_timestamp_utc": timestamp,
        "status": "SUCCESS",
        "records": {
            "csv_records": int(len(csv_df)),
            "parquet_records": int(len(parquet_result)),
        },
        "storage": {
            "csv_size_bytes": csv_size_bytes,
            "parquet_size_bytes": parquet_size_bytes,
            "csv_size_mb": round(csv_size_bytes / (1024 * 1024), 4),
            "parquet_size_mb": round(parquet_size_bytes / (1024 * 1024), 4),
            "size_reduction_percentage": round(size_reduction_pct, 2),
            "parquet_file_count": len(parquet_files),
            "month_partition_count": len(partition_dirs),
            "compression": "snappy",
        },
        "parquet_metadata": {
            "first_file_rows": parquet_metadata.num_rows,
            "first_file_row_groups": parquet_metadata.num_row_groups,
            "first_file_columns": parquet_metadata.num_columns,
        },
        "benchmark_seconds_median": {
            "csv_full_read": csv_full_seconds,
            "parquet_full_read": parquet_read_seconds,
            "csv_net_sales_only": csv_net_seconds,
            "parquet_net_sales_only": parquet_net_seconds,
        },
        "aggregates": {
            "gross_sales": round(float(parquet_result["gross_sales"].sum()), 2),
            "discount": round(float(parquet_result["discount"].sum()), 2),
            "net_sales": round(float(parquet_result["net_sales"].sum()), 2),
        },
    }

    # 15. Save report.
    report_file = processed_dir / f"parquet_report_{timestamp}.json"

    with report_file.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    # 16. Print summary.
    print("\n--- PARQUET GENERATION SUMMARY ---")
    print(f"CSV records:          {len(csv_df):,}")
    print(f"Parquet records:      {len(parquet_result):,}")
    print(f"Parquet files:        {len(parquet_files)}")
    print(f"Month partitions:     {len(partition_dirs)}")

    print("\n--- STORAGE COMPARISON ---")
    print(f"CSV size:             {csv_size_bytes / 1024:.2f} KB")
    print(f"Parquet size:         {parquet_size_bytes / 1024:.2f} KB")
    print(f"Size reduction:       {size_reduction_pct:.2f}%")

    print("\n--- READ PERFORMANCE ---")
    print(f"CSV full read:        {csv_full_seconds:.6f} seconds")
    print(f"Parquet full read:    {parquet_read_seconds:.6f} seconds")
    print(f"CSV net sales only:   {csv_net_seconds:.6f} seconds")
    print(f"Parquet net only:     {parquet_net_seconds:.6f} seconds")

    print("\n--- SALES RECONCILIATION ---")
    print(f"Gross sales:          {report['aggregates']['gross_sales']:,.2f}")
    print(f"Discount:             {report['aggregates']['discount']:,.2f}")
    print(f"Net sales:            {report['aggregates']['net_sales']:,.2f}")

    print("\nStatus: SUCCESS")
    print(f"Report: {report_file}")


if __name__ == "__main__":
    main()
