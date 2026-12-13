from pathlib import Path

import numpy as np
import pandas as pd
import yaml


def load_config(project_root: Path) -> dict:
    """Load pipeline configuration from YAML."""
    config_path = project_root / "config" / "config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def generate_sales_data(record_count: int = 10_000) -> pd.DataFrame:
    """Generate realistic retail sales transactions."""

    rng = np.random.default_rng(42)

    # Product master data
    products = [
        {
            "product_id": "PROD001",
            "product_name": "Laptop",
            "category": "Electronics",
            "unit_price": 45000,
        },
        {
            "product_id": "PROD002",
            "product_name": "Mobile",
            "category": "Electronics",
            "unit_price": 25000,
        },
        {
            "product_id": "PROD003",
            "product_name": "Headphones",
            "category": "Electronics",
            "unit_price": 2500,
        },
        {
            "product_id": "PROD004",
            "product_name": "Office Chair",
            "category": "Furniture",
            "unit_price": 8500,
        },
        {
            "product_id": "PROD005",
            "product_name": "Desk",
            "category": "Furniture",
            "unit_price": 12000,
        },
        {
            "product_id": "PROD006",
            "product_name": "T-shirt",
            "category": "Clothing",
            "unit_price": 800,
        },
        {
            "product_id": "PROD007",
            "product_name": "Jeans",
            "category": "Clothing",
            "unit_price": 1800,
        },
        {
            "product_id": "PROD008",
            "product_name": "Running Shoes",
            "category": "Footwear",
            "unit_price": 3500,
        },
        {
            "product_id": "PROD009",
            "product_name": "Backpack",
            "category": "Accessories",
            "unit_price": 1500,
        },
        {
            "product_id": "PROD010",
            "product_name": "Watch",
            "category": "Accessories",
            "unit_price": 5000,
        },
        {
            "product_id": "PROD011",
            "product_name": "Blender",
            "category": "Home Appliances",
            "unit_price": 3200,
        },
        {
            "product_id": "PROD012",
            "product_name": "Microwave",
            "category": "Home Appliances",
            "unit_price": 9500,
        },
    ]

    product_indices = rng.integers(0, len(products), size=record_count)
    selected_products = [products[i] for i in product_indices]

    # Generate transaction dates
    start_date = pd.Timestamp("2026-01-01")
    date_offsets = rng.integers(0, 341, size=record_count)

    order_dates = (start_date + pd.to_timedelta(date_offsets, unit="D")).strftime("%Y-%m-%d")

    # Generate transaction quantities and prices
    quantities = rng.integers(1, 9, size=record_count)

    unit_prices = np.array([product["unit_price"] for product in selected_products])

    gross_amounts = quantities * unit_prices

    discounts = np.round(
        gross_amounts * rng.uniform(0, 0.15, size=record_count),
        2,
    )

    # Build the transaction DataFrame
    df = pd.DataFrame(
        {
            "order_id": [f"ORD{i:06d}" for i in range(1, record_count + 1)],
            "order_date": order_dates,
            "customer_id": [f"CUST{i:05d}" for i in rng.integers(1, 2501, size=record_count)],
            "product_id": [product["product_id"] for product in selected_products],
            "product_name": [product["product_name"] for product in selected_products],
            "category": [product["category"] for product in selected_products],
            "quantity": quantities,
            "unit_price": unit_prices,
            "discount": discounts,
            "region": rng.choice(["North", "South", "East", "West"], size=record_count),
            "store_id": rng.choice(
                ["STORE01", "STORE02", "STORE03", "STORE04", "STORE05"],
                size=record_count,
            ),
        }
    )

    # Introduce six independent data-quality defects
    shuffled_indices = rng.permutation(record_count)

    missing_customer = shuffled_indices[0:20]
    duplicate_orders = shuffled_indices[20:40]
    negative_quantity = shuffled_indices[40:60]
    missing_product = shuffled_indices[60:80]
    invalid_dates = shuffled_indices[80:100]
    invalid_discounts = shuffled_indices[100:120]

    # Defect 1: Missing customer IDs
    df.loc[missing_customer, "customer_id"] = None

    # Defect 2: Duplicate order IDs
    source_indices = shuffled_indices[120:140]

    df.loc[duplicate_orders, "order_id"] = df.loc[source_indices, "order_id"].to_numpy()

    # Defect 3: Negative quantities
    df.loc[negative_quantity, "quantity"] = -1

    # Defect 4: Missing product names
    df.loc[missing_product, "product_name"] = None

    # Defect 5: Invalid order dates
    df.loc[invalid_dates, "order_date"] = "INVALID_DATE"

    # Defect 6: Discount exceeds gross transaction amount
    df.loc[invalid_discounts, "discount"] = (
        df.loc[invalid_discounts, "quantity"] * df.loc[invalid_discounts, "unit_price"] + 100
    )

    return df


def main() -> None:
    """Generate and save the retail sales source dataset."""

    # Locate project root
    project_root = Path(__file__).resolve().parents[3]

    # Read configuration
    config = load_config(project_root)

    # Determine landing directory
    landing_dir = project_root / config["paths"]["landing"]
    landing_dir.mkdir(parents=True, exist_ok=True)

    # Generate dataset
    df = generate_sales_data(record_count=10_000)

    # Save source file
    output_file = landing_dir / "sales_transactions.csv"

    df.to_csv(output_file, index=False, encoding="utf-8")

    print("=" * 55)
    print("RETAIL SALES DATA GENERATION COMPLETED")
    print("=" * 55)
    print(f"Total records       : {len(df):,}")
    print(f"Unique order IDs    : {df['order_id'].nunique():,}")
    print(f"Duplicate order IDs : {df['order_id'].duplicated().sum():,}")
    print(f"Missing customers   : {df['customer_id'].isna().sum():,}")
    print(f"Missing product names: {df['product_name'].isna().sum():,}")
    print(f"Output file         : {output_file}")
    print("=" * 55)


if __name__ == "__main__":
    main()
