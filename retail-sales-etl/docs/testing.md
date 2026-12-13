# Retail Sales ETL â€” Testing Strategy

## 1. Overview

The Retail Sales ETL project uses pytest for unit testing and pytest-cov for measuring code coverage.

The testing strategy focuses on validating core data processing logic, including:

- SHA-256 checksum calculation.
- Data quality validation.
- Sales data transformation.

The project also contains a shared pytest fixture for creating temporary DuckDB database connections. Full DuckDB integration testing has not yet been implemented.

## 2. Testing Technology Stack

| Tool | Purpose |
|---|---|
| pytest | Unit testing framework |
| pytest-cov | Code coverage measurement |
| DuckDB | Temporary database testing fixture |
| Pandas | DataFrame validation and transformation tests |

Verified versions:

- pytest: 9.2.0
- pytest-cov: 7.1.0

## 3. Test Project Structure

```text
tests/
â”œâ”€â”€ conftest.py
â”œâ”€â”€ unit/
â”‚   â”œâ”€â”€ test_checksum.py
â”‚   â”œâ”€â”€ test_validation.py
â”‚   â””â”€â”€ test_transformation.py
â””â”€â”€ integration/
```

### Shared Fixtures

File:

`tests/conftest.py`

The shared fixture defines a temporary DuckDB database connection using pytest's `tmp_path` fixture.

Fixture:

`temp_db`

The fixture creates a temporary database named:

`test_retail.duckdb`

This provides infrastructure for future database integration tests.

## 4. Unit Testing

### 4.1 Checksum Tests

File:

`tests/unit/test_checksum.py`

The checksum tests verify:

- Identical files produce identical SHA-256 checksums.
- Modified file contents produce different checksums.
- SHA-256 checksums have the expected hexadecimal length.

### 4.2 Validation Tests

File:

`tests/unit/test_validation.py`

The validation tests cover:

- Valid records.
- Missing customer IDs.
- Missing product names.
- Invalid order dates.
- Negative quantities.
- Discounts exceeding gross sales.
- Duplicate order IDs.
- `keep_first` duplicate strategy.
- `keep_last` duplicate strategy.
- `quarantine_all` duplicate strategy.
- `allow` duplicate strategy.
- Empty DataFrames.
- Missing required columns.
- Unsupported duplicate strategies.
- Preservation of the input DataFrame.
- Multiple validation errors.
- Configurable null customer ID behavior.

Measured module coverage:

**100%**

### 4.3 Transformation Tests

File:

`tests/unit/test_transformation.py`

The transformation tests cover:

- Successful transformation.
- Gross sales calculation.
- Discount percentage calculation.
- Nullable integer quantity conversion.
- Fractional quantity handling.
- Text-column trimming.
- Column-name standardization.
- Duplicate standardized column names.
- Empty input.
- Missing required columns.
- Invalid order dates.
- Invalid numeric values.
- Missing required text values.
- Discounts exceeding gross sales.
- Duplicate order IDs.
- Zero gross sales.
- Exclusion of validation metadata.
- Preservation of the original DataFrame.
- Expected output column ordering.

Measured module coverage:

**100%**

## 5. Executing Tests

Run all discovered tests:

```powershell
uv run pytest
```

Run tests with detailed coverage:

```powershell
uv run pytest --cov=src/retail_etl --cov-report=term-missing
```

Run an individual test module:

```powershell
uv run pytest tests/unit/test_checksum.py
```

```powershell
uv run pytest tests/unit/test_validation.py
```

```powershell
uv run pytest tests/unit/test_transformation.py
```

## 6. Latest Test Execution Results

The latest verified test execution produced:

| Metric | Result |
|---|---:|
| Tests collected | 41 |
| Tests passed | 41 |
| Tests failed | 0 |
| Execution duration | 2.09 seconds |
| Overall code coverage | 37% |

### Module Coverage

| Module | Coverage |
|---|---:|
| Data validation | 100% |
| Sales transformation | 100% |
| Incremental loader | 15% |
| Pipeline monitor | 36% |
| Logging configuration | 20% |
| CSV ingestion | 0% |
| Data generation | 0% |

The latest coverage report measured 363 statements, with 136 covered and 227 not covered.

## 7. Integration Testing Status

Integration testing was intentionally deferred during the initial project development.

Although the shared `temp_db` fixture is available, dedicated integration test cases have not been implemented.

The following scenarios remain to be tested:

- CSV ingestion integration.
- Parquet generation and read-back validation.
- DuckDB full-load integration.
- Incremental loading with new records.
- Incremental loading with changed records.
- File registry integration.
- Transaction commit and rollback behavior.
- Pipeline monitoring integration.
- End-to-end pipeline execution.

These scenarios should be covered before treating the pipeline as production-ready.

## 8. Testing Limitations

Current testing limitations include:

- Limited test coverage in ingestion and incremental loading.
- No dedicated integration test suite.
- No automated end-to-end pipeline tests.
- Failure and rollback paths are not fully tested.
- No automated performance regression tests.

The current 37% overall coverage should not be interpreted as complete pipeline validation.

## 9. Future Testing Enhancements

Potential improvements include:

- CSV ingestion unit tests.
- DuckDB integration tests using temporary databases.
- Incremental loader test scenarios.
- Transaction rollback tests.
- Orchestration failure tests.
- End-to-end pipeline testing.
- Performance and scalability testing.
- Continuous integration using GitHub Actions.
- Coverage thresholds for critical modules.

---

**Project:** Retail Sales ETL
**Testing framework:** pytest
**Coverage tool:** pytest-cov
**Unit tests passed:** 41
**Overall measured coverage:** 37%
**Integration testing:** Deferred
