import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from retail_etl.validation.data_validator import (
    ValidationError,
    validate_dataframe,
)


def main():
    # Resolve project root.
    project_root = Path(__file__).resolve().parents[1]

    # Load project configuration.
    config_path = project_root / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    paths = config["paths"]

    raw_dir = project_root / paths["raw"]
    processed_dir = project_root / paths["processed"]
    quarantine_dir = project_root / paths["quarantine"]

    # Create output directories if they do not exist.
    processed_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    # Find the most recently created raw CSV.
    raw_files = list(raw_dir.glob("*.csv"))

    if not raw_files:
        raise FileNotFoundError(f"No raw CSV files found in {raw_dir}")

    input_file = max(raw_files, key=lambda path: path.stat().st_mtime)

    print(f"Input file: {input_file.name}")

    # Read raw data.
    df = pd.read_csv(
        input_file,
        encoding="utf-8",
        low_memory=False,
    )

    # Run validation.
    valid_df, quarantine_df, summary = validate_dataframe(
        df,
        config.get("quality", {}),
    )

    # Generate a unique output identifier.
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")

    valid_file = processed_dir / f"valid_sales_{timestamp}.csv"
    quarantine_file = quarantine_dir / f"quarantine_sales_{timestamp}.csv"
    report_file = processed_dir / f"validation_report_{timestamp}.json"

    # Save validation outputs.
    valid_df.to_csv(valid_file, index=False, encoding="utf-8")
    quarantine_df.to_csv(quarantine_file, index=False, encoding="utf-8")

    report = {
        "pipeline": config.get("pipeline", {}).get("name"),
        "input_file": input_file.name,
        "execution_timestamp_utc": timestamp,
        "valid_file": str(valid_file.relative_to(project_root)),
        "quarantine_file": str(quarantine_file.relative_to(project_root)),
        **summary,
    }

    with report_file.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    # Print results.
    print("\n--- DATA VALIDATION SUMMARY ---")
    print(f"Total records:       {summary['total_records']}")
    print(f"Valid records:       {summary['valid_records']}")
    print(f"Quarantined records: {summary['quarantined_records']}")
    print(f"Status:              {summary['status']}")

    print("\nValidation error counts:")

    for error, count in summary["validation_error_counts"].items():
        print(f"  {error}: {count}")

    print("\nOutput files:")
    print(f"  Valid data:  {valid_file}")
    print(f"  Quarantine:  {quarantine_file}")
    print(f"  Report:      {report_file}")


if __name__ == "__main__":
    try:
        main()
    except (ValidationError, FileNotFoundError, KeyError, ValueError) as error:
        print(f"\nVALIDATION PIPELINE FAILED: {error}")
        raise
