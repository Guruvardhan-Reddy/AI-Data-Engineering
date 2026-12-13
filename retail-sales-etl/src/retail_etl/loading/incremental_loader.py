import hashlib
import logging
import os
from pathlib import Path

import duckdb
import yaml

from retail_etl.utils.logging_config import setup_logger
from retail_etl.utils.pipeline_monitor import (
    create_pipeline_monitor_table,
    finish_pipeline_run,
    start_pipeline_run,
)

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


def calculate_sha256(file_path: Path) -> str:
    """Calculate the SHA-256 checksum of a file."""

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def create_control_table(connection):
    """Create a registry to track successfully processed files."""

    connection.execute("""
        CREATE TABLE IF NOT EXISTS etl_file_registry (
            file_hash VARCHAR PRIMARY KEY,
            file_path VARCHAR NOT NULL,
            rows_read BIGINT,
            distinct_orders BIGINT,
            inserted_rows BIGINT,
            updated_rows BIGINT,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


def process_file(
    connection,
    file_path: Path,
    logger: logging.Logger,
) -> bool:
    """Process one Parquet file transactionally."""

    file_hash = calculate_sha256(file_path)

    already_processed = connection.execute(
        """
        SELECT COUNT(*)
        FROM etl_file_registry
        WHERE file_hash = ?
        """,
        [file_hash],
    ).fetchone()[0]

    if already_processed:
        logger.info(
            "File already processed. Skipping: %s",
            file_path.name,
        )
        return False

    column_sql = ", ".join(f'"{column}"' for column in SALES_COLUMNS)

    try:
        connection.execute("BEGIN TRANSACTION")

        # Read incoming Parquet data.
        connection.execute(
            f"""
            CREATE OR REPLACE TEMP TABLE source_batch AS
            SELECT {column_sql}
            FROM read_parquet(
                ?,
                hive_partitioning = true
            )
            """,
            [file_path.as_posix()],
        )

        rows_read = connection.execute("SELECT COUNT(*) FROM source_batch").fetchone()[0]

        # Deduplicate incoming records using order_id.
        connection.execute("""
            CREATE OR REPLACE TEMP TABLE deduped_batch AS
            SELECT *
            FROM source_batch
            QUALIFY ROW_NUMBER() OVER (
                PARTITION BY order_id
                ORDER BY order_date DESC
            ) = 1
        """)

        distinct_orders = connection.execute("SELECT COUNT(*) FROM deduped_batch").fetchone()[0]

        # Count existing and new order IDs.
        updated_rows = connection.execute("""
            SELECT COUNT(*)
            FROM deduped_batch AS source
            INNER JOIN fact_sales AS target
                ON source.order_id = target.order_id
        """).fetchone()[0]

        inserted_rows = distinct_orders - updated_rows

        # Remove existing records with matching order IDs.
        connection.execute("""
            DELETE FROM fact_sales
            WHERE order_id IN (
                SELECT order_id
                FROM deduped_batch
            )
        """)

        # Insert incoming records.
        connection.execute(
            f"""
            INSERT INTO fact_sales ({column_sql})
            SELECT {column_sql}
            FROM deduped_batch
            """
        )

        # Register the file after successful data loading.
        connection.execute(
            """
            INSERT INTO etl_file_registry (
                file_hash,
                file_path,
                rows_read,
                distinct_orders,
                inserted_rows,
                updated_rows
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """,
            [
                file_hash,
                str(file_path),
                rows_read,
                distinct_orders,
                inserted_rows,
                updated_rows,
            ],
        )

        connection.execute("COMMIT")

        logger.info(
            "File processed successfully: %s",
            file_path.name,
        )
        logger.info(
            "Rows read: %s | New orders: %s | Updated orders: %s",
            rows_read,
            inserted_rows,
            updated_rows,
        )

        return True

    except Exception:
        connection.execute("ROLLBACK")

        logger.exception(
            "Failed to process file: %s",
            file_path.name,
        )

        raise


def main():
    """Execute the incremental Retail Sales ETL pipeline."""

    project_root = Path(__file__).resolve().parents[3]

    config_path = project_root / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    logger = setup_logger(
        project_root,
        config["paths"].get("logs", "logs"),
    )

    curated_dir = project_root / config["paths"]["curated"] / "retail_sales"

    database_path = Path(
        os.environ.get(
            "RETAIL_ETL_DB_PATH",
            str(project_root / config["paths"]["warehouse"]),
        )
    )

    connection = None
    run_id = None
    start_time = None

    files_discovered = 0
    processed_count = 0
    skipped_count = 0
    final_count = None

    try:
        logger.info("=" * 60)
        logger.info("RETAIL SALES INCREMENTAL PIPELINE STARTED")
        logger.info("=" * 60)

        if not database_path.exists():
            raise FileNotFoundError(f"DuckDB database not found: {database_path}")

        run_dirs = [
            path
            for path in curated_dir.glob("run_*")
            if path.is_dir() and list(path.rglob("*.parquet"))
        ]

        if not run_dirs:
            raise FileNotFoundError(f"No Parquet datasets found in {curated_dir}")

        latest_run = max(
            run_dirs,
            key=lambda path: path.stat().st_mtime,
        )

        parquet_files = sorted(latest_run.rglob("*.parquet"))

        files_discovered = len(parquet_files)

        logger.info("Selected batch: %s", latest_run)
        logger.info("Files discovered: %s", files_discovered)
        logger.info("DuckDB database: %s", database_path)

        connection = duckdb.connect(str(database_path))

        create_control_table(connection)
        create_pipeline_monitor_table(connection)

        run_id, start_time = start_pipeline_run(
            connection,
            "retail_sales_incremental_load",
        )

        logger.info("Pipeline run ID: %s", run_id)

        # Verify target table availability.
        table_exists = connection.execute("""
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_name = 'fact_sales'
        """).fetchone()[0]

        if not table_exists:
            raise RuntimeError("fact_sales table not found. Run Milestone 7 first.")

        # Process each discovered Parquet file.
        for file_path in parquet_files:
            logger.info(
                "Starting file processing: %s",
                file_path.name,
            )

            was_processed = process_file(
                connection,
                file_path,
                logger,
            )

            if was_processed:
                processed_count += 1
            else:
                skipped_count += 1

        # Collect final pipeline metrics.
        final_count = connection.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]

        totals = connection.execute("""
            SELECT
                SUM(gross_sales),
                SUM(discount),
                SUM(net_sales)
            FROM fact_sales
        """).fetchone()

        # Mark pipeline execution as successful.
        duration = finish_pipeline_run(
            connection,
            run_id,
            start_time,
            "SUCCESS",
            files_discovered,
            processed_count,
            skipped_count,
            final_count,
        )

        logger.info("=" * 60)
        logger.info("RETAIL SALES PIPELINE COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)

        logger.info("Files discovered: %s", files_discovered)
        logger.info("Files processed: %s", processed_count)
        logger.info("Files skipped: %s", skipped_count)
        logger.info("Final records: %s", final_count)

        logger.info("Gross sales: %.2f", totals[0])
        logger.info("Total discount: %.2f", totals[1])
        logger.info("Net sales: %.2f", totals[2])

        logger.info(
            "Execution duration: %.2f seconds",
            duration,
        )

        print("\n--- PIPELINE MONITORING SUMMARY ---")
        print(f"Files discovered: {files_discovered}")
        print(f"Files processed: {processed_count}")
        print(f"Files skipped: {skipped_count}")
        print(f"Final records: {final_count:,}")
        print(f"Gross sales: {totals[0]:,.2f}")
        print(f"Discount: {totals[1]:,.2f}")
        print(f"Net sales: {totals[2]:,.2f}")
        print(f"Execution duration: {duration:.2f} seconds")
        print("Status: SUCCESS")

    except Exception as error:
        logger.exception("RETAIL SALES PIPELINE FAILED")

        if connection is not None and run_id is not None:
            try:
                finish_pipeline_run(
                    connection,
                    run_id,
                    start_time,
                    "FAILED",
                    files_discovered,
                    processed_count,
                    skipped_count,
                    final_count,
                    str(error)[:4000],
                )

                logger.info("Pipeline failure status recorded in DuckDB.")

            except Exception:
                logger.exception("Could not update pipeline failure status.")

        raise

    finally:
        if connection is not None:
            connection.close()

        logger.info("DuckDB connection closed.")
