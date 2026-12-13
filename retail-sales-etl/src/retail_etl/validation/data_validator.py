from __future__ import annotations

import pandas as pd


class ValidationError(Exception):
    """Raised when the input dataset cannot be validated."""


def validate_dataframe(
    df: pd.DataFrame,
    quality_config: dict,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """
    Validate a DataFrame and separate valid and rejected records.

    Returns:
        valid_df: Records that passed all validation checks.
        quarantine_df: Records that failed one or more checks.
        summary: Validation statistics.
    """

    if df.empty:
        raise ValidationError("Input dataset is empty.")

    required_columns = quality_config.get("required_columns", [])

    # 1. Check whether all required columns exist.
    missing_columns = [column for column in required_columns if column not in df.columns]

    if missing_columns:
        raise ValidationError(f"Missing required columns: {missing_columns}")

    # Work on a copy. Never modify the raw input DataFrame.
    result = df.copy()

    # Each record gets a list of validation failure reasons.
    errors = [[] for _ in range(len(result))]

    def add_error(mask: pd.Series, message: str) -> None:
        """Add a validation error to every row selected by mask."""
        for position in range(len(result)):
            if bool(mask.iloc[position]):
                errors[position].append(message)

    # 2. Check missing order IDs.
    missing_order_id = result["order_id"].isna() | result["order_id"].astype(
        "string"
    ).str.strip().eq("")
    add_error(missing_order_id, "MISSING_ORDER_ID")

    # 3. Check missing customer IDs.
    if not quality_config.get("allow_null_customer_id", False):
        add_error(
            result["customer_id"].isna(),
            "MISSING_CUSTOMER_ID",
        )

    # 4. Check missing product names.
    if not quality_config.get("allow_null_product_name", False):
        missing_product = result["product_name"].isna() | result["product_name"].astype(
            "string"
        ).str.strip().eq("")
        add_error(missing_product, "MISSING_PRODUCT_NAME")

    # 5. Check order dates.
    parsed_dates = pd.to_datetime(
        result["order_date"],
        format="%Y-%m-%d",
        errors="coerce",
    )

    invalid_dates = parsed_dates.isna()

    if not quality_config.get("allow_invalid_order_date", False):
        add_error(invalid_dates, "INVALID_ORDER_DATE")

    # 6. Check numeric sales values.
    quantity = pd.to_numeric(result["quantity"], errors="coerce")
    unit_price = pd.to_numeric(result["unit_price"], errors="coerce")
    discount = pd.to_numeric(result["discount"], errors="coerce")

    add_error(quantity.isna(), "INVALID_QUANTITY")
    add_error(unit_price.isna(), "INVALID_UNIT_PRICE")
    add_error(discount.isna(), "INVALID_DISCOUNT")

    if not quality_config.get("allow_negative_sales", False):
        negative_sales = quantity.lt(0) | unit_price.lt(0) | discount.lt(0)
        add_error(negative_sales, "NEGATIVE_SALES_VALUE")

    # 7. Check whether discount exceeds gross sales.
    if quality_config.get("discount_must_not_exceed_gross", True):
        gross_amount = quantity * unit_price

        discount_exceeds_gross = (
            discount.notna()
            & gross_amount.notna()
            & quantity.gt(0)
            & unit_price.ge(0)
            & discount.gt(gross_amount)
        )

        add_error(
            discount_exceeds_gross,
            "DISCOUNT_EXCEEDS_GROSS_AMOUNT",
        )

    # 8. Check duplicate order IDs.
    duplicate_strategy = quality_config.get(
        "duplicate_strategy",
        "keep_first",
    )

    if duplicate_strategy not in {"keep_first", "keep_last", "quarantine_all", "allow"}:
        raise ValidationError(f"Unsupported duplicate strategy: {duplicate_strategy}")

    if duplicate_strategy == "keep_first":
        duplicate_mask = ~missing_order_id & result["order_id"].duplicated(keep="first")
        add_error(duplicate_mask, "DUPLICATE_ORDER_ID")

    elif duplicate_strategy == "keep_last":
        duplicate_mask = ~missing_order_id & result["order_id"].duplicated(keep="last")
        add_error(duplicate_mask, "DUPLICATE_ORDER_ID")

    elif duplicate_strategy == "quarantine_all":
        duplicate_mask = ~missing_order_id & result["order_id"].duplicated(keep=False)
        add_error(duplicate_mask, "DUPLICATE_ORDER_ID")

    # 9. Attach validation results.
    result["validation_errors"] = ["|".join(row_errors) for row_errors in errors]

    result["is_valid"] = result["validation_errors"].eq("")

    valid_df = result.loc[result["is_valid"]].copy()
    quarantine_df = result.loc[~result["is_valid"]].copy()

    # 10. Build validation summary.
    error_counts = {}

    for row_errors in errors:
        for error in row_errors:
            error_counts[error] = error_counts.get(error, 0) + 1

    summary = {
        "total_records": len(result),
        "valid_records": len(valid_df),
        "quarantined_records": len(quarantine_df),
        "validation_error_counts": error_counts,
        "duplicate_strategy": duplicate_strategy,
        "status": "SUCCESS",
    }

    return valid_df, quarantine_df, summary
