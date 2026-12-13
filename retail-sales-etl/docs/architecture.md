# Retail Sales ETL â€” System Architecture

## 1. Overview

The Retail Sales ETL project is a modular Python-based data engineering pipeline that processes retail transaction data from CSV files into partitioned Parquet storage and DuckDB analytical tables.

The pipeline follows a sequential execution model consisting of six stages:

1. CSV ingestion
2. Data validation
3. Data transformation
4. Parquet generation
5. Incremental DuckDB loading
6. Analytics exports

The orchestration module coordinates these stages, performs preflight checks, captures execution metrics, and generates a JSON report for every pipeline run.

## 2. Architecture Diagram

```text
                 Retail Sales CSV
                  data/landing/
                        |
                        v
                1. CSV Ingestion
                        |
                        v
                 Raw CSV Storage
                    data/raw/
                        |
                        v
                2. Data Validation
                   /          \
                  v            v
            Valid Records   Quarantine
                  |        data/quarantine/
                  v
             3. Transformation
                  |
                  v
           Processed Sales Data
                  |
                  v
           4. Parquet Generation
                  |
                  v
          Partitioned Parquet Files
              data/processed/
                  |
                  v
        5. Incremental DuckDB Loading
                  |
             +----+-----+
             |          |
             v          v
         fact_sales  etl_file_registry
             |
             v
          6. Analytics Exports
             |
             v
      data/processed/duckdb_analytics/
```

## 3. Main Components

### 3.1 Configuration

Location: `config/config.yaml`

The configuration file provides pipeline settings and paths used by the application.

The orchestration module loads this configuration using PyYAML and validates that the loaded configuration is a dictionary.

### 3.2 Ingestion

Location: `src/retail_etl/ingestion/`

Responsibilities:

- Read the source retail sales CSV.
- Preserve source data in the raw storage layer.
- Generate SHA-256 checksums for source files.
- Prepare data for downstream validation.

### 3.3 Validation

Location: `src/retail_etl/validation/`

Responsibilities:

- Check required fields.
- Identify missing and invalid values.
- Validate dates and numeric fields.
- Detect duplicate order IDs.
- Separate valid records from rejected records.
- Record validation errors for quarantined records.

### 3.4 Transformation

Location: `src/retail_etl/transformation/`

Responsibilities:

- Standardize column names.
- Trim text fields.
- Convert dates and numeric columns.
- Calculate gross sales, discount percentage, and net sales.
- Validate transformed records.

### 3.5 Parquet Generation

Responsibilities:

- Convert transformed records into Parquet format.
- Partition data by order year and month.
- Store generated files in processed storage.
- Read generated Parquet data back for verification.
- Measure CSV and Parquet storage sizes.

### 3.6 DuckDB Loading

Location: `src/retail_etl/loading/`

The loading layer supports initial full loading and incremental processing.

Main database objects:

- `fact_sales`: analytical sales fact table.
- `etl_file_registry`: SHA-256 file processing registry.
- `etl_pipeline_runs`: ETL execution monitoring metadata.

Incremental loading uses file checksums to identify previously processed files and DuckDB transactions for individual file processing.

### 3.7 Analytics

The analytics stage executes DuckDB analytical queries and exports the resulting datasets as CSV files.

Supported analytical areas include:

- Sales by region.
- Monthly sales.
- Product performance.
- Category performance.
- Customer performance.
- Discount analysis.

## 4. Orchestration Architecture

Implementation: `src/retail_etl/orchestration/pipeline.py`

The orchestrator coordinates six scripts sequentially using Python subprocess execution.

### 4.1 Preflight Checks

Before starting the stages, the orchestrator verifies:

- The landing CSV exists.
- The DuckDB database exists.
- The `fact_sales` table exists.
- The `fact_sales` table contains records.

The initial DuckDB full load must therefore be completed before the first orchestrated execution.

### 4.2 Stage Execution

Each stage is executed using:

- `subprocess.run()`
- `sys.executable`
- `check=True`

Using the current Python interpreter helps ensure that the scripts execute within the configured project environment.

### 4.3 Fail-Fast Behavior

Stages execute sequentially.

If a stage exits unsuccessfully:

- Its status is recorded as `FAILED`.
- The error and execution duration are logged.
- Subsequent stages are not executed.
- The overall pipeline status becomes `FAILED`.

Preflight or orchestration exceptions are also recorded as pipeline failures.

### 4.4 Execution Reporting

Every pipeline execution receives a unique UTC-based run ID.

The orchestrator records:

- Pipeline name.
- Run ID.
- Start timestamp.
- Completion timestamp.
- Overall status.
- Stage names.
- Script names.
- Stage execution durations.
- Stage errors, where applicable.

JSON reports are written to:

`logs/pipeline_run_<run_id>.json`

The orchestration log is written to:

`logs/orchestration.log`

## 5. Monitoring and Logging

The project uses two related mechanisms:

**Orchestration monitoring**

- Console logging.
- File logging.
- Stage execution status.
- Stage execution duration.
- JSON pipeline execution reports.

**DuckDB ETL monitoring**

- Pipeline run metadata.
- Processing counts.
- Execution status.
- Start and end timestamps.
- Duration and error information.

These mechanisms provide visibility into both pipeline orchestration and incremental loading.

## 6. Execution Flow

The initial database setup is performed once:

```powershell
uv run python .\scripts\run_duckdb_load.py
```

Run the complete orchestrated pipeline:

```powershell
uv run python .\scripts\run_pipeline.py
```

The orchestrator performs preflight checks and then executes the six stages in sequence.

## 7. Current Architecture Limitations

- The pipeline uses local file storage and a local DuckDB database.
- Stage execution is sequential rather than parallel.
- Integration testing has not been completed.
- Failure and rollback scenarios require additional testing.
- File-level idempotency has been implemented, but end-to-end idempotency across newly generated Parquet files has not been fully verified.
- Incremental record matching assumes `order_id` is the business key.

## 8. Future Architecture Enhancements

Potential extensions include:

- Microsoft Fabric Lakehouse integration.
- Fabric Warehouse analytical serving.
- Fabric Data Factory or Fabric Pipeline orchestration.
- Cloud object storage.
- Automated CI/CD with GitHub Actions.
- Expanded integration and end-to-end testing.
- Centralized observability and data quality monitoring.

---

**Project:** Retail Sales ETL
**Architecture style:** Modular, sequential ETL
**Orchestration:** Python subprocess execution
**Analytical database:** DuckDB
**Storage format:** Parquet
