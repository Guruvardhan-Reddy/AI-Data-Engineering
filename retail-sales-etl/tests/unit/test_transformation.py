import pandas as pd
import pytest

from retail_etl.transformation.sales_transformer import (
    TransformationError,
    standardize_column_names,
    transform_sales_data,
)

# ---------------------------------------------------------
# 1. Test Fixtures
# ---------------------------------------------------------


@pytest.fixture
def valid_sales_dataframe():
    """Create a small valid retail sales dataset."""

    return pd.DataFrame(
        {
            "order_id": ["ORD001", "ORD002", "ORD003"],
            "order_date": [
                "2026-01-01",
                "2026-01-02",
                "2026-01-03",
            ],
            "customer_id": ["C001", "C002", "C003"],
            "product_id": ["P001", "P002", "P003"],
            "product_name": [" Laptop ", "Mobile", "Tablet"],
            "category": [
                "Electronics",
                "Electronics",
                "Electronics",
            ],
            "quantity": [2, 1, 3],
            "unit_price": [50000, 20000, 15000],
            "discount": [5000, 1000, 2000],
            "region": [" North ", "South", "East"],
            "store_id": ["S001", "S002", "S003"],
        }
    )


# ---------------------------------------------------------
# 2. Successful Transformation Tests
# ---------------------------------------------------------


def test_successful_transformation(valid_sales_dataframe):

    result = transform_sales_data(valid_sales_dataframe)

    assert len(result) == 3
    assert "gross_sales" in result.columns
    assert "net_sales" in result.columns
    assert "discount_pct" in result.columns


def test_gross_sales_calculation(valid_sales_dataframe):

    result = transform_sales_data(valid_sales_dataframe)

    assert result.loc[0, "gross_sales"] == 100000.00
    assert result.loc[1, "gross_sales"] == 20000.00
    assert result.loc[2, "gross_sales"] == 45000.00


def test_discount_percentage_calculation(valid_sales_dataframe):

    result = transform_sales_data(valid_sales_dataframe)

    assert result.loc[0, "discount_pct"] == 5.00
    assert result.loc[1, "discount_pct"] == 5.00
    assert result.loc[2, "discount_pct"] == pytest.approx(
        4.44,
        abs=0.01,
    )


# ---------------------------------------------------------
# 3. Data Type Tests
# ---------------------------------------------------------


def test_quantity_converted_to_nullable_integer(
    valid_sales_dataframe,
):

    result = transform_sales_data(valid_sales_dataframe)

    assert str(result["quantity"].dtype) == "Int64"


def test_fractional_quantity_remains_numeric(
    valid_sales_dataframe,
):

    valid_sales_dataframe["quantity"] = [1.5, 2.5, 3.5]

    result = transform_sales_data(valid_sales_dataframe)

    assert pd.api.types.is_numeric_dtype(result["quantity"].dtype)

    assert result["quantity"].tolist() == [1.5, 2.5, 3.5]


# ---------------------------------------------------------
# 4. Text Standardization Tests
# ---------------------------------------------------------


def test_text_columns_are_trimmed(valid_sales_dataframe):

    result = transform_sales_data(valid_sales_dataframe)

    assert result.loc[0, "product_name"] == "Laptop"
    assert result.loc[0, "region"] == "North"


def test_column_names_are_standardized():

    df = pd.DataFrame(
        {
            " Order ID ": [1],
            "Customer Name": ["John"],
            "PRODUCT-CATEGORY": ["Electronics"],
        }
    )

    result = standardize_column_names(df)

    assert list(result.columns) == [
        "order_id",
        "customer_name",
        "product_category",
    ]


def test_duplicate_standardized_column_names_raise_error():

    df = pd.DataFrame(
        [[1, 2]],
        columns=["Order ID", "order-id"],
    )

    with pytest.raises(
        TransformationError,
        match="Column names are duplicated",
    ):
        standardize_column_names(df)


# ---------------------------------------------------------
# 5. Input Validation and Error Handling Tests
# ---------------------------------------------------------


