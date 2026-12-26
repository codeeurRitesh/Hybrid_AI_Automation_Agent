from pathlib import Path
import shutil
import pandas as pd

from config import WORKSPACE, MAX_FILE_SIZE
from ecommerce_analytics import analyze_ecommerce
from business_workflow import run_business_workflow
from ecommerce_report import generate_ecommerce_report
from sales_forecasting import forecast_sales

# ---------------------------------------------------------
# TOOL: GET FORECAST METHODOLOGY
# ---------------------------------------------------------

def get_forecast_methodology():
    return {
        "status": "success",
        "algorithm": "Linear Regression",
        "library": "scikit-learn",
        "training_data": "Monthly revenue from delivered orders",
        "revenue_formula": "quantity * unit_price",
        "missing_months": "Filled with zero revenue",
        "forecast_method": (
            "Predict future monthly revenue using a linear "
            "trend fitted to historical monthly revenue"
        ),
        "negative_predictions": "Clipped to zero",
        "growth_calculation": (
            "Percentage change from previous month's revenue"
        ),
        "anomaly_detection": (
            "Historical monthly revenue is flagged if it differs "
            "from the mean by more than 2 standard deviations"
        ),
        "limitations": [
            "Does not model seasonality",
            "Uses a simple linear trend",
            "Long-range forecasts may be unreliable",
            "Missing months are treated as zero revenue"
        ],
        "report_sheets": [
            "Historical Sales",
            "Forecast",
            "Anomalies"
        ],
        "report_location": "reports/sales_forecast.xlsx"
    }


# ---------------------------------------------------------
# TOOL: INSPECT EXCEL WORKBOOK
# ---------------------------------------------------------

def inspect_excel_workbook(path):
    from openpyxl import load_workbook

    relative_path = Path(path)

    if relative_path.parts and relative_path.parts[0].lower() == "reports":
        file_path = (WORKSPACE.parent / relative_path).resolve()

        reports_root = (WORKSPACE.parent / "reports").resolve()

        if reports_root not in file_path.parents:
            return {"error": "Path outside reports folder"}
    else:
        file_path = safe_path(path)

    if not file_path.exists() or not file_path.is_file():
        return {"error": "Excel file not found"}

    if file_path.is_symlink():
        return {"error": "Symbolic links are not allowed"}

    if file_path.suffix.lower() != ".xlsx":
        return {"error": "Only XLSX files are supported"}

    try:
        _check_file_size(file_path)

        workbook = load_workbook(
            file_path,
            read_only=True,
            data_only=True
        )

        sheets = []

        for sheet in workbook.worksheets:
            sheets.append({
                "name": sheet.title,
                "rows": sheet.max_row,
                "columns": sheet.max_column
            })

        workbook.close()

        try:
            display_path = str(file_path.relative_to(WORKSPACE))
        except ValueError:
            display_path = str(relative_path)

        return {
            "status": "success",
            "file_name": file_path.name,
            "relative_path": display_path,
            "absolute_path": str(file_path),
            "sheet_count": len(sheets),
            "sheets": sheets
        }

    except Exception as error:
        return {"error": str(error)}

# ---------------------------------------------------------
# PATH AND FILE SAFETY
# ---------------------------------------------------------

def safe_path(path):
    """
    Resolve a requested path and make sure it stays inside
    the configured workspace.
    """
    root = WORKSPACE.resolve()
    target = (root / str(path)).resolve()

    if target != root and root not in target.parents:
        raise ValueError("Access outside workspace denied.")

    return target


def _check_file_size(file_path):
    if file_path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("File exceeds the 2 MB size limit.")


# ---------------------------------------------------------
# TOOL 1: LIST FILES
# ---------------------------------------------------------

