import argparse

from retail_etl.orchestration.pipeline import main as run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Retail Sales ETL pipeline.")
    parser.parse_args()

    run_pipeline()


__all__ = ["main"]
