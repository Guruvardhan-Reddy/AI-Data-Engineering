import duckdb
import pytest


@pytest.fixture
def temp_db(tmp_path):
    """
    Create an isolated temporary DuckDB database
    for integration tests.
    """
    db_path = tmp_path / "test_retail.duckdb"

    connection = duckdb.connect(str(db_path))

    yield connection

    connection.close()
