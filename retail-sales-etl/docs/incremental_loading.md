# Retail Sales ETL â€” Incremental Loading

## 1. Overview

The incremental loading component processes partitioned Parquet files and loads retail sales records into DuckDB.

It uses SHA-256 checksums to identify previously processed files and avoid processing identical file contents again.

The loader supports:

- File-level duplicate detection.
- Incremental record insertion.
- Existing record replacement.
- Incoming record deduplication.
- Transactional file processing.
- Pipeline execution monitoring.

Implementation:

`src/retail_etl/loading/incremental_loader.py`

Main functions:

- `calculate_sha256(file_path)`
- `create_control_table(connection)`
- `process_file(connection, file_path, logger)`
- `main()`

## 2. Architecture

```text
       Curated Parquet Storage
                 |
                 v
        Discover Latest Run
                 |
                 v
        Calculate SHA-256
                 |
                 v
       Check File Registry
                 |
           +-----+-----+
           |           |
       Already      New File
      Processed         |
           |            v
           |      Read Parquet
           |            |
           |            v
           |      Deduplicate
           |       order_id
           |            |
           |            v
           |     Compare Target
           |            |
           |            v
           |     Delete Matching
           |       Target Rows
           |            |
           |            v
           |      Insert Records
           |            |
           |            v
           |     Register File
           |            |
           |            v
           |       COMMIT
           |            |
           +-----+-----+
                 |
                 v
          Final Metrics
                 |
                 v
          DuckDB Monitoring
```

## 3. File Discovery

The incremental loader reads its configuration from:

`config/config.yaml`

It discovers directories matching:

`run_*`

The loader considers directories containing Parquet files and selects the latest directory based on filesystem modification time.

All Parquet files within the selected run directory are processed in sorted path order.

The database location is obtained from the configuration, with an optional environment variable override:

`RETAIL_ETL_DB_PATH`

This allows the DuckDB database location to be changed without modifying the project configuration.

## 4. SHA-256 File Checksum

The loader calculates a SHA-256 checksum for each Parquet file.

Function:

`calculate_sha256(file_path)`

The file is read in chunks of 1 MB.

The resulting hexadecimal checksum identifies the file content.

This provides a way to recognize files that have already been processed, even if they are encountered again.

## 5. File Registry

The loader creates a control table named:

`etl_file_registry`

### Registry Schema

| Column | Description |
|---|---|
| file_hash | SHA-256 checksum; primary key |
| file_path | Source Parquet file path |
| rows_read | Number of source records |
| distinct_orders | Number of records after deduplication |
| inserted_rows | Number of new order IDs |
| updated_rows | Number of existing order IDs replaced |
| processed_at | File processing timestamp |

The `file_hash` column is the primary key.

Before processing a file, the loader checks whether its checksum already exists in the registry.

If it exists, the file is skipped.

If it does not exist, the loader begins processing.

## 6. Record Deduplication

Incoming records are loaded into a temporary DuckDB table named:

`source_batch`

The loader creates another temporary table:

`deduped_batch`

Deduplication is performed using:

```sql
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY order_date DESC
) = 1
```

This retains one incoming record per `order_id`, preferring the most recent order date.

**Limitation:** When records have the same `order_id` and identical `order_date` values, the ordering does not provide a deterministic tie-breaker. A stable source timestamp or sequence field would improve this behavior.

## 7. Insert and Update Logic

The loader compares incoming distinct order IDs against the target table:

`fact_sales`

### Existing Records

If an incoming `order_id` already exists in `fact_sales`, it is counted as an updated record.

The existing target record is deleted.

The incoming deduplicated record is subsequently inserted.

### New Records

If an incoming `order_id` does not exist in `fact_sales`, it is counted as a newly inserted record.

### Processing Summary

The loader tracks:

- Rows read.
- Distinct incoming orders.
- Existing orders replaced.
- New orders inserted.

The target table is updated using delete-and-insert logic rather than an SQL `MERGE` statement.

## 8. Transaction Management

Each Parquet file is processed within an individual DuckDB transaction.

The transaction includes:

1. Reading the source Parquet file.
2. Creating the deduplicated batch.
3. Counting existing and new records.
4. Deleting matching target records.
5. Inserting incoming records.
6. Registering the processed file.

On success:

```sql
COMMIT;
```

On failure:

```sql
ROLLBACK;
```

The file registry update and target data changes occur within the same transaction.

This ensures that a successfully registered file is not separated from its corresponding committed data load.

## 9. File-Level Idempotency

The SHA-256 registry provides file-level idempotency.

When the same file content is processed again, its checksum is found in `etl_file_registry` and the file is skipped.

Previously observed test results:

### First incremental execution

| Metric | Result |
|---|---:|
| Files discovered | 12 |
| Files processed | 12 |
| Records read | 9,880 |
| Existing records replaced | 9,880 |
| New records inserted | 0 |
| Final fact_sales records | 9,880 |

### Second execution

| Metric | Result |
|---|---:|
| Files discovered | 12 |
| Files processed | 0 |
| Files skipped | 12 |
| Final fact_sales records | 9,880 |

These results demonstrate file-level checksum-based skipping for unchanged files.

## 10. Monitoring and Execution Metrics

The incremental loader integrates with the pipeline monitoring module.

Monitoring table:

`etl_pipeline_runs`

The loader records:

- Pipeline run ID.
- Pipeline name.
- Start timestamp.
- Completion timestamp.
- Execution status.
- Files discovered.
- Files processed.
- Files skipped.
- Final record count.
- Execution duration.
- Error details when applicable.

The monitoring status is updated to `SUCCESS` after successful processing.

If an exception occurs, the loader attempts to record a `FAILED` status before propagating the exception.

## 11. Current Limitations

### File-Level Versus End-to-End Idempotency

The checksum registry prevents repeated processing of identical file contents.

However, newly generated timestamped Parquet run directories may contain files with different hashes even when their logical records are unchanged.

Therefore, end-to-end idempotency across regenerated Parquet files has not been fully verified.

### Business Key Assumption

The loader assumes:

`order_id`

uniquely identifies a transaction.

If the source system stores multiple line items under one order ID, a composite business key will be required.

### Deduplication Tie-Breaking

Deduplication orders records by `order_date DESC` only.

A deterministic tie-breaker is not currently implemented.

### Run Directory Selection

Only the latest curated run directory is selected for processing. Older run directories are not automatically combined into a single processing batch.

### Testing

File checksum behavior has dedicated unit tests.

Full DuckDB integration testing, transaction rollback testing and new/changed record scenarios remain outstanding.

## 12. Future Enhancements

Potential improvements include:

- Deterministic deduplication using source timestamps or sequence numbers.
- Composite business-key support.
- End-to-end idempotency testing.
- Explicit new and changed record integration tests.
- Transaction rollback and recovery testing.
- SQL `MERGE`-based upsert implementation where appropriate.
- Schema evolution handling.
- Historical batch discovery and replay.
- Microsoft Fabric Warehouse and Lakehouse integration.

---

**Project:** Retail Sales ETL
**Incremental engine:** DuckDB
**File identification:** SHA-256
**Business key:** order_id
**Transaction model:** Per-file DuckDB transactions
**Registry:** etl_file_registry
