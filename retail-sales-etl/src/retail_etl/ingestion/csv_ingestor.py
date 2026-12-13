import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd


class IngestionError(Exception):
    """Custom exception for ingestion failures."""


def calculate_file_hash(file_path: Path) -> str:
    """Calculate SHA-256 hash of a source file."""

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def ingest_csv(
    source_path: Path,
    raw_dir: Path,
    fail_on_empty_file: bool = True,
) -> tuple[pd.DataFrame, dict]:
    """
    Read a CSV file, preserve its original contents
    and capture ingestion metadata.
    """

    # 1. Check source file existence
    if not source_path.exists():
        raise IngestionError(f"Source file does not exist: {source_path}")

    if not source_path.is_file():
        raise IngestionError(f"Source path is not a file: {source_path}")

    # 2. Validate file extension
    if source_path.suffix.lower() != ".csv":
        raise IngestionError(f"Unsupported file format: {source_path.suffix}")

    # 3. Check file size
    if source_path.stat().st_size == 0:
        raise IngestionError(f"Source file is empty: {source_path.name}")

    # 4. Read CSV
    try:
        df = pd.read_csv(
            source_path,
            encoding="utf-8",
            low_memory=False,
            on_bad_lines="error",
        )

    except pd.errors.EmptyDataError as exc:
        raise IngestionError(f"CSV contains no readable data: {source_path.name}") from exc

    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise IngestionError(f"Unable to parse CSV: {source_path.name}") from exc

    # 5. Handle header-only files
    if df.empty and fail_on_empty_file:
        raise IngestionError(f"CSV has headers but no records: {source_path.name}")

    # 6. Calculate source hash
    source_hash = calculate_file_hash(source_path)

    # 7. Generate ingestion timestamp
    ingestion_timestamp = datetime.now(UTC)

    timestamp_string = ingestion_timestamp.strftime("%Y%m%dT%H%M%S%fZ")

    # 8. Create raw directory
    raw_dir.mkdir(parents=True, exist_ok=True)

    # 9. Preserve original source file
    raw_file = raw_dir / (f"{source_path.stem}_{timestamp_string}.csv")

    shutil.copy2(source_path, raw_file)

    # 10. Capture metadata
    metadata = {
        "source_file": source_path.name,
        "raw_file": raw_file.name,
        "source_hash_sha256": source_hash,
        "ingestion_timestamp": ingestion_timestamp.isoformat(),
        "file_size_bytes": source_path.stat().st_size,
        "record_count": len(df),
        "column_count": len(df.columns),
        "columns": df.columns.tolist(),
        "status": "SUCCESS",
    }

    # 11. Save metadata as JSON
    metadata_file = raw_dir / (f"{source_path.stem}_{timestamp_string}_metadata.json")

    with metadata_file.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=4)

    return df, metadata
