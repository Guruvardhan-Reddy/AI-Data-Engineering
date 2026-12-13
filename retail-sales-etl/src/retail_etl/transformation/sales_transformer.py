from __future__ import annotations

import re

import pandas as pd


class TransformationError(Exception):
    """Raised when sales data cannot be transformed safely."""


REQUIRED_COLUMNS = [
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
]


def standardize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Convert column names to lowercase snake_case."""
    result = df.copy()

    result.columns = [
        re.sub(
            r"_+",
            "_",
            re.sub(r"[^a-zA-Z0-9]+", "_", str(column).strip().lower()),
        ).strip("_")
        for column in result.columns
    ]

    if result.columns.duplicated().any():
        raise TransformationError("Column names are duplicated after standardization.")

    return result


def transform_sales_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and transform validated retail sales records.

    The original DataFrame is not modified.
    Validation metadata columns are excluded from the analytical output.
    """

    if df.empty:
        raise TransformationError("Input dataset is empty.")

    result = standardize_column_names(df)

    # 1. Verify required business columns.
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in result.columns]

    if missing_columns:
        raise TransformationError(f"Required columns are missing: {missing_columns}")

    # 2. Retain business columns only.
    # This removes validation_errors and is_valid from the analytical dataset.
    result = result[REQUIRED_COLUMNS].copy()

    # 3. Standardize text columns.
    text_columns = [
        "order_id",
        "customer_id",
        "product_id",
        "product_name",
        "category",
        "region",
        "store_id",
    ]

    for column in text_columns:
        result[column] = result[column].astype("string").str.strip().replace("", pd.NA)

    # 4. Convert order date to datetime.
    result["order_date"] = pd.to_datetime(
        result["order_date"],
        format="%Y-%m-%d",
        errors="coerce",
    )

    if result["order_date"].isna().any():
        raise TransformationError("Invalid or missing order dates found after validation.")

    # 5. Convert numeric columns.
    numeric_columns = ["quantity", "unit_price", "discount"]

    for column in numeric_columns:
        result[column] = pd.to_numeric(
            result[column],
            errors="coerce",
        )

        if result[column].isna().any():
            raise TransformationError(f"Invalid numeric values found in {column}.")

    # 6. Use nullable integer type for quantity when all values are whole.
    if result["quantity"].mod(1).eq(0).all():
        result["quantity"] = result["quantity"].astype("Int64")

    # 7. Round currency fields to two decimal places.
    result["unit_price"] = result["unit_price"].round(2)
    result["discount"] = result["discount"].round(2)

    # 8. Calculate gross sales.
    result["gross_sales"] = (result["quantity"] * result["unit_price"]).round(2)

    # 9. Calculate net sales.
    result["net_sales"] = (result["gross_sales"] - result["discount"]).round(2)

    # 10. Calculate discount percentage.
    # When gross sales are zero, discount percentage is undefined.
    result["discount_pct"] = (
        result["discount"]
        .div(result["gross_sales"].where(result["gross_sales"].ne(0)))
        .mul(100)
        .round(2)
    )

    # 11. Post-transformation checks.
    required_non_null = [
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
    ]

    null_columns = [column for column in required_non_null if result[column].isna().any()]

    if null_columns:
        raise TransformationError(f"Null values found in required columns: {null_columns}")

    if result["discount"].gt(result["gross_sales"]).any():
        raise TransformationError("Discount exceeds gross sales after transformation.")

    if result["order_id"].duplicated().any():
        raise TransformationError("Duplicate order IDs found in transformed data.")

    # 12. Arrange columns in a predictable order.
    output_columns = REQUIRED_COLUMNS + [
        "gross_sales",
        "net_sales",
        "discount_pct",
    ]

    return result[output_columns].copy()
