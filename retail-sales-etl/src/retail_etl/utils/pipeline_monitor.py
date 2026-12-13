import uuid
from datetime import UTC, datetime


def create_pipeline_monitor_table(connection):
    """Create the pipeline execution history table."""

    connection.execute("""
        CREATE TABLE IF NOT EXISTS etl_pipeline_runs (
            run_id VARCHAR PRIMARY KEY,
            pipeline_name VARCHAR NOT NULL,
            start_time TIMESTAMP NOT NULL,
            end_time TIMESTAMP,
            status VARCHAR NOT NULL,
            files_discovered BIGINT DEFAULT 0,
            files_processed BIGINT DEFAULT 0,
            files_skipped BIGINT DEFAULT 0,
            final_record_count BIGINT,
            duration_seconds DOUBLE,
            error_message VARCHAR
        )
    """)


def start_pipeline_run(connection, pipeline_name):
    """Register a new pipeline execution."""

    run_id = str(uuid.uuid4())
    start_time = datetime.now(UTC).replace(tzinfo=None)

    connection.execute(
        """
        INSERT INTO etl_pipeline_runs (
            run_id,
            pipeline_name,
            start_time,
            status
        )
        VALUES (?, ?, ?, ?)
    """,
        [
            run_id,
            pipeline_name,
            start_time,
            "RUNNING",
        ],
    )

    return run_id, start_time


def finish_pipeline_run(
    connection,
    run_id,
    start_time,
    status,
    files_discovered=0,
    files_processed=0,
    files_skipped=0,
    final_record_count=None,
    error_message=None,
):
    """Update pipeline execution status and duration."""

    end_time = datetime.now(UTC).replace(tzinfo=None)

    duration_seconds = (end_time - start_time).total_seconds()

    connection.execute(
        """
        UPDATE etl_pipeline_runs
        SET
            end_time = ?,
            status = ?,
            files_discovered = ?,
            files_processed = ?,
            files_skipped = ?,
            final_record_count = ?,
            duration_seconds = ?,
            error_message = ?
        WHERE run_id = ?
    """,
        [
            end_time,
            status,
            files_discovered,
            files_processed,
            files_skipped,
            final_record_count,
            duration_seconds,
            error_message,
            run_id,
        ],
    )

    return duration_seconds
