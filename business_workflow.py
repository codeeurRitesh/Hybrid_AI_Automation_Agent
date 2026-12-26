

def run_business_workflow():

    from tools import execute_tool

    print("\n" + "=" * 55)
    print("      AI BUSINESS INTELLIGENCE WORKFLOW")
    print("=" * 55)

    results = {}

    # Step 1: Business analysis
    steps = [
        ("overview", "Business overview"),
        ("category_profit", "Category profitability"),
        ("city_sales", "City performance"),
    ]

    for analysis_type, label in steps:
        print(f"\nAnalyzing {label}...")

        results[analysis_type] = execute_tool(
            "analyze_ecommerce",
            {"analysis_type": analysis_type}
        )

    # Step 2: Sales forecasting and anomaly detection
    print("\nForecasting future sales and detecting anomalies...")

    results["sales_forecast"] = execute_tool(
        "forecast_sales",
        {"forecast_months": 3}
    )

    # Step 3: Generate Excel report
    print("\nGenerating professional Excel business report...")

    results["report"] = execute_tool(
        "generate_ecommerce_report",
        {}
    )

    print("\n" + "=" * 55)
    print("      BUSINESS INTELLIGENCE WORKFLOW COMPLETED")
    print("=" * 55)

    for name, result in results.items():
        print(f"\n{name.upper()}:")
        print(result)

    return results


if __name__ == "__main__":
    run_business_workflow()
