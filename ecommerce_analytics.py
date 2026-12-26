
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "workspace" / "ecommerce_data"


def load_data():
    """Load all six e-commerce datasets."""
    files = {
        "customers": "customers.csv",
        "products": "products.csv",
        "orders": "orders.csv",
        "order_items": "order_items.csv",
        "payments": "payments.csv",
        "returns": "returns.csv",
    }

    data = {}

    for name, filename in files.items():
        path = DATA_DIR / filename

        if not path.exists():
            raise FileNotFoundError(f"Missing dataset: {filename}")

        data[name] = pd.read_csv(path)

    return data


def prepare_sales_data(data):
    """Join orders, items, products and customers."""
    sales = (
        data["order_items"]
        .merge(data["orders"], on="order_id")
        .merge(data["products"], on="product_id")
        .merge(data["customers"], on="customer_id")
    )

    # Only delivered orders count as completed sales.
    sales = sales[sales["order_status"] == "Delivered"].copy()

    sales["gross_revenue"] = (
        sales["unit_price"] * sales["quantity"]
    )

    sales["discount_amount"] = (
        sales["gross_revenue"] * sales["discount"]
    )

    sales["revenue"] = (
        sales["gross_revenue"] - sales["discount_amount"]
    )

    sales["cost"] = sales["unit_cost"] * sales["quantity"]

    sales["profit"] = sales["revenue"] - sales["cost"]

    sales["order_date"] = pd.to_datetime(sales["order_date"])

    sales["month"] = (
        sales["order_date"].dt.to_period("M").astype(str)
    )

    return sales


def analyze_ecommerce(analysis_type="overview", top_n=10):
    """Run a selected analysis on the e-commerce datasets."""

    data = load_data()
    sales = prepare_sales_data(data)

    if analysis_type == "overview":
        return {
            "total_customers": len(data["customers"]),
            "total_products": len(data["products"]),
            "total_orders": len(data["orders"]),
            "delivered_orders": int(
                (data["orders"]["order_status"] == "Delivered").sum()
            ),
            "total_return_records": len(data["returns"]),
            "total_revenue": round(sales["revenue"].sum(), 2),
            "total_profit": round(sales["profit"].sum(), 2),
            "average_order_value": round(
                sales.groupby("order_id")["revenue"].sum().mean(), 2
            ),
            "profit_margin_percent": round(
                sales["profit"].sum() / sales["revenue"].sum() * 100, 2
            ) if sales["revenue"].sum() else 0,
        }

    elif analysis_type == "top_products":
        result = (
            sales.groupby(["product_id", "product_name"])
            .agg(
                units_sold=("quantity", "sum"),
                revenue=("revenue", "sum"),
                profit=("profit", "sum"),
            )
            .sort_values("revenue", ascending=False)
            .head(top_n)
            .reset_index()
        )

        return result.round(2).to_dict(orient="records")

    elif analysis_type == "city_sales":
        result = (
            sales.groupby("city")
            .agg(
                orders=("order_id", "nunique"),
                customers=("customer_id", "nunique"),
                revenue=("revenue", "sum"),
                profit=("profit", "sum"),
            )
            .sort_values("revenue", ascending=False)
            .head(top_n)
            .reset_index()
        )

        return result.round(2).to_dict(orient="records")

    elif analysis_type == "monthly_sales":
        result = (
            sales.groupby("month")
            .agg(
                revenue=("revenue", "sum"),
                profit=("profit", "sum"),
                orders=("order_id", "nunique"),
            )
            .reset_index()
            .sort_values("month")
        )

        return result.round(2).to_dict(orient="records")

    elif analysis_type == "category_profit":
        result = (
            sales.groupby("category")
            .agg(
                revenue=("revenue", "sum"),
                profit=("profit", "sum"),
                units_sold=("quantity", "sum"),
            )
            .sort_values("profit", ascending=False)
            .reset_index()
        )

        return result.round(2).to_dict(orient="records")

    elif analysis_type == "top_customers":
        result = (
            sales.groupby(["customer_id", "customer_name", "city"])
            .agg(
                orders=("order_id", "nunique"),
                total_spent=("revenue", "sum"),
                total_profit=("profit", "sum"),
            )
            .sort_values("total_spent", ascending=False)
            .head(top_n)
            .reset_index()
        )

        return result.round(2).to_dict(orient="records")

    elif analysis_type == "returns":
        return {
            "total_orders": len(data["orders"]),
            "returned_order_status_count": int(
                (data["orders"]["order_status"] == "Returned").sum()
            ),
            "return_records": len(data["returns"]),
            "return_record_rate_percent": round(
                len(data["returns"]) / len(data["orders"]) * 100, 2
            ),
            "return_reasons": (
                data["returns"]["return_reason"]
                .value_counts()
                .to_dict()
            ),
        }

    else:
        raise ValueError(
            "Unknown analysis type. Choose: overview, top_products, "
            "city_sales, monthly_sales, category_profit, "
            "top_customers, returns."
        )


if __name__ == "__main__":
    print("\n========== E-COMMERCE ANALYTICS ==========")

    for analysis in [
        "overview",
        "top_products",
        "city_sales",
        "monthly_sales",
        "category_profit",
        "top_customers",
        "returns",
    ]:
        print(f"\n--- {analysis.upper()} ---")

        result = analyze_ecommerce(analysis)

        if isinstance(result, list):
            for row in result[:5]:
                print(row)
        else:
            for key, value in result.items():
                print(f"{key}: {value}")
