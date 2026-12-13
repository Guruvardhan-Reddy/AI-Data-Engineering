# Retail Sales ETL â€” Environment Setup Guide

## 1. Overview

This document explains how to configure the local development environment for the Retail Sales ETL project using Python, uv and Visual Studio Code.

The project is developed and executed on Windows 11 using Python 3.12 and a project-specific virtual environment.

## 2. Development Environment

### Verified environment versions

| Component | Version |
|---|---|
| Operating System | Windows 11 |
| Python | 3.12.16 |
| uv | 0.13.13 |
| DuckDB | 2.0.1 |
| Pandas | 3.1.2 |
| PyArrow | 26.0.1 |
| PyYAML | 6.0.4 |
| python-dotenv | 1.2.4 |
| pytest | 9.2.0 |
| pytest-cov | 7.1.0 |
| Ruff | 0.17.6 |
| pytest-cov | 7.1.0 |

### Project location

```text
C:\Users\Hanik\Projects\AI-Data-Engineering\retail-sales-etl
```

## 3. Prerequisites

Install the following software:

- Python 3.12
- Visual Studio Code
- uv package manager
- Git

Verify the installations:

```powershell
python --version
uv --version
git --version
```

## 4. Open the Project in VS Code

Navigate to the project directory:

```powershell
cd C:\Users\Hanik\Projects\AI-Data-Engineering\retail-sales-etl
```

Open the current directory in VS Code:

```powershell
code .
```

Recommended VS Code extensions:

- Python
- Pylance
- Ruff
- Jupyter (optional)

## 5. Python Environment Setup

The project uses uv for dependency and virtual environment management.

### 5.1 Synchronize dependencies

From the project root:

```powershell
uv sync
```

This synchronizes the environment using the project configuration and lock file.

### 5.2 Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

The PowerShell prompt should display:

```text
(retail-sales-etl)
```

### 5.3 Verify Python

```powershell
python --version
```

Expected:

```text
Python 3.12.16
```

### 5.4 Verify installed packages

```powershell
uv pip list
```

Important packages include:

- duckdb
- pandas
- pyarrow
- python-dotenv
- pyyaml
- pytest
- pytest-cov
- ruff

## 6. Dependency Management

The project uses `pyproject.toml` to define dependencies.

Production dependencies include:

- duckdb
- pandas
- pyarrow
- python-dotenv
- pyyaml

Development dependencies include:

- pytest
- pytest-cov
- ruff

The `uv.lock` file records resolved dependency versions.

Useful commands:

```powershell
uv sync
```

Synchronize the environment.

```powershell
uv add pandas
```

Add a production dependency.

```powershell
uv add --dev pytest
```

Add a development dependency.

```powershell
uv lock
```

Regenerate the dependency lock file when required.

## 7. Project Configuration

Main configuration file:

```text
config/config.yaml
```

The configuration file maintains application settings and project paths.

The orchestration module loads it using PyYAML.

The project uses relative paths resolved against the project root.

## 8. Running the Project

### Initial DuckDB database setup

The initial full load must be completed before running the orchestrated pipeline.

```powershell
uv run python .\scripts\run_duckdb_load.py
```

### Execute the complete pipeline

```powershell
uv run python .\scripts\run_pipeline.py
```

### Execute individual stages

```powershell
uv run python .\scripts\run_ingestion.py
uv run python .\scripts\run_validation.py
uv run python .\scripts\run_transformation.py
uv run python .\scripts\run_parquet_generation.py
uv run python .\scripts\run_incremental_load.py
uv run python .\scripts\run_duckdb_analytics.py
```

## 9. Code Quality and Testing

### Ruff linting

```powershell
uv run ruff check .
```

### Ruff formatting

```powershell
uv run ruff format .
```

Verify formatting:

```powershell
uv run ruff format --check .
```

### Unit tests

```powershell
uv run pytest
```

### Unit tests with coverage

```powershell
uv run pytest --cov=src/retail_etl --cov-report=term-missing
```

The latest verified test run contains 41 passing unit tests and 37% overall measured coverage.

## 10. Common Environment Issues and Solutions

### Issue 1: Python virtual environment is not activated

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Alternatively, execute commands through:

```powershell
uv run python --version
```

### Issue 2: PowerShell script execution is restricted

If PowerShell blocks virtual environment activation, inspect the execution policy:

```powershell
Get-ExecutionPolicy -List
```

For a suitable user-level development configuration, use:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Review your organization's security policies before changing execution settings.

### Issue 3: Dependencies are missing

Run:

```powershell
uv sync
```

### Issue 4: Configuration file not found

Verify that the following file exists:

```text
config/config.yaml
```

Run commands from the project root.

### Issue 5: Landing CSV not found

Verify the source file:

```text
data/landing/sales_transactions.csv
```

### Issue 6: DuckDB database not initialized

Run the initial full load:

```powershell
uv run python .\scripts\run_duckdb_load.py
```

Then execute the orchestrated pipeline.

### Issue 7: Tests are not discovered

Verify that `pytest.ini` exists in the project root and contains the expected test discovery configuration.

Run:

```powershell
uv run pytest --collect-only
```

## 11. Recommended Development Practices

- Use the project virtual environment for all development.
- Manage dependencies through uv.
- Keep `pyproject.toml` and `uv.lock` synchronized.
- Store environment-specific settings outside source code where appropriate.
- Do not commit `.venv`, local DuckDB databases, generated logs or temporary files.
- Run Ruff before committing changes.
- Execute unit tests after modifying transformation or validation logic.
- Keep configuration and source code separate.
- Use Git for version control.

## 12. Environment Verification Summary

The environment was verified using:

```powershell
uv --version
python --version
uv pip list
```

The project successfully synchronized dependencies, imported its packages, built distribution artifacts and executed its unit test suite.

---

**Project:** Retail Sales ETL
**Python:** 3.12.16
**Dependency Manager:** uv 0.13.13
**Development Environment:** Windows 11 and Visual Studio Code
