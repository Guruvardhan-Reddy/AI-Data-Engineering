# Retail Sales ETL Pipeline

A modular Python-based retail sales ETL pipeline demonstrating an end-to-end data engineering workflow. The project ingests retail sales CSV data, validates data quality, transforms records, generates partitioned Parquet files, loads data incrementally into DuckDB, and produces analytical outputs.

It also includes logging, monitoring, automated unit testing, and sequential pipeline orchestration.

## 1. Project Overview

This project demonstrates practical data engineering concepts using Python, Pandas, PyArrow, Parquet, and DuckDB.

### Key capabilities

- CSV ingestion and source-file preservation.
- SHA-256 file checksums.
- Configurable data quality validation.
- Invalid-record quarantine.
- Data cleaning and transformation.
- Derived sales metrics.
- Monthly partitioned Parquet generation.
- DuckDB analytical storage.
- File-hash-based incremental loading.
- Transaction-based individual file processing.
- Pipeline logging and execution monitoring.
- Sequential orchestration with fail-fast behaviour.
- Analytical CSV exports.
- Unit testing and code quality checks.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | ETL development |
| Pandas | Data ingestion and transformation |
| PyArrow | Parquet generation |
| DuckDB | Analytical database |
| PyYAML | Configuration management |
| pytest | Unit testing |
| pytest-cov | Test coverage |
| Ruff | Code quality and linting |
| uv | Python project and dependency management |

## 3. Pipeline Architecture

The orchestrated pipeline executes six stages sequentially:

1. CSV ingestion
2. Data validation
3. Data transformation
4. Parquet generation
5. Incremental DuckDB loading
6. Analytical exports

### Architecture flow

```text
Source CSV
    |
    v
CSV Ingestion
    |
    v
Data Validation
    |
    +---- Invalid Records ---> Quarantine
    |
    v
Data Transformation
    |
    v
Partitioned Parquet
    |
    v
Incremental DuckDB Loading
    |
    v
Analytical Queries
    |
    v
CSV Analytics Exports
```

The pipeline is orchestrated through:

```powershell
uv run python .\scripts\run_pipeline.py
```

The initial DuckDB full load must be completed before running the incremental pipeline.

## 4. Project Structure

```text
retail-sales-etl/
|
+-- config/
|   +-- config.yaml
|
+-- data/
|   +-- landing/
|   +-- raw/
|   +-- processed/
|   +-- curated/
|   +-- quarantine/
|
+-- docs/
|   +-- architecture.md
|   +-- data_quality.md
|   +-- environment_setup.md
|   +-- incremental_loading.md
|   +-- testing.md
|   +-- transformation_logic.md
|
+-- logs/
|
+-- scripts/
|   +-- run_ingestion.py
|   +-- run_validation.py
|   +-- run_transformation.py
|   +-- run_parquet_generation.py
|   +-- run_duckdb_load.py
|   +-- run_incremental_load.py
|   +-- run_duckdb_analytics.py
|   +-- run_pipeline.py
|
+-- src/
|   +-- retail_etl/
|   |   +-- ingestion/
|   |   +-- validation/
|   |   +-- transformation/
|   |   +-- loading/
|   |   +-- utils/
|   |   +-- orchestration/
|   |
|   +-- retail_sales_etl/
|       +-- __init__.py
|
+-- sql/
|
+-- tests/
|   +-- unit/
|   +-- integration/
|   +-- conftest.py
|
+-- warehouse/
|
+-- .gitignore
+-- pyproject.toml
+-- pytest.ini
+-- uv.lock
```

Generated data, logs, local database files, virtual environments, and build artifacts are excluded from version control through `.gitignore`.

## 5. Dataset and Data Quality

The synthetic retail sales dataset contains 10,000 records and 11 source columns.

### Source columns

- order_id
- order_date
- customer_id
- product_id
- product_name
- category
- quantity
- unit_price
- discount
- region
- store_id

### Validation results

| Metric | Records |
|---|---:|
| Total source records | 10,000 |
| Valid records | 9,880 |
| Quarantined records | 120 |

Six categories of data quality defects were deliberately introduced to exercise the validation framework.

The validation process identifies invalid records and separates them into quarantine storage.

## 6. Transformation Results

The transformation stage processes 9,880 valid records.

| Metric | Value |
|---|---:|
| Gross sales | 433,036,100.00 |
| Total discount | 32,544,179.36 |
| Net sales | 400,491,920.64 |

The transformation process standardizes source fields, applies data type conversions, calculates derived sales metrics, and performs additional validation.

Refer to [Transformation Logic](docs/transformation_logic.md) for details.

## 7. Storage and Analytics

### Parquet

- Generates 12 monthly Parquet partitions.
- Uses order year and order month as partition columns.
- Reads generated Parquet data back for validation.
- Measures CSV versus Parquet storage size.

The recorded test achieved a 56.45% reduction in file size compared with the source CSV.

### DuckDB

The analytical database contains the `fact_sales` table and ETL processing metadata.

Analytical queries cover:

- Sales by region.
- Monthly sales.
- Top 10 products.
- Category performance.
- Top 10 customers.
- Discount analysis.

Analytical results are exported to:

```text
data/processed/duckdb_analytics/
```

## 8. Incremental Processing

The incremental loading component maintains a SHA-256 file registry named `etl_file_registry`.

Its responsibilities include:

- Identifying previously processed files.
- Skipping files with already-registered hashes.
- Processing newly discovered or changed files.
- Updating existing records and inserting new records based on `order_id`.
- Using DuckDB transactions for individual file loads.
- Recording processing metadata.

### Observed execution