def list_files(subfolder="."):
    folder = safe_path(subfolder)

    if not folder.exists() or not folder.is_dir():
        return {"error": "Folder not found"}

    files = []

    for item in folder.rglob("*"):
        # Do not follow symlinked directories/files.
        if item.is_symlink():
            continue

        if item.is_file():
            files.append(str(item.relative_to(WORKSPACE)))

        if len(files) >= 200:
            break

    return {"files": files, "count": len(files)}


# ---------------------------------------------------------
# TOOL 2: READ A TEXT FILE
# ---------------------------------------------------------

def read_text_file(path):
    file_path = safe_path(path)

    if not file_path.exists() or not file_path.is_file():
        return {"error": "File not found"}

    if file_path.is_symlink():
        return {"error": "Symbolic links are not allowed"}

    try:
        _check_file_size(file_path)
        content = file_path.read_text(encoding="utf-8")
        return {"content": content[:12000]}
    except UnicodeDecodeError:
        return {"error": "Unsupported text encoding"}
    except Exception as error:
        return {"error": str(error)}


# ---------------------------------------------------------
# TOOL 3: ANALYZE A CSV FILE
# ---------------------------------------------------------

def analyze_csv(path):
    file_path = safe_path(path)

    if not file_path.exists() or not file_path.is_file():
        return {"error": "CSV file not found"}

    if file_path.suffix.lower() != ".csv":
        return {"error": "Only CSV files can be analyzed"}

    if file_path.is_symlink():
        return {"error": "Symbolic links are not allowed"}

    try:
        _check_file_size(file_path)
        df = pd.read_csv(file_path)

        if len(df) > 100000:
            return {"error": "CSV exceeds 100,000 rows"}

        numeric = df.select_dtypes(include="number")

        return {
            "rows": int(len(df)),
            "columns": list(df.columns),
            "missing_values": {
                str(column): int(count)
                for column, count in df.isnull().sum().items()
            },
            "numeric_summary": numeric.describe().round(2).to_dict(),
            "sample": df.head(5).to_dict(orient="records")
        }

    except Exception as error:
        return {"error": str(error)}


# ---------------------------------------------------------
# TOOL 4: CREATE A TEXT / MARKDOWN / CSV FILE
# ---------------------------------------------------------

def create_text_file(path, content):
    file_path = safe_path(path)

    if file_path.exists():
        return {"error": "File already exists"}

    if file_path.suffix.lower() not in [".txt", ".md", ".csv"]:
        return {"error": "Only TXT, MD and CSV files are allowed"}

    if not isinstance(content, str):
        return {"error": "Content must be text"}

    if len(content.encode("utf-8")) > MAX_FILE_SIZE:
        return {"error": "Content exceeds 2 MB"}

    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")

        return {
            "success": True,
            "file": str(file_path.relative_to(WORKSPACE))
        }

    except Exception as error:
        return {"error": str(error)}


# ---------------------------------------------------------
# TOOL 5: CREATE A FORMATTED EXCEL REPORT FROM A CSV
# ---------------------------------------------------------

