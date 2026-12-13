import json
import logging
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = PROJECT_ROOT / "config" / "config.yaml"


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Configuration file is empty or invalid.")

    return config


def configure_logging(log_dir: Path) -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("retail_etl.orchestration")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    file_handler = logging.FileHandler(
        log_dir / "orchestration.log",
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def preflight_checks(config: dict) -> None:
    source_file = PROJECT_ROOT / config["paths"]["landing"] / "sales_transactions.csv"

    database_path = PROJECT_ROOT / config["paths"]["warehouse"]

    if not source_file.is_file():
        raise FileNotFoundError(f"Landing CSV not found: {source_file}")

    if not database_path.is_file():
        raise FileNotFoundError(
            "DuckDB database not found. Run "
            "scripts/run_duckdb_load.py once to initialize fact_sales."
        )

    connection = duckdb.connect(
        str(database_path),
        read_only=True,
    )

    try:
        table_exists = connection.execute("""
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_name = 'fact_sales'
        """).fetchone()[0]

        if table_exists == 0:
            raise RuntimeError(
                "fact_sales table does not exist. Run the initial full load before orchestration."
            )

        row_count = connection.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]

        if row_count == 0:
            raise RuntimeError("fact_sales is empty. Initialize it before orchestration.")

    finally:
        connection.close()


def run_stage(
    stage_name: str,
    script_name: str,
    logger: logging.Logger,
) -> dict:
    script_path = PROJECT_ROOT / "scripts" / script_name

    if not script_path.is_file():
        raise FileNotFoundError(f"Pipeline script not found: {script_path}")

    logger.info("STARTED: %s", stage_name)
    start_time = time.perf_counter()

    try:
        subprocess.run(
            [sys.executable, str(script_path)],
            cwd=PROJECT_ROOT,
            check=True,
        )

        duration = round(time.perf_counter() - start_time, 3)

        logger.info(
            "SUCCESS: %s | Duration: %.3f seconds",
            stage_name,
            duration,
        )

        return {
            "stage": stage_name,
            "script": script_name,
            "status": "SUCCESS",
            "duration_seconds": duration,
            "error": None,
        }

    except subprocess.CalledProcessError as exc:
        duration = round(time.perf_counter() - start_time, 3)

        logger.exception(
            "FAILED: %s | Exit code: %s",
            stage_name,
            exc.returncode,
        )

        return {
            "stage": stage_name,
            "script": script_name,
            "status": "FAILED",
            "duration_seconds": duration,
            "error": f"Process exited with code {exc.returncode}",
        }


def main() -> None:
    config = load_config()
    log_dir = PROJECT_ROOT / config["paths"]["logs"]
    logger = configure_logging(log_dir)

    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")

    report = {
        "run_id": run_id,
        "pipeline_name": config["pipeline"]["name"],
        "started_at": datetime.now(UTC).isoformat(),
        "status": "RUNNING",
        "stages": [],
    }

    stages = [
        ("CSV ingestion", "run_ingestion.py"),
        ("Data validation", "run_validation.py"),
        ("Data transformation", "run_transformation.py"),
        ("Parquet generation", "run_parquet_generation.py"),
        ("Incremental DuckDB load", "run_incremental_load.py"),
        ("Analytics exports", "run_duckdb_analytics.py"),
    ]

    logger.info("========== PIPELINE STARTED ==========")
    logger.info("Run ID: %s", run_id)

    try:
        preflight_checks(config)
        logger.info("Preflight checks passed.")

        for stage_name, script_name in stages:
            result = run_stage(stage_name, script_name, logger)
            report["stages"].append(result)

            if result["status"] == "FAILED":
                report["status"] = "FAILED"
                break
        else:
            report["status"] = "SUCCESS"

    except Exception as exc:
        logger.exception("Pipeline preflight or orchestration error.")
        report["status"] = "FAILED"
        report["error"] = str(exc)

    finally:
        report["completed_at"] = datetime.now(UTC).isoformat()

        report_path = log_dir / f"pipeline_run_{run_id}.json"

        with report_path.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=4)

        logger.info("Pipeline status: %s", report["status"])
        logger.info("Run report: %s", report_path)
        logger.info("========== PIPELINE FINISHED ==========")

    if report["status"] != "SUCCESS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
