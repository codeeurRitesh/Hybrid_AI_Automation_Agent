# Hybrid AI Automation Agent

A Python-based AI agent for workspace and business-data tasks, with a Streamlit dashboard and a React frontend. The agent can use either a local Ollama model or a cloud model through an OpenAI-compatible APInex endpoint.

## Features

- Chat with the agent through the Streamlit app or React frontend.
- Choose local Ollama or cloud APInex as the model provider.
- Analyze business data, generate reports, and work with files in the configured workspace.
- Use the FastAPI backend to serve the frontend and other clients.

## Requirements

- Python 3.10 or newer
- Node.js and npm (for the React frontend)
- Ollama with the configured local model, or an APInex API key for cloud use

## Setup

Create and activate a virtual environment from the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the Python dependencies:

```bash
python -m pip install -r workspace/requirements.txt
```

Create a `.env` file in the repository root for optional provider and workspace settings:

```dotenv
APINEX_API_KEY=your_api_key
APINEX_BASE_URL=https://api.apinex.bond/v1
APINEX_MODEL=free/gpt-6-luna
LOCAL_MODEL=qwen3:4b
AGENT_WORKSPACE=workspace
```

The cloud provider requires a valid `APINEX_API_KEY`. For local use, install and start Ollama and make sure the model named by `LOCAL_MODEL` is available. The local OpenAI-compatible endpoint defaults to `http://localhost:11434/v1`.

Keep real credentials in `.env`; it is ignored by Git and should never be committed.

## Run the Streamlit app

From the repository root:

```bash
streamlit run app.py
```

## Run the React frontend and API

Install the API's additional dependencies and start the FastAPI backend:

```bash
python -m pip install fastapi uvicorn
uvicorn api:app --reload
```

In another terminal, install and run the frontend:

```bash
cd frontend
npm ci
npm run dev
```

The frontend development server uses the API at `http://127.0.0.1:8000`.

## Generate sample data

To create the synthetic e-commerce CSV files used by the analytics and reporting features:

```bash
python generate_data.py
```

The generated files are written under `workspace/ecommerce_data/`. Generated datasets and reports are excluded from Git.

## Tests

Install pytest if needed, then run the helper tests from the repository root:

```bash
python -m pip install pytest
python -m pytest tests
```

The `test_local.py` and `test_cloud.py` scripts make live model requests; configure the corresponding provider before running them.

## Project layout

```text
agent.py                    Agent orchestration and model selection
api.py                      FastAPI backend
app.py                      Streamlit dashboard
tools.py                    Workspace and data tools available to the agent
ecommerce_analytics.py      E-commerce analysis functions
ecommerce_report.py         Report generation
sales_forecasting.py        Sales forecasting
generate_data.py            Synthetic e-commerce data generator
tests/                      Automated helper tests
frontend/                   React, TypeScript, and Vite client
workspace/requirements.txt  Python dependencies
```
