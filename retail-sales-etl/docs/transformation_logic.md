# Retail Sales ETL â€” Transformation Logic

## 1. Overview

The transformation layer converts validated retail sales records into a standardized analytical dataset.

It uses Pandas to clean text fields, standardize column names, convert data types, calculate sales metrics and perform post-transformation quality checks.

Implementation:

`src/retail_etl/transformation/sales_transformer.py`

Main functions:

- `standardize_column_names(df)`
- `transform_sales_data(df)`

## 2. Input Dataset

The transformation function expects 11 required business columns.

| Column | Description |
|---|---|
| order_id | Transaction identifier |
| order_date | Transaction date |
| customer_id | Customer identifier |
| product_id | Product identifier |
| product_name | Product name |
| category | Product category |
| quantity | Units purchased |
| unit_price | Price per unit |
| discount | Discount amount |
| region | Sales region |
| store_id | Store identifier |

The transformation stage processes records that have already passed the validation stage.

## 3. Transformation Workflow

### Step 1: Standardize Column Names

Function:

`standardize_column_names(df)`

Column names are standardized using the following rules:

- Convert names to lowercase.
- Remove leading and trailing whitespace.
- Replace special characters and spaces with underscores.
- Remove leading and trailing underscores.
- Collapse consecutive underscores into a single underscore.

Example:

| Original | Standardized |
|---|---|
| Order ID | order_id |
| Product Name | product_name |
| Unit Price | unit_price |
| Sales Region | sales_region |

If two original column names produce the same standardized name, the function raises a `TransformationError`.

### Step 2: Validate Required Columns

The transformation function checks for all 11 required business columns.

If any required column is missing, the transformation fails with a `TransformationError`.

### Step 3: Retain Business Columns

Only the required business columns are retained.

Validation metadata columns such as:

- `validation_errors`
- `is_valid`

are excluded from the analytical output.

### Step 4: Clean Text Columns

The following columns are standardized:

- order_id
- customer_id
- product_id
- product_name
- category
- region
- store_id

Operations:

- Convert values to Pandas string type.
- Remove leading and trailing whitespace.
- Replace empty strings with missing values.

### Step 5: Convert Order Date

The `order_date` column is converted into a Pandas datetime representation.

Expected source format:

`%Y-%m-%d`

Example:

`2026-04-26`

Invalid or missing dates raise a `TransformationError`.

### Step 6: Convert Numeric Columns

The following fields are converted using `pandas.to_numeric()`:

- quantity
- unit_price
- discount

Invalid numeric values cause the transformation to fail.

### Step 7: Set Quantity Data Type

When every quantity value is a whole number, the column is converted to Pandas nullable integer type:

`Int64`

If fractional quantities exist, the numeric representation is retained.

### Step 8: Round Currency Values

The following fields are rounded to two decimal places:

- unit_price
- discount

### Step 9: Calculate Gross Sales

Formula:

`Gross Sales = Quantity Ã— Unit Price`

Implementation:

```python
result["gross_sales"] = (result["quantity"] * result["unit_price"]).round(2)
```

### Step 10: Calculate Net Sales

Formula:

`Net Sales = Gross Sales âˆ’ Discount`

Implementation:

```python
result["net_sales"] = (result["gross_sales"] - result["discount"]).round(2)
```

### Step 11: Calculate Discount Percentage

Formula:

`Discount Percentage = (Discount / Gross Sales) Ã— 100`

Implementation:

```python
result["discount_pct"] = (
    result["discount"]
    .div(result["gross_sales"].where(result["gross_sales"].ne(0)))
    .mul(100)
    .round(2)
)
```

When gross sales are zero, the discount percentage is undefined and represented as `NaN`.

This avoids division by zero.

### Step 12: Post-Transformation Validation

The transformation function performs additional checks:

**Required-field checks**

All required business columns must contain non-null values.

**Discount check**

Discount must not exceed gross sales.

**Duplicate check**

Duplicate order IDs are not permitted in the transformed dataset.

If any check fails, the function raises a `TransformationError`.

## 4. Output Schema

The transformation function returns 14 columns.

| Column | Description |
|---|---|
| order_id | Transaction identifier |
| order_date | Converted transaction date |
| customer_id | Customer identifier |
| product_id | Product identifier |
| product_name | Product name |
| category | Product category |
| quantity | Purchased quantity |
| unit_price | Rounded unit price |
| discount | Rounded discount |
| region | Sales region |
| store_id | Store identifier |
| gross_sales | Calculated gross sales |
| net_sales | Calculated net sales |
| discount_pct | Calculated discount percentage |

The output columns follow a predefined order to ensure consistency for downstream Parquet generation and analytical loading.

## 5. Transformation Results

The completed transformation processed 9,880 valid records.

| Metric | Value |
|---|---:|
| Input records | 9,880 |
| Output records | 9,880 |
| Gross sales | 433,036,100.00 |
| Total discount | 32,544,179.36 |
| Net sales | 400,491,920.64 |

The transformation preserves the record count for the validated dataset.

## 6. Error Handling

The transformation module defines a custom exception:

`TransformationError`

It is raised for:

- Empty input datasets.
- Missing required columns.
- Duplicate column names after standardization.
- Invalid or missing dates.
- Invalid numeric values.
- Missing required values after transformation.
- Discounts exceeding gross sales.
- Duplicate order IDs.

The original input DataFrame is not modified. Transformations operate on copies.

## 7. Unit Testing

The transformation module has dedicated unit tests covering:

- Successful transformation.
- Gross sales calculation.
- Discount percentage calculation.
- Nullable integer quantity conversion.
- Fractional quantity handling.
- Text trimming.
- Column-name standardization.
- Duplicate standardized column names.
- Empty input.
- Missing required columns.
- Invalid dates.
- Invalid numeric values.
- Missing required text values.
- Discounts exceeding gross sales.
- Duplicate order IDs.
- Zero gross sales.
- Exclusion of validation metadata.
- Preservation of the original DataFrame.
- Output column ordering.

Latest measured transformation module coverage:

**100%**

## 8. Current Limitations

- The current transformation expects dates in `%Y-%m-%d` format.
- Currency calculations use Pandas numeric types and rounding rather than fixed-point decimal arithmetic.
- Zero gross sales result in an undefined discount percentage.
- Duplicate detection assumes `order_id` uniquely identifies a transaction.
- The transformation currently operates on in-memory Pandas DataFrames.

## 9. Future Enhancements

Potential improvements include:

- Configurable source-specific date formats.
- Fixed-point decimal calculations for financial precision.
- Currency and tax handling.
- Additional derived sales metrics.
- Large-dataset processing using Spark or PySpark.
- Microsoft Fabric Lakehouse integration.
- Reusable transformation rules across multiple datasets.

---

**Project:** Retail Sales ETL
**Transformation framework:** Pandas
**Input records:** 9,880
**Output records:** 9,880
**Output columns:** 14
**Transformation module coverage:** 100%
