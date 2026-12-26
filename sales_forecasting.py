

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from pathlib import Path
from datetime import datetime


def forecast_sales(forecast_months=3):

    if not isinstance(forecast_months, int) or forecast_months < 1:
        return {
            "status": "error",
            "message": "forecast_months must be a positive integer."
        }

    base_path = Path(__file__).parent
    data_path = base_path / "workspace" / "ecommerce_data"

    orders = pd.read_csv(data_path / "orders.csv")
    items = pd.read_csv(data_path / "order_items.csv")

    # Keep delivered orders only
    orders = orders[
        orders["order_status"] == "Delivered"
    ].copy()

    # Join orders with order items
    data = items.merge(
        orders[["order_id", "order_date"]],
        on="order_id"
    )

    # Calculate monthly revenue
    data["revenue"] = data["quantity"] * data["unit_price"]
    data["order_date"] = pd.to_datetime(data["order_date"])
    data["month"] = data["order_date"].dt.to_period("M")

    monthly_sales = data.groupby("month")["revenue"].sum()
    monthly_sales = monthly_sales.sort_index()

    if len(monthly_sales) < 2:
        return {
            "status": "error",
            "message": "Not enough historical months to forecast."
        }

    # Fill missing months with zero revenue
    complete_months = pd.period_range(
        start=monthly_sales.index.min(),
        end=monthly_sales.index.max(),
        freq="M"
    )

    monthly_sales = monthly_sales.reindex(
        complete_months,
        fill_value=0
    )

    # Prepare machine learning data
    X = np.arange(len(monthly_sales)).reshape(-1, 1)
    y = monthly_sales.values

    # Train linear regression model
    model = LinearRegression()
    model.fit(X, y)

    # Determine current month
    current_month = pd.Period(datetime.now().strftime("%Y-%m"), freq="M")

    # Forecast starts from the month after the current month
    forecast_start = current_month + 1

    # Calculate how far ahead the forecast must extend
    months_ahead = (
        forecast_start - monthly_sales.index[-1]
    ).n

    # Forecast through the requested future months
    total_steps = months_ahead + forecast_months - 1

    future_X = np.arange(
        len(monthly_sales),
        len(monthly_sales) + total_steps + 1
    ).reshape(-1, 1)

    predictions = model.predict(future_X)

    # Keep forecast values non-negative
    predictions = np.maximum(predictions, 0)

    future_dates = pd.period_range(
        start=forecast_start,
        periods=forecast_months,
        freq="M"
    )

    forecast_values = predictions[-forecast_months:]

    forecast = pd.DataFrame({
        "Month": future_dates.astype(str),
        "Forecast_Revenue": forecast_values.round(2)
    })

    # Calculate month-to-month growth
    previous_revenue = monthly_sales.iloc[-1]

    growth_rates = []

    for revenue in forecast["Forecast_Revenue"]:
        if previous_revenue != 0:
            growth = (
                (revenue - previous_revenue)
                / previous_revenue
            ) * 100
        else:
            growth = None

        growth_rates.append(
            round(growth, 2) if growth is not None else None
        )

        previous_revenue = revenue

    forecast["Monthly_Growth_Pct"] = growth_rates

    # Detect unusual historical sales
    mean_sales = monthly_sales.mean()
    std_sales = monthly_sales.std()

    if std_sales > 0:
        anomalies = monthly_sales[
            abs(monthly_sales - mean_sales) > 2 * std_sales
        ]
    else:
        anomalies = monthly_sales.iloc[0:0]

    anomaly_report = pd.DataFrame({
        "Month": anomalies.index.astype(str),
        "Actual_Revenue": anomalies.values.round(2)
    })

    # Save report
    output_path = base_path / "reports"
    output_path.mkdir(exist_ok=True)

    report_file = output_path / "sales_forecast.xlsx"

    with pd.ExcelWriter(report_file) as writer:

        monthly_sales.to_frame(
            "Actual_Revenue"
        ).to_excel(
            writer,
            sheet_name="Historical Sales"
        )

        forecast.to_excel(
            writer,
            sheet_name="Forecast",
            index=False
        )

        anomaly_report.to_excel(
            writer,
            sheet_name="Anomalies",
            index=False
        )

    return {
        "status": "success",
        "last_actual_month": str(monthly_sales.index[-1]),
        "forecast_start": str(forecast_start),
        "forecast": forecast.to_dict(orient="records"),
        "anomalies": anomaly_report.to_dict(orient="records"),
        "report_path": str(report_file)
    }


if __name__ == "__main__":
    result = forecast_sales()
    print(result)
