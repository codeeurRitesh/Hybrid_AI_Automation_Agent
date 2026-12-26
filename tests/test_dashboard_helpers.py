import tempfile
import unittest
from pathlib import Path

from dashboard_helpers import build_workflow_plan, get_reports


class DashboardHelperTests(unittest.TestCase):
    def test_ecommerce_report_plan_is_explicitly_conditional(self):
        plan = build_workflow_plan(
            "Analyze my ecommerce dataset and generate a business report"
        )

        self.assertIn("run_business_workflow", plan["tools"])
        self.assertIn("generate_ecommerce_report", plan["tools"])
        self.assertTrue(any("category and city performance" in step for step in plan["steps"]))
        self.assertIn(".xlsx", plan["formats"])
        self.assertIn("if successfully generated", plan["deliverables"])

    def test_forecast_preview_selects_forecasting_tool(self):
        plan = build_workflow_plan("Forecast sales for the next 3 months")

        self.assertEqual(plan["tools"], ["forecast_sales"])
        self.assertIn(".xlsx", plan["formats"])

    def test_report_list_ignores_nested_workspace_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            reports_dir = Path(temp_dir)
            (reports_dir / "business.xlsx").touch()
            nested_workspace = reports_dir / "workspace"
            nested_workspace.mkdir()
            (nested_workspace / "sample.txt").touch()

            reports = get_reports(reports_dir)

        self.assertEqual([item["path"].name for item in reports], ["business.xlsx"])


if __name__ == "__main__":
    unittest.main()
