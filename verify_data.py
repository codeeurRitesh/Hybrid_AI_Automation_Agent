
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "workspace" / "ecommerce_data"

files = {
    "customers": "customers.csv",
    "products": "products.csv",
    "orders": "orders.csv",
    "order_items": "order_items.csv",
    "payments": "payments.csv",
    "returns": "returns.csv"
}

data = {}

print("\n========== DATASET VERIFICATION ==========\n")

for name, filename in files.items():
    path = DATA_DIR / filename
    df = pd.read_csv(path)
    data[name] = df

    print(f"{name.upper():15} | Rows: {len(df):,} | Columns: {len(df.columns)}")

# Check relationships between tables
print("\n========== RELATIONSHIP CHECKS ==========\n")

checks = {
    "Invalid customer IDs": (
        ~data["orders"]["customer_id"].isin(data["customers"]["customer_id"])
    ).sum(),

    "Invalid product IDs": (
        ~data["order_items"]["product_id"].isin(data["products"]["product_id"])
    ).sum(),

    "Invalid order IDs in items": (
        ~data["order_items"]["order_id"].isin(data["orders"]["order_id"])
    ).sum(),

    "Invalid order IDs in payments": (
        ~data["payments"]["order_id"].isin(data["orders"]["order_id"])
    ).sum(),

    "Invalid order IDs in returns": (
        ~data["returns"]["order_id"].isin(data["orders"]["order_id"])
    ).sum()
}

for check, errors in checks.items():
    print(f"{check}: {errors}")

if all(value == 0 for value in checks.values()):
    print("\nSUCCESS: All dataset relationships are valid!")
else:
    print("\nWARNING: Some relationships need fixing.")