def create_excel_report(csv_path, output_path):
    from openpyxl.chart import BarChart, Reference
    from openpyxl.styles import Font, PatternFill, Alignment

    source = safe_path(csv_path)
    output = safe_path(output_path)

    if not source.exists() or not source.is_file():
        return {"error": "CSV file not found"}

    if source.suffix.lower() != ".csv":
        return {"error": "Input file must be a CSV"}

    if source.is_symlink() or output.is_symlink():
        return {"error": "Symbolic links are not allowed"}

    if output.suffix.lower() != ".xlsx":
        return {"error": "Output file must have an .xlsx extension"}

    if output.exists():
        return {"error": "Output file already exists"}

    try:
        _check_file_size(source)
        df = pd.read_csv(source)

        if df.empty:
            return {"error": "CSV file is empty"}

        if len(df) > 100000:
            return {"error": "CSV exceeds 100,000 rows"}

        required_columns = {"Product", "Sales", "Profit"}
        if not required_columns.issubset(df.columns):
            return {
                "error": (
                    "CSV must contain these columns: "
                    "Product, Sales, Profit"
                )
            }

        df["Sales"] = pd.to_numeric(df["Sales"], errors="raise")
        df["Profit"] = pd.to_numeric(df["Profit"], errors="raise")

        if df["Product"].isna().any():
            return {"error": "Product column contains empty values"}

        summary = (
            df.groupby("Product", as_index=False)
            .agg({"Sales": "sum", "Profit": "sum"})
            .sort_values("Sales", ascending=False)
        )

        if summary.empty:
            return {"error": "No product data found"}

        output.parent.mkdir(parents=True, exist_ok=True)

        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Sales Data", index=False)
            summary.to_excel(
                writer, sheet_name="Product Summary", index=False
            )

            overview = pd.DataFrame({
                "Metric": [
                    "Total Sales",
                    "Total Profit",
                    "Number of Records",
                    "Number of Products",
                    "Top Product"
                ],
                "Value": [
                    float(df["Sales"].sum()),
                    float(df["Profit"].sum()),
                    int(len(df)),
                    int(summary["Product"].nunique()),
                    str(summary.iloc[0]["Product"])
                ]
            })
            overview.to_excel(
                writer, sheet_name="Overview", index=False
            )

            workbook = writer.book

            for sheet in workbook.worksheets:
                sheet.freeze_panes = "A2"
                sheet.auto_filter.ref = sheet.dimensions

                for cell in sheet[1]:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill(
                        fill_type="solid", fgColor="1F4E78"
                    )
                    cell.alignment = Alignment(horizontal="center")

                for column in sheet.columns:
                    max_length = max(
                        len(str(cell.value or "")) for cell in column
                    )
                    sheet.column_dimensions[
                        column[0].column_letter
                    ].width = min(max_length + 3, 35)

            chart = BarChart()
            chart.type = "col"
            chart.style = 10
            chart.title = "Product-wise Sales"
            chart.y_axis.title = "Sales"
            chart.x_axis.title = "Product"

            data = Reference(
                workbook["Product Summary"],
                min_col=2,
                min_row=1,
                max_row=len(summary) + 1
            )
            categories = Reference(
                workbook["Product Summary"],
                min_col=1,
                min_row=2,
                max_row=len(summary) + 1
            )

            chart.add_data(data, titles_from_data=True)
            chart.set_categories(categories)
            workbook["Product Summary"].add_chart(chart, "E2")

        return {
            "success": True,
            "file": str(output.relative_to(WORKSPACE)),
            "total_sales": float(df["Sales"].sum()),
            "total_profit": float(df["Profit"].sum()),
            "top_product": str(summary.iloc[0]["Product"])
        }

    except Exception as error:
        # Remove a partial output if report creation failed.
        try:
            if output.exists():
                output.unlink()
        except Exception:
            pass
        return {"error": str(error)}



# ---------------------------------------------------------
# TOOL 6: PREVIEW FILE ORGANIZATION
# This tool only previews. It does not move or delete files.
# ---------------------------------------------------------

