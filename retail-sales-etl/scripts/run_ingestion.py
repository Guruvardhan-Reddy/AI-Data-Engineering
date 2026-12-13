from pathlib import Path

import yaml

from retail_etl.ingestion.csv_ingestor import ingest_csv


def main():

    # Determine project root
    project_root = Path(__file__).resolve().parents[1]

    # Load configuration
    config_path = project_root / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    # Resolve source and destination paths
    source_file = project_root / config["paths"]["landing"] / "sales_transactions.csv"

    raw_directory = project_root / config["paths"]["raw"]

    # Execute ingestion
    df, metadata = ingest_csv(
        source_path=source_file,
        raw_dir=raw_directory,
        fail_on_empty_file=config["pipeline"]["fail_on_empty_file"],
    )

    # Display execution results
    print("\n" + "=" * 55)
    print("RETAIL SALES INGESTION REPORT")
    print("=" * 55)

    print(f"Source file     : {metadata['source_file']}")
    print(f"Raw file        : {metadata['raw_file']}")
    print(f"Records loaded  : {metadata['record_count']:,}")
    print(f"Columns         : {metadata['column_count']}")
    print(f"File size       : {metadata['file_size_bytes']:,} bytes")
    print(f"SHA-256         : {metadata['source_hash_sha256']}")
    print(f"Status          : {metadata['status']}")

    print("=" * 55)


if __name__ == "__main__":
    main()
