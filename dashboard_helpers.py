from pathlib import Path


REPORT_EXTENSIONS = {".xlsx", ".csv", ".pdf", ".txt", ".md"}


def build_workflow_plan(user_request):
    """Create an explicitly hypothetical preview from task wording."""
    task = (user_request or "").strip()
    lowered = task.lower()
    is_ecommerce = any(
        word in lowered for word in ("ecommerce", "e-commerce", "shop", "orders", "products")
    )
    wants_forecast = any(
        word in lowered for word in ("forecast", "predict", "anomaly", "future sales")
    )
    wants_organizing = any(
        word in lowered for word in ("organize", "organise", "sort files", "file organization")
    )
    wants_report = any(
        word in lowered for word in ("report", "excel", "workbook", "business")
    )
    mentions_dataset = any(
        word in lowered for word in ("dataset", "data", "csv", "sales")
    )

    if not task:
        return {
            "objective": "Your task objective will appear here.",
            "steps": ["Describe a task to generate a planning preview."],
            "tools": [],
            "deliverables": "To be determined from the task.",
            "formats": [],
            "complexity": "Not estimated",
        }

    if is_ecommerce and wants_report:
        objective = "Analyze the available ecommerce data and prepare a business report."
        steps = [
            "Locate the relevant ecommerce datasets.",
            "Analyze sales and profit from the available data.",
            "Calculate category and city performance where the datasets support it.",
            "Generate a multi-sheet Excel business report if the workflow succeeds.",
        ]
        tools = [
            "list_files",
            "run_business_workflow",
            "generate_ecommerce_report",
        ]
        deliverables = (
            "Business analysis and a multi-sheet Excel report, if successfully generated."
        )
        formats = [".xlsx"]
        complexity = "High · multi-dataset analysis and report generation"
    elif wants_forecast:
        objective = "Analyze historical sales and prepare the requested forecast."
        steps = [
            "Locate the relevant historical sales data.",
            "Run the requested forecast and review any reported anomalies.",
            "Summarize the forecast and verify any generated output.",
        ]
        tools = ["forecast_sales"]
        if is_ecommerce:
            tools.insert(0, "list_files")
        deliverables = "Forecast summary and, if successfully generated, a forecast workbook."
        formats = [".xlsx"]
        complexity = "Medium · data analysis and forecasting"
    elif wants_organizing:
        objective = "Review workspace files and organize them only as requested."
        steps = [
            "Inspect files in the requested workspace location.",
            "Preview the proposed file grouping.",
            "Move files only when the request explicitly authorizes organization.",
        ]
        tools = ["list_files", "preview_file_organization"]
        if any(word in lowered for word in ("organize", "organise")):
            tools.append("organize_files")
        deliverables = "A file inventory or organization result; no report is assumed."
        formats = []
        complexity = "Low · file management"
    elif wants_report and mentions_dataset:
        objective = "Analyze the requested dataset and prepare a suitable report."
        steps = [
            "Locate the relevant dataset.",
            "Inspect and analyze the available data.",
            "Prepare the requested report if supported by the data and tools.",
        ]
        tools = ["list_files", "analyze_csv"]
        if "excel" in lowered or "workbook" in lowered:
            tools.append("create_excel_report")
        deliverables = "Analysis summary and the requested report, if supported and successfully created."
        formats = [".xlsx"] if "excel" in lowered or "workbook" in lowered else ["As requested"]
        complexity = "Medium · data analysis and reporting"
    elif mentions_dataset:
        objective = "Inspect and analyze the requested workspace data."
        steps = [
            "Locate the relevant data files.",
            "Inspect the data structure and available values.",
            "Summarize findings relevant to the request.",
        ]
        tools = ["list_files", "analyze_csv"]
        deliverables = "A response grounded in the data available to the agent."
        formats = []
        complexity = "Medium · data inspection and analysis"
    else:
        objective = "Complete the requested task using the available automation tools."
        steps = [
            "Interpret the objective and identify relevant workspace context.",
            "Select and execute suitable registered tools, if needed.",
            "Summarize the verified outcome and any limitations.",
        ]
        tools = []
        deliverables = "A task response based on the actual execution outcome."
        formats = []
        complexity = "To be determined from the task"

    return {
        "objective": objective,
        "steps": steps,
        "tools": tools,
        "deliverables": deliverables,
        "formats": formats,
        "complexity": complexity,
    }


def _iter_files(root):
    root = Path(root)
    if not root.exists():
        return
    for path in root.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        yield path


def file_snapshot(*roots):
    """Return file metadata used to verify run-created or modified files."""
    snapshot = {}
    for root in roots:
        root = Path(root)
        if not root.exists():
            continue
        for path in _iter_files(root):
            stat = path.stat()
            try:
                display_path = str(path.relative_to(root))
            except ValueError:
                display_path = str(path)
            snapshot[path.resolve()] = {
                "path": path.resolve(),
                "display_path": display_path,
                "modified": stat.st_mtime_ns,
                "size": stat.st_size,
            }
    return snapshot


def get_recent_files(root, limit=7):
    files = []
    for path in _iter_files(root):
        files.append((path.stat().st_mtime_ns, path))
    files.sort(reverse=True, key=lambda item: item[0])
    return [
        str(path.relative_to(root))
        for _, path in files[:limit]
    ], len(files)


def get_reports(root):
    root = Path(root)
    reports = []
    if not root.exists():
        return reports
    for path in root.iterdir():
        if (
            path.is_symlink()
            or not path.is_file()
            or path.suffix.lower() not in REPORT_EXTENSIONS
        ):
            continue
        reports.append((path.stat().st_mtime_ns, path))
    reports.sort(reverse=True, key=lambda item: item[0])
    return [
        {
            "path": path,
            "display_path": str(path.relative_to(root)),
        }
        for _, path in reports
    ]