FILE_CATEGORIES = {
    "PDFs": {".pdf"},
    "Images": {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg"},
    "Excel": {".xlsx", ".xls", ".xlsm", ".csv"},
    "Word": {".doc", ".docx", ".rtf"},
    "Text": {".txt", ".md", ".log"},
    "Presentations": {".ppt", ".pptx"},
}


def _category_for_file(file_path):
    extension = file_path.suffix.lower()

    for category, extensions in FILE_CATEGORIES.items():
        if extension in extensions:
            return category

    return "Other"


def preview_file_organization(subfolder="."):
    folder = safe_path(subfolder)

    if not folder.exists() or not folder.is_dir():
        return {"error": "Folder not found"}

    if folder.is_symlink():
        return {"error": "Symbolic links are not allowed"}

    plan = {}
    for item in folder.iterdir():
        if item.is_symlink() or not item.is_file():
            continue

        category = _category_for_file(item)
        plan.setdefault(category, []).append(item.name)

    return {
        "preview_only": True,
        "message": "No files have been moved. Review this plan before organizing.",
        "folder": str(folder.relative_to(WORKSPACE)) if folder != WORKSPACE else ".",
        "plan": plan,
        "total_files": sum(len(names) for names in plan.values())
    }


# ---------------------------------------------------------
# TOOL 7: ORGANIZE FILES
# Moves files only after explicit confirmation.
# Existing destination files are skipped, never overwritten.
# ---------------------------------------------------------

def organize_files(subfolder=".", confirm=False):
    if confirm is not True:
        return {
            "error": "No files moved. Set confirm=true only after reviewing the preview."
        }

    folder = safe_path(subfolder)

    if not folder.exists() or not folder.is_dir():
        return {"error": "Folder not found"}

    if folder.is_symlink():
        return {"error": "Symbolic links are not allowed"}

    moved = []
    skipped = []

    try:
        # Snapshot direct child files only; do not recursively reorganize.
        files_to_move = [
            item for item in folder.iterdir()
            if item.is_file() and not item.is_symlink()
        ]

        for item in files_to_move:
            category = _category_for_file(item)
            destination_folder = folder / category
            destination = destination_folder / item.name

            if destination.exists():
                skipped.append({
                    "file": item.name,
                    "reason": "A file with this name already exists in the destination"
                })
                continue

            destination_folder.mkdir(parents=True, exist_ok=True)
            shutil.move(str(item), str(destination))

            moved.append({
                "file": item.name,
                "category": category,
                "new_location": str(destination.relative_to(WORKSPACE))
            })

        return {
            "success": True,
            "moved_count": len(moved),
            "skipped_count": len(skipped),
            "moved": moved,
            "skipped": skipped
        }

    except Exception as error:
        return {
            "error": str(error),
            "moved_before_error": moved,
            "skipped_before_error": skipped
        }


# ---------------------------------------------------------
# AI TOOL DEFINITIONS
# These schemas tell the model which Python functions it
# can request. The agent executes them through execute_tool.
# ---------------------------------------------------------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files inside the permitted workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subfolder": {
                        "type": "string",
                        "description": "Workspace folder to list. Use . for the workspace root."
                    }
                },
                "required": ["subfolder"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_text_file",
            "description": "Read a UTF-8 text file inside the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative path of the text file inside the workspace."
                    }
                },
                "required": ["path"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_csv",
            "description": "Analyze a CSV file and return its columns, row count, missing values, numeric summary and sample rows.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative path of the CSV file inside the workspace."
                    }
                },
                "required": ["path"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_text_file",
            "description": "Create a new TXT, Markdown or CSV file inside the workspace. It will not overwrite an existing file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative output path inside the workspace."
                    },
                    "content": {
                        "type": "string",
                        "description": "Text content to write into the new file."
                    }
                },
                "required": ["path", "content"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_excel_report",
            "description": "Create a formatted Excel sales report from a CSV containing Product, Sales and Profit columns. Saves a new XLSX file inside the workspace and does not overwrite existing files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "csv_path": {
                        "type": "string",
                        "description": "Relative path to the source CSV inside the workspace, for example sales.csv."
                    },
                    "output_path": {
                        "type": "string",
                        "description": "Relative path for the new XLSX report inside the workspace, for example sales_report.xlsx."
                    }
                },
                "required": ["csv_path", "output_path"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "preview_file_organization",
            "description": "Preview how direct files in a workspace folder would be grouped by file type. This tool does not move any files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subfolder": {
                        "type": "string",
                        "description": "Workspace folder to preview. Use . for the workspace root."
                    }
                },
                "required": ["subfolder"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "organize_files",
            "description": "Move direct files in a workspace folder into category folders. Only call after the user has reviewed the preview and explicitly asked to proceed. Existing files are never overwritten.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subfolder": {
                        "type": "string",
                        "description": "Workspace folder to organize. Use . for the workspace root."
                    },
                    "confirm": {
                        "type": "boolean",
                        "description": "Must be true only after the user explicitly approves moving files."
                    }
                },
                "required": ["subfolder", "confirm"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_ecommerce",
            "description": (
                "Analyze the complete e-commerce datasets. "
                "Use this tool for questions about overall business "
                "performance, top products, city sales, monthly sales, "
                "category profit, top customers and returns."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "analysis_type": {
                        "type": "string",
                        "enum": [
                            "overview",
                            "top_products",
                            "city_sales",
                            "monthly_sales",
                            "category_profit",
                            "top_customers",
                            "returns"
                        ],
                        "description": "The type of e-commerce analysis to perform."
                    },
                    "top_n": {
                        "type": "integer",
                        "description": "Number of top results to return. Default 10."
                    }
                },
                "required": ["analysis_type"],
                "additionalProperties": False
            }
        }
    },
    {
    "type": "function",
    "function": {
        "name": "generate_ecommerce_report",
        "description": "Generate a professional multi-sheet Excel business report from all e-commerce datasets. Includes executive dashboard, category profitability, city performance, top products, monthly trends, charts, and recommendations. Call this tool when the user requests an e-commerce business report.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "run_business_workflow",
        "description": "Run a complete e-commerce business intelligence workflow. Automatically analyzes overall business performance, category profitability, city sales, and generates a professional Excel report with charts and recommendations. Use this tool when the user requests a complete business analysis or end-to-end business report.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        }
    }
},
    {
        "type": "function",
        "function": {
            "name": "forecast_sales",
            "description": "Analyze historical e-commerce sales, forecast future monthly sales, detect unusual sales months, and generate an Excel forecast report. Use this tool when the user asks for sales forecasting or anomaly detection.",
            "parameters": {
                "type": "object",
                "properties": {
                    "forecast_months": {
                        "type": "integer",
                        "description": "Number of future months to forecast. Default is 3."
                    }
                },
                "required": [],
                "additionalProperties": False
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "inspect_excel_workbook",
            "description": (
                "Inspect an existing Excel XLSX workbook. "
                "Return its exact file path, worksheet names, "
                "worksheet count, and dimensions. "
                "Use this tool when the user asks about Excel "
                "report sheets or workbook contents."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "Relative workbook path inside workspace. "
                            "Example: reports/ecommerce_business_report.xlsx"
                        )
                    }
                },
                "required": ["path"],
                "additionalProperties": False
            }
        }
    },
        {
        "type": "function",
        "function": {
            "name": "get_forecast_methodology",
            "description": (
                "Return the actual sales forecasting algorithm, "
                "training data, revenue formula, growth calculation, "
                "anomaly detection method, limitations, and report details. "
                "Use this tool when the user asks how forecasting works "
                "or what methodology the sales forecast uses."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False
            }
        }
    },

]


# ---------------------------------------------------------
# TOOL EXECUTION
# ---------------------------------------------------------


def execute_tool(name, arguments):
    available_tools = {
        "list_files": list_files,
        "read_text_file": read_text_file,
        "analyze_csv": analyze_csv,
        "create_text_file": create_text_file,
        "create_excel_report": create_excel_report,
        "preview_file_organization": preview_file_organization,
        "organize_files": organize_files,
        "analyze_ecommerce": analyze_ecommerce,
        "generate_ecommerce_report": generate_ecommerce_report,
        "run_business_workflow": run_business_workflow,
        "forecast_sales": lambda forecast_months=3: forecast_sales(forecast_months),
        "inspect_excel_workbook": inspect_excel_workbook,
        "get_forecast_methodology": get_forecast_methodology,
    }

    if name not in available_tools:
        return {"error": "Tool not allowed"}

    try:
        if not isinstance(arguments, dict):
            return {"error": "Tool arguments must be a JSON object"}

        return available_tools[name](**arguments)

    except Exception as error:
        return {"error": str(error)}

