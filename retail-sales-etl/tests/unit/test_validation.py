import pandas as pd
import pytest

from retail_etl.validation.data_validator import (
    ValidationError,
    validate_dataframe,
)


@pytest.fixture
def quality_config():
    return {
        "required_columns": [
            "order_id",
            "order_date",
            "customer_id",
            "product_name",
            "quantity",
            "unit_price",
            "discount",
        ],
        "allow_null_customer_id": False,
        "allow_null_product_name": False,
        "allow_invalid_order_date": False,
        "allow_negative_sales": False,
        "discount_must_not_exceed_gross": True,
        "duplicate_strategy": "keep_first",
    }


@pytest.fixture
def valid_dataframe():
    return pd.DataFrame(
        {
            "order_id": ["ORD001", "ORD002", "ORD003"],
            "order_date": [
                "2026-01-01",
                "2026-01-02",
                "2026-01-03",
            ],
            "customer_id": ["C001", "C002", "C003"],
            "product_name": ["Laptop", "Mobile", "Tablet"],
            "quantity": [2, 1, 3],
            "unit_price": [50000, 20000, 15000],
            "discount": [5000, 1000, 2000],
        }
    )


def test_all_valid_records_pass(valid_dataframe, quality_config):
    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    assert len(valid_df) == 3
    assert len(quarantine_df) == 0
    assert summary["total_records"] == 3
    assert summary["valid_records"] == 3
    assert summary["quarantined_records"] == 0
    assert summary["status"] == "SUCCESS"


def test_missing_customer_id_is_quarantined(valid_dataframe, quality_config):
    valid_dataframe.loc[0, "customer_id"] = None

    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    assert len(valid_df) == 2
    assert len(quarantine_df) == 1
    assert "MISSING_CUSTOMER_ID" in quarantine_df.iloc[0]["validation_errors"]
    assert summary["validation_error_counts"]["MISSING_CUSTOMER_ID"] == 1


def test_missing_product_name_is_quarantined(valid_dataframe, quality_config):
    valid_dataframe.loc[0, "product_name"] = ""

    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    assert len(valid_df) == 2
    assert len(quarantine_df) == 1
    assert "MISSING_PRODUCT_NAME" in quarantine_df.iloc[0]["validation_errors"]


def test_invalid_order_date_is_quarantined(valid_dataframe, quality_config):
    valid_dataframe.loc[0, "order_date"] = "invalid-date"

    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    assert len(valid_df) == 2
    assert len(quarantine_df) == 1
    assert "INVALID_ORDER_DATE" in quarantine_df.iloc[0]["validation_errors"]


def test_negative_quantity_is_quarantined(valid_dataframe, quality_config):
    valid_dataframe.loc[0, "quantity"] = -2

    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    assert len(valid_df) == 2
    assert len(quarantine_df) == 1
    assert "NEGATIVE_SALES_VALUE" in quarantine_df.iloc[0]["validation_errors"]


def test_discount_exceeding_gross_is_quarantined(valid_dataframe, quality_config):
    # Gross amount = 2 * 50,000 = 100,000
    valid_dataframe.loc[0, "discount"] = 110000

    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    assert len(valid_df) == 2
    assert len(quarantine_df) == 1
    assert "DISCOUNT_EXCEEDS_GROSS_AMOUNT" in quarantine_df.iloc[0]["validation_errors"]


def test_duplicate_order_id_keep_first(valid_dataframe, quality_config):
    valid_dataframe.loc[1, "order_id"] = "ORD001"

    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    assert len(valid_df) == 2
    assert len(quarantine_df) == 1
    assert "DUPLICATE_ORDER_ID" in quarantine_df.iloc[0]["validation_errors"]


@pytest.mark.parametrize(
    "strategy, expected_valid, expected_quarantined",
    [
        ("keep_first", 2, 1),
        ("keep_last", 2, 1),
        ("quarantine_all", 1, 2),
        ("allow", 3, 0),
    ],
)
def test_duplicate_strategies(
    valid_dataframe,
    quality_config,
    strategy,
    expected_valid,
    expected_quarantined,
):
    valid_dataframe.loc[1, "order_id"] = "ORD001"
    quality_config["duplicate_strategy"] = strategy

    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    assert len(valid_df) == expected_valid
    assert len(quarantine_df) == expected_quarantined


def test_empty_dataframe_raises_error(quality_config):
    empty_df = pd.DataFrame()

    with pytest.raises(
        ValidationError,
        match="Input dataset is empty",
    ):
        validate_dataframe(empty_df, quality_config)


def test_missing_required_column_raises_error(valid_dataframe, quality_config):
    valid_dataframe = valid_dataframe.drop(columns=["customer_id"])

    with pytest.raises(
        ValidationError,
        match="Missing required columns",
    ):
        validate_dataframe(valid_dataframe, quality_config)


def test_invalid_duplicate_strategy_raises_error(valid_dataframe, quality_config):
    quality_config["duplicate_strategy"] = "invalid_strategy"

    with pytest.raises(
        ValidationError,
        match="Unsupported duplicate strategy",
    ):
        validate_dataframe(valid_dataframe, quality_config)


def test_input_dataframe_is_not_modified(valid_dataframe, quality_config):
    original_df = valid_dataframe.copy(deep=True)

    validate_dataframe(valid_dataframe, quality_config)

    pd.testing.assert_frame_equal(valid_dataframe, original_df)


def test_multiple_errors_are_recorded(valid_dataframe, quality_config):
    valid_dataframe.loc[0, "customer_id"] = None
    valid_dataframe.loc[0, "product_name"] = ""
    valid_dataframe.loc[0, "quantity"] = -2

    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    errors = quarantine_df.iloc[0]["validation_errors"]

    assert "MISSING_CUSTOMER_ID" in errors
    assert "MISSING_PRODUCT_NAME" in errors
    assert "NEGATIVE_SALES_VALUE" in errors
    assert len(valid_df) == 2
    assert len(quarantine_df) == 1


def test_null_customer_id_allowed(valid_dataframe, quality_config):
    valid_dataframe.loc[0, "customer_id"] = None
    quality_config["allow_null_customer_id"] = True

    valid_df, quarantine_df, summary = validate_dataframe(
        valid_dataframe,
        quality_config,
    )

    assert len(valid_df) == 3
    assert len(quarantine_df) == 0
