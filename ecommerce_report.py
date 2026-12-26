
import pandas as pd
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.utils import get_column_letter

from config import WORKSPACE, REPORTS_DIR
from sales_forecasting import forecast_sales


def generate_ecommerce_report():

    data_dir = WORKSPACE / "ecommerce_data"

    customers = pd.read_csv(data_dir / "customers.csv")
    products = pd.read_csv(data_dir / "products.csv")
    orders = pd.read_csv(data_dir / "orders.csv")
    items = pd.read_csv(data_dir / "order_items.csv")
    payments = pd.read_csv(data_dir / "payments.csv")
    returns = pd.read_csv(data_dir / "returns.csv")

    # Join business datasets
    df = items.merge(orders, on="order_id")
    df = df.merge(products, on="product_id")
    df = df.merge(customers, on="customer_id")

    # Use delivered orders for revenue and profit
    df = df[df["order_status"] == "Delivered"].copy()

    df["gross_revenue"] = df["unit_price"] * df["quantity"]
    df["discount_amount"] = df["gross_revenue"] * df["discount"]
    df["revenue"] = df["gross_revenue"] - df["discount_amount"]
    df["cost"] = df["unit_cost"] * df["quantity"]
    df["profit"] = df["revenue"] - df["cost"]

    df["order_date"] = pd.to_datetime(df["order_date"])
    df["month"] = df["order_date"].dt.strftime("%Y-%m")

    total_revenue = df["revenue"].sum()
    total_profit = df["profit"].sum()
    margin = (
        total_profit / total_revenue * 100
        if total_revenue else 0
    )

    overview = pd.DataFrame({
        "Metric": [
            "Total Customers",
            "Total Products",
            "Total Orders",
            "Delivered Orders",
            "Return Records",
            "Total Revenue",
            "Total Profit",
            "Profit Margin %",
            "Average Order Value"
        ],
        "Value": [
            len(customers),
            len(products),
            len(orders),
            orders["order_status"].eq("Delivered").sum(),
            len(returns),
            round(total_revenue, 2),
            round(total_profit, 2),
            round(margin, 2),
            round(total_revenue / df["order_id"].nunique(), 2)
            if df["order_id"].nunique() else 0
        ]
    })

    category = (
        df.groupby("category")
        .agg(
            Revenue=("revenue", "sum"),
            Profit=("profit", "sum"),
            Units_Sold=("quantity", "sum")
        )
        .reset_index()
        .sort_values("Profit", ascending=False)
    )

    category["Profit_Margin_%"] = (
        category["Profit"] / category["Revenue"] * 100
    ).round(2)

    city = (
        df.groupby("city")
        .agg(
            Revenue=("revenue", "sum"),
            Profit=("profit", "sum"),
            Orders=("order_id", "nunique"),
            Customers=("customer_id", "nunique")
        )
        .reset_index()
        .sort_values("Revenue", ascending=False)
    )

    top_products = (
        df.groupby(["product_id", "product_name", "category"])
        .agg(
            Revenue=("revenue", "sum"),
            Profit=("profit", "sum"),
            Units_Sold=("quantity", "sum")
        )
        .reset_index()
        .sort_values("Revenue", ascending=False)
        .head(10)
    )

    monthly = (
        df.groupby("month")
        .agg(
            Revenue=("revenue", "sum"),
            Profit=("profit", "sum")
        )
        .reset_index()
        .sort_values("month")
    )

    # Generate sales forecast and anomaly analysis
    forecast_result = forecast_sales(3)

    if forecast_result["status"] != "success":
        raise RuntimeError(
            f"Sales forecasting failed: {forecast_result}"
        )

    forecast_df = pd.DataFrame(
        forecast_result["forecast"]
    )

    anomalies_df = pd.DataFrame(
        forecast_result["anomalies"]
    )

    best_category = category.iloc[0]
    best_city = city.iloc[0]
    best_product = top_products.iloc[0]

    recommendations = pd.DataFrame({
        "Finding": [
            "Most profitable category",
            "Highest revenue city",
            "Top revenue product",
            "Overall profit margin",
            "Return records"
        ],
        "Insight": [
            f"{best_category['category']} leads with profit of "
            f"{best_category['Profit']:,.2f}",
            f"{best_city['city']} leads with revenue of "
            f"{best_city['Revenue']:,.2f}",
            f"{best_product['product_name']} leads with revenue of "
            f"{best_product['Revenue']:,.2f}",
            f"Business profit margin is {margin:.2f}%",
            f"{len(returns)} return records found"
        ]
    })

    output = REPORTS_DIR / "ecommerce_business_report.xlsx"
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        overview.to_excel(writer, sheet_name="Executive Dashboard", index=False)
        category.to_excel(writer, sheet_name="Category Profitability", index=False)
        city.to_excel(writer, sheet_name="City Performance", index=False)
        top_products.to_excel(writer, sheet_name="Top Products", index=False)
        monthly.to_excel(writer, sheet_name="Monthly Trends", index=False)
        recommendations.to_excel(writer, sheet_name="Recommendations", index=False)
        forecast_df.to_excel(
            writer,
            sheet_name="Sales Forecast",
            index=False
        )

        anomalies_df.to_excel(
            writer,
            sheet_name="Sales Anomalies",
            index=False
        )

    wb = load_workbook(output)

    # Professional formatting
    for ws in wb.worksheets:
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

        for cell in ws[1]:
            cell.fill = PatternFill(
                "solid",
                fgColor="17365D"
            )
            cell.font = Font(
                color="FFFFFF",
                bold=True
            )
            cell.alignment = Alignment(
                horizontal="center"
            )

        for column in ws.columns:
            max_length = max(
                len(str(cell.value or ""))
                for cell in column
            )
            ws.column_dimensions[
                get_column_letter(column[0].column)
            ].width = min(max_length + 3, 35)

    # Category profit chart
    ws = wb["Category Profitability"]
    chart = BarChart()
    chart.title = "Profit by Category"
    chart.y_axis.title = "Profit"
    chart.x_axis.title = "Category"
    chart.height = 9
    chart.width = 18

    chart.add_data(
        Reference(ws, min_col=3, min_row=1, max_row=ws.max_row),
        titles_from_data=True
    )
    chart.set_categories(
        Reference(ws, min_col=1, min_row=2, max_row=ws.max_row)
    )
    ws.add_chart(chart, "G2")

    # City revenue chart
    ws = wb["City Performance"]
    chart = BarChart()
    chart.title = "Revenue by City"
    chart.y_axis.title = "Revenue"
    chart.x_axis.title = "City"
    chart.height = 9
    chart.width = 18

    chart.add_data(
        Reference(ws, min_col=2, min_row=1, max_row=ws.max_row),
        titles_from_data=True
    )
    chart.set_categories(
        Reference(ws, min_col=1, min_row=2, max_row=ws.max_row)
    )
    ws.add_chart(chart, "G2")

    # Monthly revenue trend chart
    ws = wb["Monthly Trends"]
    chart = LineChart()
    chart.title = "Monthly Revenue Trend"
    chart.y_axis.title = "Revenue"
    chart.x_axis.title = "Month"
    chart.height = 9
    chart.width = 18

    chart.add_data(
        Reference(ws, min_col=2, min_row=1, max_row=ws.max_row),
        titles_from_data=True
    )
    chart.set_categories(
        Reference(ws, min_col=1, min_row=2, max_row=ws.max_row)
    )
    ws.add_chart(chart, "E2")

    # Sales forecast chart
    ws = wb["Sales Forecast"]

    chart = LineChart()
    chart.title = "Sales Revenue Forecast"
    chart.y_axis.title = "Forecast Revenue"
    chart.x_axis.title = "Month"
    chart.height = 9
    chart.width = 18

    chart.add_data(
        Reference(
            ws,
            min_col=2,
            min_row=1,
            max_row=ws.max_row
        ),
        titles_from_data=True
    )

    chart.set_categories(
        Reference(
            ws,
            min_col=1,
            min_row=2,
            max_row=ws.max_row
        )
    )

    ws.add_chart(chart, "E2")

    wb.save(output)

    # Verify workbook exists and can be opened
    check = load_workbook(output, read_only=True)
    sheet_names = check.sheetnames
    check.close()

    return {
        "status": "success",
        "report_path": str(output),
        "sheets": sheet_names,
        "revenue": round(float(total_revenue), 2),
        "profit": round(float(total_profit), 2),
        "profit_margin_percent": round(float(margin), 2)
    }


if __name__ == "__main__":
    print(generate_ecommerce_report())
