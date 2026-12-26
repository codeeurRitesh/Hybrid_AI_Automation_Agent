import hashlib
import html
import io
import re
from contextlib import redirect_stdout
from datetime import datetime

import streamlit as st

from agent import run_agent
from config import (
    APINEX_MODEL,
    LOCAL_MODEL,
    REPORTS_DIR,
    WORKSPACE,
)
from dashboard_helpers import (
    build_workflow_plan,
    file_snapshot,
    get_recent_files,
    get_reports,
)


st.set_page_config(
    page_title="Hybrid AI Automation Agent",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def apply_styles():
    st.html(
        """
        <style>
        .eyebrow {
            color: #76d6c1;
            font-size: .72rem;
            font-weight: 700;
            letter-spacing: .12em;
            text-transform: uppercase;
        }
        .subtle { color: #9aa6b2; font-size: .87rem; }
        .panel {
            padding: 1.15rem 1.2rem;
            border: 1px solid #252c34;
            border-radius: 12px;
            background: linear-gradient(145deg, #14191f, #0f1217);
        }
        .plan-label {
            display: inline-block;
            margin-bottom: .6rem;
            padding: .22rem .48rem;
            border: 1px solid rgba(118,214,193,.35);
            border-radius: 5px;
            color: #76d6c1;
            font-size: .69rem;
            font-weight: 700;
            letter-spacing: .1em;
        }
        .plan-title { margin: .2rem 0 .45rem; color: #edf2f6; font-size: .95rem; font-weight: 650; }
        .plan-copy { color: #c1cbd4; font-size: .84rem; line-height: 1.55; }
        .plan-list { margin: .3rem 0 .85rem; padding-left: 1.35rem; color: #c9d1d9; }
        .plan-list li { margin: .36rem 0; font-size: .82rem; line-height: 1.45; }
        .chip {
            display: inline-block;
            margin: .18rem .22rem .18rem 0;
            padding: .24rem .48rem;
            border: 1px solid #2a333c;
            border-radius: 5px;
            color: #c2ccd5;
            font-size: .74rem;
            background: #11161b;
        }
        .status-pill {
            display: inline-block;
            padding: .28rem .58rem;
            border: 1px solid #34413f;
            border-radius: 99px;
            color: #b6c9c4;
            background: #111a18;
            font-size: .75rem;
            font-weight: 650;
        }
        .st-key-task_input textarea {
            min-height: 126px;
            font-size: .96rem;
            line-height: 1.6;
        }
        .st-key-run_task button {
            min-height: 2.75rem;
        }
        </style>
        """
    )


def render_plan(plan):
    steps = "".join(
        f"<li>{html.escape(step)}</li>" for step in plan["steps"]
    )
    tools = "".join(
        f'<span class="chip">{html.escape(tool)}</span>'
        for tool in plan["tools"]
    ) or '<span class="plan-copy">Agent selects tools based on the request.</span>'
    formats = ", ".join(plan["formats"]) if plan["formats"] else "Not specified"
    objective = html.escape(plan["objective"])
    deliverables = html.escape(plan["deliverables"])
    formats = html.escape(formats)
    complexity = html.escape(plan["complexity"])
    st.html(
        f"""
        <div class="panel">
          <span class="plan-label">PLAN · EXPECTED, NOT RESULTS</span>
          <div class="plan-title">Task objective</div>
          <div class="plan-copy">{objective}</div>
          <div class="plan-title" style="margin-top:1rem">Planned steps</div>
          <ol class="plan-list">{steps}</ol>
          <div class="plan-title">Likely tools</div>
          <div style="margin-bottom:.75rem">{tools}</div>
          <div class="plan-title">Expected deliverables</div>
          <div class="plan-copy">{deliverables}</div>
          <div class="plan-title" style="margin-top:.75rem">Expected formats</div>
          <div class="plan-copy">{formats}</div>
          <div class="plan-title" style="margin-top:.75rem">Estimated complexity</div>
          <div class="plan-copy">{complexity}</div>
          <p class="subtle" style="margin:1rem 0 0">
            This is a planning estimate only. Actual steps and outputs depend on agent execution.
          </p>
        </div>
        """
    )


def render_run_result(run):
    st.divider()
    st.markdown("## Latest execution")

    status_color = {
        "Success": "#76d6c1",
        "Partial Success": "#e6bd77",
        "Failed": "#f08c86",
    }.get(run["status"], "#aab4be")
    st.html(
        f'<span class="status-pill" style="color:{status_color};'
        f'border-color:{status_color}55">{run["status"]}</span>'
        f'&nbsp;&nbsp;<span class="subtle">{run["provider"]} · '
        f'{run["timestamp"]}</span>'
    )

    if run["error"]:
        st.error(run["error"])

    st.markdown("### Agent response")
    st.markdown(run["response"])

    st.markdown("### Tools executed")
    if run["tools"]:
        st.write(" · ".join(f"`{name}`" for name in run["tools"]))
        st.caption(
            "The agent returns a final response but does not expose structured "
            "tool results or per-tool success states; only executed tool names "
            "from its trace are shown."
        )
    else:
        st.caption("No tool calls were reported by the agent execution trace.")

    if run["warnings"]:
        st.markdown("### Warnings")
        for warning in run["warnings"]:
            st.warning(warning)

    st.markdown("### Files created or updated during this run")
    if not run["files"]:
        st.caption("No new or modified workspace/report files were detected.")
    for item in run["files"]:
        left, right = st.columns([4, 1])
        left.write(f"`{item['change']}` · `{item['path']}`")
        if item["downloadable"]:
            try:
                data = item["absolute_path"].read_bytes()
                digest = hashlib.sha1(str(item["absolute_path"]).encode()).hexdigest()[:10]
                right.download_button(
                    "Download",
                    data=data,
                    file_name=item["absolute_path"].name,
                    key=f"run_download_{digest}",
                        width="stretch",
                )
            except OSError as error:
                right.caption(f"Unavailable: {error}")


def render_recent_history(history):
    if not history:
        st.caption("Tasks you run in this session will appear here.")
        return
    for item in history[:5]:
        label = f"{item['status']}  ·  {item['timestamp']}  ·  {item['task'][:72]}"
        with st.expander(label, expanded=False):
            st.caption(item["provider"])
            st.markdown(item["response"])


apply_styles()

if "task_history" not in st.session_state:
    st.session_state.task_history = []
if "last_run" not in st.session_state:
    st.session_state.last_run = None
if "execution_status" not in st.session_state:
    st.session_state.execution_status = "Ready"

header, provider_column = st.columns([5, 2])
with header:
    st.html('<div class="eyebrow">AI AUTOMATION WORKSPACE</div>')
    st.title("Hybrid AI Automation Agent")
    st.html(
        '<p class="subtle">Plan clearly. Run with your chosen model. '
        'Review the real outputs.</p>'
    )
with provider_column:
    st.html("<div style='height:.35rem'></div>")
    st.html('<div class="eyebrow">PROVIDER</div>')
    provider_choice = st.segmented_control(
        "AI provider",
        ["Local AI", "Cloud AI"],
        default="Local AI",
        label_visibility="collapsed",
        key="provider_choice",
    )
    provider_choice = provider_choice or "Local AI"
    provider = "local" if provider_choice == "Local AI" else "cloud"
    model_name = LOCAL_MODEL if provider == "local" else APINEX_MODEL
    status_text = st.session_state.execution_status.upper()
    st.html(
        f'<span class="status-pill">{status_text}</span>'
        f'&nbsp; <span class="subtle">{html.escape(model_name)}</span>'
    )

st.markdown("### Start with a task")
st.caption("Choose a starting point or describe a custom workflow.")
suggestions = [
    (
        "Ecommerce business report",
        "Analyze my ecommerce dataset and generate a business report",
        ":material/analytics:",
    ),
    (
        "Sales forecast",
        "Forecast sales for the next 3 months and summarize unusual trends",
        ":material/trending_up:",
    ),
    (
        "Workspace overview",
        "List the files in my workspace and summarize the available datasets",
        ":material/folder_open:",
    ),
]
suggestion_columns = st.columns(3)
for column, (label, prompt, icon) in zip(suggestion_columns, suggestions):
    with column:
        if st.button(label, icon=icon, width="stretch", key=f"suggest_{label}"):
            st.session_state.task_input = prompt
            st.rerun()

task_column, plan_column = st.columns([1.12, 0.88], gap="large")
with task_column:
    st.markdown("### Your task")
    user_request = st.text_area(
        "Describe what you want the agent to do",
        key="task_input",
        placeholder="For example: Analyze my ecommerce dataset and generate a business report.",
        label_visibility="collapsed",
        height=142,
    )
    run_clicked = st.button(
        "Run task",
        type="primary",
        icon=":material/play_arrow:",
        width="stretch",
        key="run_task",
    )
with plan_column:
    st.markdown("### Expected workflow preview")
    render_plan(build_workflow_plan(user_request))

if run_clicked:
    if not user_request.strip():
        st.warning("Enter a task before running the agent.")
    else:
        before_snapshot = {}
        snapshot_available = False
        warnings = []
        try:
            before_snapshot = file_snapshot(WORKSPACE, REPORTS_DIR)
            snapshot_available = True
        except OSError as error:
            warnings.append(f"Could not capture the pre-run file snapshot: {error}")

        captured_output = io.StringIO()
        response = ""
        error_text = ""
        with st.status(
            f"Running with {provider_choice}…",
            expanded=True,
        ) as execution:
            try:
                with redirect_stdout(captured_output):
                    response = run_agent(user_request.strip(), provider)
                response = str(response or "The agent returned no final response.")
                if "Maximum tool execution rounds reached" in response:
                    status = "Partial Success"
                    warnings.append(
                        "The agent reached its configured tool-round limit before completing the workflow."
                    )
                elif response == "The agent returned no final response.":
                    status = "Partial Success"
                else:
                    status = "Success"
                execution.update(label=f"Agent run finished · {status}", state="complete")
            except Exception as error:
                error_text = f"{type(error).__name__}: {error}"
                response = "The agent could not complete this task."
                status = "Failed"
                execution.update(label="Agent run failed", state="error")

        try:
            after_snapshot = file_snapshot(WORKSPACE, REPORTS_DIR)
            changed_paths = []
            for path, metadata in after_snapshot.items():
                if not snapshot_available:
                    break
                previous = before_snapshot.get(path)
                if previous is None:
                    change = "Created"
                elif previous != metadata:
                    change = "Updated"
                else:
                    continue
                absolute_path = metadata["path"]
                changed_paths.append(
                    {
                        "path": metadata["display_path"],
                        "absolute_path": absolute_path,
                        "change": change,
                        "downloadable": absolute_path.suffix.lower()
                        in {".xlsx", ".csv", ".pdf", ".txt", ".md"},
                    }
                )
        except OSError as error:
            changed_paths = []
            warnings.append(f"Could not verify files after execution: {error}")

        tool_names = list(
            dict.fromkeys(
                re.findall(
                    r"Executing:\s*([A-Za-z_][A-Za-z0-9_]*)",
                    captured_output.getvalue(),
                )
            )
        )
        record = {
            "task": user_request.strip(),
            "provider": provider_choice,
            "timestamp": datetime.now().astimezone().strftime("%b %d, %Y · %H:%M"),
            "status": status,
            "response": response,
            "error": error_text,
            "warnings": warnings,
            "tools": tool_names,
            "files": changed_paths,
        }
        st.session_state.last_run = record
        st.session_state.execution_status = status
        st.session_state.task_history.insert(0, record)
        st.session_state.task_history = st.session_state.task_history[:10]
        st.rerun()

if st.session_state.last_run:
    render_run_result(st.session_state.last_run)

st.divider()
st.markdown("## Workspace")
workspace_column, reports_column, history_column = st.columns([1, 1, 1.15], gap="large")

with workspace_column:
    st.markdown("### Files")
    try:
        workspace_files, workspace_count = get_recent_files(WORKSPACE, limit=7)
        st.metric("Workspace files", workspace_count)
        if workspace_files:
            for path in workspace_files:
                st.text(path)
        else:
            st.caption("No files found in the workspace.")
        st.caption(f"Location: `{WORKSPACE}`")
    except OSError as error:
        st.error(f"Unable to read the workspace: {error}")

with reports_column:
    st.markdown("### Generated reports")
    try:
        report_files = get_reports(REPORTS_DIR)
        st.metric("Available reports", len(report_files))
        if not report_files:
            st.caption("Reports created by completed workflows will appear here.")
        elif len(report_files) > 8:
            st.caption("Showing the 8 most recently modified reports.")
        for report in report_files[:8]:
            try:
                st.download_button(
                    f"Download · {report['display_path']}",
                    data=report["path"].read_bytes(),
                    file_name=report["path"].name,
                    key=f"report_{hashlib.sha1(str(report['path']).encode()).hexdigest()[:10]}",
                    width="stretch",
                )
            except OSError as error:
                st.warning(f"Could not load {report['display_path']}: {error}")
    except OSError as error:
        st.error(f"Unable to read reports: {error}")

with history_column:
    st.markdown("### Recent tasks")
    render_recent_history(st.session_state.task_history)

st.caption(f"Workspace: {WORKSPACE} · Reports: {REPORTS_DIR}")
