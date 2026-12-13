import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from retail_etl.transformation.sales_transformer import (
    TransformationError,
    transform_sales_data,
)


def main():
    # 1. Resolve project root.
    project_root = Path(__file__).resolve().parents[1]

    # 2. Load configuration.
    config_path = project_root / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    paths = config["paths"]

    processed_dir = project_root / paths["processed"]
    processed_dir.mkdir(parents=True, exist_ok=True)

    # 3. Find the latest validated CSV.
    valid_files = list(processed_dir.glob("valid_sales_*.csv"))

    if not valid_files:
        raise FileNotFoundError(
            f"No validated sales CSV found in {processed_dir}. Run Milestone 4 first."
        )

    input_file = max(
        valid_files,
        key=lambda path: path.stat().st_mtime,
    )

    print(f"Input file: {input_file.name}")

    # 4. Load validated data.
    df = pd.read_csv(
        input_file,
        encoding="utf-8",
        low_memory=False,
    )

    # 5. Transform data.
    clean_df = transform_sales_data(df)

    # 6. Generate output filenames.
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")

    output_file = processed_dir / f"clean_sales_{timestamp}.csv"
    report_file = processed_dir / f"transformation_report_{timestamp}.json"

    # 7. Save transformed dataset.
    clean_df.to_csv(
        output_file,
        index=False,
        encoding="utf-8",
        date_format="%Y-%m-%d",
    )

    # 8. Create transformation summary.
    summary = {
        "pipeline": config.get("pipeline", {}).get("name"),
        "input_file": input_file.name,
        "output_file": str(output_file.relative_to(project_root)),
        "execution_timestamp_utc": timestamp,
        "input_records": int(len(df)),
        "output_records": int(len(clean_df)),
        "gross_sales_total": round(float(clean_df["gross_sales"].sum()), 2),
        "discount_total": round(float(clean_df["discount"].sum()), 2),
        "net_sales_total": round(float(clean_df["net_sales"].sum()), 2),
        "columns": clean_df.columns.tolist(),
        "status": "SUCCESS",
    }

    with report_file.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    # 9. Print execution summary.
    print("\n--- TRANSFORMATION SUMMARY ---")
    print(f"Input records:       {summary['input_records']}")
    print(f"Output records:      {summary['output_records']}")
    print(f"Gross sales:         {summary['gross_sales_total']:,.2f}")
    print(f"Total discount:      {summary['discount_total']:,.2f}")
    print(f"Net sales:           {summary['net_sales_total']:,.2f}")
    print(f"Status:              {summary['status']}")

    print("\nOutput files:")
    print(f"  Clean data: {output_file}")
    print(f"  Report:     {report_file}")


if __name__ == "__main__":
    try:
        main()
    except (
        TransformationError,
        FileNotFoundError,
        KeyError,
        ValueError,
    ) as error:
        print(f"\nTRANSFORMATION PIPELINE FAILED: {error}")
        raise