def test_empty_dataframe_raises_error():

    with pytest.raises(
        TransformationError,
        match="Input dataset is empty",
    ):
        transform_sales_data(pd.DataFrame())


def test_missing_required_column_raises_error(
    valid_sales_dataframe,
):

    df = valid_sales_dataframe.drop(columns=["product_id"])

    with pytest.raises(
        TransformationError,
        match="Required columns are missing",
    ):
        transform_sales_data(df)


def test_invalid_order_date_raises_error(
    valid_sales_dataframe,
):

    valid_sales_dataframe.loc[0, "order_date"] = "invalid-date"

    with pytest.raises(
        TransformationError,
        match="Invalid or missing order dates",
    ):
        transform_sales_data(valid_sales_dataframe)


@pytest.mark.parametrize(
    "column",
    ["quantity", "unit_price", "discount"],
)
def test_invalid_numeric_values_raise_error(
    valid_sales_dataframe,
    column,
):

    # Convert to object before assigning an invalid string.
    valid_sales_dataframe[column] = valid_sales_dataframe[column].astype("object")

    valid_sales_dataframe.loc[0, column] = "invalid"

    with pytest.raises(
        TransformationError,
        match=f"Invalid numeric values found in {column}",
    ):
        transform_sales_data(valid_sales_dataframe)


def test_null_required_text_value_raises_error(
    valid_sales_dataframe,
):

    valid_sales_dataframe.loc[0, "customer_id"] = "   "

    with pytest.raises(
        TransformationError,
        match="Null values found in required columns",
    ):
        transform_sales_data(valid_sales_dataframe)


# ---------------------------------------------------------
# 6. Business Rule Tests
# ---------------------------------------------------------


def test_discount_exceeding_gross_sales_raises_error(
    valid_sales_dataframe,
):

    # Gross sales = 2 * 50,000 = 100,000
    # Discount = 110,000
    valid_sales_dataframe.loc[0, "discount"] = 110000

    with pytest.raises(
        TransformationError,
        match="Discount exceeds gross sales",
    ):
        transform_sales_data(valid_sales_dataframe)


def test_duplicate_order_ids_raise_error(
    valid_sales_dataframe,
):

    valid_sales_dataframe.loc[1, "order_id"] = "ORD001"

    with pytest.raises(
        TransformationError,
        match="Duplicate order IDs",
    ):
        transform_sales_data(valid_sales_dataframe)


def test_zero_gross_sales_produces_nan_discount_percentage(
    valid_sales_dataframe,
):

    valid_sales_dataframe.loc[0, "quantity"] = 0
    valid_sales_dataframe.loc[0, "discount"] = 0

    result = transform_sales_data(valid_sales_dataframe)

    assert result.loc[0, "gross_sales"] == 0
    assert result.loc[0, "net_sales"] == 0
    assert pd.isna(result.loc[0, "discount_pct"])


# ---------------------------------------------------------
# 7. Output Quality Tests
# ---------------------------------------------------------


def test_validation_metadata_is_excluded(
    valid_sales_dataframe,
):

    valid_sales_dataframe["validation_errors"] = ""
    valid_sales_dataframe["is_valid"] = True

    result = transform_sales_data(valid_sales_dataframe)

    assert "validation_errors" not in result.columns
    assert "is_valid" not in result.columns


def test_original_dataframe_is_not_modified(
    valid_sales_dataframe,
):

    original_df = valid_sales_dataframe.copy(deep=True)

    transform_sales_data(valid_sales_dataframe)

    pd.testing.assert_frame_equal(
        valid_sales_dataframe,
        original_df,
    )


def test_output_columns_are_in_expected_order(
    valid_sales_dataframe,
):

    result = transform_sales_data(valid_sales_dataframe)

    expected_columns = [
        "order_id",
        "order_date",
        "customer_id",
        "product_id",
        "product_name",
        "category",
        "quantity",
        "unit_price",
        "discount",
        "region",
        "store_id",
        "gross_sales",
        "net_sales",
        "discount_pct",
    ]

    assert result.columns.tolist() == expected_columns
