
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)

OUTPUT_DIR = Path(__file__).resolve().parent / "workspace" / "ecommerce_data"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------------
# 1. CUSTOMERS
# -----------------------------
cities = [
    "Kanpur", "Lucknow", "Delhi", "Mumbai", "Bangalore",
    "Pune", "Hyderabad", "Chennai", "Jaipur", "Kolkata"
]

customers = []

for i in range(1, 3001):
    customers.append({
        "customer_id": f"CUST{i:05d}",
        "customer_name": f"Customer_{i}",
        "age": random.randint(18, 65),
        "city": random.choice(cities),
        "signup_date": (
            datetime(2024, 1, 1)
            + timedelta(days=random.randint(0, 700))
        ).date(),
        "membership": random.choice(
            ["Regular", "Silver", "Gold", "Platinum"]
        )
    })

customers_df = pd.DataFrame(customers)

# -----------------------------
# 2. PRODUCTS
# -----------------------------
categories = {
    "Electronics": ["Laptop", "Mobile", "Headphones", "Tablet"],
    "Fashion": ["T-Shirt", "Jeans", "Shoes", "Jacket"],
    "Home": ["Chair", "Table", "Lamp", "Sofa"],
    "Beauty": ["Perfume", "Face Wash", "Cream", "Shampoo"],
    "Sports": ["Football", "Bat", "Dumbbells", "Shoes"]
}

products = []

for i in range(1, 101):
    category = random.choice(list(categories.keys()))

    products.append({
        "product_id": f"PROD{i:04d}",
        "product_name": f"{random.choice(categories[category])}_{i}",
        "category": category,
        "price": round(random.uniform(100, 50000), 2),
        "cost_price": 0,
        "stock": random.randint(0, 500)
    })

products_df = pd.DataFrame(products)
products_df["cost_price"] = (
    products_df["price"] * 0.65
).round(2)

# -----------------------------
# 3. ORDERS
# -----------------------------
orders = []
start_date = datetime(2025, 1, 1)

for i in range(1, 10001):
    order_date = start_date + timedelta(
        days=random.randint(0, 364)
    )

    orders.append({
        "order_id": f"ORD{i:06d}",
        "customer_id": random.choice(customers_df["customer_id"]),
        "order_date": order_date.date(),
        "order_status": random.choices(
            ["Delivered", "Cancelled", "Returned", "Processing"],
            weights=[75, 8, 10, 7]
        )[0]
    })

orders_df = pd.DataFrame(orders)

# -----------------------------
# 4. ORDER ITEMS
# -----------------------------
order_items = []
item_id = 1

for order in orders:
    for _ in range(random.randint(1, 4)):
        product = products_df.sample(1).iloc[0]
        quantity = random.randint(1, 3)

        order_items.append({
            "item_id": f"ITEM{item_id:07d}",
            "order_id": order["order_id"],
            "product_id": product["product_id"],
            "quantity": quantity,
            "unit_price": product["price"],
            "unit_cost": product["cost_price"],
            "discount": round(random.uniform(0, 0.20), 2)
        })

        item_id += 1

order_items_df = pd.DataFrame(order_items)

# -----------------------------
# 5. PAYMENTS
# -----------------------------
payments = []

for i, order in enumerate(orders, start=1):
    payments.append({
        "payment_id": f"PAY{i:06d}",
        "order_id": order["order_id"],
        "payment_method": random.choice(
            ["UPI", "Credit Card", "Debit Card", "COD", "Net Banking"]
        ),
        "payment_status": random.choice(
            ["Paid", "Pending", "Failed", "Refunded"]
        )
    })

payments_df = pd.DataFrame(payments)

# -----------------------------
# 6. RETURNS
# -----------------------------
returns = []

return_orders = [
    o for o in orders
    if o["order_status"] == "Returned"
]

for i, order in enumerate(return_orders, start=1):
    returns.append({
        "return_id": f"RET{i:05d}",
        "order_id": order["order_id"],
        "return_date": (
            datetime.combine(order["order_date"], datetime.min.time())
            + timedelta(days=random.randint(1, 30))
        ).date(),
        "return_reason": random.choice([
            "Damaged", "Wrong Product", "Size Issue",
            "Not as Expected", "Late Delivery"
        ])
    })

returns_df = pd.DataFrame(returns)

# -----------------------------
# SAVE ALL DATASETS
# -----------------------------
datasets = {
    "customers.csv": customers_df,
    "products.csv": products_df,
    "orders.csv": orders_df,
    "order_items.csv": order_items_df,
    "payments.csv": payments_df,
    "returns.csv": returns_df
}

for filename, dataframe in datasets.items():
    dataframe.to_csv(OUTPUT_DIR / filename, index=False)
    print(f"Created: {filename} | Rows: {len(dataframe):,}")

print("\nAll e-commerce datasets generated successfully!")
print(f"Saved inside: {OUTPUT_DIR}")