| Execution | Files processed | Files skipped | Final fact records |
|---|---:|---:|---:|
| Initial incremental run | 12 | 0 | 9,880 |
| Repeat run | 0 | 12 | 9,880 |

**Current limitations:**

- File-level idempotency has been verified through repeated processing of identical file hashes.
- End-to-end idempotency across newly generated timestamped Parquet files has not been fully verified.
- The current implementation assumes `order_id` is the business key.
- The loader selects the latest curated run directory rather than scanning all historical run directories.

Refer to [Incremental Loading](docs/incremental_loading.md).

## 9. Logging, Monitoring and Orchestration

The project implements logging and pipeline execution monitoring.

### Logging

- Console logging.
- Rotating file logging.
- Log file: `logs/retail_etl.log`.
- Maximum file size: 5 MB.
- Five backup files.

### Monitoring

The `etl_pipeline_runs` table stores pipeline execution metadata, including:

- Run ID.
- Pipeline name.
- Execution status.
- Start and end timestamps.
- File processing counts.
- Final record count.
- Execution duration.
- Error details.

### Orchestration

The orchestration module executes six ETL stages sequentially and provides:

- Preflight checks.
- Stage execution tracking.
- Execution durations.
- Fail-fast behaviour.
- Orchestration logs.
- JSON execution reports.

Execution reports are generated under:

```text
logs/pipeline_run_<run_id>.json
```

A successful orchestration execution was observed with all six stages completing successfully in approximately 4.65 seconds.

## 10. Environment Setup

### Prerequisites

- Windows 11 or another supported Python environment.
- Python 3.12.
- uv package manager.
- Git.
- Visual Studio Code (recommended).

### Install project dependencies

From the project root:

```powershell
uv sync
```

Activate the virtual environment in PowerShell if desired:

```powershell
.\.venv\Scripts\Activate.ps1
```

Alternatively, use `uv run` to execute commands without manually activating the environment.

Refer to [Environment Setup](docs/environment_setup.md) for the detailed setup instructions and troubleshooting.

## 11. Running the Pipeline

Ensure the source CSV is available at:

```text
data/landing/sales_transactions.csv
```

### Step 1: Initialize the DuckDB database

Run the initial full load:

```powershell
uv run python .\scripts\run_duckdb_load.py
```

### Step 2: Execute the orchestrated pipeline

```powershell
uv run python .\scripts\run_pipeline.py
```

### Step 3: Run analytical exports independently

```powershell
uv run python .\scripts\run_duckdb_analytics.py
```

Inspect the `logs/` directory for execution logs and JSON reports.

## 12. Testing and Code Quality

The project includes unit tests for checksum handling, data validation, and transformation logic.

### Latest test results

| Metric | Result |
|---|---:|
| Total unit tests | 41 |
| Passed | 41 |
| Failed | 0 |
| Overall code coverage | 37% |
| Data validator module coverage | 100% |
| Sales transformer module coverage | 100% |

Run the test suite:

```powershell
uv run pytest
```

Run tests with coverage:

```powershell
uv run pytest --cov=src/retail_etl --cov-report=term-missing
```

Run Ruff lint checks:

```powershell
uv run ruff check .
```

Check formatting:

```powershell
uv run ruff format --check .
```

Compile Python source files:

```powershell
uv run python -m compileall -q src scripts
```

**Testing limitations:**

- Unit tests are implemented and passing.
- Integration testing was intentionally skipped.
- Overall coverage is 37%; not all modules have been covered by unit tests.
- Failure and rollback scenarios require additional testing.

Refer to [Testing](docs/testing.md).

## 13. Known Limitations and Future Enhancements

### Known limitations

- End-to-end idempotency has not been independently verified.
- Failure and rollback scenarios need additional testing.
- Incremental loading currently assumes `order_id` is the business key.
- Integration tests have not been implemented.
- The pipeline currently uses local file storage and a local DuckDB database.

### Future enhancements

- Integration and end-to-end testing.
- Stronger end-to-end idempotency.
- Retry policies for transient failures.
- Schema evolution handling.
- Cloud object storage integration.
- Microsoft Fabric Lakehouse and Warehouse integration.
- Fabric Data Factory or Fabric Pipeline orchestration.
- CI/CD automation using GitHub Actions.
- Data quality and pipeline observability dashboards.

## 14. Project Status

The project follows a 12-milestone development roadmap.

| # | Milestone | Status |
|---:|---|---|
| 1 | Environment and project setup | Complete |
| 2 | Generate retail sales dataset | Complete |
| 3 | CSV ingestion framework | Complete |
| 4 | Data quality and validation framework | Complete |
| 5 | Data cleaning and transformation | Complete |
| 6 | Parquet generation and storage | Complete |
| 7 | DuckDB loading and analytical queries | Complete |
| 8 | Incremental processing and idempotency | Implemented with limitations |
| 9 | Logging, error handling and monitoring | Implemented; failure paths need further testing |
| 10 | Unit and integration testing | Partially complete |
| 11 | Pipeline orchestration | Complete |
| 12 | Documentation and GitHub readiness | In progress |

## 15. Documentation

Detailed technical documentation is available in the `docs/` directory:

- [Architecture](docs/architecture.md)
- [Data Quality](docs/data_quality.md)
- [Environment Setup](docs/environment_setup.md)
- [Incremental Loading](docs/incremental_loading.md)
- [Testing](docs/testing.md)
- [Transformation Logic](docs/transformation_logic.md)

---

**Project:** Retail Sales ETL Pipeline
**Primary language:** Python
**Analytical database:** DuckDB
**Storage format:** Parquet
**Dependency management:** uv
