# Retail Sales ETL â€” Data Quality and Validation

## 1. Overview

The Retail Sales ETL project implements a configurable data quality validation framework using Pandas.

The validation framework evaluates incoming retail sales records, identifies data quality issues, separates valid and rejected records, and generates a validation summary.

Rejected records are stored separately in the quarantine layer for investigation.

Implementation:

`src/retail_etl/validation/data_validator.py`

Main function:

`validate_dataframe(df, quality_config)`

## 2. Source Dataset

The synthetic retail sales dataset contains:

- Total records: 10,000
- Source columns: 11
- Valid records: 9,880
- Quarantined records: 120

### Source Schema

| Column | Description |
|---|---|
| order_id | Unique retail transaction identifier |
| order_date | Transaction date |
| customer_id | Customer identifier |
| product_id | Product identifier |
| product_name | Product description |
| category | Product category |
| quantity | Number of units purchased |
| unit_price | Price per unit |
| discount | Transaction discount amount |
| region | Sales region |
| store_id | Store identifier |

## 3. Injected Data Quality Defects

The synthetic dataset deliberately includes six categories of data quality defects.

Each category contains 20 injected defective records.

| Defect category | Description | Injected records |
|---|---|---:|
| Missing customer ID | Customer identifier is null | 20 |
| Duplicate order ID | Order identifier is duplicated | 20 |
| Negative quantity | Quantity contains a negative value | 20 |
| Missing product name | Product name is null | 20 |
| Invalid order date | Date contains an invalid value | 20 |
| Discount exceeds gross | Discount is greater than gross transaction value | 20 |
| **Total** | **Injected defects** | **120** |

The dataset is designed to exercise the validation framework using known data quality scenarios.

## 4. Validation Rules

The validation framework applies the following checks.

### 4.1 Empty Dataset

An empty input DataFrame raises a `ValidationError`.

### 4.2 Required Columns

The framework checks that all columns configured under `required_columns` are available.

Missing required columns cause validation to fail.

### 4.3 Missing Order IDs

Records with missing or blank order IDs are rejected.

Error code:

`MISSING_ORDER_ID`

### 4.4 Missing Customer IDs

Customer ID validation is controlled by:

`allow_null_customer_id`

When disabled, missing customer IDs are quarantined.

Error code:

`MISSING_CUSTOMER_ID`

### 4.5 Missing Product Names

Missing or blank product names are checked using:

`allow_null_product_name`

When disabled, affected records are quarantined.

Error code:

`MISSING_PRODUCT_NAME`

### 4.6 Invalid Order Dates

Order dates are parsed using the expected source format:

`%Y-%m-%d`

Invalid dates are identified using Pandas date parsing with `errors="coerce"`.

The behavior is controlled by:

`allow_invalid_order_date`

Error code:

`INVALID_ORDER_DATE`

### 4.7 Invalid Numeric Values

The framework validates the following numeric fields:

- quantity
- unit_price
- discount

Values that cannot be converted to numeric data are rejected.

Error codes:

- `INVALID_QUANTITY`
- `INVALID_UNIT_PRICE`
- `INVALID_DISCOUNT`

### 4.8 Negative Sales Values

The framework checks negative values in quantity, unit price and discount.

This behavior is controlled by:

`allow_negative_sales`

When disabled, records containing negative sales values are rejected.

Error code:

`NEGATIVE_SALES_VALUE`

### 4.9 Discount Exceeding Gross Sales

Gross transaction value is calculated as:

`Gross Amount = Quantity Ã— Unit Price`

The framework checks whether the discount exceeds the gross transaction amount.

This rule is controlled by:

`discount_must_not_exceed_gross`

Error code:

`DISCOUNT_EXCEEDS_GROSS_AMOUNT`

### 4.10 Duplicate Order IDs

Duplicate detection is controlled by:

`duplicate_strategy`

Four strategies are supported:

| Strategy | Behavior |
|---|---|
| keep_first | Keeps the first occurrence and rejects subsequent duplicates |
| keep_last | Keeps the last occurrence and rejects earlier duplicates |
| quarantine_all | Rejects all records belonging to duplicate order ID groups |
| allow | Allows duplicate order IDs |

Missing order IDs are handled separately and are not treated as duplicate identifiers.

## 5. Validation Architecture

The validation process follows these steps:

1. Check whether the input DataFrame is empty.
2. Verify required columns.
3. Create a copy of the source DataFrame.
4. Initialize validation error tracking for every record.
5. Apply missing-value checks.
6. Validate order dates.
7. Validate numeric sales values.
8. Apply negative-value and discount checks.
9. Apply the configured duplicate strategy.
10. Attach validation errors and validity status.
11. Separate valid and quarantined records.
12. Generate validation statistics.

The original input DataFrame is not modified.

## 6. Error Tracking

The framework records validation errors at the individual record level.

Two additional columns are attached:

| Column | Purpose |
|---|---|
| validation_errors | Stores one or more validation error codes |
| is_valid | Indicates whether the record passed validation |

Multiple validation errors can be associated with a single record.

For example, a record with both a missing customer ID and an invalid order date can contain both error codes.

## 7. Quarantine Strategy

Records that fail one or more validation checks are separated into a quarantine DataFrame.

The validation function returns:

- `valid_df`: records that passed all validation checks.
- `quarantine_df`: records that failed at least one validation check.
- `summary`: validation statistics and error counts.

The quarantine layer provides a way to investigate rejected records without losing the original source data.

## 8. Validation Results

The completed dataset validation produced the following results:

| Metric | Records |
|---|---:|
| Total source records | 10,000 |
| Valid records | 9,880 |
| Quarantined records | 120 |
| Validation success rate | 98.80% |
| Quarantine rate | 1.20% |

### Validation Result Distribution

- Valid records: 98.80%
- Quarantined records: 1.20%

The injected defects were successfully identified by the validation framework.

Note: Individual validation error counts represent error occurrences, not necessarily unique rejected records. A record may have multiple validation errors.

## 9. Unit Testing

The validation module has dedicated unit tests covering:

- Valid records.
- Missing customer IDs.
- Missing product names.
- Invalid order dates.
- Negative quantities.
- Discounts exceeding gross amounts.
- Duplicate order IDs.
- All four duplicate strategies.
- Empty DataFrames.
- Missing required columns.
- Unsupported duplicate strategies.
- Multiple validation errors.
- Input DataFrame preservation.
- Configurable null customer ID behavior.

Latest measured validation module coverage:

**100%**

## 10. Current Limitations

- The current generated dataset uses the ISO-style date format `%Y-%m-%d`.
- Validation behavior depends on the configuration supplied to the framework.
- Additional validation rules may be required for external retail datasets.
- Quarantined records require a downstream remediation process.
- Validation does not independently establish whether customer, product or store identifiers exist in authoritative master data.

## 11. Future Enhancements

Potential improvements include:

- Referential integrity checks against dimension tables.
- Configurable source-specific date formats.
- Schema evolution validation.
- Data quality scorecards.
- Automated quarantine remediation.
- Validation rule versioning.
- Integration with Microsoft Fabric Lakehouse and data quality monitoring.

---

**Project:** Retail Sales ETL
**Validation framework:** Pandas
**Validation strategy:** Configurable rule-based validation
**Total records validated:** 10,000
**Valid records:** 9,880
**Quarantined records:** 120
